# Attempts Learning Bridge (durable plan copy)

> **APPROVED** — plan ID `attempts-learning-bridge`. Issue [#331](https://github.com/loganware05/captains-compass-cursor/issues/331).
> Proposed **v1.100.0**. Budget: `.agent/budgets/attempts-learning-bridge.md`.
> ADR-119. Depends on `sim-attempt-memory` (v1.99.0).

## Goal

Surface SIM attempts in C4 Learning Review (`attempt_refs`) and optional C2
`brain context --include-attempts`. Read-only; never auto-apply.

## Operator

```bash
COMPASS_CYCLE_ENABLED=1 ./scripts/northstar learning review --repo .
COMPASS_BRAIN_ENABLED=1 ./scripts/northstar brain context \
  --query "intake bitcoin" --include-attempts --repo .
```
