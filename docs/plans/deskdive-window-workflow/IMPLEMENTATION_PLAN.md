# NorthStar DeskDive single-window Guide workflow

**APPROVED by Captain for #483** · 2026-12-29 · Plan ID `deskdive-window-workflow`

## Decision requested

Integrate the ScreenCaptureKit pilot into NorthStar as an opt-in, local
Guide workflow. Approval includes building and testing one real application,
Apple TextEdit with a new disposable plain-text document containing only
a supplied synthetic exercise in an isolated test account. No existing
documents, product repositories, additional apps or unattended sessions.
If isolation cannot be established, stop at fixture validation and report
the live check as blocked.

## Starting point

Issue #481 and draft PR #482 at e0fdf2d establish a signed fixture diagnostic.
The Captain saw the banner, clicked Start and closed it with double Escape.
That proves the focused fixture interaction. It leaves external-app focus,
real document isolation and the general Guide session unverified. Keep the
stock pilot score unchanged and both display experiments on hold.

## Implementation sequence

1. After approval open a linked issue, record a rollback checkpoint and
   create a dedicated worktree and feature branch from the reviewed pilot
   commit or its merged equivalent. Keep the new PR separate and dependent
   on #482. Revalidate the base before merging. No automatic merge.
2. Extend `scripts/northstar` and `orchestrator/integrations/deskdive` with
   `deskdive window status`, `doctor`, `self-check` and `guide --exercise textedit`
   under the same window prefix. Status is read-only and never prompts or
   captures. Doctor and self-check exercise only the signed fixture through
   the existing runner. Require a passing fresh self-check before Guide.
   Preserve stock verify, policy, config, preflight, MCP and offline scoring.
3. Package a distinct Guide helper from pinned DeskDive sources. Keep the
   original fixture validator intact. Verify each build against a reviewed
   private install manifest, ownership, signature and digest before launch.
   Reject unsafe paths, substitution, untrusted environment overrides and
   incompatible protocols. Keep isolated runtime state, no outbound network,
   Guide-only policy, protected-app exclusions and zero model routing.
4. Bind explicit native selection to one verified Apple-signed TextEdit
   instance, process start identity and window ID. Require a single eligible
   document, a visible target and fresh consent per session. Verify the
   binding and exclusions before and after each sample. Use only a
   single-window filter and window-local coordinates. Reject ambiguous,
   stale or incomplete frames, focus loss to unrelated apps, sheets, new
   documents, target changes and permission loss. If the platform cannot
   establish isolation, refuse capture. Never retry through display capture.
5. Show a persistent accessible Guide panel with target, Start, Stop and
   short local steps. The Captain manually enters a supplied sample and
   selects it. Use local frame changes only to signal visible activity.
   Require manual confirmation of step completion. Discard pixels in memory.
   No OCR, input injection, clipboard access, remote models or MCP launch.
   Before capture verify an independent stop route with TextEdit focused.
   Test double Escape across focus without recording keystrokes. If unavailable,
   block live Guide pending a reviewed alternative. Stop on cancellation,
   parent exit, helper failure or a 60-second timeout. Release capture,
   shortcuts and helper jobs without quitting TextEdit or changing its data.
6. Return only versioned, bounded results with allowlisted reason codes,
   outcome and frame counts. Treat malformed output, unexpected exit codes,
   hangs and interrupted runs as failures. Record no titles, document text,
   screenshots, raw logs or machine identifiers. Keep fixture success,
   live readiness and user-confirmed completion separate.

## Acceptance and review

- Run Python CLI, policy, preflight and scoring regressions, Swift tests,
  Rust format, lint and locked tests, and a clean macOS build. CI uses
  deterministic fakes without desktop access or permission prompts.
- Test tampering, rejected targets, ID reuse, races, overlapping same-app
  and foreign windows, child surfaces, cancellation and cleanup. Reproduce
  fixture doctor 1/1 and self-check 2/2, denial before capture and recovery.
- On the isolated Mac account verify no sample before Start, readable
  keyboard-accessible controls, the manual exercise, independent Stop and
  double Escape with TextEdit focused, timeout and no surviving capture.
  Verify sibling and foreign markers never appear in accepted frames.
  Require independent adversarial review before enabling the real-app trial.
  Use Gemini Helium for independent test work when available and needed.
