# Review & validation — kernel-approval-writer (#415)

- **Base:** `8da46f1737d24f52b132f0d023ac8971a4bbbbe1` (`origin/main`, PR #414 merged)
- **Rollback tag:** `rollback/pre-kernel-approval-writer` @ `8da46f1`
- **Branch:** `feature/415-kernel-approval-writer`

## Red → Green TDD verification

- Frozen `tests/orchestrator/test_kernel_approval_writer.py` failed with 15 subtest failures against the unpatched writer (`approved_by` validation, fenced/indented/commented preservation, missing/conflicting status refusal, symlinked plan and reject targets, feedback Status injection, duplicate declaration consistency + K1/K2 round-trip).
- After hardening `orchestrator/openui/approval.py`, focused suite (`test_kernel_approval_writer`, `test_openui_control_plane`, `test_openui_preview`, `test_kernel_authority`, `test_kernel_boundaries`) passed **36/36** in 2.1s.

## Security & boundary review

- **Symlinks:** Refuses symlinked `IMPLEMENTATION_PLAN.md` and symlinked `.agent` / `.agent/sessions` / `openui-plan-reject.md` before writing anything. Atomic replacement via `tempfile.mkstemp` + `os.fsync` + `os.replace` also avoids following a race-swapped symlink.
- **Scoped mutations:** Reuses K1's fenced/indented/HTML-comment state machine so example blocks stay untouched while all active declarations are updated together.
- **Feedback injection:** Rejection feedback is wrapped in a dynamically sized backtick fence (minimum 4, strictly longer than any backtick run in `note`), so injected `- Status: APPROVED` / `| Status | APPROVED |` lines cannot corrupt or re-approve the plan.
- **Pre-write K1 invariant:** Runs `orchestrator.kernel.authority.parse_plan_document()` on the candidate document before touching disk; aborts on unexpected state or changed `Plan ID`.
- **No changes** to `orchestrator/kernel/authority.py`, `.cursor/hooks/`, M38 inline `COMPASS_CAPTAIN_APPROVE=1` contract, or human-identity auth.

## Full validation results

- `./scripts/doctor.sh`: passed (0 errors, 0 warnings)
- `./tests/run.sh`: 140 passed, 0 failed
- Orchestrator suite: 1,124 tests run, OK (11 skipped)
- `./tests/evals/run.sh`: 44 passed, 0 failed
- `git diff --check`: OK
- Tracked `tests/fixtures`: clean
- `.agent` inventory guard: exited 0 (directory `mtime_ns` notices only; no file content changes or untracked artifacts)
