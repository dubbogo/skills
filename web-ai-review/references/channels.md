<!-- SPDX-License-Identifier: Apache-2.0 -->

# 通道就绪与修复

## 枚举与选择

宿主需要暴露浏览器控制能力。有两类通道，按固定顺序尝试：宿主 extension 通道（Codex Desktop 等注入了浏览器访问宿主的环境）优先；缺失时用 Playwright MCP 持久化 profile（Orca 等 未注入浏览器宿主的环境）。两类都不可用才把账号记为不可用。

### 判定哪类通道可用

1. 先调 `cua.getState()`（或宿主等价的枚举接口）。`browsers` 非空且含 `type: "extension"` 的条目时走 extension 通道；`browsers` 为空、或报 `The browser access host is unavailable` 一类错误时，视为 extension 通道缺失，不要重试。
2. 再看宿主是否配置了 `playwright` MCP（工具名形如 `browser_navigate` / `browser_snapshot` / `browser_run_code_unsafe`）。配置了就按下面的「Playwright MCP 持久化 profile」走；没配置、或启动后浏览器窗口起不来，记为该类通道缺失。**Playwright MCP 是懒启动的**：没有进程、没有 Chrome、固定目录还不存在，都不等于通道缺失——它只在第一次调用 `browser_*` 工具时才拉起 Chrome 并创建目录。判定方法是直接调一次 `browser_navigate` 打开目标站，成功即通道可用；不要因为「没看到 Playwright 的 Chrome 进程」就跳过它。
3. 两类都缺失：账号记为不可用，评审记录写明两类通道各自的缺失原因。禁止退回原生窗口、IAB、MCP Apps 或共享鼠标操作。

「原生窗口操作」包括 `cua.getApp()` / `cua.computer`、`orca computer`、操作系统级无障碍 `set-value` / `press-key`，以及任何直接驱动用户日常 Chrome 的手段，即使它声称「没有拉到前台」：新标签页 → 地址栏 → Enter 这类序列会短暂抢焦点，且登录态落在用户日常 profile 而不是受控 profile，评审记录无法归属账号。extension 缺失时唯一允许的降级是第 2 步的 Playwright MCP；没有配置它就记不可用，不要换别的通道凑。

### 后台 DOM 操作

extension 通道必须以浏览器后台 DOM 自动化方式使用，不占用用户的系统鼠标、键盘焦点或前台窗口。以下是 Codex 上的形态；其他宿主保持同样的行为边界：

1. 枚举并选中 `type: "extension"` 的浏览器；不要选择 `iab`、`mcpapps`，也不要从 `cua.getState().apps` 选择浏览器原生窗口。
2. 评审优先用 `browser.tabs.new()` 新建临时标签页；只有确实需要延续已有会话时才用 `browser.user.claimTab()`，并先确认它不是用户正在编辑的对话。
3. 导航、读取与交互只用 `tab.goto()`、`tab.playwright.domSnapshot()`、`tab.playwright.evaluate()` 和 `tab.playwright` locator 的 `fill` / `click` / `press` / `waitFor` 等 DOM 接口。
4. 不调用 `cua.getApp()`、`cua.computer`、原生 app 的 click / typeText / pressKey，不使用屏幕坐标、截图坐标或 tab 的原生输入包装。
5. extension 通道缺失或后台 DOM 接口不可用时，把该路记为不可用并停止；不要回退到浏览器原生窗口、IAB、MCP Apps 或共享鼠标操作。

Codex 当前绑定对象的典型形态是：先用 `cua.getBrowser({ id })` 取得 extension 浏览器，再使用返回对象的 `tabs`、`user` 与 tab 的 `playwright` 接口。宿主 API 改名或改形态时保持上述行为边界不变，不要为了兼容而退回原生 UI 自动化。

同一账号需要浏览器降级时按固定顺序选择：Chrome 优先，Edge 次之，Brave 最后。前一台浏览器缺失、无法驱动、站点访问失败或评审该路失败时才进入下一台；三台都失败才记为账号不可用。降级前重新枚举通道，并把失败原因和实际使用的浏览器写入评审记录。

用户已有标签页需要接管后再操作，只列出本会话自己创建或已接管的标签页，避免动到用户正在用的对话。

### Playwright MCP 持久化 profile

