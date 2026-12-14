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
EVIDENCE = ROOT / "x2rust" / "references" / "common" / "evidence.md"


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


def concrete(value, path="v"):
    """Replace the template placeholders with a value that is unique per field.

    A single shared replacement would make `execution.performed_by` and
    `specifications.intended.approved_by` equal, which the checker rejects.
    """
    if isinstance(value, str):
        return re.sub(r"<[^>]+>", f"concrete-{path}", value)
    if isinstance(value, list):
        return [concrete(item, f"{path}[{index}]") for index, item in enumerate(value)]
    if isinstance(value, dict):
        return {key: concrete(item, f"{path}.{key}") for key, item in value.items()}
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


# Which checker constant documents which ledger object. The reference must document
# every constant the checker knows, so a new field set cannot appear without a
# matching row in the shipped field table.
DOCUMENTED_OBJECTS = {
    "ledger": "LEDGER_FIELDS",
    "ledger.execution": "EXECUTION_FIELDS",
    "ledger.snapshot": "SNAPSHOT_FIELDS",
    "ledger.specifications": "SPECIFICATION_FIELDS",
    "ledger.specifications.behavioral_oracle": "ORACLE_FIELDS",
    "ledger.specifications.intended": "INTENDED_FIELDS",
    "ledger.specifications.invariants[]": "INVARIANT_FIELDS",
    "ledger.specifications.discrepancies[]": "DISCREPANCY_FIELDS",
    "ledger.checks[]": "CHECK_FIELDS",
    "ledger.controls": "CONTROL_FIELDS",
    "ledger.controls.positive[]": "CONTROL_ENTRY_FIELDS",
    "ledger.controls.negative[]": "CONTROL_ENTRY_FIELDS",
    "ledger.taint[]": "TAINT_FIELDS",
    "ledger.findings[]": "FINDING_FIELDS",
}


