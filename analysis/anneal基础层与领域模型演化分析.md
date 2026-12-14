# Anneal 基础层与领域模型演化分析

> ⚠️ **证据可复核性声明（2026-12-14 补）**：本篇基于 `tgai521/anneal` 1147 提交完整历史镜像，原本地路径 `/home/alex/test/github/skills/_fetch/anneal-git` 在当前工作区已不存在。因此文中所有 commit hash（如 `0b9461e`/`d785bd9`/`0850478`）、逐文件 diff、R 相似度、提交量统计（319/631/197）等 commit 级结论**当前无法独立复核**；结论可直接对照本地 squash 快照（`D:/test/github/anneal`，单提交 `fa98762`）的部分除外。引用本篇作为权威时请注意此边界。
>
> **归档说明**：本篇是 2026-12-12 基于历史镜像的分析，**未**按 12-13 的 squash 快照（`fa98762`）重写——同目录其余当前版报告基于该快照。与本篇同源的 2026-12-12 原始快照保留在 `_prev_2026-12-12/`。

- **分析对象**：`tgai521/anneal`（Google Anneal 完整开发历史镜像）
- **数据来源**：git 克隆通路，本地仓库含完整 `.git`；`git log` / `git show` / `git log --follow` 实跑采集。1147 提交，时间跨度 2026-11-21 → 2026-12-11（20 天）；镜像保留上游 PR 号（如 `#864`）
- **分析日期**：2026-12-12
- **结论先行**：Anneal 在 20 天内经历三个清晰阶段——W1 奠基（单函数验证 + MIR/Lean 地基）、W2 扩张（Profile v2 垂直铺开 + 专用工具族爆发，631 提交为峰值）、W3 收敛（TCB 边界重构成 Ring 格 + 差分/语料测试 + 工具链固化）。最耐人寻味的是一次**隔日反转的决定性重构**：先把 Lean 宿主运行时抽成独立 crate 并立下 Ring-0/1 格（`0b9461e`），次日又整个搬回（`d785bd9`）——但**保留了 Ring 格**。这揭示了该项目的演化逻辑：架构约束一旦被证明有价值就沉淀下来，而物理拆分服从于发布工程现实。领域需求（新 MIR 特性）反复反向驱动基础三层（trusted 语义 → theory 证明 → correspondence 对应）同改，共 47 次。

---

## 1. 完整时间线（按周 / 范式）

| 阶段 | 日期 | 提交量 | 主导前缀 | 范式标签 |
|---|---|---|---|---|
| **P0 奠基期** | 11-21～11-27（W1） | 319 | `[anneal]`134、`[theory]`74、`[ci]`30、`[capture]`12、`[audit]`10 | Alpha 单函数验证 + MIR/Lean 地基 |
| **P1 扩张期** | 11-28～12-04（W2，峰值 11-29 = 172） | 631 | `[anneal]`323、`[theory]`48、`[tests]`22、`[cargo-anneal]`15、`[trusted]`15；新增 `[anneal-mir-eval]`12、`[anneal-spec]`9、`[anneal-lower-cpp]`8 | Profile v2 垂直扩张 + 专用工具族爆发 |
| **P2 收敛期** | 12-05～12-11（W3） | 197 | `[rustc-capture]`33（W1/W2 各仅 1）、`[ci]`16、`[mir]`8、`[differential]`8、`[itree-diff]`8、`[corpus-scan]`5 | 架构重构 + 差分/语料测试 + 工具链固化 |

全局前缀分布：`[anneal]`461、其他 138、`[theory]`134、`[ci]`63、`[rustc-capture]`35、`[tests]`27、`[trusted]`23、`[cargo-anneal]`23、`[audit]`18、`[anneal-mir-eval]`17。

关键锚点提交：
- `bab9fd4` 初始提交；`02d8f56` 单函数验证；`18fd6a4` 固定 Lean checker
- `8b2dddb` / `7a114be` Profile v2 起步；`0850478` ADT 命名与 owned-heap 树
- `0b9461e` 拆分 + Ring 格；`d785bd9` 隔日合回；`07174bd` C++ 降级孵化；`e5fc3ff` 声明 Rust 1.89

