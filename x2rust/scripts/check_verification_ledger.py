#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check a lightweight x2rust verification ledger for consistency.

This is not a proof checker and does not read the evidence files. It rejects
ledgers that claim COMPLETE while hiding taint, unresolved discrepancies, open
high-severity findings, missing controls, or a non-independent specification.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

RESULTS = {"PASS", "FAIL", "BLOCKED", "NOT_RUN"}
CHECK_KINDS = {
    "behavior",
    "differential",
    "execution_path",
    "performance",
    "security",
    "boundary",
    "other",
}
REQUIRED_COMPLETE_KINDS = ("behavior", "differential", "execution_path")
CONCLUSIONS = {"COMPLETE", "INCOMPLETE", "BLOCKED"}
DISCREPANCY_STATUSES = {"OPEN", "ADJUDICATED", "WAIVED"}
FINDING_STATUSES = {"OPEN", "ACCEPTED", "FIXED", "WAIVED", "REJECTED"}
SEVERITIES = {"P0", "P1", "P2", "P3"}
PLACEHOLDER = re.compile(r"<[a-z0-9][a-z0-9_.:/@+-]*>|\b(?:TODO|TBD|FIXME)\b")


def _map(value: Any, path: str, errors: list[str]) -> dict[str, Any]:
    if not isinstance(value, dict):
        errors.append(f"{path}: must be an object")
        return {}
    return value


def _list(value: Any, path: str, errors: list[str]) -> list[Any]:
    if not isinstance(value, list):
        errors.append(f"{path}: must be an array")
        return []
    return value


def _string(
    mapping: dict[str, Any],
    key: str,
    path: str,
    errors: list[str],
) -> str | None:
    value = mapping.get(key)
    if not isinstance(value, str) or not value.strip():
        errors.append(f"{path}.{key}: must be a nonempty string")
        return None
    return value


def _check_specifications(specs: dict[str, Any], errors: list[str]) -> None:
    """Validate the recorded specification sources and any discrepancy entries."""
    path = "ledger.specifications"
    independence = specs.get("independence")
    if independence not in {"independent", "compatibility_only"}:
        errors.append(f"{path}.independence: must be independent or compatibility_only")
        independence = None

    oracle = _map(specs.get("behavioral_oracle"), f"{path}.behavioral_oracle", errors)
    oracle_source = _string(oracle, "source", f"{path}.behavioral_oracle", errors)
    _string(oracle, "snapshot", f"{path}.behavioral_oracle", errors)

    intended_value = specs.get("intended")
    intended_source = None
    if intended_value is not None:
        intended = _map(intended_value, f"{path}.intended", errors)
        if intended.get("status") == "NOT_AVAILABLE":
            _string(intended, "reason", f"{path}.intended", errors)
        else:
            intended_source = _string(intended, "source", f"{path}.intended", errors)
            _string(intended, "snapshot", f"{path}.intended", errors)
            _string(intended, "approved_by", f"{path}.intended", errors)

    invariants = _list(specs.get("invariants", []), f"{path}.invariants", errors)
    for index, item in enumerate(invariants):
        entry = _map(item, f"{path}.invariants[{index}]", errors)
        _string(entry, "id", f"{path}.invariants[{index}]", errors)
        _string(entry, "source", f"{path}.invariants[{index}]", errors)
        _string(entry, "snapshot", f"{path}.invariants[{index}]", errors)

    if independence == "independent":
        if not intended_source and not invariants:
            errors.append(
                f"{path}: independent specifications need an intended source or an invariant"
            )
        if intended_source and oracle_source and intended_source == oracle_source:
            errors.append(f"{path}.intended.source: must differ from the behavioral oracle")
    elif independence == "compatibility_only":
        _string(specs, "reason", path, errors)

    discrepancies = _list(specs.get("discrepancies", []), f"{path}.discrepancies", errors)
    for index, item in enumerate(discrepancies):
        entry_path = f"{path}.discrepancies[{index}]"
        entry = _map(item, entry_path, errors)
        _string(entry, "id", entry_path, errors)
        _string(entry, "summary", entry_path, errors)
        status = entry.get("status")
        if status not in DISCREPANCY_STATUSES:
            errors.append(f"{entry_path}.status: must be one of {sorted(DISCREPANCY_STATUSES)}")
        elif status == "ADJUDICATED":
            _string(entry, "decision", entry_path, errors)
        elif status == "WAIVED":
            _string(entry, "authorized_by", entry_path, errors)


