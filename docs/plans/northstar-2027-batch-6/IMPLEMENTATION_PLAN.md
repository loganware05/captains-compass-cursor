# NorthStar 2027 Batch 6 — Implementation Plan

- Plan ID: `northstar-2027-batch-6`
- Status: **APPROVED**
  Approved by Captain on 2026-12-29; #393 remains paused.
- Batch rollback tag: `rollback/pre-northstar-2027-batch-6` @ `c139e9d`
- Track D closeout rollback tag: `rollback/pre-batch6-closeout` @ `511bb19`

Give the Captain a local briefing, preserve context across provider handoffs and assess sandbox evidence before any live DeskDive pilot.

## Merged tracks

| Track | Milestone | Issue | PR | Merge SHA | Merged (UTC) | Provider / Model | Files | Validation |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C | DeskDive v0.5.2 sandbox pilot and OWASP scorecard | #475 | [#476](https://github.com/loganware05/captains-compass-cursor/pull/476) | `626198079d2c20271e404f3f635f08066325fa3f` | `2026-12-29T08:48:59Z` | `codex` / `gpt-6.3-astra` (medium) | 7 | 9/9 pilot, 11/11 adapter |
| A | Captain Briefing and Socratic learning loop | #473 | [#477](https://github.com/loganware05/captains-compass-cursor/pull/477) | `cce4fb7c8df302240335ed5554727818721fdfce` | `2026-12-29T08:49:09Z` | `antigravity` / `gemini-helium` (high) | 7 | 14/14 and live read-only smoke check |
| B | Provider-neutral crew handoff packets and MCP config verifier | #474 | [#478](https://github.com/loganware05/captains-compass-cursor/pull/478) | `511bb19c0a04b7cd24b40b0a6f33bdbf5ec42954` | `2026-12-29T08:49:20Z` | `codex` / `gpt-6.3-astra` (medium) | 6 | 8/8 |

Each PR passed 5/5 CI checks. All three merged in 21 seconds with `OVERLAP_ANY=False` and zero rebases. Across six waves, 18/18 parallel feature PRs merged conflict-free with no overlapping files within a wave and zero rebases. The closeouts are #429, #438, #445, #453, #472 and #479.

## Passive quota observations

Codex short and weekly capacity fell from 89.0% to 82.0% and 98.0% to 96.0% respectively. Antigravity showed 85.5% short and 90.2% weekly before launch, with no fresh post-wave reading. Cursor stayed at 51.3% / 51.3% / 52.2% across its three monthly windows, consistent with ADR-132. Passive measurements include background activity.

## Track D closeout, CLI wiring & ADR-133 (#479)

Dispatch each family before profile expansion and propagate its exit code. Unknown subcommands exit 2.

- [Captain Briefing](../../guides/captain-briefing.md) shows local context and previews explicitly supplied dictation. Writing requires `--apply`.
- [Crew Handoff](../../guides/crew-handoff.md) previews packets, verifies their integrity and checks local MCP configuration without invoking providers.
- [DeskDive sandbox pilot](../../guides/deskdive-sandbox-pilot.md) prepares a checklist and scores supplied evidence offline. Installation and OS permission grants remain manual.

Run the 37 targeted tests in [TESTING.md](../../../TESTING.md), then doctor, regression tests, evaluations and formal contracts under the agent inventory guard. Verify tracked fixtures are clean.

For rollback, revert the closeout PR on a review branch and compare with the Track D tag. For the whole batch, also revert #478, #477 and #476 in that order, compare with the batch tag and repeat validation.
