# Anneal 项目全景思维导图

> 一句话导读：Anneal 是一个用 Lean 4 证明 Rust 程序（含 unsafe）无未定义行为并满足开发者规约的形式化验证器；它按"可信度"而不是"业务功能"分层，把不可信的证明自动化关进笼子，让错误绿灯比无检查更不可能。下图按「定位 → 技术栈 → 分层架构 → 核心链路 → 关键设计 → 质量与风险 → 演化脉络 → 可迁移资产」组织，覆盖 2026-12-13 六角度分析全部结论。
>
> 口径注："Cargo.lock 共 140 包"指 lock 文件中的全部包（直接 + 传递闭包，实测 `grep -c '^\[\[package\]\]' Cargo.lock` = 140），非直接依赖数。

## 一、Mermaid 思维导图源码

```mermaid
mindmap
  root((Anneal))
    定位
      Lean4验证Rust无UB
      扩展承诺到unsafe
      三态回执 proven assumed incorrect
    技术栈
      Rust 63.3万行
      Lean 62.0万行
      Python 17.0万行
      Cargo.lock共140包
      Nix加Cargo加GitHubActions
    分层架构
      Ring0可信基座
      Ring1捕获与IR
      不可信证明理论
      tools排除在TCB外
      ci守护体系约60检查器
    核心链路
      六阶段验证流水线
      捕获MIR成Lean数据
      Lean内核重放出裁决
      Receipt v3回执
      零依赖校验器复核
    关键设计
      信任格fail-closed
      白名单preflight
      守护变异测试
      红队场景固化
      契约lockstep
      tripwire只收缩
    质量与风险
      TCB Rust 16.6万行
      TCB内unwrap 4257次
      TCB内unsafe块89处
      三个超万行TCB文件
      alpha非正确oracle
    演化脉络
      完整史见镜像版报告
      文档考古时间线
      人工纪律机械化演进
    可迁移资产
      tripwire检查器库
      boundary盲审skill
      规格防空洞纪律
      对抗信任审查skill
      回执三态分拣
      守卫活性测试
```

## 二、纯文本缩进树（无渲染器也能读）

```
Anneal
├── 定位
│   ├── Lean4验证Rust无UB
│   ├── 扩展承诺到unsafe
│   └── 三态回执 proven assumed incorrect
├── 技术栈
│   ├── Rust 63.3万行
│   ├── Lean 62.0万行
│   ├── Python 17.0万行
│   ├── Cargo.lock共140包
│   └── Nix加Cargo加GitHubActions
├── 分层架构
│   ├── Ring0可信基座
│   ├── Ring1捕获与IR
│   ├── 不可信证明理论
│   ├── tools排除在TCB外
│   └── ci守护体系约60检查器
├── 核心链路
│   ├── 六阶段验证流水线
│   ├── 捕获MIR成Lean数据
│   ├── Lean内核重放出裁决
│   ├── Receipt v3回执
│   └── 零依赖校验器复核
├── 关键设计
│   ├── 信任格fail-closed
│   ├── 白名单preflight
│   ├── 守护变异测试
│   ├── 红队场景固化
│   ├── 契约lockstep
│   └── tripwire只收缩
├── 质量与风险
│   ├── TCB Rust 16.6万行
│   ├── TCB内unwrap 4257次
│   ├── TCB内unsafe块89处
│   ├── 三个超万行TCB文件
│   └── alpha非正确oracle
├── 演化脉络
│   ├── 完整史见镜像版报告
│   ├── 文档考古时间线
│   └── 人工纪律机械化演进
└── 可迁移资产
    ├── tripwire检查器库
    ├── boundary盲审skill
    ├── 规格防空洞纪律
    ├── 对抗信任审查skill
    ├── 回执三态分拣
    └── 守卫活性测试
```

## 三、内联 SVG 导图（零依赖，可直接嵌入 HTML）

<svg viewBox="0 0 680 540" width="100%" role="img" xmlns="http://www.w3.org/2000/svg">
<title>Anneal 项目全景思维导图</title>
<desc>从定位、技术栈、分层架构、核心链路、关键设计、质量风险、演化脉络到可迁移资产的八分支思维导图</desc>
<rect x="285" y="20" width="110" height="40" rx="20" fill="#1f6f54" stroke="#14513d" stroke-width="0.5"/>
<text x="340" y="40" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="15" font-weight="500" fill="#ffffff" text-anchor="middle" dominant-baseline="central">Anneal</text>

