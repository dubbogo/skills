<!-- SPDX-License-Identifier: Apache-2.0 -->

# Dubbogo Skills

[中文](README_CN.md) | English

Agent skills for requirement-to-delivery task handoff, language-to-Rust migration and Rust engineering, risk-based tests, systematic debugging, security review, pull request review (local and browser-hosted AI accounts), MCP tool design, skill authoring and evaluation, WSL2 disk compaction, multi-perspective debate and source-backed documentation writing. Each package provides a short entrypoint (`SKILL.md`) that loads references by role, stage and risk, and works without sibling packages.

This is a community repository under the Dubbogo GitHub organization. It does not claim ASF project status or endorsement. Apache-2.0 is the license, not a project-status designation.

## Skills

| Skill | Use when | Deliverable |
|---|---|---|
| [task-issue](task-issue/SKILL.md) | Clarifying requirements, preparing Task Issues, implementing approved contracts, or delivering to a stated endpoint | Reviewable contracts, evidence-bound handoffs, and delivery bounded by the agreed endpoint (`local` to `verified-production`) |
| [x2rust](x2rust/SKILL.md) | Migrating Python code to Rust, or assessing a TypeScript, Go or Java migration (analysis only) | Shared migration framework, language adapters, verification/evidence and optional Python web-service profile |
| [best-rust](best-rust/SKILL.md) | Routing ordinary Rust engineering, audit, strict production delivery, or language-to-Rust migration acceptance | Unified workflow, P0–P3 audit reporting, delivery gates and migration evidence requirements |
| [add-tests](add-tests/SKILL.md) | Adding behavior-focused tests, designing test strategy, or analyzing coverage | Risk-based test cases, regression evidence and honest coverage limits |
| [debug-system](debug-system/SKILL.md) | Reproducing failures, tracing root causes, or diagnosing CI and UI bugs | Evidence-backed root cause, minimal fix guidance and targeted validation |
| [review-security](review-security/SKILL.md) | Auditing a repository, diff, module or deployment configuration for security risks | Threat model, reachable findings with confidence levels and residual risk |
| [skill-authoring](skill-authoring/SKILL.md) | Creating, revising or evaluating an agent skill and its discovery behavior | Baseline comparisons, failure attribution and behavior regression evidence |
| [mcp-builder](mcp-builder/SKILL.md) | Designing or implementing MCP tools from agent workflows and existing APIs | Minimal tool contracts with authorization, safety and client verification |
| [review-prs](review-prs/SKILL.md) | Reviewing PRs, updated Heads and merge readiness | Current-snapshot findings and authorized inline comments |
| [compress-wsl](compress-wsl/SKILL.md) | Compacting a WSL2 virtual disk whose ext4.vhdx keeps growing on a Windows host | A rebuilt compact VHDX with an export tar checked for structure and size and a default-user check |
| [cross-debate](cross-debate/SKILL.md) | Requesting independent perspectives or structured debate, including browser-hosted AI accounts as participants | Attributed viewpoints and evidence-based synthesis |
| [write-docs](write-docs/SKILL.md) | Writing source-backed release notes, feature guides, migration guides, API docs or technical readouts (not reviewing documents) | Fact-checked documentation draft with explicit limits and unknowns |
| [web-ai-review](web-ai-review/SKILL.md) | Running a PR review through browser-hosted AI accounts (ChatGPT with a GitHub connector, ChatGLM, Qwen, DeepSeek, Kimi, Grok, Gemini) | Multi-account findings arbitrated locally against the exact head |
| [token-radar](token-radar/SKILL.md) | Querying or updating free LLM API credits, free tokens, check-in perks and expiry alerts | Local merged catalog, daily diff report and search results with source links |

### Planning and delivery

**`task-issue` — from rough requirement to an approved, verifiable task contract.** It separates three roles: an analyst clarifies requirements and writes Task Issue drafts (human overview, dependencies and contract), a coding agent executes an approved Issue within its approved scope, and an independent verifier checks checkpoint snapshots. The default execution mode is a continuing dual-agent loop: the verifier reads the start snapshot and replies `CONTINUE` before work starts, then checkpoints pass (`CONTINUE`), request contract-internal fixes (`CORRECT`), or pause (`HOLD`, e.g. after two formal correction rounds fail on the same acceptance item, required evidence is blocked, or scope/permissions must change). When the host cannot provide an isolated context, snapshot passing and feedback control, it reports the capability gap rather than calling self-check independent verification.

