# Budget Stop Report · DeskDive window workflow #483

## Limit reached

2026-12-29. Five of five iterations and three of three failed validation
cycles used. No further implementation or validation pending a Captain decision.

## Work completed

Created a standard isolated local account with a private home and no
pre-existing user documents. Verified both signed binaries and the two
fixture bundles under the test identity. Installed attended Desktop launchers.
The first doctor check refused before capture. Correcting Screen Recording
for the test account's exact fixture path allowed doctor to accept 1/1.
The CLI passed its fresh synthetic self-check and entered the live Guide.
The helper reported selection, zero requested, zero accepted, unconfirmed.
No residual helper job or helper process was observed.

## Current failure and remaining work

The selection reason combines several ScreenCaptureKit and Accessibility
checks. It does not establish which condition failed. No TextEdit frame
was requested. Start, activity, completion, stop with TextEdit focused,
accessibility, timeout and isolation in live use remain unverified.
The test account, launchers and grants remain installed. Discard the blank
test document without saving and sign out when finished.

## Last known good commit and rollback

dbbf5b8 passed fixture checks. Live Guide remains draft. Compare with
rollback/pre-window-guide-483. Use the window workflow runbook for helper
removal. Remove the disposable account only by separate Captain instruction.

## Estimated cost used

Estimated $0 incremental API spend. Conservative cumulative time 36 minutes.

## Recommended next action

Approve two additional iterations and two additional failed validation
cycles within the original time and spend limits. Split selection into
redacted reason codes, preserving all refusals. Recheck a single blank
plain-text document under supervision. Do not log titles, text, paths or
pixels. Do not enable display capture.

## Captain decision

Captain approved two additional iterations and two additional failed cycles on 2026-12-29.

## Second stop after the approved extension · 2026-12-29

Both extended limits reached. 7 iterations used of 7, 5 failed validation
cycles of 5. About 65 minutes including attended setup and estimated $0
incremental API spend. Implementation paused.

The refreshed diagnostic identified extra hidden TextEdit surfaces.
At 0477ddd, selection checked one visible candidate against the focused
editor and the sole Accessibility window. Live doctor passed 1/1. The
Guide helper progressed through the stop probe and Start, requested
one frame, accepted zero and returned stale with confirmed false.
No helper job or process remained. No screenshots or text were retained.

The refusal may originate in binding revalidation, sample timing, readiness,
attachments, frame status, pixel layout or buffer locking. It does not
identify the specific failed predicate. Live confirmation, physical
cancellation after Start and timeout remain unverified.

0477ddd is the latest fixture-tested implementation. There is no verified
end-to-end TextEdit build. Keep draft #484 and the rollback checkpoint
rollback/pre-window-guide-483. Do not change permissions or remove the
isolated account as part of this stop.

Recommended next step pending Captain decision is to separate first-frame
rejection categories with offline sample tests and an attended trial.
Preserve the one-window restriction and discard any unverified frame.

Captain approved resumption with two additional iterations and two
additional failed validation cycles on 2026-12-29.

## Third stop · 2026-12-30

Approved limits reached with 9/9 iterations and 7/7 failed validation
cycles. Estimated 76 active minutes of 120, excluding overnight inactivity.
Estimated incremental API cost $0.

At a640e7e, native and 34 focused Python tests passed. The first screenshot
had no usable single attachment dictionary (frame_attachments, 1 requested,
0 accepted). Another session stopped at ax_not_empty before capture.
A fresh attended retry with the same reviewed build reached ax_binding.
The failing check covers AX bounds acquisition and equality or focused
editor window membership. No frames were requested on this retry, so
the stream path and confirmation remain unverified. No residual job
or process was found. No privileges were altered by the retry launcher.

Keep draft #484. Last fixture-tested commit a640e7e. No verified live
completion yet. Rollback checkpoint rollback/pre-window-guide-483.
Pending Captain decision. Recommend a metadata-only diagnostic that
distinguishes unreadable bounds, unequal geometry and editor membership
before another capture trial. Preserve all refusals and keep both old
display paths disabled.

Captain approved three additional iterations and three additional failed
validation cycles on 2026-12-30.

## Fourth stop · 2026-12-30

12 of 12 iterations used. 8 of 10 failed validation cycles used. Estimated
93 of 120 active minutes, $0 incremental API cost. The requested safety
verification and final review are complete. Four live controls passed on
64d9c55. See SAFETY_REVIEW.md for evidence and the remaining launch
cleanup, result integrity and transient-window limitations. Keep #484
in draft. Rollback checkpoint rollback/pre-window-guide-483.

Captain decision pending for any further implementation. Recommend a
focused offline hardening cycle before another live trial. No permission
refresh or new account setup is required for the completed checks.
Captain approved three more iterations on 2026-12-30 for offline hardening.

## Fifth stop · 2026-12-30

15/15 iterations, 8/10 failed cycles, about 98/120 active minutes and
$0 estimated incremental spend. Offline hardening complete. The launcher
and stricter inventory checks passed the focused tests in SAFETY_REVIEW.md.
No current automated test failures. The changed native build has not
been provisioned or exercised with TextEdit. The original transient
surface cause is unknown. Last attended build 64d9c55. Preserve the
existing install and rollback/pre-window-guide-483 checkpoint.

Captain decision pending. Recommend one separately budgeted supervised
validation cycle for the new build before lifting the draft gate.
Captain approved one supervised validation cycle of the hardened build.

## Sixth stop · 2026-12-30

Reached 16/16 iterations. 9/10 failed validation cycles and approximately
103/120 active minutes used, $0 estimated incremental API cost. Live
validation of e633123 failed at post_multiple_layer_zero. Doctor passed
1/1. No TextEdit frame was accepted and no matching job remained.
The active helper is the hardened build. A private backup of the prior
64d9c55 installation is retained under update16/backup in the test
runtime directory. Restoring that binary may require refreshing grants.
Repository rollback checkpoint rollback/pre-window-guide-483.

Captain decision pending. Recommend an offline design review plus a
bounded metadata-only diagnostic for target window count, layer and
persistence across checks. Do not collect window titles, document
contents or pixels for that diagnostic. Completion and safety retests
remain pending before release.
Captain approved two metadata-only diagnostic iterations on 2026-12-30.

## Seventh stop · 2026-12-30

18/18 iterations, 9/10 failed cycles, approximately 108/120 active
minutes and $0 estimated incremental spend. Both approved diagnostic
iterations completed. See TRANSIENT_DIAGNOSTIC.md. No new frames or
permission changes. Hardened e633123 remains installed. The last passing
attended build was 64d9c55. Preserve the existing private backup and
rollback/pre-window-guide-483 checkpoint.

The failure is correlated with a short-lived surface. Its trusted origin
is unverified. Keep #484 in draft. Captain decision pending on further
design work. No capture exception or automated retry is authorized here.

The Captain approved a design review only. See [capture lifecycle review](CAPTURE_DESIGN.md).
The iteration limit remains in force pending a separate fixture decision.
