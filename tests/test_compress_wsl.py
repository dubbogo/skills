# SPDX-License-Identifier: Apache-2.0
"""Exercise the pure helpers of compress-wsl's script without touching WSL."""

import contextlib
import importlib.util
import io
import tarfile
import tempfile
import unittest
from pathlib import Path
from unittest import mock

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

    def test_text_decoder_preserves_blank_lines_for_backup(self):
        # 备份 /etc/wsl.conf 必须原样保留空行与缩进，不能走去空行的行解析。
        raw = "[boot]\n\nsystemd=true\n".encode("utf-16le")
        self.assertEqual(self.module.decode_wsl_text(raw), "[boot]\n\nsystemd=true\n")


class ParseDefaultUserTest(unittest.TestCase):
    """default= 只认 [user] 段内的键；注释段与其他段不能冒充。"""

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

    def test_default_in_other_section_is_not_the_login_user(self):
        conf = "[boot]\ndefault=ghost\n[user]\n"
        self.assertIsNone(self.module.parse_default_user(conf))

    def test_hyphenated_username_is_read(self):
        self.assertEqual(self.module.parse_default_user("[user]\ndefault=jane-doe\n"), "jane-doe")

    def test_inline_comment_is_not_part_of_the_username(self):
        self.assertEqual(self.module.parse_default_user("[user]\ndefault=alex  # login\n"), "alex")


class AppendDefaultUserTest(unittest.TestCase):
    """补写只增加 default 键，绝不产生重复的 [user] 段或丢其他段。"""

    def setUp(self):
        self.module = load_compress_wsl()

    def test_appends_new_section_when_missing(self):
        text = self.module.append_default_user("[boot]\nsystemd=true\n", "alex")
        self.assertIn("[user]\ndefault=alex", text)
        self.assertTrue(text.startswith("[boot]\nsystemd=true\n"))
        self.assertEqual(text.count("[user]"), 1)

    def test_inserts_into_existing_user_section_without_duplicating_it(self):
        text = self.module.append_default_user("[user]\n\n[boot]\nsystemd=true\n", "alex")
        self.assertEqual(text.count("[user]"), 1)
        self.assertIn("default=alex", text)
        self.assertIn("[boot]\nsystemd=true", text)

    def test_handles_conf_without_trailing_newline(self):
        text = self.module.append_default_user("[boot]\nsystemd=true", "alex")
        self.assertIn("[user]\ndefault=alex", text)

    def test_empty_conf_gets_a_section(self):
        self.assertEqual(self.module.append_default_user("", "alex"), "[user]\ndefault=alex\n")

    def test_empty_default_value_is_replaced_not_duplicated(self):
        # `default=` 的空值让 parse_default_user 返回 None，调用方会走补写分支；
        # 若这里只是插入，段内会出现两个 default 键，解析器可能取到空值而仍进 root。
        text = self.module.append_default_user("[user]\ndefault=\n", "alex")
        self.assertEqual(text.count("default"), 1)
        self.assertIn("[user]\ndefault=alex\n", text)
        self.assertEqual(self.module.parse_default_user(text), "alex")

    def test_existing_default_value_is_replaced_in_place(self):
        text = self.module.append_default_user("[user]\ndefault=old\n", "alex")
        self.assertEqual(text.count("default"), 1)
        self.assertIn("[user]\ndefault=alex\n", text)

    def test_replace_keeps_the_rest_of_the_user_section(self):
        text = self.module.append_default_user(
            "[boot]\nsystemd=true\n\n[user]\ndefault=\nappendWindowsPath=false\n", "alex"
        )
        self.assertEqual(text.count("default"), 1)
        self.assertIn("appendWindowsPath=false", text)
        self.assertIn("[boot]\nsystemd=true", text)


class ValidUsernameTest(unittest.TestCase):
    """默认用户要写进 wsl.conf，必须挡住能注入额外配置行的字符。"""

    def setUp(self):
        self.module = load_compress_wsl()

    def test_accepts_plain_usernames(self):
        for name in ("alex", "jane-doe", "user_1", "_svc"):
            self.assertTrue(self.module.valid_username(name), name)

    def test_rejects_injection_and_newlines(self):
        for name in ("", "alex\n[network]", "alex\n", "a b", "1alex", "alex]", "root;"):
            self.assertFalse(self.module.valid_username(name), repr(name))


class TarFloorTest(unittest.TestCase):
    """tar 下限默认随实际用量缩放，固定阈值会误拒小发行版。"""

    def setUp(self):
        self.module = load_compress_wsl()

    def test_floor_scales_with_used_size(self):
        self.assertEqual(self.module.tar_floor_gb(40.0, 0.0), 20.0)

    def test_user_floor_wins_when_higher(self):
        self.assertEqual(self.module.tar_floor_gb(2.0, 5.0), 5.0)

    def test_tiny_distro_still_has_a_guard(self):
        self.assertEqual(self.module.tar_floor_gb(0.0, 0.0), 0.05)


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


