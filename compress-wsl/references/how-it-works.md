<!-- SPDX-License-Identifier: Apache-2.0 -->

# 原理与执行步骤

## 为什么 vhdx 只增不减

WSL2 把发行版装在一个动态扩展的虚拟磁盘（默认 `ext4.vhdx`）里。ext4 文件系统删除文件只是标记块空闲，vhdx 文件本身不会收缩；而且 WSL 不会把空闲块归还给宿主文件系统。结果是：哪怕发行版内 `df -h` 只显示 40GB 用量，宿主上的 `ext4.vhdx` 可能已经 170GB。

重建紧凑 vhdx 的唯一可靠通用办法，就是把发行版内容完整倒出成一个 tar，再从 tar 重新导入。导入时 WSL 按实际数据分配新的 vhdx，空闲块不再被携带。

其他方案与取舍（知道即可，默认不走）：

| 方案 | 条件 | 局限 |
|---|---|---|
| `Optimize-VHD` | 仅 Hyper-V 模块可用（Windows 专业版+） | 只压缩未分配块，对已分配但文件已删的空间效果有限 |
| `diskpart` compact vdisk | 无额外依赖 | 需先 `wsl --shutdown`，效果同样受限 |
| `wsl --manage <发行版> --set-sparse true` | 较新 WSL 版本 | sparse vhdx 在部分操作后可能退化回非 sparse，行为随版本变化 |

export → import 法不依赖版本特性，且导出的 tar 顺带就是一份完整备份，这也是它作为默认路径的原因。

## 脚本九步清单（assets/compress_wsl.py 的行为）

1. **前置检查**：`wsl -l -q` 确认发行版存在（自动处理 wsl.exe 输出的 UTF-16 空字节）；拒绝 `docker-desktop*` 发行版；导入路径优先取参数，否则从注册表 `HKCU:\Software\Microsoft\Windows\CurrentVersion\Lxss` 读原 `BasePath`（自动剥掉 `\\?\` 前缀）；按发行版根分区实际已用量估算空间需求（×1.3），备份卷与导入卷分别校验。
2. **备份 `/etc/wsl.conf`** 到备份目录，随后从备份里解析 `[user] default=` 得到默认用户；解析不到且未传 `-DefaultUser` 时警告并给 10 秒退出窗口。
3. **发行版内清理**：`apt-get clean/autoclean`（仅 Debian 系）、`journalctl --vacuum-size=50M`（仅 systemd）、清理 `/tmp` 超过 2 天的条目（保留 `.X11-unix`）与 `/var/log` 旧日志。各命令按存在性判断，非 Debian/无 systemd 的发行版自动跳过对应项。
4. **`wsl --shutdown`** 释放 vhdx 文件锁。
5. **清理 socket**：tar 格式无法存 socket，导出会报 `pax format cannot archive sockets`。删除 `/tmp /run /var/tmp`、`/var/lib/docker/overlay2`（镜像层内容，可安全删）与 `/home` 下的 socket——socket 是运行时文件，重启后自动重建。之后再次 `--shutdown`。
6. **导出 tar**：`wsl --export <发行版> <tar>`。核对 tar 存在且 ≥ `-MinTarGB`（默认 5GB）；异常即终止，此时未做任何破坏性操作。
7. **注销发行版**：`wsl --unregister`。这是唯一不可逆步骤，前六步全部通过才执行；失败时保留 tar。
8. **重新导入**：`wsl --import <发行版> <导入路径> <tar> --version 2`，重建紧凑 vhdx。失败时给出可直接复制的恢复命令。
9. **核对默认用户并验收**：tar 内含 `/etc`，导入后的 `wsl.conf` 即导出时那份；仅当其中没有 `default=` 行且显式传了 `-DefaultUser` 时才**追加** `[user]` 段（追加而非覆盖，避免丢掉 `boot`/`automount` 等其他段）。最后 `wsl --shutdown` 使配置生效，输出验收清单。

## 参数一览

| 参数 | 默认 | 说明 |
|---|---|---|
| `--distro` | 必填 | 目标发行版名，来自 `wsl -l -q` |
| `--backup-dir` | `<导入路径所在盘>:\wsl-backup` | tar 与 wsl.conf 备份的输出目录 |
| `--import-path` | 注册表原 `BasePath` | 导入回的目录；换盘迁移时显式指定新路径 |
| `--default-user` | 解析 `wsl.conf` 的 `default=` | 导入后默认用户；`wsl.conf` 未声明时必须显式传 |
| `--min-tar-gb` | 5 | 导出 tar 的合理下限，防止不完整导出被误当成功 |
