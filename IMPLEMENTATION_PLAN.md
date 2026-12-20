# First Mate PR 2 — automatic sprint candidate discovery

Status: **APPROVED** · #405 · first-mate-discovery · 20 December 2026

- Issue: #405

## Decision

Approve a read-only discovery command for one Git repository and its GitHub issues. The Captain supplies an objective. NorthStar finds possible work, cites its sources, identifies missing decisions and passes eligible candidates to PR 1's ranking logic. Discovery never grants authority. Quality evaluation remains PR 3.

## Verified starting point

PR #395 merged at 37cc1c5 with five checks passing. Remote main is 9eb7989 after #400, #402 and #404. The canonical checkout is nine commits behind with unrelated untracked files. Leave it intact. The latest approved plan concerns provider refresh only. Captain approval received for PR 2. Checkpoint rollback/pre-first-mate-discovery.

The sprint dispatch in scripts/northstar bypasses provider and environment profile expansion. Preserve that boundary. Reuse orchestrator/sprint.py, the v1 candidate schema, local Git evidence checks, graph validation, Markdown escaping and the N1 closeout ledger. PR 1 accepts explicit records and checks file identity. A Git hash alone cannot prove that a remote issue is current.

## Proposed behavior

- Add `northstar sprint discover --repo DIR --objective ID`. Inspect local tracked evidence by default. Accept either a saved GitHub issue snapshot for reproducible offline runs or an explicit `--github OWNER/REPO` for live read-only discovery. Support the existing size and display choices. Keep `sprint propose` and its v1 input compatible.
- Collect structured open or deferred work from the existing closeout ledger, issue identifiers and dispositions from tracked plan and progress records, and issue metadata from the selected source. Use explicit references and recognized status fields. Never turn arbitrary prose, examples or historical mentions into instructions. Group matching records by repository and issue number, preserving source-only items when no reliable link exists. Ignore PRs and avoid resurrecting closed issues. Do not assume silence means completion.
- In live mode verify repository identity against the selected checkout, use the existing authenticated GitHub CLI for bounded read-only requests, and handle pagination. Never install or log credentials. Fail visibly on mismatch, missing authentication, timeout, rate limit, malformed data or incomplete coverage. No silent fallback to stale observations. No background process, account refresh, model, Docker or agent launch.
- Each record shows a stable ID, source reference, observation time, issue update time where available, Git revision, disposition and reason. Separate Captain decisions from observed facts. Redact sensitive content and escape untrusted text. Do not print raw bodies, private file contents or credentials.
- Accept optional local Captain annotations keyed by canonical ID for objective, holds, priorities, dependencies, acceptance checks, risk, effort and evidence. Derive fields from explicit structured sources where available. List incomplete items with targeted questions rather than fabricating facts. Unrelated issues remain outside the sprint. A hold, conflict, stale source, unresolved dependency or dirty evidence takes precedence over priority. Discovered text cannot relax a hold.
- Proposed freshness defaults are a matching HEAD and a maximum 24-hour issue snapshot age. Reject future or missing observation times for ranking. Preserve source timestamps on replay. Recheck live state on a new invocation. Report changed decisions using paired snapshots in the guide. No automatic writes to the project, tracker, plans or wave ledger.
- Return a versioned discovery report with source coverage, findings, unresolved questions and the existing proposal result for eligible items. An empty result is valid. Provide a reviewable v1 candidate export for eligible records with satisfied prerequisites. Recheck remote freshness through discovery before acting on exported data. Export itself is a point-in-time artifact.

## Acceptance and review

1. Freeze synthetic examples before coding. Demonstrate automatic discovery of an eligible item without a full hand-authored candidate file. Show a change to its issue state or tracked evidence removing it from the next recommendation. Show a blocked branch and a valid completed prerequisite.
2. Model the December 20 backlog as a dated fixture with explicit Captain holds. #392 and #393 remain paused. #237 remains deferred. Expect zero ready items and visible reasons. Do not hard-code these IDs or access the blind evaluation key. Test an open issue lacking a recorded hold and sufficient metadata separately. Its state alone cannot qualify it.
3. Test deduplication, cross-repository collisions, PR filtering, missing fields, conflicting dispositions, pagination limits, stale and future observations, hostile text, invalid paths, links, invalid GitHub targets and failed transport. Confirm stable order, Markdown/JSON agreement, no file mutations and zero outbound calls in offline mode.
4. Run focused schema, unit, CLI and integration checks, original sprint tests, static checks, doctor and repository suite. Use a mocked GitHub transport in CI. Run one scoped read-only live smoke check if available. Inspect the final diff for authority escalation and disclosure. Record results, examples and limitations. No UI or deployment changes.
5. After approval verify upstream, create the issue, feature branch, rollback checkpoint, isolated worktree under NorthStar/worktrees and budget ledger. Deliver one PR with operator documentation and test evidence. Captain retains merge authority. Roll back by reverting the PR. No service, stored state or migration needs cleanup.

## Proposed autonomy budget

Three implementation and validation cycles, up to two failed cycles, 60 active minutes, $5 estimated coordination and $0 paid inference. Track actual counters and estimated spend separately in .agent/budgets/first-mate-discovery.md. Stop at any limit and write .agent/evidence/first-mate-discovery/BUDGET_STOP_REPORT.md. No automatic expansion to PR 3.
