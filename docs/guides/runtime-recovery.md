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

## Rollback

Revert the PR commit. No schema migration or persistent format change is required.
