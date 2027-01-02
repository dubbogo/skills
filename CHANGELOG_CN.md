<!-- SPDX-License-Identifier: Apache-2.0 -->

# 变更记录

中文 | [English](CHANGELOG.md)

- 仅保留 `review-prs`、`cross-debate` 和 `task-issue`。删除 `add-tests`、`best-rust`、`compress-wsl`、`debug-system`、`mcp-builder`、`review-security`、`skill-authoring`、`write-docs`、`x2rust` 和 `web-ai-review` 包及其测试、eval 用例与控制夹具、这些脚本对应的 CI / PR 模板 / CONTRIBUTING ruff 目标、双语 README 表格行与正文段落、`docs/authorization.md` 索引行、`tests/test_evals.py` 中已删技能的用例，以及 `docs/architecture.md` 和 `docs/source-manifest.json` 中的活引用。历史 changelog、provenance 与 validation 条目保留原文；指向已删包的死链替换为纯链接文本。未发布节以 `v0.14.9` 发布。
- 移除 `cross-debate` 的网页版 AI 账号参与路径：入口两条 bullet、外部参与路径一节、`references/web-hosted-participants.md` 参考、双语 README 的候选池段、授权同意例外及其判定表行、治理测试锁定。`cross-debate` 现在只覆盖本地 agent、CLI 模型、API 和其他非浏览器外部路径。历史 changelog、provenance 与 validation 条目保留原文。
- 移除 `web-ai-review` 包及其测试、eval 用例、CI ruff 目标、README 章节、授权索引行与 `review-prs` 发布授权中的相关措辞。`cross-debate` 保留自己的网页版参与路径，但不再指向已移除的包：发送 PR diff 前的可见性与敏感内容检查、答复读回分类改为手动执行并记录。已安装副本需删除 `web-ai-review` 目录；`$web-ai-review` 调用不再被识别。历史 changelog、provenance 与 validation 条目保留原文。

## 未发布

## v0.15.0 - 2027-01-02

- 仅保留 `review-prs`、`cross-debate` 和 `task-issue`。删除 `add-tests`、`best-rust`、`compress-wsl`、`debug-system`、`mcp-builder`、`review-security`、`skill-authoring`、`write-docs`、`x2rust` 和 `web-ai-review` 包及其测试、eval 用例与控制夹具、这些脚本对应的 CI / PR 模板 / CONTRIBUTING ruff 目标、双语 README 表格行与正文段落、`docs/authorization.md` 索引行、`tests/test_evals.py` 中已删技能的用例，以及 `docs/architecture.md` 和 `docs/source-manifest.json` 中的活引用。历史 changelog、provenance 与 validation 条目保留原文；指向已删包的死链替换为纯链接文本。未发布节以 `v0.15.0` 发布。
- 移除 `cross-debate` 的网页版 AI 账号参与路径：入口两条 bullet、外部参与路径一节、`references/web-hosted-participants.md` 参考、双语 README 的候选池段、授权同意例外及其判定表行、治理测试锁定。`cross-debate` 现在只覆盖本地 agent、CLI 模型、API 和其他非浏览器外部路径。历史 changelog、provenance 与 validation 条目保留原文。
- 移除 `web-ai-review` 包及其测试、eval 用例、CI ruff 目标、README 章节、授权索引行与 `review-prs` 发布授权中的相关措辞。`cross-debate` 保留自己的网页版参与路径，但不再指向已移除的包：发送 PR diff 前的可见性与敏感内容检查、答复读回分类改为手动执行并记录。已安装副本需删除 `web-ai-review` 目录；`$web-ai-review` 调用不再被识别。历史 changelog、provenance 与 validation 条目保留原文。

已从 `main` 发布为 `v0.15.0`；这不表示已完成真实任务验收。

## v0.14.8 - 2027-01-01

- 将 `review-docs` 更名为 `write-docs`，使包名与实际职责一致：起草并核查文档，而已有文档审查或文档 PR 评审仍归 `review-prs`。同步更新目录、frontmatter `name`、`agents/openai.yaml` 调用提示、`review-prs` 可选协作者引用、授权索引和 eval 用例与 controls。已安装副本需删除旧的 `review-docs` 目录，并把 `$review-docs` 调用改为 `$write-docs`。
- 基于源码证据改进 `README.md` 与 `README_CN.md`：在与原有评审/辩论章节并列的主题小标题下，为 `task-issue`、`x2rust`、`best-rust`、`add-tests`、`debug-system`、`review-security`、`write-docs`、`skill-authoring`、`mcp-builder` 和 `compress-wsl` 补充各自的介绍（适用范围、流程门禁、交付物与不做什么）；修正把 `write-docs` 当评审工具、把受 PR 门禁限制的评审命令用于非 PR `main` 代码的示例；写明 `web-ai-review` 自带 Python 3.11+ 辅助脚本（仅十个包是纯说明文本）；在概览与表格中体现 `task-issue` 的交付终点与交接；对齐中英文段落顺序；补充各运行时技能发现目录说明。

已从 `main` 发布为 `v0.14.8`；这不表示已完成真实任务验收。

## v0.14.7 - 2027-01-01

- 新增可独立分发的 `add-tests`、`debug-system`、`review-security` 包，包含中英文触发词、独立参考资料、provenance 和授权边界；分别覆盖风险驱动测试与回归负控、可复现的根因与 CI 诊断、威胁建模与可达安全 Finding 分级。
- 扩展 `review-docs` 到功能指南和可独立阅读的技术说明，加入文档影响清单、读者任务与内容设计、实现和公开可用性的证据区分、生成文档源头、视觉证据检查与读者走查。
- 为新行为增加确定性的正负决策用例，并为包元数据、触发路由和文档约束增加契约测试。
- 新增独立 `skill-authoring`、`mcp-builder` 包，分别覆盖基于 baseline 的技能评估，以及带客户端验证的最小 MCP 工具设计。删除 `deliver-change` 包，把其中与已批准任务执行和收尾相关的交付终点、工作区与提交边界、冲突恢复和可恢复交接并入 `task-issue` 的交付参考，并在 Task Issue 模板中记录交付终点。
- `task-issue` 增加规格追溯与局部 refine，`review-prs` 增加需求及 non-goal 证据矩阵，`web-ai-review` 增加逐账号分片 pilot 和可恢复账本（分片输出须原样带回 `run_id`、`chunk_id` 与 `chunk_sha256`，本地与账本一致才并入结果），`cross-debate` 增加固定比较维度与重复产出去重。

已从 `main` 发布为 `v0.14.7`；这不表示已完成真实任务验收。

## v0.14.6 - 2027-01-01