Approval and scope gates are strict. A task that is not yet approved is marked `DRAFT / NOT STARTABLE`; blank fields in the issue template do not grant authorization, and a self-written "approved" line in the editable body is not proof — start or resume checks the original approval record against the pinned contract version. When the requirement already has a product or technical specification, it builds requirement/implementation/acceptance traceability and uses partial refine (updating only affected sections) so a wording edit does not force full re-planning, while substantive changes to scope, permissions, dependencies or acceptance return to the approval gate. Acceptance items are recorded as `PASS / FAIL / BLOCKED / NOT_RUN` (skips, zero executed tests and exit code alone do not count as passing), and delivery stops at the agreed endpoint (`local`, `commit`, `PR`, `merge` or `verified-production`) without advancing to the next one on green checks alone. Ordinary coding tasks do not automatically pull in the full harness.

### Migration, Rust and code quality

**`x2rust` — Python-to-Rust migration execution, and migration analysis for TypeScript, Go and Java.** It combines a shared migration framework (unit slicing, specification, verification, evidence and delivery), language adapters (source semantics, Oracle, runtime and packaging) and an optional Python Web Service Profile for FastAPI / SQLAlchemy → axum / sqlx. Support level comes from its language registry, not from directory names: Python has an executable adapter (`Adapt`); TypeScript, Go and Java are `Planned` and receive scope, dependency, candidate-unit and risk analysis only (scope, dependency graph, candidate units, risk list, Oracle and packaging plan, and unverified items), not guessed Rust code generated by borrowing Python semantics.

By default it migrates one hotspot unit at a time (a full standalone Rust app is the target only when explicitly requested). Three kinds of evidence are mandatory: behavior tests that preserve assertion strength, lossless differential comparison against the fixed source-program Oracle, and real-entrypoint evidence that the process actually loaded this Rust build (a green source-language fallback does not count). An Oracle proves compatibility, not business intent, so business-semantic units also need an independent Intended Specification or invariant; conflicts produce a Discrepancy Report for an authorized arbiter rather than silent side-picking. Comparators and gates need negative controls (a deliberately wrong implementation must fail), skip/allow workarounds are recorded as verification taint forcing an `INCOMPLETE` or `BLOCKED` verdict, and open P0/P1 findings block delivery. Ordinary Rust coding without a migration goal does not trigger it.

**`best-rust` — single entrypoint for Rust engineering, audit, strict delivery and migration acceptance.** It routes a Rust request by intent along one main route: ordinary implementation, bug fixing and architecture; security / unsafe / supply-chain audit with a P0–P3 report contract; strict production Rust and JSON stdin/stdout delivery gates (only when explicitly requested); or language-to-Rust migration acceptance. Cross-domain requests follow every applicable route with one primary route (for example audit first, then fix via the engineering route).

It puts project rules (`AGENTS.md`, `Cargo.toml`, workspace layout, toolchain and CI) first, does not pass `-D warnings` to clippy unless the strict production route applies, treats scanner output as clues requiring semantic verification, and avoids `unsafe` unless justified (isolated boundary, `SAFETY:` invariants and strong verification). P0/P1 findings must be closed before delivery or explicitly risk-accepted by the user. For Rust units migrated from another language, `cargo test` passing is not a substitute for recorded parity, differential and benchmark evidence plus real-entrypoint verification (including bridge and conversion cost in benchmarks); production red lines (no `unwrap`/`expect`/`panic`/`todo`/`unimplemented` on recoverable paths, clean stdout protocol) apply only to the explicit production route.

**`add-tests` — behavior- and risk-focused test design and regression evidence.** It covers tests, fixtures and necessary test config for the current request, choosing the minimal effective test level (pure logic to unit tests; cross-boundary code to integration/contract tests; component/E2E only for key user paths; smoke after deployment) using equivalence classes, boundary values, decision tables and state transitions. It prefers real public entrypoints and repeatable real dependencies over heavy mocks that merely restate implementation structure. Design or review mode is read-only.

