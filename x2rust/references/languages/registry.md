<!-- SPDX-License-Identifier: Apache-2.0 -->

# 语言能力注册表

本表是“哪些源语言可以迁移”的唯一状态来源。目录或文档存在不代表支持；只按本表与对应适配器声明的范围执行。

| 源语言 | 状态 | 已声明范围 | Oracle / 运行时 | 适配规范 |
|---|---|---|---|---|
| Python | Adapt | 现有性能驱动单元、完整应用迁移、Python Web Service Profile | Python 解释器、项目测试、录制/回放 | [python-to-rust/index.md](python-to-rust/index.md) |
| TypeScript | Planned | 范围、依赖、风险分析与类型/语义映射参考；尚无可执行迁移 | Node.js / TypeScript（规划） | [typescript-to-rust/index.md](typescript-to-rust/index.md) |
| Go | Planned | 范围、依赖、风险分析与类型/语义映射参考；尚无可执行迁移 | Go toolchain / test（规划） | [go-to-rust/index.md](go-to-rust/index.md) |
| Java | Planned | 范围、依赖、风险分析、类型/语义映射与算法翻译规则参考；尚无可执行迁移 | JDK / JUnit（规划） | [java-to-rust/index.md](java-to-rust/index.md) |

## 状态定义

| 状态 | 含义 | 允许的动作 |
|---|---|---|
| Planned | 只有架构占位，没有经测试的适配器 | 分析范围、依赖、风险与候选；不得生成迁移实现或宣称支持 |
| Experimental | 有明确试验范围，规则和工具可能变化 | 只在列出的语法/语义/版本内实施；范围外停止并记录 |
| Partial | 有稳定子集，但未覆盖全部语言语义 | 只迁移适配器声明的子集；未列出的语义记 `Unsupported` |
| Stable | 声明范围有回归语料和交付证据 | 按适配器范围实施，仍需逐单元验收 |
| Adapt | 从既有单语言版本继承并改造的能力 | 按适配器与通用门禁实施；重构后必须证明原能力未退化 |

## 变更规则

- 新增语言或提升状态必须同时更新：适配器规范、源语言版本范围、Oracle/运行时、语义矩阵、测试语料、打包/入口方案、安全边界和本表。
- 适配器必须说明如何记录源语言版本、运行时、依赖锁和构建身份；缺失这些输入的迁移结论不能记为完整。
- 未支持的语法、语义、运行时或平台必须明确返回 `Unsupported`，不能静默降级、猜测转换或借用其他语言规则。
- 语言适配器共享 [common](../index.md) 的契约、验证、证据、交付和安全规则，不得各自复制一套验收体系。
