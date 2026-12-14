<!-- SPDX-License-Identifier: Apache-2.0 AND MIT -->
<!-- Web 服务专档；改编自 py2rs-migration-expert 1.5.0，来源与许可见 provenance.md。 -->
> golden 的无损编码、语义矩阵与规范化登记按[通用验证](../../common/verification.md)和 [Python 语义矩阵](../../languages/python-to-rust/semantics.md)，本文件只补数据库与 HTTP 响应采集细节。

# 契约采集：探库、golden、错误文案与字段序

## 1. 一次探库拿齐（阶段 0）

一个 asyncpg 脚本完成以下全部查询，不要按接口分多次：

- `information_schema.columns`：列名、`data_type`、`is_nullable`、`udt_name`，导出快照供静态核对。
- 每个接口涉及表的 `count(*)`、样例行、NULL 形态、枚举值分布。
- 时间列的真实格式（秒级 / 毫秒 / 时区后缀）。
- 关联表是否有行、左连接无匹配时哪些列变 NULL。
- 本批**全部生成 SQL**（含每个动态分支的参数样例）直探，语法 / 列名 / 类型错在实现前暴露。

连接串从 `.env` 解析，只读查询，不打印凭据。脚本模板放 `tmp/explore_*.py`，不进版本库。

## 2. golden 导出脚本

用 `fastapi.testclient.TestClient` 在**进程内**装配 app：

```python
app = FastAPI()
app.include_router(target_router)
register_exception_handlers(app)          # 必须，否则 400/404 文案不同
app.dependency_overrides[get_db] = override_get_db

with TestClient(app, raise_server_exceptions=False) as client:
    for name, path, expected in CASES:
        r = client.get(path)
        assert r.status_code == expected
        write_json(GOLDEN / f"{name}.json", r.json())
```

铁律：

- **NEVER 导入 `app.main`**（lifespan 可能触发消息队列消费者等写副作用）。
- 鉴权依赖**不覆盖**时才能录到真实的 401；需要登录态的 case 才按最小范围覆盖。
- 一个脚本同时写 golden、parity case 定义、HTTP 原始响应快照，三者同会话产生，避免版本错配。
- **快照按原始字节录**：用 `r.content` 而不是 `r.text`，写文件用 `write_bytes`。`r.text` 会按字符集解码并把非法字节换成 U+FFFD，录下的就不是服务实际返回的内容（Rust 侧按字节录，两侧会假不一致）。
- **原始响应快照不是冻结基线**：模板把快照写到 `output/golden-snapshots/`（在 `output/parity/` 之外，否则 `record_parity_py.py` 的 `pick_source` 会把它当成来源目录）供人工核对；回放用的基线由 `parity.sh` + `record_parity_py.py record`（或 `testclient --promote`）写入并带 `manifest.json`。直接写冻结基线目录会让 `check` 报「基线文件缺失或被改动」，回放也会拒绝这份基线。
- **连接串走 `asyncpg_engine_uri`**：`.env` 里的 `postgresql+asyncpg://...?sslmode=require` 要保留方言与查询参数；`split("?")[0]` 会丢掉 `sslmode`（asyncpg 回落到 `prefer`，TLS 不再强制），裸 `postgres://` 还会让 SQLAlchemy 找不到方言插件。
- `raise_server_exceptions=False`，让 500 也以真实响应形态落盘（Python 侧潜伏 bug 的契约要原样记录）。
- **核对装配数**：脚本结束前打印「include 了几个 router / 生成了几条 case」，与上一次对比。某些模块在特定平台 import 失败会让装配数悄悄变少，表现为一批 401 case 被录成 404（鉴权依赖没挂上）。
- 会写库的接口：同会话内立即测试，case 登记 `ignore_fields`；日志类接口锁历史区间防增长。
- **数据类用例用唯一前缀夹具**（自建自删）+ 顺序无关谓词断言；不要对共享库做全表快照（见 `methodology.md` §10）。参数校验类 golden 可以保留。
- **200 成功结构必须有 case**：库里没有符合过滤条件的行时，接口只产出 404/400，200 形状从未进 golden；此时 DTO 少字段也不会让任何测试变红。必须自建夹具造出一条 200，逐字段冻结（含嵌套对象与可选字段），不得留空。
- **遇到 router 级 500 先停**：按 `python-500-gate.md` 登记编号并暂停该接口的冻结，等 Python 修完再重录，别把 500 当契约录进去。

