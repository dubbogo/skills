---
name: best-rust
description: Unified Rust skill for ordinary Rust engineering, review, audit, strict delivery gates, and migration-oriented acceptance. Use for Rust implementation, debugging, architecture, testing, code review, security/unsafe/supply-chain audit, production Rust delivery, or language-to-Rust migration evidence. 适用于普通 Rust 开发、修复、架构、测试、审查、安全审计、生产交付门禁，以及跨语言迁移到 Rust 的证据验收。
license: Apache-2.0
---

<!-- SPDX-License-Identifier: Apache-2.0 -->

# Best Rust

`best-rust` 按 Rust 任务意图路由，并统一工程质量、安全审查、生产交付和迁移验收的冲突处理。

## 先按意图路由

1. **工程 / 实现 / 架构**
   - 读[工程流程](references/engineering.md)。
   - 遵循项目上下文、复现、最小修复、真实验证、报告、经验沉淀。
   - 非简单任务同时读[验证与证据](references/verification.md)，把结论绑定到精确源码与产物快照。
2. **安全 / unsafe / 供应链审计**
   - 读[审计协议](references/audit.md)。
   - 使用 P0–P3 报告契约；工具命中必须经过语义验证才能成为结论。
3. **生产 Rust / JSON stdin-stdout 交付**
   - 读[交付门禁](references/delivery.md)。
   - 仅在用户显式要求严格生产红线时使用。
4. **把其他语言移植 / 重写为 Rust**
   - 先确认目标是一个热点单元、库、CLI、HTTP 服务还是完整独立应用。
   - 声称性能收益前先测量，并计入 bridge 和转换成本。
   - 一次只移植一个单元。记录原始行为、实现 Rust 单元、比较行为、与原始实现对基准，然后才考虑下一单元。
   - bridge 或前置入口只是临时集成证据；完整应用迁移要到公共入口真实加载 Rust 实现、且不回退原实现才算完成。
   - 不用一次成功的 `cargo test` 代替已记录的 parity、差分证据、基准证据和真实入口验证。

跨领域任务遵循每条适用路由，但只有一条主路由：

- 审计 + 实现：先审计，再用工程路由修复。
- 交付审查：用审计路由给出 findings，用工程路由核对正确性；仅在显式要求时应用严格交付路由。
- 迁移 + 审查：使用上面的迁移验收规则；Rust 专属风险审查使用审计路由。

## 统一规则

1. **项目规则优先。** 应用任何本包规则前，先读目标仓库的 `AGENTS.md`、`Cargo.toml`、workspace 布局、测试、工具链和 CI。
2. **不自动 `-D warnings`。** 普通工程在项目未把 warnings 视为错误时，clippy 不加 `-D warnings`；显式生产交付才用严格门禁。
3. **扫描器不下结论。** 正则和工具输出只是线索。每个 finding 都需要源码证据、位置、影响和语义验证。
4. **不允许假绿。** skipped、缺失、失败或被环境阻塞的检查如实报告；跳过的门禁不是通过的门禁。
5. **默认不用 unsafe。** 除非路由明确证成，否则不引入 unsafe。确需使用时隔离边界、用 `SAFETY:` 写明每个不变量，并用最强可用工具验证。
6. **最小外科修改。** 不因当前任务顺手重构、重命名、美化或扩大范围；保留无关本地修改。
7. **审计分级。** 只使用 P0/P1/P2/P3。交付前必须关闭 P0/P1，或取得用户对残留风险的显式授权。
8. **迁移验收。** 已记录 parity、差分证据、基准证据和真实入口验证不能被普通 `cargo test` 或代码 review 替代。
9. **生产红线。** 可恢复失败的生产路径禁止 `unwrap/expect/panic/todo/unimplemented`；unsafe 仅在严格证成、隔离并写明 `SAFETY:` 时使用；结构化错误、干净 stdout 协议以及 fmt/clippy/test 门禁仅适用于显式生产交付路由。
10. **授权边界。** 本包自动发现不授予执行破坏性操作、修改共享资源、推送、合并或发布的权限；这些动作必须由当前用户指令或有效既有授权明确覆盖。
11. **语言。** 默认使用简体中文，保留 Rust 标识符、诊断、命令和协议名的英文；用户使用其他语言时跟随用户。

## 模块映射

来源与改编边界记录在[来源记录](references/provenance.md)。

| 路径 | 用途 |
| --- | --- |
| `references/engineering.md` | Rust 实现、调试、架构和验证流程 |
| `references/verification.md` | 证据绑定、负控、门禁分级和报告纪律 |
| `references/audit.md` | 安全、unsafe、质量和供应链审计协议 |
| `references/delivery.md` | 严格生产和 JSON stdin/stdout 技能交付门禁 |
| `references/provenance.md` | 来源、许可证和排除边界 |
| `agents/openai.yaml` | OpenAI 兼容 agent 声明 |
