# Rust Audit Protocol

## Scope

Define the audited code, excluded generated or vendored paths, workspace context, edition, toolchain, dependencies, unsafe surface, async runtime, targets, and public entry points. The scope statement is part of the report.

## Evidence

Run the strongest available checks for the requested dimensions:

- Format and lint: `cargo fmt --check`, `cargo clippy`.
- Build and tests: `cargo check`, `cargo test`.
- Dependency advisories: `cargo audit`, when installed.
- Policy, licenses, bans, and duplicates: `cargo deny` and `cargo tree`, when configured.
- Unsafe behavior: Miri where applicable and available.

Machine output is a clue, not a finding. Confirm each candidate by reading data flow, control flow, ownership, invariants, caller obligations, and failure modes.

## Priority

- **P0**: direct exploitability or inevitable undefined behavior, such as command injection, exposed credentials, invalid `unsafe impl Send/Sync`, or panic across an FFI boundary.
- **P1**: high conditional risk, such as unchecked external lengths, weak memory ordering, executor-blocking work, untrusted deserialization, or path traversal.
- **P2**: conditional or structural risk, such as panics on external input, unbounded allocation, silent error swallowing, or known but non-directly exploitable dependency advisories.
- **P3**: maintainability, documentation, API clarity, or performance concerns.

Do not invent custom grades or CWE numbers. Omit a CWE when the mapping is uncertain.

## Report

For every finding include severity, exact `path:line` or an explicit fragment note, problem and impact, source-backed evidence, minimal remediation, and invariant ownership for unsafe findings.

For external inputs reaching sensitive operations, trace the complete path from entry point through decoding, authorization, path or query construction, and the sensitive operation. Check path traversal, SQL/Shell/template injection, authentication and authorization boundaries, taint propagation, Unicode and encoding normalization, upload handling, resource limits, and FFI or unsafe boundaries.

Separate facts, inference, and opinion. In the conclusion, list unexecuted checks, skipped tools, environment blockers, and residual risk.

Follow [verification and evidence](verification.md) for evidence binding, negative controls, gate classification, and skipped-check reporting.