完整模板见 [golden_export_template.py](../../../assets/web-service/golden_export_template.py)。

## 3. parity case 格式

```json
{
  "name": "case_unique_name",
  "method": "GET",
  "path": "/some/api",
  "query": "",
  "headers": {},
  "body": null,
  "expected_status": 200,
  "purpose": "说明这条 case 覆盖什么分支",
  "ignore_fields": ["data.items.*.view_count"],
  "unordered_arrays": ["data.template_ids"],
  "unordered_rows": ["data.items"],
  "ignore_key_order": false
}
```

约束：

- `name` 全局唯一（重名会让响应文件互相覆盖），且必须是普通文件名（`[A-Za-z0-9._-]+`，不含 `..`）：它会直接拼成 `<name>.py.txt` / `<name>.body` / 冻结基线里的文件名。`parity.sh` 与 `_config.load_cases()` 都会拒绝不合法的名字。
- `path` 以 `/` 开头；`query` 里的非 ASCII 字符要 percent-encode。`path` 会被拼到 base URL 后面，不以 `/` 开头就可能被 curl 当成 userinfo（`@host`）而把请求发到别处，`parity.sh` 直接拒绝。
- case 文件本身要能被解析：JSON 非法或不是对象的文件会让 `parity_diff` / `check` / `fingerprint` / `testclient` 直接报错并点名文件，不会被静默跳过——被跳过的 case 会从比对范围里消失，最后只剩一句「全部 case A=0」。
- `ignore_fields` 用 payload 相对路径，**不带 `body.` 前缀**；`*` 通配数组元素。命中后脚本把该字段的**值**替换成固定哨兵，键仍然保留——字段在一侧缺失照样报「只在一侧存在」。新 DTO 最容易漏的就是这类被登记忽略的易变字段，删键式归一化会把漏字段藏起来。
- 带 `body` 的 case 由 `parity.sh` 按 `content-type` 发送：JSON 直接发，multipart 由 `parity_multipart.py` 生成边界与二进制体（文件上传类接口的鉴权层对照常用它）。multipart case **不要**在 `headers` 里声明 `Content-Type`——两侧客户端都会忽略它并改用生成的 boundary，只打印 WARN。
- `headers` 会原样透传给两侧；token 值写 `${ENV_NAME}` 或 `env:ENV_NAME`，由环境变量解析，不提交明文凭据。引用的环境变量未设置或为空串时，脚本会打印 WARN——该值按空串展开：整个头的值为空则该头被省略（不发送），带前缀（如 `Bearer ${ENV_NAME}`）则以空凭据发出；鉴权 / 租户类头会退化成默认路径，两侧都可能返回 200 而测的是默认路径。环境变量导出成空串同样会触发 WARN。
- 覆盖 200 / 400 / 401 / 404 / 500 各分支，以及分页边界、空结果、非法枚举、无 token。
- 只用幂等只读请求；写接口的鉴权层对照可用「无 token → 401」，不会真写库。
- **语义无序的数组**（两侧 `array_agg` 都无 `ORDER BY`）要用 case 的 `unordered_arrays` 声明 payload 相对路径，脚本只对登记路径排序；否则会周期性冒假 A 类差异。元素完整性仍逐个校验，不删键。路径支持 `*` 通配，嵌套在行内的数组写成 `data.items.*.tags`，不必为每行写一条数字下标路径。
- `unordered_rows` 用于**行级无序**：SQL 里 `ORDER BY` 没有二级排序键，兄弟行顺序随执行计划漂移。声明后两侧按行内 `id` 升序排序再 diff（元素不删、不忽略）；`id` 支持整数与字符串（UUID、雪花 id 等按字符串出现），同类型内按值升序；`id` 重复或缺失时再按整行 canonical JSON 兜底，避免同 id 行保留各自响应顺序。声明 `unordered_rows` 的行集应保证 `id` 唯一，确实重复时排序列必须能覆盖整行差异。路径同样支持 `*` 通配（如 `data.items.*.children`）。与 `ignore_fields`（抹掉字段的值）、`unordered_arrays`（按值排序的数组）用途不同，别混用。
- `ignore_key_order: true` 只跳过 JSON 对象的键顺序检查，键集合与值仍逐个比较。键顺序默认属于契约（见 methodology.md「字段声明序」）：出现「键顺序不一致」时先按 DTO 字段声明序修 Rust 侧，确认调用方不依赖键顺序后才登记。

