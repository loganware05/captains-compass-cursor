# Synthetic lab evidence · 2026-12-31 · #483

[Build and test instructions](../../../patches/deskdive/v0.5.2/window/compare/lab/README.md)

## Final results

Two consecutive runs passed 35 cases apiece. Each run included three
process faults and 16 scenarios for each of the two synthetic method
labels. An expected refusal counts as a passing negative test.

| Group | Expected behavior observed |
| --- | --- |
| Blocked validation and ignored cancellation | Bounded timeout, verified termination and reap |
| Worker crash | Unexpected EOF rejected |
| Silent zero exit, signal, EOF, delayed and duplicate probe replies | Zero requests |
| Clean timeline | One locally generated sample accepted |
| 32 ms and 110 ms overlaps | Both refused, only the longer interval seen by snapshots |
| Gap, duplicate, replay, foreign session, missing removal, malformed order, late and oversized frames | No accepted result |
| Wrong parent, permissive manifest, altered digest and symlink substitution | Refusal |
| Supervisor loss | Worker reported loss and closed its inherited pipe |
| Cleanup | No remaining matching executable paths or temporary builds observed |

Additional validation passed for the existing comparison suite, both
strict code signatures, warnings-as-errors builds, ordinary stream and
screenshot policy refusals (exit 4), and the local helper reference
digests. No permissions, installed helpers or production commands changed.

## Review and rollback

Review checked the negative cases, bounded reads, role and challenge
matching, child ownership before signaling, cleanup and plain text output.
The lab trusts the build owner and generated manifest. Physical keyboard
delivery, native callbacks and WindowServer event completeness remain
unverified. Preserve the prior live safety stop and draft status.
Rollback by reverting this phase's commit on feature/483-window-guide.
The local checkpoint is rollback/pre-deskdive-synthetic-lab at 2d307eb.
