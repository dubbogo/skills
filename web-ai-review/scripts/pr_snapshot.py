#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Snapshot an exact GitHub pull-request head and diff for multi-account web review.

Requires the GitHub CLI (``gh``) on PATH and an authenticated session. The script
stops on a pull request that is not OPEN, because a closed or merged pull request
must not be reviewed and its diff must not be fetched.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

DIFF_FILE_PATTERN = re.compile(r"^diff --git a/(\S+)")


def run_gh(*args: str) -> str:
    """Run one gh command and return stdout, failing loudly on a non-zero exit."""
    try:
        completed = subprocess.run(
            ["gh", *args],
            check=False,
            capture_output=True,
            encoding="utf-8",
            errors="replace",
        )
    except FileNotFoundError:
        raise SystemExit("gh is not on PATH; install the GitHub CLI and authenticate it first")
    if completed.returncode != 0:
        detail = (completed.stderr or completed.stdout or "").strip()
        raise SystemExit(f"gh {' '.join(args)} failed: {detail}")
    return completed.stdout


def list_open_pull_requests(repo: str, limit: int) -> list[dict[str, object]]:
    """Return the open pull requests of one repository with their exact head SHAs."""
    raw = run_gh(
        "pr",
        "list",
        "--repo",
        repo,
        "--state",
        "open",
        "--limit",
        str(limit),
        "--json",
        "number,title,headRefName,headRefOid,updatedAt",
    )
    return json.loads(raw)


def changed_files(diff: str) -> list[str]:
    """List the paths a unified diff touches, in diff order."""
    files = []
    for line in diff.splitlines():
        match = DIFF_FILE_PATTERN.match(line)
        if match:
            files.append(match.group(1))
    return files


def snapshot(repo: str, number: int, out_dir: Path) -> dict[str, object]:
    """Write the diff of one pull request and describe its exact head."""
    raw = run_gh(
        "pr",
        "view",
        str(number),
        "--repo",
        repo,
        "--json",
        "number,title,state,isDraft,baseRefName,headRefName,headRefOid,updatedAt,author",
    )
    meta = json.loads(raw)
    state = str(meta.get("state", ""))
    if state != "OPEN":
        raise SystemExit(
            f"PR #{number} is {state}. Stop here: do not fetch the diff and do not review."
        )

    out_dir.mkdir(parents=True, exist_ok=True)
    head_oid = str(meta["headRefOid"])
    diff_path = out_dir / f"pr-{meta['number']}-{head_oid[:7]}.diff"
    diff = run_gh("pr", "diff", str(number), "--repo", repo)
    diff_path.write_text(diff, encoding="utf-8")
    files = changed_files(diff)

    return {
        "repo": repo,
        "number": meta["number"],
        "title": meta["title"],
        "state": state,
        "isDraft": meta["isDraft"],
        "base": meta["baseRefName"],
        "head": meta["headRefName"],
        "headOid": head_oid,
        "updatedAt": meta["updatedAt"],
        "fileCount": len(files),
        "files": files,
        "diffPath": str(diff_path),
    }


def main() -> int:
    """List open pull requests or snapshot one of them."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True, help="repository as owner/repo")
    parser.add_argument("--number", type=int, help="pull request number to snapshot")
    parser.add_argument(
        "--list", action="store_true", help="list open pull requests with their head SHAs"
    )
    parser.add_argument(
        "--out-dir",
        default=str(Path(tempfile.gettempdir())),
        help="directory the diff file is written to (default: the temporary directory)",
    )
    parser.add_argument("--limit", type=int, default=50, help="how many pull requests to list")
    args = parser.parse_args()

    if args.list and args.number:
        raise SystemExit("--list and --number are mutually exclusive")
    if not args.list and not args.number:
        raise SystemExit("pass --list or --number")

    if args.list:
        for pr in list_open_pull_requests(args.repo, args.limit):
            print(
                "\t".join(
                    [
                        str(pr.get("number", "")),
                        str(pr.get("headRefOid", "")),
                        str(pr.get("headRefName", "")),
                        str(pr.get("title", "")),
                    ]
                )
            )
        return 0

    report = snapshot(args.repo, args.number, Path(args.out_dir))
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