extension 通道缺失时的次选。它由宿主配置的 `playwright` MCP 提供一个**有头、持久化**的 Chromium，登录态存在固定 profile 目录里，跨会话复用；与用户日常 Chrome 不共享 cookie。

**宿主配置**（Codex `~/.codex/config.toml`，其他宿主按各自的 MCP 配置格式等价配置）：

```toml
[mcp_servers.playwright]
command = "npx"
args = [
  "@playwright/mcp@latest",
  "--browser", "chrome",
  "--user-data-dir", "C:\\Users\\<user>\\AppData\\Local\\ms-playwright-mcp\\web-ai-review",
]
```

- `--user-data-dir` **必须显式传**，且指向一个与工作区无关的固定目录（推荐 `%LOCALAPPDATA%\ms-playwright-mcp\web-ai-review`）。不传时 MCP 用 `mcp-{channel}-{workspace-hash}`，hash 来自客户端 workspace root，换一个 Orca 工作区或 Codex Desktop 项目就是另一个 profile，登录态不会跟过去。
- 不要加 `--isolated`：它让 profile 只存在于内存，关闭即丢失登录态。已经加了 `--isolated` 的配置视为该通道不可用。
- `--browser` 按宿主已装的 Chromium 选 `chrome` / `msedge`；记录里写明实际值。该通道只有一个浏览器实例，没有 extension 通道的 Chrome → Edge → Brave 降级层。
- 受控 Chrome 顶部会显示「您使用的是不受支持的命令行标记：`--disable-blink-features=AutomationControlled`」横幅。这是 Playwright MCP 内置的启动参数（用于隐藏 `navigator.webdriver`），**不是配置错误**，不影响功能，MCP 也没有开关去掉它；不要为了消横幅改用 `--extension` 或改启动参数。它同时意味着这是 stealth 的边界：站点仍可能通过其他指纹识别自动化（Cloudflare 人机验证就是一例），被拦时记为该路不可用。
- 该配置是对宿主 MCP 配置的修改，属于 `docs/authorization.md` A5 的「修改本机配置」：由用户本人写入或明确授权后写入；skill 文档只给出内容，不替用户改配置文件。
- **改完配置必须新开会话**：MCP 子进程随会话启动并缓存启动参数，修改 `config.toml` 后，已存在的会话（包括 Orca 里仍开着的旧对话）继续用旧参数拉起 MCP，`--user-data-dir` 不会生效；用 `chrome.exe` 的 `--user-data-dir=` 命令行或 profile 目录是否存在来核实，不信任「已经重启过 Orca」。本机实测：重启 Orca 后旧会话的 MCP 仍落在 `mcp-chrome-<hash>`，新会话的 MCP 才带固定目录。

**首次启用：登录**。新 profile 没有任何登录态。首次使用时把候选池各站入口逐个 `browser_navigate` 打开，停在登录页，由用户在受控窗口里逐站手动登录；skill 不读取、不填写任何密码、验证码或 Cookie，也不把登录动作自动化，登录期间不切换、刷新或关闭这些标签页。用户确认登录完成后，逐站核对登录态：看用户菜单 / 头像 / 账号标识，或站点写到 `localStorage` / cookie 的令牌**是否存在**（只判断存在，不读取、不记录值）。两个已知例外：ChatGPT 的会话 cookie 是 HttpOnly、`oai-client-auth-info` 在 localStorage 里不可靠，必须以可见 DOM 为准（「打开个人资料菜单」/ `Open profile menu`、项目列表、composer 存在且无登录按钮）；qianwen.com 的可见文案里没有「登录/用户」字样，要以 `tongyi_sso_ticket_hash` cookie 或带数字 ID 的 `qw_cache_sidebar:*` 缓存为准。核对后关闭全部标签页，再重新打开核对一次，确认登录态在浏览器重启后仍保留。把核对结果（站点、登录态判定依据、日期）写进评审记录或 `provenance.md`。

**操作方式**：只用 MCP 的 DOM 工具——`browser_navigate`、`browser_snapshot` / `browser_find`、`browser_type` / `browser_fill_form`、`browser_click`、`browser_press_key`、`browser_wait_for`、`browser_run_code_unsafe`（多标签页编排与只读 `evaluate`）。与 extension 通道一样不占系统鼠标键盘；受控窗口可见但 Playwright 默认不抢焦点，评审期间不要最小化或手动操作它。同一站点只开一个标签页，评审完关闭自己开的标签页。

