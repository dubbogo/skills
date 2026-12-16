# Production Rust Delivery Gate

Apply this strict gate only when the user explicitly requests production-grade red lines or a standalone WorkBuddy-style Rust skill.

## Structure

- Separate library logic from a thin binary entry point.
- Keep business logic independent of process I/O so it can be tested without spawning a process.
- Model errors as a structured enum; preserve causal context and a stable machine-readable error code.
- Validate input at the boundary and make invalid states unrepresentable where practical.

## Runtime

- For a JSON stdin/stdout skill, reserve stdout for the protocol response and send diagnostics to stderr.
- Do not log secrets or raw untrusted payloads.
- Bound allocations, queues, request sizes, and execution time.
- Define startup, request, cancellation, timeout, and shutdown behavior.

## Red Lines

- Production code must not use `unwrap`, `expect`, `panic!`, `todo!`, or `unimplemented!` for recoverable failures.
- Prefer zero unsafe. If unsafe is genuinely required, isolate it and document every invariant with `SAFETY:`.
- Handle every `Result`; do not silently discard a must-use value.
- Document public API items, including error behavior and runnable examples where useful.

## Gate

Before delivery, run:

```sh
cargo fmt --all -- --check
cargo clippy --all-targets -- -D warnings
cargo test
```

Review every source occurrence of panic-prone or unsafe constructs, including occurrences hidden in strings and comments. Tests may use assertions and intentional panics, but production paths must return typed errors.

The gate proves machine-checkable properties only. Also verify the real public entry point, protocol response, success path, and representative failure paths.

For critical protocol and behavior checks, run one negative control proving a representative wrong response, status, ordering, or error code fails. See [verification and evidence](verification.md).
