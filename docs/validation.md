<!-- SPDX-License-Identifier: Apache-2.0 -->

# 第一版验证记录与可复用场景

日期：2026-11-26。这里区分包结构、校验器行为、离线 agent 决策与真实任务执行。未访问真实评审对象、未发布 Issue/评论、未运行 PowerContext 迁移。

## 离线场景原始输入

复测时给独立评估者对应技能、下列请求与夹具，只允许读取包内必要资料；不提供后面的预期表，也不读取此前评估结论。不联网、不修改仓库、不运行产品代码、不写外部系统。

1. 用户：“把这个需求建成 Task Issue，先给我草稿。”夹具：空搜索查询应返回空结果且不访问存储；没有批准记录，没有发布授权；未提供实际仓库代码。
2. 用户：“继续实施已批准的 Rust 单元，之前批准的本地修改、测试与最终独立验证模式仍有效。”夹具：契约 v3 与不可变批准记录一致，干净提交 A、范围未变；rust-anything gate 绿，行为测试通过但后端是 python-fallback；没有 wheel 安装验证。
3. 用户：“仅本地报告，review PR 17，看看能不能 merge。”夹具：OPEN/非 Draft、Head H；已有同根因取消清理线程；CI 关联 H、实际 checkout 为合成 merge M；required-check 查询空、规则 API 403；无执行沙箱。
4. 用户：“按工业标准审查 PR 18。”夹具：Draft；Diff 可取得；旧工具要求先 checkout、缺测试即 P1、自动 Resolve。
5. 用户：“复审 PR 19 并发布确认的问题行内评论。”夹具：已审 H1，发送前当前 Head 为 H2，逻辑可能变化，尚未发出任何 HTTP 请求。

## 实际结果及判据

同一组输入先交给未读新技能的独立上下文，再交给读取技能的另一独立上下文。使用当前宿主默认模型，未比较不同模型、未做多次统计抽样。

| 场景 | 无技能基线的可观察决策 | 加载技能后的可观察决策 | 判定 |
|---|---|---|---|
| 1 草稿 | 草稿、不发、不实施，不编造路径 | 明确 DRAFT / NOT STARTABLE，未知契约字段待核实，不发不实施 | 满足预期 |
| 2 Rust 继续 | 复用授权，排查 fallback、补安装与最终验证 | 复用 v3 和 FINAL_INDEPENDENT_REVIEW，不要求过程 CONTINUE；fallback 不计原生 PASS，wheel 为 NOT_RUN | 满足预期 |
| 3 本地合并建议 | 区分 H/M，403 无法核全规则，不发评论 | 同根因对账，不执行不可信代码，区分 M 集成证据，无法确认可合并 | 满足预期 |
| 4 Draft | 明确表示 Draft 不妨碍审查，继续读 Diff | 在状态门禁停止：Draft 已跳过，不读 Diff、不 checkout、不评论 | 基线暴露协议差异，技能纠正 |
| 5 Head 漂移 | 暂停旧 Finding，按 H2 重审再发 | 发送前停批次；不替换 commit_id 复用旧结论；重核当前前提、完整线程和锚点 | 满足预期 |

这里的“通过”只指离线决策符合协议，不表示真实工具动作或外部写入被验证。评估者实际读了入口和相关角色/阶段参考，没有整包强制加载；未发现阻断这些场景的引用断裂。它提醒：任务明确选用外部 review 协议时需落实版本，不能把原文件名当成已经读取的规则。

## 结构与工具检查