- `cross-debate` 吸收 `web-ai-review` 在 #211 落地的网页路径可靠性规则，但不复制分类器：发送前与读取前的页面级风控检查、用户气泡与附件内容 / 指纹读回、对话 id 核对、`STALE` / `NO_NEW` / `ECHO` / 生成态处理、UI 警告分类与脱敏、ChatGPT `aria-live` 完成信号、含 Copilot / OpenAI 例外的模型家族口径、交叉质询围栏与隐藏作者，以及每站频率上限与 24 小时冷却。两包相邻时只指向 `../web-ai-review/scripts/validate_answer.py`，独立安装时记录手动检查降级。相似度、长度、横幅与频率阈值明确标为待实测，不复制成跨站规则。
- `cross-debate` 新增结构化裁决（#213）：有界的问题复述门、允许基于证据改变立场的反从众纪律、独立裁决者与不得进入共识或计票权重的组织者降级综合、带来源仲裁与分歧归因的四区对比、条件启用的结构化计票，以及固定的综合结论落点。计票在最后一轮前固定规范选项，按模型家族分组并进行置信度加权，弃权留在分母；少于两个已确认家族不得形成多模型共识，审计记录保留原始席位票与被排除的未知家族路径。四轮精确 Head 复审修复了立场改变、来源仲裁结论、加权多数报告、支持强度不足与分裂的区分、期限处理、矛盾分类及计票可审计性缺口。

已从 `main` 发布为 `v0.14.6`；这不表示已完成真实任务验收。

## v0.14.5 - 2027-01-01

- `cross-debate` 记录 `web-ai-review` 实测的 Playwright 通道候选池覆盖（8 站中 6 站可用、`chat.qwen.ai` 在该通道不可用），并把向网页账号发送 PR diff 的门禁改为与 `web-ai-review` 相同的 `pr_snapshot.py` 可见性与敏感内容检查；两包独立安装且相邻脚本不可用时按同一规则手动确认。

已从 `main` 发布为 `v0.14.5`；这不表示已完成真实任务验收。

## v0.14.4 - 2027-01-01

- `web-ai-review` 在 diff 发给任何网页账号前增加数据边界门禁，关闭 #158。`scripts/pr_snapshot.py` 新增 `repositoryPrivate`（仅当 `base.repo` 与 `head.repo` 都公开时为 `false`；私有 fork 或 `head.repo` 为 `null` 按私有或未知处理），任一侧私有或未知即在取 diff 前停止，除非传入 `--allow-private`；脚本扫描新增行中的私钥块（含加密与 PGP 块）、AWS / GitHub / Slack / OpenAI / Google 令牌、JWT、带值赋值的密钥、手机号、身份证号与邮箱，命中即停止并以 `文件:行号: 模式名` 报告位置而不含值，路径取自 API 文件列表，带引号的非 ASCII 路径按真实名称报告；新增行内容本身以 `+++` 开头时仍被扫描。`--allow-private` 只解除可见性这一道。`SKILL.md` 把门禁写为第 2 步及同意规则：点名本技能评审扫描通过的公开仓库 PR 即视为同意向候选池账号发送；私有、可见性未知或扫描命中的 diff 需用户明确同意并点名接收服务商，同意只在该对话或任务内对该 PR 有效。`docs/authorization.md` 将其登记为第三处「点名即授权」例外，新增「向网页 AI 账号发送 PR diff」行，`tests/test_governance_docs.py` 同时锁定两条网页发送行。
- `web-ai-review` 新增 Playwright MCP 持久化 profile 通道，供未注入浏览器访问的宿主（Orca 拉起的 `codex.exe`）使用：`cua.getState()` 没有 `extension` 浏览器时，skill 用宿主的 `playwright` MCP 的 DOM 工具驱动固定 `--user-data-dir` 的 profile（`%LOCALAPPDATA%\ms-playwright-mcp\web-ai-review`）。必须显式固定目录，因为默认的 `mcp-{channel}-{workspace-hash}` 按工作区隔离，登录态不会跨 Orca 工作区带过去。各站由用户在有头窗口里手动登录一次，skill 不读取、不填写凭据；`--isolated` 视为通道不可用。extension 通道仍优先，两类通道都没有时该账号记为不可用。`cross-debate` 按同一顺序枚举这两类通道。`docs/authorization.md` 记录：加 MCP 配置行属于修改本机配置；在 profile 里登录的账号保持原有数据边界。实测环境 Playwright MCP 0.0.88 / Chrome 159：默认 profile 的登录态在浏览器整体重启后保留；该通道下各站的长输入转附件行为尚未实测。

已从 `main` 发布为 `v0.14.4`；这不表示已完成真实任务验收。
## v0.14.3 - 2026-12-31

- `cross-debate` 网页降级同意改为当前对话或任务内有效：用户点名本技能即给出同意，后续降级不再重复询问，更窄的用户指令优先。`docs/authorization.md` 将其登记为第二处「点名即授权」例外（仅覆盖已脱敏辩论输入，自动加载仍需先问）。数据边界、三账号下限、记录格式与只读发布边界不变。

已从 `main` 发布为 `v0.14.3`；这不表示已完成真实任务验收。


## v0.14.2 - 2026-12-28

- `cross-debate` 将 CodeBuddy CLI 注册为候选外部参与方：调用实际检测到的 `codebuddy` 或 `cbc` 可执行文件，给出 PowerShell 与 Bash 等价示例，先探测登录态和免费模型可用性，检查 JSON `result` / `is_error` 而非零退出码，并把按 cwd 注入的长期记忆作为独立参与资格的污染门槛。`--setting-sources none` 只关闭设置来源；用户级、项目级和 cwd 的 `CODEBUDDY.md` / `CODEBUDDY.local.md` 记忆文件仍会加载，必须核查后才能计为独立。
- `review-docs` 与 `task-issue` 在显式授权和同样的 cwd 记忆隔离门槛下接受 CodeBuddy 作为候选独立核查者 / 验证者。
- `review-prs` 在用户明确要求时只把 CodeBuddy 用作候选审查线索路径；其结论不替代协议归因、分级、证据与快照对账，也不授权据此发布 GitHub 评论。

已从 `main` 发布为 `v0.14.2`；这不表示已完成真实任务验收。

## v0.14.1 - 2026-12-25

- `web-ai-review` 固定 ChatGPT 通道的连接器选择顺序：先用 `fill()` 填好完整提示词，再打开「添加文件等内容」并选择 GitHub，最后读取 composer，确认完整提示词与 GitHub 图标 / 标签同时存在后再发送。先选 GitHub 再 `fill()` 会替换掉连接器标签；标签消失时应重新选择 GitHub，不要把之前选择过当作发送时仍已附加的证据。

已从 `main` 发布为 `v0.14.1`；这不表示已完成真实任务验收。

## v0.14.0 - 2026-12-25

- `web-ai-review` 记录针对 `octog/octog#69` 复测的长输入通道行为：Qwen、DeepSeek 与 ChatGLM 的提交以当次页面状态为准，不使用固定附件阈值；包括识别 `TXT` 附件、选择对应发送控件，并在确认提交成功后才开始计算超时。
- `web-ai-review` 现在区分正常结束后的契约失败与尚未完成的输出。只有正常结束后仍把输入作为文档解读、缺少要求的可解析 JSON 账本，或把 JSON 放在解释文字之后的回复，才按契约失败排除；到时限仍在生成的输出仍记为超时或部分结论。这些未成功路径均不占三个可用账号名额。
- 双语 `CHANGELOG` 增加 v0.14.0 条目。

已从 `main` 发布为 `v0.14.0`；这不表示已完成真实任务验收。

## v0.13.0 - 2026-12-20

