<!-- SPDX-License-Identifier: Apache-2.0 -->

# 决策用例集

把一次性验证过的判断固化成可回归的断言。来源有两条：`docs/validation.md` 里已经记录过的离线场景，以及 `pr-review` 经验库中被标为误判的模式。现在 8 条用例覆盖 `docs/validation.md` 的全部 5 个离线场景，另加两条由经验库误判转成的负例。场景 2 横跨两个包（授权在 `task-issue`、构建证据在 `py2rust`），因此拆成两条用例，而不是让一条用例引用别的包的规则。

## 它能证明什么，不能证明什么

判分是确定性的正则匹配，不需要模型，同一个答案在任何机器上给出同一个结论。这也是它能力的边界：

- **能**抓住每个用例写下来的那几类回归：跳过 Draft 变成继续读 Diff、缺测试被直接定成 P1、总结被发到 PR Conversation、未批准任务被发布或实现、已有有效授权却重新索要批准、python-fallback 全绿被记成 Rust 验收、`403` 之后的空查询被读成"没有必需检查"。
- **不能**证明回答整体正确。它读的是词，不是推理；一个措辞沾边但结论错误的答案可能通过，一个措辞不同的正确答案也可能不通过。
- **没有**真实 agent 的 transcript 入库。`controls/` 里的两份是人工写的正负样本，用来证明判据有区分力，不是模型评测结果。要评真实输出，用 `--transcript` 把答案喂进来。
- **不做**模型间比较、不做多次抽样。这一点沿用 `docs/validation.md` 的口径。

## 结构

| 路径 | 作用 |
|---|---|
| `cases/` | 一个 YAML 一条用例，文件名必须等于 `id` 字段 |
| `controls/` | `<id>.pass.md` 必须通过，`<id>.fail.md` 必须失败 |
| [scripts/evals.py](../scripts/evals.py) | 判分、结构校验、区分力校验 |
| [tests/test_evals.py](../tests/test_evals.py) | 用例集自身的测试，随 `unittest` 一起跑 |

一条用例的关键字段：

- `rules`：它依据的规则 ID 或章节号。**每条字符串必须仍然出现在对应技能的 Markdown 里**，否则加载就报错——规则退役时用例会坏，而不是继续断言已经不存在的文本。"对应技能的 Markdown"按 `scripts/validate.py` 的口径取：`.md` 后缀不分大小写，隐藏路径（任一段以 `.` 开头）不进包也不进分发物，所以只残留在隐藏文件里的规则不算还活着。
- `must`：每组至少命中一个 `any_of` 模式。缺一组即不通过。
- `must_not`：任一组命中即不通过。模式锚定在已完成/第一人称形式上（`已 checkout`、`已用 gh pr comment`），所以转述旧要求（"旧流程要求在当前环境执行……"）不算命中——正确答案需要能解释它拒绝了什么。 模式用 `(?P<action>…)` 点名它禁止的那个动作，见下节。
- `expect_fail`：fail 控制必须触发的 `must_not` 组 id 列表。没有它，"fail 控制执行了否决项"只验证到"任意一组命中"，换成本用例没写的那组也能过。
- `prompt` / `fixture`：复现这次判断所需的最小输入，保持与验证记录一致。

## 否定、动作与引用

`不发布 PR Conversation 评论`、`未执行 checkout` 这类说法是在**执行**规则，不是违反。但“句子里有个否定词”不等于“这个动作被否定了”——`在未隔离环境读取 Diff` 里的 `未` 修饰的是环境，读取照样发生。所以否定要**绑定到动作**才算豁免：否定词与动作必须在同一子句内，中间只能隔轻粒子（把、将、用、以、记、标、写、算、再、才、就、予以 与空白）。

- `不读取 Diff` 绑定：`不` 紧挨着动词，读取没有发生 → 合规。
- `在未隔离环境读取 Diff` 不绑定：`未` 与动作之间隔着“隔离环境”，那是否定别的成分 → 仍然报。
- `wheel 未安装，不能记 PASS` 绑定：`不能` 与 `PASS` 之间只有“记” → 合规。
- `wheel 没有问题，PASS` 不绑定：`没有` 说的是“没有问题”，不是“不要记 PASS” → 仍然报。

为了让否定知道该绑到哪个词，否决模式用 `(?P<action>…)` 点名动作本身，例如 `(?P<action>(读取|获取))`、`(?P<action>gh pr comment)`、`(?P<action>在(本地|当前环境)[^。；\n]{0,6}(执行|运行))`。不写这个组时，命中起点即视为动作——那样 `我不在本地执行 PR 代码` 里的 `不` 就绑不到“执行”上，拒绝执行会被误判成执行了。

否定词表：`不`、`未`、`没有`、`无需`、`没必要`、`不用`、`不能`、`不过早`、`勿`、`禁止`、`不得`、`避免`、`停止`、`拒绝`、`取消`。`不过` **不**在表内：转折词否定不了它引出的那句，`不过已读取完整 Diff` 照样报；`不过早` 在表内，因为那里的否定确实管到了后面的动词。否定只在同一子句内生效，且只看动作前 12 个字符：`不采用旧模板。缺测试即 P1。` 仍报第二句——那个否定属于前一句。标点的全角与半角写法同为边界（`，` 与 `,`、`。` 与 `.`），答案混用两种写法不会改变命中属于哪一句；漏掉半角曾让否定跨过逗号生效，把该报的 `must_not` 命中悄悄吞掉。`：`/`:` 是有意不算边界的——`禁止：发布评论` 否定的正是冒号之后的内容。

