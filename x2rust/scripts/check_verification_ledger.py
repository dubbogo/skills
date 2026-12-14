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
DIFFERENTIAL_INPUTS = (
    "snapshot.implementation",
    "snapshot.toolchain",
    "specifications.behavioral_oracle.snapshot",
)
CONCLUSIONS = {"COMPLETE", "INCOMPLETE", "BLOCKED"}
DISCREPANCY_STATUSES = {"OPEN", "ADJUDICATED", "WAIVED"}
FINDING_STATUSES = {"OPEN", "ACCEPTED", "FIXED", "WAIVED", "REJECTED"}
SEVERITIES = {"P0", "P1", "P2", "P3"}
# 占位符只认模板形态：尖括号内容不以空白开头。需要排除两类正常值：
#   - Rust 泛型（`Option<String>`、`parser::parse_frame::<Vec<u8>>`）：`<` 左邻是
#     标识符字符，或 `::` 后紧跟一个类型表达式；
#   - git 风格身份（`Alice <alice@example.com>`）：`<` 前有显示名。
# 裸地址 `<reviewer@example.com>` 与 `sha256::<digest>` 仍是未替换占位符。
TODO_RE = re.compile(r"\b(?:TODO|TBD|FIXME)\b", re.IGNORECASE)
ANGLE_SPAN = re.compile(r"<[^<>]*>")
RUST_PRIMITIVES = {
    "u8", "u16", "u32", "u64", "u128", "usize",
    "i8", "i16", "i32", "i64", "i128", "isize",
    "f32", "f64", "bool", "char", "str",
}


def _looks_like_rust_type(inner: str) -> bool:
    inner = inner.strip()
    if not inner:
        return False
    if inner in RUST_PRIMITIVES:
        return True
    if any(ch in inner for ch in "<>&',[]()"):
        return True
    return bool(re.search(r"[A-Z]", inner)) or "::" in inner


def _is_placeholder_span(text: str, match: re.Match[str]) -> bool:
    inner = match.group(0)[1:-1]
    if not inner or inner[0].isspace():
        return False
    before = text[match.start() - 1] if match.start() > 0 else ""
    if before and (before.isalnum() or before == "_"):
        return False
    if text[max(0, match.start() - 2):match.start()] == "::":
        return not _looks_like_rust_type(inner)
    if "@" in inner:
        return re.search(r"\S+\s+$", text[:match.start()]) is None
    return True


def find_placeholder(text: str) -> str | None:
    for match in ANGLE_SPAN.finditer(text):
        if _is_placeholder_span(text, match):
            return match.group(0)
    todo = TODO_RE.search(text)
    return todo.group(0) if todo else None

LEDGER_FIELDS = {
    "schema_version",
    "unit",
    "execution",
    "snapshot",
    "specifications",
    "checks",
    "controls",
    "taint",
    "findings",
    "conclusion",
}
EXECUTION_FIELDS = {"performed_by"}
SNAPSHOT_FIELDS = {"reference", "implementation", "diff_sha256", "toolchain", "platform"}
SPECIFICATION_FIELDS = {
    "independence",
    "behavioral_oracle",
    "intended",
    "invariants",
    "discrepancies",
    "reason",
}
ORACLE_FIELDS = {"source", "snapshot"}
INTENDED_FIELDS = {"status", "source", "snapshot", "approved_by", "reason"}
INVARIANT_FIELDS = {"id", "source", "snapshot"}
DISCREPANCY_FIELDS = {
    "id",
    "summary",
    "status",
    "decision",
    "adjudicated_by",
    "authorization",
    "authorized_by",
}
CHECK_FIELDS = {"id", "kind", "command", "result", "exit_code", "inputs", "evidence"}
CONTROL_FIELDS = {"positive", "negative"}
CONTROL_ENTRY_FIELDS = {"id", "result", "evidence"}
# 每类控制的期望结果与「诚实失败」结果：正控失败记 FAIL，负控里的种子 bug
# 存活记 UNEXPECTED_PASS。不写这两个值就只能填 NOT_RUN 或删条目，等于把
# common/verification.md 要求上报的缺口藏起来。
CONTROL_RESULTS = {
    "positive": ("PASS", "FAIL"),
    "negative": ("FAIL_AS_EXPECTED", "UNEXPECTED_PASS"),
}
TAINT_FIELDS = {"flag", "reason", "scope"}
FINDING_FIELDS = {
    "id",
    "severity",
    "status",
    "evidence",
    "authorization",
    "authorized_by",
}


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


