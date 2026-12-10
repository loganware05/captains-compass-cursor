# Source .agent inventory in CI

Baseline `da8d64e`. Local implementation under test `7378c31`.

The existing doctor-and-tests job takes a snapshot after checkout and checks it after the standalone harness evaluations. The comparison runs even after an earlier failure if capture succeeded. Each existing validation command remains a separate step with its own exit status. The baseline lives in the runner's temporary directory. YAML parsing and step-order review confirmed the capture precedes doctor and the final condition uses the capture step's outcome.

## Local probes

In a disposable checkout, repeated checks of the same tree passed. The following independent mutations each produced exit status 1 and identified the changed path:

- A new file matched by Git's ignore rules.
- Changed file contents with the original modification time restored.
- A mode change with identical file contents.
- Deletion of a file.
- A symlink retargeted to a missing destination.
- A temporary file created and deleted between snapshots, leaving only the parent directory timestamp changed.

A file added behind a symlink pointing outside the source tree produced a match. The checker refused to put a baseline inside the checkout. Diagnostics from the probes contained no synthetic file contents. Git whitespace checks passed.

## Rollback

Revert the reviewed PR to remove the two inventory steps, the standalone checker and its documentation. The rollback checkpoint `rollback/pre-ci-agent-inventory` points to `da8d64e`.

## Validation command sequence

In a fresh macOS worktree doctor passed with zero warnings and errors. The full suite passed all 139 checks, including 1,012 orchestrator cases with 11 skips and 43 evaluations. The separate eval command passed all 43 again. The CI checker then matched all 1,389 source entries against the baseline captured before doctor, and Git status was clean. This is local evidence; the hosted Ubuntu run is reported by the PR checks.