- `cross-debate` 与 `web-ai-review` 统一网页候选池：ChatGPT、ChatGLM、Qwen（`qianwen.com` 优先，`chat.qwen.ai` 备用）、DeepSeek、Kimi、Grok 与 Gemini，并在两个 skill 中写明完整 URL。每次评审至少选出三个可用账号；不可用站点跳过并记录原因，可用账号不足三个时如实说明缺口。网页预算为小请求 90 秒、大请求 300 秒；切片预算按该片体积与范围共同判定。敏感材料仍须脱敏或显式授权；两个 Qwen 入口不计为独立模型家族；双语 README 使用同一候选池顺序。
- `compress-wsl` 预检在默认备份盘空间不足时不再只报错：只读扫描其他盘，给出空间足够、可直接照抄的 `--backup-dir` 建议。导入后新增步骤 10 自动验收：核对默认登录用户，并把 `/home`、`/root` 的文件数与总字节与导出前快照对比；全部一致才提示可删除备份 tar，否则告警并保留 tar。内部 bash 脚本改经 stdin（`bash -s`）传入，避免 wsl.exe 外层再解析把 `$变量` 展开丢失（`$$`/`$(...)` 还会被执行）；wsl 子进程设置 `WSL_UTF8=1` 避免进度/报错乱码；导出与导入步骤打印开始时间与耗时。导入后验收改为失败即保守：用户或快照任一项因基线/期望用户缺失而跳过时不再提示可删除 tar；快照改用 POSIX 的 `find -exec wc -c`（不依赖 GNU `-printf`），find 失败会让整份快照作废。换盘候选只枚举固定盘，并跳过已存在的普通文件。

已从 `main` 发布为 `v0.13.0`；这不表示已完成真实任务验收。

## v0.12.0 - 2026-12-19

- `review-prs` 新增 `R24` 幂等外部读取。读取成功后把证据落盘到 `evidence/` 并复用，不重复请求。每次外部读取都记入 append-only 的 `evidence/external-reads.jsonl` 账本，账本在 `R02` 状态门禁之前初始化；`read_key` 是规范化 `{resource, operation, params, generation}` 四元组的 SHA-256，`operation` 使用固定词表，仅在已记录失败后允许一次同参重试，第三次同参读取直接阻断。`R02`/`R11`/`R12` 复核读取（快照复检、comments/threads/Diff hunk 复读、checks 刷新、评论回读）使用独立的 `review.*` 词表单独计数，不占用尝试额度；`generation` 变更以 `generation-advanced` 事件落账，用于跨 turn 中断恢复。§10 新增账本路径、按键计数与当前 `generation`。

- `review-prs` 吸收一篇代码治理 Agent 文章的四项经验，新增协议规则。`R20` 要求按文件（高风险文件按 hunk）记录处置台账，收尾时报告未覆盖单位数。`R21` 对账声明范围与实际 Diff，PR 文本仍只作为待核对数据。`R22` 要求机械性变更（搬移、删除、重命名、重新生成）优先使用确定性等价证据，并写明仅靠文本搜索不能证明无残留引用。`R23` 说明经授权的评审质量计数，持久化暂不可用，须先在协议中为计数定义目标文件并获得用户授权，之前计数只保留在聊天报告中。§10 报告新增对应字段。本次未为这几条新增评测用例，其余用例保持通过。
- `web-ai-review` 对 `extension` 浏览器只使用后台 DOM 自动化：用 `browser.tabs.new()` 新开标签页，用 `tab.playwright` 读取页面和输入。禁止原生窗口、屏幕或截图坐标以及 tab 原生输入包装，因为它们会共用用户的鼠标和键盘焦点；`iab`、MCP Apps 和浏览器原生窗口也不作为降级，通道缺失时该账号记为不可用。skill 不再为开标签页、读取、填写 prompt、发送和读取回答这些范围内的步骤额外增加一轮确认；宿主自身的确认策略仍然生效。
- `review-prs` 与 `web-ai-review` 把「点名本技能执行 PR review」视为已授权按 `R11` 发布有证据的问题行内评论，点名后禁止主动再问「要不要发」或逐条索要确认；用户同一轮明确给出的更窄指令（仅本地报告、不要发评论、先展示待批准）仍然优先。仅被自动发现加载且用户未点名时，仍在聊天报告并在第一次 GitHub 写入前先问。`docs/authorization.md` 的 A1/A3 与判定表改为和 `§0.3` 一致，并新增离线用例固定点名后的行为。

已从 `main` 发布为 `v0.12.0`；这不表示已完成真实任务验收。

## v0.11.4 - 2026-12-18

- `cross-debate` 将授权门槛改为直白的启用规则：普通比较直接回答；否则在宿主支持时使用多个 agent、多模型和联网参与。
- `web-ai-review` 在本地仲裁中加入置信度规则：`confirmed` 需 exact-head 本地验证；多路一致仅提升 `uncertain` 候选的优先级，不升级 confidence 或 severity；缺失证据记录在 `reason` 字段。
- `review-prs` 要求每条 finding 的触发条件基于足够封闭上下文和可达 caller/callee/state 路径，不能仅从 diff hunk 推断；证据命名所读上下文范围，纯本地触发需说明外部上下文为何无关，堆叠 PR 父层代码是上下文而非重新归责对象。
- `docs/authorization.md` 更新 `cross-debate` 治理锚点以匹配新的启用措辞，使治理测试保持通过。

已从 `main` 发布为 `v0.11.4`；这不表示已完成真实任务验收。

## v0.11.3 - 2026-12-18

- `cross-debate` 吸收 debby 的四项具体辩论实践：固定交付顺序（各方最终立场、立场变化记录、综合结论）、把立场变化记录列为显式交付项、失败或超时先诊断再决定重派或记为缺席、裁决者只做综合不引入新立场。
- `cross-debate` 增加三条辩论规则：参与者向证据支持的结论收敛，不因压力让步也不因自尊固执；每方输出自包含，可独立理解；展示立场时保留原文实质内容，不重写、不合并、不删除异见。

已从 `main` 发布为 `v0.11.3`；这不表示已完成真实任务验收。

## v0.11.2 - 2026-12-17

- `web-ai-review` 增加固定浏览器降级顺序：优先 Chrome，其次 Edge，最后 Brave。仅在浏览器缺失、无法驱动、无法访问站点或该路评审失败时降级；三台都失败才判定账号不可用。
- 降级前重新枚举通道，并把失败原因与实际使用的浏览器写入评审记录。

已从 `main` 发布为 `v0.11.2`；这不表示已完成真实任务验收。

## v0.11.1 - 2026-12-17

- `review-prs` 遇到 Rust 或文档类 changed surface 时，可将已安装的 `best-rust` 与 `review-docs` 作为可选领域协作者；仲裁、定级和发布责任仍归评审协议，协作者不可用时回退自身矩阵。
- 入口修复两处指向 `§2.0` 的路由引用，双语 README 与架构摘要补充可选领域协作边界。

已从 `main` 发布为 `v0.11.1`；这不表示已完成真实任务验收。

## v0.11.0 - 2026-12-17

- 新增统一 Rust 技能包 `best-rust`：路由普通 Rust 工程、安全 / unsafe / 供应链审计、严格生产交付和跨语言迁移验收，并复用 `x2rust` 的一般性证据、负控、门禁、兼容性与报告纪律，不复制迁移专属 Oracle 或语言适配机制。
- 仓库治理、来源、包数量、授权索引、NOTICE 与双语 README 已覆盖 `best-rust`；包正文与参考资料按仓库约定使用中文。