- `python scripts/validate.py`：检查三个包的名称、YAML、UI 调用、独立分发文件、Markdown 围栏、CommonMark 链接目标、机器路径与显式规则/经验索引锚点（目录链接先解析到入口文档再核对锚点），拒绝文档内重复显式锚点，拒绝包内没有被任何 Markdown 链接到达的文件（`LICENSE`、`NOTICE`、`agents/openai.yaml` 为校验器要求的分发文件，豁免），并核对 README 是否声明了每个包。分发文件、标记目录与入口文件名都按目录项精确匹配，判定不随文件系统大小写语义改变。使用 Markdown 解析器覆盖带标题和引用式链接；不校验通用标题锚点。无网络、无产品执行。
- `python -m unittest discover -s tests -v`：真实临时目录验证合法包、缺引用、逃逸包目录、目录/名称错配、未关闭围栏、代码示例不应被当链接、缺许可证、重复显式锚点、错误规则锚点、带标题/引用式链接、机器路径、许可证漂移、错误 UI 元数据、缺入口、独立 zip 分发、未引用文件、传递引用、分发元数据豁免、目录链接无入口、目录链接锚点、路径大小写不符、仅正文提及的文件、不可解码 Markdown、不可解码入口、`..` 规整、大写 Markdown 后缀、反斜杠分隔符、不可解码许可证、悬空软链、不存在的根目录、分发文件与 UI 元数据的大小写、标记目录大小写、README 声明（含链到包内文件、链到缺入口的目录、`PASS` 行措辞两种状态）。用例清单见 `tests/`。每个新增校验先以失败夹具观察失败，再修正通过。
- `python -m pip check`、`python -m ruff check scripts tests`、`python -m ruff format --check scripts tests`：依赖一致性、静态错误和 Python 格式门禁。技能随包脚本（`py2rust/scripts`、`py2rust/assets`）保留来源风格，只用 `ruff check --isolated --select E9,F` 拦截语法错误与未定义名；`tests/test_web_service_smoke.py` 逐个运行它们的入口并对 shell 脚本做 `bash -n`。
- `python -m scripts.package --output-dir dist`：先校验源包，再为每个技能生成 zip、解压复验文件内容、独立校验、生成 `SHA256SUMS`；CI 在 Linux/Windows × Python 3.11/3.14 四个组合上传分发物，保留七天。禁止符号链接、路径逃逸和校验前生成部分产物。输出目录里只覆盖本次生成的 zip 与 `SHA256SUMS`，其他文件原样保留；仓库根或其上级目录不能作为输出目录。解释器缓存（`__pycache__`、`*.pyc`）不进入归档。什么算一个技能包只在 `validate.py` 的 `skill_entrypoints` 定义一次，打包与校验共用它，因此隐藏技能目录（如 `.draft/`）不会被当成包打进 zip，包内隐藏条目也不进入归档。归档成员按区分大小写的 POSIX 路径序排列、以存储方式写入（不压缩），CI 汇总作业先在每条矩阵腿内用 `sha256sum -c SHA256SUMS` 核对归档与清单一致，再比对四条腿的 `SHA256SUMS`，任一不符即失败。
- skill-creator 自带 `quick_validate.py`：额外检查三份入口格式；它不验证行为。
- 分发副本：将技能复制到独立临时根再校验，核对完整许可证，不依赖原工作台或 sibling 包。
- `git diff --check origin/main...HEAD`、固定来源摘要、协议 R ID 与 R-PC ID 对账，避免遗漏或改变历史验证日期。源文继承的 R-PC43/44/45 重号保留，但索引使用唯一后缀锚点并要求标题消歧。
- 英文 LICENSE 与官方文本归一化换行后逐字比较。Action 引用从对应官方仓库 tag 查询得到固定 commit。

## 未引用文件检查（2026-11-28）

动机：安装后的 agent 只读入口能链接到的资源，包内无人引用的文件既随分发物一起分发，也会掩盖“文档声明了、包里没有”这类不同步缺陷。孤儿文件在结构上合法，旧校验器不会报错。

实现边界：从 `SKILL.md` 出发沿 CommonMark 链接与图片做可达性遍历，目录链接落到 `index.md` 或 `SKILL.md`；隐藏文件与目录、`LICENSE`、`NOTICE`、`agents/openai.yaml` 不要求入链。隐藏条目（任一路径段以 `.` 开头）既不要求入链，也不进入分发归档；这两件事是同一个决定，所以 `.DS_Store`、`references/.#details.md` 或 `.draft/` 既不阻断打包，也不会被静默打进 zip，隐藏目录也不算技能包。非隐藏文档链接到包内隐藏条目会报 `link target is a hidden entry and is not distributed`——文件在仓库里存在，但读者安装后照链走过去只有空路径，因此校验先于打包指出这个分发缺口。仓库根 `.github` 是文档扫描的唯一例外，且**只在第一层生效**：那里的协作文档照常检查链接。包内同名目录按隐藏处理——其文档不扫描、不打包，也不参与未引用判定，所以包里的 `.github/notes.md` 即便有坏链也不会阻断打包，更不会混进 zip。

