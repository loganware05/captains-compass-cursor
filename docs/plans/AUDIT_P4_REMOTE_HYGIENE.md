# Audit P4 Remote Hygiene (durable plan copy)

> **AWAITING APPROVAL** — plan ID `audit-p4-remote-hygiene`. Active gate: root
> `IMPLEMENTATION_PLAN.md`. Budget: `.agent/budgets/audit-p4-remote-hygiene.md`.

## Goal

Bounded audit P4 after P0–P3: prune stale remote branches (~204 heads), enable
GitHub `delete_branch_on_merge`, archive obsolete P1/P2 awaiting stubs. Defer T3
live, specialized real eval, B4 FIX→SUBMIT, XRV ops-verified, Bend #278.

## Baseline

`origin/main` @ `28bd0c2` / product **v1.89.0**. Proposed **v1.89.1**.

See root plan for acceptance criteria and open questions.