class SpaceRequirementsTest(unittest.TestCase):
    """备份与导入同卷时的空间需求按 export → unregister → import 时序核算。"""

    def setUp(self):
        self.module = load_compress_wsl()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def _volume(self, path):
        return self.module.volume_of(path)[0]

    def test_same_non_original_volume_requires_both_artifacts(self):
        backup = self.root / "backup"
        imported = self.root / "imported"
        requirements = self.module.space_requirements(backup, imported, 52.0)
        self.assertEqual(list(requirements.values()), [104.0])

    def test_new_destination_backtracks_to_existing_ancestor(self):
        # 导入目录尚不存在时不能抛 FileNotFoundError，应回溯到最近的已存在祖先。
        requirements = self.module.space_requirements(
            self.root / "backup", self.root / "not" / "yet" / "created", 52.0
        )
        self.assertEqual(len(requirements), 1)

    def test_unregister_frees_the_original_volume(self):
        # 默认路径：备份与导入都在原卷，注销会先删旧 vhdx，新 vhdx 复用其空间，
        # 不应被抬高成 2 倍需求而误挡合法流程。
        backup = self.root / "backup"
        imported = self.root / "imported"
        volume = self._volume(imported)
        requirements = self.module.space_requirements(backup, imported, 52.0, freed_volume=volume)
        self.assertEqual(list(requirements.values()), [52.0])


class QuoteWindowsArgTest(unittest.TestCase):
    """恢复命令里的路径含空格时必须保持单个参数。"""

    def setUp(self):
        self.module = load_compress_wsl()

    def test_plain_value_is_left_alone(self):
        self.assertEqual(self.module.quote_windows_arg(r"D:\WSL\Ubuntu"), r"D:\WSL\Ubuntu")

    def test_value_with_space_is_quoted(self):
        self.assertEqual(
            self.module.quote_windows_arg(r"C:\Users\Jane Doe\WSL\Ubuntu"),
            '"C:\\Users\\Jane Doe\\WSL\\Ubuntu"',
        )

    def test_recovery_command_quotes_every_path(self):
        command = self.module.recovery_command(
            "Ubuntu", r"C:\Users\Jane Doe\WSL\Ubuntu", r"E:\back up\Ubuntu.tar"
        )
        self.assertIn('"C:\\Users\\Jane Doe\\WSL\\Ubuntu"', command)
        self.assertIn('"E:\\back up\\Ubuntu.tar"', command)
        self.assertTrue(command.endswith("--version 2"))

    def test_trailing_backslash_is_doubled_before_closing_quote(self):
        # `"D:\My WSL\"` 的闭合引号会被 `\"` 吞掉，后续参数全部并进同一个值。
        quoted = self.module.quote_windows_arg("D:\\My WSL\\")
        self.assertEqual(quoted, '"D:\\My WSL\\\\"')
        self.assertTrue(quoted.endswith('\\\\"'))

    def test_two_trailing_backslashes_are_doubled_too(self):
        self.assertEqual(self.module.quote_windows_arg("D:\\My WSL\\\\"), '"D:\\My WSL\\\\\\\\"')

    def test_recovery_command_survives_trailing_backslash(self):
        command = self.module.recovery_command("Ubuntu", "D:\\My WSL\\", r"D:\back up\a.tar")
        self.assertIn('"D:\\My WSL\\\\"', command)
        self.assertTrue(command.endswith("--version 2"))


class EnsureDefaultUserTest(unittest.TestCase):
    """已有 default= 时不动 wsl.conf；缺失且给了用户名才补写该键。"""

    def setUp(self):
        self.module = load_compress_wsl()
        self.written: list[str] = []
        self.original = self.module.write_wsl_conf

    def tearDown(self):
        self.module.write_wsl_conf = self.original

    def _capture(self, distro, content):
        self.written.append(content)

    def test_existing_default_user_is_left_alone(self):
        self.module.write_wsl_conf = self._capture
        self.module.ensure_default_user("Ubuntu", "[user]\ndefault=alex\n", None)
        self.assertEqual(self.written, [])

    def test_missing_default_writes_user_key(self):
        self.module.write_wsl_conf = self._capture
        self.module.ensure_default_user("Ubuntu", "[boot]\nsystemd=true\n", "alex")
        self.assertEqual(len(self.written), 1)
        self.assertIn("default=alex", self.written[0])
        self.assertIn("[boot]\nsystemd=true", self.written[0])

    def test_missing_default_without_user_warns_only(self):
        self.module.write_wsl_conf = self._capture
        self.module.ensure_default_user("Ubuntu", "", None)
        self.assertEqual(self.written, [])

    def test_empty_default_value_is_replaced_through_the_real_entrypoint(self):
        # 触发路径：`default=` 空值让 parse_default_user 返回 None，于是会写回配置。
        # 写回的内容里必须只有一个 default 键，否则解析器可能取到空值而仍进 root。
        self.module.write_wsl_conf = self._capture
        self.module.ensure_default_user("Ubuntu", "[user]\ndefault=\n", "alex")
        self.assertEqual(len(self.written), 1)
        self.assertEqual(self.written[0].count("default"), 1)
        self.assertEqual(self.module.parse_default_user(self.written[0]), "alex")


