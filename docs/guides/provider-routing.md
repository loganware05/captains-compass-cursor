# First Mate provider checks

Use this workflow before delegating NorthStar work across T3 providers. Respect the Captain's plan and budget. These commands print JSON and exit. They cannot dispatch tasks, watch a running session, stop spending or change T3 settings.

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

## Missing readings

Automatic coverage is limited to the most recent 8 MiB of T3's global provider log and recognized Codex plan events. For Cursor and Antigravity, copy each visible window using repeated `--reading` arguments. Supply provider, window (short, daily, weekly or monthly), percent remaining, actual observation and reset in Unix seconds. Include every applicable window. Record the original time, never refresh a stale value by changing its timestamp.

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
