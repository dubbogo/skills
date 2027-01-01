---
name: deliver-change
description: Use when a scoped repository task needs delivery to an explicit local, PR, merge, or verified-production endpoint after or across other engineering skills; it routes stages to the owning skill and only coordinates delivery evidence, scope, conflicts and handoff. 触发词：交付变更、交付到指定终点、deliver change、create PR、merge、verified production。需求分析、Issue 处理、代码实现和 PR 审查分别由 task-issue、对应工程 Skill、review-prs 等专业 Skill 负责；仅做局部编辑、只读审查或单独部署时不自动启用。
license: Apache-2.0
---

<!-- SPDX-License-Identifier: Apache-2.0 -->

# 按终点交付变更

本 Skill 只负责阶段路由与交付终点，不重新定义需求分析、代码实现、测试设计或 PR 审查规则。识别任务所处阶段，把专业工作交给对应的现有 Skill，并维护交付终点、精确 revision、工作区保留、冲突恢复和跨会话交接。

## 阶段路由

只做路由，不复制被路由 Skill 的规则；目标 Skill 未安装时按仓库规则和用户授权执行，并报告覆盖缺口。

| 当前阶段 | 交给 | 本 Skill 不重做的事 |
|---|---|---|
| 需求澄清、Issue 契约、规格追溯 | `task-issue` | 不重新做需求分析或 Issue 发布 |
| 代码实现与验证 | 对应语言的工程 Skill（如 `best-rust`、`x2rust`）以及 `add-tests`、`debug-system`、`review-security` | 不重写实现、测试、调试或安全审查方法 |
| PR 审查、复审与合并结论 | `review-prs`（AI 辅助评审按其规则路由到 `web-ai-review`） | 不定义 Finding 分级、评论通道或合并条件 |
| Skill 或 MCP 工具本身的设计与评估 | `skill-authoring`、`mcp-builder` | 不重写技能评估或 MCP 契约规则 |
| 交付终点（local / PR / merge / verified-production） | 本 Skill | 只执行已授权交付动作并记录证据 |

先确认 owning repository、目标分支、交付终点、验收条件和排除项。终点只能是 `local`、`PR`、`merge`、`verified-production`；未说明时先澄清，不把“处理后续”解释成一串写操作。

自动发现不授予 commit、push、merge、rebase、deploy 或清理权限。用户点名的终点只覆盖到达该终点所需且已明确授权的动作；各动作仍受仓库规则、平台限制和更窄指令约束。

## 终点就是停止条件

| 终点 | 必须取得的结果 | 到达后不得继续 |
|---|---|---|
| `local` | 范围内修改与相关验证 | 不提交、不推送、不开 PR |
| `PR` | 已回读 Base/Head 的 PR 及其当前检查状态 | 不合并、不发布、不部署 |
| `merge` | 合并收据与集成后的精确 revision | 不部署、不宣称生产已验证 |
| `verified-production` | 部署产物身份与变更相关的运行行为证据 | 不扩大发布范围或追加升级 |

绿色检查、 reviewer 建议或“已经准备好了”都不把终点向后推进。会触发部署的 push、merge、tag 或 release 同时属于生产动作，执行前必须已有覆盖该触发动作的授权和恢复准备。

## 执行

1. 先按阶段路由判断当前工作属于哪个 Skill：未完成需求契约、实现验证或 PR 审查时，把该阶段交回对应 Skill，本 Skill 不重复执行其流程；阶段完成后只承接交付终点。
2. 读取仓库指令和部署契约，固定 base、候选范围与验收矩阵；检查工作区、submodule、staged、unstaged 和未跟踪内容，保留他人修改。
3. 对已完成或当前范围内的改动，在获批的隔离上下文运行与风险匹配的检查；提交前审查实际 outgoing diff，不能只审 staged 而漏掉将一并交付的未跟踪文件，也不能把无关修改带入提交。
4. 每个外部动作前重新读取精确 Head、Base 和授权范围。响应中断或结果未知时先查询平台收据，不盲目重复 commit、push、merge 或 deploy。
5. Head 改变后，受影响的测试、评审、CI 和合并证据失效并重建；旧 Head 的绿色结果不能迁移给新 Head。
6. 合并条件与评审结论按 `review-prs` §9 核对（未安装时按仓库规则与平台状态）；本 Skill 只在用户已授权该终点时执行合并并回读 receipt，不改写评审结论。
7. 冲突、恢复和 durable handoff 按 [交付参考](references/delivery.md) 执行。未达到终点时区分已完成阶段、阻塞和未授权动作。

## 交付记录

收尾分别报告：请求终点与实际到达终点、候选或集成 SHA、包含及排除的修改、验证命令与结果、外部收据、仍未运行的验收。未提交的 `local` 交付用 base SHA 加完整未提交快照标识，不能把原 HEAD 写成新变更的 delivery SHA。`local` 不写成已提交，`PR` 不写成已合并，merge 收据不写成生产行为已验证。

来源与适用范围见 [provenance](references/provenance.md)。
