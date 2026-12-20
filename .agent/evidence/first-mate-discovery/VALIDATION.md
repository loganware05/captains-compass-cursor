# First Mate discovery review · #405

PR 2 extends the local preview from #395. Base 9eb7989, rollback/pre-first-mate-discovery. Revert this feature commit to remove discovery and keep explicit sprint proposals. No runtime services or migrations.

## Observations

- Frozen synthetic scenarios in tests/orchestrator/test_sprint_discovery.py have SHA-256 `7be78b6f2070c46739910b6ad5133cf07b1fc464d0b7b2dbcc892b444b460090`. The first run passed all 15 tests including the original ten. Seven supplemental checks took the focused suite to 22 passing tests. The two original sprint test files are unchanged.
- On 20 December 2026, the scoped GitHub smoke check queried four open issues. On clean base 9eb7989 there was insufficient structured planning evidence to rank them. On a disposable checkout with this PR's progress and plan records, at 23:16 UTC the command reported #237 deferred, #392 and #393 paused, and #405 incomplete. It returned no ready work. The checkout remained clean. Only the control repository was queried. The GitHub query read issue numbers, states and update times. The local records supplied all three holds.
- The [guide](../../../docs/guides/sprint-discovery.md) was executed against a disposable offline repository. Issue 17 was ready when open, excluded on closure and withheld with a Captain pause on an open observation. The v1 export for the first case round-tripped through sprint propose and selected issue-17.
- Python compilation, launcher syntax, diff whitespace checks and doctor passed. Doctor reported zero warnings. No UI, release build or deployment changes apply.

## Adversarial review

- Markdown examples in fences and historical prose do not create work. GitHub bodies and titles never become planning fields. Local text is treated as data. Escaping, path confinement and secret-pattern checks complement a trusted repository and operator-supplied summaries. No absolute path, issue text, authentication material or API error payload is needed in evidence.
- Tests exercise duplicate and cross-project observations, invalid repository identifiers, page count drift, incomplete results, timeout, missing client, authentication failures, stale and future times, dirty evidence, unrecognized authority fields, held prerequisites and a completed dependency. No network access is needed for the automated suite.
- Live reads are explicitly selected, bounded and independent of provider routing. Offline snapshots are operator assertions. They are not signed. A live page sequence can change during a read. Neither condition establishes execution authority. The v1 export omits remote timestamps, so refresh discovery before deciding.
- Independent evaluation, model training, issue mutations, agent launches and scheduling remain outside PR 2.

## Regression result

All 140 repository checks passed. The nested suite ran 1,097 tests with 11 skips. A targeted scan of added lines found no private host paths or credential matches.
