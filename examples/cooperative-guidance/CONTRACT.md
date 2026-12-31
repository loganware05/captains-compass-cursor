# Cooperative workflow protocol v2

## Trust boundary

This is a language-neutral specification and offline reference model.
An adapter runs inside the product. A trusted supervisor pins one reviewed
application identity and an immutable descriptor before issuing a fresh
session challenge. A self-declared app ID is insufficient. A live binding
must verify both processes and their relationship, use private local IPC,
restrict network access and reap only owned children. The offline checker
assumes the supplied descriptor and the first challenge for replay. It
cannot prove identity, challenge freshness across files, elapsed wall time,
user intent, successful teardown or the truth of an application report.

Only fixed codes cross the boundary. Step names and timing still reveal
progress. Use generic pre-reviewed names, avoid sensitive predicates,
and never encode user data in names, revisions or timestamps. Do not
persist live transcripts, challenges, text, paths, hashes, window metadata,
keystrokes or images. A runtime result must be labeled cooperative and
separate from screen evidence, pilot scoring, approvals and deployments.

## Descriptor

[JSON Schema](workflow.schema.json) defines the exact fields. UTF-8 JSON,
4096 bytes maximum, one object, no duplicate or additional keys.

| Field | Rule |
| --- | --- |
| protocol | Exactly `cooperative.v2` |
| app, workflow, release | Each is a code of 1–32 ASCII characters starting with a lowercase letter, followed by lowercase letters, digits or underscores |
| steps | 1–16 unique codes in dependency order |

Instruction codes are derived from the step list. No paths, URLs, dynamic
predicates, executable expressions or extensions are allowed. Unknown
capabilities and incompatible versions fail before Start. A different
protocol requires explicit negotiation and review. Never downgrade or
switch to capture automatically.

## Exchange

An exchange has an app event and a supervisor instruction, strictly
alternating. For conformance, normalize verified teardown as the final
`close` exchange. The live host emits this record on behalf of the app
only after checking peer exit and cleanup. No reply to a dead peer is
required. A disconnect without that verification is a failure.

Encode one UTF-8 JSON object per line with an LF terminator, no CR or
blank lines, at most 512 bytes including LF. Allow at most 256 exchanges
(262144 bytes total). Reject duplicates, missing or extra fields and
wrong types. A rejected frame terminates the session. The following
fields occur on **both** lines with identical values.

| Field | Rule |
| --- | --- |
| protocol, app, workflow, release | Exact bound descriptor values |
| session | 32 lowercase hexadecimal digits. Live supervisors generate a random 128-bit challenge per session. The demo uses a fixed test string. |
| seq | Integer starting at 0 and increasing by one per exchange |
| rev | Integer starting at 0. Increment exactly once on each advance or invalidation. All other events reference the current value. |

Requests also require `event` and `ms`. Only advance and invalidate include
`step`. Replies add only `prompt`. Numeric fields are JSON integers without
decimals or exponents. Booleans are invalid. Use monotonic elapsed
milliseconds, never absolute timestamps. The supervisor enforces actual
deadlines independently. Values must never decrease. Normal activity,
confirmation and successful close must occur before 60000 ms. Only
cancellation, expiry and cancelled cleanup may extend through 62000 ms.
A live peer must stop on a lost parent, missing reply or deadline.
See [setup.jsonl](setup.jsonl) for a complete exchange sequence.

## Transitions

Start with no completed steps. The next instruction is `do_` followed by
the next step ID, or `review` when all steps are complete.

| Event | Required state and effect | Reply |
| --- | --- | --- |
| ready | New session at 0 ms. Enter consent. | ask |
| start | Explicit Start in consent. Enter active state. | Next instruction |
| advance | Active. Validate and append exactly the next step. | Next instruction |
| invalidate | Active. Remove this completed step and everything after it. | Next instruction |
| confirm | Active, all steps valid, fresh local recheck and separate user gesture. Enter pending. | finish |
| cancel | Any open phase except stopping. Enter stopping, including from pending. | stop |
| expire | Same as cancel at or after 60000 ms. | stop |
| close | Verified clean termination from pending or stopping. Seal permanently. | complete or cancelled, respectively |

A terminal result is provisional until EOF with no further frames. No
success on timeout, trailing data, teardown failure or cancellation.
When an edit changes the meaning of a completed step, invalidate it even
if its new value would also pass. Recheck dependencies before re-advancing.
A change after confirm cancels the pending session. New attempts require
a fresh challenge. Failure never authorizes a retry or external action.

## Practice v1 bridge

The Swift editor still exchanges its original v1 ASCII frames. The
[shared cases](practice-v1.json) contain event arrays and expected v1
reply arrays. Both the Swift test target and the Python demo check them.
The adapter translates logical transitions, never v1 wire bytes.

- Ready and Start map directly. A match may follow Start immediately.
  Editing with no prior match is a local no-op returning the type prompt.
- Matched advances match. Selected advances select. Returning from
  selected to matched invalidates select. Editing revokes match and any
  later evidence. Repeated state reports are refused.
- Confirm maps to confirm and verified close. Stop and expired map to
  cancellation or expiry followed by cancelled close. The demo assumes
  clean teardown for these translations. A v1 expired event has no clock
  field, so the demo supplies a synthetic deadline.
- v1 uses one revision per event and a UUID handshake. v2 splits sequence
  and state revision and requires binding fields. The v1 editor and v2
  checker cannot be interchanged. Migrate by defining predicates, mapping
  invalidation, replaying shared cases and reviewing a new transport
  before enabling a different live version.
