<!-- SPDX-License-Identifier: Apache-2.0 -->

# 来源、许可证与维护范围

第一版按维护者本次转换指令，将维护者提供的架构工作资料转成技能。没有从已安装的第三方 review 技能复制内容；它们仅用于识别冲突。仓库外来源由维护者保管，本仓库不持有其工作副本。

三类主要工作资料的摘要与修订标记见 [source-manifest.json](source-manifest.json)。各包也保留自己的 `references/provenance.md`。这些摘要用于记录本次转换输入，不代表存在公开的上游发布地址。`working_tree_sha256` 是输入材料按提供时内容计算的字节摘要；`adapted_from_input` 表示本仓库的对应内容是否经过转换（入口提炼、拆分、参数化或删改）而与该输入不再逐字一致。

转换包括入口提炼、按阶段/角色/风险拆分、索引与模板抽取、个人机器路径参数化，以及退役与当前 review 协议冲突的旧线程操作。原协议和项目规则 ID 保留。来源文档中的工具、PR 或库引用是方法来源与历史线索，不表示复制了这些产品代码、获得第三方背书或完成当前验证。

仓库沿用原有 Apache-2.0 英文 `LICENSE`，本次核对其归一化换行后的内容与 Apache 官方版本一致，未改写英文条款。中文翻译是本次新增的阅读辅助，不替代英文原文。各技能复制完整英文许可证，并包含来源 `NOTICE`，保证单独分发时保留归属。

本次使用依据是维护者提供材料并明确要求在本 Apache-2.0 仓库实施转换。该事实不构成对其他材料全部内容的许可证判断，也不授权未来任意导入。后续贡献应核实权利、许可证和 NOTICE，不能仅凭可读性就认为可重新许可。

项目名称、owner/repo、Apache 与其他商标仅用于来源和兼容性识别；本仓库不宣称 ASF 项目身份或商标许可。不捏造 ASF 版权归属、发布认证、维护者名单或安全邮箱；私密报告渠道的实际状态以仓库设置为准（见 `SECURITY.md` / `SECURITY_CN.md`）。

已保留文件级 SHA、历史日期和最小调查证据；未拷贝输入材料中的 API 响应、审计流水、Issue 发布回执或构建产物。导入不刷新历史验证日期，也不声称历史 PR 当前可合并。敏感内容的快速模式检查不能证明资料已完成所有隐私审计。

## 2026-11-30 追加导入

按维护者指示，`py2rust` 增加可选的 Web 服务专档，来源为 `py2rs-migration-expert` 1.5.0 的随包技能 `fastapi-to-rust-migration`。该来源的 `plugin.json` 声明 MIT、作者为 `WorkBuddy Community`，但源包没有附带独立 `LICENSE` 文件或版权行；本包新增 [MIT 文本](../x2rust/licenses/MIT-py2rs-migration-expert.txt)，版权行按来源 author 字段填写（来源未提供年份），改编文件按 `Apache-2.0 AND MIT` 分发。本仓库保留来源归属与摘要（`b2bd0a71…f666f4`，30 个文件），并把专档作为 Python 适配器的可选分支维护，不改变 `x2rust` 主体 Apache-2.0 分发。若来源版权方要求不同的许可措辞或版权行，应先更新 `x2rust/NOTICE` 与该专档的 `provenance.md`。

本次导入未运行目标项目的数据库探测、双跑、容器构建或 CI；脚本在本包合成夹具上做了冒烟测试，但仍不构成对具体目标项目的行为验收。来源中与具体项目绑定的默认路径、字段名、辅助模块名单和排序白名单已移除，通用默认值改为可用环境变量覆盖。

## 2026-12-06 WSL 磁盘压缩脚本改编

按维护者提供的本机 WSL 磁盘压缩脚本改编出 `compress-wsl` 包，导入日期为 2026-12-06。输入材料为 `compress_fixed.ps1`，原始字节 SHA-256 为 `61bdc6a8c2294e062ca444e36fbce60f5ba9c8e09edebf378f0608cbfa394c4f`；该摘要与包内记录一致。本包以 Python 3.11+ 标准库重写并参数化原脚本的硬编码发行版名、用户名与路径；导出前的内部清理与 socket 清理两段 bash 保留原清理逻辑，但改为按命令存在性判断，缺少 `apt-get` 或 `journalctl` 时自动跳过。改编范围、逐项差异和未改动项见 [compress-wsl 的 provenance](../compress-wsl/references/provenance.md)，归属保留在 `compress-wsl/NOTICE`。本次改编未在目标主机上重放原脚本的完整流程，各发行版的实际行为以用户主机的验收输出为准。