**与 extension 通道的已知差异**（站点级行为以下表为准，与 extension 实测不一致时以当次页面为准）：

- 文本输入走 `browser_type` / `browser_fill_form`（底层 `fill` / `type`），不是 `tab.paste`。长于站点内联阈值的输入是否转附件，按填充后的页面状态判断，不按字符数猜。
- 该通道没有 ChatGPT 的 GitHub 连接器自检能力差异：连接器是否挂上仍看 composer 标签，与本节无关；但 Playwright 下 composer 的菜单文案和 DOM 结构需在首次使用时读一次确认。
- 它复用的是**本 profile 的**登录态，不是用户正在用的浏览器会话；账号归属以用户在该 profile 里登录的账号为准，评审记录写「Playwright MCP 持久化 profile + 哪个账号」。

**2027-01-01 实测（#204，6,336 字符单文件级 diff，Playwright MCP 0.0.88 / Chrome 159）**——与 extension 通道的行为差异比预期大，逐站记录：

| 站点 | 6.3K 输入是否转附件 | 提交方式 | 结果 | 与 extension 实测的差异 |
|---|---|---|---|---|
| DeepSeek | **否**，整段内联 textarea | Enter 直接提交，URL 变 `/a/chat/s/...` | 约 90 秒内 `complete`，契约 JSON | extension 下 `2.56KB` 即转附件、附件模式 Enter 空操作；Playwright 下 6.3K 仍内联，Enter 有效 |
| ChatGLM | **否**，整段内联 textarea | Enter 直接提交，URL 变 `/chat/general/...` | 约 20 秒稳定，`complete`，契约 JSON | extension 下 `2.08KB` 即转附件；Playwright 下 6.3K 仍内联。页面常驻「停止生成」按钮，**不是**生成态标志；生成态看「正在思考」 |
| Kimi | **否**，`fill` 写入 Lexical 成功 | Enter 提交，URL 变 `/chat/...` | **未参与（超时）**：90 秒内进 Agent 模式「正在运行终端命令…」，无可读评审输出 | Edge 下 textbox 读 0 / 转附件的现象**未复现**；但 Agent 模式会尝试跑终端命令，网页沙箱里拿不到仓库 |
| qianwen.com | **否**，整段内联 Slate | Enter 提交，URL 变 `/chat/...` | **未参与（超时）**：90 秒内进 Agent 工作区模式（「已加载技能」「正在思考中」），无可读输出 | 同上 |
| chat.qwen.ai | **否**，整段内联 textarea | Enter 提交，URL 变 `/c/...` | **未参与（超时）**：90 秒内进 Agent 模式（「跳过」按钮 + 步骤标题轮换），无可读输出 | 同上 |

规律：Playwright 通道下，**三个 Agent 化站点（Kimi / qianwen.com / chat.qwen.ai）对 6.3K 的 diff 全部进入 Agent 模式并在 90 秒内超时**；两个直接回答站点（DeepSeek / ChatGLM）正常给出契约 JSON。这不是随机失败，是站点产品形态差异。解法是给 Agent 化站点的 prompt 加「不要调用工具」约束，实测见下。

**「不要调用工具」约束实测（2027-01-01，同 PR 同 diff，prompt 6,618 字符）**——约束放在评审要求最前面、用肯定句，并附上测试断言摘要切断「去找测试文件」的动机：

| 站点 | 约束是否生效 | 结果 |
|---|---|---|
| Kimi | **是**：全程无「运行终端命令」 | **20 秒收尾**，`complete`，契约 JSON——从上一轮 90 秒超时变成最快的一路 |
| qianwen.com | **是**：页面显示「已完成 · 用时39秒」，无「已加载技能 / 工作区」 | **39 秒收尾**，`complete`，契约 JSON |
| chat.qwen.ai | **否**：「跳过」按钮与步骤标题持续存在 | **未参与（超时）**：90 秒内无任何回答输出，`"schema_version"` 只在用户消息里出现一次 |
| ChatGPT | **是**（无思考步骤展示） | **提交后约 90 秒内已出完整回答**，`complete`，`findings: []`。新版 ChatGPT 去掉了 `#prompt-textarea` id 与 `[data-message-author-role]` 属性：composer 用 `div.ProseMirror[contenteditable="true"]`，回答落在「ChatGPT 说：」之后，用 `lastIndexOf('=== unified diff 结束 ===')` 切分 |
| Grok | **是**：先展示「规划下一步行动 → Evaluating… → Confirming…」内置思考步骤，无工具调用 | **约 40 秒收尾**，`complete`，契约 JSON。composer 是 `div.tiptap.ProseMirror[role="textbox"]`；页面上有一个 `aria-hidden="true"` 的诱饵 `textarea`，用 `textarea` 选择器会超时。Cookie 横幅先点「Dismiss cookie notice」 |

