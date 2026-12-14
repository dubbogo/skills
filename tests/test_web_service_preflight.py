# SPDX-License-Identifier: Apache-2.0
"""Run the web-service preflight.py against synthetic Rust project layouts."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "x2rust" / "scripts" / "web-service" / "preflight.py"


class PreflightTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / "rs"
        self.src = self.root / "crates" / "app" / "src"
        self.cases = self.root / "crates" / "app" / "tests" / "parity" / "cases"
        self.cases.mkdir(parents=True)
        self.write("routes/mod.rs", "pub mod user;\n")
        self.write("routes/user/mod.rs", "pub fn router() -> Router {\n    Router::new()\n}\n")

    def write(self, rel, text):
        path = self.src / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def run_preflight(self, **extra_env):
        env = {
            **os.environ,
            "FSC_RS_ROOT": str(self.root),
            "PYTHONUTF8": "1",
            "PYTHONDONTWRITEBYTECODE": "1",
        }
        for name in ("FSC_CRATE", "FSC_CASES_DIR", "FSC_HELPER_MODULES", "FSC_RECORDED_DIR"):
            env.pop(name, None)
        env.update(extra_env)
        result = subprocess.run(
            [sys.executable, str(SCRIPT)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=env,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def test_top_level_router_with_another_name_counts_as_wiring(self):
        self.write(
            "router.rs",
            "use crate::routes::user;\n\n"
            "pub fn build_router(State(state): State<AppState>) -> Router<AppState> {\n"
            "    Router::new().merge(user::router())\n"
            "}\n",
        )
        out = self.run_preflight()
        self.assertIn("## 路由接线: PASS", out)

    def test_top_level_router_still_needs_the_merge(self):
        self.write(
            "router.rs",
            "use crate::routes::user;\n\npub fn build_router() -> Router {\n    Router::new()\n}\n",
        )
        out = self.run_preflight()
        self.assertIn("顶层域 `user` 已 pub mod 但 router.rs 未 merge/引用", out)

    def test_router_rs_without_a_router_function_falls_back_without_use_lines(self):
        self.write(
            "router.rs",
            "use crate::routes::user::router as user_router;\n\nroutes! { user_router }\n",
        )
        out = self.run_preflight()
        self.assertIn("router.rs 未找到名为 router 或返回 Router 的函数", out)
        self.assertIn("顶层域 `user` 已 pub mod 但 router.rs 未 merge/引用", out)

    def test_fallback_scan_ignores_comments_and_strings(self):
        self.write(
            "router.rs",
            'routes! {}\n// user::router()\nconst NOTE: &str = "user::";\n',
        )
        out = self.run_preflight()
        self.assertIn("router.rs 未找到名为 router 或返回 Router 的函数", out)
        self.assertIn("顶层域 `user` 已 pub mod 但 router.rs 未 merge/引用", out)

    def test_use_outside_the_router_function_is_not_wiring(self):
        self.write(
            "router.rs", "pub fn app() -> Router {\n    Router::new().merge(user::router())\n}\n"
        )
        self.write(
            "routes/user/mod.rs",
            "mod detail;\nmod list;\nuse self::detail::DetailDto;\n\n"
            "pub fn router() -> Router {\n    Router::new().merge(list::router())\n}\n",
        )
        self.write(
            "routes/user/list.rs",
            "use super::detail::DetailDto;\n\n"
            'pub fn router() -> Router {\n    Router::new().route("/u", get(handler))\n}\n',
        )
        self.write("routes/user/detail.rs", "pub struct DetailDto;\n")
        out = self.run_preflight()
        self.assertIn("user/mod.rs：子域 `detail` 已声明但 router() 未接线", out)
        self.assertNotIn("子域 `list`", out)

    def test_split_domain_with_the_router_in_a_peer_file_is_still_checked(self):
        # layout §3：router() 拆到 mod router.rs 后，mod.rs 只剩声明与 pub use。
        # 接线证据必须来自 mod.rs 与同级文件，否则整个域被跳过、漏报未注册的子域。
        self.write("routes/mod.rs", "pub mod race;\n")
        self.write(
            "routes/race/mod.rs",
            "mod router;\nmod list;\nmod forgotten;\npub use router::router;\n",
        )
        self.write(
            "routes/race/router.rs",
            "pub fn router() -> Router {\n    Router::new().merge(list::router())\n}\n",
        )
        self.write("routes/race/list.rs", "pub fn list() -> Json<Value> { Json(Value::Null) }\n")
        self.write(
            "router.rs",
            "pub fn router() -> Router {\n    Router::new().merge(race::router())\n}\n",
        )
        out = self.run_preflight()
        self.assertIn("race/mod.rs：子域 `forgotten` 已声明但 router() 未接线", out)
        self.assertNotIn("子域 `router`", out)
        self.assertNotIn("子域 `list`", out)

    def test_reexporting_a_dto_is_not_wiring_evidence(self):
        # pub use detail::DetailDto 只导出类型，不代表 detail 的路由已接线。
        self.write(
            "router.rs",
            "pub fn router() -> Router {\n    Router::new().merge(user::router())\n}\n",
        )
        self.write(
            "routes/user/mod.rs",
            "mod detail;\nmod list;\npub use detail::DetailDto;\n\n"
            "pub fn router() -> Router {\n    Router::new().merge(list::router())\n}\n",
        )
        self.write(
            "routes/user/list.rs",
            'pub fn router() -> Router {\n    Router::new().route("/u", get(handler))\n}\n',
        )
        self.write("routes/user/detail.rs", "pub struct DetailDto;\n")
        out = self.run_preflight()
        self.assertIn("user/mod.rs：子域 `detail` 已声明但 router() 未接线", out)

    def test_reexporting_the_router_is_wiring_evidence(self):
        self.write(
            "router.rs",
            "pub fn router() -> Router {\n    Router::new().merge(user::router())\n}\n",
        )
        self.write(
            "routes/user/mod.rs",
            "mod detail;\nmod list;\npub use detail::router;\n"
            "pub use list::router as list_router;\n\n"
            "pub fn router() -> Router {\n    Router::new().merge(list::router())\n}\n",
        )
        self.write(
            "routes/user/list.rs",
            'pub fn router() -> Router {\n    Router::new().route("/u", get(handler))\n}\n',
        )
        self.write(
            "routes/user/detail.rs",
            'pub fn router() -> Router {\n    Router::new().route("/d", get(handler))\n}\n',
        )
        out = self.run_preflight()
        self.assertNotIn("子域 `detail`", out)
        self.assertNotIn("子域 `list`", out)

    def test_wrapped_reexport_of_the_router_is_wiring_evidence(self):
        # rustfmt folds a long pub use into multiple lines; it still registers
        # the sub-router and must not be reported as unwired.
        self.write(
            "router.rs",
            "pub fn router() -> Router {\n    Router::new().merge(user::router())\n}\n",
        )
        self.write(
            "routes/user/mod.rs",
            "mod detail;\nmod list;\n"
            "pub use detail::{\n    router,\n    DetailDto,\n};\n"
            "pub fn router() -> Router {\n    Router::new()\n}\n",
        )
        self.write(
            "routes/user/detail.rs",
            'pub fn router() -> Router {\n    Router::new().route("/d", get(handler))\n}\n',
        )
        out = self.run_preflight()
        self.assertNotIn("子域 `detail`", out)

    def test_helper_modules_are_exempt_at_the_top_level(self):
        self.write("routes/mod.rs", "pub mod user;\npub mod extract;\n")
        self.write(
            "router.rs",
            "pub fn router() -> Router {\n    Router::new().merge(user::router())\n}\n",
        )
        self.assertIn(
            "顶层域 `extract` 已 pub mod 但 router.rs 未 merge/引用", self.run_preflight()
        )
        self.assertNotIn("顶层域 `extract`", self.run_preflight(FSC_HELPER_MODULES="extract"))

    def test_writable_cte_with_a_dml_main_statement_is_not_flagged(self):
        self.write(
            "repo/write.rs",
            'const MOVE_SQL: &str = "WITH moved AS (DELETE FROM a RETURNING id) '
            'INSERT INTO b SELECT id FROM moved";\n',
        )
        self.assertIn("## CTE 主体 SELECT: PASS", self.run_preflight())

    def test_timestamp_with_time_zone_is_not_treated_as_a_cte(self):
        self.write(
            "repo/read.rs",
            'const TS_SQL: &str = "SELECT created_at::timestamp with time zone FROM t";\n',
        )
        self.assertIn("## CTE 主体 SELECT: PASS", self.run_preflight())

    def test_cte_without_a_main_statement_is_still_flagged(self):
        self.write("repo/bad.rs", 'const BAD_SQL: &str = "WITH x AS (SELECT 1)";\n')
        self.assertIn("BAD_SQL 含 WITH 但只有 1 个 SELECT", self.run_preflight())

    def test_router_method_inside_impl_is_not_wiring(self):
        self.write(
            "router.rs",
            "pub fn build_router() -> Router {\n    Router::new()\n}\n\n"
            "impl Builder {\n"
            "    fn router(&self) -> Router {\n"
            "        Router::new().merge(user::router())\n"
            "    }\n"
            "}\n",
        )
        out = self.run_preflight()
        self.assertIn("顶层域 `user` 已 pub mod 但 router.rs 未 merge/引用", out)

    def test_router_in_a_test_module_is_not_wiring(self):
        self.write(
            "router.rs",
            "pub fn router() -> Router {\n    Router::new()\n}\n\n"
            "#[cfg(test)]\nmod tests {\n"
            "    fn app() -> Router {\n        Router::new().merge(user::router())\n    }\n"
            "}\n",
        )
        out = self.run_preflight()
        self.assertIn("顶层域 `user` 已 pub mod 但 router.rs 未 merge/引用", out)

    def test_braces_in_comments_and_strings_do_not_end_the_body(self):
        self.write(
            "router.rs",
            "pub fn router() -> Router {\n"
            "    // closing } inside a comment\n"
            '    let _ = "}";\n'
            "    Router::new().merge(user::router())\n"
            "}\n",
        )
        out = self.run_preflight()
        self.assertIn("## 路由接线: PASS", out)

    def test_commented_out_merge_is_not_wiring(self):
        self.write(
            "router.rs",
            "pub fn router() -> Router {\n    Router::new() // .merge(user::router())\n}\n",
        )
        out = self.run_preflight()
        self.assertIn("顶层域 `user` 已 pub mod 但 router.rs 未 merge/引用", out)

    def test_case_count_matches_the_cases_that_run(self):
        self.write(
            "router.rs", "pub fn router() -> Router {\n    Router::new().merge(user::router())\n}\n"
        )
        for rel in ("a.json", "group/b.json", "group/deep/c.json"):
            path = self.cases / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps({"name": path.stem, "path": "/x"}), encoding="utf-8")
        out = self.run_preflight()
        self.assertIn("parity case 2 个", out)
        self.assertIn("case 嵌套超过一层，双跑不会执行: group/deep/c.json", out)

    def test_baseline_comparison_reads_fsc_recorded_dir(self):
        self.write(
            "router.rs", "pub fn router() -> Router {\n    Router::new().merge(user::router())\n}\n"
        )
        (self.cases / "a.json").write_text(json.dumps({"name": "a", "path": "/x"}), "utf-8")
        recorded = Path(self.tmp.name) / "shared-baseline"
        recorded.mkdir()
        (recorded / "manifest.json").write_text(json.dumps({"files": {"old": "0"}}), "utf-8")
        stale = "基线 case 集合与当前不一致"
        self.assertNotIn(stale, self.run_preflight())
        self.assertIn(stale, self.run_preflight(FSC_RECORDED_DIR=str(recorded)))

    def test_illegal_case_name_is_reported(self):
        self.write(
            "router.rs", "pub fn router() -> Router {\n    Router::new().merge(user::router())\n}\n"
        )
        (self.cases / "a.json").write_text(
            json.dumps({"name": "../../../escaped", "path": "/x"}), "utf-8"
        )
        out = self.run_preflight()
        self.assertIn("case 名称非法", out)

    def test_non_string_case_name_is_reported(self):
        (self.cases / "b.json").write_text(json.dumps({"name": 123, "path": "/x"}), "utf-8")
        out = self.run_preflight()
        self.assertIn("case 名称非法", out)
        self.assertNotIn("Traceback", out)


if __name__ == "__main__":
    unittest.main()
