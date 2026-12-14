# Anneal 架构实现分析


> ⚠️ **证据可复核性声明（2026-12-14 补）**：本篇基于 `tgai521/anneal` 1147 提交完整历史镜像，原本地路径 `/home/alex/test/github/skills/_fetch/anneal-git` 在当前工作区已不存在。因此文中所有 commit hash（如 `0b9461e`/`d785bd9`/`0850478`）、逐文件 diff、R 相似度、提交量统计（319/631/197）等 commit 级结论**当前无法独立复核**；结论可直接对照本地 squash 快照（`D:/test/github/anneal`，单提交 `fa98762`）的部分除外。引用本篇作为权威时请注意此边界。
- **分析对象**：`tgai521/anneal`（Google Anneal 完整开发历史镜像），Lean 4 形式化验证 Rust 程序无 UB 并满足规约
- **数据来源**：git 克隆通路（`git clone --filter=blob:none`，本地仓库 `/home/alex/test/github/skills/_fetch/anneal-git`，3255 文件 / 1147 提交）；核心源码与文档均已落到本地后逐文件 Read 核对
- **分析日期**：2026-12-12
- **结论先行**：Anneal 的架构不是按"业务功能"分层，而是按**可信度（trust tier）分层**——这是它区别于绝大多数软件项目的根本特征。整个代码库被一条机械可执行的信任边界切成两半：`trusted/`（TCB，人工审计、零依赖、禁 unsafe）与 `theory/`（不可信证明逻辑，内核校验、不进 TCB）。用户代码经"捕获 → 声明 → 证明 → 内核检查"四段流水线产出回执（receipt）；任何一层出错只能让验证失败，无法让错误的定理"过关"。代价是捕获器强绑定 rustc 私有 nightly API、回执正确性需组合多工具解释。

---

## 1. 分层职责表

Anneal 的"层"是信任环（Ring），不是传统的表现/业务/数据层。依赖方向被机械约束为单向：`TrustedRing0 < TrustedRing1 < {Tests, Crates} < Tools`，`experimental/` 为隔离叶。

| 目录 / 文件 | 信任环 | 职责 | 关键点与证据 |
|---|---|---|---|
| `trusted/core-verified/src/lib.rs` | Ring-0 | 零依赖可信原语：严格 JSON 解析 / 规范序列化 / 末尾符号链接拒绝读取 | `#![forbid(unsafe_code)]`（:23）；零外部 Cargo 依赖（:17-21 注释）；`O_NOFOLLOW\|O_NONBLOCK`（:11） |
| `trusted/mir-ir/src/lib.rs` | Ring-1 | 编译器无关的 MIR IR，Stage O(raw)/Stage L(ast) 共享 | 仅依赖 core-verified、`forbid(unsafe_code)`（:9-19）；`MAX_ISIZE_BYTES`/`MAX_ALIGN_LOG2` 锚定 Rust/LLVM 限制（:31-50） |
| `trusted/rustc-capture/src/lib.rs` | Ring-1 | 挂钩 `rustc` 私有 API，机械转录 MIR 为 Lean 数据 | `#![feature(rustc_private)]` + 14 个 `rustc_*` crate（:14-31）；明言"Typed capture does not verify a crate"（:9-11） |
| `trusted/cargo-anneal/src/lib.rs` + `verify.rs` | Ring-0 | CLI 与验证主编排，产出 receipt | 模块图（lib.rs:51-81）；`verify.rs` 约 16k 行，`run_inner`(:6486)、receipt 组装(:7608) |
| `trusted/audit/src/lib.rs` | Ring-0 | 仓库信任边界审计（Pass 1 / Pass 2） | 配对 `TrustedBoundary.lean`；导出 `check_cargo_boundary`（:33）；Pass 1 = `trusted/lean`+`theory`+Cargo DAG，Pass 2 = `vendor/lean-miri`+correspondence（:9-17） |
| `trusted/anneal-tcb-verify/src/lib.rs` | Ring-0 | 独立 receipt / lock 校验器 | 零依赖、禁 unsafe（:19-28）；自述非完整 Receipt v3 校验器（:13-17） |
| `trusted/lean/Trusted.lean` | Ring-0 | 可信 Lean 基座伞模块 | `anneal-trust-tier: vetted`（:9-19），仅导入 locked 基础与 `Trusted.*` |
| `trusted/lean/Trusted/MirSemantics/Boundary.lean` | Ring-0 | 顶层验证义务定义 | `CrateTheorem(c) := c.program.scope=.crate ∧ ProgramVerified …`（:298-304） |
| `theory/Anneal/MirWp.lean` | 不可信 | 最弱前置条件（WP）理论与充分性证明 | 单向 import `Trusted`（:12-15）；fuel-bounded WP 与 adequacy（:26-67） |
| `theory/Anneal/Framework.lean` | 不可信 | 包络可靠性理论 | 自称 "Untrusted (0-TCB) proof theory"（:26-50） |
| `theory/Anneal/Core.lean` | 不可信 | 核心理论伞模块 | 聚合 12 个子模块（:9-22） |
| `correspondence/Anneal/MirCorrespondenceProof.lean` | 不可信 | MIR 语义对应证明（对照 lean-miri/MiniRust） | 汇 25 条 v1 定理（:11-32,39-50） |
| `tools/*`（10 个） | 不可信 | 配套工具：spec / scaffold / mir-eval / corpus-scan 等 | `anneal-mir-eval`：`no_std`、禁 unsafe、零 TCB 字节（lib.rs:9-35） |

