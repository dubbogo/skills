<!-- SPDX-License-Identifier: Apache-2.0 -->

# Dubbogo Skills

中文 | [English](README.md)

面向需求到交付的任务交接、跨语言到 Rust 迁移与 Rust 工程、风险驱动测试、系统化调试、安全审查、PR 审查（本地与网页版 AI 账号）、MCP 工具设计、技能编写与评估、WSL2 磁盘瘦身、多观点辩论和基于源码实证文档撰写的 agent 技能。每个包提供简短入口（`SKILL.md`），按角色、阶段和风险加载参考资料，且不依赖相邻技能也能独立工作。

这是 Dubbogo GitHub 组织下的社区仓库，不宣称属于 ASF 项目或获得 ASF 背书。Apache-2.0 表示许可证，不表示项目归属。

## 技能目录

| 技能 | 使用场景 | 交付物 |
|---|---|---|
| [task-issue](task-issue/SKILL.md) | 核实需求、拆 Task Issue、执行已批准契约，或按指定终点交付 | 可审阅的契约、带证据的交接，以及按约定终点（`local` 至 `verified-production`）停止的交付 |
| [review-prs](review-prs/SKILL.md) | PR 初审、更新复审、合并条件判断 | 当前快照的问题及获授权的行内评论 |
| [cross-debate](cross-debate/SKILL.md) | 需要独立观点比较、结构化辩论或交叉质询（含网页版 AI 账号作为参与方） | 标明来源的观点与基于证据的综合结论 |

### 需求与交付

**`task-issue` — 从粗略需求到可批准、可验收的任务契约。** 它分清三种角色：分析者核实需求并写 Task Issue 草稿（人类概览、依赖与契约），编码 agent 在批准范围内执行已批准 Issue，独立验证者检查检查点快照。默认执行模式是持续双 Agent 闭环：验证者读取开工快照并回复 `CONTINUE` 后开工，检查点核验给出 `CONTINUE`（进入下一阶段）、`CORRECT`（只修契约内问题）或 `HOLD`（同一验收项连续两轮正式纠偏仍失败、必需证据或环境阻塞、范围或权限需改变、未授权外部写入、快照无法确认等）暂停。宿主无法提供独立上下文、快照传递和反馈控制时，如实报告能力缺口，不把自检冒充独立验证。

批准与范围门禁很严格：未批准任务保持 `DRAFT / NOT STARTABLE`；Issue 模板空字段不是授权，可编辑正文里自称「已批准」也不算依据，开工或恢复必须对照原始批准记录与固定获批版本。需求已有产品或技术规格时，它建立需求、实现与验收的对应关系，并用局部 refine 只更新受影响章节，避免文字修订触发全量重规划；但范围、权限、依赖或验收的实质变化仍回到批准门禁。验收项记录为 `PASS / FAIL / BLOCKED / NOT_RUN`（跳过、零用例或只有退出码不算通过），交付在约定终点（`local`、`commit`、`PR`、`merge` 或 `verified-production`）停止，不因检查变绿而自动推进到下一终点。普通编码任务不自动套用完整 harness。

### 迁移、Rust 与代码质量










### 文档、技能与 MCP 工具






### PR 评审、浏览器通道与辩论

**Review 包范围与镜像目录。** `review-prs` 索引 10 个仓库的项目画像和历史诊断材料，分别匹配 fork 身份；诊断经验不自动增加检查门禁。未设置 `REVIEW_ROOT` 时，PR 审查镜像默认放在 `~/pr-review`（Windows：`%USERPROFILE%\pr-review`）；设置该变量可指定其他任务目录。

**diff 离开本机前的数据边界。** 任何 diff 离开本机前，快照脚本先过数据边界：私有或可见性未知的仓库会停下，直到用户点名接收服务商并同意后才以 `--allow-private` 继续；新增行命中凭据或个人数据模式时停止，并以 `文件:行号: 模式名` 报告位置而不含值。点名本技能评审扫描通过的公开仓库 PR 即视为同意向其候选池账号发送；技能被自动加载时先问一次。

### 宿主维护







**从 `pr-review` 迁移（v0.5.0）：** v0.5.0 把技能目录从 `pr-review` 重命名为 `review-prs`。安装 `review-prs` 不会删除已安装的 `pr-review`：两个包会同时被主机发现，旧副本继续生效，`$pr-review` 调用也不会迁移。请从技能根目录删除旧的 `pr-review`，并把现有调用改为 `$review-prs`。

**历史说明（v0.1.1）：** 该版本把技能目录从 `task-issue-harness` 重命名为 `task-issue`。v0.1.1 之后的安装不受影响；更旧的布局需先从技能根目录删除旧的 `task-issue-harness` 再安装 `task-issue`，否则两个包会同时被主机发现，旧副本继续生效，`$task-issue-harness` 调用也不会迁移。现有调用需改为 `$task-issue`。

目标已存在时示例会停止，避免覆盖旧安装。宿主使用其他路径时采用其实际配置；按宿主要求刷新或重开会话，先确认技能已列出。每个包自带 `LICENSE`、`NOTICE`，不依赖相邻技能、原工作目录或必需 MCP 服务。安装由用户选择执行，不自动改全局 agent 配置。

## 调用

```text
使用 $task-issue 核实需求，仅给出 Task Issue 草稿。
使用 $task-issue 执行已批准 Issue，沿用有效的权限与执行模式。
使用 $task-issue 把已批准的 Issue 交付为 PR，不要合并。
使用 $review-prs 审查这个 PR，仅本地报告，不发评论。
使用 $cross-debate 用独立观点比较两个设计方案，并综合各自的证据。
```

