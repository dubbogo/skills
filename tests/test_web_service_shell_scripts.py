# SPDX-License-Identifier: Apache-2.0
"""Run the web-service shell scripts against temporary projects and stand-in binaries."""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "x2rust" / "scripts" / "web-service"
FAKE_DOCKER = '#!/bin/sh\nprintf "%s\\n" "$@" > "$FAKE_DOCKER_ARGS"\n'
# Health probes ask for the status code only; case requests ask for the full response.
FAKE_CURL = """#!/bin/sh
for arg in "$@"; do
  if [ "$arg" = "%{http_code}" ]; then printf 200; exit 0; fi
done
printf 'HTTP/1.1 200 OK\\r\\ncontent-type: application/json\\r\\n\\r\\n{"ok":true}'
"""
# Same stub, but every case request is appended to a log file so the test can
# assert which URL and headers were actually sent.
FAKE_CURL_LOG = """#!/bin/sh
for arg in "$@"; do
  if [ "$arg" = "%{http_code}" ]; then printf 200; exit 0; fi
done
printf '%s\\n' "$*" >> "$FAKE_CURL_ARGS"
printf 'HTTP/1.1 200 OK\\r\\ncontent-type: application/json\\r\\n\\r\\n{"ok":true}'
"""


def write_executable(path, text):
    path.write_text(text, encoding="utf-8")
    path.chmod(0o755)


def base_env(bin_dir):
    env = {
        **os.environ,
        "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
        "FSC_PYTHON": sys.executable,
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONUTF8": "1",
    }
    for name in (
        "FSC_RS_ROOT",
        "FSC_CRATE",
        "FSC_CASES_DIR",
        "FSC_RECORDED_DIR",
        "FSC_ENV_FILE",
        "FSC_PRE_BUILD_HOOK",
        "FSC_BIND",
        "FSC_PORT",
        "FSC_EXEMPT",
        "FSC_MAX_LINES",
        "FSC_RUSTUP_VOLUME",
        "PWD",
    ):
        env.pop(name, None)
    return env


