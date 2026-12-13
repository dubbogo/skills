<!-- SPDX-License-Identifier: Apache-2.0 -->
<!-- Python 适配器：Python 工具候选与验收要求；通用工具所有权见 ../../common/planning.md。 -->

## Python 工具候选

先按单元选择主工具并核查实际版本、来源提交、可执行路径和帮助；MCP 不可用时可用对应 CLI。不要把迁移工具自身的构建要求、MCP 运行环境和目标项目交付物的工具链混为一谈，生成器给出的 MSRV 也需按实际代码与依赖验证。下列工具是 Python 适配器候选，不构成固定组合或安装清单。

- `rust-anything`：迁移分析、桥接、录制、差分和工程检查，可作为主工具候选。
- `fast-anything`：热点分析、真实调用抽样和受控加速试验；比较器、编码、错误与导入回退规则必须按本单元契约核对。
- `rocq-of-rust`：对已稳定纯算法选择性建立规格与证明；转译成功、证明满足规格、与 Python 行为对应分别报告，不设为所有迁移的统一前置门槛。
- [Hypothesis](https://github.com/HypothesisWorks/hypothesis)：按批准输入域生成测试输入、缩减失败样本；补充固定 golden 与既有行为测试，不是 Python→Rust 转译器。
- [pyperf](https://github.com/psf/pyperf)：校准、重复测量和保存 Python 调用入口的原始性能结果；可作为主计时器候选，不作为正确性或服务 p99 的证明。
- [py2many](https://github.com/py2many/py2many)：Python→Rust 的候选转译路线；只在选定的独立试验目录生成代码，逐项核对类型、依赖和语义。
- [Depyler](https://github.com/paiml/depyler)：另一条 Python→Rust 候选转译路线；官方支持表和 `--verify` 只作为待验证能力输入，不能据此宣布行为等价迁移完成。

一个单元只由一个主工具管理桥接、录制与入口替换；其他工具可提供辅助证据，不并行覆盖同一 shim、语料或后端选择。具体选择以当前仓库规则、获批任务和实测能力为准。PowerContext 路径和历史组合见可选案例，不能作为其他项目的默认方案。

### 工具重叠、所有权与裁决

| 编号 | 重叠或冲突 | 必须由任务明确的选择 | 当前状态 |
| --- | --- | --- | --- |
| D1 | 转译器和 coding agent 都可产出 Rust，可能争用同一生成文件 | 指定一个实现主路线；转译器比较在不同独占目录进行 | 每个项目和单元单独决定 |
| D2 | 多个工具都能提供性能结果，测量边界可能不同 | 指定一个能代表目标调用边界的主计时器；其他结果作为辅助证据 | 每个项目和单元单独决定 |
| D3 | 多个工具可能管理桥接、录制和入口替换 | 一个单元选定一个主流程所有者；其他工具只提供明确的辅助证据 | 每个项目和单元单独决定 |

Hypothesis 的生成与缩减可补充 anything 工具的固定录制和回放，无需二选一；应共享输入契约与无损比较规范，不重复维护互相冲突的 oracle。Depyler 的 `--verify`、Hypothesis 的有限输入差分和 rocq-of-rust 的规格证明有部分“验证”目标重叠，但证据范围不同，不能互相冒充；需要哪一种证据按具体风险和获批契约决定。

### Python 工具的实施与验收

**Hypothesis**：由单元契约定义 strategies、正常和非法输入及相关独立性质。先固定 Python oracle，在同一输入上调用强制 Rust 后端，分别比较结果类型、值、顺序、异常及必要状态；生成数量不等于覆盖率。固定工具版本、策略、预算与回放信息，把合法可公开的最小失败样本或操作序列按[通用差分格式](../../common/verification.md)纳入回归。构建、安装和后端身份检查放在生成循环外；相关错误实现必须能被比较器检出。只对有状态边界建立状态机，不为简单函数增加通用测试框架。

**pyperf**：按 D2 作为主计时器，固定一个 `pyperf.Runner` 脚本、同名基准、输入身份、单位和计时区间；两端使用可比解释器和资源，Rust 用交付构建档位。确认每个 worker 实际加载参考或 Rust 产物；如选择后端依赖环境变量，仅按所用版本的 `--inherit-environ` 传递必要变量，不继承全部环境。脚本加载、语料解码和验证断言在微基准计时外，产品必需的桥接和转换计入。保存 baseline/candidate JSON、`check`、`compare_to --table`、`metadata` 输出及稳定性警告；验收依据预先批准的工程阈值，不能只凭统计显著或退出码。任务可将这些模板落实为真实路径：

```text
<baseline-python> <benchmark.py> -o baseline.json
<candidate-python> <benchmark.py> -o candidate.json
<analysis-python> -m pyperf check baseline.json candidate.json
<analysis-python> -m pyperf compare_to baseline.json candidate.json --table
<analysis-python> -m pyperf metadata candidate.json
```

**py2many / Depyler**：按 D1 在选定小单元上先做隔离对照，把同一固定 Python 参考分别复制到两个任务独占试验目录，核对当前 CLI，再分别使用 `py2many --rust <copied-unit.py>` 或 `depyler transpile <copied-unit.py>` 等已核实入口。不假设 anything 工具存在转译器插件开关；未经支持不得声称自动集成。记录输入/输出 hash、完整命令、工具提交、生成依赖与人工修正 diff，检查固定宽度整数、除法、Unicode、容器顺序、错误、动态特性与适用生命周期。不得为迎合转译器改写 oracle 或降低承诺；无法支持时报告边界。选中的生成代码仍须进入任务拥有的 crate、必要桥接、forced-native、Hypothesis/固定差分、项目检查和干净安装验收。`--verify`、编译成功和作者语料统计都不代替这些证据。对照两个转译器时使用不同目录，验收后只接入一份明确选定的实现。

> **可选案例：PowerContext。** 其历史候选包括文本分析核心 `src/powercontext/builtin/artifacts/search.py` 和代码事实提取 `src/powercontext/builtin/code/extract.py`。这些不是其他项目的模板或当前迁移建议；若在 PowerContext 中复用，仍须核对当前提交、负载、Jieba 词典、`HMM=False`、Unicode 规范化、词项编码与检索投影兼容性。

上述工具默认作为开发/测试或隔离转译工具；是否进入运行时依赖由目标项目决定。实际引入依赖组、锁文件或 CI 前，在任务契约中落实版本、来源、许可、平台和运行成本。只安装选定环节需要的工具，不因本文列出它们就批量安装。
