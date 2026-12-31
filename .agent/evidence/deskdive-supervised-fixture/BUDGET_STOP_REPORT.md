# Supervised fixture safety stop · #483 · 2026-12-31

## Limit reached

The approved plan requires stopping before permissions if reliable
event coverage cannot be established for either method. Independent
review also found unresolved probe and supervisor risks. No live
command, grants, account changes or installation. The ordinary binary
continues to refuse both methods. No comparison result.

## Work completed

- Rehearse with a disposable pinned process, require global Escape input
  and a clean exit, then require a different window and process, fresh
  checks and a separate Start. Bound the session to 40 seconds. A queued
  key press or mouse press predating arming cannot authorize capture.
- Move validation to a separate sample queue. Bound shutdown with an
  independent process-local deadline. Preserve late overlap observations
  as adverse evidence without counting them as live coverage.
- Three offline cycles passed with warnings as errors, strict signature
  verification, reference checks and cleanup. Reproduce with the
  [existing build procedure](../deskdive-fixture-comparison/BUDGET_STOP_REPORT.md#fourth-iteration--2026-12-31).
  The tests link the fixture's EscapeTracker and drive both handlers.
  They cover missing exit, reused identity, stale Start, delayed overlap
  and an isolated deadline with blocked validation. Both commands returned
  policy and exit 4 outside the test account. No real SCK callback ran.

## Current failures and remaining work

1. [SCShareableContent](https://developer.apple.com/documentation/screencapturekit/scshareablecontent)
   reports inventory. The installed SDK's CGWindowList functions also
   enumerate windows. Neither establishes what happened between polls.
   [OSLogStore](https://developer.apple.com/documentation/oslog/oslogstore)
   retrieves recorded entries. We found no documented guarantee that
   every WindowServer addition and removal is recorded and attributable
   to one target and request. Historical correlation can reveal an
   overlap but a quiet interval cannot prove absence. No independent
   event producer is connected. Unknown coverage remains inconclusive.
2. The pinned fixture returns zero on double Escape, EOF and signals.
   The native exit check cannot distinguish those. Focus loss before
   delivery of the global event can also abort a genuine rehearsal.
   The tests simulate event delivery. They do not establish exit cause.
3. A helper-local deadline is defense in depth. A trusted external
   supervisor, private manifest and exact launch identity are unverified.
   The blocked-validator test exercises the deadline primitive, not a
   live stream. The native controls remain unreachable from the CLI.
   No trial build or launcher was deployed.

## Checkpoint and cost

Last baseline 01e4ebc, rollback/pre-deskdive-supervised-fixture.
Revert the scoped phase commit to remove these changes. Estimated
8/75 active minutes, 3/8 iterations, 0/5 failed cycles, $0 incremental.

## Recommended next action

Keep the live trial closed. Consider a separately approved synthetic-only
study with a dedicated probe that acknowledges the exit cause, a pinned
supervisor and controlled window events with known ground truth. This
can test detection of injected overlaps. It cannot certify absence of
unobserved system surfaces or authorize TextEdit. Retain the current
release gate unless independent evidence is established.

Captain decision pending. Additional iteration budget alone cannot
supply missing event coverage.
