---
name: token-radar
description: 查询或更新本地「免费 LLM API 额度与 token 情报」目录，或生成每日免费额度简报。触发词：免费 token、免费 API、免费额度、免费大模型 API、白嫖 API、签到送额度、中转站、公益站、免费 key、哪个模型还免费、今天的免费 token 简报、每日免费额度情报、free llm api、free tier credits。只做情报目录聚合与回答，不代注册账号、不代领额度、不改模型网关配置。
license: Apache-2.0
---

<!-- SPDX-License-Identifier: Apache-2.0 -->

# token-radar — 免费 Token 情报雷达

把 GitHub 上七个持续维护的免费大模型 API 情报源聚合成一份本地统一目录，支持每日增量对比（新增 / 变化 / 下线 / 临期）、离线检索与每日简报；简报还会用 WebSearch 补搜增量并标注可信度。脚本是自包含的 Python（标准库，无第三方依赖，需 Python 3.11+）：[radar.py](scripts/radar.py)。数据源与字段见 [sources.md](references/sources.md)，每日简报流程与输出格式见 [daily-brief.md](references/daily-brief.md)。

## 何时使用

- 用户问「现在有哪些免费的大模型 API / 免费 token / 某厂商还有没有免费额度」。
- 用户要「今天的免费 token 情报 / 每日免费额度简报」，或要求更新、对比免费额度情报。
- 用户要找签到送额度、注册送额度、中转站 / 公益站清单，或问哪些免费额度快过期。

## 命令

运行数据（目录、快照、报告）默认写入 `~/.token-radar`，可用环境变量 `TOKEN_RADAR_HOME` 覆盖，不写进技能包目录。

以下命令在技能包根目录（即包含 `SKILL.md` 的目录）执行；当前目录不是技能包时，把 `scripts/radar.py` 换成该目录下的绝对路径。

```sh
python scripts/radar.py sync                  # 拉取全部源 → catalog.json + 每日快照 + reports/YYYY-MM-DD.md
python scripts/radar.py stats                 # 条数与各源健康状态
python scripts/radar.py query <关键词>         # 本地检索；可加 --kind、--limit、--json
python scripts/radar.py report                # 打印最新报告
```

`--kind` 取值：`official`（官方 API/平台）、`relay`（商业中转站）、`community`（公益站）、`activity`（活动/积分/签到）、`tool`（客户端/工具）。

## 工作流程

1. **先判断目录是否新鲜**：`python scripts/radar.py stats` 看 `updated_at`。不是今天就先 `sync`；某个源失败时脚本沿用上次目录里属于该源的数据并标出失败源，输出里必须照报告说明哪个源失败，不编造该源内容。
2. **按问题取数**：
   - 找具体资源：`query <关键词>`（如 `query deepseek`、`query 签到`、`query 中转`），按需加 `--kind`。
   - 要当日简报：`report` 读 `~/.token-radar/reports/<日期>.md` 作为原料，按 [daily-brief.md](references/daily-brief.md) 的流程压成「🆕 新变化/新活动 + 📌 常驻免费额度提醒 + 今日小结」；其中包含 3–5 组 WebSearch 增量补搜、按 `query` 去重、每条标可信度（官方公告 / 目录站核验 / 未验证）。
3. **可选的本地对照**：用户提到本机 magpie 网关时，可读取 `~/.config/magpie/providers.json` 的供应商域名，与目录条目对照并标注「已接入」，但不修改它。

## 回答纪律

- 只引用目录 / 报告 / 搜索里真实存在的链接，禁止编造 URL 或额度数字；每条推荐带额度内容、领取入口（`signup_url` 优先）、来源链接与可信度标注（官方公告 / 目录站核验 / 未验证）。目录已去掉注册链接里的推广参数；简报里也不要自行补回 `aff` / `ref` 链接。
- 额度以官方页面为准并注明快照日期；`expires` 临近的条目标出到期日；状态为 `invalid_expiry`（上游给了到期字段但日期无法解析）的条目不当作有效，也不要自己猜到期日；数据源失败的要在回答里如实说明。
- 中转站与公益站是第三方转发：可能收集数据、随时限流或关站，只适合非敏感、非生产场景，风险参考避雷榜 `https://ai.6659993.xyz/risks`；标明「需绑卡」的官方额度提醒设置预算告警。
- 不代理注册、不代填邀请码、不代签账号。

## 授权边界

本包只读本地目录并拉取公开情报，不自动修改 magpie 配置、不自动注册账号或领取额度。安装依赖、修改网关配置、写入用户仓库或提交推送都需要用户单独授权。

## 扩展数据源

源定义集中在 [radar.py](scripts/radar.py) 的 `SOURCES` 与 `NORMALIZERS`：新增源时添加抓取地址，并写一个返回统一条目列表的归一化函数（字段见 [sources.md](references/sources.md)）。新增或改名后跑一次 `sync` 并确认 `stats` 里该源为 OK。

来源、第三方数据源许可证与适用边界见 [provenance.md](references/provenance.md)。
