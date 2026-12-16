# Anneal 架构实现分析

- **分析对象**：[google/anneal](https://github.com/google/anneal)@`fa98762460690f7f73f59539f0b3488c94dcabbe`（Fuchsia Authors / Google Anneal，Rust 形式化验证器：程序 + 规格 + 证明 → Receipt）
- **数据来源**：本地文件系统直读（Read/Bash 实际读取文件，未运行 cargo build/test/clippy；未覆盖 `vendor/lean-miri`、`vendor/minirust` 内部实现细节与 `experimental/anneal-cpp` 细节——两者仅确认存在与角色，属实）
- **分析日期**：2026-12-13
- **结论先行**：Anneal 把"分层"做成**信任格（trust lattice）**而非功能分层：workspace 根 `Cargo.toml` 注释声明 Ring-0/Ring-1 TCB 模型，`trusted/audit/src/cargo_boundary.rs` 中的 `check_cargo_boundary`（约 2000 行）用纯 Rust 解析全部成员 `Cargo.toml` 的 path 依赖并按 `WorkspaceZone::allows_path_dep` 机械拒绝越界边，fail-closed（未列入白名单的 `trusted/*` 一律按 Ring-0 处理）。验证主线是六阶段流水线：Stage → Capture（调用 `anneal-rustc-capture` 独立二进制转录 MIR）→ Toolchain（哈希钉扎 Lean 工具链与锁文件）→ SpecPreflight → Elaborate（Lean 精化）→ Audit（内核重放 + NDJSON 比对器出裁决，Lean 进程不产生 verdict），最终产出 Receipt Schema v3 JSON。守护体系至少 8 层，从 `#![forbid(unsafe_code)]`/零依赖到 CI 的 tripwire、redteam、契约 lockstep、verdict-lock 全覆盖。最可迁移的资产是 `ci/tripwire_checker`、`ci/redteam`、`ci/checks.toml`+`engine/`、`ci/contracts`+`schemas` 契约 lockstep 机制与 `skills/` 六个纯 Markdown 流程 skill。

---

## 1. 总体架构

```mermaid
flowchart TB
    subgraph R0["Ring-0 TCB (trusted/)"]
        CV[core-verified<br/>零依赖可信原语]
        CA[cargo-anneal<br/>CLI + 验证编排]
        AUD[audit / anneal-audit<br/>仓库审计 + 环边界检查]
        TCBV[anneal-tcb-verify<br/>独立 receipt 校验器]
    end
    subgraph R1["Ring-1 TCB (trusted/)"]
        CAP[rustc-capture<br/>rustc MIR 机械转录]
        MIR[mir-ir<br/>编译器无关 MIR IR]
    end
    subgraph UNTRUST["不可信（内核校验）"]
        LEAN["trusted/lean/Trusted.<br/>语义模型+义务定义"]
        THEORY["theory/<br/>WP/框架证明理论"]
        CORR["correspondence/<br/>MIR↔参考语义对应证明"]
        VENDOR["vendor/lean-miri<br/>参考操作语义 M_ref"]
    end
    TOOLS["tools/ 9 个工具<br/>（exclude，不进 TCB）"]
    CI["ci/ 守护体系<br/>tripwire/redteam/contracts/engine"]
    USER[用户 crate + Spec.lean + Proof.lean]
    RECEIPT[Receipt Schema v3 JSON]

    USER --> CA
    CA -->|子进程 env_clear| CAP
    CAP -->|Mir.lean + Proof.lean| LEAN
    CA -->|staging + 沙箱| LEAN
    CA --> RECEIPT
    AUD -->|check_cargo_boundary| CA
    LEAN <-- 单向 import --> THEORY
    CORR --> VENDOR
    CI -.->|Pass1/Pass2 审计| AUD
    TOOLS -.->|path 依赖| CV
```

纯文本缩进版：

```
用户 crate + Spec.lean + Proof.lean
└── cargo-anneal (trusted/cargo-anneal, Ring-0)
    ├── [1/6] Stage：staging 输入与请求解析（verify.rs）
    ├── [2/6] Capture：子进程调用 anneal-rustc-capture（trusted/rustc-capture, Ring-1）
    │         └── rustc_driver 私有 API → Mir.lean/Proof.lean（零语义归一化）
    ├── [3/6] Toolchain：哈希钉扎 Lean 工具链 / foundation / sysroot 锁
    ├── [4/6] SpecPreflight：规格预检（trusted/audit/SpecPreflight.lean）
    ├── [5/6] Elaborate：Lean 模块精化（run_parallel_dag，toolchain.rs）
    ├── [6/6] Audit：内核重放 + NDJSON 比对器 → 裁决（无 Lean 进程出 verdict）
    └── Receipt Schema v3 JSON（verify.rs 组装）
仓库审计（trusted/audit / anneal-audit）
├── Pass 1：trusted/lean + theory + Cargo DAG 包含 + root-manifest.sha256
├── Pass 2：vendor/lean-miri + trusted/correspondence + correspondence/
└── check_cargo_boundary：环格机械强制（cargo_boundary.rs）
CI 守护体系（ci/）：tripwire / redteam / contracts / schemas / engine / 60+ 检查器
不可信证明侧：trusted/lean（语义模型）← 单向 import ← theory/、correspondence/、vendor/
```

## 2. 分层职责表

### 2.1 trusted/（6 个 workspace Rust crate + 3 个非 crate 资产）

| 目录 / 文件 | 信任环 | 职责 | 关键点（实际读取证据） |
|---|---|---|---|
| `trusted/core-verified/src/lib.rs` | Ring-0 | 零外部依赖可信原语：严格 RFC 8259 JSON 解析/规范化、末段 symlink 拒绝的 regular-file 读取 | `#![forbid(unsafe_code)]`（lib.rs:23）；注释明言零 crates.io 依赖是为了独立验证器可直接 `rustc` 编译（lib.rs:11-21） |
| `trusted/cargo-anneal/src/lib.rs` + `verify.rs` | Ring-0 | CLI 与验证主编排（`cargo anneal verify/inspect/init/shard-plan/skill/setup`）；产出 Receipt v3 | 子命令枚举 `Command`（cli.rs:74-113）；六阶段 `VerifyPhase`（output.rs:421-456）；receipt JSON 组装（verify.rs:7608-7642）；`RECEIPT_SCHEMA_VERSION: u32 = 3`（verify.rs:73） |
| `trusted/audit/src/`（anneal-audit） | Ring-0 | 仓库信任边界审计：Cargo 边界、olean 环境、root-manifest、Pass 1/Pass 2 | `lib.rs:9-17` 文档：Pass 1 = `trusted/lean/`+`theory/`+Cargo DAG+bundle parity，Pass 2 = `vendor/lean-miri/`+correspondence；`lib.rs:33` 导出 `check_cargo_boundary` |
| `trusted/anneal-tcb-verify/src/main.rs` | Ring-0 | 零外部 crate 的独立校验 CLI：`lock-seal`、`check-unstable-channel` | main.rs:9-17 注释：只评 Receipt v3 envelope 状态/taint/sandbox/unstable 特性准入，需与 `cargo anneal inspect --check` 组合使用；`#![forbid(unsafe_code)]`（main.rs:19） |
| `trusted/mir-ir/src/lib.rs` | Ring-1 | 编译器无关、serde-free 的 MIR IR 类型（Stage O `raw` / Stage L `ast` 共享） | lib.rs:9-19：仅依赖 `anneal-core-verified`，0 外部 crate、`forbid(unsafe_code)`；`allocIdsValid` 锚定 Rust 分配上限（lib.rs:31+） |
| `trusted/rustc-capture/src/lib.rs` + `main.rs` | Ring-1 | 挂 `rustc` 私有 API 的机械转录器：把配置编译的 MIR/实例/布局/常量 1:1 转成 Lean 数据 | lib.rs:9-11："Typed capture does not verify a crate"——只捕获不验证；`#![feature(rustc_private)]` + 14 个 `extern crate rustc_*`（lib.rs:14-31）；main.rs:13-15 动态链接 libstd 到 librustc_driver |
| `trusted/lean/Trusted.lean` + `Trusted/` | Ring-0（Lean 侧） | 可信语义模型：MirAst / MirModel / MirSemantics / Framework / Concurrency | `ls trusted/lean/Trusted/`：Concurrency.lean、Framework、MirAst、MirModel、MirSemantics 五组伞模块 |
| `trusted/audit/TrustedBoundary.lean` + `TrustedBoundary/` | Ring-0（Lean 侧） | 离线仓库审计 Lean 入口：11 种 JSON IPC 模式（headers/spec-preflight/resolve-imports/target-audit 等） | TrustedBoundary.lean:21-49：钉扎 Lean 4.35.0 + commit；关键设计：`--allow-unpinned-lean` 时改用 `SpecPreflight.lean` 解析器模式 + 纯 Rust NDJSON 比对器，**无 Lean 进程产出 verdict**（TrustedBoundary.lean:23-36） |
| `trusted/correspondence/Trusted/Correspondence.lean` | Ring-0（Lean 侧） | Pass 2 语义桥接：M_anneal ↔ vendor/lean-miri 的 M_ref 最小结构适配 | docs/architecture.md Stage 2 段（"minimal, one-to-one structural adapter τ_prog (encodeProg)"） |
| `trusted/locks/` | 声明数据 | 锁文件束：`allowed-features.json`、`cartridges.lock.json`、`lean-foundations.lock.json`、`rustc-opsem-manifest.json`、`verdict-locks.sha256` 等 | `ls trusted/locks/` 实际文件；对应 schema 在 `ci/schemas/cartridges.lock.schema.json` |
| `trusted/root-manifest.sha256` / `toolchain-epoch-lock.json` | 声明数据 | 根清单哈希 / 工具链纪元锁 | 文件存在（`ls trusted/`）；刷新流程在 `ci/update_root_manifest.py`（docstring："Explicitly refresh existing root-manifest hashes"） |

### 2.2 tools/（9 个，全部 exclude 出 workspace，不进 TCB）

| 工具 | 职责 | 证据 |
|---|---|---|
| `tools/anneal-auto/` | `Anneal.Auto` 证明库的**不可信** Lean 元编程前端（剩余义务 discharged、Farkas 线性算术反射证书） | README.md 标题 "Residual Discharger & Deferred Certificate Helper"；Trust Split 一节区分 Pass-1 理论（theory/Anneal/Auto.lean）与不可信 elaborator |
| `tools/anneal-clang-dump/` | C/C++ 侧 dump（main.cc 单文件 + README），服务 experimental/anneal-cpp 方向 | `ls tools/anneal-clang-dump/`：README.md、main.cc |
| `tools/anneal-corpus-scan/` | 语料扫描器（自带 canonical_taxonomy_v1.json） | 目录含 Cargo.toml/src/tests/canonical_taxonomy_v1.json |
| `tools/anneal-mir-eval/` | MIR 评估工具 | 目录含 Cargo.toml/src/tests |
| `tools/anneal-ndjson-merge/` | 出 TCB 的流式可达切片 Lean NDJSON 合并器（分块前缀封印校验、干净 sysroot 补充） | Cargo.toml description："Out-of-TCB streaming reachable-slice Lean 4 NDJSON merger with chunked prefix seal verification" |
| `tools/anneal-scaffold/` | 脚手架生成 | 目录含 scaffold/ |
| `tools/anneal-spec/` | 规格宏/义务生成（`anneal`、`lower`、`macros`、`obligations` 子目录）；消费 assume_stub 契约 | `ls tools/anneal-spec/`；`obligations/tests/assume_stub_contract.rs` 被 ci/contracts/assume_stub.toml 引用 |
| `tools/anneal-stage-elab/` | staging 精化辅助 | Cargo.toml：唯一 path 依赖 `anneal-core-verified`（Tools→Ring-0，合法） |
| `tools/anneal-statement/` | 验证陈述（anneal-verification-statement/1）的渲染与 diff | Cargo.toml description："Out-of-TCB renderer and differ for anneal-verification-statement/1 summaries" |

### 2.3 ci/（守护体系，Python 为主 + ci/engine 为独立 Rust workspace）

| 子系统 | 职责 | 证据 |
|---|---|---|
| `ci/tripwire_checker/` | 树/Phase-0 diff/Phase-1 清理/测试绑定策略检查的共享库（checks.py、parsers.py、repo_view.py） | checks.py:13 docstring "Tree, Phase-0 diff, Phase-1 cleanup, and test-binding policy checks"；入口 `ci/check_phase0_tripwires.py` |
| `ci/redteam/` | 自动化红队：可信防守 harness + 场景目录 + 不可变 fixture + Lean olean 审计 | harness.py:13 "Trusted defender harness for Anneal automated red-teaming"；scenarios.py:13；olean_audit.lean；REDTEAM_PROMPT_TEMPLATE.md |
| `ci/contracts/` + `ci/check_contract_lockstep.py` | 跨消费者契约（assume_stub）锁步：JSON 向量 + Rust include_str! + Lean fixture 三方字节一致 | assume_stub.toml:15-27 维护流程；check_contract_lockstep.py docstring "Cross-consumer conformance contract lockstep checker and fixture generator" |
| `ci/schemas/` | JSON Schema：`cartridges.lock.schema.json`（verdict 绑定的 Lean cartridge 注册表） | schema $id/description："Verdict-binding Lean cartridge registry separating vetted cartridges from opt-in candidate:<id> cartridges" |
| `ci/checks.toml` / `fast_checks.toml` / `checks.v2.toml` | CI 信任清单：仓库 slug、可信 workflow SHA 钉扎、TCB owner、CODEOWNERS 门、commit 策略 | checks.toml:11-47：`trusted_engine_shas`、`[tcb] owner_user_ids`、`gate_check_name = "ci-core / gate"` |
| `ci/engine/` | 独立 Cargo workspace 的可信 CI 引擎（cargo_audit、cas_ghcr、git_bare、model、policy、sandbox、sigstore、cli） | `ls ci/engine/crates/` |
| `ci/checks/` | 各 CI 检查实现（audit、dogfood、guard_mutation、installed_smoke、preflight、ws_build/ws_test/ws_heavy、ws_meta_and_ring0 等） | `ls ci/checks/` |
| `ci/guard_mutation/` | 38 个变异测试 TOML 配置（实测 `ls ci/guard_mutation/*.toml | wc -l` = 38）：对 MIR 语义/审计器/捕获器做守护变异 | `ls ci/guard_mutation/`：mir_step_*.toml、extract_*.toml、tree_borrows 等；check_guard_mutation.py docstring。guard 条目数另计：单一最大分片 `mir_step_rvalues_v2.toml` 含 87 条 `[[guards]]`，全仓 guard 总数随历史演进（12-05 时点 935 → 文档记载当前 1099），勿与 TOML 文件数混用 |
| `ci/anneal-lean-run` | 硬件匹配的资源包装器：按 cgroup v2 探测分区线程/内存，`MemoryMax`+`MemorySwapMax=0` 快速失败执行 lake/lean/cargo | 文件头 docstring（:9-25）："Lean 4's -M flag bounds only the internal small-object allocator..." |
| `ci/anneal-lsp` | 防环境注入的 entrypoint shim：`env -u` 清洗后以 `python3 -I -B` 定位可信解释器 | 文件头 shebang + 解释器查找逻辑 |
| Pass 2 / 语义守护 | `check_pass2_canaries.py`（Pass 2 金丝雀静态+内核重放验证）、`run_miri_ub_oracle.py`（fail-closed 2-tier Miri UB oracle）、`check_mir_differential.py`（MIR 差分 oracle）、`mir_preflight_checks.py` | 各自 docstring（AST 提取确认） |
| 一致性/卫生 | `check_contract_lockstep.py`、`check_taxonomy_lockstep.py`、`check_skills_and_docs.py`、`check_pr_hygiene.py`、`check_codeowners_boundary.py`（trusted/、ci/ 未被 CODEOWNERS 覆盖即失败）、`check_experimental_isolation.py`、`check_unstable_registry.py`、`trusted_boundary_claim_sync_tests/` | 各自 docstring |
| 发布/性能 | `alpha_release.py`（commit 绑定预发布工件）、`perf_tracking.py`+`perf_budgets.json`、`build_site.py`、`check_bundle_tree.py` | 各自 docstring |

### 2.4 tests/（workspace 成员，非出货 harness crate）

| 目录 | 职责 | 证据 |
|---|---|---|
| `tests/testkit/`（anneal-testkit） | 共享测试脚手架：工具发现、typestate 临时 workspace、进程组/子回收器、hermetic ELF/Nix 分库模拟、类型化 receipt 断言 | src/lib.rs:9-14 模块文档；零 rustc_private |
| `tests/audit/`、`tests/cargo-anneal/` | anneal-audit 与 cargo-anneal 的集成测试 | Cargo.toml path 依赖 `../../trusted/audit`、`../../trusted/cargo-anneal`、`../testkit` |
| `tests/rustc-capture/`、`tests/differential/` | 捕获器测试与 MIR 差分测试 | path 依赖 `../../trusted/rustc-capture`（differential→Ring-1，Tests→Ring-1 合法） |
| `tests/itree_diff/` | itree diff 工具与测试 | Cargo.toml `[bin] path = "src/bin/itree_diff.rs"` |
| `tests/corpora/` | 语料：adversarial、differential、miri_ub、scalar、spin、unsafe_identity、v2_coverage、weakmem 等 + schema_v5_golden.json | `ls tests/corpora/` |
| `tests/contracts/` + `tests/contracts_test/` | assume_stub 契约 JSON 向量与生成式 Lean fixture | `tests/contracts/assume_stub/`、`AssumeStubVectors.lean` |

### 2.5 crates/exocrate（exclude）

- 职责：publishable/embeddable **非 TCB** 库（"An exoskeleton for your crate"）。Crates 环允许依赖 trusted 与 crates，永不依赖 tests/tools（cargo_boundary.rs:634-635 注释）。

### 2.6 skills/（6 个仓库自有纯 Markdown skill）

| Skill | 职责（SKILL.md frontmatter 描述） |
|---|---|
| `cargo-anneal`（位于 `trusted/cargo-anneal/skills/`） | 运行 `cargo anneal verify` 的 CLI skill；被 `include_str!` 打包进 crate（cli.rs:123-143，与 `assets/skills/` 副本字节一致由单测强制） |
| `boundary-audit` | verify 成功后对 unsafe/FFI/内联汇编/裸指针/taint 等做盲发前边界审计 + 三桶分诊 |
| `change-review` | 本地与 Gate 2 评审编排、按风险定评审规模、流水线 stacked PR、评审 receipt |
| `proof-scaling` | `Expected.claim` 证明、Lean RSS/心跳超时诊断、`Model+DomainProof` vs `MirRefines` 选型、Pass-1 `Anneal.*` 引理 |
| `source-control` | 提交/commit message/委托 worker 隔离/分支/stacked PR/自底向上前缀锁（改编自 google/zerocopy） |
| `spec-authoring` | Rust/C 意图 → Anneal Lean 规格翻译、anti-echo/防空洞审计、规格与证明分离 |
| `trust-review` | 对照仓库信任边界（Pass 1 包含性/规格接缝完整性、Pass 2 TCB/CI/钉扎清单）做对抗性审计 |

任务路由表（skills/README.md:60-72）规定了"什么活动必须用哪些 skill"，且 `.agents/skills.json` 暴露发现入口。

## 3. 依赖方向证据：环模型如何被机械强制

**声明**：根 `Cargo.toml:11-21` 注释定义 Ring-0/Ring-1 TCB 环模型与各层允许的依赖方向，并写明 "enforced mechanically by `check_cargo_boundary` in `anneal-audit`"。

**实现**（`trusted/audit/src/cargo_boundary.rs`，2053 行，纯 Rust 解析 TOML，不调用 cargo）：

1. Ring-1 是**显式白名单**，其余 `trusted/*` fail-closed 归 Ring-0（:619-624）：

```rust
// trusted/audit/src/cargo_boundary.rs:619-624
/// Explicit allowlist of Ring-1 crates under `trusted/`. Every other
/// `trusted/*` crate defaults fail-closed to [`WorkspaceZone::TrustedRing0`],
/// preventing Ring-0 crates (auditor, Lean host, verifier CLI, receipt
/// verifier, and `core-verified`) from acquiring Cargo path dependencies on
/// Ring-1 capture/IR crates (`trusted/mir-ir`, `trusted/rustc-capture`).
const RING1_TRUSTED_CRATES: &[&str] = &["trusted/mir-ir", "trusted/rustc-capture"];
```

2. 单调信任格与允许边（:626-672）：

```rust
// trusted/audit/src/cargo_boundary.rs:642-672
enum WorkspaceZone { TrustedRing0, TrustedRing1, Tests, Crates, Tools, Experimental }

impl WorkspaceZone {
    fn allows_path_dep(self, dst: Self) -> bool {
        match self {
            Self::TrustedRing0 => matches!(dst, Self::TrustedRing0),
            Self::TrustedRing1 => matches!(dst, Self::TrustedRing0 | Self::TrustedRing1),
            Self::Tests => matches!(dst, Self::TrustedRing0 | Self::TrustedRing1 | Self::Tests),
            Self::Crates => matches!(dst, Self::TrustedRing0 | Self::TrustedRing1 | Self::Crates),
            Self::Tools => !matches!(dst, Self::Experimental),
            Self::Experimental => false,
        }
    }
}
```

3. 分类器拒绝五区之外的成员路径，且先拒绝 Cargo glob 元字符（:676-721）：成员路径含 `*?[ ]{}`、空/`.`/`..` 段或反斜杠即报错；`experimental` 之外的成员必须落在五个目录前缀内。

4. 检查范围覆盖 `[dependencies]`、`[dev-dependencies]`、`[build-dependencies]` 及 `[target.<cfg>.<dep>]` 全部依赖表（`MemberDepTables::sections()` :141-153，`all_dep_tables()` :83-93），同时校验 `Cargo.lock` 来源（`verify_cargo_lock` :861+）与 `trusted/root-manifest.sha256`（模块文档 :9-13）。

**越界核查（静态核对，非运行）**：实际读取的 path 依赖均合法——
- `trusted/audit` → `trusted/cargo-anneal`（Ring0→Ring0）
- `trusted/anneal-tcb-verify` → `trusted/core-verified`（Ring0→Ring0）
- `trusted/mir-ir` → `trusted/core-verified`（Ring1→Ring0）
- `trusted/rustc-capture`：无 path 依赖（仅 clap/serde/sha2/tempfile 外部 crate）
- `tests/*` → trusted + testkit（Tests→Ring0/Ring1/Tests）
- `tools/anneal-stage-elab` → `trusted/core-verified`（Tools→Ring0）
- 未发现越界边。注意：本次只核对了 `grep "path ="` 能命中的清单文件，未对 `experimental/` 与全部 `tools/` 逐一展开，不能宣称全树零越界。

## 4. 一次完整数据流（cargo anneal verify → receipt）

> 与历史版的口径衔接：`_prev_2026-12-12/anneal架构实现分析.md` 按"四段流水线（捕获→声明→证明→内核检查）"叙述，是更粗的抽象；本节六阶段（Stage→Capture→Toolchain→SpecPreflight→Elaborate→Audit）是对同一主线的细化，非相互矛盾的两种架构。

| 环节 | 所在文件 | 说明 |
|---|---|---|
| 0. 入口 | `trusted/cargo-anneal/src/main.rs:13-15` → `cli.rs::main` | 二进制仅委托 `cargo_anneal::cli::main()`；子命令 `Verify/Inspect/ShardPlan/Init/Skill/Setup`（cli.rs:74-113） |
| 1. Stage | `verify.rs`（`execute_single_unit_with_guard` :8458 起）、`stage.rs`（`Checker::new` :1422） | 输入为 JSON request（或 `--batch` 清单，verify.rs:1198+ VerifyArgs）；`stage.rs` 把声明模块 stage 进 `0o700` 隔离目录（lib.rs:39-44 文档） |
| 2. Capture | `verify.rs::run_capture_process`（:5375+） | `Command::new(capture_canon).env_clear().env("PATH","/usr/bin:/bin")` 调 `anneal-rustc-capture capture --source-root …`；先读捕获二进制并记录 `capture_binary_sha256`；捕获产物为 `Mir.lean`/`Proof.lean`（docs/architecture.md Stage 1） |
| 3. Toolchain | `trusted/cargo-anneal/src/toolchain.rs` | 钉扎：`TOOLCHAIN`、`LOCKED_LEAN_SHA256`、`LOCKED_LEAN_RUNTIMES`、sysroot foundation manifest 哈希（lib.rs:46-49 文档；toolchain.rs 导出项 lib.rs:113-123）；并行 DAG 精化 `run_parallel_dag`（toolchain.rs:1909） |
| 4. SpecPreflight | `trusted/audit/SpecPreflight.lean` + `TrustedBoundary.lean:23-36` | 解析器模式（headers/spec-preflight/resolve-imports/sysroot-consts/target-consts），不加载 Proof `.olean` 出裁决 |
| 5. Elaborate | toolchain.rs + olean_cache.rs | Lean 精化在沙箱内执行（`SandboxMode`，lib.rs:103）；阶段进度 `Elaborate{done,total,cached}`（output.rs:421-434） |
| 6. Audit + Receipt | `verify.rs:7608-7642`、`ndjson_comparator.rs`（6517 行） | 内核重放 + 纯 Rust NDJSON 比对器给出裁决；receipt 字段：`schema_version/status/taint_reasons/elaboration_sandbox/experimental/candidate_features/request_sha256/capture_sha256/capture_binary_sha256/toolchain_identity/model_manifest_sha256/specification_manifest_*/correspondence_provenance/scope/census/configuration/audit/timing_ms/assumptions/deferred` |
| 7. 事后校验 | `trusted/anneal-tcb-verify/src/main.rs`（lock-seal、check-unstable-channel）、`cargo anneal inspect --check`（cli.rs:101-102） | 独立零依赖校验器复核 Receipt v3 envelope |
| 8. 仓库级审计结论 | `trusted/audit/src/repo_audit.rs`（3395 行，`Checker`/`TrustTier`/Pass1Scope）+ `ci/check_pass2_canaries.py` 等 | `anneal-audit` Pass 1/Pass 2 产出仓库审计结论（lib.rs:14-17） |

## 5. 校验/守护体系分层

| 层 | 守什么 | 文件证据 |
|---|---|---|
| L1 Rust 类型系统/语法层 | 禁 unsafe、serde deny_unknown_fields、类型化失败 | `core-verified`/`mir-ir` `#![forbid(unsafe_code)]`；`cargo_boundary.rs:34-47` `#[serde(deny_unknown_fields)]` |
| L2 环边界层 | Cargo path 依赖方向、Cargo.lock 来源、root-manifest | `cargo_boundary.rs`（见 §3） |
| L3 Lean 内核层 | 一切定理经 Lean kernel 重放；statement-origin separation（定理语句符号只能来自 trusted/锁定基座/捕获产物/规格） | `TrustedBoundary.lean` 十一种 IPC 模式 + kernel audit（TrustedBoundary/KernelAudit.lean）；"no Lean process produces the verdict"（TrustedBoundary.lean:33-36） |
| L4 工具链钉扎层 | lean 二进制/foundation/sysroot/运行库哈希；Miri 上游 pin | `toolchain.rs` LOCKED_* 常量；`audit/src/miri_pin.rs`（2556 行，`verify_upstream_pin`）；`ci/miri_oracle_pin.json`、`check_minirust_pin.py` |
| L5 契约/Schema 层 | 跨消费者契约锁步（JSON 向量=Rust fixture=Lean fixture 字节一致）；cartridge 注册表 schema | `ci/contracts/assume_stub.toml`、`ci/check_contract_lockstep.py`、`ci/schemas/cartridges.lock.schema.json` |
| L6 语义差分/oracle 层 | MIR 语义对参考解释器（lean-miri）的差分、Miri UB oracle、guard mutation 变异测试 | `ci/check_mir_differential.py`、`ci/run_miri_ub_oracle.py`、`ci/guard_mutation/*.toml`（38 个变异配置文件） |
| L7 tripwire/流程卫生层 | Phase-0/Phase-1 bug 管理 tripwire、PR 卫生、CODEOWNERS 边界、experimental 隔离、todo/版本检查 | `ci/tripwire_checker/`、`check_phase0_tripwires.py`、`check_pr_hygiene.py`、`check_codeowners_boundary.py`、`check_experimental_isolation.py` |
| L8 CI 信任/红队层 | 可信 CI 引擎与 workflow SHA 钉扎、TCB owner 门、自动化红队场景、性能预算 | `ci/checks.toml`（trusted_engine_shas/tcb 段）、`ci/engine/`、`ci/redteam/`、`ci/perf_budgets.json` |

## 6. 架构优势与代价（评价与事实分离）

**优势（评价）**
1. **信任格 fail-closed 且与声明同源**——判断依据：`RING1_TRUSTED_CRATES` 白名单默认其余 `trusted/*` 为 Ring-0（cargo_boundary.rs:619-624），新增 trusted crate 不改白名单即落入最严环；且同一份根 Cargo.toml 注释即人类可读规范（Cargo.toml:11-21）。
2. **裁决不依赖不可信进程**——判断依据：`--allow-unpinned-lean` 路径改用解析器模式 + 纯 Rust NDJSON 比对器，"no Lean process produces the verdict"（TrustedBoundary.lean:33-36）；这把"验证器自身被劫持"的攻击面压缩到纯 Rust 比对逻辑。
3. **捕获与验证解耦**——判断依据：rustc-capture 自述"Typed capture does not verify a crate"（rustc-capture/src/lib.rs:9-11）；捕获是 Ring-1，验证决策在 Ring-0，捕获利己化不能直接变成假阳性 verdict。
4. **零外部依赖的独立校验器**——判断依据：core-verified 与 anneal-tcb-verify 均 `forbid(unsafe_code)`+零 crates.io 依赖（core-verified lib.rs:11-21），第三方可用 `rustc` 直接编译复核 receipt，无需信任 cargo 依赖图。

**代价（评价）**
1. **强绑定 rustc nightly 私有 API**——判断依据：`#![feature(rustc_private)]` + 14 个 `rustc_*` extern crate（rustc-capture/src/lib.rs:14-31）、`PINNED_RUSTC_COMMIT` 硬编码（verify.rs:72）；每次 rustc 升级都是迁移工程，且只有 x86-64 Linux scalar 子集为默认验证面（cargo-anneal lib.rs:12-16）。
2. **守护体系自身成为巨大维护面**——判断依据：ci/ 下 66 个 `test_*.py`（实测 `find ci -name 'test_*.py'`）与 38 个 guard_mutation TOML、checks.toml 内嵌 GitHub owner id 与 workflow SHA（checks.toml:11-47）；守护代码本身需要同等强度审计（`check_codeowners_boundary.py` 存在正说明这一点），fork/迁移成本高。
3. **审计边界靠多进程组合解释**——判断依据：receipt 的 `deferred` 字段明确记录 NDJSON 路径未做的 anti-vacuity lint 与 Proof 声明检查（verify.rs:7593-7606）；正确解读 receipt 需要理解 taint/sandbox/deferred 三组语义，anneal-tcb-verify 自己也声明"must be composed with full Receipt v3 validation"（main.rs:15-17）。

## 7. 可迁移资产速览（对"迁移类 Skill 包"最有价值的部分）

| 资产 | 是什么（文件证据） | 为什么可迁移 |
|---|---|---|
| `ci/tripwire_checker/`（checks.py/parsers.py/repo_view.py） | 通用"注释 tripwire 解析 + 仓库视图 + 策略报告"库：解析 Rust/Lean 注释中的 bug-id/日期/状态，按 Phase-0/Phase-1 策略检查测试绑定（checks.py:13 docstring、repo_view.py 正则常量） | 只依赖标准库与 tomllib；把"已知缺陷必须绑定回归测试"流程做成可参数化库，任何仓库可复用 |
| `ci/redteam/`（harness.py/scenarios.py/REDTEAM_PROMPT_TEMPLATE.md/olean_audit.lean） | 自动化红队：可信防守 harness（哈希/压缩/沙箱/信号处理齐全）+ 场景目录 + 不可变 fixture + 提示词模板 | "defender harness + scenario catalog + prompt template"三件套是通用红队模式，可直接换场景复用 |
| `ci/checks.toml` + `ci/engine/` + `ci/checks/` | CI 信任清单（workflow SHA 钉扎、TCB owner、CODEOWNERS 门、commit 策略）+ 独立 Rust CI 引擎（policy/sandbox/sigstore/cargo_audit crates） | 把"谁有资格改 TCB、由哪个 workflow 以哪个 SHA 触发"声明化，是任何高保障仓库都能套用的 CI 信任模型 |
| `ci/contracts/assume_stub.toml` + `ci/check_contract_lockstep.py` + `ci/schemas/cartridges.lock.schema.json` | 跨消费者契约：一份 TOML 声明标识符/向量目录/生成 fixture，JSON 向量→Rust include_str!→Lean fixture 三方字节锁步；verdict 绑定 cartridge 注册表的 JSON Schema | "单一契约源 + 多语言 fixture 机械同步"模式适用于任何带 DSL/schema 的多语言项目 |
| `ci/guard_mutation/*.toml`（38 个文件）+ `check_guard_mutation.py` | 对 MIR 语义/审计器/捕获器的守护变异测试配置束 | "每次语义修复必须先证明测试能抓住变异"的守护变异清单可直接移植为回归防线 |
| `ci/anneal-lean-run` + `ci/anneal-lsp` | 资源包装器（cgroup v2 探测 + MemoryMax/MemorySwapMax=0 快速失败）与防环境注入的 python shim | 独立于 anneal 本身的 OS 级资源/环境防护，任何运行重计算/不可信构建的仓库都需要 |
| `skills/` 六个 SKILL.md（+ `trusted/cargo-anneal/skills/cargo-anneal/`） | 纯 Markdown 流程 skill：boundary-audit（盲边界审计+三桶分诊）、change-review（评审编排+receipt）、proof-scaling、source-control（提交/PR 栈/前缀锁）、spec-authoring（anti-echo 规格写作）、trust-review（对抗性信任审计）+ skills/README.md 任务路由表 | 全部是"流程知识而非代码"，frontmatter 触发条件 + 路由表 + 与 CI 检查（check_skills_and_docs.py）联动的写法可直接改造为其他项目的 agent skill 包；cargo-anneal 还演示了 skill 随 crate 分发（include_str! 字节一致）的打包方式 |
| `ci/checks.toml` 式"评估 receipt"思路 + `trusted/anneal-tcb-verify` | 零依赖独立校验器复核工具输出的模式 | 任何需要"交付物可被第三方独立验证"的项目可复用 |

---

### 附：本报告未覆盖范围
- `vendor/lean-miri/`、`vendor/minirust/` 内部实现（仅确认存在与角色：参考操作语义 M_ref 与 MiniRust pin）
- `experimental/anneal-cpp/` 内部细节（仅确认其作为隔离 incubator 存在，`check_experimental_isolation.py` 守护）
- `site/`、`theory/` 各模块内部、`docs/` 全文（仅读取与结论直接相关的部分）
