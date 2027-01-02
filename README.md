<!-- SPDX-License-Identifier: Apache-2.0 -->

# Dubbogo Skills

[中文](README_CN.md) | English

Agent skills for requirement-to-delivery task handoff, language-to-Rust migration and Rust engineering, risk-based tests, systematic debugging, security review, pull request review (local and browser-hosted AI accounts), MCP tool design, skill authoring and evaluation, WSL2 disk compaction, multi-perspective debate and source-backed documentation writing. Each package provides a short entrypoint (`SKILL.md`) that loads references by role, stage and risk, and works without sibling packages.

This is a community repository under the Dubbogo GitHub organization. It does not claim ASF project status or endorsement. Apache-2.0 is the license, not a project-status designation.

## Skills

| Skill | Use when | Deliverable |
|---|---|---|
| [task-issue](task-issue/SKILL.md) | Clarifying requirements, preparing Task Issues, implementing approved contracts, or delivering to a stated endpoint | Reviewable contracts, evidence-bound handoffs, and delivery bounded by the agreed endpoint (`local` to `verified-production`) |
| [review-prs](review-prs/SKILL.md) | Reviewing PRs, updated Heads and merge readiness | Current-snapshot findings and authorized inline comments |
| [cross-debate](cross-debate/SKILL.md) | Requesting independent perspectives or structured debate, including browser-hosted AI accounts as participants | Attributed viewpoints and evidence-based synthesis |

### Planning and delivery

**`task-issue` — from rough requirement to an approved, verifiable task contract.** It separates three roles: an analyst clarifies requirements and writes Task Issue drafts (human overview, dependencies and contract), a coding agent executes an approved Issue within its approved scope, and an independent verifier checks checkpoint snapshots. The default execution mode is a continuing dual-agent loop: the verifier reads the start snapshot and replies `CONTINUE` before work starts, then checkpoints pass (`CONTINUE`), request contract-internal fixes (`CORRECT`), or pause (`HOLD`, e.g. after two formal correction rounds fail on the same acceptance item, required evidence is blocked, or scope/permissions must change). When the host cannot provide an isolated context, snapshot passing and feedback control, it reports the capability gap rather than calling self-check independent verification.

Approval and scope gates are strict. A task that is not yet approved is marked `DRAFT / NOT STARTABLE`; blank fields in the issue template do not grant authorization, and a self-written "approved" line in the editable body is not proof — start or resume checks the original approval record against the pinned contract version. When the requirement already has a product or technical specification, it builds requirement/implementation/acceptance traceability and uses partial refine (updating only affected sections) so a wording edit does not force full re-planning, while substantive changes to scope, permissions, dependencies or acceptance return to the approval gate. Acceptance items are recorded as `PASS / FAIL / BLOCKED / NOT_RUN` (skips, zero executed tests and exit code alone do not count as passing), and delivery stops at the agreed endpoint (`local`, `commit`, `PR`, `merge` or `verified-production`) without advancing to the next one on green checks alone. Ordinary coding tasks do not automatically pull in the full harness.

### Migration, Rust and code quality










### Documentation, skills and MCP tools






### PR review, browser channels and debate

**Review package scope and mirror directory.** The `review-prs` package indexes 10 repository profiles and historical diagnostic material. Fork identities remain separate, and diagnostic experience does not automatically add mandatory checks. When `REVIEW_ROOT` is unset, PR review mirrors use `~/pr-review` by default (Windows: `%USERPROFILE%\pr-review`); set it to use another task-specific location.

**Data boundary before sending diffs off the host.** Before any diff leaves the machine, the snapshot script enforces a data boundary: a private or unknown-visibility repository stops until the user agrees by naming the receiving services (`--allow-private`), and added lines that match a credential or personal-data pattern stop the run and report `file:line: pattern` without the value. Naming the skill for a public, scan-clean pull request counts as consent to send to the skill's account pool; an auto-loaded skill asks first.

### Host maintenance







**Migration from `pr-review` (v0.5.0):** v0.5.0 renamed the skill directory from `pr-review` to `review-prs`. Installing `review-prs` does not remove an installed `pr-review`: both packages would be discovered, the stale copy would keep resolving, and `$pr-review` invocations would not migrate. Remove the old `pr-review` directory from your skill root and update existing invocations to `$review-prs`.

**Historical note (v0.1.1):** that release renamed the skill directory from `task-issue-harness` to `task-issue`. Installations made after v0.1.1 are unaffected; for an older layout, remove the old `task-issue-harness` directory from your skill root before installing `task-issue`, otherwise both packages are discovered, the stale copy keeps resolving, and `$task-issue-harness` invocations do not migrate. Update existing invocations to `$task-issue`.

These examples refuse to replace an existing installation. Use your runtime's configured path if different. Refresh or reopen the agent session as required, and confirm the skill is listed before relying on automatic selection. Every package includes `LICENSE` and `NOTICE` and works without sibling skills, the original working directory or a mandatory MCP server. Installation is manual; no global agent configuration is modified.

## Usage

```text
Use $task-issue to prepare Task Issue drafts only for this requirement.
Use $task-issue to implement the approved Issue using its existing authorization.
Use $task-issue to deliver the approved Issue to a PR without merging it.
Use $review-prs to review this PR locally without posting comments.
Use $cross-debate to compare two design options with independent perspectives and synthesize their evidence.
```

