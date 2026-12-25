# Persistent Runtime — crash-safe state & read-only recovery

NorthStar persists T3 execution records under `.agent/executions/t3/` and wave ledgers under `.agent/plans/<plan-id>/wave-ledger.json` using atomic temp-file writes (`tempfile.mkstemp` + `os.fsync` + `os.replace`) and symlink guards.

## Execution lifecycle rules

| Current status | Allowed target statuses |
| --- | --- |
| `started` | `started`, `running`, `completed`, `cancelled`, `failed` |
| `running` | `running`, `completed`, `cancelled`, `failed` |
| `completed`, `cancelled`, `failed` | Same status only (terminal; regressions rejected) |

Illegal transitions raise `T3ServiceError` before calling adapters or modifying the store.

## Read-only recovery inspection

```bash
./scripts/northstar runtime status --repo . --stale-minutes 30
./scripts/northstar runtime status --repo . --stale-minutes 30 --json
```

This command never writes files, creates directories, calls live providers, resumes sessions, cancels runs, or mutates authority (`authority_mutation: false`, `auto_resumed: false`, `auto_cancelled: false`).

| Classification | Meaning | Recommended action |
| --- | --- | --- |
| `active` | Non-terminal and updated within `--stale-minutes` | `inspect` (or `reconcile_plan` if K1 denies) |
| `stale` | Non-terminal past `--stale-minutes` or missing/invalid timestamp | `collect_or_cancel` (or `reconcile_plan` if K1 denies) |
| `terminal` | `completed`, `cancelled`, or `failed` | `none` |
| `corrupt` | Invalid JSON, schema violation, unreadable, or symlinked file | `quarantine_corrupt` |

Active and stale runs are cross-checked against Kernel K1 `decide(Action.T3_START, plan_id, plan_text)`. Wave ledgers that fail to parse, mismatch their directory `plan_id`, or use symlinks are listed under `wave_ledger_errors`.

## Dry-run-first reconciliation actions (#419)

Both mutating recovery commands default to **dry-run** and make zero filesystem writes unless `--apply` is passed:

```bash
./scripts/northstar runtime mark-failed --execution-id ID --reason "host restarted" [--apply] [--repo .] [--json]
./scripts/northstar runtime quarantine --file BAD.json --reason "corrupt record" [--apply] [--repo .] [--json]
./scripts/northstar runtime log [--repo .] [--json]
```

- `mark-failed` transitions only non-terminal runs (`started`/`running`) to `failed` via `validate_transition()`, appends a `recovery: <reason>` timeline entry, writes atomically, and refuses terminal runs.
- `quarantine` accepts only plain `.json` basenames that fail `scan_executions()` (refuses valid runs and traversal paths). Corrupt regular files move to `.agent/executions/t3-quarantine/` preserving exact bytes; symlinks record target metadata and unlink only the symlink without touching outside targets.
- Every `--apply` action appends to `.agent/runtime/recovery-log.jsonl` (symlink-guarded, `O_NOFOLLOW`, with `authority_mutation`, `auto_resumed`, and `auto_cancelled` locked to `false`).
- `collect_execution_refs()` in Project Overseer reuses `scan_executions()` so symlinked and schema-invalid execution records are skipped.

## Rollback

Revert the PR commit. No schema migration or persistent format change is required; any files in `.agent/executions/t3-quarantine/` or `.agent/runtime/recovery-log.jsonl` remain intact for inspection.
