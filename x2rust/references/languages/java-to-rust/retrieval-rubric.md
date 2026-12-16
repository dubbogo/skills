<!-- SPDX-License-Identifier: Apache-2.0 -->

# Java → Rust 失败类别检索参考

状态：`Reference`。用于分析 Java 算法型单元的常见失败模式，不提升 Java 适配器状态。

## 类别

| 类别 | 检索信号 |
| --- | --- |
| I/O 与解析 | `Scanner`、`BufferedReader`、token 解析、输出缓冲 |
| 数组与索引 | `int` 索引、`n+1` 数组、`i-1` / `i+1` 偏移、二维数组 |
| 数字与模运算 | 模乘、模减、移位、位掩码、溢出边界 |
| 数据结构 | `ArrayList`、`HashMap`、`HashSet`、`PriorityQueue`、队列与排序 |
| 可变性与所有权 | 共享可变对象、借用冲突、克隆模式、原地更新 |

每个类别的规则和示例见 [translation-rules.json](translation-rules.json)。检索结果只能用于差距分析和测试设计，不能作为生成 Rust 的充分条件。

## 分析门槛

- 每个命中的类别必须绑定源程序行为证据。
- `usize` 转换、模乘溢出、min-heap 方向、集合顺序和所有权冲突必须显式分析。
- 未覆盖类别记为 `Unsupported`，不得静默降级。

方法论改编自 Apache-2.0 授权的 `JavaRustTrans`；未复制其数据集、检索实现或评测代码。
