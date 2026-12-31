# DeskDive synthetic lab

Run from the feature worktree root on Apple silicon with Xcode, Python 3
and the pilot's patched debug libdeskdive.a. The build targets macOS 15.2.
Set CARGO_TARGET_DIR to the directory containing debug/libdeskdive.a.
For the existing private #483 worktree, run

```sh
CARGO_TARGET_DIR="$(dirname "$PWD")/target483" \
  bash patches/deskdive/v0.5.2/window/compare/lab/run.sh
```

No account switch, Recording or Accessibility grant, or desktop interaction
is needed. The helper runs use a sandbox denying outbound IP connections.
The build uses local tools and the existing library. The script exits
nonzero on unexpected results. Look for two sets of process, stream and
screenshot passes, the identity and parent-loss check, then cleanup.

## What the results mean

Each run builds two ad hoc signed roles in a private temporary directory.
The supervisor verifies the worker and the worker verifies its parent.
The trust boundary includes the local owner, toolchain and build directory.
The private manifest is generated for this run. It is not a distribution
signature. Messages use bounded lines and bind to a fresh challenge, role
and sequence. The supervisor owns child reaping and checks identity again
before force-stopping a hung worker. The parent-loss case is deliberately
orphaned for testing and uses a watchdog and inherited error-pipe EOF.

The probe sends a success acknowledgment only after EscapeTracker
recognizes both presses. The supervisor requires the expected reply,
clean exit and no trailing data before replacing the probe. The suite
exercises both orders of acknowledgment and the second coordinator event.

The worker supplies a deterministic timeline from 0 through 500 ms.
The coordinator checks five synthetic snapshots spaced 100 ms apart.
An extra surface from 40 to 72 ms must cause refusal even though all
polls are clear. A longer overlap must also appear in a snapshot.
The harness verifies the expected outcome separately. Missing or invalid
evidence must fail closed. The test data includes padded generated BGRA
images checked by the existing sample validator and Rust pattern check.

Both method labels use the synthetic driver. No ScreenCaptureKit request,
real window events, global keyboard monitor or live guide is exercised.
A pass demonstrates handling of supplied evidence. It cannot establish
completeness of macOS event delivery or safety of live capture.

The runner deletes its temporary directory on exit. If interrupted
abruptly, verify the exact directory and process ownership before
cleaning up. Never signal a process based on its name alone.

## Native window experiment

Use the same environment and append `check` to the run command for
window-free scoring and session checks. Append `native` only for a
deliberate visible run on an unlocked foreground desktop. Two small
gray panels appear near the lower right for about eight seconds.
The signed worker checks session continuity and uses AppKit notifications
and redacted current-process inventories. It does not sample pixels.
The default command remains synthetic.

Each native row contains lifecycle (0 create/close, 1 reuse), target
duration (0 quiet control), measured hold and poll phase in ms, confirmed
flag, AppKit score, inventory score, inventory gap mask, valid inventory
count and edge counts for AppKit and inventory. Scores are 0 paired,
1 partial, 2 missed, 3 unknown, 4 false positive and 5 quiet. Gap bits
are 1 slow poll, 2 reference absent, 4 query error and 8 no usable or
recent sample. Ignore unconfirmed rows in coverage denominators and
report them separately. Output is aggregate per interval. No live
capture readiness decision is made by this command.