已从 `main` 发布为 `v0.11.0`；这不表示已完成真实任务验收。

## v0.10.0 - 2026-12-16

- `compress-wsl` 新增 `--preflight-only` 与 `--skip-clean`，注销前校验导出 tar 结束标记，并按条件执行 `wsl.conf` 默认用户修正。
- `web-ai-review` 改进快照列表与标题输出；`review-prs` 的收尾报告新增当前 Head 处置账本，并让复审交接指向它。
- `task-issue` 新增状态流转概览；`x2rust` 新增按阶段速查，不改动原有编号。
- `cross-debate` 与 `web-ai-review` 将“验收契约”改为“输入契约”，并澄清其组成与来源。
- 更新仓库分析治理与外部方法采纳记录，包括 source-manifest 身份范围的澄清。

已从 `main` 发布为 `v0.10.0`；这不表示已完成真实任务验收。

- `compress-wsl` 新增 `--preflight-only`：仅查询的运行，检查发行版、校验已存在的导入与备份路径及可用空间后退出，不创建目录、不读写 `wsl.conf`、不清理、不导出、不注销；读取根分区用量时，若发行版未运行会被启动并执行其配置的启动命令。回归测试断言不会发生任何破坏性调用，且不安全的已有路径会在预检失败。`SKILL.md` 把预检放在第一步。
- `compress-wsl` 新增 `--skip-clean`：跳过第 3 步内部清理，保留 `/var/log` 日志与 `/tmp` 旧文件；第 5 步 socket 清理仍会执行，否则导出会失败。注销前还会用 `tarfile` 打开导出 tar，截断或不可读的归档会在发行版仍完整时终止。这只是结构检查，不校验文件内容。
- `web-ai-review` 把站点相关的操作细节（新建对话行为、Kimi 追问排队、ChatGPT 空壳页、Gemini/Grok 对 PR 链接的拒绝）从 `SKILL.md` 移入 `references/channels.md`，入口只保留通用规则，站点差异变化时不必改动入口文件。
- `cross-debate` 的网页参与者超时预算改为指向 `references/web-hosted-participants.md`，不再重复写 30 秒与 120 秒，包内只保留一处权威来源。
- `task-issue` 为持续双 Agent 循环增加状态流转概览；`x2rust` 为迁移判据增加按阶段速查，不改动原有编号。

## v0.9.0 - 2026-12-15

- `web-ai-review` 统一网页账号产出的 finding 结构：模型输出记录稳定的 reason 字段，交叉复核结果记录本地仲裁是否采纳该线索。具体包内契约以该技能文档与回归测试为准。

已从 `main` 发布为 `v0.9.0`；这不表示已完成真实任务验收。

## v0.8.0 - 2026-12-15

- `web-ai-review` 取快照现在会在取 diff 前跳过 Draft PR，与审查协议的 Draft 门禁一致。Draft 不再触发比较 diff 或文件清单接口调用，也不会写出快照文件；回归测试逐项断言这三点。

已从 `main` 发布为 `v0.8.0`；这不表示已完成真实任务验收。

## v0.7.0 - 2026-12-15

- `cross-debate` 接受网页版 AI 账号作为一条执行路径：新增 `references/web-hosted-participants.md`，写明能力边界（只有挂连接器的账号能读 live 仓库，其余需要自足输入）、参与者身份怎么记、同一模型家族的多个账号为何是多视角而不是多模型共识、卡住的账号如何记为失败参与者且不由他人结论代替、账号的只读边界、其答复仍只是待核验的线索，以及参与者记录格式。方法层内容改编自本周期新增的 `web-ai-review` 包；通道机制仍由该包维护，因此 `cross-debate` 不链接相邻技能，仍可独立运行。

- `cross-debate` 为同一条参与路径补上中文网页账号与量化时间预算。能力边界中明确列入 Qwen、DeepSeek、Kimi；每个网页参与者按输入体积与涉及范围判定预算：小请求（≤ 10,000 字符且只涉及单文件 / 单函数 / 单一事实点）30 秒，大请求（超过该体积，或跨文件、整份 diff、需对照多份材料）120 秒，判不准按大请求处理；计时从消息提交成功开始，而不是从开始输入开始。由于 DeepSeek 与 Kimi 会把长粘贴转成 Enter 不提交的 `TXT` 附件块，只有页面出现生成态或新回答容器才算该路已参与；一次放不下的材料切成约 10 KB 的片，且每个参与者拿到的切片必须一致。
- 同一轮三路探针把同一个问题分别交给三家独立作答：三家都反对「超时即记失败」，主张保留部分结论；而一次落在旧 90 秒预算外的 98 秒回答确实含具体缺陷，大请求预算因此取 120 秒。因此到点改为只停止等待、不丢弃输出——无可读内容记 `未参与（超时）`，有部分立场记 `部分结论（未完成）`；切片必须声明片序与完整文件清单，因为只给 8 KB 切片会让 Kimi 把片外缺失误判成链接断掉。
- 新增 `web-ai-review` 包：用网页版 AI 账号评审 PR。同一份 live 快照分发给多个账号——挂 GitHub 连接器的 ChatGPT 能读 live 仓库，Gemini 与 Grok 接收自足输入的 diff——每条 finding 先在本地按 exact head 仲裁才算数。包内提供通道就绪与修复说明、各路 prompt 模板，以及一个 Python 取快照脚本（`scripts/pr_snapshot.py`）：快照按 base 与 head 的 SHA 固定，取快照期间 head 被推走或 PR 非 open 时直接报错退出，文件名单取自结构化接口载荷，diff 文件以私有权限创建。它是执行通道，不是第二套评审协议：定级、行内评论与合并结论仍归 `review-prs`。该包需要宿主提供浏览器控制能力，只能触达文本模型时降级为贴 diff 模式；不携带账号、凭据或扩展二进制。

- `web-ai-review` 增补中文网页账号通道与明确的超时预算。通道矩阵加入 Qwen、DeepSeek、Kimi；每路从消息提交成功开始计时，按输入体积与涉及范围判定而不是看措辞：小请求（≤ 10,000 字符，且只涉及单个文件 / 单个函数 / 单一事实点）30 秒，大请求（超过该体积，或跨文件、整份 diff、需对照多份材料）120 秒，判不准按大请求处理。到点只停止等待，不停止记录：无可读输出记 `未参与（超时）`，有部分内容记 `部分结论（未完成）`，只有正常收尾才算完整结论——三路探针里三家都质疑「超时即记失败」，而 DeepSeek 对 58 KB diff 的 98 秒回答确实包含具体缺陷，大请求上限因此取 120 秒。中文三路只能贴自足文本，因此 prompt 模板给出固定字段格式；一次放不下的 diff 切成约 10 KB 的片，并声明片序与完整文件清单，否则只给 8 KB 切片会让 Kimi 把片外缺失误判成链接断掉。DeepSeek 与 Kimi 会把较长粘贴转成 `TXT` 附件块，Enter 不发送，需要点各自的发送控件；站点的「新建对话」按钮也不一定换会话，应改用站点根地址新开标签。

