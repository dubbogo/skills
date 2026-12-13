<!-- SPDX-License-Identifier: Apache-2.0 -->

# Python → Rust 适配器

状态：`Adapt`（从原 py2rust 能力继承并改造）。适用于任意 Python 项目的性能驱动迁移、完整 Rust 应用迁移，以及 Python Web Service Profile 的逐接口迁移。

## 路由

- 通用任务参数、基线、正确性、验证、证据和交付：从 [references/index.md](../../index.md) 的 common 表进入。
- Python 工具选择与所有者：读 [planning.md](planning.md)。
- Python 数值、字符串、容器、异常、并发和持久化语义：读 [semantics.md](semantics.md)。
- Python Oracle、录制/回放、强制原生路径：读 [oracle.md](oracle.md)。
- PyO3、wheel、maturin、后端选择与回滚：读 [packaging.md](packaging.md)。
- 快速提示词：读 [daily.md](daily.md)。
- FastAPI / SQLAlchemy → axum / sqlx：读 [Python Web Service Profile](../../profiles/python-web-service/index.md)。

## Python 特有边界

- 动态类型、鸭子类型、装饰器、生成器、上下文管理器、模块导入和 monkeypatch 都可能改变“看起来等价”的结论；行为测试必须从真实 Python 入口观察。
- Python Oracle 固定为迁移前实现；替换导入后不能把 Rust 误当录制源。
- 强制 Rust 路径必须由 Python 适配器定义：扩展加载、后端选择、扩展缺失/不支持时的行为，以及如何证明本次构建被实际调用。
- Python fallback 全绿不算 Rust 验收；必须证明本次构建被真实入口加载，并能拒绝错误后端或旧产物。
- PyO3、GIL、线程/异步边界、wheel 安装和 Python fallback 属于 Python 适配器；不要把这些机制写进通用层要求其他语言照做。
- 未声明的 Python 版本、C 扩展、平台 wheel 或动态导入行为按 `Unsupported`/`BLOCKED` 处理，不猜测。

## 支持与退化检查

原 py2rust 的断言审计、差分、强制原生路径、wheel 安装、性能口径和 Web 服务专档规则继续有效。重构后至少验证：Python 适配器入口可发现、common 规则未丢失、Web 服务脚本和测试仍可按原路径运行、证据账本检查器仍可用。
