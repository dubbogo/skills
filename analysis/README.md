<!-- SPDX-License-Identifier: Apache-2.0 -->

# 分析笔记

本目录是内部研究笔记，不是技能包的一部分，也不参与技能分发。当前内容包含两类材料：对 [google/anneal](https://github.com/google/anneal) 的第三方项目分析，以及在 `py2rust` → `x2rust` 演进过程中吸收其方法论时的评估；对维护者指定的本地外部工作流仓库快照 `b2f1647f3` 的方法吸收性评估。

正式结论与来源边界见 [docs/provenance.md](../docs/provenance.md)。这些笔记保留原始分析过程与证据链，不作为对外承诺。

## 分析对象

- 仓库：<https://github.com/google/anneal>
- 本地快照 commit：`fa98762460690f7f73f59539f0b3488c94dcabbe`（2026-12-12 squash 单提交，PR #1037）
- 历史镜像：`tgai521/anneal`，1147 提交；该镜像当前不可访问，依赖它的 commit 级结论在各文件顶部的声明中已注明可复核性边界
- 维护者指定的本地外部工作流仓库：快照 `b2f1647f3`；按仓库匿名化约定记录来源方法与快照标识，不记录仓库身份

## 文件说明

| 文件 | 说明 |
|---|---|
| `anneal_py2rust合并评估.md` | anneal 方法论可合并进 py2rust/x2rust 的评估 |
| `external_method_adoption_2026-12-16.md` | 外部 agent 工作流近期改进中方法层能力的可吸收性与边界评估 |
| `审查报告_anneal分析文档_2026-12-14.md` | 对本目录其余分析报告的审查与状态追踪 |
| 其余 7 篇 | 按角度拆分的 anneal 项目分析 |

`_prev_2026-12-12/` 是已被当前版本取代的早期草稿，已删除；历史版本可通过 Git 历史查看。