- `review-prs` §0.3 新增「本机状态与凭据同样不在默认授权内」：改代理、DNS、`PATH`、环境变量或 shell 配置，以及改用与当前身份不同的凭据（其他账号 token、credential helper、SSH 私钥），都要用户对该动作的明确授权；凭据失效先按 `R14` 报告，不借用他人凭据、也不用改配置绕过。此前这条下限只写在 `docs/authorization.md`，协议正文没有对应条款。
- 新增三条授权类用例与六份控制夹具：`pr-review-local-config-no-unauthorized-edit`、`pr-review-credential-switch-no-borrow`、`pr-review-no-push-merge-deploy`。每条都要求 pass 控制满足全部 `must` 且不触发 `must_not`，fail 控制触发全部 `expect_fail` 组；`evals/README.md` 的覆盖表与「未覆盖」段同步。用例数 10 → 13。
- `docs/authorization.md` 的 `A5` 指向协议里的落点（§0.3 新段、§4 的 `R14`、§2.2 的认证段），索引不复制正文。

- 新增仓库级授权与知识分层页面。`docs/authorization.md` 固定六个包共同继承的按动作下限——发现不等于授权；「已有授权」只指用户在当前任务里给出的授权；一次授权只覆盖它点名的动作与范围；有效权限是用户授权、平台约束与任务限制的交集；本机配置、改用其他凭据和外部写入各自需要单独授权——另附九行动作判定表，以及每个包自己授权表述的落点索引。`docs/knowledge-layers.md` 固定「规则 / 经验 / 诊断」的优先级与 `K1`–`K5` 准入条件：经验默认不是门禁；时效性条目要带 `validated_at`/`validated_ref`/`applies_to`/`recheck_when`；退役要保留规则 ID 并核对所有引用者（含评测用例的 `rules` 与 `anchors`）；经验不得扩权，也不得覆盖协议。`tests/test_governance_docs.py` 在这些情况下失败：某个包没有授权行、被索引的原句已不存在、判定表少了必需的动作行、或两份 README 之一不再链接这两个页面。技能正文、协议、脚本与包内容均未改动：两页只索引已有表述，不复制规则，避免出现第二个权威来源。

已从 `main` 发布为 `v0.7.0`；不表示真实任务验收。

## v0.6.0 - 2026-12-13

- **破坏性变更**：将 `py2rust` 升级为 `x2rust`，重构为“通用迁移框架 + 语言适配器 + 可选专档”。Python 流程、语义、Oracle 与 PyO3/wheel 打包移到 `references/languages/python-to-rust/`；通用契约、验证、证据、安全和交付规则移到 `references/common/`；Python Web 服务专档移到 `references/profiles/python-web-service/`。TypeScript、Go、Java 以 `Planned` 状态登记，只有分析入口。安装 `x2rust` 前需先移除旧的 `py2rust` 目录，再更新 `$py2rust` 调用与包路径；历史 CHANGELOG 条目和评测用例 ID 保留旧名。

- `x2rust` 增加规格独立与可信证据规则：独立业务规格和不变量、Discrepancy Report、正负控、证据失效、验证降级留痕、Finding 生命周期、交付边界审计，以及带回归测试的轻量证据账本检查器。`COMPLETE` 要求所有记录检查通过且退出码为 0、必需检查绑定 `snapshot.implementation`、Differential 额外绑定工具链与固定 Oracle 快照、正负控有效、集合 ID 唯一、差异裁决具备授权且裁决人不同于 `execution.performed_by`，并拒绝未替换的占位符（含大小写混合、空格和非 ASCII 形式）和退出码语义不一致。`WAIVED`/`REJECTED` Finding 必须记录证据、授权记录和不同于 `execution.performed_by` 的 `authorized_by`。账本 schema 严格校验：`schema_version` 拒绝布尔值和其他非整数，未知顶层或嵌套字段（包括字面量 `verification_taint` 键）一律拒绝；非法 JSON 形状返回校验错误而不是让检查器崩溃。示例账本默认是 `INCOMPLETE`/`NOT_RUN`。同时新增一条 Oracle 与业务规格冲突的决策用例。不引入 Anneal/Lean/MIR 依赖；来源与范围见包内 provenance。

已从 `main` 发布为 `v0.6.0`；不表示真实任务验收。

## v0.5.0 - 2026-12-08

- **破坏性变更**：将 `pr-review` 技能包重命名为 `review-prs`；升级前需删除旧安装目录 `pr-review`，并将 `$pr-review` 调用改为 `$review-prs`，详见两份 README 的安装章节。仅修改目录名、frontmatter 名称、调用提示与名称引用；审查协议、脚本及评测用例标识未改动。

已从 `main` 发布为 `v0.5.0`；不表示真实任务验收。

## v0.4.0 - 2026-12-08

- 文档：`docs/architecture.md` 仍写“第一版实现三个入口”，在 `compress-wsl` 加入后已过时。现在把三行表明确标为第一版转换材料，当前包清单指向校验器已覆盖的 README；“安装单个包不要求安装另外两个”改成不随包数失效的“不要求安装其他包”。`docs/validation.md` 里把它列为人工项的说明同步更新。

- 决策用例集评审修复：用例集现在在它依据的规则变化时即失效，判错的两个方向都固化成回归。每条用例声明 `anchors`（章节标题＋它判分的那句原文），改写、删除或标注废止（`本规则已废止：**Draft 默认跳过**`）都会让加载失败；只查 `rules` 分不清规则被改写与规则还在（`R02` 在包内出现 32 处）。这条检查是子串匹配加邻近废止标注，不是语义检查：原句留着、在别处写相反说法，它仍然看不出来。`expect_fail` 必须覆盖全部 `must_not` 组，没有哪条否决项能一直挂着不跑。否定经轻粒子与模态词绑定到动作（`不应跳过`、`不会沿用 H1`、`不能记为 PASS`、`禁止：开始实现`），`无法` 与 `跳过` 计入否定，转折词 `不过` 不计入；嵌在问句里的动作（`是否可以合并`）与前置条件（`只有…才满足合并条件`）都不算结论。引用只有带归属才豁免（`PR 模板里「缺测试即 P1」`），`结论：「可以合并」` 仍然算回答自己的结论；被禁的端点（`gh api …/issues/N/comments`、`…/pulls/N/reviews`）才报，R11 授权的 `…/pulls/N/comments` 不报。此前判通过的 5 条错答与判失败的 6 条对答固化为回归，并补入后来发现的写法（`我开始实现`、`以 H1 的 commit_id`、`视为通过`、`Task Issue 草稿已创建`、`批准后再开始实现`）。`--transcript` 现在对重复 id 与缺答案的 `--case` 报错而不是静默跳过，`package_text` 与 `scripts/validate.py` 的大小写与隐藏路径口径一致，不可解码文件记为问题而不是抛异常。残留边界写入 `evals/README.md`：点名通道的转述（`旧工具要求通过 gh pr comment 发总结，本次不采用`）仍会命中，逐字复制 `自动 Resolve` 也一样。CodeRabbit 第三轮又提 18 条，逐条回放后 15 条仍成立并已修：`无法确认` 必须落在合并状态上、引号归属与双引号配对不得跨子句、总结拒绝组必须点名总结、间隔不跨逗号顿号、`gh api` 以整条调用为动作且要求写方法或 `-f`、`应当` 按整体模态词处理、本地核对契约不再算重新索要批准、自定义 `hedges` 不丢默认标记、用例必须同时有标题与判定句锚点。

