<!-- SPDX-License-Identifier: Apache-2.0 -->
<!-- Modified for the 2026-11-26 skill adaptation; this file records transformation scope. -->

# 来源与导入边界

本包最初由维护者提供的 Python-to-Rust 迁移工作资料整理而成，导入日期为 2026-11-26；2026-12-13 按维护者的 x2rust 决策重构为“通用迁移框架 + 语言适配器 + 可选技术栈专档”。原始输入材料的字节摘要记录在 `docs/source-manifest.json` 的 `working_tree_sha256` 字段，同条目的 `adapted_from_input` 只标记内容是否经过改编；导入日期不是历史规则的实际验证日期。

| 输入材料 | 原始字节 SHA-256 | 导入身份 |
|---|---|---|
| migration workflow materials | `e12f83b4eefd52fd9d4ae97041eca781eabd0eb951384b84df7aed50f7728d73` | 输入材料摘要 |

原始转换保留原稳定规则 ID，将个人机器路径参数化，并补足包内导航与许可证。输入材料中的外部链接不要求安装所提及的全部工具，也不将历史结论当作当前事实。

## 2026-12-13 x2rust 分层重构

- 原 `py2rust` 的 Python 迁移流程、Python 语义、Oracle、PyO3/wheel 打包和 Web 服务专档保留在 Python 适配器与 `profiles/python-web-service` 中；没有为了通用化删除既有 Python 经验。
- 通用层拆到 `references/common/`：任务参数、基线、规划、正确性、实施、验证、迁移契约、安全审查、证据、门禁、统计、交付和任务契约。原 `verification-integrity.md` 的 V1–V8 内容分别并入迁移契约、验证、证据、安全和交付文档。
- 语言注册表记录 Python 为 `Adapt`，TypeScript、Go、Java 为 `Planned`；后三者只有分析与风险入口，没有可执行适配器。状态提升规则见 [语言注册表](languages/registry.md)。
- 新增 `templates/` 作为迁移计划、规格、差异报告和交付报告的最小模板；模板不替代项目自己的产物。
- 包名、目录、frontmatter 和调用名改为 `x2rust`；历史 CHANGELOG、来源归属和旧包关系保留。

## 2026-12-13 可信证据方法增补

本次增补参考维护者提供的 Anneal 综合评估报告，吸收规格独立、Discrepancy Report、防自证与负控、证据失效、验证降级留痕、Finding 生命周期、交付边界审计和安全边界按需加载的方法论。相关规则见[迁移契约](common/migration-contract.md)、[验证](common/verification.md)、[证据](common/evidence.md)、[安全](common/security-audit.md)和[交付](common/delivery.md)。

边界：

- 不引入 Anneal 作为依赖，不复制其 Lean/MIR、Receipt Schema、CI workflow 或证明代码。
- 不新增形式化证明义务，也不把差分测试、负控或边界审计称为“已证明”。
- 本增补属于工程方法整理，未使用 Anneal 源码或文档原文替代本包表述。
- 本次重构未执行 TypeScript/Go/Java 的真实迁移、目标项目构建、外部服务调用或 live agent 验收。

## 2026-12-16 Planned 语言参考扩展

- 从 MIT 授权的 `port-to-rust` c5fc3cd 导入并改编 TypeScript/JavaScript、Go、Java 的类型与语义映射，另导入跨语言语义陷阱、crate 映射和等价性测试参考。内容只作为 Planned 语言分析与规划输入，不提升语言状态；Python 适配器仍以原有 `python-to-rust` 文档为准。MIT 许可证文本位于 `licenses/MIT-port-to-rust.txt`。
- 从 Apache-2.0 授权的 `JavaRustTrans` b795455 导入 Java 算法翻译规则 JSON，并新增失败类别检索参考。未复制其数据集、检索实现或评测代码；规则只用于差距分析与测试设计。Apache-2.0 许可证文本位于 `licenses/Apache-2.0-java2rust.txt`。
- 从 MIT 授权的 `legacy-code-migration-agent-skill` 99b59b3 吸收语义差距记录、Oracle 选择、策略评分与风险递增排序的方法论，重写为本包的 Planned 语言参考；不包含其 COBOL/Fortran 表或项目专属输出格式。MIT 许可证文本位于 `licenses/MIT-legacy-code-migration-agent-skill.txt`。
- `codebase-rewriter` f2e9b89 没有可复制的许可证。仅参考其类型、错误、异步与依赖分析的结构思路；本包新增的 `analysis-catalog.md` 为重写内容，不复制其模板原文或示例代码。
- 所有新增参考保持 TypeScript、Go、Java 为 `Planned`：只能用于范围、依赖、风险、候选映射和 Oracle/打包方案分析，不能生成迁移实现或宣称语言支持已经升级。

许可证文本：[MIT-port-to-rust.txt](../licenses/MIT-port-to-rust.txt)、[Apache-2.0-java2rust.txt](../licenses/Apache-2.0-java2rust.txt)、[MIT-legacy-code-migration-agent-skill.txt](../licenses/MIT-legacy-code-migration-agent-skill.txt)。
