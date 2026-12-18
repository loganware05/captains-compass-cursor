# Provider routing validation · #399

The control checkout stayed on main. Implementation used feature/399-provider-routing at base 37cc1c5. The local rollback tag is rollback/pre-provider-routing.

## Assignment observations

| Task | Requested provider and model | Outcome | Rework | Time and attribution |
| --- | --- | --- | --- | --- |
| Review | Cursor grok-4.7 | Supplied concurrency, risk and execution cases | Added hold when Astra is ineligible | Individual usage unknown |
| Discovery | Antigravity gemini-4-hydrogen | Identified quota fields missing from the old snapshot | None | Individual usage unknown |
| Compatibility | Antigravity gemini-4-hydrogen | Doctor passed with 408 checks and 44 evaluations passed | None | Individual usage unknown |
| Coding | Cursor grok-4.7 | Implemented recommendation function and tests | Added invalid fresh reading checks and clarified probe wording | About nine minutes, individual usage unknown |
| Integration | Codex gpt-6.3-astra | Verified structured local T3 events and sanitized output | Added invalidation of earlier capacity after a malformed update | Account moved from 19% to 17% weekly remaining during work. Individual attribution unknown |

Requested delegate model IDs come from T3 launch configuration. Execution IDs were unavailable in completion summaries. The initial assignments are insufficient for a performance ranking.

## Safety and accessibility

The CLI requires explicit gates and isolates Python imports. It reads a bounded local event tail only after single-account confirmation. Only the structured incoming Codex rate update is accepted. Manual observations use fixed fields. No account caches, raw event bodies, account IDs or provider session IDs appear in output. Unknown capacity defaults to a hold. Probe reservations are operator-managed. A local log writer could fabricate a full event. Treat the local installation and its owner as trusted.

Indented JSON uses textual status, explicit units, local timestamps with offsets and nulls for missing data. No color, animation or browser is required. CLI-only scope has no UI build, deployment or browser changes. Disable both gates or revert the feature commit, then rerun the legacy routing and snapshot suites.

## Final checks

On December 18, 2026 the full repository runner passed 140 checks, including the orchestrator suite (1,066 tests) and 44 evaluations. The focused suite passed 29 tests including the added invalid-reading regression. The legacy snapshot and adaptive routing suites passed 5 and 10 tests respectively. Doctor reported zero errors and warnings. Shell syntax and staged whitespace checks passed. The existing Python escape-sequence warning in review/boundary.py remains.

Live CLI smoke checks withheld regular Cursor and Antigravity dispatch with no manual readings. A hypothetical one-point decision was eligible at 18% weekly remaining. The last local reading was 17% before PR preparation. Neither smoke check dispatched a task. No live refill was assumed. The protected 10% plus two-point buffer is advisory.