- Document commands, limitations, permission recovery, redacted evidence,
  test outcomes and rollback in the guide and project records. Inspect the
  final diff and prepare a draft PR. Keep live support gated if any check
  is inconclusive. No browser surface changes.

## Autonomy budget

Allow 5 implementation iterations, 3 failed validation cycles, 120 active
minutes and no incremental paid API spend. Track usage in
`.agent/budgets/deskdive-window-workflow.md`. Stop at any limit and write
a Budget Stop Report in `.agent/evidence/`.

## Rollback

End the session, unload only its private jobs, remove the new helper and
manifest, revoke grants specific to that helper and revert the integration
commit. Verify stock commands and the original fixture remain unchanged.

## Execution status

Paused 2026-12-29 at the approved iteration and failure limits. The isolated
trial stopped at selection before requesting a TextEdit frame. See
`.agent/evidence/deskdive-window-workflow/BUDGET_STOP_REPORT.md`.

### Captain-approved extension · 2026-12-29

Resume #483 with two additional iterations and two additional failed
validation cycles (7 and 5 cumulative). Retain the original 120-minute
and spend limits. Diagnose TextEdit selection with redacted categories,
make the panel and confirmation state clear, and retest in the isolated
account. Preserve capture restrictions and existing refusals.

### Second execution stop

Extended limits reached at 7 iterations and 5 failed cycles. Selection
passed but the first frame was rejected. Pending Captain decision.

### Second Captain-approved extension · 2026-12-29

Resume #483 with two additional iterations and two additional failed
validation cycles (9 and 7 cumulative). Preserve the 120-minute limit,
zero incremental spend and all isolation and stop requirements. Diagnose
the first-frame refusal using only bounded reason codes, test offline,
and retry the attended TextEdit exercise.

### Third execution stop

Paused 2026-12-30 at 9 iterations and 7 failed validation cycles. The
latest trial stopped before sampling at ax_binding. Captain decision pending.

### Third Captain-approved extension · 2026-12-30

Resume with three additional iterations and three additional failed
validation cycles (12 and 10 cumulative). Preserve the 120 active minute
limit, zero incremental spend and 60-second session limit. Reconcile the
later typing prompt with the redacted log, distinguish window binding
failures and minimize repeated capture and manual setup during the trial.

### Attended completion verified · 2026-12-30

Iteration 11 passed the supervised TextEdit exercise (2/2 confirmed).
Keep the draft gated pending separate live cancellation and timeout checks.

### Final supervised safety review · 2026-12-30

Both physical cancellation routes, Stop before Start and automatic timeout
passed. See .agent/evidence/deskdive-window-workflow/SAFETY_REVIEW.md.
Keep the draft gated for the remaining findings. Paused at 12 iterations.

### Fourth Captain-approved extension · 2026-12-30

Three additional iterations (15 total). Keep 10 failed cycles, 120 active
minutes and zero incremental API spend. Harden launch cleanup, report
counts and transient-window checks offline. Preserve the verified install.

### Offline hardening complete

Paused at 15 iterations. The new build needs separate supervised
validation before replacing the previously tested installation.

### Fifth Captain-approved extension · 2026-12-30

One supervised validation cycle (16 cumulative) for the hardened helper
and launcher. Keep 10 failed cycles, 120 active minutes and $0 incremental
spend. Preserve the previous verified installation for rollback.

### Supervised validation stop

Iteration 16 did not complete. The hardened build refused multiple
visible layer-zero surfaces after the first request. Keep the draft
gated and pause pending the Captain decision in the sixth stop report.

### Sixth Captain-approved extension · 2026-12-30

Two metadata-only diagnostic iterations (18 cumulative). Keep 10 failed
cycles, 120 active minutes and $0 incremental spend. Analyze the prior
extra layer-zero surface and sample only window metadata in the isolated
account. No pixels, document text, title reporting, input injection,
additional grants, or changes to capture acceptance.

### Diagnostic stop

Both metadata iterations completed at 18/18. No capture rule changed.
See the seventh stop report and TRANSIENT_DIAGNOSTIC.md. Further design
work requires a new Captain decision.