class RejectDockerDesktopTest(unittest.TestCase):
    """docker-desktop 发行版由 Docker Desktop 自管，入口必须拒绝。"""

    def setUp(self):
        self.module = load_compress_wsl()
        self.original_platform = self.module.sys.platform

    def tearDown(self):
        self.module.sys.platform = self.original_platform

    def test_main_exits_on_docker_desktop(self):
        # 伪装成 Windows，否则平台检查会先退出，测不到 docker-desktop 拒绝分支。
        self.module.sys.platform = "win32"

        def forbidden(*args, **kwargs):
            raise AssertionError("list_distros() must not run for a refused distro")

        self.module.list_distros = forbidden
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr):
            with self.assertRaises(SystemExit) as raised:
                self.module.main(["--distro", "docker-desktop"])
        self.assertEqual(raised.exception.code, 1)
        self.assertIn("docker-desktop", stderr.getvalue())
        self.assertIn("Docker Desktop", stderr.getvalue())

    def test_main_exits_off_windows(self):
        self.module.sys.platform = "linux"
        with self.assertRaises(SystemExit):
            self.module.main(["--distro", "Ubuntu"])


class FixedDriveTest(unittest.TestCase):
    """换盘建议只应枚举固定盘，映射盘与可移动盘要排除。"""

    def setUp(self):
        self.module = load_compress_wsl()

    def test_non_windows_falls_back_to_existence(self):
        with mock.patch.object(self.module.sys, "platform", "linux"):
            self.assertTrue(self.module.is_fixed_drive("C:\\"))

    def test_fixed_drive_is_accepted(self):
        fake = mock.MagicMock()
        fake.windll.kernel32.GetDriveTypeW.return_value = 3  # DRIVE_FIXED
        with (
            mock.patch.object(self.module.sys, "platform", "win32"),
            mock.patch.dict("sys.modules", {"ctypes": fake}),
        ):
            self.assertTrue(self.module.is_fixed_drive("D:\\"))
        fake.windll.kernel32.GetDriveTypeW.assert_called_once_with("D:\\")

    def test_removable_and_mapped_drives_are_rejected(self):
        fake = mock.MagicMock()
        for drive_type in (2, 4):  # DRIVE_REMOVABLE, DRIVE_REMOTE
            fake.windll.kernel32.GetDriveTypeW.return_value = drive_type
            with (
                mock.patch.object(self.module.sys, "platform", "win32"),
                mock.patch.dict("sys.modules", {"ctypes": fake}),
            ):
                self.assertFalse(self.module.is_fixed_drive("E:\\"))

    def test_drive_roots_filters_non_fixed(self):
        with (
            mock.patch.object(
                self.module, "is_fixed_drive", side_effect=lambda root: root in ("C:\\", "D:\\")
            ),
            mock.patch.object(self.module, "Path") as path_cls,
        ):
            path_cls.side_effect = lambda value: mock.MagicMock(**{"exists.return_value": True})
            self.assertEqual(self.module.drive_roots(), ["C:\\", "D:\\"])


class VolumeKeyTest(unittest.TestCase):
    """卷标识要解析成绝对路径并折叠大小写，否则一个卷会被拆成两个键。"""

    def setUp(self):
        self.module = load_compress_wsl()

    def test_drive_letters_fold_to_one_key(self):
        # `d:\\wsl-backup` 与 `D:\\WSL\\Ubuntu` 在 Windows 上是同一个卷。
        self.assertEqual(
            self.module.volume_key("d:\\", Path("d:/wsl-backup")),
            self.module.volume_key("D:\\", Path("D:/WSL/Ubuntu")),
        )

    def test_unc_anchors_fold_case(self):
        self.assertEqual(
            self.module.volume_key("\\\\SERVER\\Share\\", Path("x")),
            self.module.volume_key("\\\\server\\share\\", Path("x")),
        )

    def test_two_relative_paths_on_one_volume_are_merged(self):
        # 相对路径的 anchor 为空：不解析就会把路径字符串本身当成卷标识，
        # 两个产物落在同一卷上却各算一份，预检会低估一半空间。
        requirements = self.module.space_requirements(Path("wsl-backup"), Path("ubuntu-new"), 40.0)
        self.assertEqual(list(requirements.values()), [80.0])

    def test_a_relative_and_an_absolute_path_on_one_volume_are_merged(self):
        # 真正会被拆成两个键的是「相对 + 绝对」：Base 只解析绝对路径，相对路径
        # 退化成 "."，于是同一卷被算成 40 + 40，低估一半空间。
        absolute = (Path.cwd() / "ubuntu-new").resolve()
        requirements = self.module.space_requirements(Path("wsl-backup"), absolute, 40.0)
        self.assertEqual(list(requirements.values()), [80.0])


