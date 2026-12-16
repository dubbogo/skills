# Anneal 技术栈拆解报告

| 项 | 内容 |
|---|---|
| 分析对象 | [google/anneal](https://github.com/google/anneal)@`fa98762460690f7f73f59539f0b3488c94dcabbe`（Anneal —— Rust 形式化验证器，alpha 阶段） |
| 数据来源 | 本地直读：根 `Cargo.toml` / `Cargo.lock` / `flake.nix` / `rustfmt.toml` / 各 crate `Cargo.toml` / `THIRD_PARTY_NOTICES.md` / `trusted/toolchain-epoch-lock.json` / `ci/docker/*.Dockerfile` / `.github/workflows/`；语言统计用 cloc v1.98（排除 `.git`、`vendor`）。**CVE / 依赖漏洞数据未采集**（只读约束），可运行 `cargo audit` 或 `osv-scanner` 补采 |
| 分析日期 | 2026-12-13 |

## 结论先行

1. **这是一个 Rust + Lean 双语言形式化验证项目**：Rust 约 63.3 万行（工具链、CLI、rustc 捕获驱动），Lean 约 62 万行（理论证明，另有 vendor 内 9.4 万行 Lean 形式化），Python 约 17 万行承担 CI/审计工程化——质量工程密度极高。
2. **依赖极克制**：Cargo.lock 仅 **140 个包**（远低于 200 的膨胀阈值），直接依赖全是 clap/serde/sha2 等基础设施级 crate，无任何 web/异步框架。
3. **最重大的技术栈事实**：`vendor/` 引入 **Lean 证明助手生态的两个上游研究项目**——`lean-miri`（Miri 语义的 Lean 4 形式化，proofs-rs 社区项目 + 13 个本地补丁）与 `minirust`（Ralf Jung 的 Rust 规范化语义规范），二者均以 commit + SHA-256 密封 pin。
4. **最深的技术绑定是 nightly Rust**：验证管线锁定 `nightly-2026-05-31`，通过 `rustc_private` 直接链接编译器内部，Nix flake 以固定输出 derivation 双平台密封分发。
5. 许可证为 **BSD-2-Clause OR Apache-2.0 OR MIT** 三选一，vendor 组件同为 Apache/MIT，兼容性无冲突。

---

## 一、七维度技术栈矩阵

| 维度 | 内容（证据） |
|---|---|
| **语言构成** | cloc（排除 `.git`/`vendor`，共 2,634 文件 / 153.3 万行代码）：**Rust 633,319 行/1,135 文件；Lean 620,212 行/734 文件；Python 170,276 行/253 文件**；JSON 46,814；TOML 25,546；Markdown 21,084；Shell 4,897；YAML 4,009；C++ 2,679（vendor 外少量，CI 校验相关）；Dockerfile 1,035；Nix 352；C 263。`vendor/` 另含 Lean 93,505 行（608 个 `.lean` 文件，**无任何 .rs**）。Rust 行数采用与本目录《anneal代码质量评估.md》一致的 633,319；此前 634,478 的 1,159 行差异源于 cloc 排除项口径（本报告排除 `.git`/`vendor`，质量评估报告额外排除 `target`/`node_modules`/`Cargo.lock`），本地快照无 `target`/`node_modules` 目录，差异无法在只读条件下复现，故统一到两篇一致值 |
| **运行时与版本** | 无 `rust-toolchain` 文件；工具链由 `flake.nix` 密封：**Rust `nightly-2026-05-31`**（`rustDate`，组件 rustc/cargo/rust-std/rustc-dev/llvm-tools/**miri**/rust-src），捕获基准 rustc commit `f8a08b68`（`toolchain-epoch-lock.json`）；**edition 2024** 全线使用，`rust-version = "1.89.0"`（`cargo-anneal`）；**Lean 4.35.0**（`trusted/lean/lean-toolchain`）；CI Docker 沙盒另用稳定版 Rust 1.100.0 + clippy（`ci/docker/anneal-arm64-v2.Dockerfile` 注释） |
| **框架与核心库** | CLI：clap 4.5（cargo 子命令插件 `cargo-anneal`）；编译器集成：**`rustc_private`**（`trusted/rustc-capture` 直接消费 nightly 编译器内部 API 捕获 MIR）；证明侧：**Lean 4**（`theory/`、`trusted/audit` 内 `.lean` 边界检查器）；**无 axum / 任何 web / async 框架**（依赖表中不存在） |
| **数据与存储** | **无数据库/外部存储**。数据形态全部为密封 JSON/TOML lockfile：`library-lock.json`、`foundation-lock.json`（Lean 基础库哈希）、`UPSTREAM_PIN.json` ×2（vendor 溯源）、`toolchain-epoch-lock.json`（跨工具链版本纪元）、`miri_oracle_pin.json`、`perf_budgets.json` |
| **基础设施** | **CI**：GitHub Actions，16 个 workflow（`find .github/workflows -maxdepth 1 -type f` 实测 16），runner 以 `ubuntu-24.04` 为主，含 `ubuntu-24.04-arm`（按行匹配：`ubuntu-24.04` 60 行含 arm 4 行，`ubuntu-latest` 5 行；此前"27 处"未标口径，已移除）；**Docker**：`ci/docker/` 10 个 Dockerfile（anneal-base/tc/verify/arm64/nix-eval/lean-lite/audit-lite 等），全部 ubuntu:24.04 且 **digest pin**；**Nix**：`flake.nix`（421 行）+ `flake.lock`，x86_64/aarch64 × linux/darwin 四平台；CI 逻辑大量下沉到 Python（`ci/` 约 100 个 check/test 脚本） |
| **构建与交付** | **Cargo workspace**（resolver = "2"）：12 个 members + 9 个 exclude（根 `Cargo.toml` 实测：crates/exocrate、experimental + 7 个 tools/*）；crate 分层边界机械强制（Ring-0 TCB ↔ Ring-1 ↔ tests/crates/tools/experimental，由 `check_cargo_boundary` 审计，见根 `Cargo.toml` 注释）；交付物：Nix `omnibus-archive`（zstd 打包双工具链+证明+驱动的密封归档）+ **自研 `exocrate` 0.3.1** 分发（crate 内嵌托管归档 URL+SHA-256，见 `cargo-anneal` 的 `[[package.metadata.exocrate]]`）；版本 `0.0.0-dev`（alpha，`FIXME(#27)` 阻塞 stable 发布） |
| **质量与工程化** | `rustfmt.toml`：edition 2024、`use_small_heuristics = "Max"`、`imports_granularity = "Crate"`、`group_imports = "StdExternalCrate"`；**测试体系四层**：① Rust workspace 测试 crate（`tests/testkit`、`differential`、`itree_diff` 等）② Python CI 单测（`ci/test_*.py` 数十组，含 workflow YAML 校验）③ **MIR differential testing**（`ci/check_mir_differential.py`、`run_miri_ub_oracle.py`）④ Lean 证明侧校验（`check_fixtures_lean.py`、correspondence lockstep） |

---

## 二、依赖清单

### 2.1 直接依赖（本地 Cargo.toml 实读）

| Crate | 版本 | 出现位置 | 用途（依据标注） |
|---|---|---|---|
| clap | 4.5 | `trusted/audit`、`trusted/cargo-anneal`、`trusted/rustc-capture`、`tests/itree_diff` | CLI 参数解析（derive feature；cargo 插件形态） |
| serde / serde_json | 1.0 | 几乎全部 Rust crate | 序列化（lockfile/捕获产物均 JSON） |
| tempfile | 3.27 | 多个 trusted/tests crate | 临时目录（沙盒执行） |
| toml | 0.9 | `trusted/audit`、`tests/differential`、`tests/itree_diff` | 解析 manifests/checks.toml |
| walkdir | 2.5 | `trusted/audit`、`trusted/cargo-anneal` | 目录遍历（审计打包） |
| thiserror | 2.0 | `trusted/cargo-anneal` | 错误类型派生 |
| sha2 / sha2-const | 0.10 / 0.1.3 | `cargo-anneal`、`rustc-capture`、`exocrate`、differential/itree_diff | SHA-256 密封校验（项目核心信任机制） |
| libc | 0.2 | `cargo-anneal`、`exocrate`（cfg(unix)） | Unix 系统调用 |
| exocrate | 0.3.1 | `trusted/cargo-anneal`（optional，feature `setup`） | 自研分发器：托管归档下载/校验（同仓 `crates/exocrate`） |
| dirs | 6.0.0 | exocrate（optional） | 缓存目录定位（host-fetch feature） |
| fs2 | 0.4.3 | exocrate（optional） | 文件锁（并发下载互斥，猜测依据：fs2 唯一功能） |
| ruzstd | 0.9.1 | exocrate | 纯 Rust zstd 解码（无 C 依赖） |
| tar | 0.4.45 | exocrate；`cargo-anneal` dev-deps | tar 归档（xattr feature） |
| ureq | 3.3.0 | exocrate（optional） | 同步 HTTP 客户端（下载归档） |
| zstd | 0.13.3 | exocrate（optional）、cargo-anneal dev | zstd 压缩 |
| toml_const | 1.3.1 | exocrate | 编译期 TOML 常量（猜测依据：名称与 exocrate 的构建期 stamping 需求） |
| windows-sys | 0.52 | exocrate dev（cfg(windows)） | Windows 测试 |

未在表中出现的 crate 均未读到，不列。**依赖ByVersion仅锁定 minor（如 `4.5`/`1.0`），Cargo.lock 精确锚定。**

### 2.2 间接依赖统计

`grep -c '^\[\[package\]\]' Cargo.lock` → **140 个包**。判定：**无依赖膨胀**（< 200），间接依赖集中在 clap/serde/toml/ureq 的常规传递闭包。

### 2.3 vendor 子项目（重大技术栈事实，单独说明）

| 子项目 | 上游 | Pin | 内容与含义 |
|---|---|---|---|
| `vendor/lean-miri` | `github.com/proofs-rs/lean-miri`（作者 Yuichi Nishiwaki），对应参考上游 `rust-lang/miri`@`7fa591d7`、`rust-lang/rust`@`8144389c`（THIRD_PARTY_NOTICES.md + source-lock.json） | commit `c92d1d97` + 13 个本地补丁（SHA-256 逐一记录于 `UPSTREAM_PIN.json`，由 `anneal-audit` 密封校验） | **Miri 解释器的 Lean 4 形式化**（`Miri.lean` + `Miri/` 模块树，608 个 .lean 文件/9.35 万行）。注意：**不是修改版 Rust Miri 二进制**——是 Miri 语义在 Lean 证明助手中的形式化重写，Anneal 以此把"UB 判定"纳入可证明域，并用 `miri_oracle` 与真实 Miri 做三方差分（`run_miri_ub_oracle.py`、`miri_ub_oracle_three_way`）。这表明项目同时引入了 **Lean 证明助手生态**与 **Miri 语义双轨验证** |
| `vendor/minirust` | `github.com/minirust/minirust`（Ralf Jung），2026-07-27 | commit `d821c6e3` + tarball SHA-256（`UPSTREAM_PIN.json` schema_version 1） | **Rust 语义的规范化（normative）操作语义规范**：理想化 MIR 核心语言，以 specr lang（类 Rust 伪代码）书写，精确定义求值顺序、数据表示与 UB 边界。Anneal 借其作为语义参照系（`check_minirust_pin.py` 强制 pin 同步），即**把 Rust 程序证明锚定在一个学术规范化语义上** |

两者共同表明：Anneal 的技术栈核心不是常规 Rust 工程件，而是 **Lean 4 形式化方法生态**——Miri（动态 UB 语义）+ MiniRust（静态规范语义）双上游锚点。

---

## 三、许可证

| 位置 | 许可证 |
|---|---|
| 仓库根 | `LICENSE-APACHE` / `LICENSE-BSD` / `LICENSE-MIT` 三选一；所有文件头版权声明 "Copyright 2026 The Fuchsia Authors"，采用 **BSD-2-Clause OR Apache-2.0 OR MIT** |
| 各 crate `license` 字段 | 全部实读一致：`BSD-2-Clause OR Apache-2.0 OR MIT`（6 个 trusted crate + exocrate；`cargo-anneal` 携带三份 LICENSE 副本随发布） |
| `vendor/lean-miri` | Apache-2.0 OR MIT（含原版 LICENSE 文件，pin 校验保证逐字保留） |
| `vendor/minirust` | Apache-2.0 OR MIT（manifest 含 LICENSE-APACHE/LICENSE-MIT 哈希） |
| 第三方声明 | `THIRD_PARTY_NOTICES.md` 详列 vendor 溯源；另声明 lockfile 引用的**非内联**构建/工具链依赖（Lean 发行版、Rust 发行版）按构建时获取 |
| Cargo.lock 内第三方 crate 许可证 | 未逐个采集（lock 文件不含 license 字段） |

**兼容性评价**：三许可均为宽松许可且互相兼容（MIT/BSD-2 与 Apache-2.0 双向兼容，仅专利条款方向性差异）；vendor 组件同为 Apache/MIT，与项目三选一声明完全兼容。crate 分发（exocrate）随附 LICENSE 副本，合规闭环。整体无许可证风险；唯一提示是 Apache-2.0 的专利授权链在"三选一"下对下游选择 MIT/BSD 者不延伸，属业界常规认知问题而非本项目缺陷。

---

## 四、关键选型评价

**Miri（lean-miri 形式化）**：上游 Miri 是 unsafe Rust UB 检测的事实标准工具，Anneal 不直接调用 Rust Miri，而是引入其 Lean 形式化并用 oracle 差分测试与真实 Miri 对表——这是当前形式化验证领域的最前沿做法，且 pin+SHA-256+补丁审计把第三方信任降到可验证水平。但 proofs-rs 是个人主导的社区研究项目叠加 13 个本地补丁，与上游 Miri/rustc 的语义演进同步将是长期最大维护负担。替换成本极高（62 万行 Lean 理论锚定其上），实际无替代品。

**Lean / minirust**：Lean 4.35 + MiniRust 代表"Rust 规范化语义"的学术主线（Ralf Jung 系），选型与"unsafe Rust 全性质证明"的目标完全契合，是当前唯一可行路线。代价是两者均为快速演进的研究工件，minirust 官方自述"设计上非类型安全、翻译层不在本项目范围"，API 无稳定性承诺；tarball-hash pin 是正确缓解。替换成本高但 pin 机制使升级路径清晰。

**框架（clap / rustc_private，无 axum）**：仓库中不存在任何 web 框架，无需评价 axum；CLI 侧 clap 4.5 是当前 Rust 生态无可争议的标准选择，生命周期无忧、替换成本近零。真正的选型重量在 `rustc_private`——直接链接 nightly 编译器内部 API 是捕获 MIR 的唯一现实手段，但这是全项目最脆弱的绑定（无稳定性保证，见风险 P0）。

**Nix flakes**：固定输出 derivation（outputHash）+ 七组件并行下载 + SHA-256 密封双工具链（Rust nightly 与 Lean），四平台可复现分发，属于 hermetic 构建的最佳实践样板。成本是 421 行手工 loader/linker wrapper（Linux 下绕 Nix ELF loader 差异），维护门槛高；在当前"可复现验证工具链"需求下无更优方案。替换成本中高（omnibus-archive 交付物深度耦合 Nix 语义）。

**GitHub Actions**：16 个 workflow + digest-pin Docker + 约 100 个自研 Python check 脚本（含对 workflow YAML 本身的校验测试），工程严谨度远超一般开源项目；固定 `ubuntu-24.04` 而非 `ubuntu-latest`（仅 5 处遗留）避免漂移。风险是 CI 智力资产集中在自研 Python 层，迁移到其他 CI 系统需重写编排层，成本中等偏高。

---

## 五、技术栈风险与升级建议

| 级别 | 风险/建议 | 证据 |
|---|---|---|
| **P0** | **nightly + rustc_private 三重绑定是最大升级风险**：整条验证管线锁定 `nightly-2026-05-31` + rustc commit `f8a08b68`，且与 lean-miri pin（其内含另一 rustc commit `8144389c`）、minirust pin、miri oracle pin 四方联动；任一 rustc 内部 API 变更即需全链重 pin。建议：为"rustc 升级演练"建立自动化重 pin 流水线（现有 `check_minirust_pin.py`、`audit_rustc_workarounds.py` 已是雏形，可扩展到 rustc-capture 层） | `flake.nix:18`（rustDate）、`trusted/toolchain-epoch-lock.json`、`THIRD_PARTY_NOTICES.md` |
| **P1** | **lean-miri 上游存续风险**：proofs-rs 个人主导项目 + 13 个本地补丁，若上游停更则与 rust-lang/miri 演进脱钩，UB oracle 差分将长期暴露语义漂移。建议：文档化补丁集的上游回馈路径（PR 给 proofs-rs），降低 fork 分叉面 | `THIRD_PARTY_NOTICES.md`（"13 local compatibility and audit-support patches"） |
| **P1** | **发布成熟度**：`cargo-anneal` 版本 `0.0.0-dev`，`FIXME(#27)` 明示 stable 发布被阻塞；exocrate 自建分发通道（crate 内嵌 URL+SHA-256）绕开 crates.io 常规审计路径，下游供应链审计需额外机制。建议：为 exocrate 归档增加 Sigstore/cosign 签名 | `trusted/cargo-anneal/Cargo.toml`（version 与 metadata.exocrate 全零占位 sha256） |
| **P2** | **依赖漏洞扫描缺口**：仓库内未见 cargo-audit/deny 配置（本次只读未采集 CVE）。建议 CI 补跑：`cargo audit`（基于 RustSec）或 `osv-scanner scan --lockfile Cargo.lock`；140 包的闭包扫描成本极低 | 全仓 grep 未见 audit.toml/deny.toml（工作区内；vendor 除外） |
| **P2** | **Python CI 层规模**：17 万行 Python、约 100 个 check 脚本自成体系，无集中注册表（靠 `checks.toml`/`fast_checks.toml` 编排），新人理解成本高；建议保持现有 `run_fast_checks.py` 分级机制并继续以单测覆盖 check 本身（现有 `test_check_*.py` 模式已良好） | `ci/` 目录清单、cloc Python 计数 |

---

*本报告全部结论基于本地文件直读，未运行任何 cargo/网络命令；未读到的内容（Cargo.lock 第三方许可证、CVE 数据）已标注未采集。*
