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

1. **前置检查**：`wsl -l -q` 确认发行版存在（自动处理 wsl.exe 输出的 UTF-16 空字节）；拒绝 `docker-desktop*` 发行版；导入路径优先取参数，否则从注册表 `HKCU:\Software\Microsoft\Windows\CurrentVersion\Lxss` 读原 `BasePath`（自动剥掉 `\\?\` 前缀）；按发行版根分区实际已用量估算空间需求（×1.3）。备份 tar 与新 vhdx 落在同一卷且该卷不是原卷时按两份合并计需（否则会低估一半空间而放行必然失败的流程）；若该卷就是原卷，注销会先腾出旧 vhdx，按一份计。卷标识先解析成绝对路径再比较，盘符大小写折叠，所以 `d:\wsl-backup` 与 `D:\WSL\Ubuntu` 不会被当成两个卷。导入目录尚不存在时回溯到最近的已存在祖先核算空间，预检通过后再创建目录；导入路径已存在但不是目录、或（不是注册表原路径时）里面已有别的发行版的 `ext4.vhdx`，预检阶段直接拒绝，不等到注销之后才失败。**空间不足时**，报错会只读地扫描其他盘，列出能同时满足换盘后备份卷与导入卷需求的候选，并给出可直接照抄的 `--backup-dir` 命令（只查询、不创建目录）。
2. **备份 `/etc/wsl.conf`** 到备份目录，随后从备份里解析 `[user] default=` 得到默认用户。读取失败时终止而非当成空配置；解析不到且未传 `--default-user` 时警告并给 10 秒退出窗口。
3. **发行版内清理**（可用 `--skip-clean` 跳过本步）：`apt-get clean/autoclean`（仅 Debian 系）、`journalctl --vacuum-size=50M`（仅 systemd）、清理 `/tmp` 超过 2 天的条目（保留 `.X11-unix`）与 `/var/log` 下的 `*.log` / `*.gz`。各命令按存在性判断，非 Debian/无 systemd 的发行版自动跳过对应项。**注意**：日志删除在导出前就发生，WSL 重启无法恢复历史内容；需要保留的日志应在执行前自行备份或使用 `--skip-clean`。socket 清理（第 5 步）不受该参数影响。

   手动执行时在发行版内以 root 跑这一段（`wsl -d <发行版> -u root -- bash -c "<脚本>"`）：

   ```bash
   if command -v apt-get >/dev/null 2>&1; then apt-get clean; apt-get autoclean -y; fi
   if command -v journalctl >/dev/null 2>&1; then journalctl --vacuum-size=50M 2>/dev/null; fi
   find /tmp -mindepth 1 -maxdepth 1 -mtime +2 ! -name '.X11-unix' -exec rm -rf {} + 2>/dev/null
   find /var/log -type f \( -name '*.log' -o -name '*.gz' \) -delete 2>/dev/null
   ```
4. **`wsl --shutdown`** 释放 vhdx 文件锁。
5. **清理 socket**：tar 格式无法存 socket，导出会报 `pax format cannot archive sockets`。删除 `/tmp /run /var/tmp`、`/var/lib/docker/overlay2`（镜像层内容，可安全删）与 `/home` 下的 socket——socket 是运行时文件，重启后自动重建。之后再次 `--shutdown`。

   手动执行时在发行版内以 root 跑这一段：

   ```bash
   find /tmp /run /var/tmp -type s -delete 2>/dev/null
   find /var/lib/docker/overlay2 -type s -delete 2>/dev/null
   find /home -type s -delete 2>/dev/null
   ```
6. **导出 tar**：`wsl --export <发行版> <tar>`。核对 tar 存在且不小于下限（默认按实际用量的一半估算，可用 `--min-tar-gb` 抬高；`wsl --export` 产出未压缩 tar，体积应接近实际用量）；再遍历 tar 成员头，确认它能被标准库完整读取且包含 `/etc/wsl.conf`。这一步只读结构，不校验文件内容是否损坏；异常即终止，此时发行版尚未注销（但未跳过时的第 3 步已删除的缓存与旧日志无法恢复）。
7. **注销发行版**：`wsl --unregister`。这是唯一不可逆步骤，前六步全部通过才执行；失败时保留 tar。
8. **重新导入**：`wsl --import <发行版> <导入路径> <tar> --version 2`，重建紧凑 vhdx。非零退出或抛异常时给出可直接复制、路径含空格也不被拆开的恢复命令；被中断时还会提示先看 `wsl -l -v` 确认是否有部分注册。
9. **核对默认用户**：tar 内含 `/etc`，导入后的 `wsl.conf` 即导出时那份；仅当解析不出有效 `default` 值且显式传了 `--default-user` 时才写入该键——段的 `default=` 为空值时**原地替换其值**（避免同一段出现两个同名键），段内没有该键时插入，没有 `[user]` 段则追加新段，都不覆盖 `boot`/`automount` 等其他内容，也不会产生重复段。随后 `wsl --shutdown` 使配置生效。
10. **导入后自动验收**：预检通过后、导出前先只读统计 `/home`、`/root` 的（文件数, 文件总字节）快照；导入后自动查询默认登录用户（`whoami`）并重算快照对比。快照统计用 POSIX 的 `find -exec wc -c`（不依赖 GNU `-printf`），任一目录扫描失败即整份快照作废并打印诊断，绝不返回全零假快照；空目录则是合法的 0 文件快照。**只有用户与数据快照两项都真实核对通过**才打印「验收通过 · 可安全删除备份 tar」；不一致、读取失败，或任一项因基线/期望用户缺失而跳过，都按未通过处理，提示保留 tar 人工核对。换盘候选只枚举固定盘（排除映射盘与可移动盘），且跳过已存在的普通文件。

> 发行版内执行的 bash 脚本均经 stdin 传给 `bash -s`：`wsl -- bash -c <脚本>` 的命令行会被 wsl.exe 外层再交给 shell 解析一次，脚本里的 `$变量` / `$1` 到达 bash 前就会被展开丢失，`$$`、`$(...)` 还会真的执行；同时设置 `WSL_UTF8=1` 让 wsl.exe 输出 UTF-8，避免进度与报错乱码。长步骤（导出/导入）会打印开始时间与耗时秒数。

## 参数一览

| 参数 | 默认 | 说明 |
|---|---|---|
| `--distro` | 必填 | 目标发行版名，来自 `wsl -l -q` |
| `--backup-dir` | `<导入路径所在盘>:\wsl-backup` | tar 与 wsl.conf 备份的输出目录 |
| `--import-path` | 注册表原 `BasePath` | 导入回的目录；换盘迁移时显式指定新路径 |
| `--default-user` | 解析 `wsl.conf` 的 `default=` | 导入后默认用户；仅当解析不出有效 `default` 值（缺失或为空）时用于写入该键，已有有效值时保留原值并忽略此参数 |
| `--min-tar-gb` | 0（自动） | 导出 tar 的绝对下限；默认按实际用量的一半判断，防止不完整导出被误当成功 |
| `--skip-clean` | 不跳过 | 跳过第 3 步的内部清理，保留 `/var/log` 日志与 `/tmp` 旧文件；第 5 步的 socket 清理仍会执行 |
