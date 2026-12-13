<!-- SPDX-License-Identifier: Apache-2.0 -->
<!-- TypeScript 适配器初始风险矩阵；状态 Planned，未实现。 -->

## TypeScript 语义风险矩阵（规划）

| 类别 | 启用适配器时必须核对 |
| --- | --- |
| `undefined` / `null` | 两者在属性访问、默认参数、JSON、数据库和 FFI 边界上的区别；Rust `Option` 不能自动等价 |
| `number` | JavaScript 双精度浮点与 Rust 整数/浮点；安全整数、精度丢失、`NaN`、`Infinity`、`-0` |
| `BigInt` | 任意精度、与 `number` 混用限制、序列化和跨 FFI 表示 |
| `string` | UTF-16 码元索引与 Rust UTF-8 字节/字符边界；孤立代理项、组合字符、长度和切片 |
| 对象与原型 | 属性枚举顺序、原型链、getter/setter、动态属性、`Object.create`、`in` 与删除语义 |
| 结构化类型与泛型 | 结构兼容、类型擦除、条件类型、联合/交叉类型；运行时没有完整类型信息 |
| 闭包与 `this` | 捕获、绑定、箭头函数、回调生命周期和跨线程发送 |
| Promise / async | 微任务顺序、并发、取消、异常传播、未处理 rejection 和事件循环 |
| 异常 | `throw` 任意值、`Error` 子类、同步/异步边界和错误映射 |
| JSON 与动态对象 | `JSON.stringify` 规则、键序、`toJSON`、循环引用、特殊数值 |
| Node.js API | 文件、网络、进程、流、定时器、Buffer 和原生插件；事件循环与资源生命周期 |
| 打包/入口 | CommonJS/ESM、tree shaking、原生扩展、WASM、CLI 或服务入口的可复现构建 |

本表是规划输入，不是已实现支持。只有在适配器提供 Oracle、测试语料、强制 Rust 路径和打包验证后，才能提升注册表状态。