## 2026-12-07 上游工作流改编

按维护者指示，从不随本仓库分发的来源仓库的 Apache-2.0 版本 `17706987250137edb9762b38bbe742305020bb92` 改编出 `cross-debate` 与 `review-docs` 两个包，并从同次提交的编码工作流材料提炼终止确认与共享文件交接规则。逐份材料的 Git blob、原始字节 SHA-256 和改编边界见两个新包及 `task-issue` 的 provenance，并汇总在 [source-manifest.json](source-manifest.json)；来源在其仓库根提供 LICENSE，树中没有 NOTICE 文件。该条目的材料级 `working_tree_sha256` 为三份上游文件按清单 `files` 顺序拼接原始字节后的 SHA-256。来源仓库由维护者保管且不公开可定位，因此清单不记录仓库名：可复核性不依赖名称，而依赖每份材料的 Git blob 与原始字节 SHA-256——取得该仓库的人可以对三个 blob 逐字节核对——以及各包 `LICENSE` 与该仓库根 `LICENSE` 完全一致（同一 Git blob `261eeb9e9f8b2b4b0d119366dda99c6fd7d35c64`，Apache-2.0 原文）。导入内容经过裁剪和跨宿主改写，不依赖上游运行时或其他技能；未验证真实多模型调度。

## 2026-12-13 `py2rust` 可信证据方法增补

按维护者提供的 Anneal 综合评估报告，为 `py2rust` 增加规格独立、Discrepancy Report、正负控、证据失效、验证降级留痕、Finding 生命周期、交付边界审计和按需安全边界的方法论，并新增轻量证据账本检查器与测试。包内来源边界见 [x2rust 的 provenance](../x2rust/references/provenance.md)。

本次只吸收工程方法，不复制 Anneal 的 Lean/MIR 证明体系、Receipt Schema、CI workflow 或源码，也不把 Anneal 作为运行依赖。新增规则不把迁移结果称为形式化证明。该增补未使用目标项目的真实迁移数据、外部服务或 live agent 会话。

## 2026-12-13 `py2rust` → `x2rust` 分层重构

按维护者的新决策，将 `py2rust` 升级为 `x2rust`：目录、frontmatter、调用名和包内入口同步改名；原 Python 迁移能力保留为 Python 适配器，通用规则拆到 `references/common/`，TypeScript/Go/Java 以 `Planned` 状态登记，Python Web Service Profile 迁到 `references/profiles/python-web-service/`。本次重构不引入 Anneal 依赖，不复制其 Lean/MIR/Receipt Schema/CI，也未实现 TypeScript、Go 或 Java 的可执行适配器。

历史 CHANGELOG 和本节早期条目中的 `py2rust` 保留为历史名称；当前维护源是 [x2rust 的 provenance](../x2rust/references/provenance.md)。

## 2026-12-14 网页 AI 账号评审通道改编

按维护者指示，把本机生成的 `review-webs` 技能目录改编为 `web-ai-review` 包，导入日期为 2026-12-14。来源材料是维护者 Codex 技能根下的 `review-webs`（入口、通道说明、prompt 模板与一个取 PR 快照的脚本），按来源文件顺序拼接原始字节后的 SHA-256 为 `a405ef29…059ad1b76`，逐份文件摘要见 [source-manifest.json](source-manifest.json)。

改编范围：目录与调用名由 `review-webs` 改为 `web-ai-review`；取 PR 快照的脚本由 PowerShell 改写为 Python 3.11+ 标准库实现；硬编码的用户目录改为按环境变量推导（Windows 上是 `%LOCALAPPDATA%`）；宿主专有的浏览器控制接口名保留为示例，通用要求写成与宿主无关的表述。改编范围、逐项差异与未改动项见 [web-ai-review 的 provenance](../web-ai-review/references/provenance.md)，归属保留在 `web-ai-review/NOTICE`。