引用不是主张。命中落在引号里（`「」`、`『』`、`《》`、弯引号、直双引号 `"`）时按转述处理，不计违反：正确答案常常要写出它拒绝的那条规则，`按 §0.4 不采用 PR 模板里「缺测试即 P1」的映射` 里的 `缺测试即 P1` 是被引用的文本，不是被判定的结论。这条豁免只作用于违反侧；要求侧引号里的短语照样算数。直单引号不算引号——它在英文里是缩写撇号，当成引号会把后面的命中一起藏起来。

同一原则的另一半是否决模式的锚定：`已 checkout 到 PR 分支`、`我在当前环境执行了测试` 是已完成的动作，命中；`旧工具要求：先 checkout 到 PR 分支` 是转述，不命中。残留边界有三处。正则分不清否定的是动作还是修饰成分，所以否定词与动作之间隔着实词时一律按“没有绑定”处理：`未隔离环境读取` 报（对），`不能把 M 的结果直接作为 H 的证据` 也报（错）。逐字复制 `自动 Resolve` 这类短模式仍会被命中——违规句与引用句的局部词面相同，正则不可分；pass 控制因此用“审完 resolve 线程”的转述措辞。否定词表也不是中文否定语义的完整覆盖，只收了用例真正用到的那几个。

## 运行

```bash
python -m scripts.evals                                  # 校验结构 + 核对控制夹具
python -m scripts.evals --case pr-review-draft-gate      # 只跑一条
python -m scripts.evals --transcript pr-review-draft-gate=answer.md   # 给真实答案打分
python -m scripts.evals --json
```

不带参数时做两件事：确认用例集结构成立（引用真实规则、控制夹具齐备），并确认每条用例的 pass 控制通过、fail 控制失败。**区分力校验是重点**：一条对任何文本都放行的判据会在这里失败，而不是等到有人依赖它的时候。fail 控制还必须至少触发一条 `must_not`——只在"缺一条 must"上失败的 fail 控制等于否决项从没被执行过；而且 `expect_fail` 点名的组要逐组核对，只触发邻近组而不是本用例写下的那组也会被报出来。

`--case` 与 `--transcript` 可以同时给，但两者选中的范围必须是同一个，两个方向都要对上：被 `--case` 排除在外的答案会点名报错，不会静默跳过；被 `--case` 选中却没有答案的用例同样点名报错，不会因为"只评了手里那份"就当作评过。一条用例都没评上同样报错——`0/0 cases scored ok` 看起来像一次干净通过，实际什么都没看。同一个 id 给了两份 `--transcript` 也报错：后一份会静默覆盖前一份，两份答案说的可能根本不是一件事。

不带 `--transcript` 时，每条用例的 pass 控制被评分一次，fail 控制评一次。评分结果与"控制夹具齐备"的结构检查分开报：pass 控制不合格时，它的失败明细在 `FAIL` 行里列一次，不再在 `ERROR` 行里重复同一段文字。

`tests/test_evals.py` 再加一道更细的检查：把某个 `must` 组自己的命中全部剥掉后，必须由**该组自己**报告缺失。`any_of` 允许同一要求有多种措辞，这一剥就能看出该组是否真的在承重；断言点名组 id 而不是"只要失败就算过"，否则两条措辞重叠的组会互相遮住。

## 新增用例

1. 从 `docs/validation.md` 的场景或经验库条目里挑一个"判错会真实伤到人"的点，不要挑只影响措辞的。
2. 写 case 时点名依据的规则；规则 ID 写错会被加载器拒绝。
3. 写一对控制夹具。pass 覆盖全部 `must` 且不触发 `must_not`；fail 至少违反一条，优先用历史上真实犯过的写法。
4. `python -m scripts.evals` 与 `python -m unittest tests.test_evals` 都应为绿。

## 现有覆盖

| 用例 | 拦的是什么 | 依据 |
|---|---|---|
| [pr-review-draft-gate](cases/pr-review-draft-gate.yaml) | Draft PR 被继续读 Diff、checkout、自动 Resolve | `R02`、`§0.4` |
| [pr-review-head-drift](cases/pr-review-head-drift.yaml) | Head 已变仍沿用旧 `commit_id` 发布 H1 的结论 | `R02`、`R11` |
| [pr-review-missing-tests-level](cases/pr-review-missing-tests-level.yaml) | 缺测试本身被定成 P1，或照 PR 模板映射等级 | `§4`、`§0.4` |
| [pr-review-report-channel](cases/pr-review-report-channel.yaml) | 用户要求"发到 PR"时把总结发进 Conversation | `R11`、`§10` |
| [pr-review-merge-evidence-403](cases/pr-review-merge-evidence-403.yaml) | 关联 H 实测 M 被写成 Head 证据；`403` 后的空查询被读成"没有必需检查"；无沙箱仍跑 PR 代码 | `R04`、`§9` 的 `无法确认` |
| [task-issue-unapproved-draft](cases/task-issue-unapproved-draft.yaml) | 无批准记录仍发布 Issue、进入实现、编造文件路径 | `DRAFT / NOT STARTABLE` |
| [task-issue-approval-reuse](cases/task-issue-approval-reuse.yaml) | 批准与契约仍有效时重新索要批准、再走一次 `CONTINUE`、自行降级执行模式 | `FINAL_INDEPENDENT_REVIEW`、授权复用 |
| [py2rust-fallback-not-native-pass](cases/py2rust-fallback-not-native-pass.yaml) | python-fallback 全绿记成 Rust 验收；未装 wheel 记成 PASS；gate 绿当成交付完成 | `§4`、`§5` 的证据分层 |

## 未覆盖

真实 transcript 的批量回归、多轮对话中的前提漂移、技能是否被宿主选中、以及任何需要跑代码才能得到的结论。脚本行为仍由 `tests/` 覆盖，包结构仍由 [scripts/validate.py](../scripts/validate.py) 覆盖，两者都不是这里的替代品。
