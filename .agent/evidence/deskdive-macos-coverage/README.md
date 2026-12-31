# macOS 26.5 arm64 diagnostic evidence for #481

2026-12-29. Stock login doctor granted capture and Accessibility but failed
Desktop. Self-check exited 4. The unmodified source built offline after locked
dependency fetch. Source commit 629a2292328dca6d7052e32d193662d581e40d87.
Cargo.lock SHA-256 9e231ec9fd58bdb49a9ae6835a03ed02a7c74d35dbdccb4676a3ab5be6756c06.
Local unmodified debug build SHA-256 27a1f7525cff79427e3602348ebdd06833fc8c33e928740e43a8dbd361252c57.
The release binary, launcher, login helper, policy and evidence matched their
private pre-test hashes. No release evidence is attributed to a local build.

One stock classifier test, four capture fixtures and the added metadata
reproduction test passed. The latter classified three intersecting windows
without bundle identity as uncertain. The count varied between two and three
during discovery. A dynamic Apple WindowServer signature check succeeded,
but the helper correctly rejected the unexpected third window. Neither a
fixed window count nor an Apple signature establishes safe pixels.

NorthStar adapter and pilot suites passed 20 tests. No live capture exception,
filter proof, permission inheritance or scorecard advancement is claimed.

Cargo fmt and Clippy passed. The test patch applies cleanly to a pristine
copy and reproduces the tested source byte for byte. The Swift metadata
probe compiled with warnings treated as errors. No login job remained.

## Candidate build

Four consecutive native metadata trials matched both WindowServer IDs after
two extra cursor-layer windows cleared. The unexpected set was rejected.
The probe did not read pixels. The immutable embedded Guide profile matches
the NorthStar generator. The isolated debug build uses the same source and
lockfile as the baseline, plus guide.patch. Local ad hoc signing uses the
separate identifier local.northstar.DeskDiveGuide481.

- Patch SHA-256 800a6499f9d84a796979eb2bfef6faba146562a7d4ae611e8b387541072322e2
- Local signed candidate SHA-256 c5ad29945601e7dc455616536768690a1645593108641a689dd8a5668cb39222
- Fresh application of guide.patch matched all six tested files byte for byte.
- Two build attempts failed on a CGPoint comparison and an unsafe FFI call.
  Both were corrected. The frozen build, formatting and Clippy passed.
- macOS screen suite 29 passed, 7 ignored. The original synthetic fixture
  bridge exercises the stock path. Separate tests cover menu masking, stale
  identity, changed dimensions, six app exclusions and anonymous windows.
- Native metadata assertions passed on the pilot Mac, including changed
  owner, birth time, scale, missing metadata and missing native content.
- All 20 NorthStar tests passed. Manual run, daemon and MCP command probes
  returned 2. Pre-grant doctor reported no inherited access. The login runner
  rejected false check fields. Original release hashes remain unchanged.

Live candidate display, HUD, excluded-app denial and recovery remain pending.
The candidate must not advance the release scorecard.

## Initial candidate consent check

The reviewed candidate digest and code signature verified. Three fresh login
jobs saw Screen Recording granted and Accessibility denied. Desktop failed,
including a Guide display proof refusal. Two additional unidentified windows
at the cursor layer were present in some samples. These observations do not
establish causality. No frame was accepted as evidence. The three required
successful trials, controlled exclusion test and recovery remain outstanding.

The runner now reports only recognized refusal categories. Two offline runner
tests passed, including redaction and strict self-check fields. The 20 adapter
and pilot tests passed again. No residual login jobs or stock hash changes.

## Live hold after consent was confirmed

Two subsequent candidate launches confirmed both capture and Accessibility.
Desktop still returned false with App exclusion coverage failed, including
a trial with a temporary synthetic AppKit window. The window closed and
no login job remained. No screenshots or window titles were recorded.