A regression test for a bug must be proven to fail on the broken implementation — on the unfixed version, a controlled counterexample, or a temporary local revert — and cannot be made green by deleting cases, loosening assertions or changing correct requirements. If the user authorized tests only and the regression exposes a product defect, it keeps the failing regression test and reports the defect instead of editing the implementation. Strict RED → GREEN → REFACTOR applies when TDD is requested; otherwise tests still have to prove discriminating power. Coverage percentages are diagnostic signals, not quality proof or universal targets. The final report lists selected and excluded test types with reasons, fail-before evidence (or explicitly marked unverified), commands and environments actually run, and unrun items, blind spots, flakiness and environment limits.

**`debug-system` — read-only-first root-cause analysis, CI attribution and UI diagnosis.** It first pins down the repository, exact snapshot, fault scope and whether the goal is diagnosis or fix; diagnosis is read-only by default and touches target code only when a fix is explicitly requested (changing proxy, DNS, `PATH`, credentials, shared services or production always needs separate explicit authorization). It separates observable facts from guesses, gets a minimal reproduction through real entrypoints, keeps several falsifiable hypotheses (implementation, test, baseline, environment, data state), changes one variable per experiment, and traces from the error sink or corrupted state back to the earliest divergence from correct behavior — fixing at the origin with minimal changes rather than masking symptoms with fallbacks.

CI failures are attributed against exact SHA, run/job and baseline logs into PR-introduced, pre-existing baseline, test defect, environment/infrastructure or evidence-backed intermittent failure; queued, running, missing or unreadable logs are never treated as success, and trusted results are reused only for the same SHA, platform and selection. UI bugs match the reported version, OS and app state, follow the original steps and at most two evidence-backed variants, and attach redacted screenshots or recordings while separating confirmed, partially confirmed, not-reproduced and blocked outcomes. Identical-condition blind reruns without new diagnostic information are avoided; when root cause remains unproven, the report gives the strongest hypothesis and next minimal experiment rather than claiming "fixed".

**`review-security` — threat-model and reachability-driven security audits.** Use it for an explicit security audit of a repository, diff, module, PR's security boundary or deployment configuration; full PR correctness review, comment grading and merge verdicts stay with `review-prs`. It is read-only by default: active exploitation, scanning production or third-party systems, accessing credentials or changing network configuration require separate explicit authorization, otherwise conclusions come from source, config and existing test evidence.

It works in three stages: threat model (entry/exit points, assets, trust boundaries, roles, privileged operations and sensitive data flows; categories like STRIDE are investigation prompts, not findings), targeted analysis tracing controllable input to sensitive sinks while checking guards, framework defaults, tenant isolation, positive and negative paths, and verification plus grading. Confidence (`Confirmed`, `Likely`, `Theoretical`) is kept separate from severity, and scanner hits, dangerous APIs or missing tests are not findings by themselves — unreachable, duplicate or impact-free candidates are refuted and dropped, while important rejected false positives are retained with exclusion reasons for review. Findings come first ordered by severity with evidence and minimal fix direction; when none is found it states "no Confirmed or Likely finding" together with coverage and remaining risk, because "no finding" is not "the system is secure".

### Documentation, skills and MCP tools

**`write-docs` — source-backed documentation that distinguishes what shipped from what was only merged.** It drafts and updates release notes and changelogs, feature guides, migration guides, API docs and durable technical readouts. Before writing it identifies audience, reader task, document type and whether an existing canonical page should be edited rather than creating a duplicate, then collects evidence from current source, diffs, config, test results and authoritative material. Implementation or spec approval alone never proves public availability; unconfirmed release states, defaults and compatibility claims stay marked unknown rather than dressed up with `VERIFY` placeholders. Generated docs are edited at their authoritative source and regenerated instead of hand-editing output into a second source of truth. Along with link and build checks, it does a reader walkthrough — can the reader find the page from likely entry points, understand the task and execute the steps — and marks examples as verified-runnable or illustrative only.