<path d="M300 60 C210 74 160 74 130 88" fill="none" stroke="#b4b2a9" stroke-width="0.5"/>
<path d="M300 60 C210 74 160 74 130 176" fill="none" stroke="#b4b2a9" stroke-width="0.5"/>
<path d="M300 60 C210 74 160 74 130 264" fill="none" stroke="#b4b2a9" stroke-width="0.5"/>
<path d="M300 60 C210 74 160 74 130 352" fill="none" stroke="#b4b2a9" stroke-width="0.5"/>
<path d="M380 60 C470 74 520 74 550 88" fill="none" stroke="#b4b2a9" stroke-width="0.5"/>
<path d="M380 60 C470 74 520 74 550 176" fill="none" stroke="#b4b2a9" stroke-width="0.5"/>
<path d="M380 60 C470 74 520 74 550 264" fill="none" stroke="#b4b2a9" stroke-width="0.5"/>
<path d="M380 60 C470 74 520 74 550 352" fill="none" stroke="#b4b2a9" stroke-width="0.5"/>

<rect x="50" y="74" width="80" height="28" rx="6" fill="#1f6f54" stroke="#14513d" stroke-width="0.5"/>
<text x="90" y="88" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="13" font-weight="500" fill="#ffffff" text-anchor="middle" dominant-baseline="central">定位</text>
<rect x="50" y="162" width="80" height="28" rx="6" fill="#1f6f54" stroke="#14513d" stroke-width="0.5"/>
<text x="90" y="176" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="13" font-weight="500" fill="#ffffff" text-anchor="middle" dominant-baseline="central">技术栈</text>
<rect x="50" y="250" width="80" height="28" rx="6" fill="#1f6f54" stroke="#14513d" stroke-width="0.5"/>
<text x="90" y="264" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="13" font-weight="500" fill="#ffffff" text-anchor="middle" dominant-baseline="central">分层架构</text>
<rect x="50" y="338" width="80" height="28" rx="6" fill="#1f6f54" stroke="#14513d" stroke-width="0.5"/>
<text x="90" y="352" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="13" font-weight="500" fill="#ffffff" text-anchor="middle" dominant-baseline="central">核心链路</text>

<rect x="550" y="74" width="80" height="28" rx="6" fill="#1f6f54" stroke="#14513d" stroke-width="0.5"/>
<text x="590" y="88" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="13" font-weight="500" fill="#ffffff" text-anchor="middle" dominant-baseline="central">关键设计</text>
<rect x="550" y="162" width="80" height="28" rx="6" fill="#1f6f54" stroke="#14513d" stroke-width="0.5"/>
<text x="590" y="176" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="13" font-weight="500" fill="#ffffff" text-anchor="middle" dominant-baseline="central">质量与风险</text>
<rect x="550" y="250" width="80" height="28" rx="6" fill="#1f6f54" stroke="#14513d" stroke-width="0.5"/>
<text x="590" y="264" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="13" font-weight="500" fill="#ffffff" text-anchor="middle" dominant-baseline="central">演化脉络</text>
<rect x="550" y="338" width="80" height="28" rx="6" fill="#1f6f54" stroke="#14513d" stroke-width="0.5"/>
<text x="590" y="352" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="13" font-weight="500" fill="#ffffff" text-anchor="middle" dominant-baseline="central">可迁移资产</text>

<text x="138" y="78" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="12" fill="#2c2c2a" dominant-baseline="central">Lean4验证Rust无UB</text>
<text x="138" y="96" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="12" fill="#2c2c2a" dominant-baseline="central">扩展承诺到unsafe</text>
<text x="138" y="114" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="12" fill="#2c2c2a" dominant-baseline="central">三态回执 proven assumed incorrect</text>

<text x="138" y="152" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="12" fill="#2c2c2a" dominant-baseline="central">Rust 63.3万行</text>
<text x="138" y="170" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="12" fill="#2c2c2a" dominant-baseline="central">Lean 62.0万行</text>
<text x="138" y="188" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="12" fill="#2c2c2a" dominant-baseline="central">Python 17.0万行</text>
<text x="138" y="206" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="12" fill="#2c2c2a" dominant-baseline="central">Cargo.lock共140包(含传递)</text>

