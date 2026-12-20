# SPDX-License-Identifier: Apache-2.0
"""WSL 磁盘压缩：export -> unregister -> import，重建紧凑 VHDX。

WSL2 的 ext4.vhdx 只增不减；本脚本把发行版完整导出为 tar，注销后重新导入，
重建只含实际数据的紧凑 vhdx。流程与风险见包内 references/how-it-works.md
与 references/safety.md。运行环境：Windows + WSL2，需管理员权限。

用法::

    python compress_wsl.py --distro Ubuntu --preflight-only   # 预检：非破坏；读取用量会启动发行版并执行启动命令
    python compress_wsl.py --distro Ubuntu
    python compress_wsl.py --distro Ubuntu --backup-dir D:\\wsl-backup \
        --import-path D:\\WSL\\Ubuntu --default-user alex --min-tar-gb 5
"""

from __future__ import annotations

import argparse
import builtins
import os
import re
import subprocess
import sys
import tarfile
import time
from datetime import datetime
from pathlib import Path
from shutil import disk_usage

LXSS_KEY = r"Software\Microsoft\Windows\CurrentVersion\Lxss"

# 仅 Debian 系与 systemd 发行版执行对应清理；其余自动跳过
CLEAN_SCRIPT = """
if command -v apt-get >/dev/null 2>&1; then apt-get clean; apt-get autoclean -y; fi
if command -v journalctl >/dev/null 2>&1; then journalctl --vacuum-size=50M 2>/dev/null; fi
find /tmp -mindepth 1 -maxdepth 1 -mtime +2 ! -name '.X11-unix' -exec rm -rf {} + 2>/dev/null
find /var/log -type f \\( -name '*.log' -o -name '*.gz' \\) -delete 2>/dev/null
"""

# socket 是运行时文件，重启后自动重建；docker overlay2 里的 sock 属镜像层内容，可安全删除。
# 不清理会让 wsl --export 报 pax format cannot archive sockets
SOCKET_SCRIPT = """
find /tmp /run /var/tmp -type s -delete 2>/dev/null
find /var/lib/docker/overlay2 -type s -delete 2>/dev/null
find /home -type s -delete 2>/dev/null
"""

SPACE_FACTOR = 1.3  # tar 与新 vhdx 的峰值余量
CANCEL_WINDOW_SECONDS = 10  # 未声明默认用户时，留给用户 Ctrl+C 中止的窗口
# 默认用户要写入 /etc/wsl.conf，必须挡住换行、方括号等能注入额外配置行的字符。
USERNAME_PATTERN = re.compile(r"^[A-Za-z_][A-Za-z0-9_.-]*$")


def fail(message: str, hint: str | None = None) -> None:
    """打印错误与恢复提示后终止。任何失败点都不再继续破坏性步骤。"""
    print(f"[错误] {message}", file=sys.stderr)
    if hint:
        print(f"[恢复] {hint}", file=sys.stderr)
    sys.exit(1)


def decode_wsl_text(raw: bytes) -> str:
    """解码 wsl.exe 的整段输出，保留换行与缩进（配置文件备份与解析都要原样）。

    Windows 上的 wsl.exe 以 UTF-16LE 输出并夹带空字节；老版本回退 UTF-8。
    """
    if b"\x00" in raw:
        text = raw.decode("utf-16le", errors="replace")
    else:
        text = raw.decode("utf-8", errors="replace")
    # wsl.exe 若带 BOM，首行会残留 \ufeff，破坏 __PRESENT__ 之类的首行判断。
    return text.replace("\x00", "").lstrip("\ufeff")


def decode_wsl_output(raw: bytes) -> list[str]:
    """解码 wsl.exe 的输出为去掉空行的行列表（命令输出解析用）。"""
    return [line.strip() for line in decode_wsl_text(raw).splitlines() if line.strip()]


def strip_comment(line: str) -> str:
    """去掉行尾 `#` / `;` 注释并去空白（wsl.conf 两种注释都合法）。"""
    return line.split("#", 1)[0].split(";", 1)[0].strip()


def parse_default_user(conf_text: str) -> str | None:
    """从 /etc/wsl.conf 的 [user] 段解析 default=，返回用户名或 None。

    只看 [user] 段内的 default 键，避免其他段的同名键被误当成默认用户。
    """
    section: str | None = None
    for raw_line in conf_text.splitlines():
        line = strip_comment(raw_line)
        if not line:
            continue
        if line.startswith("[") and line.endswith("]"):
            section = line[1:-1].strip().lower()
            continue
        if section != "user":
            continue
        key, separator, value = line.partition("=")
        if separator and key.strip().lower() == "default":
            return value.strip() or None
    return None


