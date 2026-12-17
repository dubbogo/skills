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

- 所有新增参考保持 TypeScript、Go、Java 为 `Planned`：只能用于范围、依赖、风险、候选映射和 Oracle/打包方案分析，不能生成迁移实现或宣称语言支持已经升级。