## 2. 决定性重构逐文件分析

### 重构一：`0b9461e`（12-08）拆出 Ring-0 宿主 crate
把 11 个 Lean-host 运行时模块 + `build.rs` 从 `trusted/cargo-anneal` 抽到新建 Ring-0 crate `trusted/anneal-lean-host`，零内部依赖、`libc` 受 `cfg(unix)` 门控；`trusted/audit`、`tests/audit` 改为只依赖它。
- `Cargo.toml` diff：把平坦的 `WorkspaceZone::Trusted` 改为分层——`Ring-0 trusted/` 只能依赖 Ring-0；`Ring-1` = `{trusted/mir-ir, trusted/rustc-capture}`，可依赖 Ring-0/1；禁止 Ring-0 → Ring-1；`build.rs` 仅限 Ring-0。
- `ci/checks.toml` 中 `trusted_bundle.rs` 输入路径随之改写。
- **意义**：这是 TCB 从"一个信任区"细化为"两个环"的决定性时刻， mechanized 边界由此诞生。

### 重构二：`d785bd9`（12-09，隔日反转）合回单 crate
`git mv` 把 11 模块 + `build.rs` 全部搬回 `trusted/cargo-anneal`（多数 R100 重命名），**但保留 #864 的 Ring-0/1 格**。
- 动机（提交正文）：双 crate 精确版本 `=ver` 绑定导致 crates.io 非原子发布，`installed-smoke` 需要 vendor-overlay 变通，重复发布机制复杂。
- `lib.rs` diff（:62-126）：`pub use anneal_lean_host::{...}` → `pub mod bundle/core/...`，并把 `inspect`、`unstable` 从 `pub mod` 改为 `mod` / `#[doc(hidden)]`。
- 新增静态双层导入守卫 `enforces_static_two_layer_host_and_audit_cli_import_guard`（`tests/audit`，diff :787），禁止 host 与 audit 导入 CLI / `clap` / `exocrate`。
- **意义**：物理拆分失败，但**逻辑边界保留并强化**——这是判断"什么该沉淀、什么该回滚"的教科书案例。

### 重构三：`0850478`（12-05）语义移动（领域需求驱动）
`trusted/rustc-capture/src/lean.rs`（diff :127/:271）把大型 `def` 改为"每类型一次"的 `abbrev ty_<k> : Trusted.MirAst.MirTy`，解决 61k 行 body / 6.5MB 模块导致的 Lean heartbeat 溢出；`Trusted/MirModel.lean` 新增 `LocalSlot.movedEnumDiscr (variantIdx : Nat)`（diff :63）并在 `MirSemantics/Step` 保留判别式。单提交改 `theory/`37、`correspondence/`10、`tests/`37、`ci/`8 文件，guard 数升至 935。

## 3. 重命名 / 移动对照表

| 提交 | 旧路径 | 新路径 | R 相似度 | 职责变化 |
|---|---|---|---|---|
| `0b9461e` | `trusted/cargo-anneal/{build.rs, src/bundle.rs, src/core/**, src/trusted_bundle.rs…}` | `trusted/anneal-lean-host/…` | R100（部分 R093/096/099） | 运行时宿主抽为可发布 Ring-0 crate |
| `d785bd9` | `trusted/anneal-lean-host/**`（27 项） | `trusted/cargo-anneal/**` | R100（R096–R099） | 合回单 crate，保留 Ring 格 + 双层导入守卫 |
| `07174bd` | `tools/anneal-cpp/**`（cpp-diff/ffi-check/isa-oracle） | `experimental/anneal-cpp/**` | R100（Cargo.toml R071） | 降级孵化，45 天 TTL（`expires_on=2027-01-20`），加 `EXPERIMENT.toml` / `ci.sh` |
| `07174bd` | `trusted/lean/Trusted/CppAst.lean`、`CppSemantics*.lean`（6） | `experimental/anneal-cpp/lean/Trusted/` | R100 | C++ 专用理论移出 TCB / candidate-manifest / cartridges.lock |
| `07174bd` | `theory/Anneal/{CppEquiv, CppEquivCanaries, SafeTwin/*…}`（7） | `experimental/anneal-cpp/lean/Anneal/` | R100 | C++ 专用理论移出核心 bundle |