**Writing is not reviewing.** `write-docs` (renamed from `review-docs` so its name matches its scope) drafts and fact-checks documentation. Reviewing an existing document or a documentation PR — with findings, severity and a merge verdict — belongs to [`review-prs`](review-prs/SKILL.md). For Rust and documentation changed surfaces, `review-prs` may use installed [`best-rust`](best-rust/SKILL.md) and [`write-docs`](write-docs/SKILL.md) as optional domain collaborators: they provide candidate findings or fact-checking clues, while `review-prs` keeps arbitration, grading and publication authority. Missing collaborators fall back to the review protocol.

**`skill-authoring` — evidence-driven skill creation, revision and trigger evaluation.** A skill's `description` handles selection, `SKILL.md` holds core invariants and references carry on-demand material; `skill-authoring` keeps that split clean and uses relative package links without machine-specific paths or hidden sibling-skill dependencies. It does not auto-trigger when you simply use an existing skill for an ordinary coding task. Before changing a skill it requires a repeatable baseline (version, inputs, expected selection or behavior, actual result and failure signature); without a baseline it offers hypotheses only and never claims an improvement.

The minimal loop runs a small set of high-signal cases (positive trigger, negative trigger, partial material, missing tools, stop conditions) before editing to classify failures (not selected, wrongly selected, partial reading, rule misunderstanding, execution drift, host capability gap), changes only the description, entrypoint or reference routing that explains those failures, and reruns the same cases plus needed boundary tests rather than swapping in easier passing cases. Selection correctness, procedure adherence, final task outcome, latency and cost are reported separately — passing structural validation is not proof of behavior improvement. Analysis is read-only by default and never overwrites installed skills directly; editing a source package, installing/syncing, uploading session materials or publishing reports each need their own authorization.

**`mcp-builder` — minimal, task-shaped MCP tool design and client-level verification.** It introduces MCP only when tool discovery, standard client reuse or controlled capability exposure genuinely helps — one-off scripts or direct function calls are not forced into a server. Tools are designed around observable agent tasks with a few orthogonal operations (separating read-only discovery from side-effecting execution) rather than mirroring every API endpoint or field. Each tool documents its purpose, when not to use it, input/output schema, authorization scope, timeout, pagination, errors and idempotency. It refuses generic tunnels for arbitrary upstream calls and rejects mixing different permissions and side effects behind one `action`, `method` or boolean switch; secrets use the project's existing secret mechanism (never tool parameters, logs, examples or return values), and an unknown write outcome is reconciled or returned as `outcome_unknown` instead of blindly retried.

Default deliverables are a minimal design and a narrow verifiable slice from MCP client to real capability boundary before expanding scope. Acceptance requires testing discovery, schema validation, invocation and error propagation with a real or controllable MCP client (unit tests alone do not prove client usability), separately testing read and write permissions, and recording actual transport, client and dependency versions and whether a stub stood in for an external system. Writing code, installing dependencies, starting the service, modifying configuration, connecting to real systems and publishing are each governed by their own authorization and repository rules.

### PR review, browser channels and debate

**Review package scope and mirror directory.** The `review-prs` package indexes 10 repository profiles and historical diagnostic material. Fork identities remain separate, and diagnostic experience does not automatically add mandatory checks. When `REVIEW_ROOT` is unset, PR review mirrors use `~/pr-review` by default (Windows: `%USERPROFILE%\pr-review`); set it to use another task-specific location.

**`web-ai-review` is an execution channel, not a second review protocol.** It distributes one live snapshot to several browser-hosted accounts and arbitrates every finding locally against the exact head; grading, inline comments and the merge verdict stay with [`review-prs`](review-prs/SKILL.md). It needs a browser channel: the host's extension channel first, then a Playwright MCP persistent profile (`--user-data-dir`, one login per site done by the user) when the host injects no browser access; with neither, the account is recorded as unavailable. It degrades to a paste-diff mode when only text models are reachable.

**Data boundary before sending diffs off the host.** Before any diff leaves the machine, the snapshot script enforces a data boundary: a private or unknown-visibility repository stops until the user agrees by naming the receiving services (`--allow-private`), and added lines that match a credential or personal-data pattern stop the run and report `file:line: pattern` without the value. Naming the skill for a public, scan-clean pull request counts as consent to send to the skill's account pool; an auto-loaded skill asks first.

