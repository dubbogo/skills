---
name: mcp-builder
description: Use when designing or implementing an MCP server or MCP tools from agent workflows and existing APIs. 触发词：构建 MCP、设计 MCP 工具、MCP server、MCP tool、build MCP。普通 API 调用、不需要 MCP 的脚本或只使用现成 MCP 工具时不自动启用。
license: Apache-2.0
---

<!-- SPDX-License-Identifier: Apache-2.0 -->

# 从 Agent 需求构建 MCP 工具

先写清 agent 要完成的可观察任务、调用方、数据边界和已有 API。只有工具发现、标准客户端复用或受控能力暴露确有收益时才引入 MCP；单次脚本或直接函数调用不强制包装成服务器。

本技能默认先交付最小设计和可验证切片。实现、依赖安装、启动服务、修改配置、连接真实系统及发布分别遵守用户授权和目标仓库规则。

## 最小工具面

1. 按任务而非 API 文件逐一加工具。优先少量正交操作，区分只读发现与会产生副作用的执行，不为每个字段制造一个工具。
2. 每个工具写明用途、何时不用、输入输出 schema、授权范围、超时、分页、错误和幂等性。schema 只接受实际需要的字段，必填与默认值保持服务端语义。
3. 返回结构化、可定位的结果与稳定的错误类别；保留必要关联 ID，不暴露凭据、内部堆栈或无关记录。
4. 先实现一条从 MCP 客户端到真实能力边界的窄路径，再按已验证需求扩展。不得虚构宿主已经提供传输、鉴权、存储或部署能力。

不要提供任意上游调用的通用隧道，也不用一个 `action`、`method` 或布尔开关混合权限和副作用不同的操作。凭据沿用项目已有 secret 机制，不进入普通工具参数、日志、示例或返回值；写请求结果未知时先对账或返回 `outcome_unknown`，不盲目重试。

详细设计和验证清单见 [MCP 设计参考](references/design.md)。

## 验收

- 用真实或可控的 MCP 客户端验证 discovery、schema 校验、调用和错误传播；单元测试不能单独证明客户端可用。
- 只读与写操作分别测试权限；重复请求、分页边界、部分失败、超时和取消按适用性覆盖。
- 记录实际传输、客户端、依赖版本和外部系统替身。未连接真实服务时明确集成验证缺口。
- 交付列出工具清单、未包装的 API 及理由、数据与授权边界、验证结果和剩余风险。

来源与适用范围见 [provenance](references/provenance.md)。
