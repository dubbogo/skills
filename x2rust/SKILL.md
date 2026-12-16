---
name: x2rust
description: Use when migrating Python code to Rust, including FastAPI / SQLAlchemy to axum / sqlx, or when profiling, planning, reviewing or delivering a Rust migration unit. TypeScript, Go and Java are analysis-only (Planned). 适用于把 Python 代码迁移到 Rust，并对 Rust 迁移单元做分析、规划、验证与交付；TypeScript、Go、Java 只做范围、依赖与风险分析，不生成迁移实现；一般 Rust 编码不适用。
license: Apache-2.0
---

<!-- SPDX-License-Identifier: Apache-2.0 -->

# 多语言到 Rust 迁移工具集

`x2rust` 由共享迁移框架、语言适配器和可选技术栈专档组成。通用层负责任务拆分、规格、验证、证据和交付；语言适配器负责源语言的语义、Oracle、运行时和打包；专档只在目标技术栈匹配时加载。

支持状态必须按[语言注册表](references/languages/registry.md)读取，不能因为目录存在就假定某种语言已完整支持。`Planned` 语言只做范围与风险分析；`Experimental`/`Partial` 语言只在声明范围内实施；未支持语义明确记为 `Unsupported`，不猜测性生成 Rust。

## 选当前阶段

- 识别源语言与版本：读[语言注册表](references/languages/registry.md)，确认源语言、版本、运行时、框架、构建和测试入口。无法确定时先检查 manifest、lockfile、源码与用户指令；仍无法确定再询问。
- 分析选型：读[任务参数](references/common/setup.md)、[项目边界](references/common/baseline.md)、[通用规划](references/common/planning.md)和对应语言适配器。交付有负载依据的候选与计划，首次模糊请求不擅自迁整库。
- 实施或恢复：核对批准单元与已有授权；读[正确性](references/common/correctness.md)、[单元循环](references/common/implementation.md)、[验证与差分](references/common/verification.md)、[门禁](references/common/gates.md)、[证据](references/common/evidence.md)和语言适配器的 Oracle/语义/打包文档。只展开本单元适用项。
- 跨会话接手：读[证据与状态](references/common/evidence.md)，核对源语言运行时、实际源码、录制语料、构建和二进制身份。未改变的既定工具组合与授权无需重批。
- 报告：采用[统计纪律](references/common/reporting.md)与[交付格式](references/common/delivery.md)。完整导航见[索引](references/index.md)。

## 语言路由

| 源语言 | 当前状态 | 适配入口 |
|---|---|---|
| Python | Adapt（现有能力） | [Python → Rust](references/languages/python-to-rust/index.md) |
| TypeScript | Planned | [TypeScript → Rust](references/languages/typescript-to-rust/index.md) |
| Go | Planned | [Go → Rust](references/languages/go-to-rust/index.md) |
| Java | Planned | [Java → Rust](references/languages/java-to-rust/index.md) |

Python 的 FastAPI / SQLAlchemy → axum / sqlx 任务，在匹配专档条件时加读 [Python Web Service Profile](references/profiles/python-web-service/index.md)。专档服从本文件与通用证据/门禁，不扩大写库、部署或发布权限。

迁移输入必须记录：源语言与版本、运行时/框架、代码范围、构建与测试入口、业务规格、Oracle、允许/禁止范围。迁移输出必须包含 Rust 实现、验证证据和交付报告；不同语言可以用不同技术手段，但不能各自重写通用验收体系。

## 必须守住的迁移判据

按阶段速查：选型与规划重点看 1、2、3、8；实施单元看 6、8；验证与证据看 4、5、7、9、10；交付前看 11。全部判据对每个迁移都适用，速查只帮助定位当前阶段要核对的条目。

