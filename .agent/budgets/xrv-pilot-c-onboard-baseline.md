# Autonomy Budget Ledger

## Metadata

- Plan ID: `xrv-pilot-c-onboard-baseline`
- Issue: https://github.com/loganware05/PrizePicksBot/issues/2
- Branch: `feature/2-xrv-pilot-c-onboard-baseline`
- Created: 2026-11-11
- Last updated: 2026-11-11
- Status: ACTIVE

## Limits (from approved plan)

- Maximum iterations: 2
- Maximum failed validation cycles: 2
- Maximum estimated cost (USD): 25
- Maximum elapsed minutes: 180
- Stop on scope change: true
- Stop on destructive operation: true
- Stop on unresolved security high: true
- Stop on live-wager / submit surface: true

## Usage

- Iterations used: 1
- Failed validation cycles: 0
- Estimated cost used (USD): 0
- Cost is estimate: true
- Elapsed minutes: 60

## Cycle log

| 2026-11-11 | setup | ok | Plan APPROVED; issue #2; worktree from d9481b9 |
| 2026-11-11 | iteration 1 | pass | schema+stale; 34 pytest; PR #3; EER planned |

## Stop condition

When any usage field meets or exceeds its limit, stop immediately and write a
Budget Stop Report under `.agent/evidence/xrv-pilot-c-onboard-baseline/BUDGET_STOP_REPORT.md`
(product) and mirror under control `.agent/evidence/xrv-pilot-c-prizepicks/`.
