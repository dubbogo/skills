# Anneal 架构演化分析（版本与设计演进回顾）

## 0. 报告元信息

| 项 | 内容 |
| :--- | :--- |
| 分析对象 | [google/anneal](https://github.com/google/anneal)@`fa98762460690f7f73f59539f0b3488c94dcabbe`（Anneal：基于 Lean 4 的 Rust 形式验证框架，alpha 质量，`0.2.0-alpha`，Stage 0；此为 `docs/alpha.md` 的产品发布版本，与 `trusted/cargo-anneal/Cargo.toml` 的 crate manifest 版本 `0.0.0-dev` 是两个不同维度，非笔误） |
| 数据来源 | 本地文档考古（README / META_PRINCIPLES / PRINCIPLES / docs/ / site/content / correspondence / theory / experimental / ci / tools / Cargo.toml）+ git log |
| git 演化可用性 | **不可用，降级为文档考古式演进回顾**。原因见 §1 |
| 分析日期 | 2026-12-13 |
| 方法约束 | 只读分析；未修改仓库、未运行 cargo、未联网。"早期形态"一律以文档明文记载为据，无记载处标注"未见记载" |

## 1. 结论先行（降级依据 + 总体判断）

> **交叉引用**：本地仓库是 `google/anneal` 的 squash 快照（仅 1 个提交）。同一上游的**完整 1147 提交历史**已在 2026-12-12 的分析中通过完整历史镜像回放过，见同目录《anneal基础层与领域模型演化分析.md》（该文件是 2026-12-12 基于历史镜像的版本，未按 12-13 的 squash 快照重写；决定性重构 `0b9461e`/`d785bd9`、Ring 格下沉轨迹等以该报告为准）。本报告补足"文档考古"视角与"人工纪律→机器门禁"专题。
>
> **可复核性边界（2026-12-14 补）**：上述历史镜像当前不可访问，被引用的 commit 级结论无法独立复核；同目录《anneal基础层与领域模型演化分析.md》顶部已加同款声明，其 2026-12-12 原始版本保留在 Git 历史的 `_prev_2026-12-12/`。本报告的"文档考古"结论仍可用快照（`fa98762`）核对。

### 1.1 git 演化降级声明

本仓库 `.git` 只含 **1 个 squash 提交**，无分支、无标签。`git log` 实际输出：

```text
# git log --format='%H %ad %s' --date=iso
fa98762460690f7f73f59539f0b3488c94dcabbe 2026-12-12 01:47:16 +0000 [ci] Point anneal-ci shadow callers to d371ed34768e (#1037)

# git branch -a
* main
  remotes/origin/HEAD -> origin/main
  remotes/origin/main

# git tag
（空）
```

因此逐提交的 git 演化分析不可行；本文全部"演化"结论均来自**文档中的显式历史叙述**（如 `docs/README.md` 的 "Historical workspaces"、`docs/contributing/testing-architecture.md` 的 Wave 分阶段路线图、`docs/alpha.md` 的 standalone cutover 叙述）与**目录/命名结构痕迹**，不依赖 commit 粒度数据。

### 1.2 总体判断

1. **Anneal 不是"一次设计成型"的项目，而是经历了至少三次大迁移**：从 `google/zerocopy` 仓库内嵌的 V1/V2 工作区 → 独立 `google/anneal` 仓库（standalone cutover）；从"测试与规范内嵌 `trusted/`"的两混合结构 → Ring-0/Ring-1/两区（two-zone）信任分层；从"单体理论文件 + 文档注释合成器"→"按需领域伞（domain umbrellas）+ 声明式测试语料库"。
2. **最强的演化主线是"人工纪律 → 机器门禁"**：taint 从 ad-hoc 布尔演化为 Receipt Schema v3 的封闭 taint 幺半群；workspace 依赖边界由 `check_cargo_boundary` 机械强制；unstable 特性有 90 天复审 CI 强制；文档与 skill 文案有一致性 lockstep 检查；TCB guard 做 1099 个 guard 的变异测试（`docs/contributing/testing-architecture.md:118` 记载；为 guard 条目总数，与 `ci/guard_mutation/` 下 38 个 TOML 配置文件、单文件 87 条是不同的计数维度；12-05 历史时点为 935）。这个模式贯穿全仓库（详见 §6）。
3. **规格与语义层的演化遵循"先锁定理、后长语义"**：correspondence-first 策略明确写入 `docs/mir-correspondence-strategy.md`（避免 "retrofit trap"），并通过 Pass 1 / Pass 2 双阶段 CI 审计与 witness lock 机械固化。
4. **验证目标范围按 Profile 分档渐进扩张**（Profile v1 标量 → Profile v2 引用/切片/裸指针/Vec/Box/递归结构 → 规划中的 Profile v3 Tree Borrows），每一步扩张都以 fail-closed 拒绝为默认、以 canary 与对应性证明为门禁。
5. **C++ 支线（`experimental/anneal-cpp/`）是一次被刻意隔离的孵化尝试**：C11 / C++17(-fno-exceptions)/C++20 语义原型 + FFI 对比检查器，被排除在根 workspace、Ring-0 Lean bundle、验证门禁与发布之外，由 `ci/check_experimental_isolation.py` 机械强制隔离。

## 2. 可考时间线（全部出自文档明文）

```mermaid
timeline
    title Anneal 演化时间线（文档可考节点）
    section zerocopy 内嵌时代
        V1 / V2 工作区 : anneal/v1 与 anneal/v2 位于 google/zerocopy 仓库树内
        zerocopy 时代 PR : zc-#4015/#4154/#4187 等 Wave 0-2A 工作以 zerocopy issue 编号推进
        0.2.0-alpha.14 : "pre-standalone cutover high-water mark"，最后一个从 google/zerocopy 发布的版本
    section 独立仓库时代
        standalone cutover : cutover commit c62e87e（PRE_STANDALONE_FLOOR_COMMIT），此后发布严格 descended from it
        0.2.0-alpha.N : 独立 google/anneal 仓库发布；Stage 0(#32)→1(#27)→2(#33) 成熟度路线
        结构演化 : Wave 1 两区分裂(#4154)、Wave 2A 合成器退休(#4187)、unstable 注册表(#31)、Gate 2 规则集(#28 待办)、anneal-cpp 孵化(#834)
    section 本地镜像
        2026-12-12 : squash 为单提交 fa98762（#1037），历史不可考
```

纯文本版：

```text
[zerocopy 内嵌时代]（具体日期未见记载）
  - anneal/v1、anneal/v2 位于 google/zerocopy 仓库树内（docs/README.md "Historical workspaces"）
  - Wave 0–2A 结构工作以 zerocopy issue 编号（zc-#4015、zc-#4154、zc-#4187 等）推进
  - 0.2.0-alpha.14：最后一个从 google/zerocopy 发布的版本（"pre-standalone cutover high-water mark"）
[独立仓库 google/anneal 时代]（具体日期未见记载）
  - standalone cutover：cutover commit c62e87e（alpha.md 中 PRE_STANDALONE_FLOOR_COMMIT）
  - 成熟度路线：Stage 0 (#32) → Stage 1 (#27) → Stage 2 (#33)
  - 结构演化落地：Wave 1 两区分裂 (#4154/#4159)、Wave 2A 合成器退休 (#4187)、
    unstable 注册表 (#31)、Gate 2 规则集 (#28 未完成，暂走人工 merge gate)、
    anneal-cpp 实验孵化 (#834)
[本地镜像]
  - 2026-12-12：squash 为单提交 fa98762（#1037），逐提交历史不可考
```

注：`docs/contributing/testing-architecture.md` 将 Wave 0/1/2A 标为 "Landed on `main`"，但其引用的 PR 编号（zc-* 前缀）链接指向 `google/zerocopy` 仓库 issue，说明这些结构演化横跨 cutover 前后完成；跨仓库编号沿用关系在文档中未见进一步说明。

## 3. 设计演进对照表

| 维度 | 早期形态（文档出处） | 当前形态（文档/结构证据） | 演化性质 |
| :--- | :--- | :--- | :--- |
| **1. 验证目标范围** | 早期形态未见直接记载；仅可考 V1/V2 位于 zerocopy 仓库内，"MIR-based implementation lives at the repository root" 暗示此前实现非 MIR 路线（docs/README.md:19-21） | Profile v1：无指针标量子集 + `UnitTheorem`/`CrateTheorem`；Profile v2（experimental）：引用、切片、裸指针（不混用）、payload 枚举、递归结构、`Vec`/`Box`；Profile v3（Tree Borrows）仅在 `Trusted.Framework` 中以 `MirProfileV3Tb` 预留（docs/alpha.md、docs/architecture.md:672） | 按语义 Profile 分档、fail-closed 渐进扩张 |
| **2. 规格形态** | "specifications live out-of-line in Lean modules … first-class inline Rust specification syntax is roadmap work"（README.md:83-85 脚注）；架构文档另述 inline attribute 捕获为设计目标（docs/architecture.md "Deterministic inline specification capture"） | 双轨：`tools/anneal-spec/` 将 Rust 语法规格降低为声明式 `Spec.lean`（untrusted lowering，产物 `Spec.lean` + `spec-surface.golden.json` 为权威审查对象，`--check` 拒绝陈旧文件）；`cargo anneal init --profile v2` 脚手架 `SpecsV2` | 从纯 out-of-line Lean 到"Rust 语法 lowering + 生成物即为审查面"的受控过渡 |
| **3. 信任模型（TCB 组织）** | 早期形态未见记载（`trusted/` 的 Ring 分层出现时间未见记载）；V1/V2 结构未见记载 | 四组件 TCB：`trusted/rustc-capture`（Stage 1）、`trusted/lean`（Stage 2）、`trusted/audit`（审计器）、`trusted/cargo-anneal`（编排），加 `trusted/correspondence`（Pass 2 适配器）；Cargo workspace 注释明确 **Ring-0/Ring-1 分层**：Ring-0（`core-verified`、`mir-ir`、`anneal-tcb-verify`）零外部依赖以支持非 Cargo 构建系统与独立验证器（Cargo.toml:11-21、skills/README.md:107、docs/trust-model.md:1771） | 从"单一 trusted 目录"向"Ring 分层 + 零依赖核心"演化，动机文档明载（独立验证器可编译性），机械强制于 CI（`ws-meta` 裸 `rustc` 编译） |
| **4. 工具组织（tools/ 与 vendor/）** | `integration.rs`、`mvp_e2e.rs` 与 1388 行 `/// anneal:*` doc-comment 规格合成器曾内嵌于 cargo-anneal（testing-architecture Wave 2A 表格明载其"Retired and deleted"） | `tools/` 全部为**非 TCB、被 workspace exclude** 的 untrusted 工具（anneal-spec、anneal-scaffold、anneal-mir-eval 等，Cargo.toml:36-46）；参考语义外置为 pinned `vendor/lean-miri/`（M_ref）+ `vendor/minirust/`（MiniRust anchor，58 anchors 对应性），由 `UPSTREAM_PIN.json` SHA-256 + patched-file allowlist + 独立内核 replay 机械验证（docs/architecture.md 仓库布局节） | 规格合成器→独立 untrusted 工具 + 语料库；自研语义→pinned 外部参考模型锚定 |
| **5. 测试形态** | 测试曾内嵌 `trusted/{audit,cargo-anneal,rustc-capture}/tests/`；单体大文件（`typed_capture.rs`、`cli.rs`、`itree_differential.rs`）；Wave 1 (#4154) 将其外移，"`trusted/` reduced by 31,016 LOC"（testing-architecture.md §6.2 Wave 1 行） | 两区结构：测试全部在 `tests/`（publish=false，禁止被 `trusted/` 引用，机械强制于 `cargo_boundary.rs`）；`ci/` 下每个 check 配套 `_tests/` 目录或 `test_*.py`（如 `ci/check_pr_hygiene_tests/`、`ci/ci_workflow_tests/`、`ci/test_run_anneal_check.py`）——"工具被测试包裹"的命名模式；Wave 2B 正在拆 <800 行子模块，禁止 ad-hoc 覆盖率填充直到 Wave 3 语料库完成 | 测试从 TCB 中剥离为独立 zone；CI 检查器自身也被测试包裹（check 的 check） |
| **6. 文档体系** | Governing 文档三层结构（META_PRINCIPLES=Why → PRINCIPLES/THREAT_MODEL=What → docs=How）为当前形态，其引入时间未见记载；文档曾有与 skill 的漂移风险 | 现为"audience directory"体系（guide/trust/extending/architecture/contributing/unstable 各按受众分层，docs/README.md）；文档区分 **Current vs Target Architecture vs Planned Interop** 三种状态标签；与 skill 文案的逐句 parity 由 CI lockstep 检查强制（`check_skills_and_docs.py`、`check_contract_lockstep.py`、`check_taxonomy_lockstep.py`、`check_fast_docs_path_sync.py`；AGENTS.md 31 KiB 预算被 `check_skills.py` 上限约束） | 文档从自由叙述演化为"分层受众 + 状态标签 + 机器同步"的受控体系 |
| **7. CI/发布形态** | zerocopy 时代无独立发布基础设施的记载；`ANNEAL_RELEASE_LOCK`（#4138）后被 "superseded by commit-bound dispatch"（testing-architecture Wave 0 行，明确标注 superseded） | `ci/checks.toml` 声明式 CI 清单：TCB ruleset（`trusted_engine_shas` 五个 SHA 钉死）、Sigstore keyless 签名缓存、commit-bound release（`anneal-toolchain-<C12>-<D16>`）、crates.io Trusted Publishing、`PRE_STANDALONE_FLOOR_COMMIT` 强制发布谱系（docs/alpha.md "Cut the release"） | 从锁文件协调到 commit 绑定的可复现发布流水线 |
| **8. 语言扩展野心** | 早期形态未见记载 | `experimental/anneal-cpp/` 孵化 C11/C++17/20 语义（`lean/Trusted/CppAst.lean` 等）、C/C++↔Rust FFI parity 检查器（ffi-check）、ELF64 审计、`tools/anneal-clang-dump` Clang LibTooling 抽取器配套；README 明载 "not audited, not shipped"，`ci/check_experimental_isolation.py` 机械强制"外部不得依赖它"（experimental/anneal-cpp/README.md、EXPERIMENT.toml `expires_on = "2027-01-20"`） | 用"隔离孵化器 + 到期日 + 隔离 CI"管控第二语言支线，避免污染已审计主链 |

> 表中"早期形态未见记载"的条目均如实标注；未从目录结构反推无出处的历史。

## 4. 三条演化驱动力量（每条附证据）

### 4.1 TCB 最小化与"人类可审计性"驱动 ring 化与两区分裂

- 证据 A（动机明文）：docs/trust-model.md:1760 起——"Because every file in `trusted/` must be auditable by humans, Anneal optimizes `trusted/` for **human comprehension and review accuracy**, not merely minimum dependency count"。
- 证据 B（结构动作）：Wave 1 (#4154) 把三个 TCB crate 的 `tests/` 整体迁出，"trusted/ reduced by 31,016 LOC"；`cargo_boundary.rs` 定义 `WorkspaceZone::Trusted(0) < WorkspaceZone::Tests(1)` 单调格并禁止 proc-macro（testing-architecture.md §6.2）。
- 证据 C（Ring-0 零依赖）：skills/README.md:107 与 Cargo.toml:11-21——Ring-0 三 crate 零外部依赖的"documented exception"，且"independently verifiable"目标机械强制于 CI (`ws-meta`)。

### 4.2 语义保真风险驱动"先锁定理、后长语义"的 correspondence-first 策略

- 证据 A（反模式明文）：docs/mir-correspondence-strategy.md §3 "Why order matters: avoiding the retrofit trap"——"Compounding divergences"与"Pressure to weaken the theorem"两种失败模式被显式列为反对"先实现后补证明"的理由。
- 证据 B（策略动作）：Step 1 先落地 pinned `vendor/lean-miri`（M_ref），Step 3 在最小骨架上锁死 `CorrespondenceClaim` / `FaultEquivalenceClaim`，此后每个 MIR 特性扩张都"theorem statements stay fixed"（同文件 Step 3），新增 `unsupported`→实规则必须过 Pass 2 内核 replay 与 witness lock（`trusted/audit/` 注册）。
- 证据 C（防止门禁空洞化）：§4.6 positive/negative canary + "Statement-Origin Separation"——canary 定理与 fixture 必须住在人审的 `Trusted.*` 表面上，untrusted 侧既删不掉也弱化不了。

### 4.3 AI 代理贡献者压力驱动"人工纪律 → 机器门禁"的全面机械化

- 证据 A（动机明文）：META_PRINCIPLES.md §1——保证对象包括 "contributions written by untrusted humans or **reward-hacking AI coding agents**"；§2 "No security theater"要求在范围内的威胁做到 "mathematically or structurally **total**"（不可绕过）。
- 证据 B（机械动作清单）：taint 封闭集 + Uniform Flag-Driven Taint Law（连"干净跑"也记录 taint，见 §5 案例 1）；1099 个 TCB guard 的变异测试（`ci/check_guard_mutation.py`，testing-architecture.md:118；guard 条目数，非 38 个 TOML 文件数）；文档/skill lockstep CI；unstable 特性 90 天到期即令 PR 失败（docs/unstable/README.md "Once a feature passes `review_by`, pull requests touching that feature fail hygiene checks"）。
- 证据 C（反例佐证）：docs/codex-review.md——Gate 2（跨族 AI 审查）"Until #28 is resolved … enforced by the **manual merge gates** below rather than by a GitHub ruleset"，说明团队对"尚未机械化的门禁"有明确的显式标记与机械化待办，机械化本身是被管理的目标状态。

## 5. 专题：从 ad-hoc 检查演进为机械强制门禁（可迁移经验）

本仓库最少有六处"人工纪律/临时检查 → 结构性机械门禁"的显式演化，单列如下：

| # | 演化 | 早期（人工/ad-hoc）形态 | 机械门禁形态 | 证据文件 |
| :-- | :--- | :--- | :--- | :--- |
| 1 | **Taint 标记** | "ad-hoc taint booleans"（原文） | Receipt Schema v3（v2 的 breaking bump）：封闭 6 元素排序 `BTreeSet<VerificationTaint>` + Uniform Flag-Driven Taint Law——每个 `--allow-*` 旗标**无条件**写入 `taint_reasons`，"even on clean runs"，使误配置的 CI 在第一次干净运行即暴露，而非潜伏到真正出现 `sorry` | docs/trust/elaborator-containment-design.md:724-746 |
| 2 | **语义步进规则正确性** | 依赖人工语义审查（"relying on human reviewers to catch every missing UB check … does not scale reliably"，原文） | CI 锁死对应性定理 + `unsupported`→实规则替换时内核强制重证；步进规则 `initState`/`evalStep` 计划从"人审语义假设"降级为"内核自证"（Pass 2 落地后的 planned relaxation，docs/architecture.md:221-241） | docs/mir-correspondence-strategy.md §2-3、docs/architecture.md |
| 3 | **canary 不可篡改** | Canary 测试若放在不可信代码中可被删除/弱化（文档以反模式形式记载） | Statement-Origin Separation：canary 定理与 fixture 定义住 `Trusted.*`，作为 Pass 1/Pass 2 **required witness locks** 注册于 `trusted/audit/`；untrusted 侧编辑无法删除或削弱 | docs/mir-correspondence-strategy.md §4.6 |
| 4 | **workspace 依赖边界** | 早期"测试与 TCB 混居"（见 Wave 1 迁出记录） | `cargo_boundary.rs` 的 zone 单调格 + `trusted/` 禁依赖 `tests/`/`tools/`，在 `anneal-audit` 中机械强制（README.md:163-165 脚注亦明载此 CI 强制） | testing-architecture.md §6.2 Wave 1、README.md 脚注 6 |
| 5 | **文档与 skill 文案一致性** | 无同步机制的记载（漂移风险由 review-policy-design.md 作为"maintainer contract"背景明载） | `check_contract_lockstep.py` / `check_taxonomy_lockstep.py` / `check_fast_docs_path_sync.py` / `check_skills_and_docs.py` 逐段比对标记子句（按换行规整后），fail-closed；AGENTS.md 体积硬上限 | docs/review-policy-design.md "Parity between Code Review Rules and skill hubs" |
| 6 | **unstable 特性生命周期** | 临时 opt-in 能力若无人管可无限期滞留 | `docs/unstable/<id>.toml` 注册表 + 90 天 `review_by`：到期后触碰该特性的 PR 直接 fail hygiene；毕业须过 checklist（对应性覆盖、guard-mutation 覆盖、首个真实客户 zerocopy 目标）；毕业后删 `.toml`、`.md` 变重定向桩 | docs/unstable/README.md |

**共同模式**（可迁移）：这些演化都不是"新增一个检查"，而是把检查对象**搬进不可绕过的结构**——搬进类型系统（封闭 taint 集）、搬进内核可证性（canary 变 witness lock）、搬进依赖图（zone 格）、搬进 CI 清单本身被检查的递归结构（`anneal-ci-tests` 覆盖 `ci/**`，`ci/check_pass2_canaries.py:1236-1265` 还会校验 `anneal-ci-tests` 的输入覆盖不被 exclude 掩蔽）。另有第 7 个演化点：`ANNEAL_RELEASE_LOCK`（#4138）被 "superseded by commit-bound dispatch"（testing-architecture Wave 0），即发布协调从环境锁变量演进为按 commit 绑定的工作流派发——机制替换而非参数修补。

## 6. vendor/ 与 experimental/ 的角色演变

- **`vendor/lean-miri/`**：角色 = 被钉死的参考操作语义 M_ref。它**不进**用户工具链、不进 Pass 1 审计；只在 Pass 2 仓库级 CI 中经 `UPSTREAM_PIN.json`（自身 SHA-256 钉在 `trusted/audit/` 内）+ patched-file allowlist + 冷启动可复现 `.olean` 编译 + 全闭包独立内核 replay（拒绝 `isUnsafe`/非白名单 axiom/`sorryAx`/`partial`）被消费。任何 pin 更新或一方补丁都要"`trusted/` 内的人工审查 diff"（docs/architecture.md Pass 2 段落）。
- **`vendor/minirust/`**：第二个语义权威，`correspondence/Anneal/MiniRust/`（9 文件、58 anchors）提供 correspondence proofs 锚定（docs/architecture.md 仓库布局 + README.md 原则 2）。即参考模型从单一（lean-miri）演化为"双权威互补"：README.md:127-131 明载 refinement proofs against `lean-miri` 与 correspondence proofs anchored to `MiniRust` 并行。
- **`experimental/anneal-cpp/`**：C++ 支线的孵化器。docs/site 中相关叙述：docs/architecture.md:690-693 明载 "The experimental C11/C++20 semantics and proof-theory prototypes live in the isolated `experimental/anneal-cpp/` incubator **rather than** `trusted/lean/` or `theory/`"——即扩展第二语言时**不**扩张 TCB，而是另起隔离容器；配套 `tools/anneal-clang-dump`（Clang 抽取器）与 `Trusted.Framework/Link.lean` 的跨语言 gap 擦除设计（`CrossLangLinkedTheorem`）为未来合并铺路。隔离由 `ci/check_experimental_isolation.py` 强制（docs 中多处引用；`ci/check_experimental_isolation.py:253-255` 甚至把自身豁免清单都写成显式数据）。

## 7. ci/ `*_tests` 命名模式的含义

`ci/` 目录呈现两层包裹结构：`ci/check_*.py` 是门禁检查器本体；其下 `ci/<checker>_tests/` 目录与 `ci/test_*.py` 是**检查器自身的测试**（如 `ci/check_pr_hygiene_tests/`、`ci/ci_workflow_tests/`、`ci/test_run_anneal_check.py`、`ci/test_check_pass2_canaries.py`）。叠加 `ci/checks.toml` 中 `anneal-ci-tests` check 以 `ci/**` 为输入且校验"exclude 不得掩蔽必需文件"（`ci/check_pass2_canaries.py:1236-1265`），形成"**门禁检查器本身被测试与清单双重复核**"的递归结构。这与 §5 的共同模式一致：连"执行门禁的代码"也被纳入门禁的强制范围。该命名模式的出现时间未见记载，但其存在与 testing-architecture.md 的 Wave 0-2A "guard/catalog" 词汇（1099 guards、adversarial fixtures、polarity locking）互相印证。

## 8. 结论与未决问题

**可考的演化主线**（均有文档出处）：

1. 仓库归属：zerocopy 内嵌（V1→V2）→ 独立仓库（0.2.0-alpha.14 为 cutover 高水位）。
2. 信任结构：混合 `trusted/` → Ring-0/Ring-1 + two-zone（31,016 LOC 迁出）。
3. 语义正确性：人审语义 → correspondence-first + Pass 2 内核自证（规划中）。
4. 门禁形态：ad-hoc 布尔/临时检查 → 封闭类型、witness lock、依赖格、lockstep CI。
5. 理论组织：单体 `theory/Anneal.lean` → demand-driven 领域伞 + canary 解耦。
6. 测试形态：TCB 内嵌单体测试 → 独立 zone + 语料库 + 检查器自测。
7. 覆盖范围：Profile v1 标量 → v2 指针/堆/递归 → v3 Tree Borrows（预留）。
8. 语言野心：Rust-only → C/C++ 隔离孵化（到期 2027-01-20）。

**未见记载、无法从本仓库文档回答的问题**：V1/V2 的具体架构与失败教训（仅在 zerocopy 历史中）；Ring 分层的引入时间与中间形态；`trusted/` 目录在各阶段的文件级变迁；docs 三层治理文档（Why/What/How）的确立时间。如需补齐，需要访问 `google/zerocopy` 与 `google/anneal` 的完整提交历史。

---

*报告仅基于本地只读检查生成；所有引文出处以上文文件路径标注为准。*
