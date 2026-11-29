# SIM Attempt Memory (durable plan copy)

> **COMPLETE / MERGED** — plan ID `sim-attempt-memory`.
> Issue [#328](https://github.com/loganware05/captains-compass-cursor/issues/328) ·
> PR [#329](https://github.com/loganware05/captains-compass-cursor/pull/329) @ `8287ecc` ·
> Tag [`v1.99.0`](https://github.com/loganware05/captains-compass-cursor/releases/tag/v1.99.0).
> Budget: `.agent/budgets/sim-attempt-memory.md`. ADR-118.

## Goal

Gated, proposal-only Self-Improvement Memory–style attempt records
(rationale → prediction → observed outcome → disposition). No autonomous RSI.
No Operator-card promotion.

## Operator

```bash
# ungated
./scripts/northstar attempts list --repo .
./scripts/northstar attempts show --attempt-id attempt-bitcoin-phase1-intake-card --repo .

# append (gated)
COMPASS_ATTEMPTS_ENABLED=1 ./scripts/northstar attempts append \
  --problem-id … --problem-hypothesis … --candidate-change … \
  --rationale … --prediction … --observed-outcome … --disposition reject \
  --repo .
```
