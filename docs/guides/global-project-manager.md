# Global Project Manager — read-only cross-repo portfolio coordinator

`orchestrator.portfolio.coordinator` composes per-repository `build_bridge_snapshot()` reports into a single deterministic, read-only portfolio coordination briefing with Codex resource contention and reserve-risk checks.

## Usage

```bash
python3 -m orchestrator.portfolio.coordinator --manifest portfolio.json --format markdown
python3 -m orchestrator.portfolio.coordinator --manifest portfolio.json --allowed-root /path/to/repos --codex-weekly-remaining 28.0 --format json
python3 -m orchestrator.portfolio.coordinator --manifest portfolio.json --format html > portfolio.html
```

## Manifest format

```json
{
  "repos": [
    {
      "id": "northstar",
      "path": "./northstar",
      "priority": 10,
      "tags": ["core"],
      "requests_codex": false
    }
  ]
}
```

## Attention ranking

Repositories are sorted deterministically by `(-attention_tier, priority, id)`:

| Tier | Level | Trigger |
| --- | --- | --- |
| 3 | `critical` | `plan_unsafe_or_conflicting`, `corrupt_executions`, or `repo_snapshot_error` |
| 2 | `warning` | `stale_executions`, `wave_ledger_errors`, or `audit_log_error` |
| 1 | `ready` | `plan.t3_start.eligible` is `true` |
| 0 | `idle` | Everything else |

## Resource contention checks

Reuses `_EARLY_STOP`, `_PROTECTED`, and `CODEX` from `orchestrator.route.providers`:

- `codex_requesters`: sorted list of repository IDs with `requests_codex: true`.
- `codex_contention`: `true` when more than one repository requests Codex concurrently.
- `codex_reserve_risk`: `true` when at least one repository requests Codex and `codex_weekly_remaining` is missing, non-finite, or `<= _EARLY_STOP` (22%).

## Security & authority guarantees

- Pure read-only, offline, zero network calls, zero cross-repo writes.
- Locked fields: `read_only: true`, `authority_mutation: false`, `auto_dispatched: false`, `cross_repo_writes: false`.
- Refuses symlinked manifests and symlinked repository paths without leaking symlink targets.
- Rejects credential-like keys (`token`, `api_key`, `secret`, `password`, `authorization`, etc.) at top level or per repository.
- Enforces `allowed_root` containment when provided via `resolve().relative_to(allowed_root.resolve())`.
- Enforces strict identifier pattern `^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$`, unique IDs, non-negative integer priorities (booleans rejected), string tag lists, and boolean `requests_codex`.
- HTML renderer is zero-JS, zero-external-asset with strict CSP (`default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'`) and `html.escape(..., quote=True)` on every dynamic value.
- Markdown renderer escapes `[]()|*_`, backticks, newlines, and HTML `<>&"'`.

## Rollback

Revert the PR commit (rollback tag `rollback/pre-northstar-2027-batch-1` @ `087009d567851f98bd37c2caa2ca5748fb273ae8`). No schema migration or persistent state change is required.
