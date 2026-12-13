# Implementation Plan — Astra vs Cursor Auto matched pilot

- Status: **APPROVED**

## Metadata

| Field | Value |
|---|---|
| Status | **APPROVED** |
| Plan ID | `astra-auto-matched-pilot` |
| Issue | [#381](https://github.com/loganware05/captains-compass-cursor/issues/381) |
| Proposed release | Pilot evidence first; product VERSION only if Captain later picks a winning implementation |
| Baseline | `origin/main` @ `7626ba1` / **v1.102.0** |
| Rollback | `rollback/pre-astra-auto-matched-pilot` @ `7626ba1` |
| Approval | Captain replied **Approve** on 2026-12-12. Defaults Q1–Q4. Also authorized launching Cursor Auto here and GPT-6.2 Astra in a new thread. |

Budget: `.agent/budgets/astra-auto-matched-pilot.md`  
Durable: `docs/plans/ASTRA_AUTO_MATCHED_PILOT.md`

## Approved scope

1. Memory closeout for #379/#380 (docs)
2. Freeze PROTOCOL.md before either implementation
3. Pilot task: searchable C2 capture fields for model, issue, and PR
4. Auto arm in this Cursor Auto session
5. Astra arm in a new thread: Codex `gpt-6.2-astra`, reasoning **high**
6. Quality reports + comparison memo; no merge-target product PR until both arms exist

## Approval Boundary

Approved for the matched pilot through evidence and comparison. Merge remains Captain-only. No VERSION bump in this plan.