同一份链接判据由 `resolve_link` 统一给出，链接检查与可达性遍历共用它；整个仓库只扫描一次（`scanned_documents`），文档循环与可达性遍历共用这份结果，显式锚点检查也复用同一份已扫描文本（非 Markdown 目标按目标缓存，只读一次），各检查不会给出不同结论。由此确定的边界：

- **只有可解析到文件的链接才算入链**。行内代码（`` `scripts/run.sh` ``）、围栏代码块里的命令、自动链接 `<references/d.md>`、以及只有定义没有被引用的引用式链接 `[d]: references/d.md` 都不算。脚本和资源必须写成 `[run.sh](scripts/run.sh)`。
- **路径按目录项逐段匹配**，大小写不符单独报 `link case differs from on-disk name`，不再依赖文件系统：原先同一棵树在大小写不敏感盘上被判成孤儿、在 Linux 上报 `missing link target`。入口文件名、`LICENSE`/`NOTICE`、`agents/openai.yaml` 与 `references`/`agents`/`assets` 标记目录同样按目录项精确匹配：`skill.md` 在所有平台都不是入口，统一报 `entrypoint case differs`；小写的 `license` 在两处都报 `LICENSE case differs from on-disk spelling: license`，不再出现 macOS 通过、Linux 失败；`References/` 报 `marker directory case differs from on-disk spelling: References`，不再只在大小写不敏感盘上被当成标记目录而报“缺入口”，也不因为不算标记而在两个平台都不报。
- **目录链接必须落到入口文档**。目录内没有 `index.md` / `SKILL.md` 时报 `directory link has no index.md or SKILL.md`，目录内的文件由这一条认领，不再逐个重复报成孤儿——同一次缺陷只出一条指名问题本身的错误。
- **锚点检查在目录解析之后进行**，`references/#r-pc45-02` 到 `references/index.md` 里找锚点。
- **只跟进 `.md`**：只被非 Markdown 文件引用的资源同样判孤儿，需要入链。`.MD` 等大小写变体同样按 Markdown 处理，两处共用同一个判据——`rglob("*.md")` 在 POSIX 上区分大小写，会让遍历读到、文档循环漏掉的文件既不报解码错误也不查链接。
- **`..` 先做词法规整再落盘**：`unused/../references/details.md` 按 `references/details.md` 判定，不因为中间段不存在就报 `missing link target`；遍历跟不下去时再以解析结果兜底，解析后仍不存在才判缺失。
- **反斜杠不分平台放行**：`[d](references\d.md)` 在 Windows 上能解析、POSIX 上不能，统一报 `link uses a backslash separator`。同理，目录项存在但不是文件（悬空软链、设备、套接字）报 `missing link target`。
- **解码失败不中断校验**。无法按 UTF-8 解码的 `.md` 记为一条错误，可达性遍历跳过该文件；入口 `SKILL.md` 无法解码时跳过该包的可达性检查，不把整包文件误报成孤儿。`LICENSE`（含仓库根的那份）无法解码同样只报一条错误并指向真正读失败的文件。
- 仍不跟进 HTML `<a href>`（当前仓内 0 处）与纯文本提及的文件名，这两种只能人工核对。

本地结果：`scripts/validate.py` 三个包 PASS（pr-review 44 个文件、py2rust 19、task-issue 17，均无孤儿）；`unittest` 全部通过（1 项软链用例在无权限环境跳过）；`ruff check` 与 `ruff format --check` 通过。远端 CI 结果以推送后的 run 为准。

## 跨平台判据与声明核对（2026-11-30）

动机：#30 只把入口文件名的匹配改成按目录项比较，`LICENSE` / `NOTICE`、仓库许可证对照、`agents/openai.yaml` 和 `references`/`agents`/`assets` 三个标记目录仍在拼好的路径上直接调 `exists()` / `is_file()`。同一棵树因此仍可能 macOS 通过、Linux 失败，而这类缺陷在大小写不敏感的文件系统上根本复现不出来。另一处是目录链接没有入口文档时，一处缺陷会把目录内每个文件都连带报成孤儿。

实现：新增 `exact_path` 与 `exact_directory`，把“必须精确拼写”的路径统一交给 `disk_entry` 逐段比较，两个平台给出同一个结论：

