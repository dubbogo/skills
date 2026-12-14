<!-- SPDX-License-Identifier: Apache-2.0 -->

# Go → Rust 适配器

状态：`Planned`。当前没有可执行的迁移适配器；只能做范围、依赖、运行时和风险分析。

## 启用前必须补齐

- 记录 Go 版本、module/`go.mod`、构建标签、目标平台、测试入口和依赖锁。
- 定义 Oracle：`go test`、基准、二进制或服务入口的录制/回放和副作用隔离。
- 定义强制 Rust 路径：CLI、服务、cgo/FFI 或其他入口的加载与身份证据。
- 建立语义矩阵：接口与动态派发、Goroutine、Channel、`select`、`context` 取消、错误包装、`defer`/`panic`/`recover`、GC 和内存模型。
- 定义打包与部署：静态/动态链接、cgo、交叉编译、容器和回滚。

## 当前允许的交付

只能交付范围、依赖图、候选单元、风险清单、Oracle/打包方案和未验证项；不得宣称 Go → Rust 迁移完成。

用户要求实现 Go → Rust 迁移时：说明状态仍是 `Planned`，交付上面这些分析产物，并明确本包不能生成 Go → Rust 的 Rust 实现；是否在不采用本包验证框架的前提下继续由用户决定。
