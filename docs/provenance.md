<!-- SPDX-License-Identifier: Apache-2.0 -->

# 来源、许可证与维护范围

第一版按维护者本次转换指令，将维护者提供的架构工作资料转成技能。仓库外工作材料由维护者保管，本仓库不持有其工作副本。

工作资料的摘要与修订标记见 [source-manifest.json](source-manifest.json)。各包也保留自己的 `references/provenance.md`。`working_tree_sha256` 是输入材料按提供时内容计算的字节摘要；`adapted_from_input` 表示本仓库的对应内容是否经过转换（入口提炼、拆分、参数化或删改）而与该输入不再逐字一致。

转换包括入口提炼、按阶段/角色/风险拆分、索引与模板抽取、个人机器路径参数化，以及退役与当前 review 协议冲突的旧线程操作。原协议和项目规则 ID 保留。材料中的工具、PR 或库引用是历史线索，不表示获得第三方背书或完成当前验证。

仓库沿用原有 Apache-2.0 英文 `LICENSE`，本次核对其归一化换行后的内容与 Apache 官方版本一致，未改写英文条款。中文翻译是本次新增的阅读辅助，不替代英文原文。各技能复制完整英文许可证，并包含来源 `NOTICE`，保证单独分发时保留归属。

本次使用依据是维护者提供材料并明确要求在本 Apache-2.0 仓库实施转换。该事实不构成对其他材料全部内容的许可证判断，也不授权未来任意导入。后续贡献应核实权利、许可证和 NOTICE，不能仅凭可读性就认为可重新许可。

项目名称、owner/repo、Apache 与其他商标仅用于来源和兼容性识别；本仓库不宣称 ASF 项目身份或商标许可。不捏造 ASF 版权归属、发布认证、维护者名单或安全邮箱；私密报告渠道的实际状态以仓库设置为准（见 `SECURITY.md` / `SECURITY_CN.md`）。

已保留历史日期和最小调查证据；未拷贝输入材料中的 API 响应、审计流水、Issue 发布回执或构建产物。导入不刷新历史验证日期，也不声称历史 PR 当前可合并。敏感内容的快速模式检查不能证明资料已完成所有隐私审计。

## 2026-11-30 Web 服务专档

`x2rust` 的 Python Web 服务专档作为 Python 适配器的可选分支维护，不改变 `x2rust` 主体 Apache-2.0 分发。专档未运行目标项目的数据库探测、双跑、容器构建或 CI；脚本在本包合成夹具上做了冒烟测试，但仍不构成对具体目标项目的行为验收。与具体项目绑定的默认路径、字段名、辅助模块名单和排序白名单已移除，通用默认值改为可用环境变量覆盖。

## 2026-12-06 WSL 磁盘压缩脚本改编

`compress-wsl` 包以 Python 3.11+ 标准库重写并参数化原脚本的硬编码发行版名、用户名与路径；导出前的内部清理与 socket 清理两段 bash 保留原清理逻辑，但改为按命令存在性判断，缺少 `apt-get` 或 `journalctl` 时自动跳过。改编范围、逐项差异和未改动项见 [compress-wsl 的 provenance](../compress-wsl/references/provenance.md)。本次改编未在目标主机上重放原脚本的完整流程，各发行版的实际行为以用户主机的验收输出为准。

## 2026-12-07 多观点与文档工作流改编

`cross-debate` 与 `review-docs` 两个包从同次提交的编码工作流材料提炼终止确认与共享文件交接规则。导入内容经过裁剪和跨宿主改写，不依赖上游运行时或其他技能；未验证真实多模型调度。

## 2026-12-13 `py2rust` 可信证据方法增补

按维护者提供的 Anneal 综合评估报告，为 `py2rust` 增加规格独立、Discrepancy Report、正负控、证据失效、验证降级留痕、Finding 生命周期、交付边界审计和按需安全边界的方法论，并新增轻量证据账本检查器与测试。包内来源边界见 [x2rust 的 provenance](../x2rust/references/provenance.md)。

本次只吸收工程方法，不复制 Anneal 的 Lean/MIR 证明体系、Receipt Schema、CI workflow 或源码，也不把 Anneal 作为运行依赖。新增规则不把迁移结果称为形式化证明。该增补未使用目标项目的真实迁移数据、外部服务或 live agent 会话。

## 2026-12-13 `py2rust` → `x2rust` 分层重构

