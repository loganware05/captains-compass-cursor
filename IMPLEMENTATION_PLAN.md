# Persistent Runtime PR 1 — crash-safe execution state & read-only recovery

- Status: **APPROVED**
- Plan ID: runtime-session-recovery
- Issue: #417
- Approved December 24, 2026

## Scope

1. Pure transition validator and deterministic staleness helpers (`orchestrator/runtime/state.py`).
2. Symlink-safe, atomic writes in `orchestrator/integrations/t3/store.py` and `orchestrator/plan_waves/service.py`, plus read-only `scan_executions()` surfacing corrupted/tampered/symlinked records.
3. Legal lifecycle transition enforcement in `orchestrator/integrations/t3/service.py` before adapter calls or store writes.
4. Read-only recovery inspection (`orchestrator/runtime/recovery.py`) + CLI (`northstar runtime status [--repo PATH] [--stale-minutes N] [--json]`) cross-checking active/stale runs against Kernel K1 plan authority and flagging corrupt wave ledgers.
5. Frozen tests (`tests/orchestrator/test_runtime_recovery.py`), docs (`docs/guides/runtime-recovery.md`, `docs/INDEX.md`, `PROGRESS.md`, `TESTING.md`), and full validation.

## Non-goals

- No background daemon, scheduler, or auto-restart.
- No live T3 calls, paid inference, or Docker.
- No schema-breaking changes to `t3-execution-run.schema.json` or `wave-ledger.schema.json`.
- No auto-cancellation, auto-resume, or mutation of `IMPLEMENTATION_PLAN.md`.
- No changes to suspended issues (`#237`, `#392`, `#393`) or UI/deployment code.

## Rollback

Revert the PR commit. No schema migration or persistent format change.

## Autonomy budget

Three iterations, two failed validation cycles, 60 active minutes, $5 estimated coordination, zero paid inference.
