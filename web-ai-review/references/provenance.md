<!-- SPDX-License-Identifier: Apache-2.0 -->

# 来源与改编边界

本包由维护者提供的本机技能目录改编而成，导入日期为 2026-12-14。来源目录是维护者 Codex 技能根下的 `review-webs`，由本次评审任务在维护者机器上生成，包含入口、通道说明、prompt 模板与一个取 PR 快照的脚本。

来源材料按下列顺序拼接原始字节后的 SHA-256 为 `a405ef293a70f34ca22aad3f2c926812c8a7a22b1badaf04e42d9ac059ad1b76`。

| 来源文件 | 原始字节 SHA-256 |
|---|---|
| `SKILL.md` | `021787059d41ecdcb474272423317775dde544e69e8e2be25d7f28d0bb57635b` |
| `agents/openai.yaml` | `65a6388d83ce977e0c10b1448513aa9feea20a2edf38dda6793c3959595130a3` |
| `references/channels.md` | `146d42573c53ef084037d85380573b693d49d6451050e170392fbd9ab7d6dc97` |
| `references/prompts.md` | `9ec444acf3999f747fc8f1f356a254c516bb97bde6fab36a1c8f6d1f9116ba14` |
| `scripts/pr-snapshot.ps1` | `644ac82534112ab578e165f71942973ebfdfe322f1d075574e2f88e21ec0c868` |

改编范围：

- **改名**：目录与调用名由 `review-webs` 改为 `web-ai-review`，入口 frontmatter、界面元数据与本文件同步更新。旧名不会被自动安装或替换：安装本包前应删除旧的 `review-webs` 目录，并把调用改写为 `$web-ai-review`。
- **脚本语言重写**：取 PR 快照的脚本由 PowerShell 改为 Python 3.11+ 标准库实现（`subprocess` 调 `gh`、`argparse` 解析参数、`json` 输出元数据），与仓库 CI 的 Python 门禁一致，也不依赖 PowerShell 执行策略。参数语义保持一致：`--list` 列出开放 PR 的精确 head，`--number` 落地单个 PR 的 diff 与元数据，PR 非 OPEN 时直接终止。
- **机器路径参数化**：来源脚本把宿主扩展路径写死为某个用户目录，本包改为按环境变量推导（Windows 上是 `%LOCALAPPDATA%`），并把扩展安装与宿主登记的说明改为「按浏览器查表」，不再绑定具体用户名。
- **宿主细节通用化**：来源文档直接调用某个宿主的浏览器控制接口名，本包保留其作为「Codex 上」的示例，同时把通用要求（枚举浏览器实例、只选扩展型浏览器、每轮重新枚举、不劫持用户标签页）写成与宿主无关的表述，便于其他宿主复用同一流程。

未改动：五步评审流程、四类硬约束、通道能力边界（只有挂 GitHub 连接器的账号能读 live 仓库）、各路 prompt 模板、超时记为失败参与者、只读边界与逐条授权发布的规则。

边界：本包只提供通道与仲裁方法，不提供账号、凭据或扩展的安装服务，也不代替评审协议本身——finding 的定级、行内评论发布与合并结论仍属于评审协议（例如本仓库的 `review-prs`）。来源材料中记录的是维护者本机的一次试点（多浏览器、多账号、一次真实 PR 评审），不构成对其他主机环境或其他仓库的验证记录。
