<!-- SPDX-License-Identifier: Apache-2.0 -->

# Dubbogo Skills

中文 | [English](README.md)

面向需求到交付的任务交接、跨语言到 Rust 迁移与 Rust 工程、风险驱动测试、系统化调试、安全审查、PR 审查（本地与网页版 AI 账号）、MCP 工具设计、技能编写与评估、WSL2 磁盘瘦身、多观点辩论和基于源码实证文档撰写的 agent 技能。每个包提供简短入口（`SKILL.md`），按角色、阶段和风险加载参考资料，且不依赖相邻技能也能独立工作。

这是 Dubbogo GitHub 组织下的社区仓库，不宣称属于 ASF 项目或获得 ASF 背书。Apache-2.0 表示许可证，不表示项目归属。

## 技能目录

| 技能 | 使用场景 | 交付物 |
|---|---|---|
| [task-issue](task-issue/SKILL.md) | 核实需求、拆 Task Issue、执行已批准契约，或按指定终点交付 | 可审阅的契约、带证据的交接，以及按约定终点（`local` 至 `verified-production`）停止的交付 |
| [x2rust](x2rust/SKILL.md) | 实施 Python → Rust 迁移，或评估 TypeScript、Go、Java 迁移（仅分析） | 通用迁移框架、语言适配器、验证与证据、可选 Python Web 服务专档 |
| [best-rust](best-rust/SKILL.md) | 路由普通 Rust 工程、审计、严格生产交付或跨语言迁移验收 | 统一工作流、P0–P3 审计报告、交付门禁与迁移证据要求 |
| [add-tests](add-tests/SKILL.md) | 补充行为测试、设计测试策略或分析覆盖 | 风险驱动的用例、回归证据和覆盖边界 |
| [debug-system](debug-system/SKILL.md) | 复现故障、定位根因或诊断 CI 与 UI 问题 | 有证据的根因、最小修复方向和定向验证 |
| [review-security](review-security/SKILL.md) | 对仓库、差异、模块或部署配置做安全审查 | 威胁模型、可达 Finding、置信度和剩余风险 |
| [skill-authoring](skill-authoring/SKILL.md) | 创建、修改或评估 Agent 技能及其发现行为 | baseline 对比、失败归因和行为回归证据 |
| [mcp-builder](mcp-builder/SKILL.md) | 从 Agent 工作流和现有 API 设计或实现 MCP 工具 | 最小工具契约、授权安全边界与客户端验证 |
| [review-prs](review-prs/SKILL.md) | PR 初审、更新复审、合并条件判断 | 当前快照的问题及获授权的行内评论 |
| [compress-wsl](compress-wsl/SKILL.md) | Windows 主机上 WSL2 虚拟磁盘（ext4.vhdx）持续增大、需要压缩瘦身 | 重建的紧凑 VHDX，附检查过结构与体积的导出 tar 与默认用户检查 |
| [cross-debate](cross-debate/SKILL.md) | 需要独立观点比较、结构化辩论或交叉质询（含网页版 AI 账号作为参与方） | 标明来源的观点与基于证据的综合结论 |
| [write-docs](write-docs/SKILL.md) | 基于源码撰写发布说明、功能指南、迁移指南、API 文档或技术说明（不负责评审文档） | 经事实核查、标明边界与未知项的文档草稿 |
| [web-ai-review](web-ai-review/SKILL.md) | 用网页版 AI 账号（挂 GitHub 连接器的 ChatGPT、ChatGLM、Qwen、DeepSeek、Kimi、Grok、Gemini）评审 PR | 多账号结论，并按 exact head 在本地仲裁 |

**Review 包范围与镜像目录。** `review-prs` 索引 10 个仓库的项目画像和历史诊断材料，分别匹配 fork 身份；诊断经验不自动增加检查门禁。未设置 `REVIEW_ROOT` 时，PR 审查镜像默认放在 `~/pr-review`（Windows：`%USERPROFILE%\pr-review`）；设置该变量可指定其他任务目录。

**撰写不等于审查。** `write-docs` 负责起草并核查文档（由 `review-docs` 更名，使名称与职责一致）。审查已有文档或文档类 PR、给出问题定级与合并结论属于 [`review-prs`](review-prs/SKILL.md) 的范围。遇到 Rust 或文档类 changed surface 时，`review-prs` 可调用已安装的 [`best-rust`](best-rust/SKILL.md) 与 [`write-docs`](write-docs/SKILL.md) 作为可选领域协作者：它们只提供候选 findings 或事实核查线索，仲裁、定级和发布责任仍归 `review-prs`；协作者缺失时回退评审协议。