### Captain-approved design review · 2026-12-30

The [capture lifecycle review](../../../.agent/evidence/deskdive-window-workflow/CAPTURE_DESIGN.md)
found no documented signal that authenticates the extra window. Keep the
current refusal. This review did not authorize a new build or trial.

### Fixture comparison · STOPPED at budget limit (2026-12-30)

Approved on 2026-12-30 under separate budget ledger
`.agent/budgets/deskdive-fixture-comparison.md` (3 iterations, 1 failed
validation cycle, 30 active minutes, $0 incremental spend). Rollback
checkpoint: `rollback/pre-deskdive-fixture-comparison` @ `60f263f`.
Original 18 iterations remain closed. Stopped at 2/1 failed validation
cycles (2/3 iterations, ~8/30 active minutes, $0 spend) after
`CompareTests` failed the `NSNumber(value: 99)` out-of-range status
check. See `.agent/evidence/deskdive-fixture-comparison/BUDGET_STOP_REPORT.md`.
Gate decision remains `inconclusive`; attended `nswindowtest` comparison
was not run (also blocked by macOS TCC requiring a new grant for a new
signed binary). Installed helpers and #484 draft status remain unchanged.

Limit the next step to #483 on the existing feature worktree. Record the
starting commit as a rollback checkpoint. Use a separate budget ledger
for `deskdive-fixture-comparison` with three iterations, one failed
validation cycle, 30 active minutes and $0 incremental spend. Stop at
the first limit and record a stop report. The original 18 iterations
remain closed. A measured unsupported API is a result and ends the
candidate experiment immediately.

1. Build a fixture-only diagnostic using the existing synthetic window,
   with no production command or adapter changes. Test the metadata
   classifier and rejection paths offline before requesting pixels.
2. In nswindowtest only, compare one existing one-frame stream control
   and one screenshot sample-buffer request in separately started,
   attended fixture sessions. Require existing grants and matching
   fixture identity. Stop on unavailable permissions or identity drift.
   Follow the review's observation and disposal rules. No TextEdit,
   automatic retries, installation over existing helpers or new grants.
3. Review the aggregate evidence and adversarial tests. Document either
   rejection, insufficient evidence or eligibility for a separately
   approved integration plan. Remove temporary diagnostic artifacts and
   verify installed hashes and grants were untouched. Keep #484 in draft.

Acceptance requires a reproducible offline test result, a recorded
decision under the review's gates and a verified cleanup. A blocked
attended check stays explicitly unverified. No fixture outcome authorizes
a live Guide change. Roll back by removing only the isolated diagnostic
build and reverting its scoped commits. Preserve the private backup,
installed e633123 and rollback/pre-window-guide-483.

### 2026-12-31 · Offline continuation

Captain directed continuation after the stop report. Apply the proposed
offline extension to three cumulative failed validation cycles, retaining
three iterations, 30 active minutes and $0 incremental spend. Use the
last iteration for strict frame status, timeout and refusal checks.
No grant change or attended trial. Keep the diagnostic entry point
closed until consent and emergency controls have been independently verified.

### Offline stop · 2026-12-31

Tests passed. Diagnostic compilation failed on actor isolation. Both
limits reached at 3/3. Pending approval for one additional offline
iteration and one additional failed cycle with unchanged time and cost
limits. Move tracker into execute, rebuild and verify refusal for both
methods. Keep live execution disabled. See the second stop report.

Captain approved the fourth offline iteration on 2026-12-31. Limits are four iterations and four failed cycles, 30 active minutes and $0 incremental spend.

Offline iteration 4 passed both builds, tests and outside-account refusal checks. Stop at the iteration limit. Live comparison remains unverified. See the [fourth iteration report](../../../.agent/evidence/deskdive-fixture-comparison/BUDGET_STOP_REPORT.md).

## Fixture consent and emergency controls · 2026-12-31 · Captain approved

Plan ID `deskdive-fixture-controls` · Issue #483 · draft PR #484

### Scope and checkpoint

Use the existing feature/483-window-guide worktree. After approval, record
a rollback checkpoint at 264291c. Change only the native fixture diagnostic
under patches/deskdive/v0.5.2/window/compare, its tests, build support and
related documentation, budget and evidence. Keep CompareMain closed for
both methods, including in nswindowtest. Exercise the real coordinator
through injected synthetic dependencies. No screen access, global input
monitoring during tests, permission changes, installation, live fixture
trial, TextEdit, production adapter changes or change to pilot scoring.

