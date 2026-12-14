<!-- SPDX-License-Identifier: Apache-2.0 -->

# 通道就绪与修复

## 枚举与选择

宿主需要暴露浏览器控制能力（Codex 上是 computer-use 通道）。通道枚举与标签页接管的调用形态随宿主而异，通用要求只有三条：枚举每个浏览器实例；只选 `extension` 类型的浏览器作为网页账号通道；每轮重新枚举，不假设浏览器 id 或标签页 id 固定。

用户已有标签页需要接管后再操作，只列出本会话自己创建或已接管的标签页，避免动到用户正在用的对话。

## ChatGPT 的 GitHub 连接器

composer 的「添加文件等内容」菜单里列有 GitHub（英文描述形如 `GitHub — Triage PRs, issues, CI, and publish flows`）。**带「连接」标记表示未授权，不带表示已授权**。授权后挂上即可读到 live PR、diff 与 head SHA。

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