结论：约束对 Kimi 和 qianwen.com **有效且快**；对 chat.qwen.ai **无效**——它无视 prompt 级约束强制进 Agent 模式，Playwright 下按不可用处理（或等它的产品侧提供关闭 Agent 的开关，本包不替用户点）。候选池里 chat.qwen.ai 仍作 Qwen 备用入口保留，但 Playwright 通道下优先跳过。

站点级事实：**qianwen.com 的回答区会重复渲染用户消息的尾部文本**（diff 内容被折叠展示时 `=== unified diff 结束 ===` 这个 marker 在回答里再出现一次），不能用 `lastIndexOf(marker)` 切分回答；改用「回答容器选择器」或数 `"schema_version"` 出现次数（用户消息 1 次 + 回答 1 次 = 2）判定。

**Playwright 通道候选池覆盖（2027-01-01 实测完毕）**：8 站中 **6 站可用**——DeepSeek、ChatGLM、ChatGPT、Grok 直接回答；Kimi、qianwen.com 需「不要调用工具」约束（见 `prompts.md`）。**chat.qwen.ai 无视约束强制进 Agent 模式**，按不可用处理；Gemini 未登录。默认顺序据此调整：ChatGPT → ChatGLM → Grok → DeepSeek → Kimi（带约束）→ qianwen.com（带约束）→ Gemini（登录后）→ chat.qwen.ai（跳过）。

## ChatGPT 的 GitHub 连接器

composer 的「添加文件等内容」菜单里列有 GitHub（英文描述形如 `GitHub — Triage PRs, issues, CI, and publish flows`）。**带「连接」标记表示未授权，不带表示已授权**。授权后挂上即可读到 live PR、diff 与 head SHA。

实际操作顺序必须固定为：先用 `locator.fill()` 填好完整提示词，再打开「添加文件等内容」并选择 GitHub，最后读取 composer，确认完整提示词与 GitHub 图标 / 标签同时存在后再发送。当前 ChatGPT composer 中，先选择 GitHub 再调用 `fill()` 会把连接器标签一起替换掉；此时直接发送不会走 GitHub 连接器。若标签已消失，重新选择 GitHub，不要把「之前选择过」当作发送时仍已附加的证据。

回答里的链接带 `utm_source=chatgpt.com` 只能当作**提示**，不能单独作为连接器取数的证据：模型也可能写出这种链接。判定通道是否真的取回了 live 数据，看它能否按自检要求列出仓库当前开放 PR 的编号与 head SHA，再与 `gh` 的结果逐条比对。

**ChatGPT 的回合结束信号**：ChatGPT 在每个回合结束时往 `[role="status"][aria-live="polite"]` 写一条按界面语言本地化的公告，已知文案为 `Response complete`（英文）、`回答已完成`（中文）、`回答が完了しました`（日文）。它比「内容停止增长」可靠，因为后者在没有思考步骤展示的新版界面上没有其他标志可看。extension 通道下应在**发送前**先记下当前回合数（turn 基线）并挂 `MutationObserver` 监听该 `aria-live` 节点，这样秒回的回答也不会漏掉公告；公告出现且其后的助手回合序号 ≥ 基线，才算答完。Playwright MCP 通道下没有持久 observer，就在发送后轮询该节点的 `textContent`，并与基线比较。公告文案随界面语言变化，以当次页面为准。

**ChatGPT 的 UI 警告**：限额、临时故障与登录 / 验证提示会出现在 `[role="alert"]`、`[role="status"]`、`[role="dialog"]`、`[aria-live]`、`[data-testid*="toast"]`、`[data-testid*="banner"]`、`[data-testid*="error"]`、`[class*="toast"]`、`[class*="banner"]` 里，且必须可见（`display` 非 `none`、`visibility` 非 `hidden`、`opacity` 非 0、`rect` 宽高 > 0）。超时时先查这些容器再判超时：命中「too many requests / rate limit / slow down」是限额，「temporarily unavailable / something went wrong / try again later」是临时故障，「verify you are human / unusual activity / challenge / sign in」是登录或验证。错误码形如 `cloudflare_challenge`，匹配前把 `[_-]` 归一为空格，否则 `\b` 会把 `_` 当单词字符而漏掉。

