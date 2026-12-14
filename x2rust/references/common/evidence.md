<!-- SPDX-License-Identifier: Apache-2.0 -->

# 跨会话状态、证据失效与降级留痕

在已选定迁移工作区的 `{{TASK_DIR}}` 维护三个简洁文件，优先复用任务已有位置，不重复建表：

- `PORT-PLAN.md`：当前目标、批准范围、单元顺序与验收标准。
- `DECISIONS.md`：有实质取舍的决定及依据；至少记录规格来源与批准人、Discrepancy 裁决、Finding 豁免/拒绝和验证降级授权，不记录每次尝试。
- `PORT-STATUS.md`：单元、状态、源/目标提交、构建身份、用例统计、相关测试、性能口径、证据路径和阻塞。

并行任务各自维护独占目录，明确共享接口、锁文件、构建配置和 CI 的协调者；根迁移索引由指定协调者汇总链接，执行者不同时改写一份全局状态。已有文件尚未拆分时先协调归属，不为采用本约定擅自移动或覆盖他人产物。

## 证据账本

每项结果绑定它依赖的输入，至少记录：

| 结果 | 主要依赖 |
|---|---|
| 编译通过 | Rust 源码、Cargo 配置、锁文件、toolchain、feature、target |
| 行为测试通过 | 实现源码、构建产物、测试选择器、断言和运行环境 |
| 差分通过 | Rust 构建、源程序 Oracle、语料、比较规则和指纹 |
| 性能通过 | 构建产物、基准输入、机器、并行度和资源限制 |
| 安全审查通过 | 源码快照、依赖版本、审查范围和审查者 |

任一依赖变化先使相关结果失效；只复用前提未变且已明确记录复用依据的证据。高风险单元在任务产物目录另存 `verification-ledger.json`，作为结论的最小索引而不是第四个全局状态文件：

- [模板](../../assets/verification-ledger.example.json)
- [检查器](../../scripts/check_verification_ledger.py)

从技能包目录运行，账本路径给到目标项目里的实际文件（不要先 `cd` 进技能包再写相对路径）：

```text
python <skill-dir>/scripts/check_verification_ledger.py <path-to-ledger.json>
```

检查器只核对结构、结论和证据之间的一致性，不验证日志内容是否真实，也不替代项目测试。账本中的 `execution`、`snapshot`、`specifications`、`checks`、`controls`、`taint`、`findings` 和 `conclusion` 是最终结论的最小索引；完整日志仍按项目的敏感信息政策保存。`COMPLETE` 还要求 `behavior`、`differential` 和 `execution_path` 三类检查存在且全部 `PASS`/exit 0，并且每类检查都绑定 `snapshot.implementation`；`differential` 还必须绑定 `snapshot.toolchain` 和固定的 `specifications.behavioral_oracle.snapshot`；`execution_path` 另外用于证明真实 Rust 入口与本次构建身份。正负控必须有效；占位符、未裁决差异、taint 或开放 P0/P1 都会阻止 `COMPLETE`。示例模板默认是 `INCOMPLETE`/`NOT_RUN`，不能直接改成 `COMPLETE`。检查器的回归测试属于仓库维护记录，不随技能归档分发。

### 账本字段表

账本只保存最小索引：授权记录、Finding 的影响范围与处理决定、差异的完整讨论都写在 `DECISIONS.md` 或交付报告里，账本只留引用（例如在 `reason`、`scope` 或 `evidence` 里写明"见 DECISIONS.md 第 3 条"）。下表与 `scripts/check_verification_ledger.py` 的常量一一对应，未列出的键一律按校验错误拒绝。