按维护者的新决策，将 `py2rust` 升级为 `x2rust`：目录、frontmatter、调用名和包内入口同步改名；原 Python 迁移能力保留为 Python 适配器，通用规则拆到 `references/common/`，TypeScript/Go/Java 以 `Planned` 状态登记，Python Web Service Profile 迁到 `references/profiles/python-web-service/`。本次重构不引入 Anneal 依赖，不复制其 Lean/MIR/Receipt Schema/CI，也未实现 TypeScript、Go 或 Java 的可执行适配器。

历史 CHANGELOG 和本节早期条目中的 `py2rust` 保留为历史名称；当前维护源是 [x2rust 的 provenance](../x2rust/references/provenance.md)。

## 测试、调试与安全技能（2027-01-01）

`add-tests`、`debug-system`、`review-security` 均为本仓库独立维护的新包，根据维护者确认的行为测试、系统化诊断和安全审查需求形成。三包使用仓库内原创规则与通用工程方法，不携带外部文本、脚本或运行时依赖；分别记录测试设计与覆盖边界、根因与 CI/UI 诊断边界、威胁模型与 Finding 证据边界。详细适用范围见各包 `references/provenance.md`。

同日为 `review-docs` 增加功能指南和技术说明的文档影响清单、读者任务、公开可用性证据、生成文档源头、视觉证据和读者走查。新增内容由本仓库独立整理，具体边界见 [write-docs 的 provenance](../write-docs/references/provenance.md)。

## 交付、技能评估、MCP 与工作流增强（2027-01-01）

`skill-authoring`、`mcp-builder` 均为本仓库独立维护的新包，分别根据维护者确认的技能行为评估和 MCP 工具设计需求形成。两包使用原创规则与通用工程方法，不携带外部文本、脚本或运行时依赖；详细边界见各包 `references/provenance.md`。

同日把原 `deliver-change` 包中适用于已批准任务执行与收尾的交付终点、工作区与提交边界、冲突恢复和交接规则并入 `task-issue` 的交付附录，并在 Task Issue 模板增加交付终点字段；该包已删除，阶段路由与专业实现、审查规则仍由对应 Skill 负责。同日为 `task-issue` 增加规格双向追溯与本地 refine，为 `review-prs` 增加 R21 规格证据矩阵，为 `web-ai-review` 增加逐账号分片 pilot 和可恢复账本，为 `cross-debate` 增加固定比较维度和重复产出去重。新增内容由本仓库独立整理，各包 provenance 记录适用范围与未改变的授权边界。

## 2026-12-14 网页 AI 账号评审通道改编

`web-ai-review` 包提供网页版 AI 账号的 PR 评审通道，导入日期为 2026-12-14。取 PR 快照的脚本由 PowerShell 改写为 Python 3.11+ 标准库实现；硬编码的用户目录改为按环境变量推导（Windows 上是 `%LOCALAPPDATA%`）；宿主专有的浏览器控制接口名保留为示例，通用要求写成与宿主无关的表述。改编范围与未改动项见 [web-ai-review 的 provenance](../web-ai-review/references/provenance.md)。

本包没有复制任何账号、凭据或扩展二进制，也没有把试点机器上的通道状态当作可移植能力：通道是否可用取决于使用者的浏览器、扩展与宿主。一次真实 PR 评审试点不构成对其他仓库或环境的验证记录。

同日增补中文网页账号通道（Qwen / DeepSeek / Kimi）与超时预算：小请求（输入 ≤ 10,000 字符且只涉及单文件 / 单函数 / 单一事实点）30 秒，大请求（输入 > 10,000 字符或跨文件 / 整份 diff / 需对照多份材料）120 秒，判不准按大请求处理。这部分不是来源材料，而是本机对三个已登录账号的实测记录：短提示词三站都在 10 秒内返回；58K 字符的整份 diff 在 Qwen 与 DeepSeek 上 90 秒内仍在思考、DeepSeek 98 秒才收尾，大请求上限因此取 120 秒；DeepSeek 与 Kimi 会把较长粘贴转成 `TXT` 附件块，此时 Enter 不发送，需要点各自的发送控件。增补内容与边界见 [web-ai-review 的 provenance](../web-ai-review/references/provenance.md)。换账号或换机器后需重测，不直接沿用这些秒数。


## 2026-12-14 `cross-debate` 网页版参与路径增补