def append_default_user(conf_text: str, user: str) -> str:
    """返回把 [user] 段的 default 设为 <user> 的配置文本。

    段内已有 default 键（包括 `default=` 这种空值）时**原地替换其值**，不再插入
    第二个同名键——重复键的解析结果取决于解析器取首还是取尾，取到空值会让导入后
    仍进入 root，而调用方已经打印了成功提示。段内没有该键时插在段头之后；没有
    [user] 段时在文件末尾追加，避免创建重复段（重复段会让 wsl.conf 解析失败）。
    """
    entry = f"default={user}"
    lines = conf_text.splitlines()
    user_section: int | None = None
    section: str | None = None
    for index, raw_line in enumerate(lines):
        # 只认纯净的段头；`[user] # ...` 也算 [user] 段，否则会追加重复段。
        line = strip_comment(raw_line)
        if not line:
            continue
        if line.startswith("[") and line.endswith("]"):
            section = line[1:-1].strip().lower()
            if section == "user" and user_section is None:
                user_section = index
            continue
        if section != "user":
            continue
        key, separator, _ = line.partition("=")
        if separator and key.strip().lower() == "default":
            # 保留原有缩进，整行只换键值，顺带清掉行尾注释里可能过期的用户名。
            indent = raw_line[: len(raw_line) - len(raw_line.lstrip())]
            lines[index] = indent + entry
            return "\n".join(lines) + "\n"
    if user_section is not None:
        lines.insert(user_section + 1, entry)
        return "\n".join(lines) + "\n"
    base = conf_text if (not conf_text or conf_text.endswith("\n")) else conf_text + "\n"
    gap = "\n" if base.strip() else ""
    return f"{base}{gap}[user]\n{entry}\n"


def valid_username(name: str) -> bool:
    """用户名是否可安全写入 wsl.conf 的 [user] 段。"""
    return bool(USERNAME_PATTERN.fullmatch(name))


def tar_floor_gb(used_gb: float, user_min_gb: float) -> float:
    """导出 tar 的合理下限（GB）。

    wsl --export 产出未压缩 tar，体积应接近实际用量；固定阈值会误拒体积正常的小发行版，
    因此默认按实际用量的一半判断，用户可用 ``--min-tar-gb`` 再抬高下限。
    """
    return max(user_min_gb, round(used_gb * 0.5, 2), 0.05)


