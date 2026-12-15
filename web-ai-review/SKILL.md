---
name: web-ai-review
description: Use when the user asks for a pull-request or code review to be run through browser-hosted AI accounts (ChatGPT with a GitHub connector, Gemini, Grok, Qwen, DeepSeek, Kimi), including multi-account cross-checking and exact-head verification. 适用于「用网页版 AI 账号评审 PR/代码并做交叉复核」；本地代码审查、或本地已有可用真实模型接入时不自动触发。
license: Apache-2.0
---

<!-- SPDX-License-Identifier: Apache-2.0 -->

# 网页 AI 账号评审通道

把「网页版 AI 账号」当作独立评审路径：浏览器通道负责把同一份 live 快照分发给多个账号，再由本地环境做证据仲裁。只有用户要求用网页账号评审、或明确要求多账号交叉复核时才走这条路径；本地已有可用的真实模型接入时优先用本地。

## 先确认通道与能力

用宿主提供的浏览器控制能力枚举通道（Codex 上是 computer-use 通道）：`extension` 类型的 Chromium 浏览器才是可驱动的网页账号；每个浏览器实例是独立通道，浏览器 id 与标签页 id 每轮可能变化，必须每次重新枚举。

| 账号 | 拉 live PR / diff / head SHA | 贴 diff 评审 | 提问 / 追问 | 入口 |
|---|---|---|---|---|
| ChatGPT（挂 GitHub 连接器） | 可以 | 可以 | 可以 | chatgpt.com |
| Gemini | 不行 | 可以 | 可以 | gemini.google.com |
| Grok | 不行 | 可以 | 可以 | grok.com |
| Qwen | 不行 | 可以 | 可以 | chat.qwen.ai |
| DeepSeek | 不行 | 可以 | 可以 | chat.deepseek.com |
| Kimi | 不行 | 可以 | 可以 | www.kimi.com |

结论：**只有 ChatGPT 连接器能读到 live 仓库**。其余各路（含 Qwen / DeepSeek / Kimi）只能拿到粘给它的文本，因此给它们的输入必须自足（diff、相关文件片段、规格条款）。

通道缺失、扩展缺失、宿主侧登记缺失与不可用浏览器的成因与修复见 [references/channels.md](references/channels.md)。

## 流程

1. **取快照**：用 [scripts/pr_snapshot.py](scripts/pr_snapshot.py) 落地精确 head 与 diff 文件；脚本按 head 与 base 的不可变 SHA 取 diff，head 在取快照期间被推走时直接报错退出，不写出文件。同时用 `gh` 记录 head SHA、状态、是否 Draft。
2. **独立评审**：把同一份快照分发给各路账号。**任一路给出结论之前不把其他路的结论传给它**，否则交叉复核退化为互相背书。整份 diff 超出各路的输入容量时，先按文件切成小片分片评审（见 [references/prompts.md](references/prompts.md)），再把各片结论合并。
3. **本地仲裁**：先把各路输出按 [references/prompts.md](references/prompts.md) 的 JSON 契约解析成候选 finding，合并同根因与同位置的重复项；每条再回到 exact head 的源码上验证位置、触发条件与影响，跑与风险匹配的最小检查。站不住的直接剔除，不因为「别的模型也这么说」而保留。
4. **只读边界**：连接器只用于读取；评论、Issue、合并一律用本地 `gh` 身份，且逐条取得用户授权后再发。
5. **收尾**：分别说明每路参与者的账号身份与结果、本地验证证据、以及未覆盖的缺口。

每路都要设超时（连接器可能长时间停在「获取拉取请求及其变更详情」而不产出任何结论）。超时从消息**提交成功**开始计时：

| 请求规模 | 可判定的判据（满足任一即算大请求） | 超时上限 |
|---|---|---|
| 小请求 | 单条消息输入 ≤ 10,000 字符，且只涉及单个文件 / 单个函数 / 单一事实点 | 30 秒 |
| 大请求 | 输入 > 10,000 字符；或跨文件 / 跨模块 / 整份 diff；或需要对照多份材料 | 120 秒 |

口径是「输入体积 + 涉及范围」，不看问题措辞：判不准时一律按大请求（120 秒）处理，不要靠感觉猜小请求。