1. 核实目标仓库规则、源语言支持范围、manifest、lockfile、toolchain、运行时和 CI；本包中的历史路径或工具能力不是当前事实。按项目实际边界选择 Rust workspace，不因迁移改变无关服务、工具链或公共接口。
2. 默认按性能驱动模式逐单元推进。只有明确要求完整 Rust 应用时，才以完整产品入口脱离源运行时作为目标；“非热点”不能取消完整应用的必需功能。
3. 分别固定主流程所有者、产码路线、行为验收工具和主计时器；语言适配器提供候选工具，项目与单元风险决定选择。一个单元只允许一个主工具管理桥接、录制和入口替换，避免多工具覆盖同一 shim、语料或路由。
4. **三类证据缺一不可**：保持断言强度的行为测试；固定源程序 Oracle 的无损差分；真实入口加载本次 Rust 构建的身份与后端证据。语言适配器必须说明如何强制 Rust、如何证明没有回退；源语言 fallback 全绿不算 Rust 验收。
5. 工具 gate 通过不代替真实调用、安装与产品验收。开发环境构建成功后，还要按适配器要求安装产物并从公开入口验证后端、成功和相关失败路径。目标平台未运行、静默 skip、零用例如实记录。
6. 等价移植核对返回类型、异常、Unicode、数值、排序、状态、副作用和持久化身份；语言特有语义按适配器的语义矩阵核对。既有缺陷另行提出，不能悄悄混成行为修复；golden 编码与比较规则不得丢失语义或靠通配掩盖差异。
7. 同负载、构建档位和资源下测量，计入桥接、转换与分配；分清并行收益和语言收益。性能阈值提前确定，未达到时可建议保留原实现或调整批量边界。
8. **规格独立，Oracle 不是业务真理**：源程序 Oracle 只证明兼容，不证明原实现符合意图。涉及业务语义的单元必须有独立于源实现的 Intended Specification 或独立不变量；两者冲突时按[迁移契约](references/common/migration-contract.md)生成 Discrepancy Report，记录冲突、影响和裁决人，不自行选边。没有独立规格时记录 `NOT_AVAILABLE` 及依据。只要求行为兼容的纯重构可声明 `compatibility_only` 并写明范围。
9. **防自证与负控**：行为测试、差分比较器、真实入口和门禁本身都要有反证。关键比较器至少有一个故意错误实现必须失败；正控通过、负控失败才算测试有效。`N/M` 只描述已验证的客户端行为，不是代码覆盖率。
10. **证据失效与降级留痕**：每项 PASS 绑定它依赖的源程序、规范、构建、语料、比较规则、运行时和环境；任一依赖变化先使旧结论失效。启用 skip、allow、快速模式或缩小审查范围时登记到账本的 `taint` 字段（verification taint），结论只能是 `INCOMPLETE` 或 `BLOCKED`，不能写成完整验收。
11. **Finding 闭环与交付边界**：P0/P1 未关闭不得交付；`WAIVED`/`REJECTED` 需要授权和证据，授权人不能是 `execution.performed_by`，Agent 不能自行降级。交付前独立核对迁移范围、入口、FFI、回退路径和门禁是否被削弱；安全边界按[按需审查](references/common/security-audit.md)执行。

## 不支持与实验能力

- `Planned` 语言没有可执行的迁移适配器；只能做范围、风险和依赖分析，不得按其他语言的语义猜测实现。
- 用户要求把 `Planned` 语言（TypeScript、Go、Java）实现为 Rust 时：说明该语言当前只有范围与风险分析、没有可执行适配器，并给出能交付的分析产物（范围、依赖图、候选单元、风险清单、Oracle 与打包方案、未验证项）；是否在不采用本包验证框架的前提下继续实施由用户决定，不得自行降级后宣称已迁移，也不得借用 Python 适配器的语义当作结论。
- `Experimental`/`Partial` 语言必须在适配器中列出已支持语法、语义、运行时、版本和测试证据；未列出的输入按 `Unsupported` 处理并停止，不静默降级。
- 新增语言或扩大支持范围属于适配器变更：需要规范、Oracle、语料、测试、打包、安全边界和注册表状态同步更新，不能只改文档标题。

## 权限与组合使用

用户已授权具体单元时继续本地实施和验证。新服务边界、持久化兼容性、默认路由或外部发布范围的实质变化才需要补充决策。录制与 shadow 可能重复副作用，先选择隔离夹具或已批准的重置机制。

本包已收录[任务契约与证据方法](references/common/task-contract.md)，单独安装可用。若任务明确采用 task-issue，核对原批准记录、固定契约和执行模式；所需独立反馈缺失时不能自降级。迁移过程中借用验证方法不自动开启 PR 评论或经验账本写入。

普通调试在当前范围内自主推进；正式纠偏轮次与失败命令次数分别统计。结论绑定最终源码、语料、配置与产物，区分代码正确性、证据完整性、默认入口接入和发布状态。

来源与各层改编边界见[来源记录](references/provenance.md)。
