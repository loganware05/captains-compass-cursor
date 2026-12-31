# Budget Stop Report · DeskDive fixture comparison (#483)

## Limit Reached

- Which limit: `failed_validation_cycles` (under `deskdive-fixture-comparison`)
- Threshold: `1`
- Actual value: `2` (1 Swift compile failure + 1 offline test assertion failure)
- Date: `2026-12-30`
- Original closed budget: `.agent/budgets/deskdive-window-workflow.md` (`18/18` iterations remain untouched and closed)

## Work Completed

- Created rollback checkpoint tag `rollback/pre-deskdive-fixture-comparison` at `60f263fbdbd9c99e1ef6ae5a3a6887e05e147d8f`.
- Recorded baseline hashes of existing reviewed binaries (verified unchanged at stop):
  - `window-pilot/WindowGuide481`: `fabc6bc5c17993ac6661af72172992f817e909d0081ca6e4b598a35028c282b4`
  - `iter16/TextGuide483`: `eafc8b0ef9ab2e069374e6020e648eabbb42a8c372b8f000347a6fe49d2057f1`
- Verified macOS 15.2 SDK headers (`SCScreenshotManager.h`, `SCStream.h`):
  - `captureSampleBuffer(contentFilter:configuration:completionHandler:)` is available (`macos(14.0)`) and does not document whether `SCStreamFrameInfoStatus` is attached to returned sample buffers.
  - `SCFrameStatus` is `NS_ENUM(NSInteger, SCFrameStatus)` with values `0..5` (`complete`, `idle`, `blank`, `suspended`, `started`, `stopped`).
  - `SCStreamFrameInfo` is `typedef NSString * SCStreamFrameInfo NS_TYPED_ENUM`.
- Added fixture-only diagnostic and offline test suite under `patches/deskdive/v0.5.2/window/compare/` (`Compare.swift`, `Tests.swift`, `build.sh`) with zero modifications to `scripts/northstar`, `orchestrator/`, `Window.swift`, `Main.swift`, `Guide.swift`, or installed helpers.
- Verified `CompareTests` compiled cleanly with `-warnings-as-errors` and strict ad-hoc signature verification on the second build, and passed the first 12 `AttachmentClassifier` assertions (including `nil`, empty array, multiple elements, non-dictionary elements, non-`CFString` keys, missing `.status`, string `"0"`, `kCFBooleanFalse`/`kCFBooleanTrue`, `0.0`, and `0.5`) before stopping at the `99` out-of-range assertion.
- Removed temporary build directories (`cmp483.*`) and re-verified installed helper hashes and manifests were untouched.

## Work Remaining

- Fix `AttachmentClassifier.classify` to reject out-of-range `status` values explicitly (see Current Failures) and complete the offline `CompareTests` suite (`SampleValidator`, `OneShotGate`, `InventoryTracker`, `DecisionGate`).
- Build and smoke-test `CompareDiag483` outside `nswindowtest` (verifying exit 4 / `reason: "policy"` with zero capture).
- Address self-review findings in `Compare.swift` (outer watchdog timeout for `SCScreenshotManager.captureSampleBuffer`, preserving `frame_stop_timeout`/primary refusal separately from post-observation results).
- Attended `nswindowtest` comparison (Step 2) remains **blocked / unverified** under the current "no new grants" rule (see platform finding below).

## Current Failures

1. **Compile failure (Validation 1):** `Reason` lacked `Error` conformance (`Tests.swift:307`). Fixed by adding `Error` to `enum Reason: String, Codable, Error`.
2. **Test assertion failure (Validation 2):** `CompareTests` failed at `FAIL: out-of-range status -> attachment_status_invalid` (`Tests.swift:133`). The test passed `NSNumber(value: 99)` to `AttachmentClassifier.classify`. The exact returned `Reason` was not printed before stopping; `Compare.swift:114` relied on `SCFrameStatus(rawValue:)` returning `nil` rather than explicitly checking the six documented raw values (`complete`, `idle`, `blank`, `suspended`, `started`, `stopped`). Stop honored immediately without patching or re-running.

### Additional self-review findings (unpatched due to stop)

