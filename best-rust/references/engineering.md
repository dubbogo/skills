<!-- SPDX-License-Identifier: Apache-2.0 -->

# Rust 工程流程

## 上下文

修改 Rust 仓库前，先读仓库指令（例如 `AGENTS.md`、`CONTRIBUTING.md`）、workspace 布局、`Cargo.toml`、lockfile、工具链文件、目标平台、feature 和 CI 配置；再读受影响 crate、模块、测试和当前工作区状态。

记录会影响行为、兼容性、持久化或验证的假设。源码无法消除歧义时，只有在不同答案会造成实质差异才提问。

## 诊断

- 用精确 package、target、feature 集、工具链、环境和命令复现失败。
- 先读第一个编译或运行时错误；后续错误常是级联噪音。
- 区分确定性缺陷、竞态、时间或网络依赖、资源泄漏和脆弱断言。
- 性能任务先建立可复现 baseline；没有 baseline 就不做性能优化结论。

## 实现

- 用最小外科修改修复根因。
- 保留无关编辑、格式化、测试和公共行为。
- 优先复用既有抽象和依赖；添加依赖前说明为什么标准库或既有依赖不能解决。
- 遇到所有权或生命周期错误，不把 `clone`、`Arc`、`Box::leak`、`unwrap`、`unsafe` 或新依赖作为第一反应。
- 设计决策中保持公共 API、协议、存储、CLI 和 feature 兼容。

## 验证

先窄后宽，只有取得证据才扩大：

```sh
cargo fmt --all -- --check
cargo check -p <package> --all-targets
cargo test -p <package>
```

只有项目已把 warnings 视为错误，或任务显式引入该门禁时，才运行 `cargo clippy -p <package> --all-targets -- -D warnings`。workspace 影响扩大后，运行 workspace check、tests 和必要的 feature / target 矩阵。

默认不用 `--all-features`：feature 可能互斥或平台特定。记录已选和未测组合。

报告真实命令与结果。缺工具、跳过检查和平台不支持都不是通过。

非简单任务按[验证与证据](verification.md)绑定源码与产物快照，并核对关键测试确实能区分正确与错误行为。
