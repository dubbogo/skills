# anneal → py2rust 可合并内容评估报告

| 项 | 内容 |
|---|---|
| 分析对象 | ① [google/anneal](https://github.com/google/anneal)@`fa98762460690f7f73f59539f0b3488c94dcabbe`（squash 历史）② 本仓库 `py2rust`/`x2rust` Skill 包 |
| 数据来源 | anneal 侧：本目录五份六角度分析报告（架构实现 / 架构演化 / 基础层与领域模型演化[完整史镜像版] / 代码质量 / 技术栈 / 第一性原理与设计巧思），全部结论有文件级证据；py2rust 侧：全包 33 个文件逐文件通读（SKILL.md、15 个主包 reference、13 个 web-service 专档文件、12 个脚本、agents/openai.yaml） |
| 分析日期 | 2026-12-13 |
| 任务口径 | **只评估不动手**：给出"可合并项 → py2rust 落点文件"映射与优先级，不修改 py2rust 包 |

## 结论先行

anneal 对 py2rust 的可合并价值**不在代码，而在"把人工纪律机械化成门禁"的方法与产物形态**。两者共享同一条设计哲学——"防假绿"（anneal：*"a green check is worse than no check at all"*，docs/how-anneal-earns-trust.md；py2rust：*"测试全绿但实际全走 Python，不构成迁移通过"*，references/correctness.md §3.1）。py2rust 在"行为等价证据"一侧已经很强，但在"迁移工具链自身的可信性"一侧存在 8 项系统性空缺（无 tripwire 持久化、无检查器自测、无 unsafe/FFI 审查、无规格书写纪律、无对抗审查、无回执产物、无依赖边界机械检查、无威胁模型）——anneal 恰好对每一项都有成熟做法。

**评估结果：12 项可合并（P0×4 / P1×5 / P2×3），4 类不建议合并。** 全部以"改写为新 reference 文档"形态落地，无需引入 anneal 任何代码依赖；合并总成本约等于新增 5~7 个 Markdown 文件 + 对 3 个既有文件的增补，属于低成本高收益。

---

## 1. py2rust 现状速览与空缺

py2rust 已有体系（出处均为包内文件）：

| 已有能力 | 出处 |
|---|---|
| 三类证据缺一不可（行为测试 / Python oracle 差分 / 真实入口身份） | SKILL.md §4、references/correctness.md §3.1 |
| 比较器负控与变异验证（红性证据） | references/implementation.md §5.5、web-service/methodology.md §9、task-contract.md |
| 门禁命令模板与 PASS/FAIL/BLOCKED/NOT_RUN 记账 | references/gates.md §7 |
| 任务契约（执行模式三档、CONTINUE/CORRECT/HOLD） | references/task-contract.md |
| 跨会话状态（PORT-PLAN/DECISIONS/PORT-STATUS + 快照哈希） | references/state.md §9 |
| provenance 导入纪律（源 SHA-256 + 改编范围 + 验证边界） | references/provenance.md、web-service/provenance.md |
| 统计纪律（N=R+F+E）与 12 字段交付模板 | references/reporting.md §10、delivery.md §11 |
| 脚本级机械门禁（契约指纹、零差异晋升、退出码语义） | scripts/web-service/record_parity_py.py、parity_diff.py 等 |

**系统性空缺**（对照 anneal，逐项在后文给出合并方案）：

| # | 空缺 | py2rust 现状证据 |
|---|---|---|
| G1 | 已知坑没有持久化 tripwire，负控靠临时变异 | pitfalls.md 只是文档不是可执行检查 |
| G2 | 检查器/脚本自身无持续自测（元验证） | 脚本仅在合成夹具上验证过一次（web-service/provenance.md"验证边界"） |
| G3 | 无 unsafe / FFI / 桥接层内存安全审查条款 | packaging.md 只谈 GIL 与生命周期语义 |
| G4 | 无规格（契约）书写纪律：防回声、防空洞、防弱化 | golden 铁律存在，但"如何写契约"无规范 |
| G5 | 无对抗性信任审查与威胁模型 | 安全相关仅敏感信息纪律（semantics.md 末段） |
| G6 | 无 receipt/回执类防篡改产物 | 证据是文件+哈希，无三态分拣与交叉一致性 |
| G7 | 依赖引入无机械边界检查（license/审计） | planning.md §4.2 只要求文字列明 |
| G8 | web-service 专档完全没有性能门禁 | 专档各文件未见 bench 判据 |

---

## 2. 可合并项映射总表（12 项）

| 优先级 | # | anneal 资产（证据） | 对应 py2rust 空缺 | 建议落点 | 合并形态 |
|---|---|---|---|---|---|
| **P0** | M1 | Phase-0/1 Tripwire 纪律：`trusted/rustc-capture/src/tripwires.rs:9-15`（只收缩围栏+负回归+公开 issue，Phase-1 删围栏）+ 通用库 `ci/tripwire_checker/`（checks.py/parsers.py/repo_view.py，纯标准库） | G1 | 新 `references/tripwires.md`；`pitfalls.md` 的坑表升级为"坑→tripwire 编号→绑定测试"结构；`gates.md` 增一条门禁 | 改写文档（思想+流程+判据） |
| **P0** | M2 | 元验证：`ci/` 下数十对 `check_*` / `test_check_*` 同名配套；`ci/check_guard_mutation.py`（守卫活性测试：变异每个守卫要求 100% kill） | G2 | 新 `references/verifier-selftest.md`；`scripts/web-service/` 各脚本补自测夹具约定；`gates.md` 增"检查器自身过自测"门 | 改写文档 + 脚本约定 |
| **P0** | M3 | spec-authoring 防空洞规格纪律：`skills/spec-authoring/SKILL.md`（Body-last 规格考古：≥2 个非实现信道合成契约；anti-echo 审计；规格与证明分离冻结） | G4 | 新 `references/spec-discipline.md`；`implementation.md` §5.1（固定参考）与 `web-service/contracts.md` 引用之 | 改写文档（去 Lean 化，保留方法论） |
| **P0** | M4 | boundary-audit 盲发前边界审计：`skills/boundary-audit/SKILL.md`（unsafe/extern/asm!/naked_asm!/taint 触发盲审 + 三桶分诊：修/记录假设/收窄声明） | G3 | 新 `references/boundary-audit.md`（适配 PyO3/maturin 桥接场景）；`packaging.md` §6 增触发条款与链接 | 改写文档 |
| **P1** | M5 | trust-review 对抗审查：`skills/trust-review/SKILL.md`（每触碰路径→必查子面查表；comment-only 也不豁免；"零发现≠无缺陷"） | G5 | 新 `references/trust-review.md`（迁移信任面：oracle、shim、门禁脚本、golden 的对抗审查）+ 简版威胁模型章节 | 改写文档 |
| **P1** | M6 | Receipt 三态回执 + 交叉一致性：`trusted/anneal-tcb-verify/src/lib.rs:760-850`（proven/assumed/incorrect 分拣 + 污点与非空原因互斥校验、fail-closed） | G6 | 新 `references/receipt.md`；`delivery.md` 12 字段模板增补回执字段（R/F/E 统计、BLOCKED 原因、快照哈希链）；`state.md` 对接 | 思想移植 + 既有模板增补 |
| **P1** | M7 | Contract lockstep 单源多消费者同步：`ci/contracts/assume_stub.toml` + `ci/check_contract_lockstep.py`（一份向量→Rust include_str!→Lean fixture 三方字节锁步，例外须带 reason） | G4 的工程化 | `web-service/contracts.md` 增补 lockstep 章节（语义矩阵 semantics.md = parity 判定脚本 = 测试夹具三方同步） | 既有文件增补 |
| **P1** | M8 | 依赖边界机械检查思想：`trusted/audit/src/cargo_boundary.rs:619-721`（声明即规范、fail-closed 分类、覆盖全部依赖表与 lock 来源） | G7 | 新 `references/dependency-boundary.md`（迁移产物的依赖准入：license 合规表、audit 命令、TCB-类似物=桥接层 crate 白名单）；可选配脚本 | 改写文档 |
| **P1** | M9 | change-review 评审收据：`skills/change-review/SKILL.md`（评审 receipt、按风险定评审规模、发现分诊） | task-contract 已有三档，缺"评审产物" | `task-contract.md` 增补"评审收据"节 | 既有文件增补 |
| **P2** | M10 | 红队场景固化：`ci/redteam/scenarios.py:102-117`（frozen ScenarioSpec、不可变 defender 文件、显式攻击槽位）+ `REDTEAM_PROMPT_TEMPLATE.md` | G5 的工程化 | 若实施 M5，配套新 `assets/redteam/` 场景模板 | 模板资产 |
| **P2** | M11 | CI 信任清单：`ci/checks.toml:11-47`（workflow SHA 钉扎、TCB owner、CODEOWNERS fail-closed 门） | gates.md 有"CI 归属证据"，缺信任清单形态 | `gates.md` 增补"CI 信任清单"节 | 既有文件增补 |
| **P2** | M12 | skills 组织模式：`skills/README.md:60-72` 任务路由表 + frontmatter 触发条件 + skill 随 crate 分发（`trusted/cargo-anneal/skills/` include_str! 字节一致，cli.rs:123-143） | 包级惯例参考 | 维护者参考：py2rust 的 SKILL.md 阶段路由已同构，可借鉴"路由表显式化 + 专档与主包联动校验"（anneal 有 `check_skills_and_docs.py` 守护文档与路由一致性） | 惯例参考 |

---

## 3. P0 四项详述（为什么值得、怎么落地）

### M1 Tripwire：把"已知坑"从文档变成机械防线

- **anneal 证据**：tripwires.rs 的核心规则是**围栏只收缩不扩张**——应急补丁新增拒绝规则时必须伴随负回归测试与公开 tracking issue，正确修复落地后（Phase-1）彻底删除围栏条目，杜绝"应急补丁悄悄扩大拒绝面"。`ci/tripwire_checker/` 是零第三方依赖的实现，直接证明了该机制可用轻量库承载。
- **py2rust 落点**：`pitfalls.md` 已经沉淀了按发现层分组的高频坑，但"读过≠不会再犯"。改写为：每个坑分配 tripwire 编号 → 新增迁移单元必须跑 `tripwire check`（静态 grep 陷阱模式 + 绑定回归测试）→ 未绑定测试的已知坑视为 BLOCKED。与 `gates.md` 的记账语义天然兼容。
- **适配成本**：低。纯流程文档 + 一个可选的 grep 型脚本。

### M2 元验证：检查器自身也是软件

- **anneal 证据**：check 与 test_check 成对出现覆盖数十个检查器（CI 目录清单）；更深一层是 **guard mutation**——正向测试抓不住"守卫被静默删除"，所以对每个已编目守卫做单点变异并要求反证定理 100% 失败（check_guard_mutation.py:9-36 明文陈述 Does-NOT-guarantee 边界）。第一性原理报告将其归为 F1 的自指应用："一个坏的边界检查器比没有更危险"。
- **py2rust 落点**：py2rust 已要求"比较器负控"（证明比较器能抓错），但 12 个脚本自身的正确性只有一次性验证。落点为：每个脚本配最小自测夹具（输入→期望退出码），`verifier-selftest.md` 规定"脚本改动必须过自测套件"并把自测纳入 gates 记账。py2rust 语境下的"守卫"对应：parity_diff.py 的退出码语义、record 的契约指纹、preflight 的 CTE 检查——每个都值得一条变异用例。
- **适配成本**：中。文档成本低；夹具积累是长期工作，可从 parity_diff.py 与 record_parity_py.py 两个核心脚本起步。

### M3 规格书写纪律：防回声、防空洞

- **anneal 证据**：spec-authoring 的三条铁律——①**Body-last 考古**：不许读实现体来发明规格，先从 ≥2 个非实现信道（docstring、`# Safety`、类型不变量、调用方）合成契约；②**anti-echo 审计**：规格只是回声式复述实现则产生假信心；③**规格冻结后才开始证明**，规格变更与证明变更分离提交。
- **py2rust 落点**：与 py2rust 哲学完全同构——"Python 侧真实响应=契约，不因为 Rust 这样更合理就改形状"（web-service/methodology.md §1）。缺的正是"契约如何写、如何审"的操作化：落点 `references/spec-discipline.md`，把三条铁律去 Lean 化改写为"golden 契约书写纪律"，并规定契约冻结后 Rust 侧实现才动工、契约变更单独走 DECISIONS。
- **适配成本**：低。方法论直接平移，无语言绑定。

### M4 边界盲审：unsafe/FFI 的发车前独立审计

- **anneal 证据**：boundary-audit 的定位是"verify 成功之后、发布之前"的**盲**审计——证明（对 py2rust 即三类证据）只覆盖定理范围内的东西，真实缺陷常在定理之外：调用方契约、构建旗标、FFI 签名、弱规格。触发条件显式枚举（unsafe/extern/asm!/taint/意外结果），产物是三桶分诊（修 / 记录为假设 / 收窄声明）。
- **py2rust 落点**：py2rust 的迁移产物天然带 PyO3/maturin 桥接层（packaging.md §6），但全包没有任何"unsafe 桥接代码独立审计"条款。落点 `references/boundary-audit.md`：触发条件改写为 PyO3 `unsafe` 块、GIL 边界、`#[pyclass]` 继承、abi3 兼容层；与三类证据的关系明确为**互补不替代**（HTTP 双跑替代不了桥接层盲审）。
- **适配成本**：低-中。

---

## 4. 不建议合并清单（4 类）

| 类别 | 涉及内容 | 不合并理由 |
|---|---|---|
| Lean 形式化本体 | proof-scaling、correspondence/、vendor/minirust、vendor/lean-miri、`Trusted.lean` 语义模型 | py2rust 是迁移方法 Skill，不是验证器；引入 Lean 证明门槛与收益不匹配。planning.md 已把 rocq-of-rust 列为**候选**且"不设为统一前置门槛"（planning.md §4），维持该定位即可。若未来要 formal 选项，单独出专档 |
| Ring 信任格本体 | Ring-0/Ring-1 分层实现、`RING1_TRUSTED_CRATES` 白名单 | py2rust 是单包 Skill，无 TCB 结构可分层；只吸收其思想（fail-closed 默认、声明即规范），不搬实现。M8 中已体现 |
| 重型基础设施 | `ci/engine/`（独立 Rust CI 引擎）、`ci/anneal-lean-run`（cgroup 资源包装器）、`ci/anneal-lsp` shim | 与 Markdown Skill 包形态不符，维护成本倒挂 |
| 60+ CI 检查器实现 | ci/checks/ 下各 checker 的 Python/Rust 实现 | 只取模式（M2/M11），实现需按 py2rust 的 FSC_* 脚本惯例重写，直接搬运会带入其仓库特定假设 |

另注：anneal `skills/source-control/SKILL.md` 自改编自 google/zerocopy（其文内引用 zerocopy 仓库链接），py2rust 的 web-service/collaboration.md 已有等价提交纪律，无需经 anneal 二手中转。

---

## 5. 合并纪律（py2rust 惯例约束，实施时必须遵守）

1. **provenance 记录**：任何合并以 `references/provenance.md` 追加一条导入记录的形式完成——来源身份（github.com/google/anneal，快照提交 `fa98762`，建议记录源树 SHA-256）、改编范围（"提炼方法论、去 Lean 化、无代码导入"）、验证边界（"导入日期不是验证日期"）。
2. **许可证**：anneal 为 BSD-2-Clause OR Apache-2.0 OR MIT 三选一（仓库根 LICENSE-* 文件，技术栈报告 §三；`LICENSE-BSD` 仅两条再分发条件，无 BSD-3 的"不得用名背书"条款，crate `license` 字段实测同为 BSD-2-Clause）；py2rust 为 Apache-2.0，Apache 分支兼容。若引用 anneal 文档原文语句，NOTICE 归属相应作者（Fuchsia Authors / Google）。
3. **导航链改动**（实施时逐项核对）：新 reference 需同步改 `references/index.md` 节号表、`SKILL.md` 相应阶段行；专档增补需改 `web-service/index.md` 参考资料表。py2rust 分章互引用"规则 ID/章节号"（setup.md §0.1 约定不用行号）。
4. **术语本地化 + 来源案例定位**：anneal 术语（receipt/tripwire/guard mutation/lockstep）翻译为包内中文术语并显式标注"来源案例 anneal，非本包当前事实"——对应 SKILL.md §1"历史路径或工具能力不是当前事实"纪律。
5. **脚本惯例**（若实施 M1/M2/M8 的配套脚本）：纯静态只读、SPDX 头、FSC_* 环境变量经 `_config.py` 统一读取、退出码语义写进注释、默认拒绝写操作。

## 6. 建议实施顺序

1. **第一批（P0，M3 → M1 → M4 → M2）**：M3 先行——规格纪律是其余各项的上游（契约写得对，tripwire 与盲审才有锚点）；M2 放最后，因为其夹具依赖前几项确定的检查点。
2. **第二批（P1）**：M6（回执）→ M7（lockstep）→ M5（对抗审查）→ M8（依赖边界）→ M9（评审收据）。
3. **第三批（P2）**：按需。M10 仅在实施 M5 后有价值；M11/M12 是锦上添花。

每批合并后跑一遍 py2rust 包内一致性自检：`grep -c '^```'` 偶数、index.md 与 SKILL.md 导航无死链、provenance 记录完整。

## 7. 本报告证据边界

- anneal 侧结论全部锚定本目录五份报告，报告内含逐条文件路径与行号证据；本报告不引入新的一手代码断言。
- py2rust 侧结论来自对包内 33 个文件的全量通读；脚本职责描述以脚本自述（docstring/注释）为准，未逐一执行验证。
- 未评估项：anneal `site/`、`theory/` 内部细节、`experimental/anneal-cpp` 细节（对合并主题无增量价值）；py2rust 包的实际运行行为（未执行任何脚本）。
