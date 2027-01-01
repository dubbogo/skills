<!-- SPDX-License-Identifier: Apache-2.0 -->

# 来源与改编边界

本包由本仓库独立维护，提供网页版 AI 账号的 PR 评审通道与本地仲裁方法。

## 2027-01-01 分片 pilot 与恢复

按维护者确认的大输入可靠性需求，新增逐账号 pilot、固定 run 与 chunk 身份、内容摘要、attempt 和对话证据的可恢复账本，以及按稳定顺序合并和完整覆盖口径。新增规则由本仓库独立整理，不改变数据边界、站点预算、本地仲裁或发布权限；本包不新增外部运行时依赖。

改编范围：

- **脚本语言重写**：取 PR 快照的脚本由 PowerShell 改为 Python 3.11+ 标准库实现（`subprocess` 调 `gh`、`argparse` 解析参数、`json` 输出元数据），与仓库 CI 的 Python 门禁一致，也不依赖 PowerShell 执行策略。参数语义保持一致：`--list` 列出开放 PR 的精确 head，`--number` 落地单个 PR 的 diff 与元数据，PR 非 OPEN 时直接终止。
- **机器路径参数化**：来源脚本把宿主扩展路径写死为某个用户目录，本包改为按环境变量推导（Windows 上是 `%LOCALAPPDATA%`），并把扩展安装与宿主登记的说明改为「按浏览器查表」，不再绑定具体用户名。
- **宿主细节通用化**：来源文档直接调用某个宿主的浏览器控制接口名，本包保留其作为「Codex 上」的示例，同时把通用要求（枚举浏览器实例、只选扩展型浏览器、每轮重新枚举、不劫持用户标签页）写成与宿主无关的表述，便于其他宿主复用同一流程。

未改动：五步评审流程、四类硬约束、通道能力边界（只有挂 GitHub 连接器的账号能读 live 仓库）、各路 prompt 模板、超时记为失败参与者、只读边界与逐条授权发布的规则。

边界：本包只提供通道与仲裁方法，不提供账号、凭据或扩展的安装服务，也不代替评审协议本身——finding 的定级、行内评论发布与合并结论仍属于评审协议（例如本仓库的 `review-prs`）。来源材料中记录的是维护者本机的一次试点（多浏览器、多账号、一次真实 PR 评审），不构成对其他主机环境或其他仓库的验证记录。

## 发布前的评审修复（2026-12-14）

代码评审指出四个真实缺陷，均已修复并补了回归测试（仓库 `tests/test_web_ai_review_snapshot.py`）。复查后按同批意见又收紧四处：

- **快照必须绑定不可变提交**：原实现先记录 head SHA 再取 diff，作者在两步之间推送时会把新 head 的 diff 与旧 SHA 配成一对，违反本包「exact head」硬约束。改为按 base 与 head 的 SHA 对取 diff；文件列表来自实时 PR 文件端点，读取后再复核 head、base、state 与 `updated_at`，任一变化即报错退出且不落盘，避免 A→B→A 的 head 变化留下不一致的文件列表。
- **文件名单改用结构化载荷**：原实现用 `diff --git a/(\S+)` 解析文件头，含空格的路径会被截断成 `a`，带引号的路径会被整条漏掉，重命名只报旧路径。改为读取 API 的结构化文件列表，重命名同时给出旧名与新名。
- **diff 文件按私有权限创建**：原实现直接写文件，在 POSIX 上落成 `0644`，共享主机上的其他本地用户可读到私有 PR 的 diff。改为创建时即用 `0600`，默认输出目录改为私有临时目录。复查两次补正：`os.open` 的 mode 只在创建文件时生效，复用上一次运行留下的同名文件时权限不会被收紧，而先写后 `chmod` 会让内容短暂可读；随后又改为**新建私有临时文件再原子替换**目标路径——内容从不落在权限宽松的 inode 上，已经打开旧文件的读者继续读到旧内容而不是新 diff；权限收紧失败时直接报错退出，不静默继续。
- **连接器取数的判据收紧**：原文把回答里带 `utm_source=chatgpt.com` 的链接当作连接器取数的证据，而模型也可能写出这种链接。改为只作提示，判定依据是能否按自检要求列出仓库当前开放 PR 的编号与 head SHA，再与 `gh` 逐条比对。
- **文件列表改用可分页的 PR 文件接口**：复查指出 compare 接口的 `files` 只在第一页返回、上限 300 个文件，继续翻页不会得到更多文件，因此按页翻页并以「最后一页是否满页」判断截断的做法不成立，文件数可能静默缺失。改为读取可分页的 PR 文件接口（上限 3000 个），并把 compare 接口的 300 文件 diff 上限单独报告为 `diffMayBeTruncated`，超限时在标准错误给出告警。
- **base 也要复核**：diff 用记录的 base 与 head 取，文件列表却来自实时 PR；base 分支在取快照期间推进时，文件列表会描述另一次比较。改为取完后同时复核 head 与 base 的 SHA，任一变化即报错退出。