| 对象 | 允许字段 | 必需字段 |
|---|---|---|
| `ledger` | `schema_version`、`unit`、`execution`、`snapshot`、`specifications`、`checks`、`controls`、`taint`、`findings`、`conclusion` | `schema_version`、`unit`、`execution`、`snapshot`、`specifications`、`checks`、`conclusion` |
| `ledger.execution` | `performed_by` | `performed_by` |
| `ledger.snapshot` | `reference`、`implementation`、`diff_sha256`、`toolchain`、`platform` | `reference`、`implementation`、`diff_sha256`、`toolchain`、`platform` |
| `ledger.specifications` | `independence`、`behavioral_oracle`、`intended`、`invariants`、`discrepancies`、`reason` | `independence`、`behavioral_oracle` |
| `ledger.specifications.behavioral_oracle` | `source`、`snapshot` | `source`、`snapshot` |
| `ledger.specifications.intended` | `status`、`source`、`snapshot`、`approved_by`、`reason` | 无固定项（条件见下） |
| `ledger.specifications.invariants[]` | `id`、`source`、`snapshot` | `id`、`source`、`snapshot` |
| `ledger.specifications.discrepancies[]` | `id`、`summary`、`status`、`decision`、`adjudicated_by`、`authorization`、`authorized_by` | `id`、`summary`、`status` |
| `ledger.checks[]` | `id`、`kind`、`command`、`result`、`exit_code`、`inputs`、`evidence` | `id`、`kind`、`command`、`result`、`inputs`、`evidence` |
| `ledger.controls` | `positive`、`negative` | 无 |
| `ledger.controls.positive[]` / `ledger.controls.negative[]` | `id`、`result`、`evidence` | `id`、`result`、`evidence` |
| `ledger.taint[]` | `flag`、`reason`、`scope` | `flag`、`reason`、`scope` |
| `ledger.findings[]` | `id`、`severity`、`status`、`evidence`、`authorization`、`authorized_by` | `id`、`severity`、`status` |

条件要求：`independence` 为 `independent` 时，`intended` 与 `invariants` 至少一项非空；`intended.status` 为 `NOT_AVAILABLE` 时必须写 `reason`，否则必须写 `source`、`snapshot`、`approved_by`；`discrepancies[].status` 为 `ADJUDICATED` 时还要 `decision`、`adjudicated_by`、`authorization`，为 `WAIVED` 时还要 `authorized_by`；`checks[].result` 为 `PASS` 时 `exit_code` 必须是 `0`，为 `FAIL` 时必须是非零退出码，`BLOCKED`/`NOT_RUN` 时必须为空；`findings[].status` 为 `FIXED`、`WAIVED` 或 `REJECTED` 时还要 `evidence`，为 `WAIVED`/`REJECTED` 时还要 `authorization` 与 `authorized_by`；`controls` 在 `COMPLETE` 时正负控都要有。降级授权记录在 `DECISIONS.md`，账本不另设授权字段。

没有独立规格、或本单元只要求行为兼容时，用下面两种账本写法：

- 无独立规格：`specifications.intended` 写成 `{"status": "NOT_AVAILABLE", "reason": "<依据>"}`，并至少给出一条 `specifications.invariants[]`；`independence` 保持 `independent`。
- 只要求行为兼容：`specifications.independence` 写成 `compatibility_only`，并在 `specifications.reason` 写明范围与依据。

账本字段再按以下规则校验：

