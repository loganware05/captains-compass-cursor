# NorthStar Kernel K2 — align shell hooks with K1 plan authority

- Status: **APPROVED**
- Plan ID: kernel-hook-authority
- Issue: #413
- Approved December 24, 2026

## Transition decision

PR #410 (Kernel K1 — `kernel-plan-authority`, issue #409) merged to `main` at `52c375ff092e15ff9d58ad86f3b9fb2cf2e13cd6` on December 25, 2026 UTC with all five checks passing. Issue #409 and #407 are closed; only the suspended/deferred issues remain open (#237, #392, #393).

K1 explicitly excluded shell hooks from scope. Live inspection of `origin/main` (`52c375f`) found three concrete plan-authority gaps in the hooks installed into both control and product repositories:

1. **`.cursor/hooks/plan-approval-check.sh` (critical fail-closed hook)**
   - `is_approved_status()` uses substring regex `re.compile(r"(?i)\b(APPROVED|IN PROGRESS|VALIDATING|COMPLETE)\b")`, so a committed `Status: NOT APPROVED` or `| Status | APPROVED (revoked) |` unlocks product edits.
   - `parse_status()` returns the first match (`table` → `bullet` → `bold`) without rejecting conflicting duplicate declarations, stripping fenced code blocks, stripping indented code blocks, or guarding against HTML comments.
   - `approval_record_ok()` similarly ignores fenced/commented lines and conflicting `Approved by` / `Approval date` entries.
   - `shell_forges_plan()` still accepts an inline `COMPASS_CAPTAIN_APPROVE=1` prefix inside the shell command string (`test_m38_shell_forge_gate.py::test_allows_captain_env_in_command_string`). Preserved per approved default plan.

2. **`.cursor/hooks/pr-evidence-validation.sh` (soft PR gate hook)**
   - Uses `grep -E '^- Status:'` followed by `grep -Eqi 'APPROVED|IN PROGRESS|VALIDATING|COMPLETE'`.
   - Accepts negated bullets (`- Status: NOT APPROVED`), ignores conflicting Status declarations, and fails to recognize the canonical metadata table format (`| Status | APPROVED |`) shipped in `templates/docs/IMPLEMENTATION_PLAN.md`.

3. **Product-repo standalone constraint**
   - `scripts/install.sh` copies `.cursor/hooks/` into product repositories without `orchestrator/` or `scripts/`. Both hooks remain self-contained while matching K1's exact parsing and normalization semantics.

## Scope

1. Align `.cursor/hooks/plan-approval-check.sh` with K1's exact-value plan parsing and status rules, keeping `from __future__ import annotations` / Python `<3.10` compatibility and preserving M38's command-string contract.
2. Harden `approval_record_ok()` and `shell_promotes()` to reject conflicting/fenced/commented values and avoid misclassifying negated statuses as promotions (while keeping all unapproved shell writes fail-closed).
3. Align `.cursor/hooks/pr-evidence-validation.sh` with K1's exact-value plan parsing (table rows and dedicated lines, symlink guard, fenced/comment/conflict hygiene), preserving soft skips and `.agent/evidence/` checks.
4. Add `tests/orchestrator/test_kernel_hook_authority.py` verifying the frozen matrix, parity with `orchestrator.kernel.authority.parse_plan_document`, approval-record hygiene, and standalone installed product-repo execution.
5. Update `docs/guides/kernel-plan-authority.md`, `.cursor/hooks/README.md`, `PROGRESS.md`, and `TESTING.md`.
6. Run `scripts/doctor.sh`, `./tests/run.sh`, `./tests/evals/run.sh`, focused hook/kernel suites, fixtures check, and `.agent` inventory guard. Prepare one PR against `main`. Merge remains Captain-only.

## Policy

| Observed exact Status (after K1-equivalent parsing) | `plan-approval-check.sh` (product edits) | `pr-evidence-validation.sh` (`gh pr create`) | K1 T3 start | K1 Wave ops |
| --- | --- | --- | --- | --- |
| `APPROVED`, `IN PROGRESS` | Allow (with valid Approval Record & non-protected branch) | Allow (with `.agent/evidence/` files) | Eligible | Eligible |
| `VALIDATING` | Allow (with valid Approval Record & non-protected branch) | Allow (with `.agent/evidence/` files) | Eligible | Deny |
| `COMPLETE` | Allow (with valid Approval Record & non-protected branch) | Allow (with `.agent/evidence/` files) | Deny | Deny |
| `DRAFT`, `PAUSED`, `STOPPED`, `REJECTED`, `AWAITING APPROVAL`, negated, substring, missing, conflicting, or unrecognized | Deny (fail-closed) | Deny (unless soft skip set) | Deny | Deny |

## Non-goals

- No changes to `orchestrator/kernel/authority.py` decision rules for T3/waves.
- No changes to `orchestrator/openui/approval.py`, human-identity auth, or cryptographic signing.
- No changes to `hooks.json` failClosed split.
- No runtime import of `orchestrator/` from `.cursor/hooks/`.
- No changes to M38 inline `COMPASS_CAPTAIN_APPROVE=1` command-string contract.
- No changes to suspended issues (#237, #392, #393) or UI/deployment code.

## Rollback

Revert the K2 commit and refresh hooks in product repos via `./scripts/update.sh`. No schema migration. Reverting reintroduces the substring and conflict-handling weaknesses in both hooks.

## Autonomy budget

Three iterations, two failed validation cycles, 60 active minutes, $5 estimated coordination, zero paid inference.