修复未改变本包的评审方法、prompt 模板与通道边界。

## 中文网页账号通道与超时预算（2026-12-14 增补）

本节不是来源材料的一部分，是在本机 Chrome 同一 profile 上对三个已登录账号实测后补写的通道说明。

- **增补内容**：通道矩阵增加 Qwen / DeepSeek / Kimi 三行；超时规则由「各路都要设超时」细化为可判定口径——小请求（输入 ≤ 10,000 字符且只涉及单文件 / 单函数 / 单一事实点）30 秒，大请求（输入 > 10,000 字符或跨文件 / 整份 diff / 需对照多份材料）120 秒，判不准按大请求处理，并从消息提交成功开始计时；新增长粘贴被转成附件、整份 diff 必须分片、各站生成中标志与回答落点等操作要点；prompt 模板增加中文通道的固定字段模板与分片规则。
- **实测依据**：三站短提示词分别约 1 秒、8 秒、10 秒返回并给出结论；把 58K 字符的整份 diff 交给 Qwen 与 DeepSeek，90 秒内都停留在思考态，DeepSeek 到 98 秒才收尾并给出具体缺陷，大请求上限因此取 120 秒；DeepSeek 与 Kimi 会把较长的粘贴转成 `TXT` 附件块（分别显示 `TXT 69.59KB` 与 `TXT 9.95 KB`），此时 Enter 不发送，需要点各自的发送控件。
- **未改变**：仍然只有挂 GitHub 连接器的账号能读 live 仓库；中文各路仍只能贴自足文本；只读边界、逐条授权发布与本地仲裁规则不变。
- **边界**：实测覆盖的是这三个账号、这一台机器、一次小探针与一次 58K 字符 diff。换账号、换站点、换网络或改用别的额度档后，需要重测入口、提交方式与时间预算，不能直接沿用上面的秒数。

## 结构化 Finding 输出（2026-12-15 增补）

本节是仓库维护改进，不是来源材料的一部分。对照外部 PR-review workflow 后确认：自由文本回答不利于本地按根因去重和逐条仲裁，因此新增统一 JSON 输出契约（`schema_version`、`head`、`findings`、`status`），并把 `partial` / `timeout` 与既有超时口径对应。未引入外部实现或依赖；只读边界、本地仲裁和 `review-prs` 的定级与发布职责不变。

## 分片回读字段（2027-01-01 增补）

按维护者确认的账本完整性缺陷修正：分片规则要求核对返回的内容 SHA，但统一输出契约此前没有承载该值的字段。统一输出契约增加 `chunk_sha256` 字段，分片 prompt 要求原样带回 `run_id`、`chunk_id` 与 `chunk_sha256`，本地三项与账本一致才并入结果。本节是仓库维护改进，不改变只读边界与本地仲裁规则。

## 预算调宽与 Qwen 入口补全（2026-12-20 增补）

维护者要求把网页通道预算统一调宽：小请求 90 秒，大请求 300 秒，判不准仍按大请求处理。计时起点、提交成功判据与收口语义不变。通道矩阵和中文站点入口表把 Qwen 地址补全为 `https://chat.qwen.ai/`。上一节记录的 30 秒 / 120 秒只表示当时的实测依据与旧口径，不表示当前生效值。

## 网页候选池扩容（2026-12-20 增补）

