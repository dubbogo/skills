<!-- SPDX-License-Identifier: Apache-2.0 -->

## Python 适配器短提示词

> 在 `{{REPO}}` 按当前仓库规范执行 Python → Rust 迁移。目标模式为 `{{MODE}}`，阶段为 `{{PHASE}}`，单元为 `{{UNIT}}`，已批准范围为 `{{APPROVED_SCOPE}}`。
> 先核实 Python 版本、解释器、依赖锁、测试入口和 Rust workspace；固定迁移前 Python Oracle，记录源码指纹与语料。
> 保持原断言强度，在强制 Rust 的 Python 入口执行同一行为测试；证明实际加载本次扩展/二进制，fallback 全绿不算验收。
> 按 [Python 语义矩阵](semantics.md) 核对数值、Unicode、容器、异常、副作用和持久化；按 [打包规则](packaging.md) 验证干净环境 wheel、公开入口和回滚。
> 业务语义单元同时记录 Intended Specification 与 Discrepancy；未裁决差异、负控缺口或降级开关使结论保持 `INCOMPLETE`/`BLOCKED`。
