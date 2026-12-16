# anneal 仓库代码质量评估报告

- **分析对象**：[google/anneal](https://github.com/google/anneal)@`fa98762460690f7f73f59539f0b3488c94dcabbe`（只读评估，未修改任何文件）
- **数据来源**：仅只读统计命令（cloc、find/wc、du、grep 计数）。**未运行任何编译类工具**（cargo build/test/clippy、tarpaulin 等均未执行），圈复杂度、重复率、覆盖率、lint 结果均为"未采集"。
- **分析日期**：2026-12-13
- **结论先行**：仓库体量约 153 万行有效代码（Rust 63.3 万 + Lean 62.0 万 + Python 17.0 万），测试侧文件数与代码量均显著高于生产侧（约 64:36），测试文化良好。最突出的质量风险集中在 trusted/ TCB 内：3 个超大文件（verify.rs 16,245 行 / stage.rs 10,272 行 / target.rs 10,184 行）同时是 `.unwrap()` 密度最高的文件（750/570/446 次），TCB 内存在 89 处 `unsafe {` 块。vendor/（8.7 MB）按约定排除在质量统计之外。

---

## 1. 规模与语言构成（cloc，排除 .git/vendor/target/node_modules，排除 Cargo.lock）

| 语言 | 文件数 | 空行 | 注释 | 代码行 |
|---|---|---|---|---|
| Rust | 1135 | 38,205 | 60,622 | **633,319** |
| Lean | 734 | 43,323 | 74,446 | **620,212** |
| Python | 253 | 13,996 | 21,267 | **170,276** |
| JSON | 181 | 0 | 0 | 46,814 |
| TOML | 95 | 1,801 | 1,046 | 25,546 |
| Markdown | 79 | 2,417 | 454 | 21,084 |
| Shell | 18 | 358 | 534 | 4,897 |
| YAML | 21 | 233 | 248 | 4,009 |
| C++ | 19 | 206 | 336 | 2,679 |
| 其他（Dockerfile/C/HTML/CSS/SVG 等） | 113 | — | — | 4,013 |
| **合计** | **2,634** | 100,873 | 159,544 | **1,532,031** |

**vendor/ 声明**：`du -sh` 实测 **8.7 MB**，为第三方 vendored 依赖，按任务约定排除在质量统计之外，不在本报告任何指标中计分。

### 子目录规模分布（Rust 代码行）

| 目录 | 角色 | .rs 文件数 | Rust 代码行 | 备注 |
|---|---|---|---|---|
| `trusted/` | **TCB（可信计算基）** | 116 | **165,861** | 另含 Lean/文档等，SUM 211,342 行 |
| `tests/` | 集成/差分测试 | 695 | **246,470** | 最大测试目录 |
| `ci/` | CI 引擎与检查 | 36 | 18,478 | 另有大量 Python 测试套件 |
| `tools/` | 工具链（mir-eval、spec、corpus-scan 等） | 176 | 117,245 | |
| `experimental/` | 实验性（anneal-cpp 等） | 110 | 84,110 | 另含 C 实验 263 行 |
| `crates/` | 少量 crate | 2 | 2,314 | |
| `theory/` | Lean 形式化理论 | 452 个文件 | Lean 411,840 | 占 Lean 总量 66% |
| `docs/` | 文档 | 37 个 md | 14,754 | |

---

## 2. 文件规模热点（Top 10 .rs，排除 vendor）

| # | 文件 | 行数 | 是否 TCB |
|---|---|---|---|
| 1 | `tests/itree_diff/tests/shrink_dedup_telemetry.rs` | 16,614 | 否 |
| 2 | `trusted/cargo-anneal/src/verify.rs` | **16,245** | **是（风险最高）** |
| 3 | `experimental/anneal-cpp/postlink/src/lib.rs` | 15,797 | 否 |
| 4 | `trusted/cargo-anneal/src/stage.rs` | **10,272** | **是** |
| 5 | `trusted/cargo-anneal/src/target.rs` | **10,184** | **是** |
| 6 | `experimental/anneal-cpp/lower-cpp/src/lower.rs` | 8,878 | 否 |
| 7 | `tests/itree_diff/tests/itree_differential.rs` | 8,362 | 否 |
| 8 | `tools/anneal-mir-eval/src/eval.rs` | 8,196 | 否 |
| 9 | `tests/differential/src/lean_runner.rs` | 8,010 | 否 |
| 10 | `tools/anneal-mir-eval/tests/semantics.rs` | 7,839 | 否 |

全仓库 .rs 合计 732,146 行。Top 10 中 3 个位于 TCB 内，且 TCB 前 3 大文件恰好也是 `.unwrap()` 密度前三（见 §5）。

---

## 3. 圈复杂度 / 重复率 / 覆盖率 / 静态检查

| 指标 | 状态 | 建议采集命令 |
|---|---|---|
| 圈复杂度 | **未采集** | `cargo clippy --workspace -- -W clippy::all`（cognitive complexity lint）或 `cargo geiger` |
| 重复率 | **未采集** | `cargo akimbo` / PMC/pmd cpd（`pmd cpd --language rust --minimum-tokens 100`） |
| 测试覆盖率 | **未采集** | `cargo tarpaulin --workspace` 或 `cargo llvm-cov --workspace --html` |
| Clippy lint | **未采集** | `cargo clippy --workspace --all-targets -- -W clippy::all` |
| rustfmt | **未采集**（仓库含 `rustfmt.toml`，说明有格式化意图） | `cargo fmt --all -- --check` |

原因：以上均需 cargo 编译，本环境禁止编译。

---

## 4. git 变更频率热点

**不可做**：仓库仅含 **1 个 squash 提交**（`git log --oneline | wc -l` = 1），无历史可分析。后续可在 git 历史恢复后用 `git log --since=... --name-only` 补采。

---

## 5. 一眼可见的质量信号（grep 实测）

计数口径：`grep -r --include='*.rs' -F '<pattern>'`，按行计数，含注释/文档中的字面匹配；`.unwrap()` 口径为方法调用形式，误报极低。

| 指标 | 全仓库（除 vendor/target） | trusted/（TCB） | trusted 内非 tests 子目录 |
|---|---|---|---|
| `.unwrap()` | **19,398** | **4,257** | **3,990** |
| `expect(` | 3,755 | 431 | — |
| `panic!` | 1,052 | 112 | — |
| `unsafe`（含注释提及） | 2,116 | 445 | 423 |
| `unsafe {`（块级，近似真实 unsafe 块数） | 1,239 | **89** | — |
| `TODO` | 0 | 0 | — |
| `FIXME` | 31 | 28 | — |
| `HACK` | 3 | 3 | — |

**关键安全指标——TCB 内 unsafe 集中点**（trusted/ 内 `unsafe` 提及次数 Top 10）：

| 文件 | 次数 |
|---|---|
| `trusted/cargo-anneal/src/ndjson_comparator.rs` | 54 |
| `trusted/cargo-anneal/src/sandbox.rs` | 53 |
| `trusted/rustc-capture/src/ir/body.rs` | 31 |
| `trusted/cargo-anneal/src/inspect.rs` | 23 |
| `trusted/rustc-capture/src/ir/tests/profile_v2.rs` | 22 |
| `trusted/rustc-capture/src/extract/types.rs` | 21 |
| `trusted/cargo-anneal/src/verify.rs` | 19 |
| `trusted/cargo-anneal/src/core/inspect/diff.rs` | 19 |
| `trusted/rustc-capture/src/ffi_exports.rs` | 13 |
| `trusted/cargo-anneal/src/core/foreign_entry.rs` | 12 |

**TCB 内 `.unwrap()` 密度 Top 5**：

| 文件 | `.unwrap()` 次数 |
|---|---|
| `trusted/cargo-anneal/src/verify.rs`（16,245 行） | **750** |
| `trusted/cargo-anneal/src/stage.rs`（10,272 行） | 570 |
| `trusted/cargo-anneal/src/target.rs`（10,184 行） | 446 |
| `trusted/cargo-anneal/src/sandbox.rs` | 181 |
| `trusted/cargo-anneal/src/olean_cache.rs` | 167 |

---

## 6. 测试组织盘点

### tests/（Rust 测试侧合计 695 文件 / 246,470 行）

| 子目录 | .rs 文件数 | 测什么 |
|---|---|---|
| `tests/cargo-anneal/` | 197 | TCB 主程序 cargo-anneal 的行为测试 |
| `tests/audit/` | 139 | 目标审计（target_audit/spec_effects 等） |
| `tests/differential/` | 99 | 差分测试（lean_runner、mir_eval_runner 等运行器） |
| `tests/itree_diff/` | 95 | itree 差分与 shrink/dedup 遥测 |
| `tests/corpora/` | 78 | 语料库（adversarial、miri_ub、unsafe_identity、spin 等子集 + schema_v5_golden.json） |
| `tests/rustc-capture/` | 45 | rustc-capture IR 操作（casts_and_pointers、closures_and_abi 等） |
| `tests/testkit/` | 42 | 测试基础设施 crate（自有 Cargo.toml） |
| `tests/contracts/`、`tests/contracts_test/` | 0（.rs） | assume_stub 等非 Rust 契约材料 |

### ci/（36 个 .rs 在 ci/engine；其余为 Python 测试套件）

- `ci/engine/`：CI 引擎本体（Rust，36 文件，18,478 行）
- Python pytest 套件（每目录一组独立测试）：`alpha_release_tests`（发布/crate 校验）、`codex_review_tests`（gate2 携带/跨族/对账策略）、`lean_run_tests`（cgroup、subprocess、systemd 安全）、`miri_ub_oracle_tests`（UB oracle、capture 加固、pdeathsig）、`ci_workflow_tests`、`release_workflow_tests`、`workflow_yaml_tests`、`perf_*_tests`、`check_*_tests`、`tripwire_checker`、`verify_anneal_spec_zerocopy_tests` 等
- `ci/redteam/`：红队测试 harness（Python + Lean 场景 + 提示模板）

### 测试性 vs 生产文件与标注计数

| 指标 | 实测值 |
|---|---|
| .rs 总文件数 | 1,135 |
| 测试侧（tests/ 695 + ci/ 36） | 731 |
| 生产侧（trusted 116 + tools 176 + experimental 110 + crates 2） | 404 |
| 测试:生产 文件比 | 约 **64 : 36** |
| `#[test]` 全仓库 / trusted 内 | **3,703 / 769** |
| `#[cfg(test)]` 全仓库 / trusted 内 | 258 / 112 |

**评价**：测试组织清晰、分层明确（单测 cfg(test) + 集成 tests/ + 差分 differential/itree_diff + 语料 corpora + CI 侧 pytest + 红队），测试体量超过生产代码，属于正面信号。

---

## 7. 全部指标汇总表

| 指标名 | 实测值 | 档位判定 | 采集方式 |
|---|---|---|---|
| 总代码行（除 vendor） | 1,532,031 | 超大型仓库 | cloc |
| Rust 代码行 | 633,319（1135 文件） | 大 | cloc |
| TCB（trusted/）Rust 行数 | 165,861（116 文件） | 中大，TCB 内偏重 | cloc |
| vendor/ 体积 | 8.7 MB | 排除项，已声明 | du -sh |
| 最大单文件 | 16,614 行（tests）；TCB 内 16,245 行 | 超标（>10k 行） | find+wc |
| TCB 内 >10k 行文件数 | 3 | 超标 | find+wc |
| TCB 内 `.unwrap()` | 4,257（非测试 3,990） | **偏高** | grep -F |
| TCB 内 `unsafe {` 块 | 89 | 需人工审计 | grep -F |
| TCB 内 `panic!` | 112 | 正常（多为显式失败路径） | grep -F |
| `#[test]` / `#[cfg(test)]` | 3,703 / 258 | 良好 | grep |
| 测试:生产文件比 | 64:36 | 良好 | find+wc |
| TODO / FIXME / HACK | 0 / 31 / 3 | 整洁 | grep |
| 圈复杂度 / 重复率 / 覆盖率 / clippy | 未采集 | — | 建议命令见 §3 |
| git 变更频率 | 不可做（1 个 squash 提交） | — | git log |

---

## 8. 改造/关注清单（全部有实测数字支撑）

### P0 —— 正确性/安全（TCB）

- **P0-1 `trusted/cargo-anneal/src/verify.rs`（TCB）**：16,245 行 + 750 次 `.unwrap()` + 19 次 unsafe 提及。单一文件承载验证核心逻辑，任何 unwrap panic 都是 TCB 内可用性/正确性风险；16k 行也使人工审计覆盖率难以保证。影响面：整个验证路径。建议：拆分模块 + 将 unwrap 换成显式错误传播；补采 tarpaulin 覆盖率与 clippy。
- **P0-2 `trusted/cargo-anneal/src/sandbox.rs` + `src/ndjson_comparator.rs`（TCB）**：unsafe 集中最高的两个文件（53 与 54 次提及，合计约占 TCB unsafe 的 24%），均属沙箱/解析边界，是 UB 与沙箱逃逸风险最集中的位置。建议：逐条 unsafe 注释健全性论证（SAFETY comment），并用 miri/`cargo geiger` 审计（仓库已有 miri_ub_oracle_tests，方向正确）。
- **P0-3 TCB 内 `.unwrap()` 总量 3,990（非测试代码）**：以 165,861 行 TCB 计，密度约 2.4 次/百行。集中在 verify.rs(750)/stage.rs(570)/target.rs(446)。建议：分级治理——输入边界处的 unwrap 必须消除，内部不变量类 unwrap 用 `expect` + 文档化不变量替代。

### P1 —— 可维护性

- **P1-1 `trusted/cargo-anneal/src/stage.rs`（10,272 行）与 `src/target.rs`（10,184 行）（均在 TCB）**：与 verify.rs 构成 TCB 内三个 >10k 行的巨型文件。影响面：审查成本、合入冲突、局部推理难度。建议按功能域拆分（如 stage 的 pipeline 各阶段、target 的目标解析/选择）。
- **P1-2 `experimental/anneal-cpp/postlink/src/lib.rs`（15,797 行）与 `lower-cpp/src/lower.rs`（8,878 行）**：虽非 TCB，但单文件 15.8k 行已接近不可维护阈值；experimental 定位意味着可用性要求较低，但仍建议拆分或明确标注实验边界。
- **P1-3 `tests/itree_diff/tests/shrink_dedup_telemetry.rs`（16,614 行）**：全仓库最大文件，单测试文件过大导致定位失败用例困难。建议按遥测主题拆分为多个测试文件。

### P2 —— 整洁度

- **P2-1 FIXME 31 处（trusted/ 内 28 处，占 90%）**：绝大多数技术债标记沉淀在 TCB 内，建议逐条登记到 issue 并标注影响面，避免 TCB 内长期悬挂未决问题。
- **P2-2 `experimental/`（84,110 行 Rust + 263 行 C）与 `crates/`（仅 2 文件 2,314 行）**：experimental 体量已接近 tools/（117,245 行），建议定期清点 experimental 中已稳定/已废弃的部分，防止死代码膨胀审计面。
- **P2-3 静态质量数据缺失**：clippy/覆盖率/重复率均未采集（本环境限制）。建议在 CI 中固化：`cargo clippy --workspace --all-targets -- -W clippy::all`、`cargo tarpaulin`、`cargo fmt --all -- --check`，并把覆盖率门槛对 TCB（trusted/）单独设卡。

---

*报告完。所有数字均为 2026-12-13 只读统计实测；未运行任何编译类工具，未修改仓库任何文件。*