def _check_checks(checks: list[Any], errors: list[str]) -> set[str]:
    kinds: set[str] = set()
    seen: set[str] = set()
    for index, item in enumerate(checks):
        path = f"ledger.checks[{index}]"
        entry = _map(item, path, errors)
        check_id = _string(entry, "id", path, errors)
        if check_id:
            if check_id in seen:
                errors.append(f"{path}.id: duplicate check id {check_id!r}")
            seen.add(check_id)
        kind = entry.get("kind")
        if kind not in CHECK_KINDS:
            errors.append(f"{path}.kind: must be one of {sorted(CHECK_KINDS)}")
        else:
            kinds.add(kind)
        _string(entry, "command", path, errors)
        result = entry.get("result")
        if result not in RESULTS:
            errors.append(f"{path}.result: must be one of {sorted(RESULTS)}")
        exit_code = entry.get("exit_code")
        if exit_code is not None and (
            not isinstance(exit_code, int) or isinstance(exit_code, bool)
        ):
            errors.append(f"{path}.exit_code: must be an integer or null")
        elif result == "PASS" and exit_code != 0:
            errors.append(f"{path}: PASS requires exit_code 0")
        inputs = _list(entry.get("inputs"), f"{path}.inputs", errors)
        if not inputs:
            errors.append(f"{path}.inputs: at least one input is required")
        elif any(not isinstance(value, str) or not value.strip() for value in inputs):
            errors.append(f"{path}.inputs: entries must be nonempty strings")
        _string(entry, "evidence", path, errors)
    return kinds


def _check_controls(controls: dict[str, Any], errors: list[str], complete: bool) -> None:
    for name, expected in (("positive", "PASS"), ("negative", "FAIL_AS_EXPECTED")):
        path = f"ledger.controls.{name}"
        allowed = {expected, "NOT_RUN"}
        raw = controls.get(name)
        if raw is None:
            if complete:
                errors.append(f"{path}: at least one control is required for COMPLETE")
            continue
        entries = _list(raw, path, errors)
        if complete and not entries:
            errors.append(f"{path}: at least one control is required")
        for index, item in enumerate(entries):
            entry_path = f"{path}[{index}]"
            entry = _map(item, entry_path, errors)
            _string(entry, "id", entry_path, errors)
            _string(entry, "evidence", entry_path, errors)
            result = entry.get("result")
            if result not in allowed:
                errors.append(f"{entry_path}.result: must be one of {sorted(allowed)}")
            elif complete and result != expected:
                errors.append(f"{entry_path}.result: COMPLETE requires {expected}")


def _check_taint(taint: list[Any], errors: list[str]) -> None:
    for index, item in enumerate(taint):
        path = f"ledger.taint[{index}]"
        entry = _map(item, path, errors)
        _string(entry, "flag", path, errors)
        _string(entry, "reason", path, errors)
        _string(entry, "scope", path, errors)


def _check_findings(findings: list[Any], errors: list[str]) -> None:
    seen: set[str] = set()
    for index, item in enumerate(findings):
        path = f"ledger.findings[{index}]"
        entry = _map(item, path, errors)
        finding_id = _string(entry, "id", path, errors)
        if finding_id:
            if finding_id in seen:
                errors.append(f"{path}.id: duplicate finding id {finding_id!r}")
            seen.add(finding_id)
        severity = entry.get("severity")
        if severity not in SEVERITIES:
            errors.append(f"{path}.severity: must be one of {sorted(SEVERITIES)}")
        status = entry.get("status")
        if status not in FINDING_STATUSES:
            errors.append(f"{path}.status: must be one of {sorted(FINDING_STATUSES)}")
        elif status in {"FIXED", "REJECTED"}:
            _string(entry, "evidence", path, errors)
        elif status == "WAIVED":
            _string(entry, "authorization", path, errors)


