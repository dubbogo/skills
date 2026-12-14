---
name: web-ai-review
description: Use when the user asks for a pull-request or code review to be run through browser-hosted AI accounts (ChatGPT with a GitHub connector, Gemini, Grok), including multi-account cross-checking and exact-head verification. 适用于「用网页版 AI 账号评审 PR/代码并做交叉复核」；本地代码审查、或本地已有可用真实模型接入时不自动触发。
license: Apache-2.0
---

<!-- SPDX-License-Identifier: Apache-2.0 -->

# 网页 AI 账号评审通道

把「网页版 AI 账号」当作独立评审路径：浏览器通道负责把同一份 live 快照分发给多个账号，再由本地环境做证据仲裁。只有用户要求用网页账号评审、或明确要求多账号交叉复核时才走这条路径；本地已有可用的真实模型接入时优先用本地。

## 先确认通道与能力

用宿主提供的浏览器控制能力枚举通道（Codex 上是 computer-use 通道）：`extension` 类型的 Chromium 浏览器才是可驱动的网页账号；每个浏览器实例是独立通道，浏览器 id 与标签页 id 每轮可能变化，必须每次重新枚举。

| 能力 | ChatGPT（挂 GitHub 连接器） | Gemini | Grok |
|---|---|---|---|
| 拉 live PR / diff / head SHA | 可以 | 不行 | 不行 |
| 贴 diff 评审 | 可以 | 可以 | 可以 |
| 提问 / 追问 | 可以 | 可以 | 可以 |

结论：**只有 ChatGPT 连接器能读到 live 仓库**。Gemini/Grok 只能拿到粘给它的文本，因此给它们的输入必须自足（diff、相关文件片段、规格条款）。

通道缺失、扩展缺失、宿主侧登记缺失与不可用浏览器的成因与修复见 [references/channels.md](references/channels.md)。

## 流程

1. **取快照**：用 [scripts/pr_snapshot.py](scripts/pr_snapshot.py) 落地精确 head 与 diff 文件；脚本按 head 与 base 的不可变 SHA 取 diff，head 在取快照期间被推走时直接报错退出，不写出文件。同时用 `gh` 记录 head SHA、状态、是否 Draft。
2. **独立评审**：把同一份快照分发给各路账号。**任一路给出结论之前不把其他路的结论传给它**，否则交叉复核退化为互相背书。
3. **本地仲裁**：每条 finding 回到 exact head 的源码上验证位置、触发条件与影响；跑与风险匹配的最小检查。站不住的直接剔除，不因为「别的模型也这么说」而保留。
4. **只读边界**：连接器只用于读取；评论、Issue、合并一律用本地 `gh` 身份，且逐条取得用户授权后再发。
5. **收尾**：分别说明每路参与者的账号身份与结果、本地验证证据、以及未覆盖的缺口。

每路都要设超时（连接器可能长时间停在「获取拉取请求及其变更详情」而不产出任何结论）。超时就把它记为**失败参与者**并继续其余各路，不要无限等待，也不要用其他路的结论代替它。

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
- 各浏览器的加载与输入入口不完全一致：新开的 ChatGPT 标签页可能只渲染出空壳，需要 reload 后再找输入框；找不到时先读一次页面结构确认实际可用的输入框名称，不要反复重试同一定位器。
- 同一浏览器里不要劫持用户正在用的对话去跑评审，另开标签页或另起对话。

## 参考

- [references/channels.md](references/channels.md)：通道就绪检查、扩展与宿主登记修复、各账号能力边界。
- [references/prompts.md](references/prompts.md)：各路 prompt 模板与评审要求（证据、位置、影响、修正方向）。
- [references/provenance.md](references/provenance.md)：来源与改编边界。
