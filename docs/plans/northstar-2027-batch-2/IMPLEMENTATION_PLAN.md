# NorthStar 2027 Batch 2 — Implementation Plan

- Plan ID: `northstar-2027-batch-2`
- Status: **APPROVED**
  Approved by Captain on 2026-12-25 in the coordinating thread; closeout PR for #437.
- Batch rollback tag: `rollback/pre-northstar-2027-batch-2` @ `14c2929`
- Track D closeout rollback tag: `rollback/pre-batch2-closeout` @ `7f08f6b`

## Merged tracks

| Track | Milestone | Issue | PR | Merge SHA | Merged (UTC) | Provider / Model | Tests |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A | M5 T3 Bridge | #431 | [#434](https://github.com/loganware05/captains-compass-cursor/pull/434) | `3e4a9b0` | `2026-12-25T06:26:06Z` | `codex` / `gpt-6.3-astra` (`medium`) | 50 |
| C | M8 Domain SDK | #433 | [#435](https://github.com/loganware05/captains-compass-cursor/pull/435) | `9f4d009` | `2026-12-25T06:26:23Z` | `antigravity` / `gemini-helium` (`high`) | 29 |
| B | M7 Outcome Calibration | #432 | [#436](https://github.com/loganware05/captains-compass-cursor/pull/436) | `7f08f6b` | `2026-12-25T06:26:39Z` | `antigravity` / `gemini-helium` (`high`) | 22 |

All three tracks ran with zero file overlap (`OVERLAP_ANY=False`) and merged conflict-free within ~33 seconds with zero rebases.

## Quota spend

- **Cursor:** `monthly-other` **0.0 pts spent** (`66.8%` untouched)
- **Antigravity:** `gemini-5h` 55.7% → 54.4%, `gemini-weekly` 88.9% → 87.8%
- **Codex:** one-time Captain weekly-reset override for Track A; cache stale at `02:37:58Z` (`primary` 97.0%, `secondary` 47.0%)

## Track D closeout & unified CLI wiring (#437)

Track D (`feat/437-batch2-closeout`) wires the thin, read-only, profile-bypassing `scripts/northstar` dispatchers:

- `northstar bridge watch ...` → `orchestrator.bridge.watch:main` (`bridge snapshot` and other `bridge` subcommands unchanged)
- `northstar portfolio status ...` → `orchestrator.portfolio.coordinator:main`
- `northstar calibrate report ...` → `orchestrator.calibration.scorer:main`
- `northstar domain list [--json]` → fixture domain registry `capabilities_matrix()` (`disabled_by_default`)

Updates `PROGRESS.md`, `TESTING.md`, `docs/INDEX.md`, `DECISIONS.md` (ADR-128), adds `tests/orchestrator/test_northstar_batch2_cli.py`, records closeout evidence under `.agent/`, and runs the full integrated validation suite (`doctor.sh`, `tests/run.sh`, `tests/evals/run.sh`) with `.agent` inventory guard.

## Guides

- [Multi-Model T3 Bridge](../../guides/multi-model-t3-bridge.md)
- [Outcome Calibration](../../guides/outcome-calibration.md)
- [Domain SDK](../../guides/domain-sdk.md)
