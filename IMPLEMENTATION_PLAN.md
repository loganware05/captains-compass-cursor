# Implementation Plan — Astra vs Cursor Auto matched pilot

- Status: **APPROVED**

## Metadata

| Field | Value |
|---|---|
| Status | **APPROVED** |
| Plan ID | `astra-auto-matched-pilot` |
| Issue | [#381](https://github.com/loganware05/captains-compass-cursor/issues/381) |
| Baseline | `origin/main` @ `7626ba1` / **v1.102.0** |
| Rollback | `rollback/pre-astra-auto-matched-pilot` @ `7626ba1` |
| Approval | Captain **Approve** 2026-12-12. Defaults Q1–Q4. Auto arm in this session; Astra arm in a new Codex `gpt-6.2-astra` high thread. |

Budget: `.agent/budgets/astra-auto-matched-pilot.md`  
Protocol: `.agent/evidence/astra-auto-matched-pilot/PROTOCOL.md`

Approved scope: memory closeout, frozen protocol, searchable C2 capture fields, Auto arm, Astra arm, quality reports. No VERSION bump. No merge-target product PR until both arms exist.