**`web-ai-review` 是执行通道，不是第二套评审协议。** 它把同一份 live 快照分发给多个网页版账号，再按 exact head 在本地仲裁每条 finding；定级、行内评论与合并结论仍由 [`review-prs`](review-prs/SKILL.md) 负责。它需要一条浏览器通道：先用宿主的 extension 通道，宿主未注入浏览器访问时改用 Playwright MCP 持久化 profile（`--user-data-dir`，各站由用户手动登录一次）；两者都没有时该账号记为不可用。只能触达文本模型时降级为贴 diff 模式。

**diff 离开本机前的数据边界。** 任何 diff 离开本机前，快照脚本先过数据边界：私有或可见性未知的仓库会停下，直到用户点名接收服务商并同意后才以 `--allow-private` 继续；新增行命中凭据或个人数据模式时停止，并以 `文件:行号: 模式名` 报告位置而不含值。点名本技能评审扫描通过的公开仓库 PR 即视为同意向其候选池账号发送；技能被自动加载时先问一次。

**`cross-debate` 执行路径与候选池。** `cross-debate` 接受任何获授权的执行路径，包括网页版 AI 账号。已登录账号标识用户本人的会话，但模型服务商仍会接收输入；敏感数据必须先脱敏或取得显式授权。本地 agent、CLI 模型或 API 缺失或超额时，它先枚举（用户点名 cross-debate 即视为同意，当前对话或任务内不再重复询问）宿主的浏览器通道——先用 extension 通道，缺失时用 Playwright MCP 持久化 profile——并按候选池顺序至少选出三个已登录账号尝试：ChatGPT、ChatGLM、Qwen（qianwen.com 优先，chat.qwen.ai 备用）、DeepSeek、Kimi、Grok 与 Gemini。账号是参与方，不是绕过协议的捷径：独立性、证据与诚实降级照旧适用，同一模型家族的多个账号是多视角而不是多模型共识。通道机制由 [`web-ai-review`](web-ai-review/SKILL.md) 维护，两个包各自可独立安装。

## 安装

克隆仓库后，将需要的技能**整个目录**复制到**每个你要使用的运行时各自扫描的技能目录**。客户端只发现在它实际扫描的目录里的包：只复制到 `~/.agents/skills` 不会让只读自己技能目录的客户端看到该技能。用户目录下的常见路径包括 `~/.agents/skills`、`~/.codex/skills`（Codex）、`~/.claude/skills`（Claude Code）和 `~/.workbuddy/skills`（WorkBuddy）；宿主配置了其他路径时以实际配置为准。

例如，在克隆根目录执行下面命令（把 `$skillRoot` / `skill_root` 改成目标运行时的目录即可安装到其他客户端）：

```powershell
# 从旧包名（`py2rust`、`pr-review`、`review-docs`）升级？请先删除旧安装目录，见下方迁移说明。
$skillName = 'task-issue'
$skillRoot = Join-Path $env:USERPROFILE '.agents\skills'
$destination = Join-Path $skillRoot $skillName
if (Test-Path -LiteralPath $destination) { throw "Already installed: $destination" }
New-Item -ItemType Directory -Force -Path $skillRoot | Out-Null
Copy-Item -LiteralPath (Join-Path (Get-Location) $skillName) -Destination $destination -Recurse
```

```sh
# 从旧包名（`py2rust`、`pr-review`、`review-docs`）升级？请先删除旧安装目录，见下方迁移说明。
skill_name=task-issue
skill_root="$HOME/.agents/skills"
mkdir -p "$skill_root"
if [ -e "$skill_root/$skill_name" ]; then
  echo "Already installed: $skill_root/$skill_name" >&2
  exit 1
fi
cp -R "./$skill_name" "$skill_root/$skill_name"
```

**从 `review-docs` 迁移（v0.14.7 之后更名）：** 包目录与调用名由 `review-docs` 改为 `write-docs`。安装 `write-docs` 不会删除已安装的 `review-docs`：两个包会同时被主机发现，旧副本继续生效，`$review-docs` 调用也不会迁移。请从你安装过的每个技能根目录删除旧的 `review-docs`，并把现有调用改为 `$write-docs`。

**从 `py2rust` 迁移（v0.6.0）：** v0.6.0 把技能目录从 `py2rust` 重命名为 `x2rust`。安装 `x2rust` 不会删除已安装的 `py2rust`：两个包会同时被主机发现，旧副本继续生效，`$py2rust` 调用也不会迁移。请从技能根目录删除旧的 `py2rust`，并把现有调用改为 `$x2rust`。