def verify_tar(backup_tar: Path, distro: str, require_wsl_conf: bool = True) -> None:
    """读取导出 tar 的成员头，确认它是结构完整且能恢复当前发行版的 tar。

    遍历成员头检查校验和，再确认文件以 tar 的两个零块结尾，防止后续头部
    损坏或截断被当成正常结束。不逐字节校验文件内容；这是在注销前能做的
    最小、无额外依赖的结构校验。
    """
    members = []
    payload_end = 0
    try:
        with tarfile.open(backup_tar, "r") as archive:
            for member in archive:
                members.append(member.name)
                payload_end = member.offset_data + ((member.size + 511) // 512) * 512
    except (tarfile.TarError, OSError) as exc:
        fail(
            f"导出 tar 结构校验失败：{backup_tar}",
            f"`wsl --export` 退出码为 0 但 tar 无法读取（{exc}）；"
            "尚未注销发行版，可清理空间后重跑导出",
        )
    if len(members) < 2:
        fail(
            "导出 tar 的成员数过少，不像完整发行版导出",
            f"尚未注销 {distro}，可重跑导出",
        )
    if require_wsl_conf and "./etc/wsl.conf" not in members:
        fail(
            "导出 tar 缺少关键文件：./etc/wsl.conf",
            f"tar 不像 {distro} 的完整导出；尚未注销发行版，可重跑导出",
        )
    end_marker = b"\0" * 1024
    file_size = backup_tar.stat().st_size
    if file_size < payload_end + 1024:
        fail(
            f"导出 tar 没有以有效的结束块收尾：{backup_tar}",
            "后续头部可能损坏或被截断；尚未注销发行版，可重跑导出",
        )
    with backup_tar.open("rb") as raw:
        raw.seek(payload_end)
        end_block = raw.read(1024)
        if end_block != end_marker:
            fail(
                f"导出 tar 没有以有效的结束块收尾：{backup_tar}",
                "后续头部可能损坏或被截断；尚未注销发行版，可重跑导出",
            )
        while chunk := raw.read(1024 * 1024):
            if any(chunk):
                fail(
                    f"导出 tar 结束块后有非零数据：{backup_tar}",
                    "tar 可能包含损坏或多余的后续头部；尚未注销发行版，可重跑导出",
                )


def normalize_base_path(base_path: str) -> str:
    """把注册表 BasePath 规范为普通目录路径（剥 \\\\?\\ 前缀与尾部反斜杠）。"""
    path = base_path.strip()
    if path.startswith("\\\\?\\"):
        path = path[4:]
    return path.rstrip("\\")


def estimate_required_gb(used_kb: int, factor: float = SPACE_FACTOR) -> float:
    """按发行版实际用量估算每卷所需可用空间（GB）。"""
    return round(used_kb / (1024 * 1024) * factor, 1)


def resolved_path(value: str | Path) -> Path:
    """把路径解析成绝对路径；解析不了时退回绝对化，不让预检因相对路径失真。"""
    path = Path(value)
    try:
        return path.resolve()
    except OSError:
        return path.absolute()


def volume_key(anchor: str, fallback: Path) -> str:
    """把卷标识折叠成可比较的键。

    Windows 上盘符大小写不敏感（`d:\\` 与 `D:\\` 是同一个卷），UNC 路径同样不区分
    大小写。不折叠就会把一个卷拆成两个键，预检就会低估一半空间而放行必然失败的导入。
    """
    if anchor:
        if len(anchor) >= 2 and anchor[1] == ":":
            return anchor[0].upper() + anchor[1:]
        return anchor.casefold()
    return str(fallback)


def same_path(left: Path, right: Path) -> bool:
    """比较两个路径是否指向同一目录（Windows 上不区分大小写）。"""
    left_key = str(resolved_path(left))
    right_key = str(resolved_path(right))
    if sys.platform == "win32":
        return left_key.casefold() == right_key.casefold()
    return left_key == right_key


def volume_of(target: Path) -> tuple[str, Path] | None:
    """返回 (卷标识, 该卷上已存在的路径)。

    目标目录尚不存在时（换盘迁移到新目录）回溯到最近的已存在祖先，这样空间
    预检不会因目录缺失直接抛 FileNotFoundError。卷标识要先解析成绝对路径再取
    盘符：相对路径的 anchor 为空，会退化成路径字符串本身，把同一个卷拆成两个键。
    """
    probe = resolved_path(target)
    while not probe.exists():
        parent = probe.parent
        if parent == probe:
            return None
        probe = parent
    return volume_key(probe.anchor, probe), probe


def space_requirements(backup_root: Path, import_target: Path, need_gb: float,
                       freed_volume: str | None = None) -> dict[str, float]:
    """按卷算出各阶段的峰值空间需求。

    时序是 export → unregister → import：
    - 备份卷在 export 时必须容纳 tar（旧 vhdx 还在原卷）；
    - 导入卷在 import 时必须容纳新 vhdx。

    导入卷与原发行版同卷时（常见默认路径），unregister 已先删掉旧 vhdx，其腾出的
    空间 ≥ 实际用量，新 vhdx 直接复用，不必再预留。少了这条例外，默认路径会被抬高
    到 2 倍需求而误挡本可成功的流程；反之，备份与导入同卷但都不是原卷时（迁移场景）
    两份产物会同时存在，必须合并计需，否则会低估一半空间而放行必然失败的导入。
    """
    located_backup = volume_of(backup_root)
    located_import = volume_of(import_target)
    if located_backup is None or located_import is None:
        raise OSError("无法定位备份目录或导入目录所在卷")
    backup_key = located_backup[0]
    import_key = located_import[0]
    requirements: dict[str, float] = {}
    requirements[backup_key] = requirements.get(backup_key, 0.0) + need_gb
    requirements[import_key] = requirements.get(import_key, 0.0) + need_gb
    if freed_volume == import_key:
        requirements[import_key] -= need_gb
    return {key: round(value, 1) for key, value in requirements.items()}


def is_fixed_drive(root: str) -> bool:
    """判断盘符是否为固定盘（DRIVE_FIXED=3），排除映射盘与可移动盘。

    Windows 上用 GetDriveTypeW 判定；非 Windows 或 ctypes 不可用时返回 True，
    让调用方按存在性判断（测试环境在非 Windows 上用普通目录模拟盘符）。
    """
    if sys.platform != "win32":
        return True
    try:
        import ctypes
        drive_type = ctypes.windll.kernel32.GetDriveTypeW(root)
        return drive_type == 3
    except (AttributeError, OSError):
        return True


def drive_roots() -> list[str]:
    """枚举当前存在的固定盘根，用于空间不足时建议换一个备份盘。

    映射盘与可移动盘即使存在且空间足够也不是稳定备份目标，排除在外。
    """
    roots: list[str] = []
    for letter in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
        root = f"{letter}:\\"
        try:
            if Path(root).exists() and is_fixed_drive(root):
                roots.append(root)
        except OSError:
            continue
    return roots


def alternative_backup_dirs(import_path: str | Path, need_gb: float,
                            freed_volume: str | None = None,
                            excluded_volume: str | None = None,
                            roots: list[str] | None = None) -> list[tuple[Path, float]]:
    """空间不足时，只读地找出能满足全部空间需求的其他备份目录候选。

    返回 [(候选目录, 该卷可用 GB)]；候选必须是仍在导入需求之外的盘（排除当前
    空间不足的卷），并同时满足换盘后的备份卷与导入卷空间需求。只做查询，不创建
    目录、不改配置。
    """
    candidates: list[tuple[Path, float]] = []
    seen: set[str] = set()
    for root in (drive_roots() if roots is None else roots):
        candidate = Path(root) / "wsl-backup"
        # 已存在的普通文件不能当目录用：跟随建议会在 validate_backup_dir 失败。
        # 不存在的路径仍允许（由后续流程创建），此处只做只读查询、不创建目录。
        if candidate.exists() and not candidate.is_dir():
            continue
        located = volume_of(candidate)
        if located is None:
            continue
        volume = located[0]
        if volume == excluded_volume or volume in seen:
            continue
        seen.add(volume)
        try:
            requirements = space_requirements(
                candidate, Path(import_path), need_gb, freed_volume=freed_volume
            )
            frees = {vol: disk_usage(vol).free / (1024 ** 3) for vol in requirements}
        except OSError:
            continue
        if all(frees[vol] >= required for vol, required in requirements.items()):
            candidates.append((candidate, round(frees[volume], 1)))
    candidates.sort(key=lambda item: item[1], reverse=True)
    return candidates


def backup_dir_suggestion(import_path: str | Path, need_gb: float,
                          freed_volume: str | None = None,
                          excluded_volume: str | None = None) -> str:
    """为空间不足的 fail 生成恢复提示：能换盘时给出可直接照抄的 --backup-dir。"""
    candidates = alternative_backup_dirs(
        import_path, need_gb, freed_volume=freed_volume, excluded_volume=excluded_volume
    )
    if not candidates:
        return "清理该卷空间后重跑，或用 --backup-dir 指向空间更充裕的盘"
    options = "；".join(
        f'--backup-dir "{path}"（该盘可用 {free} GB）' for path, free in candidates
    )
    return f"其他盘空间足够，可改用：{options}"


def quote_windows_arg(value: str) -> str:
    """按 Windows 命令行习惯给参数加引号，使含空格的路径保持单个参数。

    `CommandLineToArgvW` 把闭合引号前的反斜杠当作转义序列，`"D:\\My WSL\\"` 中
    的 `\\"` 会吞掉闭合引号，后续的 tar 路径与 `--version 2` 被并进同一个参数，
    复制出来的恢复命令直接不可执行。因此需要加引号时，结尾反斜杠必须成对补齐。
    """
    if value and not any(character in value for character in ' \t"'):
        return value
    escaped = value.replace('"', '""')
    trailing = len(escaped) - len(escaped.rstrip("\\"))
    return '"' + escaped + "\\" * trailing + '"'


def recovery_command(distro: str, import_path: str, backup_tar: str) -> str:
    """生成可直接复制执行的恢复命令，路径含空格时也不会被拆开。"""
    parts = [
        "wsl",
        "--import",
        quote_windows_arg(distro),
        quote_windows_arg(import_path),
        quote_windows_arg(backup_tar),
        "--version",
        "2",
    ]
    return " ".join(parts)


def wsl_env() -> dict[str, str]:
    """让 wsl.exe 以 UTF-8 输出，避免非英文系统下进度与报错乱码。"""
    return {**os.environ, "WSL_UTF8": "1"}


def run_wsl(args: list[str], capture: bool = False) -> tuple[int, list[str]]:
    """运行 wsl 命令；capture 时解码输出行。返回 (exit_code, lines)。"""
    proc = subprocess.run(["wsl", *args], capture_output=capture, env=wsl_env())
    return proc.returncode, (decode_wsl_output(proc.stdout) if capture else [])


def list_distros() -> list[str]:
    """列出已安装发行版名。"""
    code, lines = run_wsl(["-l", "-q"], capture=True)
    return lines if code == 0 else []


def detect_import_path(distro: str) -> str | None:
    """从注册表读取发行版原 BasePath；非 Windows 或找不到时返回 None。"""
    try:
        import winreg
    except ImportError:
        return None
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, LXSS_KEY) as lxss:
            index = 0
            while True:
                try:
                    guid = winreg.EnumKey(lxss, index)
                except OSError:
                    break
                index += 1
                try:
                    with winreg.OpenKey(lxss, guid) as key:
                        name = winreg.QueryValueEx(key, "DistributionName")[0]
                        if name == distro:
                            return normalize_base_path(winreg.QueryValueEx(key, "BasePath")[0])
                except OSError:
                    continue
    except OSError:
        return None
    return None


