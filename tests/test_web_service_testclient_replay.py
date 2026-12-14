# SPDX-License-Identifier: Apache-2.0
"""Run the in-process recorders of the web-service profile against stub modules.

`record_parity_py.py testclient` and the golden export template import FastAPI and
SQLAlchemy from the target project; the stubs stand in for them, so recording and the
comparison with a frozen baseline run without a database or a web stack.
"""

import json
import os
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

PROFILE = Path(__file__).resolve().parents[1] / "x2rust"
SCRIPT = PROFILE / "scripts" / "web-service" / "record_parity_py.py"
TEMPLATE = PROFILE / "assets" / "web-service" / "golden_export_template.py"

STUBS = {
    "fastapi/__init__.py": """
        class FastAPI:
            pass
    """,
    "fastapi/testclient.py": """
        class TestClient:
            def __init__(self, app, raise_server_exceptions=True):
                self.app = app

            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

            def request(self, method, path, **kwargs):
                return self.app(method, path)
    """,
    "sqlalchemy/__init__.py": "",
    "sqlalchemy/ext/__init__.py": "",
    "sqlalchemy/ext/asyncio.py": """
        def create_async_engine(uri, **kwargs):
            return object()

        def async_sessionmaker(engine, **kwargs):
            return object()
    """,
}

# The hook serves one response per path; bodies are bytes, like httpx's `content`.
HOOK = """
    class Headers:
        def __init__(self, items):
            self._items = items

        def multi_items(self):
            return list(self._items)

        def items(self):
            joined = {}
            for key, value in self._items:
                joined[key] = joined[key] + ", " + value if key in joined else value
            return list(joined.items())


    class Response:
        def __init__(self, headers, content):
            self.status_code = 200
            self.headers = Headers(headers)
            self.content = content
            self.text = content.decode("utf-8", "replace")


    RESPONSES = {
        "/bytes": Response([("content-type", "application/octet-stream")], b"ok\\xfe"),
        "/cookies": Response(
            [("content-type", "application/json"), ("set-cookie", "a=1"), ("set-cookie", "s=X")],
            b'{"id":1}',
        ),
        "/ordered": Response([("content-type", "application/json")], b'{"id":1,"name":"x"}'),
    }


    def build_app(factory, cfg):
        return (lambda method, path: RESPONSES[path]), ["r1"], []
"""


class TestclientReplayTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        stubs = self.root / "stubs"
        for name, body in STUBS.items():
            path = stubs / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(textwrap.dedent(body), encoding="utf-8")
        self.hook = self.root / "hook.py"
        self.hook.write_text(textwrap.dedent(HOOK), encoding="utf-8")
        (self.root / "py").mkdir()
        self.env_file = self.root / "app.env"
        self.env_file.write_text("DATABASE_URI=postgresql+asyncpg://u:p@h/db\n", encoding="utf-8")
        self.rs = self.root / "rs"
        self.cases = self.rs / "crates" / "app" / "tests" / "parity" / "cases"
        self.cases.mkdir(parents=True)
        self.recordings = self.rs / "output" / "parity" / "recordings"
        self.recordings.mkdir(parents=True)
        self.stubs = stubs

    def case(self, name, path):
        case = {"name": name, "path": path, "expected_status": 200}
        (self.cases / f"{name}.json").write_text(json.dumps(case), encoding="utf-8")

    def write_case(self, case):
        (self.cases / f"{case['name']}.json").write_text(json.dumps(case), encoding="utf-8")

    def baseline(self, name, raw: bytes):
        (self.recordings / f"{name}.py.txt").write_bytes(raw)

    def run_testclient(self, promote=False, **extra_env):
        env = {
            **os.environ,
            "FSC_RS_ROOT": str(self.rs),
            "FSC_PY_REF": str(self.root / "py"),
            "FSC_ENV_FILE": str(self.env_file),
            "FSC_TESTCLIENT_HOOK": str(self.hook),
            "PYTHONPATH": str(self.stubs),
            "PYTHONUTF8": "1",
            "PYTHONDONTWRITEBYTECODE": "1",
        }
        env.pop("FSC_CASES_DIR", None)
        env.pop("FSC_CRATE", None)
        env.update(extra_env)
        args = [sys.executable, str(SCRIPT), "testclient"]
        if promote:
            args.append("--promote")
        return subprocess.run(
            args,
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=env,
            check=False,
        )

    def recording(self, name) -> bytes:
        (run,) = (self.rs / "output" / "parity").glob("testclient-*")
        return (run / f"{name}.py.txt").read_bytes()

    def test_non_utf8_body_difference_is_reported(self):
        self.case("c1", "/bytes")
        self.baseline("c1", b"HTTP/1.1 200 OK\ncontent-type: application/octet-stream\n\nok\xff")
        result = self.run_testclient()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("契约差异 1", result.stdout)
        self.assertIn("DIFF c1", result.stdout)

    def test_recording_keeps_the_response_bytes(self):
        self.case("c1", "/bytes")
        self.baseline("c1", b"HTTP/1.1 200 OK\ncontent-type: application/octet-stream\n\nok\xfe")
        result = self.run_testclient()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("一致 1", result.stdout)
        self.assertTrue(self.recording("c1").endswith(b"\n\nok\xfe"))

    def test_baseline_with_joined_duplicate_headers_agrees(self):
        self.case("c1", "/cookies")
        self.baseline(
            "c1",
            b'HTTP/1.1 200 OK\ncontent-type: application/json\nset-cookie: a=1, s=X\n\n{"id":1}',
        )
        result = self.run_testclient()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("一致 1", result.stdout)
        self.assertIn(b"set-cookie: a=1\nset-cookie: s=X\n", self.recording("c1"))

    def test_key_order_drift_is_reported(self):
        # 键顺序默认属于契约：旧实现按排序后的键比较，字段重排会被判成一致。
        self.case("c1", "/ordered")
        self.baseline(
            "c1",
            b'HTTP/1.1 200 OK\ncontent-type: application/json\n\n{"name":"x","id":1}',
        )
        result = self.run_testclient()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("契约差异 1", result.stdout)
        self.assertIn("键顺序不一致", result.stdout)

    def test_key_order_drift_blocks_promote(self):
        self.case("c1", "/ordered")
        self.baseline(
            "c1",
            b'HTTP/1.1 200 OK\ncontent-type: application/json\n\n{"name":"x","id":1}',
        )
        result = self.run_testclient(promote=True)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("拒绝 --promote", result.stderr)

    def test_ignore_key_order_allows_the_promote(self):
        self.write_case(
            {
                "name": "c1",
                "path": "/ordered",
                "expected_status": 200,
                "ignore_key_order": True,
            }
        )
        self.baseline(
            "c1",
            b'HTTP/1.1 200 OK\ncontent-type: application/json\n\n{"name":"x","id":1}',
        )
        result = self.run_testclient(promote=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("一致 1", result.stdout)

    def test_malformed_case_file_names_the_file(self):
        # 坏掉的 case 文件不能被静默跳过：它会从比对范围里消失，
        # 最后只剩一句「全部 case A=0」。
        (self.cases / "broken.json").write_text('{"name": "c1",}', encoding="utf-8")
        result = self.run_testclient()
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn("broken.json", result.stderr)
        self.assertIn("无法解析", result.stderr)

    def test_case_file_that_is_not_an_object_names_the_file(self):
        (self.cases / "list.json").write_text("[]", encoding="utf-8")
        result = self.run_testclient()
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn("list.json", result.stderr)
        self.assertIn("JSON 对象", result.stderr)

    def test_non_get_case_needs_the_write_gate(self):
        self.write_case(
            {"name": "c1", "path": "/ordered", "method": "POST", "expected_status": 200}
        )
        result = self.run_testclient()
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("FSC_ALLOW_WRITES=1", result.stderr)

        result = self.run_testclient(FSC_ALLOW_WRITES="1")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("新增 1", result.stdout)

    def test_golden_template_records_duplicate_headers_on_separate_lines(self):
        probe = textwrap.dedent(
            f"""
            import importlib.util, sys
            sys.path[:0] = [{str(SCRIPT.parent)!r}, {str(self.stubs)!r}, {str(self.root)!r}]
            spec = importlib.util.spec_from_file_location("template", {str(TEMPLATE)!r})
            template = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(template)
            import hook
            r = hook.RESPONSES["/cookies"]
            sys.stdout.buffer.write(template.raw_from_response(r.status_code, r.headers, r.content))
            """
        )
        env = {
            **os.environ,
            "FSC_RS_ROOT": str(self.rs),
            "FSC_PY_REF": str(self.root / "py"),
            "PYTHONUTF8": "1",
            "PYTHONDONTWRITEBYTECODE": "1",
        }
        result = subprocess.run(
            [sys.executable, "-c", probe],
            capture_output=True,
            env=env,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(b"set-cookie: a=1\nset-cookie: s=X\n", result.stdout)

    def test_golden_template_keeps_the_response_bytes(self):
        # r.text 会把非法字节换成 U+FFFD，录下的就不再是服务返回的内容；
        # Rust 侧按字节录，两侧会假不一致。
        probe = textwrap.dedent(
            f"""
            import importlib.util, sys
            sys.path[:0] = [{str(SCRIPT.parent)!r}, {str(self.stubs)!r}, {str(self.root)!r}]
            spec = importlib.util.spec_from_file_location("template", {str(TEMPLATE)!r})
            template = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(template)
            import hook
            r = hook.RESPONSES["/bytes"]
            sys.stdout.buffer.write(template.raw_from_response(r.status_code, r.headers, r.content))
            """
        )
        env = {
            **os.environ,
            "FSC_RS_ROOT": str(self.rs),
            "FSC_PY_REF": str(self.root / "py"),
            "PYTHONUTF8": "1",
            "PYTHONDONTWRITEBYTECODE": "1",
        }
        result = subprocess.run(
            [sys.executable, "-c", probe],
            capture_output=True,
            text=False,
            env=env,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(result.stdout.endswith(b"ok\xfe"), result.stdout)

    def test_golden_template_uses_the_shared_uri_helper_and_a_scratch_directory(self):
        # 1) DATABASE_URI 必须走 _config.asyncpg_engine_uri：.split("?")[0] 会丢掉
        #    sslmode（asyncpg 回落到 prefer），裸 postgres:// 还会让 SQLAlchemy 找不到方言。
        # 2) 冻结基线不归模板写：直接写 recorded_dir() 会让 check 报「基线文件缺失或
        #    被改动」，回放也会拒绝这份基线。
        source = TEMPLATE.read_text(encoding="utf-8")
        self.assertIn("asyncpg_engine_uri", source)
        self.assertNotIn('cfg["DATABASE_URI"].split', source)
        self.assertNotIn("recorded_dir", source)
        self.assertIn("golden-snapshots", source)
        # 快照目录必须在 output/parity 之外，否则 record 的 pick_source 会选中它。
        self.assertIn('"output" / "golden-snapshots"', source)
        self.assertNotIn('"parity" / "golden-snapshots"', source)


if __name__ == "__main__":
    unittest.main()