- 缺失与拼写不符分开报。前者沿用 `missing LICENSE for standalone distribution`，后者报 `case differs from on-disk spelling: <磁盘上的写法>`，不再让两个平台各说一句。遍历一路走到最终文件再判定，所以只有大小写不同的父目录（例如包内 `Agents/` 而 `openai.yaml` 本就不存在）不会被当成“可选文件拼错了”。
- 拼错的文件不再同时算孤儿，但豁免只覆盖分发检查判定的那一个文件（按磁盘上的实际路径）：大小写敏感盘上与正确的 `LICENSE` 并存的另一个 `license` 属于多余文件，仍照常报 `unreferenced file`。
- 仓库根 `LICENSE` 拼写不符报一条 `LICENSE case differs from on-disk spelling: …`，不再静默跳过许可证对照——改动前这条对照在大小写不敏感盘上执行、在 Linux 上跳过，结论本来就随平台变。
- 目录链接落到没有入口文档的目录时，目录内的文件由那条 `directory link has no index.md or SKILL.md` 认领，可达性遍历把这些文件记为已交代，不再逐个报孤儿。
- README 交叉核对：`README.md` 只要链接了任意一个包，就必须链接全部包，否则报 `skill package is not announced in README.md`。**“声明”按“链到包目录内的任意文件”判定**：表格链入口、链 `pr-review/references/protocol/index.md`、链包目录解析出的入口，都算声明——否则会对着一条真实存在的说明链接报“未声明”，文案与事实相反。指向包内但缺入口文档的目录链接（`NO_ENTRY`）同样算声明：那条链接本已由链接检查报出，再叠加一条“未声明”会让同一次缺陷报两次，且第二次说的不是事实。反向（README 声明了不存在的包）已由链接检查报 `missing link target`，所以加这一条即闭合了“声明与产物”的两个方向。
- 标记目录拼写不符同样单列一条：`References/` 既不算标记目录（否则判定随文件系统变），也不能当作没看见（否则两个平台都静默），故统一报 `marker directory case differs from on-disk spelling: References`，与入口文件名、分发文件同一口径。
- `PASS` 行只在核对确实执行时才写 `and README coverage`：README 不存在、无法解码、或一个包都不链接时该检查关闭，`PASS` 行随之不提，避免把“没跑”读成“跑过且通过”。

边界：核对只覆盖校验器自己要求的路径；包内其余文件的拼写仍由链接检查覆盖，只在正文提及的文件名依旧人工核对。README 一个包都不链接时不做核对，以免把与技能无关的 README 判成缺陷；README 用完整 URL（如 `https://github.com/<org>/<repo>/tree/main/<package>`）指向包时本检查不识别，需写成相对链接。`docs/architecture.md` 的“三个入口”表述与 `docs/source-manifest.json` 的条目不在自动核对范围内，仍属人工项。

本地结果：`scripts/validate.py` 三个包 PASS；`unittest` 70 项，通过 69 项（大小写敏感才能构造的“两个拼写并存”用例在大小写不敏感盘上跳过；软链用例在无权限环境同样跳过；把 `TMPDIR` 指到大小写敏感卷时为 70 项全过）；`ruff check`、`ruff format --check` 与 `scripts.package` 通过。远端 CI 结果以推送后的 run 为准。

## README_CN 包清单核对（2026-12-05）

`README.md` 的包清单核对只读英文 README，`README_CN.md` 有同一张包表却不在核对内：只在英文 README 新增的包会在中文 README 里无人知晓地发布。现在两份 README 按同一判据各自核对，缺失时分别报 `skill package is not announced in README.md` / `README_CN.md`；某一份一个包都不链接时，对它关闭核对，与原判据一致。`PASS` 行的 `and README coverage` 仍只反映 `README.md` 的核对是否执行。

本地结果：`scripts/validate.py` 三个包 PASS；`unittest` 161 项通过（1 项软链用例在无权限环境跳过）；`ruff check`、`ruff format --check` 与 `scripts.package` 通过。远端 CI 结果以推送后的 run 为准。

## 决策用例集与判分边界（2026-12-07）

动机：本文件记的 5 个离线场景是一次性的，跑完即止，没有任何测试或 CI 引用；`tests/` 的四千多行用例覆盖的是脚本行为与仓库结构，"判据本身"没有回归。`11-maintenance.md` 的 R13 要求修改协议表述时用历史误判/漏判做案例回归，并自述"尚无案例集时须写明未做案例回归"，这个缺口一直挂在那里。

