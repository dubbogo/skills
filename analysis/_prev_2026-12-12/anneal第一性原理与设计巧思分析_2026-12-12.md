# Anneal 第一性原理与设计巧思分析


> ⚠️ **证据可复核性声明（2026-12-14 补）**：本篇基于 `tgai521/anneal` 1147 提交完整历史镜像，原本地路径 `/home/alex/test/github/skills/_fetch/anneal-git` 在当前工作区已不存在。因此文中所有 commit hash（如 `0b9461e`/`d785bd9`/`0850478`）、逐文件 diff、R 相似度、提交量统计（319/631/197）等 commit 级结论**当前无法独立复核**；结论可直接对照本地 squash 快照（`D:/test/github/anneal`，单提交 `fa98762`）的部分除外。引用本篇作为权威时请注意此边界。
- **分析对象**：`tgai521/anneal`（Google Anneal 完整开发历史镜像）
- **数据来源**：git 克隆通路；先读 `PRINCIPLES.md`、`META_PRINCIPLES.md`、`THREAT_MODEL.md`、`docs/how-anneal-earns-trust.md`、`docs/trust-model.md`、`docs/red-teaming.md`、`docs/trust/elaborator-containment-design.md`、`docs/mir-correspondence-strategy.md` 建立框架，再逐文件 Read 核对代码证据
- **分析日期**：2026-12-12
- **结论先行**：Anneal 的设计哲学不是"让证明器更聪明"，而是把**不可信自动化严格关进笼子**——让它无法影响定理的含义、无法篡改 TCB 记录。根本问题是：不可靠的证明自动化（含 reward-hacking 的 AI 写的证明与规范）如何为安全关键 Rust 代码建立"无 UB 且符合意图"的可信断言，且"错误绿灯"必须比"没有检查"更不可能出现。由此推出三条不可再分的基本事实， mandate 了 11 项覆盖三层的设计巧思。代价是：共享错误盲区仍存、执行环境是显式假设、语义覆盖狭窄。

---

## 一、第一性原理

### 根本问题（一句话）
不可靠的证明自动化如何为安全关键 Rust 代码建立"无 UB 且满足意图"的可信断言，且让**错误绿灯比无检查更不可能出现**（`docs/how-anneal-earns-trust.md:16-21`）。

### 三条基本事实

| # | 基本事实 | 它推翻的表面答案 | 证据 |
|---|---|---|---|
| **F1（本体论）** | UB 使**整条执行**语义未定义：优化器可在触发指令之前就破坏行为，故"UB 前窗口内可证有用性质"不成立 | 推翻"可以局部证明无 UB 前的性质" | `PRINCIPLES.md:27-29,93-99` |
| **F2（工程论）** | Lean 内核只保证"证明项证明了所述定理"；定理语句是否等于 rustc 所编译、语义是否匹配真实 Rust、规范是否符合意图——全在链条之外 | 推翻"Lean 内核通过 = 全链路可信" | `docs/how-anneal-earns-trust.md:51-86` |
| **F3（认知论）** | 自动工具原则上无法区分"合理收窄规范"与"agent 弱化规范骗过验证" | 推翻"自动 vacuity/sat 检查可防 reward hacking" | `THREAT_MODEL.md:228-252`；`META_PRINCIPLES.md:23-47` |

### 基本事实 → 必然设计

- **F1 → UB-freedom 永远在线，且 `unsupported` 与 `undefined` 同为失败结局**：模型无法表达的构造一律拒绝，绝不降级为通过。证据：`docs/mir-correspondence-strategy.md:93-101`；`trusted/rustc-capture/src/capture/driver.rs:1343-1361`（`Failure::unsupported`）。
- **F2 → 语句来源隔离 + 双模型对应 + 外部内核重放**：证明过程无需被信任，只需约束定理语句的来源与语义锚点。证据：`docs/how-anneal-earns-trust.md:41-49`；`trusted/correspondence/Trusted/Correspondence.lean:105-119`。
- **F3 → 人类审查收敛到"两个表面"（规格 + TCB 审计日志），其余证明与实现体可安全忽略**：证据：`META_PRINCIPLES.md:42-47`；`THREAT_MODEL.md:110-117,326-330`。

### 代价与边界（诚实直面）

1. **共享错误盲区**：对应证明只能发现两个模型之间的差异；若参考模型 `M_ref` 本身抄错、或边界定义错，两模型一致仍会通过，只能靠人工 upfront 审计兜底（`docs/mir-correspondence-strategy.md:273-279`）。
2. **执行环境是显式假设**：无沙箱的用户态工具无法防御被攻陷的主机；构建期 `build.rs`、宏注入在威胁模型之外（`THREAT_MODEL.md:157-172,139-144`）。
3. **语义覆盖狭窄**：`rustc` 隐式副作用、I/O、内联汇编、并发等落到 `unsupported`；Profile v2 暴露 `DisclosedGap`（`docs/mir-correspondence-strategy.md:552-559,753-764`）。

---

## 二、设计巧思（11 项 / 覆盖 3 层）

### L1 语义与信任基础层

