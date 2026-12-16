<!-- SPDX-License-Identifier: Apache-2.0 -->

# Rust 审计协议

## 范围

写明被审计代码、排除的生成或 vendored 路径、workspace 上下文、edition、工具链、依赖、unsafe 面、异步运行时、目标平台和公共入口。范围声明是报告的一部分。

## 证据

按请求维度运行最强可用检查：

- 格式与 lint：`cargo fmt --check`、`cargo clippy`。
- 构建与测试：`cargo check`、`cargo test`。
- 依赖通告：安装了 `cargo audit` 时使用。
- 许可、禁用依赖与重复：配置了 `cargo deny` 和 `cargo tree` 时使用。
- unsafe 行为：适用且可用时使用 Miri。

机器输出是线索，不是 finding。每个候选问题都要通过读数据流、控制流、所有权、不变量、调用方义务和失败模式来确认。

## 分级

- **P0**：直接可利用或必然 undefined behavior，例如命令注入、凭证暴露、无效 `unsafe impl Send/Sync`、panic 穿越 FFI 边界。
- **P1**：高条件风险，例如未检查的外部长度、弱内存序、executor 阻塞、不可信反序列化、路径穿越。
- **P2**：条件或结构性风险，例如外部输入触发 panic、无界分配、吞错、非直接可利用的已知依赖通告。
- **P3**：可维护性、文档、API 清晰度或性能问题。

不发明自定义等级或 CWE。映射不确定时省略 CWE。

## 报告

每个 finding 包含等级、精确 `path:line` 或显式片段说明、问题与影响、源码证据、最小修复方向；unsafe finding 另写不变量归属。

外部输入到达敏感操作时，从入口完整追踪解码、授权、路径或查询构造，直到敏感操作。检查路径穿越、SQL / Shell / 模板注入、认证与授权边界、taint 传播、Unicode 和编码规范化、上传处理、资源限制、FFI 与 unsafe 边界。

区分事实、推断和观点。结论中列出未执行检查、跳过工具、环境阻塞和剩余风险。

证据绑定、负控、门禁分级和跳过检查报告遵循[验证与证据](verification.md)。