**`cross-debate` execution paths and browser pool.** `cross-debate` accepts any authorized execution path, including browser-hosted AI accounts. A logged-in account identifies the user's session, but the model provider still receives submitted material; sensitive data is redacted or explicitly authorized first. If local agents, CLI models or APIs are missing or exhausted, it enumerates (naming cross-debate counts as that consent, which lasts for the current conversation or task) the host's browser channel — the extension channel first, then a Playwright MCP persistent profile — and tries at least three logged-in accounts in the pool order: ChatGPT, ChatGLM, Qwen (qianwen.com primary and chat.qwen.ai backup), DeepSeek, Kimi, Grok and Gemini. An account is a participant, not a shortcut around the protocol: the same rules on independence, evidence and honest degradation apply, and several accounts of one model family are multiple viewpoints rather than a multi-model consensus. The channel mechanics live in [`web-ai-review`](web-ai-review/SKILL.md); both packages stay independently installable.

### Host maintenance

**`token-radar` — a local catalog of free LLM API credit intelligence.** It merges data published by seven maintained open-source intelligence repositories (free-llm-intel, token-fbi, FreeToken, ai-freebie-radar, ai-welfare-hub, ai-coding-welfare, free-newapi) into a single catalog and daily snapshots under `~/.token-radar`, produces an additions / changes / removals / 7-day-expiry report, and supports local keyword search. Six repositories publish JSON; free-newapi publishes only a README, whose HTML / Markdown tables are parsed. Signup links are stripped of `aff` / `ref` / `utm_*` referral parameters, and entries whose expiry date cannot be parsed are marked invalid rather than treated as open-ended. The helper script (`token-radar/scripts/radar.py`, Python 3.11+ stdlib, no third-party dependencies) only reads public data and writes a local cache; it does not register accounts or claim credits for the user and does not modify model gateway configuration.

**`compress-wsl` — shrinking a WSL2 virtual disk (`ext4.vhdx`) that only grows.** Deleting files inside a distro does not shrink its host `ext4.vhdx`; `compress-wsl` rebuilds a compact vhdx through export → unregister → import (point `--import-path` at another drive to move the distro there as well). It is WSL2 host maintenance, not general file cleanup, and excludes Docker Desktop's self-managed `docker-desktop` / `docker-desktop-data` distros. The helper script (`compress-wsl/assets/compress_wsl.py`, Windows + Python 3.11+ using stdlib and `wsl.exe`) has no hardcoded distro, user or path values.

Because unregister destroys the live distro and leaves the exported tar as the only lifeline, safety gates come first: the script never runs `wsl --unregister` before confirming the backup tar exists and reaches its size floor, and preflight checks free space (tar and new vhdx each ≥1.3× actual distro usage, counted together if placed on the same non-original volume, with alternative drives suggested when short). Run `python compress-wsl/assets/compress_wsl.py --distro Ubuntu --preflight-only` from the clone root first — it creates no directories and modifies no config, cleans, exports or unregisters (reading root usage may start a stopped distro and its startup commands). Run the full flow in an elevated terminal after closing WSL-dependent apps (Docker Desktop, VS Code Remote-WSL, open terminals). By default the flow deletes `/var/log` `*.log` / `*.gz` and old `/tmp` files before export (`--skip-clean` keeps logs; socket cleanup still runs). Any step failure stops immediately. At the end it verifies the default login user (`whoami`) and `/home` and `/root` file-count/byte snapshots match pre-export values — only when both checks actually pass does it say the backup tar can be safely deleted, and manual recheck (`wsl -d <distro> -- whoami`, `df -h /`, host vhdx size) is still recommended before removing the tar. A [manual nine-step path](compress-wsl/references/how-it-works.md) is available if you prefer not to run the script.

## Installation

Clone this repository, then copy the **whole directory** of a selected skill into the skills directory of **each runtime you use**. A client only discovers packages in a directory it actually scans: copying into `~/.agents/skills` alone will not make a package visible to a client that only reads its own skills directory. Common locations on a user profile are `~/.agents/skills`, `~/.codex/skills` (Codex), `~/.claude/skills` (Claude Code) and `~/.workbuddy/skills` (WorkBuddy); use your runtime's configured path if different.