### Implementation

1. Replace automatic request dispatch in CompareRunner with a single-use
   consent state machine. Provide a visible, nonactivating, accessible
   panel naming the synthetic target, method, single sample, disposal
   and time limit. Stop works immediately. Enable Start only after the
   pinned fixture is ready, the panel and stop monitors are healthy,
   and two distinct unmodified Escape presses within 350 ms prove the
   emergency path. Ignore repeat events. Require a separate explicit
   Start action. Recheck focus, exclusions, identity, binding, permission
   and inventory immediately before the sole request. Never retry.
2. Route Stop, panel loss, subsequent double Escape, parent exit, session
   deadline and failed guards through one terminal cancellation path.
   Use a 60-second maximum session, one-second frame and three-second
   stream shutdown bounds. Watch parent lifetime and deadlines across
   awaits. Keep blocking fixture I/O off the UI thread. Serialize result
   delivery and shutdown. Cancel pending work, stop any stream and
   discard late screenshot replies before sample inspection. Never
   inspect a duplicate. Revoke provisional acceptance on cancellation,
   duplicate delivery or teardown failure. Preserve separate failure
   evidence and remove monitors, timers, panel and owned child exactly once.
3. Wire the currently unused in-flight inventory into both methods.
   Distinguish an observation completed during the request from one
   arriving afterward. Never prolong capture to collect evidence. Check
   immediately after capture and four more times at 100 ms intervals
   while safe. Reject identity drift and extra surfaces even if they
   disappear. Missing or ambiguous coverage cannot qualify a candidate.
   Require independently corroborated event coverage for a positive
   control and clean candidate. Never infer continuous absence from polls.
   Report only bounded reasons, counts, coverage and cleanup. Persist
   no raw events, identifiers, text, images or hashes from samples.

### Acceptance and review

- Deterministic fake clock, event, inventory and capture tests must drive
  the coordinator for both methods. Assert zero requests before consent,
  at most one afterward and zero accepted on every cancellation path.
  Exercise pre-Start, in-flight, validation, post-check and teardown
  races, absent callbacks, duplicate replies, parent loss, missing stop
  monitors, timeout, focus loss, replacement and a one-poll impostor.
- Test incomplete and late observation evidence against the decision
  gate. Verify output redaction and exactly-once resource cleanup.
  Review native accessibility labels, keyboard operation, focus and
  stop visibility without real input or capture. Mark attended checks
  unverified. No browser surface changes.
- Build tests and diagnostic with warnings as errors, verify signatures,
  run existing and new offline tests and both outside-account refusal
  checks. Review cancellation races and privacy independently of the
  happy path. Check the diff, remove temporary builds and verify local
  reference copies. Record evidence on #484 and keep it in draft.
- Roll back by reverting only this phase's commits and deleting its
  private build output. Preserve prior evidence and installed helpers.
  A separate decision is required for any live trial.

### Autonomy budget

Approved six implementation and validation iterations, four failed cycles,
60 active minutes and $0 incremental spend. Keep earlier ledgers closed.
Track each cycle in .agent/budgets/deskdive-fixture-controls.md and stop
at the first limit, unresolved high security finding or scope expansion.
Record a stop report under .agent/evidence/deskdive-fixture-controls/.

### Offline validation complete · 2026-12-31

Four iterations, one failed build, approximately ten active minutes and
$0 estimated incremental spend. See the [controls review](../../../.agent/evidence/deskdive-fixture-controls/README.md).
Both entry points remain closed. Attended validation is pending a separate decision.

## Independent review and supervised fixture trial · 2026-12-31

**Captain approved 2026-12-31** · #483 · plan ID `deskdive-supervised-fixture`

### Review decision at 01e4ebc

