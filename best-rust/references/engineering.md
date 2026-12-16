# Rust Engineering Workflow

## Context

Before changing a Rust repository, read repository instructions such as `AGENTS.md` and `CONTRIBUTING.md`, workspace layout, `Cargo.toml`, lockfile, toolchain files, targets, features, and CI configuration. Read the affected crates, modules, tests, and current working-tree state.

Record assumptions that affect behavior, compatibility, persistence, or validation. If source cannot resolve an ambiguity, ask only when the possible answers would materially change the implementation.

## Diagnosis

- Reproduce failures with the exact package, target, feature set, toolchain, environment, and command.
- Read the first compiler or runtime error first; later errors are often cascading noise.
- Distinguish a deterministic defect, race, timing or network dependency, resource leak, and fragile assertion.
- For performance work, establish a reproducible baseline before changing code. No baseline means no optimization claim.

## Implementation

- Fix the root cause with the smallest surgical change.
- Preserve unrelated edits, formatting, tests, and public behavior.
- Prefer existing abstractions and dependencies. Explain why standard library or existing dependencies cannot solve the problem before adding a dependency.
- Avoid `clone`, `Arc`, `Box::leak`, `unwrap`, `unsafe`, or a new dependency as a first response to an ownership or lifetime error.
- Keep public API, protocol, storage, CLI, and feature compatibility in the design decision.

## Validation

Start narrow, then widen only with evidence:

```sh
cargo fmt --all -- --check
cargo check -p <package> --all-targets
cargo test -p <package>
```

Use `cargo clippy -p <package> --all-targets -- -D warnings` only when the project already treats warnings as errors or the task explicitly introduces that gate. For workspace-wide impact, run workspace check, tests, and the appropriate feature or target matrix.

Do not use `--all-features` by default: features can be mutually exclusive or platform-specific. Record selected and untested combinations.

Report actual commands and outcomes. Missing tools, skipped checks, and unsupported platforms are not passes.

For non-trivial work, bind conclusions to the source and artifact snapshot and verify that critical tests actually discriminate between correct and incorrect behavior. See [verification and evidence](verification.md).