For example, run the following from the clone root (edit `$skillRoot` / `skill_root` to target another runtime's directory):

```powershell
# Upgrading from an older package name (`py2rust`, `pr-review`, `review-docs`)? Remove the old directory first; see below.
$skillName = 'task-issue'
$skillRoot = Join-Path $env:USERPROFILE '.agents\skills'
$destination = Join-Path $skillRoot $skillName
if (Test-Path -LiteralPath $destination) { throw "Already installed: $destination" }
New-Item -ItemType Directory -Force -Path $skillRoot | Out-Null
Copy-Item -LiteralPath (Join-Path (Get-Location) $skillName) -Destination $destination -Recurse
```

```sh
# Upgrading from an older package name (`py2rust`, `pr-review`, `review-docs`)? Remove the old directory first; see below.
skill_name=task-issue
skill_root="$HOME/.agents/skills"
mkdir -p "$skill_root"
if [ -e "$skill_root/$skill_name" ]; then
  echo "Already installed: $skill_root/$skill_name" >&2
  exit 1
fi
cp -R "./$skill_name" "$skill_root/$skill_name"
```

**Migration from `review-docs` (renamed in v0.14.8):** the package directory and invocation name changed from `review-docs` to `write-docs`. Installing `write-docs` does not remove an installed `review-docs`: both packages would be discovered, the stale copy would keep resolving, and `$review-docs` invocations would not migrate. Remove the old `review-docs` directory from each skill root where you installed it and update existing invocations to `$write-docs`.

**Migration from `py2rust` (v0.6.0):** v0.6.0 renamed the skill directory from `py2rust` to `x2rust`. Installing `x2rust` does not remove an installed `py2rust`: both packages would be discovered, the stale copy would keep resolving, and `$py2rust` invocations would not migrate. Remove the old `py2rust` directory from your skill root and update existing invocations to `$x2rust`.

**Migration from `pr-review` (v0.5.0):** v0.5.0 renamed the skill directory from `pr-review` to `review-prs`. Installing `review-prs` does not remove an installed `pr-review`: both packages would be discovered, the stale copy would keep resolving, and `$pr-review` invocations would not migrate. Remove the old `pr-review` directory from your skill root and update existing invocations to `$review-prs`.

**Historical note (v0.1.1):** that release renamed the skill directory from `task-issue-harness` to `task-issue`. Installations made after v0.1.1 are unaffected; for an older layout, remove the old `task-issue-harness` directory from your skill root before installing `task-issue`, otherwise both packages are discovered, the stale copy keeps resolving, and `$task-issue-harness` invocations do not migrate. Update existing invocations to `$task-issue`.

These examples refuse to replace an existing installation. Use your runtime's configured path if different. Refresh or reopen the agent session as required, and confirm the skill is listed before relying on automatic selection. Every package includes `LICENSE` and `NOTICE` and works without sibling skills, the original working directory or a mandatory MCP server. Installation is manual; no global agent configuration is modified.

## Usage

```text
Use $task-issue to prepare Task Issue drafts only for this requirement.
Use $task-issue to implement the approved Issue using its existing authorization.
Use $task-issue to deliver the approved Issue to a PR without merging it.
Use $x2rust to identify the source language and assess a first Rust migration unit; do not implement yet.
Use $best-rust to audit this Rust workspace without turning scanner hits into findings.
Use $add-tests to add regression coverage for this boundary without changing the implementation.
Use $debug-system to diagnose this CI failure; do not modify the environment.
Use $review-security to review this module's authorization boundary read-only.
Use $skill-authoring to establish a baseline before changing this skill.
Use $mcp-builder to design the minimal MCP tools for this agent workflow.
Use $review-prs to review this PR locally without posting comments.
Use $web-ai-review to review this pull request through browser-hosted AI accounts and arbitrate findings locally.
Use $write-docs to draft release notes for the merged changes and verify each claim against source.
Use $review-prs to review the documentation changes in this PR, using $write-docs only for fact-checking clues.
Use $compress-wsl to assess whether this WSL2 virtual disk needs compaction and explain the steps.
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
3. Review each PR with $review-prs together with $web-ai-review. Fix review findings yourself, then re-review with the same pair until no new comments appear. Resolve failed GitHub Actions workflows and file conflicts, then merge the PR.
4. With full authorization and without asking for confirmation, repeat step 3 until every planned task in the phase is complete.
```

**Closing a phase**

`review-prs` gates on OPEN, non-Draft GitHub PRs, and `$web-ai-review` snapshots PR heads, so a sweep of already-merged `main` commits runs as a sweep PR rather than a direct `main` review.

```text
Phase 1 is entering its closing stage. First run git pull to keep the local main branch aligned with the remote.
1. Open a sweep PR targeting main for any cleanup found on main. Review code changes with $review-prs and $web-ai-review, and review documentation changes with $review-prs; use $write-docs to draft or fact-check documentation fixes, not to issue review verdicts.
2. Turn new findings into Task Issues with $task-issue, have Codex implement them, and submit PRs.
3. Review each PR with $review-prs together with $web-ai-review. Fix findings yourself, then re-review until no new comments appear. Resolve failed GitHub Actions workflows and file conflicts, then merge the PR.
4. Repeat step 3 until the sweep finds no new issues, with a maximum of 50 review-and-fix rounds.
```

Automatic discovery does not grant permission to publish, push, merge or deploy. Preserve current user instructions and valid prior authorization. Select one review protocol rather than stacking conflicting legacy review skills. The harness retains explicit contract approval and execution-mode gates. The action-level defaults, including the ones no package currently states, are in [authorization](docs/authorization.md).

## Structure and maintenance

Each skill has `SKILL.md`, `agents/openai.yaml` and `references/`. Task Issue output templates live in `task-issue/assets/`. `x2rust` ships helper scripts under `x2rust/scripts/`, report templates under `x2rust/templates/` and the web-service profile's MIT license text under `x2rust/licenses/`; `compress-wsl` ships its maintenance script under `compress-wsl/assets/`; `web-ai-review` ships its PR snapshot and answer-checking scripts under `web-ai-review/scripts/`; `token-radar` ships its aggregation script under `token-radar/scripts/`. The repository also includes `scripts/validate.py`, validator regression tests, `.github/` collaboration templates and CI, and `docs/` conversion evidence.

Read [architecture](docs/architecture.md), [provenance](docs/provenance.md), [source manifest](docs/source-manifest.json), and [behavioral validation](docs/validation.md). Two repository-level policy pages sit next to them: [authorization](docs/authorization.md) fixes the shared action-level floor that all fourteen packages inherit, with an index of where each package states its own grant; [knowledge layers](docs/knowledge-layers.md) fixes the rules/experiences/diagnostics precedence, the promotion gate and where retired guidance must be reconciled. `tests/test_governance_docs.py` fails when a package has no authorization row, when a cited statement no longer exists verbatim, or when either README stops linking the two pages. This repository is the maintained source for these packages; upstream documents are not loaded at runtime or synchronized automatically. The import manifest records each source's working-tree SHA-256 and whether it differs from the imported input. An import date does not refresh a historical validation date. Community documents are bilingual; skill instructions and references currently use Chinese.

## Validation

Python 3.11+ is required to validate the repository and to run the `compress-wsl` helper script, the `web-ai-review` helper scripts (`pr_snapshot.py`, `validate_answer.py`) and the `token-radar` helper script (`radar.py`); the `x2rust` helper scripts remain importable on Python 3.9+ for target-project environments, and the other ten packages are instruction-only and need no Python. From the clone root:

```sh
python -m venv .venv
# Activate .venv using your shell, then:
python -m pip install -r requirements-dev.txt
python -m pip check
python -m ruff check scripts tests
python -m ruff format --check scripts tests
python -m ruff check --isolated --select E9,F x2rust/scripts x2rust/assets compress-wsl/assets web-ai-review/scripts token-radar/scripts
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

Licensed under [Apache-2.0](LICENSE). [LICENSE_CN.md](LICENSE_CN.md) is an unofficial reading translation; the unmodified English license governs. Preserve [NOTICE](NOTICE) and [attribution](docs/provenance.md) when redistributing. Names and trademarks remain with their owners. The `x2rust` Python web-service profile additionally carries `Apache-2.0` code (see [NOTICE](NOTICE) and `x2rust/licenses/`); its copy-out scripts and templates carry an `SPDX-License-Identifier: Apache-2.0` header.
