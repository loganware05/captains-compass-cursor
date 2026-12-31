# Final safety review for the supervised TextEdit trial

Reviewed 2026-12-30 against 64d9c55, including independent Gemini Helium
review. The installed Guide digest matched the successful local build.
The adapter matched the reviewed copy. The checks used the same signed
helper, with no change to permissions. All four attended safety trials
passed. Keep #484 in draft pending cleanup and report validation fixes.
This review does not clear general desktop capture or unattended use.

## Observed results

The Captain exercised the physical controls and reported all four
closures. The launcher required CLI exit 2, a Guide-stage result, the
expected reason and counts, confirmed false, and no remaining helper
or temporary launchd job. Each run included a fresh fixture self-check.
The user left one disposable blank document open and entered no text.

| Trial | Reason | Accepted / requested | Confirmed | Cleanup |
| --- | --- | --- | --- | --- |
| Stop before Start | stopped | 0/0 | false | clean |
| Double Escape after Start with TextEdit focused | stopped | 1/1 | false | clean |
| Stop button after Start | stopped | 1/1 | false | clean |
| Leave TextEdit focused until automatic timeout | timeout | 1/1 | false | clean |

The measured timeout was approximately 59.39 seconds from first observed
helper process to disappearance, sampled about every 150 ms with a
monotonic clock. The normal timer is 59 seconds from helper startup.
This was a native timeout report, not an outer launcher timeout. The
measurement excludes fixture startup. No key-to-exit latency was measured.
A separate final check found no matching helper, fixture process or job.
The two cancellation routes emit the same reason. Route attribution
comes from the attended sequence and Captain report.

The native Guide test binary and 43 focused Python tests passed (14
window, 20 stock DeskDive, 6 launcher, 3 fixture runner). Separate offline
fault probes reproduced two issues below. They launched no desktop jobs.

## Findings and required follow-up

1. **Launch cleanup.** The bootstrap call in window.py precedes the
   cleanup block. Simulating a bootstrap timeout observed only bootstrap,
   with no bootout attempt. A job registered before a lost reply could
   remain loaded. A bootout error can also mask the original outcome.
   Handle ambiguous registration, remove only the exact owned job, and
   independently verify absence. Test failed registration, lost reply and
   failed cleanup. No leak was observed in the attended trials.
2. **Result integrity.** The Guide caps requests at two. The Python
   parser accepted a synthetic successful 3/3 report. Enforce the actual
   two-frame contract and reject impossible confirmations. Distinguish
   missing helper output and signal termination from a missing install
   or session timeout. No real session reported more than two requests.
3. **Window inventory.** The 400 ms interval follows stream stop. Focus,
   process identity and the sole accessible document are checked in that
   interval. The full ScreenCaptureKit inventory is checked afterward.
   A transient surface absent from Accessibility may appear and disappear
   between inventories. The earlier extra surfaces remain unexplained.
   Keep the dedicated single-window filter and restrictive target checks.
   Establish transient behavior before expanding access.

## Boundaries

The tested cancellation points were before Start and at the typing
prompt, after baseline capture had stopped. Termination inside a pending
native capture relies on process exit and was not verified here. The
watchdog uses a PID without process birth and repeated sleeps. The normal
timeout result does not prove a strict deadline under scheduler stalls,
sleep or a blocked main thread. Global Escape depends on macOS event
delivery. The independent Stop button and preflight remain necessary.
The private manifest assumes a trusted local account. The direct IP
sandbox is not complete IPC isolation. No input injection, OCR, display
fallback, model routing or saved screenshots were used.

Rollback and helper-specific permission removal are documented in
docs/guides/deskdive-window-workflow.md. Keep the isolated account and
grants unchanged unless the Captain requests removal.

## Hardening follow-up · 2026-12-30

The review above describes 64d9c55. Follow-up changes address the three
findings in source. The previously provisioned helper remains unchanged.

- The launcher reconciles registration on failure, timeout or normal
  completion. It matches the exact private plist, limits removal attempts
  and verifies absence. An unverifiable cleanup fails the operation.
  Offline tests covered delayed registration, wrong owner path, denied
  lookup, signal exit, missing output and stuck removal. On this Mac,
  launchd reported status 113 after removal. Three inert jobs running
  the system true executable verified normal cleanup and simulated lost
  registration and removal replies. The injected timeout came after
  launchctl completed. These tests cannot rule out arbitrarily late
  registration, abrupt launcher death or host failure.
- The adapter rejected 3/3 success and accepted 2/2 confirmed. The helper
  retains its independent two-request ceiling.
- The new stream path repeats full inventory checks five times. Synthetic
  tests injected an extra visible surface at each observation in turn and
  verified immediate rejection. Tests also covered target replacement,
  disappearance, a second layer-zero window and stable observations.
  This closes the deliberate 400 ms inventory gap. It cannot establish
  continuous visibility or identify the original transient surfaces.

The new signed build passed offline checks. The prior attended completion,
Stop, Escape and timeout results apply only to the earlier installed build.
Keep the PR in draft pending live retesting. No production clearance.

Independent recheck prompted a longer reconciliation window for late
registration and additional checks after a second removal attempt.
The launcher allows four seconds for an ambiguous registration to become
visible. Post-registration polling errors report monitor_failed. Tests
covered delayed registration, delayed removal, polling failure and
KeyboardInterrupt. The interrupt propagated after cleanup even when
absence was uncertain. Final validation passed 45 focused Python tests,
native GuideTests, signature verification and the three inert-job cases.

## Supervised hardened-build trial · 2026-12-30

The signed helper and launcher for e633123 were provisioned in the
isolated test account with a private backup of the previous build.
Native and 16 focused window tests passed. The installation and doctor
checks passed (1/1), and the mandatory synthetic self-check permitted
Guide launch. The Captain observed Trial stopped.

Guide reported post_multiple_layer_zero with 1 requested, 0 accepted
and confirmed false. At one of the post-capture observations the bound
window was present and more than one on-screen layer-zero window belonged
to the TextEdit process. This is a safe refusal and a failed completion
test. The observation does not prove another document was open, identify
the other surface or establish how long it lasted. No residual matching
job or helper process was observed. No further live tests were run.

Keep the PR in draft. The successful completion and safety results on
64d9c55 cannot be applied to this build. Do not weaken the inventory
guard or substitute the earlier build to claim a successful retest.

The [retrospective metadata diagnostic](TRANSIENT_DIAGNOSTIC.md) matched
the extra surface to a 68 ms lifetime in the hardened trial. Provenance
remains unverified. The refusal remains in force.
