<!-- SPDX-License-Identifier: Apache-2.0 -->

# TypeScript → Rust 适配器

状态：`Planned`。当前没有可执行的迁移适配器；只能做范围、依赖、运行时和风险分析，不得按 Python 适配器或其他语言的规则生成实现。

## 启用前必须补齐

- 记录 TypeScript 版本、Node.js 版本、包管理器与 lockfile、`tsconfig`、模块系统、目标平台、测试运行器和构建入口。
- 定义 Oracle：源码运行、测试、录制/回放和副作用隔离方式；明确 Node.js 事件循环、Promise、异步 I/O 和进程退出行为。
- 定义强制 Rust 路径：原生扩展、WASM、CLI 或服务入口的加载方式，以及如何证明本次构建被实际调用。
- 定义打包与安装：`napi-rs`、WASM、独立二进制或其他方案必须经过实际验证，不能只凭名称选择。
- 建立 TypeScript 语义矩阵与回归语料；未列入矩阵的语义按 `Unsupported` 处理。

## 参考材料

- [TypeScript/JavaScript → Rust 类型与语义映射](type-mapping.md)（改编自 MIT 授权的 `port-to-rust`）：提供类型映射、联合类型、结构化类型、类、异常、事件循环、数字与字符串语义、框架映射、napi-rs/WASM 递增迁移与测试等参考。
- [跨语言语义陷阱](../semantic-pitfalls.md)（改编自 MIT 授权的 `port-to-rust`）：提供整数溢出、Unicode、集合排序、错误语义等跨语言注意事项。
- [Rust crate 映射](../crate-mapping.md)（改编自 MIT 授权的 `port-to-rust`）：提供常用标准库、框架与生态 crate 候选，仍须逐项目验证。
- [等价性测试](../testing-equivalence.md)（改编自 MIT 授权的 `port-to-rust`）：提供 golden tests、差分测试、property tests、fuzzing 与 mutation checks 等方法。
- [语义差距与等价验证](../migration-gap-analysis.md)：提供差距记录、严重性与 Oracle 选择方法。
- [迁移策略评分](../migration-strategy-scoring.md)：提供策略触发条件、评分维度与模块排序方法。
- [分析目录参考](../analysis-catalog.md)：提供类型、错误、异步、依赖的分析模板。

这些参考材料仅用于分析与规划，不改变本适配器的 `Planned` 状态，也不代表已完成 TypeScript → Rust 迁移能力验证。

## 语义风险

初始风险清单见 [semantics.md](semantics.md)。TypeScript 与 Python 的运行时差异很大，不能把 Python 语义矩阵替换字段后复用。

## 当前允许的交付

在状态提升为 `Experimental` 之前，只能交付：迁移范围与依赖图、候选单元、风险清单、Oracle/打包方案和未验证项；不得宣称 TypeScript → Rust 迁移完成。

用户要求实现 TypeScript → Rust 迁移时：说明状态仍是 `Planned`，交付上面这些分析产物，并明确本包不能生成 TypeScript → Rust 的 Rust 实现；是否在不采用本包验证框架的前提下继续由用户决定。