Hold live execution. Independent review and a separate offline reproduction
found that both processes interpret the same double Escape differently.
The existing suite passed, both builds verified, both commands refused
outside the test account, and local reference hashes matched. A temporary
test linked Fixture.swift with FIXTURE_TESTING and the comparison tests.
With the clean fixture monitor enabled, sending key 53 at 2.0 and 2.2 seconds
to EscapeTracker and CompareRunner armed the diagnostic while requesting
fixture exit for each method. No OS events were sent. Temporary files were
removed. The real fixture also has a 45-second lifetime.

Other findings are in the comparison directory. Compare.swift lines
595–645 serialize shutdown behind pixel validation. Lines 700–707 can
retire the panel with shutdown unconfirmed. Controls.swift lines 167–176
discard late observations. DecisionGate has no live event evidence source.
The native parent check conflicts with direct launchd hosting, and monitor
registration alone cannot prove key delivery. CompareMain still refuses
both methods. Access to the test account's Desktop was unavailable from
the active account. Diagnostic grants are unverified.

### A. Repair and re-review before any live activity

1. Checkpoint 01e4ebc on the existing #483 branch and worktree. Limit
   edits to window/compare, its isolated build and launcher, tests, docs
   and evidence. Keep the ordinary command blocked. Preserve all installed
   helpers, fixture pins, production adapters and existing grants.
2. Use a separate noncapturing probe instance of the pinned synthetic
   fixture. Require both global double-Escape delivery and expected probe
   exit. Missing evidence aborts. Clear stale events, launch a fresh
   pinned instance, recheck identity, focus, permissions and inventory
   and require explicit Start. Double Escape always stops the active
   target. Bound the session by the fixture lifetime. Permanently test
   both real key handlers together, including unexpected early exit.
3. Isolate stream shutdown and deadlines from validation. Preserve
   emergency controls until verified stop or bounded helper termination
   by a trusted supervisor. Reject a blocked validator, absent stop
   callback, parent loss and cleanup uncertainty. Test those paths.
4. Distinguish observation time from delivery time. Preserve adverse
   evidence even when late. Never upgrade incomplete coverage. Require
   independently attributable add/remove evidence for the exact session
   and target. Process in memory only. If neither method can be assessed
   with reliable event coverage, stop before requesting permissions.
5. Verify a private manifest, pinned helper and parent identity, active
   isolated account, one display, denial of network access and bounded
   cleanup. Test the exact launch topology with synthetic dependencies
   and no pixels. Rebuild, verify signatures, rerun refusals and request
   a fresh independent review. Resolve all blockers before proceeding.

### B. Attended trial only after the review passes

Use a separate signed trial build and private launcher in nswindowtest.
Permit temporary Screen Recording and Accessibility for CompareDiag483
only if required and explicitly included in Captain approval. Check the
responsible identity in Settings. Abort on terminal, IDE, host, additional
permission, identity drift or failed keyboard delivery. Never alter TCC
databases. No live trial in the primary account.

First verify visible consent, Stop before Start, double Escape, parent
loss and timeout without pixels. Only after these pass, run two attended
sessions, one stream control and one screenshot sample-buffer candidate.
Each requires independent consent, at most one request, immediate refusal
on ambiguity and confirmed teardown. No retries, display fallback,
TextEdit, personal content, audio, injected input or stored samples.
Retain bounded aggregate results only. Record inconclusive if control
evidence is insufficient. A clean fixture result cannot promote Guide.

Revoke only newly granted permissions, remove owned temporary jobs and
files, verify helper integrity and record the result on draft #484.
Rollback by reverting scoped commits and restoring the closed entry point.
Stop on identity or permission uncertainty, unresolved high safety risk
or scope change. Approved limits are eight iterations, five failed cycles,
75 active minutes and $0 incremental spend. Keep earlier ledgers closed.
Track under .agent/budgets/deskdive-supervised-fixture.md and issue a
stop report at the first limit.

### Supervised fixture stop · 2026-12-31

Three offline cycles passed. A fresh review found unresolved safety
and event attribution issues. The [stop report](../../../.agent/evidence/deskdive-supervised-fixture/BUDGET_STOP_REPORT.md)
records the review, remaining work and rollback. No attended trial or
permission request. Keep the ordinary entry point closed and #484 in draft.

## Dedicated synthetic test environment · 2026-12-31

**Captain approved 2026-12-31** · #483 · plan ID `deskdive-synthetic-lab`

### Goal and boundaries