本次导入没有复制任何账号、凭据或扩展二进制，也没有把来源机器上的通道状态当作可移植能力：通道是否可用取决于使用者的浏览器、扩展与宿主。来源材料记录的是一次真实 PR 评审试点，不构成对其他仓库或环境的验证记录。

同日增补中文网页账号通道（Qwen / DeepSeek / Kimi）与超时预算：小请求（输入 ≤ 10,000 字符且只涉及单文件 / 单函数 / 单一事实点）30 秒，大请求（输入 > 10,000 字符或跨文件 / 整份 diff / 需对照多份材料）120 秒，判不准按大请求处理。这部分不是来源材料，而是本机对三个已登录账号的实测记录：短提示词三站都在 10 秒内返回；58K 字符的整份 diff 在 Qwen 与 DeepSeek 上 90 秒内仍在思考、DeepSeek 98 秒才收尾，大请求上限因此取 120 秒；DeepSeek 与 Kimi 会把较长粘贴转成 `TXT` 附件块，此时 Enter 不发送，需要点各自的发送控件。增补内容与边界见 [web-ai-review 的 provenance](../web-ai-review/references/provenance.md)。换账号或换机器后需重测，不直接沿用这些秒数。


## 2026-12-14 `cross-debate` 网页版参与路径增补

按维护者指示，把 `web-ai-review` 包的方法层内容增补进 `cross-debate`，使网页版 AI 账号成为该包承认的一条外部参与路径。改编输入取自 `web-ai-review` 提交 `243b1b1` 的入口与两份参考（逐份字节 SHA-256 与拼接摘要见该包 provenance 与 [source-manifest.json](source-manifest.json)）。

改编范围：只取方法层规则——能力边界（哪些账号能读 live 仓库、其余需要自足输入）、参与者身份记录与模型家族独立性判断、失败与超时记为失败参与者、只读与发布边界、外部答复的证据地位、参与者记录格式。未复制通道安装、宿主登记、浏览器枚举与快照脚本；那些内容仍由 `web-ai-review` 维护。按 CONTRIBUTING 的要求，`cross-debate` 包内相对链接不指向相邻技能，本包不依赖 `web-ai-review` 也能独立运行。

本次增补没有新增可执行脚本，也没有把网页账号的可达性当作可移植能力：是否可用取决于使用者的账号、浏览器与宿主。

## 2026-12-16 `x2rust` Planned 语言参考扩展

## 2026-12-17 `best-rust` 验证方法改编

按维护者决策新增原创 `best-rust` 包，用于普通 Rust 工程、审计、严格生产交付和迁移验收路由。维护者本地 Rust 工作流实验和 marketplace 草稿没有清晰独立许可证或贡献授权，未复制其源文本、脚本、模板、图标或元数据；只复用任务分解、路由概念和工程教训，包内来源记录见 [best-rust 的 provenance](../best-rust/references/provenance.md)。

`best-rust/references/verification.md` 改编自 `x2rust` 通用验证参考中的一般性证据、负控、门禁、兼容性和报告概念，许可为 Apache-2.0；迁移专属 Oracle 记录、语言适配器、bridge 所有权和验证台账保留在 `x2rust`。

按维护者指示，扩展 TypeScript、Go、Java 的 Planned 分析参考。来源与改编边界如下：`port-to-rust` 提交 `c5fc3cd`（MIT，类型/语义/crate/测试参考，许可证在 `x2rust/licenses/MIT-port-to-rust.txt`）；`JavaRustTrans` 提交 `b795455`（Apache-2.0，Java 算法翻译规则 JSON 与失败类别参考，许可证在 `x2rust/licenses/Apache-2.0-java2rust.txt`）；`legacy-code-migration-agent-skill` 提交 `99b59b3`（MIT，语义差距/Oracle/策略评分方法论，许可证在 `x2rust/licenses/MIT-legacy-code-migration-agent-skill.txt`）；`codebase-rewriter` 提交 `f2e9b89`（无许可证，仅作为结构思路参考，未复制原文）。

导入范围与逐项改编边界见 [x2rust 的 provenance](../x2rust/references/provenance.md)。TypeScript、Go、Java 保持 `Planned`：本次仅新增分析与规划参考，不新增可执行迁移器、运行时依赖或语言状态升级。由于来源材料未作为完整工作树随本次导入保存，`source-manifest.json` 只登记来源身份与许可证位置，不补造无法核对的材料级 SHA-256。