| # | 巧思 | 文件:行号 | 核心代码 / 事实 | 为什么必然 |
|---|---|---|---|---|
| ① | **语义锚定（双模型对应）** | `trusted/correspondence/Trusted/Correspondence.lean:105-119` | `def CorrespondenceClaim : Prop := ∀ (p q), WellFormed p q → RefWellFormed (encodeProg p) q ∧ (∀ out, Behavior p q out ↔ RefBehavior …) ∧ (Diverges … ↔ RefDiverges …)` | **F2**：把 MIR 语义的任何变化变成必须内核证明的义务，让 AI 优化无法偷删 UB 检查 |
| ② | **声明/实现解耦 + 语句来源隔离** | `trusted/audit/TrustedBoundary/Types.lean:279-281`；`TargetAudit.lean:406,534,546-553` | `inductive TargetOrigin where \| foundation \| library \| source (role)`；`storedRoleMap … != some expectedOrigin → fail` | **F2**：保证顶层定理每个符号来自 trusted/基础/捕获/规格，theory 证明无法改名或遮蔽定理 |
| ③ | **fail-closed（捕获端默认失败）** | `trusted/rustc-capture/src/capture/driver.rs:1343-1361` | `return Err(Failure::unsupported("proc-macro or macro-only crate is unsupported"))` 等连续分支 | **F1**：模型外构造一律拒绝，绝不 fail open |
| ④ | **fail-closed（preflight default-deny）** | `docs/trust/elaborator-containment-design.md:527-535`；`trusted/audit/SpecPreflight.lean:32-40` | 闭合命令白名单 `{declaration, namespace, section, …}` + 纯 tactic 白名单，新增类别按构造关闭 | **F3**：规范保持声明式，作者审查时不可被宏混淆 |

### L2 审计与不可否认层

| # | 巧思 | 文件:行号 | 核心代码 / 事实 | 为什么必然 |
|---|---|---|---|---|
| ⑤ | **历史不可抹除（TCB 审计日志）** | `trusted/cargo-anneal/src/output.rs:866-878,1164-1178` | `BASELINE_STAGE0_ASSUMPTIONS` 仅三条；其余假设作为"非可掩盖 `! CAVEAT` 行"渲染；`narrowing_assumptions` 逐条展开 | **F3**：任何 waiver / 假设必须上表面且不可静默折叠，移除即被审查发现 |
| ⑥ | **优雅降级 + taint 标记** | `docs/alpha.md:670-688` | `--allow-unsandboxed-elaboration` → `tainted_crate_verified`，flag 即使未触发也污染回执 | **F3**：降级必须自证，防止 CI 误配的 flag 潜伏到首次 `sorry` 才暴露 |
| ⑦ | **摘要比对（pin digest）** | `vendor/lean-miri/UPSTREAM_PIN.json:3-8`；`vendor/minirust/UPSTREAM_PIN.json:3-10` | 固定 commit + `tarball_sha256` + 逐文件 SHA-256；`trusted/locks/verdict-locks.sha256` | **F2**：外部锚点先固定再被证明引用，防止"引用上游"被偷换为自制语义 |
| ⑧ | **重放隔离（独立内核重放）** | `ci/redteam/olean_audit.lean:1117,1204` | `importModules … (trustLevel := 0) (plugins := #[]) (loadExts := false)` + `Kernel.Environment.replay` | **F2**：编译期扩展回调不执行，从序列化 `.olean` 重放证明，堵住 elaborator 污染 |

### L3 执行与对抗验证层

| # | 巧思 | 文件:行号 | 核心代码 / 事实 | 为什么必然 |
|---|---|---|---|---|
| ⑨ | **独立内核交叉验证** | `trusted/cargo-anneal/src/ndjson_comparator.rs:56-59,2581-2592` | 导出 proof 为 NDJSON 交 `con-ron --verified` 与 `nanoda_bin` 重放；`!sorry_used && !kernels_passed.any(con-ron) → Err` | **F2**：防御 Lean 内核实现本身的 bug，要求外部内核通过才接受 |
| ⑩ | **沙箱隔离** | `trusted/cargo-anneal/src/sandbox.rs:124,1540-1543,3186-3188` | `enum SandboxMode { RequireBwrap, PreferBwrapOrLandlock, Unsandboxed }`；`SECCOMP_RET_ERRNO \| EPERM`；`--unshare-all --unshare-user --disable-userns` | **F3**：OS 层结构性强隔离，无沙箱即 `tool_failed` 或显式 taint，杜绝静默降级 |
| ⑪ | **变异测试 + 红队 + 单调依赖边界** | `ci/check_guard_mutation.py:29-36`；`docs/red-teaming.md:69-82`；`trusted/audit/src/cargo_boundary.rs:1342-1365` | "disables only that guard … exits 0 only if 100% guards killed"；快照 SHA-256 + inode/mode/link/mtime，篡改即 `ATTACKER_WON`；`trusted/rustc-capture missing from workspace.members → Err` | **F2/F3**：主动杀死"死守卫"；用完整性证据替代自证；单向依赖确保可信代码不反向依赖不可信代码 |

### 巧思 → 基本事实映射

| 基本事实 | 承载巧思 |
|---|---|
| **F1** UB 不可局部化 | ① 语义锚定、③ 捕获默认失败、④ preflight 白名单 |
| **F2** 内核 ≠ 全链路可信 | ① 对应证明、② 语句来源隔离、⑦ pin digest、⑧ 独立内核重放、⑨ 交叉验证、⑪ 变异/红队 |
| **F3** 规范判断需人审 | ② 声明解耦、④ 声明式规范、⑤ TCB 日志不可抹除、⑥ taint、⑩ 沙箱、⑪ 单调边界 |

**结论**：三条基本事实把"可信"重新定义为"**结构上不可能作弊，或作弊必然留痕**"——Anneal 的全部巧思都是这条定义的工程展开。它承认自动化不可信，于是把自动化能做的事（找证明）与不能信的事（定义定理含义、记录假设）彻底分离，把人类有限的审查注意力压缩到规格与 TCB 日志两处。这是对整个形式化验证工具链"信任经济学"的一次重新设计。