维护者指定把 ChatGLM（`https://chatglm.cn/`）与 MiniMax（`https://agent.minimax.cn/`）加入网页账号候选池。通道矩阵、中文通道标题与提示词通道清单同步；两者与 Qwen / DeepSeek / Kimi 一样只能贴自足文本。提交方式、生成标志、回答落点与长输入行为尚未实测，站点表先记为“待实测”；按次使用前仍需确认登录态、控件与额度。

同日完成统一短探针「请只回答：就绪」：ChatGLM 约 15 秒，Qwen 约 20 秒，ChatGPT 约 21 秒，DeepSeek 约 35 秒，Kimi 约 35 秒，Grok 约 35 秒，Gemini 约 40 秒；MiniMax 提交成功但周额度耗尽。除 Grok 多一句英文外，其余可评路径均精确回答。MiniMax 已由维护者排除，当前候选池默认顺序为 ChatGLM、Qwen、ChatGPT、DeepSeek、Kimi、Grok、Gemini；评分只用于排序，不代替当次登录态与额度检查。ChatGLM 的长输入、生成中标志与回答容器仍需真实评审复测。

同日把选路规则改为 ChatGPT 固定首位，随后按 ChatGLM、Qwen 双入口、DeepSeek、Kimi、Grok 与 Gemini 排列；每次至少选出三个可用账号。不可用站点跳过并记录，可用账号不足三个时必须说明缺口。

同日对 Qwen 的 `chat.qwen.ai` 与 `qianwen.com` 做五轮对照。`qianwen.com` 四轮约 30 秒，首轮违反严格 JSON；`chat.qwen.ai` 四轮正确，首轮畸形 JSON，推理题超过 420 秒。结论是保留双入口：`qianwen.com` 为短任务主入口，`chat.qwen.ai` 为备用。两者可能同属 Qwen 模型家族，同轮不得计为独立模型家族；协议敏感输出仍必须本地仲裁。

## 长输入通道复测（2026-12-25 增补）

本节是在本机 Chrome extension 通道上，用 `octog/octog` PR #69（head `dfec2595b7a0e113d8dccc0d83b5eacafb1a5018`）的 exact-head 分片 diff 复测后补写的。该 diff 为 14,091 字符、3 个文件，按文件与 hunk 切成 4 片；ChatGPT 连接器自检列出的 5 个开放 PR 与 `gh` 的编号、分支和 SHA 逐条一致。

- **ChatGPT**：连接器读取完整 PR，返回契约 JSON，`findings=[]`、`status=complete`。
- **DeepSeek**：约 1.7K 字符的分片仍内联并由 Enter 提交；`TXT 2.56KB` 与 `TXT 6.79KB` 已转附件，Enter 不发送，必须点圆形发送按钮。按此提交后 4 片均返回契约 JSON，`findings=[]`、`status=complete`。
- **Qwen（qianwen.com）**：4 片均返回 JSON；1 片 `partial`，其余 `complete`，合计 4 条 `uncertain` 候选，未给出 `confirmed` 候选。`fill` 后直接点发送按钮未提交，按 Enter 才进入 `/chat/...`。
- **ChatGLM**：分片粘贴均转为 `TXT` 附件（`2.08KB` / `2.55KB` / `6.79KB`）。回复多次把输入当作「文件内容解读」，正常结束的回复出现正文开头无 JSON 或 JSON 只在解释文字末尾的情况，按契约失败处理，不能计为可用评审路；90 秒超时无 JSON 则按超时记为未参与，不归入契约失败。

本地回到 exact head 仲裁后，Qwen 与 ChatGLM 的 `uncertain` 候选均被源码排除：过期查询只选择 `requested` 审批并在同事务更新为 `expired`；事务失败时 `?` 直接返回错误，不会返回已累积的 `expired` 向量；每个测试使用独立临时数据库；`now` 是固定的小常量而非接近 `u64::MAX`。因此本次没有可发布的 confirmed finding，未写入 GitHub 评论。

## Edge 通道粘贴拦截与 Kimi 附件路径（2026-12-31 增补）

