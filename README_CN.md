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
| [token-radar](token-radar/SKILL.md) | 查询或更新免费大模型 API 额度、免费 token、签到福利与临期提醒 | 本地聚合目录、每日增量报告与带来源链接的检索结果 |

### 需求与交付

**`task-issue` — 从粗略需求到可批准、可验收的任务契约。** 它分清三种角色：分析者核实需求并写 Task Issue 草稿（人类概览、依赖与契约），编码 agent 在批准范围内执行已批准 Issue，独立验证者检查检查点快照。默认执行模式是持续双 Agent 闭环：验证者读取开工快照并回复 `CONTINUE` 后开工，检查点核验给出 `CONTINUE`（进入下一阶段）、`CORRECT`（只修契约内问题）或 `HOLD`（同一验收项连续两轮正式纠偏仍失败、必需证据或环境阻塞、范围或权限需改变、未授权外部写入、快照无法确认等）暂停。宿主无法提供独立上下文、快照传递和反馈控制时，如实报告能力缺口，不把自检冒充独立验证。

批准与范围门禁很严格：未批准任务保持 `DRAFT / NOT STARTABLE`；Issue 模板空字段不是授权，可编辑正文里自称「已批准」也不算依据，开工或恢复必须对照原始批准记录与固定获批版本。需求已有产品或技术规格时，它建立需求、实现与验收的对应关系，并用局部 refine 只更新受影响章节，避免文字修订触发全量重规划；但范围、权限、依赖或验收的实质变化仍回到批准门禁。验收项记录为 `PASS / FAIL / BLOCKED / NOT_RUN`（跳过、零用例或只有退出码不算通过），交付在约定终点（`local`、`commit`、`PR`、`merge` 或 `verified-production`）停止，不因检查变绿而自动推进到下一终点。普通编码任务不自动套用完整 harness。

### 迁移、Rust 与代码质量

**`x2rust` — 可执行的 Python → Rust 迁移，以及 TypeScript、Go、Java 的迁移分析。** 它由共享迁移框架（单元切分、规格、验证、证据与交付）、语言适配器（源语言语义、Oracle、运行时与打包）和可选的 Python Web Service 专档（FastAPI / SQLAlchemy → axum / sqlx）组成。支持程度以语言注册表为准而不是看目录是否存在：Python 有适配器（`Adapt`）可执行迁移；TypeScript、Go、Java 为 `Planned`，只做范围、依赖、候选单元和风险分析（交付范围、依赖图、候选单元、风险清单、Oracle 与打包方案和未验证项），不借用 Python 语义猜测生成 Rust 实现。

默认按性能驱动模式逐热点单元推进（只有明确要求完整独立 Rust 应用时才以完整产品入口为目标）。三类证据缺一不可：保持断言强度的行为测试、相对固定源程序 Oracle 的无损差分、真实入口实际加载本次 Rust 构建的身份证据（源语言 fallback 全绿不算 Rust 通过）。Oracle 只证明兼容不证明业务意图，涉及业务语义的单元还需独立于源实现的 Intended Specification 或不变量，冲突时产出 Discrepancy Report 交授权裁决人处理而不自行选边。比较器和门禁都要有负控（故意错误实现必须失败），skip/allow 等绕行记为 verification taint 使结论只能为 `INCOMPLETE` 或 `BLOCKED`，未关闭的 P0/P1 阻止交付。无迁移目标的一般 Rust 编码不触发本技能。

**`best-rust` — Rust 工程、审计、严格交付与迁移验收的统一入口。** 按任务意图选择一条主路由：普通实现、修复与架构；带 P0–P3 报告契约的安全 / unsafe / 供应链审计；严格生产 Rust 与 JSON stdin/stdout 交付门禁（仅显式要求时启用）；跨语言移植到 Rust 的迁移验收。跨领域任务遵循每条适用路由但只设一条主路由（例如「审计 + 实现」先审计，再走工程路由修复）。

