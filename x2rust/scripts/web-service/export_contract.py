#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0 AND MIT
# 用途：契约清单导出 —— 从 Python 源码**纯 AST 静态解析** Pydantic 响应模型字段声明序、
#       枚举成员、异常文案，产出 output/contract.json，供 Rust 侧字段序 / 枚举映射 /
#       400-404 文案核对（项目反复踩过「id 末位声明序」「非法枚举文案」的坑）。
# 红线：**零 import、零执行** Python 业务模块（不导入应用入口，避免 lifespan
#       触发队列消费等写副作用）；只读源码文本，不改 Python 项目任何文件。
# 命令：
#   python scripts/export_contract.py export    # 生成 output/contract.json
#   python scripts/export_contract.py summary   # 摘要统计
#   python scripts/export_contract.py model <类名>   # 查看某模型字段序
#   python scripts/export_contract.py diff     # 与 Rust domain 同名 struct 字段序比对
from __future__ import annotations

import argparse
import ast
import json
import os
import re
from pathlib import Path

from _config import crate_root, py_ref, rs_root

ROOT = rs_root()
RUST_DOMAIN = crate_root() / "src/domain"
OUT = ROOT / "output/contract.json"

BASE_MODEL_HINTS = ("BaseModel",)
ENUM_HINTS = ("Enum", "StrEnum", "IntEnum")
ERROR_HINTS = ("BusinessError", "ResourceNotFoundError", "HTTPException",
               "ValidationError", "PermissionDeniedError")
_UNSUPPORTED = object()


def py_app() -> Path:
    """Python 业务代码目录：默认 `<FSC_PY_REF>/app`，可用 FSC_PY_APP 覆盖。"""
    override = os.environ.get("FSC_PY_APP", "").strip()
    return Path(override) if override else py_ref() / "app"


PY_APP = py_app()


def base_names(node: ast.ClassDef) -> list[str]:
    """基类名，保持声明顺序（字段序依赖 MRO，不能排序）。"""
    out: list[str] = []
    for b in node.bases:
        name = b.id if isinstance(b, ast.Name) else (
            b.attr if isinstance(b, ast.Attribute) else None
        )
        if name and name not in out:
            out.append(name)
    return out


def expr_text(node: ast.AST) -> str:
    try:
        return ast.unparse(node)
    except Exception:
        return "<unparseable>"


def const_value(node: ast.AST):
    """返回字面量；不支持的表达式返回 `_UNSUPPORTED`（与字面量 None 区分）。"""
    if isinstance(node, ast.Constant) and isinstance(
        node.value, (str, int, float, bool, type(None))
    ):
        return node.value
    if (
        isinstance(node, ast.UnaryOp)
        and isinstance(node.op, (ast.USub, ast.UAdd))
        and isinstance(node.operand, ast.Constant)
        and isinstance(node.operand.value, (int, float))
        and not isinstance(node.operand.value, bool)
    ):
        value = node.operand.value
        return -value if isinstance(node.op, ast.USub) else value
    return _UNSUPPORTED


def is_classvar(annotation: str) -> bool:
    head = annotation.split("[", 1)[0].replace(" ", "")
    return head in {"ClassVar", "typing.ClassVar"}


def model_fields(node: ast.ClassDef) -> list[dict]:
    fields = []
    for item in node.body:
        if not isinstance(item, ast.AnnAssign) or not isinstance(item.target, ast.Name):
            continue
        name = item.target.id
        annotation = expr_text(item.annotation)
        if name.startswith("_") or is_classvar(annotation):
            continue
        fields.append({"name": name, "annotation": annotation})
    return fields


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def parse_file(path: Path, entries: list[dict], errors: list) -> None:
    try:
        tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"), filename=str(path))
    except (SyntaxError, ValueError):
        return
    rel = str(path.relative_to(PY_APP)).replace("\\", "/")
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            bases = base_names(node)
            entries.append({
                "rel": rel,
                "name": node.name,
                "bases": bases,
                "fields": model_fields(node),
                "is_enum": any(h in b for b in bases for h in ENUM_HINTS),
                "members": enum_members(node),
            })
        elif isinstance(node, ast.Call):
            fn = node.func.id if isinstance(node.func, ast.Name) else (
                node.func.attr if isinstance(node.func, ast.Attribute) else ""
            )
            if any(h in fn for h in ERROR_HINTS):
                texts = [v for v in (const_value(a) for a in node.args) if isinstance(v, str)]
                texts += [v for v in (
                    const_value(k.value) for k in node.keywords
                    if k.arg in ("detail", "message")
                ) if isinstance(v, str)]
                for t in texts:
                    if t and t not in errors:
                        errors.append(t)