Build a repeatable local macOS test command that answers three questions.
Can the diagnostic prove why its probe stopped? Can it detect a controlled
overlap that starts and ends between observations? Can an independent
supervisor end a stuck session and verify cleanup?

Use real signed child processes, private pipes and an independent deadline.
Model window lifetimes on a deterministic clock and use generated in-memory
samples. Exercise the existing CompareRunner, EscapeTracker, inventory and
sample checks through a dedicated FixtureDriver. The lab can verify its own
events only. Keep lab results separate from live evidence, PR release
criteria and pilot scoring. Preserve both ordinary CLI refusals. No live
capture, desktop enumeration, global key monitoring, input injection,
TextEdit, TCC changes, user switching, privileged installation or network
access by the lab.

### Implementation sequence after approval

1. Use the existing #483 worktree and feature branch. Checkpoint 2d307eb.
   Add a separate target and one build-and-test command under
   patches/deskdive/v0.5.2/window/compare/lab. Limit supporting changes
   to comparison code and tests, build support, documentation and evidence.
   Reuse the fixture's test compilation mode. Leave pinned helpers intact.
2. Build a private supervisor and worker with role-specific signatures.
   Check private directory ownership, permissions, canonical paths,
   manifest, executable hashes, signing requirements, actual parent/child
   relationship and process birth before accepting messages. Use a
   per-session challenge, bounded framed messages, sequence numbers and
   strict role/phase checks. Reject stale, malformed or replayed data.
   Use the existing child verification pattern and separately verify the
   supervisor in the worker. Treat the local owner and build as trusted.
3. Send synthetic key events through the real Escape tracker. Only the
   double-Escape branch may emit the explicit session-bound acknowledgment.
   Require matching probe identity, both presses, acknowledgment and
   expected termination before a fresh target and a distinct Start.
   Exercise asynchronous delivery in both orders. EOF, signal, silent
   exit zero, timeout and identity reuse must never arm Start.
4. Drive both comparison methods with synthetic data. Keep an independent
   expected timeline in the test harness. Send ordered add/remove events
   and interval boundaries from the worker, with session, target and
   sequence checks. Reconcile this evidence with sampled inventories.
   Include a 32 ms overlap entirely between 100 ms polls. A clean poll
   cannot override an overlap. Missing, ambiguous, incomplete or late
   evidence cannot certify a clean run. Compare actual decisions against
   the independent timeline, never a success flag supplied by the worker.
5. Keep supervision outside validation and callback queues. Require
   cancellation acknowledgment and confirmed exit within bounded time.
   Terminate only verified owned children, reap them and check for
   leftovers. Test blocked validation, missing shutdown callback, worker
   crash, supervisor loss, broken pipes and delayed or duplicate replies.
   Use only disposable children for all fault tests.
6. Emit bounded synthetic-only counts, reasons and pass/fail results with
   a nonzero exit on unexpected outcomes. Keep event payloads, challenge
   values, process identifiers, paths, sample bytes and hashes out of
   saved evidence. Document prerequisites, invocation and expected output.

### Acceptance, review and rollback

Run warnings-as-errors builds and strict signature checks, protocol and
state tests, real subprocess failure tests, tamper and wrong-parent cases,
clean and adverse overlap cases, repeated end-to-end runs, the existing
comparison suite and both ordinary refusal checks. Verify no processes
or temporary artifacts remain and local reference hashes still match.
Review the final diff for safety, accessible CLI output and separation
from native capture. No browser UI is involved. Record findings on draft
PR #484. No synthetic result authorizes a live trial.

Rollback by reverting only this phase's scoped commits and removing the
lab's verified private temporary directory after owned children exit.
Keep existing helpers, grants and earlier rollback checkpoints intact.

### Autonomy budget

Approved limits are eight implementation and validation iterations, five
failed cycles, 75 active minutes and $0 incremental spend. Track cycles
in .agent/budgets/deskdive-synthetic-lab.md. Stop at the first limit,
unresolved high safety risk, scope change or destructive action and write
.agent/evidence/deskdive-synthetic-lab/BUDGET_STOP_REPORT.md. Earlier
ledgers stay closed.

### Synthetic lab completion · 2026-12-31

