# Anneal 项目全景思维导图


> ⚠️ **证据可复核性声明（2026-12-14 补）**：本篇基于 `tgai521/anneal` 1147 提交完整历史镜像，原本地路径 `/home/alex/test/github/skills/_fetch/anneal-git` 在当前工作区已不存在。因此文中所有 commit hash（如 `0b9461e`/`d785bd9`/`0850478`）、逐文件 diff、R 相似度、提交量统计（319/631/197）等 commit 级结论**当前无法独立复核**；结论可直接对照本地 squash 快照（`D:/test/github/anneal`，单提交 `fa98762`）的部分除外。引用本篇作为权威时请注意此边界。
> 一句话导读：Anneal 是一个用 Lean 4 证明 Rust 程序（含 unsafe）无未定义行为并满足开发者规约的形式化验证器；它按"可信度"而不是"业务功能"分层，把不可信的证明自动化关进笼子，让错误绿灯比无检查更不可能。下图按「定位 → 技术栈 → 分层架构 → 核心链路 → 关键设计 → 质量与风险 → 演化脉络」组织。

## 一、Mermaid 思维导图源码

```mermaid
mindmap
  root((Anneal))
    定位
      Lean4验证Rust无UB
      把编译器承诺扩展到unsafe
      三选一开源许可证
    技术栈
      证明助手 Lean4
      宿主语言 Rust
      工具脚本 Python
      构建 nix与Cargo
    分层架构
      Ring0可信基座
      Ring1捕获与IR
      不可信证明理论
      对应证明层
    核心链路
      捕获MIR成Lean数据
      生成顶层定理声明
      theory构造证明
      内核重放产回执
    关键设计
      语义锚定双模型
      声明与实现解耦
      默认失败与污点标记
      独立内核交叉验证
    质量与风险
      共享错误盲区
      捕获器绑定私有API
      语义覆盖狭窄
    演化脉络
      奠基期单函数验证
      扩张期ProfileV2
      收敛期Ring格重构
```

## 二、纯文本缩进树（无渲染器也能读）

```
Anneal
├── 定位
│   ├── Lean4验证Rust无UB
│   ├── 把编译器承诺扩展到unsafe
│   └── 三选一开源许可证
├── 技术栈
│   ├── 证明助手 Lean4
│   ├── 宿主语言 Rust
│   ├── 工具脚本 Python
│   └── 构建 nix与Cargo
├── 分层架构
│   ├── Ring0可信基座
│   ├── Ring1捕获与IR
│   ├── 不可信证明理论
│   └── 对应证明层
├── 核心链路
│   ├── 捕获MIR成Lean数据
│   ├── 生成顶层定理声明
│   ├── theory构造证明
│   └── 内核重放产回执
├── 关键设计
│   ├── 语义锚定双模型
│   ├── 声明实现解耦
│   ├── 默认失败与污点标记
│   └── 独立内核交叉验证
├── 质量与风险
│   ├── 共享错误盲区
│   ├── 捕获器绑定私有API
│   └── 语义覆盖狭窄
└── 演化脉络
    ├── 奠基期单函数验证
    ├── 扩张期ProfileV2
    └── 收敛期Ring格重构
```

## 三、内联 SVG 导图（零依赖，可直接嵌入 HTML）

<svg viewBox="0 0 680 470" width="100%" role="img" xmlns="http://www.w3.org/2000/svg">
<title>Anneal 项目全景思维导图</title>
<desc>从定位、技术栈、分层架构、核心链路、关键设计、质量风险到演化脉络的七分支思维导图</desc>
<rect x="285" y="20" width="110" height="40" rx="20" fill="#1f6f54" stroke="#14513d" stroke-width="0.5"/>
<text x="340" y="40" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="15" font-weight="500" fill="#ffffff" text-anchor="middle" dominant-baseline="central">Anneal</text>

<path d="M300 60 C200 72 150 72 120 84" fill="none" stroke="#b4b2a9" stroke-width="0.5"/>
<path d="M300 60 C200 72 150 72 120 150" fill="none" stroke="#b4b2a9" stroke-width="0.5"/>
<path d="M300 60 C200 72 150 72 120 216" fill="none" stroke="#b4b2a9" stroke-width="0.5"/>
<path d="M300 60 C200 72 150 72 120 282" fill="none" stroke="#b4b2a9" stroke-width="0.5"/>
<path d="M380 60 C480 72 530 72 560 84" fill="none" stroke="#b4b2a9" stroke-width="0.5"/>
<path d="M380 60 C480 72 530 72 560 150" fill="none" stroke="#b4b2a9" stroke-width="0.5"/>
<path d="M380 60 C480 72 530 72 560 216" fill="none" stroke="#b4b2a9" stroke-width="0.5"/>