def enum_members(node: ast.ClassDef) -> list[dict]:
    members = []
    for item in node.body:
        if isinstance(item, ast.Assign) and len(item.targets) == 1 and isinstance(
            item.targets[0], ast.Name
        ):
            name, value_node = item.targets[0].id, item.value
        elif isinstance(item, ast.AnnAssign) and isinstance(item.target, ast.Name):
            name, value_node = item.target.id, item.value
        else:
            continue
        value = const_value(value_node)
        member = {"name": name}
        if value is _UNSUPPORTED:
            member["value"] = None
            member["expr"] = expr_text(value_node)
        else:
            member["value"] = value
        members.append(member)
    return members


def qualified(entry: dict) -> str:
    return f"{entry['rel']}::{entry['name']}"


def resolve(name: str, rel: str, by_key: dict) -> dict | None:
    """先按同模块限定名解析；跨模块 import 只在裸名唯一时接受。"""
    entry = by_key.get(f"{rel}::{name}")
    if entry:
        return entry
    matches = [e for e in by_key.values() if e["name"] == name]
    return matches[0] if len(matches) == 1 else None


def is_model(entry: dict | None, by_key: dict, seen: set[str]) -> bool:
    if not entry or qualified(entry) in seen:
        return False
    for base in entry["bases"]:
        if any(h in base for h in BASE_MODEL_HINTS) or base.endswith("BaseModel"):
            return True
        base_entry = resolve(base, entry["rel"], by_key)
        if is_model(base_entry, by_key, seen | {qualified(entry)}):
            return True
    return False


def linearize(entry: dict, by_key: dict, seen: frozenset = frozenset()) -> list[dict]:
    """按 C3 线性化计算已解析类的 MRO（与 Python 一致）；未解析的基类跳过。

    继承关系不一致（Python 会拒绝定义该类）时取第一个候选继续，不中断导出。
    """
    key = qualified(entry)
    if key in seen:
        return [entry]
    parents = [
        p for p in (resolve(b, entry["rel"], by_key) for b in entry["bases"]) if p
    ]
    seqs = [linearize(p, by_key, seen | {key}) for p in parents] + [parents]
    seqs = [list(s) for s in seqs if s]
    out = [entry]
    while seqs:
        for seq in seqs:
            head = qualified(seq[0])
            if not any(head in {qualified(c) for c in s[1:]} for s in seqs):
                break
        else:
            seq = seqs[0]
        chosen = seq[0]
        if qualified(chosen) not in {qualified(c) for c in out}:
            out.append(chosen)
        seqs = [
            [c for c in s if qualified(c) != qualified(chosen)] for s in seqs
        ]
        seqs = [s for s in seqs if s]
    return out


def ordered_fields(entry: dict | None, by_key: dict) -> list[dict]:
    """按 Pydantic 的顺序收集字段：沿反向 MRO，基类字段在前。

    子类重声明同名字段时保留首次出现的位置，用子类元数据覆盖。
    """
    if not entry:
        return []
    deduped: list[dict] = []
    index: dict[str, int] = {}
    for cls in reversed(linearize(entry, by_key)):
        for field in cls["fields"]:
            name = field["name"]
            if name in index:
                deduped[index[name]] = field
            else:
                index[name] = len(deduped)
                deduped.append(field)
    return deduped


def build() -> dict:
    entries: list[dict] = []
    errors: list[str] = []
    if not PY_APP.is_dir():
        raise SystemExit(
            f"ERROR: Python 代码目录不存在: {PY_APP}"
            "（默认 <FSC_PY_REF>/app，可用 FSC_PY_APP 指向真实代码目录）"
        )
    files = sorted(p for p in PY_APP.rglob("*.py") if "__pycache__" not in str(p))
    if not files:
        raise SystemExit(
            f"ERROR: {PY_APP} 下没有 .py 文件，导出 0 个模型不是有效契约清单"
            "（可用 FSC_PY_APP 指向真实代码目录）"
        )
    for p in files:
        parse_file(p, entries, errors)

    by_key = {qualified(e): e for e in entries}
    models: dict[str, list[dict]] = {}
    enums: dict[str, list[dict]] = {}
    enum_map: dict[str, list] = {}
    for e in entries:
        key = f"{e['rel']}::{e['name']}"
        if e["is_enum"]:
            if e["members"]:
                enums[key] = e["members"]
                enum_map.setdefault(e["name"], []).extend(m["value"] for m in e["members"])
        elif is_model(e, by_key, set()):
            fields = ordered_fields(e, by_key)
            if fields:
                models[key] = fields
    return {
        "schema": 1,
        "source_files": len(files),
        "models": models,
        "enums": enums,
        "error_texts": errors,
        "enum_values_by_class": enum_map,
        "stats": {"models": len(models), "enums": len(enums), "error_texts": len(errors)},
    }


