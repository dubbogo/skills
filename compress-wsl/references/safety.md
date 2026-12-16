<!-- SPDX-License-Identifier: Apache-2.0 -->

# 风险与恢复

## 风险总览

| 步骤 | 风险 | 恢复手段 |
|---|---|---|
| 步骤 3–5（清理/关闭/清 socket） | 中；默认删除 `/var/log` 下 `*.log` / `*.gz`、`/tmp` 旧文件，并删除运行时 socket。日志在导出前即被删除，WSL 重启无法恢复历史内容；`--skip-clean` 可跳过日志与 `/tmp` 清理，但 socket 清理仍会执行 | 需要保留的日志须在**执行前**自行备份，或加 `--skip-clean`；socket 重启后自动重建 |
| 步骤 6 导出 | 导出中断或 tar 不完整 | **尚未注销发行版**，修正后重跑即可；但步骤 3 已删除的缓存与旧日志无法恢复 |
| 步骤 7 注销 | 唯一不可逆步骤；此后数据只在 tar 里 | 见下方"tar 恢复" |
| 步骤 8 导入 | 导入失败（路径占用、空间不足） | tar 仍在；按下方命令重试或换路径导入 |
| 步骤 9 用户配置 | 导入后默认进入 root | 补 `[user] default=` 后 `wsl --shutdown` 再进 |

## tar 恢复（生命线命令）

tar 完整存在时，任何时候都能把发行版恢复出来：

```powershell
wsl --import <发行版名> <目标目录> <tar 路径> --version 2
```

- `<目标目录>` 可以是任意新目录（不必是原路径）
- 恢复后同样需要确认 `/etc/wsl.conf` 的默认用户（见下）
- 确认数据完好前，永远不要删除 tar

## 常见故障

### 导出报 `pax format cannot archive sockets`

WSL 在运行，socket 未清理。先 `wsl --shutdown`，确认脚本步骤 5 已执行，再重试。若反复出现，检查是否有守护进程（docker、systemd 服务）在 shutdown 后立即重建 socket——先停掉 Docker Desktop。

### 导入后默认是 root

WSL 的默认用户有两个记录位置：`/etc/wsl.conf` 的 `[user] default=`，以及 Windows 端注册表（`HKCU:\Software\Microsoft\Windows\CurrentVersion\Lxss` 下该发行版键的 `DefaultUid`）。注销会丢掉后者；`wsl.conf` 里有 `[user]` 段则不受影响。

`wsl.conf` 没有可用的 `default=` 值时补上（把 `alex` 换成实际用户名）。**先看清文件现状再选一种做法**：文件里已经有 `[user]` 段时再追加一个同名段会让 `wsl.conf` 解析失败，导入后仍进 root。

情况一：文件里**没有** `[user]` 段——在文件末尾追加一个新段：

```bash
wsl -d <发行版> -u root -- bash -c "printf '\n[user]\ndefault=alex\n' >> /etc/wsl.conf"
wsl --shutdown
```

情况二：文件里**已有** `[user]` 段——在该段内改写 `default=` 的值，不要新建第二个 `[user]` 段：

```bash
wsl -d <发行版> -u root -- bash -c "sed -i 's/^default=.*/default=alex/' /etc/wsl.conf"
wsl --shutdown
```

段内根本没有 `default=` 这一行（只有注释或其他键）时，用脚本的 `--default-user` 重跑导入最省事：脚本会区分"段内已有该键（原地替换）"、"段内没有该键（插在段头之后）"和"没有 `[user]` 段（追加新段）"三种情况，不会产生重复段或同名键。

之后 `wsl -d <发行版> -- whoami` 验证。不想改 `wsl.conf` 时，也可以进发行版后以目标用户创建文件再手动改，但 `wsl.conf` 是持久方案。

### 磁盘空间不足

流程中途空间不足是数据最安全的失败点：

- 导出阶段失败：未注销，直接清理空间后重跑
- 导入阶段失败：发行版已注销但 tar 完整，清理空间后用上方 tar 恢复命令重来

所以铁律要求每个产物（tar 与新 vhdx）各有 ≥ 实际用量 × 1.3 的可用空间。两者同卷时通常要合并计算（该卷同时容纳两份），唯一例外是该卷就是原发行版所在卷：注销会先删掉旧 vhdx，新 vhdx 复用腾出的空间，按一份计即可。不要在阈值边缘动手。

### 导入路径被占用 / 报路径错误

注册表读到的原 `BasePath` 可能含 `\\?\` 前缀或残留旧目录；脚本已处理前缀。仍失败时显式传 `--import-path` 指向一个**不存在**的新目录（脚本会先行创建，`wsl --import` 也会自行创建），成功后再清理旧目录。

脚本在预检阶段就会拒绝两种注定失败的导入路径：目标已存在但不是目录；目标目录里已经有别的发行版的 `ext4.vhdx`（注册表原路径里的那个除外，它属于当前发行版，注销时会被删除）。这两种情况如果拖到 `wsl --unregister` 之后才发现，失败时数据只剩 tar。

## 与用户沟通的边界

- 执行前必须让用户确认：发行版名、备份目录、预计耗时、过程中 WSL 不可用
- 执行中每步完成即报告进度；失败立即停下贴出错误与已产物（tar 路径），不自行重试破坏性步骤
- 完成后必须给出验收清单并**保留 tar**，直到用户确认数据完好
