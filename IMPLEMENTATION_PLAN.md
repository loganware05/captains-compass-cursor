# Persistent Runtime PR 2 — dry-run-first recovery actions & audit trail

- Status: **APPROVED**
- Plan ID: runtime-reconcile
- Issue: #419
- Approved December 24, 2026

## Scope

1. Add `orchestrator/runtime/reconcile.py` with dry-run-by-default `mark_execution_failed()`, `quarantine_corrupt_record()`, and symlink-guarded append-only audit log (`.agent/runtime/recovery-log.jsonl`) + `read_recovery_log()`.
2. Extend `orchestrator/runtime/cli.py` and `scripts/northstar` with `runtime mark-failed`, `runtime quarantine`, and `runtime log`.
3. Align `orchestrator/status/development_refs.py::collect_execution_refs()` with `scan_executions()` so symlinked and schema-invalid execution records are skipped.
4. Add frozen tests in `tests/orchestrator/test_runtime_reconcile.py`, update `docs/guides/runtime-recovery.md`, `PROGRESS.md`, and `TESTING.md`, and run full validation.

## Non-goals

- No background daemon, scheduler, or auto-restart.
- No auto-resume, auto-cancel, live T3 calls, paid inference, or Docker.
- No mutation of `IMPLEMENTATION_PLAN.md` or authority locks.
- No schema-breaking changes to `t3-execution-run.schema.json` or `wave-ledger.schema.json`.
- No changes to suspended issues (`#237`, `#392`, `#393`) or UI/deployment code.

## Rollback

Revert the PR commit. Existing execution records and wave ledgers stay compatible.

## Autonomy budget

Three iterations, two failed validation cycles, 60 active minutes, $5 estimated coordination, zero paid inference.
