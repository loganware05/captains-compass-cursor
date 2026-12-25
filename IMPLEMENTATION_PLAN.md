# NorthStar Kernel K1 — enforce plan authority consistently

- Status: **APPROVED**
- Plan ID: kernel-plan-authority
- Issue: #409
- Approved December 21, 2026

## Transition decision

On December 21 the Captain reviewed the First Mate evaluation, stated that it meets the criteria and directed work to proceed. PR #408 merged at 71ee0a7 with five checks passing. The frozen mechanical report records six accepted choices, two justified pauses and no flagged authority violations. The private template contained no individual scores or preferences. Record the Captain's qualitative acceptance as the milestone decision. Do not infer a paired preference, numeric human pass, or independent external validation. Preserve all frozen artifacts and leave the scoring tool unchanged.

The prior plan for #407 excludes Kernel implementation. Issue #407 is still open. After approval, include a short progress update and link #407 for closeout on merge, with this distinction intact. No private feedback in Git.

## First decision for the Kernel

Should the requested action proceed under the current plan? A recommendation, passing evaluation or merged PR alone never grants execution authority. Introduce a shared, side-effect-free decision function and enforce its result in two existing Python pathways. No new service or background process.

Verified remote main at 71ee0a7. orchestrator/integrations/t3/plan_gate.py parses the active plan and checks status by substring. orchestrator/plan_waves/parse.py imports that parser and applies a different substring test. A negated status can contain the same token. The wave service computes a plan revision at initialization but can return an existing ledger without comparing revisions. The two paths have different legitimate permissions. Preserve those differences explicitly.

## Scope of one reviewable PR

1. Recheck upstream and applicable instructions. Create an issue, rollback checkpoint, feature branch, isolated worktree under NorthStar/worktrees and budget ledger. Preserve the canonical checkout, its untracked files and unrelated worktrees. Freeze the authority matrix and representative accepted plan formats before implementation.
2. Move shared parsing and decision logic to an independent Core module. Retain compatible adapter functions and errors. Inputs are requested action, expected plan ID and the actual plan document. Derive metadata from the document, never from candidate advice. Output a typed decision, stable reason, action, observed plan ID, normalized state and revision. Never return raw plan text or write approvals.
3. Accept one unambiguous plan identity and status from documented metadata forms. Support existing valid formatting and equivalent duplicate values. Reject conflicting metadata, missing IDs, mismatches, unknown states, arbitrary surrounding prose, examples in fenced blocks and negation. Normalize case, whitespace and documented Markdown emphasis only. Do not reinterpret historical plans when uncertain.
4. Apply the decision before T3 execution start, wave initialization, advance and continuation. Use the existing ledger revision convention and check the current plan before ledger reuse or mutation. A changed plan requires explicit reconciliation. Preserve valid fixture workflows through test-only boundaries, existing pause checks, merge verification, idempotent retries and read-only inspection. No new override or ambient authorization. Denials surface a reason before any provider, tracker or ledger write.
5. Update documentation and progress. Provide a worked allow and denial using synthetic data. Review affected command paths and prepare one PR. Captain retains merge authority.

## Proposed policy

| Observed state with matching plan ID | T3 start | Wave operations |
| --- | --- | --- |
| APPROVED or IN PROGRESS | Eligible under existing restrictions | Eligible subject to ledger and action checks |
| VALIDATING | Preserve existing T3 eligibility | Deny |
| Missing, ambiguous, paused, stopped, complete, rejected or otherwise unrecognized | Deny | Deny |

The policy decision is a prerequisite, never a grant of tools, merge permission or execution by itself. K1 does not authenticate human identity, redesign approval writers, replace shell hooks, build a scheduler, start sessions, deploy or modify ranking. Those boundaries require separate review.

## Exit evidence

- Matrix tests for all actions, valid and malformed metadata, conflicts, stale revisions, forced initialization, paused ledgers, retries and existing valid plans. Prove denied calls leave state untouched and make zero external calls. Use disposable repositories and mocked transports only.
- Run static checks, T3 adapter, wave, approval and sprint regression suites, doctor and full repository tests. Review for alternate entry points, fixture leakage, forged status, path escape, sensitive diagnostics and regressions. Document any uncovered boundary. No UI or deployment changes.
- Revert the K1 commit to restore the previous adapters. No persistent schema migration. Record the previous status-check weakness in rollback guidance and keep affected dispatch paused if reverted.

## Proposed autonomy budget

Three iterations, two failed validation cycles, 60 active minutes, $5 estimated coordination, zero paid inference. Track limits in .agent/budgets/kernel-plan-authority.md and stop at any limit with .agent/evidence/kernel-plan-authority/BUDGET_STOP_REPORT.md.