## 4. 抽象下沉证据（领域需求反向驱动基础层）

一条 MIR 新特性落地时，会**同时**改可信语义、不可信证明、对应证明三层（用 `git log --name-only` 单遍扫描确认三层同改的提交共 47 个）：

| 提交 | 领域需求 | 基础层同步改动 |
|---|---|---|
| `0850478` | movedEnumDiscr / owned-heap tree | `trusted/lean/Trusted/MirModel.lean` + `MirSemantics/Step`；`correspondence/…/{EnumEquiv,RvalueStep,StmtTermStep,InitAndSim}.lean`；`ci/guard_mutation/mir_step.toml` |
| `8b73d98`（12-06） | byte / zeroed / size_of_val / str / cast | trusted + theory + correspondence 三层同改 |
| `4088c98`（12-06） | EffectMaskV2 unwind parity、NonZero v2 | 三层同改 |
| `53dcc9e`（12-10） | FnDef/FnPtr、无指针 union、`AggregateKind::RawPtr` | 三层同改 |
| `9185d52`（12-10） | packed `MirTy.simd`、可移植 SIMD、`Anneal.Simd` | 三层同改 |

这解释了为什么 `trusted/` 与 `theory/` 虽是"可信/不可信"两半，却必须协同演化：语义一变，忠实性证明（correspondence）必须跟上，否则 CI 的 Pass 2 会拒收。

## 5. 演化规律对比表

| 维度 | 早期（W1 / `bab9fd4`） | 现在（HEAD / W3） | 提交证据 |
|---|---|---|---|
| 目录结构 | 仅 `ci/`、`correspondence/`、`crates/`、`docs/`、`skills/`、`theory/`、`trusted/`、`vendor/` | 新增 `tests/`、`tools/`、`experimental/`、`site/`、`.config/` | `b9e757d` incubator 脚手架；`07174bd` |
| TCB 边界 | 平坦 `WorkspaceZone::Trusted` | `TrustedRing0`/`TrustedRing1`，禁 Ring0→Ring1，静态双层导入守卫 | `0b9461e` Cargo.toml；`d785bd9` tests/audit |
| MIR profile | `M_ref` / `ExecutionMachine.step`（`c4a617f`） | Profile v2 ADT/heap/byte codecs、FnPtr、SIMD | `8b2dddb`、`0850478`、`53dcc9e`、`9185d52`、`#902` |
| 验证方式 | 固定 Lean checker + 单函数（`18fd6a4`/`02d8f56`） | unpinned Lean + rustc/Starnix E2E（`2ffcfae`）、Receipt v3 / ExecSeal（`374125d`）、零 TCB Stdlib 证明族（`#702/#774/#780`） | 同上 |
| 工具链 | pinned sysroot + nix flake | `--clear-old` 多工具链（`d95d8fe`）、声明 `rust-version=1.89.0`（`e5fc3ff`） | `d95d8fe`、`e5fc3ff` |
| CI 门禁 | 发布钉住提交（`83e16b9`）、并行化（`0f46610`） | Cargo Ring 边界 + guard mutation（935 guards）+ experimental-size 豁免 | `0b9461e`、`0850478`、`07174bd`、`#845` |
| 测试策略 | Canaries 耦合 runtime umbrella | 解耦（`ed3218d`/`b28d51c`）、profile_v2_* e2e fixtures、弱内存语料 + Miri 筛查（`#1011`） | 同上、`#1011` |

> 注：由于是 20 天内的高强度单体开发（而非跨年级演化），本分析未强行套用"范式革命"式阶段命名，而按实际提交节奏（周）与主题前缀划分，阶段边界以重构提交为准。