**从 `pr-review` 迁移（v0.5.0）：** v0.5.0 把技能目录从 `pr-review` 重命名为 `review-prs`。安装 `review-prs` 不会删除已安装的 `pr-review`：两个包会同时被主机发现，旧副本继续生效，`$pr-review` 调用也不会迁移。请从技能根目录删除旧的 `pr-review`，并把现有调用改为 `$review-prs`。

**历史说明（v0.1.1）：** 该版本把技能目录从 `task-issue-harness` 重命名为 `task-issue`。v0.1.1 之后的安装不受影响；更旧的布局需先从技能根目录删除旧的 `task-issue-harness` 再安装 `task-issue`，否则两个包会同时被主机发现，旧副本继续生效，`$task-issue-harness` 调用也不会迁移。现有调用需改为 `$task-issue`。

目标已存在时示例会停止，避免覆盖旧安装。宿主使用其他路径时采用其实际配置；按宿主要求刷新或重开会话，先确认技能已列出。每个包自带 `LICENSE`、`NOTICE`，不依赖相邻技能、原工作目录或必需 MCP 服务。安装由用户选择执行，不自动改全局 agent 配置。

## 调用

```text
使用 $task-issue 核实需求，仅给出 Task Issue 草稿。
使用 $task-issue 执行已批准 Issue，沿用有效的权限与执行模式。
使用 $task-issue 把已批准的 Issue 交付为 PR，不要合并。
使用 $x2rust 识别源语言并分析首个 Rust 迁移候选单元，先不实施。
使用 $best-rust 审计这个 Rust workspace，不把扫描命中直接当作结论。
使用 $add-tests 为这个边界补充回归测试，不修改产品实现。
使用 $debug-system 诊断这次 CI 失败，不修改本机环境。
使用 $review-security 只读审查这个模块的授权边界。
使用 $skill-authoring 在修改这个技能前建立 baseline。
使用 $mcp-builder 为这个 Agent 工作流设计最小 MCP 工具。
使用 $review-prs 审查这个 PR，仅本地报告，不发评论。
使用 $web-ai-review 通过网页版 AI 账号评审这个 PR，并在本地仲裁结论。
使用 $write-docs 根据已合并变更为这次发布起草发布说明，并逐条核对源码证据。
使用 $review-prs 审查这个 PR 里的文档改动，$write-docs 仅用于提供事实核查线索。
使用 $compress-wsl 评估这个 WSL2 虚拟磁盘是否需要瘦身，并说明操作步骤。
使用 $cross-debate 用独立观点比较两个设计方案，并综合各自的证据。
```

### 阶段工作流示例

以下示例展示如何为分阶段交付组合使用这些技能。它们是可调整的参考模式，不是强制流水线；既有的授权与仓库规则继续生效。

**设计阶段**

```text
使用 $cross-debate 在实施前评审并完善设计文档。
```

**阶段推进**

```text
开始推进 phase 1。先执行 git pull，保持本地 main 分支与 remote 一致。
1. 使用 $task-issue 把阶段计划拆解为可执行的任务 Issue；安全范围内的独立 Issue 并发安排。
2. 让 Codex 按 Issue 顺序推进开发；安全范围内可并发推进。
3. 对每个 PR 同时使用 $review-prs 和 $web-ai-review 评审。评审发现的问题自行修复，再用同一组技能复审，直到没有新的 review comments；若 GitHub Actions CI 失败或发生文件冲突，也一并解决，完成后 merge PR。
4. 在获得完整授权、不再逐项询问的前提下，有序重复第 3 步，直到该 phase 的规划任务全部完成。
```

**阶段收尾**

`review-prs` 只对 OPEN 且非 Draft 的 GitHub PR 放行，`$web-ai-review` 快照的对象也是 PR head，因此已合并到 `main` 的提交若要做收尾清查，应通过清查 PR 走评审，而不是直接扫 `main`。

```text
phase 1 进入收尾阶段。先执行 git pull，保持本地 main 分支与 remote 一致。
1. 针对 main 上需要清理的问题开一个目标为 main 的清查 PR。代码改动用 $review-prs 和 $web-ai-review 评审，文档改动用 $review-prs 评审；$write-docs 只用于起草或事实核查文档修复，不出具评审结论。
2. 使用 $task-issue 把新发现的问题拆解为任务 Issue，让 Codex 按 Issue 编码并提交 PR。
3. 对每个 PR 同时使用 $review-prs 和 $web-ai-review 评审。评审发现的问题自行修复，再用同一组技能复审，直到没有新的 review comments；若 GitHub Actions CI 失败或发生文件冲突，也一并解决，完成后 merge PR。
4. 持续有序重复第 3 步，直到清查不再发现新问题，最多循环 50 次。
```

