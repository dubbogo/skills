# SPDX-License-Identifier: Apache-2.0
"""WSL 磁盘压缩：export -> unregister -> import，重建紧凑 VHDX。

WSL2 的 ext4.vhdx 只增不减；本脚本把发行版完整导出为 tar，注销后重新导入，
重建只含实际数据的紧凑 vhdx。流程与风险见包内 references/how-it-works.md
与 references/safety.md。运行环境：Windows + WSL2，需管理员权限。

用法::

    python compress_wsl.py --distro Ubuntu
    python compress_wsl.py --distro Ubuntu --backup-dir D:\\wsl-backup \
        --import-path D:\\WSL\\Ubuntu --default-user alex --min-tar-gb 5
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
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


def fail(message: str, hint: str | None = None) -> None:
    """打印错误与恢复提示后终止。任何失败点都不再继续破坏性步骤。"""
    print(f"[错误] {message}", file=sys.stderr)
    if hint:
        print(f"[恢复] {hint}", file=sys.stderr)
    sys.exit(1)


def decode_wsl_output(raw: bytes) -> list[str]:
    """解码 wsl.exe 的输出为行列表。

    Windows 上的 wsl.exe 以 UTF-16LE 输出并夹带空字节；老版本回退 UTF-8。
    """
    if b"\x00" in raw:
        text = raw.decode("utf-16le", errors="replace")
    else:
        text = raw.decode("utf-8", errors="replace")
    text = text.replace("\x00", "")
    return [line.strip() for line in text.splitlines() if line.strip()]


def parse_default_user(conf_text: str) -> str | None:
    """从 /etc/wsl.conf 文本解析 default= 行，返回用户名或 None。"""
    match = re.search(r"(?m)^\s*default\s*=\s*(\S+)", conf_text)
    return match.group(1) if match else None


def normalize_base_path(base_path: str) -> str:
    """把注册表 BasePath 规范为普通目录路径（剥 \\\\?\\ 前缀与尾部反斜杠）。"""
    path = base_path.strip()
    if path.startswith("\\\\?\\"):
        path = path[4:]
    return path.rstrip("\\")


def estimate_required_gb(used_kb: int, factor: float = SPACE_FACTOR) -> float:
    """按发行版实际用量估算每卷所需可用空间（GB）。"""
    return round(used_kb / (1024 * 1024) * factor, 1)


def run_wsl(args: list[str], capture: bool = False) -> tuple[int, list[str]]:
    """运行 wsl 命令；capture 时解码输出行。返回 (exit_code, lines)。"""
    proc = subprocess.run(["wsl", *args], capture_output=capture)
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


def read_wsl_conf(distro: str) -> str:
    """读取发行版内的 /etc/wsl.conf 文本；读取失败返回空串。"""
    code, lines = run_wsl(["-d", distro, "-u", "root", "--", "cat", "/etc/wsl.conf"],
                          capture=True)
    return "\n".join(lines) if code == 0 else ""


def run_bash(distro: str, script: str) -> None:
    """以 root 在发行版内执行一段 bash 脚本。"""
    code, _ = run_wsl(["-d", distro, "-u", "root", "--", "bash", "-c", script])
    if code != 0:
        fail(f"发行版内命令执行失败（退出码 {code}）")


def ensure_default_user(distro: str, conf_text: str, default_user: str | None) -> None:
    """确保导入后的默认用户。

    tar 内含 /etc，导入后的 wsl.conf 即导出时那份，通常自动生效；仅当其中没有
    default= 行且显式给了用户名时才**追加** [user] 段（追加而非覆盖，避免丢掉
    boot/automount 等其他段）。
    """
    if parse_default_user(conf_text):
        print("wsl.conf 已含默认用户设置，无需修改")
        return
    if not default_user:
        print("[警告] wsl.conf 无 default= 行且未传 --default-user：导入后默认进入 root；"
              "可在 /etc/wsl.conf 补 [user] 段后 wsl --shutdown")
        return
    run_bash(distro, f"printf '\\n[user]\\ndefault={default_user}\\n' >> /etc/wsl.conf")
    print(f"已追加 [user] default={default_user}")


def main(argv: list[str] | None = None) -> None:
    if sys.platform != "win32":
        fail("本脚本只能在 Windows 上运行（依赖 wsl.exe）")

    parser = argparse.ArgumentParser(description="WSL 磁盘压缩：export -> unregister -> import")
    parser.add_argument("--distro", required=True, help="目标发行版名（见 wsl -l -q）")
    parser.add_argument("--backup-dir", default="",
                        help="tar 输出目录（默认 <导入路径所在盘>:\\wsl-backup）")
    parser.add_argument("--import-path", default="",
                        help="导入回的目录（默认从注册表读原 BasePath）")
    parser.add_argument("--default-user", default="",
                        help="导入后的默认用户（默认解析 wsl.conf）")
    parser.add_argument("--min-tar-gb", type=float, default=5.0,
                        help="导出 tar 的合理下限（GB）")
    args = parser.parse_args(argv)

    distro = args.distro
    if distro.startswith("docker-desktop"):
        fail("拒绝操作 docker-desktop 发行版（由 Docker Desktop 自行管理）")

    print("=== 前置检查 ===")
    names = list_distros()
    if distro not in names:
        fail(f"发行版 {distro} 不存在。已安装：{', '.join(names) or '（无）'}")

    import_path = args.import_path or detect_import_path(distro) or ""
    if not import_path:
        fail(f"无法从注册表检测 {distro} 的原始目录，请用 --import-path 显式指定")
    print(f"导入路径: {import_path}")

    backup_dir = args.backup_dir or f"{Path(import_path).anchor}\\wsl-backup"
    backup_root = Path(backup_dir)
    backup_root.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup_tar = backup_root / f"{distro}-backup-{stamp}.tar"
    wsl_conf_backup = backup_root / f"{distro}-wsl.conf-{stamp}.txt"

    used_kb = used_kb_of_root(distro)
    if not used_kb:
        fail("无法读取发行版根分区用量")
    need_gb = estimate_required_gb(used_kb)
    used_gb = round(used_kb / (1024 * 1024), 1)
    print(f"发行版根分区已用: {used_gb} GB；每卷需可用 >= {need_gb} GB（tar 与新 vhdx 的峰值）")
    for target in (backup_root, Path(import_path)):
        free_gb = round(disk_usage(target).free / (1024**3), 1)
        print(f"{target.anchor} 可用 {free_gb} GB")
        if free_gb < need_gb:
            fail(f"{target.anchor} 可用不足 {need_gb} GB，终止")

    print("=== 备份 /etc/wsl.conf ===")
    conf_text = read_wsl_conf(distro)
    wsl_conf_backup.write_text(conf_text, encoding="utf-8")
    print(f"已备份 -> {wsl_conf_backup}")

    default_user = args.default_user or parse_default_user(conf_text) or ""
    if default_user:
        print(f"导入后将恢复默认用户: {default_user}")
    else:
        print("[警告] wsl.conf 未声明默认用户且未传 --default-user：导入后默认进入 root。"
              "建议 Ctrl+C 停止，确认用户名后加 --default-user 重跑。")

    print("=== Step 1: 清理 WSL 内部缓存（按存在性判断，缺失自动跳过） ===")
    run_bash(distro, CLEAN_SCRIPT)
    print("内部清理完成")

    print("=== Step 2: 关闭 WSL ===")
    run_wsl(["--shutdown"])
    time.sleep(3)

    print("=== Step 2.5: 清理 socket（避免导出报 pax format cannot archive sockets） ===")
    run_bash(distro, SOCKET_SCRIPT)
    run_wsl(["--shutdown"])
    time.sleep(2)

    print(f"=== Step 3: 导出发行版到 {backup_tar} ===")
    code, _ = run_wsl(["--export", distro, str(backup_tar)])
    if code != 0 or not backup_tar.is_file():
        fail("导出失败：tar 不存在，未做任何破坏性操作")
    tar_gb = round(backup_tar.stat().st_size / (1024**3), 2)
    print(f"导出完成: {tar_gb} GB")
    if tar_gb < args.min_tar_gb:
        fail(f"tar {tar_gb} GB 小于下限 {args.min_tar_gb} GB，明显异常，终止（保留 tar 供排查）")

    print(f"=== Step 4: 注销原发行版 {distro}（破坏性；tar 已通过校验） ===")
    code, _ = run_wsl(["--unregister", distro])
    if code != 0:
        fail("注销失败", f"保留 tar：{backup_tar}")

    print(f"=== Step 5: 重新导入到 {import_path} ===")
    code, _ = run_wsl(["--import", distro, import_path, str(backup_tar), "--version", "2"])
    if code != 0:
        fail("导入失败！", f"恢复命令：wsl --import {distro} {import_path} {backup_tar} --version 2")

    print("=== Step 6: 核对 wsl.conf 与默认用户 ===")
    ensure_default_user(distro, read_wsl_conf(distro), default_user or None)
    run_wsl(["--shutdown"])

    print("=== 完成 ===")
    expected = default_user or "root（未配置默认用户）"
    print(f"备份 tar      : {backup_tar} ({tar_gb} GB)")
    print(f"wsl.conf 备份 : {wsl_conf_backup}")
    print(f"导入路径      : {import_path}")
    print()
    print("请手动验证：")
    print(f"  1. wsl -d {distro} -- whoami    （应为 {expected}）")
    print(f"  2. wsl -d {distro} -- df -h /")
    print("  3. 确认项目数据完好后，再删除 tar 释放空间")


if __name__ == "__main__":
    main()
