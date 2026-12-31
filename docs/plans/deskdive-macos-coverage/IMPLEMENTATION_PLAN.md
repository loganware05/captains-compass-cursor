# DeskDive macOS display coverage compatibility pilot

Status: REVISION 3 APPROVED by Captain 2026-12-29 (#481)
Revision 2: Approved on 2026-12-29 for diagnostic trials. Stopped on cursor geometry.
Revision 1: Approved by Captain on 2026-12-29, preserved below.
Date: 2026-12-29
Related work: #475, ADR-133. Separate from the approved Batch 6 harness.

## Revision 3 — application-scoped ScreenCaptureKit pilot

### Approved scope

Authorize a separate Guide build that observes one explicitly selected
window of one approved application. Start with the NorthStar synthetic
fixture only. Approval covers building, testing and documenting this path
in #481 and draft PR #482. Adding a real application or repository requires
a separate Captain decision. Both display candidates remain on hold.

The [revision 2 evidence](../../../.agent/evidence/deskdive-macos-coverage/README.md)
records a cursor rejection before capture. The existing driver checks
display coverage before and after obtaining its image. Replacing just the
image call leaves that problem intact. This revision changes the capture
source and its validation together. It grants no exception to the original
display classifier and ends the cursor-window investigation.

### Scope and sequence after approval

1. Checkpoint `7c5cdf99fe56a61d08f633be592dad2bae5b19da` and record the
   approved plan commit. Continue on the isolated #481 branch and worktree.
   Retain ledger counters, stock hashes and earlier evidence. Use revision
   1's owned paths, including a standalone window patch, fixture, runner
   and tests under `patches/deskdive/v0.5.2/`. Start from clean DeskDive
   `629a2292328dca6d7052e32d193662d581e40d87` without stacking the display
   patches. Reuse the private locked toolchain and reviewed Guide settings.
   Do not change the release pin, existing launchers or host registration.
2. Create a deterministic, opaque synthetic app with a test pattern and
   distinct markers for a second window, child panel and unrelated app.
   Bind launch to the reviewed executable digest, signature, bundle ID,
   user, PID and process birth time. Select the intended main window by
   an explicit per-launch fixture handshake over a private local channel.
   Match its nonzero ID to exactly one live SCWindow of the verified owner.
   Never select by title, enumeration order, foreground status or bundle
   ID alone. No general input for arbitrary PIDs, paths or window IDs.
   Reject untrusted or stale handshakes, ambiguity and ID reuse. Discard
   the binding at session end. Relaunch requires fresh selection.
3. Add a dedicated, immutable window source for both doctor and self-check.
   Before any image request, verify the source, owner and policy through
   metadata only. Apply all six denied and excluded app entries before
   allowlisting. Reject a forbidden target or foreground app, an unknown
   target owner, loss of focus, hidden/minimized/off-screen targets, sheets,
   invalid bounds, spanning displays, unsupported scale or permission loss.
   Keep the single built-in 2× display limit for this pilot. Require the
   fixture's clean state. Content rendered inside an approved window can
   contain secrets, so real apps, browsers and user documents are out of scope.
4. Construct a fresh [desktop-independent window filter](https://developer.apple.com/documentation/screencapturekit/sccontentfilter/init(desktopindependentwindow:))
   from that SCWindow alone. Use [SCScreenshotManager](https://developer.apple.com/documentation/screencapturekit/scscreenshotmanager)
   for one local frame at a time. No display filter, whole-app inclusion,
   full-screen capture followed by cropping, Quartz image fallback, stream
   cache or broad retry. Disable cursor, click indicators, shadows, child
   windows where supported, microphone and audio. Check API availability.
   Do not rely on [includeChildWindows](https://developer.apple.com/documentation/screencapturekit/scstreamconfiguration/includechildwindows)
   to prove isolation. Exercise the real filter with adversarial fixtures.
   Composite transparency onto a constant background in memory. No screen
   pixels may supply the background.
5. Replace both display-wide coverage calls only on this dedicated path
   with target-specific checks. Preserve the original rejection behavior
   for every other path. Use a fresh post-capture lookup and compare the
   complete binding, geometry, scale, display, visibility, focus and policy
   against the preflight snapshot. Discard on any change, error, late
   callback or timeout. Require explicit reselection after invalidation.
   No cursor-layer classification or WindowServer exemption is needed.
   Do not request or expose global window lists, titles, pointer positions,
   desktop OCR or accessibility trees to observation consumers.
6. Keep frame bounds and observations window-local. Derive pixel dimensions
   from the filter content rectangle and scale, validate the returned
   image dimensions, and reject invalid conversions. Never present a window
   image as a full monitor. Translate only the synthetic HUD annotations
   into screen points using the verified window origin and scale. Clip to
   the selected content and hide on invalidation. Disable global pointer
   metadata, hit testing, event injection and action dispatch. If the
   driver cannot represent local coordinates safely, stop at a standalone
   diagnostic and report integration incomplete.
7. Use one separately identified, digest-checked diagnostic binary for
   metadata and capture checks, in a private directory. Accept only
   `doctor --json` and `self-check --json`. Use the temporary GUI login job
   with outbound IP blocked, Guide mode, standard review, zero spend and
   disabled speech and brain. The Captain grants Screen Recording if needed.
   Start without Accessibility. If HUD or physical stop monitoring requires
   more permission, identify the exact missing capability before requesting
   it. Never grant permissions automatically, inherit a release identity,
   or claim a monitoring pass when unavailable. No MCP, daemon, recording,
   interactive execution, plan mode or unattended access.

### Validation and stop conditions

- Test production source selection, filter construction and both validation
  checks. Instrument tests to fail if any display image API, broad fallback
  or input action runs. Verify zero image requests on failed preflight and
  zero delivered frames on failed revalidation. Test duplicate and reused
  IDs, forged identity, owner restart, revoked grants, move, resize, focus
  change, minimize, closure, display or scale change and late completion.
  Include all six denied targets and a permitted bundle with a wrong binary.
- Verify synthetic target pixels in memory, including edges and scale.
  Require the target marker and reject any sibling, child, overlapping
  unrelated window, desktop, cursor, click indicator or HUD marker. Cover
  overlap without focus change, additional windows opening mid-trial,
  transparency and changed stacking order. Require refusal if isolation
  cannot be demonstrated. Keep only allowlisted reason codes, aggregate
  counts and pass/fail fields. No retained images, raw diagnostics, window
  names, identifiers, coordinates, OCR, clipboard, keystrokes or secrets.
- Run locked build, formatting, Clippy, relevant upstream capture and HUD
  tests, NorthStar adapter, pilot and runner tests, privacy review, HUD
  legibility and keyboard-stop checks, and adversarial review. Verify fresh
  patch application and rollback. Distinguish fixtures from live evidence.
- In the isolated synthetic session require three consecutive doctor and
  self-check pairs with the window source explicitly reported, valid target
  content, visible and excluded HUD, healthy physical monitoring and zero
  exit codes. Require intentional denial on a nonsensitive Settings focus
  change and successful recovery only after fresh selection. Verify sibling
  isolation separately. Record unobserved checks as unknown. A successful
  probe does not certify Confirm, double-Esc, telemetry or the release.
- Stop on ambiguous identity, unresolved pixel isolation, unsupported
  coordinate mapping, a privacy regression or exhausted budget. Leave
  PR #482 in draft and record the precise blocker. No release promotion.

### Rollback

Cancel pending capture, discard buffers, close only pilot-owned fixtures,
unload the exact temporary job and have the Captain revoke candidate-only
permissions. Verify no residual jobs and compare saved hashes for the stock
and earlier builds. Revert only revision 3 implementation commits if needed.
Return to the pre-pivot hold with desktop capture disabled for this pilot.

## Revision 2 — transient cursor surfaces

### Approved scope

Build an isolated diagnostic build and synthetic trials under #481 and
draft PR #482. Change only how a verified cursor surface is handled during
display capture. Revision 1 still governs all other boundaries. Its approval
does not authorize this extension. Keep the current candidate on hold.

[Live evidence](../../../.agent/evidence/deskdive-macos-coverage/README.md)
shows that both grants were present. Two cursor-layer windows appeared
during one failed trial. A different anonymous overlay (layer -2147483602)
persisted in other trials. The samples were external to the capture checks.
They establish neither causality nor a safe exception for either layer.

### Implementation sequence after approval

1. Checkpoint the clean #481 branch at
   `094ec3c638e3ea83db8ed7d7badac38a32bd78f3` before implementation.
   Continue in the existing isolated worktree and budget ledger without
   resetting counters. Preserve both previous binaries and their hashes.
   Build from the same pinned source with a fresh candidate identity, digest,
   private directory and separate evidence. The Captain controls any new grants.
   Keep revision 1's owned paths and the diagnostic-only CLI.
2. First distinguish initial coverage, pre-capture snapshot, native filter
   construction, post-capture snapshot and final frame validation failures.
   Use fixed reason codes and aggregate counts only. Never retain coordinates,
   IDs, pixels, paths, titles or raw errors. Reproduce the specific failure
   in the capture process. If it is unrelated to cursor windows, report it
   and stop without introducing an exception.
3. In the native bridge and Rust coverage checks, use one classifier for
   preflight and both snapshots. Check ordinary app exclusions first.
   Preserve the exact menu and background checks. For an additional
   intersecting surface require all of the following together.
   - A unique nonzero window ID distinct from the HUD and base pair, verified
     live Apple signature and expected WindowServer path, UID, PID and birth
     time matching the base pair. Recheck ownership after resolution.
   - The runtime Quartz cursor level, valid on-screen metadata, and bounded
     finite geometry consistent with an independently verified cursor image,
     hotspot, pointer position and the same single built-in 2× display.
     Establish the supported geometry from native evidence before enabling
     it. Reject missing or stale evidence, ambiguous duplicates, unsupported
     cursor styles, magnification and screen-edge clipping. Neither 28×28
     dimensions nor the observed pair count establishes identity.
   - Exactly one matching ScreenCaptureKit window per candidate ID, with
     consistent owner, layer, bounds and display. Prove these matches in a
     metadata-only trial before allowing an image request. Do not infer
     exclusion when a cursor window is absent from the native list.
4. Start with zero to two individually verified cursor windows. Reject
   everything else, including the unrelated overlay above, forged or
   unidentifiable owners and simultaneous unknown surfaces. Never skip a
   whole layer or modify input targeting, hit testing or approval checks.
   Keep all six app exclusions, HUD checks and standard review. Do not move
   or hide the physical pointer or change macOS settings to make tests pass.
5. Build a fresh native exclusion filter for the union of HUD, menu,
   background and verified cursor IDs. Preserve
   [showsCursor](https://developer.apple.com/documentation/screencapturekit/scstreamconfiguration/showscursor)
   disabled and explicitly disable
   [showMouseClicks](https://developer.apple.com/documentation/screencapturekit/scstreamconfiguration/showmouseclicks)
   where available. Neither setting substitutes for native window exclusion.
   Require successful filtering before capture. Mask the complete cursor
   footprints, including validated shadow margins, and the menu strip at
   native resolution before resizing or releasing pixels. Reject uncertain
   coordinate conversion, overflow, incomplete masks or unsupported filters.
   No cached frames, stream reuse or fallback capture.
6. Keep a per-attempt immutable snapshot including display scale, owner
   identity and the sorted set of IDs and geometry. Recheck the entire proof
   after capture. A cursor appearing, disappearing, moving or changing ID
   invalidates the frame. Destroy it before any consumer can see it. Permit
   at most one fresh attempt per command for a verified cursor-only change,
   within the existing trial timeout. Both observations must independently
   pass all other checks. Never retry an excluded app, unknown surface,
   lost grant, identity mismatch or failed filter. Repeated change means
   refusal. Matching endpoint snapshots alone cannot rule out transient
   pixels. If native exclusion during the interval cannot be established,
   keep capture blocked and report the limitation.

### Acceptance and stop conditions

- Exercise the production classifier, native filter construction and masking
  with synthetic fixtures, including zero, one and two verified cursors,
  reordered enumeration, movement, appearance, disappearance, ID reuse,
  duplicate and missing native matches, stale proofs, and retry exhaustion.
  Assert that rejected frames never reach a consumer. Use pixel sentinels
  to verify cursor, shadow and menu removal before and after scaling while
  preserving unaffected content. Keep all fixture pixels in memory.
- Negative cases must cover false cursor layers, non-Apple owners, missing
  identity fields, malformed bounds, incorrect scale, an extra noncursor
  overlay alongside a valid cursor, all six excluded apps, HUD changes,
  permission loss and filter errors. Test redaction and confirm no retry
  for any of these cases. Run revision 1's build, static analysis, regression
  suites and adversarial review. Record failed attempts separately.
- Require three consecutive successful doctor/self-check pairs in an
  isolated synthetic session. Include an observed verified cursor case,
  a controlled transition with a discarded frame, a deliberate Settings
  refusal attributed to the excluded app with grants intact, and recovery.
  Require Desktop true, both grants, exit zero and all four self-check
  booleans for each positive pair. Missing observations stay unverified.
  A generic refusal does not count as the exclusion test. No real vaults.
- Stop on any unresolved proof, privacy regression, persistent unrelated
  overlay or budget limit. No change to the release pin, host registration,
  scorecard, authority or live operating mode. Keep PR #482 in draft.
  On rollback unload only the new temporary job, have the Captain revoke
  the new grants, check original hashes and revert only revision 2 changes.
  The prior candidate stays on hold.

## Revision 1 — approved baseline

### Reproduction

On macOS 26.5 arm64, the login-session doctor reports capture, Accessibility,
event control and input monitoring granted. Desktop is false even though doctor
returns 0. Self-check exits 4 with App exclusion coverage failed. Microphone stays off.
Quartz metadata showed two intersecting windows without NSRunningApplication
bundle IDs. Both belonged to the Apple-signed WindowServer process. One had
main-menu level 24 and top strip bounds 1710 × 34. The other had level
-2147483626 below desktop level -2147483623 and display bounds 1710 × 1107.
These observations are diagnostic examples, never authorization constants.

In [v0.5.2](https://github.com/lymvista/DeskDive/blob/v0.5.2/src/desktop/macos/screen.rs#L673-L735)
an intersecting window without identity makes the scan uncertain. The exclusion-only
path at upstream d2e175e0620d495cd08d168d7fea26f5af0ca343 retains that rule.
Confirm the exact failing path in the instrumented build before enabling any change.

### Scope and sequence after approval

1. Create a NorthStar tracking issue, feature branch, rollback checkpoint and isolated
   worktree. Track usage in .agent/budgets/deskdive-macos-coverage.md.
   Preserve the original binary, profile, launcher and evidence. Record their digests.
2. Fetch pinned DeskDive v0.5.2 (629a22923 prefix, verify full tag commit).
   Inspect locked dependencies and build scripts. Use an isolated Rust toolchain
   and private build directory outside the repo. Cargo is currently absent.
   Build the unmodified baseline first. Keep network access limited to dependency
   acquisition. No global toolchain changes or upstream publishing.
3. Implement a minimal source patch for the macOS coverage scan and capture
   path. Limit it to the isolated guide pilot. Require live Apple platform signature,
   expected system executable, process identity and owner verification, valid
   display mapping and exact system surface geometry and layer. Never rely on
   owner name, PID, layer or bounds alone. Keep all six app exclusions, deny rules,
   HUD checks and every ordinary window check. Reject missing, changing or ambiguous
   metadata, unknown apps, other overlays, unsupported displays and fallback paths.
   Exclude the verified system surfaces from the captured output using native
   capture filtering and mask the full menu strip before any frame leaves capture.
   Revalidate identities and geometry around capture. Discard the frame on mismatch.
   If this cannot be proven safe, stop and report findings without enabling capture.
4. Keep the candidate in a separate private directory with its own identity,
   provenance and evidence. No changes to the release pin or upstream digest.
   Never carry the stock artifact pass forward to a modified binary. Use a
   temporary GUI login job with network restrictions, guide mode, disabled
   speech and brain, local decisions, standard review and zero spend. Remove
   jobs in finally. Captain grants any newly required macOS permissions.
5. Deliver a reviewable patch, regression tests, build and rollback guide and
   sanitized validation summary in a NorthStar PR. Limit tracked changes to
   docs/plans/deskdive-macos-coverage/, docs/guides/deskdive-macos-coverage.md,
   a new patches/deskdive/v0.5.2/ directory and required budget/evidence records.
   No binaries, screen contents, window names, credentials, host registrations,
   automatic permission changes, plan/run modes or release promotion.

### Acceptance and review

- Run formatting, static checks, locked build, upstream macOS coverage and capture
  tests, NorthStar pilot and adapter tests, and an adversarial review.
- Include negative tests for impostor owners, PID reuse, missing signatures,
  malformed geometry, changed display scale, excluded apps, unidentified third-party
  windows, stale frames and filter failure. Verify synthetic menu pixels cannot
  escape and excluded windows still block capture. No real vault content.
- In an isolated synthetic session require doctor Desktop true and self-check 0
  on three consecutive trials, plus a blocked excluded-app trial and recovery.
  Record only redacted outcomes. Keep any unobserved gates unknown. Verify
  physical double-Esc, local Confirm and network observations separately.
  No claim of a passed release scorecard for the experimental build.
- Stop on any privacy regression, unresolved build provenance or exhausted budget.
  Report the blocker. No production deployment or UI change is proposed.

### Rollback

Stop the candidate, unload its temporary job, revoke candidate-only permissions,
and return to the untouched stock launcher. Confirm original hashes and no
residual jobs. Remove only candidate-owned files after review. Revert the
NorthStar PR if merged. The original pilot stays on hold until validated.