- `PASS` 必须退出码为 `0`；`FAIL` 必须为非零退出码；`BLOCKED` 与 `NOT_RUN` 的退出码必须为空。结构合法仍不代表证据真实。
- 正控的结果是 `PASS`（正确实现通过）、`FAIL`（正控本身失败）或 `NOT_RUN`；负控的结果是 `FAIL_AS_EXPECTED`（种子 bug 被抓住）、`UNEXPECTED_PASS`（种子 bug 存活）或 `NOT_RUN`。非 `COMPLETE` 账本必须能如实记录失败值——只填 `NOT_RUN` 或删掉条目等于把缺口藏起来；`COMPLETE` 仍要求正控 `PASS`、负控 `FAIL_AS_EXPECTED`。
- `execution.performed_by` 必须声明执行迁移的身份；`ADJUDICATED` 差异必须同时记录 `decision`、`adjudicated_by` 和 `authorization`，且 `adjudicated_by` 不能等于 `execution.performed_by`；`WAIVED` 差异必须记录 `authorized_by`，且同样不能等于 `execution.performed_by`。
- `WAIVED`/`REJECTED` Finding 必须记录 `evidence`、`authorization` 和 `authorized_by`，且 `authorized_by` 不能等于 `execution.performed_by`；`REJECTED` 的 `evidence` 是反证。
- `independence: independent` 时，`specifications.intended.source` 与每条 `specifications.invariants[].source` 都不能等于 `behavioral_oracle.source`，且至少有一条来源与 Oracle 不同（否则整份规格就是 Oracle 自己）；`specifications.intended.approved_by` 不能等于 `execution.performed_by`，执行者不能批准自己写的预期规格。
- 占位符按「未替换的模板形态」判定，仅豁免三类正常值：`<` 的左邻是标识符字符或 `_`（如 `Option<String>`）、`::` 后紧跟一个 Rust 类型表达式（`parser::parse_frame::<Vec<u8>>`，含大写字母或 `::`）、`<` 前有显示名的 git 身份（`Alice <alice@example.com>`）。裸地址 `<reviewer@example.com>` 与小写 `::<value>`（如 `sha256::<digest>`）仍算占位符；`<sha>`、`<command>`、`<migration-executor>` 这类模板占位符照旧会被拦下。
- `checks`、`specifications.invariants`、`specifications.discrepancies`、`findings` 的 ID 分别在各自集合内唯一；`controls` 的 ID 在正负控之间全局唯一。
- 枚举字段、集合字段或嵌套对象形状非法时返回校验错误，不能让检查器抛出未处理异常。
- `schema_version` 必须是整数 `1`；布尔值、浮点数或字符串都不能冒充该版本。
- 账本只接受模板声明的字段；未知顶层或嵌套字段（例如把 `taint` 写成 `verification_taint`）按校验错误拒绝。

## 验证降级留痕

任何降低验证强度的开关或人工决定都要登记到账本的 `taint` 字段（verification taint），包括：

- `--skip-*`、`--allow-*`、`--fast`、`--no-*` 和等价的配置项；
- 缩小测试选择集、跳过安全审查、缩短差分语料或放宽性能口径；
- 用旧快照、旧构建、旧 Oracle 或旧审查结果替代当前证据；
- 环境不支持导致的平台 skip 或未执行项。

即使本次运行没有实际触发某个开关，只要它被启用并可能影响结论，也在账本的 `taint[]` 里记录 `flag`（触发了什么）、`reason`（为什么）和 `scope`（影响哪些检查），并在 `DECISIONS.md` 里留下对应的降级授权记录——账本不另设授权字段。结论只有三种：

- `COMPLETE`：必需检查完成，正负控有效，无未裁决差异、无 taint、无开放 P0/P1。开放的 P2/P3 不阻止 `COMPLETE`，但必须在交付报告里逐条列出。
- `INCOMPLETE`：有缺证据、skip、taint，或存在未关闭的非阻断 Finding（开放的 P2/P3）。
- `BLOCKED`：缺少必要输入、环境、授权或无法确认契约。

快速模式、部分审查和“基本可用”不能写成 `COMPLETE`。

## 快照与交接

在任务已有产物目录下保存每轮检查点证据，使用相同的快照标识串联契约、源码、测试和二进制：

- 源与目标提交；有未提交修改时附相关 staged/unstaged diff、新增文件清单及内容哈希，不能只写 `HEAD`。
- 相关锁文件、feature、构建档位、解释器/工具链、目标平台及实际扩展或 wheel 哈希；用例集与比较规则也记录版本或摘要。
- 命令、退出码、stdout/stderr、断言结果和必要的反证；验证 agent 的反馈指向同一快照。

最终交付前核对相关前提是否变化。Head 变化重查受影响实现和测试；依赖、配置、比较规则或构建产物变化重查相应结论。Base tip 前进不自动要求全量重跑，但旧 Base 对照和旧合并结果不能未经核对冒充当前证据。对未受影响且前提已核实的记录注明复用依据。

交接文件是导航，当前源码、产物与实际运行结果才是状态证据。每次会话只更新本轮受影响项。新会话先检查 Head、相关 diff、锁文件及录制指纹；变化使哪些证据失效，就重跑哪些检查。已验收范围不因交接而不断新增完成条件。
