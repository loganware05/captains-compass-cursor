# Review & validation — kernel-hook-authority (#413)

- **Base:** `52c375ff092e15ff9d58ad86f3b9fb2cf2e13cd6` (`origin/main`, PR #410 merged)
- **Rollback tag:** `rollback/pre-kernel-hook-authority` @ `52c375f`
- **Branch:** `feature/413-kernel-hook-authority`

## Red → Green TDD verification

- Frozen `tests/orchestrator/test_kernel_hook_authority.py` failed with 26 subtest failures against the unpatched hooks (`NOT APPROVED`, revoked suffix, conflicting table+bullet, fenced/commented values, non-ASCII spoof, template table format in `pr-evidence-validation.sh`, approval-record conflict/fenced fields, negated shell write misclassification, standalone product-repo bypass).
- After hardening both hooks, focused suite (`test_kernel_hook_authority`, `test_kernel_authority`, `test_kernel_boundaries`, `test_m36_hook_security_hardening`, `test_m38_shell_forge_gate`) passed **30/30**.

## Security & boundary review

- **Standalone constraint:** Verified by installing into a temp Git repo without `orchestrator/` or `PYTHONPATH` and invoking both installed hooks directly.
- **Symlink defense:** `plan-approval-check.sh` rejects committed mode `120000` `IMPLEMENTATION_PLAN.md` entries via `git ls-tree`; `pr-evidence-validation.sh` rejects `-L` symlinked `IMPLEMENTATION_PLAN.md`.
- **Self-serve Write/StrReplace:** Rejects any payload containing an exact allowed status value (including conflicting payloads) when `COMPASS_CAPTAIN_APPROVE != 1`. Allows non-promoting edits such as `- Status: NOT APPROVED` and fenced examples.
- **Shell forge gate (M38):** Negated shell writes (e.g. `echo "- Status: NOT APPROVED" > IMPLEMENTATION_PLAN.md`) are now accurately reported as opaque writes rather than promotions while remaining fail-closed. Existing inline `COMPASS_CAPTAIN_APPROVE=1` command-string prefix contract is preserved per approved default plan and remains an explicit future governance boundary.
- **Soft-hook skips:** `pr-evidence-validation.sh` continues to honor `COMPASS_SKIP_PR_EVIDENCE=1` and `.agent/evidence/` presence checks.
- **No secrets / no `hooks.json` changes / no `orchestrator/` imports from hooks.**

## Full validation results

- `./scripts/doctor.sh`: passed (0 errors, 0 warnings; includes PEP604 + AST check on `plan-approval-check.sh`)
- `./tests/run.sh`: 140 passed, 0 failed
- Orchestrator suite: 1,117 tests run, OK (11 skipped)
- `./tests/evals/run.sh`: 44 passed, 0 failed
- `bash -n .cursor/hooks/plan-approval-check.sh .cursor/hooks/pr-evidence-validation.sh`: OK
- `git diff --check`: OK
- Tracked `tests/fixtures`: clean
- `.agent` inventory guard: exited 0 (directory `mtime_ns` notices only; no file content changes or untracked artifacts)