def used_kb_of_root(distro: str) -> int | None:
    """读取发行版根分区已用量（KB）。"""
    code, lines = run_wsl(["-d", distro, "-u", "root", "--", "df", "-k", "--output=used", "/"],
                          capture=True)
    if code != 0:
        return None
    numbers = [int(line) for line in lines if line.isdigit()]
    return numbers[0] if numbers else None


# 一次调用同时回答"文件在不在"和"内容是什么"，避免把 wsl 自身故障误判成文件缺失。
CONF_PROBE_SCRIPT = (
    "if [ -f /etc/wsl.conf ]; then printf '%s\\n' __PRESENT__; cat /etc/wsl.conf; "
    "else printf '%s\\n' __ABSENT__; fi"
)


def read_wsl_conf(distro: str) -> str | None:
    """按原样读取发行版内 /etc/wsl.conf 文本。

    返回空串表示文件确实不存在（或存在但为空）；返回 None 表示读取失败。
    调用方必须区分两者，否则一次读失败会被当成"无配置"，随后重复追加 [user] 段。
    """
    proc = subprocess.run(
        ["wsl", "-d", distro, "-u", "root", "--", "bash", "-c", CONF_PROBE_SCRIPT],
        capture_output=True,
        env=wsl_env(),
    )
    if proc.returncode != 0:
        return None
    head, _, rest = decode_wsl_text(proc.stdout).partition("\n")
    if head.strip() == "__ABSENT__":
        return ""
    if head.strip() == "__PRESENT__":
        return rest
    return None


def write_wsl_conf(distro: str, content: str) -> None:
    """以 root 身份整段写回 /etc/wsl.conf（tee 保留原文件权限）。"""
    proc = subprocess.run(
        ["wsl", "-d", distro, "-u", "root", "--", "tee", "/etc/wsl.conf"],
        input=content.encode("utf-8"),
        capture_output=True,
        env=wsl_env(),
    )
    if proc.returncode != 0:
        fail("写入 /etc/wsl.conf 失败")


