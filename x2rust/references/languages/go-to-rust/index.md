<!-- SPDX-License-Identifier: Apache-2.0 -->

# Go → Rust 适配器

状态：`Planned`。当前没有可执行的迁移适配器；只能做范围、依赖、运行时和风险分析。

## 启用前必须补齐

- 记录 Go 版本、module/`go.mod`、构建标签、目标平台、测试入口和依赖锁。
- 定义 Oracle：`go test`、基准、二进制或服务入口的录制/回放和副作用隔离。
- 定义强制 Rust 路径：CLI、服务、cgo/FFI 或其他入口的加载与身份证据。
- 建立语义矩阵：接口与动态派发、Goroutine、Channel、`select`、`context` 取消、错误包装、`defer`/`panic`/`recover`、GC 和内存模型。
- 定义打包与部署：静态/动态链接、cgo、交叉编译、容器和回滚。

## 参考材料

- [Go → Rust 类型与语义映射](type-mapping.md)（改编自 MIT 授权的 `port-to-rust`）：提供类型映射、零值、nil、别名、错误、接口、goroutine、数字、字符串、JSON、标准库映射、cgo 递增迁移与测试等参考。
- [跨语言语义陷阱](../semantic-pitfalls.md)（改编自 MIT 授权的 `port-to-rust`）：提供跨语言通用语义陷阱参考。
- [Rust crate 映射](../crate-mapping.md)（改编自 MIT 授权的 `port-to-rust`）：提供 Go 标准库与框架对应的 Rust crate 候选，仍须逐项目验证。
- [等价性测试](../testing-equivalence.md)（改编自 MIT 授权的 `port-to-rust`）：提供差分测试、golden tests、property tests、fuzzing 与 mutation checks 等方法。
- [语义差距与等价验证](../migration-gap-analysis.md)：提供差距记录、严重性与 Oracle 选择方法。
- [迁移策略评分](../migration-strategy-scoring.md)：提供策略触发条件、评分维度与模块排序方法。
- [分析目录参考](../analysis-catalog.md)：提供类型、错误、异步、依赖的分析模板。

这些参考材料仅用于分析与规划，不改变本适配器的 `Planned` 状态，也不代表已完成 Go → Rust 迁移能力验证。

## 当前允许的交付

只能交付范围、依赖图、候选单元、风险清单、Oracle/打包方案和未验证项；不得宣称 Go → Rust 迁移完成。

用户要求实现 Go → Rust 迁移时：说明状态仍是 `Planned`，交付上面这些分析产物，并明确本包不能生成 Go → Rust 的 Rust 实现；是否在不采用本包验证框架的前提下继续由用户决定。
