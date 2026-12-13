# Operator/Tuner Bitcoin Pilot B Retrospective (durable plan copy)

> **AWAITING APPROVAL** — plan ID `operator-tuner-bitcoin-retro`.
> Budget: `.agent/budgets/operator-tuner-bitcoin-retro.md`.
> Active gate: root `IMPLEMENTATION_PLAN.md`.
> Design basis: `.agent/evidence/resource-utilization-synthesis/GPT62_ASTRA_UTILIZATION_MEMO.md`.

## Goal

Paper-only test of whether a short Operator intake card improves First Mate judgment on Bitcoin Pilot B (PR #18 / open 30-day continuity) versus ordinary NorthStar intake, with Tuner-style paired blind review. Conditionally transfer to TrapHouse #37 with a SIM-like attempt note. No product code changes; no autonomous harness optimizer; no instruction promotion without independent replication and a later plan.

## Baseline

`origin/main` @ `e0f2401` / **v1.98.0**.

## Captain pre-decisions (2026-11-29)

1. Separate paper-only Bitcoin plan — **yes**
2. Fixed model A/B — **yes**
3. TrapHouse #37 conditional transfer — **yes**
4. Second independent transfer + Captain review before promotion — **yes**

## Phases

| Phase | Objective | Gate |
|---|---|---|
| 1 | 3 Bitcoin tasks × baseline vs card; blind score | Advance only if card corrects ≥1 omission, introduces none, within budget |
| 2 | TrapHouse #37 transfer with Bitcoin attempt history on one arm | Target-specific correction; no unsupported claims |
| 3 | Smallest instruction/exemplar promotion | **Separate plan** after independent replication |

## Evidence roots

- Protocol/outputs: `.agent/evidence/operator-tuner-bitcoin-retro/`
- Bitcoin EER: `.agent/evidence/xrv/eer-bitcoin-pilot-b-continuity.json`
- TrapHouse EER: `.agent/evidence/xrv/eer-traphouse-slice17-reconcile.json`

## Non-goals

Product edits, RSI optimizer, Level 3, model switching, live trading, AGENTS.md persona paste.