到点就收口并继续其余各路，不要无限等待，也不要用其他路的结论代替它。记录分三档：到点仍在生成且没有可读输出，记为**未参与（超时）**；已经产出部分内容但没写完，记为**部分结论（未完成）**，保留原文并标注缺哪一段，不并入完整结论；正常结束才是正常结论。

实测：把约 58K 字符的整份 diff 交给 Qwen 或 DeepSeek，90 秒内都没有收尾；DeepSeek 在 98 秒给出的那份评审里有 3 条可核验的具体缺陷。大请求上限因此定在 120 秒，给 98 秒这类慢答留出余量。硬切会连这类结论一起丢掉，所以预算只决定「还等不等」，不改变「已有输出要保留」。

## 硬约束

- **Head 会漂移**：评审期间作者可能继续 push。任何一路返回的 SHA 必须与 `gh` 当时的 `headRefOid` 逐条比对；对不上时先判定是 head 已移动还是该路读了陈旧或错误数据，再决定是否作废该路结论。
- **不切用户工作目录**：核对 exact head 用只读 checkout 或 `git fetch origin pull/N/head`，不动用户当前分支与工作区。
- **不委派发布权**：网页账号即使带 write 或 publish 能力，也只当作读取通道。
- **连接器的措辞不是证据**：它给出的结论、PR 号、SHA、行号都要用 `gh` 与本地源码独立复核。

## 常见坑

- 通道控制内核长时间空闲后会重置（报 `Kernel state was reset` 时重新初始化，先做一次只读调用建立上下文再继续）。
- 标签页 id 不可跨轮复用：每轮重新枚举用户标签页，需要接管时用 `claimTab`；只列出本会话自己创建或已接管的标签，避免误用。
- 用户正在使用的标签页不要当临时标签清理；自己开的临时标签用完即关。
- 免费账号有频率与深度研究额度上限，触发限额提示时不要硬重试，改走贴 diff 的路径或换账号。
- Gemini/Grok 拿到 GitHub PR 链接会回「无法访问该网址」——这不是失败，重贴 diff 即可。
- DeepSeek 与 Kimi 会把**较长的粘贴**（实测约 1 万字符起）转成 `TXT` 附件块而不是行内文本，此时 Enter 不发送：DeepSeek 要点圆形发送按钮，Kimi 要点发送控件（`.send-icon`），点完才真正建会话。短文本仍用 Enter 即可。
- 点站点里的「新建对话 / 开启新对话 / 新建会话」在 SPA 里不一定换会话：实测 Qwen 的 URL 与标题都没变，新问题直接进了旧会话。要干净隔离，用站点根地址新开标签，而不是复用当前会话再点新建。
- 判断是否答完，不要只认某句文案（Qwen 用「正在思考...」、DeepSeek 用「正在思考」、Kimi 用「思考中」，收尾标记也各不相同）：以「生成中标志消失 + 回答容器内容停止增长」为准，否则会把已完成误判成超时。
- Kimi 提交附件后进入「附件对话」，输入框提示「继续问，消息会排队发送…」，追问会排队而不是立刻开始。
- 中文通道的生成中标志各不相同：Qwen 显示「正在思考...」、DeepSeek 显示「正在思考」、Kimi 显示「思考中」。看到这些是**正在生成**，不是失败；到了时间上限仍没有结论才记失败参与者。
- 回答落点也不同：Qwen 在 `chat-response-message` 容器里（带复制/分享按钮），DeepSeek 在思考块之后并附「本轮消耗额度」按钮，Kimi 在「思考中 / 思考已完成」折叠块之后。正常收尾时要等生成结束再取完整回答；到达时间上限仍在生成时，直接读取当前已产出的内容并标记为「部分结论（未完成）」，不要为了等收尾丢掉已有输出。
- 各浏览器的加载与输入入口不完全一致：新开的 ChatGPT 标签页可能只渲染出空壳，需要 reload 后再找输入框；找不到时先读一次页面结构确认实际可用的输入框名称，不要反复重试同一定位器。
- 同一浏览器里不要劫持用户正在用的对话去跑评审，另开标签页或另起对话。

## 参考

- [references/channels.md](references/channels.md)：通道就绪检查、扩展与宿主登记修复、各账号能力边界。
- [references/prompts.md](references/prompts.md)：各路 prompt 模板与评审要求（证据、位置、影响、修正方向）。
- [references/provenance.md](references/provenance.md)：来源与改编边界。
