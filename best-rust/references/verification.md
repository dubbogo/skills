# Verification and Evidence

This page adapts the strongest general parts of `x2rust`'s verification method for ordinary Rust engineering and review. It does not copy the migration-specific language adapters, Oracle recording workflow, bridge ownership rules, or verification ledger. For a source-language migration, use `x2rust`; do not reconstruct that scope here.

## Evidence Binding

Every conclusion names the inputs it depends on:

| Conclusion | Inputs |
| --- | --- |
| Build passes | Rust source, Cargo manifest and lockfile, toolchain, features, target, environment |
| Tests pass | Source, build artifact, test selection, assertions and runtime environment |
| Benchmark result | Artifact, workload, machine, parallelism, resource limits and timing method |
| Audit result | Source snapshot, dependency versions, scope, reviewer and tools actually run |

If an input changes, the affected result is stale. Reuse evidence only when the unchanged prerequisites and current applicability are recorded.

For uncommitted work, record the branch, `HEAD`, working-tree state, relevant diff, new files, and artifact identity. A bare `HEAD` does not describe a dirty tree.

## Test Effectiveness

Passing output alone does not prove a test can catch a defect. For a critical behavior, confirm at least once that an intentionally wrong implementation fails:

- Seed a representative wrong return value, error, ordering, or state change and require the test to fail.
- For an entry-point or feature-selection test, force an unavailable backend or stale artifact and require the test to reject it.
- Do not manufacture failure through a broken import, deleted assertion, unrelated missing API, or environment error.
- Run probes in an isolated copy; restore and verify the final tree before reporting.

`N/M` describes verified required behaviors, not line coverage. `N=0` or an unobserved path is `N/A`, not 0%.

## Gate Discipline

Classify each required gate as `PASS`, `FAIL`, `BLOCKED`, or `NOT_RUN`. Use `N/A` only with the reason it does not apply.

- `PASS` requires a successful run and meaningful assertions or checks. Zero selected tests, a skipped job, or a neutral workflow conclusion is not a pass.
- Environment limitations leave the requirement `BLOCKED` or `NOT_RUN`; they do not convert the risk into a product failure or a pass.
- When citing CI, verify the checked-out commit, actual command, selected packages, target, features, platform, and test count. Job names and an overall green state are not coverage evidence.
- Record skipped or allow flags that reduce verification strength. The affected conclusion is `INCOMPLETE`, not complete.

## Compatibility Checks

Compare the contract, not superficial output: types, ordering, numerical precision, error kind and stable code, required text, transaction boundaries, cancellation, timeout, idempotency, and resource release. Check persistence identity, content hashes, projection versions, sorting, and cache binding separately.

If output changes require an index rebuild or data migration, report an explicit compatibility change; do not submit it as an equivalent refactor.

## Reporting

Findings include location, trigger input or timing, impact, evidence, and minimal correction direction. Merge findings with the same root cause. Separate:

- introduced or widened by this change;
- pre-existing on the base;
- test-facility issue;
- environment issue.

For migration work, report Rust execution-path counts separately from behavior-match counts. A bridge, adapter, or source-language fallback running is not the same as algorithm fallback. Do not invent speedup ratios, coverage percentages, or full-test results.
