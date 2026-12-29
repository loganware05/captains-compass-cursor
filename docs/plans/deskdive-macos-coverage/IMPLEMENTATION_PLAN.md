# DeskDive macOS display coverage compatibility pilot

Status: APPROVED by Captain on 2026-12-29 (#481)
Date: 2026-12-29
Related work: #475, ADR-133. Separate from the approved Batch 6 harness.

## Reproduction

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

## Scope and sequence after approval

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

## Acceptance and review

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

## Rollback

Stop the candidate, unload its temporary job, revoke candidate-only permissions,
and return to the untouched stock launcher. Confirm original hashes and no
residual jobs. Remove only candidate-owned files after review. Revert the
NorthStar PR if merged. The original pilot stays on hold until validated.