按维护者指示，把 `web-ai-review` 包的方法层内容增补进 `cross-debate`，使网页版 AI 账号成为该包承认的一条外部参与路径。改编输入取自 `web-ai-review` 提交 `243b1b1` 的入口与两份参考（逐份字节 SHA-256 与拼接摘要见该包 provenance 与 [source-manifest.json](source-manifest.json)）。

改编范围：只取方法层规则——能力边界（哪些账号能读 live 仓库、其余需要自足输入）、参与者身份记录与模型家族独立性判断、失败与超时记为失败参与者、只读与发布边界、外部答复的证据地位、参与者记录格式。未复制通道安装、宿主登记、浏览器枚举与快照脚本；那些内容仍由 `web-ai-review` 维护。按 CONTRIBUTING 的要求，`cross-debate` 包内相对链接不指向相邻技能，本包不依赖 `web-ai-review` 也能独立运行。

本次增补没有新增可执行脚本，也没有把网页账号的可达性当作可移植能力：是否可用取决于使用者的账号、浏览器与宿主。

## 2026-12-20 `cross-debate` 本地路径不足后的网页降级顺序

动机：上一轮只把网页账号写成“又一条参与路径”，没有说明本地 agent / CLI / API 缺失或超额时应先尝试这条路；真实使用中出现本地模型超额后直接收口为单路径结论、网页通道完全未尝试的情况。

实现：`cross-debate/SKILL.md` 增加本地路径不足时的降级顺序——先枚举 extension 型浏览器通道，再按当时已登录站点尝试 ChatGPT、Gemini、Grok、Qwen、DeepSeek 与 Kimi；单站失败或超额跳下一个，全部失败才自检。`references/web-hosted-participants.md` 同步该顺序，并新增“降级路径记录”：必须记录触发原因、尝试过的账号与结果；“未尝试”不得写成“不可用”。此段只表示当时的站点集合与顺序；候选池随后扩容为 ChatGLM、Qwen、ChatGPT、DeepSeek、Kimi、Grok 与 Gemini，授权条件由下一节修正，站点控件仍以当次页面为准。

## 2026-12-20 `cross-debate` 网页账号的外发口径修正

动机：用户已登录的网页 AI 账号是用户自己的账号会话；此前把这类发送统称为“交给第三方并需单独授权”，与 `web-ai-review` 的执行口径不一致，也让本地路径不足后的网页降级多出一轮无意义的确认。

实现：`cross-debate/SKILL.md` 与 `references/web-hosted-participants.md` 一度改写为——发送到用户已登录的网页 AI 账号不属于向第三方外发，网页参与路径被使用时即可发送问题、约束与必要的代码或证据；凭据与令牌仍禁止进入输入，材料仍按判断所需最小范围发送。远端服务或 CLI 代理仍按外部服务处理，需单独授权。独立立场隔离、只读发布边界、超时预算与本地仲裁不变；此段只表示当时的实现，授权边界随后由下一节重新收紧。

## 2026-12-20 `cross-debate` 网页降级的同意与敏感数据修正

动机：自动降级和登录态外发口径会绕过 `docs/authorization.md` 的 A1/A2/A4：点名 cross-debate 不等于同意使用网页账号，登录状态也不能豁免模型服务商处理私有源码、个人数据或未获授权内部材料。

实现：本地路径不足后的自动网页降级增加用户当轮同意条件；恢复凭据、令牌、个人数据、私有源码和未获授权内部材料的剥离要求，网页参与路径只发送脱敏后的最小证据。README、README_CN 与网页参与路径参考同步该口径。

## 2026-12-20 `cross-debate` 网页预算调宽

实现：网页账号的提交预算按维护者要求调整为小请求 90 秒、大请求 300 秒；判不准仍按大请求处理，计时和收口语义不变。切片逐片判定预算，整轮等待总时长另计。

同日同步调整 `web-ai-review` 的网页通道预算与引用说明，使两个 skill 的超时口径一致。两个 skill 的 provenance 都记录本次口径变更；Qwen 入口在两个 skill 中补全为 `https://chat.qwen.ai/`。

## 2026-12-20 网页候选池扩容

实现：按维护者指定把 ChatGLM 加入 `cross-debate` 与 `web-ai-review` 的网页候选池，入口为 `https://chatglm.cn/`；MiniMax 一度加入后，因探针触发周额度且维护者要求排除，最终从候选池移除。降级顺序、通道矩阵、中文通道标题、提示词通道清单与 README 同步。ChatGLM 按无 GitHub 连接器的网页账号处理，只能接收自足文本；提交方式与站点控件尚未实测，站点表记为“待实测”。