def documented_rows(text: str) -> dict:
    """The field table of `evidence.md` as {object: (allowed, required)}."""
    section = text.split("### 账本字段表", 1)[1]
    rows: dict = {}
    for line in section.splitlines():
        stripped = line.strip()
        if not stripped.startswith("|"):
            if rows:
                break
            continue
        cells = [cell.strip() for cell in stripped.strip("|").split("|")]
        if len(cells) != 3:
            continue
        objects = re.findall(r"`([^`]+)`", cells[0])
        allowed = set(re.findall(r"`([^`]+)`", cells[1]))
        required = set(re.findall(r"`([^`]+)`", cells[2]))
        for name in objects:
            rows[name] = (allowed, required)
    return rows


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

    def test_schema_version_requires_integer_one(self):
        for version in (True, False, 1.0, "1"):
            ledger = complete_ledger()
            ledger["schema_version"] = version
            with self.subTest(version=version):
                self.assertTrue(any("schema_version" in error for error in self.errors(ledger)))

    def test_execution_performed_by_is_required(self):
        ledger = complete_ledger()
        del ledger["execution"]["performed_by"]
        self.assertTrue(any("performed_by" in error for error in self.errors(ledger)))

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

    def test_required_checks_must_bind_implementation(self):
        for kind in ("behavior", "differential", "execution_path"):
            ledger = complete_ledger()
            entry = next(check for check in ledger["checks"] if check["kind"] == kind)
            entry["inputs"] = ["snapshot.toolchain"]
            with self.subTest(kind=kind):
                self.assertTrue(
                    any(
                        f"{kind} must bind snapshot.implementation" in error
                        for error in self.errors(ledger)
                    )
                )

    def test_differential_must_bind_oracle_snapshot_and_toolchain(self):
        for dependency in ("snapshot.toolchain", "specifications.behavioral_oracle.snapshot"):
            ledger = complete_ledger()
            entry = next(check for check in ledger["checks"] if check["kind"] == "differential")
            entry["inputs"] = [item for item in entry["inputs"] if item != dependency]
            with self.subTest(dependency=dependency):
                self.assertTrue(
                    any(dependency in error for error in self.errors(ledger)),
                    self.errors(ledger),
                )

    def test_complete_requires_exit_code_zero(self):
        ledger = complete_ledger()
        ledger["checks"][0]["exit_code"] = 1
        self.assertTrue(any("exit code 0" in error for error in self.errors(ledger)))

    def test_fail_requires_nonzero_exit_code(self):
        ledger = complete_ledger()
        ledger["checks"][0]["result"] = "FAIL"
        ledger["checks"][0]["exit_code"] = 0
        self.assertTrue(any("FAIL requires" in error for error in self.errors(ledger)))

    def test_blocked_and_not_run_require_null_exit_code(self):
        for result in ("BLOCKED", "NOT_RUN"):
            for exit_code in (0, 1):
                ledger = complete_ledger()
                ledger["checks"][0]["result"] = result
                ledger["checks"][0]["exit_code"] = exit_code
                with self.subTest(result=result, exit_code=exit_code):
                    self.assertTrue(
                        any(
                            f"{result} requires exit_code null" in error
                            for error in self.errors(ledger)
                        )
                    )

    def test_negative_control_must_fail_as_expected(self):
        ledger = template_ledger()
        ledger["controls"]["negative"][0]["result"] = "PASS"
        self.assertTrue(any("FAIL_AS_EXPECTED" in error for error in self.errors(ledger)))

    def test_control_ids_are_unique_across_groups(self):
        duplicate_positive = complete_ledger()
        duplicate_positive["controls"]["positive"].append(
            copy.deepcopy(duplicate_positive["controls"]["positive"][0])
        )
        self.assertTrue(
            any("duplicate control id" in error for error in self.errors(duplicate_positive))
        )

        duplicate_across = complete_ledger()
        duplicate_across["controls"]["negative"][0]["id"] = duplicate_across["controls"][
            "positive"
        ][0]["id"]
        self.assertTrue(
            any("duplicate control id" in error for error in self.errors(duplicate_across))
        )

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

    def test_waived_finding_requires_authorization_evidence_and_approver(self):
        ledger = complete_ledger()
        ledger["findings"] = [{"id": "F1", "severity": "P2", "status": "WAIVED"}]
        errors = self.errors(ledger)
        for field in ("evidence", "authorization", "authorized_by"):
            self.assertTrue(any(field in error for error in errors), errors)

        ledger["findings"][0].update(
            {
                "evidence": "logs/F1.txt",
                "authorization": "DECISIONS.md#F1",
                "authorized_by": "maintainer",
            }
        )
        self.assertEqual([], self.errors(ledger))

    def test_rejected_finding_requires_authorization_and_counter_evidence(self):
        ledger = complete_ledger()
        ledger["findings"] = [{"id": "F1", "severity": "P0", "status": "REJECTED"}]
        errors = self.errors(ledger)
        for field in ("evidence", "authorization", "authorized_by"):
            self.assertTrue(any(field in error for error in errors), errors)

        ledger["findings"][0].update(
            {
                "evidence": "logs/F1.txt",
                "authorization": "DECISIONS.md#F1",
                "authorized_by": "maintainer",
            }
        )
        self.assertEqual([], self.errors(ledger))

    def test_waived_and_rejected_findings_cannot_be_self_authorized(self):
        for status in ("WAIVED", "REJECTED"):
            ledger = complete_ledger()
            ledger["execution"]["performed_by"] = "migration-agent"
            ledger["findings"] = [
                {
                    "id": "F1",
                    "severity": "P0",
                    "status": status,
                    "evidence": "logs/F1.txt",
                    "authorization": "DECISIONS.md#F1",
                    "authorized_by": " migration-agent ",
                }
            ]
            with self.subTest(status=status):
                self.assertTrue(
                    any(
                        "authorized_by must differ from migration executor" in error
                        for error in self.errors(ledger)
                    )
                )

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

    def test_adjudicated_discrepancy_requires_adjudicator_and_authorization(self):
        ledger = complete_ledger()
        ledger["specifications"]["discrepancies"] = [
            {
                "id": "D1",
                "summary": "oracle differs from intended specification",
                "status": "ADJUDICATED",
                "decision": "keep the intended specification",
            }
        ]
        errors = self.errors(ledger)
        self.assertTrue(any("adjudicated_by" in error for error in errors))
        self.assertTrue(any("authorization" in error for error in errors))

        discrepancy = ledger["specifications"]["discrepancies"][0]
        discrepancy["adjudicated_by"] = "product-owner"
        discrepancy["authorization"] = "DECISIONS.md#D1"
        self.assertEqual([], self.errors(ledger))

    def test_adjudicator_must_differ_from_migration_executor(self):
        ledger = complete_ledger()
        ledger["execution"]["performed_by"] = "migration-agent"
        ledger["specifications"]["discrepancies"] = [
            {
                "id": "D1",
                "summary": "oracle differs from intended specification",
                "status": "ADJUDICATED",
                "decision": "keep the intended specification",
                "adjudicated_by": "migration-agent",
                "authorization": "DECISIONS.md#D1",
            }
        ]
        self.assertTrue(
            any("must differ from migration executor" in error for error in self.errors(ledger))
        )

    def test_waived_discrepancy_cannot_be_self_authorized(self):
        ledger = complete_ledger()
        ledger["execution"]["performed_by"] = "migration-agent"
        ledger["specifications"]["discrepancies"] = [
            {
                "id": "D1",
                "summary": "oracle differs from intended specification",
                "status": "WAIVED",
                "authorized_by": " migration-agent ",
            }
        ]
        self.assertTrue(
            any(
                "authorized_by must differ from migration executor" in error
                for error in self.errors(ledger)
            )
        )

    def test_ids_are_unique_within_collections(self):
        ledger = complete_ledger()
        ledger["checks"].append(copy.deepcopy(ledger["checks"][0]))
        self.assertTrue(any("duplicate check id" in error for error in self.errors(ledger)))

        ledger = complete_ledger()
        ledger["specifications"]["invariants"].append(
            copy.deepcopy(ledger["specifications"]["invariants"][0])
        )
        self.assertTrue(any("duplicate invariant id" in error for error in self.errors(ledger)))

        ledger = complete_ledger()
        discrepancy = {
            "id": "D1",
            "summary": "oracle differs from intended specification",
            "status": "OPEN",
        }
        ledger["specifications"]["discrepancies"] = [
            copy.deepcopy(discrepancy),
            copy.deepcopy(discrepancy),
        ]
        self.assertTrue(any("duplicate discrepancy id" in error for error in self.errors(ledger)))

        ledger = complete_ledger()
        finding = {"id": "F1", "severity": "P2", "status": "FIXED", "evidence": "logs/F1.txt"}
        ledger["findings"] = [copy.deepcopy(finding), copy.deepcopy(finding)]
        self.assertTrue(any("duplicate finding id" in error for error in self.errors(ledger)))

    def test_complete_rejects_placeholders(self):
        ledger = complete_ledger()
        ledger["snapshot"]["implementation"] = "git:rust@<SHA>"
        self.assertTrue(any("placeholder" in error for error in self.errors(ledger)))

    def test_placeholders_are_case_insensitive(self):
        for placeholder in (
            "<SHA>",
            "<Version>",
            "<Path/To/File>",
            "TODO",
            "todo",
            "FIXME",
            "fixme",
        ):
            ledger = complete_ledger()
            ledger["snapshot"]["implementation"] = f"git:rust@{placeholder}"
            with self.subTest(placeholder=placeholder):
                self.assertTrue(any("placeholder" in error for error in self.errors(ledger)))

    def test_placeholders_with_whitespace_and_unicode_are_rejected(self):
        for placeholder in ("<your name>", "<Path To File>", "<执行者>"):
            ledger = complete_ledger()
            ledger["snapshot"]["implementation"] = f"git:rust@{placeholder}"
            with self.subTest(placeholder=placeholder):
                self.assertTrue(any("placeholder" in error for error in self.errors(ledger)))

    def test_bare_addresses_and_value_prefixes_are_still_placeholders(self):
        # 只有「显示名 <地址>」才是 git 身份；裸地址和 `前缀::<值>` 仍是占位符。
        for text in ("<reviewer@example.com>", "sha256::<digest>"):
            ledger = complete_ledger()
            ledger["execution"]["performed_by"] = text
            with self.subTest(text=text):
                self.assertTrue(any("placeholder" in error for error in self.errors(ledger)))

    def test_placeholder_detection_allows_normal_identifiers(self):
        ledger = complete_ledger()
        ledger["snapshot"]["reference"] = "git:python-ref@deadbeef"
        ledger["snapshot"]["implementation"] = "https://example.invalid/rust/0123?ref=main"
        ledger["checks"][0]["command"] = "cargo test --package x2rust"
        ledger["checks"][0]["evidence"] = "logs/behavior-tests-01.txt"
        self.assertEqual([], self.errors(ledger))

    def test_ordinary_values_are_not_placeholders(self):
        # Rust 泛型与 git 风格身份不是未替换的占位符。
        ledger = complete_ledger()
        ledger["unit"] = "parser::parse_frame::<Vec<u8>>"
        ledger["execution"]["performed_by"] = "Alice <alice@example.com>"
        ledger["specifications"]["discrepancies"] = [
            {
                "id": "D1",
                "summary": "Option<String> null vs missing",
                "status": "OPEN",
            }
        ]
        errors = self.errors(ledger)
        self.assertFalse([error for error in errors if "placeholder" in error], errors)

    def test_incomplete_ledger_can_record_a_failed_control(self):
        # 正控失败与负控里的种子 bug 存活都要能如实写进账本。
        ledger = template_ledger()
        ledger["controls"]["positive"][0]["result"] = "FAIL"
        ledger["controls"]["negative"][0]["result"] = "UNEXPECTED_PASS"
        self.assertEqual([], self.errors(ledger))

    def test_complete_still_requires_the_expected_control_result(self):
        for name, result in (("positive", "FAIL"), ("negative", "UNEXPECTED_PASS")):
            ledger = complete_ledger()
            ledger["controls"][name][0]["result"] = result
            errors = self.errors(ledger)
            self.assertTrue(any("COMPLETE requires" in error for error in errors), (name, errors))

    def test_unknown_control_result_is_rejected(self):
        ledger = template_ledger()
        ledger["controls"]["negative"][0]["result"] = "FAIL"
        self.assertTrue(any("must be one of" in error for error in self.errors(ledger)))

    def test_invariant_source_must_differ_from_the_oracle(self):
        ledger = complete_ledger()
        ledger["specifications"]["intended"] = {
            "status": "NOT_AVAILABLE",
            "reason": "no intended specification was written",
        }
        ledger["specifications"]["invariants"][0]["source"] = ledger["specifications"][
            "behavioral_oracle"
        ]["source"]
        errors = self.errors(ledger)
        self.assertTrue(any("must differ" in error for error in errors), errors)

    def test_independent_needs_a_source_other_than_the_oracle(self):
        ledger = complete_ledger()
        oracle = ledger["specifications"]["behavioral_oracle"]["source"]
        ledger["specifications"]["intended"]["source"] = oracle
        ledger["specifications"]["invariants"][0]["source"] = oracle
        errors = self.errors(ledger)
        self.assertTrue(
            any("at least one source that differs" in error for error in errors), errors
        )

    def test_intended_approver_must_differ_from_the_executor(self):
        ledger = complete_ledger()
        ledger["execution"]["performed_by"] = "migration-agent"
        ledger["specifications"]["intended"]["approved_by"] = " migration-agent "
        errors = self.errors(ledger)
        self.assertTrue(
            any(
                "intended.approved_by: must differ from migration executor" in error
                for error in errors
            ),
            errors,
        )

    def test_unknown_fields_are_rejected(self):
        ledger = complete_ledger()
        ledger["verification_taint"] = [
            {"flag": "--skip-security-audit", "reason": "not run", "scope": "security"}
        ]
        self.assertTrue(any("unknown field" in error for error in self.errors(ledger)))

        ledger = complete_ledger()
        ledger["checks"][0]["notes"] = "extra metadata"
        self.assertTrue(any("unknown field" in error for error in self.errors(ledger)))

    def test_non_string_enum_values_are_reported_without_crashing(self):
        def set_discrepancy_status(ledger, status):
            ledger["specifications"]["discrepancies"] = [
                {
                    "id": "D1",
                    "summary": "oracle differs from intended specification",
                    "status": status,
                }
            ]

        def set_finding(ledger, **fields):
            ledger["findings"] = [{"id": "F1", **fields}]

        cases = {
            "independence": lambda ledger: ledger["specifications"].__setitem__("independence", {}),
            "check-kind": lambda ledger: ledger["checks"][0].__setitem__("kind", []),
            "check-result": lambda ledger: ledger["checks"][0].__setitem__("result", {}),
            "discrepancy-status": lambda ledger: set_discrepancy_status(ledger, []),
            "finding-severity": lambda ledger: set_finding(
                ledger, severity={}, status="FIXED", evidence="logs/F1"
            ),
            "finding-status": lambda ledger: set_finding(
                ledger, severity="P2", status=[], evidence="logs/F1"
            ),
            "control-result": lambda ledger: ledger["controls"]["positive"][0].__setitem__(
                "result", {}
            ),
            "conclusion": lambda ledger: ledger.__setitem__("conclusion", []),
        }

        for name, mutate in cases.items():
            ledger = complete_ledger()
            mutate(ledger)
            with self.subTest(field=name):
                errors = self.errors(ledger)
                self.assertTrue(errors)
                self.assertTrue(any("must be a string" in error for error in errors))

    def test_invalid_ledger_shapes_are_reported_without_raising(self):
        malformed = [
            None,
            [],
            {"schema_version": []},
            {"specifications": {"discrepancies": None}, "conclusion": "COMPLETE"},
            {"specifications": {"discrepancies": 3}, "conclusion": "COMPLETE"},
            {"checks": [{"kind": [], "result": {}, "inputs": {}}], "conclusion": "COMPLETE"},
            {"controls": {"positive": {}, "negative": []}, "conclusion": "COMPLETE"},
            {
                "findings": [{"severity": {}, "status": []}],
                "conclusion": "COMPLETE",
            },
        ]
        for index, ledger in enumerate(malformed):
            with self.subTest(index=index):
                errors = self.errors(ledger)
                self.assertTrue(errors)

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

    def test_invalid_ledger_shape_is_reported_by_main(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "ledger.json"
            path.write_text(
                json.dumps({"specifications": {"discrepancies": None}, "conclusion": "COMPLETE"}),
                encoding="utf-8",
            )
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(1, self.checker.main([str(path)]))

    def test_mutation_helpers_do_not_change_the_template(self):
        ledger = template_ledger()
        mutated = copy.deepcopy(ledger)
        mutated["conclusion"] = "COMPLETE"
        self.assertEqual("INCOMPLETE", ledger["conclusion"])


class DocumentedLedgerFieldsTest(unittest.TestCase):
    """The shipped field table must describe the schema the checker actually accepts.

    The reference and the checker disagreed about taint authorization, finding fields
    and the `NOT_AVAILABLE` form, and an agent could only discover that by running the
    checker. The table is now part of the shipped reference, and this test keeps it in
    step with the checker constants.
    """

    def setUp(self):
        self.checker = load_checker()
        self.rows = documented_rows(EVIDENCE.read_text(encoding="utf-8"))

    def test_the_field_table_documents_every_object(self):
        self.assertEqual(set(DOCUMENTED_OBJECTS), set(self.rows))

    def test_the_documented_fields_match_the_checker(self):
        for name, constant in DOCUMENTED_OBJECTS.items():
            with self.subTest(object=name):
                allowed, required = self.rows[name]
                self.assertEqual(set(getattr(self.checker, constant)), allowed)
                self.assertTrue(required <= allowed, f"{name}: required fields are not allowed")

    def test_no_checker_constant_is_left_undocumented(self):
        constants = {
            name
            for name in dir(self.checker)
            if name.endswith("_FIELDS") and isinstance(getattr(self.checker, name), set)
        }
        documented = set(DOCUMENTED_OBJECTS.values())
        self.assertEqual(constants, documented)

    def test_the_documented_conditional_requirements_are_stated(self):
        text = EVIDENCE.read_text(encoding="utf-8")
        for phrase in (
            "NOT_AVAILABLE",
            "compatibility_only",
            "DECISIONS.md",
            "开放的 P2/P3 不阻止 `COMPLETE`",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, text)


if __name__ == "__main__":
    unittest.main()