本节是在本机 Edge extension 通道上，用 `octog/octog` PR #155（head `884d3d2`）的 exact-head 分片 diff（`worker.rs` 片 13,327 字符）评审时补写的。

- **Edge 通道拦截**：Qwen（qianwen.com）、DeepSeek 与 Kimi 三站对 `fill`、聚焦后 `Control+V` 与 `tab.paste` 都返回输入框读数 0，Qwen 与 DeepSeek 没有任何 `TXT` 附件块出现；短 `type`（4 字符）能写入，长 `type`（13K 字符）36 毫秒即返回且读数为 0。Qwen 与 DeepSeek 两路按 SKILL.md 的规则记为未参与（输入失败）。
- **Kimi 经附件路径参与**：同一轮里 Kimi 新会话的两次 `Control+V` 实际都转成了 `TXT 13.58 KB` 附件块，只是 textbox 读数仍为 0。确认附件块存在后，在 textbox 里 `type` 一句短指令并按 Enter，附件随消息一起发出；约 134 秒返回契约 JSON 并给出 1 条 `confirmed` finding（跨表键短路），本地仲裁成立并修复。注意「转附件后 textbox 读数为 0」只在 Edge 通道观察到，Chrome 通道的 Kimi 未测长输入，不要把它套到 `channels.md` 的 Chrome 表上。Kimi 因此是本轮在 Edge 上唯一产出结论的中文通道；它的参与状态以消息真正发出为准，不以 textbox 读数为准。
- **Chrome 通道上的 Qwen**：同一 Qwen 账号在 Chrome extension 通道的 `chat.qwen.ai` 备用入口上 `fill` 13.9K 字符整段内联成功；该路走站点搜索（158 篇来源），超过 300 秒上限后记为超时，停止生成时已输出完整 JSON，两条候选经本地仲裁均剔除。Edge 上试的是 `qianwen.com`、Chrome 上试的是 `chat.qwen.ai`，浏览器与站点两个变量同时不同，因此这里只记录两个组合各自的结果，不比较“换浏览器”与“换站点”哪个更有效。
- **未改变**：只读边界、提交成功判据、超时口径与本地仲裁规则不变；本次没有修改通道矩阵的能力列（仍只有 ChatGPT 连接器能读 live 仓库）。
- **边界**：实测覆盖的是这一台 Windows 主机、Edge 与 Chrome 各一个 profile、上述三个站点的当日页面结构。Edge 与 Chrome 扩展通道的剪贴板路径为何不同未查证；换机器、换扩展版本或站点改版后需重测，不能据此断言 Edge 通道一律不可用。

## Playwright MCP 持久化 profile 通道（2027-01-01 增补）

本节是在 Orca 拉起的 `codex.exe` 会话里补写的。该宿主不注入 `BROWSER_USE_ACCESS_*` 与浏览器访问管道，`cua.getState()` 固定返回 `browsers: []` 与 `The browser access host is unavailable`；本机 Desktop 的 `codex-computer-use-*` 管道在线、ChatGPT 扩展已装，也接不上——这是宿主进程模型的限制，不是扩展或 skill 的问题。因此新增 Playwright MCP 持久化 profile 作为 extension 通道缺失时的次选，让 Orca 原生可跑网页评审。

**实测环境**：Windows，Playwright MCP `0.0.88`（`@playwright/mcp@latest`），Chrome `159.0.8154.113`，有头模式，宿主配置 `npx @playwright/mcp@latest`（未传 `--user-data-dir`、未传 `--isolated`）。