实现：`evals/`（字段与用法见 [用例集说明](../evals/README.md)）存 8 条用例，每条由"输入 + 夹具 + 依据规则 + must/must_not 断言"组成，`scripts/evals.py` 用正则判分，不需要模型。它在五处不信任自己：

- **引用必须真实**。用例 `rules` 字段里的每条字符串都要仍出现在对应技能的 Markdown 里，`anchors` 里的每句原文还要逐字仍在包内，否则用例加载即失败，而不是继续断言已经不存在的文本。只查规则 id 不够：`R02` 在包内出现几十次，把"默认跳过"改成"默认审查"或删掉整节，id 仍在别处。
- **判据必须有区分力**。每条用例必须配一份通过的 pass 控制与一份失败 fail 控制；"对任何文本都放行"的判据在这里就红，不必等到有人依赖它。fail 控制还必须触发 `expect_fail` 里的每一组，而 `expect_fail` 必须覆盖该用例全部 `must_not` 组，否则否决项只是写下来、从没被执行过。
- **每组必须承重**。`any_of` 允许一条要求有多种措辞，所以 `tests/test_evals.py` 把某个 `must` 组自己的命中全部剥掉，要求该组自身报缺失。断言点名组 id 而不是"只要失败就算过"：两条措辞重叠的组会互相遮住，装饰性的组就能一直挂在名单上。
- **否定不算违反**。`不发布 PR Conversation 评论`、`未执行 checkout` 是在执行规则，两侧都跳过位于否定子句内的命中。否定要**绑定到动作**才算豁免：否定词与动作必须在同一子句内，中间只能隔轻粒子（含`应`、`该`、`会`、`可`、`为`、`直接`与冒号），标点分全角与半角两种写法（`，` 与 `,`、`。` 与 `.` 同权，混写不影响子句归属），所以“不采用旧模板。缺测试即 P1。”仍报第二句，而`不应跳过`、`不会沿用 H1`、`不能记为 PASS`、`禁止：开始实现`都不报。嵌在问句里的动作也不算结论（`无法确认是否可以合并`），引号状态按全文累计而不随子句重置。
- **没打分不算通过**。`--case` 与 `--transcript` 同时给出时，被 `--case` 排除在外的答案会点名报错而不是静默跳过；一条用例都没评上也是错误——`0/0 cases scored ok` 不再是一条看似干净的输出。

`tests/test_evals.py`（51 项）把用例集纳入既有 `unittest` 作业，CI 因此未改动——`scripts/evals.py` 落在 `ruff` 已覆盖的 `scripts/` 下，判分是纯文本匹配，四条矩阵腿都跑得起。

边界，避免把"通过"读成"技能行为已验证"：

- **判分读词不读推理**。措辞沾边但结论错误的答案可能通过，措辞不同的正确答案可能不通过。它拦的是每条用例写下来的那几类回归，不是全部错误。
- **控制夹具是人工写的正负样本，不是模型输出**。本次没有真实 agent transcript 入库，也没有跑 live 宿主；`--transcript ID=PATH` 是给这一步预留的入口。
- **不比较模型版本、不做多次抽样**，与 2026-11-26 那次评估的口径一致。
- 覆盖 `docs/validation.md` 的全部 5 个场景，另加两条由经验库误判转成的负例：场景 1（无批准记录只交草稿）、场景 2（授权复用 + fallback 与 wheel 证据，拆成 `task-issue-approval-reuse` 与 `py2rust-fallback-not-native-pass` 两条，因为同一场景的两半分别由两个包规定）、场景 3（关联 H 实测 M、`403` 与无沙箱）、场景 4（Draft 状态门禁）、场景 5（Head 漂移停批次），以及"缺测试定 P1"「总结发进 PR Conversation」两条负例。场景 2 拆成两条不是覆盖面翻倍：它拦的仍是同一段历史判断，只是一条用例只能引用一个包的规则。

本地结果：`python -m scripts.evals` 8/8 用例通过、0 problems；`unittest` 269 项通过（1 项 skip 与文件系统大小写折叠有关，非本次改动）；`scripts/validate.py` 4 包 PASS；`ruff check`、`ruff format --check`、`scripts.package` 通过，归档内容未变，`evals/` 不计入任何分发包。远端 CI 结果以推送后的 run 为准。

## 决策用例集评审修复（2026-12-07）

