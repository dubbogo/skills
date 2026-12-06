<!-- SPDX-License-Identifier: Apache-2.0 -->

# 来源与改编边界

本包由维护者提供的本机 WSL 磁盘压缩脚本改编而成，导入日期为 2026-12-06。原脚本按其作者本机情况硬编码了发行版名、用户名与路径，本次改编以 Python 重写并将其参数化；导出前内部清理与 socket 清理两段 bash 逻辑按原脚本行为保留。

| 输入材料 | 原始字节 SHA-256 | 导入身份 |
|---|---|---|
| `compress_fixed.ps1`（维护者本机工作脚本，随消息提供） | `61bdc6a8c2294e062ca444e36fbce60f5ba9c8e09edebf378f0608cbfa394c4f` | 输入材料摘要 |

改编范围：

- **语言重写**：原脚本为 PowerShell（Windows PowerShell 5.1 语法），本包改用 Python 3.11+ 标准库重写（`subprocess` 调 `wsl.exe`、`winreg` 读注册表、`shutil.disk_usage` 查空间），与仓库 CI 的 Python 门禁一致，且可在任意 Windows Python 环境运行，不依赖 PowerShell 执行策略。
- **参数化**：发行版名改为必填参数并经 `wsl -l -q` 校验；导入路径默认从注册表 `Lxss` 键读取原 `BasePath`（剥 `\\?\` 前缀），替代原脚本硬编码的 `D:\WSL\Ubuntu`；备份目录默认与导入路径同盘，替代硬编码的 `D:\backup`；默认用户默认解析 `/etc/wsl.conf`，替代硬编码的 `alex`。
- **空间预检改为按实际用量估算**：原脚本按 D 盘 130GB 固定阈值校验；改为读取发行版根分区实际已用量（`df -k`）× 1.3，按 export → unregister → import 的时序分卷核算：备份卷需容纳 tar，导入卷需容纳新 vhdx；两者同卷且非原卷时合并计需，导入回原卷时由注销腾出的空间覆盖，适配任意卷布局。
- **默认用户恢复方式修正**：原脚本导入后用一行 `[user] default=` 整体覆盖 `/etc/wsl.conf`，会丢失 `boot`/`automount` 等其他段；改为仅当 `wsl.conf` 没有 `default=` 行时**补写**该键——已有 `[user]` 段则插入该段，没有则追加新段，且优先依赖 tar 内 `/etc` 自带的 `wsl.conf`。
- **健壮性**：内部清理与 socket 清理两段 bash 改为按命令存在性判断（非 Debian 系、无 systemd 发行版自动跳过对应项）；`docker-desktop*` 发行版拒绝处理；`wsl.exe` 的 UTF-16LE 输出统一解码处理；纯逻辑函数（解码、wsl.conf 解析、路径规范化、空间估算）与副作用分离，可被单元测试覆盖。

未改动：导出 → 注销 → 导入的核心流程、tar 存在性与大小下限校验、`wsl --shutdown` 的两段时序、验收清单结构。

边界：本包不提供 `Optimize-VHD`、`diskpart`、`--set-sparse` 等替代方案的可执行实现（对比说明见 how-it-works.md，默认路径始终是 export → import）。原脚本作者本机的执行结果（Ubuntu，导出约 100GB 级）不构成对其他主机环境的验证记录；各发行版的实际行为以用户主机的验收输出为准。
