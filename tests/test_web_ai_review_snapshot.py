# SPDX-License-Identifier: Apache-2.0
"""Exercise web-ai-review's snapshot script without touching GitHub."""

import importlib.util
import io
import json
import os
import stat
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPOSITORY = Path(__file__).resolve().parents[1]
SCRIPT = REPOSITORY / "web-ai-review" / "scripts" / "pr_snapshot.py"

PULL_REQUEST = {
    "number": 14,
    "title": "feat(engines): add the engine registry",
    "state": "open",
    "draft": False,
    "updated_at": "2026-12-14T10:37:26Z",
    # A same-repository pull request carries the repository on both sides; the
    # visibility gate reads head.repo too, so the fixture must mirror that.
    "head": {"sha": "a" * 40, "ref": "feat/engines", "repo": {"private": False}},
    "base": {"sha": "b" * 40, "ref": "main", "repo": {"private": False}},
}

FILES = [
    {"filename": "crates/nature-core/src/router.rs", "status": "modified"},
    {"filename": "docs/a file with spaces.md", "status": "added"},
    {"filename": "new/name.rs", "previous_filename": "old/name.rs", "status": "renamed"},
]

DIFF = "diff --git a/crates/nature-core/src/router.rs b/crates/nature-core/src/router.rs\n"