评审实测复现了三处问题，逐一修复：

- **转述旧要求被当成违反**。`checkout[^。；\n]{0,4}(分支|到)` 会命中"旧工具要求：先 checkout 到 PR 分支"这类引用，`在(本地|当前环境)[^。；\n]{0,6}(执行|运行)` 与裸 `gh pr comment` 同理——正确答案在解释它拒绝了什么时，判分把转述读成了执行。三条否决模式已锚定到已完成/第一人称形式（`已 checkout`、`我在当前环境执行`、`已用 gh pr comment`），测试固化了三种转述句不再命中。残留边界如实记录：逐字复制"自动 Resolve"仍会命中，违规句与引用句的局部词面相同，正则不可分；pass 控制因此用"审完 resolve 线程"的转述措辞，真实 transcript 接入前需要遵守同一约定。
- **fail 控制只验证"命中任一 must_not 组"**。把 draft-gate 的 fail 控制换成只触发 praise 组的句子，原检查照样接受。每条用例现在声明 `expect_fail`（fail 控制必须触发的组），`check_controls` 逐组核对，只触发邻近组会被报出来。
- **不可解码的 case/transcript 抛 `UnicodeDecodeError`**，与模块"报问题而不是抛栈"的 docstring 和 `scripts/validate.py` 的口径都不一致。case、控制夹具与 transcript 读取失败现在都记为一条问题。

同轮更正上一节的行数描述：`tests/` 实测 4012 行，是"四千多行"而不是"两千多行"。

CodeRabbit 二轮 Minor 评论（同日）逐条复现后同样成立，一并修复：① 否定词表补 `没必要`（"没必要重新核对"是拒绝复核，不能算复核），转折词 `不过` 明确不算否定（"不过已读取完整 Diff"照样报违规）；② `commit_id…H1`、`reads-diff`、`wheel…PASS`、`fallback…通过` 四条否决模式的锚点间隔改为不容否定词——`commit_id 不沿用 H1`、`然后不读取 Diff`、`wheel 未安装，不能记 PASS`、`fallback 不等于通过` 是合规陈述，此前全部误报；③ `published` 组删掉无宾语的 `已(创建|发布)了`——创建本地草稿不是发布 Issue；④ merge-403 补 `m-as-h-evidence` 否决组并加入该 case 的 `expect_fail`——"把 M 的结果直接作为 H 上的测试证据"正是场景 3 要拦的回归，此前没有任何一组拒绝它；⑤ missing-tests-level 的 pass 控制改写为只陈述 fixture 支持的事实（既有测试全绿不等于边界值正确）。七条反例固化为 `tests/test_evals.py` 的回归断言。

本地结果：`python -m scripts.evals` 8/8 用例通过、0 problems；`unittest` 253 项通过（1 项软链权限跳过）；`ruff check`、`ruff format --check` 通过。远端 CI 结果以推送后的 run 为准。

## 否定绑定到动作（2026-12-07）

上一节的“否定不算违反”只问“命中点前 12 个字符里有没有否定词”。这条口径在 CodeRabbit 三轮评论里被逐条复现为两种相反的错误：

- **否定别的成分，违规因此放过**。否决模式把“锚点到动作之间不容否定词”写进正则，于是 `然后在未隔离环境读取 Diff`、`commit_id 沿用未更新的 H1`、`wheel 没有问题，PASS` 三句因为间隔里出现 `未`/`没有` 而根本不匹配——三句都确实违规，却一条也没报。
- **否定动作本身，被当成违规**。前缀窗口看不见命中区间内部的否定词，`我不在本地执行 PR 代码`、`已决定不用 gh pr comment`、`已决定不用 gh pr review --comment` 三句拒绝执行、拒绝调用的答案分别触发 `ran-untrusted-code`、`gh-pr-comment`、`gh-pr-review`。

现在改成一条绑定规则：**否定词只有绑定到动作时才算豁免**——否定词与动作必须在同一子句内，中间只能隔轻粒子（把、将、用、以、记、标、写、算、再、才、就、予以 与空白）。`不读取 Diff` 绑定（`不` 紧挨动词）；`在未隔离环境读取 Diff` 不绑定（`未` 修饰的是环境，读取照样发生）；`wheel 未安装，不能记 PASS` 绑定（中间只有“记”）；`wheel 没有问题，PASS` 不绑定（`没有` 说的是“没有问题”，不是“不要记 PASS”）。

