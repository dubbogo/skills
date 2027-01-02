<!-- SPDX-License-Identifier: Apache-2.0 -->

# 来源和适用边界

本包由本仓库独立维护，根据维护者收集免费大模型 API 额度情报的需求形成。脚本 `scripts/radar.py`、目录 schema、快照 diff 与每日简报流程均为仓库内原创，只使用 Python 标准库，不引入第三方依赖。

## 第三方数据源

运行时只从以下七个开源仓库的 `raw.githubusercontent.com` 公开地址读取数据（六个读 JSON，free-newapi 读 README 中的表格），不复制其文本、脚本或数据进本仓库与分发物，也不把其中任何内容当作本包的规则来源：

| 仓库 | 读取文件 | 许可证（2027-01-02 核对） |
|---|---|---|
| rockbenben/free-llm-intel | `docs/feeds/intel-changes.json` | MIT |
| panxunying/ai-coding-welfare | `data/sites.json` | MIT |
| hope0719/token-fbi | `data.json` | 仓库未声明 SPDX 许可证 |
| AIPMAndy/FreeToken | `data/providers.json` | MIT |
| haiying-ai/ai-freebie-radar | `data/activities.json` | MIT |
| wynx1123/ai-welfare-hub | `data/free-apis.json`、`data/sites.json` | MIT |
| kirito8/free-newapi | `README.md`（解析其中的 HTML / Markdown 表格） | MIT |

token-fbi 仓库没有声明许可证；本包只按其公开原始地址读取数据、在本地缓存，不分发其内容。若该仓库后续补上限制性许可或要求撤回，移除 `SOURCES` 中对应条目即可。

free-newapi 的 README 在注册链接里夹带推广 / 归因参数；本包统一去掉 `aff` / `ref` / `utm_*` / `via` 等参数后再展示（见 [sources.md](sources.md) 的「链接与日期口径」），不替任何清单维护者做推广。

## 适用边界

- 所有额度数字、限速、到期日与领取条件都以源仓库快照和厂商官方页面为准；情报仓库与人读取的 README 都可能滞后，不构成对额度持续有效的保证。
- 中转站与公益站是第三方服务，稳定性、隐私与合规风险由使用者自行评估；本包只做索引与提醒，不为其背书。
- 每日简报流程里的 WebSearch 增量由执行者判断取舍，抓到但无法核实来源的条目必须标「未验证」或不写。
- 本包不注册账号、不领取额度、不保存 API key、不修改 magpie 等模型网关的供应商配置；读取 `providers.json` 仅用于标注「已接入」。
- 运行数据写入 `~/.token-radar`（`TOKEN_RADAR_HOME` 可覆盖），不进技能包与仓库。

## 验证范围

结构校验只证明包内链接、字段与脚本语法可用，不证明各数据源当天一定更新或某条额度仍然有效。真实同步结果依赖上游仓库的可用性；同步失败时脚本保留旧目录并标出失败源。
