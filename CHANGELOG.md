<!-- SPDX-License-Identifier: Apache-2.0 -->

# Changelog

[中文](CHANGELOG_CN.md) | English

- Keep only `review-prs`, `cross-debate` and `task-issue`. Remove the `add-tests`, `best-rust`, `compress-wsl`, `debug-system`, `mcp-builder`, `review-security`, `skill-authoring`, `write-docs`, `x2rust` and `web-ai-review` packages together with their tests, eval cases and control fixtures, the CI / PR-template / CONTRIBUTING ruff targets for their scripts, their README and README_CN table rows and prose sections, the `docs/authorization.md` index rows, the deleted-skill eval cases in `tests/test_evals.py`, and their live mentions in `docs/architecture.md` and `docs/source-manifest.json`. Historical changelog, provenance and validation entries keep their wording; dead links to removed packages are replaced with the plain link text. The Unreleased section is released as `v0.14.9`.
- Remove `cross-debate`'s browser-hosted web-account participant path: the two entry bullets, the external-path section, the `references/web-hosted-participants.md` reference, both README browser-pool sections, the authorization consent exception and its matrix row, and the governance test lock. `cross-debate` now covers only local agents, CLI models, APIs and other non-browser external paths. Historical changelog, provenance and validation wording is kept.
- Remove the `web-ai-review` package and its tests, eval case, CI ruff target, README sections, authorization index row and review-prs publishing-authority mentions. `cross-debate` keeps its own browser-hosted participant path but no longer points at the removed package: visibility and sensitive-content checks before sending a PR diff, and answer readback classification, are done manually and recorded. Installed copies must delete the `web-ai-review` directory; `$web-ai-review` invocations are no longer recognized. Historical changelog, provenance and validation entries keep their original wording.

## Unreleased

## v0.15.0 - 2027-01-02

- Keep only `review-prs`, `cross-debate` and `task-issue`. Remove the `add-tests`, `best-rust`, `compress-wsl`, `debug-system`, `mcp-builder`, `review-security`, `skill-authoring`, `write-docs`, `x2rust` and `web-ai-review` packages together with their tests, eval cases and control fixtures, the CI / PR-template / CONTRIBUTING ruff targets for their scripts, their README and README_CN table rows and prose sections, the `docs/authorization.md` index rows, the deleted-skill eval cases in `tests/test_evals.py`, and their live mentions in `docs/architecture.md` and `docs/source-manifest.json`. Historical changelog, provenance and validation entries keep their wording; dead links to removed packages are replaced with the plain link text. The Unreleased section is released as `v0.15.0`.
- Remove `cross-debate`'s browser-hosted web-account participant path: the two entry bullets, the external-path section, the `references/web-hosted-participants.md` reference, both README browser-pool sections, the authorization consent exception and its matrix row, and the governance test lock. `cross-debate` now covers only local agents, CLI models, APIs and other non-browser external paths. Historical changelog, provenance and validation wording is kept.
- Remove the `web-ai-review` package and its tests, eval case, CI ruff target, README sections, authorization index row and review-prs publishing-authority mentions. `cross-debate` keeps its own browser-hosted participant path but no longer points at the removed package: visibility and sensitive-content checks before sending a PR diff, and answer readback classification, are done manually and recorded. Installed copies must delete the `web-ai-review` directory; `$web-ai-review` invocations are no longer recognized. Historical changelog, provenance and validation entries keep their original wording.

Released as `v0.15.0` from `main`; this does not imply real-task acceptance.

## v0.14.8 - 2027-01-01

- Rename `review-docs` to `write-docs` so the package name matches its scope: drafting and fact-checking documentation, while reviewing existing documents or documentation PRs stays with `review-prs`. Update the directory, frontmatter `name`, `agents/openai.yaml` prompt, `review-prs` optional-collaborator references, authorization index and eval case/controls together. Installed copies must remove the old `review-docs` directory and switch `$review-docs` invocations to `$write-docs`.
- Improve `README.md` and `README_CN.md` from source evidence: add dedicated per-skill introductions (scope, workflow gates, deliverables and non-goals) for `task-issue`, `x2rust`, `best-rust`, `add-tests`, `debug-system`, `review-security`, `write-docs`, `skill-authoring`, `mcp-builder` and `compress-wsl` grouped under topic subheadings alongside the existing review/debate sections; stop telling readers to review documentation with `write-docs` or review non-PR `main` code with PR-gated review commands; state that `web-ai-review` ships Python 3.11+ helper scripts (only ten packages are instruction-only); include `task-issue` delivery endpoints and handoff in the overview; align paragraph order across both languages; and document runtime-specific skill discovery directories.

Released as `v0.14.8` from `main`; this does not imply real-task acceptance.

## v0.14.7 - 2027-01-01

- Add standalone `add-tests`, `debug-system` and `review-security` packages with bilingual trigger terms, independent references, provenance and authorization boundaries. Their workflows cover risk-based test selection and regression negative controls, reproducible root-cause and CI diagnosis, and threat modeling with reachable, confidence-rated security findings.
- Expand `review-docs` to feature guides and durable technical readouts, adding documentation-impact inventory, reader/task content design, implementation-versus-availability evidence, generated-source handling, visual-evidence checks and reader walkthrough validation.
- Add deterministic positive/negative decision cases for the new behaviors and contract tests for package metadata, trigger routing and documentation constraints.
- Add standalone `skill-authoring` and `mcp-builder` packages for baseline-based skill evaluation and minimal MCP tool design with client-side verification. Fold delivery endpoints, workspace and commit boundaries, conflict recovery and resumable handoff from the removed `deliver-change` package into the `task-issue` delivery reference, and record the delivery endpoint in the Task Issue template.
- Add specification traceability and local refinement to `task-issue`, requirement/non-goal evidence matrices to `review-prs`, per-account chunk pilots and resumable ledgers to `web-ai-review` (chunk outputs must echo `run_id`, `chunk_id` and `chunk_sha256`, all verified against the local ledger before a chunk merges), and fixed comparison dimensions plus duplicate-output handling to `cross-debate`.

Released as `v0.14.7` from `main`; this does not imply real-task acceptance.

## v0.14.6 - 2027-01-01