### Phase workflow examples

The following examples show how the skills can be composed for a phased delivery loop. Treat them as adaptable patterns, not mandatory pipelines; keep existing authorization and repository rules in force.

**Design phase**

```text
Use $cross-debate to review and refine the design document before implementation.
```

**During a phase**

```text
Start phase 1. First run git pull to keep the local main branch aligned with the remote.
1. Use $task-issue to turn the phase plan into actionable Task Issues; schedule independent issues concurrently where safe.
2. Use Codex to implement the issues in order; parallelize independent issue streams where safe.
3. Review each PR with $review-prs. Fix review findings yourself, then re-review until no new comments appear. Resolve failed GitHub Actions workflows and file conflicts, then merge the PR.
4. With full authorization and without asking for confirmation, repeat step 3 until every planned task in the phase is complete.
```

**Closing a phase**

`review-prs` gates on OPEN, non-Draft GitHub PRs, so a sweep of already-merged `main` commits runs as a sweep PR rather than a direct `main` review.

```text
Phase 1 is entering its closing stage. First run git pull to keep the local main branch aligned with the remote.
1. Open a sweep PR targeting main for any cleanup found on main. Review code and documentation changes with $review-prs.
2. Turn new findings into Task Issues with $task-issue, have Codex implement them, and submit PRs.
3. Review each PR with $review-prs. Fix findings yourself, then re-review until no new comments appear. Resolve failed GitHub Actions workflows and file conflicts, then merge the PR.
4. Repeat step 3 until the sweep finds no new issues, with a maximum of 50 review-and-fix rounds.
```

Automatic discovery does not grant permission to publish, push, merge or deploy. Preserve current user instructions and valid prior authorization. Select one review protocol rather than stacking conflicting legacy review skills. The harness retains explicit contract approval and execution-mode gates. The action-level defaults, including the ones no package currently states, are in [authorization](docs/authorization.md).

## Structure and maintenance

Each skill has `SKILL.md`, `agents/openai.yaml` and `references/`. Task Issue output templates live in `task-issue/assets/`.  The repository also includes `scripts/validate.py`, validator regression tests, `.github/` collaboration templates and CI, and `docs/` conversion evidence.

Read [architecture](docs/architecture.md), [provenance](docs/provenance.md), [source manifest](docs/source-manifest.json), and [behavioral validation](docs/validation.md). Two repository-level policy pages sit next to them: [authorization](docs/authorization.md) fixes the shared action-level floor that all twelve packages inherit, with an index of where each package states its own grant; [knowledge layers](docs/knowledge-layers.md) fixes the rules/experiences/diagnostics precedence, the promotion gate and where retired guidance must be reconciled. `tests/test_governance_docs.py` fails when a package has no authorization row, when a cited statement no longer exists verbatim, or when either README stops linking the two pages. This repository is the maintained source for these packages; upstream documents are not loaded at runtime or synchronized automatically. The import manifest records each source's working-tree SHA-256 and whether it differs from the imported input. An import date does not refresh a historical validation date. Community documents are bilingual; skill instructions and references currently use Chinese.

## Validation

Python 3.11+ is required to validate the repository. From the clone root: From the clone root:

```sh
python -m venv .venv
# Activate .venv using your shell, then:
python -m pip install -r requirements-dev.txt
python -m pip check
python -m ruff check scripts tests
python -m ruff format --check scripts tests
python -m ruff check --isolated --select E9,F
python scripts/validate.py
python -m unittest discover -s tests -v
python -m scripts.package --output-dir dist
git diff --check origin/main...HEAD                           # committed work
git diff --cached --check                                     # staged
git diff --check                                              # unstaged
```

On Windows without activation, use `.venv\Scripts\python.exe` for subsequent Python commands. Checks cover package metadata, distribution and UI files as spelled on disk, fences, Markdown links, unreferenced files, machine-path rejection, explicit rule/experience index anchors, and the package lists in README and README_CN. The package command builds and independently validates one zip per skill and writes `SHA256SUMS`. Checks do not execute workflows, verify remote URLs or prove agent behavior. CI runs the same gates on Linux and Windows with Python 3.11 and 3.14, uploads the validated packages, and checks the exact PR or pushed diff for whitespace errors. Changes reach `main` only through a pull request that passes all four `validate` checks and the `Archives are byte-identical across the matrix` summary check, and the `main-protection` ruleset blocks deletion and non-fast-forward pushes there; repository administrators keep the bypass role for releases and incidents. See [offline scenarios](docs/validation.md) for behavioral changes.

## Community and license

See [Contributing](CONTRIBUTING.md), [Code of Conduct](CODE_OF_CONDUCT.md), [Security](SECURITY.md), [Support](SUPPORT.md) and [Changelog](CHANGELOG.md), each with a Chinese version.

Licensed under [Apache-2.0](LICENSE). [LICENSE_CN.md](LICENSE_CN.md) is an unofficial reading translation; the unmodified English license governs. Preserve [NOTICE](NOTICE) and [attribution](docs/provenance.md) when redistributing. Names and trademarks remain with their owners.