def load_snapshot_module():
    spec = importlib.util.spec_from_file_location("pr_snapshot", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class FakeGitHub:
    """Stand in for ``gh api`` and record the calls the script makes."""

    def __init__(self, module, pull_request=None, after=None, pages=None):
        self.module = module
        self.pull_request = pull_request or PULL_REQUEST
        self.after = after
        self.pages = pages or {1: FILES}
        self.calls = []

    def __call__(self, args, accept=None):
        self.calls.append((args, accept))
        path = args[0]
        if path.endswith("/pulls/14"):
            reads = len([call for call in self.calls if call[0][0].endswith("/pulls/14")])
            payload = self.after if (self.after is not None and reads > 1) else self.pull_request
            return json.dumps(payload)
        if "/files?" in path:
            page = int(path.rsplit("page=", 1)[1])
            return json.dumps(self.pages.get(page, []))
        if "/compare/" in path:
            return DIFF
        raise AssertionError(f"unexpected call: {args}")

    def compare_calls(self):
        return [args for args, _ in self.calls if "/compare/" in args[0]]


class ListOpenPullRequestsTest(unittest.TestCase):
    """Listing must ask for the open pull requests and print their exact head SHAs."""

    def setUp(self):
        self.module = load_snapshot_module()

    def test_list_uses_the_open_state_query(self):
        calls = []

        def runner(args, accept=None):
            calls.append(args)
            return json.dumps(
                [
                    {
                        "number": 14,
                        "title": "feat(engines)",
                        "head": {"sha": "a" * 40, "ref": "feat/engines"},
                    }
                ]
            )

        pulls = self.module.list_open_pull_requests("dubbogo/nature", 50, runner=runner)
        self.assertEqual(1, len(pulls))
        self.assertEqual("repos/dubbogo/nature/pulls?state=open&per_page=100", calls[0][0])

    def test_limit_above_the_api_cap_is_collected_across_pages(self):
        import re

        calls = []

        def runner(args, accept=None):
            query = args[0]
            calls.append(query)
            per_page = int(re.search(r"per_page=(\d+)", query).group(1))
            page = int(re.search(r"[?&]page=(\d+)", query).group(1)) if "&page=" in query else 1
            start = (page - 1) * per_page
            return json.dumps(
                [{"number": n, "head": {"sha": str(n)}} for n in range(start, start + per_page)]
            )

        pulls = self.module.list_open_pull_requests("dubbogo/nature", 150, runner=runner)
        self.assertEqual(150, len(pulls))
        self.assertEqual(150, len({pull["number"] for pull in pulls}))
        self.assertEqual([0, 99, 100, 149], [pulls[i]["number"] for i in (0, 99, 100, 149)])
        self.assertIn("repos/dubbogo/nature/pulls?state=open&per_page=100", calls[0])
        self.assertIn("&page=2", calls[1])
        self.assertIn("per_page=100", calls[1])


class CheckRepoTest(unittest.TestCase):
    """A crafted dot segment must not be normalized into a different endpoint."""

    def setUp(self):
        self.module = load_snapshot_module()

    def test_dot_segments_are_rejected(self):
        for bad in ("../..", "foo/..", "..", "./foo", "foo/."):
            with self.subTest(repo=bad), self.assertRaises(SystemExit):
                self.module.check_repo(bad)

    def test_a_normal_repository_is_accepted(self):
        self.assertEqual("dubbogo/skills", self.module.check_repo("dubbogo/skills"))


class SnapshotTest(unittest.TestCase):
    """The snapshot must stay pinned to one head and keep private files."""

    def setUp(self):
        self.module = load_snapshot_module()
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.out_dir = Path(self.temp.name)

    def snapshot(self, fake):
        return self.module.snapshot("dubbogo/nature", 14, self.out_dir, runner=fake)

    def test_closed_pull_request_stops_before_the_diff_is_fetched(self):
        closed = dict(PULL_REQUEST, state="closed")
        fake = FakeGitHub(self.module, pull_request=closed)
        with self.assertRaises(SystemExit) as caught:
            self.snapshot(fake)
        self.assertIn("Stop here", str(caught.exception))
        self.assertEqual([], fake.compare_calls())

    def test_a_draft_pull_request_stops_before_the_diff_is_fetched(self):
        draft = dict(PULL_REQUEST, draft=True)
        fake = FakeGitHub(self.module, pull_request=draft)
        with self.assertRaises(SystemExit) as caught:
            self.snapshot(fake)
        self.assertIn("is a draft", str(caught.exception))
        self.assertEqual([], fake.compare_calls())
        self.assertEqual([], [call for call in fake.calls if "/files?" in call[0][0]])
        self.assertEqual([], list(self.out_dir.glob("**/*")))

    def test_head_moving_during_the_snapshot_is_reported_and_writes_nothing(self):
        moved = dict(
            PULL_REQUEST,
            head={"sha": "c" * 40, "ref": "feat/engines", "repo": {"private": False}},
        )
        fake = FakeGitHub(self.module, after=moved)
        with self.assertRaises(SystemExit) as caught:
            self.snapshot(fake)
        self.assertIn("head or base moved", str(caught.exception))
        self.assertEqual([], list(self.out_dir.glob("*.diff")))

    def test_closing_during_the_snapshot_is_reported_and_writes_nothing(self):
        closed = dict(PULL_REQUEST, state="closed")
        fake = FakeGitHub(self.module, after=closed)
        with self.assertRaises(SystemExit) as caught:
            self.snapshot(fake)
        self.assertIn("after the snapshot", str(caught.exception))
        self.assertEqual([], list(self.out_dir.glob("*.diff")))

    def test_metadata_change_during_the_snapshot_is_reported(self):
        changed = dict(PULL_REQUEST, updated_at="2026-12-14T10:38:00Z")
        fake = FakeGitHub(self.module, after=changed)
        with self.assertRaises(SystemExit) as caught:
            self.snapshot(fake)
        self.assertIn("metadata changed", str(caught.exception))
        self.assertEqual([], list(self.out_dir.glob("*.diff")))

    def test_base_moving_during_the_snapshot_is_reported(self):
        moved = dict(PULL_REQUEST, base={"sha": "d" * 40, "ref": "main"})
        fake = FakeGitHub(self.module, after=moved)
        with self.assertRaises(SystemExit) as caught:
            self.snapshot(fake)
        self.assertIn("base moved", str(caught.exception))
        self.assertEqual([], list(self.out_dir.glob("*.diff")))

    def test_diff_is_fetched_for_the_recorded_base_and_head(self):
        fake = FakeGitHub(self.module)
        self.snapshot(fake)
        expected = f"repos/dubbogo/nature/compare/{'b' * 40}...{'a' * 40}"
        self.assertTrue(
            any(args[0] == expected for args in fake.compare_calls()),
            fake.compare_calls(),
        )

    def test_file_list_keeps_real_names_and_reports_renames(self):
        fake = FakeGitHub(self.module)
        report = self.snapshot(fake)
        self.assertIn("docs/a file with spaces.md", report["files"])
        self.assertEqual(
            [{"from": "old/name.rs", "to": "new/name.rs"}],
            report["renamed"],
        )
        self.assertEqual(3, report["fileCount"])

    def test_diff_file_is_created_for_the_exact_head(self):
        fake = FakeGitHub(self.module)
        report = self.snapshot(fake)
        self.assertIn("pr-dubbogo-nature-14-" + "a" * 7, Path(report["diffPath"]).name)
        self.assertEqual(DIFF, Path(report["diffPath"]).read_text(encoding="utf-8"))

    def test_pagination_collects_every_page(self):
        full = [{"filename": f"src/{index}.rs", "status": "modified"} for index in range(100)]
        pages = {1: full, 2: [{"filename": "src/last.rs", "status": "modified"}]}
        report = self.snapshot(FakeGitHub(self.module, pages=pages))
        self.assertEqual(101, report["fileCount"])
        self.assertFalse(report["fileCountCapped"])
        self.assertFalse(report["diffMayBeTruncated"])

    def test_a_large_pull_request_reports_a_possibly_truncated_diff(self):
        full = [{"filename": f"src/{index}.rs", "status": "modified"} for index in range(100)]
        pages = {1: full, 2: full, 3: full, 4: [{"filename": "src/last.rs", "status": "modified"}]}
        report = self.snapshot(FakeGitHub(self.module, pages=pages))
        self.assertEqual(301, report["fileCount"])
        self.assertTrue(report["diffMayBeTruncated"])

    @unittest.skipIf(os.name == "nt", "POSIX permission bits")
    def test_diff_file_is_not_world_readable(self):
        fake = FakeGitHub(self.module)
        report = self.snapshot(fake)
        mode = stat.S_IMODE(Path(report["diffPath"]).stat().st_mode)
        self.assertEqual(0o600, mode)

    @unittest.skipIf(os.name == "nt", "POSIX permission bits")
    def test_an_existing_world_readable_file_is_tightened_before_the_write(self):
        stale = self.out_dir / f"pr-dubbogo-nature-14-{'a' * 7}.diff"
        stale.write_text("old", encoding="utf-8")
        os.chmod(stale, 0o644)
        report = self.snapshot(FakeGitHub(self.module))
        mode = stat.S_IMODE(Path(report["diffPath"]).stat().st_mode)
        self.assertEqual(0o600, mode)

    @unittest.skipIf(os.name == "nt", "POSIX inode and permission bits")
    def test_the_existing_file_is_replaced_instead_of_rewritten_in_place(self):
        stale = self.out_dir / f"pr-dubbogo-nature-14-{'a' * 7}.diff"
        stale.write_text("old", encoding="utf-8")
        os.chmod(stale, 0o644)
        before = stale.stat().st_ino
        report = self.snapshot(FakeGitHub(self.module))
        after = Path(report["diffPath"]).stat()
        self.assertNotEqual(before, after.st_ino)
        self.assertEqual(DIFF, Path(report["diffPath"]).read_text(encoding="utf-8"))
        self.assertEqual(0o600, stat.S_IMODE(after.st_mode))

    @unittest.skipIf(os.name == "nt", "POSIX file descriptor semantics")
    def test_a_reader_that_already_holds_the_file_keeps_reading_the_old_content(self):
        stale = self.out_dir / f"pr-dubbogo-nature-14-{'a' * 7}.diff"
        stale.write_text("old", encoding="utf-8")
        os.chmod(stale, 0o644)
        with stale.open("r", encoding="utf-8") as reader:
            report = self.snapshot(FakeGitHub(self.module))
            self.assertEqual("old", reader.read())
        self.assertEqual(DIFF, Path(report["diffPath"]).read_text(encoding="utf-8"))

    @unittest.skipIf(os.name == "nt", "POSIX permission bits")
    def test_a_failed_permission_check_aborts_without_writing_the_diff(self):
        class LooseStat:
            st_mode = 0o644

        def fake_fstat(descriptor):
            return LooseStat()

        with mock.patch.object(self.module.os, "fstat", fake_fstat):
            with self.assertRaises(SystemExit) as caught:
                self.snapshot(FakeGitHub(self.module))
        self.assertIn("privately", str(caught.exception))
        self.assertEqual([], list(self.out_dir.glob("*")))

    def test_no_temporary_file_is_left_behind(self):
        report = self.snapshot(FakeGitHub(self.module))
        directory = Path(report["diffPath"]).parent
        self.assertEqual(
            [Path(report["diffPath"]).name],
            sorted(path.name for path in directory.iterdir()),
        )

    def test_invalid_repository_is_rejected(self):
        with self.assertRaises(SystemExit):
            self.module.snapshot("not-a-repo", 14, self.out_dir, runner=FakeGitHub(self.module))


class DataBoundaryTest(unittest.TestCase):
    """The snapshot must stop before the diff leaves the machine when the gate says so."""

    def setUp(self):
        self.module = load_snapshot_module()
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.out_dir = Path(self.temp.name)

    def snapshot(self, fake, **options):
        return self.module.snapshot("dubbogo/nature", 14, self.out_dir, runner=fake, **options)

    def test_a_public_repository_reports_private_false_and_no_sensitive_findings(self):
        report = self.snapshot(FakeGitHub(self.module))
        self.assertIs(False, report["repositoryPrivate"])
        self.assertEqual([], report["sensitiveFindings"])
        self.assertIs(False, report["dryRun"])

    def test_dry_run_runs_every_gate_but_writes_no_diff_file(self):
        fake = FakeGitHub(self.module)
        report = self.snapshot(fake, dry_run=True)
        self.assertTrue(report["dryRun"])
        self.assertIsNone(report["diffPath"])
        self.assertEqual(len(DIFF), report["diffCharacters"])
        self.assertEqual([entry["filename"] for entry in FILES], report["files"])
        self.assertEqual([], list(self.out_dir.glob("**/*")))
        # the head-stability re-read still happens in a dry run
        self.assertEqual(2, len([call for call in fake.calls if call[0][0].endswith("/pulls/14")]))

    def test_dry_run_still_stops_on_a_sensitive_hit(self):
        class SecretDiffGitHub(FakeGitHub):
            def __call__(self, args, accept=None):
                if "/compare/" in args[0]:
                    self.calls.append((args, accept))
                    return DIFF + "+password = 'hunter2hunter2'\n"
                return super().__call__(args, accept)

        fake = SecretDiffGitHub(self.module)
        with self.assertRaises(SystemExit) as caught:
            self.snapshot(fake, dry_run=True)
        self.assertIn("credential or personal-data", str(caught.exception))
        self.assertEqual([], list(self.out_dir.glob("**/*")))

    def test_a_private_repository_stops_before_the_diff_is_fetched(self):
        private = dict(
            PULL_REQUEST, base={"sha": "b" * 40, "ref": "main", "repo": {"private": True}}
        )
        fake = FakeGitHub(self.module, pull_request=private)
        with self.assertRaises(SystemExit) as caught:
            self.snapshot(fake)
        self.assertIn("is private", str(caught.exception))
        self.assertIn("--allow-private", str(caught.exception))
        self.assertEqual([], fake.compare_calls())
        self.assertEqual([], list(self.out_dir.glob("**/*")))

    def test_an_unknown_visibility_stops_like_a_private_repository(self):
        unknown = dict(PULL_REQUEST, base={"sha": "b" * 40, "ref": "main"})
        fake = FakeGitHub(self.module, pull_request=unknown)
        with self.assertRaises(SystemExit) as caught:
            self.snapshot(fake)
        self.assertIn("unknown visibility", str(caught.exception))
        self.assertEqual([], fake.compare_calls())

    def test_allow_private_lifts_only_the_visibility_stop(self):
        private = dict(
            PULL_REQUEST, base={"sha": "b" * 40, "ref": "main", "repo": {"private": True}}
        )
        report = self.snapshot(FakeGitHub(self.module, pull_request=private), allow_private=True)
        self.assertIs(True, report["repositoryPrivate"])
        self.assertTrue(Path(report["diffPath"]).exists())

    def test_a_private_head_fork_stops_even_when_the_base_is_public(self):
        forked = dict(
            PULL_REQUEST,
            head={"sha": "a" * 40, "ref": "feat/x", "repo": {"private": True}},
        )
        fake = FakeGitHub(self.module, pull_request=forked)
        with self.assertRaises(SystemExit) as caught:
            self.snapshot(fake)
        self.assertIn("private", str(caught.exception))
        self.assertEqual([], fake.compare_calls())

    def test_an_unknown_head_fork_stops_even_when_the_base_is_public(self):
        forked = dict(
            PULL_REQUEST,
            head={"sha": "a" * 40, "ref": "feat/x", "repo": None},
        )
        fake = FakeGitHub(self.module, pull_request=forked)
        with self.assertRaises(SystemExit) as caught:
            self.snapshot(fake)
        self.assertIn("unknown visibility", str(caught.exception))
        self.assertEqual([], fake.compare_calls())

    def test_allow_private_does_not_bypass_the_sensitive_scan(self):
        private = dict(
            PULL_REQUEST, base={"sha": "b" * 40, "ref": "main", "repo": {"private": True}}
        )
        fake = FakeGitHub(self.module, pull_request=private)

        def runner(args, accept=None):
            value = fake(args, accept)
            return (
                "diff --git a/.env b/.env\n@@ -0,0 +1,1 @@\n+AWS_SECRET=AKIAABCDEFGHIJKLMNOP\n"
                if "/compare/" in args[0]
                else value
            )

        with self.assertRaises(SystemExit) as caught:
            self.module.snapshot(
                "dubbogo/nature", 14, self.out_dir, runner=runner, allow_private=True
            )
        self.assertIn("credential or personal-data", str(caught.exception))
        self.assertEqual([], list(self.out_dir.glob("**/*")))

    def test_a_credential_in_an_added_line_stops_and_reports_the_location_only(self):
        fake = FakeGitHub(self.module)
        leaked = (
            "diff --git a/config/settings.py b/config/settings.py\n"
            "@@ -3,2 +3,3 @@\n"
            " DEFAULT = 1\n"
            '+ DATABASE_PASSWORD = "hunter2hunter2hunter2"\n'
            "+# pragma: nope\n"
        )

        def runner(args, accept=None):
            value = fake(args, accept)
            return leaked if "/compare/" in args[0] else value

        with self.assertRaises(SystemExit) as caught:
            self.module.snapshot("dubbogo/nature", 14, self.out_dir, runner=runner)
        self.assertIn("credential or personal-data", str(caught.exception))
        self.assertNotIn("hunter2", str(caught.exception))
        self.assertEqual([], list(self.out_dir.glob("**/*")))

    def test_only_added_lines_are_scanned(self):
        removed = "diff --git a/.env b/.env\n@@ -1,2 +1,1 @@\n-OLD=AKIAABCDEFGHIJKLMNOP\n KEEP=1\n"
        self.assertEqual([], self.module.scan_sensitive(removed))

    def test_scan_reports_pattern_path_and_line_without_the_value(self):
        diff = (
            "diff --git a/src/auth.py b/src/auth.py\n"
            "@@ -10,0 +11,2 @@\n"
            "+token = 'ghp_" + "a" * 36 + "'\n"
            "+contact = 'someone@example.com'\n"
        )
        findings = self.module.scan_sensitive(diff)
        self.assertEqual(
            [
                {"pattern": "github-token", "path": "src/auth.py", "line": 11},
                {"pattern": "email", "path": "src/auth.py", "line": 12},
            ],
            findings,
        )
        self.assertNotIn("ghp_", json.dumps(findings))

    def test_a_prefixed_secret_assignment_is_caught(self):
        diff = (
            "--- a/config/settings.py\n"
            "+++ b/config/settings.py\n"
            "@@ -3,0 +4,1 @@\n"
            '+DATABASE_PASSWORD = "hunter2hunter2hunter2"\n'
        )
        self.assertEqual(
            [{"pattern": "assigned-secret", "path": "config/settings.py", "line": 4}],
            self.module.scan_sensitive(diff),
        )

    def test_an_added_line_that_itself_starts_with_three_pluses_is_scanned(self):
        diff = (
            "diff --git a/notes.txt b/notes.txt\n"
            "--- a/notes.txt\n"
            "+++ b/notes.txt\n"
            "@@ -0,0 +1,1 @@\n"
            "+++ AKIAABCDEFGHIJKLMNOP\n"
        )
        self.assertEqual(
            [{"pattern": "aws-access-key", "path": "notes.txt", "line": 1}],
            self.module.scan_sensitive(diff),
        )

    def test_encrypted_and_pgp_private_key_blocks_are_caught(self):
        for header in (
            "-----BEGIN ENCRYPTED PRIVATE KEY-----",
            "-----BEGIN PGP PRIVATE KEY BLOCK-----",
            "-----BEGIN RSA PRIVATE KEY-----",
            "-----BEGIN PRIVATE KEY-----",
        ):
            with self.subTest(header=header):
                diff = f"--- a/key.pem\n+++ b/key.pem\n@@ -0,0 +1,1 @@\n+{header}\n"
                self.assertEqual(
                    [{"pattern": "private-key", "path": "key.pem", "line": 1}],
                    self.module.scan_sensitive(diff),
                )

    def test_quoted_paths_are_reported_with_the_real_file_name(self):
        diff = (
            'diff --git "a/\\346\\226\\207\\346\\241\\243.md" "b/\\346\\226\\207\\346\\241\\243.md"\n'
            "--- a/\\346\\226\\207\\346\\241\\243.md\n"
            '+++ "b/\\346\\226\\207\\346\\241\\243.md"\n'
            "@@ -0,0 +1,1 @@\n"
            "+contact = 'someone@example.com'\n"
        )
        files = [{"filename": "文档.md", "status": "modified"}]
        self.assertEqual(
            [{"pattern": "email", "path": "文档.md", "line": 1}],
            self.module.scan_sensitive(diff, files),
        )


class MainTest(unittest.TestCase):
    """Running the CLI must not depend on the console's legacy code page."""

    class LegacyStream(io.StringIO):
        def __init__(self, encoding="gbk"):
            super().__init__()
            self._stream_encoding = encoding

        def write(self, text):
            text.encode(self._stream_encoding)
            return super().write(text)

        def reconfigure(self, **settings):
            self._stream_encoding = settings["encoding"]

    def setUp(self):
        self.module = load_snapshot_module()
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.out_dir = Path(self.temp.name)

    def _run_main(self, *arguments, runner, stream_encoding):
        stream = self.LegacyStream(stream_encoding)
        with (
            mock.patch.object(sys, "argv", ["pr_snapshot.py", *arguments]),
            mock.patch.object(sys, "stdout", stream),
            mock.patch.object(self.module, "run_gh", runner),
        ):
            result = self.module.main()
        return result, stream.getvalue()

    def test_non_encodable_snapshot_title_is_printed_as_utf8(self):
        titled = dict(PULL_REQUEST, title="修复发版回滚 🚀")
        fake = FakeGitHub(self.module, pull_request=titled)
        for stream_encoding in ("gbk", "cp1252"):
            with self.subTest(stream_encoding=stream_encoding):
                status, output = self._run_main(
                    "--repo",
                    "dubbogo/nature",
                    "--number",
                    "14",
                    runner=fake,
                    stream_encoding=stream_encoding,
                )
                self.assertEqual(0, status)
                self.assertEqual(titled["title"], json.loads(output)["title"])

    def test_non_encodable_list_title_is_printed_as_utf8(self):
        pulls = [
            {
                "number": 14,
                "title": "修复发版回滚 🚀",
                "head": {"sha": "a" * 40, "ref": "feat/engines"},
            }
        ]

        def runner(args, accept=None):
            return json.dumps(pulls)

        status, output = self._run_main(
            "--repo", "dubbogo/nature", "--list", runner=runner, stream_encoding="gbk"
        )
        self.assertEqual(0, status)
        self.assertIn(pulls[0]["title"], output)

    def test_dry_run_without_out_dir_does_not_create_a_temporary_directory(self):
        fake = FakeGitHub(self.module)
        with mock.patch.object(self.module.tempfile, "mkdtemp") as make_temp:
            status, output = self._run_main(
                "--repo",
                "dubbogo/nature",
                "--number",
                "14",
                "--dry-run",
                runner=fake,
                stream_encoding="utf-8",
            )
        self.assertEqual(0, status)
        self.assertTrue(json.loads(output)["dryRun"])
        make_temp.assert_not_called()


if __name__ == "__main__":
    unittest.main()
