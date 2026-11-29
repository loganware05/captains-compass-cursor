# Operator/Tuner Bitcoin Pilot B Retrospective (durable plan copy)

> **COMPLETE / MERGED** (Phase 1) — plan ID `operator-tuner-bitcoin-retro`.
> Issue [#325](https://github.com/loganware05/captains-compass-cursor/issues/325) · PR [#326](https://github.com/loganware05/captains-compass-cursor/pull/326) @ `ba4b29e`.
> Budget: `.agent/budgets/operator-tuner-bitcoin-retro.md`.
> Evidence: `.agent/evidence/operator-tuner-bitcoin-retro/`.
> Design basis: `.agent/evidence/resource-utilization-synthesis/GPT62_ASTRA_UTILIZATION_MEMO.md`.

## Goal

Paper-only test of Operator intake card vs ordinary NorthStar intake on Bitcoin Pilot B (PR #18).

## Baseline

`origin/main` @ `e0f2401` / **v1.98.0**. Rollback `rollback/pre-operator-tuner-bitcoin-retro`.

## Result

**Phase 1 gate: RETAIN BASELINE.** Both arms 4/4 on D1–D4; card corrected 0 scored omissions. Phase 2 TrapHouse #37 transfer **not entered**. No instruction promotion.

## Evidence

- Protocol: `protocol/PROTOCOL.md`
- Outputs: `outputs/baseline|card/T1–T3.md`
- Scores + gate: `review/SCORES.md`, `review/GATE_DECISION.md`