<rect x="40" y="70" width="80" height="28" rx="6" fill="#1f6f54" stroke="#14513d" stroke-width="0.5"/>
<text x="80" y="84" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="13" font-weight="500" fill="#ffffff" text-anchor="middle" dominant-baseline="central">定位</text>
<rect x="40" y="136" width="80" height="28" rx="6" fill="#1f6f54" stroke="#14513d" stroke-width="0.5"/>
<text x="80" y="150" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="13" font-weight="500" fill="#ffffff" text-anchor="middle" dominant-baseline="central">技术栈</text>
<rect x="40" y="202" width="80" height="28" rx="6" fill="#1f6f54" stroke="#14513d" stroke-width="0.5"/>
<text x="80" y="216" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="13" font-weight="500" fill="#ffffff" text-anchor="middle" dominant-baseline="central">分层架构</text>
<rect x="40" y="268" width="80" height="28" rx="6" fill="#1f6f54" stroke="#14513d" stroke-width="0.5"/>
<text x="80" y="282" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="13" font-weight="500" fill="#ffffff" text-anchor="middle" dominant-baseline="central">核心链路</text>

<rect x="560" y="70" width="80" height="28" rx="6" fill="#1f6f54" stroke="#14513d" stroke-width="0.5"/>
<text x="600" y="84" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="13" font-weight="500" fill="#ffffff" text-anchor="middle" dominant-baseline="central">关键设计</text>
<rect x="560" y="136" width="80" height="28" rx="6" fill="#1f6f54" stroke="#14513d" stroke-width="0.5"/>
<text x="600" y="150" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="13" font-weight="500" fill="#ffffff" text-anchor="middle" dominant-baseline="central">质量与风险</text>
<rect x="560" y="202" width="80" height="28" rx="6" fill="#1f6f54" stroke="#14513d" stroke-width="0.5"/>
<text x="600" y="216" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="13" font-weight="500" fill="#ffffff" text-anchor="middle" dominant-baseline="central">演化脉络</text>

<text x="128" y="72" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="12" fill="#2c2c2a" dominant-baseline="central">Lean4验证Rust无UB</text>
<text x="128" y="90" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="12" fill="#2c2c2a" dominant-baseline="central">扩展承诺到unsafe</text>
<text x="128" y="108" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="12" fill="#2c2c2a" dominant-baseline="central">三选一开源许可</text>

<text x="128" y="138" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="12" fill="#2c2c2a" dominant-baseline="central">证明助手 Lean4</text>
<text x="128" y="156" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="12" fill="#2c2c2a" dominant-baseline="central">宿主语言 Rust</text>
<text x="128" y="174" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="12" fill="#2c2c2a" dominant-baseline="central">工具脚本 Python</text>

<text x="128" y="204" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="12" fill="#2c2c2a" dominant-baseline="central">Ring0可信基座</text>
<text x="128" y="222" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="12" fill="#2c2c2a" dominant-baseline="central">Ring1捕获与IR</text>
<text x="128" y="240" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="12" fill="#2c2c2a" dominant-baseline="central">不可信证明理论</text>
<text x="128" y="258" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="12" fill="#2c2c2a" dominant-baseline="central">对应证明层</text>

<text x="128" y="270" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="12" fill="#2c2c2a" dominant-baseline="central">捕获MIR成Lean数据</text>
<text x="128" y="288" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="12" fill="#2c2c2a" dominant-baseline="central">生成顶层定理声明</text>
<text x="128" y="306" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="12" fill="#2c2c2a" dominant-baseline="central">theory构造证明</text>
<text x="128" y="324" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="12" fill="#2c2c2a" dominant-baseline="central">内核重放产回执</text>

<text x="400" y="72" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="12" fill="#2c2c2a" dominant-baseline="central">语义锚定双模型</text>
<text x="400" y="90" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="12" fill="#2c2c2a" dominant-baseline="central">声明实现解耦</text>
<text x="400" y="108" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="12" fill="#2c2c2a" dominant-baseline="central">默认失败与污点标记</text>
<text x="400" y="126" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="12" fill="#2c2c2a" dominant-baseline="central">独立内核交叉验证</text>

<text x="400" y="138" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="12" fill="#2c2c2a" dominant-baseline="central">共享错误盲区</text>
<text x="400" y="156" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="12" fill="#2c2c2a" dominant-baseline="central">捕获器依赖私有API</text>
<text x="400" y="174" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="12" fill="#2c2c2a" dominant-baseline="central">语义覆盖狭窄</text>

<text x="400" y="204" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="12" fill="#2c2c2a" dominant-baseline="central">奠基期单函数验证</text>
<text x="400" y="222" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="12" fill="#2c2c2a" dominant-baseline="central">扩张期ProfileV2</text>
<text x="400" y="240" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="12" fill="#2c2c2a" dominant-baseline="central">收敛期Ring格重构</text>

<text x="40" y="370" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="12" fill="#5f5e5a">节点均可在本目录各分析报告中找到出处；本图仅为索引，不含新证据。</text>
<text x="40" y="392" font-family="-apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif" font-size="12" fill="#5f5e5a">数据来源：git 克隆通路 · 3255 文件 / 1147 提交 · 分析日期 2026-12-12</text>
</svg>