class PrepareImportDirTest(unittest.TestCase):
    """导入目标的问题必须在注销发行版之前暴露出来。"""

    def setUp(self):
        self.module = load_compress_wsl()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def test_an_existing_file_is_refused(self):
        target = self.root / "target"
        target.write_text("not a directory\n", encoding="utf-8")
        with self.assertRaises(SystemExit):
            self.module.prepare_import_dir(str(target))

    def test_a_foreign_vhdx_is_refused(self):
        target = self.root / "target"
        target.mkdir()
        (target / "ext4.vhdx").write_bytes(b"")
        with self.assertRaises(SystemExit):
            self.module.prepare_import_dir(str(target), str(self.root / "original"))

    def test_the_original_path_may_still_hold_the_current_vhdx(self):
        # 原路径里的 vhdx 属于当前发行版，注销时会被删除，不能因此拒绝导入。
        target = self.root / "target"
        target.mkdir()
        (target / "ext4.vhdx").write_bytes(b"")
        self.assertEqual(self.module.prepare_import_dir(str(target), str(target)), target)


class ShutdownTest(unittest.TestCase):
    """关闭 WSL 失败时不能继续导出运行中的发行版。"""

    def setUp(self):
        self.module = load_compress_wsl()

    def test_a_failed_shutdown_stops_the_flow(self):
        self.module.run_wsl = lambda args, capture=False: (1, [])
        with self.assertRaises(SystemExit):
            self.module.shutdown_wsl("关闭 WSL")

    def test_the_final_shutdown_only_warns(self):
        # 导入已经完成，最后一次关闭失败只影响配置何时生效。
        self.module.run_wsl = lambda args, capture=False: (1, [])
        self.module.shutdown_wsl("关闭 WSL", fatal=False)


class PreflightOnlyTest(unittest.TestCase):
    """--preflight-only 只做查询类检查；任何写入或破坏性调用都必须不发生。"""

    def setUp(self):
        self.module = load_compress_wsl()
        self.original_platform = self.module.sys.platform
        self.module.sys.platform = "win32"
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

        class _Usage:
            free = 10**12  # 足够大，让空间检查通过

        self.module.list_distros = lambda: ["Ubuntu"]
        self.module.detect_import_path = lambda distro: None
        self.module.used_kb_of_root = lambda distro: 10 * 1024 * 1024
        self.module.disk_usage = lambda volume: _Usage()

        def forbidden(name):
            def _raise(*args, **kwargs):
                raise AssertionError(f"{name} must not run under --preflight-only")

            return _raise

        for name in (
            "prepare_import_dir",
            "run_wsl",
            "run_bash",
            "run_bash_capture",
            "read_wsl_conf",
            "shutdown_wsl",
            "ensure_default_user",
        ):
            setattr(self.module, name, forbidden(name))

    def tearDown(self):
        self.module.sys.platform = self.original_platform

    def test_preflight_passes_without_writing_or_destructive_calls(self):
        backup = self.root / "backup"
        target = self.root / "target"
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            self.module.main(
                [
                    "--distro",
                    "Ubuntu",
                    "--import-path",
                    str(target),
                    "--backup-dir",
                    str(backup),
                    "--preflight-only",
                ]
            )
        self.assertIn("预检通过", stdout.getvalue())
        self.assertFalse(backup.exists(), "preflight must not create the backup directory")
        self.assertFalse(target.exists(), "preflight must not create the import directory")

    def test_preflight_rejects_import_path_that_is_a_file(self):
        target = self.root / "target"
        target.write_text("")
        with self.assertRaises(SystemExit):
            self.module.main(
                ["--distro", "Ubuntu", "--import-path", str(target), "--preflight-only"]
            )

    def test_preflight_rejects_import_path_with_foreign_vhdx(self):
        target = self.root / "target"
        target.mkdir()
        (target / "debian.ext4.vhdx").write_bytes(b"")
        with self.assertRaises(SystemExit):
            self.module.main(
                ["--distro", "Ubuntu", "--import-path", str(target), "--preflight-only"]
            )

    def test_preflight_allows_original_import_path_with_current_vhdx(self):
        target = self.root / "target"
        target.mkdir()
        (target / "ext4.vhdx").write_bytes(b"")
        self.module.detect_import_path = lambda distro: str(target)
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            self.module.main(["--distro", "Ubuntu", "--preflight-only"])
        self.assertIn("预检通过", stdout.getvalue())

    def test_preflight_rejects_backup_path_that_is_a_file(self):
        backup = self.root / "backup"
        backup.write_text("")
        target = self.root / "target"
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr):
            with self.assertRaises(SystemExit) as raised:
                self.module.main(
                    [
                        "--distro",
                        "Ubuntu",
                        "--import-path",
                        str(target),
                        "--backup-dir",
                        str(backup),
                        "--preflight-only",
                    ]
                )
        self.assertEqual(raised.exception.code, 1)
        self.assertIn("备份目录", stderr.getvalue())


