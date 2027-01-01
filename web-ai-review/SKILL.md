---
name: web-ai-review
description: Use when the user asks for a pull-request or code review to be run through browser-hosted AI accounts (ChatGPT with a GitHub connector, ChatGLM, Qwen, DeepSeek, Kimi, Grok, Gemini), including multi-account cross-checking and exact-head verification. 适用于「用网页版 AI 账号评审 PR/代码并做交叉复核」；本地代码审查、或本地已有可用真实模型接入时不自动触发。
license: Apache-2.0
---

<!-- SPDX-License-Identifier: Apache-2.0 -->

# 网页 AI 账号评审通道

把「网页版 AI 账号」当作独立评审路径：浏览器通道负责把同一份 live 快照分发给多个账号，再由本地环境做证据仲裁。只有用户要求用网页账号评审、或明确要求多账号交叉复核时才走这条路径；本地已有可用的真实模型接入时优先用本地。

## 先确认通道与能力

网页账号通道有两类，按固定顺序尝试，命中一类即停：

1. **宿主 extension 通道**（Codex Desktop 等注入了浏览器访问宿主的环境）。用宿主提供的浏览器控制能力枚举通道（Codex 上是 computer-use 通道）：`extension` 类型的 Chromium 浏览器才是可驱动的网页账号；每个浏览器实例是独立通道，浏览器 id 与标签页 id 每轮可能变化，必须每次重新枚举。选中 extension 浏览器后，只走它的后台 DOM 接口：新建标签页用 `browser.tabs.new()`，接管已有标签页用 `browser.user.claimTab()`，页面读取与操作统一用 `tab.playwright` 的 DOM snapshot、locator、`fill`、`click`、`press` 等接口。`cua.getState()` 的 `browsers` 为空或报 `browser access host is unavailable` 时，视为该类通道缺失，转入下一类；不要在它上面反复重试。
2. **Playwright MCP 持久化 profile**（Orca 等 未注入浏览器宿主的环境）。宿主配置了 `playwright` MCP 时，用它的 `browser_navigate` / `browser_snapshot` / `browser_find` / `browser_type` / `browser_click` / `browser_press_key` / `browser_run_code_unsafe` 等 DOM 工具驱动一个**有头、持久化**的 Chromium。profile 目录固定为 `%LOCALAPPDATA%\ms-playwright-mcp\web-ai-review`（通过 `--user-data-dir` 传入，见 [references/channels.md](references/channels.md)），与具体工作区无关，登录态跨 Orca / Codex Desktop 会话复用。该通道依赖 Playwright MCP 已在宿主配置且**未**使用 `--isolated`；未配置、用了 `--isolated`、或启动失败时记为该类通道缺失。

**不得占用用户的系统鼠标或键盘焦点。** 禁止用 `cua.getApp()`、`cua.computer`、原生窗口、屏幕坐标、截图点击或 tab 的原生输入包装来操作浏览器；也禁止把 `iab`、`mcpapps` 或浏览器原生窗口当作上述两类通道都缺失时的降级。两类通道都不可用时直接记为该路不可用并说明原因，不以共享鼠标的方式继续。

extension 通道下选择浏览器时按固定降级顺序执行：优先使用 Chrome；Chrome 通道缺失、无法启动、站点访问失败或该路评审失败时，改用 Edge；Edge 也失败时改用 Brave。三台浏览器都不成功才把该账号记为不可用，不要在同级浏览器之间随机挑选。Playwright MCP 持久化 profile 只有一个浏览器实例，没有这一层降级；它的浏览器由 MCP 的 `--browser` 参数决定，评审记录里写明实际值。