它把项目规则（`AGENTS.md`、`Cargo.toml`、workspace 布局、工具链与 CI）放在最前；非严格生产路由不给 clippy 强加 `-D warnings`；扫描器输出只作线索、必须经语义验证；默认不引入 `unsafe`（确需时隔离边界、用 `SAFETY:` 写明不变量并做最强验证）。P0/P1 必须关闭或经用户显式接受残留风险才能交付。其他语言迁移来的 Rust 单元，不能拿一次 `cargo test` 通过替代已记录的 parity、差分、基准证据和真实入口验证（基准要计入 bridge 与转换成本）；生产红线（可恢复失败路径禁止 `unwrap`/`expect`/`panic`/`todo`/`unimplemented`、干净 stdout 协议）只适用于显式生产交付路由。

**`add-tests` — 行为与风险驱动的测试设计和回归证据。** 范围限于本次请求的测试、fixture 和必要的测试配置，按最小有效层级选测试（纯逻辑优先 unit，跨数据库/HTTP/文件系统/消息边界用 integration，独立部署公共契约用 contract，关键用户路径才用 component/E2E，部署后少量 smoke），组合等价类、边界值、决策表和状态迁移推导用例。优先通过真实公开入口和 CI 可重复的真实依赖验证，不用大量复述实现结构的 mock。设计或审查模式保持只读。

修 bug 的回归测试必须先证明会在错误实现上失败（在未修复版本、受控反例或临时局部还原上证明），不能靠删用例、放宽断言或改正确需求取得绿色。若用户只授权补测试而回归测试暴露了产品缺陷，保留失败测试并报告缺陷，不擅自改实现。明确要求 TDD 时严格走 RED → GREEN → REFACTOR，其他任务也必须证明测试的区分力。覆盖率百分比只是发现盲区的信号，不是行为正确性的证明或统一目标。最终报告列出选用与排除的测试类型及理由、失败先行证据（无法取得则明确标未验证）、实际运行的命令与环境，以及未运行项、覆盖盲区、flaky 和环境限制。

**`debug-system` — 默认只读的根因分析、CI 归因与 UI 诊断。** 先固定仓库、精确快照、故障范围以及本次终点是诊断还是修复；诊断默认只读，用户明确要求修复才改目标代码（修改代理、DNS、`PATH`、凭据、共享服务或生产环境始终需另行明确授权）。把可观察事实与推测分开，优先用真实入口做最小复现，保留多个可证伪假设（实现、测试、基线、环境、数据状态），每次实验只改一个变量，从报错 sink 或污染状态沿调用链和数据流反向追到最早偏离正确行为的原始触发点，在触发点做最小修复而不是在症状处用兜底掩盖来源。

CI 失败按精确 SHA、run/job 和基线日志归因到本次引入、基线已有、测试缺陷、环境或基础设施、有证据支持的间歇性故障；排队、运行中、缺失或无权读取的日志都不算成功，只有同 SHA、平台和选择集的可信结果才可复用。UI 故障尽量匹配报告版本、系统和应用状态，先走原始步骤再做至多两个有依据的变体，保存脱敏截图或录屏，并分开报告确认、部分确认、未复现和阻塞。没有新诊断信息时不做同条件盲目重跑；根因未证实前给出当前最强假设与下一项最小实验，不宣称「已修复」。

**`review-security` — 威胁模型与可达路径驱动的安全审查。** 适用于对仓库、diff、模块、PR 的安全边界或部署配置做显式安全审计；完整 PR 正确性审查、评论定级与合并结论仍归 `review-prs`。默认只读：主动漏洞利用、扫描生产或第三方系统、访问凭据或修改网络配置需要单独明确授权，否则只用源码、配置和已有测试证据下结论。

分三阶段执行：威胁模型（入口/出口、资产、信任边界、身份角色、特权操作与敏感数据流；STRIDE 等类别只是调查提示，不是 Finding）→ 定向分析（从可控输入追踪到敏感 sink，核对 guards、框架默认行为、租户隔离、正路径与负路径）→ 验证与定级。置信度（`Confirmed`、`Likely`、`Theoretical`）与严重度分开；扫描器命中、危险 API 或缺少测试不自动构成 Finding，不可达、重复或无实际影响的候选项经自我反驳剔除，重要已排除误报连同排除依据保留供复核。输出按严重度排序把 Finding 放在最前，附证据与最小修复方向；没有 Confirmed 或 Likely Finding 时明确写出该结论及覆盖范围与剩余风险，因为「未发现问题」不等于「系统安全」。

