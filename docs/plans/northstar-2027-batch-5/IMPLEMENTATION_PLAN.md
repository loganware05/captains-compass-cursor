# NorthStar 2027 Batch 5 — Implementation Plan

- Plan ID: `northstar-2027-batch-5`
- Status: **APPROVED**
  Approved by Captain on 2026-12-29 in the coordinating thread for Tracks A–D.
- Batch rollback tag: `rollback/pre-northstar-2027-batch-5` @ `5095d74`
- Track D closeout rollback tag: `rollback/pre-batch5-closeout` @ `04fc0c8`

Keep memory local and portable across providers, compare challengers against measured outcomes, and verify DeskDive offline before any live pilot.

## Merged tracks

| Track | Milestone | Issue | PR | Merge SHA | Merged (UTC) | Provider / Model | Files | Validation |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B | Model Experiment Registry | #466 | [#468](https://github.com/loganware05/captains-compass-cursor/pull/468) | `f2f534aeb83afa810415dad4e9465ef803fd128d` | `2026-12-29T07:32:57Z` | `antigravity` / `gemini-helium` (high) | 7 | 22 passed |
| C | DeskDive v0.5.2 adapter and boundary | #467 | [#469](https://github.com/loganware05/captains-compass-cursor/pull/469) | `c6ea9458a16d1af46e8f2b48a87cb29a624a52b7` | `2026-12-29T07:33:08Z` | `codex` / `gpt-6.3-astra` (medium) | 8 | 11 passed |
| A | Shared Memory MCP v0 and Obsidian mirror | #465 | [#470](https://github.com/loganware05/captains-compass-cursor/pull/470) | `04fc0c82c8d2693cb49e1133f1e971be37e8e1c5` | `2026-12-29T07:33:19Z` | `cursor` / `claude-opus-5-6` (medium) | 6 | 29 new tests passed, `tests/run.sh` 150/150 |

All three merged in 22 seconds with zero rebases and no file overlap (`OVERLAP_ANY=False`).

## Passive quota observations

Remaining capacity before launch and after Tracks A–C includes background usage. These snapshots do not measure individual PR costs.

| Provider | Windows | Before | After |
| --- | --- | --- | --- |
| antigravity | short / weekly | 94.7% / 92.9% | 89.9% / 91.2% |
| codex | short / weekly | 100.0% / 99.0% | 95.0% / 99.0% |
| cursor | monthly / monthly-cursor / monthly-other | 54.7% / 54.4% / 66.8% | 53.4% / 53.4% / 53.4% |

By Track D launch, Cursor showed 51.7% / 51.7% / 52.2% in the same order. ADR-132 records the Captain’s preference for Codex while weekly capacity remains comfortably above the 22% reserve.

## Track D closeout, CLI wiring & ADR-132 (#471)

The launcher bypasses profile expansion and preserves each CLI’s exit status.

- `northstar memory-mcp serve|export-obsidian` uses local stdio and one-way export. Writing the mirror requires `--apply`.
- `northstar models list|compare` reads the registry and calibration ledger without changing routing or promoting challengers.
- `northstar deskdive verify|policy|config|preflight` exposes local checks and configuration. Default policy uses guide mode and zero spend. Live diagnostics are disabled in CI.

Align cognitive ADR parsing with the mirror, add launcher regressions, update shared docs and run the [targeted and inventory-guarded checks](../../../TESTING.md). Require cross-provider security review before merge. To roll back only Track D, revert its merged PR against the closeout checkpoint. For a full rollback, then revert #470, #469 and #468 in that order and compare with the batch checkpoint.

## Batch 6 preview

Separate approval is required for a Captain briefing and learning loop, a verified guide-first DeskDive macOS sandbox pilot, and a native arm64 helper benchmark. The benchmark also requires the Captain to lift its existing pause.

## Guides

- [Shared Memory MCP and Obsidian](../../guides/memory-mcp.md)
- [Model Experiment Registry](../../guides/model-experiment-registry.md)
- [DeskDive integration](../../guides/deskdive-integration.md)
