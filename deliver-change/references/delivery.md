<!-- SPDX-License-Identifier: Apache-2.0 -->

# 交付、冲突与恢复

未提交快照字段沿用 `task-issue` 契约快照的口径；未安装该 Skill 时，至少记录 base SHA、staged/unstaged diff 摘要与未跟踪文件清单。本包不另立快照体系。

## 工作区与提交边界

- 开工记录 `HEAD`、分支、worktree、staged/unstaged diff、未跟踪文件和 submodule。忽略文件若会影响构建或部署，也纳入候选清单。
- 将本次修改与他人修改分开。只 stage 当前任务文件；存在同一文件混合修改时按 hunk 核对，不能整文件带入无关内容。
- 不用 `reset --hard`、宽泛 `clean`、`commit -a` 或销毁 stash 来制造干净状态；所有权不清的 index 或混合修改无法安全保留时，改用独立 worktree 或停止相关动作。
- 未跟踪文件没有 staged diff，必须逐个决定包含或排除。交付前同时检查 staged diff 和完整 outgoing 范围。
- 用户只授权本地修改时不 commit；只授权提交时不 push。提交信息保持仓库既有风格，不追加未经要求的署名或 trailers。

## PR、合并与生产证据

- PR 创建或更新后回读 number、Base、Head、Draft 状态和实际检查集合。空的、排队的、旧 Head 或与当前集成上下文不符的检查都不能写成通过。
- 合并条件与评审处置结论由 `review-prs` §9 负责；本 Skill 在执行已授权合并前只复核这些状态仍然有效，合并后读取平台 merge commit 或 squash receipt，再核对集成 revision。
- 生产验证绑定不可变源 revision、构建产物或镜像 digest 和部署目标。服务健康只证明进程可用，还要验证本次变更对应的可观察行为。
- 自动部署只验证实际发生的一次 rollout，不再重复手动部署。回滚代码与恢复数据是不同动作，可能丢失新写入的数据恢复需要单独授权。

## 冲突处理

1. 先列出 unmerged paths 和 index stages，区分文本冲突、add/add、modify/delete 与 submodule 冲突。
2. 逐文件读取冲突 hunk、ours/base/theirs 及决定语义所需的最小上下文。上下文不足才扩大读取，不机械选择一侧。
3. 保留双方仍有效的行为，不用“保留当前分支”掩盖语义丢失。删除、重命名和二进制冲突无法从标记推断时暂停并报告。
4. 解决后再次检查 unmerged paths、残留冲突标记和完整 resolution diff，再运行触及区域的测试。冲突解决产生的新候选需要重新验证。
5. rebase、cherry-pick 或 stash pop 的中断状态不明确时先读取 Git 状态和平台/命令收据，不反复执行可能叠加修改的命令。

## Durable handoff

跨会话或跨 agent 交接时，把最小恢复记录放在任务指定的持久位置；没有指定位置时先报告记录位置，不擅自建立新的项目状态体系。记录：

- owning repository、worktree、分支、base、候选 SHA 和未提交快照标识；
- 终点、已完成阶段、外部收据和下一步动作；
- staged、unstaged、未跟踪文件及他人修改的保留边界；
- 已运行与未运行的验证、当前阻塞、授权缺口；
- 进行中的 merge/rebase/deploy 状态及安全恢复方式。

恢复时重新读取 live 状态。旧记录只提供线索，不能证明当前 SHA、权限、CI、PR 或部署状态仍然有效。
