# Decisions

## ADR-133 · Batch 6 parallel delivery: Captain Briefing, Crew Handoff, DeskDive Pilot Harness & cumulative 18/18 wave record (#473–#475, #479)

Accepted 2026-12-29. DeskDive pilot (#476, `6261980`), Captain Briefing (#477, `cce4fb7`) and Crew Handoff (#478, `511bb19`) merged in 21 seconds with `OVERLAP_ANY=False` and zero rebases. All 18 parallel feature PRs across six waves merged conflict-free. Following ADR-132, we preferred Codex over Cursor and observed 0.0 pts of Cursor spend.

Track D routes `briefing`, `handoff` and `deskdive-pilot` directly to their isolated Python CLIs before profile expansion. Preserve their exit codes so callers can distinguish invalid input from a valid score that recommends a hold. Never automatically read Handy’s `history.db` or `recordings/`. Dictation requires an explicit export or stdin. Handoff verification grants no authority. DeskDive installation and OS permission grants remain manual. #393 remains paused.

The [plan](docs/plans/northstar-2027-batch-6/IMPLEMENTATION_PLAN.md) records rollback points `rollback/pre-batch6-closeout` at `511bb19` and `rollback/pre-northstar-2027-batch-6` at `c139e9d`.

## ADR-132 · Batch 5 parallel delivery: Shared Memory MCP, Model Registry, DeskDive boundary & Codex routing preference (#465–#467, #471)

Accepted 2026-12-29. Under ADR-127, the Model Experiment Registry ([#468](https://github.com/loganware05/captains-compass-cursor/pull/468), `f2f534a`), DeskDive v0.5.2 adapter ([#469](https://github.com/loganware05/captains-compass-cursor/pull/469), `c6ea945`) and Shared Memory MCP with Obsidian mirror ([#470](https://github.com/loganware05/captains-compass-cursor/pull/470), `04fc0c8`) merged in 22 seconds with `OVERLAP_ANY=False` and zero rebases.

- **Local memory.** Reject OpenMausBot as a runtime dependency. Use it only as a pattern reference for bounded MCP tools, secret handling and non-authoritative memory. Obsidian export is one-way and defaults to a dry run.
- **Routing.** The Captain prefers `codex` / `gpt-6.3-astra` over `cursor` / `claude-opus-5-6` for coding and heavy work to conserve Cursor’s monthly pool while Codex weekly capacity remains comfortably above the 22% early-stop reserve. The [plan](docs/plans/northstar-2027-batch-5/IMPLEMENTATION_PLAN.md) records passive quota observations. Model comparisons remain advisory with no automatic promotion or provider substitution.
- **Integration.** DeskDive defaults to guide mode, zero spend and password-manager protection. Track D (#471) exposes `memory-mcp`, `models` and `deskdive` before profile expansion. The cognitive parser now recognizes colon, middle-dot and dash separators, restoring recent ADRs to `brain context` and `northstar_memory_brief` queries.

Rollback checkpoints are `rollback/pre-batch5-closeout` @ `04fc0c8` for Track D and `rollback/pre-northstar-2027-batch-5` @ `5095d74` for the batch.

## ADR-131 · Post-`v1.103.0` sandbox rollout, worktree installer hardening, and dual-gated M5 live dispatch (sandbox #64, #458, #460, #461)

Accepted 2026-12-29. Record three verified post-`v1.103.0` merges and close out issue #461 with docs and evidence only (zero product code changes):

1. **Sandbox `v1.103.0` rollout (`loganware05/captain-compass-sandbox#63` / [PR #64](https://github.com/loganware05/captain-compass-sandbox/pull/64), `334051d`, `2026-12-29T00:19:31Z`):** Upgraded the sandbox repo from `1.71.1 → 1.103.0` while preserving memory docs and `craft-tokens-design-system` (`54` Skills total). Verified K2 hook enforcement (`NOT APPROVED` and `APPROVED+PAUSED` denied, `APPROVED` allowed), sandbox `build`, `lint` (0 warnings), `vitest` (37/37 passed), and a real M7 calibration ledger entry (dry-run → `--apply`).
2. **Worktree-safe installer/uninstaller (#457 / [PR #458](https://github.com/loganware05/captains-compass-cursor/pull/458), `d5e532e`, `2026-12-29T00:31:10Z`):** Resolve targets using `pwd -P` + `git -C "$TARGET" rev-parse --show-toplevel` in `scripts/install.sh` and `scripts/uninstall.sh` so valid Git worktrees are accepted while fake `.git` files and subdirectories are rejected. Expanded `tests/run.sh` from `140 → 150`.
3. **Dual-gated M5 supervised live dispatch (#459 / [PR #460](https://github.com/loganware05/captains-compass-cursor/pull/460), `be0a5c1`, `2026-12-29T00:42:29Z`):** Added isolated `orchestrator/execution/live_dispatch.py` enforcing five fail-closed gates: dual environment opt-in (`COMPASS_T3_EXEC_LIVE=1` and `COMPASS_M5_LIVE_DISPATCH_ENABLED=1`), exact `confirm_live is True`, K1 plan approval plus optional detached HMAC attestation, a pre-dispatch verified receipt, and sanitized error reporting. Existing offline `t3_bridge.py` behavior remains unchanged; no client is constructed by the dispatcher.

Rollback tags: `rollback/pre-post-v1-103-closeout` @ `be0a5c1` (closeout), `rollback/pre-m5-supervised-live-dispatch` @ `d5e532e` (#460), `rollback/pre-fix-457-worktree-install` @ `271982c` (#458).

## ADR-130 · Batch 4 parallel delivery, Rattle pattern harvest, honest formal boundary, and HMAC attestation (`northstar-2027-batch-4`, #447–#449, #453)

Accepted 2026-12-25. Execute Batch 4 under the ADR-127 disjoint-track pattern (`OVERLAP_ANY=False`, zero rebases): PRs [#450](https://github.com/loganware05/captains-compass-cursor/pull/450) (`ab489fc`, M2 K1 Attestation), [#451](https://github.com/loganware05/captains-compass-cursor/pull/451) (`056e1bb`, M7 Calibration Writer), and [#452](https://github.com/loganware05/captains-compass-cursor/pull/452) (`8f6624f`, Formal Contracts & Bend Proof Skill) merged conflict-free (`2026-12-25T07:20:33Z`–`07:26:23Z`). Across Batches 1–4, **12/12 parallel feature PRs** merged conflict-free with `OVERLAP_ANY=False` and zero rebases across 4 closeout PRs (#429, #438, #445, #453).

Key decisions:
1. **Rattle pattern harvest (without adopting Rattle):** Borrow the contract-first, Skill-assisted proof loop pattern via the new `bend-formal-verification` Skill (`f3c1c52` registered it in `SKILL_SLUGS`, sidecar `capability.yaml`, and updated `test_registry.py` `52 -> 53`; **53 Skills** total) without adding Rattle as a runtime dependency.
2. **Honest `lean_proved: false` boundary:** Pure-Python exhaustive contract checkers (`orchestrator/formal/contracts.py`, 248 finite-table checks across runtime transitions, Kernel K1 authority, and DomainPack invariants) always report `lean_proved: false` and `authority_mutation: false`. They complement, and do not masquerade as, formal Bend/Lean proofs.
3. **HMAC trust boundary (`replaces_git_signing: false`):** Offline detached HMAC-SHA256 attestations (`orchestrator/kernel/attestation.py`) prove possession of a shared local key loaded strictly via `--key-env ENV_NAME` (never argv). They always report `replaces_git_signing: false` and `authority_mutation: false`, and do not replace Git commit GPG/SSH signing or external PKI.
4. **Dry-run-first calibration writer:** `orchestrator/calibration/writer.py` defaults to dry-run (`dry_run: true`, `written: false`, no file/dir creation) and requires explicit `--apply` for symlink-safe, fsynced atomic ledger updates.
5. **CLI wiring (Track D, #453):** Add thin, profile-bypassing `scripts/northstar` dispatchers for `formal contracts`, `calibrate append`, and `kernel verify-attestation` while preserving `formal check`/`lock` and `calibrate report` and failing closed with exit `2` on unknown subcommands.

Rollback tags: `rollback/pre-northstar-2027-batch-4` @ `64ec80d` (batch), `rollback/pre-batch4-closeout` @ `8f6624f` (Track D closeout).

## ADR-129 · Batch 3 parallel delivery, factual Batch 1–3 calibration fixture, and read-only CLI expansion (`northstar-2027-batch-3`, #439–#441, #445)

Accepted 2026-12-25. Execute Batch 3 under the ADR-127 disjoint-track pattern (`OVERLAP_ANY=False`, zero rebases): PRs [#442](https://github.com/loganware05/captains-compass-cursor/pull/442) (`45e1bfb`, M8 Domain Manifest), [#443](https://github.com/loganware05/captains-compass-cursor/pull/443) (`f0f0b8e`, M5 Dispatch Receipts), and [#444](https://github.com/loganware05/captains-compass-cursor/pull/444) (`c8970e8`, M4 Mission Control) merged conflict-free within ~23 seconds (`2026-12-25T06:45:59Z`–`06:46:22Z`). Across Batches 1–3, **9/9 parallel feature PRs** merged conflict-free with `OVERLAP_ANY=False` and zero rebases across all 3 waves (closeouts: #429, #438, #445). Track D (#445) adds thin, profile-bypassing, read-only `scripts/northstar` dispatchers (`bridge mission-control`, `exec verify-receipt`, `domain audit`) with fail-closed exit 2 on unknown subcommands, preserving all existing subcommands. It also commits the factual, auditable calibration fixture `tests/fixtures/calibration/northstar-2027-batches.json` recording all 9 merged feature PRs with exact `null` for unmeasured or shared per-PR metrics (only PR #428 carries `quota_pts_delta: 11.5` as the sole Cursor PR in Batch 1, `monthly-other` `78.6%` → `67.1%`; `tests_added` uses exact `def test_` counts from each added test file on `origin/main`). Rollback tags: `rollback/pre-northstar-2027-batch-3` @ `228093c` (batch), `rollback/pre-batch3-closeout` @ `c8970e8` (Track D closeout).

## ADR-128 · Batch 2 parallel delivery, Codex weekly-reset override, and unified read-only CLI (`northstar-2027-batch-2`, #431–#433, #437)

Accepted 2026-12-25. Execute Batch 2 under the ADR-127 disjoint-track pattern (`OVERLAP_ANY=False`, zero rebases): PRs [#434](https://github.com/loganware05/captains-compass-cursor/pull/434) (`3e4a9b0`, M5 T3 Bridge), [#435](https://github.com/loganware05/captains-compass-cursor/pull/435) (`9f4d009`, M8 Domain SDK), and [#436](https://github.com/loganware05/captains-compass-cursor/pull/436) (`7f08f6b`, M7 Outcome Calibration) merged conflict-free within ~33 seconds (`2026-12-25T06:26:06Z`–`06:26:39Z`). The Captain explicitly authorized a one-time Codex weekly-reset override for Track A (`codex` / `gpt-6.3-astra`, `medium`) while keeping Cursor `monthly-other` at **0.0 pts spent** (`66.8%` untouched). Antigravity spent `gemini-5h` 55.7% → 54.4% and `gemini-weekly` 88.9% → 87.8%; Codex cache remained stale at `02:37:58Z` (`primary` 97.0%, `secondary` 47.0%). Track D (#437) adds thin, profile-bypassing, read-only `scripts/northstar` dispatchers (`bridge watch`, `portfolio status`, `calibrate report`, `domain list`) with fail-closed exit 2 on unknown subcommands and fixture-only `disabled_by_default` domain listing. Rollback tags: `rollback/pre-northstar-2027-batch-2` @ `14c2929` (batch), `rollback/pre-batch2-closeout` @ `7f08f6b` (Track D closeout).

## ADR-127 · Disjoint parallel PR batches with deferred closeout (`northstar-2027-batch-1`, #423–#425, #429)

Accepted 2026-12-25. Execute independent milestone PRs in parallel tracks with **zero shared-file edits** inside feature tracks (no edits to `PROGRESS.md`, `DECISIONS.md`, `TESTING.md`, `docs/INDEX.md`, `scripts/northstar`, or root `IMPLEMENTATION_PLAN.md` during parallel implementation) and consolidate all shared doc updates, ADR recording, and full integrated suite validation into a single **deferred closeout PR** (#429). Enforce exact-value Kernel K1 plan headers (`- Status: **APPROVED**` with approval notes on the next line). Apply the host-pressure serialization rule when running heavy validation, and allocate parallel tracks across providers while holding Codex as a single-threaded reserve (0 pts spent during Batch 1). Live measured results: `OVERLAP_ANY=False`; PRs [#426](https://github.com/loganware05/captains-compass-cursor/pull/426) (`95d99a3`), [#427](https://github.com/loganware05/captains-compass-cursor/pull/427) (`9f48607`), and [#428](https://github.com/loganware05/captains-compass-cursor/pull/428) (`6753a93`) all merged conflict-free within 25 seconds (`2026-12-25T06:04:49Z`–`06:05:14Z`) with zero rebases. Quota spend: Antigravity (`gemini-5h` 68.1% → 58.5%, `gemini-weekly` 91.3% → 89.6%), Cursor (`monthly-other` 78.6% → 67.1%), Codex (`weekly` 47.0% untouched). Rollback tags: `rollback/pre-northstar-2027-batch-1` @ `087009d` (batch), `rollback/pre-batch1-closeout` @ `6753a93` (Track D closeout).

## ADR-126 · December 2026 model defaults, 20% Codex reserve, and live codex.json (#411)

Accepted 2026-12-24. Update default routing models to `claude-opus-5-6` (`cursor` / Grok Build), `gemini-helium` (`antigravity`), and `gpt-6.3-astra` (`codex`). Raise Codex weekly protected reserve from 10% to **20%** with a two-point buffer (**22%** early stop). Read `~/.t3/caches/codex.json` (`primary`/`secondary`) under `t3-status` while keeping active refresh (`REFRESH_PROVIDERS` / `scripts/t3-limits-client.py`) scoped strictly to `cursor` and `antigravity`. Report exact conflict source pairs instead of hardcoding `t3+manual`. Rollback `rollback/pre-provider-routing-dec2026` @ `71ee0a7`.

## ADR-125 · Scheduled T3 limits requests (#403)

The Captain authorized short-lived local read-only sessions. Use a 30-second orchestration read scope, limits-only requests and no forced refresh. T3 observations determine freshness. No credential persistence or new pairing.

## ADR-124 · Local provider status monitoring (#401)

Use T3 provider status snapshots for Cursor and Antigravity with explicit freshness and scope checks. Keep ADR-122’s restriction on Cursor account history. No new T3 connections, provider calls or background service.

## ADR-123: Provider quota checks (#399)

Accepted 2026-12-18. Use opt-in, read-only provider recommendations and dated capacity observations. Keep 10% of weekly Codex capacity in reserve with a two-point buffer. A missing reading cannot authorize normal dispatch. T3 and the Captain retain execution authority. See [the runbook](docs/guides/provider-routing.md).

## ADR-122: Local T3 usage snapshot ingest (unversioned after v1.102.0)

- **Status:** Accepted
- **Date:** 2026-12-12
- **Context:** Captain asked NorthStar to recover T3 Code usage. Agent tools have no usage API. Quality reports left tokens and session usage unknown.
- **Decision:**
  1. Add gated `northstar usage snapshot` (`COMPASS_T3_USAGE_ENABLED=1`).
  2. Read T3 summary cache and provider event logs only.
  3. Never read the Cursor account cache; never invent figures.
  4. Treat dollar amounts as T3 estimates.
- **Consequences:** Quality reports can cite snapshot quotes. Rollback `rollback/pre-t3-usage-snapshot` @ `b75b321`.

## ADR-121: Attempts ↔ EER / Experience Coupling (v1.102.0)

- **Status:** Accepted
- **Date:** 2026-12-02
- **Context:** After status/learning/oversight attempt bridges (v1.99–v1.101.1),
  EER reconstruct and experience-routing proposals could not cite SIM attempts.
  Captain approved `attempts-eer-coupling` (#341).
- **Decision:**
  1. Extend EER schema with optional bounded `attempt_refs` (cap 10;
     `auto_apply` const false).
  2. Validate and reconstruct surface those refs (pointer-only `attempts` stage).
  3. Allow optional routing `based_on_attempts[]` as citation-only — never
     changes skill deltas or matcher weight suggestions.
  4. Never flip authority locks; never promote rejected attempts; no production
     XRV / live_deploy in this wave.
  5. Release **v1.102.0**.
- **Consequences:** Auditors can reconstruct SIM↔EER linkage. Rollback
  `rollback/pre-attempts-eer-coupling` @ `dcdc90c`.

## ADR-120: Attempts Status / Oversight Bridge (v1.101.0)

- **Status:** Accepted
- **Date:** 2026-11-29
- **Context:** After C4/C2 attempt bridging (v1.100.0 / #331), Project Overseer
  snapshots and product installs still ignored `.agent/attempts/`. Captain
  approved `attempts-status-oversight` (#334).
- **Decision:**
  1. Extend `project-status-snapshot.schema.json` with bounded `attempt_refs`
     (cap 10; `auto_apply` const false).
  2. Attach refs on snapshot build; surface counts in status memory/compare and
     oversight compose step details.
  3. Installer ensures `.agent/attempts/.gitkeep` for product layouts.
  4. Never flip authority locks; never auto-apply.
  5. Release **v1.101.0**.
- **Consequences:** Overseer and oversight see SIM history. Rollback
  `rollback/pre-attempts-status-oversight` @ `8c5b9a0`.


## ADR-119: Attempts Learning Bridge (v1.100.0)

- **Status:** Accepted
- **Date:** 2026-11-29
- **Context:** After SIM attempt memory shipped (v1.99.0 / #328), Learning Review
  and brain context ignored `.agent/attempts/`. Captain approved
  `attempts-learning-bridge` (#331).
- **Decision:**
  1. Extend `learning-review.schema.json` with `attempt_refs` and citation kind
     `attempt`; cap at 20 most recent by `created_at`.
  2. Optionally include attempt hits in `brain context` via `--include-attempts`
     (requires `COMPASS_BRAIN_ENABLED=1`; attempt reads remain ungated).
  3. Never flip authority locks; never promote rejected attempts (incl. Bitcoin
     intake-card reject fixture).
  4. Release **v1.100.0**.
- **Consequences:** Captains see SIM history beside cycle drafts. Rollback
  `rollback/pre-attempts-learning-bridge` @ `f573abb`.


## ADR-118: SIM Attempt Memory (v1.99.0)

- **Status:** Accepted
- **Date:** 2026-11-29
- **Context:** After Operator/Tuner Bitcoin Phase 1 retained baseline (#325/#326),
  Captain approved `sim-attempt-memory` (#328) to borrow Google SIM’s
  rationale→prediction→outcome pattern without autonomous harness RSI or
  re-promoting the Operator intake card.
- **Decision:**
  1. Ship JSON Schema `sim-attempt.schema.json` with authority locks const false
     (`auto_apply`, `approved_for_execution`, `authority_mutation`).
  2. Store attempts under `.agent/attempts/`; seed Bitcoin Phase 1 reject fixture.
  3. CLI `northstar attempts append|list|show|compare` via `run-attempts.sh`.
  4. Append requires `COMPASS_ATTEMPTS_ENABLED=1`; list/show/compare ungated.
  5. Compare never invents metrics when null.
  6. Release **v1.99.0**.
- **Consequences:** Instruction/routing experiments leave reconstructable attempt
  history. Rollback `rollback/pre-sim-attempt-memory` @ `2dc20ef`.


## ADR-117: PrizePicks Slack suggestions orchestration (v1.96.0)

- **Status:** Accepted
- **Date:** 2026-11-26
- **Context:** Captain approved `prizepicks-slack-suggestions` for research-only Flex
  suggestion DMs with T3 daily 17:00 America/Chicago cadence (#318 / PrizePicksBot #4).
- **Decision:**
  1. Product Slack client lives in PrizePicksBot (`PRIZEPICKS_SLACK_*`); compact cards.
  2. NorthStar owns experience procedure + `schedule_task` ritual only.
  3. Feedback via reaction/reply poll on next run (no Events API in v1).
  4. Do not overload `NORTHSTAR_SLACK_BOT_TOKEN` for picks by default.
  5. Live PrizePicks entry remains DENIED; Slack never approves control plans.
  6. Release **v1.96.0** (control docs/orchestration).
- **Consequences:** Consistent DM delivery without expanding Slack authority.
  Rollback `rollback/pre-prizepicks-slack-suggestions` @ `08c897f`.

## ADR-116: Specialized real local eval (v1.92.0)

- **Status:** Accepted
- **Date:** 2026-11-22
- **Context:** After Bend ADR-110 Accepted (v1.91.0), L0/L1 specialized scoring still
  used tautological gold stubs (`score_stub_student` / `_score_adapter_stub`).
  Captain approved `specialized-real-local-eval` (#305).
- **Decision:**
  1. Ship opt-in local student protocol: `COMPASS_SPECIALIZED_STUDENT` (argv) and/or
     `COMPASS_SPECIALIZED_STUDENT_URL` (HTTPS JSON); injectable transport for tests.
  2. Wire into L0 `baseline` and L1 `evaluate`; always keep hermetic stub rates.
  3. Stub remains CI default; doctor asserts stub mode without student env.
  4. Local mode holds go/no-go when local rate trails retrieval by >0.05.
  5. Defer #237 Level 3 / paid GPU, B4, XRV ops-verified, #278 leftovers.
  6. Release **v1.92.0**.
- **Consequences:** Operators can measure non-stub local student rates without
  coupling CI to a model. Rollback `rollback/pre-specialized-real-local-eval` @ `6d9f8a0`.


## ADR-115: T3 MCP/HTTP live adapter (v1.90.0)

- **Status:** Accepted
- **Date:** 2026-11-22
- **Context:** After audit P0–P5, I2 T3 still had a fail-closed live skeleton
  (`LiveT3ExecutionAdapter` unavailable). Captain approved
  `t3-mcp-live-adapter` (#300) as the next product plan (defer specialized/B4/XRV/Bend).
- **Decision:**
  1. Inject HTTPS JSON transport into live adapter behind dual gates.
  2. Allowlist ops only (capabilities / start→thread / status+collect / cancel);
     map routes to T3 MCP tools; never auto-merge or mutate authority.
  3. CI uses `RecordingTransport` doubles; real HTTPS only with
     `COMPASS_T3_EXEC_LIVE=1` + `COMPASS_T3_API_BASE` + `COMPASS_T3_AUTH_TOKEN`.
  4. Keep fixture path default; plan gate unchanged.
  5. Release **v1.90.0**.
- **Consequences:** Operators can drive plan-bound T3 threads through a live
  bridge when credentials are present. Rollback
  `rollback/pre-t3-mcp-live-adapter` @ `5a76f27`.


## ADR-114: Audit P5 leftover remote closeout (v1.89.2)

- **Status:** Accepted
- **Date:** 2026-11-22
- **Context:** P4 left 4 remotes that failed the ancestor merge check but were
  dual-lands / superseded (`git cherry` showed equivalent patches on `main`).
  Captain approved delete-only (`audit-p5-leftover-remote-closeout` / #297) and
  parking the audit train afterward.
- **Decision:**
  1. Record cherry dossier, then delete the 4 remotes.
  2. Leave only `main` as a remote head.
  3. Release **v1.89.2**; defer T3/B4/specialized/XRV/Bend until a new product plan.
- **Consequences:** Remote hygiene complete for the audit wave. Rollback tag
  `rollback/pre-audit-p5-leftover-remote-closeout` @ `9b65cd9` (cannot undelete
  remotes from the tag alone — see evidence `deleted.txt`).


## ADR-113: Audit P4 remote hygiene (v1.89.1)

- **Status:** Accepted
- **Date:** 2026-11-22
- **Context:** After P0–P3, ~204 remote heads remained and
  `delete_branch_on_merge` was off. Canvas leftover ops item; Captain approved
  hygiene-only (`audit-p4-remote-hygiene` / #294).
- **Decision:**
  1. Dry-run allowlist of tip-ancestors of `main`; delete those remotes only.
  2. Leave unmerged leftovers untouched for Captain review.
  3. Enable `delete_branch_on_merge`.
  4. Archive obsolete P1/P2 awaiting stubs under `docs/plans/archive/`.
  5. Release **v1.89.1**.
- **Consequences:** Remote clutter reduced; future merges auto-delete head
  branches. Rollback tag `rollback/pre-audit-p4-remote-hygiene` @ `28bd0c2`
  (cannot undelete remotes from the tag alone — use evidence lists if recreate needed).


## ADR-112: Audit P3 OpenUI local viewer (v1.89.0)

- **Status:** Accepted
- **Date:** 2026-11-22
- **Context:** After audit P0–P2, OpenUI emitters persisted `.agent/ui/*.openui` but
  operators only had a static v1.74.0 mock (`preview.html`). Canvas P3 also listed
  XRV ops-verified + branch prune; Captain approved viewer-only (`audit-p3-openui-viewer` / #291).
- **Decision:**
  1. Ship `northstar ui preview` generating `.agent/ui/preview.html` from persisted surfaces
     (auto-emit `plan` when empty).
  2. Optional `ui serve` bound to 127.0.0.1/localhost only.
  3. Relabel static mock as `preview.sample.html`; do not treat it as live.
  4. Leave approve/reject gates unchanged; defer T3/B4/specialized/Bend/#278.
  5. Release **v1.89.0**.
- **Consequences:** Operators can inspect real emitted surfaces locally without Node.
  Rollback `rollback/pre-audit-p3-openui-viewer` @ `257a8e7`.


## ADR-111: Audit P2 Sentry window_hours + COMPASS_PROFILE v0 (v1.88.0)

- **Status:** Accepted
- **Date:** 2026-11-21
- **Context:** After audit P0/P1, live Sentry list fetches discarded `window_hours`, and
  operators had ~110 individual `COMPASS_*` gates with no named bundles. Captain approved
  bounded P2 (`audit-p2-sentry-profiles` / #288): Sentry polish + thin additive profiles;
  defer specialized real eval, T3 live, and B4 FIX→SUBMIT.
- **Decision:**
  1. Map `window_hours` into Sentry Issues search as `is:unresolved lastSeen:-{N}h`
     (clamp 1–8760); single-issue id fetch unchanged.
  2. Ship additive `COMPASS_PROFILE=core|integrations` that sets unset gates only;
     never enables live dual-gates; individual flags always win.
  3. Expose `northstar profile list|show|export` and auto-apply when `COMPASS_PROFILE` is set.
  4. Release **v1.88.0**.
- **Consequences:** Live incident windows are query-accurate; operators can opt into a
  small named gate set without rewriting the flag surface. Rollback
  `rollback/pre-audit-p2-sentry-profiles` @ `bb8f334`.


## ADR-110: Bend Policy-Lifecycle Proof Spike (go/no-go)

- **Status:** **Accepted** (conditional-go) — Captain approved plan `bend-adr-110-go` on 2026-11-22;
  amended by `bend-278-leftovers` (2026-11-22) for P4/P5 whole-history, Lean pin, opt-in CI.
- **Date:** 2026-11-18 (amended 2026-11-21 Finding 001/#280; accepted 2026-11-22 with P12;
  leftovers 2026-11-22)
- **Context:** Bend 2 assessment recommended a small opt-in proof experiment on the policy
  lifecycle decision core. Spike `bend-policy-proof-spike` (#278 / #279) shipped
  `ready_for_captain_decision` with recommendation `conditional-go`.
- **Decision:** **Conditional go** — keep the experiment as an opt-in, additive command
  (`COMPASS_BEND_PROOF_ENABLED=1 northstar formal check policy-lifecycle`). Do **not** make Bend a
  required dependency or extend to other targets in this release.
  1. Model + laws through **P12 entry-state** plus **P4′/P5′ whole-history** proved with the
     Lean-checked kernel; Captain owns `LAWS.bend` and `SPEC.bend`.
  2. Conformance is exhaustive (1568 rows) against the *real* Python functions; drift, law-manifest,
     a whole-function AST pin of `promote_policy`, and 23 model + 15 Python-side mutation controls
     reject unpaired change.
  3. **Boundary (still explicit):** evidence gates are booleans, gate order is pinned (not proved),
     P6/P8/P10 are model-internal, the `promote_policy` pin is coarse.
  4. Finding 001: production fix in #280; **P12** closes the formal entry gap.
  5. **Leftovers (v1.93.0):** Lean pin via `COMPASS_LEAN_VERSION` / `COMPASS_LEAN_SHA256` (fail-closed;
     rechecked at exec). Opt-in CI job `bend-law-integrity` when
     `vars.COMPASS_BEND_STRICT_LAWS_CI == '1'` (default CI stays green without Bend).
- **Consequences:** Opt-in formal surface covers per-step and whole-history P4/P5. No authority
  mutation; fixture/default CI stays green without Bend.
- **Evidence:** `.agent/evidence/bend-policy-proof-spike/` · `.agent/evidence/bend-adr-110-go/` ·
  `.agent/evidence/bend-278-leftovers/`.

## ADR-109: Post-Merge Wave Continue (v1.87.0)

- **Status:** Accepted
- **Date:** 2026-11-14
- **Context:** T3 `link_pull_request` settles on merge; `watch_pull_request` does
  not wake on merge. Multi-wave APPROVED plans (e.g. Kalshi multi-PR arcs) needed
  a NorthStar continue path without auto-merge or forging approval.
- **Decision:**
  1. Skill `post-merge-wave-continue` + wave ledger bound to plan_id + APPROVED
     revision.
  2. Merge detect via `schedule_task` interval + `gh` poll (≥60s); webhook optional.
  3. Same-thread unsettle primary; new-thread fallback recorded in ledger.
  4. Auto-continue remaining APPROVED waves with hard stops (budget, scope,
     validation, security, `pause_between_waves`).
  5. CLI `northstar plan waves` / `continue-after-merge`; authority locks false;
     never auto-merge; never forge APPROVED. Release **v1.87.0**.
- **Consequences:** Intermediate PR merges resume the next wave instead of ending
  the arc. Rollback `rollback/pre-post-merge-wave-continue` @ `9e2c0d1`.


## ADR-108: C2 Session Memory Progressive Retrieval (v1.86.0)

- **Status:** Accepted
- **Date:** 2026-11-12
- **Context:** Captain approved `superpowers-c2-session-memory` (#272). C2
  `brain context` lacked session residue; claude-mem progressive index→detail
  is DISCOVERED inspiration only (no plugin install / hosted observer).
- **Decision:**
  1. Dual-gate `COMPASS_BRAIN_ENABLED` + `COMPASS_SESSION_MEMORY_ENABLED`.
  2. Local store `.agent/session-memory/` (gitignored) with schema-validated
     observations; authority consts false.
  3. CLI `northstar brain memory ingest|search|timeline|show` — search returns
     compact index; `show` returns full body by id.
  4. Optional `brain context --include-session-memory` adds
     `session_observation` citations.
  5. Explicit CLI/fixture ingest only; secret-pattern reject; no auto-hooks;
     never rewrite canonical memory docs. Release **v1.86.0**.
- **Consequences:** Operators can persist and retrieve session notes without
  cloud observers. Rollback `rollback/pre-superpowers-c2-session-memory` @
  `151ce6a`.


## ADR-107: Superpowers Process Skills Harvest (v1.86.0)

- **Status:** Accepted
- **Date:** 2026-11-12
- **Context:** Captain approved plan `superpowers-c2-session-memory` (#272)
  after TI review of obra/superpowers. NorthStar needed design-before-plan,
  verification iron law, finish-branch menu, and subagent execution playbook
  without installing third-party plugins.
- **Decision:**
  1. Ship Skills `design-before-plan`, `verification-before-completion`,
     `finishing-a-development-branch`, `subagent-driven-development`
     (NorthStar-authored; Superpowers DISCOVERED inspiration).
  2. Add `/design-feature`; cross-link rules 01/03; keep Captain plan gate.
  3. Subagent Skill is playbook-only and cannot override security/irreversible
     stop rules. Release **v1.86.0** with ADR-108.
- **Consequences:** Agents pause for design on non-trivial work and cannot claim
  green without fresh evidence. Rollback
  `rollback/pre-superpowers-c2-session-memory` @ `151ce6a`.


## ADR-106: XRV W3 Cross-Repo Readiness Portfolio (v1.85.0)

- **Status:** Accepted
- **Date:** 2026-11-11
- **Context:** Captain continued after W2 merge (#265). Assessing TrapHouse
  failed because schemas/imports were tied to the assessed repo root. Pilots
  A/B completed docs/continuity PRs needing EERs.
- **Decision:**
  1. Load readiness/portfolio schemas from `COMPASS_CONTROL_ROOT`.
  2. Add `control|product` profiles; auto-detect when unset.
  3. Ship `northstar assess portfolio` multi-repo summary.
  4. Record TrapHouse #37 and Bitcoin #18 EERs under `.agent/evidence/xrv/`.
  5. Release **v1.85.0**.
- **Consequences:** Pilot portfolio readiness is measurable from the control
  plane. Rollback `rollback/pre-xrv-portfolio-readiness` @ `2016cd5`.


## ADR-105: XRV W2 Eight-Pillar Readiness Assessor (v1.84.0)

- **Status:** Accepted
- **Date:** 2026-11-11
- **Context:** Captain approved `xrv-readiness-assessor` (#263) after W1 merge
  (#262) and pilot reconcile/continuity PRs. Notion/Software Factory roadmap
  requires measurable readiness distinct from NorthStar effectiveness.
- **Decision:**
  1. Ship gated `northstar assess readiness` (`COMPASS_XRV_READINESS_ENABLED`).
  2. Hermetic file/path probes only; missing evidence → unscored, never invented.
  3. Dual sections: repository_readiness (8 pillars) vs northstar_effectiveness.
  4. Authority locks + `scores_invented: false` const in schema.
  5. Release **v1.84.0**.
- **Consequences:** Operators can measure guarded-agent readiness without
  conflating host-repo maturity with NorthStar outcomes. Rollback
  `rollback/pre-xrv-readiness-assessor` @ `cb85c4a`.


## ADR-104: XRV W1 Release Integrity & Experience Evidence Records (v1.83.1)

- **Status:** Accepted
- **Date:** 2026-11-10
- **Context:** Captain approved Cross-Repository Validation program kickoff after
  reviewing the Notion XRV roadmap and ChatGPT outline. I6 (#260) had merged but
  README/PROGRESS/issue state drifted. Pilot handoffs to TrapHouseKitchen and
  bitcoin-data-collector run as separate plan-gated threads.
- **Decision:**
  1. Ship `northstar evidence drift` (ungated hermetic VERSION↔README check) and
     gated `northstar evidence validate` (`COMPASS_XRV_EER_ENABLED`).
  2. Add Experience Evidence Record schema with authority locks const false.
  3. Publish I6 reconstruction fixture under `.agent/evidence/xrv/`.
  4. Document XRV program in `docs/plans/XRV_CROSS_REPOSITORY_VALIDATION.md`.
  5. Release **v1.83.1**. Pilot product edits require their own approved plans.
- **Consequences:** Release drift is CI-detectable; cross-repo cycles share an
  auditable evidence shape without expanding authority. Rollback
  `rollback/pre-xrv-release-integrity` @ `987a49c`.


## ADR-103: I6 Cross-Provider Validation (v1.83.0)

- **Status:** Accepted
- **Date:** 2026-11-08
- **Context:** Captain approved `i6-cross-provider-validation` (#259) after
  I1–I5 shipped on main (through #258 / v1.82.0). Roadmap I6 measures those
  surfaces hermetically.
- **Decision:**
  1. Ship gated `northstar validate integrations` with fail-closed + fixture
     probes for Sentry, T3, Apify, Scrimba Explain, and WorkOS identity.
  2. Persist schema-validated scorecards under
     `.agent/evidence/i6-cross-provider/` with authority locks const false.
  3. No live network in v1.83.0.
  4. Release **v1.83.0**.
- **Consequences:** Integration health is measurable in CI without expanding
  authority. Rollback `rollback/pre-i6-cross-provider-validation` @ `d2e0f37`.


## ADR-102: I5 WorkOS AuthKit Identity / RBAC (v1.82.0)

- **Status:** Accepted
- **Date:** 2026-11-08
- **Context:** Captain approved `i5-workos-identity` (#257) after I4 Scrimba
  (#256 / v1.81.0) with recommended scope (`northstar identity` + fixtures;
  defer live API / JWT verify).
- **Decision:**
  1. Ship gated `northstar identity sync|show|list` (alias `workos`) with
     WorkOS AuthKit-shaped fixture packets.
  2. Persist under `.agent/identity/workos/` with
     `grants_captain_approval: false` / `live_synced: false` and authority locks.
  3. Live WorkOS API remains dual-gated fail-closed skeleton in v1.82.0.
  4. Overseer exposes `identity_refs` + `dev-workos-identity`.
  5. Document that WorkOS roles never replace GitHub Captain approval.
  6. Release **v1.82.0**.
- **Consequences:** Identity/RBAC evidence enters Overseer loops without
  expanding approval authority. Rollback
  `rollback/pre-i5-workos-identity` @ `ca6309d`.


## ADR-101: I4 Scrimba Explain (`northstar explain`) (v1.81.0)

- **Status:** Accepted
- **Date:** 2026-11-08
- **Context:** Captain approved `i4-scrimba-explain` (#255) after I3 Apify
  (#254 / v1.80.0) with recommended scope (fixture CLI + Overseer; defer live
  MCP streaming).
- **Decision:**
  1. Ship gated `northstar explain create|show|list` distinct from
     `status explain`.
  2. Persist schema-validated fixture packets under `.agent/explainers/` with
     `auto_published: false` / `streamed_live: false` and authority locks.
  3. Live Scrimba MCP remains dual-gated fail-closed skeleton in v1.81.0.
  4. Overseer exposes `explainer_refs` + `dev-scrimba-explainers`.
  5. Release **v1.81.0**.
- **Consequences:** Explainer drafts enter evidence/Overseer loops without
  Scrimba publish authority. Rollback
  `rollback/pre-i4-scrimba-explain` @ `773e21a`.


## ADR-100: I3 Apify MCP Technology Intelligence (v1.80.0)

- **Status:** Accepted
- **Date:** 2026-11-08
- **Context:** Captain approved `i3-apify-ti-provider` (#253) after I2 T3
  (#252 / v1.79.0) under standing order with recommended scope (defer live
  Actor runs).
- **Decision:**
  1. Ship `COMPASS_TI_PROVIDER=apify-file` fixture provider mapping Actor-shaped
     records to validated `CandidateCapability` (`approved_for_execution: false`).
  2. Ship gated `northstar apify search|show|list` with research packets under
     `.agent/research/apify/` (`called_actor: false`).
  3. Live Apify MCP remains dual-gated fail-closed skeleton; no `call-actor`
     spend in v1.80.0.
  4. Overseer exposes `research_refs` + `dev-apify-research`.
  5. Release **v1.80.0**.
- **Consequences:** External research signals can enter TI / Overseer loops
  without Actor execution authority. Rollback
  `rollback/pre-i3-apify-ti-provider` @ `7c6d4a2`.


## ADR-099: I2 T3 Code ExecutionAdapter (v1.79.0)

- **Status:** Accepted
- **Date:** 2026-11-07
- **Context:** Captain approved `i2-t3-execution-adapter` (#251) after I1
  Sentry (#250). Need a NorthStar-owned T3 execution surface that cannot
  bypass plan gates.
- **Decision:**
  1. Ship gated `northstar t3` with fixture-first ExecutionAdapter protocol.
  2. Refuse `start` unless plan_id matches APPROVED/IN PROGRESS/VALIDATING
     plan (or explicit `--allow-fixture-plan` for hermetic tests).
  3. Persist runs with `bypassed_plan_gate: false` and authority locks.
  4. Overseer exposes `execution_refs`; live MCP remains injectable skeleton.
  5. Release **v1.79.0**.
- **Consequences:** T3 work can enter NorthStar evidence/Overseer loops without
  inventing Captain approval. Rollback
  `rollback/pre-i2-t3-execution-adapter` @ `36ffff9`.


## ADR-098: I1 Sentry Incident Intelligence + Overseer Development Refs (v1.78.0)

- **Status:** Accepted
- **Date:** 2026-11-07
- **Context:** Captain approved `i1-sentry-incident-intelligence` (#249) after
  v1.77.0 conversation ingest, and directed Overseer to track the development
  process and external evidence changes.
- **Decision:**
  1. Ship gated read-only `northstar sentry` with fixture default and optional
     live HTTPS (`COMPASS_SENTRY_LIVE` + token).
  2. Persist schema-validated packets with `write_to_sentry: false` and
     authority locks const false.
  3. Extend Project Overseer snapshots with `incident_refs` and
     `conversation_refs`; emit info findings for active plans and external
     evidence stores; never auto-rewrite canonical memory.
  4. Release as **v1.78.0**. I2 T3 remains queued.
- **Consequences:** Production failures and chat trajectories become visible to
  Overseer as external evidence without granting repair authority. Rollback
  `rollback/pre-i1-sentry-incident-intelligence` @ `ff738a5`.


## ADR-097: Conversation Trajectory Ingest (v1.77.0)

- **Status:** Accepted
- **Date:** 2026-11-07
- **Context:** Captain approved `conversation-trajectory-ingest` (#247) after
  ChatGPT/Obsidian export cross-ref against v1.76.0, and queued I1 Sentry then
  I2 T3 as follow-on integrations.
- **Decision:**
  1. Ship gated `northstar conversation ingest|show|list`
     (`COMPASS_CONVERSATION_INGEST_ENABLED`).
  2. Parse Obsidian AI Exporter ChatGPT markdown into per-turn trajectories
     (`user_prompt`, `model_or_source`, `assistant_suggestion`).
  3. Persist under `.agent/conversations/` + Knowledge Steward `know-conv-*`;
     optional exemplar drafts; no C7 source enum extension in v1.77.0.
  4. Always `claim_kind: external`; authority flags const false; no auto-promote.
  5. Release as **v1.77.0**.
- **Consequences:** Operators can reuse ChatGPT advisory loops as evidence
  without treating chat as repository truth. Rollback
  `rollback/pre-conversation-trajectory-ingest` @ `c46c161`.


## ADR-096: N5 Skill-Fit / Routing Feedback (v1.76.0)

- **Status:** Accepted
- **Date:** 2026-10-26
- **Context:** Captain approved `n5-skill-routing-feedback` after N4 (#243)
  with “I approve, proceed with N5”. Repository State priority 3: validate
  Skill-fit / routing improvements from N4 deltas with no automatic promotion.
- **Decision:**
  1. Ship gated `northstar feedback n5` / `run-n5-feedback.sh`
     (`COMPASS_N5_FEEDBACK_ENABLED`).
  2. Ingest N4 hermetic report; emit Skill-fit suggestions + optional
     RoutingProposal (`auto_apply=false`).
  3. Never call apply paths; lock `weights_applied` / promotion flags false.
  4. Minimum delta threshold ±0.05; Level 3 stays **DEFERRED**.
  5. Ship control **v1.76.0**.
- **Consequences:** Operators can review N4-derived proposals without silent
  weight mutation. Rollback `rollback/pre-n5-skill-routing-feedback` @ `2cd6aef`.


## ADR-095: N4 Cross-Stack Benchmark (v1.75.0)

- **Status:** Accepted
- **Date:** 2026-10-26
- **Context:** Captain approved `n4-cross-stack-benchmark` after Open UI
  (#241/#242) with “Approve, proceed with N4”. Repository State assessment
  called for randomized baseline vs evidence-informed tasks across three stacks.
- **Decision:**
  1. Ship gated hermetic-first `northstar benchmark n4` with 15 fixture tasks.
  2. Substitute Verdant.sys with captain-compass-sandbox until NorthStar install.
  3. Pin bitcoin-data-collector to M35 NorthStar install branch SHA.
  4. Evaluate-only; refuse `COMPASS_N4_LIVE_IMPLEMENT` in this release.
  5. Lock promotion/authority flags false; Level 3 stays **DEFERRED**; N5 separate.
  6. Ship control **v1.75.0**.
- **Consequences:** Measurable cross-stack hermetic deltas exist without claiming
  production productivity. Rollback `rollback/pre-n4-cross-stack-benchmark` @
  `db17050`.


## ADR-094: Open UI Control Plane (v1.74.0)

- **Status:** Accepted
- **Date:** 2026-10-24
- **Context:** Captain approved `openui-control-plane` after N3 (#240 / v1.73.0)
  with “I approve, proceed with Open UI”. Repository-state assessment called out
  text-heavy orchestration overhead and v1.73.0 doc drift; meta-prompt specified
  Open UI Targets A–D.
- **Decision:**
  1. Ship gated OpenUI Lang emitters + React library under control paths only
     (`orchestrator/openui`, `orchestrator/ui`, `.cursor/templates/`).
  2. Use `@openuidev/react-lang` + `@openuidev/lang-core` (pinned); do not install
     UI into product repos by default.
  3. UI APPROVE requires `COMPASS_CAPTAIN_APPROVE=1`; never auto-approve; fail
     closed on invalid OpenUI Lang to markdown/CLI.
  4. Ship control **v1.74.0**; keep Specialized Model Level 3 **DEFERRED**;
     N4/N5 remain separate plans.
- **Consequences:** Captain can stream plan/tower/scorecard/closeout widgets
  without weakening hooks. Rollback `rollback/pre-openui-control-plane` @
  `6432c23`. Post-merge **v1.74.1** fixes OpenUI Lang string-literal false
  positives in the structural validator.


## ADR-093: N3 Adaptive Intelligence Validation (v1.73.0)

- **Status:** Accepted
- **Date:** 2026-10-22
- **Context:** Captain approved `n3-adaptive-intelligence-validation` after N2
  (#239 / v1.72.0) with “proceed with N3”. Consolidation track completes with a
  hermetic Adaptive Intelligence scorecard before any Level 3 large-GPU spend.
- **Decision:**
  1. Ship gated `adaptive scorecard` composing brain goldset, assess backtest,
     model-route eval, Skill ranking/Experiences, review precision, context
     retrieval, and Specialized Model Level 0 rates.
  2. Lock authority flags false; Experiences may boost Skill reuse scoring only.
  3. Emit `level3_recommendation` proposal-only; hermetic compare → **defer**.
  4. Ship control **v1.73.0**; keep Specialized Model Level 3 **DEFERRED**
     until Captain separately approves a Level 3 plan.
- **Consequences:** Measurable adaptive-intelligence baseline exists. Rollback
  `rollback/pre-n3-adaptive-intelligence-validation` @ `415c637`.


## ADR-092: N2 Product Integration Validation (v1.72.0)

- **Status:** Accepted
- **Date:** 2026-10-22
- **Context:** Captain approved `n2-product-integration-validation` after N1
  (#238 / v1.71.1). Preferred historical target `bitcoin-data-collector` (#164)
  already had M35 install evidence; writable workspace target is
  `captain-compass-sandbox`.
- **Decision:**
  1. Refresh sandbox workflow **1.59.0 → 1.71.1** via `update.sh`; preserve memory.
  2. Exercise brain → assess → capability-plan → implement → test → review →
     oversight/closeout + ungated recovery evidence.
  3. Fix product-repo assess by falling back to `COMPASS_CONTROL_ROOT` for
     reference profiles (Skills remain product-local).
  4. Ship control **v1.72.0**; keep Specialized Model Level 3 **DEFERRED**.
- **Consequences:** NorthStar has current-VERSION product-repo lifecycle
  evidence. Rollback
  `rollback/pre-n2-product-integration-validation` @ `e0d813d`.


## ADR-091: N1 Operational Reconciliation & Level 3 Deferral (v1.71.1)

- **Status:** Accepted
- **Date:** 2026-10-22
- **Context:** Captain approved plan `n1-operational-reconciliation` after the
  Oct 22 capability audit. Consolidation (issue/docs/operator drift) was
  prioritized over Specialized Model Level 3 large-GPU expansion.
- **Decision:**
  1. Ship closeout ledger + read-only `status closeout` behind
     `COMPASS_STATUS_ENABLED`; never auto-close issues or mutate authority.
  2. Reconcile `docs/INDEX.md`, skill counts (48), and track namespaces
     (`roadmap/*` vs `cognitive/*`).
  3. Keep `specialized-model-level-3` **DEFERRED** until N1–N3 + Level 0–2
     proof-of-value; preserve harness proposal (proposed v1.72.0).
  4. Ship as **v1.71.1**.
- **Consequences:** Release baseline and tracker dispositions are reviewable
  before product-integration (N2) or paid large-GPU work. Rollback
  `rollback/pre-n1-operational-reconciliation` @ `c7679bf`.


## ADR-090: Specialized Model Level 2 Single Rented GPU QLoRA (v1.71.0)

- **Status:** Accepted
- **Date:** 2026-10-21
- **Context:** Captain approved plan `specialized-model-level-2` after Level 1
  (#232 / v1.70.0) and docs PR #233. Notion Level 2 covers single rented GPU
  (≈16–24GB) QLoRA when on-device LoRA hits memory/throughput limits.
- **Decision:**
  1. Extend gated specialized surface with `gpu prepare|submit|evaluate|pipeline`
     reusing `COMPASS_SPECIALIZED_MODEL_ENABLED`.
  2. Prepare job manifests from Level 1 datasets; require `--cost-ack` for
     non-dry-run submit; invoke `COMPASS_SPECIALIZED_GPU_RUNNER` or hermetic
     `--dry-run`.
  3. Evaluate vs Level 0 (+ Level 1 reference) on held-out gold; lock
     `weights_committed` / `auto_promoted` false; never store weight binaries
     in this repo.
  4. Ship as **v1.71.0**.
- **Consequences:** Operators can run governed GPU QLoRA experiments with
  explicit cost attestation. Rollback
  `rollback/pre-specialized-model-level-2` @ `e5256f1`.


## ADR-089: Specialized Model Level 1 On-Device LoRA (v1.70.0)

- **Status:** Accepted
- **Date:** 2026-10-21
- **Context:** Captain approved plan `specialized-model-level-1` after Level 0
  (#230 / v1.69.0) and docs PR #231. Notion Level 1 requires on-device LoRA with
  holdout retention before any rented-GPU work.
- **Decision:**
  1. Extend gated specialized surface with `lora prepare|train|evaluate|pipeline`
     reusing `COMPASS_SPECIALIZED_MODEL_ENABLED`.
  2. Prepare metadata datasets from C7 exports; train via external
     `COMPASS_SPECIALIZED_LORA_TRAINER` or hermetic `--dry-run`.
  3. Evaluate adapter vs Level 0 baseline on held-out gold; lock
     `weights_committed` / `auto_promoted` false; never store weight binaries
     in this repo.
  4. Ship as **v1.70.0**.
- **Consequences:** Operators can run governed LoRA experiments without
  expanding routing authority. Rollback
  `rollback/pre-specialized-model-level-1` @ `2507da6`.


## ADR-088: Specialized Model Level 0 Local Baseline (v1.69.0)

- **Status:** Accepted
- **Date:** 2026-10-21
- **Context:** Captain approved plan `specialized-model-level-0` (#228) after
  oversight (#227 / v1.68.0) and docs PR #229. Notion Specialized Model ladder
  requires no-training baselines before any LoRA.
- **Decision:**
  1. Add gated `run-specialized-model.sh baseline` / `northstar specialized
     baseline` requiring `COMPASS_SPECIALIZED_MODEL_ENABLED`.
  2. Freeze a 24-task hermetic gold set; score retrieval, prompt-bundle, and
     stub-student offline (no live model download in CI).
  3. Optionally attach a C7 training-export manifest; reuse permission checklist.
  4. Lock `weights_trained`, `auto_uploaded`, and authority flags to false in
     schema; weights/adapters stay outside the control repo.
  5. Ship as **v1.69.0**.
- **Consequences:** Operators can measure Level 0 go/no-go without training.
  Rollback `rollback/pre-specialized-model-level-0` @ `6ffa7c7`.


## ADR-087: Read-Only Persistent Oversight (v1.68.0)

- **Status:** Accepted
- **Date:** 2026-10-21
- **Context:** Captain approved plan `read-only-persistent-oversight` (#225)
  after E2E Cognitive Core evaluation (#224 / v1.67.0). The Oct 20 PDF next
  step was opt-in post-merge drift detection with reviewable reconcile proposals.
- **Decision:**
  1. Add gated `run-oversight.sh` / `northstar oversight run` (+ `status
     post-merge` alias) requiring `COMPASS_STATUS_ENABLED`.
  2. Optionally sync C1 brain when `COMPASS_BRAIN_ENABLED=1`.
  3. Compose Overseer snapshot → compare (when `--since` or prior SHA) →
     reconcile proposal with `applied: false` and authority flags locked false.
  4. Document optional git post-merge hook; do not install hooks by default.
  5. Ship as **v1.68.0**.
- **Consequences:** Operators get one command for post-merge oversight without
  expanding authority. Rollback
  `rollback/pre-read-only-persistent-oversight` @ `c5d435e`.


## ADR-086: E2E Cognitive Core Evaluation (v1.67.0)

- **Status:** Accepted
- **Date:** 2026-10-20
- **Context:** Captain approved plan `e2e-cognitive-core-evaluation` (#222)
  after post-C7 closeout (#221 / v1.66.1) and docs PR #223. The Oct 20
  repository-state PDF required a cross-surface Cognitive Core evaluation
  before persistent oversight or Specialized Model work.
- **Decision:**
  1. Add hermetic `run-cognitive-core-e2e.sh` / `northstar cognitive e2e`
     requiring all Cognitive Core `COMPASS_*_ENABLED` gates (or `--enable-gates`).
  2. Compose C1–C7 services into a schema-validated report with authority flags
     locked false and `auto_uploaded: false`.
  3. Record baselines (goldset rate, assess backtest, route eval, cycle/REA/train
     locks); aspirational thresholds are warn-only for v1.67.0.
  4. Optional `--mode sandbox`; CI stays offline-friendly.
  5. Ship as **v1.67.0**.
- **Consequences:** Operators can measure C1–C7 together without expanding
  authority. Rollback `rollback/pre-e2e-cognitive-core-evaluation` @ `bb1b5b9`.


## ADR-085: Post-C7 Closeout State Reconciliation (v1.66.1)

- **Status:** Accepted
- **Date:** 2026-10-20
- **Context:** Oct 20 repository-state PDF and live `main` inspection showed
  C1–C7 shipped (v1.66.0 @ `dbb3b96`, #219 merged) while PROGRESS,
  IMPLEMENTATION_PLAN, and README still described C7 as PR-open / main at
  v1.65.0, with an under-count of specialist agents.
- **Decision:**
  1. Ship docs-only closeout **v1.66.1** (plan
     `post-c7-closeout-state-reconciliation`, #220) with no Cognitive Core
     product feature changes.
  2. Mark C1–C7 complete in memory docs; set next priority to sandbox E2E
     Cognitive Core evaluation.
  3. Align README specialist count with `.cursor/agents/` (twelve).
  4. Update Notion Cognitive Core status to match shipped track.
- **Consequences:** Agents and operators plan from accurate post-C7 state.
  Rollback `rollback/pre-post-c7-closeout-state-reconciliation` @ `dbb3b96`.


## ADR-084: Cognitive Core C7 Training Bridge (v1.66.0)

- **Status:** Accepted
- **Date:** 2026-10-19
- **Context:** Captain approved plan `c7-cognitive-core-training-bridge`
  (#217) after C6 (#216 / v1.65.0) and closeout (#218). Notion assigns
  Specialized Model ownership of weights/datasets; Cognitive Core owns
  governed export of reviewed trajectories.
- **Decision:**
  1. Add gated `northstar train export|review` behind
     `COMPASS_TRAIN_BRIDGE_ENABLED`.
  2. Export permission-checked, redacted trajectories from Experiences
     (fixture fallback) or closed cycles into
     `.agent/training-exports/` manifests; cite SHA / Experience / cycle ids
     and document the distinct `from_experience` Skill-draft path.
  3. Schemas `training-export-manifest` / `training-export-review` lock
     `auto_uploaded`, `approved_for_execution`, and `authority_mutation`
     false; review packet requires independent eval + security + Captain
     approval before `ready_for_specialized_model`.
  4. Never train weights, auto-upload, or auto-promote Skills/adapters
     inside NorthStar.
  5. Ship as **v1.66.0**. Completes Cognitive Core C1–C7 track.
- **Consequences:** Operators can produce local Specialized Model hand-off
  packets without expanding authority. Rollback
  `rollback/pre-c7-cognitive-core-training-bridge` @ `f16e8bb`.


## ADR-083: Cognitive Core C6 REA Deep Analysis (v1.65.0)

- **Status:** Accepted
- **Date:** 2026-10-19
- **Context:** Captain approved plan `c6-cognitive-core-rea-deep-analysis`
  (#214) after C5 (#213 / v1.64.0) and closeout (#215). Notion requires a
  governed REA investigate path before training bridge (C7).
- **Decision:**
  1. Add gated `northstar rea investigate` behind `COMPASS_REA_ENABLED`.
  2. Default to hermetic fixture evidence packets; live requires `--allow-live`
     and a complete licensing/permission checklist.
  3. Schema `rea-evidence-packet` distinguishes `observed` vs `hypothesis`
     claims; uncertainties required; authority flags locked false.
  4. Refuse speculative recovery of private training corpora / hidden optimizer
     details; withhold auto-execution even when REA binary is detected.
  5. Ship as **v1.65.0**. C7 remains deferred.
- **Consequences:** Operators can capture governed REA evidence without
  expanding authority or treating hypotheses as facts. Rollback
  `rollback/pre-c6-cognitive-core-rea-deep-analysis` @ `735cb6a`.


## ADR-082: Cognitive Core C5 Adaptive Routing (v1.64.0)

- **Status:** Accepted
- **Date:** 2026-10-17
- **Context:** Captain approved plan `c5-cognitive-core-adaptive-routing`
  (#211) after C4 (#210 / v1.63.0) and closeout (#212). Notion Adaptive
  Intelligence requires local/hosted/premium routing before REA (C6).
- **Decision:**
  1. Add gated `northstar model route` and `northstar model evaluate` behind
     `COMPASS_ROUTE_ENABLED`.
  2. Recommend adapter class `local|hosted|premium` mapped onto existing
     model-profile catalog ids; cite SHA / optional C3 assessment / freshness.
  3. Hermetic evaluate ranks candidates by cost-per-accepted-task and quality
     proxies (retries, test pass, human correction) — no live model calls in CI.
  4. Lock `auto_switched`, `approved_for_execution`, and `authority_mutation`
     false; never bind Cursor models or auto-spend.
  5. Ship as **v1.64.0**. C6–C7 remain deferred.
- **Consequences:** Operators get auditable model-class recommendations without
  weakening approval gates. Rollback
  `rollback/pre-c5-cognitive-core-adaptive-routing` @ `d8f1ac4`.


## ADR-081: Cognitive Core C4 Adaptive Development Loop (v1.63.0)

- **Status:** Accepted
- **Date:** 2026-10-17
- **Context:** Captain approved plan `c4-cognitive-core-adaptive-loop`
  (#208) after C3 (#207 / v1.62.0) and closeout (#209). Notion Adaptive
  Intelligence requires an idempotent cycle controller before C5 routing.
- **Decision:**
  1. Add gated `northstar cycle begin|checkpoint|close` and
     `northstar learning review` behind `COMPASS_CYCLE_ENABLED`.
  2. `cycle begin` composes C3 assessment (also requires
     `COMPASS_ASSESS_ENABLED`), optional C1 snapshot, Experience similarity,
     and task-graph pointers into SHA-cited cycle state.
  3. Checkpoints are idempotent by key and must not expand approved scope;
     close records ExecutionRun/Experience and draft proposals only.
  4. Learning Review aggregates drafts for Captain decision — never
     auto-promotes Skills/Policies, merges, or grants authority.
  5. Ship hermetic lifecycle tests; release **v1.63.0**. C5–C7 remain deferred.
- **Consequences:** Operators get one resumable lifecycle surface over existing
  Cognitive Core + telemetry + behavior/learning drafts. Rollback
  `rollback/pre-c4-cognitive-core-adaptive-loop` @ `9f78bda`.


## ADR-080: Cognitive Core C3 Difficulty and Capability Fit (v1.62.0)

- **Status:** Accepted
- **Date:** 2026-10-17
- **Context:** Captain approved plan `c3-cognitive-core-difficulty-fit`
  (#205) after C2 (#204 / v1.61.0). Notion Adaptive Intelligence requires an
  evidence-backed `ProjectDifficultyAssessment` before C4 cycle work.
- **Decision:**
  1. Add gated `northstar assess project` behind `COMPASS_ASSESS_ENABLED`.
  2. Score difficulty with Notion weights over gap severity, skill uncertainty,
     repository complexity, task-graph complexity, operational risk, and
     validation burden; return band + confidence + recommendations.
  3. Cite git/snapshot/Skills/Experiences/task-graph evidence; lock authority
     flags false; never bypass plan approval.
  4. Ship hermetic backtest fixture; release **v1.62.0**. C4–C7 remain deferred.
- **Consequences:** Operators can size validation/autonomy hints from a single
  SHA-cited assessment. Rollback
  `rollback/pre-c3-cognitive-core-difficulty-fit` @ `f1ae35d`.


## ADR-079: Cognitive Core C2 Memory and Retrieval (v1.61.0)

- **Status:** Accepted
- **Date:** 2026-10-17
- **Context:** Captain approved plan `c2-cognitive-core-memory-retrieval`
  (#203) after C1 closeout (v1.60.1). Notion Cognitive Core C2 requires
  decision links + hybrid search over project-state/knowledge with a hermetic
  gold-set before difficulty/routing/REA work.
- **Decision:**
  1. Add gated `northstar brain context --query` behind `COMPASS_BRAIN_ENABLED`.
  2. Compose latest C1 project-state freshness/SHA with Knowledge Steward
     hybrid/keyword/vector search and live ADR links from `DECISIONS.md`.
  3. Schema-validate responses (`brain-context-response`) with
     `approved_for_execution: false` / `authority_mutation: false`.
  4. Ship hermetic 30-question gold-set harness targeting ≥90% evidence-linked.
  5. Release as **v1.61.0**. C3–C7 remain deferred.
- **Consequences:** Operators can retrieve evidence-linked memory without a
  separate knowledge CLI. Rollback
  `rollback/pre-c2-cognitive-core-memory-retrieval` @ `2314def`.


## ADR-078: Plan-approval hook PEP604 + approve→PR standing order (v1.60.1)

- **Status:** Accepted
- **Date:** 2026-10-16
- **Context:** After C1 (#200) merged, `.cursor/hooks/plan-approval-check.sh`
  crashed on Python &lt;3.10 (`str | None`), fail-closing all Shell/Write. Captain
  also directed that plan approval includes commit + open PR.
- **Decision:**
  1. Add `from __future__ import annotations` to `plan-approval-check.sh` and
     `protected-branch.sh` embedded Python.
  2. Document standing order in Captain Handbook: approve → implement →
     validate → commit → open PR; merge remains Captain-only.
  3. Patch release **v1.60.1** (#201).
- **Consequences:** Agent tooling works on older Python; fewer “commit/PR”
  round-trips. Rollback `rollback/pre-c1-closeout-hook-compat` @ `2dbceea`.


## ADR-077: Cognitive Core C1 Source of Truth (v1.60.0)

- **Status:** Accepted
- **Date:** 2026-10-13
- **Context:** Captain approved plan `c1-cognitive-core-source-of-truth`
  (OVA-72) after Cognitive Core Notion design and M51/M52 Overseer landed.
  NorthStar needed durable, SHA-cited project-state independent of chat models,
  without expanding into retrieval, routing, REA, or training.
- **Decision:**
  1. Add gated `northstar brain` (`sync` / `status` / `show`) behind
     `COMPASS_BRAIN_ENABLED` (default off).
  2. Persist schema-validated snapshots under `.agent/project-state/` with
     `freshness: fresh|stale` vs current HEAD.
  3. Local Git is authoritative for C1; GitHub enrichment deferred; optional
     Overseer status compose when `COMPASS_STATUS_ENABLED=1`.
  4. Always `approved_for_execution: false` / `authority_mutation: false`;
     never auto-rewrite canonical memory.
  5. Release as **v1.60.0**. C2–C5 remain deferred.
- **Consequences:** Operators can sync and detect stale project-state before
  Adaptive Intelligence / Specialized Model work. Rollback
  `rollback/pre-c1-cognitive-core-source-of-truth` @ `9b9d6bd`.


## ADR-076: Behavior Loop Operator Closure (v1.59.0 M54)

- **Status:** Accepted
- **Date:** 2026-10-11
- **Context:** Captain approved plan `m54-behavior-loop-closure` (OVA-70)
  after M53 landed on `main` (v1.58.0). Sprint leftovers required connecting
  exemplars, provenance, prompt-eval, and Overseer status without new authority.
- **Decision:**
  1. Opt-in `COMPASS_PROMPT_EVAL_INCLUDE_EXEMPLARS` maps curated exemplars to
     prompt-eval cases (default off; never auto-promotes).
  2. Compose accepts `--execution-id` and best-effort emits provenance when
     `COMPASS_PROVENANCE_ENABLED=1`.
  3. Status snapshots expose bounded read-only `provenance_refs`.
  4. Defer AHF-P07 and scheduled Overseer; release **v1.59.0**.
- **Consequences:** Operators can close the Behavior Loop end-to-end in
  hermetic/CI-safe modes. P-OVA-4 may be marked complete after merge.
  Rollback `rollback/pre-m54-behavior-loop-closure` @ `47f3241`.


## ADR-075: Prompt/Policy Provenance + Behavior Exemplars (v1.58.0 M53)

- **Status:** Accepted
- **Date:** 2026-10-11
- **Context:** Captain approved plan `m53-prompt-policy-provenance` (OVA-69)
  after M52 Overseer Skill landed on `main` (v1.57.0). The Behavior sprint
  still required a unified execution provenance ledger and curated
  positive/negative exemplars without auto-promotion.
- **Decision:**
  1. Add `execution-provenance` + `behavior-exemplar` schemas with
     `approved_for_execution: false` / `authority_mutation: false` /
     `auto_promoted: false`.
  2. Gate operator surfaces with `COMPASS_PROVENANCE_ENABLED` (default off).
  3. Persist under `.agent/evaluations/behavior/provenance/` and
     `.agent/examples/{positive,negative}/`.
  4. Best-effort emit provenance from `northstar evaluate run` when gated.
  5. Exemplar drafts are proposal-only and never auto-promote Skills/Policies.
  6. Release as **v1.58.0**.
- **Consequences:** Operators can explain run-to-run behavioral differences and
  curate exemplars without granting authority. AHF-P07 remains deferred.
  Rollback `rollback/pre-m53-prompt-policy-provenance` @ `448ac25`.


## ADR-074: Overseer Skill + Opt-in Live StatusProvider (v1.57.0 M52)

- **Status:** Accepted
- **Date:** 2026-10-11
- **Context:** Captain approved plan `m52-overseer-skill-live-provider`
  (OVA-68) after M51 stub Overseer landed on `main` (v1.56.0). Notion Overseer
  design still required a Skill/agent profile, opt-in live provider, and durable
  system-map / scope-ledger without canonical memory rewrites.
- **Decision:**
  1. Add `.cursor/skills/project-overseer/` and `.cursor/agents/project-overseer.md`
     (advisory only).
  2. Select provider via `COMPASS_STATUS_PROVIDER=stub|http` (default stub).
  3. HTTP adapter is OpenRouter-compatible; requires env secrets +
     `COMPASS_STATUS_MODEL`; https-only; fail closed on errors.
  4. Persist `system-map.md` + `scope-ledger.json` under `.agent/status/` only;
     never auto-edit `PROJECT_CONTEXT.md` / ADRs / `PROGRESS.md`.
  5. Findings carry `claim_kind` (`observed` / `documented` / `external` /
     `proposed`).
  6. Always `approved_for_execution: false` / `authority_mutation: false`.
  7. Release as **v1.57.0**.
- **Consequences:** Operators can use an Overseer Skill and optional live
  explanations while CI remains hermetic. Provenance/exemplars remain deferred
  (M53). Rollback `rollback/pre-m52-overseer-skill-live-provider` @ `bf5ee25`.


## ADR-073: Kimi K3 Project Overseer (v1.56.0 M51)

- **Status:** Accepted
- **Date:** 2026-10-11
- **Context:** Captain approved plan `m51-project-overseer` (OVA-67) after M50
  Policy lifecycle landed on `main` (v1.55.0). Project memory can drift from
  repository reality without a read-oriented inspection surface.
- **Decision:**
  1. Add `northstar status` (`snapshot` / `explain` / `compare` / `reconcile` /
     `export`) behind `COMPASS_STATUS_ENABLED` (default off).
  2. Persist under `.agent/status/` with schema-validated snapshots and
     proposal-only reconcile drafts (`applied: false`).
  3. Ship deterministic hermetic drift detectors first; stub `StatusProvider`
     only (no live Kimi in CI for v1.56.0).
  4. Never approve plans, promote Skills/Policies, mutate routing, merge,
     deploy, or auto-rewrite canonical memory docs.
  5. Always `approved_for_execution: false` / `authority_mutation: false`.
  6. Release as **v1.56.0**.
- **Consequences:** Operators can snapshot and propose memory reconcile without
  granting execution authority. Live Kimi wiring remains a future opt-in.
  Rollback `rollback/pre-m51-project-overseer` @ `5d108db`.


## ADR-072: Policy / Instruction Promotion Lifecycle (v1.55.0 M50)

- **Status:** Accepted
- **Date:** 2026-10-11
- **Context:** Captain approved plan `m50-policy-promotion-lifecycle` (OVA-66)
  after M46–M49 and AHF-P06 landed on `main` (v1.54.0). Behavioral guidance
  needed a governed Active/Proven path without silent `.cursor/` or authority
  mutation.
- **Decision:**
  1. Add Policy objects under `.agent/evaluations/behavior/policies/` with
     lifecycle `candidate → sandbox_evaluated → shadowed → approved → active →
     proven` (+ `retired`).
  2. Gate sandbox with M49 `non_regression=pass`; shadow records would-have
     compose diffs with `applied: false`.
  3. Require `--captain-approved` for approved/active/proven/retired.
  4. Operator surface `northstar policy` requires
     `COMPASS_POLICY_PROMOTE_ENABLED=1`; Active compose-include requires
     `COMPASS_POLICY_APPLY_ENABLED=1`.
  5. Materialize drafts are proposal-only; never auto-write `.cursor/`.
  6. Always `approved_for_execution: false` / `authority_mutation: false`.
  7. Release as **v1.55.0** (v1.50.x reserved by AHF track).
- **Consequences:** Policies can graduate under Captain gates without granting
  execution authority. M51 Project Overseer remains deferred. Rollback
  `rollback/pre-m50-policy-promotion` @ `dad671f`.


## ADR-071: Behavioral coupling + deny live execution readiness (v1.54.0 AHF-P06)

- **Status:** Accepted
- **Date:** 2026-10-07
- **Context:** Captain merged AHF-P05 (#191), ran live Jev experiment
  (`exp-20261007T211148Z-23fa367a`), directed proceed with AHF-P06, and asked
  whether confidence is strong enough to approve for execution.
- **Decision:**
  1. Couple AHF-P05 experiment.json → ExecutionRun/Experience (proposal-only).
  2. Optional M46 evaluate / M47 learn behind existing behavior gates.
  3. Ship `assess_execution_readiness` with explicit maturity gates; under the
     current fixture-backed research stack the assessor **must** return
     `recommend_approved_for_execution: false`.
  4. Never auto-set `approved_for_execution: true` from confidence or Jev output.
- **Consequences:** Investment outcomes enter the behavioral loop without
  granting trade authority. Live execution remains blocked until non-fixture
  evidence, paper track record, risk controls, security review, and Captain
  written approval all exist. Rollback
  `rollback/pre-ahf-p06-behavioral-coupling` @ `9cd671c`.


## ADR-070: Portfolio experimentation program (v1.53.0 AHF-P05)

- **Status:** Accepted
- **Date:** 2026-10-07
- **Context:** Captain completed utilization steps 0–4 with live Jev (TypeSafe)
  via the Technical development plan IDE agent, then directed proceed with
  AHF-P05 (Notion Phase 5 — portfolio experimentation).
- **Decision:**
  1. Add fixture-backed three-arm experiment harness
     (`baseline` / `onchain` / `jev_onchain`) reusing AHF adapter,
     OnChainAnalyst, and optional Jev shadow.
  2. Gate with `COMPASS_AHF_EXPERIMENT_ENABLED` (default off).
  3. Deterministic acceptance criteria must pass before paper session.
  4. Always `approved_for_execution: false`; live Jev remains Captain-local.
- **Consequences:** Operators can isolate on-chain and Jev contribution vs
  baseline without live trading. Rollback
  `rollback/pre-ahf-p05-portfolio-experiment` @ `c23eb51`.


## ADR-069: On-Chain Analyst + Captain runbook (v1.52.0 AHF-P04)

- **Status:** Accepted
- **Date:** 2026-10-05
- **Context:** After AHF-P01–P03 merges, Captain asked to proceed with next steps
  and for step-by-step utilization of the foundation.
- **Decision:**
  1. Add deterministic `OnChainAnalyst` over normalized on-chain schema
     (compatible with bitcoin-data-collector AHF-P03 fields).
  2. Require evidence references on notable signals; always
     `approved_for_execution: false`.
  3. Provide `compose_with_ahf` + optional Jev signal shadow wiring (observe-only).
  4. Ship `docs/integrations/ahf-captain-runbook.md` as the Captain operating guide.
- **Consequences:** Operators can run collect → analyze → paper research → Jev
  shadow without live trading authority. Rollback
  `rollback/pre-ahf-p04-onchain-analyst` @ `b809c75`.


## ADR-068: AHF Jev shadow strategy + signal triage (v1.51.0 AHF-P02)

- **Status:** Accepted
- **Date:** 2026-10-05
- **Context:** Captain directed proceed with AHF-P02 after AHF-P01 merge (#188).
  Need observe-only Jev decisions beside the hedge-fund adapter without
  mutating selections or authorizing trades.
- **Decision:**
  1. Extend DecisionProvider with `suggest_ahf_strategies` and
     `triage_ahf_signal` (stub/file/jev).
  2. Pin questions `ahf_strategy_select_v1` / `ahf_signal_triage_v1`; model
     `jev-1.13.0`.
  3. Gate with `COMPASS_DECISION_AHF_SHADOW` (default off); evidence under
     `.agent/evidence/ahf-p02-jev-shadow/`; always `applied: false`.
  4. Hermetic file fixtures for CI; live Jev remains Captain-local via existing
     API key env vars (never commit secrets).
- **Consequences:** AHF adapter path unchanged unless shadow flag set.
  Rollback tag `rollback/pre-ahf-p02-jev-shadow` @ `d771e6e`.


## ADR-067: Read-only AI Hedge Fund adapter + TI intake (v1.50.0 AHF-P01)

- **Status:** Accepted
- **Date:** 2026-10-04
- **Context:** Captain approved plan `ahf-p01-intake-adapter` (OVA-62) with
  open-question answers: release v1.50.0; documented SHA + optional local path;
  new Linear project for On-Chain/AHF (also tracks `bitcoin-data-collector`);
  separate on-chain plan on that repo; fixture-only strategy agents in v1.
- **Decision:**
  1. Pin `virattt/ai-hedge-fund` at
     `78b779c1389e2d1452dc29606d2c4126d859b964` (documented SHA; optional
     `COMPASS_AHF_LOCAL_PATH` recorded only).
  2. Add `orchestrator/integrations/ai_hedge_fund/` with fixture-backed ops,
     policy deny for live/broker/wallet/signing, and run manifests that always
     set `approved_for_execution: false` / `authority_mutation: false`.
  3. Gate with `COMPASS_AHF_ADAPTER_ENABLED` (default off; hermetic CI).
  4. Register a file TI fixture (`stars-ai-hedge-fund.json`) as a discovery
     candidate only — never an executable Skill.
  5. Track work under Linear project **NorthStar On-Chain / AI Hedge Fund**
     (P-OVA-5); AHF-P03 on-chain metrics land in `bitcoin-data-collector` under
     a separate plan.
- **Consequences:** Control repo gains a replaceable research/paper boundary
  without live trading. Jev packs and BTC on-chain remain later milestones.
  Rollback tag `rollback/pre-ahf-p01-intake-adapter` @ `b007dc4`.


## ADR-066: Eval-only Prompt Evaluation Harness (v1.49.0 M49)

- **Status:** Accepted
- **Date:** 2026-10-01
- **Context:** Captain approved plan `m49-prompt-evaluation-harness` (OVA-61)
  after M48 instruction registry shipped (v1.48.0 / #186). Candidate
  instructions need measurable non-regression before M50 promotion.
- **Decision:**
  1. Add `prompt-eval-report.schema.json` and package
     `orchestrator/behavior/prompt_eval/`.
  2. Operator surface `northstar prompt-eval …` requires
     `COMPASS_PROMPT_EVAL_ENABLED=1` (default off) **and** explicit CLI.
  3. Baseline compose uses `include_proposals=false`; candidate uses `true`.
  4. v1.49.0 scoring is **deterministic fixture expectations** (no live LLM/Jev).
  5. Persist canonical reports under
     `.agent/evaluations/behavior/prompt-eval/` plus evidence summaries under
     `.agent/evidence/m49-prompt-evaluation-harness/`.
  6. Reports always `approved_for_execution: false` / `authority_mutation: false`;
     never promote instructions or mutate `.cursor/` / Skills / routing.
- **Consequences:** Prompt-eval is inert until the enable flag is set.
  Rollback tag `rollback/pre-m49-prompt-evaluation-harness` @ `2d388cf`.


## ADR-065: Proposal-only Instruction Registry + Prompt Composer (v1.48.0 M48)

- **Status:** Accepted
- **Date:** 2026-10-01
- **Context:** Captain approved plan `m48-instruction-registry` (OVA-60) after
  M47 pattern learning shipped (v1.47.0 / #185). Behavioral guidance needs a
  governed registry and PICCO composer before M49 eval / M50 activation.
- **Decision:**
  1. Add `instruction.schema.json` + `prompt-bundle.schema.json` and package
     `orchestrator/behavior/instructions/`.
  2. Registry root under `.agent/evaluations/behavior/instructions/` (global /
     agents / task-types / models / proposals / bundles).
  3. Deterministic PICCO composer emits `prompt_bundle_hash` (`sha256:…`).
  4. Include `draft-from-candidates` from M47 `bcand-*` (draft / proposal-only).
  5. Operator surface `northstar instructions …` requires
     `COMPASS_INSTRUCTIONS_ENABLED=1` (default off) **and** explicit CLI.
  6. `northstar evaluate` records composed `prompt_bundle_hash` when available
     (record-only; never injects into live prompts / `.cursor/`).
  7. Entries always `approved_for_execution: false` / `authority_mutation: false`.
- **Consequences:** Instructions are inert until the enable flag is set.
  Rollback tag `rollback/pre-m48-instruction-registry` @ `402573e`.


## ADR-064: Proposal-only Behavior Pattern Learning (v1.47.0 M47)

- **Status:** Accepted
- **Date:** 2026-10-01
- **Context:** Captain approved plan `m47-behavior-pattern-learning` (OVA-59)
  after M46 observe-only ledger landed on `main` (v1.46.0 / #184). Pattern
  detection must feed later Policy/instruction governance (M48–M50) without
  granting activation authority.
- **Decision:**
  1. Add `behavior-pattern.schema.json` + `behavior-candidate.schema.json` and
     package `orchestrator/behavior/patterns/`.
  2. Deterministic detector over the M46 dual ledger; group by
     **signal + agent + skill** with shared **polarity**
     (`positive` for `praise`, `negative` for friction).
  3. Default `min_occurrence=3` (`COMPASS_BEHAVIOR_LEARN_MIN_OCCURRENCE`);
     exclude abstaining / below-threshold samples.
  4. Persist under `.agent/evaluations/behavior/patterns/` (+ `candidates/`).
  5. Operator surface `northstar learn …` requires
     `COMPASS_BEHAVIOR_LEARN_ENABLED=1` (default off) **and** explicit CLI.
  6. Candidates are proposal-only: `approved_for_execution: false` and
     `authority_mutation: false` always; never mutate Skills/routing/Policies.
- **Consequences:** Learning is inert until the enable flag is set. Rollback
  tag `rollback/pre-m47-behavior-pattern-learning` @ `cb4f463`.


## ADR-063: Observe-only Behavior Intelligence Foundation (v1.46.0 M46)

- **Status:** Accepted
- **Date:** 2026-10-01
- **Context:** Captain approved plan `m46-behavior-intelligence-foundation`
  (OVA-58) from the Notion Behavioral Intelligence Loop sprint. NorthStar needs
  an observation/evaluation layer before M47+ pattern learning or Policy
  promotion. Existing Compass Evaluator (`evaluation.schema.json`) must not be
  overloaded.
- **Decision:**
  1. Add `behavior-evaluation.schema.json` and package `orchestrator/behavior/`.
  2. Extend DecisionProvider with `evaluate_behavior` (stub/file/jev);
     question revision `behavior_eval_v1`; pin remains `jev-1.13.0`.
  3. Dual ledger under `.agent/evaluations/behavior/` — per-record JSON **and**
     `ledger.jsonl`.
  4. Operator surface `northstar evaluate …` requires
     `COMPASS_BEHAVIOR_EVAL_ENABLED=1` (default off) **and** explicit CLI.
  5. Observe-only: `authority_mutation: false` always; never mutates routing,
     Skills, instructions, reputation, or approval state.
  6. `weak_verification`, `weak_test_coverage`, and `unverified_claim` are
     distinct canonical signals.
- **Consequences:** Behavior eval is inert until the enable flag is set.
  Rollback tag `rollback/pre-m46-behavior-intelligence` @ `0d125c7`.


## ADR-062: Opt-in DecisionProvider agent-routing shadow (v1.45.0 M45)

- **Status:** Accepted
- **Date:** 2026-09-25
- **Context:** After M44 review triage, Captain ordered agent routing — the final
  item in the Decision Service sequence. Notion assigns Jev a semantic task-fit
  signal over eligible agent profiles; wakeability, allowlist, budget, and hard
  filters remain sole eligibility/dispatch authority. Captain: proceed after #182.
- **Decision:**
  1. Extend DecisionProvider with `suggest_agents` (stub/file/jev); question
     revision `agent_routing_v1`; pin remains `jev-1.13.0`.
  2. Shadow via `COMPASS_DECISION_AGENT_ROUTING_SHADOW` (default off). Provider
     roster is strictly post-hard-filter `eligible_agent_ids`.
  3. Evidence under `.agent/evidence/m45-jev-agent-routing/`; CLI may attach
     path/ID refs only; never mutate `selected_agent_id` / `dispatch_ready`
     (`applied: false`).
  4. Mutating selection / tool-call triage remain separate Captain-gated plans.
- **Consequences:** Agent-routing shadow is inert until env opt-in. Unset
  `COMPASS_DECISION_AGENT_ROUTING_SHADOW` restores baseline. Rollback tag
  `rollback/pre-m45-jev-agent-routing`.


## ADR-061: Opt-in DecisionProvider review triage shadow (v1.44.0 M44)

- **Status:** Accepted
- **Date:** 2026-09-24
- **Context:** After M43 ranking enablement, Captain ordered review triage next
  (then agent routing). Notion §A proposes Jev signals for investigation
  priority / specialist-security-warranted on the code-review pipeline without
  replacing boundary, verify, or report authority. Captain: proceed after #181.
- **Decision:**
  1. Extend DecisionProvider with `triage_review` (stub/file/jev); question
     revision `review_triage_v1`; pin remains `jev-1.13.0`.
  2. Shadow via `COMPASS_DECISION_REVIEW_SHADOW` (default off; separate from
     skill SHADOW/APPLY). Compact change state: paths, domains, path flags —
     no secrets / unfiltered diffs.
  3. Hook after specialist composition in `run_code_review`; write evidence
     under `.agent/evidence/m44-jev-review-triage/`; never mutate findings,
     candidates, boundary, or merge authority (`applied: false`).
  4. Reports may store path/ID refs only.
  5. Mutating specialist routing / tool-call triage / agent routing remain
     separate Captain-gated plans.
- **Consequences:** Review triage is inert until env opt-in. Unset
  `COMPASS_DECISION_REVIEW_SHADOW` restores baseline. Rollback tag
  `rollback/pre-m44-jev-review-triage`.


## ADR-060: Opt-in DecisionProvider ranking apply (v1.43.0 M43)

- **Status:** Accepted
- **Date:** 2026-09-24
- **Context:** M41 shipped shadow-only DecisionProvider (`jev-1.13.0`). Captain
  ordered ranking enablement next (then review triage → agent routing) and
  approved plan `m43-jev-ranking-enablement` (2026-09-24) with resolved gates:
  Noul ≥ 0.70, Choice confidence ≥ 0.60, pad from matcher, APPLY implies trial
  shadow evidence, ≤5% relative holdout regression, ship default-off.
- **Decision:**
  1. Add `orchestrator/providers/decision/apply.py` with fail-closed policy;
     env `COMPASS_DECISION_APPLY` (default off), `COMPASS_DECISION_NOUL_MIN`
     (0.70), `COMPASS_DECISION_CONF_MIN` (0.60).
  2. Resolve may replace `recommended_skill_ids` only when APPLY is on, provider
     ≠ stub, suggestion non-abstaining, gates pass, and IDs ⊆ eligible roster;
     pad remaining slots from matcher order; `applied: true` only when the list
     differs from matcher.
  3. During M43 trial, APPLY implies paired shadow/apply evidence under
     `.agent/evidence/m43-jev-ranking-enablement/`; plans store path/ID only.
  4. Shadow-only (no APPLY) remains non-mutating (ADR-058).
  5. Holdout gate doc defines primary metric and 5% relative rollback tolerance;
     live Jev is Captain-local, not required for CI.
  6. Review triage and agent routing remain separate Captain-gated plans.
- **Consequences:** Ranking apply is inert until env opt-in; unset APPLY restores
  matcher-only. Rollback tag `rollback/pre-m43-jev-ranking-enablement`.

## ADR-059: Hook fail-closed detectors scan executable added lines only (v1.42.1 M42)

- **Status:** Accepted
- **Date:** 2026-09-24
- **Context:** M37 detectors intended to scan added hook logic, but matched
  whole-diff added text. M40 sandbox clean review verified a FP for
  `sec-hook-checkout-shortcircuit` when the short-circuit was removed from
  `protected-branch.sh` while docs/README described the old pattern. Captain
  directed continuation after M41 merge.
- **Decision:**
  1. Parse unified diffs per file; ignore removed (`-`) lines for detector body.
  2. Restrict fail-closed pattern matching to executable hook paths
     (`.cursor/hooks/*.{sh,bash,zsh}` and `hooks.json`), not README/docs.
  3. Keep positive M37 fixtures; add regression tests including M40 sandbox pack
     replay.
- **Consequences:** Hook refresh PRs that delete legacy short-circuits stay
  quiet; real added short-circuits still fire. Ranking enablement / review
  triage / agent routing remain separate Decision Service plans.

## ADR-058: Optional Jev DecisionProvider for shadow skill suggestion (v1.42.0 M41)

- **Status:** Accepted
- **Date:** 2026-09-24
- **Context:** After M40, skill ranking remains deterministic keyword/capability
  overlap (`matcher/score.py`). Notion research draft proposed TypeSafe Jev as an
  optional decision service. Vendor skill-suggestion results are not NorthStar
  ground truth. Captain approved plan `m41-jev-decision-service` (2026-09-24)
  with WS0 (`SKILL_SLUGS` for `code-reviewer` + `northstar-connected-routine`),
  pinned model `jev-1.13.0`, shadow evidence only under `.agent/evidence/`, and
  next-trial order ranking enablement → review triage → agent routing.
- **Decision:**
  1. Add `orchestrator/providers/decision/` with Protocol + stub (default) +
     file fixtures + optional Jev HTTP adapter (injected transport; stdlib
     urllib). Unknown provider names fail closed to stub.
  2. Shadow mode (`COMPASS_DECISION_SHADOW`) compares provider vs matcher after
     `rank_skills()` and **never mutates** `recommended_skill_ids`.
  3. Full shadow JSON lives only under
     `.agent/evidence/m41-jev-decision-service/`; plans/`resolve.json` store
     path/ID references only.
  4. Live Jev requires version-pinned `COMPASS_JEV_MODEL_ID` (default
     `jev-1.13.0`); refuse `jev-latest` / `jev-preview`.
  5. Compact state is redacted and size-bounded; secrets/diffs/full memory
     forbidden.
  6. Register previously drifting Skills `code-reviewer` and
     `northstar-connected-routine` in `SKILL_SLUGS` (WS0).
  7. Ranking enablement, review triage, and agent routing via Jev remain
     **out of scope** pending separate Captain-gated plans.
- **Consequences:** Captains can evaluate Jev skill suggestions hermetically
  (file) or Captain-local (jev) without changing dispatch. CI stays offline by
  default. See [`docs/integrations/decision-provider.md`](docs/integrations/decision-provider.md).

## ADR-057: Filesystem-gated context and dependency architecture (v1.41.0 M40)

- **Status:** Accepted
- **Date:** 2026-09-18
- **Context:** Flat memory files (DECISIONS.md alone passed 50 ADRs) and flat
  top-N retrieval scale with project history, not task scope; task-graph
  dependencies were ordering-only strings; `northstar review` never checked
  calls crossing module boundaries (roadmap: "Verification depth" gap); Skill
  reputation attached to mutable slugs. Captain approved plan
  `m40-filesystem-gated-context` applying OS filesystem patterns.
- **Decision:**
  1. **Inode metadata store** — `.agent/inodes/<sha256>.json` content-addressed
     structural metadata (exports, signatures with param optionality, declared
     `@complexity`), decoupled from raw source; deterministic builds; explicit
     rebuild CLI only; doctor fails closed on stale built stores.
  2. **Directory-style route walking** — `.agent/context/<domain>/<module>/`
     tree *derived* from repo structure (never hand-authored); walks resolve
     segment-by-segment and return inode pointers only.
  3. **Typed dependency links** — `task.schema.json` dependencies accept legacy
     strings or `{target, link: hard|symlink, contract?, paths?}`; planner emits
     hard links to the architecture contract and symlinks to impl artifacts;
     `orchestrator/dependency_graph.py` types module edges from inode imports
     (named-symbol = hard, side-effect = symlink) and flags cross-boundary edges.
  4. **Boundary review gate** — `orchestrator/review/boundary.py` emits
     deterministic candidates (unknown imported symbol, call-arity mismatch,
     declared-complexity amplification) checked against inodes; on by default;
     skips with explicit note when the store is absent/stale. Precision 1.0 on
     fixture + sandbox corpora (measured, logged).
  5. **Content-addressed Skill inodes** — `.cursor/skills/inodes/`; editing a
     Skill yields a new inode; reputation carry-over requires
     `--captain-approved`; registry provenance embeds `content_hash` +
     `skill_inode`. New Skill `context-inodes` (43 Skills).
  6. **Subagent pwd** — manifests carry `working_context` (scoped route, inode
     refs, scope allow/deny); advisory-by-construction, runtime enforcement is
     a Cursor-platform concern; disjoint-route isolation invariant is
     eval-checked.
  7. Complexity checking is declared-metadata + heuristic only — no static
     complexity inference. Hermetic CI preserved (stdlib, no network, no model).
- **Consequences:** Subagent context is scoped by module route with measured
  payload reduction; review gains contract-conformance checking at boundaries;
  Skill reputation is pinned to content. Follow-ups recorded: M37 specialist
  FP on removed diff lines; compiler SKILL_SLUGS missing `code-reviewer` and
  `northstar-connected-routine` (pre-existing on main). See
  [`docs/integrations/context-inodes.md`](docs/integrations/context-inodes.md).

## ADR-056: Opt-in Cursor Agentic Security ingest (M39)

- **Status:** Accepted
- **Date:** 2026-09-18
- **Context:** M37 Phase A encodes PR #7 classes hermetically. Captain still
  wants optional live Cursor `/review-security` results in NorthStar evidence
  without making Cloud Agents the CI default (ADR-054 Phase B).
- **Decision:**
  1. Add refuse-closed allowlist (`enabled` + repos) for agentic-security ingest.
  2. Provide `scripts/ingest-agentic-security.sh` +
     `northstar review ingest-agentic-security` to normalize Cursor JSON →
     findings under `.agent/evidence/review/<run-id>/agentic-security/`.
  3. Keep default `northstar review` hermetic; never auto-merge; optional
     proposal-only M31 outcome stubs.
- **Consequences:** Captains can attach live agentic findings when allowlisted.
  Product repos stay quiet until explicitly enabled.

## ADR-055: Shell forge gate for IMPLEMENTATION_PLAN.md (M38)

- **Status:** Accepted
- **Date:** 2026-09-18
- **Context:** M36 closed Write/StrReplace self-serve of plan approval. Agents
  could still forge Status via shell redirects (`echo`/`tee`/`cat >`). ADR-053
  residual / M37 Phase C.
- **Decision:**
  1. Register `plan-approval-check.sh` on `beforeShellExecution` (fail-closed).
  2. Deny commands that write to `IMPLEMENTATION_PLAN.md` and promote Status to
     APPROVED/IN PROGRESS/VALIDATING/COMPLETE unless `COMPASS_CAPTAIN_APPROVE=1`.
  3. Deny opaque shell writes to the plan file fail-closed (cannot prove Status
     is safe); allow bare reads and unrelated commands. Captain override via
     `COMPASS_CAPTAIN_APPROVE=1`.
- **Consequences:** Shell forges of approval — including opaque redirects — are
  blocked (opaque residual closed in v1.40.1 / PR #174 after #173).

## ADR-054: Agentic-equivalent fail-closed checks in Code Reviewer (M37)

- **Status:** Accepted
- **Date:** 2026-09-18
- **Context:** Cursor Agentic Security Review caught fail-closed hook bypasses
  that NorthStar’s hermetic security specialist missed (pattern-only secrets/
  auth checks). Captain approved `agentic-security-review-integration` Phase A
  (2026-09-18; Linear OVA-52).
- **Decision:**
  1. Extend `emit_security_candidates` with control-plane detectors for diffs
     touching `.cursor/hooks/**` / `hooks.json`.
  2. Emit medium `fail-closed-control` candidates for plan self-serve and
     protected-branch gaps (checkout short-circuit, refspecs, `git -C`).
  3. Keep default `northstar review` hermetic — no Cursor Cloud requirement.
  4. Defer live Security Agent ingestion (Phase B) and shell forge gate (Phase C).
- **Consequences:** Hook PRs get agentic-equivalent findings in CI without paid
  Cloud Agents. Residual classes still need Phase B/C for full parity.

## ADR-053: Fail-closed hook hardening after Agentic Security Review (M36)


- **Status:** Accepted
- **Date:** 2026-09-16
- **Context:** Cursor Security Reviewer on bitcoin-data-collector PR #7 reported
  two medium issues in installed NorthStar hooks: plan-approval was self-servable
  by writing `IMPLEMENTATION_PLAN.md`, and protected-branch could be bypassed via
  push refspecs, `git -C`, and a `checkout -b feature/` substring short-circuit.
- **Decision:**
  1. Gate product-source edits on **committed** plan Status (metadata table or
     `- Status:`), with non-placeholder Approved by + Approval date.
  2. Deny Write/StrReplace that promotes plan Status to APPROVED/IN PROGRESS/
     VALIDATING/COMPLETE unless `COMPASS_CAPTAIN_APPROVE=1`.
  3. Rewrite protected-branch to parse `git -C` and push refspecs; remove the
     checkout short-circuit.
  4. Ship hermetic regression tests for both bypass classes.
- **Consequences:** Agents cannot unlock the plan gate from the exempt plan file
  alone. Residual: shell redirects that forge a committed plan still require a
  follow-on shell gate (tracked under agentic-security-review integration plan).

## ADR-052: Product-repo install for bitcoin-data-collector (M35 / C2)


- **Status:** Accepted
- **Date:** 2026-09-16
- **Context:** C1 clarified the install boundary. Roadmap C2 asks for NorthStar
  docs/Skills in `bitcoin-data-collector` without control scripts, preserving
  memory docs.
- **Decision:**
  1. Run control `scripts/install.sh` against `bitcoin-data-collector` on a
     dedicated branch from `cursor/kalshi-live-decision-system`.
  2. Never copy control `scripts/`; preserve existing Cloud Agent
     `.cursor/install.sh` / `environment.json`.
  3. After copy, rewrite bare `./scripts/` → `$CONTROL/scripts/` in installed
     Skills/agents/commands/integrations so product checkouts do not teach
     missing local CLIs.
  4. Record inventory + `git format-patch` evidence under
     `.agent/evidence/c2-product-repo-install/` (scrubbed install log; SHA-aligned).
  5. When the Cloud Agent cannot push the product repo (403), ship the patch +
     APPLY instructions in control evidence for Captain to open the product PR.
- **Consequences:** Product install is reproducible from control. Full C2 exit
  (merged product PR) may require Captain push or write access grant. Status
  stays **PARTIAL** until the product PR exists.

## ADR-051: Single launcher UX (M34 / C1)

- **Status:** Accepted
- **Date:** 2026-09-16
- **Context:** Track B shipped skills + review + outcomes + repair + precision,
  but help/docs still felt like separate families. Roadmap C1 asks for unified
  help, a docs index, and a clear product install path without doing full C2
  product-repo install work.
- **Decision:**
  1. Expand `scripts/northstar` help with a surface map and docs pointers.
  2. Add `docs/INDEX.md` (control operator map) and `templates/docs/INDEX.md`
     (product-scoped map without broken relative links).
  3. Clarify control vs product boundary in `install.sh` and
     `docs/PRODUCT_ONBOARDING.md`; still never copy control `scripts/`.
  4. Skip-if-exists install of product INDEX + selected integration docs.
  5. Doctor + hermetic help/install tests enforce surfaces and link integrity.
- **Consequences:** Operators see one product entrypoint. Full bitcoin-data-collector
  (or other) product install remains roadmap C2 under a separate Captain plan.

## ADR-050: Precision ledger from finding outcomes (M33 / B5)

- **Status:** Accepted
- **Date:** 2026-09-15
- **Context:** M31 stores per-finding triage as Experience, but there is no
  roll-up of precision by Skill/specialist over time. Roadmap B5 asks for
  precision dashboards without silent reputation mutation.
- **Decision:**
  1. Add `precision-ledger.schema.json` + `orchestrator/review/precision.py`.
  2. Aggregate accepted/rejected/deferred counts per skill key; precision =
     accepted / (accepted + rejected); deferred excluded from denominator.
  3. Ship hermetic `aggregate-precision-ledger.sh` / `northstar precision aggregate`
     writing ledger + dashboard under `.agent/evidence/precision/<ledger-id>/`.
  4. Optionally emit a RoutingProposal for invocation priority when decided
     count ≥ min sample (default 5); always `auto_apply=false`.
  5. Keep Skill slug `code-reviewer`, Linear as flight recorder only, and no
     auto-demotion of Skills.
- **Consequences:** Operators can inspect review precision in evidence/Experience
  and propose (never auto-apply) priority adjustments. Reputation stays Captain-gated.

## ADR-049: Repair loop FIND→PROVE→packet (M32 / B4)

- **Status:** Accepted
- **Date:** 2026-09-15
- **Context:** After M30 draft posting and M31 finding outcomes, humans still open fix PRs by hand. Roadmap B4 asks for a supervised repair loop without auto-merge.
- **Decision:**
  1. Add `orchestrator/repair/loop.py` + `northstar repair start`.
  2. Intake only **verified** findings at/above severity floor; refuse otherwise.
  3. Gate target repos with the GitHub draft allowlist (sandbox first).
  4. Default stage stops at dispatch packet; `--captain-authorized-fix` prepares submit metadata only.
  5. **Never auto-merge.**
- **Consequences:** Operators can start supervised repairs from review evidence. Full FIX/TEST/PR still requires human follow-through.

## ADR-048: Finding outcomes → Experience → RoutingProposal (M31)

- **Status:** Accepted
- **Date:** 2026-09-15
- **Context:** M27–M30 produce verified findings and optional draft reviews, but
  accepted/rejected triage is not yet stored as Experience. Roadmap A3 requires
  at least one Skill confidence delta **proposed** from review outcomes without
  auto-applying changes or opening the FIND→FIX repair loop.
- **Decision:**
  1. Add `finding-outcome.schema.json` with `decision`
     (`accepted`|`rejected`|`deferred`), `label` (`tp`|`fp`|`unknown`), and
     `captain_approval` always `false`.
  2. Ship hermetic `orchestrator/review/outcomes.py` +
     `scripts/record-finding-outcomes.sh` / `northstar outcomes record`.
  3. Accepted/rejected outcomes write Experience lessons; deferred stays in
     outcomes evidence only.
  4. Optional `--emit-routing-proposal` builds a RoutingProposal with
     `auto_apply=false` / `captain_approved=false` (never applied in M31).
  5. Keep hermetic default path, Skill slug `code-reviewer`, and Linear as
     flight recorder only. B4 FIND→FIX remains a separate plan.
- **Consequences:** Review triage closes the learning loop into Experience and
  can propose Skill confidence deltas for Captain review. No silent reputation
  mutation; repair automation stays deferred.

## ADR-047: Opt-in GitHub draft reviews (M30)

- **Status:** Accepted
- **Date:** 2026-09-13
- **Context:** M27–M29 ship hermetic evidence-only Code Reviewer with specialist
  composition and intent packs. Roadmap B3 asks for a gated GitHub surface without
  amplifying noise or bypassing Captain authority.
- **Decision:**
  1. Keep evidence-only as the default path (`github_review_posted=false`).
  2. Add opt-in `--post-github-draft` that creates a PENDING draft review only.
  3. Gate posting with `.agent/review/github-allowlist.yml` (sandbox first).
  4. Apply a severity floor (default medium) and verified-findings-only.
  5. Never APPROVE / REQUEST_CHANGES / auto-merge / webhooks in M30.
- **Consequences:** Sandbox PRs can receive low-noise draft reviews. Product repos
  stay quiet until explicitly allowlisted. Repair-loop automation remains deferred.

## ADR-046: Intent packs + installer templates (M29)

- **Status:** Accepted
- **Date:** 2026-09-13
- **Context:** M27/M28 Code Reviewer can parse `IMPLEMENTATION_PLAN.md`, but product
  installs still lack a stable review-oriented intent shape. Roadmap B2 requires
  review without hand-written temporary plans, plus optional Linear issue-body ingest
  that must never be treated as Captain approval.
- **Decision:**
  1. Extend plan templates with Acceptance Criteria / Non-Goals / Rollback /
     Security Notes / Review Domains; add optional `INTENT_PACK.md`.
  2. Add `orchestrator/schemas/intent-pack.schema.json` and
     `orchestrator/review/intent.py` with `captain_approval` always `false`.
  3. Wire `--intent-json` on `run-code-review.sh` / `northstar review`; auto-discover
     `.agent/intent/current.json`.
  4. Ship fixture-first `export-intent-from-linear.sh` (read-only); installer installs
     `INTENT_PACK.md` skip-if-exists and creates `.agent/intent/`.
- **Consequences:** Product repos can dry-run Code Reviewer from installed intent.
  GitHub review posting remains deferred (M30). Linear remains a flight recorder only.

## ADR-045: Code Reviewer specialist composition (M28)

- **Status:** Accepted
- **Date:** 2026-09-13
- **Context:** M27 shipped detect→investigate→verify→report with fixture/heuristic
  candidates. Roadmap B1 requires wiring security/adversarial/testing specialists
  to emit candidate JSON into verify without relying on bare heuristics alone.
- **Decision:**
  1. Add hermetic `orchestrator/review/specialists.py` emitters for
     `security-review`, `adversarial-reviewer`, and `testing-validation`.
  2. Default `--candidates-mode specialists`; retain heuristics escape hatch and
     fixture `--candidates` for CI.
  3. Keep Captain locks: no model on default path; no GitHub review posting; Skill
     slug remains `code-reviewer`.
- **Consequences:** Enriched bitcoin-style dry-runs become the default demo.
  Accessibility emitter and GitHub posting remain deferred (M29/M30).

## ADR-044: NorthStar Code Reviewer MVP (M27)

- **Status:** Accepted
- **Date:** 2026-09-12
- **Context:** ChatGPT NorthStar Code Reviewer brief proposed Detection →
  Investigation → Verification → Review. NorthStar already had specialist
  review Skills/agents but no orchestrated, intent-aware, low-noise pipeline.
- **Decision:**
  1. Ship hermetic `orchestrator/review/` pipeline + `code-reviewer` Skill/agent.
  2. Evidence-only output under `.agent/evidence/code-review/<run-id>/`.
  3. Default path uses fixtures/heuristics only — **no model calls in CI**.
  4. **No GitHub review posting** in M27 (Phase B requires a new plan).
  5. Intent loaded from `IMPLEMENTATION_PLAN.md` acceptance criteria / non-goals.
  6. Captain locks: Skill slug `code-reviewer`; GitHub issue tracker only (#141).
- **Consequences:** Review becomes a first-class NorthStar capability without
  noisy bot comments. Phase B can add optional GitHub posting behind a new
  approval gate.

## ADR-043: Cursor Cloud live wakeability probe (M26)

- **Status:** Accepted
- **Date:** 2026-09-11
- **Context:** M25 capped declared availability by registry wakeability, but
  OVA-17 showed stale pins can still look wakeable in the registry after Cloud
  expiry. MCP `list-cloud-agents` exposes live lifecycle statuses.
- **Decision:**
  1. Add snapshot-backed probe
     `orchestrator/routing/cloud_wakeability_probe.py`.
  2. Map Cloud lifecycle: IDLE/RUNNING/NOT_YET_STARTED/WAITING_FOR_BACKGROUND_WORK
     → wakeable; EXPIRED/ARCHIVED → expired; ERROR → unreachable.
  3. CLI `--cloud-agents-json` enables `prefer_probe=True` so live snapshots
     override stale registry `wakeability_status`.
  4. Probe does not open network sockets itself — First Mate / operators supply
     MCP (or exported) JSON for hermetic tests.
- **Consequences:** Routing can fail closed on expired Cloud pins without
  hardcoding a dispatcher. Missing snapshot entries remain `unknown` (0.25 cap).

## ADR-042: Agent router wakeability gate (M25 / OVA-19)

- **Status:** Accepted
- **Date:** 2026-09-11
- **Context:** NS-SKILL-001 / OVA-17 scored a historical Cursor pin at
  `availability=1.0`, but live MCP wake failed; First Mate proxy executed with
  dual attribution.
- **Decision:**
  1. Canonical router `northstar.agent_router.v1` computes
     `effective_availability` from declared availability × wakeability cap.
  2. `expired` / `unreachable` fail closed (cap 0). `unknown` caps at 0.25.
  3. `dispatch_ready` requires selected agent `wakeability=wakeable`.
  4. Optional injectable live probe; registry fields preferred when present.
  5. Do not hardcode a dispatcher; Captain may authorize First Mate proxy with
     dual attribution when the selected agent is not wakeable.
- **Consequences:** Expired pins cannot silently win routing. Registry authors
  should set `wakeability_status` / `cloud_status` for historical pins.

## ADR-041: Linear Skills Learning Loop flight recorder (v1.29.0 M24)

- **Status:** Accepted
- **Date:** 2026-09-11
- **Context:** Stars→Skills learning (M19–M23) lacked a durable operational
  ledger. Agents also ran bare `./scripts/...` from product checkouts even though
  learning CLIs live only in the control repo. Linear MCP was available for a
  permanent Skills Learning Loop project without becoming an approval authority.
- **Decision:**
  1. Linear is a **flight recorder / coordination ledger only** for Skill
     learning. GitHub + Captain (`IMPLEMENTATION_PLAN` digest /
     `--captain-approved`) remain approval authority; Linear never originates
     `CAPTAIN_APPROVED`.
  2. One durable Linear project: **NorthStar Skills Learning Loop**
     (`c62f65bf-a376-4716-b958-0d874730a391`) with milestones M0–M7 and parent
     Learning Run + gated sub-issues 01–13.
  3. Ship topology-free launcher `scripts/northstar` (`skills refresh|learn|
     promote|sync-ledger`) that resolves control root and maps `--repo` →
     `--repo-root`. Product/sandbox checkouts do not contain these scripts.
  4. Learning runs attach an additive `ledger` block (SHAs + nullable Linear IDs);
     minimal sync is fixture-safe by default and allowlists the Skills project.
  5. Sandbox-first promotion policy: install/prove in
     `captain-compass-sandbox` before any optional control-repo upstream.
  6. Agent router **scores eligible** Cursor agents after verified Captain
     approval; `bc-05d4594d-fac7-4378-b595-c20e3c006044` is the initial known
     candidate only (not a hardcoded dispatcher mandate).
- **Consequences:** Reconstructable Learning Runs across Linear ↔ GitHub ↔
  evidence. Topology docs prevent sandbox `./scripts` confusion. Full M1–M7
  automated transition sync may follow beyond the v1.29.0 minimal slice.

## ADR-040: TI scorecard + skill flywheel with starred-only gates (v1.28.0 M23)

- **Status:** Accepted
- **Date:** 2026-09-10
- **Context:** M22 shipped unattended NorthStar ops. Captains need a fail-closed
  path from starred GitHub repos to Skill drafts: fixed usefulness labels,
  deeper security/supply-chain judgment, and sandbox learning — without
  auto-install or third-party clone/exec.
- **Decision:**
  1. Extend fixed TI categories with `design-system`
     (`frontend-ui`, `design-system`, `backend-library`, `devtool`, `ml-data`,
     `other`).
  2. External repos **must** carry starred provenance to enter TI
     categorization, cache/live export, and the skill learning loop; non-starred
     feeds fail closed.
  3. Before any Skill draft (learning loop, sidecar draft, improvement apply
     draft path): require on-disk **security-review** +
     **dependency-supply-chain** evidence artifacts; fail closed if missing.
  4. Scorecards are metadata-only — no clone/exec of starred repos; TI
     candidates keep `approved_for_execution: false`.
  5. Live Skill apply remains `--captain-approved` only; Slack/Linear never
     approve; no auto-merge.
  6. Bounded UI experiments for design-oriented learning land only in
     `captain-compass-sandbox` (not vendor installs).
- **Consequences:** Skill drafts are gated by scorecard evidence. Sandbox craft
  tokens demo validates design-system learning. M22 live-ops behavior preserved.

## ADR-039: NorthStar unattended live ops with fail-closed ingress (v1.27.0 M22)

- **Status:** Accepted
- **Date:** 2026-09-09
- **Context:** M21 shipped a fixture-proven connected routine. Captains need
  unattended GitHub (+ Linear, then Slack notify) traffic without weakening
  GitHub+digest approval or expanding product scope beyond the sandbox.
- **Decision:**
  1. Fixture mode remains CI/default; live requires explicit `--mode live` +
     environment secrets (never committed).
  2. Ingress is stdlib HTTP (`serve-northstar-ingress.sh`); GitHub webhooks
     require HMAC-SHA256 (`X-Hub-Signature-256`); unsigned deliveries are
     rejected.
  3. Product dispatch allowlist is sandbox-only
     (`orchestrator/integrations/product_allowlist.py` →
     `loganware05/captain-compass-sandbox`).
  4. Slack/Linear never approve or dispatch; GitHub + matching `plan_digest`
     remains sole engineering approval authority. Live `--approve` CLI shortcut
     is refused.
  5. Injectable `HttpTransport` (`UrllibTransport` / `RecordingTransport`); CI
     uses recording doubles only.
  6. Preserve `M21_INTEGRATION_AGENT_ID` pin; no auto-merge, auto-release, live
     Skill install, or weight auto-apply.
- **Consequences:** NorthStar can run unattended against the sandbox with the
  same fail-closed gates as M21. M23 TI/skill flywheel remains a separate
  milestone under the same plan.

## ADR-038: NorthStar M4 bridge + Notion research mirror (#50 / v1.26.0)


- **Status:** Accepted
- **Date:** 2026-09-08
- **Context:** Issue #50’s original M4 acceptance shipped in v1.8.0, but the
  NorthStar connected routine did not invoke persistent-role promotion or
  bounded autonomy. Captains also want Notion visibility without weakening
  GitHub approval.
- **Decision:**
  1. Close #50 when the bridge ships; cite ADR-020 for original M4 acceptance.
     (Captain closed #50 via plan docs #124; product bridge remains on #125.)
  2. After `REVIEW_READY`, optional flags may propose persistent roles (staging
     + PR only) and surface pending routing proposals.
  3. NorthStar GitHub plan approval **never** applies matcher weights; apply
     remains `apply-routing-proposal.sh` with `captain_approved` + budget.
  4. Notion is optional research ingest / summary mirror only — not a provider
     in the approval or dispatch path. Live mode reads allowlisted MCP cache;
     CI fixtures remain; missing allowlist/cache skips with an explicit note.
- **Consequences:** Connected ops can prepare M4 follow-ups without silent
  autonomy. Desktop Notion MCP auth unlocks live research checks.

## ADR-037: NorthStar identity and connected operating routine (v1.25.0 M21)

- **Status:** Accepted
- **Date:** 2026-09-08
- **Context:** After M20, the Captain needs a single product identity (NorthStar)
  and a fail-closed routine that coordinates Slack, Linear, GitHub, and Cursor
  without letting external events bypass approval.
- **Decision:**
  1. Canonical product name is **NorthStar**; Captain's Compass remains a
     compatibility alias via one branding registry (`orchestrator/branding.py`).
  2. GitHub + approved plan digest are the engineering/approval source of truth.
     Slack is intake/notify; Linear is a ledger; Cursor is the execution runtime.
  3. Ship fixture-backed adapters, state machine, idempotency, reconcile, and
     CLIs under `orchestrator/integrations/` + `scripts/run-northstar-routine.sh`.
  4. Only Cursor agent `bc-05d4594d-fac7-4378-b595-c20e3c006044` may supply M21
     integration checkpoints (`BLOCKED_AGENT_IDENTITY` otherwise).
  5. No automatic merge, release, live Skill install, or destructive production
     action. Missing GitHub stops the routine; other connectors follow documented
     fallbacks.
- **Consequences:** New human-facing output uses NorthStar; historical artifacts
  and machine IDs stay stable. Connected routine is testable in CI without live
  credentials.

## ADR-036: Experience bridge and Captain-gated Skill improvement apply (v1.24.0 M20)

- **Status:** Accepted
- **Date:** 2026-09-03
- **Context:** M19 stages categorized Stars into drafts and improvement
  proposals but does not record Experiences or apply live Skill edits. Captains
  need a PROVEN path from learning runs and a gated way to fold similar-process
  lessons into existing Skills.
- **Decision:**
  1. Explicit `bridge-learning-experiences.sh` records ExecutionRun + Experience
     per learning-run result (`source_instance` control-test/live). Optional
     `--record-experiences` on `run-skill-learning-loop.sh`.
  2. `PROVEN_SKILL` remains `--captain-approved` plus the existing Experience
     success threshold (default ≥2).
  3. `apply-skill-improvement.sh --captain-approved` writes an improved draft
     under `skill-drafts/<slug>-from-learning/`. `--apply-live` appends a marked
     learned section to the live Skill and writes `.agent/learning-applied/` audit.
  4. Refuse `auto_apply`, excluded/meta Skills, and missing captain approval.
- **Consequences:** Learning runs can graduate Skills toward PROVEN without
  auto-install; existing Skills improve only when the Captain applies.

## ADR-035: Autonomous skill learning loop with Captain live-install gate (v1.23.0 M19)


- **Status:** Accepted
- **Date:** 2026-09-03
- **Context:** M14 shipped Stars categorization; promotion and Experience training
  existed as separate CLIs. Captains need a closed sandbox loop that stages
  categorized candidates, runs fixture harness evidence, drafts Skills, and
  proposes improvements to similar existing Skills — without auto-install.
- **Decision:**
  1. Ship explicit CLI `run-skill-learning-loop.sh` and orchestrator
     `orchestrator/learning/` (categorize → staging export → similarity check →
     unified drafts and/or improvement proposals → fixture harness →
     `SANDBOX_TESTED`).
  2. New Skill `skill-learning-loop` documents new-draft and improve-existing paths.
  3. Improvement proposals write under
     `.agent/capabilities/candidates/skill-improvement-proposals/` — never mutate
     live `.cursor/skills/` automatically.
  4. Live Skill promotion still requires `--captain-approved` / Captain-reviewed PR.
  5. Defaults use `--source fixtures`; `ti-cache` / `live` are Captain-local.
  6. M20 deferred for Experience→PROVEN bridge and deeper improvement apply.
- **Consequences:** Sandbox can exercise skill learning end-to-end with evidence;
  Captain remains the live-install gate; CI stays fixture-safe.

## ADR-034: Required sandbox release smokes for closeout (v1.22.0 M18)


- **Status:** Accepted
- **Date:** 2026-09-01
- **Context:** Post-foundation milestones M13–M17 shipped fixture CLIs and sandbox
  refresh rows, but `docs/SANDBOX_VALIDATION.md` accumulated "Pending interactive
  (optional)" rows. Captain locked M18 smokes as **required** for release closeout.
- **Decision:**
  1. Add `orchestrator/release/sandbox_smokes.py` with a release smoke catalog
     (automated fixture CLIs + interactive behavioral checklist rows).
  2. CLIs `run-sandbox-release-smokes.sh` and `validate-sandbox-release-smokes.sh`
     write and gate evidence under `.agent/evidence/release-vX.Y.Z/`.
  3. Expand `docs/evals/SANDBOX_BEHAVIORAL_CHECKLIST.md` with post-foundation item 8.
  4. Integrate smoke gate into `docs/RELEASE_CHECKLIST.md` step 12.
  5. Evidence templates under `.agent/evidence/_templates/sandbox-release-smoke/`.
  6. Consolidate pending sandbox validation rows via M18 automated fixture smokes;
     interactive checklist remains Captain/agent exercised (no LLM-in-CI).
- **Consequences:** Release closeout fails closed without automated + interactive
  smoke evidence. Deterministic smokes run in unit tests; full behavioral checklist
  stays manual in the disposable sandbox.

## ADR-033: Stage 3 context selection + light decomposition hints (v1.21.0 M17)

- **Status:** Accepted
- **Date:** 2026-09-01
- **Context:** M4 shipped Captain-flagged matcher weight apply from Experience routing
  proposals. Plans always included fixed knowledge/TI/experience slices (top_n=5).
  Captains need tunable plan context selection and finer matcher hints without
  auto-apply or unsupervised self-modification.
- **Decision:**
  1. Add **context selection proposals** (`context-selection-proposal`) tuning which
     plan slices appear (knowledge, performance, procedure, artifact, TI, experiences)
     with per-slice `enabled` and `top_n`.
  2. Captain-approved profile stored at `.agent/routing/context-selection-active.json`;
     `build_capability_plan` reads it via `fetch_plan_context_slices`.
  3. CLIs `propose-context-selection.sh` and `apply-context-selection-proposal.sh`
     (explicit only; `captain_approved: true` required).
  4. Add **decomposition hints** on routing proposals — bounded matcher-factor deltas
     (±0.03) derived from successful Experience skill usage; merged on apply.
  5. Share autonomy budget weight-apply counter for context-selection apply.
  6. Extend Skills `bounded-autonomy` and `experience-routing`; no new Skill.
- **Consequences:** Captains can tune plan context slices and light matcher decomposition
  under budget; defaults unchanged until Captain applies proposals.

## ADR-032: Live Hugging Face Hub Technology Intelligence (v1.20.0 M16)

- **Status:** Accepted
- **Date:** 2026-08-31
- **Context:** M10 shipped offline HF model-card TI (`huggingface-file`); M12 shipped
  live npm/PyPI registry TI. Captains need live Hub discovery for ML planning signals
  without live Hub calls in CI or auto-execution of external models.
- **Decision:**
  1. Add `HuggingFaceHubLiveTechnologyIntelligenceProvider` behind explicit
     `COMPASS_TI_PROVIDER=huggingface-hub` (aliases `huggingface-live`, `hf-hub`).
  2. Query the public Hub models API (`/api/models?search=…`); optional
     `COMPASS_HF_HUB_TOKEN` for authenticated requests.
  3. Map Hub JSON to existing `candidate_from_huggingface_shaped` records with
     `discovery_signal: huggingface-hub-live:<model_id>`.
  4. Unit tests inject `http_get`; never call live Hub in CI defaults.
  5. Extend Skill `technology-intelligence-live`; offline `huggingface-file` unchanged.
- **Consequences:** Captains can query live Hub models locally for planning; CI stays
  offline-safe; candidates remain NOT APPROVED FOR EXECUTION.

## ADR-031: Live Notion MCP knowledge ingest with page allowlist (v1.19.0 M15)

- **Status:** Accepted
- **Date:** 2026-08-31
- **Context:** M10 shipped file-export Notion ingest (`export_mode: file`). Captains
  with Notion MCP connected need durable ingest from live page fetches without
  replacing repository authority for plans and approvals.
- **Decision:**
  1. Add explicit CLI `ingest-notion-live.sh` gated by **`.agent/knowledge/notion-allowlist.txt`**
     (one page ID or URL per line).
  2. Provenance **`export_mode: mcp_live`** with `notion_page_id`; file-export path
     unchanged (`export_mode: file`).
  3. Sources: **`cache`** (MCP-fetched markdown in `.agent/knowledge/external/notion-live/`),
     **`fixtures`** (CI offline), **`live`** (JSON payload from Captain MCP session).
  4. Never auto-ingest on workstream close; never ingest pages outside the allowlist.
  5. Extend Skills `external-knowledge-ingest` and `notion-integration`; no new Skill.
- **Consequences:** Captains can MCP-fetch allowlisted pages in Cursor, cache markdown,
  and ingest durably for planning readback; CI remains offline-safe.

## ADR-030: Batch GitHub Star categorization ML pipeline (v1.18.0 M14)

- **Status:** Accepted
- **Date:** 2026-08-31
- **Context:** M7 shipped live Stars TI; M8 shipped offline cache. Captains need
  batch categorization of starred repos for richer planning signals without live
  ML in CI or auto-execution of candidates.
- **Decision:**
  1. Train a lightweight **multinomial Naive Bayes** classifier from **manual label
     fixtures** (`tests/fixtures/ti/github-stars-labels/manual-labels.json`)
     derived from existing curated Stars fixtures.
  2. Batch CLI `categorize-github-stars.sh` writes
     `.agent/ti/github-stars-categorized/categorized.json` (explicit only).
  3. New TI provider `COMPASS_TI_PROVIDER=github-stars-categorized` reads batch
     output offline; never auto-runs batch in hooks/CI.
  4. Categories include `frontend-ui`, `backend-library`, `devtool`, `ml-data`,
     `other`; extensible via manual labels file.
  5. Extend Skill `technology-intelligence-live`; no new Skill required.
- **Consequences:** TI plans can surface category-enriched starred-repo candidates;
  CI uses fixtures; Captain extends manual labels as curation grows.

## ADR-029: Hosted pgvector/Neon knowledge vectors with namespaces (v1.17.0 M13)

- **Status:** Accepted
- **Date:** 2026-08-30
- **Context:** M6–M12 shipped file TF-IDF and optional local dense embeddings.
  Captains need hosted semantic search that scales beyond file indexes while
  keeping CI offline-safe and TF-IDF fallback. Pinecone and Neon/pgvector were
  evaluated on cost for Compass-scale workloads (~2k items, low query volume).
- **Decision:**
  1. Choose **Neon/pgvector** over Pinecone: both are $0 on free tiers today,
     but Pinecone Standard has a **$50/month minimum** once Starter limits are
     exceeded; Neon Launch is pay-as-you-go with no monthly floor.
  2. Ship `PgvectorBackend` with `InMemoryPgvectorBackend` for CI and
     `LivePgvectorBackend` (psycopg; Captain-local) behind
     `COMPASS_VECTOR_PROVIDER=pgvector`.
  3. **Single shared index, namespace per repo** via `COMPASS_VECTOR_NAMESPACE`
     (default: repo directory name).
  4. Explicit sync CLI `sync-knowledge-vector-db.sh`; never auto-sync on close.
  5. Query order: hosted pgvector → file dense → TF-IDF fallback.
  6. New Skill `hosted-vector-db`; extend `embedding-providers` cross-link.
  7. Pinecone remains a viable future second adapter if requirements change.
- **Consequences:** Captain-local hosted semantic search with predictable cost
  curve; CI unchanged; TF-IDF always available. See
  [`docs/integrations/hosted-vector-db.md`](docs/integrations/hosted-vector-db.md).

## ADR-028: Live OpenAI-compatible embeddings, live package-registry TI, soft-hook skip-env (v1.16.0 M12)

- **Status:** Accepted
- **Date:** 2026-08-24
- **Context:** M11 shipped fixture embeddings and file package-registry TI. Captains
  need opt-in live embedding HTTP and live npm/PyPI discovery without CI network.
  Soft-hook skips needed durable env inheritance when Cursor does not forward
  process env (ADR-015 follow-up beyond ADR-016 command-string/marker).
- **Decision:**
  1. Ship `OpenAICompatibleEmbeddingProvider` behind
     `COMPASS_EMBEDDING_PROVIDER=openai-compatible` using
     `COMPASS_EMBEDDING_API_KEY` / `BASE_URL` / `MODEL` (never commit keys).
  2. CI tests use mocked HTTP only; defaults remain `tfidf` / stub TI.
  3. TF-IDF remains fallback on missing dense index or live embed failure.
  4. Ship `PackageRegistryLiveTechnologyIntelligenceProvider` behind
     `COMPASS_TI_PROVIDER=package-registry` for npm + PyPI (Captain local).
  5. Soft hooks honor `.agent/compass-skip.env` (`COMPASS_SKIP_*=1` lines;
     gitignored) in addition to process env, command-string, and marker file.
  6. Extend Skills `embedding-providers` and `package-registry-ti` (no new Skills).
  7. Hosted vector DBs remain deferred.
- **Consequences:** Captain-local live semantic search and package discovery;
  CI stays offline-safe; soft-hook skips work without Cursor env forwarding.

## ADR-027: Fixture embedding protocol and package-registry file TI (v1.15.0 M11)

- **Status:** Accepted
- **Date:** 2026-08-24
- **Context:** M6 shipped TF-IDF vector search; M10 deferred production embeddings
  and package-registry TI. Captains need opt-in dense search and package discovery
  without live HTTP in CI.
- **Decision:**
  1. Ship `EmbeddingProvider` protocol with **fixture-only** dense backend
     (`COMPASS_EMBEDDING_PROVIDER=fixture`); default remains TF-IDF (`tfidf`).
  2. Dense index at `.agent/knowledge/embedding-index.json`; explicit rebuild via
     `rebuild-knowledge-embedding-index.sh`.
  3. **TF-IDF always remains fallback** when dense index missing or provider is
     `tfidf`.
  4. No OpenAI-compatible / live embedding HTTP in M11.
  5. Ship `PackageRegistryFileTechnologyIntelligenceProvider` behind
     `COMPASS_TI_PROVIDER=package-registry-file` (npm/PyPI-shaped fixtures).
  6. Dedicated Skills `embedding-providers` and `package-registry-ti` (38 Skills).
  7. Hosted vector DBs and live registry scrapers remain deferred.
- **Consequences:** Semantic search can opt into dense fixture vectors safely;
  package signals enter TI plans; CI/default stub TI + TF-IDF unchanged.

## ADR-026: External knowledge ingest and Hugging Face file TI (v1.14.0 M10)

- **Status:** Accepted
- **Date:** 2026-08-24
- **Context:** Notion architecture lists Notion, NotebookLM, and Hugging Face as
  TI/knowledge sources. M9 deferred file-export ingest and broader TI providers.
  Live MCP/Hub calls must stay out of CI.
- **Decision:**
  1. Ingest Captain-exported Notion/NotebookLM markdown via explicit CLI
     (`--from-store notion,notebooklm`) into `kind: knowledge` with provenance
     `export_mode: file` (no live MCP pull).
  2. Ship `HuggingFaceFileTechnologyIntelligenceProvider` behind
     `COMPASS_TI_PROVIDER=huggingface-file` (fixtures / local export; no Hub
     network in CI).
  3. TI Stars cache envelope includes `fetched_at` (and legacy `refreshed_at`);
     `refresh-ti-cache.sh --if-stale HOURS` skips network when fresh.
  4. New Skill `external-knowledge-ingest` (36 Skills); extend
     `knowledge-steward` and `technology-intelligence-live`.
  5. Production embeddings and package-registry TI remain deferred.
- **Consequences:** External research becomes durable and queryable; HF signals
  enter candidate promotion; CI/default stub TI unchanged.

## ADR-025: Skill promotion lifecycle completion and Artifact Context (v1.13.0 M9)

- **Status:** Accepted
- **Date:** 2026-08-24
- **Context:** M3 capped candidate promotion at `SANDBOX_TESTED`. Notion §9 item 9
  calls for a full Skill promotion lifecycle. Plans lacked **Artifact Context**
  for the fifth knowledge form.
- **Decision:**
  1. Extend candidate stages through `APPROVED` → `AVAILABLE_SKILL` → `PROVEN_SKILL`.
  2. Require `--captain-approved` for all stages after `SANDBOX_TESTED`.
  3. `AVAILABLE_SKILL` writes install **proposals** under
     `.agent/capabilities/candidates/available-proposals/` — never auto-install
     into `.cursor/skills/`; never set `approved_for_execution: true`.
  4. `PROVEN_SKILL` requires ≥2 successful Experiences referencing the skill slug
     (override via `COMPASS_PROVEN_SUCCESS_THRESHOLD`).
  5. Plan writer always renders **Artifact Context** (`kind: artifact`).
  6. New Skill `skill-lifecycle` (35 Skills); `candidate-promotion` remains the
     pre-sandbox path.
  7. Notion MCP / NotebookLM ingest and production embeddings remain deferred.
- **Consequences:** Candidates can graduate to proven maturity under Captain
  control; Artifact knowledge becomes planning-visible; CI/default stub TI
  unchanged.

## ADR-024: Procedure knowledge ingest and offline TI cache (v1.12.0 M8)

- **Status:** Accepted
- **Date:** 2026-08-24
- **Context:** M5 shipped procedure promotion staging but playbooks were not
  ingested as queryable `kind: procedure` knowledge. M7 shipped live Stars TI
  but deferred offline cache. Plans lacked **Procedure Context** readback.
- **Decision:**
  1. Ingest `playbook.md` from **staging** and **approved** procedure roots via
     explicit CLI (`--from-store procedures`); idempotent `know-proc-*` keys.
  2. Plan writer always renders **Procedure Context** (empty when no matches).
  3. Ship `./scripts/refresh-ti-cache.sh` and separate
     `COMPASS_TI_PROVIDER=github-stars-cached` reading
     `.agent/intelligence/ti-cache/starred-repos.json`.
  4. New Skill `procedure-playbooks` (34 Skills total); extend knowledge-steward
     and technology-intelligence-live.
  5. Production embedding APIs and Notion MCP ingest remain deferred.
- **Consequences:** Third Notion knowledge form becomes planning-visible;
  local TI reuse without repeated gh calls; CI/default stub unchanged.

## ADR-023: Performance knowledge ingest and live GitHub Stars TI (v1.11.0 M7)

- **Status:** Accepted
- **Date:** 2026-08-24
- **Context:** M6 deferred performance-knowledge enrichment and live Technology
  Intelligence. Execution runs ingested as `kind: artifact` with minimal metrics;
  TI remained stub/file-only. Captains need execution-quality readback in plans
  and optional live discovery from starred repos without CI network calls or
  auto-executing external code.
- **Decision:**
  1. Map `ExecutionRun` and enriched `Experience` ingest to **`kind: performance`**
     with optional `performance_metrics` (explicit CLI only; re-ingest overwrites
     `know-run-*` / `know-exp-*` idempotently).
  2. Plan writer always renders **Performance Context** (empty when no matches);
     informational only — no matcher weight changes.
  3. Ship `GithubStarsTechnologyIntelligenceProvider` behind
     `COMPASS_TI_PROVIDER=github-stars` (starred repos only via `gh api user/starred`);
     fail closed without `gh auth`; CI/default remains `stub`.
  4. Golden-recorded fixtures for mapper tests; `./scripts/query-technology-intelligence.sh`
     for explicit Captain queries.
  5. Extend `knowledge-steward` and `candidate-promotion` Skills; add
     `technology-intelligence-live` Skill (33 Skills total).
- **Consequences:** Execution telemetry joins the unified knowledge layer;
  live TI is Captain-gated and demoable locally; safety invariants from M2–M6
  preserved. See
  [`docs/integrations/technology-intelligence.md`](docs/integrations/technology-intelligence.md).

## ADR-020: Persistent-role promotion and bounded Level 3 weight apply (v1.8.0 M4)

- **Status:** Accepted
- **Date:** 2026-08-24
- **Context:** M3 records proficiency and routing proposals but cannot graduate
  specialists or close the learning loop into matcher weights. Architecture
  calls for persistent roles and Stage 3 autonomy without unsupervised self-mod.
- **Decision:**
  1. Persistent-role promotions write **staging drafts + proposals only**;
     landing under `.cursor/agents/` requires a Captain-reviewed PR (no
     `--captain-approved` filesystem copy into live agents).
  2. Matcher weights live in `orchestrator/matcher/weights.json` with defaults
     identical to historical hard-coded `WEIGHTS`.
  3. Bounded Level 3 apply requires `captain_approved: true` on each routing
     proposal, autonomy-budget weight-apply headroom, and an eval gate; audit
     under `.agent/routing/applied/`. `auto_apply` remains `false`.
  4. Assembler may prefer Captain-approved proficient / registry persistent
     roles when reference profiles already exist; staging drafts never override.
  5. Knowledge Steward remains deferred to **M5**.
- **Consequences:** Learning loop can update rankings under explicit Captain
  control; specialist graduation is reviewable via PR; rankings stay
  deterministic at default weights.

## ADR-022: TF-IDF vector Experience store with hybrid knowledge search (v1.10.0 M6)

- **Status:** Accepted
- **Date:** 2026-08-24
- **Context:** M5 shipped keyword-only Knowledge Steward with a NoOp
  `VectorIndexAdapter`. Semantic recall misses related items with low token
  overlap. ADR-021 deferred production vector DB to M6+.
- **Decision:**
  1. Ship stdlib **TF-IDF sparse vector index** at
     `.agent/knowledge/vector-index.json` via `FileVectorIndexAdapter`.
  2. Query supports `keyword`, `vector`, and **`hybrid`** modes; CLI default
     remains `keyword`; plan writer uses **hybrid** when vector index exists.
  3. Vector rebuild is **explicit CLI only** (`rebuild-knowledge-vector-index.sh`
     and `ingest-knowledge.sh --rebuild-vector`).
  4. Missing vector index → vector/hybrid modes degrade to keyword results.
  5. Production embedding APIs and vector DBs remain deferred; adapter boundary
     preserved for future providers.
  6. Performance-knowledge ingest deferred to **M7**.
- **Consequences:** Planning gains semantic recall without CI network deps;
  keyword index remains authoritative fallback; hybrid scores stay informational.

## ADR-021: Knowledge Steward with stdlib keyword index (v1.9.0 M5)

- **Status:** Accepted
- **Date:** 2026-08-24
- **Context:** M1–M4 produce Experiences, evaluations, routing artifacts, and
  markdown ADRs but no unified queryable knowledge layer. Notion architecture
  defines Knowledge Steward and five knowledge forms.
- **Decision:**
  1. Ship `orchestrator/knowledge/` with ingest, keyword index, query, and
     procedure promotion proposals under `.agent/knowledge/`.
  2. Ingestion is **explicit CLI only** — no workstream-close hooks.
  3. Auto-ingest **ADR headings** from `DECISIONS.md` when ingest CLI processes
     that file or `--from-store decisions`.
  4. Capability plans gain informational **Knowledge Context** (no ranking changes).
  5. `VectorIndexAdapter` stub only; production vector DB deferred to M6+.
  6. Procedure promotion = staging + Captain PR only.
  7. Ship Skill + subagent `knowledge-steward`.
- **Consequences:** Planning can surface durable project knowledge with
  provenance; CI stays stdlib-only; vector search remains optional future work.

## ADR-001: Separate control repository

- **Status:** Accepted
- **Date:** 2026-07-10
- **Context:** Workflow rules must not be contaminated by product-specific code.
- **Decision:** Captain's Compass lives in its own GitHub template repository and is installed into product repos via scripts.
- **Consequences:** Product context stays in product repos; workflow updates are versioned centrally.

## ADR-002: Version 0.1 is deliberately minimal

- **Status:** Accepted
- **Date:** 2026-07-10
- **Context:** Full autonomy (hooks, MCP, overnight tasks, every framework) increases failure surface area.
- **Decision:** V0.1 includes five rules, seven Skills, eight agents, templates, install/doctor, one example, and installer tests only.
- **Consequences:** Tech modules, hooks, and MCP arrive in later versions after sandbox proof.

## ADR-003: Approval gate before product changes

- **Status:** Accepted
- **Date:** 2026-07-10
- **Context:** Agents must not implement before the Captain agrees on scope and approach.
- **Decision:** Agents may discover and plan freely; they must not modify product implementation files until IMPLEMENTATION_PLAN.md status is APPROVED with an approval record.
- **Consequences:** Slightly slower start; much safer autonomous execution after approval.

## ADR-004: Local issue/PR fallback when GitHub is unavailable

- **Status:** Accepted
- **Date:** 2026-07-10
- **Context:** Sandbox validation showed the workflow can create branches, rollbacks, and tests without GitHub auth, but cannot open remote PRs.
- **Decision:** When GitHub auth/MCP is unavailable, use a documented local issue placeholder and a PR-ready description. Do not treat missing remote PR creation as a workflow failure.
- **Consequences:** Real issues/PRs require authenticated `gh` and/or GitHub MCP (Stage 1 docs/Skill added in V0.2).

## ADR-005: V0.2 adds GitHub Stage 1, React/Playwright Skills, and first hooks

- **Status:** Accepted
- **Date:** 2026-07-10
- **Context:** V0.1 sandbox passed; design sequence calls for GitHub → Playwright → hooks → React module next.
- **Decision:** Ship V0.2.0 with `github-integration`, `react-engineering`, `playwright-browser-validation`, and the first three hooks (secrets, protected branch, plan approval). Keep hooks fail-open (`failClosed: false`) initially.
- **Consequences:** Stronger enforcement without freezing work if a hook misbehaves; remaining hooks and tech modules deferred to later versions.

## ADR-006: V0.3 adds Node and Postgres/Prisma Skills

- **Status:** Accepted
- **Date:** 2026-07-10
- **Context:** Design roadmap versions Node + PostgreSQL/Prisma as v0.3.0 after React/Playwright.
- **Decision:** Add `node-engineering` and `postgres-prisma` Skills plus integration docs and an illustrative Prisma example schema. Keep them as Skills (not always-on rules).
- **Consequences:** Agents load backend/data guidance only when relevant; production DB access remains approval-gated and out of default agent context.

## ADR-007: Complete the seven-hook safety set in V0.3.1

- **Status:** Accepted
- **Date:** 2026-07-10
- **Context:** Design Part 10 lists seven hooks; V0.2 shipped the first three after sandbox proof.
- **Decision:** Add branch-name, pre-commit formatting, pre-push tests, and PR evidence hooks with fail-open defaults and skip env vars (`COMPASS_SKIP_FORMAT`, `COMPASS_SKIP_TESTS`, `COMPASS_SKIP_PR_EVIDENCE`). Resolve target repos via cwd/`cd` helpers.
- **Consequences:** Stronger local enforcement without freezing cross-repo agent work; skip valves for intentional overrides.

## ADR-008: V0.4 adds Docker and cloud preview Skill

- **Status:** Accepted
- **Date:** 2026-07-10
- **Context:** Design roadmap versions Docker and cloud previews as v0.4.0 after Node/Prisma.
- **Decision:** Add `docker-cloud` Skill focused on containers and preview/staging deploys. Production destructive actions remain Captain-approved and out of default autonomy.
- **Consequences:** Agents can containerize and document preview deploys without gaining production release authority.

## ADR-009: V0.5 adds Linear and Notion MCP Skills without moving approval out of the repo

- **Status:** Accepted
- **Date:** 2026-07-11
- **Context:** Design MCP stages 3–4 cover Linear and Notion after GitHub/Playwright.
- **Decision:** Ship `linear-integration` and `notion-integration` Skills plus setup docs. Repository plans/decisions remain authoritative; Linear/Notion are coordination and research surfaces.
- **Consequences:** Agents can use MCP when configured; offline fallbacks remain valid.

## ADR-010: V0.6 adds Python/ML Skill and explicit Cloud MCP Stage 5 limits

- **Status:** Accepted
- **Date:** 2026-07-11
- **Context:** Design tech-module order places Python/ML after Docker; MCP Stage 5 covers cloud platforms.
- **Decision:** Add `python-ml` Skill plus Stage 5 docs that keep production cloud actions Captain-approved. Also document stacked-PR landing onto `main`.
- **Consequences:** Agents gain ML guidance without expanding production cloud autonomy; release PRs must target `main`.

## ADR-011: V0.7 adds iOS engineering Skill without embedding a full Xcode app

- **Status:** Accepted
- **Date:** 2026-07-11
- **Context:** Design tech-module order places iOS after Python/ML.
- **Decision:** Ship `ios-engineering` Skill and a lightweight example placeholder. Full Xcode projects remain in product repos.
- **Consequences:** Agents get iOS guidance via Skills; the control repo stays free of product app binaries.

## ADR-012: V1.0.0 is the first stable reusable workflow release

- **Status:** Accepted
- **Date:** 2026-07-11
- **Context:** Core gate, hooks, GitHub Stage 1, and major tech Skills are proven; template repo is live.
- **Decision:** Ship 1.0.0 with safe `update.sh` / `uninstall.sh`, upgrading docs, release checklist, and Postgres MCP Stage 6 guidance. Updates still refuse to clobber product memory docs.
- **Consequences:** Product repos can upgrade workflow packages predictably; further modules remain additive minor/major releases.

## ADR-013: V1.1.0 adds Micky-inspired Skills; opensrc is preferred-optional

- **Status:** Accepted
- **Date:** 2026-07-28
- **Context:** Podcast/agentic-engineering tactics (source-as-context, post-feature cleanup, review-fix loops) complement Compass’s control plane. [opensrc](https://github.com/vercel-labs/opensrc) automates dependency source fetch/cache.
- **Decision:** Ship three Skills (`source-code-context`, `code-structure-cleanup`, `review-fix-loop`) as v1.1.0. Prefer opensrc when installed; fall back to Captain-approved `reference/repos/` paths. Do not require opensrc for doctor/install. Code-structure cleanup that touches product files always requires a **separate** approved `IMPLEMENTATION_PLAN.md`.
- **Consequences:** Agents get clearer tactical playbooks without expanding always-on rules; product repos remain usable without the opensrc CLI.

## ADR-014: Critical hooks are fail-closed; autonomy budgets are ledger-backed (v1.2.0)

- **Status:** Accepted
- **Date:** 2026-07-30
- **Context:** ADR-005 kept all hooks fail-open while the harness matured. Production
  harness practice requires safety sensors that do not silently degrade. Autonomy
  budgets existed in design/templates but lacked a Skill and on-disk ledger.
  Control-repo regressions had no CI gate.
- **Decision:**
  1. Set `failClosed: true` for `secret-protection`, `protected-branch`, and
     `plan-approval-check`. Keep soft hooks (`branch-name-validation`,
     `pre-commit-formatting`, `pre-push-tests`, `pr-evidence-validation`)
     fail-open.
  2. Ship `autonomy-budget` Skill, Markdown ledger + Budget Stop Report templates,
     installer `.agent/budgets/` layout, and a one-line always-on pointer in the
     validation rule. Budget enforcement remains agent-procedural (Cursor does not
     expose spend/iteration counters to hooks).
  3. Add control-repo GitHub Actions CI running `doctor.sh` and `tests/run.sh`.
  4. Ship as minor version **1.2.0**. This supersedes the fail-open stance of
     ADR-005 **for critical hooks only**.
- **Consequences:** Safer default deny when critical hooks fail; product repos
  gain budget templates on install/update; PRs to this control repo get automated
  harness checks. Soft-hook friction remains opt-out via existing `COMPASS_SKIP_*`
  env vars.

## ADR-015: P1 phase commands, evidence matrix, multi-runtime pointers (v1.3.0)

- **Status:** Accepted
- **Date:** 2026-07-30
- **Context:** Operators re-entered phases via free-form chat; evidence expectations
  were unstructured; teams compose Cursor with Claude Code / Codex.
- **Decision:**
  1. Ship six Cursor slash commands as thin Markdown prompts wrapping existing
     Skills (approval gate unchanged).
  2. Add `docs/EVIDENCE_MATRIX.md` and wire plan/TESTING/hooks docs to it; keep
     PR-evidence hook soft/fail-open.
  3. Keep `AGENTS.md` canonical; install thin `CLAUDE.md` only when missing;
     document multi-runtime composition without policy forks.
- **Consequences:** Clearer phase entry points and validation expectations;
  Claude Code users get a pointer without overwriting custom `CLAUDE.md`.
  Soft-hook `COMPASS_SKIP_*` env inheritance remains a deferred follow-up.

## ADR-016: P2 evals, harness GC, sessions, supply-chain, soft-hook skips (v1.4.0)

- **Status:** Accepted
- **Date:** 2026-07-30
- **Context:** Production harness practice needs deterministic sensors, drift GC,
  light observability, supply-chain caution, and soft-hook skips that work when
  Cursor does not forward shell environment variables to hook processes.
- **Decision:**
  1. Ship `tests/evals/run.sh` (deterministic) + manual sandbox behavioral checklist;
     no LLM-in-CI.
  2. Add `harness-gc` and `dependency-supply-chain` Skills; young-package thresholds
     are **labeled guidance** only.
  3. Human session notes under `.agent/sessions/`; machine traces under `.agent/runs/`.
  4. Soft hooks honor env, command-string `COMPASS_SKIP_*=1`, or `.agent/COMPASS_SKIP_HOOKS`.
  5. Add structural-test examples under `examples/structural-tests/`.
- **Consequences:** Stronger regression signal and clearer agent procedures without
  expanding always-on rules; Captains retain judgment on young dependencies.

## ADR-019: Evaluator, experience routing proposals, and dual promotion ceilings (v1.7.0 M3)

- **Status:** Accepted
- **Date:** 2026-08-24
- **Context:** M2 records Experiences but does not influence routing. Candidate
  promotion stopped at ANALYZED. Architecture calls for a Captain Compass
  Evaluator and experience-based scheduling without Level 3 autonomy.
- **Decision:**
  1. Ship Skill + CLI `compass-evaluator` / `run-evaluation.sh` and Cursor
     subagent `.cursor/agents/compass-evaluator.md` for bounded experiments
     under `.agent/evaluations/`.
  2. Experience-based routing writes **proposals only**
     (`auto_apply: false`); matcher `WEIGHTS` never mutate from proposals in M3.
  3. Candidate lifecycle ceiling is `SANDBOX_TESTED` (evidence-gated
     `SECURITY_REVIEWED` / `SANDBOX_TESTED`). Live Skills still need Captain PR.
  4. Separate Captain-approved **subagent proficiency / classification** metadata
     under `.agent/agents/proficiency/` tracks proficiency after Skill training —
     not silent persistent-role promotion.
- **Consequences:** Learning loop becomes readable and reviewable; rankings stay
  deterministic by default; subagent proficiency is auditable.

## ADR-018: Execution telemetry, file TI, and Experience dual-path (v1.6.0 M2)

- **Status:** Accepted
- **Date:** 2026-08-23
- **Context:** Milestone 1 left `ExecutionRun` unpopulated, Technology Intelligence
  as an empty stub, and candidate promotion as documentation only. Captains need
  post-execution learning without enabling live Stars APIs in CI or auto-executing
  external candidates.
- **Decision:**
  1. Write schema-valid `ExecutionRun` + `Experience` artifacts via
     `orchestrator/telemetry/` and `scripts/record-execution-run.sh` at workstream
     close (`execution-telemetry` Skill). Runtime JSON under `.agent/experience/`
     is gitignored; commit Experience samples in **control-repo tests/fixtures**
     by default.
  2. Ship Skill `experience-skill-training`: import an Experience from a product
     repo → draft Skill under control-repo staging → run control-repo tests →
     Captain-approved PR only (never auto-land into `.cursor/skills/`).
  3. Add `FileTechnologyIntelligenceProvider` behind `COMPASS_TI_PROVIDER=file`
     (default remains `stub`). Fixtures are **redacted Stars-shaped** offline
     samples — no live network TI in CI.
  4. Candidate promotion advances `DISCOVERED → ANALYZED` and may open a
     **Captain-approved Skill sidecar PR**; `approved_for_execution` stays
     `false`; never auto-merge or auto-execute.
- **Consequences:** Planning can learn from closed workstreams; TI is demoable
  offline; promotion remains Captain-gated. See
  [`docs/integrations/technology-intelligence.md`](docs/integrations/technology-intelligence.md).

## ADR-017: Skill capability metadata uses sidecar files (v1.5.0 M1)

- **Status:** Accepted
- **Date:** 2026-08-19
- **Context:** Milestone 1 requires machine-readable capability metadata on Compass
  Skills. Metadata could live in extended `SKILL.md` frontmatter or a separate file.
  Skills must remain backwards compatible with Cursor loading, `doctor.sh`, and
  install/update directory copies.
- **Decision:**
  1. Add optional `capability.yaml` sidecar alongside each Skill directory
     (`.cursor/skills/<slug>/capability.yaml`).
  2. Keep `SKILL.md` frontmatter limited to `name` and `description`.
  3. Registry compiler treats sidecar as authoritative when present; otherwise
     infers minimal metadata with a warning (`provenance.inferred: true`).
  4. Enforce `capability.id` equals Skill frontmatter `name` at compile time.
  5. Extract reference agent routing metadata to
     `orchestrator/reference-profiles/*.json` — do not bloat agent Markdown
     frontmatter.
  6. Reject hybrid frontmatter + sidecar dual-authoring (single source of truth).
- **Consequences:** Clean separation of procedure vs routing; safe validation;
  install/update unchanged; M1 ships sidecars for all 24 control-repo Skills.
  See [`docs/design/CAPABILITY_METADATA_SIDECAR_VS_FRONTMATTER.md`](docs/design/CAPABILITY_METADATA_SIDECAR_VS_FRONTMATTER.md).
