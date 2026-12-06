# SPDX-License-Identifier: Apache-2.0
"""Exercise the pure helpers of compress-wsl's script without touching WSL."""

import importlib.util
import unittest
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[1]
SCRIPT = REPOSITORY / "compress-wsl" / "assets" / "compress_wsl.py"


def load_compress_wsl():
    spec = importlib.util.spec_from_file_location("compress_wsl", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class DecodeWslOutputTest(unittest.TestCase):
    """wsl.exe 在 Windows 上输出 UTF-16LE 并夹带空字节；老版本回退 UTF-8。"""

    def setUp(self):
        self.module = load_compress_wsl()

    def test_decodes_utf16le_with_nul_bytes(self):
        raw = "Ubuntu\r\nDebian\r\n".encode("utf-16le")
        self.assertEqual(self.module.decode_wsl_output(raw), ["Ubuntu", "Debian"])

    def test_decodes_utf8_fallback(self):
        raw = b"Ubuntu\r\nDebian\r\n"
        self.assertEqual(self.module.decode_wsl_output(raw), ["Ubuntu", "Debian"])

    def test_strips_stray_nul_characters_and_blank_lines(self):
        raw = "Ubuntu\x00\r\n\r\n\x00\r\n".encode("utf-16le")
        self.assertEqual(self.module.decode_wsl_output(raw), ["Ubuntu"])

    def test_empty_output_yields_no_lines(self):
        self.assertEqual(self.module.decode_wsl_output(b""), [])


class ParseDefaultUserTest(unittest.TestCase):
    """default= 只认非注释行的行首；空配置必须返回 None。"""

    def setUp(self):
        self.module = load_compress_wsl()

    def test_reads_default_under_user_section(self):
        conf = "[boot]\nsystemd=true\n\n[user]\ndefault=alex\n"
        self.assertEqual(self.module.parse_default_user(conf), "alex")

    def test_ignores_commented_and_indented_continuation_lines(self):
        conf = "# default=ghost\n[nouser]\n#default=still-ghost\n"
        self.assertIsNone(self.module.parse_default_user(conf))

    def test_empty_conf_has_no_default_user(self):
        self.assertIsNone(self.module.parse_default_user(""))
        self.assertIsNone(self.module.parse_default_user("[user]\n"))


class NormalizeBasePathTest(unittest.TestCase):
    """注册表 BasePath 带 \\??\\ 前缀与尾部反斜杠；导入与 wsl --import 都要普通路径。"""

    def setUp(self):
        self.module = load_compress_wsl()

    def test_strips_unc_device_prefix(self):
        self.assertEqual(self.module.normalize_base_path(r"\\?\D:\WSL\Ubuntu"), r"D:\WSL\Ubuntu")

    def test_keeps_plain_path_unchanged(self):
        self.assertEqual(self.module.normalize_base_path(r"D:\WSL\Ubuntu"), r"D:\WSL\Ubuntu")

    def test_trims_trailing_backslash(self):
        self.assertEqual(self.module.normalize_base_path("D:\\WSL\\Ubuntu\\"), "D:\\WSL\\Ubuntu")


class EstimateRequiredGbTest(unittest.TestCase):
    """空间需求按发行版实际用量 × 1.3 估算，不按 vhdx 体积。"""

    def setUp(self):
        self.module = load_compress_wsl()

    def test_scales_used_size_by_factor(self):
        # 100 GB 已用 = 100 * 1024 * 1024 KB
        self.assertEqual(self.module.estimate_required_gb(100 * 1024 * 1024), 130.0)

    def test_small_used_size_rounds_to_one_decimal(self):
        self.assertEqual(self.module.estimate_required_gb(1024), 0.0)

    def test_custom_factor(self):
        self.assertEqual(self.module.estimate_required_gb(1024 * 1024, factor=2.0), 2.0)


class EnsureDefaultUserTest(unittest.TestCase):
    """已有 default= 时不动 wsl.conf；缺失且给了用户名才追加该段。"""

    def setUp(self):
        self.module = load_compress_wsl()
        self.appended: list[str] = []
        self.original = self.module.run_bash

    def tearDown(self):
        self.module.run_bash = self.original

    def _capture(self, distro, script):
        self.appended.append((distro, script))

    def test_existing_default_user_is_left_alone(self):
        self.module.run_bash = self._capture
        self.module.ensure_default_user("Ubuntu", "[user]\ndefault=alex\n", None)
        self.assertEqual(self.appended, [])

    def test_missing_default_appends_user_section(self):
        self.module.run_bash = self._capture
        self.module.ensure_default_user("Ubuntu", "[boot]\nsystemd=true\n", "alex")
        self.assertEqual(len(self.appended), 1)
        distro, script = self.appended[0]
        self.assertEqual(distro, "Ubuntu")
        self.assertIn("default=alex", script)
        self.assertIn(">>", script)  # 追加而非覆盖，保住 boot/automount 等段

    def test_missing_default_without_user_warns_only(self):
        self.module.run_bash = self._capture
        self.module.ensure_default_user("Ubuntu", "", None)
        self.assertEqual(self.appended, [])


class RejectDockerDesktopTest(unittest.TestCase):
    """docker-desktop 发行版由 Docker Desktop 自管，入口必须拒绝。"""

    def setUp(self):
        self.module = load_compress_wsl()

    def test_main_exits_on_docker_desktop(self):
        with self.assertRaises(SystemExit):
            self.module.main(["--distro", "docker-desktop"])

    def test_main_exits_off_windows(self):
        original_platform = self.module.sys.platform
        self.module.sys.platform = "linux"
        try:
            with self.assertRaises(SystemExit):
                self.module.main(["--distro", "Ubuntu"])
        finally:
            self.module.sys.platform = original_platform


if __name__ == "__main__":
    unittest.main()