### 阶段工作流示例

以下示例展示如何为分阶段交付组合使用这些技能。它们是可调整的参考模式，不是强制流水线；既有的授权与仓库规则继续生效。

**设计阶段**

```text
使用 $cross-debate 在实施前评审并完善设计文档。
```

**阶段推进**

```text
开始推进 phase 1。先执行 git pull，保持本地 main 分支与 remote 一致。
1. 使用 $task-issue 把阶段计划拆解为可执行的任务 Issue；安全范围内的独立 Issue 并发安排。
2. 让 Codex 按 Issue 顺序推进开发；安全范围内可并发推进。
3. 对每个 PR 使用 $review-prs 评审。评审发现的问题自行修复，再复审，直到没有新的 review comments；若 GitHub Actions CI 失败或发生文件冲突，也一并解决，完成后 merge PR。
4. 在获得完整授权、不再逐项询问的前提下，有序重复第 3 步，直到该 phase 的规划任务全部完成。
```

**阶段收尾**

`review-prs` 只对 OPEN 且非 Draft 的 GitHub PR 放行，因此已合并到 `main` 的提交若要做收尾清查，应通过清查 PR 走评审，而不是直接扫 `main`。

```text
phase 1 进入收尾阶段。先执行 git pull，保持本地 main 分支与 remote 一致。
1. 针对 main 上需要清理的问题开一个目标为 main 的清查 PR。代码与文档改动都用 $review-prs 评审。
2. 使用 $task-issue 把新发现的问题拆解为任务 Issue，让 Codex 按 Issue 编码并提交 PR。
3. 对每个 PR 使用 $review-prs 评审。评审发现的问题自行修复，再复审，直到没有新的 review comments；若 GitHub Actions CI 失败或发生文件冲突，也一并解决，完成后 merge PR。
4. 持续有序重复第 3 步，直到清查不再发现新问题，最多循环 50 次。
```

自动发现技能不增加发布、推送、合并或部署权限。遵循当前用户指令，复用有效的既有授权；审查只选一份通用协议，不叠加冲突旧技能。Harness 保留契约批准与执行模式开工条件。按动作的默认判定（含各包目前都没写到的动作）见[授权边界](docs/authorization.md)。

## 结构与维护

每个技能包含 `SKILL.md`、`agents/openai.yaml` 和 `references/`；Task Issue 模板放在 `task-issue/assets/`。仓库另含 `scripts/validate.py`、校验器回归测试、`.github/` 协作模板与 CI，以及 `docs/` 转换依据。

详见[架构](docs/architecture.md)、[来源](docs/provenance.md)、[导入清单](docs/source-manifest.json)及[行为验证](docs/validation.md)。另有两条仓库级口径：[授权边界](docs/authorization.md) 固定十三个包共同继承的按动作下限，并索引每个包自己的授权表述；[知识分层](docs/knowledge-layers.md) 固定「规则 / 经验 / 诊断」的优先级、晋升门禁与退役后的引用核对要求。`tests/test_governance_docs.py` 在这些情况下失败：某个包在授权索引里没有对应行、被索引的原句已不存在、或两份 README 之一不再链接这两个页面。本仓库是这些技能包的维护源，运行时不加载上游资料，也不自动同步上游。导入清单记录每份来源的工作区字节摘要，以及是否与导入输入不同，导入日期不代替历史验证日期。社区文档中英文对照，技能正文与参考资料当前以中文提供。

## 校验

仓库校验需要 Python 3.11 及以上。在克隆根目录执行：

```sh
python -m venv .venv
# 按当前 shell 激活 .venv 后：
python -m pip install -r requirements-dev.txt
python -m pip check
python -m ruff check scripts tests
python -m ruff format --check scripts tests
python -m ruff check --isolated --select E9,F
python scripts/validate.py
python -m unittest discover -s tests -v
python -m scripts.package --output-dir dist
git diff --check origin/main...HEAD                           # 已提交部分
git diff --cached --check                                     # 已暂存
git diff --check                                              # 未暂存
```

Windows 不激活环境时，后续 Python 命令改用 `.venv\Scripts\python.exe`。校验覆盖元数据、按磁盘拼写核对的分发文件与 UI 元数据、围栏、Markdown 链接、未引用文件、机器路径拒绝、显式规则/经验索引锚点以及 README 与 README_CN 的包清单。打包命令为每个技能生成并独立复验 zip，同时写入 `SHA256SUMS`。它不执行技能流程、不验证远端 URL，也不证明 agent 行为。CI 在 Linux、Windows 及 Python 3.11、3.14 组合上运行相同门禁，上传已验证的包，并检查准确的 PR 或推送差异中的空白错误。改动只能通过 PR 进入 `main`，且该 PR 必须通过四个 `validate` 检查与汇总检查 `Archives are byte-identical across the matrix`；`main-protection` ruleset 禁止删除与强推；仓库管理员保留 bypass 角色，用于发布与事故处理。行为变化应复测[离线场景](docs/validation.md)。

## 协作与许可证

请阅读[贡献指南](CONTRIBUTING_CN.md)、[行为准则](CODE_OF_CONDUCT_CN.md)、[安全政策](SECURITY_CN.md)、[支持渠道](SUPPORT_CN.md)、[变更记录](CHANGELOG_CN.md)，各文档均有英文入口。

采用 [Apache-2.0 英文原文](LICENSE)。[中文许可证](LICENSE_CN.md) 是便于阅读的非官方译文，不替代英文原文。分发时保留 [NOTICE](NOTICE) 与[来源归属](docs/provenance.md)。名称与商标归各自权利人所有。