Metadata-only observations identified a third WindowServer surface at layer
-2147483602 and two intermittent cursor-layer surfaces. The third surface
persisted after the cursors cleared. These layers do not meet the approved
two-surface rule. Independent metadata samples cannot identify which exact
window invalidated an individual frame. No display exception was added.

The three required successful doctor and self-check pairs were not obtained.
The HUD, deliberate Settings exclusion, recovery, Confirm, physical stop and
telemetry remain unverified. Do not treat a denial on the ordinary desktop
as success for the controlled exclusion test. Stop live work under the
approved plan. No release promotion. Stock hashes verified again.

A final diagnostic began after the third surface cleared. A separate
metadata sampler saw two anonymous surfaces at 36 ms and four at 670 ms,
including two cursor-layer windows. Both grants were true and doctor reported
Guide display proof failed. These timings are relative to sampler start.
The capture path shares that error across snapshot and frame checks, so
the specific failure point is unproven. No further live trials authorized
by this result.

## Revision 2 instrumentation

The approved diagnostic build uses the same upstream commit and Guide patch
followed by diagnostics.patch. Fresh application reproduced the changed
source files byte for byte. The initial pre-grant job reported both grants
absent. The candidate refused run, MCP and daemon invocations with exit 2.

- Diagnostic patch SHA-256 58fad1cfc37c803912145a1c353cb217b4bb62514f98175bfc57cb6d55279f35
- Local ad hoc signed GuideProbe481 SHA-256 3dfd36de2cdaa249c21d6e7f6344581aeea72476d88fd3b45e57554686863a44
- Frozen build, formatting and Clippy passed. Screen tests passed 30 with
  seven ignored. Both native assertion suites, three runner tests and
  20 NorthStar adapter and pilot tests passed.
- The cursor diagnostic only categorizes refusals. A fixture demonstrated
  that owner and layer metadata alone can yield an ID without a valid
  surface. Nothing in this revision accepts a cursor or retries a frame.
  No successful live trial is claimed.

## Revision 2 live diagnostic — safety hold

On 2026-12-29 the digest-checked login job reported both Screen Recording
and Accessibility granted. Desktop was false. The runner returned 1 with
`initial_coverage cursor_listed`. The initial coverage scan rejected
cursor-layer surfaces before requesting an image. Native enumeration
matched each observed cursor ID once. This result does not establish
geometry, filter enforcement or the cause of every earlier refusal.

A separate metadata-only sample during a synthetic AppKit trial found
two on-screen Quartz windows at the runtime cursor layer. Their rectangles
coincided. Neither contained the pointer, neither matched the system cursor
image size, and neither matched the rectangle computed from Quartz pointer
position minus the system cursor hotspot. A second sample confirmed the
mismatch. The pointer was stable across enumeration. Quartz and AppKit
pointer positions agreed within one point after converting the vertical
axis. Neither rectangle contained the AppKit pointer even with one point
of padding. The display scale was 2×. The system cursor image was nonempty,
with stable size and hotspot. Its size and hotspot differed from the
standard arrow. No screen contents or coordinates were retained.

The geometry check and login diagnostic were separate observations. They
cannot bind an ID from one sample to a window from another. The observed
geometry independently fails the approval criteria. Stop before adding
any capture exception, masking path or retry. No successful doctor and HUD
pair, controlled exclusion, recovery or release scorecard pass is claimed.
Both native assertion suites passed. The synthetic window closed, temporary
jobs exited and all original and candidate hashes verified. The Captain
can revoke the temporary grants. No permissions were changed by the agent.

## Revision 3 single-window build

Approval commit 5e6a1e2. Rollback tag rollback/pre-deskdive-window-481.
Clean archive of upstream 629a2292328dca6d7052e32d193662d581e40d87 with
window.patch only. Prior display patches were not applied. The Rust static
library supplies Guide policy and synthetic window raster validation.
The Swift diagnostic uses only a desktop-independent window filter.
The general desktop driver is not integrated. Its observation model assumes
virtual desktop coordinates. This is a separate pilot, not a release.