## 通道缺失时（extension 通道）

本节只针对 extension 通道。Playwright MCP 持久化 profile 不依赖浏览器扩展与 native messaging 登记，其缺失原因与修复见上一节。

每个 Chromium 浏览器要成为 extension 通道，缺一不可：**装了 OpenAI 的 ChatGPT 扩展** + **自己的 native messaging 宿主登记** + **当前会话由 Codex Desktop 一类宿主拉起并注入了浏览器访问管道**。扩展默认带 `nativeMessaging` 权限；Codex 侧宿主配置 `com.openai.codexextension.json` 的 `allowed_origins` 已包含该扩展 id，所以装好扩展并重启浏览器后通常无需再改宿主文件。

Orca 等非 Desktop 宿主拉起的 `codex.exe` 不继承 `BROWSER_USE_ACCESS_*` 与管道身份，即使本机装了扩展、Desktop 的管道也在线，`cua.getState()` 仍只返回 `browsers: []` 与 `The browser access host is unavailable`。这不是扩展或 skill 的问题，装扩展解决不了；这类环境直接走 Playwright MCP 持久化 profile。

| 浏览器 | 扩展 | 宿主登记键 |
|---|---|---|
| Chrome | 需装 | 已默认登记 |
| Edge | 需装 | `HKCU\Software\Microsoft\Edge\NativeMessagingHosts\com.openai.codexextension` |
| Brave | 需装 | `HKCU\Software\BraveSoftware\Brave-Browser\NativeMessagingHosts\com.openai.codexextension` |

登记键的 `(Default)` 值统一指向宿主扩展目录下的 `com.openai.codexextension.json`（Windows 上通常是 `%LOCALAPPDATA%\OpenAI\extension\com.openai.codexextension.json`）。

每个浏览器各持有一个独立的 ChatGPT 账号时，额度池互不干扰；评审记录里要写明每路参与者是哪个浏览器加哪个账号。装好扩展并重启后，通道通常在数十秒内出现在枚举结果里（`family` 分别为 `chrome`、`edge`、`brave`）。

Chrome 缺通道：确认 OpenAI 的 ChatGPT 扩展已安装且启用。

Edge 或 Brave 缺通道：缺的是该浏览器自己的 native messaging 宿主登记：

```
HKCU\Software\Microsoft\Edge\NativeMessagingHosts\com.openai.codexextension
  (Default) = %LOCALAPPDATA%\OpenAI\extension\com.openai.codexextension.json
```

写入后必须让扩展重新握手（重启浏览器，或点一下扩展图标唤醒 service worker），否则运行中的 service worker 不会重读注册表。回滚（Edge 为例，Brave 同理替换路径）：

```
reg delete "HKCU\Software\Microsoft\Edge\NativeMessagingHosts\com.openai.codexextension" /f
```

## 不可用的浏览器

Firefox 既没有该扩展通道，也没有可用的原生窗口通道（Windows 下对该浏览器的 URL 策略校验未实现）。OpenAI 那个扩展是 Chromium 专包（缺 `browser_specific_settings`、`minimum_chrome_version: 116`），桥接代码依赖 `chrome.debugger`、`chrome.sidePanel`、`chrome.declarativeNetRequest`、`chrome.offscreen` 等 Firefox 未实现的 API。Firefox 里的登录态只能由用户自己使用，不能作为评审通道。

## 账号与额度

多个 ChatGPT 账号等于各自独立的额度池，可用于绕开单一账号的频率限制；评审记录里要写清每个参与者是哪个账号。深度研究类能力常只在付费档开放，触发限额提示时改走贴 diff 路径或换账号，不要硬重试。

自设的谨慎上限（站点不公布安全频率，这些是为了让用量接近一个人手动操作）：每站每天 ≤ 25 条评审 prompt（含重试与分片），同站两条之间 ≥ 20 秒，同站同时只开一个评审对话；Google 系（Gemini / AI Studio）挂在用户主账号上，减半为 12 条。触发验证码、「异常活动」或风控挑战后，该站 24 小时内不再使用；不尝试自动通过验证。超限时把多余的分片挪到其他站点、其他模型家族，或挪到次日，并在评审记录里写明。