<text x="138" y="240" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="12" fill="#2c2c2a" dominant-baseline="central">Ring0可信基座</text>
<text x="138" y="258" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="12" fill="#2c2c2a" dominant-baseline="central">Ring1捕获与IR</text>
<text x="138" y="276" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="12" fill="#2c2c2a" dominant-baseline="central">不可信证明理论</text>
<text x="138" y="294" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="12" fill="#2c2c2a" dominant-baseline="central">tools排除在TCB外</text>
<text x="138" y="312" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="12" fill="#2c2c2a" dominant-baseline="central">ci守护体系约60检查器</text>

<text x="138" y="328" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="12" fill="#2c2c2a" dominant-baseline="central">六阶段验证流水线</text>
<text x="138" y="346" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="12" fill="#2c2c2a" dominant-baseline="central">捕获MIR成Lean数据</text>
<text x="138" y="364" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="12" fill="#2c2c2a" dominant-baseline="central">Lean内核重放出裁决</text>
<text x="138" y="382" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="12" fill="#2c2c2a" dominant-baseline="central">Receipt v3回执</text>
<text x="138" y="400" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="12" fill="#2c2c2a" dominant-baseline="central">零依赖校验器复核</text>

<text x="410" y="78" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="12" fill="#2c2c2a" dominant-baseline="central">信任格fail-closed</text>
<text x="410" y="96" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="12" fill="#2c2c2a" dominant-baseline="central">白名单preflight</text>
<text x="410" y="114" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="12" fill="#2c2c2a" dominant-baseline="central">守护变异测试</text>
<text x="410" y="132" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="12" fill="#2c2c2a" dominant-baseline="central">红队场景固化</text>
<text x="410" y="150" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="12" fill="#2c2c2a" dominant-baseline="central">契约lockstep</text>
<text x="410" y="168" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="12" fill="#2c2c2a" dominant-baseline="central">tripwire只收缩</text>

<text x="410" y="184" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="12" fill="#2c2c2a" dominant-baseline="central">TCB Rust 16.6万行</text>
<text x="410" y="202" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="12" fill="#2c2c2a" dominant-baseline="central">TCB内unwrap 4257次</text>
<text x="410" y="220" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="12" fill="#2c2c2a" dominant-baseline="central">TCB内unsafe块89处</text>
<text x="410" y="238" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="12" fill="#2c2c2a" dominant-baseline="central">三个超万行TCB文件</text>
<text x="410" y="256" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="12" fill="#2c2c2a" dominant-baseline="central">alpha非正确oracle</text>

<text x="410" y="274" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="12" fill="#2c2c2a" dominant-baseline="central">完整史见镜像版报告</text>
<text x="410" y="292" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="12" fill="#2c2c2a" dominant-baseline="central">文档考古时间线</text>
<text x="410" y="310" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="12" fill="#2c2c2a" dominant-baseline="central">人工纪律机械化演进</text>

<text x="410" y="328" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="12" fill="#2c2c2a" dominant-baseline="central">tripwire检查器库</text>
<text x="410" y="346" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="12" fill="#2c2c2a" dominant-baseline="central">boundary盲审skill</text>
<text x="410" y="364" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="12" fill="#2c2c2a" dominant-baseline="central">规格防空洞纪律</text>
<text x="410" y="382" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="12" fill="#2c2c2a" dominant-baseline="central">对抗信任审查skill</text>
<text x="410" y="400" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="12" fill="#2c2c2a" dominant-baseline="central">回执三态分拣</text>
<text x="410" y="418" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="12" fill="#2c2c2a" dominant-baseline="central">守卫活性测试</text>

<text x="50" y="460" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="12" fill="#5f5e5a">节点均可在本目录各分析报告中找到出处；本图仅为索引，不含新证据。</text>
<text x="50" y="482" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="12" fill="#5f5e5a">数据来源：本地 google/anneal 快照（1 squash 提交）· 完整提交史分析见 anneal基础层与领域模型演化分析.md · 分析日期 2026-12-13</text>
</svg>