@unittest.skipIf(os.name == "nt" or shutil.which("bash") is None, "needs a POSIX bash")
class ParityShellTest(unittest.TestCase):
    def test_runs_every_step_with_fsc_rs_root_unset(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bin_dir = root / "bin"
            bin_dir.mkdir()
            write_executable(bin_dir / "curl", FAKE_CURL)
            project = root / "rs"
            shutil.copytree(SCRIPTS, project / "scripts")
            cases = project / "crates" / "app" / "tests" / "parity" / "cases"
            cases.mkdir(parents=True)
            (cases / "c1.json").write_text(
                json.dumps({"name": "c1", "path": "/x", "expected_status": 200}), "utf-8"
            )
            result = subprocess.run(
                ["bash", str(project / "scripts" / "parity.sh")],
                capture_output=True,
                text=True,
                encoding="utf-8",
                env=base_env(bin_dir),
                cwd=project,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("c1 (expect 200) saved", result.stdout)
            self.assertIn("契约对齐", result.stdout)

    def test_malformed_case_file_is_reported_with_its_path(self):
        # 坏掉的 case 文件必须点名，否则报告里只剩一个空名字。
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bin_dir = root / "bin"
            bin_dir.mkdir()
            write_executable(bin_dir / "curl", FAKE_CURL)
            project = root / "rs"
            shutil.copytree(SCRIPTS, project / "scripts")
            cases = project / "crates" / "app" / "tests" / "parity" / "cases"
            cases.mkdir(parents=True)
            (cases / "broken.json").write_text('{"name": "c1",}', encoding="utf-8")
            result = subprocess.run(
                ["bash", str(project / "scripts" / "parity.sh")],
                capture_output=True,
                text=True,
                encoding="utf-8",
                env=base_env(bin_dir),
                cwd=project,
                check=False,
            )
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            self.assertIn("broken.json", result.stderr)


@unittest.skipIf(os.name == "nt" or shutil.which("bash") is None, "needs a POSIX bash")
class ParityShellProjectTest(unittest.TestCase):
    """parity.sh 在真实项目布局下的行为：产物位置、写门禁、multipart、case 校验。"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.bin = self.root / "bin"
        self.bin.mkdir()
        self.args_file = self.root / "curl-args"
        write_executable(self.bin / "curl", FAKE_CURL_LOG)
        # 脚本放在项目外：产物必须跟着 FSC_RS_ROOT 走，而不是脚本父目录。
        self.tools = self.root / "tools"
        shutil.copytree(SCRIPTS, self.tools / "scripts")
        self.rs = self.root / "rs"
        self.cases = self.rs / "crates" / "app" / "tests" / "parity" / "cases"
        self.cases.mkdir(parents=True)

    def write_case(self, file_name, **fields):
        case = {"path": "/x", "expected_status": 200}
        case.update(fields)
        (self.cases / f"{file_name}.json").write_text(json.dumps(case), encoding="utf-8")

    def run_parity(self, *args, **extra_env):
        env = base_env(self.bin)
        env["FAKE_CURL_ARGS"] = str(self.args_file)
        env["FSC_RS_ROOT"] = str(self.rs)
        env.update(extra_env)
        return subprocess.run(
            ["bash", str(self.tools / "scripts" / "parity.sh"), *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=env,
            cwd=self.root,
            check=False,
        )

    def curl_requests(self):
        """One line per case request; the health probes never reach the log."""
        if not self.args_file.exists():
            return []
        return self.args_file.read_text(encoding="utf-8").splitlines()

    def run_dirs(self):
        return sorted((self.rs / "output" / "parity").glob("2*"))

    def test_run_output_is_written_under_fsc_rs_root(self):
        self.write_case("c1", name="c1")
        result = self.run_parity()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        runs = self.run_dirs()
        self.assertEqual(len(runs), 1, result.stdout)
        self.assertTrue((runs[0] / "c1.rs.txt").is_file())
        self.assertTrue((runs[0] / "c1.py.txt").is_file())
        # 脚本父目录下不能留下产物：record_parity_py.py 读的是 <FSC_RS_ROOT>/output/parity。
        self.assertFalse((self.tools / "output").exists())

    def test_replay_uses_the_frozen_python_responses(self):
        self.write_case("c1", name="c1")
        recorded = self.rs / "output" / "parity" / "recordings"
        recorded.mkdir(parents=True)
        (recorded / "c1.py.txt").write_text(
            'HTTP/1.1 200 OK\r\ncontent-type: application/json\r\n\r\n{"ok":true}',
            encoding="utf-8",
        )
        (recorded / "manifest.json").write_text(json.dumps({"files": ["c1"]}), encoding="utf-8")
        result = self.run_parity("--replay", FSC_SKIP_CHECK="1")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("契约对齐", result.stdout)
        # 只打 Rust 侧：探活请求不写日志，日志里应只有一条 case 请求。
        self.assertEqual(len(self.curl_requests()), 1, self.curl_requests())

    def test_non_get_case_needs_the_write_gate(self):
        self.write_case("c1", name="c1", method="POST")
        result = self.run_parity()
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("FSC_ALLOW_WRITES=1", result.stderr)
        self.assertEqual(self.curl_requests(), [])

        result = self.run_parity(FSC_ALLOW_WRITES="1")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_multipart_case_sends_the_generated_body(self):
        self.write_case(
            "up",
            name="up",
            method="POST",
            multipart={
                "fields": {"a": "1"},
                "file": {"field": "f", "filename": "a.txt", "content_text": "hello"},
            },
        )
        result = self.run_parity(FSC_ALLOW_WRITES="1")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        args = self.curl_requests()
        self.assertTrue(any("content-type: multipart/form-data" in a for a in args), args)
        self.assertTrue(any("--data-binary" in a for a in args), args)

    def test_invalid_multipart_definition_stops_the_run(self):
        self.write_case("up", name="up", method="POST", multipart=True)
        result = self.run_parity(FSC_ALLOW_WRITES="1")
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("multipart 定义非法", result.stderr)
        self.assertNotIn("up (expect 200) saved", result.stdout)

        self.write_case(
            "up",
            name="up",
            method="POST",
            multipart={"fields": {"a": "1"}, "file": {"content_text": "hello"}},
        )
        result = self.run_parity(FSC_ALLOW_WRITES="1")
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("filename", result.stderr)

    def test_case_name_with_path_traversal_is_rejected(self):
        self.write_case("evil", name="../../../escaped")
        result = self.run_parity()
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("case 名称非法", result.stderr)
        self.assertFalse((self.rs / "escaped.py.txt").exists())
        self.assertFalse((self.rs / "output" / "escaped.py.txt").exists())

    def test_non_string_case_name_is_rejected_cleanly(self):
        self.write_case("evil", name=123)
        result = self.run_parity()
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("case 名称非法", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_case_path_must_start_with_a_slash(self):
        self.write_case("c1", name="c1", path="@other.example/steal")
        result = self.run_parity()
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("path 必须以 / 开头", result.stderr)
        # 请求不能发出去，更不能发到别的 host。
        self.assertEqual(self.curl_requests(), [])

    def test_unset_header_variable_is_reported(self):
        self.write_case("c1", name="c1", headers={"Authorization": "Bearer ${FSC_UNSET_TOKEN}"})
        result = self.run_parity()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("FSC_UNSET_TOKEN", result.stderr)
        self.assertIn("WARN", result.stderr)
        self.assertIn("空凭据发出", result.stderr)
        self.assertNotIn("空值发出", result.stderr)

    def test_empty_header_variable_is_also_reported(self):
        # An exported-but-empty variable must warn too, otherwise setting it
        # empty silences the warning while the header becomes an empty credential.
        self.write_case("c1", name="c1", headers={"Authorization": "${FSC_EMPTY_TOKEN}"})
        result = self.run_parity(FSC_EMPTY_TOKEN="")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("FSC_EMPTY_TOKEN", result.stderr)
        self.assertIn("省略（不发送）", result.stderr)


@unittest.skipIf(os.name == "nt" or shutil.which("bash") is None, "needs a POSIX bash")
class VerifyDockerShellTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        bin_dir = self.root / "bin"
        bin_dir.mkdir()
        write_executable(bin_dir / "docker", FAKE_DOCKER)
        (self.root / "rs").mkdir()
        self.args_file = self.root / "docker-args"
        self.env = base_env(bin_dir)
        self.env.update(
            {
                "FAKE_DOCKER_ARGS": str(self.args_file),
                "FSC_RS_ROOT": str(self.root / "rs"),
                "FSC_DOCKER_IMAGE": "rust:1.82-slim",
                "FSC_MIN_FREE_GB": "0",
            }
        )

    def run_script(self, action="check", **extra_env):
        return subprocess.run(
            ["bash", str(SCRIPTS / "verify-docker.sh"), action],
            capture_output=True,
            text=True,
            encoding="utf-8",
            env={**self.env, **extra_env},
            cwd=self.root,
            check=False,
        )

    def docker_args(self):
        return self.args_file.read_text(encoding="utf-8").splitlines()

    def env_mount(self):
        args = self.docker_args()
        mounts = [args[i + 1] for i, arg in enumerate(args) if arg == "-v"]
        return next(m for m in mounts if m.endswith(":/tmp/app.env:ro"))

    def write_env_file(self, relative):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("DATABASE_URI=postgres://u:p@localhost:5432/db\n", encoding="utf-8")
        return path

    def test_hook_failure_reports_the_hook_exit_code(self):
        env_file = self.write_env_file("app.env")
        result = self.run_script(FSC_ENV_FILE=str(env_file), FSC_PRE_BUILD_HOOK="sh -c 'exit 3'")
        self.assertEqual(result.returncode, 1)
        self.assertIn("FSC_PRE_BUILD_HOOK 退出码 3", result.stderr)
        self.assertFalse(self.args_file.exists())

    def test_relative_env_file_is_mounted_by_absolute_path(self):
        env_file = self.write_env_file("py/app.env")
        result = self.run_script(FSC_ENV_FILE="py/app.env")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.env_mount(), f"{env_file}:/tmp/app.env:ro")

    def test_backslash_drive_path_is_normalised(self):
        # A directory literally named `C:` stands in for the drive, so the
        # backslash form resolves on any POSIX shell.
        env_file = self.write_env_file("C:/proj/app.env")
        result = self.run_script(FSC_ENV_FILE="C:\\proj\\app.env")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.env_mount(), f"{env_file}:/tmp/app.env:ro")

    def test_host_rewrite_matches_assignment_keys_only(self):
        # 取脚本里的 sed 表达式原文来跑，保证测的是真实改写规则而不是副本。
        script = (SCRIPTS / "verify-docker.sh").read_text(encoding="utf-8")
        exprs = re.findall(r'-e "s/(.+)/g"', script)
        self.assertTrue(exprs, "no sed rewrite expressions found")
        cmd = ["sed", "-E"]
        for expr in exprs:
            # 脚本里是 bash 双引号字符串，bash 会把 `\$` 还原成行尾锚点。
            cmd += ["-e", "s/" + expr.replace("\\$", "$") + "/g"]
        text = (
            "DB_HOST=localhost\n"
            "  export REDIS_HOST=127.0.0.1\n"
            "PASSWORD=DB_HOST=localhost\n"
            "CALLBACK_URL=https://example.test/?DB_HOST=localhost\n"
        )
        out = subprocess.run(
            cmd, input=text, capture_output=True, text=True, encoding="utf-8", check=True
        ).stdout
        self.assertIn("DB_HOST=host.docker.internal", out)
        self.assertIn("  export REDIS_HOST=host.docker.internal", out)
        self.assertIn("PASSWORD=DB_HOST=localhost", out)
        self.assertIn("CALLBACK_URL=https://example.test/?DB_HOST=localhost", out)

    def test_missing_env_file_fails_before_docker(self):
        result = self.run_script(FSC_ENV_FILE=str(self.root / "missing.env"))
        self.assertEqual(result.returncode, 1)
        self.assertIn("FSC_ENV_FILE 不存在", result.stderr)
        self.assertFalse(self.args_file.exists())

    def test_serve_uses_fsc_bind_when_set(self):
        env_file = self.write_env_file("app.env")
        result = self.run_script("serve", FSC_ENV_FILE=str(env_file))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("FSC_BIND=0.0.0.0:18080 cargo run", self.docker_args()[-1])

        result = self.run_script("serve", FSC_ENV_FILE=str(env_file), FSC_BIND="127.0.0.1:18080")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("FSC_BIND=127.0.0.1:18080 cargo run", self.docker_args()[-1])


@unittest.skipIf(os.name == "nt" or shutil.which("bash") is None, "needs a POSIX bash")
class LintStructureShellTest(unittest.TestCase):
    def run_lint(self, files, exempt):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root / "crates" / "app" / "src"
            for relative, lines in files.items():
                path = src / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("// x\n" * lines, encoding="utf-8")
            env = base_env(root)
            env["FSC_EXEMPT"] = exempt
            return subprocess.run(
                ["bash", str(SCRIPTS / "lint_structure.sh")],
                capture_output=True,
                text=True,
                encoding="utf-8",
                env=env,
                cwd=root,
                check=False,
            )

    def run_lint_with_content(self, files):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root / "crates" / "app" / "src"
            for relative, text in files.items():
                path = src / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, encoding="utf-8")
            env = base_env(root)
            env["FSC_EXEMPT"] = ""
            return subprocess.run(
                ["bash", str(SCRIPTS / "lint_structure.sh")],
                capture_output=True,
                text=True,
                encoding="utf-8",
                env=env,
                cwd=root,
                check=False,
            )

    # 「不做」行故意含 R6 的触发词：去掉注释剥离后 R6 必须报错，用例才有反证价值。
    HEADER = (
        "// 职责：示例\n// 不做：不写 async fn、不调 sqlx::query\n// 对应 Python：app/example.py\n"
    )

    def test_r6_ignores_the_r9_header_comment(self):
        result = self.run_lint_with_content(
            {
                "routes/mod.rs": self.HEADER + "pub mod user;\n",
            }
        )
        self.assertNotIn("FAIL: mod.rs 含逻辑", result.stdout)
        self.assertIn("OK: 所有 mod.rs 只做声明", result.stdout)

    def test_r6_still_reports_real_logic_in_a_mod_rs(self):
        result = self.run_lint_with_content(
            {
                "routes/mod.rs": self.HEADER
                + "pub async fn router() -> Router { Router::new() }\n",
            }
        )
        self.assertIn("FAIL: mod.rs 含逻辑（应移入子模块）", result.stdout)

    def test_r2_counts_a_signature_wrapped_by_rustfmt(self):
        result = self.run_lint_with_content(
            {
                "services/list.rs": self.HEADER + "pub async fn list_users(\n"
                "    pool: &PgPool,\n"
                "    query: ListUsersQuery,\n"
                ") -> Result<Value, AppError> {\n"
                "    todo!()\n"
                "}\n"
                "pub fn one_user() -> Result<Value, AppError> {\n"
                "    todo!()\n"
                "}\n",
            }
        )
        self.assertIn("R2 service 返回 Result<Value>: 2 个函数", result.stdout)

    def test_r2_ignores_a_service_that_does_not_return_value(self):
        result = self.run_lint_with_content(
            {
                "services/list.rs": self.HEADER + "pub async fn list_users(\n"
                "    pool: &PgPool,\n"
                ") -> Result<Page<RowOut>, AppError> {\n"
                "    todo!()\n"
                "}\n",
            }
        )
        self.assertIn("R2 service 返回 Result<Value>: 0 个函数", result.stdout)

    def test_line_limit_keeps_paths_with_spaces_whole(self):
        files = {"my dir/big file.rs": 900, "my other.rs": 900}
        # A path with spaces is registered on its own line.
        result = self.run_lint(files, exempt="my dir/big file.rs\n")
        self.assertIn("WARN: 已登记豁免 900 行 crates/app/src/my dir/big file.rs", result.stdout)
        self.assertIn("FAIL: 超线 900 行 crates/app/src/my other.rs", result.stdout)
        self.assertEqual(result.returncode, 1)

        # Space-separated, the same value names three paths, none of which exists.
        result = self.run_lint(files, exempt="my dir/big file.rs")
        self.assertIn("FAIL: 超线 900 行 crates/app/src/my dir/big file.rs", result.stdout)
        self.assertNotIn("已登记豁免", result.stdout)

    def test_space_separated_exemptions_match_whole_paths(self):
        result = self.run_lint({"a.rs": 900, "big/a.rs": 900, "b.rs": 900}, exempt="big/a.rs b.rs")
        self.assertIn("WARN: 已登记豁免 900 行 crates/app/src/big/a.rs", result.stdout)
        self.assertIn("WARN: 已登记豁免 900 行 crates/app/src/b.rs", result.stdout)
        self.assertIn("FAIL: 超线 900 行 crates/app/src/a.rs", result.stdout)


if __name__ == "__main__":
    unittest.main()
