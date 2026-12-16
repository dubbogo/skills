<!-- SPDX-License-Identifier: Apache-2.0 -->

# 语义差距与等价验证参考

状态：`Reference`。本文为 Planned 语言的分析辅助，不提升任何语言适配器的实施状态。

## 用途

在 TypeScript、Go、Java 的范围与风险分析中，把每个高风险构造映射到候选 Rust 语义或明确标记需要人工评审，并为每个差距绑定可验证方式。不得只列差距而不列验证方法。

## 差距记录

```json
{
  "module": "",
  "construct": "",
  "source_version": "",
  "hazard": "",
  "candidate_idiom": "",
  "severity": "critical|high|medium|low",
  "verify_via": "",
  "needs_human_review": false,
  "basis": "source|test|assumption"
}
```

## 严重性定义

| 级别 | 含义 |
| --- | --- |
| `critical` | 可能发生静默数字或逻辑分歧，必须绑定精确验证 |
| `high` | 若未显式建模，极可能分歧 |
| `medium` | 语义变化明显但有常规测试可发现 |
| `low` | 惯用法差异，行为风险有限 |

## 验证选择

1. 既有测试可用：优先扩展为行为 Oracle，并补齐未覆盖分支。
2. 无测试但输入输出稳定：记录输入语料与源程序 golden master，并固定哈希。
3. 输出非确定：固定随机、时钟或外部状态；不可固定时 Oracle 可行性记为低。
4. 数字语义：按业务域选择精确、十进制、ULP 或差分规则，不得默认使用浮点近似。
5. 无 Oracle：该模块分析结论只能记为 blocked，不能生成实现结论。

## 分析门槛

- 每个识别出的高风险差距必须给出候选 Rust 惯用法，或显式 `needs_human_review`。
- 每个 `critical` 差距必须给出 `verify_via`。
- 未映射构造必须列出，不得静默省略。
- golden master 必须在任何实现变化前从当前源程序采集。
- 输出中的结论必须绑定来源或明确标记为假设。

本文的方法论改编自 `legacy-code-migration-agent-skill`，并按本包的语言注册表与证据边界重写；不包含其 COBOL/Fortran 语言表。