## 回答有效性判定（发送前与读取后）

「页面里有文字」不等于「账号回答了」。读取回答后先用 [scripts/validate_answer.py](../scripts/validate_answer.py) 做机械粗筛，再按契约解析 JSON：

| 时机 | 检查 | 命中后的记录 |
|---|---|---|
| 发送前 | `scan_page(url, title, dom_hits)`：URL 含 `login / auth / captcha / verify / challenge / rate-limit`，标题是 `Just a moment` / `Attention required` / `验证` 等，或 DOM 命中 `#cf-challenge-form`、`[class*="captcha"]`、`[id*="challenge"]` | 未参与（站点拒绝）；该站本轮不再重试 |
| 发送后 | 读回用户气泡，与 prompt 去空白后做包含度比对；站点把长输入转成 `TXT` 附件块时（DeepSeek / Kimi / ChatGLM），气泡只确认短指令发出，核对主体是附件：能读出附件内容或指纹时与 prompt 比对，只给文件名与大小时记**提交内容未核验** | 无附件块时，气泡为空或与 prompt 不一致（包括只含 prompt 的一部分）：未参与（输入失败），重发一次；有附件块时不因气泡短于 prompt 判失败、不重发，读出的附件内容与 prompt 明显不符时仍记未参与（输入失败） |
| 读取后 | `classify(text, baseline=baseline, prompt=prompt, no_new_message=..., still_generating=...)`（按关键字传参，避免跳过 `min_length` 参数）：`ERROR_TEXT`（短文本且命中额度 / 登录 / 故障文案） | 未参与（站点拒绝） |
| 读取后 | `STALE`（与发送前最后一条助手文本 bigram 相似度 > 0.9）或 `NO_NEW`（消息数未增） | 未参与（未产出新回答） |
| 读取后 | `ECHO`（文本与 prompt 去空白后的 bigram 多重集 Jaccard ≥ 0.5、有序相似度 ≥ 0.75，且回答长度 ≥ prompt 长度的 0.5 倍；读到了用户气泡。prompt 带 JSON 契约或示例时，合法回答与整段 prompt 的字段顺序不同，有序相似度约 0.5，不会误判。任一侧超过 10,000 字符时，有序相似度改为十个对应位置的 1,000 字符窗口均值，避免 `SequenceMatcher` 的平方级耗时） | 未参与（输入失败） |
| 读取后 | `STILL_GENERATING`（文本**开头**命中站点级的稳定过渡态正则，如 Kimi 的搜索头） | 去掉命中的横幅后仍有可读文本，记**部分结论（未完成）**：保留原文并标注缺失部分，能解析出的条目同时保留；只有横幅、没有任何可读输出时记未参与（超时）。部分结论不并入完整结论 |
| 读取后 | `TOO_SHORT` | 可疑；按契约解析失败则记契约失败 |

`baseline` 是发送前页面上最后一条助手文本；没有基线（新对话）时跳过 `STALE` 判定，`STALE` 用 bigram 多重集 Jaccard > 0.9 判定。`still_generating` 按站点填，且**必须用 `^` 或 `\A` 锚定文本开头**（锚点前允许 `(?i)` 等不影响锚点语义的内联标志；`(?m)` 会把 `^` 变成每行行首匹配、命中回答正文，按未锚定报错）：过渡态是页面在回答之前渲染的头部，回答正文里出现同样的词（例如 finding 的 evidence 写着「执行 Python 代码时参数为空」）不是过渡态；未锚定的模式直接报错，CLI 输出 JSON 错误并以退出码 2 结束，不与「回答未通过判定」（退出码 1）混用。Kimi 填 `^(正在搜索|运行 Python 代码|执行 Python)`（英文界面可写 `(?i)^(searching|...)`，不要加 `m` 标志），其余站点没有已知稳定过渡态时留空。脚本只做粗筛：`ok` 不等于契约成功，`suspicious` 的文本保留在记录里但不并入完整结论。记录到评审日志的站点提示文本先过脚本的 `redact`（邮箱、`token=`、`sk-` / `xai-` 密钥）。

## 中文网页账号通道（Qwen 两个入口 / DeepSeek / Kimi / ChatGLM）