同日完成统一短探针并据其更新候选池默认顺序：ChatGLM、Qwen、ChatGPT、DeepSeek、Kimi、Grok、Gemini。ChatGLM 约 15 秒，Qwen 约 20 秒，ChatGPT 约 21 秒，DeepSeek / Kimi / Grok 约 35 秒，Gemini 约 40 秒；除 Grok 多一句英文外均精确回答。MiniMax 提交成功但周额度耗尽，未产出回答。该排序只反映本次速度与质量，不替代按次的登录态、额度与站点可用性检查。

同日按维护者要求调整选路规则：ChatGPT 固定排到候选池首位，后续按 ChatGLM、Qwen 双入口、DeepSeek、Kimi、Grok 与 Gemini 排列；每次评审至少选出三个可用账号，不可用站点跳过并记录，不足三个时如实说明缺口。

## 2026-12-20 Qwen 双入口对照

实现：对照 `https://chat.qwen.ai/` 与 `https://www.qianwen.com/` 后保留两个 Qwen 入口。`qianwen.com` 作为短任务主入口，四轮约 30 秒；首轮违反严格 JSON 约束。`chat.qwen.ai` 作为备用入口，四轮正确；首轮输出畸形 JSON，一道中文推理题超过 420 秒。两个入口可能同属 Qwen 模型家族，同轮不得计为独立模型家族；协议敏感结论仍必须本地仲裁。

## 2026-12-17 `best-rust` 验证方法改编

按维护者决策新增原创 `best-rust` 包，用于普通 Rust 工程、审计、严格生产交付和迁移验收路由。维护者本地 Rust 工作流实验和 marketplace 草稿没有清晰独立许可证或贡献授权，未复制其源文本、脚本、模板、图标或元数据；只复用任务分解、路由概念和工程教训，包内来源记录见 [best-rust 的 provenance](../best-rust/references/provenance.md)。

`best-rust/references/verification.md` 改编自 `x2rust` 通用验证参考中的一般性证据、负控、门禁、兼容性和报告概念，许可为 Apache-2.0；迁移专属 Oracle 记录、语言适配器、bridge 所有权和验证台账保留在 `x2rust`。

TypeScript、Go、Java 的 Planned 分析参考见 [x2rust 的 provenance](../x2rust/references/provenance.md)。TypeScript、Go、Java 保持 `Planned`：仅新增分析与规划参考，不新增可执行迁移器、运行时依赖或语言状态升级。

## 2026-12-31 `cross-debate` 网页降级的同意改为任务内有效

动机：上一节加的“当轮同意”让本地路径不足后的降级每轮都要重新确认。2026-12-27 的一次运行里本地只剩 2 个参与方（GLM-5.3-Flash 额度耗尽），组织者据此停在 2 个并报告“未使用网页账号”，没有尝试任何已登录账号。Issue #202 指出这一点，并主张点名即授权。`docs/authorization.md` 的 A2 规定授权只来自用户在当前对话或任务中的表达，技能文档不能自行扩权，所以由维护者批准后在该文件 A3 把「点名 cross-debate」登记为第二处点名即授权的例外，并把同意的粒度定为“当前对话或任务”；数据边界与 CLI 代理的单独授权不变。

实现：`cross-debate/SKILL.md` 与 `references/web-hosted-participants.md` 改为——用户点名 cross-debate 即给出自动尝试已登录网页账号的同意，当前对话或任务内持续有效，后续降级不再重复询问；用户说“不要用网页账号”或只允许本地路径时以更窄指令为准。数据边界句同步改为不再以“已获用户同意”为前置条件，并写明同意只覆盖已脱敏的问题、约束与最小证据。敏感材料剥离、最小证据、记录格式、三账号下限与只读发布边界不变；远端服务与 CLI 代理仍需单独授权。README 与 README_CN 同步。

## 2027-01-01 `web-ai-review` 发送前数据边界

动机：Issue #158 指出 `web-ai-review` 把 PR diff 发给网页账号前没有私有仓库、敏感内容与同意检查。`cross-debate` 的边界句（剥离凭据、令牌、个人数据、私有源码，发送私有材料需显式授权或脱敏）是本包借鉴的方法层来源；两包独立安装，本包在自己的 `SKILL.md` 与脚本里实现同一要求，不链接 sibling。决策经 `cross-debate` 三方辩论后按多数派最小形态落地，过程见 [validation](validation.md)。

