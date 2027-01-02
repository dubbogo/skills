# SPDX-License-Identifier: Apache-2.0
"""Exercise token-radar's pure normalizers without touching the network."""

import datetime
import importlib.util
import unittest
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[1]
SCRIPT = REPOSITORY / "token-radar" / "scripts" / "radar.py"


def load_radar():
    spec = importlib.util.spec_from_file_location("radar", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ExpiryParsingTest(unittest.TestCase):
    """非法日期不能被当成「无期限有效」；到期日已过的条目不能被低优先级源复活。"""

    def setUp(self):
        self.module = load_radar()

    def test_strict_date_rejects_nonexistent_calendar_dates(self):
        as_date = self.module.as_date
        self.assertEqual(as_date("2026-99-99"), None)
        self.assertEqual(as_date("2026-02-30"), None)
        self.assertEqual(as_date("2025-02-29"), None)  # 非闰年
        self.assertEqual(as_date("2024-02-29"), "2024-02-29")  # 闰年
        self.assertEqual(as_date("2027-01-02T23:59:59+08:00"), "2027-01-02")
        self.assertEqual(as_date("2027-1-2"), None)
        self.assertEqual(as_date("永久"), None)
        self.assertEqual(as_date(20270102), None)

    def test_invalid_expiry_is_not_live(self):
        entry = self.module.entry(name="x", kind="official", expires="2026-99-99")
        self.assertEqual(entry["status"], "invalid_expiry")
        self.assertEqual(entry["expires"], None)
        self.assertEqual(entry["expires_raw"], "2026-99-99")
        self.assertFalse(self.module.is_live(entry, datetime.date(2027, 1, 2)))

    def test_non_string_expiry_is_not_treated_as_open_ended(self):
        for bad in (20270102, 0, ["2027-01-01"], {"d": "2027-01-01"}):
            with self.subTest(expires=bad):
                entry = self.module.entry(name="x", kind="official", expires=bad)
                self.assertEqual(entry["status"], "invalid_expiry")
                self.assertFalse(self.module.is_live(entry, datetime.date(2027, 1, 2)))

    def test_upstream_expired_status_is_kept(self):
        entry = self.module.entry(name="x", kind="official", status="ended", expires="2099-01-01")
        self.assertEqual(entry["status"], "ended")

    def test_low_priority_default_active_does_not_revive_expired_entry(self):
        expired = self.module.entry(
            name="Same", kind="official", expires="2000-01-01", source="token-fbi"
        )
        fresh = self.module.entry(name="Same", kind="official", source="ai-coding-welfare")
        merged = self.module.merge_entries([expired, fresh])
        self.assertEqual(len(merged), 1)
        self.assertEqual(merged[0]["status"], "expired")
        self.assertFalse(self.module.is_live(merged[0], datetime.date(2027, 1, 2)))


class FreeTokenNormalizerTest(unittest.TestCase):
    """只收 free / trial / mixed；paid 与 check 澄清条目不进免费目录。"""

    def setUp(self):
        self.module = load_radar()

    def test_filters_paid_and_check_rows(self):
        data = {
            "providers": [
                {
                    "id": "a",
                    "name": "A",
                    "kind": "free",
                    "quota": "永久免费",
                    "checked": "2026-12-31",
                },
                {"id": "b", "name": "B", "kind": "trial", "quota": "$5", "expires": "2027-03-01"},
                {"id": "c", "name": "C", "kind": "mixed"},
                {"id": "d", "name": "D", "kind": "paid"},
                {"id": "e", "name": "E", "kind": "check"},
            ]
        }
        entries, changes = self.module.norm_freetoken(data)
        self.assertEqual(changes, [])
        self.assertEqual([e["name"] for e in entries], ["A", "B", "C"])
        self.assertEqual(entries[0]["verified"], "2026-12-31")
        self.assertIn("长期免费", entries[0]["free_tier"])
        self.assertIn("限时/试用免费", entries[1]["free_tier"])

    def test_missing_providers_key_is_a_schema_failure(self):
        with self.assertRaises(ValueError):
            self.module.norm_freetoken({})
        with self.assertRaises(ValueError):
            self.module.norm_freetoken({"providers": {}})


class TokenFbiValidityTest(unittest.TestCase):
    """token-fbi 的 validity 是混合字段：日期才当到期日，描述文本进摘要而不是判死。"""

    def setUp(self):
        self.module = load_radar()

    def test_text_validity_stays_active_and_lands_in_summary(self):
        entries, _ = self.module.norm_token_fbi(
            {
                "items": [
                    {"name": "Antigravity", "validity": "每周免费额度；以官方当前方案为准"},
                    {"name": "Zapier MCP", "validity": "2000-01-05"},
                    {"name": "Plain", "validity": ""},
                ]
            }
        )
        by_name = {e["name"]: e for e in entries}
        self.assertEqual(by_name["Antigravity"]["status"], "active")
        self.assertIsNone(by_name["Antigravity"]["expires"])
        self.assertIn("每周免费额度", by_name["Antigravity"]["summary"])
        self.assertEqual(by_name["Zapier MCP"]["status"], "expired")
        self.assertEqual(by_name["Zapier MCP"]["expires"], "2000-01-05")
        self.assertEqual(by_name["Plain"]["status"], "active")


class ReferralSanitizingTest(unittest.TestCase):
    """任何源的注册链接都在 entry() 统一去掉归因参数。"""

    def setUp(self):
        self.module = load_radar()

    def test_entry_strips_aff_ref_and_via(self):
        e = self.module.entry(
            name="x",
            kind="community",
            signup_url="https://www.12zx.net/auth?mode=register&ref=2RC5XYZJ&via=main",
            tags=["hub"],
        )
        self.assertEqual(e["signup_url"], "https://www.12zx.net/auth?mode=register")
        self.assertEqual(e["tags"], ["hub", "referral-stripped"])

    def test_entry_drops_non_http_links(self):
        e = self.module.entry(name="x", kind="official", url="javascript:alert(1)")
        self.assertEqual(e["url"], "")
        self.assertNotIn("referral-stripped", e["tags"])


FREE_NEWAPI_README = """
# Free NewAPI
> 📅 本清单核验时间：**2027-01-01**。
## 一、公益中转站
<table>
<thead><tr><th>名称</th><th>地址</th><th>免费额度</th><th>覆盖模型</th><th>备注</th></tr></thead>
<tr><td>COCO API</td><td><a href="https://api.cocoapi.top/sign-up?aff=6Th2">注册链接</a></td><td>注册送 ¥0.5，每日签到获取免费额度</td><td>225 个模型</td><td>注册无限制</td></tr>
<tr><td>PM-API</td><td><a href="https://pmcat.top/#/register?aff=9b8a">注册链接</a></td><td>完全免费</td><td>Claude</td><td>Linux Do信任等级需≥1</td></tr>
<tr><td>TeapotRouter</td><td><a href="https://teapotrouter.com/register">注册链接</a></td><td>注册一次性送 40,000 站内积分</td><td>Claude 全系</td><td><strong>付费中转站<strong>，无每日签到</td></tr>
<tr><td>NovAI</td><td><a href="https://aiapi-pro.com/register?utm_source=free_newapi&keep=1">注册链接</a></td><td>注册送 $2</td><td>112个模型</td></tr>
</table>
## 二、官方免费额度平台
### 国内平台
| 平台 | 地址 | 免费额度 | 亮点 |
| --- | --- | --- | --- |
| 智谱 BigModel | `https://open.bigmodel.cn` | GLM-4-Flash 免费 | 中文强 |
| 火山方舟 | 火山引擎 | 赠 30 小时 | 便宜 |
| OpenRouter | [官网](https://openrouter.ai?ref=abc) | 10+ 免费模型 | 多 |
## 三、开源聚合 / 自建中转工具
| 项目 | 地址 | 说明 |
| --- | --- | --- |
| New-API | github.com/QuantumNous/new-api | 中转工具 |
"""


class FreeNewApiNormalizerTest(unittest.TestCase):
    """README 解析：HTML 公益站表 + Markdown 官方表，注册链接里的归因参数必须去掉。"""

    def setUp(self):
        self.module = load_radar()
        self.entries, self.changes = self.module.norm_free_newapi(FREE_NEWAPI_README)
        self.by_name = {e["name"]: e for e in self.entries}

    def test_parses_both_sections_and_excludes_tool_table(self):
        self.assertEqual(self.changes, [])
        self.assertEqual(
            set(self.by_name),
            {
                "COCO API",
                "PM-API",
                "TeapotRouter",
                "NovAI",
                "智谱 BigModel",
                "火山方舟",
                "OpenRouter",
            },
        )
        self.assertNotIn("New-API", self.by_name)
        self.assertEqual(self.by_name["COCO API"]["kind"], "community")
        self.assertEqual(self.by_name["智谱 BigModel"]["kind"], "official")
        self.assertEqual(self.by_name["COCO API"]["verified"], "2027-01-01")

    def test_malformed_html_row_still_yields_cells(self):
        teapot = self.by_name["TeapotRouter"]
        self.assertIn("付费中转站", teapot["summary"])
        self.assertIn("paid-relay", teapot["tags"])

    def test_referral_and_utm_params_are_stripped(self):
        self.assertEqual(self.by_name["COCO API"]["signup_url"], "https://api.cocoapi.top/sign-up")
        self.assertIn("referral-stripped", self.by_name["COCO API"]["tags"])
        self.assertEqual(self.by_name["PM-API"]["signup_url"], "https://pmcat.top/#/register")
        self.assertEqual(
            self.by_name["NovAI"]["signup_url"], "https://aiapi-pro.com/register?keep=1"
        )
        self.assertEqual(self.by_name["OpenRouter"]["url"], "https://openrouter.ai")
        # 没有归因参数的链接不打标签
        self.assertNotIn("referral-stripped", self.by_name["TeapotRouter"]["tags"])

    def test_no_address_keeps_entry_without_link(self):
        self.assertEqual(self.by_name["火山方舟"]["url"], "")

    def test_empty_or_unrelated_readme_is_a_failure(self):
        for text in ("", "# nothing here", "## 二、官方免费额度平台\n\n无表格\n"):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    self.module.norm_free_newapi(text)


class StripReferralTest(unittest.TestCase):
    def setUp(self):
        self.strip_referral = load_radar().strip_referral

    def test_keeps_non_referral_query_intact(self):
        self.assertEqual(
            self.strip_referral("https://a.b/c?x=1&y=2"), ("https://a.b/c?x=1&y=2", False)
        )

    def test_rejects_non_http(self):
        self.assertEqual(self.strip_referral("javascript:alert(1)"), ("", False))
        self.assertEqual(self.strip_referral("ftp://a.b/c"), ("", False))
        self.assertEqual(self.strip_referral(None), ("", False))

    def test_strips_fragment_query_only(self):
        self.assertEqual(self.strip_referral("https://a.b/#/x?aff=1"), ("https://a.b/#/x", True))


class TableParserRobustnessTest(unittest.TestCase):
    """未闭合 <td>、未闭合最后一个单元格、嵌套表都不能丢格或错位。"""

    def setUp(self):
        self.module = load_radar()
        self.parse = lambda html: [
            [c for c in row.cells] for table in self._tables(html) for row in table
        ]

    def _tables(self, html):
        parser = self.module._TableParser()
        parser.feed(html)
        return parser.tables

    def test_unclosed_td_keeps_previous_cell(self):
        rows = self.parse("<table><tr><td>A<td>B</td><td>C</td></tr></table>")
        self.assertEqual(rows, [["A", "B", "C"]])

    def test_unclosed_last_cell_flushed_on_tr(self):
        rows = self.parse("<table><tr><td>A</td><td>B</tr><tr><td>C</td></tr></table>")
        self.assertEqual(rows, [["A", "B"], ["C"]])

    def test_unclosed_cell_flushed_on_table_end(self):
        rows = self.parse("<table><tr><td>A</td><td>B</table>")
        self.assertEqual(rows, [["A", "B"]])

    def test_nested_table_rows_stay_in_their_own_table(self):
        tables = self._tables(
            "<table><tr><td>outer-a</td></tr>"
            "<tr><td>outer-b<table><tr><td>inner</td></tr></table></td></tr>"
            "<tr><td>outer-c</td></tr></table>"
        )
        flat = [row.cells[0] for table in tables for row in table]
        self.assertEqual(flat, ["outer-a", "outer-b", "inner", "outer-c"])

    def test_separator_regex_does_not_match_data_rows(self):
        sep = self.module.MD_SEPARATOR
        self.assertTrue(sep.match("| --- | --- |"))
        self.assertTrue(sep.match("|:---|---:|"))
        self.assertFalse(sep.match("| OpenRouter | https://openrouter.ai | 3---5 美元 | x |"))
        self.assertFalse(sep.match("| A | b | c |"))

    def test_markdown_data_row_with_dashes_is_kept(self):
        readme = (
            "# Free NewAPI\n"
            "## 二、官方免费额度平台\n"
            "| 平台 | 地址 | 免费额度 | 亮点 |\n| --- | --- | --- | --- |\n"
            "| Cerebras | https://cerebras.ai | $5---10 促销额度 | 快 |\n"
        )
        entries, _ = self.module.norm_free_newapi(readme)
        self.assertEqual([e["name"] for e in entries], ["Cerebras"])
        self.assertIn("$5---10", entries[0]["free_tier"])

    def test_rows_with_empty_name_are_skipped(self):
        readme = (
            "# Free NewAPI\n"
            "## 一、公益中转站\n<table>"
            "<tr><td></td><td><a href='https://x.example/r?aff=1'>注册</a></td><td>q</td></tr>"
            "<tr><td>Real</td><td><a href='https://y.example/r'>注册</a></td><td>q2</td></tr>"
            "</table>\n"
        )
        entries, _ = self.module.norm_free_newapi(readme)
        self.assertEqual([e["name"] for e in entries], ["Real"])


class FreebieRadarUidTest(unittest.TestCase):
    def test_missing_id_falls_back_to_name_key_instead_of_radar_none(self):
        entries, _ = load_radar().norm_freebie_radar({"data": [{"platform": "P", "title": "T"}]})
        self.assertEqual(entries[0]["uid"], "pt")


if __name__ == "__main__":
    unittest.main()
