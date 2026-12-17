<!-- SPDX-License-Identifier: Apache-2.0 -->

# 第一版结构与转换决策

目标是把已经确认的方法变成可发现、可独立分发、按需读取的技能，保留真实授权与证据边界。第一版把三份工作流材料转成 `task-issue`、`py2rust`、`pr-review` 三个入口；2026-12-13 将 `py2rust` 升级为 `x2rust`，由通用迁移框架、语言适配器和可选技术栈专档组成。后续新增技能沿用同一结构约束，当前完整包清单以 [README.md](../README.md) / [README_CN.md](../README_CN.md) 为准。

第一版转换出的三个入口：

| 技能 | 入口保留 | 按需资料 |
|---|---|---|
| task-issue | 分析者 → Task Issue → coding agent 的交接、批准与执行模式 | 输入、规划、契约、编码、独立验证、检查点、完整 Issue 模板 |
| x2rust | Python 到 Rust 的迁移与验收；TypeScript、Go、Java 的范围与风险分析 | 通用迁移框架、语言注册表、Python 适配器、TypeScript/Go/Java 规划入口、验证/安全/证据/交付；Python Web Service Profile 按需加载 |
| review-prs | 状态门禁、风险与证据、评论和收尾边界 | 保留 §0–§13 的协议分章、10 个 owner/repo 规则索引、诊断经验；§2.0 可选调用已安装的 `best-rust` / `review-docs` 做领域协作 |

`compress-wsl` 是后来新增的包，不属于上述三份转换材料；它由维护者提供的本机 WSL 磁盘压缩脚本改编而成（导入日期 2026-12-06，输入摘要与改编边界见 [compress-wsl 的 provenance](../compress-wsl/references/provenance.md) 与[仓库来源记录](provenance.md)），同样自带分发文件、按目录独立分发，入口与按需资料见 [compress-wsl/SKILL.md](../compress-wsl/SKILL.md)。当前全部包（包括后续新增的）以 README 包清单为准，本文档不重复维护计数。

## 包内独立性

每个包自带完整 Apache-2.0 `LICENSE`、`NOTICE`、相对路径参考资料与可选宿主元数据。安装单个包不要求安装其他包。Rust 包附任务契约摘要；原文提及的 `issue-harness.md`、`review.md` 是方法来源或任务明确选择的协议，不是失效的本机路径。

`agents/openai.yaml` 提供名称、短描述、显式调用例子，允许正常自动发现。它不是 agent 编排配置，不自动启动子 agent，也不扩大 GitHub、Git 或部署权限。需要持续独立验证时，任务仍须满足真实宿主能力和获批模式。

## 分层和时效

通用 review 协议保留稳定 R 编号、§章节和冲突次序。项目资料按精确 owner/repo 匹配；工程化 PR review 包中的 PowerContext 资料仍按项目规则加载，x2rust Python 适配器中的 PowerContext 路径只作为可选案例，不构成其他项目的默认约束。诊断经验按原顶级章节分组索引；首次赋予 EXP 导航 ID，后续新增不重排。

## x2rust 分层

- `references/common/`：跨语言共享的迁移契约、任务拆分、验证、证据、安全、门禁、统计和交付规则。
- `references/languages/`：语言注册表与各语言适配器。Python 为 `Adapt`；TypeScript、Go、Java 为 `Planned`，只提供分析与风险入口。
- `references/profiles/`：技术栈专档。当前只有 Python Web Service Profile，其脚本和资产继续服务于该专档；跨语言共用的脚本与资产在 `scripts/` 与 `assets/`（如证据账本检查器 `scripts/check_verification_ledger.py` 与示例账本 `assets/verification-ledger.example.json`）。
- `templates/`：迁移计划、规格、差异报告和交付报告的最小模板。

语言适配器共享通用验收体系，但各自负责源语言语义、Oracle、运行时、强制 Rust 路径和打包。新增语言必须同时更新注册表、适配器、语义矩阵、测试语料、打包和安全边界，不能只增加目录。

导入不宣称重新验证历史命令、审批数、CI、平台或 PR。资料头部说明适用性，时效性条目按原验证日期与范围复核。上游含冲突历史时，以选定协议为准；本次明确退役“回复会自动恢复 unresolved”“同根因残留另开线程”及未经授权 Resolve 的相反要求。

导入当前工作区，而非假装所有内容都已提交；来源清单保存每份来源的实际工作区字节摘要和是否与导入输入不同，不保存基线 commit 或基线摘要。个人机器路径示例参数化；参考文档中的目标仓库路径、符号、SHA 和历史日期保留作为调查证据。

## 维护边界

本仓库是第一版三个转换包与后续新增包的新维护源。转换来源不由本仓库托管，也没有自动同步器；未来上游修订需显式评估并更新来源记录。本仓库不安装、不覆盖也不卸载宿主上已有的技能副本。使用者选择本包协议时不叠加旧技能的冲突评论通道、分级或自动 Resolve。因此从 `pr-review` 升级到 `review-prs`（v0.5.0）时，安装新包不会删除旧副本；用户必须自行从技能根目录删除已安装的 `pr-review`，并把现有 `$pr-review` 调用改为 `$review-prs`，否则两个包会同时被发现，旧调用仍指向旧副本。v0.6.0 的 `py2rust` → `x2rust` 重命名同理：新包不会删除旧的 `py2rust` 目录，用户必须自行删除并把 `$py2rust` 调用改为 `$x2rust`。

第一版不实现自动安装、联网 Issue 发布器、PR 评论发布器或 agent 调度运行时。已有宿主负责执行，技能负责流程和判据。结构校验不证明流程遵守；离线独立评估与真实任务验收分开报告，见[验证记录](validation.md)。