class InterruptedImportTest(unittest.TestCase):
    """注销后的导入异常也必须给出恢复命令，不能只靠退出码触发。"""

    def setUp(self):
        self.module = load_compress_wsl()
        self.original_platform = self.module.sys.platform
        self.original_floor = self.module.tar_floor_gb
        self.original_disk_usage = self.module.disk_usage
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.module.sys.platform = self.original_platform
        self.module.tar_floor_gb = self.original_floor
        self.module.disk_usage = self.original_disk_usage

    def _run_main_until_import(self, import_outcome):
        self.module.sys.platform = "win32"
        self.module.tar_floor_gb = lambda used_gb, user_min_gb: 0.001
        self.module.disk_usage = lambda volume: type("Usage", (), {"free": 10**12})()
        import_path = self.root / "import"
        backup_dir = self.root / "backup"

        self.module.list_distros = lambda: ["Ubuntu"]
        self.module.detect_import_path = lambda distro: str(import_path)
        self.module.used_kb_of_root = lambda distro: 1_000_000
        self.module.read_wsl_conf = lambda distro: "[user]\ndefault=alex\n"
        self.module.run_bash = lambda distro, script: None
        self.module.run_bash_capture = lambda distro, script: (0, [])
        self.module.shutdown_wsl = lambda step, fatal=True: None

        def run_wsl(args, capture=False):
            if args[:1] == ["--export"]:
                path = Path(args[-1])
                with tarfile.open(path, "w") as archive:
                    for name in ("./etc/wsl.conf", "./etc/hostname"):
                        info = tarfile.TarInfo(name)
                        info.size = 5_400_000
                        archive.addfile(info, io.BytesIO(b"x" * info.size))
                return 0, []
            if args[:1] == ["--unregister"]:
                return 0, []
            if args[:1] == ["--import"]:
                raise import_outcome
            return 0, []

        self.module.run_wsl = run_wsl
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr):
            with self.assertRaises(import_outcome.__class__):
                self.module.main(
                    [
                        "--distro",
                        "Ubuntu",
                        "--backup-dir",
                        str(backup_dir),
                        "--import-path",
                        str(import_path),
                    ]
                )
        return stderr.getvalue()

    def test_keyboard_interrupt_prints_the_recovery_command(self):
        output = self._run_main_until_import(KeyboardInterrupt())
        self.assertIn("wsl --import", output)
        self.assertIn("wsl -l -v", output)

    def test_an_import_oserror_prints_the_recovery_command(self):
        output = self._run_main_until_import(OSError("disk vanished"))
        self.assertIn("wsl --import", output)
        self.assertIn("wsl -l -v", output)


