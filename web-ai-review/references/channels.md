<!-- SPDX-License-Identifier: Apache-2.0 -->

# 通道就绪与修复

## 枚举与选择

宿主需要暴露浏览器控制能力（Codex 上是 computer-use 通道）。通道枚举与标签页接管的调用形态随宿主而异，通用要求只有三条：枚举每个浏览器实例；只选 `extension` 类型的浏览器作为网页账号通道；每轮重新枚举，不假设浏览器 id 或标签页 id 固定。

### 后台 DOM 操作

extension 通道必须以浏览器后台 DOM 自动化方式使用，不占用用户的系统鼠标、键盘焦点或前台窗口：

1. 枚举并选中 `type: "extension"` 的浏览器；不要选择 `iab`、`mcpapps`，也不要从 `cua.getState().apps` 选择浏览器原生窗口。
2. 评审优先用 `browser.tabs.new()` 新建临时标签页；只有确实需要延续已有会话时才用 `browser.user.claimTab()`，并先确认它不是用户正在编辑的对话。
3. 导航、读取与交互只用 `tab.goto()`、`tab.playwright.domSnapshot()`、`tab.playwright.evaluate()` 和 `tab.playwright` locator 的 `fill` / `click` / `press` / `waitFor` 等 DOM 接口。
4. 不调用 `cua.getApp()`、`cua.computer`、原生 app 的 click / typeText / pressKey，不使用屏幕坐标、截图坐标或 tab 的原生输入包装。
5. extension 通道缺失或后台 DOM 接口不可用时，把该路记为不可用并停止；不要回退到浏览器原生窗口、IAB、MCP Apps 或共享鼠标操作。

Codex 当前绑定对象的典型形态是：先用 `cua.getBrowser({ id })` 取得 extension 浏览器，再使用返回对象的 `tabs`、`user` 与 tab 的 `playwright` 接口。宿主 API 改名或改形态时保持上述行为边界不变，不要为了兼容而退回原生 UI 自动化。

同一账号需要浏览器降级时按固定顺序选择：Chrome 优先，Edge 次之，Brave 最后。前一台浏览器缺失、无法驱动、站点访问失败或评审该路失败时才进入下一台；三台都失败才记为账号不可用。降级前重新枚举通道，并把失败原因和实际使用的浏览器写入评审记录。

用户已有标签页需要接管后再操作，只列出本会话自己创建或已接管的标签页，避免动到用户正在用的对话。

## ChatGPT 的 GitHub 连接器

composer 的「添加文件等内容」菜单里列有 GitHub（英文描述形如 `GitHub — Triage PRs, issues, CI, and publish flows`）。**带「连接」标记表示未授权，不带表示已授权**。授权后挂上即可读到 live PR、diff 与 head SHA。

实际操作顺序必须固定为：先用 `locator.fill()` 填好完整提示词，再打开「添加文件等内容」并选择 GitHub，最后读取 composer，确认完整提示词与 GitHub 图标 / 标签同时存在后再发送。当前 ChatGPT composer 中，先选择 GitHub 再调用 `fill()` 会把连接器标签一起替换掉；此时直接发送不会走 GitHub 连接器。若标签已消失，重新选择 GitHub，不要把「之前选择过」当作发送时仍已附加的证据。

回答里的链接带 `utm_source=chatgpt.com` 只能当作**提示**，不能单独作为连接器取数的证据：模型也可能写出这种链接。判定通道是否真的取回了 live 数据，看它能否按自检要求列出仓库当前开放 PR 的编号与 head SHA，再与 `gh` 的结果逐条比对。

## 通道缺失时

每个 Chromium 浏览器要成为通道，缺一不可：**装了 OpenAI 的 ChatGPT 扩展** + **自己的 native messaging 宿主登记**。扩展默认带 `nativeMessaging` 权限；Codex 侧宿主配置 `com.openai.codexextension.json` 的 `allowed_origins` 已包含该扩展 id，所以装好扩展并重启浏览器后通常无需再改宿主文件。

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

## 中文网页账号通道（Qwen 两个入口 / DeepSeek / Kimi / ChatGLM）

这几路与 ChatGPT / Gemini / Grok 一样走同一套 `extension` 型 Chromium 通道：浏览器扩展与宿主登记就绪即可，登录态由浏览器 profile 提供。区别在于它们**都没有 GitHub 连接器**，只能贴文本，因此输入必须自足。

下表是 2026-12-14 在本机 Chrome（同一 profile，三个账号均已登录）实测到的操作细节，先按它确认入口，再谈评审；2026-12-25 用 PR #69 的分片 diff 复核了 Qwen / DeepSeek / ChatGLM 的长输入路径，并以当次页面结构为准：

| 项 | Qwen（qianwen.com） | Qwen（chat.qwen.ai） | DeepSeek | Kimi |
|---|---|---|---|
| 入口 | [https://www.qianwen.com/](https://www.qianwen.com/) | [https://chat.qwen.ai/](https://chat.qwen.ai/) | [https://chat.deepseek.com/](https://chat.deepseek.com/) | [https://www.kimi.com/](https://www.kimi.com/) |
| 登录态标志 | 左侧用户菜单 | 侧栏底部账号名 + `Free` 档位 | 侧栏底部脱敏手机号 | 右上角头像昵称 + `升级` 入口 |
| 输入框 | `textbox`，可选「思考研究」开关 | AX 角色 `text entry area` | AX 角色 `text entry area` | AX 角色 `text field` |
| 短文本提交 | Enter；`fill` 后直接点发送按钮可能不提交 | Enter | Enter | Enter |
| 长文本行为 | 实测分片 diff 直接留在输入区，按 Enter 提交 | 整段留在输入区，按发送即走；2026-12-31 在 Chrome 通道 `fill` 13.9K 字符成功 | 转成 `TXT` 附件块（实测 `1.7K` 字符仍内联，`2.56KB` 已转附件；不作固定阈值），**Enter 不发送**，要点圆形发送按钮 | 同样转成 `TXT` 附件块（`TXT 9.95 KB`），**Enter 不发送**，要点发送控件（`.send-icon`）；转附件后 textbox 读数为 0，附件块只说明粘贴成功，仍要按本行发送并确认提交 |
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