## 2. 层间结合机制

三条机制把"可信"与"不可信"缝在一起，且都可在 CI 中机械验证：

| 机制 | 类型 | 证据 |
|---|---|---|
| **Ring-0/1 单调依赖格** | 声明 + 机械执行 | 声明在根 `Cargo.toml:11-21`；执行在 `trusted/audit/src/cargo_boundary.rs`：Ring-1 白名单 = `{mir-ir, rustc-capture}`（:619-624），`allows_path_dep` 格（:626-671）明确每个方向允许的边，其余跨边一律拒绝 |
| **`Trusted.*` 声明与 trust-tier 注解** | 声明文件 | `trusted/lean/Trusted.lean:9-19` 伞模块；各模块顶部 `anneal-trust-tier`（如 `Trusted/Framework.lean:9` = `candidate:refinement`）；trusted 侧不含 tactic、以 `@[expose]` 保持 WHNF（`Trusted/Framework.lean:15,22-45`） |
| **statement-origin separation** | 校验钩子 | 顶层定理的每个符号必须来自 `trusted/`、Lean locked 基础、捕获程序或人工审查的规格；`TargetAudit.lean` 以 `TargetOrigin`（foundation/library/source）标记并逐条比对，不匹配即 `fail`（见架构报告 trust 章节与 `docs/how-anneal-earns-trust.md:41-49`） |

`theory/` 与 `trusted/` 的对接是**单向 import**：`theory/Anneal/MirWp.lean:12-15`、`Framework.lean:13-17` 只 import `Trusted.*`，反向不存在。这保证了证明逻辑再复杂也无法篡改定理语句。

## 3. 一次完整数据流：`cargo anneal verify` → receipt

```
Rust crate + 规格
  │  ① cargo-anneal 装载请求(cargo metadata / --request)      verify.rs:6533
  ▼
② 启动捕获子进程(env_clear, 仅 /usr/bin:/bin)              verify.rs:5374
  │  rustc_driver 在 borrow-check + MIR cleanup 后挂钩       capture/driver.rs:16-42
  ▼
③ 产出 Captured.lean(纯数据 Mir.crate) + Proof.lean(证明脚本)
  │                                                        rustc-capture/lean.rs:1715
  ▼
④ 生成 Expected.lean: def claim := Trusted.MirSemantics.<root> (…)
  │                                                        verify.rs:7105-7123
  ▼
⑤ 构造 TargetAuditRequest(捕获/模型/规格 SHA-256 绑定)       verify.rs:7124-7140
  │  theory/ 执行 lowering(Abstracts) + WP + tactics 构造证明
  ▼
⑥ sandbox 内 Lean kernel replay + 精确类型检查 + sorryAx 审计
  │                                                        target.rs:786-800, 1039-1121
  ▼
⑦ 组装 Receipt v3(taint/sandbox/哈希/假设/deferred)          verify.rs:7608-7634
  │  原子落盘 --receipt-out                                  verify.rs:8386-8387
  ▼
receipt（人类可读：已证明 / 已假设 / 未证明）
```