实现：`pr_snapshot.py` 的可见性检查与敏感扫描是本包新增，不是来源材料；扫描模式为已知高信号形态的粗筛（私钥块、常见厂商令牌、JWT、带值赋值、手机号、身份证号、邮箱），不宣称完整覆盖。`docs/authorization.md` 把「点名本技能评审扫描通过的公开仓库 PR」登记为第三处点名即授权例外；私有仓库、可见性未知与扫描命中仍需显式同意并点名接收服务商。

## 2027-01-01 `cross-debate` 网页路径可靠性核验

动机：PR #211 把 `web-ai-review` 的网页通道从「能提交、能读文字」收紧为可核验的发送、提交与读取流程；`cross-debate` 的网页参与路径使用同类账号与浏览器通道，需要同一套可靠性边界。

实现：`cross-debate/SKILL.md` 与 `references/web-hosted-participants.md` 增加发送前页面风控、提交后气泡 / 附件读回、对话 id 核对、读取后 `STALE` / `NO_NEW` / `ECHO` / 过渡态处理、UI 警告三分类与脱敏、ChatGPT `aria-live` 完成信号、模型家族表、交叉质询围栏与隐藏作者、频率上限与 24 小时冷却。两包相邻时只指向 `../web-ai-review/scripts/validate_answer.py`，不复制脚本；独立安装时按同一规则手动检查并记录。

边界：没有引入 `web-ai-review` 的 PR finding JSON 契约，`ok` 仍只是机械粗筛。分类器的相似度、长度与横幅阈值没有复制到 `cross-debate`；真实站点误报 / 漏报率与频率上限安全性均标为待实测。数据边界、点名后的网页降级同意范围、三账号下限、只读发布边界、时间预算与独立立场隔离不变。

## 2027-01-01 `review-docs` → `write-docs` 更名

按维护者决策，将 `review-docs` 更名为 `write-docs`：包目录、frontmatter `name`、`agents/openai.yaml` 的 `default_prompt`、`review-prs` 可选领域协作引用、授权索引和 eval 用例（含 controls 文件名）同步更新。更名原因是 `review-` 前缀容易与文档评审混淆，README 阶段收尾示例曾因此把 `review-docs` 写成评审文档的工具；包职责未变，仍是基于证据撰写并核查文档，文档审查与文档 PR 评审结论仍归 `review-prs`。包内规则与来源范围未变，见 [write-docs 的 provenance](../write-docs/references/provenance.md)。

历史 CHANGELOG、`docs/validation.md` 和本文件早期条目中的 `review-docs` 保留为历史名称；当前维护源是 `write-docs/`。

## 2027-01-02 `token-radar` 新增包

动机：维护者需要每日汇总免费 LLM API 额度与 token 情报，自动检索结果零散且难以去重与对比。本包把七个开源情报仓库（free-llm-intel、token-fbi、FreeToken、ai-freebie-radar、ai-welfare-hub、ai-coding-welfare、free-newapi）发布的公开数据聚合成成本地目录与每日快照，并提供 `sync` / `query` / `report` / `stats` 命令和每日简报流程（`references/daily-brief.md`：在 `sync` 报告之上用 WebSearch 补搜增量，按可信度标注后输出）。

实现：`scripts/radar.py`、统一 schema、快照 diff 与简报流程为本仓库原创，只依赖 Python 标准库；运行时从 `raw.githubusercontent.com` 读取 free-llm-intel、ai-coding-welfare、token-fbi、FreeToken、ai-freebie-radar、ai-welfare-hub 发布的 JSON，并解析 free-newapi 的 README 表格，不复制其内容进包。注册链接里的推广 / 归因参数在统一入口去掉，到期日无法解析的条目标为无效。运行数据写入 `~/.token-radar`（`TOKEN_RADAR_HOME` 可覆盖），不写技能包或仓库。数据源许可证与边界见 [token-radar 的 provenance](../token-radar/references/provenance.md)。

边界：不注册账号、不领取额度、不保存 API key、不修改模型网关配置；读取 magpie `providers.json` 仅用于标注「已接入」。不宣称各数据源每日一定更新或额度持续有效；token-fbi 仓库未声明许可证，只读取其公开数据。