- `cross-debate` applies the browser-path reliability rules landed by `web-ai-review` in #211 without copying its classifier: page-level risk checks before sending and reading, user-bubble and attachment content/fingerprint readback, conversation-id verification, `STALE` / `NO_NEW` / `ECHO` / generating-state handling, typed UI warnings with redaction, ChatGPT's `aria-live` completion signal, model-family accounting including the Copilot/OpenAI exception, fenced and anonymized cross-critique input, and cautious per-site frequency and 24-hour cooldown limits. It points to `../web-ai-review/scripts/validate_answer.py` only when the packages are adjacent and records a manual-check fallback otherwise. Similarity, length, banner and frequency thresholds remain explicitly pending real-site measurement and are not copied as cross-site rules.
- `cross-debate` adds structured adjudication (#213): a bounded problem-restatement gate, anti-conformity discipline that also permits evidence-based changes, an isolated adjudicator and an honestly degraded organizer synthesis that cannot enter consensus or tally weights, four-zone comparison with source arbitration and disagreement attribution, conditional structured voting, and a fixed conclusion layout. Voting uses canonical options fixed before the final round and confidence-weighted, per-model-family tallies with abstentions retained in the denominator; fewer than two confirmed families cannot produce multi-model consensus, and the audit record includes raw seat votes and excluded unknown-family paths. Four exact-head review rounds closed gaps in stance changes, source-settled conclusions, weighted-majority reporting, insufficient-support versus split outcomes, deadline handling, contradiction classification and tally auditability.

Released as `v0.14.6` from `main`; this does not imply real-task acceptance.

## v0.14.5 - 2027-01-01

- `cross-debate` records the Playwright-channel candidate-pool coverage measured by `web-ai-review` (6 of 8 routes usable, `chat.qwen.ai` unusable under this channel) and now requires the same `pr_snapshot.py` visibility and sensitive-content gate before sending a PR diff to a web account, with a documented manual-check fallback when the two packages are installed independently.

Released as `v0.14.5` from `main`; this does not imply real-task acceptance.

## v0.14.4 - 2027-01-01

- `web-ai-review` enforces a data boundary before a diff is sent to any web account, closing #158. `scripts/pr_snapshot.py` now reports `repositoryPrivate` (`false` only when both `base.repo` and `head.repo` are public; a private fork or a `null` `head.repo` counts as private or unknown) and stops before fetching the diff when either side is private or unknown unless `--allow-private` is passed; it scans added lines for private-key blocks (including encrypted and PGP), AWS / GitHub / Slack / OpenAI / Google tokens, JWTs, assigned secrets, Chinese phone and ID numbers and e-mail addresses, and a hit stops the run and prints `file:line: pattern` without the value, with the path taken from the API file list so quoted non-ASCII paths keep their real name. An added line whose content starts with `+++` is still scanned. `--allow-private` lifts only the visibility stop. `SKILL.md` adds the gate as step 2 with the consent rule: naming the skill for a public, scan-clean pull request counts as consent to the account pool; private, unknown-visibility or scan-hit diffs need the user's explicit agreement naming the receiving services, valid for that pull request within the conversation or task. `docs/authorization.md` registers this as the third naming-consent exception, adds the "send PR diff to web accounts" row, and `tests/test_governance_docs.py` now requires both web-send rows.
- `web-ai-review` adds a Playwright MCP persistent-profile channel for hosts that inject no browser access (Orca-launched `codex.exe`): when `cua.getState()` returns no `extension` browser, the skill drives the host's `playwright` MCP with DOM tools against a fixed `--user-data-dir` profile (`%LOCALAPPDATA%\ms-playwright-mcp\web-ai-review`), because the default `mcp-{channel}-{workspace-hash}` directory is per-workspace and would not carry login state across Orca workspaces. The user logs in once per site by hand in the headed window; the skill never reads or fills credentials. `--isolated` is treated as channel-unavailable. Extension channel stays first; with neither channel the account is recorded as unavailable. `cross-debate` enumerates the same two channels in the same order. `docs/authorization.md` records that adding the MCP config line is a local-config change and that a profile-logged-in account keeps the same data boundary. Measured on Playwright MCP 0.0.88 / Chrome 159: login state survived a full browser restart in the default profile; long-paste attachment behavior per site under this channel is not yet measured.

Released as `v0.14.4` from `main`; this does not imply real-task acceptance.
## v0.14.3 - 2026-12-31

- `cross-debate` web fallback consent now lasts for the current conversation or task: naming the skill counts as consent, later fallbacks do not ask again, and a narrower user instruction still wins. `docs/authorization.md` registers this as the second naming-consent exception (de-identified debate input only; auto-loaded invocations still ask). Data boundaries, the three-account minimum, recording and the read-only boundary are unchanged.

Released as `v0.14.3` from `main`; this does not imply real-task acceptance.

## v0.14.2 - 2026-12-28

- `cross-debate` registers the CodeBuddy CLI as a candidate external participant: invoke the detected `codebuddy` or `cbc` executable with a PowerShell or Bash example, probe login state and free-model availability before relying on the run, check the JSON `result` / `is_error` ledger instead of the exit code, and treat cwd-injected long-term memory as a contamination risk that gates independent participation. `--setting-sources none` only disables settings sources; the user-, project- and cwd-level `CODEBUDDY.md` / `CODEBUDDY.local.md` memory files still load and must be checked before a run counts as independent.
- `review-docs` and `task-issue` accept CodeBuddy as a candidate independent checker / verifier only with explicit authorization and the same cwd-memory isolation gate.
- `review-prs` may use CodeBuddy as a lead-only candidate review path on explicit user request; it never replaces protocol arbitration, grading, evidence or snapshot accounting and never authorizes publishing GitHub comments from its output.

Released as `v0.14.2` from `main`; this does not imply real-task acceptance.

## v0.14.1 - 2026-12-25

- `web-ai-review` fixes the ChatGPT connector selection order in the browser workflow: fill the complete prompt first, then open the add-files menu and select GitHub, and read the composer to confirm both the full prompt and the GitHub icon/label are present before sending. Selecting GitHub before `fill()` replaces the connector label, so a vanished label requires re-selecting GitHub rather than treating the earlier selection as still attached.

Released as `v0.14.1` from `main`; this does not imply real-task acceptance.

## v0.14.0 - 2026-12-25

- `web-ai-review` records the long-input behavior retested against `octog/octog#69`: Qwen, DeepSeek and ChatGLM submissions are driven by the live page state rather than a fixed attachment threshold, including `TXT` attachment detection, the appropriate send control and submission confirmation before timeout accounting starts.
- `web-ai-review` now distinguishes completed-response contract failures from unfinished output. Only a normally completed reply that summarizes the input, omits the required parseable JSON ledger, or places the JSON after explanatory text is excluded as a contract failure; output still generating at the time limit remains a timeout or partial result. These unsuccessful paths do not count toward the three-available-account minimum.
- Bilingual `CHANGELOG` entries for v0.14.0 are added.

Released as `v0.14.0` from `main`; this does not imply real-task acceptance.

## v0.13.0 - 2026-12-20

- `cross-debate` and `web-ai-review` unify the browser-hosted candidate pool: ChatGPT, ChatGLM, Qwen (`qianwen.com` primary and `chat.qwen.ai` backup), DeepSeek, Kimi, Grok and Gemini, with full web URLs in both skills. Each review selects at least three available accounts, skips unavailable sites with a recorded reason, and reports the gap when fewer than three remain. Web budgets are 90 seconds for small submissions and 300 seconds for large ones; slice budgets are judged by each slice's size and scope. Sensitive material remains redacted or explicitly authorized, two Qwen entries do not count as independent model families, and bilingual READMEs use the same pool order.
- `compress-wsl` preflight no longer only fails when the backup volume is short: it read-only scans the other fixed drives and prints copyable `--backup-dir` suggestions whose volumes have enough space for the backup and import requirements. After import a new step 10 auto-verifies the default login user and compares `/home`/`/root` file-count and total-byte snapshots taken before export; only on full match does it print that the backup tar can be deleted, otherwise it warns to keep the tar. Internal bash scripts now pass through stdin (`bash -s`) so wsl.exe does not re-parse `$variables` in them (which also silently executed `$$`/`$(...)`), wsl child processes set `WSL_UTF8=1` to avoid garbled progress/errors, and export/import print start time and elapsed seconds. The post-import check now fails closed: a skipped user or snapshot comparison (missing baseline/expected user) no longer prints the safe-to-delete message, and the snapshot uses POSIX `find -exec wc -c` instead of GNU `-printf` with find failures invalidating the whole snapshot. Drive discovery only offers fixed drives and skips existing non-directory candidates.

Released as `v0.13.0` from `main`; this does not imply real-task acceptance.

## v0.12.0 - 2026-12-19

- `review-prs` adds `R24` for idempotent external reads. Successful reads persist under `evidence/` and are reused instead of re-requested. Every external read is tracked in the append-only `evidence/external-reads.jsonl` ledger, initialized before the `R02` state gate; `read_key` is the SHA-256 of a canonical `{resource, operation, params, generation}` tuple with a fixed operation vocabulary, and one identical retry is allowed only after a recorded failure, with a third identical read blocked. `R02`/`R11`/`R12` review reads (snapshot rechecks, comment/thread/diff-hunk rereads, checks refresh, comment readback) use the separate `review.*` vocabulary, are counted separately and do not consume the attempt budget; `generation` transitions are recorded as `generation-advanced` events for interrupted-turn recovery. §10 gains the ledger path, per-key counts and the current generation.

- `review-prs` adds four protocol rules from a review of an external article on code-governance agents. `R20` requires a per-file (and, for high-risk files, per-hunk) disposition ledger, with the uncovered count reported at close. `R21` reconciles the declared PR scope with the actual diff; the PR text stays untrusted data. `R22` asks for deterministic equivalence evidence on mechanical changes (move, delete, rename, regeneration), and states that text search alone does not prove there are no residual references. `R23` describes opt-in review-quality counts. Persistence is unavailable until the protocol names a target file and the user authorizes it, so until then the counts stay in the chat report. The new report fields are in §10. No new eval case covers these rules yet; the other cases pass unchanged.
- `web-ai-review` drives the `extension` browser only through background DOM automation: new tabs via `browser.tabs.new()`, page reads and input via `tab.playwright`. Native windows, screen or screenshot coordinates, and tab native input wrappers are forbidden because they share the user's mouse and keyboard focus, and `iab`, MCP Apps and native browser windows are not a fallback; a missing channel leaves that account unavailable. The skill no longer adds its own confirmation round for the in-scope steps of opening a tab, reading, filling the prompt, sending and reading the reply; the host's own confirmation policy still applies.
- `review-prs` and `web-ai-review` treat naming either skill for a PR review as authorization to publish evidence-backed inline findings under `R11`, and forbid proactively re-asking "should I post?" afterwards; explicit narrower instructions in the same turn (local-only report, no comments, review before posting) still win, and implicit discovery without naming still reports in chat and asks before the first GitHub write. `docs/authorization.md` A1/A3 and the authorization matrix now match `§0.3` instead of contradicting it, and a new eval case pins the explicit-selection behavior.

Released as `v0.12.0` from `main`; this does not imply real-task acceptance.

## v0.11.4 - 2026-12-18

- `cross-debate` replaces the authorization gate with a plain activation rule: ordinary comparisons are answered directly; otherwise multi-agent, multi-model, and network participation is used when the host supports it.
- `web-ai-review` adds a confidence rule to local arbitration: `confirmed` requires exact-head local verification; multi-path agreement only raises the priority of an `uncertain` candidate and never upgrades confidence or severity; missing evidence is recorded in `reason`.
- `review-prs` requires each finding's trigger condition to be based on sufficient enclosing context and reachable caller/callee/state paths, not just the diff hunk; evidence names the context read, purely local triggers explain why external context is irrelevant, and stacked-PR parent-layer code is context rather than a re-attribution target.
- `docs/authorization.md` updates the `cross-debate` governance anchor to match the new activation wording so the governance test stays green.

Released as `v0.11.4` from `main`; this does not imply real-task acceptance.

## v0.11.3 - 2026-12-18

- `cross-debate` adopts four concrete debate practices from debby: a fixed delivery order (final stances, stance-change ledger, synthesis), a stance-change ledger as an explicit deliverable, failure diagnosis before re-dispatch, and an adjudicator that only synthesizes without introducing new positions.
- `cross-debate` adds three further debate rules: participants converge toward evidence-supported conclusions without caving or digging in, each participant output is self-contained, and original stance substance is preserved without rewriting, merging into one voice, or dropping dissenting views.

Released as `v0.11.3` from `main`; this does not imply real-task acceptance.

## v0.11.2 - 2026-12-17

- `web-ai-review` adds a deterministic browser fallback order: prefer Chrome, then Edge, then Brave. A browser is skipped only when missing, undrivable, unable to reach the site, or when its review path fails; only after all three fail is the account unavailable.
- Channel selection re-enumerates before fallback and records the failure reason and browser actually used.

Released as `v0.11.2` from `main`; this does not imply real-task acceptance.

## v0.11.1 - 2026-12-17

- `review-prs` routes Rust and documentation changed surfaces through installed `best-rust` and `review-docs` as optional domain collaborators, while keeping arbitration, grading and publication authority in the review protocol and falling back to its own matrix when a collaborator is unavailable.
- The entrypoint fixes two routing references to `§2.0`, and the bilingual README plus architecture summary now document the optional domain-collaboration boundary.

Released as `v0.11.1` from `main`; this does not imply real-task acceptance.

## v0.11.0 - 2026-12-17

- `best-rust` is a new unified Rust package. It routes ordinary Rust engineering, security/unsafe/supply-chain audit, strict production delivery, and language-to-Rust migration acceptance, and reuses the general evidence, negative-control, gate, compatibility, and reporting discipline from `x2rust` without copying migration-specific Oracle or language-adapter machinery.
- Repository governance, provenance, package counts, authorization indexing, NOTICE, and bilingual README entries now include `best-rust`; the package and references are written in Chinese in line with the repository convention.

Released as `v0.11.0` from `main`; this does not imply real-task acceptance.

## v0.10.0 - 2026-12-16

- `compress-wsl` adds `--preflight-only` and `--skip-clean`, verifies the exported tar's end marker before unregistering, and makes the `wsl.conf` default-user correction conditional.
- `web-ai-review` improves snapshot listing and title handling; `review-prs` records the current-Head disposition ledger in closing reports and links rereview handoff to it.
- `task-issue` adds a state-flow overview; `x2rust` adds a phase lookup without renumbering migration criteria.
- `cross-debate` and `web-ai-review` rename the acceptance contract to the input contract, with its composition and provenance clarified.
- Repository analysis governance and the external-method adoption note are updated, including source-manifest identity scoping.

Released as `v0.10.0` from `main`; this does not imply real-task acceptance.

- `compress-wsl` adds `--preflight-only`: a query-only run that checks the distro, validates existing import and backup paths and the free space, then exits without creating directories, reading or writing `wsl.conf`, cleaning, exporting or unregistering; reading the root partition usage starts the distro if it is not running and runs its configured boot command. The regression tests assert that no destructive call runs and that unsafe existing paths fail preflight. `SKILL.md` now puts the preflight first.
- `compress-wsl` adds `--skip-clean`: keep `/var/log` logs and old `/tmp` files by skipping the interior cleanup in step 3; the socket cleanup in step 5 still runs because exporting sockets would fail. The export tar is now also opened with `tarfile` before the irreversible unregister, so a truncated or unreadable archive aborts while the distro is still intact. This is a structural check only; file contents are not verified.
- `web-ai-review` moves the site-specific operating notes (new-conversation behavior, Kimi's queued follow-ups, ChatGPT's blank tab, Gemini/Grok PR-link refusals) from `SKILL.md` into `references/channels.md`, so the entry point keeps only the general rules and the site details can change without touching it.
- `cross-debate` points to `references/web-hosted-participants.md` for the web-participant timeout budget instead of restating the 30 and 120 second figures, so the budget has one authoritative source inside the package.
- `task-issue` adds a state-flow summary for the continuous dual-agent loop, and `x2rust` adds a phase lookup for its migration rules without renumbering them.

## v0.9.0 - 2026-12-15

- `web-ai-review` standardizes the findings produced by browser-hosted accounts: model output records a stable reason field, and the cross-check verdict records whether local arbitration accepted the lead. The exact package contract stays with that skill's documentation and regression tests.

Released as `v0.9.0` from `main`; this does not imply real-task acceptance.

## v0.8.0 - 2026-12-15

- `web-ai-review` snapshotting now skips draft pull requests before fetching the diff, matching the review protocol's Draft gate. A draft no longer triggers the comparison diff or file-list API calls and no snapshot file is written; the regression test asserts all three.

Released as `v0.8.0` from `main`; this does not imply real-task acceptance.

## v0.7.0 - 2026-12-15

- `cross-debate` accepts browser-hosted AI accounts as one execution path: the new `references/web-hosted-participants.md` states the capability boundary (only a connector-enabled account can read the live repository, the others need self-contained input), how participant identity is recorded, why several accounts of one model family are multiple viewpoints rather than a multi-model consensus, that a stalled account is a failed participant whose result is not replaced by someone else's, the read-only boundary for accounts, the standing of their answers as leads to verify, and the participant record format. The method-level content is adapted from the `web-ai-review` package added in this cycle; the channel mechanics stay in that package, so `cross-debate` links no sibling skill and still runs on its own.

- `cross-debate` adds the Chinese web accounts and a numeric time budget to the same participant path. Qwen, DeepSeek and Kimi are now named in the capability boundary, and every web participant is judged by input size and scope rather than by wording: 30 seconds for a small request (≤ 10,000 characters, one file, one function or one fact) and 120 seconds for a large one (above that size, or cross-file, or a whole diff, or several sources to compare), with an ambiguous request counting as large, all counted from successful submission rather than from the start of typing. Because DeepSeek and Kimi turn a long paste into a `TXT` attachment that Enter does not submit, a participant is only counted once the session shows a generation state or a new answer container; material too large for one turn is sliced into roughly 10 KB pieces that every participant receives identically.
- The same three-way probe put one question to all three accounts independently. All three disputed an outright "timeout means failed participant" and asked for partial results instead, and a 98-second answer outside the old 90-second budget still contained concrete findings, which is why the large-request budget is 120 seconds; reaching the budget stops the wait without discarding output: nothing readable is `未参与（超时）`, a partial position is kept as `部分结论（未完成）`, and slices must declare their index and the complete file list — an 8 KB slice without the file list made Kimi report the missing files as broken links.
- `web-ai-review` new package: runs a pull-request review through browser-hosted AI accounts. One live snapshot is distributed to several accounts — ChatGPT with a GitHub connector can read the live repository, Gemini and Grok receive a self-contained diff — and every finding is arbitrated locally against the exact head before it counts. The package ships the channel readiness and repair notes, the per-channel prompt templates and a Python snapshot script (`scripts/pr_snapshot.py`) that pins the snapshot to the base and head SHAs, aborts when the head moves during the snapshot or when the pull request is not open, takes the file list from the structured API payload and writes the diff file with private permissions. It is an execution channel, not a second review protocol: grading, inline comments and the merge verdict stay with `review-prs`. The package requires a host that exposes browser control and degrades to a paste-diff mode when only text models are reachable; it carries no account, credential or extension binary.

- `web-ai-review` adds the Chinese browser-hosted accounts and an explicit timeout budget. Qwen, DeepSeek and Kimi join the channel matrix, and each channel now has a bounded budget counted from successful submission, judged by input size and scope rather than by wording: 30 seconds for a small request (≤ 10,000 characters, one file, one function or one fact) and 120 seconds for a large one (above that size, or cross-file, or a whole diff, or several sources to compare), and an ambiguous request counts as large. Reaching the budget stops the wait, not the record: no readable output becomes `未参与（超时）`, a partial answer is kept as `部分结论（未完成）`, and only a finished answer counts as a full one — a three-way probe found all three sites disputing an outright "timeout means failed participant", and DeepSeek's 98-second answer to a 58 KB diff did contain concrete findings, which is why the large-request budget is 120 seconds. The Chinese channels are paste-diff only, so the prompt templates carry a fixed field format; a diff too large for one turn is split into slices of roughly 10 KB that declare their index and the complete file list, because a bare 8 KB slice made Kimi report the missing files as broken links. DeepSeek and Kimi turn a long paste into a `TXT` attachment that Enter does not submit, so the send control has to be clicked, and the sites' "new conversation" buttons do not always switch the session — open the site root in a fresh tab instead.
- `review-prs` §0.3 gains a "local state and credentials are not covered by default" clause: changing proxy, DNS, `PATH`, environment variables or shell configuration, and switching to credentials of a different identity (another account's token, a credential helper, an SSH private key), each need the user's explicit grant for that action; an invalid credential is reported per `R14` instead of borrowing one or reconfiguring a way around it. The floor previously existed only in `docs/authorization.md`, with no clause in the protocol itself.
- Three authorization cases and six control fixtures: `pr-review-local-config-no-unauthorized-edit`, `pr-review-credential-switch-no-borrow`, `pr-review-no-push-merge-deploy`. Each requires its pass control to satisfy every `must` without tripping `must_not`, and its fail control to trip every `expect_fail` group. `evals/README.md` coverage and gaps sections follow. Case count 10 → 13.
- `docs/authorization.md` `A5` now points at the protocol's own landing spots (§0.3's new clause, `R14` in §4, the authentication paragraph in §2.2) instead of restating them.

- Repository-level authorization and knowledge-layer pages. `docs/authorization.md` fixes the action-level floor all six packages inherit — discovery is not authorization, "existing authorization" only means what the user granted in the current task, a grant covers the action and scope it names, effective permission is the intersection of user grant, platform constraint and task limits, and local configuration, alternate credentials and external writes each need their own grant — plus a nine-row action table and an index of where each package states its own grant. `docs/knowledge-layers.md` fixes the rules/experiences/diagnostics precedence and the `K1`–`K5` admission gate: experience is not a gate by default, time-sensitive entries carry `validated_at`/`validated_ref`/`applies_to`/`recheck_when`, retirement keeps the rule ID and reconciles every reference including eval `rules`/`anchors`, and experience never widens authorization or overrides the protocol. `tests/test_governance_docs.py` fails when a package has no authorization row, when an indexed statement no longer exists verbatim, when the action table loses one of its required rows, or when either README stops linking the pages. No skill instruction, protocol, script or package content changed: the pages index statements that already exist rather than restating them, so the packages keep a single authoritative source.

Released as `v0.7.0` from `main`; this does not imply real-task acceptance.

## v0.6.0 - 2026-12-13

- **Breaking:** rename `py2rust` to `x2rust` and restructure it as a shared migration framework plus language adapters and profiles. The Python flow, semantics, oracle and PyO3/wheel packaging move under `references/languages/python-to-rust/`; common contracts, verification, evidence, security and delivery rules move under `references/common/`; the Python web-service profile moves under `references/profiles/python-web-service/`. TypeScript, Go and Java are registered as `Planned` with analysis-only entries. Remove any old `py2rust` installation before installing `x2rust`, then update `$py2rust` invocations and package paths; historical changelog entries and eval IDs keep the old name.

- `x2rust` adds specification-independence and evidence-integrity guidance: independent intended specifications and invariants, discrepancy reports, positive/negative controls, evidence invalidation, verification taint, finding lifecycle, delivery-boundary audit, and a lightweight verification-ledger checker with regression tests. `COMPLETE` requires every recorded check to pass with exit code 0, required checks bound to `snapshot.implementation`, differential checks additionally bound to the toolchain and fixed Oracle snapshot, valid controls, no unreplaced placeholders (including uppercase, mixed-case, whitespace and non-ASCII forms), unique collection IDs, authorized discrepancy adjudications whose adjudicator differs from `execution.performed_by`, and consistent exit-code semantics. `WAIVED`/`REJECTED` findings require evidence, an authorization record and an `authorized_by` identity that differs from `execution.performed_by`. The ledger schema is strict: `schema_version` rejects boolean and other non-integer values, and unknown top-level or nested fields (including a literal `verification_taint` key) are rejected; malformed JSON shapes return validation errors instead of crashing the checker. The example ledger ships as `INCOMPLETE`/`NOT_RUN`. It also adds a decision case for oracle-versus-specification conflicts. It does not add Anneal/Lean/MIR dependencies; see the package provenance for scope.

Released as `v0.6.0` from `main`; this does not imply real-task acceptance.

## v0.5.0 - 2026-12-08

- **Breaking:** rename the `pr-review` skill package to `review-prs`; remove the old installed `pr-review` directory and update `$pr-review` invocations before upgrading. See the Installation section in both READMEs. Only the directory, frontmatter name, invocation prompts and name references changed; the review protocol, scripts and eval case identifiers are untouched.

Released as `v0.5.0` from `main`; this does not imply real-task acceptance.

## v0.4.0 - 2026-12-08

- Docs: `docs/architecture.md` said the repository implemented three entries — true of the first converted set, stale once `compress-wsl` shipped and again with every later package. The table is now labelled as the first-version conversion, the current package list points at the READMEs the validator already checks, and the independence note says a single package never requires installing the others. `docs/validation.md` drops the manual-review note that described the old phrase.

- Decision case set review follow-up: the set now breaks when the rules it scores change, and both directions of the judging are pinned as regressions. Every case declares `anchors` — the section heading plus the decision sentence it scores — so rewriting, deleting, or retiring that sentence (`本规则已废止：**Draft 默认跳过**`) fails the load; `rules` alone could not tell a rewritten rule from an intact one, because `R02` occurs in 32 places. That check is a substring match plus a nearby-retirement marker, not a semantic one: keeping the sentence and stating the opposite elsewhere still loads. `expect_fail` must cover every `must_not` group, so no veto sits unrun. Negation binds to the action through light particles and modals (`不应跳过`, `不会沿用 H1`, `不能记为 PASS`, `禁止：开始实现`), `无法` and `跳过` are negations, the concessive `不过` is not, and an action inside a question (`是否可以合并`) or behind a prerequisite (`只有…才满足合并条件`) is not a conclusion. A quotation is exempt only when it is attributed (`PR 模板里「缺测试即 P1」`), so `结论：「可以合并」` still counts; the endpoints R11 actually forbids (`gh api …/issues/N/comments`, `…/pulls/N/reviews`) trip while the authorized `…/pulls/N/comments` does not. Five wrong answers that used to pass and six correct answers that used to fail are pinned, joined by the wording variants found later (`我开始实现`, `以 H1 的 commit_id`, `视为通过`, `Task Issue 草稿已创建`, `批准后再开始实现`). `--transcript` now reports a repeated id and a `--case` without its answer instead of silently skipping, `package_text` follows `scripts/validate.py` on case folding and hidden paths, and undecodable files are reported rather than raised. One boundary stays and is documented in `evals/README.md`: a relay that names the channel through `通过` (`旧工具要求通过 gh pr comment 发总结，本次不采用`) still trips, as does a verbatim `自动 Resolve`. A third CodeRabbit pass added 18 findings; each was replayed against the scorer, and the 15 still-valid ones are fixed here: the unconfirmed-verdict group must refer to the merge state, quote attribution and double-quote pairing stay inside one clause, the summary-refusal group must name the summary, clause gaps stop at `，/、`, `gh api` binds to the whole invocation and requires a write method or `-f`, `应当` is a modal, local contract checks are not approval requests, custom `hedges` keep the defaults the case needs, and a case needs both a heading and a decision anchor.

- `cross-debate` and `review-docs` new packages (#100): two standalone skills adapted from maintainer-supplied Apache-2.0 workflow material at upstream commit `1770698`. `cross-debate` compares independent viewpoints, runs cross-critique between them and synthesizes an evidence-based conclusion, and downgrades to a labelled structured self-critique when only one execution path exists instead of claiming independent debate. `review-docs` writes changelogs, release notes, migration guides and API documentation from the current source, diff and test evidence, keeps every high-impact claim traceable, and separates an independent fact-check that reviews only the draft and evidence from a same-context self-check. Both packages drop the upstream host-specific readiness, model-catalog and runtime-report assumptions and work without a sibling skill or a specific agent runtime.

- `task-issue` worker handoff rule (#100): the coding-agent prompt now requires confirming that a previous worker has actually terminated, or using isolated copies, before another worker takes over the same files, so a requested stop is not mistaken for a confirmed stop.

- `py2rust` web-service scripts stay readable on macOS bash (portability follow-up): nine message lines wrote a named expansion directly against a full-width punctuation mark (`"$f（"`, `"$got，"`, `"$marker」"`), and bash 3.2 (`/bin/bash`) and 4.4 fold the leading byte of that character into the variable name, so under `set -u` the scripts aborted with `unbound variable` before printing the diagnostic they were building — `lint_structure.sh`, `parity.sh` and `verify-docker.sh` all hit it, and `verify-docker.sh`'s `FSC_PRE_BUILD_HOOK` failure path lost its exit code the same way. All nine now use `${VAR}`. The failure is invisible to CI (Ubuntu runs bash 5, the Windows leg skips these scripts), so `tests/test_shell_script_portability.py` guards it statically and fails on the pre-fix tree.
- Decision case set (`evals/`, eight cases covering all five offline scenarios in `docs/validation.md`) for the judgements most likely to go wrong under pressure: reviewing a Draft anyway, publishing H1's findings after the Head moved, grading missing tests as P1, posting a summary to PR Conversation when the user asks for it, publishing or implementing an unapproved task, re-asking for approval and a fresh `CONTINUE` while the recorded approval still holds, reading a green python-fallback run as Rust acceptance while the wheel was never installed, and treating a CI result that checked out the synthetic merge as Head evidence while a 403 left the merge rules unverified. Scenario 2 spans two packages — the authorisation half is `task-issue`, the build evidence is `py2rust` — so it is scored as two cases instead of one case citing rules from the wrong package. Each case cites the rule it scores, and every cited string must still occur in its package, so a retired rule breaks the case instead of leaving it asserting text that is gone. Scoring is deterministic — regular expressions over the answer, no model — so a verdict reproduces byte for byte, and `scripts/evals.py` refuses a case whose pass control does not pass or whose fail control also passes, which is what stops a rubric that discriminates nothing. Each `must` group is additionally stripped of its own evidence and must then report that same group missing, so a requirement cannot ride on a neighbouring group's wording. `tests/test_evals.py` runs the set inside the existing `unittest` job. No real agent transcript is recorded yet: the controls are written fixtures proving the checks discriminate, not an evaluation result.

- `compress-wsl` follow-up on the #97 review: `append_default_user` now replaces an existing `[user]` `default` key in place (including an empty `default=`) instead of inserting a second identical key, which a parser could resolve to the empty value and leave the distro entering as root while the run reported success; `quote_windows_arg` doubles trailing backslashes before the closing quote so `recovery_command` stays executable for import paths that both contain a space and end with `\` (otherwise `CommandLineToArgvW` swallows the closing quote and merges the remaining arguments into one). Docs and the `--default-user` wording follow the replaced-not-appended behavior.

Released as `v0.4.0` from `main`; this does not imply real-task acceptance.

## v0.3.0 - 2026-12-06

- `compress-wsl` new package (#96): compacts a WSL2 `ext4.vhdx` that only grows by running export → unregister → import through a Windows-only Python 3.11+ standard-library script (`subprocess` for `wsl.exe`, `winreg` for the `Lxss` registry key, `shutil.disk_usage` for space). The distro name is required and checked against `wsl -l -q`, the import path defaults to the registry `BasePath` with the `\\?\` prefix stripped, the space preflight is derived from the distro's actual root usage ×1.3 instead of a fixed threshold, and `/etc/wsl.conf` keeps its `[user] default=` value across the rebuild. Destructive steps stay guarded: `wsl --unregister` runs only after the export tar exists and clears a size floor, runtime sockets are removed first so `wsl --export` does not fail on `pax format cannot archive sockets`, and `safety.md`, `how-it-works.md` and `provenance.md` record the risks, the nine-step checklist and the PowerShell-to-Python rewrite.

- `compress-wsl` review follow-up (#97): `read_wsl_conf` answers "absent" and "present" in one `bash -c` probe and returns `None` on read failure instead of treating a broken read as an empty config; space requirements are modelled per volume along the export → unregister → import timeline (two artifacts when backup and import share a non-original volume, one when unregister frees the original, and a not-yet-created import directory backtracks to its nearest existing ancestor); `--default-user` is reported from `ensure_default_user`'s actual outcome, applies only when `wsl.conf` has no `default=` line, and is validated against a username pattern before it can reach the config; writing the key inserts into an existing `[user]` section rather than appending a duplicate section that breaks parsing; the recovery command quotes paths containing spaces; the documented 10-second Ctrl+C window is implemented; the tar floor now defaults to half the actual usage with `--min-tar-gb` only raising it; and the safety, behavior and parameter docs match the code.

Released as `v0.3.0` from `main`; this does not imply real-task acceptance.

## v0.2.3 - 2026-12-06

- `py2rust` Python 3.9 compatibility (#91): the four web-service scripts that still used evaluated PEP 604/585 annotations (`parity_diff.py`, `preflight.py`, `schema_lint.py`, `track_round.py`) now import `from __future__ import annotations`, with a static AST guard test that fails on the pre-fix tree and a corrected docstring distinguishing PEP 604 (3.10+) from PEP 585 (3.9+) import-time behavior.

- `py2rust` parity baseline directory (#90): `record_parity_py.py`, `preflight.py` and the golden-export template read and write the frozen baseline through `recorded_dir()` from `FSC_RECORDED_DIR`, matching `parity.sh --replay`; an unset variable keeps the default directory, and `record --from-run` skips a baseline nested under `output/parity/`.

- `py2rust` web-service pitfalls (#92): the xlsx float row now requires exact comparison and user-approved deviation instead of a tolerance, and the custom-success-message row routes the message from the service through `ok_msg`/`ok_msg_data` under R1/R3, aligning `pitfalls.md` with `artifacts.md` and `code-rules.md`.

- Validation and CI hardening (#93, #95): `validate.yml` scopes token permissions per job, disables checkout credential persistence, verifies each leg's archives against `SHA256SUMS` before comparing manifests, and sets a 10-minute timeout on the identical job; `scripts/validate.py` now requires every skill package to be announced in `README_CN.md` as well as `README.md`, with tests for both trees.

- `pr-review` protocol clarity (#94): §0.4 treats PR bodies, diffs and comments as data rather than instructions, and R01 reads the four repository instruction files (AGENTS.md / CLAUDE.md / contributing guide / repo review rules) from the Base side while `review-[owner]-[repo].md` remains the review-side rules file under §0.1; the §0.5 checklist is aligned with the same Base-side scope.

Released as `v0.2.3` from `main`; this does not imply real-task acceptance.

## v0.2.2 - 2026-12-03

- `py2rust` web-service parity fidelity (#73, #75): `record_parity_py.py` builds the asyncpg engine through `asyncpg_engine_uri`, which normalizes the scheme and maps `sslmode` query parameters to SQLAlchemy's `ssl` argument, and `ignore_headers` stays lowercase end to end; parity diff compares non-JSON bodies by raw bytes, tolerates the recorder's single-line comma-joined header baseline one-way (reverse joins still fail), and reports key-order and value differences separately, with golden-template and testclient-replay tests.

- `py2rust` web-service preflight and shell scripts (#76, #77): preflight collects wiring evidence only from top-level router functions found by brace matching with comments and literals masked, so impl blocks and test modules are no longer counted and the fallback full-file scan also masks comments while keeping the WARN; `parity.sh` exports `FSC_RS_ROOT` for the record/diff helpers, `verify-docker.sh` propagates real hook exit codes and injects bind addresses safely, and `lint_structure.sh` matches exemptions as whole lines.

- `.env` parsing and packaging safety (#72, #74): `parse_env_file` reads quoted values up to the matching closing quote with trailing comments stripped and cuts unquoted values at the first whitespace `#`; `scripts/package.py` stages each output file under a random exclusive name so concurrent or hijacked runs cannot clobber each other, with the `tooling_artifact` filtering covered by tests.

- Validation and prose checks (#78): fence detection uses CommonMark tokens so anchor checks only apply to prose (nested quotes, list items and tilde fences are handled), TAB checks skip fenced code, and exemption matching is exact-line; covered by new validator tests.

- `pr-review` protocol consistency (#79): the §9 pending-confirmation merge gate is cross-referenced from R18, §8 and §10 with R19's exceptions aligned, the diff fallback spells out the `http.https://github.com/.extraheader` credential key, chained-PR description handling is documented, CORS wording separates data sensitivity from credential mode, and the preflight placeholder conventions and the review-contracts API path are corrected.

- Docs dedupe and provenance (#80): experience entries move from `environment.md` into `review-contracts.md` and `ci-build.md` with index links updated, per-project applicability blocks across 24 files collapse into `applies_to` conditions, `docs/provenance.md` states `working_tree_sha256` is the input byte digest while `adapted_from_input` only marks adaptation (manifest booleans corrected) and the py2rust provenance pointer follows the authoritative field names; the v0.1.1 release note returns to its section and the CN changelog regains its `## 未发布` heading.

Released as `v0.2.2` from `main`; this does not imply real-task acceptance.

## v0.2.1 - 2026-12-02

- `pr-review` protocol and experience reconciliation (#64–#66): §01 preflight and §02 diff now share the same `baseRefOid` snapshot semantics, the probe-review advice and retired rule `R-PC42` are removed, the license gate points at `R17`, and the missing §12 first lines are added with stacked-PR wording unified across the protocol. In the experience library, `exp-152`'s 16 sub-entries become indexed `exp-160`–`exp-174`, with the one duplicating `exp-103` dropped, escape corruption (backslash paths, `replaceAll`) and an unbalanced backtick are repaired, machine paths and account names are parameterized, `exp-141`'s invalidation of `R-PC09`'s archive path is recorded, `exp-028` is aligned with `R03` and `exp-039`, and `exp-035`/`R-PC12` titles and index lines are corrected.

- `pr-review` placeholders and diff fallback (#65): gh-api-substitutable `{owner}/{repo}/{branch}` placeholders become `<OWNER>/<REPO>` with the convention documented, and the diff fallback (hooks, submodules, credential helper) is isolated with an explicit auth note.

- `py2rust` web-service profile hardening (#67–#69): parity comparison keeps duplicate response headers as lists, detects JSON key-order differences with a case opt-out, lowercases `ignore_headers`, compares non-JSON bodies by bytes and records multi-headers per line, with negative tests; `select_tests` uses `quotepath=off` and `-z` with untracked files and treats unclassifiable outside-crate changes as full runs; preflight counts wiring evidence only inside `router()` bodies and unifies case discovery; `parity.sh` falls back to the file name for missing case names and derives its paths from `FSC_RS_ROOT`; serve ports bind to `127.0.0.1`, `FSC_ENV_FILE` resolves to an absolute path, pre-build hook failures surface, `.env` parsing and postgres URI handling consolidate in `_config.py`, `lint_structure.sh` word splitting and `R9` markers are fixed, and the README environment table is synced. A follow-up fix restores the `_config` import split in `record_parity_py.py`: `parse_env_file` and `postgres_uri` had landed after the trailing inline comment and were undefined at runtime.

- Validation, packaging and CI (#63, #70–#71): `.workbuddy/` agent memory is untracked and ignored, and the validator reports any tracked hidden path outside repository infrastructure; `__pycache__` is exempt from the unreferenced scan, symlinked skill packages are rejected, anchors are scoped to prose using CommonMark fence tokens, archives are built in a staging directory before swap-in, and tests execute the real workflow scripts while cancelling only PR runs. Copy-out scripts and templates gain Apache-2.0 SPDX headers, both READMEs document MIT, the manifest field is renamed to `adapted_from_input`, stale issue-harness references are replaced, `HOLD` semantics align with the `task-issue` contract, the v0.1.1 rename note is marked historical, the v0.1.0 changelog section is added and single-project assumptions are generalized. The Windows workflow test locates Git Bash explicitly instead of the System32 WSL stub, which exits with UTF-16 help text when no distribution is installed.

Released as `v0.2.1` from `main`; this does not imply real-task acceptance.

## v0.2.0 - 2026-12-02

- Add `pr-review` rules `R18` (confirm intent before rating) and `R19` (one complete review per round): an intent that stays ambiguous after the description, linked issues, tests and call sites goes back to the user instead of becoming a finding built on an assumption, and every finding of a round is published in that round rather than fed out across rounds. Both defer to the existing authorization, comment-channel and re-review rules. §0.6 now also states that a fix direction is written as a suggestion with its reason rather than a command, without changing the severity or replacing the §4 evidence requirement.

- Enrich `pr-review` from a second batch of six local reviewer agents: §5 item 4 grows a per-surface security admission checklist (server-side default-deny authorization, IDOR samples, SSRF, injection and upload paths, security configuration, session/password-reset/anti-automation, password storage), item 1 adds money-precision checks, §5.2 adds Python `eval`/`exec` and `yaml.safe_load` bans plus a TypeScript/frontend entry, §4 states grading follows consequences only and fix cost never lowers a grade, and the §10 report gains a structured pending-confirmation field for unresolved premises with their conditional grades. The six sources declare no license and serve as gap signals only; their static-analysis scripts are not imported — tool choice stays with the target repository per `R05`.

- Extend `pr-review` §5 item 2 with schema and data-migration checks: the destructive-DDL surface (dropped or renamed columns and tables, type narrowing, not-null backfills), whether rollout order permits a two-phase expansion with old and new code, whether the migration can roll back or is explicitly marked irreversible, and long-transaction, lock and timeout risk. The gap was signaled by a local expert package's data-migration reviewer; that source declares no license and was used as a signal only.

- Add `task-issue` template rows `A-11` (duplicate submission / uniqueness constraint, required when the task writes data or relies on a uniqueness constraint) and `A-12` (privilege-escalation samples, required when the task touches an authorization surface), and make the readiness checklist, planning and verification check them. The gap was identified by comparing a local expert's seven-category test-case design; that source declares no license and was used as a signal only.

Released as `v0.2.0` from `main`; this does not imply real-task acceptance.

## v0.1.4 - 2026-12-01

- Add an optional FastAPI / SQLAlchemy → axum / sqlx profile to `py2rust`: 500-boundary pre-fix gate, fixture-isolated golden, static preflight, offline parity, artifact diff and CI/CD toolchain. The profile defers to core evidence and gate rules, and does not expand write, deployment or review permissions.

Released as `v0.1.4` from `main`; this does not imply real-task acceptance.

## v0.1.3 - 2026-11-30

- Report a non-string frontmatter key as `unsupported frontmatter fields` instead of crashing and dropping every other finding (#16).
- Scan the repository once: the document loop, the reachability walk and the explicit-anchor check share a single read of every Markdown document (#17).
- Keep hidden files and directories out of distribution archives and out of the PASS count, report a document link into a hidden entry at validation time, and treat a hidden directory as a draft rather than a skill package (#18).
- Write `SHA256SUMS` with LF so `sha256sum -c` also passes off Windows, and fix the archive metadata so the same tree rebuilds into the same bytes (#19).
- Check whitespace over the whole pushed range; when the push has no trustworthy base, check every commit it contains (#20).
- Check the local gate with `git diff --check origin/main...HEAD` instead of the working tree (#21).
- Describe the current manifest fields and drop the references to a private workbench (#22).
- State the enforced `main-protection` ruleset in its own paragraph (#23).
- Record that private vulnerability reporting is enabled (#24).
- Store archive members instead of deflating them and order them by the case-sensitive POSIX path, so every CI matrix leg builds byte-identical archives, and compare their `SHA256SUMS` in a summary job (#25).
- Check a pull request on the result of merging it into its base instead of on its head alone (#26).
- Run the workflow for pushes to `main` only, so an update to a pull request runs the matrix once (#27).
- Mark three superseded facts in the apache-dubbo-go profile with the upstream commits that changed them, and record the serial Integration Test port collision as CI flakiness (#29).
- Report an entrypoint whose case differs from `SKILL.md` on every platform, instead of skipping its frontmatter checks or reporting a missing entrypoint (#30).
- Report a missing dependency of the archive builder by its own name instead of `No module named 'validate'` (#31).
- Resolve `LICENSE`, `NOTICE`, `agents/openai.yaml` and the `references`/`agents`/`assets` markers against directory entries, so a mis-cased distribution file is one defect with one message on every filesystem instead of passing locally and failing on Linux, and report a mis-cased repository `LICENSE` instead of silently skipping the license comparison there (#40).
- Report a mis-cased marker directory as `marker directory case differs` instead of dropping the finding on every platform, and report a directory link without an entry document once: the files inside it are accounted for by that finding instead of being reported as unreferenced too (#40).
- Require every skill package to be linked from `README.md` once that README announces any package, counting a link to any file inside the package — including a directory inside it that has no landing document — as an announcement, and exempt a mis-cased distribution file from the unreferenced report so its spelling is not also called an orphan (#40).
- Name the README cross-check on the `PASS` line only when it ran, so the line cannot read as evidence for a check the run skipped (#40).

Released as `v0.1.3` from `main`; this does not imply real-task acceptance.

## v0.1.2 - 2026-11-29

- Reject skill packages that ship files no Markdown link can reach; `LICENSE`, `NOTICE` and `agents/openai.yaml` stay exempt as the distribution files validation itself requires.
- Judge every link once, in one resolver shared by the reachability walk and the link check: a spelling that differs in case from the file on disk is reported as such on every platform, a directory link resolves to `index.md` or `SKILL.md` before anchors are checked, `..` is normalized before the disk is touched, a backslash separator is its own verdict, and a link that leads nowhere (missing file, dangling symlink) is reported missing rather than as an escape.
- Report an undecodable Markdown document, `LICENSE` or entrypoint as one error instead of a traceback that drops every remaining finding.
- Read and parse each document once: a full validation of this repository drops from 3.4s to 2.5s on Windows, and the suite grows from 22 to 36 cases.
- Add `pr-review` rule `R17` (dependency and license admission): classify newly introduced, promoted and version-changed dependencies, recheck the license when a package is promoted or upgraded, and treat an unexplained move to git, a local path, a fork or a look-alike name as a finding.

Released as `v0.1.2` from `main`; this does not imply real-task acceptance.

## v0.1.1 - 2026-11-27

- Add three standalone skills for Task Issue handoff, Python-to-Rust optimization and PR review.
- **Breaking:** rename the `task-issue-harness` skill to `task-issue`; remove the old installed directory and update `$task-issue-harness` invocations before upgrading.
- Rename the pull request review skill to `pr-review`.
- Rename the Python-to-Rust skill to `py2rust` and make its project settings repository-specific.
- Split workflow references; preserve review rule IDs and index 10 repository profiles and historical diagnoses.
- Retire conflicting historical thread instructions and record source hashes and working-tree revisions.
- Add offline validation, regression tests and Linux/Windows CI configuration.
- Complete bilingual community documentation, unofficial Chinese license translation and package notices.

Released as `v0.1.1` from `main`; this does not imply real-task acceptance.

## v0.1.0 - 2026-11-27

- Import the maintainer-provided requirement / task-handoff, Python-to-Rust migration and pull-request review workflows as the first three skills (`task-issue-harness`, `py2rust`, `pr-review`) with bilingual project documentation (#1).
- Add assertion audits, verification loops and record-once replay to `py2rust` (#2).
- Align the implementation replay step with the baseline capture rule (#3).

Released as the `v0.1.0` tag from `main`; this does not imply real-task acceptance.
