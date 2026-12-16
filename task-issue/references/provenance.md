<!-- SPDX-License-Identifier: Apache-2.0 -->
<!-- Modified for the 2026-11-26 skill adaptation; this file records transformation scope. -->

# 来源与导入边界

本包由维护者提供的需求与任务交接工作资料整理而成，导入日期为 2026-11-26。本次转换采用提供时的工作区内容，并未修改输入材料。导入日期不是历史规则的实际验证日期。

| 输入材料 | 原始字节 SHA-256 | 导入身份 |
|---|---|---|
| task-handoff workflow materials | `e8f4291a4bfd0a7a4c7add7c0f35821a9a42cf9ea30eb57a49b231b23e3b9fd1` | 输入材料摘要 |

转换：提炼技能入口，按原章节和风险索引拆分，保留原稳定规则 ID；将个人机器路径示例参数化，补足包内导航与许可证。输入材料中的外部链接不要求安装所提及的全部工具，也不将历史结论当作当前事实。新入口与本包参考资料构成本版本的维护源，不自动追随输入工作区。

原文第三节的完整 Issue 模板单独放入 assets；规划、编码与验证分别加载。原文对任务系统的描述保留固定提交来源，不表示本包依赖该系统。

## 2026-12-01 追加

启用前检查清单的验收矩阵覆盖项增加"重复提交与唯一性约束"和"触及授权面时的越权样本"，缺口识别自核对本地专家包 `veteran-software-engineer` 1.0.0 的测试用例七分类（该包 `plugin.json` 无 license，仅作缺口信号，未复制其文本）。越权样本在本包内自含核对口径：改 ID 访问他人资源的请求应被归属校验拒绝，普通角色请求管理接口应不可达；与 `review-prs` 质量矩阵的安全准入口径保持一致。

## 2026-12-07 追加

`coding.md` 的并行执行者终止与文件接管规则参考维护者提供的上游编码工作流材料（Apache-2.0，提交 `17706987250137edb9762b38bbe742305020bb92`，Git blob `63b6d609cd981c0528e80a8e08c549db05f8e9eb`，原始字节 SHA-256 `61a17176ec728480a5511e1ccc07d5e325d5fdf0bc81dd7ccb4663f0e5b475af`）；来源仓库不随本仓库分发。

## 2026-12-16 Omnigent 方法增补

按维护者要求，从本地 Omnigent 仓库 Apache-2.0 快照 `b2f1647f3` 吸收两项方法：`resources/skills/setup-project/SKILL.md` 的“先读现状、提议默认、提案与批准分离、失败降级记录”，以及 `resources/skills/workflow/SKILL.md` 的“阻塞前穷尽授权内路径、可逆默认、阻塞证据”。未复制 Factory tool、mandate/team 权限模型、Tasks/Journal/workflow runtime 或其英文文本；新增条文并入本包契约批准、检查点 HOLD 与授权交集规则。来源方法未经本仓库执行验证。