### 文档、技能与 MCP 工具

**`write-docs` — 区分「已发布可用」与「只是合并/批准」的源码实证文档。** 负责起草和更新发布说明与 changelog、功能指南、迁移指南、API 文档和可长期独立阅读的技术说明。动笔前先确定受众、读者任务、文档类型，以及应当更新现有规范页面还是新建页面，再从当前源码、diff、配置、测试结果和权威资料取证。仅有实现或规格批准不能证明已对用户可用；未确认的发布状态、默认值和兼容性保持未知，不用 `VERIFY` 占位符包装成交付事实。生成文档找到权威源修改并重新生成，不手改产物制造第二事实源。除链接与构建检查外，还做读者走查——读者能否从常见入口找到页面、理解任务并执行步骤——示例注明已验证可运行或仅供说明。

**撰写不等于审查。** `write-docs`（由 `review-docs` 更名，使名称与职责一致）负责起草并核查文档。审查已有文档或文档类 PR、给出问题定级与合并结论属于 [`review-prs`](review-prs/SKILL.md) 的范围。遇到 Rust 或文档类 changed surface 时，`review-prs` 可调用已安装的 [`best-rust`](best-rust/SKILL.md) 与 [`write-docs`](write-docs/SKILL.md) 作为可选领域协作者：它们只提供候选 findings 或事实核查线索，仲裁、定级和发布责任仍归 `review-prs`；协作者缺失时回退评审协议。

**`skill-authoring` — 证据驱动的技能编写、修改与触发评估。** 分工是 `description` 负责选择、`SKILL.md` 保留核心不变量、`references` 承载按需资料；本技能保持这种结构，使用包内相对链接，不带机器特定路径或隐含 sibling 依赖。只是拿现成技能做普通编码任务时不自动触发。修改技能前必须先有可重复的 baseline（当前版本、输入、预期选择或行为、实际结果与失败签名）；没有 baseline 只能提出假设，不能声称修改带来了改善。

最小闭环先跑少量高信号用例（正触发、负触发、部分资料、工具缺失、停止条件），在修改前把失败归类（未选择、错误选择、部分读取、规则误解、执行偏离、宿主能力缺失），只改能解释失败的描述、入口或参考路由，再用同一组未变用例加必要的边界测试复测，不换更容易的新用例冒充通过。选择正确性、流程遵守、最终任务结果、延迟与成本分开报告——结构校验通过不等于行为改善。默认只读分析，不直接覆盖已安装技能；修改源包、安装/同步、上传会话材料或发布报告分别需要对应授权。

**`mcp-builder` — 最小、面向任务的工具设计与客户端级验证。** 只有当工具发现、标准客户端复用或受控能力暴露确有收益时才引入 MCP——单次脚本或直接函数调用不强行包装成服务器。工具按可观察的 agent 任务设计为少量正交操作（区分只读发现与有副作用的执行），不逐 API 文件或字段镜像。每个工具写明用途、何时不用、输入输出 schema、授权范围、超时、分页、错误与幂等性。拒绝提供任意上游调用的通用隧道，也不允许用一个 `action`、`method` 或布尔开关混合权限和副作用不同的操作；凭据沿用项目已有 secret 机制，绝不进入普通参数、日志、示例或返回值；写结果未知时先对账或返回 `outcome_unknown`，不盲目重试。

默认先交付最小设计和一条从 MCP 客户端到真实能力边界的窄验证切片，再按已验证需求扩展。验收必须用真实或可控 MCP 客户端测试 discovery、schema 校验、调用和错误传播（单元测试不能单独证明客户端可用），分别测试只读与写权限，并记录实际传输、客户端与依赖版本，以及外部系统是否用了替身。写代码、安装依赖、启动服务、修改配置、连接真实系统与发布分别受对应授权和仓库规则约束。

### PR 评审、浏览器通道与辩论

