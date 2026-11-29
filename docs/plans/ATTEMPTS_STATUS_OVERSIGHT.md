# Attempts Status / Oversight Bridge (durable plan copy)

> **APPROVED** — plan ID `attempts-status-oversight`. Issue #334. Proposed **v1.101.0**.
> Approved by Captain at 2026-11-29T22:43:18Z (reply: Approve). Defaults: cap 10, attempt_refs, no CSV.
> Budget: `.agent/budgets/attempts-status-oversight.md`.
> Active gate: root `IMPLEMENTATION_PLAN.md`.

## Goal

Attach bounded SIM attempt_refs to Project Overseer status snapshots, surface
counts in oversight compose, and ensure product installs get .agent/attempts/
layout. Read-only; never auto-apply.
