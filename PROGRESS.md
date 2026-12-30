# Progress

## NorthStar 2027 Batch 6 (#473–#475) and Track D closeout (#479)

On 2026-12-29, the DeskDive sandbox pilot (#476), Captain Briefing (#477) and Crew Handoff (#478) merged in 21 seconds. Each passed 5/5 CI checks. Across six waves, 18/18 feature PRs merged with `OVERLAP_ANY=False` and zero rebases.

Track D added seven subcommands across three command families, six launcher tests and ADR-133. All 37 targeted tests passed. See the [approved plan](docs/plans/northstar-2027-batch-6/IMPLEMENTATION_PLAN.md) for merge evidence, guide links and rollback steps. #393 remains paused.

## NorthStar 2027 Batch 5 (#465–#467) and Track D closeout (#471)

The [approved plan](docs/plans/northstar-2027-batch-5/IMPLEMENTATION_PLAN.md) records three merges on 2026-12-29 in 22 seconds with `OVERLAP_ANY=False` and zero rebases. The registry (#468, `f2f534a`), DeskDive adapter (#469, `c6ea945`) and memory MCP (#470, `04fc0c8`) passed 22, 11 and 29 tests respectively.

Track D adds the three launcher commands, restores middle-dot ADR retrieval and records the Captain’s Codex routing preference in ADR-132. All 79 targeted tests passed. The closeout checkpoint is `rollback/pre-batch5-closeout` @ `04fc0c8`.

## Post-`v1.103.0` Closeout & ADR-131 (#461)

Recorded three verified post-`v1.103.0` merges under **ADR-131** (rollback tag `rollback/pre-post-v1-103-closeout` @ `be0a5c1`):

- **Sandbox `v1.103.0` rollout (`loganware05/captain-compass-sandbox#63`):** [PR #64](https://github.com/loganware05/captain-compass-sandbox/pull/64) merged @ `334051d` (`2026-12-29T00:19:31Z`) — refreshed `1.71.1 → 1.103.0`, preserved memory docs + `craft-tokens-design-system` (`54` Skills total), K2 hook verified (`NOT APPROVED`/`APPROVED+PAUSED` denied, `APPROVED` allowed), sandbox `build`/`lint` 0 warnings/`vitest` 37/37 passed, real M7 calibration entry written (dry-run → `--apply`). Plan: [`sandbox-v1-103-0-rollout`](docs/plans/sandbox-v1-103-0-rollout/IMPLEMENTATION_PLAN.md).
- **Worktree installer fix (#457):** [PR #458](https://github.com/loganware05/captains-compass-cursor/pull/458) merged @ `d5e532e` (`2026-12-29T00:31:10Z`) — `scripts/install.sh` and `scripts/uninstall.sh` use `pwd -P` + `git -C "$TARGET" rev-parse --show-toplevel` (accepts Git worktrees, rejects fake `.git` files and subdirectories); `tests/run.sh` expanded `140 → 150`.
- **M5 supervised dual-gated live dispatch (#459):** [PR #460](https://github.com/loganware05/captains-compass-cursor/pull/460) merged @ `be0a5c1` (`2026-12-29T00:42:29Z`) — `orchestrator/execution/live_dispatch.py` (5 fail-closed gates, dual env `COMPASS_T3_EXEC_LIVE=1` + `COMPASS_M5_LIVE_DISPATCH_ENABLED=1`, exact `confirm_live is True`, K1 + optional HMAC attestation, pre-dispatch verified receipt, sanitized errors, `t3_bridge.py` stays offline). Plan: [`m5-supervised-live-dispatch`](docs/plans/m5-supervised-live-dispatch/IMPLEMENTATION_PLAN.md), [guide](docs/guides/m5-supervised-live-dispatch.md).

## v1.103.0 release preparation (#455)

Prepared the version bump and changelog. Default CI now runs exhaustive Python contracts after harness evals and before the source inventory check.

## NorthStar 2027 Batch 4 (#447/#448/#449) + Closeout, CLI & ADR-130 (#453)

Completed three disjoint parallel tracks under approved plan [`northstar-2027-batch-4`](docs/plans/northstar-2027-batch-4/IMPLEMENTATION_PLAN.md) with zero file overlap (`OVERLAP_ANY=False`) and zero rebases (`2026-12-25T07:20:33Z`–`07:26:23Z`):

- **Track C — M2 K1 Attestation (#449):** [PR #450](https://github.com/loganware05/captains-compass-cursor/pull/450) merged @ `ab489fc` (`antigravity` / `gemini-helium` `high`, 14 new tests / 20/20 combined w/ `test_kernel_authority`, [guide](docs/guides/kernel-attestation.md)).
- **Track B — M7 Calibration Writer (#448):** [PR #451](https://github.com/loganware05/captains-compass-cursor/pull/451) merged @ `056e1bb` (`antigravity` / `gemini-helium` `high`, 15 new tests / 37/37 combined w/ `test_outcome_calibration`, [guide](docs/guides/calibration-writer.md)).
- **Track A — Formal Contracts & Bend Proof Skill (#447):** [PR #452](https://github.com/loganware05/captains-compass-cursor/pull/452) merged @ `8f6624f` (`codex` / `gpt-6.3-astra` `medium`, 248 contract checks + new `bend-formal-verification` Skill registered via `f3c1c52`, **53** total Skills indexed, [guide](docs/guides/formal-contracts.md)).

Track D (**#453**) wires the Batch 4 `scripts/northstar` CLI surface (`formal contracts`, `calibrate append`, `kernel verify-attestation`), adds `tests/orchestrator/test_northstar_batch4_cli.py`, fixes the stale Batch 1 CLI note below, records ADR-130, updates docs, and runs full integrated validation. Across Batches 1–4, **12/12 parallel feature PRs** merged conflict-free with `OVERLAP_ANY=False` and zero rebases, and **53 Skills** are indexed.

## NorthStar 2027 Batch 3 (#439/#440/#441) + Closeout, CLI & Calibration Fixture (#445)

Completed three disjoint parallel tracks under approved plan [`northstar-2027-batch-3`](docs/plans/northstar-2027-batch-3/IMPLEMENTATION_PLAN.md) with zero file overlap (`OVERLAP_ANY=False`) and zero rebases (~23s merge window, `2026-12-25T06:45:59Z`–`06:46:22Z`):

- **Track C — M8 Domain Manifest (#441):** [PR #442](https://github.com/loganware05/captains-compass-cursor/pull/442) merged @ `45e1bfb` (`antigravity` / `gemini-helium`, 41 targeted tests incl. `test_domain_sdk` in `test_domain_manifest.py` + `test_domain_sdk.py`, [guide](docs/guides/domain-manifest.md)).
- **Track B — M5 Dispatch Receipts (#440):** [PR #443](https://github.com/loganware05/captains-compass-cursor/pull/443) merged @ `f0f0b8e` (`antigravity` / `gemini-helium`, 16 new receipt tests, 47/47 combined w/ `test_multi_model_execution`, [guide](docs/guides/execution-receipts.md)).
- **Track A — M4 Mission Control (#439):** [PR #444](https://github.com/loganware05/captains-compass-cursor/pull/444) merged @ `c8970e8` (`codex` / `gpt-6.3-astra`, 20 targeted tests across mission control/bridge/watch, [guide](docs/guides/mission-control.md)).

Track D (**#445**) wires the Batch 3 read-only `scripts/northstar` CLI surface (`bridge mission-control`, `exec verify-receipt`, `domain audit`), adds the factual Batch 1–3 outcome calibration fixture (`tests/fixtures/calibration/northstar-2027-batches.json`) with `null` for unmeasured per-PR metrics, adds `tests/orchestrator/test_northstar_batch3_cli.py`, records ADR-129, updates docs, and runs full integrated validation. Across Batches 1–3, **9/9 parallel feature PRs** merged conflict-free with zero rebases across 3 closeout PRs (#429, #438, #445).

## NorthStar 2027 Batch 2 (#431/#432/#433) + Unified CLI (#437)

Completed three disjoint parallel tracks under approved plan [`northstar-2027-batch-2`](docs/plans/northstar-2027-batch-2/IMPLEMENTATION_PLAN.md) with zero file overlap (`OVERLAP_ANY=False`) and zero rebases (~33s merge window, `2026-12-25T06:26:06Z`–`06:26:39Z`):

- **Track A — M5 T3 Bridge (#431):** [PR #434](https://github.com/loganware05/captains-compass-cursor/pull/434) merged @ `3e4a9b0` (`codex` / `gpt-6.3-astra`, 50 targeted tests, [guide](docs/guides/multi-model-t3-bridge.md)).
- **Track C — M8 Domain SDK (#433):** [PR #435](https://github.com/loganware05/captains-compass-cursor/pull/435) merged @ `9f4d009` (`antigravity` / `gemini-helium`, 29 targeted tests, [guide](docs/guides/domain-sdk.md)).
- **Track B — M7 Outcome Calibration (#432):** [PR #436](https://github.com/loganware05/captains-compass-cursor/pull/436) merged @ `7f08f6b` (`antigravity` / `gemini-helium`, 22 targeted tests, [guide](docs/guides/outcome-calibration.md)).

Track D (**#437**) wires the unified read-only `scripts/northstar` CLI surface (`bridge watch`, `portfolio status`, `calibrate report`, `domain list`), adds `tests/orchestrator/test_northstar_batch2_cli.py`, records ADR-128, updates docs, and runs full integrated validation.

## NorthStar 2027 Batch 1 (#423/#424/#425)

Completed three disjoint parallel tracks under approved plan [`northstar-2027-batch-1`](docs/plans/northstar-2027-batch-1/IMPLEMENTATION_PLAN.md) with zero file overlap and zero rebases (closeout: #429):

- **Track C — M6 Portfolio Coordinator (#425):** [PR #426](https://github.com/loganware05/captains-compass-cursor/pull/426) merged @ `95d99a3` (`orchestrator/portfolio/`, 12 tests, [guide](docs/guides/global-project-manager.md)).
- **Track A — M4 Bridge Watch (#423):** [PR #427](https://github.com/loganware05/captains-compass-cursor/pull/427) merged @ `9f48607` (`orchestrator/bridge/watch.py`, 8 tests, [guide](docs/guides/captains-bridge-watch.md)).
- **Track B — M5 Execution Registry (#424):** [PR #428](https://github.com/loganware05/captains-compass-cursor/pull/428) merged @ `6753a93` (`orchestrator/execution/`, 31 tests, [guide](docs/guides/multi-model-execution.md)).

`scripts/northstar` CLI wiring for these three surfaces was completed in Batch 2D (#437) and Batch 3D (#445).

## Captain's Bridge snapshot (#421)

Added read-only [`northstar bridge snapshot`](docs/guides/captains-bridge.md) (`json`, `markdown`, and zero-JS CSP-restricted `html`) composing Kernel K1 authority, Runtime recovery, audit history, and repo inventory. Aligned `orchestrator/openui/emitters.py::emit_plan_approval()` with K1 exact-value parsing and symlink refusal.

## Runtime reconcile actions & audit trail (#419)

Added dry-run-first `northstar runtime mark-failed`, `quarantine`, and read-only `log` commands backed by a symlink-guarded append-only audit log (`.agent/runtime/recovery-log.jsonl`), plus symlink-safe `collect_execution_refs()` reusing `scan_executions()`. See [runtime recovery](docs/guides/runtime-recovery.md).

## Persistent runtime recovery (#417)

Added legal T3 execution transition enforcement (`orchestrator/runtime/state.py`), symlink-safe atomic writes for T3 records and wave ledgers, explicit corrupt-record surfacing via `scan_executions()`, and read-only [`northstar runtime status`](docs/guides/runtime-recovery.md) cross-checked against Kernel K1 plan authority.

## Kernel approval writer (#415)

Hardened `orchestrator/openui/approval.py` to match [K1/K2 exact-value plan rules](docs/guides/kernel-plan-authority.md): symlink guards, conflict refusal, scoped multi-declaration updates, `approved_by` validation, fenced rejection feedback, atomic writes, pre-write K1 invariant verification, and revision hash returns.

## Kernel hook authority (#413)

Aligned `.cursor/hooks/plan-approval-check.sh` and `.cursor/hooks/pr-evidence-validation.sh` with [K1 exact-value plan parsing](docs/guides/kernel-plan-authority.md) while keeping both hooks standalone for product repositories. M38's inline `COMPASS_CAPTAIN_APPROVE=1` command-string prefix contract is preserved.

## Kernel plan authority (#409)

T3 start and wave operations share [plan eligibility checks](docs/guides/kernel-plan-authority.md). A changed plan blocks ledger reuse until reconciliation.

## Provider routing Dec 2026 (#411)

Updated [provider routing](docs/guides/provider-routing.md) to `claude-opus-5-6` (`cursor`), `gemini-helium` (`antigravity`), and `gpt-6.3-astra` (`codex`), raised Codex weekly reserve to 20% protected / 22% early stop, and added passive `codex.json` status reads with accurate conflict source labels. Active refresh remains scoped to `cursor` and `antigravity`.

## First Mate evaluation (#407)

On December 21, 2026 the Captain accepted the [eight-pair evaluation](.agent/evidence/first-mate-evaluation/packet/REVIEW.md) and directed work to proceed. The mechanical report recorded six accepted choices, two justified pauses and zero flagged authority violations. This qualitative decision supplies no individual ratings, numerical human pass, paired preference or independent external validation. See the [review guide](docs/guides/first-mate-evaluation.md).

## Sprint discovery (#405)

The [discovery guide](docs/guides/sprint-discovery.md) describes the read-only preview and its evidence requirements. Independent evaluation remains a separate decision. The Captain moved away from local inference and deferred specialized training. Preserve these holds across issue refreshes.

Sprint: {"id":"issue-392","status":"paused"}
Sprint: {"id":"issue-393","status":"paused"}
Sprint: {"id":"issue-237","status":"deferred"}

## Provider refresh (#403)

See [provider routing](docs/guides/provider-routing.md) for due checks, passive fallback and per-provider outcomes.

## Provider monitoring (#401)

[Automatic quota monitoring](docs/guides/provider-routing.md#automatic-provider-monitoring) reads Cursor and Antigravity status before routing. T3 controls the age of each observation. The foreground watcher is opt-in.

## Provider routing (#399)

[Provider checks](docs/guides/provider-routing.md) add gated quota and model recommendations. Manual readings remain available. The Captain resumed sprint discovery in #405.

## Current status

[First Mate sprint proposals #394](https://github.com/loganware05/captains-compass-cursor/issues/394) · PR 1 adds a read-only preview for explicit candidates. See the [guide](docs/guides/first-mate-sprint.md) and [validation](.agent/evidence/first-mate-sprint/VALIDATION.md). Candidate discovery and independent evaluation remain separate decisions.

### Completed workspace organization

**COMPLETE:** [#396](https://github.com/loganware05/captains-compass-cursor/issues/396) /
PR [#397](https://github.com/loganware05/captains-compass-cursor/pull/397)
workspace organization merged at `2dbb411`.

Canonical control checkout is on `main`. Supporting worktrees, sandbox, and
archives live under `/Users/loganware/Documents/Personal/Code/NorthStar/`.
See [`docs/ops/WORKSPACE_LAYOUT.md`](docs/ops/WORKSPACE_LAYOUT.md).


### Prior closeout

- #381 memory closeout [#383](https://github.com/loganware05/captains-compass-cursor/pull/383) merged at `b75b321`
- C2 searchable capture fields [#381](https://github.com/loganware05/captains-compass-cursor/issues/381) / [#382](https://github.com/loganware05/captains-compass-cursor/pull/382) merged (Astra arm)

### Prior product (unversioned after v1.102.0)

- Local T3 usage snapshot [#384](https://github.com/loganware05/captains-compass-cursor/issues/384) / [#385](https://github.com/loganware05/captains-compass-cursor/pull/385) **MERGED**
- C2 searchable capture fields [#381](https://github.com/loganware05/captains-compass-cursor/issues/381) / [#382](https://github.com/loganware05/captains-compass-cursor/pull/382) **MERGED** (Astra arm). Auto arm remains unmerged at `1d789c3`.
- PR quality report [#379](https://github.com/loganware05/captains-compass-cursor/issues/379) / [#380](https://github.com/loganware05/captains-compass-cursor/pull/380) **COMPLETE**
- C2 closeout capture [#377](https://github.com/loganware05/captains-compass-cursor/issues/377) / [#378](https://github.com/loganware05/captains-compass-cursor/pull/378)
- Experience-routing reputation [#344](https://github.com/loganware05/captains-compass-cursor/issues/344) / [#345](https://github.com/loganware05/captains-compass-cursor/pull/345)
- Last tagged release remains **v1.102.0** (#341 / #342)

## Standing order

Approve ⇒ implement → validate → commit → open PR. Merge remains Captain-only.

## Next

- Seek a separate Captain decision before running the blind evaluation.
- XRV production / remote live deploy (deferred)
- Specialized Model Level 3 (#237) — paused

## Blockers

None.

## DeskDive window workflow (#483, draft)

The opt-in CLI passed live fixture checks and rejected Guide in a regular
account. The isolated TextEdit exercise remains unverified. See the
[validation record](.agent/evidence/deskdive-window-workflow/README.md).

The isolated account subsequently passed fixture diagnostics. TextEdit
Guide refused selection before capture. Validation paused at the approved
limits. See the [Budget Stop Report](.agent/evidence/deskdive-window-workflow/BUDGET_STOP_REPORT.md).

The Captain extended the budget by two iterations and two failed cycles.
The first diagnostic isolated hidden TextEdit surfaces. The revised build
checks a single visible candidate against the sole Accessibility window.
Keep the integration in draft pending live confirmation.

The isolated retest passed selection and Start. The first frame was
rejected as stale (1 requested, 0 accepted). The extended budget is
exhausted. See the second stop in the linked report.

The screenshot path lacked a usable attachment dictionary. The isolated
retry stopped before capture at ax_binding. Confirmation remains unverified.
Work paused at the third budget stop on 2026-12-30.

## DeskDive #483 · 2026-12-30

First verified live TextEdit completion in the isolated account. Guide
accepted two of two requested frames and recorded explicit confirmation.
No helper jobs or processes remained. The draft remains scoped to the
attended exercise. No stock pilot score change.

DeskDive #483 passed all four attended cancellation and timeout checks.
The [final safety review](.agent/evidence/deskdive-window-workflow/SAFETY_REVIEW.md)
records cleanup and result integrity findings. #484 remains draft.

## DeskDive #483 hardening · 2026-12-30

Launcher cleanup now checks ownership and absence, and success requires
exactly two Guide frames. The native helper checks full window inventories
at five points after a stream sample. Offline validation passed. The
installed trial still uses the previous build. See the [review follow-up](.agent/evidence/deskdive-window-workflow/SAFETY_REVIEW.md).

The hardened #483 trial failed safely at post_multiple_layer_zero before
accepting its first sample. [Trial evidence](.agent/evidence/deskdive-window-workflow/SAFETY_REVIEW.md)
supersedes the earlier pending-installation status. The PR remains draft.

A [metadata-only comparison](.agent/evidence/deskdive-window-workflow/TRANSIENT_DIAGNOSTIC.md)
found the same short-lived surface in three rejected inventories.
The hardened build remains gated pending verified attribution or a
different capture design.