class SkipCleanTest(unittest.TestCase):
    """--skip-clean 只跳过内部清理；socket 清理必须照常执行。"""

    def setUp(self):
        self.module = load_compress_wsl()
        self.original_platform = self.module.sys.platform
        self.original_floor = self.module.tar_floor_gb
        self.original_disk_usage = self.module.disk_usage
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.module.sys.platform = self.original_platform
        self.module.tar_floor_gb = self.original_floor
        self.module.disk_usage = self.original_disk_usage

    def _run_main(self, arguments, run_bash_calls):
        self.module.sys.platform = "win32"
        self.module.tar_floor_gb = lambda used_gb, user_min_gb: 0.001
        self.module.disk_usage = lambda volume: type("Usage", (), {"free": 10**12})()
        import_path = self.root / "import"
        backup_dir = self.root / "backup"

        self.module.list_distros = lambda: ["Ubuntu"]
        self.module.detect_import_path = lambda distro: str(import_path)
        self.module.used_kb_of_root = lambda distro: 1_000_000
        self.module.read_wsl_conf = lambda distro: "[user]\ndefault=alex\n"

        def run_bash(distro, script):
            run_bash_calls.append(script)

        self.module.run_bash = run_bash
        self.module.run_bash_capture = lambda distro, script: (0, [])

        def run_wsl(args, capture=False):
            if args[:1] == ["--export"]:
                path = Path(args[-1])
                with tarfile.open(path, "w") as archive:
                    for name in ("./etc/wsl.conf", "./etc/hostname"):
                        info = tarfile.TarInfo(name)
                        info.size = 5_400_000
                        archive.addfile(info, io.BytesIO(b"x" * info.size))
                return 0, []
            return 0, []

        self.module.run_wsl = run_wsl
        self.module.shutdown_wsl = lambda step, fatal=True: None
        self.module.ensure_default_user = lambda *args, **kwargs: None
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            self.module.main(
                [
                    "--distro",
                    "Ubuntu",
                    "--backup-dir",
                    str(backup_dir),
                    "--import-path",
                    str(import_path),
                    *arguments,
                ]
            )
        return stdout.getvalue()

    def test_default_run_still_cleans_the_interior(self):
        calls = []
        output = self._run_main([], calls)
        self.assertIn("内部清理完成", output)
        self.assertEqual(len(calls), 2)
        self.assertEqual(calls[0], self.module.CLEAN_SCRIPT)
        self.assertEqual(calls[1], self.module.SOCKET_SCRIPT)

    def test_skip_clean_preserves_logs_but_still_cleans_sockets(self):
        calls = []
        output = self._run_main(["--skip-clean"], calls)
        self.assertIn("跳过内部清理", output)
        self.assertNotIn("内部清理完成", output)
        self.assertEqual(calls, [self.module.SOCKET_SCRIPT])


class VerifyTarTest(unittest.TestCase):
    """注销前必须能读 tar 结构；坏 tar 或缺关键文件都不能走到注销。"""

    def setUp(self):
        self.module = load_compress_wsl()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def _write_tar(self, path, include_conf=True, truncate=False):
        with tarfile.open(path, "w") as archive:
            names = (
                ("./etc/wsl.conf", "./etc/hostname")
                if include_conf
                else ("./etc/hostname", "./usr/bin/env")
            )
            for name in names:
                info = tarfile.TarInfo(name)
                info.size = 5_400_000
                archive.addfile(info, io.BytesIO(b"x" * info.size))
        if truncate:
            data = path.read_bytes()
            path.write_bytes(data[: max(1, len(data) // 2)])

    def test_a_valid_tar_passes(self):
        path = self.root / "good.tar"
        self._write_tar(path)
        self.module.verify_tar(path, "Ubuntu")

    def test_a_truncated_tar_is_refused(self):
        path = self.root / "bad.tar"
        self._write_tar(path, truncate=True)
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr):
            with self.assertRaises(SystemExit):
                self.module.verify_tar(path, "Ubuntu")
        self.assertIn("结构校验失败", stderr.getvalue())

    def test_a_tar_without_wsl_conf_is_refused(self):
        path = self.root / "foreign.tar"
        self._write_tar(path, include_conf=False)
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr):
            with self.assertRaises(SystemExit):
                self.module.verify_tar(path, "Ubuntu")
        self.assertIn("./etc/wsl.conf", stderr.getvalue())

    def test_a_tar_without_wsl_conf_can_be_valid_when_it_was_absent_before_export(self):
        path = self.root / "no-conf.tar"
        self._write_tar(path, include_conf=False)
        self.module.verify_tar(path, "Ubuntu", require_wsl_conf=False)

    def test_corruption_after_valid_headers_is_refused(self):
        path = self.root / "corrupt-later.tar"
        self._write_tar(path)
        data = bytearray(path.read_bytes())
        data[-2 * 512 - 2] ^= 0xFF
        path.write_bytes(data)
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr):
            with self.assertRaises(SystemExit):
                self.module.verify_tar(path, "Ubuntu")
        self.assertIn("结束块", stderr.getvalue())