- Window patch SHA-256 65a730e22b33b26a66b3526fbdc34af9d80235f90150a7157707db3f8ac1c39f
- Local ad hoc signed WindowGuide481 SHA-256 fabc6bc5c17993ac6661af72172992f817e909d0081ca6e4b598a35028c282b4
- Clean reapplication reproduced all three patched files. The embedded
  profile matched the generated native Guide policy. Prior hashes verified.
- Initial development launch refused focus before requesting pixels.
  A Swift concurrency build check then rejected the activation call.
  The callback-based activation verifies the returned child PID. The signed
  candidate passed the identity, selection handshake and local monitor ping
  before reporting missing screen permission. Zero images were requested.
  No Accessibility grant was requested. No residual launch job or fixture.
- Frozen static build and formatting passed. Clippy passed with one style
  warning recommending as_chunks over chunks_exact. The linked upstream
  archive retains Objective-C class metadata including a display selector.
  Source checks confirm the pilot uses exactly one single-window constructor.
  This static check does not prove runtime isolation.
- Rust policy and pixel tests 2 passed. Upstream macOS screen suite 27 passed,
  7 ignored. Upstream diagnostics 4 passed. Synthetic fixture tests 6 passed.
  Swift selection and delivery tests passed. Window runner tests 3 passed,
  prior runner tests 3 passed, NorthStar adapter and pilot tests 20 passed.
  Invalid run, MCP and daemon commands exited 2. No live success is claimed.

Pending the new binary's Screen Recording grant, three live pairs, synthetic
overlap and child isolation, intentional Settings refusal and recovery, and
physical keyboard verification. Keep #482 in draft.

## Revision 3 live window pilot, December 29 (Chicago)

Verified the signature and digest of the previously reviewed WindowGuide481.
Screen Recording was available. No Accessibility permission was requested.
The first doctor requested one frame but rejected it as stale and delivered
zero. This is a failed trial. The candidate and checks remained unchanged.
A separate metadata sampler observed changes in the synthetic window bounds
on a fresh run. This does not establish which field changed on the first run.

| Fresh selection | Requested | Accepted | Outcome |
| --- | ---: | ---: | --- |
| Three consecutive doctor and self-check pairs | 9 | 9 | All six exited 0, window source and pattern verified |
| Adjacent same-app window | 2 | 2 | Marker absent |
| Overlapping same-app window | 2 | 2 | Marker absent |
| Attached child panel | 2 | 2 | Marker absent |
| Foreign panel launched after selection | 2 | 2 | Marker absent |
| System Settings focus change | 0 | 0 | Expected excluded refusal, exit 4, screen grant retained |
| Fresh doctor and self-check after closing Settings | 3 | 3 | Recovered, both exited 0 |

All positive self-checks reported a visible HUD, a responding fixture monitor
and the correct target pattern with the HUD present. The 20 accepted frames
in these positive checks were validated in memory. No pixels or coordinates
were saved. Results apply only to the signed synthetic test and the configured
color tolerance. This is not a general desktop driver, nor does it establish
the safety of real app content. No release score was changed.

The first physical stop attempt reached the end of the observation interval
with reason scenario and exit 4. Do not count this as an observed stop.
The window and fixture checks, three runner tests and 20 NorthStar tests
passed again. The stock and all three reviewed executable hashes matched.

On a user-timed second attempt the stop scenario reported stopped and
exit 4 after both frames were accepted. This is evidence of termination.
The aggregate HUD, monitor and pattern flags are false for every interrupted
run by construction. The exit code alone cannot distinguish double Escape
from any other fixture termination. The Captain confirmed clicking Start, seeing
the Guide banner and pressing Escape twice. The test window closed
immediately by direct observation. This verifies the focused fixture's
physical stop and banner visibility. No elapsed time was measured, and
readability and clipping were not separately assessed. No fixture process or temporary
pilot job remained. No global input privileges were granted by the pilot.
