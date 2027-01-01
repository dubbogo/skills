---
name: skill-authoring
description: Use when creating, revising, debugging, or evaluating an agent skill and its discovery behavior. 触发词：编写技能、修改 skill、技能评估、技能没有触发、skill authoring、skill evaluation、skill doctor。只使用现成技能完成普通编码任务时不自动启用。
license: Apache-2.0
---

<!-- SPDX-License-Identifier: Apache-2.0 -->

# 证据驱动的技能编写与评估

先明确目标用户、任务边界、触发与负向场景、宿主能力和交付形式。技能描述负责选择，`SKILL.md` 保留核心不变量，按需资料放在 references；不要把每次任务都变成完整评估项目。

创建或修改技能前必须建立可重复的 baseline：记录当前版本、输入、预期选择或行为、实际结果和失败签名。没有 baseline 时只能提出假设，不能声称修改带来了改善。

## 最小闭环

1. 从真实需求或已观察失败提取少量高信号用例，覆盖正触发、负触发、部分资料、工具缺失和停止条件。
2. 在修改前运行同一组用例，区分未选择、错误选择、部分读取、规则误解、执行偏离和宿主能力缺失。
3. 只修改能够解释失败的描述、入口或参考路由，保持包内相对链接和独立分发，不引入作者机器路径或隐含的 sibling skill。
4. 修改后重复相同用例，再做必要的压力与边界测试。保留未变输入和判定标准，不用更容易的新用例替代旧失败。
5. 分别报告选择正确性、流程遵守、最终任务结果、延迟与成本。结构校验通过不等于行为改善。

评估方法、真实会话证据和隐私边界见 [评估参考](references/evaluation.md)。

## 完成标准

- 每项修改都能追溯到 baseline 中的具体失败或明确的新需求。
- 正负用例均有结果，失败控制仍能检出原问题；不能只给修改后的成功示例。
- 实测自动发现时记录宿主、技能版本、原始 prompt 和实际选择；未实测时明确写成静态契约或离线模拟。
- 默认只读分析，不直接覆盖已安装技能。修改源包、安装、同步、上传会话材料或发布报告分别需要对应授权。

来源与适用范围见 [provenance](references/provenance.md)。
