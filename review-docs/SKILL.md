---
name: review-docs
description: Use when preparing repository-grounded release notes, changelogs, migration guides, or API documentation that requires source-backed factual verification. 适用于基于实际变更撰写并核查发布、迁移或 API 文档。
license: Apache-2.0
---

<!-- SPDX-License-Identifier: Apache-2.0 -->

# 证据驱动的技术文档

先确认受众、文档类型、目标版本或源码范围，以及用户希望修改现有文档还是创建新文档。根据当前源码、差异、配置、测试结果和权威资料收集证据；区分已观察行为、推断与未知。

## 按交付物取证

- **Changelog / release notes**：核实版本或提交范围，写清用户可见的变化及影响，内部重构不包装成功能。
- **迁移指南**：核对受影响版本、前后配置、必要操作、兼容性与可观察的验证方式；无法确认的步骤明确标注。
- **API 文档**：核对当前入口、参数、默认值、返回值和错误行为，按需要核实调用链和测试。

优先编辑项目的规范文档，保留无关历史。版本、默认值、兼容性和迁移步骤等重要陈述应可追溯到具体证据；没有证据就不写成已确认。附件不可读取时披露缺口，不假称已审阅。

## 起草与核查

按受众解释变化、影响和需要采取的行动。完成草稿后逐项对照证据核查高影响陈述；修改后重新核查受影响陈述。有实际授权且宿主支持时，可由独立核查者只读草稿与证据并报告问题；否则执行自检并如实说明，不能称为独立核查。

文档工作不自动授权修改产品代码、发布、推送或向外部发送内容；用户已明确授权的操作按其范围执行。交付时说明修改、核查依据、未验证事项及影响，不宣称未实际运行的测试或未观察的发布状态。

来源与改编范围见 [provenance](references/provenance.md)。
