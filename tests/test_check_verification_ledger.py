# SPDX-License-Identifier: Apache-2.0
"""Regression tests for the lightweight x2rust verification ledger checker."""

import contextlib
import copy
import importlib.util
import io
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "x2rust" / "scripts" / "check_verification_ledger.py"
TEMPLATE = ROOT / "x2rust" / "assets" / "verification-ledger.example.json"


def load_checker():
    spec = importlib.util.spec_from_file_location("verification_ledger_under_test", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    previous, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = previous
    return module


def valid_ledger():
    return json.loads(TEMPLATE.read_text(encoding="utf-8"))


class VerificationLedgerTest(unittest.TestCase):
    def setUp(self):
        self.checker = load_checker()

    def errors(self, ledger):
        return self.checker.validate_ledger(ledger)

    def test_template_is_valid(self):
        self.assertEqual([], self.errors(valid_ledger()))

    def test_taint_blocks_complete(self):
        ledger = valid_ledger()
        ledger["taint"] = [
            {"flag": "--skip-security-audit", "reason": "not run", "scope": "security"}
        ]
        self.assertTrue(any("taint" in error for error in self.errors(ledger)))

    def test_negative_control_must_fail_as_expected(self):
        ledger = valid_ledger()
        ledger["controls"]["negative"][0]["result"] = "PASS"
        self.assertTrue(any("FAIL_AS_EXPECTED" in error for error in self.errors(ledger)))

    def test_complete_requires_controls(self):
        ledger = valid_ledger()
        del ledger["controls"]
        errors = self.errors(ledger)
        self.assertTrue(any("controls" in error for error in errors))

    def test_incomplete_allows_missing_controls(self):
        ledger = valid_ledger()
        del ledger["controls"]
        ledger["conclusion"] = "INCOMPLETE"
        self.assertEqual([], self.errors(ledger))

    def test_open_high_severity_finding_blocks_complete(self):
        ledger = valid_ledger()
        ledger["findings"] = [
            {"id": "F1", "severity": "P1", "status": "OPEN", "evidence": "logs/F1.txt"}
        ]
        self.assertTrue(any("P0/P1" in error for error in self.errors(ledger)))

    def test_oracle_and_intended_specification_must_differ(self):
        ledger = valid_ledger()
        ledger["specifications"]["intended"]["source"] = ledger["specifications"][
            "behavioral_oracle"
        ]["source"]
        self.assertTrue(any("must differ" in error for error in self.errors(ledger)))

    def test_complete_requires_behavior_and_differential_checks(self):
        ledger = valid_ledger()
        ledger["checks"] = [check for check in ledger["checks"] if check["kind"] != "differential"]
        self.assertTrue(any("differential" in error for error in self.errors(ledger)))

    def test_open_discrepancy_blocks_complete(self):
        ledger = valid_ledger()
        ledger["specifications"]["discrepancies"] = [
            {"id": "D1", "summary": "oracle differs from intended specification", "status": "OPEN"}
        ]
        self.assertTrue(any("OPEN discrepancy" in error for error in self.errors(ledger)))

    def test_pass_requires_zero_exit_code(self):
        ledger = valid_ledger()
        ledger["checks"][0]["exit_code"] = 1
        self.assertTrue(any("exit_code 0" in error for error in self.errors(ledger)))

    def test_compatibility_only_requires_reason(self):
        ledger = valid_ledger()
        ledger["specifications"]["independence"] = "compatibility_only"
        del ledger["specifications"]["intended"]
        self.assertTrue(any("reason" in error for error in self.errors(ledger)))
        ledger["specifications"]["reason"] = "approved refactor with identical behavior only"
        self.assertEqual([], self.errors(ledger))

    def test_invalid_json_is_reported_by_main(self):
        # The CLI path is separate from validate_ledger; exercise it with a temporary file.
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "ledger.json"
            path.write_text("{not json", encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(1, self.checker.main([str(path)]))

    def test_mutation_helpers_do_not_change_the_template(self):
        ledger = valid_ledger()
        mutated = copy.deepcopy(ledger)
        mutated["conclusion"] = "INCOMPLETE"
        self.assertEqual("COMPLETE", ledger["conclusion"])


if __name__ == "__main__":
    unittest.main()