def load() -> dict:
    if not OUT.is_file():
        raise SystemExit("ERROR: 无契约清单，先跑 `export`")
    return json.loads(OUT.read_text(encoding="utf-8"))


RE_STRUCT = re.compile(r"pub\s+struct\s+(\w+)\s*\{([^}]*)\}", re.S)
RE_FIELD = re.compile(r"(?:(pub)(?:\s*\([^)]*\))?\s+)?(?:r#)?(\w+)\s*:")


def _strip_rust_comments(text: str) -> str:
    """Remove Rust line and block comments without touching string contents."""
    out = []
    i, n = 0, len(text)
    while i < n:
        if text.startswith("//", i):
            j = text.find("\n", i)
            i = n if j == -1 else j
            continue
        if text.startswith("/*", i):
            depth, i = 1, i + 2
            while i < n and depth:
                if text.startswith("/*", i):
                    depth += 1
                    i += 2
                elif text.startswith("*/", i):
                    depth -= 1
                    i += 2
                else:
                    i += 1
            continue
        ch = text[i]
        if ch == '"':
            j = i + 1
            while j < n:
                if text[j] == "\\":
                    j += 2
                    continue
                if text[j] == '"':
                    j += 1
                    break
                j += 1
            out.append(text[i:j])
            i = j
            continue
        if ch == "r" and i + 1 < n and (text[i + 1] == '"' or text[i + 1] == "#"):
            j = i + 1
            hashes = 0
            while j < n and text[j] == "#":
                hashes += 1
                j += 1
            if j < n and text[j] == '"':
                end = text.find('"' + "#" * hashes, j + 1)
                end = n if end == -1 else end + hashes + 1
                out.append(text[i:end])
                i = end
                continue
        if ch == "'":
            if i + 2 < n and text[i + 2] == "'":
                out.append(text[i:i + 3])
                i += 3
                continue
            if i + 1 < n and text[i + 1] == "\\":
                j = i + 2
                while j < n:
                    if text[j] == "\\":
                        j += 2
                        continue
                    if text[j] == "'":
                        j += 1
                        break
                    j += 1
                out.append(text[i:j])
                i = j
                continue
        out.append(ch)
        i += 1
    return "".join(out)


def _matching_paren(text: str, start: int) -> int:
    """Return the ``)`` that closes ``text[start] == '('``, skipping strings."""
    depth, i, n = 0, start, len(text)
    while i < n:
        ch = text[i]
        if ch == '"':
            i += 1
            while i < n:
                if text[i] == "\\":
                    i += 2
                    continue
                if text[i] == '"':
                    i += 1
                    break
                i += 1
            continue
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return -1


def _attribute_spans(body: str) -> list[tuple[int, int, str]]:
    """Return ``(start, end, inner)`` for every Rust ``#[...]`` attribute."""
    spans = []
    i, n = 0, len(body)
    while True:
        start = body.find("#[", i)
        if start == -1:
            break
        depth, j = 0, start + 1
        while j < n:
            ch = body[j]
            if ch == '"':
                j += 1
                while j < n:
                    if body[j] == "\\":
                        j += 2
                        continue
                    if body[j] == '"':
                        j += 1
                        break
                    j += 1
                continue
            if ch == "[":
                depth += 1
            elif ch == "]":
                depth -= 1
                if depth == 0:
                    break
            j += 1
        if j >= n:
            break
        spans.append((start, j + 1, body[start + 2:j]))
        i = j + 1
    return spans


def _serde_renames(body: str) -> list[tuple[int, int, str]]:
    """Return ``(start, end, name)`` for each balanced serde rename attribute."""
    attrs = []
    for start, end, inner in _attribute_spans(body):
        if not inner.lstrip().startswith("serde"):
            continue
        rename = re.search(r'\brename\s*=\s*"([^"]+)"', inner)
        if rename:
            attrs.append((start, end, rename.group(1)))
    return attrs


def struct_fields(body: str) -> list[str]:
    """struct 字段名（按声明序）。

    - `r#type` / `r#match`：Rust 关键字做字段名只能写成裸标识符，去掉 `r#` 才是
      Python 侧的字段名；
    - `#[serde(rename = "...")]`：以序列化名为准，这是对外契约里的键名。
    """
    body = _strip_rust_comments(body)
    masked = list(body)
    for start, end, _ in _attribute_spans(body):
        masked[start:end] = " " * (end - start)
    fields = list(RE_FIELD.finditer("".join(masked)))
    attrs = _serde_renames(body)
    renames: dict[int, str] = {}
    for _, end, name in attrs:
        for index, field in enumerate(fields):
            if field.start() >= end:
                renames[index] = name
                break
    result = []
    for index, field in enumerate(fields):
        if not field.group(1):
            continue
        result.append(renames.get(index) or field.group(2))
    return result