def run_bash_capture(distro: str, script: str) -> tuple[int, list[str]]:
    """以 root 在发行版内执行 bash 脚本，返回解码后的输出行。

    脚本经 stdin 传给 `bash -s`：wsl.exe 会把 `-- bash -c <脚本>` 的命令行再交给
    shell 解析一次，脚本里的 $变量 / $1 在到达 bash 前会被外层展开丢失（$$、$(...)
    还会真的执行），经 stdin 传入才原样到达。
    """
    proc = subprocess.run(
        ["wsl", "-d", distro, "-u", "root", "--", "bash", "-s"],
        input=script.encode("utf-8"),
        capture_output=True,
        env=wsl_env(),
    )
    return proc.returncode, decode_wsl_output(proc.stdout)


def run_bash(distro: str, script: str) -> None:
    """以 root 在发行版内执行一段 bash 脚本。"""
    code, _ = run_bash_capture(distro, script)
    if code != 0:
        fail(f"发行版内命令执行失败（退出码 {code}）")


def ensure_default_user(distro: str, conf_text: str, default_user: str | None) -> None:
    """确保导入后的默认用户。

    tar 内含 /etc，导入后的 wsl.conf 即导出时那份，通常自动生效；仅当解析不到有效
    default 值且显式给了用户名时才写入该键——段的 default= 为空时原地替换其值（否则
    会多出一个同名键），段内无该键时插入，没有 [user] 段则追加新段，都不覆盖
    boot/automount 等其他内容。
    """
    if parse_default_user(conf_text):
        print("wsl.conf 已含默认用户设置，无需修改")
        return
    if not default_user:
        print("[警告] wsl.conf 无 default= 行且未传 --default-user：导入后默认进入 root；"
              "可在 /etc/wsl.conf 补 [user] 段后 wsl --shutdown")
        return
    write_wsl_conf(distro, append_default_user(conf_text, default_user))
    print(f"已写入 [user] default={default_user}")


# 导入前后对比的关键数据目录：只统计文件数与文件总字节（不受目录块分配差异影响）。
# 用 POSIX 的 find -exec wc -c，不依赖 GNU 专有的 -printf；find 的 stderr 合并进输出，
# 失败时打 __SNAPSHOT_DIAG__ 标记行让 Python 侧把整份快照判为 None 并把诊断显示出来，
# 绝不返回全零假快照。wc 多文件时的 "total" 行由 awk 过滤，避免重复计数。
# 空目录是合法快照（0 文件），只有读取失败才让整份快照作废。
DATA_SNAPSHOT_SCRIPT = (
    'fail=0; '
    'for p in /home /root; do '
    'if [ -d "$p" ]; then '
    'if ! out=$(find "$p" -type f -exec wc -c {} + 2>&1); then '
    'fail=1; printf \'__SNAPSHOT_DIAG__\\t%s\\t%s\\n\' "$p" "$out"; '
    'continue; '
    'fi; '
    'printf \'%s\\t\' "$p"; '
    'printf \'%s\\n\' "$out" | '
    'awk \'$1 ~ /^[0-9]+$/ && $2 != "total" { n += 1; s += $1 } '
    'END { printf "%d\\t%.0f\\n", n + 0, s + 0 }\'; '
    'fi; done; exit "$fail"'
)


def parse_data_snapshot(lines: list[str]) -> dict[str, tuple[int, int]] | None:
    """把快照输出解析成 {路径: (文件数, 总字节)}；无有效行时返回 None。"""
    snapshot: dict[str, tuple[int, int]] = {}
    for line in lines:
        parts = line.split()
        if len(parts) != 3 or not parts[0].startswith("/"):
            continue
        try:
            snapshot[parts[0]] = (int(parts[1]), int(parts[2]))
        except ValueError:
            continue
    return snapshot or None


def data_snapshot(distro: str) -> dict[str, tuple[int, int]] | None:
    """读取发行版内 /home 与 /root 的文件数/字节快照，用于导入前后对比。

    任一目录扫描失败时脚本以非零码退出，这里返回 None（绝不返回部分或全零快照），
    并把脚本打出的失败诊断转发给用户，便于定位是哪个目录、什么错误。
    """
    code, lines = run_bash_capture(distro, DATA_SNAPSHOT_SCRIPT)
    if code != 0:
        for line in lines:
            if line.startswith("__SNAPSHOT_DIAG__"):
                print(f"[警告] 数据快照读取失败：{line.split(chr(9), 2)[-1]}", file=sys.stderr)
        return None
    return parse_data_snapshot(lines)


