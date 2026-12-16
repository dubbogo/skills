<!-- SPDX-License-Identifier: Apache-2.0 -->

# 生产 Rust 交付门禁

仅在用户显式要求生产级红线或独立 WorkBuddy 风格 Rust 技能时应用本门禁。

## 结构

- 库逻辑与薄二进制入口分离。
- 业务逻辑不依赖进程 I/O，从而不启动进程也可测试。
- 错误建模为结构化 enum；保留因果上下文和稳定机器可读错误码。
- 在边界验证输入，并在可行处让非法状态不可表示。

## 运行时

- JSON stdin/stdout 技能把 stdout 留给协议响应，诊断走 stderr。
- 不记录秘密或原始不可信 payload。
- 限制分配、队列、请求大小和执行时间。
- 定义启动、请求、取消、超时和关停行为。

## 红线

- 生产代码不得对可恢复失败使用 `unwrap`、`expect`、`panic!`、`todo!`、`unimplemented!`。
- 优先零 unsafe。确实需要 unsafe 时隔离边界，并用 `SAFETY:` 写明每个不变量。
- 处理每个 `Result`；不静默丢弃 must-use 值。
- 文档化公共 API，包括错误行为和必要示例。

## 门禁

交付前运行：

```sh
cargo fmt --all -- --check
cargo clippy --all-targets -- -D warnings
cargo test
```

逐处审读 panic 倾向或 unsafe 构造，包括藏在字符串和注释中的出现。测试可以使用断言和故意 panic，但生产路径必须返回类型化错误。

该门禁只证明机器可检查属性。还要核验真实公共入口、协议响应、成功路径和代表性失败路径。

关键协议和行为检查至少运行一个负控，证明代表性的错误响应、状态、排序或错误码会失败。见[验证与证据](verification.md)。
