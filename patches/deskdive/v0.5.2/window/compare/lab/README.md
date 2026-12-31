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
