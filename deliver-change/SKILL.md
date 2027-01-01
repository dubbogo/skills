---
name: deliver-change
description: Use when delivering a scoped repository task to an explicit local, PR, merge, or verified-production endpoint. 触发词：交付变更、提交并开 PR、合并这个 PR、发布并验证、deliver change、create PR、merge、verified production。仅做局部编辑、只读审查或单独部署时不自动启用。
license: Apache-2.0
---

<!-- SPDX-License-Identifier: Apache-2.0 -->

# 按终点交付变更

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

1. 读取仓库指令和部署契约，固定 base、候选范围与验收矩阵；检查工作区、submodule、staged、unstaged 和未跟踪内容，保留他人修改。
2. 在获批的隔离上下文实现并运行与风险匹配的检查。提交前审查实际 outgoing diff，不能只审 staged 而漏掉将一并交付的未跟踪文件，也不能把无关修改带入提交。
3. 每个外部动作前重新读取精确 Head、Base 和授权范围。响应中断或结果未知时先查询平台收据，不盲目重复 commit、push、merge 或 deploy。
4. Head 改变后，受影响的测试、评审、CI 和合并证据失效并重建；旧 Head 的绿色结果不能迁移给新 Head。
5. 冲突、恢复和 durable handoff 按 [交付参考](references/delivery.md) 执行。未达到终点时区分已完成阶段、阻塞和未授权动作。

## 交付记录

收尾分别报告：请求终点与实际到达终点、候选或集成 SHA、包含及排除的修改、验证命令与结果、外部收据、仍未运行的验收。未提交的 `local` 交付用 base SHA 加完整未提交快照标识，不能把原 HEAD 写成新变更的 delivery SHA。`local` 不写成已提交，`PR` 不写成已合并，merge 收据不写成生产行为已验证。

来源与适用范围见 [provenance](references/provenance.md)。