自动发现技能不增加发布、推送、合并或部署权限。遵循当前用户指令，复用有效的既有授权；审查只选一份通用协议，不叠加冲突旧技能。Harness 保留契约批准与执行模式开工条件。按动作的默认判定（含各包目前都没写到的动作）见[授权边界](docs/authorization.md)。

## 结构与维护

每个技能包含 `SKILL.md`、`agents/openai.yaml` 和 `references/`；Task Issue 模板放在 `task-issue/assets/`。`x2rust` 的辅助脚本在 `x2rust/scripts/`，报告模板在 `x2rust/templates/`，Web 服务专档的 MIT 许可证文本在 `x2rust/licenses/`；`compress-wsl` 的维护脚本在 `compress-wsl/assets/`；`web-ai-review` 的 PR 快照与答复校验脚本在 `web-ai-review/scripts/`。仓库另含 `scripts/validate.py`、校验器回归测试、`.github/` 协作模板与 CI，以及 `docs/` 转换依据。

详见[架构](docs/architecture.md)、[来源](docs/provenance.md)、[导入清单](docs/source-manifest.json)及[行为验证](docs/validation.md)。另有两条仓库级口径：[授权边界](docs/authorization.md) 固定十三个包共同继承的按动作下限，并索引每个包自己的授权表述；[知识分层](docs/knowledge-layers.md) 固定「规则 / 经验 / 诊断」的优先级、晋升门禁与退役后的引用核对要求。`tests/test_governance_docs.py` 在这些情况下失败：某个包在授权索引里没有对应行、被索引的原句已不存在、或两份 README 之一不再链接这两个页面。本仓库是这些技能包的维护源，运行时不加载上游资料，也不自动同步上游。导入清单记录每份来源的工作区字节摘要，以及是否与导入输入不同，导入日期不代替历史验证日期。社区文档中英文对照，技能正文与参考资料当前以中文提供。

## 校验

仓库校验、`compress-wsl` 辅助脚本以及 `web-ai-review` 辅助脚本（`pr_snapshot.py`、`validate_answer.py`）需要 Python 3.11 及以上；`x2rust` 随包脚本保持 Python 3.9+ 可导入；其余十个技能只有说明文本，不要求 Python。在克隆根目录执行：

```sh
python -m venv .venv
# 按当前 shell 激活 .venv 后：
python -m pip install -r requirements-dev.txt
python -m pip check
python -m ruff check scripts tests
python -m ruff format --check scripts tests
python -m ruff check --isolated --select E9,F x2rust/scripts x2rust/assets compress-wsl/assets web-ai-review/scripts
python scripts/validate.py
python -m unittest discover -s tests -v
python -m scripts.package --output-dir dist
git diff --check origin/main...HEAD                           # 已提交部分
git diff --cached --check                                     # 已暂存
git diff --check                                              # 未暂存
```

Windows 不激活环境时，后续 Python 命令改用 `.venv\Scripts\python.exe`。校验覆盖元数据、按磁盘拼写核对的分发文件与 UI 元数据、围栏、Markdown 链接、未引用文件、机器路径拒绝、显式规则/经验索引锚点以及 README 与 README_CN 的包清单。打包命令为每个技能生成并独立复验 zip，同时写入 `SHA256SUMS`。它不执行技能流程、不验证远端 URL，也不证明 agent 行为。CI 在 Linux、Windows 及 Python 3.11、3.14 组合上运行相同门禁，上传已验证的包，并检查准确的 PR 或推送差异中的空白错误。改动只能通过 PR 进入 `main`，且该 PR 必须通过四个 `validate` 检查与汇总检查 `Archives are byte-identical across the matrix`；`main-protection` ruleset 禁止删除与强推；仓库管理员保留 bypass 角色，用于发布与事故处理。行为变化应复测[离线场景](docs/validation.md)。

## 协作与许可证

请阅读[贡献指南](CONTRIBUTING_CN.md)、[行为准则](CODE_OF_CONDUCT_CN.md)、[安全政策](SECURITY_CN.md)、[支持渠道](SUPPORT_CN.md)、[变更记录](CHANGELOG_CN.md)，各文档均有英文入口。

采用 [Apache-2.0 英文原文](LICENSE)。[中文许可证](LICENSE_CN.md) 是便于阅读的非官方译文，不替代英文原文。分发时保留 [NOTICE](NOTICE) 与[来源归属](docs/provenance.md)。名称与商标归各自权利人所有。 `x2rust` 的 Python Web 服务专档额外含 `Apache-2.0` 代码（见 [NOTICE](NOTICE) 与 `x2rust/licenses/`），其复制脚本与模板自带 `SPDX-License-Identifier: Apache-2.0` 头。
