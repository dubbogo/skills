<!-- SPDX-License-Identifier: Apache-2.0 -->

# 迁移契约、独立规格与差异裁决

迁移同时涉及三种事实：

- Source Oracle：源程序当前实际表现。
- Business Specification：业务期望的正确行为。
- Rust Implementation：迁移后的实际表现。

源程序 Oracle 只能证明“Rust 与源程序一致”，不能证明源程序本身符合业务意图。涉及业务语义的单元必须区分三种规格：

| 规格 | 来源 | 证明什么 | 不能证明什么 |
|---|---|---|---|
| Behavioral Oracle | 冻结的源实现、测试或录制结果 | 迁移前后的可观察行为兼容 | 源实现本身是否正确 |
| Intended Specification | 需求、业务文档、公开契约、经批准的任务描述 | 结果符合真实意图 | 当前源程序是否已经满足它 |
| Independent Invariants | 数学性质、领域约束、独立规则、人工审查结论 | 两种实现可能共同违反的约束 | 所有业务边界都被覆盖 |

在 `DECISIONS.md` 或任务契约中记录每项的来源、快照和批准人。没有可用的独立规格时，写 `NOT_AVAILABLE` 及原因；不要用源语言测试反推一份“业务规格”。只要求兼容性的纯重构可以只依赖 Oracle，但必须声明 `compatibility_only` 并写明范围。

## 迁移输入与输出

迁移输入至少包含：

```text
Source Language + Version
Runtime / Framework / Platform
Source Codebase + Scope
Build & Test Entry Points
Behavioral Oracle
Business Specification / Invariants
Allowed / Forbidden Changes
```

迁移输出至少包含：Rust 实现、验证证据、未支持/阻塞项和交付报告。语言适配器可以改变采集与执行方式，但不能省略这些字段。

## Discrepancy Report

Oracle 与业务规格或独立不变量冲突时，记录差异并停止把该单元判为正确：

| 字段 | 内容 |
|---|---|
| 差异编号 | 稳定 ID，如 `DR1`；`DR` 前缀表示 Discrepancy，与工具所有权的 `D1`/`D2`/`D3` 区分 |
| Oracle 结果 | 输入、实际输出和证据路径 |
| 期望规格 | 规格来源、条款或不变量的快照 |
| 影响 | 受影响输入、调用方、数据或安全边界 |
| 状态 | `OPEN` / `ADJUDICATED` / `WAIVED` |
| 裁决 | 保留源行为、修正源程序、修正规格或拆成独立变更 |
| 授权 | 裁决人和授权记录；Agent 不能自任裁决人 |

规则：

- 未裁决的差异不能通过“Oracle 一致”或“测试全绿”变成 `PASS`。
- 不能为了迎合 Rust 实现修改 Oracle、断言、容差、skip 或业务规格。
- 如果决定保留源程序的已知缺陷，把它记录为有授权的兼容性决定，并单独提出修复；不能把缺陷包装成正确需求。
- 可以自行修复实现错误；不能自行裁决“业务到底要哪一个结果”。

账本中必须用 `execution.performed_by` 声明迁移执行者。`ADJUDICATED` 差异必须同时记录 `decision`、`adjudicated_by` 和 `authorization`；`WAIVED` 差异必须记录 `authorized_by`。裁决人不能是 `execution.performed_by` 声明的执行者，授权记录应能定位到 `DECISIONS.md` 或等价审批来源。

`differential` 检查的 `inputs` 必须绑定 Rust 实现、工具链和固定的 Oracle 快照，不能只写实现路径；Oracle 快照或其比较规则变化时，旧差分结果失效。

模板见 [specification.md](../../templates/specification.md) 与 [discrepancy-report.md](../../templates/discrepancy-report.md)。证据账本字段与结论规则见[证据管理](evidence.md)，交付时按[交付格式](delivery.md)记录规格与差异状态。
