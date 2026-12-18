# Automatic Cursor and Antigravity usage monitoring

- Status: APPROVED by Captain on 2026-12-18
- Plan ID: provider-monitoring
- Baseline: origin/main 5e5e158, merged #400
- Issue: #401

## Outcome

NorthStar refreshes plan windows for Cursor Grok 4.7 and Antigravity Gemini 4 Hydrogen whenever the operator runs the quota or recommendation command. Add an opt-in local watch mode that reports meaningful changes and refresh failures. Keep the existing Codex reserve and leave unrelated work paused.

## Evidence and constraints

The installed T3 build defines provider usageLimits with checkedAt, window kind, usedPercent, optional resetsAt and optional model and provider filters. T3 exposes a server.getConfig operation. Whether this installation permits a read-only client to retrieve both providers' live windows remains to be verified. Neither a history cache nor token counts establish plan capacity. ADR-122 prohibits reading the Cursor account cache. Keep that restriction.

## Implementation after approval

1. Recheck main, create an issue, rollback tag, feature branch, worktree and budget ledger. Verify the local T3 interface on this machine first. Use only supported access through the active local T3 session. No secret extraction, account-cache access, new pairing, bypasses, remote endpoints or T3 configuration changes. If a provider is inaccessible, document the exact gap and keep that reading unknown.
2. Implement a bounded, read-only adapter in the existing gated quota path. Select the exact instance and matching model or shared plan windows. Keep simultaneous windows separate. Reject ambiguous accounts, unexpected schemas, wrong models, missing or invalid values and timestamps. Never log raw responses. Convert used to remaining, preserve original check times and display local resets and countdowns. Unavailable resets remain unknown.
3. Reuse the adapter before each recommendation and support explicit watch mode with a 60-second default interval, timeouts, backoff and clean interruption. Only read T3's current observations. Repeated reads cannot renew stale data. Report changed capacity, exhaustion, expiry, missing data and recovery locally. No daemon installation, external notifications, model calls, auto-dispatch or overages.
4. Keep manual fallback, require refresh on disagreement and hold when availability cannot be established. Preserve existing gates, the five-minute freshness limit, single-probe policy and 12% Codex stop. Update the runbook, decisions, tests, progress and sanitized evidence.

## Acceptance and review

- Compare both live remaining percentages and available reset times with T3, without manual input. Verify repeat reads, window transitions and a stopped watcher. Record any unavailable provider as incomplete.
- Test provider isolation, shared and model-specific windows, mismatched accounts, malformed data, stale observations, clock drift, missing resets, conflicting manual readings, service failure, output redaction and Codex regressions using synthetic fixtures.
- Run unit, CLI integration, repository and static checks. Review security, accessible text output and rollback. No browser or deployment changes planned. Prepare a PR with evidence. Stop the watcher and disable the adapter to restore manual operation, or revert the feature commit.

## Proposed budget

Three implementation cycles, two failed validation cycles, 60 minutes and zero additional paid spend. Recheck Codex before each phase, preserve the 10% reserve plus two points and stop at any limit. Record usage in .agent/budgets/provider-monitoring.md and any stop in .agent/evidence/provider-monitoring/BUDGET_STOP_REPORT.md.
