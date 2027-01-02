# token-radar 数据源与字段

## 数据源

所有源都直接发布结构化 JSON（raw.githubusercontent.com 公开读取，无需鉴权），由脚本 `sync` 拉取后归一化合并。

| 源 id | 仓库 | 文件 | 内容 | 归一化后 kind |
|---|---|---|---|---|
| `free-llm-intel` | rockbenben/free-llm-intel | `docs/feeds/intel-changes.json` | 每日巡检官方页面的免费额度 / 限速 / 政策变化，带证据链接 | 不进目录，作为 `changes` 变化流 |
| `token-fbi` | hope0719/token-fbi | `data.json` | 每日验证的免费 LLM API 与 AI 额度目录（71 条左右） | `official` / `tool` / `activity` |
| `ai-freebie-radar` | haiying-ai/ai-freebie-radar | `data/activities.json` | 80+ 平台的活动、积分、签到，过期自动下架 | `activity` |
| `ai-welfare-hub-apis` | wynx1123/ai-welfare-hub | `data/free-apis.json` | 官方免费 API 表（BaseURL、模型数、免费层） | `official` |
| `ai-welfare-hub-sites` | wynx1123/ai-welfare-hub | `data/sites.json` | 中转站 / 公益站清单（注册、邀请、签到额度） | `relay` / `community` |
| `ai-coding-welfare` | panxunying/ai-coding-welfare | `data/sites.json` | Claude Code / Codex 中转站与公益站福利清单 | `relay` / `community` |

这些仓库都是第三方开源情报项目，内容与许可证以各仓库为准；本包只做聚合与本地缓存，不复制其全文。

## 统一条目字段

| 字段 | 含义 |
|---|---|
| `uid` | 合并键；大部分源用名称归一化（去掉非字母数字汉字并小写），活动雷达用 `radar:<id>` |
| `name` | 展示名 |
| `kind` | `official` / `relay` / `community` / `activity` / `tool` |
| `free_tier` | 免费额度摘要（如 `长期免费 · 免费模型 :free 20 RPM / 50 RPD`） |
| `summary` | 说明 / 规则摘要 |
| `url` | 主链接（详情或官网） |
| `signup_url` | 注册 / 领取入口（有则优先展示） |
| `expires` | 到期日 `YYYY-MM-DD` 或 `null` |
| `status` | `active` / `expired` / 源站自己的状态值 |
| `verified` | 源站最近核验日期 |
| `tags` | 源站标签（类型、地区、门槛等） |
| `sources` | 贡献该条目的源 id 列表；同名条目按优先级合并主字段 |

合并优先级（主字段取靠前者）：`token-fbi` > `free-llm-intel` > `ai-freebie-radar` > `ai-welfare-hub-apis` > `ai-welfare-hub-sites` > `ai-coding-welfare`。

## 本地产物

默认目录 `~/.token-radar`（`TOKEN_RADAR_HOME` 可覆盖）：

```text
data/catalog.json            当前全量目录 + 最近 120 条变化流 + 各源状态
data/snapshots/YYYY-MM-DD.json  每日快照（算新增 / 变化 / 下线）
data/raw/<source>.json       各源原始 JSON
reports/YYYY-MM-DD.md        当日报告
```

## 报告结构

`sync` 生成的日报是「原料」，最终发给用户的简报按 [daily-brief.md](daily-brief.md) 压缩成两节 + 小结：

1. 🔥 官方额度/政策变化（相对上次快照新增的 `changes`）
2. 🆕 今日新增条目 / ♻️ 发生变化 / 🗑️ 下线失效（快照 diff）
3. ⏳ 7 天内到期
4. 📌 官方常设免费（长期免费 / 免费层 / 每日赠送）
5. 🎁 中转站 / 公益站（带注册 / 签到额度）
6. 📡 数据源状态与提示

## 扩展方式

在 `scripts/radar.py` 中：

1. 往 `SOURCES` 增加 `源 id → {label, url}`。
2. 写一个归一化函数，返回 `(entries, changes)`；`entry(...)` 构造统一字段，`changes` 元素形如 `{date, type, vendor, name, summary, detail, url}`。
3. 在 `NORMALIZERS` 注册该函数，必要时把新源 id 加进 `PRIORITY`。
4. 在技能包根目录运行 `python scripts/radar.py sync` 与 `stats`，确认新源显示 OK 且条目数合理。新源必须返回其归一化函数要求的数组字段，否则按失败处理并沿用旧缓存。
