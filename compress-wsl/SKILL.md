---
name: compress-wsl
description: Use when a Windows host's WSL2 virtual disk (ext4.vhdx) keeps growing, disk space is tight, or the user asks to compact/shrink WSL. 通过 export → unregister → import 重建紧凑 VHDX，回收已删除文件占用的宿主磁盘空间；含备份、空间预检与默认用户恢复。仅适用于 WSL2 主机治理，不适用于一般文件清理。
license: Apache-2.0
---

<!-- SPDX-License-Identifier: Apache-2.0 -->

# Compress WSL 磁盘瘦身

WSL2 的虚拟磁盘（`ext4.vhdx`）只增不减：发行版内删除文件后，宿主上的 vhdx 不会自动缩小。本技能用"导出 → 注销 → 导入"重建一个紧凑 vhdx，把已删除数据占用的宿主空间真正还给磁盘。

## 触发场景

- WSL 占用几十上百 GB，但发行版内 `df -h` 显示实际用量远小于 vhdx 体积
- 用户提出"WSL 瘦身 / compact / 压缩 vhdx / 回收 WSL 空间"
- 迁移发行版到另一个盘：把 `--import-path` 指向目标盘的新目录即可复用同一流程；目标目录不必预先创建，脚本会在空间预检通过后自动创建（预检会回溯到最近的已存在目录所在卷核算空间）。

## 铁律（先读）

1. **这是破坏性流程**：注销发行版后，数据只存在于导出的 tar 里。导出 tar 未确认存在并达到体积下限前，绝不执行 `wsl --unregister`。
2. **空间预检先于一切**：备份 tar 与新 vhdx 各需 ≥ 发行版实际用量 × 1.3 的可用空间。两者在同一卷且该卷不是原发行版所在卷时，该卷需同时容纳两份（合并计需）；若该卷就是原卷，注销会先腾出旧 vhdx，按一份计。不足时先清理空间再执行；脚本会在报错里列出其他空间足够的盘及可直接照抄的 `--backup-dir` 命令。
3. **提醒用户关闭依赖 WSL 的程序**：Docker Desktop、VS Code Remote-WSL、正在运行的终端会话都要先退出，否则导出会失败或丢状态。
4. **推荐在管理员终端运行**（脚本自身只依赖 `wsl.exe` 与标准库，Windows + Python 3.11+）；用户明确授权后才动手，执行中任何一步失败立即停止并报告，不做"再试一次"的反复修补。

## 执行路径

### 推荐路径：运行参数化脚本

包内脚本 [assets/compress_wsl.py](assets/compress_wsl.py) 已把原工作流参数化（无硬编码发行版名、路径、用户名），自动检测导入路径与默认用户：

```powershell
# 第一步：预检（只查询，不创建目录、不读写 wsl.conf、不清理、不导出、不注销；读取根分区用量会启动未运行的发行版，其配置的启动命令也会执行）
python assets\compress_wsl.py --distro Ubuntu --preflight-only

# 第二步：预检通过后，在管理员终端执行完整流程
python assets\compress_wsl.py --distro Ubuntu
```

先跑 `--preflight-only` 确认发行版名、导入路径与空间满足要求，再进入破坏性流程。预检非破坏，但读取用量会启动停止的发行版并执行其配置的启动命令。

可选参数见脚本 docstring：`--backup-dir`（tar 输出目录）、`--import-path`（默认从注册表读原 `BasePath`）、`--default-user`（仅当导入后的 `/etc/wsl.conf` 解析不出有效 `default` 值时才用于写入该键，`default=` 为空值时原地替换；已有有效值时保留原值并忽略此参数，只在日志中提示）、`--min-tar-gb`（tar 绝对下限，默认按实际用量的一半自动判断）、`--skip-clean`（保留 `/var/log` 日志与 `/tmp` 旧文件；socket 清理仍会执行）。脚本完整行为见 [how-it-works.md](references/how-it-works.md)。

### 手动路径：逐步执行

不能或不想跑脚本时，按 [how-it-works.md](references/how-it-works.md) 的九步清单手动执行，每步产物（备份文件、tar）都要核对存在后再进下一步。

## 执行前核对

- `wsl -l -q` 确认发行版名准确（不要猜）
- 备份卷与导入卷的空间满足铁律 2（同卷且非原卷时合并计算）
- 用户已知悉：过程中 WSL 全程不可用，耗时约等于一次完整导出 + 导入
- 用户已知悉：默认流程的步骤 3 会删除 `/var/log` 下的 `*.log` / `*.gz` 与 `/tmp` 旧文件，导出前即生效、不可恢复；需要保留的日志请先自行备份，或加 `--skip-clean` 跳过该步骤（socket 清理仍会执行）
- 发行版名不是 `docker-desktop` / `docker-desktop-data`（由 Docker Desktop 自管，不适用本流程）

## 完成后验收

脚本在步骤 10 自动验收并输出结论：默认登录用户（`whoami`）与 `/home`、`/root` 的文件数/总字节快照须与导出前一致，只有两项都真实核对通过才会打印「验收通过 · 可安全删除备份 tar」；任一不符、或任一项因读取失败/配置缺失而无法核对（跳过），都按未通过处理，提示保留 tar 并人工核对——绝不因跳过检查就放行删除。仍可手动复核：

1. `wsl -d <发行版> -- whoami` — 应为原默认用户（导入后默认 root 时按 [safety.md](references/safety.md) 补默认用户）
2. `wsl -d <发行版> -- df -h /` — 与 vhdx 新体积对照，确认压缩生效
3. 宿主检查 vhdx 文件大小已回落；确认数据完好前**保留 tar**，之后才可删除 tar 释放备份空间

## 风险与恢复

每步失败点、恢复命令与常见故障（导入后默认 root、导出报 `pax format cannot archive sockets`、磁盘不足）见 [safety.md](references/safety.md)。tar 是唯一生命线，处理前先读该文件。

来源与改编范围见 [provenance.md](references/provenance.md)。
