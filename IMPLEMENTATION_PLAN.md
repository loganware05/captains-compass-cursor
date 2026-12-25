# NorthStar Kernel K3 — harden the plan approval writer

- Status: **APPROVED**
- Plan ID: kernel-approval-writer
- Issue: #415
- Approved December 24, 2026

## Transition decision

PR #414 (Kernel K2 — `kernel-hook-authority`, issue #413) merged to `main` at `8da46f1737d24f52b132f0d023ac8971a4bbbbe1` on December 25, 2026 UTC with all five checks passing. Only suspended/deferred issues remain open (#237, #392, #393).

K1 (`orchestrator/kernel/authority.py`) and K2 (`.cursor/hooks/plan-approval-check.sh`, `.cursor/hooks/pr-evidence-validation.sh`) hardened the readers of `IMPLEMENTATION_PLAN.md`. This plan hardens the sole Python writer of `IMPLEMENTATION_PLAN.md` approval status: `orchestrator/openui/approval.py`.

## Scope

1. Reject symlinked or missing `IMPLEMENTATION_PLAN.md` (and symlinked `.agent/sessions/openui-plan-reject.md` or `.agent/sessions` directory).
2. Validate existing `Status` declarations with K1 rules before mutating; refuse missing or conflicting `Status` declarations with `ApprovalError` without modifying disk.
3. Line-aware updates skipping fenced code blocks (backticks/tildes), indented blocks, and HTML comments (matching K1 comment tracking). Update all active `Status` declarations consistently (supporting bullet, bare `Status:`, and two-column Markdown table rows; plain, `*`, `**`, and backtick values).
4. Validate `approved_by` (single-line, non-empty, non-placeholder, no `|` or control/newline characters) and update active `Approved by` / `Approval date` / `Notes` declarations consistently without touching fenced/indented/commented blocks.
5. Contain rejection `feedback` in a fenced Markdown block (using a backtick fence longer than any backtick run in `feedback`) so feedback text cannot inject `Status:`, `Plan ID:`, or `Approved by:` declarations.
6. Verify candidate output in-memory with `orchestrator.kernel.authority.parse_plan_document()` before writing: `approve` must parse to `APPROVED` with preserved `Plan ID`; `reject` must parse to `AWAITING APPROVAL` with preserved `Plan ID`.
7. Write atomically via temp file + `os.replace`; write `openui-plan-reject.md` only after the plan update succeeds. Return `previous_revision` and `revision` hashes alongside existing return keys.
8. Add frozen tests in `tests/orchestrator/test_kernel_approval_writer.py`, update `docs/guides/kernel-plan-authority.md`, `PROGRESS.md`, and `TESTING.md`, and run full validation.

## Non-goals

- No changes to `orchestrator/kernel/authority.py` decision rules for T3/waves.
- No changes to `.cursor/hooks/` or M38 inline `COMPASS_CAPTAIN_APPROVE=1` contract.
- No human-identity authentication or cryptographic signing.
- No changes to OpenUI frontend/emitters, suspended issues (#237, #392, #393), or deployment code.

## Rollback

Revert the K3 commit. No schema migration or persistent state format change.

## Autonomy budget

Three iterations, two failed validation cycles, 60 active minutes, $5 estimated coordination, zero paid inference.
