<!-- SPDX-License-Identifier: Apache-2.0 -->

# 外部 Agent 工作流近期改进对本仓库技能的可借鉴性

调查日期：2026-12-16。对比对象是本仓库 `main`（`343e6e8`）与维护者指定的本地外部工作流仓库 `main` 快照 `b2f1647f3`。本文只评估方法与协议，不把该运行时产品功能当成可安装技能。

## 结论概览

该外部项目近几周的大部分改动属于产品运行时（看板、消息/工单触发、浏览器面板、服务端性能与权限模型），不适合直接搬进本仓库。可吸收的是少数已经稳定的方法层契约：

| 优先级 | 可借鉴能力 | 最适合落点 | 建议 |
|---|---|---|---|
| P1 | 当前 Head 的复审收据与 Finding 逐条处置账本 | `review-prs` / `task-issue` | 吸收方法，新增可执行检查器前先做小规模原型 |
| P1 | 项目初始化契约：先读现状、提议默认值、提议/批准分离、失败可降级 | `task-issue` | 可直接改编成分析/交接阶段规则 |
| P1 | “阻断前先穷尽授权路径”的阻塞判定 | `task-issue`、仓库级授权文档 | 可直接改写为共享规则 |
| P2 | 领域 Review Spec 格式：Required/Recommended/Optional、Scope、证据与豁免 | `review-prs` 项目资料与经验层 | 作为模板吸收，不复制目标架构专属 SQL/asyncio 规则 |
| P2 | 跨供应商独立 Review 的隔离证据约束 | `cross-debate`、`web-ai-review` | 增补“只给快照+契约、禁止工作树/转录”的表述 |
| P3 | 计划步骤的用户可读格式与恢复/失败语义 | `task-issue` 检查点资料 | 只吸收描述格式，不引入宿主 Tasks/Journal 依赖 |

## 详细评估

### 1. PR Review Loop：当前 Head 收据与处置账本

外部审查循环 skill 要求复审不能只看“绿色”或最新总结，而要：

- 以 PR 当前 `head_sha` 固定快照；
- 汇总历史 comments、reviews、inline comments，避免旧关注点因新总结而消失；
- 每条 feedback 有唯一 key，并记录 `addressed` / `invalid` / `not_needed` 与理由；
- push 后旧证据失效，必须在 exact Head 上重新取证据；
- 使用有界轮次（默认 3 轮）并在未收敛时明确报告 partial outcome。

本仓库 `review-prs` §8 已有 Head 变更、same-tree 判定、复审止损和 Resolve 约束；`task-issue` 已有快照、版本与检查点状态机。缺口是“逐条 Finding 处置账本 + 当前 Head 完整性收据”这一层。外部实现与其专用 workflow artifact 强耦合，不能直接复制；值得吸收的是账本字段、fingerprint、失效规则和“coverage proof 不是 correctness proof”的原则。

### 2. 项目初始化：提议、批准与团队角色的边界

外部项目初始化 skill 的可移植价值不在其平台工具，而在流程：

- 先读取 README、贡献指南、AGENTS/CLAUDE 等已有约束；
- 用少量问题给出推荐默认值，允许用户只说“可以”；
- 项目指令全文由 agent 起草，但必须走显式提案/批准，不能自行生效；
- 初始团队按最小角色设计，后续改 reviewer、router 或退役角色仍归人；
- 工具缺失或拒绝时降级记录，而不是绕过权限。

这与 `task-issue` 的契约批准分离高度兼容，可作为分析者和交接角色的增量规则：起草建议、批准归人、拒绝时记录已做/未做与下一步。

### 3. 阻塞判定：先穷尽授权与可逆路径

外部 workflow skill 把“什么时候能问人/标失败”写成硬门槛：只有缺少必需事实/工件/访问、不可逆外部效果分叉、或明确策略要求人类审批时才阻塞；否则应选择可逆默认、继续独立步骤、记录假设。它还要求阻塞报告包含已尝试的查找/恢复、证据和精确所需输入。

本仓库授权页已固定“授权取交集、发现不扩权”，但没有同强度的“阻塞前必须穷尽授权内路径”规则。适合放到 `task-issue` 执行/检查点资料或仓库级授权文档，并保留现有更严格的授权边界；不能允许以“合理默认”绕开未授权写入。

### 4. 领域 Review Spec 模板

外部项目近期的数据库与事件循环指南采用统一 Review Spec 结构：

- 每条规则标注 Required / Recommended / Optional；
- 明确 Scope：只审 PR 新增/变更路径，历史问题只按受限方式提及；
- 明确证据要求、豁免条件和清除 blocker 的验收方式；
- Optional 遗留问题限制在一张表、一条非阻断评论中，避免扩散。

这套格式比具体规则更可移植。可为 `review-prs` 增加一个领域规则模板（安全、资源、事件循环、数据库、迁移等），项目资料仍按 owner/repo 加载；不应把面向外部自身架构的 SQL/asyncio 细节当作通用规则。

### 5. 独立 Review 与辩论的隔离细节

外部 cross-review 与 debate skill 强化了两点本仓库可复用的边界：

- reviewer 只拿 immutable diff snapshot 和 acceptance contract；不给实现者工作树、转录或上下文；
- 修复必须回到同一实现会话/分支上下文，而 reviewer 只报告、不编辑；不同供应商或账号不自动证明独立模型家族。

`cross-debate` 已有独立性、失败降级和数据边界；`web-ai-review` 已要求本地对 exact head 仲裁。可增补的是“快照路径 + 契约”的最小输入规范，以及修复回合与审查回合的上下文隔离表述。

### 6. 计划步骤的人类可读格式

外部 workflow 要求每个步骤写成 Inputs / What it does / Outputs / Details，输出即“done”的可观察标准。这与本仓库验收矩阵兼容，可让 `task-issue` 的切片检查点更直接引用：每步写明输入来源、操作、可观察输出和精确命令。不要引入其 Tasks tab、Journal 或 trigger 依赖。

## 不建议现在复制

- **专用 workflow 收据机制**：依赖目标仓库部署特定 workflow、trusted artifact 和 bot 身份，不能作为通用 skill 的成功门禁。
- **平台看板、Reviewer routing、消息/工单 automation**：运行时/权限平台功能，不是指导性技能。
- **ETag/REST 性能优化**：对调用方有价值，但本仓库是 instruction/script 包，没有常驻 GitHub 轮询器。
- **数据库与事件循环具体规则**：外部架构专属；只应抽模板，不应整文迁移。
- **浏览器/桌面 UI 能力**：宿主能力差异大，`web-ai-review` 已保留能力探测与降级边界。

## 许可与来源边界

外部本地仓库根 `LICENSE` 是 Apache-2.0。若后续逐字复制代码或文档，需要按本仓库规则登记来源、commit/blob/SHA、适配范围和 NOTICE。若只吸收方法并改写，也应在对应包 `references/provenance.md` 增加一条“方法来源与改编范围”，避免来源记录断链。

需要说明的不确定项：`docs/source-manifest.json` 2026-12-07 条目写的是 `Maintainer-supplied Apache-2.0 workflow skills at commit 17706987250137edb9762b38bbe742305020bb92`，有提交定位信息但未记录仓库身份/名称；本调查在其当前历史中未找到该条目列出的三个 Git blob，因此不能确认那次导入来源就是该外部仓库。这不影响上述建议，但未来若登记该来源，应使用新的来源条目和当前快照 SHA。
