# TextEdit Guide capture lifecycle review

2026-12-30 · #483 · Design only

## Decision

Keep refusing every observed additional target layer-zero window.
Investigate whether a single screenshot sample buffer can meet the
existing evidence requirements on a known synthetic window. First
determine whether the API supplies usable frame metadata. That question
can rule out this path before another TextEdit session.

The [prior diagnostic](TRANSIENT_DIAGNOSTIC.md) found an add/remove
pair near all 11 stream requests. Only three of ten usable post-stream
inventories saw it. The hardened build caught it after the first request
and accepted zero frames. An empty later inventory cannot clear an
earlier violation. Timing, dimensions, position, owner and a title
cannot authenticate the component that drew a window.

## Public API boundary

Apple's [SCWindow](https://developer.apple.com/documentation/screencapturekit/scwindow)
exposes ownership and window characteristics. I found no documented
role or trusted association between an additional window and a specific
system sharing indicator. An application signature authenticates the
process without establishing the purpose of each of its windows.

The [single-window filter](https://developer.apple.com/documentation/screencapturekit/sccontentfilter/init%28desktopindependentwindow%3A%29)
chooses the source. Its included-window list describes selection.
The installed macOS 15.2 SDK describes
[includeChildWindows](https://developer.apple.com/documentation/screencapturekit/scstreamconfiguration/includechildwindows)
for display-bound sharing. Guide already sets it false. Neither setting
proves the provenance of a separate surface. A picker would also leave
that question open.

Apple's [screenshot manager](https://developer.apple.com/documentation/screencapturekit/scscreenshotmanager)
offers a sample-buffer request without a client-managed stream. The
SDK supports that call. There is no basis here to assume it avoids the
same sharing lifecycle or always supplies
[frame status](https://developer.apple.com/documentation/screencapturekit/scstreamframeinfo).
The existing Guide reported `frame_attachments`. Its single guard folds
a missing array, failed Swift conversion and unexpected count into one
error. The reason remains unresolved.

## Alternatives and limits

- A longer stream would allow capture between the two consented samples.
  Starting it early would also cross the Start boundary. Reject both.
- A delay, a retry until clear or an exception for a short-lived window
  would miss a real overlapping window. Preserve immediate inspection
  and every subsequent check.
- The synthetic image fixture can compare every pixel with a known
  pattern. A bare image lacks the Guide's sample timing and completion
  evidence. Keep image-only validation confined to that fixture.
- A future guidance-only mode could use manual confirmation without
  pixels. It would need distinct consent and reporting, and could never
  count as a successful two-frame exercise. No mode change is proposed.

## Proposed experiment

Use the same pinned synthetic target, known pattern, dimensions, single
window filter, cursor exclusion and disabled audio for both methods.
Keep binding, deadline, explicit Start, Stop, double Escape, parent-loss
and cleanup checks. Each session allows one request and one callback
for inspection. Reject duplicate or late delivery. Never switch methods
inside a session. Keep display capture, input injection and text access
disabled.

1. Check raw Core Media array presence with creation disabled, then
   cardinality, dictionary type, typed bridge and the documented status
   key. Distinguish absent, empty, multiple, malformed, bridge failure,
   missing status, invalid status, incomplete and complete. Reject every
   ambiguous case. Never synthesize a status or accept a default value.
2. Apply the existing ready, valid, host-clock epoch, request interval,
   one-second limit, dimensions and BGRA checks. Validate the known
   pattern within the callback only after those checks pass. Discard
   the buffer immediately. Never persist pixels, hashes or attachments.
3. Compare before, in-flight where observable, immediate post-request
   and four subsequent 100 ms inventories. Correlate available add/remove
   events as in the prior diagnostic. Track observations independently
   of frame validity. A missing observation is unknown. Polling alone
   cannot establish absence between checks.
4. Retain only method, bounded reason codes, observation coverage,
   aggregate surface counts and cleanup outcome. No raw events, process
   or window IDs, titles, paths, timestamps or document data.

## Decision gates

A useful control reproduces the transient in the event history. Its
frame must still be refused on observed ambiguity. If the control does
not reproduce, event coverage is incomplete or attribution is uncertain,
report the comparison as inconclusive. Reject the candidate if it also
shows a transient or fails any sample or isolation check. Even a clean
candidate with a positive control warrants only further evaluation.
The fixture cannot establish how TextEdit behaves.

Offline tests must cover the metadata cases above, stale and future
frames, a matching-size impostor that vanishes before the next poll,
target replacement, cancellation during callback and after capture,
timeout, parent loss and teardown failure. A stopped session must never
report success. Independently review these cases before considering
integration. A future release still requires two valid changed TextEdit
samples, manual confirmation and all four attended safety trials on the
same final build. Keep the pilot score and release gate unchanged.
