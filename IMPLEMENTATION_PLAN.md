# Implementation Plan — Attempts Status / Oversight Bridge (v1.101.0)

- Status: **APPROVED**
- Plan ID: `attempts-status-oversight`
- Issue: #334
- Branch: `feature/334-attempts-status-oversight`
- Baseline: `origin/main` @ `8c5b9a0` / **v1.100.0** (+ #333 closeout)
- Rollback: `rollback/pre-attempts-status-oversight` @ `8c5b9a0`
- Proposed release: **v1.101.0**
- Durable copy: `docs/plans/ATTEMPTS_STATUS_OVERSIGHT.md`
- Budget: `.agent/budgets/attempts-status-oversight.md`
- Depends on: `sim-attempt-memory` (v1.99.0), `attempts-learning-bridge` (v1.100.0)

## Approval Record

| Field | Value |
|---|---|
| Approved by | Captain |
| Approval date | 2026-11-29T22:42:59Z |
| Scope authorized | Status/oversight attempt_refs + product install layout; read-only; no RSI/XRV/L3 |
| Explicit reply | Approve |
| Defaults accepted | Cap 10; field attempt_refs; no CSV export this plan |

## Problem Statement

SIM attempts appear in C4 Learning Review and optional C2 brain context, but Project Overseer status snapshots only attach provenance_refs. Oversight compose therefore cannot summarize attempt history. Product installs also lack a guaranteed .agent/attempts/ layout.

## Desired Outcome

1. Status snapshots gain bounded attempt_refs (mirror provenance_refs; newest-first; cap 10).
2. Status memory summary / compare mention attempt ref counts without inventing scores.
3. Oversight compose surfaces attempt_ref_count from the snapshot step details — read-only.
4. Installer / doctor / templates ensure .agent/attempts/.gitkeep for product installs.
5. Schema updates with authority locks unchanged.
6. Unit tests + evidence; ADR-120; release v1.101.0.

## Non-Goals

- Autonomous RSI; Operator-card promotion; TrapHouse transfer re-run
- Auto-apply routing / policy promotion
- XRV production deploy; L3; live trading
- C2 vector indexing of attempts
- Changing Learning Review / brain context behavior (already shipped)

## Acceptance Criteria

- [ ] project-status-snapshot.schema.json includes attempt_refs
- [ ] Snapshots attach attempt_refs when store present; empty when absent
- [ ] Status memory/compare reflect attempt counts
- [ ] Oversight report/step details include attempt_ref_count
- [ ] install.sh / templates / doctor create or assert .agent/attempts/.gitkeep
- [ ] Unit tests (empty store, Bitcoin fixture on control, locks false)
- [ ] Doctor + tests/run.sh green
- [ ] ADR-120 + handbook/INDEX/TESTING + VERSION 1.101.0 + CHANGELOG
- [ ] PR opened; merge Captain-only

## Assumptions

- Attempt reads remain ungated
- Cap default 10

## Affected Systems

| Area | Change |
|---|---|
| orchestrator/status/ | collect/attach attempt_refs; memory/compare |
| orchestrator/schemas/project-status-snapshot.schema.json | attempt_refs |
| orchestrator/oversight/ | surface counts in step details |
| scripts/install.sh + templates | .agent/attempts/ layout |
| Doctor / tests / docs / VERSION | Release |

## Task Graph

| Task ID | Objective | Dependencies |
|---|---|---|
| task-schema | Snapshot schema + collector | — |
| task-status | Attach + memory/compare | task-schema |
| task-oversight | Compose surface | task-status |
| task-install | Product layout | — |
| task-tests-docs | Tests, doctor, ADR, v1.101.0 | task-status, task-oversight, task-install |

## Autonomy Budget

| Limit | Value |
|---|---|
| Max iterations | 10 |
| Max wall time | 4 hours |
| Max cost | No paid GPU |

## Rollback

Tag rollback/pre-attempts-status-oversight at 8c5b9a0.

## Approval Boundary

Captain approved. Implementation may proceed within this scope.