def _placeholder_error(value: Any, path: str = "ledger") -> str | None:
    if isinstance(value, str):
        match = PLACEHOLDER.search(value)
        if match:
            return f"{path}: placeholder {match.group(0)!r} must be replaced before COMPLETE"
    elif isinstance(value, dict):
        for key, item in value.items():
            found = _placeholder_error(item, f"{path}.{key}")
            if found:
                return found
    elif isinstance(value, list):
        for index, item in enumerate(value):
            found = _placeholder_error(item, f"{path}[{index}]")
            if found:
                return found
    return None


def validate_ledger(data: Any) -> list[str]:
    """Return human-readable errors; an empty list means the ledger is consistent."""
    errors: list[str] = []
    ledger = _map(data, "ledger", errors)
    if ledger.get("schema_version") != 1:
        errors.append("ledger.schema_version: must be 1")
    _string(ledger, "unit", "ledger", errors)

    snapshot = _map(ledger.get("snapshot"), "ledger.snapshot", errors)
    for key in ("reference", "implementation", "diff_sha256", "toolchain", "platform"):
        _string(snapshot, key, "ledger.snapshot", errors)

    specs = _map(ledger.get("specifications"), "ledger.specifications", errors)
    _check_specifications(specs, errors)

    checks = _list(ledger.get("checks"), "ledger.checks", errors)
    if not checks:
        errors.append("ledger.checks: at least one check is required")
    kinds = _check_checks(checks, errors)

    conclusion = ledger.get("conclusion")
    controls_value = ledger.get("controls")
    if controls_value is None:
        if conclusion == "COMPLETE":
            errors.append("ledger.controls: positive and negative controls are required")
    else:
        controls = _map(controls_value, "ledger.controls", errors)
        _check_controls(controls, errors, conclusion == "COMPLETE")

    taint = _list(ledger.get("taint", []), "ledger.taint", errors)
    _check_taint(taint, errors)

    findings = _list(ledger.get("findings", []), "ledger.findings", errors)
    _check_findings(findings, errors)

    if conclusion not in CONCLUSIONS:
        errors.append(f"ledger.conclusion: must be one of {sorted(CONCLUSIONS)}")
    if conclusion == "COMPLETE":
        if taint:
            errors.append("ledger: COMPLETE is not allowed while verification_taint is nonempty")
        if any(
            isinstance(item, dict) and item.get("status") == "OPEN"
            for item in specs.get("discrepancies", [])
        ):
            errors.append("ledger: COMPLETE is not allowed with an OPEN discrepancy")
        if any(
            isinstance(item, dict)
            and item.get("severity") in {"P0", "P1"}
            and item.get("status") in {"OPEN", "ACCEPTED"}
            for item in findings
        ):
            errors.append("ledger: COMPLETE is not allowed with an open P0/P1 finding")
        for required in REQUIRED_COMPLETE_KINDS:
            if required not in kinds:
                errors.append(f"ledger: COMPLETE requires a {required} check")
        for check in checks:
            if not isinstance(check, dict):
                continue
            if check.get("result") != "PASS":
                errors.append(
                    "ledger.checks: COMPLETE requires every check to PASS; "
                    f"{check.get('id')!r} is {check.get('result')!r}"
                )
            elif check.get("exit_code") != 0:
                errors.append(
                    "ledger.checks: COMPLETE requires exit code 0; "
                    f"{check.get('id')!r} has {check.get('exit_code')!r}"
                )
        for check in checks:
            if not isinstance(check, dict) or check.get("kind") != "execution_path":
                continue
            inputs = check.get("inputs")
            if not isinstance(inputs, list) or "snapshot.implementation" not in inputs:
                errors.append("ledger.checks: execution_path must bind snapshot.implementation")
        placeholder = _placeholder_error(ledger)
        if placeholder:
            errors.append(placeholder)

    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ledger", type=Path)
    args = parser.parse_args(argv)
    try:
        data = json.loads(args.ledger.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        print(f"ERROR: {args.ledger}: {exc}")
        return 1
    errors = validate_ledger(data)
    for error in errors:
        print(f"ERROR: {error}")
    if errors:
        print(f"Verification ledger failed: {len(errors)} error(s)")
        return 1
    print(f"PASS: {args.ledger}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
