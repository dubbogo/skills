<!-- SPDX-License-Identifier: Apache-2.0 -->
<!-- x2rust 分层索引；来源与改编范围见 provenance.md。 -->

# x2rust 参考索引

`x2rust` 按“通用迁移框架 + 语言适配器 + 可选技术栈专档”组织。先读[语言注册表](languages/registry.md)确认支持状态，再按当前阶段加载 common 与对应 adapter；不要用 Python 规则替代其他语言的语义。

## 通用迁移框架

| 主题 | 位置 |
|---|---|
| 任务参数、阶段与权限 | [common/setup.md](common/setup.md) |
| 目标、边界与当前事实基线 | [common/baseline.md](common/baseline.md) |
| 工具所有权、候选与迁移计划 | [common/planning.md](common/planning.md) |
| 正确性、Oracle 与执行边界 | [common/correctness.md](common/correctness.md) |
| 迁移单元实施循环 | [common/implementation.md](common/implementation.md) |
| 差分、Golden、正负控与覆盖口径 | [common/verification.md](common/verification.md) |
| 独立业务规格、迁移契约与差异裁决 | [common/migration-contract.md](common/migration-contract.md) |
| 安全边界与 path-to-surface 审查 | [common/security-audit.md](common/security-audit.md) |
| 跨会话状态、证据失效与降级留痕 | [common/evidence.md](common/evidence.md) |
| 门禁与完成标准 | [common/gates.md](common/gates.md) |
| 统计口径与汇报纪律 | [common/reporting.md](common/reporting.md) |
| 交付格式、Finding 与边界审计 | [common/delivery.md](common/delivery.md) |
| 任务授权、快照与检查点 | [common/task-contract.md](common/task-contract.md) |
| 通用短提示词 | [common/daily.md](common/daily.md) |

## 语言适配器

| 源语言 | 状态 | 入口 |
|---|---|---|
| Python | Adapt | [python-to-rust/index.md](languages/python-to-rust/index.md) |
| TypeScript | Planned | [typescript-to-rust/index.md](languages/typescript-to-rust/index.md) |
| Go | Planned | [go-to-rust/index.md](languages/go-to-rust/index.md) |
| Java | Planned | [java-to-rust/index.md](languages/java-to-rust/index.md) |

Python 适配器下的规划、语义、Oracle、打包和短提示词分别见 [planning.md](languages/python-to-rust/planning.md)、[semantics.md](languages/python-to-rust/semantics.md)、[oracle.md](languages/python-to-rust/oracle.md)、[packaging.md](languages/python-to-rust/packaging.md) 和 [daily.md](languages/python-to-rust/daily.md)。

TypeScript 适配器的初始语义风险见 [semantics.md](languages/typescript-to-rust/semantics.md)。Planned 语言共享参考包括 [分析目录](languages/analysis-catalog.md)、[语义差距与等价验证](languages/migration-gap-analysis.md)、[迁移策略评分](languages/migration-strategy-scoring.md)、[跨语言语义陷阱](languages/semantic-pitfalls.md)、[crate 映射](languages/crate-mapping.md) 和 [等价性测试](languages/testing-equivalence.md)。

## 技术栈专档

| 场景 | 位置 |
|---|---|
| FastAPI / SQLAlchemy → axum / sqlx 的逐接口迁移 | [profiles/python-web-service/index.md](profiles/python-web-service/index.md) |

专档只在源语言、框架和目标栈匹配且用户已批准逐接口迁移时加载，优先级见专档索引。

## 模板

| 模板 | 用途 |
|---|---|
| [migration-plan.md](../templates/migration-plan.md) | 迁移范围、单元顺序与验收矩阵 |
| [specification.md](../templates/specification.md) | Oracle、Intended Specification 与不变量 |
| [discrepancy-report.md](../templates/discrepancy-report.md) | 源行为与业务规格冲突的裁决记录 |
| [delivery-report.md](../templates/delivery-report.md) | 单元交付、证据、Finding 与边界审计 |

## 来源

包内来源、改编边界与许可见 [provenance.md](provenance.md)；Python Web Service Profile 的额外来源见其 [provenance.md](profiles/python-web-service/provenance.md)。
