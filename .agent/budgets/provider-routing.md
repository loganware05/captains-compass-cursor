# Autonomy Budget Ledger

## Metadata

- Plan ID: provider-routing
- Issue: #399
- Branch: feature/399-provider-routing
- Created: 2026-12-18
- Last updated: 2026-12-18
- Status: VALIDATED

## Limits (from approved plan)

- Maximum iterations: 3
- Maximum failed validation cycles: 2
- Maximum estimated cost (USD): subscription only, no added spend
- Maximum elapsed minutes: 60
- Stop on scope change: true
- Stop on destructive operation: true
- Stop on unresolved security high: true

## Usage

- Iterations used: 1
- Failed validation cycles: 0
- Estimated cost used (USD): 0
- Cost is estimate: true
- Elapsed minutes: 11

## Cycle log

2026-12-18 · 07:44 UTC · Started on 37cc1c5. Clock and validation limits active. Codex 19% weekly at entry and 18% during integration. Cursor and Antigravity balances unknown. One bounded implementation assignment and one validation assignment launched. No overages authorized.

2026-12-18 · 07:55 UTC · Cycle 1 passed. 17% weekly Codex remaining, five points above early stop. No incremental charges requested. Actual plan billing unknown.

## Stop condition

When any usage field meets or exceeds its limit, stop immediately and write a
Budget Stop Report under `.agent/evidence/<slug>/BUDGET_STOP_REPORT.md`.