## 4. 错误文案与枚举

从 Python 源码**纯 AST 静态解析**（零 import、零执行）：

- Pydantic / 校验器模型：类体里的注解字段，按**声明序**记录；这是 JSON 键序的参考。
- `StrEnum` / `IntEnum` 类成员与值：用于映射标签、状态过滤。
- 业务异常与 HTTP 异常调用里的字符串字面量：400 / 404 文案逐字复刻。
- 枚举非法值：确认是 400 还是回落原值，用 case 实测而不是读代码猜。

`export_contract.py diff` 把 Python 模型字段序与 Rust 同名 struct 比对；差异是**信息性提示**，需人工确认是刻意裁剪还是漏了字段，不要自动改码。字段名口径：Rust 侧 `r#type` 按 `type` 比（Rust 关键字只能这么写），`#[serde(rename = "...")]` 按序列化名比（那才是对外契约里的键名）；同名 struct 分布在多个文件时脚本按歧义跳过并报出，不跨文件拼字段。

## 5. 响应形状核对清单

逐条对照 golden，不靠推测：

- 顶层 `code` / `message` / `data` / `details` 是否齐全，个别接口是否用自定义 message。
- `data` 是对象、数组还是分页对象；分页字段名与类型。
- 数组元素字段顺序、NULL、空数组 vs null。
- 数字是整数还是浮点、字符串化的数字、DECIMAL 截断。
- 时间字符串格式、时区、精度。
- jsonb 列：是原始对象数组、聚合后的数组，还是拼接后的字符串。
- 树形结构：children 的空数组 / null、递归层级、排序。
- 错误响应的 `details` 数组顺序与字段路径。

## 6. 契约变更的处理顺序

1. 先比对源数据与两侧实现，排除 Rust 计算错误；再判 diff 是「数据漂移」还是「上游契约变更」（见 `methodology.md`）。
2. 确认是数据漂移：重导 golden，不改代码；登记漂移原因。
3. 上游契约变更：查 Python 侧 `git log --since`，确认是修复 bug 还是改契约。
4. 若是修复 Python 潜伏 bug：沿用项目约定「双方同步修复、各自提交」，再重录基线、重导 golden。
5. 更新 case `ignore_fields` 与基线 manifest 的契约指纹，让 `check` 明确要求重录，而不是让旧基线静默失效。
6. 若差异来自共享库数据漂移（全表快照反模式）：先查是哪个会话 / 哪次录制改了库，再用夹具隔离 + 重录解决；**不允许把红灯长期登记成「已知失败」**。
7. **提交前重查上游最终提交链**：以上判定若基于当时看到的 HEAD，必须在 Rust 同步前再查一次 `git log`；上游可在几分钟内追加提交推翻「无需同步」结论。判定只以最后一次检查为准。

## 7. 非 JSON 产物与非 200 响应也要冻结

- 导出接口返回的 xlsx / zip / HTML 是契约的一部分，判据见 `artifacts.md`：xlsx 逐格、zip 逐条、HTML 逐字节。HTTP 200 不等于内容对齐。
- 涉及 OSS / 队列 / 第三方 API 的接口，除响应外还要冻结**副作用契约**（对象 key 形态、消息体、失败是否重投），见 `external-effects.md`。
- 对于因 Python 侧 bug 而返回 500 的响应：先走 500 门禁决定「修」还是「保留」，保留的才允许像普通契约一样冻结并记录原因。
