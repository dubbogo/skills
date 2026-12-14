# SPDX-License-Identifier: Apache-2.0
"""Exercise web-ai-review's snapshot script without touching GitHub."""

import importlib.util
import json
import os
import stat
import tempfile
import unittest
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[1]
SCRIPT = REPOSITORY / "web-ai-review" / "scripts" / "pr_snapshot.py"

PULL_REQUEST = {
    "number": 14,
    "title": "feat(engines): add the engine registry",
    "state": "open",
    "draft": False,
    "updated_at": "2026-12-14T10:37:26Z",
    "head": {"sha": "a" * 40, "ref": "feat/engines"},
    "base": {"sha": "b" * 40, "ref": "main"},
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

    def __init__(self, module, pull_request=None, after=None, files=None):
        self.module = module
        self.pull_request = pull_request or PULL_REQUEST
        self.after = after
        self.files = FILES if files is None else files
        self.calls = []

    def __call__(self, args, accept=None):
        self.calls.append((args, accept))
        path = args[0]
        if path.endswith("/pulls/14"):
            reads = len([call for call in self.calls if call[0][0].endswith("/pulls/14")])
            payload = self.after if (self.after is not None and reads > 1) else self.pull_request
            return json.dumps(payload)
        if "/compare/" in path:
            if accept == self.module.DIFF_MEDIA_TYPE:
                return DIFF
            return json.dumps({"files": self.files})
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
        self.assertEqual("repos/dubbogo/nature/pulls?state=open&per_page=50", calls[0][0])


class PaginatedGitHub(FakeGitHub):
    """Serve a different file page per request."""

    def __init__(self, module, pages):
        super().__init__(module)
        self.pages = pages

    def __call__(self, args, accept=None):
        self.calls.append((args, accept))
        path = args[0]
        if "/compare/" in path and accept != self.module.DIFF_MEDIA_TYPE:
            page = int(path.rsplit("page=", 1)[1])
            return json.dumps({"files": self.pages.get(page, [])})
        return FakeGitHub.__call__(self, args, accept)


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

    def test_head_moving_during_the_snapshot_is_reported_and_writes_nothing(self):
        moved = dict(PULL_REQUEST, head={"sha": "c" * 40, "ref": "feat/engines"})
        fake = FakeGitHub(self.module, after=moved)
        with self.assertRaises(SystemExit) as caught:
            self.snapshot(fake)
        self.assertIn("head moved", str(caught.exception))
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

    @unittest.skipIf(os.name == "nt", "POSIX permission bits")
    def test_diff_file_is_not_world_readable(self):
        fake = FakeGitHub(self.module)
        report = self.snapshot(fake)
        mode = stat.S_IMODE(Path(report["diffPath"]).stat().st_mode)
        self.assertEqual(0o600, mode)

    def test_invalid_repository_is_rejected(self):
        with self.assertRaises(SystemExit):
            self.module.snapshot("not-a-repo", 14, self.out_dir, runner=FakeGitHub(self.module))

    def test_pagination_collects_every_page(self):
        pages = {
            1: [{"filename": f"src/{index}.rs", "status": "modified"} for index in range(100)],
            2: [{"filename": "src/last.rs", "status": "modified"}],
        }
        report = self.snapshot(PaginatedGitHub(self.module, pages))
        self.assertEqual(101, report["fileCount"])
        self.assertFalse(report["fileCountCapped"])

    def test_cap_is_reported_when_the_page_limit_is_reached(self):
        full = [{"filename": f"src/{index}.rs", "status": "modified"} for index in range(100)]
        pages = {1: full, 2: full, 3: full}
        report = self.snapshot(PaginatedGitHub(self.module, pages))
        self.assertTrue(report["fileCountCapped"])


if __name__ == "__main__":
    unittest.main()