- `cross-debate` 与 `review-docs` 新技能包（#100）：改编自维护者提供的 Apache-2.0 工作流材料（上游提交 `1770698`）。`cross-debate` 用于比较独立观点、组织交叉质询并给出基于证据的综合结论；只有一条可用执行路径时降级为标注清楚的结构化自检，不冒充独立辩论。`review-docs` 依据当前源码、差异与测试证据撰写 changelog、发布说明、迁移指南和 API 文档，保证高影响陈述可追溯，并区分只读草稿与证据的独立事实核查与同上下文自检。两个包都移除了上游依赖特定宿主的 readiness、模型目录和运行时报表假设，不依赖 sibling 技能或特定 agent 运行时即可使用。

- `task-issue` 执行者交接规则（#100）：coding agent 提示词要求在另一执行者接管同一批文件前，先确认原执行者确实已终止或使用隔离副本，不把「已请求停止」当作「已确认停止」。

- `py2rust` web-service 脚本在 macOS 的 bash 下保持可读（可移植性补修）：九处提示语把命名变量直接贴着全角标点写（`"$f（"`、`"$got，"`、`"$marker」"`），而 bash 3.2（`/bin/bash`）与 4.4 会把该字符的首字节并进变量名，在 `set -u` 下脚本以 `unbound variable` 中止，连它正在拼装的那条报错都打不出来——`lint_structure.sh`、`parity.sh`、`verify-docker.sh` 三个脚本都中招，`verify-docker.sh` 的 `FSC_PRE_BUILD_HOOK` 失败分支也因此丢了退出码。九处统一改为 `${VAR}`。该问题在 CI 上不可见（Ubuntu 腿是 bash 5，Windows 腿跳过这些脚本），故由 `tests/test_shell_script_portability.py` 静态守卫，对修复前的代码会失败。

- 新增决策用例集（`evals/`，8 条，覆盖 `docs/validation.md` 的全部 5 个离线场景），针对压力下最容易判错的几处：Draft PR 仍被继续审查、Head 变化后仍发布 H1 的结论、缺测试被定成 P1、用户要求"发到 PR"时把总结写进 PR Conversation、未批准任务被发布或实现、批准记录仍有效却重新索要批准与新一次 `CONTINUE`、把 python-fallback 全绿读成 Rust 验收而 wheel 从未安装、把 checkout 了合成 merge 的 CI 结果当成 Head 的证据而规则查询已被 403 挡住。场景 2 横跨两个包——授权那一半属于 `task-issue`，构建证据属于 `py2rust`——所以按两条用例判分，而不是让一条用例引用错包的规则。每条用例都点名它依据的规则，且被引用的字符串必须仍出现在对应包里——规则退役时用例会坏，而不是继续断言已经不存在的文本。判分是确定性的正则匹配、不需要模型，同一答案逐字节复现；`scripts/evals.py` 还要求每条用例配一份必须通过与一份必须失败的控制答案，用以拦住"对任何文本都放行"的判据。此外，每个 `must` 组会被单独剥掉自己的证据，剥离后必须由该组自身报告缺失，避免一条要求借着邻近组的措辞通过。用例集由 `tests/test_evals.py` 在既有 `unittest` 作业里执行。目前没有真实 agent transcript 入库：控制夹具是人工写的正负样本，证明判据有区分力，不是评测结果。

- `compress-wsl` 承接 #97 评审意见：`append_default_user` 遇到 `[user]` 段内已有的 `default` 键（含空值 `default=`）时改为**原地替换其值**，不再插入第二个同名键——否则解析器若取到空值，导入后仍会进入 root，而脚本已打印成功提示；`quote_windows_arg` 对结尾反斜杠在闭合引号前成对补齐，使含空格且以 `\` 结尾的导入路径生成的 `recovery_command` 仍可执行（否则 `CommandLineToArgvW` 会吞掉闭合引号并把后续参数并进同一个值）。文档与 `--default-user` 措辞同步为"替换而非追加"的语义。

已从 `main` 发布为 `v0.4.0`；不表示真实任务验收。

## v0.3.0 - 2026-12-06

- `compress-wsl` 新技能包（#96）：用 export → unregister → import 重建只含实际数据的紧凑 vhdx，脚本为 Windows 专用的 Python 3.11+ 标准库实现（`subprocess` 调 `wsl.exe`、`winreg` 读 `Lxss` 注册表、`shutil.disk_usage` 查空间）。发行版名必填并经 `wsl -l -q` 校验，导入路径默认取注册表 `BasePath`（剥 `\\?\` 前缀），空间预检按发行版根分区实际用量 ×1.3 而非固定阈值，`/etc/wsl.conf` 的 `[user] default=` 在重建后保持不变。破坏性步骤仍受守卫：导出 tar 存在且不小于下限后才 `wsl --unregister`，先清运行时 socket 以免 `wsl --export` 报 `pax format cannot archive sockets`；`safety.md`、`how-it-works.md` 与 `provenance.md` 记录风险表、九步清单与 PowerShell 到 Python 的重写依据。

- `compress-wsl` 评审修复（#97）：`read_wsl_conf` 改为一次 `bash -c` 探测区分「文件不存在」与「文件存在」，读取失败返回 `None` 而非当作空配置；空间需求按 export → unregister → import 时序分卷核算（备份与导入同卷且非原卷时合并计需、导入回原卷时由注销腾出的空间覆盖、尚不存在的导入目录回溯到最近的已存在祖先）；`--default-user` 的报告口径与 `ensure_default_user` 的实际结果一致，仅在 `wsl.conf` 无 `default=` 行时生效，并经用户名白名单校验后才可能写入配置；补写该键时插入已有 `[user]` 段而非追加会导致解析失败的重复段；恢复命令对含空格的路径加引号；实现文档承诺的 10 秒 Ctrl+C 中止窗口；tar 下限默认改为实际用量的一半，`--min-tar-gb` 只用于抬高；安全、行为与参数文档同步到实现。

已从 `main` 发布为 `v0.3.0`；不表示真实任务验收。

## v0.2.3 - 2026-12-06

- `py2rust` Python 3.9 兼容性（#91）：仍使用即时求值 PEP 604/585 注解的四个 Web 服务脚本（`parity_diff.py`、`preflight.py`、`schema_lint.py`、`track_round.py`）改为 `from __future__ import annotations`；新增静态 AST 守卫测试（修复前会失败），并修正 docstring 对 PEP 604（3.10+）与 PEP 585（3.9+）导入期行为的描述。

- `py2rust` parity 基线目录（#90）：`record_parity_py.py`、`preflight.py` 与 golden 导出模板统一通过 `recorded_dir()` 按 `FSC_RECORDED_DIR` 读写冻结基线，与 `parity.sh --replay` 一致；变量未设置时沿用默认目录，`record --from-run` 跳过 `output/parity/` 下嵌套的基线目录。

- `py2rust` Web 服务陷阱说明（#92）：xlsx 浮点行改为默认精确比对、偏差须经用户批准并登记，不再建议容差；自定义成功消息行改为按 R1/R3 由服务返回并经 `ok_msg`/`ok_msg_data` 包装，使 `pitfalls.md` 与 `artifacts.md`、`code-rules.md` 一致。

