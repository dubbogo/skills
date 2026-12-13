# SPDX-License-Identifier: Apache-2.0
"""Check verify_artifacts.py: the xlsx comparison must apply the registered tolerance
to integral cells too.

openpyxl writes 100.0 as `<v>100</v>` and reads it back as an int, so a tolerance
branch that only accepts floats never applies to values that land on a whole number.
"""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = (
    Path(__file__).resolve().parents[1]
    / "x2rust"
    / "scripts"
    / "web-service"
    / "verify_artifacts.py"
)

try:
    from openpyxl import Workbook

    HAS_OPENPYXL = True
except ImportError:  # pragma: no cover - optional dependency
    HAS_OPENPYXL = False


@unittest.skipUnless(HAS_OPENPYXL, "needs openpyxl")
class VerifyArtifactsXlsxTest(unittest.TestCase):
    def write_xlsx(self, path, values):
        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "S"
        for row in values:
            sheet.append(row)
        workbook.save(path)

    def compare(self, py_values, rs_values, *extra):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            py_file = root / "py.xlsx"
            rs_file = root / "rs.xlsx"
            self.write_xlsx(py_file, py_values)
            self.write_xlsx(rs_file, rs_values)
            env = {**os.environ, "PYTHONUTF8": "1", "PYTHONDONTWRITEBYTECODE": "1"}
            return subprocess.run(
                [sys.executable, str(SCRIPT), "xlsx", str(py_file), str(rs_file), *extra],
                capture_output=True,
                text=True,
                encoding="utf-8",
                env=env,
                check=False,
            )

    def test_integral_cell_difference_uses_the_registered_tolerance(self):
        result = self.compare([[100.0]], [[99.99999999999999]], "--rel-tol", "1e-9")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("容差内差异", result.stdout)

    def test_integral_cell_difference_fails_without_a_tolerance(self):
        result = self.compare([[100.0]], [[99.99999999999999]])
        self.assertEqual(result.returncode, 1)
        self.assertIn("100 != 99.99999999999999", result.stdout)

    def test_integral_cells_that_are_equal_pass_exactly(self):
        result = self.compare([[100.0]], [[100]])
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("逐格一致", result.stdout)

    def test_float_cells_keep_their_tolerance(self):
        result = self.compare([[1.5]], [[1.5 + 1e-13]], "--rel-tol", "1e-9")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("容差内差异", result.stdout)

    def test_a_difference_beyond_the_tolerance_still_fails(self):
        result = self.compare([[100.0]], [[90.0]], "--rel-tol", "1e-9")
        self.assertEqual(result.returncode, 1)
        self.assertIn("100 != 90", result.stdout)


if __name__ == "__main__":
    unittest.main()
