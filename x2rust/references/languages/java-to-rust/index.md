<!-- SPDX-License-Identifier: Apache-2.0 -->

# Java → Rust 适配器

状态：`Planned`。当前没有可执行的迁移适配器；只能做范围、依赖、运行时和风险分析。

## 启用前必须补齐

- 记录 JDK 版本、Maven/Gradle、依赖锁、目标平台、测试入口和构建产物。
- 定义 Oracle：JUnit/TestNG、JVM 运行、录制/回放和副作用隔离。
- 定义强制 Rust 路径：JNI、CLI、服务或其他入口的加载与身份证据。
- 建立语义矩阵：继承与接口、泛型与类型擦除、异常、反射、注解、线程/并发、GC、JVM 启动与类加载。
- 定义打包与部署：JNI、独立二进制、容器、内存配置和回滚。

## 参考材料

- [Java → Rust 类型与语义映射](type-mapping.md)（改编自 MIT 授权的 `port-to-rust`）：提供类型映射、类与继承、null、异常、数字、字符串、集合、并发、框架、JNI/FFM/UniFFI 与测试等参考。
- [Java → Rust 翻译规则](translation-rules.json)（改编自 Apache-2.0 授权的 `JavaRustTrans`）：提供五个失败类别的规则映射与示例，适用于算法型 Java 程序的分析参考，不适用于业务系统整体迁移。
- [Java → Rust 失败类别检索参考](retrieval-rubric.md)：按五类常见失败方式组织分析信号和验证门槛。
- [跨语言语义陷阱](../semantic-pitfalls.md)（改编自 MIT 授权的 `port-to-rust`）：提供跨语言通用语义陷阱参考。
- [Rust crate 映射](../crate-mapping.md)（改编自 MIT 授权的 `port-to-rust`）：提供 Java 标准库与框架对应的 Rust crate 候选，仍须逐项目验证。
- [等价性测试](../testing-equivalence.md)（改编自 MIT 授权的 `port-to-rust`）：提供差分测试、golden tests、property tests、fuzzing 与 mutation checks 等方法。
- [语义差距与等价验证](../migration-gap-analysis.md)：提供差距记录、严重性与 Oracle 选择方法。
- [迁移策略评分](../migration-strategy-scoring.md)：提供策略触发条件、评分维度与模块排序方法。
- [分析目录参考](../analysis-catalog.md)：提供类型、错误、异步、依赖的分析模板。

这些参考材料仅用于分析与规划，不改变本适配器的 `Planned` 状态，也不代表已完成 Java → Rust 迁移能力验证。

## 当前允许的交付

只能交付范围、依赖图、候选单元、风险清单、Oracle/打包方案和未验证项；不得宣称 Java → Rust 迁移完成。

用户要求实现 Java → Rust 迁移时：说明状态仍是 `Planned`，交付上面这些分析产物，并明确本包不能生成 Java → Rust 的 Rust 实现；是否在不采用本包验证框架的前提下继续由用户决定。