**Review 包范围与镜像目录。** `review-prs` 索引 10 个仓库的项目画像和历史诊断材料，分别匹配 fork 身份；诊断经验不自动增加检查门禁。未设置 `REVIEW_ROOT` 时，PR 审查镜像默认放在 `~/pr-review`（Windows：`%USERPROFILE%\pr-review`）；设置该变量可指定其他任务目录。

**`web-ai-review` 是执行通道，不是第二套评审协议。** 它把同一份 live 快照分发给多个网页版账号，再按 exact head 在本地仲裁每条 finding；定级、行内评论与合并结论仍由 [`review-prs`](review-prs/SKILL.md) 负责。它需要一条浏览器通道：先用宿主的 extension 通道，宿主未注入浏览器访问时改用 Playwright MCP 持久化 profile（`--user-data-dir`，各站由用户手动登录一次）；两者都没有时该账号记为不可用。只能触达文本模型时降级为贴 diff 模式。

**diff 离开本机前的数据边界。** 任何 diff 离开本机前，快照脚本先过数据边界：私有或可见性未知的仓库会停下，直到用户点名接收服务商并同意后才以 `--allow-private` 继续；新增行命中凭据或个人数据模式时停止，并以 `文件:行号: 模式名` 报告位置而不含值。点名本技能评审扫描通过的公开仓库 PR 即视为同意向其候选池账号发送；技能被自动加载时先问一次。

**`cross-debate` 执行路径与候选池。** `cross-debate` 接受任何获授权的执行路径，包括网页版 AI 账号。已登录账号标识用户本人的会话，但模型服务商仍会接收输入；敏感数据必须先脱敏或取得显式授权。本地 agent、CLI 模型或 API 缺失或超额时，它先枚举（用户点名 cross-debate 即视为同意，当前对话或任务内不再重复询问）宿主的浏览器通道——先用 extension 通道，缺失时用 Playwright MCP 持久化 profile——并按候选池顺序至少选出三个已登录账号尝试：ChatGPT、ChatGLM、Qwen（qianwen.com 优先，chat.qwen.ai 备用）、DeepSeek、Kimi、Grok 与 Gemini。账号是参与方，不是绕过协议的捷径：独立性、证据与诚实降级照旧适用，同一模型家族的多个账号是多视角而不是多模型共识。通道机制由 [`web-ai-review`](web-ai-review/SKILL.md) 维护，两个包各自可独立安装。

### 宿主维护

**`token-radar` — 免费大模型 API 额度情报的本地目录。** 它把七个持续维护的开源情报仓库（free-llm-intel、token-fbi、FreeToken、ai-freebie-radar、ai-welfare-hub、ai-coding-welfare、free-newapi）发布的数据聚合成 `~/.token-radar` 下的统一目录与每日快照，生成新增、变化、下线与 7 天内到期报告，并支持按关键词本地检索。其中六个仓库发布 JSON，free-newapi 只有 README，脚本解析其中的 HTML / Markdown 表格。注册链接统一去掉 `aff` / `ref` / `utm_*` 等推广参数；到期日无法解析的条目标为无效，不当作长期有效。辅助脚本（`token-radar/scripts/radar.py`，Python 3.11+ 标准库，无第三方依赖）只读取公开数据并写本地缓存，不代理注册或领取额度，不修改模型网关配置。

**`compress-wsl` — 给只增不减的 WSL2 虚拟磁盘（`ext4.vhdx`）瘦身。** 发行版内删文件不会缩小宿主上的 `ext4.vhdx`；本技能通过导出 → 注销 → 导入重建紧凑 vhdx（把 `--import-path` 指到另一块盘即可顺带把发行版迁过去）。它只用于 WSL2 主机治理，不是一般文件清理，且不适用于 Docker Desktop 自管的 `docker-desktop` / `docker-desktop-data` 发行版。辅助脚本（`compress-wsl/assets/compress_wsl.py`，Windows + Python 3.11+，只依赖标准库与 `wsl.exe`）无硬编码发行版名、用户名或路径。