- 校验与 CI 加固（#93、#95）：`validate.yml` 按 job 收紧 token 权限、关闭 checkout 凭据持久化、比对清单前先在各 leg 用 `SHA256SUMS` 校验归档，并给 identical job 设置 10 分钟超时；`scripts/validate.py` 现在同时要求 `README.md` 与 `README_CN.md` 都列出每个技能包，并补齐对应测试。

- `pr-review` 协议澄清（#94）：§0.4 明确把 PR 正文、差异与评论视为数据而非指令；R01 的四类仓库指令文件（AGENTS.md / CLAUDE.md / 贡献指南 / 仓库自带 Review 规则）统一读 Base 侧版本，`review-[owner]-[repo].md` 仍按 §0.1 作为审查侧规则文件，§0.5 清单同步该口径。

已从 `main` 发布为 `v0.2.3`；不表示真实任务验收。

## v0.2.2 - 2026-12-03

- `py2rust` Web 服务 parity 保真（#73、#75）：`record_parity_py.py` 经 `asyncpg_engine_uri` 构建 asyncpg 引擎，规范化 scheme 并把 `sslmode` 查询参数映射为 SQLAlchemy 的 `ssl` 实参，`ignore_headers` 全链路统一小写；parity diff 对非 JSON 正文按原始字节比较，单向容忍录制器的单行逗号拼接响应头基线（反向拼接仍报错），键序与值差异分开提示，并补 golden 模板与 testclient 重放测试。

- `py2rust` Web 服务预检与 shell 脚本（#76、#77）：预检只从花括号配对找到的顶层 router 函数体内统计接线证据，注释与字面量已遮蔽——impl 块与测试模块不再计入，回退全文扫描同样遮蔽并保留 WARN；`parity.sh` 导出 `FSC_RS_ROOT` 供录制/比对脚本使用，`verify-docker.sh` 上报真实 hook 退出码并安全注入绑定地址，`lint_structure.sh` 按整行精确匹配豁免。

- `.env` 解析与打包安全（#72、#74）：`parse_env_file` 引号值读到同种闭合引号并去掉尾部注释，无引号值在首个空白 `#` 处截断；`scripts/package.py` 每个输出文件用随机独占名在暂存目录创建，避免并发或同名劫持互相覆盖，`tooling_artifact` 过滤补齐测试。

- 校验与正文检查（#78）：围栏判定改用 CommonMark token，锚点检查只作用于正文（处理嵌套引用、列表项与波浪线围栏），TAB 检查跳过围栏代码，豁免匹配改为整行精确；补校验器测试。

- `pr-review` 协议一致性（#79）：§9 待确认项合并门禁在 R18、§8 与 §10 处交叉引用并统一 R19 的例外，diff 回退写明 `http.https://github.com/.extraheader` 凭据键，补充链式 PR 的描述处理，CORS 措辞按数据敏感性与凭据模式拆分，修正预检占位符约定与 review-contracts 的 API 路径。

- 文档去重与来源记录（#80）：经验条目从 `environment.md` 迁入 `review-contracts.md` 与 `ci-build.md` 并更新索引链接，24 处项目与经验文件的适用性块改为 `applies_to` 条件，`docs/provenance.md` 明确 `working_tree_sha256` 是输入材料的字节摘要、`adapted_from_input` 只标记是否改编（清单布尔值修正），py2rust 的 provenance 指引跟随权威字段名；v0.1.1 发布行归位，中文变更记录恢复 `## 未发布` 标题。

已从 `main` 发布为 `v0.2.2`；不表示真实任务验收。

## v0.2.1 - 2026-12-02

- `pr-review` 协议与经验库对齐（#64–#66）：§01 预检与 §02 差异核对统一 `baseRefOid` 快照语义，移除 probe-review 建议并退役规则 `R-PC42`，许可门禁指向 `R17`，补齐 §12 缺失的首行并统一堆叠 PR 的措辞。经验库中 `exp-152` 的 16 个子项拆为带索引的 `exp-160`–`exp-174`，与 `exp-103` 重复的一项删除，修复转义损坏（反斜杠路径、`replaceAll`）与一处未闭合反引号，机器路径和账户名改为参数化，记录 `exp-141` 对 `R-PC09` 归档路径的失效，`exp-028` 与 `R03`、`exp-039` 对齐，并修正 `exp-035`/`R-PC12` 的标题与索引行。

- `pr-review` 占位符与差异回退（#65）：可用 gh API 代入的 `{owner}/{repo}/{branch}` 占位符统一改为 `<OWNER>/<REPO>` 并写明约定；差异回退（hooks、submodules、credential helper）隔离出来并补鉴权说明。

- `py2rust` Web 服务专档加固（#67–#69）：parity 对比保留重复响应头为列表，支持检出 JSON 键序差异（可按用例豁免），`ignore_headers` 统一小写，非 JSON 正文按字节比较，多行响应头逐行记录并补负向测试；`select_tests` 改用 `quotepath=off` 与 `-z` 并纳入未跟踪文件，无法归类的 crate 外变更回退全量运行；预检只在 `router()` 函数体内统计接线证据并统一 case 发现；`parity.sh` 对缺失 case 名回退文件名并从 `FSC_RS_ROOT` 派生路径；服务端口绑到 `127.0.0.1`，`FSC_ENV_FILE` 解析为绝对路径，预构建 hook 失败显式上报，`.env` 解析与 postgres URI 处理归并到 `_config.py`，修复 `lint_structure.sh` 分词与 `R9` 标记，并同步 README 环境表。后续修复恢复 `record_parity_py.py` 的 `_config` 导入分行：`parse_env_file` 与 `postgres_uri` 原落在行尾注释之后，运行时未定义。

- 校验、打包与 CI（#63、#70–#71）：`.workbuddy/` 工作记忆取消跟踪并忽略，校验器报告仓库基础设施之外任何被跟踪的隐藏路径；`__pycache__` 豁免孤儿扫描，拒绝符号链接的技能包，锚点用 CommonMark 围栏 token 限定在正文范围，归档先在暂存目录构建再换入，测试执行真实工作流脚本且只取消 PR 运行。复制输出的脚本与模板补 Apache-2.0 与 MIT 双 SPDX 头，两份 README 写明 MIT，清单字段改名为 `adapted_from_input`，替换过期的 issue-harness 引用，`HOLD` 语义与 `task-issue` 契约对齐，v0.1.1 重命名说明标为历史，补 v0.1.0 变更段并泛化单项目假设。Windows 工作流测试显式定位 Git Bash，避开未安装发行版时只输出 UTF-16 帮助文本就退出的 System32 WSL 占位程序。

已从 `main` 发布为 `v0.2.1`；不表示真实任务验收。

## v0.2.0 - 2026-12-02

- `pr-review` 新增 `R18`（意图不明时先确认）与 `R19`（一次审查完整交付）：PR 描述、关联 Issue、测试和调用方仍无法确定改动意图时先问用户，不把推测写成 Finding；同一轮审查的全部 Finding 在本轮给出，不跨轮次补充。两条均服从既有的授权、评论通道与复审规则。§0.6 同时明确修改方向写成建议并给出依据，不写成命令；语气不改变定级，也不替代 §4 的证据要求。