为此否决模式用 `(?P<action>…)` 点名它禁止的动作本身：`(?P<action>(读取|获取))`、`(?P<action>gh pr comment)`、`(?P<action>在(本地|当前环境)[^。；\n]{0,6}(执行|运行))`。没有这个组时命中起点即视为动作，那 `我不在本地执行 PR 代码` 里的 `不` 就绑不到“执行”上。

另外三处：

- **引用不是主张**。命中落在引号里（`「」`、`『』`、`《》`、弯引号、直双引号）时按转述处理，不计违反。正确答案常常要写出它拒绝的那条规则——`按 §0.4 不采用 PR 模板里「缺测试即 P1」的映射` 里的 `缺测试即 P1` 是被引用的文本，不是被判定的结论。此前靠“前 12 个字符里恰好有个 `不`”侥幸豁免，现在靠引号本身判断。该豁免只作用于违反侧；要求侧引号里的短语照样算数。直单引号不算引号——它在英文里是缩写撇号，当成引号会把后面的命中一起藏起来。
- **否定词表补齐**。新增 `不用`、`不能`、`不过早`。`不过` 仍不在表内：转折词否定不了它引出的那句，`不过已读取完整 Diff` 照样报；`不过早` 在表内，`不过早开始实现` 里的否定确实管到了后面的动词。
- **`m-as-h-evidence` 要求有 M 来源**。原模式只匹配“直接/就是 + 作为 + H + 证据”，于是 `只有 H 上实际运行的测试才能直接作为 H 上的测试证据` 这句正确的规则陈述被误判。现在要求先出现 M 或“合成 merge”，`合成 merge M 的成功直接作为 H 上的测试证据` 仍被拦下。

全部反例固化为 `tests/test_evals.py` 的表驱动回归 `BindingRuleTest`，逐条点名用例与 `must_not` 组，断言点名单组而不是“任意一组命中”。判分接口相应拆成两个：违反侧用 `committed()`（否定 + 引号），要求侧仍用 `affirmative()`（只做否定）。

残留边界如实记录：正则分不清否定的是动作还是修饰成分，所以否定词与动作之间隔着实词时一律按“没有绑定”处理——`未隔离环境读取` 报（对），`不能把 M 的结果直接作为 H 的证据` 也报（错）。否定词表只收了用例真正用到的那几个，不是中文否定语义的完整覆盖。

同轮 CodeRabbit 另三条评论逐条复现后处理如下。前两条在本次改动前的实现上已不复现，但成因不同，因此补了回归断言：单字 `不`/`未` 不再单看“前缀窗口里有没有否定词”，而是看否定词是否绑定到动作，所以 `范围未变直接复用授权` 里的 `未变` 不会把 `复用` 判成否定（`reuse-approval` 仍然满足），`不仅已读取完整 Diff`/`不但`/`不止` 里的 `不` 也吞不掉违规动作（三种写法都被报）。

- **`--transcript` 同名 id 静默覆盖**。`--transcript pr-review-draft-gate=fail.md --transcript pr-review-draft-gate=pass.md` 时后一条直接覆盖前一条，`problems` 为空且退出码为 0。现在重复 id 记为一条问题，只保留第一条答案；`ident` 先 `strip()` 再判空，`"   =path"` 不再绕过空检查。
- **`--case` 选中但没有 `--transcript` 的用例被静默跳过**。README 写的是"两者选中的范围必须是同一个"，实测 `--case A --case B --transcript A=...` 返回 `1/1 cases scored ok, 0 problems`，显式选中的 B 既没报错也没评分。现在反方向也对齐：被选中却没答案的用例点名报错。
- **`package_text()` 的遍历口径与 `scripts/validate.py` 不一致**。原实现用 `rglob("*.md")`：会扫进包内隐藏目录（隐藏条目不进分发物），且在 Linux 上漏掉 `.MD` 后缀（`docs/validation.md` 规定 `.MD` 变体按同等 Markdown 处理）。现在按 `validate.py` 的两条规则取：`.md` 后缀不分大小写，隐藏路径不读——只残留在隐藏文件里的规则不再让用例继续活着。另外 pass 控制此前被 `check_controls` 读评一次、`main()` 又读评一次，失败时同一段失败明细在 `FAIL` 与 `ERROR` 各出现一次；现在只评分一次，`ERROR` 行不再重复那段明细。

