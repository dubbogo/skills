#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0 AND MIT
"""变更影响面选测：由 git diff 推出只需跑哪些测试套。

配置（环境变量）：
  FSC_RS_ROOT   必需，Rust 项目根
  FSC_CRATE     crate 相对路径，默认 crates/app
  FSC_TEST_MAP  可选，JSON 文件路径，内容形如 {"域目录名": ["测试套名", ...]}。
                不配置时不按域映射，未命中的改动一律保守退回全量。

用法：
  python select_tests.py --args [--since COMMIT] [--explain]
  默认输出选中的测试套名；--args 输出可直接拼进 cargo test 的参数。

退出码：
  0  选出了测试套（或判定需要全量）
  3  改动只涉及双跑资产 / 文档，不需要 cargo test（--args 不输出参数）
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tomllib
from pathlib import Path
from typing import NamedTuple

from _config import crate, crate_root, rs_root

TESTS_DIR = crate_root() / "tests"
ALL_TESTS = sorted(p.stem for p in TESTS_DIR.glob("*.rs"))
GLOBAL_FILES = {
    "Cargo.toml", "Cargo.lock", "lib.rs", "main.rs", "router.rs", "mod.rs",
    "state.rs", "db.rs", "auth.rs", "error.rs", "config.rs",
    "config.toml", "rust-toolchain.toml", "build.rs",
}


class Selection(NamedTuple):
    """一次选测的结果。"""

    picked: list[str]
    reasons: list[str]
    full: bool
    no_test: bool
    targets: list[str]


def _manifest(root: Path) -> dict:
    """读 crate 的 Cargo.toml；读不到时返回空表，退回按源文件推断。"""
    try:
        return tomllib.loads((root / "Cargo.toml").read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError):
        return {}


def crate_targets() -> list[str]:
    """crate 的单元测试目标：src/ 里的 #[cfg(test)] 模块只在 --lib / --bins 下跑。

    只选集成测试套时 cargo 只编译那些 target，src/ 里的单元测试会被跳过——
    改了带内联单测的 service 却报绿。crate 没有 lib / bin 目标时不能加对应标志，
    否则 cargo 直接报 "no library targets found"。是否存在目标以 Cargo.toml 为准：
    `autolib` / `autobins` 为 false 时，即使 src/lib.rs、src/main.rs 还在，也没有对应目标。
    """
    root = crate_root()
    manifest = _manifest(root)
    package = manifest.get("package") or {}
    out = []
    has_lib = "lib" in manifest or (
        package.get("autolib") is not False and (root / "src" / "lib.rs").is_file()
    )
    if has_lib:
        out.append("--lib")
    has_bin = "bin" in manifest or (
        package.get("autobins") is not False
        and ((root / "src" / "main.rs").is_file() or any((root / "src" / "bin").glob("*.rs")))
    )
    if has_bin:
        out.append("--bins")
    return out


def domain_map() -> dict[str, list[str]]:
    p = os.environ.get("FSC_TEST_MAP", "").strip()
    if p and Path(p).is_file():
        return json.loads(Path(p).read_text(encoding="utf-8"))
    return {}


def common_consumers() -> list[str]:
    """引用 tests/common 的测试套（改公共断言只需跑它们）。"""
    return sorted(
        p.stem for p in TESTS_DIR.glob("*.rs")
        if "mod common;" in p.read_text(encoding="utf-8")
    )


def changed_files(since: str | None) -> list[str]:
    root = str(rs_root())
    # -z + core.quotepath=off：非 ASCII 路径不被加引号、含空格路径不按行拆错；
    # 引号路径会让前缀匹配和扩展名判断双双失败（实测导致定向选择漏判）。
    git = ["git", "-c", "core.quotepath=off"]
    cmds = [
        git + ["-C", root, "diff", "--name-only", "-z"],
        git + ["-C", root, "diff", "--cached", "--name-only", "-z"],
    ]
    if since:
        cmds.append(git + ["-C", root, "diff", "--name-only", f"{since}..HEAD", "-z"])
    # 未跟踪的新文件（如新增 migrations/*.sql）不影响 git diff 输出，但同样影响测试选择。
    cmds.append(git + ["-C", root, "ls-files", "--others", "--exclude-standard", "-z"])
    out: set[str] = set()
    failed = False
    for cmd in cmds:
        try:
            r = subprocess.run(cmd, capture_output=True, check=False)
        except OSError as exc:
            print(f"WARN: git 失败（{' '.join(cmd[5:])}）：{exc}", file=sys.stderr)
            failed = True
            continue
        if r.returncode != 0:
            err = r.stderr.decode("utf-8", "replace").strip()
            print(f"WARN: git 失败（{' '.join(cmd[5:])}）：{err}", file=sys.stderr)
            failed = True
            continue
        out.update(
            x for x in r.stdout.decode("utf-8", "surrogateescape").split("\0") if x
        )
    if failed:
        print("WARN: 改动集不完整，保守退回全量", file=sys.stderr)
        return []
    return sorted(out)


def select(files: list[str]) -> Selection:
    """选出测试套、理由、是否全量、是否无需 cargo test、附加的 cargo 目标标志。"""
    prefix = crate().replace("\\", "/").strip("/")
    if prefix == ".":
        prefix = ""

    def inside_crate(f: str) -> bool:
        # 按路径组件边界匹配：crates/app 不能吃掉 crates/app-worker。
        return not prefix or f == prefix or f.startswith(prefix + "/")

    dm = domain_map()
    reasons: list[str] = []
    direct: set[str] = set()
    # 到目前为止，所有改动都不需要 cargo test（双跑资产 / 文档）。
    only_no_test = True
    src_changed = False
    for f in files:
        if not inside_crate(f):
            # workspace 清单 / 工具链 / 配置 / 兄弟 crate 都可能影响本 crate。
            if (
                Path(f).name in GLOBAL_FILES
                or f.endswith((".rs", ".toml", ".lock"))
            ):
                return Selection(ALL_TESTS, [f"crate 外依赖/配置改动 {f} -> 全量"], True, False, [])
            if f.endswith(".md"):
                continue
            # workspace 根的 migrations/、.sqlx/ 等无法证明与本 crate 无关（编译期宏
            # 或运行时可能读取）：无法归类的路径一律全量，不做定向选择。
            return Selection(ALL_TESTS, [f"crate 外无法归类的改动 {f} -> 全量"], True, False, [])
        rel = f[len(prefix):].lstrip("/")
        if Path(f).name in GLOBAL_FILES:
            return Selection(ALL_TESTS, [f"公共层改动 {f} -> 全量"], True, False, [])
        if rel.startswith("tests/"):
            if rel.startswith("tests/parity/"):
                # parity case 只被双跑脚本读取；golden 由 cargo test 断言，不在此列。
                reasons.append(f"{f} -> 双跑资产，不触发 cargo test（改跑 parity --replay）")
                continue
            if "/common/" in rel:
                consumers = common_consumers()
                direct.update(consumers)
                reasons.append(f"{f} -> 公共断言，只跑引用方 {consumers}")
                only_no_test = False
                continue
            stem = Path(f).stem
            if f.endswith(".rs") and stem in ALL_TESTS:
                direct.add(stem)
                reasons.append(f"{f} -> 直接改动测试套 {stem}")
                only_no_test = False
            else:
                return Selection(ALL_TESTS, [f"tests/ 公共资源改动 {f} -> 全量"], True, False, [])
            continue
        if not rel.startswith("src/"):
            if rel.endswith(".md"):
                continue
            # migrations / templates / .sqlx 等会被编译期宏或运行时读取，无法定向。
            return Selection(ALL_TESTS, [f"crate 内非源码改动 {f} -> 全量"], True, False, [])
        # src/<layer>/<domain>/... 或 src/<layer>/<domain>.rs
        src_changed = True
        only_no_test = False
        parts = rel.split("/")
        if len(parts) < 3:
            return Selection(ALL_TESTS, [f"无法分类的源码路径 {f} -> 全量"], True, False, [])
        domain = parts[2]
        if domain and domain.endswith(".rs"):
            domain = domain[:-3]
        if domain and domain in dm:
            reasons.append(f"{f} -> 域 {domain}")
        else:
            return Selection(
                ALL_TESTS, [f"未配置域映射 {domain} -> 全量（可设 FSC_TEST_MAP）"], True, False, []
            )
    picked = set(direct)
    for r in reasons:
        if "-> 域 " in r:
            picked.update(dm.get(r.split("-> 域 ")[1].strip(), []))
    # 先过滤掉不存在的套名再判空：FSC_TEST_MAP 里的套名写错时，落空的选择应回落
    # 全量，而不是变成一个空选择（再被上层当成「跑全套」或「什么都不跑」）。
    picked &= set(ALL_TESTS)
    if not picked:
        if files and only_no_test:
            return Selection(
                [],
                reasons + ["改动只涉及双跑资产 / 文档 -> 不需要 cargo test"],
                False,
                True,
                [],
            )
        return Selection(ALL_TESTS, ["无可判定改动 -> 全量"], True, False, [])
    # src/ 改动要带上 crate 的单元测试目标，否则 src/ 里的 #[cfg(test)] 模块不会跑。
    targets = crate_targets() if src_changed else []
    return Selection(sorted(picked), reasons, False, False, targets)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--since", help="额外纳入 <commit>..HEAD 的改动")
    ap.add_argument("--args", action="store_true", help="输出 cargo test 参数而非测试套名")
    ap.add_argument("--explain", action="store_true", help="打印映射理由")
    a = ap.parse_args()
    files = changed_files(a.since)
    sel = select(files)
    if sel.no_test:
        # 退出码 3 = 无需 cargo test；调用方据此跳过测试，别把空参数当成全量。
        # --args 模式的 stdout 留给 cargo 参数：这里不输出任何参数。
        print("NO_TESTS (无需 cargo test)", file=sys.stderr if a.args else sys.stdout)
        if a.explain:
            print(f"\n改动文件 {len(files)} 个：", file=sys.stderr)
            for f in files[:20]:
                print(f"  {f}", file=sys.stderr)
            for r in sel.reasons[:20]:
                print(f"  {r}", file=sys.stderr)
        return 3
    if a.args:
        if sel.full:
            print("")
        else:
            parts = list(sel.targets)
            parts.extend(f"--test {t}" for t in sel.picked)
            print(" ".join(parts))
    else:
        print("ALL (全量)" if sel.full else " ".join(sel.picked))
    if a.explain:
        print(f"\n改动文件 {len(files)} 个：", file=sys.stderr)
        for f in files[:20]:
            print(f"  {f}", file=sys.stderr)
        for r in sel.reasons[:20]:
            print(f"  {r}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
