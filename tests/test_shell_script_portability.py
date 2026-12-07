# SPDX-License-Identifier: Apache-2.0
"""Keep shell expansions portable across the bash versions the scripts actually meet.

bash 3.2 (macOS /bin/bash) and bash 4.4 treat every byte of a multi-byte character as
a legal variable-name character, so in `"$VAR（"` the expansion swallows the leading
byte of `（` and becomes the unknown variable `${VAR\\xef}`; under `set -u` the script
dies with `unbound variable` and prints nothing that explains why. bash 5 parses the
same line correctly, which is why the CI matrix (Ubuntu, bash 5) stays green while a
macOS checkout fails, and the Windows leg skips these scripts altogether. The failure
is therefore invisible to both runtime legs and has to be caught statically.

A named expansion must be written `${VAR}` whenever a non-ASCII character follows it.
Positional and special parameters (`$1`, `$@`, `$?`, `$$`, `$-`, ...) are a single
character and parse correctly, so they are not reported. `$_` is the exception worth
knowing about: it is a special parameter but also a legal name, so bash 3.2 and 4.4 fold
the next byte into it exactly like a user variable (`"$_（"` dies the same way), and the
check reports it as a name. Narrowing the pattern to skip `$_` would hide a real failure.

Only tracked scripts are scanned, so a local run reports the same set a clean checkout
does; an untracked scratch script cannot make the suite fail somewhere CI never looks.
"""

import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parents[1]
# Patch targets by module object so the name the test runner gives this file is irrelevant.
MODULE = sys.modules[__name__]
SKIP_DIRS = {".git", ".venv", "__pycache__", "output"}
# A named expansion immediately followed by a non-ASCII byte.
UNBRACED_BEFORE_MULTIBYTE = re.compile(r"\$([A-Za-z_][A-Za-z0-9_]*)([^\x00-\x7f])")


def tracked_shell_scripts():
    """Paths from the git index, or None when there is no git to ask."""
    git = shutil.which("git")
    if git is None:
        return None
    try:
        listed = subprocess.run(
            [git, "ls-files", "-z", "--", "*.sh"],
            cwd=REPO,
            capture_output=True,
            check=False,
        )
    except OSError:  # present on PATH but not executable here
        return None
    if listed.returncode != 0:  # not a repository, or no index to read
        return None
    return [REPO / name for name in listed.stdout.decode("utf-8").split("\0") if name]


def shell_scripts():
    """Tracked shell scripts, falling back to the working tree when git cannot be asked."""
    paths = tracked_shell_scripts()
    if paths is None:
        paths = sorted(REPO.rglob("*.sh"))
    for path in paths:
        if SKIP_DIRS.intersection(path.relative_to(REPO).parts):
            continue
        yield path


def offending_expansions(text):
    for number, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith("#"):
            continue
        for match in UNBRACED_BEFORE_MULTIBYTE.finditer(line):
            yield number, line, match


class UnbracedExpansionTest(unittest.TestCase):
    def test_named_expansions_before_non_ascii_are_braced(self):
        scripts = list(shell_scripts())
        self.assertTrue(scripts, "no shell scripts found to check")
        for path in scripts:
            for number, line, match in offending_expansions(path.read_text(encoding="utf-8")):
                with self.subTest(script=path.relative_to(REPO).as_posix(), line=number):
                    self.fail(
                        f"write ${{{match.group(1)}}} instead of ${match.group(1)}: "
                        f"bash 3.2/4.4 fold the next multi-byte character into the "
                        f"variable name and abort under `set -u`\n  {line.strip()}"
                    )


class ExpansionPatternTest(unittest.TestCase):
    def test_single_character_parameters_are_not_reported(self):
        for literal in ("$1（", "$@（", "$?（", "$$（", "$-（", "$*（", "$#（"):
            with self.subTest(literal=literal):
                self.assertIsNone(UNBRACED_BEFORE_MULTIBYTE.search(literal))

    def test_dollar_underscore_is_reported_as_a_name(self):
        # `_` is a special parameter *and* a legal name start, so old bash folds the
        # next byte into it exactly as it does for a user variable; skipping it would
        # hide a real `unbound variable`.
        match = UNBRACED_BEFORE_MULTIBYTE.search("$_（suffix）")
        self.assertIsNotNone(match)
        self.assertEqual(match.group(1), "_")


class GitFallbackTest(unittest.TestCase):
    def assert_working_tree_fallback(self):
        self.assertIsNone(tracked_shell_scripts())
        scripts = list(shell_scripts())
        self.assertTrue(scripts, "fallback found no shell scripts")
        for path in scripts:
            self.assertTrue(path.suffix == ".sh", path)

    def test_falls_back_when_git_is_not_installed(self):
        with mock.patch.object(MODULE, "shutil", mock.Mock(which=lambda _: None)):
            self.assert_working_tree_fallback()

    def test_falls_back_when_git_cannot_be_started(self):
        missing = mock.Mock(which=lambda _: "/nonexistent/git")
        with mock.patch.object(MODULE, "shutil", missing):
            self.assert_working_tree_fallback()


if __name__ == "__main__":
    unittest.main()