class AlternativeBackupDirsTest(unittest.TestCase):
    """空间不足时只读地给出可换的 --backup-dir 建议，且候选盘必须真的够。"""

    def setUp(self):
        self.module = load_compress_wsl()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.alt_root = self.root / "alt-drive"
        self.alt_root.mkdir()

    def test_suggests_candidate_when_space_is_enough(self):
        self.module.disk_usage = lambda volume: type("Usage", (), {"free": 100 * 1024**3})()
        candidates = self.module.alternative_backup_dirs(
            self.root / "import", 10.0, roots=[str(self.alt_root)]
        )
        self.assertEqual(len(candidates), 1)
        self.assertEqual(candidates[0][0], self.alt_root / "wsl-backup")
        self.assertEqual(candidates[0][1], 100.0)

    def test_candidate_on_excluded_volume_is_skipped(self):
        self.module.disk_usage = lambda volume: type("Usage", (), {"free": 100 * 1024**3})()
        volume = self.module.volume_of(self.alt_root)[0]
        candidates = self.module.alternative_backup_dirs(
            self.root / "import", 10.0, excluded_volume=volume, roots=[str(self.alt_root)]
        )
        self.assertEqual(candidates, [])

    def test_candidate_with_insufficient_space_is_not_suggested(self):
        self.module.disk_usage = lambda volume: type("Usage", (), {"free": 5 * 1024**3})()
        candidates = self.module.alternative_backup_dirs(
            self.root / "import", 10.0, roots=[str(self.alt_root)]
        )
        self.assertEqual(candidates, [])

    def test_existing_file_candidate_is_skipped(self):
        """候选位置若已是普通文件，跟随建议会失败， discovery 阶段就应跳过。"""
        self.module.disk_usage = lambda volume: type("Usage", (), {"free": 100 * 1024**3})()
        file_candidate = self.alt_root / "wsl-backup"
        file_candidate.write_text("not a directory", encoding="utf-8")
        candidates = self.module.alternative_backup_dirs(
            self.root / "import", 10.0, roots=[str(self.alt_root)]
        )
        self.assertEqual(candidates, [])

    def test_suggestion_lists_copyable_backup_dir(self):
        self.module.alternative_backup_dirs = lambda *args, **kwargs: [
            (Path(r"E:\wsl-backup"), 99.0)
        ]
        hint = self.module.backup_dir_suggestion(self.root / "import", 10.0)
        self.assertIn("--backup-dir", hint)
        self.assertIn(r"E:\wsl-backup", hint)
        self.assertIn("99.0 GB", hint)

    def test_suggestion_falls_back_to_cleanup_advice(self):
        self.module.alternative_backup_dirs = lambda *args, **kwargs: []
        hint = self.module.backup_dir_suggestion(self.root / "import", 10.0)
        self.assertIn("清理该卷空间", hint)


class PreflightSpaceHintTest(unittest.TestCase):
    """预检空间不足时，报错要带上可直接照抄的换盘建议。"""

    def setUp(self):
        self.module = load_compress_wsl()
        self.original_platform = self.module.sys.platform
        self.module.sys.platform = "win32"
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.module.list_distros = lambda: ["Ubuntu"]
        self.module.detect_import_path = lambda distro: None
        self.module.used_kb_of_root = lambda distro: 10 * 1024 * 1024  # 10 GB -> 需 13 GB
        self.module.disk_usage = lambda volume: type("Usage", (), {"free": 1024**3})()
        self.module.alternative_backup_dirs = lambda *args, **kwargs: [
            (Path(r"E:\wsl-backup"), 99.0)
        ]

    def tearDown(self):
        self.module.sys.platform = self.original_platform

    def test_insufficient_space_hint_lists_backup_dir(self):
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr):
            with self.assertRaises(SystemExit) as raised:
                self.module.main(
                    [
                        "--distro",
                        "Ubuntu",
                        "--import-path",
                        str(self.root / "target"),
                        "--backup-dir",
                        str(self.root / "backup"),
                        "--preflight-only",
                    ]
                )
        self.assertEqual(raised.exception.code, 1)
        self.assertIn("--backup-dir", stderr.getvalue())
        self.assertIn(r"E:\wsl-backup", stderr.getvalue())


