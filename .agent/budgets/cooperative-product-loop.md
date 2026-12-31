# Autonomy Budget Ledger

## Metadata

- Plan ID: cooperative-product-loop
- Issue: #492
- Branch: feature/492-cooperative-product-loop
- Created: 2026-12-31
- Last updated: 2026-12-31
- Status: COMPLETE

## Limits (from approved plan)

- Maximum iterations: 8
- Maximum failed validation cycles: 5
- Maximum estimated cost (USD): 0
- Maximum elapsed minutes: 75
- Stop on scope change: true
- Stop on destructive operation: true
- Stop on unresolved security high: true

## Usage

- Iterations used: 6
- Failed validation cycles: 1
- Estimated cost used (USD): 0
- Cost is estimate: true
- Elapsed minutes: 12

## Cycle log

<!-- One line per cycle: date | iteration N | result | notes -->

2026-12-31 | 1 | Install doctors passed. Direct product registry compilation failed on missing control-only reference profiles.

2026-12-31 | 2 | Control-side planning passed. Both doctors passed on base and linked product. Draft, self-promotion, protected push and premature PR denied.

2026-12-31 | 3 | Committed Captain-authored decision. Source edit allowed and missing-evidence PR denied. Expected missing CLI failure then seven passing tests.

2026-12-31 | 4 | Real deadline 60005 ms. Five compatible sessions and three expected rejections. Initial review requested acceptance mapping and lacked an inode store.

2026-12-31 | 5 | Indexed four Python files and reran review. Handoff verified, wrong revision rejected. Briefing reflected ADR and approval. PR gate allowed evidence.

2026-12-31 | 6 | Local integration passed. Clean checkout, removal, patch replay and exact revert verified. Evidence reviewed.

## Stop condition

When any usage field meets or exceeds its limit, stop immediately and write a
Budget Stop Report under `.agent/evidence/<slug>/BUDGET_STOP_REPORT.md`.
