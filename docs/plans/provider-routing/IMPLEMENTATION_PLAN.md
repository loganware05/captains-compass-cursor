# NorthStar provider routing and quota checks

- Status: APPROVED by Captain on 2026-12-18
Plan ID `provider-routing`. Issue #399. Base 37cc1c5.
The Launchpad approval covers separate work. Leave #394 and candidate discovery paused.

## Goal and evidence

Give the First Mate a repeatable choice before delegation and a reason to stop when capacity is uncertain. All three targets accepted work in T3. Astra coordinated, Grok reviewed edge cases and Hydrogen inspected tracked files. These are initial assignments. One trial per delegate cannot establish coding quality.

T3 Codex provider events and local Codex rate-limit metadata agreed on 81% weekly used and reset epoch 1797882179. This is a dated observation, never a default. The existing snapshot covers activity and estimated cost. Cursor and Antigravity quota and reset data remain unverified.

## Implementation after approval

1. Open an issue, verify the current base, create a rollback tag, feature branch and isolated worktree. Start the budget ledger. Keep the existing root plan intact in the control checkout.
2. Extend the gated usage tooling with a separate quota report. Parse only recognized structured provider events from the local T3 logs, including the observed .log format. Validate provider, window, percentage, observation time and reset time. Reject text embedded in messages, invalid ranges, wrong accounts and ambiguous timestamps. Never read account caches, credentials or raw conversation content as quota evidence. Store only sanitized fields. Accept dated manual T3 readings for missing windows. Show source, age, remaining share, reset in local time and countdown separately for each window. Keep missing fields unknown.
3. Add an opt-in recommendation to the existing routing workflow and a First Mate runbook. Check available models and refresh before each assignment, retry and handoff, and after completion. Report the limiting window, decision, reason and next check. T3 remains responsible for dispatch. No background polling, automatic provider substitution, paid overages or edits to T3 itself.
4. Use Cursor grok-4.7 for bounded edits, tests, debugging and independent review. Use Antigravity gemini-4-hydrogen for prescribed commands, reproductions, evidence and checklists with objective pass criteria. Escalate ambiguity, security, data loss, architecture and contested findings to Codex gpt-6.3-astra when eligible. Risk takes priority over diff size. Pause high-risk decisions if Astra is unavailable. Preserve human approval gates. Keep context short and avoid duplicate investigations.
5. Treat 10% weekly Codex as protected. Proposed early stop at 12% includes two points for rounding and in-flight usage. Count parent coordination. Avoid concurrent Codex assignments. Reject assignments that could consume the buffer given observed cost and outstanding work. If cost is unbounded, telemetry is older than five minutes, conflicting, exhausted or past reset, refresh or defer. Never infer replenishment from the clock. Unknown non-Codex capacity permits only a single bounded probe per provider before rechecking, with no automatic retries. A preflight cannot enforce an account-wide cap or stop unrelated sessions.
6. Record task class, requested and observed model, verification result, rework, elapsed time and available usage deltas. Flag concurrent usage as unattributed. Review after five comparable assignments per class during ordinary work. Change defaults only with evidence and Captain approval.

## Acceptance and validation

- Test 19%, 12%, 10%, short-window exhaustion, stale or conflicting readings, simultaneous spend, reset rollover, missing models, forged log messages, redaction and default-off compatibility. At 19% the maximum discretionary margin before the early stop is seven points.
- Verify bounded coding selects Grok, scripted validation selects Hydrogen, and a tiny auth change requires Astra review or a hold. No blocked route may silently switch providers.
- Run static checks, usage and routing unit tests, fixture CLI integration and end-to-end tests, repository validation, adversarial security review and a sanitized local smoke check. Inspect output readability and update guidance, decisions, progress and testing evidence. No UI or production deployment is planned.
- Prepare a PR with evidence and rollback instructions. Disable the new opt-in path to restore prior behavior, then revert the feature commit if needed. Verify legacy snapshots and routing still pass.

## Autonomy budget

Proposed maximum of three implementation cycles, two failed validation cycles, 60 minutes and zero additional paid spend. Track usage in `.agent/budgets/provider-routing.md`. At any limit stop and write `.agent/evidence/provider-routing/BUDGET_STOP_REPORT.md`. Keep the Captain's reserve in force across tasks.