def _check_unknown(
    mapping: dict[str, Any],
    allowed: set[str],
    path: str,
    errors: list[str],
) -> None:
    for key in mapping:
        if key not in allowed:
            errors.append(f"{path}.{key}: unknown field")


def _enum(
    mapping: dict[str, Any],
    key: str,
    allowed: set[str],
    path: str,
    errors: list[str],
) -> str | None:
    value = mapping.get(key)
    if not isinstance(value, str):
        errors.append(f"{path}.{key}: must be a string")
        return None
    if value not in allowed:
        errors.append(f"{path}.{key}: must be one of {sorted(allowed)}")
        return None
    return value


def _check_specifications(
    specs: dict[str, Any],
    errors: list[str],
    performed_by: str | None,
) -> None:
    """Validate the recorded specification sources and any discrepancy entries."""
    path = "ledger.specifications"
    _check_unknown(specs, SPECIFICATION_FIELDS, path, errors)
    independence = _enum(
        specs,
        "independence",
        {"independent", "compatibility_only"},
        path,
        errors,
    )

    oracle = _map(specs.get("behavioral_oracle"), f"{path}.behavioral_oracle", errors)
    _check_unknown(oracle, ORACLE_FIELDS, f"{path}.behavioral_oracle", errors)
    oracle_source = _string(oracle, "source", f"{path}.behavioral_oracle", errors)
    _string(oracle, "snapshot", f"{path}.behavioral_oracle", errors)

    intended_value = specs.get("intended")
    intended_source = None
    intended_approved_by = None
    if intended_value is not None:
        intended = _map(intended_value, f"{path}.intended", errors)
        _check_unknown(intended, INTENDED_FIELDS, f"{path}.intended", errors)
        if intended.get("status") == "NOT_AVAILABLE":
            _string(intended, "reason", f"{path}.intended", errors)
        else:
            intended_source = _string(intended, "source", f"{path}.intended", errors)
            _string(intended, "snapshot", f"{path}.intended", errors)
            intended_approved_by = _string(intended, "approved_by", f"{path}.intended", errors)

    invariants = _list(specs.get("invariants", []), f"{path}.invariants", errors)
    seen_invariants: set[str] = set()
    invariant_sources: list[tuple[str, str]] = []
    for index, item in enumerate(invariants):
        entry_path = f"{path}.invariants[{index}]"
        entry = _map(item, entry_path, errors)
        _check_unknown(entry, INVARIANT_FIELDS, entry_path, errors)
        invariant_id = _string(entry, "id", entry_path, errors)
        if invariant_id:
            if invariant_id in seen_invariants:
                errors.append(f"{entry_path}.id: duplicate invariant id {invariant_id!r}")
            seen_invariants.add(invariant_id)
        invariant_source = _string(entry, "source", entry_path, errors)
        if invariant_source:
            invariant_sources.append((f"{entry_path}.source", invariant_source))
        _string(entry, "snapshot", entry_path, errors)

    if independence == "independent":
        if not intended_source and not invariant_sources:
            errors.append(
                f"{path}: independent specifications need an intended source or an invariant"
            )
        # 独立性是「规格来源与 Oracle 不同」：intended 与每条 invariant 都要查，
        # 且至少有一条来源与 Oracle 不同，否则整份规格就是 Oracle 自己。
        spec_sources = list(invariant_sources)
        if intended_source:
            spec_sources.insert(0, (f"{path}.intended.source", intended_source))
        oracle_key = oracle_source.strip().casefold() if oracle_source else None
        if oracle_key:
            for source_path, source in spec_sources:
                if source.strip().casefold() == oracle_key:
                    errors.append(f"{source_path}: must differ from the behavioral oracle")
            if spec_sources and all(
                source.strip().casefold() == oracle_key for _, source in spec_sources
            ):
                errors.append(
                    f"{path}: independent specifications need at least one source that"
                    " differs from the behavioral oracle"
                )
        if (
            intended_approved_by
            and performed_by
            and intended_approved_by.strip().casefold() == performed_by.strip().casefold()
        ):
            errors.append(f"{path}.intended.approved_by: must differ from migration executor")
    elif independence == "compatibility_only":
        _string(specs, "reason", path, errors)

    discrepancies = _list(specs.get("discrepancies", []), f"{path}.discrepancies", errors)
    seen_discrepancies: set[str] = set()
    for index, item in enumerate(discrepancies):
        entry_path = f"{path}.discrepancies[{index}]"
        entry = _map(item, entry_path, errors)
        _check_unknown(entry, DISCREPANCY_FIELDS, entry_path, errors)
        discrepancy_id = _string(entry, "id", entry_path, errors)
        if discrepancy_id:
            if discrepancy_id in seen_discrepancies:
                errors.append(f"{entry_path}.id: duplicate discrepancy id {discrepancy_id!r}")
            seen_discrepancies.add(discrepancy_id)
        _string(entry, "summary", entry_path, errors)
        status = _enum(entry, "status", DISCREPANCY_STATUSES, entry_path, errors)
        if status == "ADJUDICATED":
            _string(entry, "decision", entry_path, errors)
            adjudicated_by = _string(entry, "adjudicated_by", entry_path, errors)
            _string(entry, "authorization", entry_path, errors)
            if (
                adjudicated_by
                and performed_by
                and adjudicated_by.strip().casefold() == performed_by.strip().casefold()
            ):
                errors.append(f"{entry_path}: adjudicator must differ from migration executor")
        elif status == "WAIVED":
            authorized_by = _string(entry, "authorized_by", entry_path, errors)
            if (
                authorized_by
                and performed_by
                and authorized_by.strip().casefold() == performed_by.strip().casefold()
            ):
                errors.append(f"{entry_path}: authorized_by must differ from migration executor")


