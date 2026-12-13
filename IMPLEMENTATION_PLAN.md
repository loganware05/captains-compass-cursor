# Implementation Plan — T3 usage snapshot ingest

- Status: **APPROVED**

## Metadata

| Field | Value |
|---|---|
| Status | **APPROVED** |
| Plan ID | `t3-usage-snapshot` |
| Issue | [#384](https://github.com/loganware05/captains-compass-cursor/issues/384) |
| Proposed release | Unversioned after **v1.102.0**; no VERSION bump |
| Baseline | `origin/main` @ `b75b321` / **v1.102.0** |
| Rollback | `rollback/pre-t3-usage-snapshot` @ `b75b321` |
| Approval | Captain replied **Approve** on 2026-12-12 after the usage findings. Scope is local T3 usage ingest only. |

Budget: `.agent/budgets/t3-usage-snapshot.md`  
Durable: `docs/plans/T3_USAGE_SNAPSHOT.md`

## Problem

NorthStar quality reports already have `tokens` and `session_usage` observation slots, but they stay unknown unless a ledger exists. T3 Code shows usage to the Captain. Agent tools still have no usage API. Local T3 files do contain the same daily totals and per-call events. The #381 comparison still records usage as unknown even though those logs now have units.

## Current behavior

- `northstar review quality` cites repository quotes only.
- Missing usage remains JSON null.
- T3 userdata lives outside the repo and is unused by NorthStar.

## Desired behavior

Add a gated, read-only `northstar usage snapshot` that:

1. Reads T3 summary cache and provider event logs from an explicit T3 home.
2. Writes a schema-valid snapshot. Missing sources stay unknown. Figures are never invented.
3. Treats dollar amounts as T3 estimates, not invoices.
4. Reconstructs Cursor uncached/cached/output/reasoning from per-call events, and Codex totals from the last `thread/tokenUsage/updated` event.
5. Never opens `usage-cursor-account-cache*.json` or copies Cursor account hashes.
6. Leaves `review quality` unchanged except that operators can cite snapshot quotes.

## Assumptions

- T3 cache filenames may version; the command accepts `--summary-cache` and `--scan-cache` overrides and defaults to the current `v1` / `v18` names.
- Cursor per-call `inputTokens` recount resent context; comparable units are uncached vs cached.
- One #381 pair is not a model ranking.

## Capability note

The matcher inferred Prisma/database work. That is a false positive. This change is local Python file ingest. No database, migration, or network call.

## Approved scope

1. Record this plan, issue, budget, worktree, and rollback.
2. Add `COMPASS_T3_USAGE_ENABLED=1` gated `northstar usage snapshot`.
3. Schema `t3-usage-snapshot.schema.json` with `invented: false` and false authority flags.
4. Hermetic fixtures and tests, including account-cache refusal.
5. Docs, handbook citation path, doctor/INDEX surface.
6. Live snapshot evidence from this Mac’s T3 home, plus a #381 comparison addendum with sourced tokens.
7. No VERSION bump. No Bridge UI. No #383 rewrite beyond a usage addendum.

## Out of scope

Account cache, invoices, ranking models, Bridge integration, launchpad PR A/B, #237.

## Acceptance criteria

1. Unset gate exits 2 and names `COMPASS_T3_USAGE_ENABLED`.
2. Fixture snapshot reports daily totals and per-thread Cursor/Codex units.
3. Missing summary or logs leave those measures null/unknown.
4. Account-cache contents never appear in output.
5. Snapshot validates against the schema; `invented` is false.
6. Doctor and focused tests pass.
7. #381 addendum cites sourced token units and still refuses a ranking.

## Validation

```bash
COMPASS_T3_USAGE_ENABLED=1 ./scripts/northstar usage snapshot --t3-home tests/fixtures/t3-usage/home --day 2026-12-12
PYTHONPATH=. python3 -m unittest tests.orchestrator.test_t3_usage_snapshot -v
./scripts/doctor.sh
./tests/run.sh
```

## Security

Read-only local files. No secrets in evidence. No account-cache read. No live T3 API.

## Rollback

Reset `feature/384-t3-usage-snapshot` to `rollback/pre-t3-usage-snapshot` @ `b75b321`.

## Autonomy budget

- Iterations: 4
- Failed validation cycles: 2
- Estimated cost: $8
- Elapsed minutes: 90

## Capability planning (machine-rendered)

Matcher output is retained under `.agent/plans/t3-usage-snapshot/`. Human scope overrides the Prisma false positive. Implementation stays sequential in this worktree.

## Approval Boundary

Captain **Approve** recorded 2026-12-12. Implementation may proceed on this plan only.