[Reproducible lab](../../../patches/deskdive/v0.5.2/window/compare/lab/README.md)
and [results](../../../.agent/evidence/deskdive-synthetic-lab/README.md).
Five cycles, one initial compile failure, approximately 13 active minutes,
$0 estimated incremental spend. Live safety stop remains in force.

## Native macOS event coverage · 2026-12-31 · Captain approved

Plan ID `deskdive-native-coverage` · #483 · draft #484

### Read-only verification at 93c684a

The host runs macOS 26.5 with the macOS 15.2 SDK. A fresh in-memory
query of the same 41-minute attended interval used in the
[prior diagnostic](../../../.agent/evidence/deskdive-window-workflow/TRANSIENT_DIAGNOSTIC.md)
returned 11 WindowServer sharing-context openings and 11 endings.
The wider process-only query still returned 30 helper and 2,801 server
records. None contained the earlier stream registration/deregistration
or window addition/removal markers. Thus zero of the 11 earlier window
pairs could be independently reconstructed from the current query.
The cause is unknown. This measures retrospective availability only.
It does not show that live delivery failed or that any interval was clear.
No raw records, IDs or titles were retained.

[OSLogStore](https://developer.apple.com/documentation/oslog/oslogstore)
provides recorded entries. [SCShareableContent](https://developer.apple.com/documentation/screencapturekit/scshareablecontent)
provides inventory. The SDK's getCurrentProcessShareableContent exposes
redacted data without a new screen-recording grant. Verify empirically
whether it includes usable fixture IDs. The AX headers describe creation
and destruction of accessible elements, not continuous visibility of
every surface. An already created window may be hidden and shown.
No verified complete target-specific event source was found.

### Proposed native experiment

1. Checkpoint 93c684a on the existing worktree. Extend only the synthetic
   lab, tests and evidence. Keep both ordinary entry points closed.
   Reuse signed process verification, network restrictions, bounded
   supervision, private pipes and cleanup. Keep synthetic and native
   reports distinct.
2. In a foreground, unlocked interactive session, use only new lab-owned
   AppKit windows with neutral content. Announce the brief visible test
   before running. No focus stealing, global monitors, input injection,
   screenshots, sample buffers, persistent raw logs, TextEdit, sudo,
   installation, new permissions or changes to the isolated account.
   Stop on a prompt, unexpected identity, missing isolation or lost session.
3. Establish ground truth from a signed producer's ordered commands and
   confirmed state transitions, keyed in memory by session and window
   generation. Measure actual monotonic intervals. Reject missed or
   ambiguous transitions from the denominator and report their counts.
   Keep the observer independent of the expected schedule. Test supported
   native notifications and redacted current-process inventories separately.
   Evaluate scoped WindowServer add/remove markers during the run only
   if attributable without broader access. Never use the command log
   as successful independent observation.
4. Compare creation/close and order-in/order-out of an existing window.
   Include clean controls, overlapping windows, short and long intervals
   (32, 50, 75 and 150 ms targets), varied phase relative to polling and
   repeated runs. Test the observer against gaps, stale events, wrong
   identity, late delivery and reordered pairs. Report counts of confirmed
   episodes, complete pairs, partials, misses, false positives and unknown
   coverage by source. Count a pair only when both boundaries match.
5. Verify cleanup and absence of surviving children, rerun the synthetic
   lab and ordinary refusal checks, review the evidence and publish the
   scoped results on draft #484. Even perfect fixture results cannot
   certify arbitrary system overlays, TextEdit or lossless delivery.
   Retain the live safety stop. Roll back by reverting this phase's
   commits and removing only owned temporary outputs after child exit.

### Autonomy budget

Approved six iterations, four failed cycles, 60 active minutes and $0
incremental spend. Track in .agent/budgets/deskdive-native-coverage.md.
Stop at the first limit, unresolved safety risk or scope expansion and
write .agent/evidence/deskdive-native-coverage/BUDGET_STOP_REPORT.md.

### Native verification completed · 2026-12-31

[Evidence and limitations](../../../.agent/evidence/deskdive-native-coverage/README.md).
Both sources failed the coverage requirement. Retain the closed live
entry points and draft status. Five cycles including one startup failure,
approximately 11 active minutes, $0 estimated incremental spend.