这几路与 ChatGPT / Gemini / Grok 一样走同一套网页账号通道（extension 通道或 Playwright MCP 持久化 profile，按上面的顺序选），登录态由对应浏览器 profile 提供。区别在于它们**都没有 GitHub 连接器**，只能贴文本，因此输入必须自足。

下表是 2026-12-14 在本机 Chrome（同一 profile，三个账号均已登录）实测到的操作细节，先按它确认入口，再谈评审；2026-12-25 用 PR #69 的分片 diff 复核了 Qwen / DeepSeek / ChatGLM 的长输入路径，并以当次页面结构为准：

| 项 | Qwen（qianwen.com） | Qwen（chat.qwen.ai） | DeepSeek | Kimi |
|---|---|---|---|
| 入口 | [https://www.qianwen.com/](https://www.qianwen.com/) | [https://chat.qwen.ai/](https://chat.qwen.ai/) | [https://chat.deepseek.com/](https://chat.deepseek.com/) | [https://www.kimi.com/](https://www.kimi.com/) |
| 登录态标志 | 左侧用户菜单 | 侧栏底部账号名 + `Free` 档位 | 侧栏底部脱敏手机号 | 右上角头像昵称 + `升级` 入口 |
| 输入框 | `textbox`，可选「思考研究」开关 | AX 角色 `text entry area` | AX 角色 `text entry area` | AX 角色 `text field` |
| 短文本提交 | Enter；`fill` 后直接点发送按钮可能不提交 | Enter | Enter | Enter |
| 长文本行为 | 实测分片 diff 直接留在输入区，按 Enter 提交 | 整段留在输入区，按发送即走；2026-12-31 在 Chrome 通道 `fill` 13.9K 字符成功 | 转成 `TXT` 附件块（实测 `1.7K` 字符仍内联，`2.56KB` 已转附件；不作固定阈值），**Enter 不发送**，要点圆形发送按钮 | 同样转成 `TXT` 附件块（`TXT 9.95 KB`），**Enter 不发送**，要点发送控件（`.send-icon`） |
| 生成中标志 | 页面生成态；「思考研究」会显著拉长 | `正在思考...` | `正在思考` | `思考中`（完成后变 `思考已完成`） |
| 回答落点 | 页面回答块 | `chat-response-message` 容器，带复制/分享 | 思考块之后，带「本轮消耗额度」按钮 | 「思考中 / 思考已完成」折叠块之后 |
| 附加能力 | 「思考研究」、千问Go!、文档助手 | `Coder` 模式、`选择模式`（深度思考）、`临时聊天` | `深度思考`、`智能搜索` | `快速 / 进阶` 模式、`/` 唤起插件与技能、附件对话 |

| 项 | ChatGLM |
|---|---|
| 入口 | [https://chatglm.cn/](https://chatglm.cn/) |
| 登录态标志 | 右上角 `用户_tQke3j` 菜单；模型 `GLM-5.3-Flash 快速` |
| 输入框 | `textbox`（首页有新手提示，可跳过） |
| 短文本提交 | 发送按钮 |
| 长文本行为 | 文本较长或含多行 diff 的粘贴会转成 `TXT` 附件（实测 `2.08KB` / `2.55KB` / `6.79KB`）；附件模式下模型可能把输入当作「文件内容解读」而不是执行评审指令，需按输出契约验收 |
| 生成中标志 | `停止生成` |
| 回答落点 | 页面回答块 + 模型名 |
| 附加能力 | 「对话 / 任务」模式、模型选择 |

操作要点：

- **提交成功才计时**。长粘贴被转成附件块时，Enter 是空操作；必须点发送控件，看到会话标题变化或出现生成中标志，才算消息已发出、开始计入超时。
- **长输入分片**。整份 diff（实测 58K 字符）在 Qwen 与 DeepSeek 上 90 秒内都没有结论，DeepSeek 到 98 秒才收尾；先按文件切片再发，切片大小以「≤ 10,000 字符」为预算上限，但这个数字不是站点是否转附件的阈值。填充后先检查页面是否出现 `TXT` 附件块，再决定按 Enter 还是点发送控件。切片预算按该片的体积与范围共同判定：只有同时满足小请求判据才用 90 秒，否则按大请求 300 秒，判不准仍按大请求处理。
- **同站点并行要限流**。一个浏览器里同一个站点只跑一路，避免多标签同时生成互相拖慢或触发限额。
- **临时标签自开自关**。中文站点建议新开标签或新起会话，不要在用户正在使用的对话里跑评审。
- **新建对话按钮不一定换会话**。实测 Qwen 点「新建会话」后 URL 与标题都没变，新问题直接进了旧会话。要干净隔离，用站点根地址新开标签，而不是复用当前会话再点新建。
- **Kimi 附件对话会排队**。提交附件后进入「附件对话」，输入框提示「继续问，消息会排队发送…」，追问不会立即开始。
- **候选池顺序要用当次证据刷新。** 默认顺序按维护者指定优先级和统一探针评分综合排列：ChatGPT、ChatGLM、Qwen（qianwen.com 优先，chat.qwen.ai 备用）、DeepSeek、Kimi、Grok、Gemini；每次至少选出三个可用账号。2026-12-20 探针记录为：ChatGLM 约 15 秒且精确，Qwen 约 20 秒且精确，ChatGPT 约 21 秒且精确，DeepSeek / Kimi / Grok 约 35 秒（Grok 含一句多余英文），Gemini 约 40 秒且精确；MiniMax 提交成功但周额度耗尽，已由维护者排除。这只是短探针历史依据，不证明长 diff 能遵守 JSON 契约：2026-12-25 的 PR #69 分片实测里，正常结束的 ChatGLM 附件回答仍只做文件解读、缺少 JSON 或 JSON 不在正文开头时，按契约失败计为未参与；到时限仍在生成的按超时或部分结论处理，均不占三个可用账号名额。当次可用性、额度与质量仍需刷新。
- **两个 Qwen 入口都保留，qianwen.com 优先。** 2026-12-20 五轮对照探针中，`qianwen.com` 四轮约 30 秒完成，短任务更快；首轮严格 JSON 违约并输出长推理，但格式类与 JSON 判断四轮正确。`chat.qwen.ai` 四轮正确，首轮输出畸形 JSON，且一道中文推理题超过 420 秒。两者短任务可用、协议敏感任务必须本地仲裁；`qianwen.com` 作主入口，`chat.qwen.ai` 作备用，但同轮不得计为独立模型家族。
- **DeepSeek / Kimi 的长粘贴发送**。只要看到 `TXT` 附件块，DeepSeek 就点圆形发送按钮（不要按字符数猜是否长文），Kimi 点 `.send-icon`；DeepSeek 附件模式下 Enter 是空操作。以会话真正建立为准，不要因为 Enter 没反应就连续重复粘贴。
- **Qwen 的发送确认**。`fill` 后直接点「发送消息」可能不触发提交，优先按 Enter；两种方式都以 URL 变为 `/chat/...` 或出现生成中标志为准，不能只看点击动作。
- **某一浏览器通道的粘贴可能被编辑器整体拦截**。2026-12-31 在 Edge extension 通道上（`family: edge`），Qwen（qianwen.com，Slate 编辑器）、DeepSeek（`textarea`）与 Kimi（Lexical 编辑器）三站对 `fill`、聚焦后 `Control+V` 与 `tab.paste` 三种方式都返回输入框读数 0：前两站没有出现任何 `TXT` 附件块，Kimi 在新会话里把两次粘贴都转成了 `TXT 13.58 KB` 附件但 textbox 仍读 0。只有短 `type`（实测 4 字符）能写入，长 `type` 同样被清空。同一 Qwen 账号在 Chrome extension 通道的 `chat.qwen.ai` 入口上 `fill` 13.9K 字符整段内联成功；两处浏览器与站点都不同，只记录两个组合，不据此排序“换浏览器”与“换站点”。遇到某台浏览器上多站都贴不进时，按 SKILL.md 的固定浏览器顺序在下一台已登录该站点的浏览器上重试，不要在同一台浏览器里连续换站点。Kimi 的 textbox 读数 0 不代表粘贴失败：先查附件块，有附件块说明粘贴成功，再在输入框 `type` 一句短指令并发送，以会话建立为准；不要按读数 0 重贴，否则会堆出重复附件。

## 其他站点的已知差异

- **Gemini / Grok 无法访问 PR 链接**。拿到 GitHub PR 链接时回复「无法访问该网址」，这不是失败；改为贴 diff 重发即可。
- **ChatGPT 新标签页可能是空壳**。只渲染出框架、找不到输入框时，reload 后再找；仍找不到时先读一次页面结构确认输入框名称。