- **持久化目录按工作区隔离**：未传 `--user-data-dir` 时，MCP README 写明目录为 `%LOCALAPPDATA%\ms-playwright-mcp\mcp-{channel}-{workspace-hash}`，`workspace-hash` 来自客户端 workspace root。本机实测已有 6 个 `mcp-chrome-*` 目录（2026-12-17 至 2027-01-01），本次会话落在 `mcp-chrome-1c7fdd8`；换一个 Orca 工作区就是另一个 profile，登录态不会跟过去。因此 skill 要求显式固定 `--user-data-dir` 为 `%LOCALAPPDATA%\ms-playwright-mcp\web-ai-review`。
- **登录态跨浏览器重启保留**：在 `mcp-chrome-1c7fdd8` 里由用户手动登录后，`browser_close()` 关闭整个浏览器、再次 `browser_navigate` 重开，同一目录复用；DeepSeek `userToken` + `__appKit_userInfo`、ChatGLM `chatglm_token` + `chatglm_refresh_token`、qianwen.com `tongyi_sso_ticket_hash` + 带数字 ID 的侧栏缓存、chat.qwen.ai `token` + `qwen_access_token_state`、Kimi `access_token` + `refresh_token` + `msh_user_id`、ChatGPT `oai-client-auth-info` + `_account` 均仍存在。只核对了令牌**是否存在**，未读取、未记录任何值。
- **本次登录覆盖**：7/8 站已登录（ChatGPT、ChatGLM、qianwen.com、chat.qwen.ai、DeepSeek、Kimi、Grok）；Gemini 未登录，在候选池里按「登录缺失」跳过。Grok 首次打开卡在 Cloudflare 人机验证，用户手动通过并登录后，页面出现带账号标识的「账户菜单」，`x-userid` cookie 与 `grok-bot-ui-state:account` 存在；登录跳转会关掉受控标签页，之后重新 `browser_navigate` 即可读到登录态。这 7 站的登录态在 `mcp-chrome-1c7fdd8`，切到固定的 `web-ai-review` 目录后需要再登录一次。
- **页面文本探针的教训**：登录态不能只靠页面可见文案判断。qianwen.com 的可见文本里没有「登录/用户」字样，但 SSO cookie 与带数字 ID 的会话缓存都在；DeepSeek 首页可见文案含「登录方式询问」，那只是推荐问题文案，不是登录按钮，实际 `userToken` 存在。skill 的核对规则因此写成「用户菜单 / 账号标识**或**令牌是否存在」，不写单一文案匹配。
- **DOM 工具可用性**：`browser_navigate` / `browser_find` / `browser_snapshot` / `browser_run_code_unsafe` 在该通道上可读可操作；`browser_close` 后 `Open tabs` 列表仍显示旧页，是 MCP 响应快照滞后，以 `browser_navigate` 后的实际页面为准。
- **配置生效需要新会话**：写入 `--user-data-dir` 后重启 Orca，但仍在重启前就存在的旧会话里操作时，该会话的 MCP 子进程仍以旧参数运行，Chrome 继续用 `mcp-chrome-1c7fdd8`，固定目录未被创建；同一时刻由新会话拉起的 MCP 进程命令行已带 `--browser chrome --user-data-dir ...\web-ai-review`。结论：MCP 配置改动对已存在的会话不生效，核实方式是看 Chrome 根进程的 `--user-data-dir=`，不是看 Orca 是否重启过。
- **懒启动误判**：配置全局生效后，6 个新会话的 MCP 进程都带了 `--user-data-dir`，但 `web-ai-review` 目录仍不存在、没有任何 Playwright 的 Chrome 在跑——因为 MCP 只在首次调用 `browser_*` 工具时才拉起浏览器。新会话里的助手据此误判「Playwright 通道不可用」，退回去用 `orca computer` 驱动用户日常 Chrome。正确做法是直接调一次 `browser_navigate` 探测；本机实测调用后 Chrome 根进程立即带 `--user-data-dir=...\web-ai-review` 起来，目录同时创建。
- **固定目录登录态实测（2027-01-01）**：在 `web-ai-review` 里由用户手动登录 7 站后核对，再 `browser_close()` 关闭整个浏览器、重新 `browser_navigate` 拉起新的 Chrome 根进程（PID 变化，目录不变），7/7 站的登录载体全部保留：ChatGPT（可见「打开个人资料菜单」+ 项目列表，无登录按钮）、ChatGLM `chatglm_token`、qianwen.com `tongyi_sso_ticket_hash` + 带数字 ID 的侧栏缓存、chat.qwen.ai `token`、DeepSeek `userToken`、Kimi `access_token` + `msh_user_id`、Grok `x-userid` + `grok-bot-ui-state:account`。Gemini 不在本次范围。
- **ChatGPT 的探针教训**：`oai-client-auth-info` 在 localStorage 里**不可靠**——固定目录首次核对时它不存在但页面已登录；会话 cookie `__Secure-next-auth.session-token` 是 HttpOnly，JS 读不到。ChatGPT 的登录态以可见 DOM 为准（「打开个人资料菜单」/ `Open profile menu`、项目列表、composer 存在且无登录按钮），不以 localStorage key 为准。
- **首轮真实评审实测（2027-01-01，#204 head `85f9443`，6,336 字符单文件级 diff）**：5 路经 Playwright 通道分发，结果见 `channels.md` 的实测表。DeepSeek 与 ChatGLM 约 90 秒 / 20 秒内返回契约 JSON；Kimi、qianwen.com、chat.qwen.ai 三路 90 秒内全部进入 Agent 模式（跑终端命令 / 工作区 / 步骤轮换）且无可读输出，按超时记未参与。**6.3K 输入在五站均未转附件**，与 extension 通道「2–2.5KB 即转附件」的实测不同；Playwright 下 Enter 在五站都直接提交成功。本地仲裁：ChatGLM 的 1 条候选成立（Kimi 列把 Edge 实测的「textbox 读数 0」写进标称 Chrome 的表格，已作为 P2 行内评论发布到 #204），DeepSeek / ChatGLM 其余 5 条候选经 exact-head 实跑 `tests.test_changelog`（2/2 通过）与 #204 提交信息排除。链路验证通过：快照 → 分发 → 契约 JSON 解析 → 本地仲裁 → 行内发布 → 回读。
- **「不要调用工具」约束实测（2027-01-01，同 #204 同 diff）**：Kimi 20 秒收尾（上一轮 90 秒超时）、qianwen.com 39 秒收尾（上一轮超时），两者均 `complete` 且契约 JSON 完整、全程无工具调用痕迹；chat.qwen.ai 约束无效，仍进 Agent 模式 90 秒超时。三路共 4 条候选（Kimi 2、qianwen.com 2）全部本地剔除：「`已从 \`main\` 发布为` 含反引号不匹配正则」是把 prompt 里的摘要当成了真实正则，真实正则里反引号是字面量且 exact-head 实跑 2/2 通过；「遗留重复 `## 未发布`」两路都报，但第二个标题位于 v0.14.2 之上、位置合理，#204 提交信息明确只恢复顶部空段，不构成缺陷；「英文版是否有同样问题」已直接核对 `origin/pr/204:CHANGELOG.md` 与中文同构、测试通过。本轮无新 finding，#204 不追加评论。
- **未验证**：大请求 300 秒预算下 chat.qwen.ai 的 Agent 模式能否收尾并产出契约 JSON；ChatGPT / Grok 本轮未跑；`--browser msedge` 未测；Gemini 未登录。
- **ChatGPT 与 Grok 补测（2027-01-01，同 #204 同 diff，带约束 prompt）**：ChatGPT 提交后约 90 秒内出完整契约 JSON，`findings: []`，并明确论证「第二个 `## 未发布` 虽重复但测试不检查多个非版本标题，不能据此认定为功能缺陷」——是本轮 7 路中唯一零假阳性的一路。Grok 约 40 秒收尾，1 条候选「残留重复 `## 未发布`」与 Kimi / qwenwen.com 同根因，已剔除。两站 DOM 变化：ChatGPT 去掉 `#prompt-textarea` 与 `data-message-author-role`，Grok 有 `aria-hidden` 诱饵 `textarea`；均已记入 `channels.md`。候选池 8 站覆盖完毕：6 站可用（含 2 站需约束），chat.qwen.ai 不可用，Gemini 未登录。
- **Chrome 横幅**：Playwright MCP 启动 Chrome 时固定传 `--disable-blink-features=AutomationControlled`（隐藏 `navigator.webdriver`），Chrome 顶部因此显示「不受支持的命令行标记」横幅。这是 MCP 内置参数、无开关、不影响功能，不为此改用 `--extension`；它同时是 stealth 边界——Cloudflare 一类检测仍可能拦截，被拦时记为该路不可用。
- **未验证**：大请求 300 秒预算下 chat.qwen.ai 的 Agent 模式能否收尾；`--browser msedge` 未测；Gemini 未登录。
- **边界**：以上只覆盖这一台 Windows 主机、这一个 MCP 版本与当日的站点结构。登录由用户手动完成，skill 不读取、不填写凭据；持久化 profile 是独立 cookie jar，不共享用户日常 Chrome 的登录。

