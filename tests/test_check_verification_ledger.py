# SPDX-License-Identifier: Apache-2.0
"""Regression tests for the lightweight x2rust verification ledger checker."""

import contextlib
import copy
import importlib.util
import io
import json
import re
import sys
import tempfile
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


def template_ledger():
    return json.loads(TEMPLATE.read_text(encoding="utf-8"))


def concrete(value):
    if isinstance(value, str):
        return re.sub(r"<[^>]+>", "concrete", value)
    if isinstance(value, list):
        return [concrete(item) for item in value]
    if isinstance(value, dict):
        return {key: concrete(item) for key, item in value.items()}
    return value


def complete_ledger():
    ledger = concrete(template_ledger())
    ledger["conclusion"] = "COMPLETE"
    for check in ledger["checks"]:
        check["result"] = "PASS"
        check["exit_code"] = 0
    for control in ledger["controls"]["positive"]:
        control["result"] = "PASS"
    for control in ledger["controls"]["negative"]:
        control["result"] = "FAIL_AS_EXPECTED"
    return ledger


class VerificationLedgerTest(unittest.TestCase):
    def setUp(self):
        self.checker = load_checker()

    def errors(self, ledger):
        return self.checker.validate_ledger(ledger)

    def test_template_is_incomplete_and_valid(self):
        ledger = template_ledger()
        self.assertEqual("INCOMPLETE", ledger["conclusion"])
        self.assertEqual([], self.errors(ledger))

    def test_complete_ledger_is_valid(self):
        self.assertEqual([], self.errors(complete_ledger()))

    def test_taint_blocks_complete(self):
        ledger = complete_ledger()
        ledger["taint"] = [
            {"flag": "--skip-security-audit", "reason": "not run", "scope": "security"}
        ]
        self.assertTrue(any("taint" in error for error in self.errors(ledger)))

    def test_behavior_failure_blocks_complete(self):
        ledger = complete_ledger()
        behavior = next(check for check in ledger["checks"] if check["kind"] == "behavior")
        behavior["result"] = "FAIL"
        behavior["exit_code"] = 1
        errors = self.errors(ledger)
        self.assertTrue(any("every check to PASS" in error for error in errors))

    def test_blocked_differential_blocks_complete(self):
        ledger = complete_ledger()
        differential = next(check for check in ledger["checks"] if check["kind"] == "differential")
        differential["result"] = "BLOCKED"
        differential["exit_code"] = None
        self.assertTrue(any("every check to PASS" in error for error in self.errors(ledger)))

    def test_not_run_check_blocks_complete(self):
        ledger = complete_ledger()
        ledger["checks"][0]["result"] = "NOT_RUN"
        ledger["checks"][0]["exit_code"] = None
        self.assertTrue(any("every check to PASS" in error for error in self.errors(ledger)))

    def test_complete_requires_execution_path(self):
        ledger = complete_ledger()
        ledger["checks"] = [
            check for check in ledger["checks"] if check["kind"] != "execution_path"
        ]
        self.assertTrue(any("execution_path" in error for error in self.errors(ledger)))

    def test_execution_path_must_bind_implementation(self):
        ledger = complete_ledger()
        entry = next(check for check in ledger["checks"] if check["kind"] == "execution_path")
        entry["inputs"] = ["snapshot.toolchain"]
        self.assertTrue(any("snapshot.implementation" in error for error in self.errors(ledger)))

    def test_complete_requires_exit_code_zero(self):
        ledger = complete_ledger()
        ledger["checks"][0]["exit_code"] = 1
        self.assertTrue(any("exit code 0" in error for error in self.errors(ledger)))

    def test_negative_control_must_fail_as_expected(self):
        ledger = template_ledger()
        ledger["controls"]["negative"][0]["result"] = "PASS"
        self.assertTrue(any("FAIL_AS_EXPECTED" in error for error in self.errors(ledger)))

    def test_complete_requires_controls(self):
        ledger = complete_ledger()
        del ledger["controls"]
        errors = self.errors(ledger)
        self.assertTrue(any("controls" in error for error in errors))

    def test_incomplete_allows_missing_controls(self):
        ledger = template_ledger()
        del ledger["controls"]
        self.assertEqual([], self.errors(ledger))

    def test_open_high_severity_finding_blocks_complete(self):
        ledger = complete_ledger()
        ledger["findings"] = [
            {"id": "F1", "severity": "P1", "status": "OPEN", "evidence": "logs/F1.txt"}
        ]
        self.assertTrue(any("P0/P1" in error for error in self.errors(ledger)))

    def test_waived_finding_requires_authorization(self):
        ledger = complete_ledger()
        ledger["findings"] = [{"id": "F1", "severity": "P2", "status": "WAIVED"}]
        self.assertTrue(any("authorization" in error for error in self.errors(ledger)))

    def test_oracle_and_intended_specification_must_differ(self):
        ledger = template_ledger()
        ledger["specifications"]["intended"]["source"] = ledger["specifications"][
            "behavioral_oracle"
        ]["source"]
        self.assertTrue(any("must differ" in error for error in self.errors(ledger)))

    def test_complete_requires_behavior_and_differential_checks(self):
        ledger = complete_ledger()
        ledger["checks"] = [
            check for check in ledger["checks"] if check["kind"] not in {"behavior", "differential"}
        ]
        errors = self.errors(ledger)
        self.assertTrue(any("behavior" in error for error in errors))
        self.assertTrue(any("differential" in error for error in errors))

    def test_open_discrepancy_blocks_complete(self):
        ledger = complete_ledger()
        ledger["specifications"]["discrepancies"] = [
            {"id": "D1", "summary": "oracle differs from intended specification", "status": "OPEN"}
        ]
        self.assertTrue(any("OPEN discrepancy" in error for error in self.errors(ledger)))

    def test_complete_rejects_placeholders(self):
        ledger = template_ledger()
        ledger["conclusion"] = "COMPLETE"
        self.assertTrue(any("placeholder" in error for error in self.errors(ledger)))

    def test_compatibility_only_requires_reason(self):
        ledger = template_ledger()
        ledger["specifications"]["independence"] = "compatibility_only"
        del ledger["specifications"]["intended"]
        self.assertTrue(any("reason" in error for error in self.errors(ledger)))
        ledger["specifications"]["reason"] = "approved refactor with identical behavior only"
        self.assertEqual([], self.errors(ledger))

    def test_invalid_json_is_reported_by_main(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "ledger.json"
            path.write_text("{not json", encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(1, self.checker.main([str(path)]))

    def test_mutation_helpers_do_not_change_the_template(self):
        ledger = template_ledger()
        mutated = copy.deepcopy(ledger)
        mutated["conclusion"] = "COMPLETE"
        self.assertEqual("INCOMPLETE", ledger["conclusion"])


if __name__ == "__main__":
    unittest.main()
