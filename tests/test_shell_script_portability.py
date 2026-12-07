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
Positional and special parameters (`$1`, `$@`, `$?`, ...) are a single character and
parse correctly, so they are not reported.

Only tracked scripts are scanned, so a local run reports the same set a clean checkout
does; an untracked scratch script cannot make the suite fail somewhere CI never looks.
"""

import re
import subprocess
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SKIP_DIRS = {".git", ".venv", "__pycache__", "output"}
# A named expansion immediately followed by a non-ASCII byte.
UNBRACED_BEFORE_MULTIBYTE = re.compile(r"\$([A-Za-z_][A-Za-z0-9_]*)([^\x00-\x7f])")


def shell_scripts():
    """Tracked shell scripts, falling back to the working tree outside a git checkout."""
    listed = subprocess.run(
        ["git", "ls-files", "-z", "--", "*.sh"],
        cwd=REPO,
        capture_output=True,
        check=False,
    )
    if listed.returncode == 0:
        names = listed.stdout.decode("utf-8").split("\0")
        paths = [REPO / name for name in names if name]
    else:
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


if __name__ == "__main__":
    unittest.main()
