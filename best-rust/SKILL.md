---
name: best-rust
description: Unified Rust skill for ordinary Rust engineering, review, audit, strict delivery gates, and migration-oriented acceptance. Use for Rust implementation, debugging, architecture, testing, code review, security/unsafe/supply-chain audit, production Rust delivery, or language-to-Rust migration evidence. 适用于普通 Rust 开发、修复、架构、测试、审查、安全审计、生产交付门禁，以及跨语言迁移到 Rust 的证据验收。
license: Apache-2.0
---

# Best Rust

`best-rust` routes Rust work by intent and resolves the common conflicts between engineering quality, security review, production delivery, and migration acceptance.

## Route First

1. **Engineering / implementation / architecture**
   - Read [engineering workflow](references/engineering.md).
   - Follow: project context, reproduce, minimal fix, real validation, report, institutionalize.
   - For non-trivial work, also read [verification and evidence](references/verification.md) and bind conclusions to the exact source and artifact snapshot.
2. **Security / unsafe / supply-chain audit**
   - Read [audit protocol](references/audit.md).
   - Use its P0–P3 report contract and do not turn tool hits into conclusions without semantic validation.
3. **Production Rust / JSON stdin-stdout delivery**
   - Read [delivery gate](references/delivery.md).
   - Apply the strict red lines only when explicitly requested.
4. **Port / rewrite another language to Rust**
   - Ask whether the target is one hot unit, a library, a CLI, an HTTP service, or a whole standalone application.
   - Measure before claiming a performance win; include bridge and conversion costs.
   - Port one unit at a time. Record original behavior, implement the Rust unit, compare behavior, benchmark against the original, and only then consider the next unit.
   - Treat a bridge or front door as temporary integration evidence. A whole-app migration is not complete until the public entry point loads the Rust implementation without falling back to the original.
   - Do not let a successful `cargo test` replace recorded parity, differential evidence, benchmark evidence, and real-entry verification.

Cross-domain tasks follow every applicable route, but one route is primary:

- Audit + implementation: audit first, then apply the engineering route for fixes.
- Delivery review: use the audit route for findings and the engineering route for correctness; apply the strict delivery route only when explicitly requested.
- Migration + review: use the migration acceptance rules above; use the audit route for Rust-specific risk review.

## Unified Rules

1. **Project rules win.** Read the target repository's AGENTS.md, Cargo.toml, workspace layout, tests, toolchain, and CI before applying any package rule.
2. **No automatic `-D warnings`.** For ordinary engineering, run clippy without `-D warnings` unless the project already treats warnings as errors. Use the strict gate for explicit production delivery.
3. **No scanner conclusions.** Regex and tool output are clues only. Every finding needs source-backed evidence, line location, impact, and semantic validation.
4. **No false green.** Skipped, missing, failed, or environment-blocked checks are reported as such. A skipped gate is not a passed gate.
5. **No unsafe by default.** Keep unsafe out unless the route justifies it. If required, isolate it, document every invariant with `SAFETY:`, and validate with the strongest available tooling.
6. **Minimal surgical changes.** Do not reformat, rename, refactor, or expand scope outside the requested task. Preserve unrelated local changes.
7. **Audit severity.** Use only P0/P1/P2/P3. P0/P1 must be closed or explicitly authorized before delivery.
8. **Migration acceptance.** Recorded parity, differential evidence, benchmark evidence, and real-entry verification cannot be replaced by ordinary `cargo test` or code review.
9. **Production red lines.** No production `unwrap/expect/panic/todo/unimplemented` for recoverable failures, unsafe only when strictly justified, isolated, and documented with `SAFETY:`, structured errors, clean stdout protocol, and fmt/clippy/test gates apply only to the explicit production delivery route.
10. **Language.** Default to Simplified Chinese, keeping Rust identifiers, diagnostics, commands, and protocol names in English. Follow the user if they use another language.

## Module Map

Source and adaptation boundaries are recorded in [provenance.md](references/provenance.md).

| Path | Purpose |
| --- | --- |
| `references/engineering.md` | Rust implementation, debugging, architecture, and validation workflow |
| `references/verification.md` | Evidence binding, negative controls, gate classification, and reporting discipline |
| `references/audit.md` | Security, unsafe, quality, and supply-chain audit protocol |
| `references/delivery.md` | Strict production and JSON stdin/stdout skill delivery gate |
| `references/provenance.md` | Source, licensing, and exclusion boundaries |
| `agents/openai.yaml` | OpenAI-compatible agent declaration |