def verify_after_import(distro: str, expected_user: str | None,
                        before_snapshot: dict[str, tuple[int, int]] | None) -> bool:
    """导入后自动验收：默认登录用户 + /home、/root 数据快照，返回是否全部通过。

    只有在用户与数据快照两项都真实核对通过时才打印「可安全删除备份 tar」；
    任何一项不符或被跳过都提示保留 tar 并人工核对——注销后 tar 是数据唯一副本。
    """
    passed = True
    skipped: list[str] = []

    # 期望用户缺失时无法核对，记为跳过而不是放行。
    if not expected_user:
        skipped.append("默认用户")
        print("[警告] 无法确定期望的默认用户（wsl.conf 读取失败且未配置），"
              "跳过默认用户核对；请人工确认后再删除 tar")
    else:
        code, lines = run_wsl(["-d", distro, "-e", "whoami"], capture=True)
        actual_user = lines[0].strip() if code == 0 and lines else ""
        if actual_user == expected_user:
            print(f"[验收] 默认用户: {actual_user}")
        else:
            passed = False
            print(f"[警告] 默认用户不符：期望 {expected_user}，实际 {actual_user or '(读取失败)'}")

    # 没有导出前基线时无法对比，记为跳过而不是放行。
    if before_snapshot is None:
        skipped.append("数据快照")
        print("[警告] 未取得导出前数据快照，跳过数据对比；请人工确认数据完好后再删除 tar")
    else:
        after = data_snapshot(distro)
        if after is None:
            passed = False
            print("[警告] 导入后数据快照读取失败，无法自动核对；请人工确认后再删除 tar")
        elif after == before_snapshot:
            files = sum(item[0] for item in after.values())
            size_gb = sum(item[1] for item in after.values()) / (1024 ** 3)
            print(f"[验收] 数据快照一致：{files} 个文件 / {size_gb:.2f} GB（/home、/root）")
            if files == 0:
                print("[警告] 快照统计到 0 个文件；请确认 /home 与 /root 确实为空，"
                      "或统计在发行版内未能枚举到文件")
        else:
            passed = False
            for path in sorted(set(before_snapshot) | set(after)):
                if before_snapshot.get(path) != after.get(path):
                    print(f"[警告] 数据快照不一致 {path}: 导出前 {before_snapshot.get(path)} "
                          f"-> 导入后 {after.get(path)}")

    if skipped:
        print(f"[验收未通过] {len(skipped)} 项未能核对（{'、'.join(skipped)}）；"
              "请人工确认后再删除 tar")
        return False
    if passed:
        print("[验收通过] 可安全删除备份 tar")
        return True
    print("[警告] 自动验收未通过：请先人工核对数据，暂时保留备份 tar")
    return False


def validate_import_dir(import_path: str, original_path: str | None = None) -> Path:
    """检查导入目标不是一个会让 wsl --import 失败的已有目标。

    目标已存在但不是目录，或里面躺着别的发行版的 ext4.vhdx 时，导入会在发行版
    注销之后才失败——那时数据只剩 tar。注册表原路径里的 vhdx 属于当前发行版，
    注销时会被删除，因此放行。
    """
    directory = Path(import_path)
    if directory.exists():
        if not directory.is_dir():
            fail(f"导入路径 {directory} 已存在且不是目录，请换一个不存在的目录")
        if not (original_path and same_path(directory, Path(original_path))):
            vhdx = sorted(directory.glob("*.vhdx"))
            if vhdx:
                fail(f"导入路径 {directory} 已包含 {vhdx[0].name}，可能属于其他发行版；"
                     "请换一个空目录")
    return directory


def validate_backup_dir(backup_dir: str) -> Path:
    """检查备份目标不是一个会让导出失败的已有文件；缺失目录允许，稍后创建。"""
    directory = Path(backup_dir)
    if directory.exists() and not directory.is_dir():
        fail(f"备份目录 {directory} 已存在且不是目录，请换一个目录")
    ancestor = directory
    while not ancestor.exists():
        parent = ancestor.parent
        if parent == ancestor:
            return directory
        ancestor = parent
    if not ancestor.is_dir():
        fail(f"备份目录 {directory} 的已存在父路径 {ancestor} 不是目录，请换一个不存在的目录")
    return directory


def prepare_import_dir(import_path: str, original_path: str | None = None) -> Path:
    """确保导入目录存在；只读校验见 validate_import_dir。"""
    directory = validate_import_dir(import_path, original_path)
    if directory.exists():
        return directory
    try:
        directory.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        fail(f"无法创建导入目录 {directory}：{exc}")
    return directory


def shutdown_wsl(step: str, fatal: bool = True) -> None:
    """关闭 WSL 并检查退出码。

    关闭失败时发行版仍在运行，导出会拿到不一致的快照，因此导出前的两次关闭
    必须成功才能继续。导入完成后的最后一次关闭失败只影响配置何时生效，
    此时流程已经完成，只告警不终止。
    """
    code, _ = run_wsl(["--shutdown"])
    if code == 0:
        return
    message = f"{step}失败：wsl --shutdown 退出码 {code}"
    if fatal:
        fail(message, "发行版可能仍在运行，先手动关闭再重跑")
    print(f"[警告] {message}；wsl.conf 改动要等下次关闭 WSL 后生效")