class DataSnapshotTest(unittest.TestCase):
    """导入前后数据对比只用文件数与字节数，解析要忽略非快照行。"""

    def setUp(self):
        self.module = load_compress_wsl()

    def test_parses_file_count_and_bytes(self):
        snapshot = self.module.parse_data_snapshot(["/home\t2\t150", "/root\t0\t0"])
        self.assertEqual(snapshot, {"/home": (2, 150), "/root": (0, 0)})

    def test_empty_or_malformed_lines_yield_none(self):
        self.assertIsNone(self.module.parse_data_snapshot([]))
        self.assertIsNone(self.module.parse_data_snapshot(["garbage"]))

    def test_data_snapshot_uses_run_bash_capture(self):
        seen = {}

        def run_bash_capture(distro, script):
            seen["distro"] = distro
            seen["script"] = script
            return 0, ["/home\t3\t300"]

        self.module.run_bash_capture = run_bash_capture
        self.assertEqual(self.module.data_snapshot("Ubuntu"), {"/home": (3, 300)})
        self.assertEqual(seen["distro"], "Ubuntu")
        self.assertIn("awk", seen["script"])

    def test_snapshot_script_is_posix_and_checks_find_status(self):
        """不能用 GNU 专有 -printf，且要在 find 失败时打诊断并让脚本非零退出。"""
        script = self.module.DATA_SNAPSHOT_SCRIPT
        self.assertNotIn("-printf", script)
        self.assertIn("-exec wc -c", script)
        self.assertIn("fail=1", script)
        self.assertIn("__SNAPSHOT_DIAG__", script)
        self.assertIn('exit "$fail"', script)

    def test_snapshot_script_filters_wc_total_line(self):
        """wc -c 多文件会输出 total 行，awk 必须过滤，否则文件数/字节翻倍。"""
        script = self.module.DATA_SNAPSHOT_SCRIPT
        self.assertIn('$2 != "total"', script)

    def test_failed_scan_yields_none_not_all_zero(self):
        """find 失败时脚本非零退出，data_snapshot 必须返回 None 而非全零快照。"""
        self.module.run_bash_capture = lambda distro, script: (
            1,
            ["__SNAPSHOT_DIAG__\t/home\tfind: permission denied"],
        )
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr):
            self.assertIsNone(self.module.data_snapshot("Ubuntu"))
        self.assertIn("permission denied", stderr.getvalue())

    def test_wsl_env_forces_utf8_output(self):
        self.assertEqual(self.module.wsl_env().get("WSL_UTF8"), "1")


class VerifyAfterImportTest(unittest.TestCase):
    """导入后自动验收：默认用户与数据快照一致才算通过并提示可删 tar。"""

    def setUp(self):
        self.module = load_compress_wsl()

    def test_passes_with_matching_user_and_snapshot(self):
        self.module.run_wsl = lambda args, capture=False: (0, ["alex"])
        self.module.data_snapshot = lambda distro: {"/home": (1, 10)}
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            ok = self.module.verify_after_import("Ubuntu", "alex", {"/home": (1, 10)})
        self.assertTrue(ok)
        self.assertIn("验收通过", stdout.getvalue())
        self.assertIn("可安全删除备份 tar", stdout.getvalue())

    def test_mismatched_snapshot_keeps_the_tar_warning(self):
        self.module.run_wsl = lambda args, capture=False: (0, ["alex"])
        self.module.data_snapshot = lambda distro: {"/home": (1, 9)}
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            ok = self.module.verify_after_import("Ubuntu", "alex", {"/home": (1, 10)})
        self.assertFalse(ok)
        self.assertIn("数据快照不一致", stdout.getvalue())
        self.assertIn("保留备份 tar", stdout.getvalue())

    def test_wrong_default_user_fails_verification(self):
        self.module.run_wsl = lambda args, capture=False: (0, ["root"])
        self.module.data_snapshot = lambda distro: {"/home": (1, 10)}
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            ok = self.module.verify_after_import("Ubuntu", "alex", {"/home": (1, 10)})
        self.assertFalse(ok)
        self.assertIn("默认用户不符", stdout.getvalue())

    def test_missing_user_expectation_never_approves_tar(self):
        """期望用户缺失时跳过 whoami 核对，不能给出可删 tar 结论。"""
        self.module.run_wsl = lambda args, capture=False: (0, ["alex"])
        self.module.data_snapshot = lambda distro: {"/home": (1, 10)}
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            ok = self.module.verify_after_import("Ubuntu", None, {"/home": (1, 10)})
        self.assertFalse(ok)
        out = stdout.getvalue()
        self.assertNotIn("可安全删除备份 tar", out)
        self.assertIn("跳过默认用户核对", out)
        self.assertIn("未能核对", out)

    def test_missing_snapshot_never_approves_tar(self):
        """导出前快照缺失时跳过数据对比，不能给出可删 tar 结论。"""
        self.module.run_wsl = lambda args, capture=False: (0, ["alex"])
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            ok = self.module.verify_after_import("Ubuntu", "alex", None)
        self.assertFalse(ok)
        out = stdout.getvalue()
        self.assertNotIn("可安全删除备份 tar", out)
        self.assertIn("跳过数据对比", out)
        self.assertIn("未能核对", out)

    def test_both_missing_never_approves_tar(self):
        """用户与快照都缺失时列出两项未核对，仍不可删 tar。"""
        self.module.run_wsl = lambda args, capture=False: (0, ["root"])
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            ok = self.module.verify_after_import("Ubuntu", None, None)
        self.assertFalse(ok)
        out = stdout.getvalue()
        self.assertNotIn("可安全删除备份 tar", out)
        self.assertIn("2 项未能核对", out)
        self.assertIn("默认用户", out)
        self.assertIn("数据快照", out)


if __name__ == "__main__":
    unittest.main()
