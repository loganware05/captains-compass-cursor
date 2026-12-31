# Native window coverage · #483 · 2026-12-31

**Insufficient for live admission.** On macOS 26.5 with SDK 15.2, the
signed lab exercised real nonactivating AppKit panels. No screen or audio
sample, global input monitor, permission request, title collection or
TextEdit session was involved. See [commands](../../../patches/deskdive/v0.5.2/window/compare/lab/README.md#native-window-experiment).

## Results

Each completed run had 16 confirmed appearances and four confirmed
quiet controls. No ambiguous producer transitions were excluded. The
initial launch failure returned no measurements. After the first completed
run, the observer retained the original window number through close,
reported control availability and counted a lone valid appearance as
partial. The runs have different inventory scoring and are shown separately.

| Run and source | Both edges | One edge | Miss | Unknown | Quiet controls | False positives | Unknown controls |
|---|---:|---:|---:|---:|---:|---:|---:|
| Initial AppKit | 0 | 13 | 2 | 1 | 4 | 0 | 0 |
| Initial inventory | 0 | 0 | 0 | 16 | 4 | 0 | 0 |
| Refined AppKit | 1 | 8 | 6 | 1 | 4 | 0 | 0 |
| Refined inventory | 0 | 5 | 0 | 11 | 3 | 0 | 1 |

Refined run by target duration. Each row has four exposures, two per
lifecycle. Values are counts in pair / partial / miss / unknown order.

| Target ms | Measured ms | AppKit | Inventory |
|---|---|---|---|
| 32 | 35–40 | 1 / 2 / 1 / 0 | 0 / 0 / 0 / 4 |
| 50 | 51–54 | 0 / 2 / 2 / 0 | 0 / 2 / 0 / 2 |
| 75 | 77–81 | 0 / 2 / 1 / 1 | 0 / 1 / 0 / 3 |
| 150 | 156–160 | 0 / 2 / 2 / 0 | 0 / 2 / 0 / 2 |

The only paired notification came from a newly created 32 ms target.
Refined create/close totals were 1 / 6 / 1 / 0 for AppKit and
0 / 3 / 0 / 5 for inventory. Reused order-in/out totals were
0 / 2 / 5 / 1 and 0 / 2 / 0 / 6 respectively.

## Interpretation and limits

Producer confirmation uses isVisible and stable window number before
and during the interval plus hidden state immediately afterward and after
settling. This establishes AppKit ordering, not physical pixel visibility.
The independent observer listens for didChangeOcclusionState, which
describes occlusion rather than creation or destruction. It separately
polls SCShareableContent.currentProcess every 100 ms. A positive edge
must arrive during the interval, a negative edge after hiding and within
200 ms. A late first sighting, stale or duplicate edge, missing reference
or polling gap is unknown. A missing edge cannot establish absence.
Refined onset phases varied from 6 to 92 ms after the prior poll for
exposures. Six exposures and one quiet control had at least one missing
on-screen reference. No cause was established. The controls did not
produce false positives in observable intervals.

No independent, attributable WindowServer feed was available within
the allowed access. Historical correlation cannot substitute for it.
Do not generalize these small samples to all apps, treat them as a
continuous feed or relax Guide's refusal. No pilot score change.

## Review

Offline tests cover gaps, wrong generations, stale, late, reversed and
duplicate edges and control false positives. Both repeats of the synthetic
suite passed. The existing comparison tests, strict signing and ordinary
policy refusals passed. Both reference copies matched. No matching workers
or build directories remained. The panels ignore clicks and never request
keyboard focus. The foreground session and nonactive app checks passed.
No browser UI changed. Revert the scoped commit to roll back to the
local checkpoint rollback/pre-deskdive-native-coverage at 93c684a.