- **No outer watchdog for `captureSampleBuffer`:** If `SCScreenshotManager.captureSampleBuffer` never invokes its completion handler, `CompareRunner` can hang indefinitely (unlike `Guide.swift`'s 59-second watchdog).
- **Failure-reason precedence:** If `StreamOnce` returns `.frame_stop_timeout` and `runPostSequence` returns a post-capture violation, `OneShotGate.applyPostObservation` overwrites the state rather than preserving both codes separately (`frameReason` still captures the first).
- **`CFNumber` range check:** Using an explicit allowlist of the six `SCFrameStatus` `rawValue` constants removes any ambiguity around ObjC `NS_ENUM` bridging and `NSNumber` conversion.

### Platform blocker for Step 2 (attended `nswindowtest` comparison)

`CompareDiag483` is a new ad-hoc signed binary with its own identifier and CDHash. Under macOS TCC, it does **not** inherit Screen Recording grants from `WindowGuide481` or `TextGuide483`. Because the approved plan strictly forbids **new grants**, **overwriting installed helpers**, and **TextEdit**, Step 2 cannot run against `nswindowtest` without either:
- Captain approval for a single temporary Screen Recording grant for `CompareDiag483` in `nswindowtest` (to be revoked at cleanup), OR
- leaving Step 2 explicitly **blocked / unverified** and limiting the result to offline evidence and the SDK documentation boundary.

## Decision Under Review Gates

- **Gate outcome:** `inconclusive` (offline validation stopped at budget limit; attended fixture comparison was not run and remains unverified).
- **#484 status:** Remains in draft. No live Guide change is authorized.

## Last Known Good Commit

- `60f263fbdbd9c99e1ef6ae5a3a6887e05e147d8f` (design review complete; zero production changes)

## Rollback Checkpoint

- Tag: `rollback/pre-deskdive-fixture-comparison` (`60f263fbdbd9c99e1ef6ae5a3a6887e05e147d8f`)
- Prior checkpoint preserved: `rollback/pre-window-guide-483`
- Temporary build dirs verified deleted (`NO_CMP483_TMP_DIRS`)
- To roll back working tree changes: remove `patches/deskdive/v0.5.2/window/compare/`, `.agent/budgets/deskdive-fixture-comparison.md`, and `.agent/evidence/deskdive-fixture-comparison/`, and restore `docs/plans/deskdive-window-workflow/IMPLEMENTATION_PLAN.md` from `60f263f`.

## Estimated Cost Used

- Amount (USD): `$0`
- Is estimate: `true`
- Active time estimate: `8` minutes of `30`

## Recommended Next Action

Approve **2 additional failed validation cycles** (raising `deskdive-fixture-comparison` limit from `1` to `3`, keeping `3` iterations / `30` minutes / `$0` spend) to:
1. Replace `SCFrameStatus(rawValue:)` with an explicit allowlist of the six documented `SCFrameStatus` values, add the outer watchdog timeout, and run the complete `CompareTests` suite + `CompareDiag483` fail-closed outside-`nswindowtest` smoke test.
2. Decide explicitly whether to (a) authorize one temporary Screen Recording grant for `CompareDiag483` in `nswindowtest` to run the two-session fixture comparison (revoked afterward), or (b) keep Step 2 blocked/unverified pending a separate decision.

## Captain Decision

<!-- Record after Captain responds -->

## Second stop · 2026-12-31

Offline continuation reached both limits at 3/3 iterations and 3/3
failed validation cycles. Approximately 11/30 active minutes, $0
estimated incremental spend. The original workflow ledger stays closed.

CompareTests built with warnings as errors, passed strict signature
verification and ran to completion. Included unknown status rejection,
padded BGRA, missing screenshot callback, duplicate rejection, retained
stop timeout, window replacement and transient inventory checks.

CompareDiag483 failed to compile at Compare.swift line 777. Swift forbids
passing the main actor's stored tracker inout across an async suspension.
The two outside-account refusal checks did not run. The temporary output
directory was removed. Both local helper reference copies match the
reviewed manifest. No permissions or installations were changed.

The command entry point has been closed in source because the draft
runner lacks attended Start, emergency stop, parent monitoring and
in-flight observation. Do not enable it. No live comparison or TextEdit
trial took place. Evidence remains inconclusive. No PR push.

Proposed next decision is one additional offline iteration and one
additional failed cycle (4 cumulative each, same time and cost limits).
Use an execute-local tracker, rebuild both targets and verify both
outside-account refusals. Preserve the closed entry point and rollback
checkpoint 60f263f. No new grants.

## Fourth iteration · 2026-12-31

The Captain approved the offline extension. Moving InventoryTracker into
execute removed the Swift actor isolation error. Both builds passed with
warnings treated as errors and strict ad hoc signature verification.
CompareTests passed. Outside nswindowtest, both stream and
screenshot_sample_buffer returned exit 4 with exactly method and policy
reason on stdout and empty stderr. The command never invokes the draft
runner. It returns unsupported in the isolated account by inspection.

Reproduce in the window/compare directory with CARGO_TARGET_DIR set to
the patched fixture build containing debug/libdeskdive.a. Use an empty
private absolute directory for OUT and an absolute fixture pin file.

```sh
bash build.sh "$OUT" test
"$OUT/CompareTests"
bash build.sh "$OUT" diag "$PINS"
"$OUT/CompareDiag483" compare --method stream --json
"$OUT/CompareDiag483" compare --method screenshot_sample_buffer --json
```

The temporary build directory was removed and both local helper reference
copies matched the reviewed manifest. No grant, installed binary or
production command changed. No capture occurred. The comparison remains
inconclusive. The runner still needs independent review of consent,
cancellation, parent monitoring, duplicate delivery and observation
coverage before any live use. Roll back the offline work by reverting
its scoped commit. Keep the previous checkpoint.

Stop at 4/4 iterations, 3/4 failed cycles, approximately 12/30 active
minutes and $0 incremental spend. No further execution authorized.
