# SPDX-License-Identifier: Apache-2.0
"""Run verify-docker.sh with a stand-in `docker` that records its arguments."""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = (
    Path(__file__).resolve().parents[1] / "x2rust" / "scripts" / "web-service" / "verify-docker.sh"
)
FAKE_DOCKER = '#!/bin/sh\nprintf "%s\\n" "$@" > "$FAKE_DOCKER_ARGS"\n'


@unittest.skipIf(os.name == "nt" or shutil.which("bash") is None, "needs a POSIX bash")
class VerifyDockerVolumesTest(unittest.TestCase):
    def run_script(self, action="check", env_text=None, **extra_env):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bin_dir = root / "bin"
            bin_dir.mkdir()
            docker = bin_dir / "docker"
            docker.write_text(FAKE_DOCKER, encoding="utf-8")
            docker.chmod(0o755)
            project = root / "rs"
            project.mkdir()
            env_file = root / "app.env"
            env_file.write_text(
                env_text
                if env_text is not None
                else "DATABASE_URI=postgres://u:p@localhost:5432/db\n",
                "utf-8",
            )
            args_file = root / "docker-args"
            env = {
                **os.environ,
                "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
                "FAKE_DOCKER_ARGS": str(args_file),
                "FSC_RS_ROOT": str(project),
                "FSC_ENV_FILE": str(env_file),
                "FSC_DOCKER_IMAGE": "rust:1.82-slim",
                "FSC_MIN_FREE_GB": "0",
                "FSC_PYTHON": sys.executable,
                "PYTHONDONTWRITEBYTECODE": "1",
            }
            for name in ("FSC_RUSTUP_VOLUME", "FSC_CARGO_HOME_IN", "FSC_RUSTUP_HOME_IN"):
                env.pop(name, None)
            env.update(extra_env)
            result = subprocess.run(
                ["bash", str(SCRIPT), action],
                capture_output=True,
                text=True,
                env=env,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            return args_file.read_text(encoding="utf-8").splitlines()

    @staticmethod
    def mounts(args):
        return [args[i + 1] for i, arg in enumerate(args) if arg == "-v"]

    def test_toolchain_directories_stay_with_the_image(self):
        mounts = self.mounts(self.run_script())
        targets = [m.split(":")[1] for m in mounts]
        self.assertIn("/usr/local/cargo/registry", targets)
        self.assertIn("/usr/local/cargo/git", targets)
        self.assertNotIn("/usr/local/cargo", targets)
        self.assertNotIn("/usr/local/rustup", targets)

    def test_rustup_volume_is_opt_in(self):
        mounts = self.mounts(self.run_script(FSC_RUSTUP_VOLUME="pinned-rustup"))
        self.assertIn("pinned-rustup:/usr/local/rustup", mounts)

    @staticmethod
    def inner_command(args):
        # The docker call ends with: <image> sh -c "<inner command>".
        return args[-1]

    def rewrite_env(self, env_text):
        """Run the container's .env rewrite on the given content and return the result."""
        args = self.run_script(env_text=env_text)
        inner = self.inner_command(args)
        start = inner.index("sed -E ")
        end = inner.index(" /tmp/app.env")
        sed = inner[start + len("sed -E ") : end]
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "app.env"
            dst = Path(tmp) / "test.env"
            src.write_text(env_text, encoding="utf-8")
            result = subprocess.run(
                ["bash", "-c", f"sed -E {sed} {src} > {dst}"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            return dst.read_text(encoding="utf-8")

    def test_env_rewrite_handles_portless_urls_and_host_values(self):
        rewritten = self.rewrite_env(
            "DATABASE_URI=postgresql+asyncpg://u:p@localhost:5432/db\n"
            "DATABASE_URI2=postgresql+asyncpg://u:p@localhost/db\n"
            "REDIS_URL=redis://127.0.0.1/0\n"
            "DB_HOST=localhost\n"
        )
        self.assertIn("postgresql+asyncpg://u:p@host.docker.internal:5432/db", rewritten)
        self.assertIn("postgresql+asyncpg://u:p@host.docker.internal/db", rewritten)
        self.assertIn("redis://host.docker.internal/0", rewritten)
        self.assertIn("DB_HOST=host.docker.internal", rewritten)

    def test_env_rewrite_handles_quoted_host_values(self):
        # _config._env_value accepts quoted dotenv values, so the container
        # rewrite must rewrite them too or the app still connects to itself.
        rewritten = self.rewrite_env(
            'DB_HOST="localhost"\nCACHE_HOST=\'127.0.0.1\'\n  export REDIS_HOST="localhost"\n'
        )
        self.assertIn('DB_HOST="host.docker.internal"', rewritten)
        self.assertIn("CACHE_HOST='host.docker.internal'", rewritten)
        self.assertIn('  export REDIS_HOST="host.docker.internal"', rewritten)

    def test_env_rewrite_leaves_other_text_alone(self):
        rewritten = self.rewrite_env("NAME=mylocalhost\nOTHER=localhostx\n")
        self.assertIn("NAME=mylocalhost", rewritten)
        self.assertIn("OTHER=localhostx", rewritten)

    def test_locked_is_used_when_a_lock_file_exists(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "rs"
            project.mkdir()
            (project / "Cargo.lock").write_text("", encoding="utf-8")
            args = self.run_script(FSC_RS_ROOT=str(project))
            self.assertIn("--locked", self.inner_command(args))

    def test_locked_can_be_switched_off(self):
        args = self.run_script(FSC_NO_LOCKED="1")
        self.assertNotIn("--locked", self.inner_command(args))

    def test_default_target_matches_the_official_image(self):
        args = self.run_script()
        self.assertIn("x86_64-unknown-linux-gnu", self.inner_command(args))

    def test_test_changed_skips_cargo_test_for_parity_only_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "rs"
            case = project / "crates" / "app" / "tests" / "parity" / "cases" / "c1.json"
            case.parent.mkdir(parents=True)
            case.write_text('{"name": "c1", "path": "/x"}\n', encoding="utf-8")
            subprocess.run(["git", "-C", str(project), "init", "-q"], check=True)
            subprocess.run(["git", "-C", str(project), "add", "-A"], check=True)
            subprocess.run(
                [
                    "git",
                    "-C",
                    str(project),
                    "-c",
                    "user.name=t",
                    "-c",
                    "user.email=t@example.com",
                    "commit",
                    "-qm",
                    "init",
                ],
                check=True,
            )
            case.write_text('{"name": "c1", "path": "/y"}\n', encoding="utf-8")
            args = self.run_script("test-changed", FSC_RS_ROOT=str(project))
            self.assertNotIn("cargo test", self.inner_command(args))


if __name__ == "__main__":
    unittest.main()
