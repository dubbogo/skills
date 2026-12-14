# SPDX-License-Identifier: Apache-2.0
"""Run schema_lint.py check against a snapshot file and a synthetic repo layer."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = (
    Path(__file__).resolve().parents[1] / "x2rust" / "scripts" / "web-service" / "schema_lint.py"
)
COLUMNS = [
    ("users", "id", "uuid", "uuid"),
    ("users", "rank", "smallint", "int2"),
    ("users", "name", "text", "text"),
    ("users", "birthday", "date", "date"),
    ("users", "opens_at", "time without time zone", "time"),
    ("users", "created_at", "timestamp with time zone", "timestamptz"),
    ("users", "seen_at", "timestamp without time zone", "timestamp"),
    ("users", "settings", "jsonb", "jsonb"),
    ("users", "tags", "ARRAY", "_text"),
]
VALID = """
let a = row.try_get::<sqlx::types::Uuid, _>("id")?;
let b = row.try_get::<i16, _>("rank")?;
let c = row.try_get::<chrono::DateTime<chrono::FixedOffset>, _>("created_at")?;
let d: time::Date = row.try_get("birthday")?;
let e = row.try_get::<Option<NaiveTime>, _>("opens_at")?;
let f = row.try_get::<time::PrimitiveDateTime, _>("seen_at")?;
let g = row.try_get::<sqlx::types::Json<Settings>, _>("settings")?;
let h = row.try_get::<Option<Vec<String>>, _>("tags")?;
let i = row.try_get::<time::OffsetDateTime, _>("created_at")?;
"""
INVALID = """
let a = row.try_get::<i32, _>("rank")?;
let b = row.try_get::<String, _>("id")?;
let c = row.try_get::<Json<Settings>, _>("name")?;
let d = row.try_get::<DateTime<Utc>, _>("seen_at")?;
"""


class SchemaLintTypesTest(unittest.TestCase):
    def run_check(self, source, columns=None, extra_env=None):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "rs"
            repo = root / "crates" / "app" / "src" / "repo"
            repo.mkdir(parents=True)
            (repo / "users.rs").write_text(source, encoding="utf-8")
            snapshot = root / "output" / "schema_snapshot.json"
            snapshot.parent.mkdir()
            if columns is None:
                columns = [
                    {"table": t, "column": c, "type": ty, "nullable": True, "udt": udt}
                    for t, c, ty, udt in COLUMNS
                ]
            snapshot.write_text(json.dumps({"columns": columns}), encoding="utf-8")
            env = {
                **os.environ,
                "FSC_RS_ROOT": str(root),
                "PYTHONUTF8": "1",
                "PYTHONDONTWRITEBYTECODE": "1",
            }
            env.pop("FSC_CRATE", None)
            env.pop("FSC_DB_SCHEMA", None)
            if extra_env:
                env.update(extra_env)
            return subprocess.run(
                [sys.executable, str(SCRIPT), "check", "--json"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                env=env,
                check=False,
            )

    def check(self, source, columns=None, extra_env=None):
        result = self.run_check(source, columns, extra_env)
        report = json.loads(result.stdout[result.stdout.index("\n{") :])
        return result.returncode, report

    def test_types_sqlx_decodes_pass(self):
        code, report = self.check(VALID)
        self.assertEqual(report["bad"], [])
        self.assertEqual(report["ok"], 9)
        self.assertEqual(code, 0)

    def test_types_sqlx_rejects_fail(self):
        code, report = self.check(INVALID)
        self.assertEqual(code, 1)
        bad = sorted((b["site"]["column"], b["site"]["rust"]) for b in report["bad"])
        self.assertEqual(
            bad,
            [
                ("id", "String"),
                ("name", "Json<Settings>"),
                ("rank", "i32"),
                ("seen_at", "DateTime<Utc>"),
            ],
        )

    def test_count_after_a_cte_list_is_recognised(self):
        # CTE 体内的 SELECT 不是最外层 SELECT：主体的 COUNT(*) 必须算数。
        code, report = self.check(
            'let n: i64 = sqlx::query_scalar("WITH c AS (SELECT id FROM t) '
            'SELECT COUNT(*) FROM c");\n'
        )
        self.assertEqual(report["bad"], [])
        self.assertEqual(report["ok"], 1)

    def test_parenthesised_count_is_recognised(self):
        # 整条语句被一对括号包住时，SELECT 仍在最外层，不能被当成子查询跳过。
        code, report = self.check('let n: i64 = sqlx::query_scalar("(SELECT COUNT(*) FROM t)");\n')
        self.assertEqual(report["bad"], [])
        self.assertEqual(report["ok"], 1)

    def test_parenthesised_count_with_a_wrong_type_still_fails(self):
        code, report = self.check('let n: i32 = sqlx::query_scalar("(SELECT COUNT(*) FROM t)");\n')
        self.assertEqual(code, 1)
        self.assertIn("COUNT(*) 是 int8", report["bad"][0]["reason"])

    def test_count_inside_a_cte_body_does_not_make_a_wrong_type_pass(self):
        code, report = self.check(
            'let n: i32 = sqlx::query_scalar("WITH c AS (SELECT id FROM t) '
            'SELECT COUNT(*) FROM c");\n'
        )
        self.assertEqual(code, 1)
        self.assertEqual(len(report["bad"]), 1)
        self.assertIn("COUNT(*) 是 int8", report["bad"][0]["reason"])

    def test_count_inside_a_cte_body_is_not_mistaken_for_the_main_statement(self):
        # 主体不是 COUNT(*) 时不应按 int8 判错，静态无法判定算 unknown。
        code, report = self.check(
            'let n: i64 = sqlx::query_scalar("WITH c AS (SELECT COUNT(*) FROM t) '
            'SELECT name FROM c");\n'
        )
        self.assertEqual(code, 0)
        self.assertEqual(report["bad"], [])
        self.assertEqual(report["ok"], 0)
        self.assertEqual(report["unknown"], 1)

    def test_dollar_quoted_apostrophe_keeps_the_count_check(self):
        source = """let n: i32 = sqlx::query_scalar(r#"(SELECT COUNT(*) FROM t WHERE name = $$'$$)"#);\n"""
        code, report = self.check(source)
        self.assertEqual(code, 1)
        self.assertIn("COUNT(*) 是 int8", report["bad"][0]["reason"])

    def test_tagged_dollar_quoted_string_keeps_the_count_check(self):
        source = """let n: i32 = sqlx::query_scalar(r#"(SELECT COUNT(*) FROM t WHERE name = $tag$'$tag$)"#);\n"""
        code, report = self.check(source)
        self.assertEqual(code, 1)
        self.assertIn("COUNT(*) 是 int8", report["bad"][0]["reason"])

    def test_camel_case_column_is_checked(self):
        columns = [
            {"table": t, "column": c, "type": ty, "nullable": True, "udt": udt}
            for t, c, ty, udt in COLUMNS + [("orders", "orderNum", "integer", "int4")]
        ]
        code, report = self.check('let a = row.try_get::<i32, _>("orderNum")?;\n', columns=columns)
        self.assertEqual(code, 0)
        self.assertEqual(report["bad"], [])
        self.assertEqual(report["ok"], 1)

        code, report = self.check('let a = row.try_get::<i64, _>("orderNum")?;\n', columns=columns)
        self.assertEqual(code, 1)
        self.assertEqual(report["bad"][0]["site"]["column"], "orderNum")

    def test_unknown_camel_case_column_is_still_a_site(self):
        # 快照里没有这一列时也要产出一个取值点（计入 unknown），不能凭空消失。
        code, report = self.check('let a = row.try_get::<i32, _>("orderNum")?;\n')
        self.assertEqual(code, 0)
        self.assertEqual(report["bad"], [])
        self.assertEqual(report["unknown"], 1)

    def test_empty_snapshot_is_an_error_instead_of_a_silent_pass(self):
        result = self.run_check("", columns=[])
        self.assertEqual(result.returncode, 1)
        self.assertIn("快照 0 列", result.stderr)

    def test_db_schema_is_reported_when_the_snapshot_is_empty(self):
        result = self.run_check("", columns=[], extra_env={"FSC_DB_SCHEMA": "app"})
        self.assertEqual(result.returncode, 1)
        self.assertIn("app", result.stderr)


if __name__ == "__main__":
    unittest.main()