def rust_structs() -> dict[str, list[tuple[str, list[str]]]]:
    """Rust struct 索引：struct 名 → [(相对路径, 字段序)]。

    同名 struct 出现在多个文件时各自保留：跨文件拼接字段会造出两边都不存在的
    字段序，比对时按歧义跳过并报出来。
    """
    out: dict[str, list[tuple[str, list[str]]]] = {}
    for p in sorted(RUST_DOMAIN.rglob("*.rs")):
        text = _strip_rust_comments(p.read_text(encoding="utf-8"))
        rel = p.relative_to(RUST_DOMAIN).as_posix()
        for m in RE_STRUCT.finditer(text):
            out.setdefault(m.group(1), []).append((rel, struct_fields(m.group(2))))
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("export").set_defaults(func=lambda a: cmd_export())
    sub.add_parser("summary").set_defaults(func=lambda a: cmd_summary())
    sub.add_parser("diff").set_defaults(func=lambda a: cmd_diff())
    p = sub.add_parser("model")
    p.add_argument("name")
    p.set_defaults(func=lambda a: cmd_model(a.name))
    args = ap.parse_args()
    return args.func(args)


def cmd_export() -> int:
    data = build()
    write_text(OUT, json.dumps(data, ensure_ascii=False, indent=1) + "\n")
    s = data["stats"]
    print(f"OK 契约清单：{s['models']} 模型 / {s['enums']} 枚举 / {s['error_texts']} 异常文案"
          f"（扫描 {data['source_files']} 个 .py，来源 {PY_APP}） -> {OUT}")
    return 0


def cmd_summary() -> int:
    d = load()
    print("模型字段序样例（前 6 个）:")
    for k, fields in list(d["models"].items())[:6]:
        print(f"  {k.split('::')[-1]:32s} {[f['name'] for f in fields][:8]}")
    print("\n枚举样例（前 8 个）:")
    for k, members in list(d["enums"].items())[:8]:
        print(f"  {k.split('::')[-1]:32s} {[(m['name'], m['value']) for m in members][:6]}")
    print(f"\n异常文案样例（前 10 / 共 {len(d['error_texts'])}）:")
    for t in d["error_texts"][:10]:
        print(f"  {t[:90]}")
    return 0


def cmd_model(name: str) -> int:
    d = load()
    hits = [(k, v) for k, v in d["models"].items() if k.split("::")[-1] == name]
    if not hits:
        for k, v in d["enums"].items():
            if k.split("::")[-1] == name:
                print(f"枚举 {name} @ {k}")
                for m in v:
                    shown = m.get("expr", repr(m["value"]))
                    print(f"  {m['name']} = {shown}")
                return 0
        print(f"未找到 {name}")
        return 1
    for k, fields in hits:
        print(f"模型 {name} @ {k}（声明序 {len(fields)} 字段）")
        for i, f in enumerate(fields, 1):
            print(f"  {i:2d}. {f['name']:28s} {f['annotation']}")
    return 0


def cmd_diff() -> int:
    d = load()
    rs = rust_structs()
    matched, ordered_diff, missing, ambiguous = 0, [], [], []
    for key, fields in d["models"].items():
        cls = key.split("::")[-1]
        candidates = rs.get(cls)
        if not candidates:
            continue
        if len(candidates) > 1:
            # 同名 struct 分布在多个文件时无法判定该比对哪一份，按歧义报出。
            ambiguous.append((cls, [rel for rel, _ in candidates]))
            continue
        matched += 1
        py_seq = [f["name"] for f in fields]
        rs_seq = candidates[0][1]
        if py_seq != rs_seq:
            ordered_diff.append((cls, py_seq, rs_seq))
        only_py = [f for f in py_seq if f not in rs_seq]
        if only_py:
            missing.append((cls, only_py[:6]))
    print(f"# 契约字段序核对：{matched} 个同名 Python 模型 / Rust struct")
    print(f"- 字段序完全一致：{matched - len(ordered_diff)}")
    print(f"- 字段序不同：{len(ordered_diff)}（Rust 侧可有意调整，逐条人工确认）")
    for cls, py_seq, rs_seq in ordered_diff[:12]:
        print(f"  - {cls}: py={py_seq[:8]} / rs={rs_seq[:8]}")
    print(f"- Rust 侧缺少 Python 字段：{len(missing)}")
    for cls, fields in missing[:8]:
        print(f"  - {cls}: {fields}")
    if ambiguous:
        print(f"- 同名 Rust struct 不唯一（按歧义跳过）：{len(ambiguous)}")
        for cls, rels in ambiguous[:8]:
            print(f"  - {cls}: {rels}")
    return 0  # 信息性报告，不阻断（两侧命名/字段裁剪本就允许不同）


if __name__ == "__main__":
    raise SystemExit(main())