注销后数据只存在于导出 tar 里，因此安全门禁先于破坏性步骤：确认备份 tar 存在且达到体积下限前，脚本绝不执行 `wsl --unregister`；空间预检要求 tar 与新 vhdx 各有 ≥1.3× 发行版实际用量的可用空间（同卷且非原卷时合并计算），空间不足时会建议其他可用盘。在克隆根目录先跑 `python compress-wsl/assets/compress_wsl.py --distro Ubuntu --preflight-only`——它不创建目录、不改 `wsl.conf`、不清理、不导出、不注销（读取根分区用量可能启动已停止的发行版并执行其启动命令）。完整流程在关闭依赖 WSL 的程序（Docker Desktop、VS Code Remote-WSL、运行中的终端）后，于管理员终端执行。默认流程在导出前删除 `/var/log` 下 `*.log` / `*.gz` 与 `/tmp` 旧文件（加 `--skip-clean` 保留日志；socket 清理仍执行），任一步失败立即停止。最后自动核对默认登录用户（`whoami`）与 `/home`、`/root` 文件数/总字节快照是否与导出前一致——只有两项都真实核对通过才提示备份 tar 可安全删除；手动复核（`wsl -d <发行版> -- whoami`、`df -h /`、宿主 vhdx 体积）后删 tar 更稳妥。不想跑脚本时也可按[九步手动清单](compress-wsl/references/how-it-works.md)执行。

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

**从 `review-docs` 迁移（v0.14.8 起更名）：** 包目录与调用名由 `review-docs` 改为 `write-docs`。安装 `write-docs` 不会删除已安装的 `review-docs`：两个包会同时被主机发现，旧副本继续生效，`$review-docs` 调用也不会迁移。请从你安装过的每个技能根目录删除旧的 `review-docs`，并把现有调用改为 `$write-docs`。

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

每个技能包含 `SKILL.md`、`agents/openai.yaml` 和 `references/`；Task Issue 模板放在 `task-issue/assets/`。`x2rust` 的辅助脚本在 `x2rust/scripts/`，报告模板在 `x2rust/templates/`，Web 服务专档的 MIT 许可证文本在 `x2rust/licenses/`；`compress-wsl` 的维护脚本在 `compress-wsl/assets/`；`web-ai-review` 的 PR 快照与答复校验脚本在 `web-ai-review/scripts/`；`token-radar` 的聚合脚本在 `token-radar/scripts/`。仓库另含 `scripts/validate.py`、校验器回归测试、`.github/` 协作模板与 CI，以及 `docs/` 转换依据。

详见[架构](docs/architecture.md)、[来源](docs/provenance.md)、[导入清单](docs/source-manifest.json)及[行为验证](docs/validation.md)。另有两条仓库级口径：[授权边界](docs/authorization.md) 固定十四个包共同继承的按动作下限，并索引每个包自己的授权表述；[知识分层](docs/knowledge-layers.md) 固定「规则 / 经验 / 诊断」的优先级、晋升门禁与退役后的引用核对要求。`tests/test_governance_docs.py` 在这些情况下失败：某个包在授权索引里没有对应行、被索引的原句已不存在、或两份 README 之一不再链接这两个页面。本仓库是这些技能包的维护源，运行时不加载上游资料，也不自动同步上游。导入清单记录每份来源的工作区字节摘要，以及是否与导入输入不同，导入日期不代替历史验证日期。社区文档中英文对照，技能正文与参考资料当前以中文提供。

## 校验

仓库校验、`compress-wsl` 辅助脚本、`web-ai-review` 辅助脚本（`pr_snapshot.py`、`validate_answer.py`）以及 `token-radar` 辅助脚本（`radar.py`）需要 Python 3.11 及以上；`x2rust` 随包脚本保持 Python 3.9+ 可导入；其余十个技能只有说明文本，不要求 Python。在克隆根目录执行：

```sh
python -m venv .venv
# 按当前 shell 激活 .venv 后：
python -m pip install -r requirements-dev.txt
python -m pip check
python -m ruff check scripts tests
python -m ruff format --check scripts tests
python -m ruff check --isolated --select E9,F x2rust/scripts x2rust/assets compress-wsl/assets web-ai-review/scripts token-radar/scripts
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