| 账号 | 拉 live PR / diff / head SHA | 贴 diff 评审 | 提问 / 追问 | 入口 |
|---|---|---|---|---|
| ChatGPT（挂 GitHub 连接器） | 可以 | 可以 | 可以 | [https://chatgpt.com/](https://chatgpt.com/) |
| Gemini | 不行 | 可以 | 可以 | [https://gemini.google.com/](https://gemini.google.com/) |
| Grok | 不行 | 可以 | 可以 | [https://grok.com/](https://grok.com/) |
| Qwen（qianwen.com 主入口） | 不行 | 可以 | 可以 | [https://www.qianwen.com/](https://www.qianwen.com/) |
| Qwen（chat.qwen.ai 备用入口） | 不行 | 可以 | 可以 | [https://chat.qwen.ai/](https://chat.qwen.ai/) |
| DeepSeek | 不行 | 可以 | 可以 | [https://chat.deepseek.com/](https://chat.deepseek.com/) |
| Kimi | 不行 | 可以 | 可以 | [https://www.kimi.com/](https://www.kimi.com/) |
| ChatGLM | 不行 | 可以 | 可以 | [https://chatglm.cn/](https://chatglm.cn/) |

结论：**只有 ChatGPT 连接器能读到 live 仓库**。其余各路（含 Qwen 两个入口 / DeepSeek / Kimi / ChatGLM）只能拿到粘给它的文本，因此给它们的输入必须自足（diff、相关文件片段、规格条款）。

多账号候选池的默认尝试顺序按维护者指定优先级和统一探针评分综合排列，完整 URL 以上表为准：ChatGPT（[https://chatgpt.com/](https://chatgpt.com/)）、ChatGLM（[https://chatglm.cn/](https://chatglm.cn/)）、Qwen（[https://www.qianwen.com/](https://www.qianwen.com/) 优先，[https://chat.qwen.ai/](https://chat.qwen.ai/) 备用）、DeepSeek（[https://chat.deepseek.com/](https://chat.deepseek.com/)）、Kimi（[https://www.kimi.com/](https://www.kimi.com/)）、Grok（[https://grok.com/](https://grok.com/)）、Gemini（[https://gemini.google.com/](https://gemini.google.com/)）。每次评审至少选出三个可用账号；按顺序尝试到满足数量后停止，登录缺失、额度耗尽、站点错误、提交未确认，或正常返回但未按输出契约给出可解析 JSON（例如把 diff 附件当作文件解读）的站点跳过并记录。可用账号不足三个时如实说明缺口，不得把同一模型家族的不同入口计成多个独立评审者，也不得把未参与路径写成已参与。两个 Qwen 入口可能属于同一模型家族，不得计为独立模型家族。

通道缺失、扩展缺失、宿主侧登记缺失、Playwright MCP 配置与首次登录步骤，以及不可用浏览器的成因与修复见 [references/channels.md](references/channels.md)。

## 流程

1. **取快照**：用 [scripts/pr_snapshot.py](scripts/pr_snapshot.py) 落地精确 head 与 diff 文件；脚本按 head 与 base 的不可变 SHA 取 diff，head 在取快照期间被推走时直接报错退出，不写出文件。同时用 `gh` 记录 head SHA、状态、是否 Draft。两侧公开时，`--dry-run` 是默认的预检与留痕：它走完全部门禁（状态、可见性、敏感扫描、head 稳定性）并输出文件清单、diff 字符数与 `sensitiveFindings`，但不写 diff 文件。仓库为私有或可见性未知时，不把文件清单作为同意前提：脚本在可见性门禁处停止，不取 diff 或文件清单；先向用户说明仓库、PR 与接收服务商并取得第 2 步要求的同意，再以 `--allow-private --dry-run` 取得清单与敏感扫描结果，核对后才发送。两侧公开且用户已点名本技能时，按第 2 步已视为同意，清单只写进评审记录，不为它多停一轮确认。
2. **数据边界**：快照脚本在任何 diff 落地前先做两道检查，命中即退出、不取 diff、不写文件：
   - **仓库可见性**：同时检查 `base.repo` 与 `head.repo`（head 来自私有 fork 时 base 公开也不够；GitHub 对无权限的私有 fork 返回 `head.repo: null`，按未知处理）。任一侧 `private` 为 `true` 或缺失（未知）时停止，只有用户已明确同意「把这个 PR 的 diff 发给这些网页服务商」后才以 `--allow-private` 重跑。私有仓库的同意必须点名接收服务商（如「可以发给 ChatGPT 和 DeepSeek」），未点名即停；同意在当前对话或任务内对该 PR 有效，复审同一 PR 的新 head 不重复询问。两侧都公开（`repositoryPrivate: false`）且用户点名本技能时，视为已同意向本技能候选池中的账号发送该 diff；技能是被自动加载而非点名时，先问一次再发。
   - **敏感内容**：diff 新增行命中凭据或个人数据模式（私钥块、AWS / GitHub / Slack / OpenAI / Google 令牌、JWT、`password=` / `token=` 等带值赋值、手机号、身份证号、邮箱）时停止，并把命中的 `文件:行号: 模式名` 列出来——不含命中的值。让用户选择脱敏后重跑，或明确同意把这些内容发给已点名的服务商；`--allow-private` 不绕过这一道。扫描是粗筛：`sensitiveFindings: []` 只说明没有命中已知模式，发送前仍要读一遍 diff；PR 描述、评论线程和分片上下文同样不得带凭据或个人数据。
   - **记录**：发送前记下 head SHA、接收账号、diff 文件路径与 `sensitiveFindings` 结果；发送后按第 5 步在收尾里逐路说明。ChatGPT 连接器路只收到 PR 链接，但连接器会读取整个 PR 内容，同样受本步约束。
3. **独立评审**：把同一份快照分发给各路账号。**任一路给出结论之前不把其他路的结论传给它**，否则交叉复核退化为互相背书。整份 diff 超出各路的输入容量时，先按文件切成小片分片评审（见 [references/prompts.md](references/prompts.md)），再把各片结论合并。每路先发送一个有代表性的最小 pilot，确认提交、契约 JSON、对话 id 和完成状态可用后才发送该路余片；pilot 失败时停止该路后续发送并记录原因，不把其他路的成功当成这路可用。
   分片运行建立可恢复账本：固定 run id、exact head、完整文件清单和稳定 chunk id，逐片记录内容 SHA-256、状态、尝试次数、对话 id、原始输出位置和本地验证状态；返回 JSON 应原样带回 `run_id`、`chunk_id` 与 `chunk_sha256`，任一与账本不符的片不计入契约与本地核验。恢复时只复用同一 exact head、同一分片清单且已完整通过契约与本地核验的片；`pending / partial / failed / unverified` 不冒充完成，重试保持有界。Head 或分片清单变化时另建新 run，不把旧片混入新结果。
   每路只拿不可变快照和输入契约：输入契约由 [references/prompts.md](references/prompts.md) 的“通用评审要求 + 统一输出契约 + 分片规则”组成，记录 head/base 或文件 SHA，快照生成后不再修改。不给实现者工作树、对话转录或过程上下文；需要上下文时只发输入契约和判断所需的最小事实。修复由本地授权路径在同一分支/会话上下文继续，网页账号只报告问题。
   **独立性按模型家族计，不按入口计**：OpenAI（ChatGPT，以及任何跑 OpenAI 模型的站点如 Copilot）、xAI（Grok）、Google（Gemini / AI Studio）、DeepSeek、Moonshot（Kimi）、Alibaba（Qwen 两个入口）、Zhipu（ChatGLM）。同一家族的多个入口是多视角，不是多模型共识；同一家族不得充当本家族输出的独立复核者。
   **评审能力探针**：对分片评审，本地可在片内混入 1–2 条已知答案的 canary（exact head 上已核实存在的缺陷，或故意植入后已在本地验证的行），不告知模型哪条是 canary、不告知用户之外的任何人。该路漏报或误报 canary 时，该片结论按 `uncertain` 全量复核，不直接并入仲裁。合并前只剔除**故意植入**的 canary 行；用作 canary 的真实缺陷（此前已在 exact head 上核实存在的缺陷）不随探针剔除，继续按正常 finding 走本地验证与报告路径。没有 canary 库时跳过本条，不为凑探针编造缺陷。
4. **本地仲裁**：先把各路输出按 [references/prompts.md](references/prompts.md) 的 JSON 契约解析成候选 finding，合并同根因与同位置的重复项；每条再回到 exact head 的源码上验证位置、触发条件与影响，跑与风险匹配的最小检查。站不住的直接剔除，不因为「别的模型也这么说」而保留。`confirmed` 需本地 exact-head 验证；多路一致仅可将 `uncertain` 候选提升优先级，不可升级 confidence 或 severity；缺失本地证据时记录在 `reason` 字段。分片结果按稳定 chunk id 与源码位置排序合并，所有输入片必须落在已核验结果或有理由的排除清单中；仍有 pending、丢失或未验证片时不得写成完整评审。
5. **只读边界**：连接器只用于读取；评论、Issue、合并一律用本地 `gh` 身份。经本地仲裁成立的 finding 按 `review-prs` 的 `R11` 与 §0.3 发布：用户点名本技能（单独或与 `$review-prs` 一起）时，发布有证据的问题行内评论已在授权之内，不主动逐条再问；用户明确要求先展示、先批准、仅本地报告或不要发评论时，遵守该更窄指令。`review-prs` 协议不可用时，把可发布 finding 留在聊天并标注发布依赖缺失，不换通道发布。只有技能被自动发现加载、用户没有点名时，才在第一次 GitHub 写入前先问一次。Issue 与合并仍需用户对该动作的授权。
6. **收尾**：分别说明每路参与者的账号身份与结果、本地验证证据、数据边界检查结果（可见性、敏感扫描、用户同意依据）、以及未覆盖的缺口。

每路都要设超时（连接器可能长时间停在「获取拉取请求及其变更详情」而不产出任何结论）。超时从消息**提交成功**开始计时：

| 请求规模 | 可判定的判据（满足任一即算大请求） | 超时上限 |
|---|---|---|
| 小请求 | 单条消息输入 ≤ 10,000 字符，且只涉及单个文件 / 单个函数 / 单一事实点 | 90 秒 |
| 大请求 | 输入 > 10,000 字符；或跨文件 / 跨模块 / 整份 diff；或需要对照多份材料 | 300 秒 |

口径是「输入体积 + 涉及范围」，不看问题措辞：判不准时一律按大请求（300 秒）处理，不要靠感觉猜小请求。

到点就收口并继续其余各路，不要无限等待，也不要用其他路的结论代替它。记录分四档：到点仍在生成且没有可读输出，记为**未参与（超时）**；已经产出部分内容但没写完，记为**部分结论（未完成）**，保留原文并标注缺哪一段，不并入完整结论；页面或文本显示限额、登录、验证码、风控或站点故障提示的，记为**未参与（站点拒绝）**并写明提示类型（限额 / 临时不可用 / 登录或验证），该站本轮不再重试；正常结束且按契约给出可解析 JSON 才是正常结论，正常结束但把输入当作文档解读、只给出 prompt 回声或未给出可解析账本的，记为**未参与（契约失败）**。四档的机械判定用 [scripts/validate_answer.py](scripts/validate_answer.py)：发送前 `scan_page` 查 URL / 标题 / 挑战 DOM，读取后 `classify` 查错误文案、与发送前基线的相似度、消息数是否增长、是否是 prompt 回声；它只做粗筛，`ok` 仍要按契约解析 JSON。

实测：把约 58K 字符的整份 diff 交给 Qwen 或 DeepSeek，90 秒内都没有收尾；DeepSeek 在 98 秒给出的那份评审里有 3 条可核验的具体缺陷。当前小请求上限取 90 秒，大请求上限取 300 秒，给慢答留出更多余量。硬切会连这类结论一起丢掉，所以预算只决定「还等不等」，不改变「已有输出要保留」。

## 硬约束

- **Head 会漂移**：评审期间作者可能继续 push。任何一路返回的 SHA 必须与 `gh` 当时的 `headRefOid` 逐条比对；对不上时先判定是 head 已移动还是该路读了陈旧或错误数据，再决定是否作废该路结论。
- **不切用户工作目录**：核对 exact head 用只读 checkout 或 `git fetch origin pull/N/head`，不动用户当前分支与工作区。
- **不把未过门禁的 diff 发出去**：第 2 步的可见性与敏感扫描由快照脚本强制执行；脚本不可用或被绕过时，不发任何 diff，先说明缺口。登录态只说明账号归属，不豁免服务商处理输入的第三方数据边界；ChatGPT 连接器路同样受此约束。
- **不委派发布权**：网页账号即使带 write 或 publish 能力，也只当作读取通道。
- **连接器的措辞不是证据**：它给出的结论、PR 号、SHA、行号都要用 `gh` 与本地源码独立复核。
- **不叠加 skill 层审批**：用户明确要求用本 skill 评审时，skill 不再为已范围内的常规开标签、读页面、填 prompt、发送与读取回答主动增加一轮确认；宿主自身的安全确认策略仍具最高优先级，不能由 skill 绕过或承诺关闭。
- **提交内容要读回**：发送后读回页面上的用户气泡，确认它与刚发的 prompt 一致（去掉空白后做包含度比对）。站点把长输入转成附件时（DeepSeek / Kimi / ChatGLM 的 `TXT` 附件块），气泡里只剩一句短指令，此时气泡文本只用来确认短指令发出，附件才是要核对的主体：站点能读出附件内容或给出指纹时，比对它与 prompt（去空白后做包含度或哈希比对）；站点只给文件名与大小时，记为**提交内容未核验**并写进评审记录，不当作已核验。附件块不存在、或读出的内容与 prompt 明显不符时，记为未参与（输入失败），不要凭「Enter 按过了」或 URL 变了就当作已提交。
- **答案要对对话**：读取回答前核对当前标签页 URL 里的对话 id（如 `/c/<id>`、`/chat/<id>`、`/a/chat/s/<id>`）与提交后记录的一致；不一致说明接管了别的对话，该路作废重跑。只接管 URL 带具体对话 id 的标签页，不接管首页、新建对话页或用户正在编辑的对话。

## 操作要点

- **Playwright MCP 持久化 profile 是独立登录态，不共享用户日常 Chrome 的 cookie**。首次启用时由用户在受控的有头窗口里逐站手动登录一次，skill 不读取、不填写任何密码、验证码或 Cookie，也不把登录动作自动化；之后同一 profile 目录下的登录态跨会话复用。登录态以各站的用户菜单 / 账号标识或令牌存在为准，不以页面标题为准。受控窗口可见但不抢系统焦点：评审期间不要最小化或手动操作它。
- **Playwright MCP 下默认目录按工作区隔离，不是跨工作区的同一份登录态**。未传 `--user-data-dir` 时，MCP 用 `%LOCALAPPDATA%\ms-playwright-mcp\mcp-{channel}-{workspace-hash}`，`workspace-hash` 来自客户端 workspace root，换一个 Orca 工作区就是另一个 profile。因此必须显式固定目录；只用默认目录会让“已经登录过”在下一个工作区失效。
- 通道控制内核长时间空闲后会重置（报 `Kernel state was reset` 时重新初始化，先做一次只读调用建立上下文再继续）。
- 标签页 id 不可跨轮复用：每轮重新枚举用户标签页，需要接管时用 `claimTab`；只列出本会话自己创建或已接管的标签，避免误用。
- 用户正在使用的标签页不要当临时标签清理；自己开的临时标签用完即关。
- 免费账号有频率与深度研究额度上限，触发限额提示时不要硬重试，改走贴 diff 的路径或换账号。自设上限：每站每天不超过 25 条评审 prompt（含重试），同站两条之间至少间隔 20 秒，同站同时只开一个评审对话，Google 系（Gemini / AI Studio）减半；触发验证码、「异常活动」或风控挑战后，该站 24 小时内不再使用，不尝试自动通过。
- 站点显示的提示文字在写入评审记录前先脱敏（邮箱、`token=` 赋值、`sk-` / `xai-` 前缀密钥），再记录；记录只保留提示类型与脱敏后的文本。
- 判断是否答完以「生成中标志消失 + 回答容器内容停止增长」为准，不要只认某句文案；各站的具体文案与回答落点见 [references/channels.md](references/channels.md)。到达时间上限仍在生成时，直接读取已有内容并标记为「部分结论（未完成）」。
- 同一浏览器里不要劫持用户正在用的对话去跑评审，另开标签页或另起对话。
- 站点的入口、输入框、发送控件与生成标志会随改版变化。遇到与文档不一致时先读一次页面结构确认实际控件，不要反复重试同一个定位器；站点级的已知差异统一记在 [references/channels.md](references/channels.md)，不在本文件逐站罗列。

## 参考

- [references/channels.md](references/channels.md)：通道就绪检查、扩展与宿主登记修复、各账号能力边界、中文站点的操作细节。
- [references/prompts.md](references/prompts.md)：各路 prompt 模板与评审要求（证据、位置、影响、修正方向）。
- [references/provenance.md](references/provenance.md)：来源与改编边界。
- [scripts/pr_snapshot.py](scripts/pr_snapshot.py)：取 exact-head 快照；`--dry-run` 只过门禁与出清单，不落 diff。
- [scripts/validate_answer.py](scripts/validate_answer.py)：发送前页面风控检查与读取后回答有效性分类（`ok` / `blocked` / `suspicious` / `empty`）。