## 发送前数据边界（2027-01-01 增补）

Issue #158 指出本包把 diff 发给网页账号前没有私有仓库、凭据 / 个人数据与用户同意的检查。`cross-debate` 对同一通道的边界句是方法层借鉴（剥离凭据、令牌、个人数据、私有源码；发送私有材料需显式授权或脱敏）；两包独立安装，本包在自己的 `SKILL.md` 第 2 步与 `scripts/pr_snapshot.py` 里实现同一要求。

脚本新增的可见性检查（`base.repo.private` 与 `head.repo.private` 都查，缺失视为未知）与敏感扫描（私钥块含加密与 PGP、AWS / GitHub / Slack / OpenAI / Google 令牌、JWT、带值赋值、手机号、身份证号、邮箱；只扫新增行；报告位置不报值）是本包实现，不是来源材料。扫描是粗筛：未命中不等于无敏感内容，发送前仍要读一遍 diff。

## 回答有效性、交叉复核围栏与独立性的增补（2027-01-01）

本节是对照四个外部项目后的选择性借鉴，不是对其中任何一个的移植。借鉴的只是判定规则与 prompt 约定，没有引入它们的代码、CLI、浏览器驱动或私有接口实现。

- **回答有效性分类器**（`scripts/validate_answer.py`）：规则形态参考 `multi-ai-chat-skill` 的 `validate.js`（页面级 URL / 标题 / 风控 DOM 拦截；文本级错误文案、与发送前基线的 bigram 相似度、消息数未增、prompt 回声的 bigram 包含度）与 `@steipete/oracle` 的 `uiWarnings.js`（ChatGPT 的限额 / 临时故障 / 登录验证三分类，`[_-]` 归一后再匹配，提示文本先脱敏）。本包用 Python 3.11 标准库重写，并做了多处偏离：错误文案只在文本 ≤ 400 字时拦截，避免一条讨论「登录流程」或「额度耗尽」的评审被当成横幅；没有 prompt 时重叠度记 0 而不是 1，横幅在没有 prompt 的调用下仍被拦截；回声判定改用 bigram **多重集** Jaccard（≥ 0.5）、有序相似度（`difflib.SequenceMatcher` 比值 ≥ 0.75）并加一道相对长度门（回答长度 ≥ prompt 的 0.5 倍），而不是来源的单向包含度：prompt 里带输出契约的 JSON schema 时，合法回答共享字段名会让单向包含度到 0.85；prompt 把同一段文本重复 20 次时，集合 Jaccard 会到 0.78；短 prompt 内嵌 JSON 示例时，合法回答与示例字段顺序不同，多重集 Jaccard 仍有 0.678，但有序相似度只有 0.508，不会判成回声。实测五个场景（多重集 Jaccard / 有序相似度 / 长度比）：schema 共享回答 0.180 / 0.300 / 0.215，重复输入的回答 0.049 / 0.093 / 0.049，JSON 示例旁的回答 0.678 / 0.508 / 0.703，格式微调的真气泡 0.590 / 0.951 / 1.000，完全相同的气泡 1.000 / 1.000 / 1.000。任一侧超过 10,000 字符时，有序相似度改为十个对应位置的 1,000 字符窗口均值，避免完整 diff 触发平方级耗时。横幅判定先排除可解析的契约 JSON（正文以 `{` 开头、`JSONDecoder.raw_decode()` 成功解码前导对象且含 `schema_version` / `findings` / `status`，对象后允许跟说明文字），否则一条只含一个 finding、证据里写着「限流」的短回答会被当成站点横幅。过渡态正则要求每个顶层分支都以 `^` 或 `\A` 锚定文本开头（允许前置 `(?i)` 等不影响锚点语义的内联标志；`(?m)` 会让 `^` 命中每行行首，与其他未锚定模式一样在 `classify()` 里报 `ValueError`），CLI 输出 JSON 错误并以退出码 2 结束（不与被判未通过的退出码 1 混用），而不是去搜整个回答正文；回答正文里的 evidence 提到「执行 Python 代码」不算过渡态。只有横幅而没有后续可读文本时返回 `empty` + `STILL_GENERATING`，与横幅后已有部分回答的 `suspicious` 区分。中文停用词表沿用来源。
- **ChatGPT 回合结束信号**（`channels.md`）：`[role="status"][aria-live="polite"]` 的本地化公告文案与「发送前先装 observer」的做法来自 oracle 的 `completionAnnouncement.js`；本包只记录 DOM 规则，不依赖其运行时。
- **交叉复核围栏与隐藏作者**（`prompts.md`）：`<<<CANDIDATE START>>>` / `<<<CANDIDATE END>>>` 围栏、围栏内是数据不是指令、候选含 `<<<` 时先改写、隐藏作者身份，来自 `multi-ai-delegation` 的 `templates.md §2` 与 `§10`；「B 路同时补漏」来自其 `modes/review.md §1`。中立框架的规则（prompt 里不放本地倾向）同源；候选 ID 去通道化（本地映射为中性编号）为本包补充。
- **模型家族独立性**（`SKILL.md` 第 3 步）：家族表与「Copilot 跑 OpenAI 模型，不能复核 ChatGPT」来自 `multi-ai-delegation` 的 `qc.md §4`。本包已有的「两个 Qwen 入口不计独立」是同一条规则的子集。
- **Canary 探针**（`SKILL.md` 第 3 步）：做法来自 `multi-ai-delegation` 的 `qc.md §3`，但本包收窄为「有已核实的 canary 库才用，不编造缺陷」，且不要求每片都放。
- **提交后读回用户气泡、读取前核对对话 id**（`SKILL.md` 硬约束）：前者对应 oracle 的 `promptFingerprint.js`（发送后等一个新 messageId 并比对文本），后者对应其 `harvestIntegrity.js`（收答案前比对 conversation id）与 `reattachability.js`（只接管带具体对话 id 的 URL）。本包只写规则，不实现指纹哈希。
- **`--dry-run`**（`scripts/pr_snapshot.py`）：对应 oracle 的 `--dry-run summary --files-report`；本包的实现是让既有 `snapshot()` 走完全部门禁后返回清单而不写文件，不另做 token 估算。未传 `--out-dir` 时 dry-run 不创建临时目录；私有或可见性未知仓库仍先停在可见性门禁，取得同意后才以 `--allow-private --dry-run` 取清单与扫描结果。
- **频率上限与冷却**（`SKILL.md` 操作要点、`channels.md` 账号与额度）：每站每日 25 条、间隔 20 秒、Google 系减半、风控后 24 小时冷却，数字直接取自 `multi-ai-delegation` 的 §2.9。这些是来源作者自设的值，不是任何站点公布的安全频率；本包没有独立验证它们能避免封号。

未借鉴：`multi-ai-delegation` 的成本分层、plan gate、profile 设置与 ledger / scorecard 文件格式（面向通用委派，对本包「用户已点名跑评审」的场景是多余审批层）；`multi-ai-chat-skill` 的决策文档模板与 CDP 驱动实现；`openclaw-zero-token` 的 AskOnce、11 站 provider 代码与提示词注入式工具调用（走站点私有接口、让网页模型驱动本地 `exec/read/write`，与本包的只读、只走 DOM、网页账号只报告问题的边界冲突）；oracle 的 API 引擎、文件上传、session 持久化与 MCP server。

验证：`tests/test_web_ai_review_validate_answer.py`（36 例）覆盖页面拦截、错误横幅、长评审不误拦、STALE、ECHO、NO_NEW、过渡态、UI 警告三分类、脱敏与命令行；`tests/test_web_ai_review_snapshot.py` 的 `--dry-run` 三例覆盖走完全部门禁且不落文件、敏感命中仍中止、未传输出目录时不建临时目录。以上均为离线测试，分类器在真实站点上的误报率尚未实测，首次使用时按 `channels.md` 的表逐站记录命中情况。
