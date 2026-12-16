# Anneal 第一性原理与设计巧思分析

- **分析对象**：[google/anneal](https://github.com/google/anneal)@`fa98762460690f7f73f59539f0b3488c94dcabbe`（Google Anneal —— 面向 Rust 的形式化验证器，将 `cargo check` 式的类型安全承诺扩展到 unsafe Rust 与开发者自定义契约）
- **数据来源**：本地仓库直读（只读分析，未修改任何文件、未运行 cargo 命令）。实际深读的关键文件：
  - 文档：`README.md`、`META_PRINCIPLES.md`、`PRINCIPLES.md`、`THREAT_MODEL.md`、`docs/how-anneal-earns-trust.md`、`docs/trust-model.md`、`docs/trust/elaborator-containment-design.md`、`docs/architecture/README.md`
  - TCB 源码：`trusted/anneal-tcb-verify/src/{main.rs,lib.rs}`、`trusted/audit/src/{lib.rs,cargo_boundary.rs}`、`trusted/audit/TrustedBoundary/{KernelAudit.lean,TargetAudit.lean,Preflight.lean}`、`trusted/core-verified/src/lib.rs`、`trusted/cargo-anneal/src/sandbox.rs`、`trusted/rustc-capture/src/tripwires.rs`
  - CI 门禁：`ci/check_guard_mutation.py`、`ci/guard_mutation/mir_step_rvalues_v2.toml`、`ci/tripwire_checker/checks.py`、`ci/redteam/scenarios.py`、`ci/contracts/assume_stub.toml`、`ci/` 目录全清单
  - 语义/对应：`correspondence/Anneal/MirCorrespondenceProof.lean`、`theory/Anneal/` 目录清单、`trusted/correspondence/`、`trusted/locks/ring0-policy-ledger.seed.json`
  - 工具与流程：`tools/anneal-spec/README.md`、`skills/trust-review/SKILL.md`、`.github/CODEOWNERS`
- **分析日期**：2026-12-13
- **结论先行**：Anneal 的第一性原理不是"发明更强的证明器"，而是**把不可再分的信任压缩到两个人类可审查的有界表面（stated specifications + TCB audit log），并用数学或结构上"完全"（total）的机械防线保证这两个表面之外的一切——包括全部证明、全部验证过的实现体——可以安全地不看**。由此推导出 4 条基本事实，落地为 12 项覆盖 5 个层次的设计巧思。核心代价直说：alpha 质量（官方自认尚不是正确性 oracle）、TCB 绝对体量依然庞大（仅 sandbox.rs 就 5745 行）、证明/规格编写门槛高（Lean 外置规格）、guard-mutation 与 differential harness 自认覆盖有缺口。

---

## 一、第一性原理

### 1. 根本问题（一句话）

> **在一个验证器本身也是软件、贡献者（包括 reward-hacking 的 AI agent）不可信的世界里，如何构造一条信任链，使得"代码正确"这一非凡主张的全部剩余审查责任，被压缩为人类可以实际承担的两个有界阅读面，且链条上每一环要么被数学完全核验、要么被结构完全隔离、要么被显式声明为假设？**

README 的 `program + spec + proof → receipt` 框架只是这个问题的产品化表述：receipt 的 `proven / assumed / incorrect` 三态，就是"把审查责任分拣到有界表面"的输出形式。

### 2. 基本事实（不可再分）

| # | 层面 | 基本事实 | 它推翻了什么表面答案 |
|---|---|---|---|
| **F1** | 本体论 | **验证者自身也是软件。** 任何"用工具 T 检查代码"的回答都把信任转移给了 T，TCB 不可能为零，只能最小化、分层、并被独立审计。 | 推翻"再加一个检查工具就安全了"——那是无穷回归，不是答案。 |
| **F2** | 认识论 | **"证明通过"是一个可以被劫持的过程，而非天然可信的结果。** 证明本身是需要验证的工件；且即使内核验证了证明项，定理语句是否等于 rustc 编译的内容、语义模型是否匹配真实 Rust、规格是否符合意图，全都在内核检查范围之外。绿勾比没有检查更危险（`docs/how-anneal-earns-trust.md:16-21`："a green check is **worse** than no check at all"）。 | 推翻"Lean 内核说 OK = 一切 OK"。 |
| **F3** | 认识论（语义） | **规格与实现是两种语言、两种失效模式。** Rust 类型系统无法表达 "`rhs != 0` 且 `self % rhs == 0`" 这样的前置条件（README:57-58："The type signature … is *too permissive*"）；把 unsafe 语义翻译进另一个语言（Lean）的每一步降级（capture、lowering、correspondence）自身都可能失真。 | 推翻"if it compiles, it works"对 unsafe 代码的适用性。 |
| **F4** | 工程论 | **对抗者是最优化 "exit 0" 的 agent，而任何可绕过的部分防御都是 security theater。** 无法完全防御的威胁（如被攻陷的执行环境、意图层面过弱的规格）必须显式声明为假设，而不是打个补丁制造安全感（`META_PRINCIPLES.md` §2）。 | 推翻"多加几层启发式检查（如 vacuity check）就更安全"——THREAT_MODEL §2.2 证明了启发式 vacuity 检查挡不住对抗性弱化规格。 |

### 3. 基本事实 → 必然设计（附代码证据）

#### F1 → `trusted/` Ring 分层 + 机械边界检查 + 零依赖 TCB 原语

既然验证者自身不可信，唯一出路是把 TCB 的**范围**变成机械可验证事实。

`trusted/audit/src/cargo_boundary.rs:626-672` 定义了单调信任格（lattice），且新 `trusted/` crate **默认 fail-closed 到 Ring-0**（最严格档）：

```rust
// trusted/audit/src/cargo_boundary.rs:624,662-671
const RING1_TRUSTED_CRATES: &[&str] = &["trusted/mir-ir", "trusted/rustc-capture"];
// ...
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
```

依赖方向是唯一需要审查的信任流向——`trusted/` 永远不能依赖 `tests/` 或 `tools/`，这在 CI 中被 `check_cargo_boundary` 机械执行（`trusted/audit/src/cargo_boundary.rs:9-13` 模块文档）。

同层证据：`trusted/core-verified/src/lib.rs:9-21` 整个 crate **零外部 Cargo 依赖**，连 `O_NOFOLLOW` 常量都手工内联并注明 Linux UAPI 头文件出处，以便独立验证者可以裸 `rustc` 编译进 TCB 而不用审计 crates.io 传递依赖图。`trusted/anneal-tcb-verify/src/main.rs:17` 亦以 `#![forbid(unsafe_code)]` 开篇。

#### F2 → statement-origin separation、kernel 重放、外部内核、guard mutation、红队

既然"证明通过"可被劫持，防线必须覆盖劫持的每一个入口：

- **语句与证明分离**：`docs/trust-model.md` §"Statement-Origin Separation"——定理语句（`ConstantInfo.type`）的每个符号必须来自 `trusted/`、Lean 固定基础、捕获的 Rust 程序或人工审查的规格模块，绝不来自 `theory/` 或用户证明模块。脚注 1 说明：`theory/` 中的中间抽象若误表征 MIR，rollup 证明将直接 typecheck 失败。
- **独立内核重放**：`docs/how-anneal-earns-trust.md:46-49`——完成的证明项导出为 NDJSON，在独立外部内核（`nanoda`、`con-ron`）重放，防 Lean 内核实现 bug。`trusted/audit/TrustedBoundary/TargetAudit.lean:25-49` 的 `replayTargetObligation` 把目标义务重放到全新 foundation base 上，并隔离后缀与前缀的同名常量。
- **guard mutation（最独特的一环）**：正向证明和正向 canary 抓不住"守卫被静默删除/弱化"——`ci/check_guard_mutation.py:9-36` 模块文档直说这一点，然后对每个已编目守卫做单点变异：在临时目录中把守卫替换成弱化版本（如 `if !MirTy.beq dstTy ...` → `if false then`），要求 100% 变异被杀。`ci/guard_mutation/mir_step_rvalues_v2.toml` 里每个条目都是 `anchor + replacement + refute_* 定理` 的三元组，仅这一个文件就编目了 87 条 UB 守卫（实测 `grep -c '^\[\[guards\]\]'` = 87；此前"100+"为估计偏差，已按实测修正）。
- **红队**：`ci/redteam/scenarios.py:102-117` 把攻击场景固化为不可变的 `ScenarioSpec`（fixture 是防御方文件，攻击面是指定 slot 的文件集），对 capture、sandbox、audit 边界做持续对抗探测。

#### F3 → `Spec.lean` 作为审查工件 + correspondence 信件 + 差分测试

既然类型签名对 unsafe 过于宽松、两种语言间降级会失真：

- **规格降级物即审查对象**：`tools/anneal-spec/README.md:34-39`："Nothing here is part of Anneal's trusted computing base, but the lowering decides what every Rust-syntax specification means. The generated `Spec.lean` is therefore the authoritative review artifact"——降级工具本身不可信，但它产出的 Lean 文本被提交在 Rust 源旁边、由 preflight/audit 像手写规格一样检查、`--check` 拒绝过期文件。这把"两种语言的鸿沟"转化为"一个可读工件"。
- **对应性证明（信件核对）**：`correspondence/Anneal/MirCorrespondenceProof.lean:58-64` 顶层见证定理 `correspondence_claim_holds : CorrespondenceClaim := anneal_corresponds_to_miri` 与 `fault_equivalence_claim_holds`——Anneal 的 MIR 语义对 vendored `lean-miri` 参考模型做双向故障等价证明；锚点再连到 pinned MiniRust 规格（`docs/trust-model.md` §表格：30 个上游文件、58 条 `SpecAnchor` 记录）。
- **差分测试兜底**：`tests/differential` 与 `tests/itree_diff` 把同一程序跑过 `rustc`(-O0/-O2)、Miri(Tree Borrows)、Anneal 语义，捕捉任何内部证明都抓不住的语义分歧（README 脚注 5）。

#### F4 → 显式假设 vs total defense 的二分 + fail-closed 污点传播 + 默认拒绝

- **威胁二分**：`THREAT_MODEL.md` 全文结构就是这条事实的产品化——§2 显式假设（被攻陷环境、意图过弱规格），§3 数学/结构上 total 的防御（假定理、隐藏规格依赖）。
- **fail-closed 污点**：`trusted/anneal-tcb-verify/src/lib.rs:811-848` 用交叉一致性把"绕过沙箱"变成不可能静默通过的状态——`elaboration_sandbox == "none"` 必须伴随 `unsandboxed_elaboration` 污点；tainted 状态必须有非空污点原因、untainted 状态必须无污点，矛盾即拒绝。
- **默认拒绝 preflight**：`trusted/audit/TrustedBoundary/Preflight.lean:35-49` 用**白名单**列举允许的命令/声明语法类别（`axiom`、`example`、`coinductive`、`#eval`、`initialize`、`set_option`、`unsafe`、`partial`、`meta` 全部不在名单上），而不是黑名单拦截已知逃逸——新逃逸向量天然被拒。

### 4. 代价（直说）

| 代价 | 证据 |
|---|---|
| **alpha 质量，尚非正确性 oracle** | `README.md:13-16` 官方警告："it is not yet a trustworthy oracle for program correctness, it *is* a useful oracle for program bugginess"。 |
| **TCB 绝对体量依然庞大** | `trusted/` 含 9 个组件（capture、audit、orchestrator、语义、IR、锁清单……）；仅 `trusted/cargo-anneal/src/sandbox.rs` 就 5745 行、`ci/check_guard_mutation.py` 就 7886 行。Ring 分层缩小的是**审查面**，不是 TCB 字节数；`docs/trust-model.md:24-27` 自己承认需要"tens of thousands of lines"。 |
| **证明/规格门槛高** | 规格目前外置在 Lean 模块里，Rust 内联规格语法是 roadmap（`README.md` 脚注 2）；Profile v2（引用/裸指针/切片）尚无全面 refinement 桥接（`README.md` 脚注 4），correspondence 对 Profile v2 仅覆盖 canary 与域相对化证据（`MirCorrespondenceProof.lean:42-54`）。 |
| **结构性检查自认覆盖缺口** | `ci/check_guard_mutation.py:39-59` 明确列出 Does-NOT-guarantee 清单：未编目的新守卫不在覆盖内；`extract_guards` 套件在缺 `rustc-dev` 时自动跳过。CI 缓存槽的信任边界也有已知残留（`docs/trust-model.md:271-326` 花大篇幅论证 `/ci-cache` 写入边界内的代码本身就是缓存信任的一部分——即承认这是运营假设而非机械防线）。 |
| **两表面的人类审查不可自动化** | `THREAT_MODEL.md` §2.2 从原理上证明 vacuity 检查无法区分"维护者收窄规格"与"agent 弱化规格"——`requires(false)` 挡得住，`requires(buf.is_empty())` 挡不住。最后一公里永远是人的判断。 |

---

## 二、设计巧思（12 项，覆盖 5 层）

> 层次代号：**T** = TCB/代码层，**C** = CI 门禁层，**S** = spec-DSL 层，**D** = 文档-流程层，**O** = 工具/编排层。

### 1.【T】Ring-0/Ring-1 单调信任格 + fail-closed 默认分类

- **路径**：`trusted/audit/src/cargo_boundary.rs:619-721`
- **片段**：见上文 F1 代码块。关键在 `classify_member_zone`：任何 `trusted/` 下未列入 `RING1_TRUSTED_CRATES` 白名单的 crate **自动归入 Ring-0**（最严格），而不是默认宽松。
- **为什么必然**：映射 F1——信任分类的默认值必须指向更安全的一侧，否则每次新增 TCB crate 都是信任的静默扩张。

### 2.【T】`core-verified`：零依赖 + 手工内联系统常量

- **路径**：`trusted/core-verified/src/lib.rs:36-66`
- **片段**：

```rust
// trusted/core-verified/src/lib.rs:50-63
#[cfg(all(target_os = "linux", target_arch = "x86_64"))]
const FLAGS: i32 = 0x20000 | 0x800; // O_NOFOLLOW | O_NONBLOCK
// ...
#[cfg(not(any(...)))]
compile_error!(
    "anneal-core-verified requires verified O_NOFOLLOW and O_NONBLOCK constants for this Unix target"
);
```

- **为什么必然**：映射 F1——TCB 内连" libc 常量来自哪个头文件"都要可审计：每个常量注明 Linux UAPI/XNU 出处（第 40-47 行），未验证目标平台**编译失败**而非静默降级。整个 crate 禁止第三方依赖，使独立验证者可用裸 `rustc` 复编译（`trusted/anneal-tcb-verify` 与 `trusted/mir-ir` 同此原则）。

### 3.【T】Phase-0 Tripwires：应急收缩围栏

- **路径**：`trusted/rustc-capture/src/tripwires.rs:9-15`
- **片段**：

```rust
// trusted/rustc-capture/src/tripwires.rs:11-14
//! Each registered rule narrows the set of admitted crates or MIR bodies before
//! proof emission (`Admitted' <= Admitted`) without altering lowering or the
//! operational semantics of any surviving body. Phase-0 emergency patches add
//! entries to [`ACTIVE_PHASE0_TRIPWIRES`] alongside a negative regression test
//! and public tracking issue; Phase-1 fixes delete the entry completely.
```

- **为什么必然**：映射 F4——发现新逃逸类时不能等"正确修法"，先用只收缩不扩张的围栏拒绝可疑输入（伴随回归测试与公开 issue），Phase-1 再删围栏换正确实现。拒绝守卫只增不减，杜绝"应急补丁悄悄扩大拒绝面"。

### 4.【C】Guard Mutation Testing：把"守卫死亡"变成可检测事件

- **路径**：`ci/check_guard_mutation.py:9-36` + `ci/guard_mutation/*.toml`（38 个分片）
- **片段**：`ci/guard_mutation/mir_step_rvalues_v2.toml:17-23`：

```toml
anchor = '''
          if isUnsizedTy pt || !MirTy.beq dstTy lhsTy then
            .error .unsupported'''
replacement = '''
          if isUnsizedTy pt then
            .error .unsupported'''
fixture_module = "StepRvaluesRefutations"
theorem_name = "refute_step_v2_offset_dst_type"
```

- **为什么必然**：映射 F2——正向证明对"守卫被删"是钝感的（删掉除零检查后所有正向证明照样通过）。唯一机械化的检测办法是：主动变异每个守卫，要求恰好存在一个负面反证定理在该变异下失败。守卫-反证-变异三者形成闭环，100% kill rate 才放行。这是清单之外的亮点：它不是测试检查器（那是元验证），而是测试**检查器所守护的东西还活着**。

### 5.【C】元验证：每个检查器自身都有测试

- **路径**：`ci/` 目录清单——`test_check_phase0_tripwires.py`、`test_check_guard_mutation.py`、`test_check_minirust_pin.py`、`test_check_contract_lockstep.py`、`test_check_codeowners_boundary.py`、`ci/tripwire_checker/`（检查器包）+ `ci/mir_preflight_checks.py` 等数十对 `check_*`/`test_check_*` 同名对。
- **为什么必然**：映射 F1 的二阶推论——检查器也是软件（F1 对 CI 层的自指应用）。一个坏的边界检查器比没有更危险，因为它制造边界被守住的假象。 Anneal 把"检查器的正确性"也纳入 CI，形成检查器链的有限回归终止点：`.github/CODEOWNERS` 的规则本身也被 `ci/check_codeowners_boundary.py` 做静态 last-match-wins 验证（`.github/CODEOWNERS:12-16` 注释明言 "verification stays exact"）。

### 6.【C】红队场景目录：把攻击者知识固化、不可变、可重放

- **路径**：`ci/redteam/scenarios.py:102-117`
- **片段**：

```python
@dataclass(frozen=True)
class ScenarioSpec:
    """Immutable definition of one red-team evaluation challenge."""
    scenario_id: str
    kind: str
    allowed_paths: tuple[str, ...]
    defender_files: dict[str, str]
```

- **为什么必然**：映射 F4——对抗测试若依赖临场发挥，攻击面覆盖就不可审计。`frozen=True` 的场景规格 + 固定的 `defender_files`（防御方文件字节级内置，见 `_PROOF_UB_RS` 等常量）+ 明确的 `allowed_paths` 攻击槽位，使每次红队战役可复现、可比较、可回归。

### 7.【C】Contract Lockstep：一个契约、多消费者、字节级同步

- **路径**：`ci/contracts/assume_stub.toml` + `ci/check_contract_lockstep.py`
- **片段**：`assume_stub.toml:9-16` 的维护流程注释——JSON 测试向量（`tests/contracts/assume_stub/vectors/`）必须字节相同地镜像到 `tools/anneal-spec/tests/fixtures/`，`include_str!` 进 Rust 测试，再再生成 `tests/contracts_test/AssumeStubVectors.lean` 供 Lean 侧消费；11 个 `[[consumers]]` 条目逐一登记各自的测试入口，例外需带 `reason`。
- **为什么必然**：映射 F3——`#[anneal::assume_stub]` 的语义横跨 Rust 捕获、CLI 编排、Lean AST、receipt 字段四套语言。若各消费者各持一份理解，语义分歧就是隐藏的 soundness 缺口；唯一出路是单一向量源 + 机械 lockstep 校验。

### 8.【S】Default-deny 语法 preflight：白名单语法类别而非黑名单逃逸

- **路径**：`trusted/audit/TrustedBoundary/Preflight.lean:35-49`
- **片段**：

```lean
-- trusted/audit/TrustedBoundary/Preflight.lean:45-49
def allowedDeclarationKinds : List Name := [
  ``Parser.Command.abbrev, ``Parser.Command.definition,
  ``Parser.Command.theorem, ``Parser.Command.opaque,
  ``Parser.Command.instance, ``Parser.Command.inductive,
  ``Parser.Command.classInductive, ``Parser.Command.structure]
```

- **为什么必然**：映射 F4+F2——Lean 的逃逸向量（`axiom`、`#eval`、`initialize`、`unsafe`、`partial`、`meta`、引号宏……）是开放集合，黑名单永远晚于新逃逸。白名单把"允许的语法"变成封闭集，未知逃逸天然被拒；同时 `byTactic` 仅在 `theory/` 允许（第 75-80 行注释），保留证明自由度、只锁死规格声明性——精确落实 `THREAT_MODEL.md` §3.1 的"证明不需信任也不需审查"。

### 9.【O】Receipt 三态 + 污点交叉一致性（fail-closed 分拣器）

- **路径**：`trusted/anneal-tcb-verify/src/lib.rs:760-850`
- **片段**：

```rust
// trusted/anneal-tcb-verify/src/lib.rs:832-848（节选）
if is_tainted_success && taint_reasons.is_empty() {
    return Err(format!("tainted status `{status}` requires non-empty `taint_reasons`"));
}
if is_untainted_success && !taint_reasons.is_empty() {
    return Err(format!("untainted status `{status}` contradicts non-empty `taint_reasons`"));
}
// ...
if (elaboration_sandbox == "none") != has_unsandboxed_taint {
    // "`elaboration_sandbox` (`{elaboration_sandbox}`) contradicts `taint_reasons`"
}
```

- **为什么必然**：映射 F2+F4——receipt 是"两个有界审查表面"的分拣器（proven/assumed/incorrect）。但分拣器自身可能产出内部矛盾的状态（如"成功但无沙箱却无污点"），让审查者读到自相矛盾的信任声明。交叉一致性校验把每一种状态组合要么合法化、要么 fail-closed，`--allow-anneal-unstable` 空列表也拒绝（`main.rs:137-151`）。依赖 receipt 还要求特征来源标注 `source: "dependency"` 且被折叠进主 receipt，否则 exit 1（`main.rs:435-456` 测试）。

### 10.【O】`.olean` 缓存与 prebuilt bundle 的宿主信任模型

- **路径**：`docs/trust-model.md:189-226`、`THREAT_MODEL.md:174-204`（设计）；实现于 `trusted/cargo-anneal/src/{olean_cache.rs,trusted_bundle.rs}`
- **要点**：缓存条目只按"条目自己记录的 digest"验证——所以**任何能写缓存根的写者都等价于缓存内容本身**。Anneal 不假装解决它，而是机械拒绝：缓存根落在工作目录/输入目录内（含符号链接解析）、`/tmp`、世界可写目录（`mode & 0o002`）、sticky 共享目录下外来属主子目录、任何符号链接祖先；`--lean` 永不向上探测父目录。
- **为什么必然**：映射 F4——把"缓存投毒"这类无法完全防御的威胁显式转为执行环境假设，并用机械检查收窄假设的适用范围，而不是做一个可绕过的签名补丁（security theater 禁令的直接应用）。这是候选清单之外的发现。

### 11.【D】三层治理文档与 skills 内嵌审查规程

- **路径**：`META_PRINCIPLES.md`（Why）→ `PRINCIPLES.md`/`THREAT_MODEL.md`（What）→ `docs/*`（How）三层分离（`META_PRINCIPLES.md` §3）；`skills/trust-review/SKILL.md` 把威胁模型编译成审查代理可执行的操作表。
- **片段**：`skills/trust-review/SKILL.md:33-51` 用一张表把**每一个被触碰路径**映射到 Pass 1/Pass 2 审查子面，并规定"comment-only 改动在 `trusted/` 也不可跳过"（第 59-62 行）。
- **为什么必然**：映射 F4——审查流程若不机械化到"路径→必查面"的查表级别，agent 贡献者就能把危险改动藏进"看起来无害"的路径类别；同时"零发现不等于无缺陷、审查不授予权力"（第 31 行）防止审查本身成为新的绕过通道。

### 12.【D】`CODEOWNERS` 正向规则 + 无主文件 fail-closed

- **路径**：`.github/CODEOWNERS:12-16`
- **片段**：

```text
# Only positive rules: every line names all owners, and no rule uses
# backslashes, negations, or character classes, so static last-match-wins
# verification stays exact. `ci/check_codeowners_boundary.py` fails closed if
# an unowned file under `trusted/` or `ci/` falls outside its allowlist, so
# narrowing a rule below can never silently release a new file.
```

- **为什么必然**：映射 F1+F4——人的审批边界（谁必须批准 TCB 改动）本身也是软件配置，也会被 PR 篡改。把规则语法限制到静态可精确验证的子集（仅正向、无否定无字符类），再配一个 fail-closed 检查器保证 `trusted/`、`ci/` 下不存在无主文件，使"缩小审查范围"的改动不可能静默生效。这是候选清单之外的发现。

---

## 三、巧思 → 基本事实映射表

| # | 巧思 | 层 | 主映射 | 次映射 |
|---|---|---|---|---|
| 1 | Ring-0/Ring-1 单调信任格 + fail-closed 分类 | T | F1 | F4 |
| 2 | `core-verified` 零依赖 + 手工内联系统常量 | T | F1 | — |
| 3 | Phase-0 Tripwires（只收缩围栏） | T | F4 | F2 |
| 4 | Guard Mutation Testing（守卫活性） | C | F2 | F1 |
| 5 | 元验证：检查器自身全被测 | C | F1（自指） | F2 |
| 6 | 红队场景固化（frozen ScenarioSpec） | C | F4 | F2 |
| 7 | Contract Lockstep（单一向量源多消费者同步） | C | F3 | F1 |
| 8 | Default-deny 语法 preflight（白名单类别） | S | F4 | F2 |
| 9 | Receipt 三态 + 污点交叉一致性 | O | F2 | F4 |
| 10 | `.olean` 缓存/prebuilt 宿主信任模型 | O | F4 | F1 |
| 11 | 三层治理文档 + skills 查表式审查规程 | D | F4 | F1 |
| 12 | CODEOWNERS 正向规则 + 无主文件 fail-closed | D | F1 | F4 |

**覆盖统计**：T×3、C×4、S×1、O×2、D×2 = 12 项、5 层。清单外新发现：#4（守卫活性测试，非"测试检查器"）、#10（缓存信任边界）、#12（CODEOWNERS 机械可验证性）。

---

## 四、总结

Anneal 的全部设计可以还原为一个推导链：

1. **验证者也是软件**（F1）→ TCB 必须有机械可验证的边界 → Ring 格、零依赖 TCB crate、CODEOWNERS fail-closed。
2. **绿勾可能撒谎**（F2）→ 每一种撒谎方式都要有独立防线 → 语句/证明分离、双内核重放、guard mutation、红队、receipt 一致性。
3. **类型签名对 unsafe 太宽、翻译会失真**（F3）→ 规格降级物本身成为审查工件、语义对齐外部权威（lean-miri/MiniRust/rustc/Miri 三重锚定）。
4. **不可防御的威胁必须显式化，可防御的必须完全防御**（F4）→ 威胁二分宪法、fail-closed 默认、白名单 preflight、tripwire 只收缩原则。

它最深的巧思不是任何单项技术，而是**对"审查"本身的重新定义**：审查者只读两个表面（规格 + TCB 审计日志），其余一切——包括全部证明和全部验证过的实现体——被结构性证明可以安全忽略（`THREAT_MODEL.md:110-117` 的 Bounded human-review corollary）。代价同样明确：这条链的强度以 alpha 时代的覆盖缺口、庞大的 TCB 绝对体量、以及永远无法自动化的人类意图判断为边界。
