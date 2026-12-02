# Implementation Plan — Attempts ↔ EER / Experience Coupling

- Status: **APPROVED**

## Metadata

| Field | Value |
|---|---|
| Status | **APPROVED** |
| Plan ID | `attempts-eer-coupling` |
| Issue | [#341](https://github.com/loganware05/captains-compass-cursor/issues/341) |
| Proposed release | **v1.102.0** |
| Baseline | `origin/main` @ `dcdc90c` / **v1.101.1** |
| Rollback | `rollback/pre-attempts-eer-coupling` @ `dcdc90c` |
| Branch | `feature/341-attempts-eer-coupling` |
| Approval | Captain replied **Approve** on 2026-12-02 (defaults Q1–Q3) |

Budget: `.agent/budgets/attempts-eer-coupling.md`  
Durable: `docs/plans/ATTEMPTS_EER_COUPLING.md`

## Scope (approved)

1. Optional bounded `attempt_refs` on EER (cap 10; `auto_apply: false`)
2. Validate / reconstruct surface those refs
3. Bitcoin EER fixture cites reject attempt without promotion
4. Optional routing `based_on_attempts[]` citation-only (no score impact)
5. ADR-121; VERSION **1.102.0**

## Out of scope

Auto-apply, RSI, Operator-card promotion, production XRV / `live_deploy=true`, #237 L3.

## Approval Boundary

Approved for implementation through PR preparation. Merge remains Captain-only.
