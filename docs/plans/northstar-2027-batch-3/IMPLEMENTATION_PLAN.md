# NorthStar 2027 Batch 3 — Implementation Plan

- Plan ID: `northstar-2027-batch-3`
- Status: **APPROVED**
  Approved by Captain on 2026-12-25 in the coordinating thread; closeout PR for #445.
- Batch rollback tag: `rollback/pre-northstar-2027-batch-3` @ `228093c`
- Track D closeout rollback tag: `rollback/pre-batch3-closeout` @ `c8970e8`

## Merged tracks

| Track | Milestone | Issue | PR | Merge SHA | Merged (UTC) | Provider / Model | Validation |
| --- | --- | --- | --- | --- | --- | --- | --- |
| C | M8 Domain Manifest | #441 | [#442](https://github.com/loganware05/captains-compass-cursor/pull/442) | `45e1bfb` | `2026-12-25T06:45:59Z` | `antigravity` / `gemini-helium` (`high`) | 41 targeted tests (`test_domain_manifest` + `test_domain_sdk`) |
| B | M5 Dispatch Receipts | #440 | [#443](https://github.com/loganware05/captains-compass-cursor/pull/443) | `f0f0b8e` | `2026-12-25T06:46:11Z` | `antigravity` / `gemini-helium` (`high`) | 16 new receipt tests (47/47 combined w/ `test_multi_model_execution`) |
| A | M4 Mission Control | #439 | [#444](https://github.com/loganware05/captains-compass-cursor/pull/444) | `c8970e8` | `2026-12-25T06:46:22Z` | `codex` / `gpt-6.3-astra` (`medium`) | 20 targeted tests (mission control, bridge, watch) |

All three tracks ran with zero file overlap (`OVERLAP_ANY=False`) and merged conflict-free within ~23 seconds with zero rebases.

## Cumulative Batches 1–3 summary

- **9/9 parallel feature PRs** merged conflict-free across 3 waves (`#426`, `#427`, `#428`, `#434`, `#435`, `#436`, `#442`, `#443`, `#444`).
- `OVERLAP_ANY=False` and zero rebases in every wave.
- Consolidated into 3 closeout PRs (`#429`, `#438`, `#445`).

## Track D closeout, CLI wiring & calibration fixture (#445)

Track D (`feat/445-batch3-closeout`) wires the thin, read-only, profile-bypassing `scripts/northstar` dispatchers:

- `northstar bridge mission-control ...` → `orchestrator.bridge.mission_control:main` (`bridge snapshot` and `bridge watch` unchanged)
- `northstar exec verify-receipt ...` → `orchestrator.execution.receipts:main` with `"verify"` prepended (fail-closed exit 2 otherwise)
- `northstar domain audit ...` → `orchestrator.domain_sdk.manifest:main` (`domain list` unchanged; fail-closed exit 2 otherwise)

Adds the factual Batch 1–3 outcome calibration fixture (`tests/fixtures/calibration/northstar-2027-batches.json`) with `null` for unmeasured or shared per-PR metrics, adds `tests/orchestrator/test_northstar_batch3_cli.py`, updates `PROGRESS.md`, `TESTING.md`, `docs/INDEX.md`, `DECISIONS.md` (ADR-129), records closeout evidence under `.agent/`, and runs the full integrated validation suite (`doctor.sh`, `tests/run.sh`, `tests/evals/run.sh`) with `.agent` inventory guard.

## Guides

- [Mission Control](../../guides/mission-control.md)
- [Execution Receipts](../../guides/execution-receipts.md)
- [Domain Manifest](../../guides/domain-manifest.md)
