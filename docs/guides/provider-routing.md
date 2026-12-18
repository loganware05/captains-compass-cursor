# First Mate provider checks

Use this workflow before delegating NorthStar work across T3 providers. Respect the Captain's plan and budget. These commands print JSON. The optional foreground watcher runs until interrupted. They cannot dispatch tasks, stop spending or change T3 settings.

## Before each assignment, retry or handoff

1. Refresh the T3 model list and plan displays. Check both the short and weekly Codex windows and all applicable limits on the target plan. If T3 reports an exhausted limit, paid overage, an account change or a disagreement, hold and refresh. Never silently substitute another provider.
2. Enable the commands in the current shell. Use the account confirmation flag only if the local T3 global log has one continuous Codex account for the readings being used. The log has no reliable account identifier. After switching accounts use manual readings instead. Do not upload logs or account caches.
3. Choose the task and supply exact available model IDs. Mark security, data loss, architecture, production and unresolved ambiguity with `--high-risk`, including small edits. Stop for human approval wherever required.
4. Inspect the recommendation and each window. Before dispatch, ensure the task can finish within the remaining budget. Repeat the check after completion, including the cost of coordination. If the timer reaches zero, wait for a new observation.

```sh
export COMPASS_T3_USAGE_ENABLED=1 COMPASS_ROUTE_ENABLED=1
scripts/northstar usage quota --confirm-single-account
scripts/northstar model provider --task coding --available grok-4.7
scripts/northstar model provider --task execution --available gemini-4-hydrogen
scripts/northstar model provider --task decision --available gpt-6.3-astra \
  --confirm-single-account --cost 1
```

The last example assumes a measured upper bound of one percentage point in each window. Omit the cost when uncertain. Pass `--concurrent` for outstanding Codex work. Treat 10% weekly as protected plus two points for lag and rounding. At 19% only seven points separate the reading from the stop. Keep Astra coordination brief. A running parent or other user can consume quota between checks.

## Automatic provider monitoring

Both commands read the local T3 provider status files in `~/.t3/caches/` on each invocation. Only `cursor.json` and `antigravity.json` are considered. In the default T3 home, each automatic check requests a limits-only update when a reading reaches four minutes, expires or is missing. Fresh readings under four minutes skip the request. T3 controls provider throttling. The watcher never forces a user-only refresh. A five-minute-old observation still expires even after a successful request.

Active checks require the local T3 desktop CLI at `~/.t3/bin/t3`, a loopback server, and Python with `websockets` 15 available in isolated mode. They issue a 30-second `orchestration:read` session for each due batch. The scope permits reading orchestration data. The helper sends only limits requests for Cursor and Antigravity. Its bearer stays in memory and expires automatically. No pairing or provider inference is involved. Only use active checks on a trusted machine. Add `--passive` for the previous local snapshot behavior without session issuance. Custom homes, manual readings and `--no-provider-status` also skip active requests.

The optional `refresh` field reports each outcome. An accepted request requires a newer valid T3 observation to count as updated. Unchanged results, denied sessions and unavailable clients retain the observed timestamps. A private lock and retry counters in `~/.cache/northstar/limits` coordinate concurrent checks. Retry delays grow from one to five minutes. Stop the foreground watcher with Ctrl+C. To roll back, use passive mode or revert the refresh commit.

```sh
COMPASS_T3_USAGE_ENABLED=1 scripts/northstar usage quota --watch
```

The foreground watcher emits one JSON line on startup and when a percentage, source, reset or status changes. Ctrl+C stops it. The default interval is 60 seconds. Set `--interval 30` for 30 seconds. Snapshot reads time out after five seconds. Active refresh has a separate 21-second limit. Missing providers or failed reads back off up to five intervals. A current zero balance appears under `exhausted`. A missing reset, stale reading or past reset holds normal work. Run a one-shot query for an updated countdown between changes. Add `--confirm-single-account` for Codex only after verifying the continuity described above.

| T3 pool | NorthStar window |
| --- | --- |
| Cursor Overall | monthly |
| Cursor Models | monthly-cursor |
| Cursor Other Models | monthly-other |
| Gemini Models 5-hour | short |
| Gemini Models weekly | weekly |

T3 can supply model or provider filters. The reader honors those filters and conservatively considers every unscoped pool for the selected provider. A stale or exhausted pool can therefore hold work even when a different pool has room. No account details appear in reports. Use only a trusted local T3 home. If T3 switches accounts, verify the active account before relying on the new snapshot.

## Missing readings

Use `--no-provider-status` to disable these two automatic sources for this invocation. Manual observations still work. A conflicting fresh automatic and manual reading blocks selection. Supply provider, window (short, daily, weekly, monthly, or a Cursor pool above), percent remaining, actual observation and reset in Unix seconds. Include every applicable window. Record the original time, never refresh a stale value by changing its timestamp.

```sh
scripts/northstar model provider --task review --available grok-4.7 \
  --reading "cursor,monthly,$REMAINING,$OBSERVED_EPOCH,$RESET_EPOCH"
```

Missing readings stay unknown. Readings older than five minutes require refresh. For an unknown non-Codex plan only, check the shared assignment log first. If no probe is outstanding or already used since the last verified refresh, reserve the probe in the log and pass `--probe-unused cursor` or `--probe-unused antigravity` once. Limit it to a short, reversible check with no added spend. No retries without fresh capacity. The CLI is stateless. A second operator must check the same ledger.

## Assignment record

Use Grok for bounded coding, debugging and review, Hydrogen for prescribed execution and verification, and Astra for high-risk decisions when eligible. Apply acceptance tests independently. Append one row per assignment to the plan's budget ledger or sanitized evidence. Use unknown for unobserved values. Attribute no usage delta to an individual task during concurrent work.

| UTC | Task class | Requested / observed model | Probe | Verification | Rework | Elapsed | Window delta / attribution |
| --- | --- | --- | --- | --- | --- | --- | --- |

After five comparable assignments per class, compare acceptance without rework, elapsed time and attributable usage. Bring proposed changes to the Captain. Disable by unsetting both gates. Revert the feature commit to remove the commands. The rollback checkpoint is `rollback/pre-provider-routing` at `37cc1c5`.