def _check_checks(checks: list[Any], errors: list[str]) -> set[str]:
    kinds: set[str] = set()
    seen: set[str] = set()
    for index, item in enumerate(checks):
        path = f"ledger.checks[{index}]"
        entry = _map(item, path, errors)
        _check_unknown(entry, CHECK_FIELDS, path, errors)
        check_id = _string(entry, "id", path, errors)
        if check_id:
            if check_id in seen:
                errors.append(f"{path}.id: duplicate check id {check_id!r}")
            seen.add(check_id)
        kind = _enum(entry, "kind", CHECK_KINDS, path, errors)
        if kind is not None:
            kinds.add(kind)
        _string(entry, "command", path, errors)
        result = _enum(entry, "result", RESULTS, path, errors)
        exit_code = entry.get("exit_code")
        if exit_code is not None and (
            not isinstance(exit_code, int) or isinstance(exit_code, bool)
        ):
            errors.append(f"{path}.exit_code: must be an integer or null")
        elif result == "PASS" and exit_code != 0:
            errors.append(f"{path}: PASS requires exit_code 0")
        elif result == "FAIL" and (exit_code is None or exit_code == 0):
            errors.append(f"{path}: FAIL requires a nonzero exit_code")
        elif result in {"BLOCKED", "NOT_RUN"} and exit_code is not None:
            errors.append(f"{path}: {result} requires exit_code null")
        inputs = _list(entry.get("inputs"), f"{path}.inputs", errors)
        if not inputs:
            errors.append(f"{path}.inputs: at least one input is required")
        elif any(not isinstance(value, str) or not value.strip() for value in inputs):
            errors.append(f"{path}.inputs: entries must be nonempty strings")
        _string(entry, "evidence", path, errors)
    return kinds


def _check_controls(controls: dict[str, Any], errors: list[str], complete: bool) -> None:
    _check_unknown(controls, CONTROL_FIELDS, "ledger.controls", errors)
    seen: set[str] = set()
    for name, (expected, failure) in CONTROL_RESULTS.items():
        path = f"ledger.controls.{name}"
        allowed = {expected, failure, "NOT_RUN"}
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
            _check_unknown(entry, CONTROL_ENTRY_FIELDS, entry_path, errors)
            control_id = _string(entry, "id", entry_path, errors)
            if control_id:
                if control_id in seen:
                    errors.append(f"{entry_path}.id: duplicate control id {control_id!r}")
                seen.add(control_id)
            _string(entry, "evidence", entry_path, errors)
            result = _enum(entry, "result", allowed, entry_path, errors)
            if complete and result is not None and result != expected:
                errors.append(f"{entry_path}.result: COMPLETE requires {expected}")