入口链：`main.rs:13-14` → `cli.rs:398-399` `verify::main` → `verify.rs:8438` `execute_single_unit` → `run_inner`(:6486)。第 ⑥ 步的"精确类型检查"要求 replay 结果同时满足 `report.replay && exactType`（`target.rs:786-800`），确保 proof 证明的正是 Expected 里的那个 claim。

## 4. 校验体系（五层守护）

| 层 | 守什么 | 证据 |
|---|---|---|
| ① default-deny 语法 preflight | 两套：仓库侧解析所有 `.lean` 而不 elaborate，禁 `#eval`/`run_tac`/`native_decide`/`implemented_by`/`extern`；规格侧闭合命令白名单 | `trusted/audit/TrustedBoundary.lean:80-90,63-73`；`SpecPreflight.lean:32-40`；`target.rs:425-475` |
| ② axiom / sorry 审计 | 仅允许 `Classical.choice`/`Quot.sound`/`propext`；`sorryAx` 须显式授权 | `toolchain.rs:104-109`；`ndjson_comparator.rs:181-198`；`target.rs:830-848` |
| ③ kernel replay | `trustLevel:=0`、`loadExts:=false` 从序列化 `.olean` 重放；4 核仲裁(paranoid quorum) | `ci/redteam/olean_audit.lean:1117,1204`；`stage.rs:347-361`；`verify.rs:7410-7426` |
| ④ OS 沙箱 | Tier1 bwrap / Tier2 Landlock+seccomp / Unsandboxed(需显式 flag)；seccomp 失败关闭 | `sandbox.rs:124,178-206,338-364`；`verify.rs:7149-7153` |
| ⑤ correspondence 对应证明 | Pass 2 对照 `vendor/lean-miri`，证明 Ref 与 Anneal 语义行为/发散/故障等价 | `Trusted/Correspondence.lean:105-119`；`MirCorrespondenceProof.lean:39-50` |

层次关系：①②在 elaboration 之前/之后拦截不可信构造，③把证明交给独立内核重算，④限制 elaborator 的 OS 能力，⑤保证语义模型本身忠实于参考实现。任一层失败 = 验证失败（fail-closed）。

## 5. 架构评估

**优势**
1. **可独立审计的小 TCB**：`core-verified`、`mir-ir`、`tcb-verify` 零外部依赖且 `forbid(unsafe_code)`（`core-verified/src/lib.rs:9-23`），独立验证者可用裸 `rustc` 编译，避免把 crates.io 传递依赖图拖进 TCB。
2. **边界机器可执行且 fail-closed**：Ring 格与白名单写进代码（`cargo_boundary.rs:619-671`），未列入白名单的 `trusted/*` 默认降为 Ring-0，新 crate 无法悄悄越权；这把"架构约定"变成了"CI 可判定的事实"。

**代价**
1. **捕获器绑定 nightly 私有 API**：`rustc_private` + 14 个 `rustc_*`（`rustc-capture/src/lib.rs:14-31`），rustc 每次升级都可能破坏捕获，必须 pin 编译器与 opsem manifest（`trusted/locks/rustc-opsem-manifest.json`）。
2. **回执正确性需多工具组合**：receipt 同时存在 kernel replay 与 NDJSON comparator 两条路线，NDJSON 路线显式推迟 anti-vacuity lint（`verify.rs:7580-7605`），且 `tcb-verify` 自述非完整校验器（`lib.rs:13-17`）——正确解读一份回执需组合多个工具，扩大误用面。

> 说明：本次深度档为"标准四角度"，未包含代码质量评估与技术栈拆解，故本报告不含圈复杂度/覆盖率等量化指标。如需可另行补出。