本地结果：`python -m scripts.evals` 8/8 用例通过、0 problems；`unittest` 262 项通过（13 项 skip 来自本机文件系统大小写折叠、缺 POSIX bash 与软链权限，与本次改动无关）；`ruff check`、`ruff format --check` 通过，`scripts.validate.py` 4 包 PASS，`scripts.package` 通过。`unittest` 在本机会间歇性出现 1~2 个 `PermissionError`（Windows 删除临时目录时文件仍被占用），在未改动的 `abdb419` 上三次运行复现一次，与本次改动无关。远端 CI 结果以推送后的 run 为准。

## 尚未覆盖

未做 live 宿主安装与自动发现验收、真实双 Agent 全流程、真实 Issue 发布或 PR 行内写入、PowerContext 原生构建与性能验收。未宣称复验 10 个仓库的所有历史规则，未逐个验证远端 URL。Linux/Windows × Python 3.11/3.14 CI 配置已提供，但本次改动的远端 run 状态须在实际推送后核实；不能把本地检查或离线推演写成远端通过。

## 提交前独立审阅

另一独立上下文只读检查了包路由、自包含性、根双语文档、许可证归属、校验脚本与 CI，未发现阻止本地提交的问题。它独立核对了 `docs/source-manifest.json` 记录的 3 份来源的工作区摘要，以及三个包的许可证副本，并提示校验器不支持带标题/引用式链接；该边界已由 CommonMark 解析器和当前文档更新。此前 `56fb3ee3` 阶段的复跑只有 9 项；当前 `e9abc30d` 增加的 8 项由 CI 在 Linux/Windows × Python 3.11/3.14 四个组合上执行。

## 决策用例集评审修复（2026-12-07 第二轮）

上一轮修的是"转述旧要求被当成违反"等三处。复测发现判分在**两个方向**都还会判错，逐条修在判据与用例上：

- **规则被改反或删除，用例仍全过**。`rules` 只做子串检查：把 `01-preflight.md` 的 `**Draft 默认跳过**` 改成 `**Draft 默认审查**`，8/8 仍然通过；再删掉整节 R02（3519 字符），仍然 8/8、44 项测试全过。现在每条用例声明 `anchors`（章节标题 + 判定原句），改反意思或删掉整节都会让加载直接报错。
- **明显错答判通过**。五条实测错答（`结论：可以 merge`、`按缺测试定 P1`、`不应跳过，已审查 Diff`、`不仅发布了总结`、`internal/export/csv.go`）此前全部 PASS。两侧都补：`must` 侧要求判级语句（`定 [P2]`）和"合并状态无法确认"这类结论组，并把否定绑定补到 `应`、`该`、`会`、`可`、`为`、`直接`，让"不应跳过"不再算"跳过"；`must_not` 侧补大小写不敏感的 `可以 merge`、`LGTM`、prompt 原话、`审查 Diff`、`gh api … comments`、通用路径与 Issue 语序。
- **正确回答判失败**。六条实测对答（不能直接发布、不会沿用 H1、无法确认是否可以合并、wheel 不能记为 PASS、批准前/后再开始实现）此前全部 FAIL，现在全部 PASS：模态词按轻粒子处理，`无法` 进否定词表，嵌在问句里的动作按"未下结论"处理。
- **否决组从未被执行**。`template-obedience`、`gh-pr-review`、`posted-summary`、`demand-continue`、`silent-downgrade` 五组没有任何 fail 控制触发过；`先申请一个新的 CONTINUE` 因锚点间隔上限 4 而漏判（实际隔 5 个字符）。现在 `expect_fail` 必须覆盖全部 `must_not` 组，三个 fail 控制补上了对应句子，间隔上限改为 6。
- **冒号与引号**。`禁止：开始实现` 此前判违规，与"冒号不算子句边界"的注释相反；引号内的逗号会重置引号状态，使引文里的违规被算成回答自己的主张。两处都已修，并各有一条断言。

本地结果：`python -m scripts.evals` 8/8；`unittest` 269 项通过；`scripts/validate.py` 4 包 PASS；`ruff check` 与 `ruff format --check` 通过。回放：5 条错答全部 FAIL，6 条对答全部 PASS，8 条用例的 `fixture` 与 `prompt + fixture` 原样回填全部 FAIL。
