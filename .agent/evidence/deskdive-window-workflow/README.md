# Window workflow validation · #483

2026-12-29, Apple Silicon macOS. Based on #482 at e0fdf2d.

- Reviewed pilot executable through NorthStar twice. Doctor accepted 1/1
  and self-check 2/2 each time. Sibling, overlap, child and foreign pilot
  scenarios each accepted 1/1 with exact fixture pixels. Settings returned
  excluded with 0 requests and 0 accepted. Recovery self-check passed 2/2.
  No temporary window jobs remained.
- Offline Python checks passed for window workflow and CLI (13), stock
  adapter and pilot (20), launcher (6) and original fixture runner (3).
  Repository doctor passed. Clean frozen Rust build and formatting passed.
  Rust suites passed 2 policy, 27 screen and 4 diagnostics tests with 7
  ignored. Clippy completed with the inherited chunks_exact warning.
  Swift fixture, binding and Guide tests passed. Signed helper built.
- Independent review identified launch attribution, watchdog, keyboard,
  target and completion gaps. Changes included launchd jobs, parent checks,
  explicit timeout, shortcut and focus checks, rejection of sheets and
  multiple instances, timestamped complete samples, selection and activity
  gates, and stricter build and install checks.
- The ordinary account returned isolation_required before Guide launch.
  No isolated test account was verified. No TextEdit capture was attempted.
  Helper-specific permission attribution, real metadata availability,
  plain-text setup, native readability, keyboard access, physical stop,
  disconnect, timeout and real target isolation remain unverified. No
  stock score change. No browser UI or deployment.

### Approved extension

The isolated account passed fixture checks. After refreshing the rebuilt
helper grants, the attended diagnostic reported window_hidden_extra.
ScreenCaptureKit returned one on-screen target and additional hidden
surfaces. No frame was requested. The next build requires one visible
candidate and separately checks the single AX window, focused editor
membership and matching bounds. Native selection and confirmation tests
passed. All 14 focused window tests and 20 stock tests passed. Live
confirmation remains unverified.

The subsequent isolated trial at 0477ddd passed window selection and the
pre-Start Escape test. The first TextEdit request returned stale with 1
requested, 0 accepted and confirmation false. No helper job or process
remained. See the second stop in BUDGET_STOP_REPORT.md.

### First-frame diagnostics

A synthetic CMSampleBuffer test covered timing, attachment status,
format, dimensions, invalidation and pixel changes versus row padding.
The native tests and 34 focused Python tests passed. The live screenshot
reported frame_attachments (1 requested, 0 accepted). The next launch
reported ax_not_empty before capture (0 requested). Neither reached
confirmation. A separate attended stream trial was prepared against the
same signed binary and grants.

The subsequent attended retry returned ax_binding, 0 requested, 0 accepted
and confirmed false. It did not reach frame acquisition. No remaining
helper process or temporary job was observed. See the third budget stop.

### First verified attended TextEdit completion · 2026-12-30

The later trial of the earlier binary reached the typing prompt and then
failed stream shutdown (2 requested, 1 accepted). The revised helper stopped
sampling while the Captain typed. Two trials then rejected additional
visible surfaces in the immediate post-capture inventory.

The successful build checked focus, process birth and the single accessible
document four times during a 400 ms stream teardown interval, followed by
the full window inventory. Extra visible surfaces still fail that inventory.
The observations do not establish what caused those earlier surfaces.

The signed and pinned helper ran under the isolated standard account.
Doctor accepted 1/1 and the mandatory fixture self-check passed. The
Captain reported Terminal confirmation. The separate redacted Guide record
matched with reason ok, requested 2, accepted 2 and confirmed true. No
temporary window jobs or helper processes remained. No text or pixels were
stored in evidence. Native tests and all 34 focused Python tests passed.

This is one successful supervised exercise. The Guide relies on user
confirmation of the actual spelling. Live post-Start physical cancellation,
timeout and broader app compatibility remain outside this result.

### Final attended safety verification

All four controls passed on 64d9c55, including an approximately 59.39 s
native timeout. See the [safety review](SAFETY_REVIEW.md) for scope,
remaining cleanup and report-validation issues, and test limitations.