def main(argv: list[str] | None = None) -> None:
    if sys.platform != "win32":
        fail("本脚本只能在 Windows 上运行（依赖 wsl.exe）")
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(line_buffering=True)
        except (OSError, ValueError):
            pass

    parser = argparse.ArgumentParser(description="WSL 磁盘压缩：export -> unregister -> import")
    parser.add_argument("--distro", required=True, help="目标发行版名（见 wsl -l -q）")
    parser.add_argument("--backup-dir", default="",
                        help="tar 输出目录（默认 <导入路径所在盘>:\\wsl-backup）")
    parser.add_argument("--import-path", default="",
                        help="导入回的目录（默认从注册表读原 BasePath）")
    parser.add_argument("--default-user", default="",
                        help="导入后的默认用户（默认解析 wsl.conf）")
    parser.add_argument("--min-tar-gb", type=float, default=0.0,
                        help="导出 tar 的绝对下限（GB）；默认按实际用量的一半自动判断")
    parser.add_argument("--preflight-only", action="store_true",
                        help="只做预检（发行版存在性、路径、空间）后退出，只查询、不做写入或破坏性操作；"
                             "不创建目录、不读写 wsl.conf、不清理、不导出、不注销"
                             "（读取根分区用量会启动未运行的发行版，其配置的启动命令也会执行）")
    parser.add_argument("--skip-clean", action="store_true",
                        help="跳过步骤 3 的内部清理（保留 /var/log 日志与 /tmp 旧文件）；"
                             "socket 清理仍会执行，否则导出会失败")
    args = parser.parse_args(argv)

    distro = args.distro
    if distro.startswith("docker-desktop"):
        fail("拒绝操作 docker-desktop 发行版（由 Docker Desktop 自行管理）")
    if args.default_user and not valid_username(args.default_user):
        fail(f"--default-user {args.default_user!r} 不是合法用户名"
             "（仅字母、数字、_ . -，且不以数字开头）")

    print("=== 步骤 1: 前置检查 ===")
    names = list_distros()
    if distro not in names:
        fail(f"发行版 {distro} 不存在。已安装：{', '.join(names) or '（无）'}")

    original_path = detect_import_path(distro)
    import_path = args.import_path or original_path or ""
    if not import_path:
        fail(f"无法从注册表检测 {distro} 的原始目录，请用 --import-path 显式指定")
    print(f"导入路径: {import_path}")

    # 相对导入路径要先解析成绝对路径，否则默认备份目录会落在当前工作目录，
    # 而不是导入路径所在卷的盘根。
    backup_dir = args.backup_dir or str(
        Path(resolved_path(import_path).anchor or resolved_path(import_path)) / "wsl-backup"
    )
    backup_root = Path(backup_dir)
    validate_import_dir(import_path, original_path)
    validate_backup_dir(str(backup_root))
    if not args.preflight_only:
        try:
            backup_root.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            fail(f"无法创建备份目录 {backup_root}：{exc}")
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup_tar = backup_root / f"{distro}-backup-{stamp}.tar"
    wsl_conf_backup = backup_root / f"{distro}-wsl.conf-{stamp}.txt"

    used_kb = used_kb_of_root(distro)
    if used_kb is None:
        fail("无法读取发行版根分区用量")
    need_gb = estimate_required_gb(used_kb)
    used_gb = round(used_kb / (1024 * 1024), 1)
    floor_gb = tar_floor_gb(used_gb, args.min_tar_gb)
    print(f"发行版根分区已用: {used_gb} GB；每个产物需可用 >= {need_gb} GB")
    freed = None
    if original_path:
        located = volume_of(Path(original_path))
        freed = located[0] if located else None
    try:
        requirements = space_requirements(backup_root, Path(import_path), need_gb,
                                          freed_volume=freed)
    except OSError as exc:
        fail(str(exc))
    for volume, required_gb in requirements.items():
        if required_gb <= 0:
            continue  # 导入卷与原卷同卷时由注销腾出的空间覆盖，无需提示
        try:
            free_gb = round(disk_usage(volume).free / (1024**3), 1)
        except OSError as exc:
            fail(f"无法读取 {volume} 的可用空间：{exc}")
        print(f"{volume} 可用 {free_gb} GB；需 >= {round(required_gb, 1)} GB")
        if free_gb < required_gb:
            fail(
                f"{volume} 可用不足 {round(required_gb, 1)} GB，终止",
                backup_dir_suggestion(import_path, need_gb, freed, excluded_volume=volume),
            )

    if args.preflight_only:
        print("=== 预检通过（--preflight-only）：未创建目录，未读写 wsl.conf，未清理、导出或注销 ===")
        print(f"备份 tar 下限: {round(floor_gb, 2)} GB；去掉 --preflight-only 即可执行完整流程")
        return

    prepare_import_dir(import_path, original_path)
    before_snapshot = data_snapshot(distro)
    if before_snapshot is None:
        print("[提示] 未取得导出前数据快照，导入后将跳过数据自动对比")

    print("=== 步骤 2: 备份 /etc/wsl.conf ===")
    conf_text = read_wsl_conf(distro)
    if conf_text is None:
        fail("读取 /etc/wsl.conf 失败，无法确认默认用户配置，终止")
    conf_backup_written = False
    if conf_text:
        try:
            wsl_conf_backup.write_text(conf_text, encoding="utf-8")
        except OSError as exc:
            fail(f"写入 wsl.conf 备份失败 {wsl_conf_backup}：{exc}")
        conf_backup_written = True
        print(f"已备份 -> {wsl_conf_backup}")
    else:
        print("wsl.conf 不存在或为空，跳过备份（导入后如需默认用户会新建 [user] 段）")

    configured_user = parse_default_user(conf_text)
    if configured_user:
        if args.default_user and args.default_user != configured_user:
            print(f"[提示] wsl.conf 已配置 default={configured_user}，将保留该用户；"
                  f"--default-user {args.default_user} 仅在缺失时生效")
        print(f"导入后将保留默认用户: {configured_user}")
    elif args.default_user:
        print(f"导入后将补写默认用户: {args.default_user}")
    else:
        print("[警告] wsl.conf 未声明默认用户且未传 --default-user：导入后默认进入 root。"
              f"{CANCEL_WINDOW_SECONDS} 秒内可 Ctrl+C 中止，确认用户名后加 --default-user 重跑。")
        try:
            time.sleep(CANCEL_WINDOW_SECONDS)
        except KeyboardInterrupt:
            fail("已按用户要求停止，尚未做任何破坏性操作")

    if args.skip_clean:
        print("=== 步骤 3: 跳过内部清理（--skip-clean） ===")
    else:
        print("=== 步骤 3: 清理 WSL 内部缓存（按存在性判断，缺失自动跳过） ===")
        run_bash(distro, CLEAN_SCRIPT)
        print("内部清理完成")

    print("=== 步骤 4: 关闭 WSL ===")
    shutdown_wsl("关闭 WSL")
    time.sleep(3)

    print("=== 步骤 5: 清理 socket（避免导出报 pax format cannot archive sockets） ===")
    run_bash(distro, SOCKET_SCRIPT)
    shutdown_wsl("关闭 WSL")
    time.sleep(2)

    print(f"=== 步骤 6: 导出发行版到 {backup_tar}（{datetime.now():%H:%M:%S} 开始） ===")
    export_started = time.monotonic()
    code, _ = run_wsl(["--export", distro, str(backup_tar)])
    if code != 0 or not backup_tar.is_file():
        fail("导出失败：tar 不存在，尚未注销发行版（清理已删除的缓存与旧日志不可恢复）")
    tar_gb = builtins.round(backup_tar.stat().st_size / (1024**3), 2)
    print(f"导出完成: {tar_gb} GB，耗时 {round(time.monotonic() - export_started)} 秒")
    if tar_gb < floor_gb:
        fail(f"tar {tar_gb} GB 小于下限 {floor_gb} GB（实际用量 {used_gb} GB），"
             "明显异常，终止（保留 tar 供排查）")
    verify_tar(backup_tar, distro, require_wsl_conf=conf_text is not None)

    print(f"=== 步骤 7: 注销原发行版 {distro}（破坏性；tar 已检查结构与体积） ===")
    code, _ = run_wsl(["--unregister", distro])
    if code != 0:
        fail("注销失败", f"保留 tar：{quote_windows_arg(str(backup_tar))}")

    print(f"=== 步骤 8: 重新导入到 {import_path}（{datetime.now():%H:%M:%S} 开始） ===")
    import_started = time.monotonic()
    try:
        code, _ = run_wsl(["--import", distro, import_path, str(backup_tar), "--version", "2"])
    except BaseException:
        print(
            "[恢复] 导入可能已被中断；先用 `wsl -l -v` 确认状态，必要时执行："
            f"{recovery_command(distro, import_path, str(backup_tar))}",
            file=sys.stderr,
        )
        raise
    if code != 0:
        fail("导入失败！", f"恢复命令：{recovery_command(distro, import_path, str(backup_tar))}")
    print(f"导入完成，耗时 {round(time.monotonic() - import_started)} 秒")

    print("=== 步骤 9: 核对 wsl.conf 与默认用户 ===")
    actual_conf = read_wsl_conf(distro)
    if actual_conf is None:
        print("[警告] 导入后读取 /etc/wsl.conf 失败，跳过默认用户补写；请手动核对 [user] 段")
        expected_user = configured_user or args.default_user or None
    else:
        ensure_default_user(distro, actual_conf, args.default_user or None)
        refreshed_conf = read_wsl_conf(distro)
        expected_user = parse_default_user(refreshed_conf) if refreshed_conf is not None else None
        if not expected_user:
            expected_user = configured_user or args.default_user or "root"
    shutdown_wsl("关闭 WSL", fatal=False)

    print("=== 步骤 10: 导入后自动验收 ===")
    verify_after_import(distro, expected_user, before_snapshot)

    print("=== 完成 ===")
    expected = expected_user or configured_user or args.default_user or "root（未配置默认用户）"
    print(f"备份 tar      : {backup_tar} ({tar_gb} GB)")
    print(f"wsl.conf 备份 : {wsl_conf_backup if conf_backup_written else '（无 wsl.conf，未生成）'}")
    print(f"导入路径      : {import_path}")
    print()
    print("自动验收结果见上方步骤 10；可再手动复核：")
    print(f"  1. wsl -d {quote_windows_arg(distro)} -- whoami    （应为 {expected}）")
    print(f"  2. wsl -d {quote_windows_arg(distro)} -- df -h /")
    print("  3. 确认数据完好后，再删除 tar 释放空间")


if __name__ == "__main__":
    main()