def _check_taint(taint: list[Any], errors: list[str]) -> None:
    for index, item in enumerate(taint):
        path = f"ledger.taint[{index}]"
        entry = _map(item, path, errors)
        _check_unknown(entry, TAINT_FIELDS, path, errors)
        _string(entry, "flag", path, errors)
        _string(entry, "reason", path, errors)
        _string(entry, "scope", path, errors)


def _check_findings(
    findings: list[Any],
    errors: list[str],
    performed_by: str | None,
) -> None:
    seen: set[str] = set()
    for index, item in enumerate(findings):
        path = f"ledger.findings[{index}]"
        entry = _map(item, path, errors)
        _check_unknown(entry, FINDING_FIELDS, path, errors)
        finding_id = _string(entry, "id", path, errors)
        if finding_id:
            if finding_id in seen:
                errors.append(f"{path}.id: duplicate finding id {finding_id!r}")
            seen.add(finding_id)
        _enum(entry, "severity", SEVERITIES, path, errors)
        status = _enum(entry, "status", FINDING_STATUSES, path, errors)
        if status == "FIXED":
            _string(entry, "evidence", path, errors)
        elif status in {"WAIVED", "REJECTED"}:
            _string(entry, "evidence", path, errors)
            _string(entry, "authorization", path, errors)
            authorized_by = _string(entry, "authorized_by", path, errors)
            if (
                authorized_by
                and performed_by
                and authorized_by.strip().casefold() == performed_by.strip().casefold()
            ):
                errors.append(f"{path}: authorized_by must differ from migration executor")


def _placeholder_error(value: Any, path: str = "ledger") -> str | None:
    if isinstance(value, str):
        found = find_placeholder(value)
        if found:
            return f"{path}: placeholder {found!r} must be replaced before COMPLETE"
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
    _check_unknown(ledger, LEDGER_FIELDS, "ledger", errors)
    schema_version = ledger.get("schema_version")
    if (
        not isinstance(schema_version, int)
        or isinstance(schema_version, bool)
        or schema_version != 1
    ):
        errors.append("ledger.schema_version: must be integer 1")
    _string(ledger, "unit", "ledger", errors)

    execution = _map(ledger.get("execution"), "ledger.execution", errors)
    _check_unknown(execution, EXECUTION_FIELDS, "ledger.execution", errors)
    performed_by = _string(execution, "performed_by", "ledger.execution", errors)

    snapshot = _map(ledger.get("snapshot"), "ledger.snapshot", errors)
    _check_unknown(snapshot, SNAPSHOT_FIELDS, "ledger.snapshot", errors)
    for key in ("reference", "implementation", "diff_sha256", "toolchain", "platform"):
        _string(snapshot, key, "ledger.snapshot", errors)

    specs = _map(ledger.get("specifications"), "ledger.specifications", errors)
    _check_specifications(specs, errors, performed_by)

    checks = _list(ledger.get("checks"), "ledger.checks", errors)
    if not checks:
        errors.append("ledger.checks: at least one check is required")
    kinds = _check_checks(checks, errors)

    conclusion = _enum(ledger, "conclusion", CONCLUSIONS, "ledger", errors)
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
    _check_findings(findings, errors, performed_by)

    if conclusion == "COMPLETE":
        if taint:
            errors.append("ledger: COMPLETE is not allowed while taint is nonempty")
        discrepancies = specs.get("discrepancies", [])
        if isinstance(discrepancies, list) and any(
            isinstance(item, dict) and item.get("status") == "OPEN" for item in discrepancies
        ):
            errors.append("ledger: COMPLETE is not allowed with an OPEN discrepancy")
        if any(
            isinstance(item, dict)
            and isinstance(item.get("severity"), str)
            and item.get("severity") in {"P0", "P1"}
            and isinstance(item.get("status"), str)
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
            if not isinstance(check, dict):
                continue
            kind = check.get("kind")
            if kind not in REQUIRED_COMPLETE_KINDS:
                continue
            inputs = check.get("inputs")
            if not isinstance(inputs, list):
                continue
            required_inputs = (
                DIFFERENTIAL_INPUTS if kind == "differential" else ("snapshot.implementation",)
            )
            missing = [item for item in required_inputs if item not in inputs]
            if missing:
                errors.append(f"ledger.checks: {kind} must bind {', '.join(missing)}")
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
