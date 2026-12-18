# Automatic T3 quota refresh for Cursor and Antigravity

- Status: APPROVED by Captain on 2026-12-18
- Plan ID: provider-refresh
- Dependency: #402 merged at 9f7b217 on December 18, 2026
- Issue: #403

## Goal and evidence

Ask T3 to refresh provider limits before they go stale, then verify the resulting observation. The #402 watcher reads existing status only. At 08:12 UTC both providers had newer observations, but passive reads cannot guarantee the next refresh.

The installed T3 server defines server.refreshProviders with instanceId and limitsOnly. Results arrive separately. Its interface reserves fresh=true for explicit user refreshes. There is no direct refresh action in the exposed agent tools. Supported access from the local CLI remains unverified.

## Work after approval

1. Recheck the base. Use merged #402 if available, otherwise stack on its verified head without changing that PR. Open an issue, create the rollback checkpoint, branch, isolated worktree and budget ledger. Recheck weekly Codex capacity at phase boundaries.
2. Verify an authorized local T3 client can request limits for each instance independently and publish a newer usageLimits.checkedAt that NorthStar can read. Prefer an existing supported client or authenticated local session. Do not extract secrets, pair new clients, read account history, automate UI clicks, edit T3, call external provider endpoints directly, spend reset credits or run models to trigger refresh. If no supported access works, document the precise blocker and retain passive monitoring.
3. With the usage gate enabled, request only the due Cursor and Antigravity windows in quota checks, the foreground watcher and pre-routing checks. Initial due threshold is four minutes for the existing five-minute freshness limit. Skip fresh windows. Respect T3 throttling, coalesce overlapping requests, bound wait time and back off failures. Never force a user-only refresh on a timer. Add a passive-only escape hatch. No daemon or unrelated provider changes.
4. Compare each post-request observation with its prior timestamp and freshness deadline. Acknowledgment, file modification time, unchanged timestamps and local read time cannot establish a refresh. Preserve per-provider failure reasons, manual fallback, fail-closed routing, the Codex 12% stop and the 10% reserve. Keep all diagnostics sanitized.
5. Test with synthetic clients and clocks for refresh timing, simultaneous callers, backoff, partial failure, stale and future timestamps, timeouts, permission denial, recovery, watch cancellation and redaction. Run repository validation and security and accessibility review. Update docs and evidence. Prepare a PR with rollback instructions.

## Acceptance

Capture before and after timestamps for both providers during an automated run without manual intervention. Record a refresh as unverified if the request cannot be linked to a newer valid observation. Check no duplicate requests for fresh readings, no unrelated account changes and no model charges. Confirm passive mode and legacy Codex checks still work. CLI scope has no browser build or deployment. Roll back by disabling active refresh or reverting the feature commit.

## Proposed budget

Three implementation cycles, two failed validation cycles, 60 minutes, no additional paid spend. Track usage in .agent/budgets/provider-refresh.md and stop at any limit with a report in .agent/evidence/provider-refresh/BUDGET_STOP_REPORT.md.