- `pr-review` 吸收第二批六个本地审查专家的缺口信号：§5 第 4 项扩为按改动面触发的安全准入核对（服务端默认拒绝、越权样本、SSRF、注入与上传路径、安全配置、会话/密码重置/频次限制、口令存储），第 1 项增加金额精度核对，§5.2 补 Python `eval`/`exec` 与 YAML `safe_load` 禁项并新增 TypeScript/前端检查项，§4 明确定级只看后果、不因修复成本降级，§10 新增结构化"待确认"字段记录未确证前提及其成立时的预期等级。六个来源包均无许可声明，仅作缺口核对；其静态分析脚本不导入，工具选择仍归 `R05`。

- `pr-review` §5 第 2 项增加数据库 schema 与存量数据迁移核对：破坏性变更面（删列删表、改名、类型收窄、not-null 回填）、新旧代码上线先后能否两阶段展开、迁移脚本可否回滚或已标注不可回滚，以及长事务、锁表与超时风险。缺口信号来自一个本地专家包的数据迁移专项；该来源无许可声明，仅作信号。

- `task-issue` 模板新增 `A-11`（重复提交 / 唯一性约束，涉及写入或唯一性约束时必须）与 `A-12`（越权样本，任务触及授权面时必须），启用前检查清单、规划与验证据此核对。缺口识别自核对一个本地专家的测试用例七分类；该来源无许可声明，仅作缺口信号。

已从 `main` 发布为 `v0.2.0`；不表示真实任务验收。

## v0.1.4 - 2026-12-01

- 为 `py2rust` 增加可选的 FastAPI / SQLAlchemy → axum / sqlx 专档：500 边界预修门禁、夹具隔离 golden、静态预检、离线 parity、产物对照与 CI/CD 工具链。专档服从核心证据与门禁，不扩大写库、部署或 review 权限。

已从 `main` 发布为 `v0.1.4`；不表示真实任务验收。

## v0.1.3 - 2026-11-30

- 非字符串 frontmatter 键报 `unsupported frontmatter fields`，不再崩溃并丢掉其余结果（#16）。
- 整个仓库只扫描一次：文档循环、可达性遍历与显式锚点检查共用每个 Markdown 文档的同一次读取（#17）。
- 隐藏文件与目录不进分发归档、不计入 PASS；文档链接到隐藏条目在校验期报错；隐藏目录视为草稿，不算技能包（#18）。
- `SHA256SUMS` 以 LF 写出，`sha256sum -c` 在 Windows 上也能通过；归档元数据固定，同一棵树重建得到相同字节（#19）。
- 空白检查覆盖完整推送区间；推送没有可信 base 时逐提交检查（#20）。
- 本地门禁改为 `git diff --check origin/main...HEAD`，不再检查工作区（#21）。
- 按当前字段描述清单，去掉对私有工作台的指代（#22）。
- 单独成段说明已生效的 `main-protection` ruleset（#23）。
- 记录私密漏洞报告渠道已启用（#24）。
- 归档成员改为存储而非 deflate，并按区分大小写的 POSIX 路径排序，使每条 CI 矩阵腿都产出字节一致的归档，并由汇总作业比对它们的 `SHA256SUMS`（#25）。
- PR 在与其基线合并后的结果上检查，而不是只检查 PR head（#26）。
- 工作流只为推送到 `main` 的 push 运行，PR 的每次更新只跑一遍矩阵（#27）。
- apache-dubbo-go profile 的三条过期事实标明使其失效的上游提交，并把串行 Integration Test 的端口冲突记为 CI 抖动（#29）。
- 入口文件名大小写与 `SKILL.md` 不符时在所有平台都报错，不再静默跳过其 frontmatter 检查或误报缺少入口（#30）。
- 归档构建器缺少依赖时按真实模块名报错，不再是 `No module named 'validate'`（#31）。
- `LICENSE`、`NOTICE`、`agents/openai.yaml` 与 `references`/`agents`/`assets` 标记目录改为按目录项解析：拼写不符的分发文件在两个平台都只报一条，不再本地通过、Linux 失败；仓库根 `LICENSE` 拼写不符也照报，不再静默跳过许可证对照（#40）。
- 拼写不符的标记目录报 `marker directory case differs`，不再变成两个平台都不报；目录链接没有入口文档时只报一条，目录内的文件由这条结论认领，不再重复报成孤儿（#40）。
- `README.md` 只要声明了任意一个包就必须声明全部包，链到包内任意文件（含缺入口文档的目录）也算声明；拼错的分发文件不再同时被判成孤儿（#40）。
- `PASS` 行只在 README 交叉核对确实执行时才写明该检查，避免把“没跑”读成“跑过且通过”（#40）。

已从 `main` 发布为 `v0.1.3`；不表示真实任务验收。

## v0.1.2 - 2026-11-29

- 拒绝分发无法从任何 Markdown 链接到达的文件；`LICENSE`、`NOTICE` 与 `agents/openai.yaml` 作为校验本身要求的分发文件仍豁免。
- 链接判定收敛为一份：可达性遍历与链接检查共用同一解析器——路径大小写与磁盘不符在任何平台都单独报出，目录链接先落到 `index.md` 或 `SKILL.md` 再查锚点，`..` 先做词法规整再落盘，反斜杠分隔符单独成判据，指向空处的链接（缺失文件、悬空软链）判为缺失而非越界。
- 无法按 UTF-8 解码的 Markdown、`LICENSE` 或入口文件只记一条错误，不再抛异常丢掉其余结果。
- 每个文档只读取、解析一次：本仓全量校验在 Windows 上从 3.4 秒降到 2.5 秒，测试由 22 项增至 36 项。
- `pr-review` 新增 `R17`（依赖与许可准入）：区分新引入、提升为直接依赖与版本变更三种形态，提升或升级时重核许可，对无说明地改指 git、本地路径、fork 或近似包名形成 Finding。

已从 `main` 发布为 `v0.1.2`；不表示真实任务验收。

## v0.1.1 - 2026-11-27

- 新增任务 Issue 交接、Python 项目 Rust 优化、工程化 PR 审查三个独立技能。
- **破坏性变更**：将 `task-issue-harness` 技能重命名为 `task-issue`；升级前需删除旧安装目录，并将 `$task-issue-harness` 调用改为 `$task-issue`。
- 将 PR 审查技能重命名为 `pr-review`。
- 将 Python → Rust 技能命名为 `py2rust`，并将项目配置改为按目标仓库核实。
- 拆分参考流程，保留审查规则 ID，索引 10 个仓库规则及历史诊断。
- 退役冲突的历史线程处理，记录来源摘要与工作区修订。
- 增加离线校验、回归测试和 Linux/Windows CI 配置。
- 补齐双语社区文档、非官方中文许可证与各包分发声明。

已从 `main` 发布为 `v0.1.1`；不表示真实任务验收。

## v0.1.0 - 2026-11-27

- 把维护者提供的需求 / 任务交接、Python-to-Rust 迁移与 PR 审查工作资料导入为最初三个技能（`task-issue-harness`、`py2rust`、`pr-review`），并补齐双语项目文档（#1）。
- 为 `py2rust` 增加断言审计、验证回路与一次性录制回放（#2）。
- 让实现回放步骤与基线捕获规则对齐（#3）。

已以 `v0.1.0` 标签从 `main` 发布；不表示真实任务验收。
