# TextEdit additional surface diagnostic

2026-12-30 · #483 · metadata only

## Finding

The hardened trial detected a short-lived extra surface at the upper left
of the shared window. The evidence strongly suggests a surface associated
with screen sharing. It does not establish a UI label, a trusted creator,
or a safe exception. There is no evidence here that the Captain opened a
second document. Keep the multiple-window refusal.

## Retrospective method

Use the existing macOS unified log for the attended test periods. No new
Guide session, window capture, title lookup, input event, document access
or additional permission grant was needed. The saved evidence contains
aggregate results only. Do not export raw system logs.

1. Group the Guide's ScreenCaptureKit stream registration and deregistration
   events. Bound each window inventory by its shareable-content summary.
2. Compare the last visible inventory before registration with the first
   available one after deregistration. Match by transient window number
   in memory. Count added, missing and moved or resized surfaces.
3. Correlate the new number with WindowServer add/remove events and the
   sharing-context start/end events. Compare the relative origin with the
   shared window in Control Center's ScreenCaptureKit metadata. Do not
   infer identity from size or timing alone.

## Observations

Across 11 historical stream requests, each registration interval had one
nearby sharing context and one matched window add/remove pair. The
recorded lifetimes ranged from 32 to 76 ms. Ten requests had a subsequent
inventory within 1.2 seconds. One did not and is excluded from comparisons.
The first post-stream inventory contained the extra window in three cases.
Each showed exactly one new visible window, no missing visible windows
and no bounds changes among the retained windows. In all three, the
additional surface measured 66 × 20 points and was inset 6 points from
both the top and left edges of the shared window. The three Control Center
references per affected request agreed on the shared target.

| Observation | Added after sharing began | Removed after sharing ended | Lifetime | Inventory after deregistration |
| --- | --- | --- | --- | --- |
| Earlier rejection A | 4 ms | 39 ms | 71 ms | 14 ms |
| Earlier rejection B | 3 ms | 28 ms | 52 ms | 11 ms |
| Hardened rejection | 4 ms | 30 ms | 68 ms | 13 ms |

The hardened inventory logged the extra surface approximately 15 ms
before WindowServer logged its removal. The native refusal identified
multiple layer-zero windows for the target process. The timing values
are differences of logged event times at millisecond precision, not
measurements of pixel visibility or proof of which component drew it.

Two other early inventories were already clear. Five delayed inventories
arrived 606–786 ms after deregistration and did not contain the added
window. This explains how a delayed check can miss the condition. The
earlier successful run does not validate ignoring the extra surface.

## Decision

Do not admit the failed frame, restore a blind delay, or allowlist a
window by geometry, lifetime or title. No capture logic changed. If work
continues, first evaluate whether a documented system signal can verify
the extra surface's provenance or whether a different single-window
capture lifecycle can avoid it. Require independent overlap and
cancellation tests before changing acceptance. Keep the PR in draft.
