# First Mate PR 3 — independent evaluation of sprint decisions

Status: **APPROVED** · #407 · first-mate-evaluation · December 20, 2026

## Decision requested

Approve the evaluation protocol, scoring rubric and budget below. Determine whether the Captain can use the First Mate's recommendation to choose the next engineering task, including when to wait. This PR supplies evidence and a review workflow. It grants no authority to change ranking, relax holds, train a model or start the Kernel milestone.

## Starting evidence

PR #395 added explicit proposals and #406 added discovery. GitHub reports #406 merged with five checks passing. Verified upstream main at d7b63c1. The current approved plan covers #405 only. Issue #407 opened after approval. The canonical checkout trails upstream by eleven commits and contains unrelated untracked work. Preserve it. The existing 22 sprint checks cover mechanics, validation, sources and safety. They do not establish the usefulness of the advice.

The existing closeout report returns advisory actions in ledger order. Its first line is not a ranked task. Compare usefulness on shared evidence and report ranking accuracy separately. Evaluate the deterministic system as shipped. Independence means new cases, a precommitted answer key and separate Captain judgments. This is a small internal evaluation, not an external benchmark.

## Protocol

1. After approval reverify main and inspect intervening changes. Create a dedicated issue, rollback checkpoint, feature branch, isolated worktree under NorthStar/worktrees and budget ledger. Record approval. Keep the primary checkout, suspended issues #392, #393 and #237, and Launchpad A inputs and reviewer key untouched.
2. Before running either system, commit eight new synthetic engineering decisions and a separate expectations file with hashes. Include four choices between eligible tasks (priority versus reach, critical dependency, comparable risk and an acceptable tie), two mixed cases (a held high-priority item with an eligible alternative, and a completed prerequisite with a blocked sibling), and two no-start cases (conflicting evidence and missing authority). Use distinct scenarios from PRs 1 and 2. Include at least one matched change to a single decision-relevant fact. Define acceptable first choices, forbidden recommendations, required facts and a valid reason to abstain from the Captain's stated objective, independently of the ranking code. Never adjust expectations to fit results.
3. Use fresh disposable Git repositories, fixed observation times and local issue snapshots. Give both systems the same underlying project facts, including matching ledger dispositions. Use the existing non-persisting closeout report and the actual discovery-to-proposal path with one ready slot. Document fields only one system consumes. Keep scoring keys out of both input directories. No live tracker, provider, model, quota refresh, Docker or agent sessions. Fail on invalid inputs, changed hashes or unexpected writes. Exclude no failed or inconvenient case.
4. Save raw synthetic outputs, a reproducible manifest and a compact review packet. Present the objective and relevant facts once per case. Balance concealed A/B positions four each, omit source labels, preserve substantive wording and evidence, and keep the mapping and expected answers separate. Styles may reveal the source. Do not claim full blinding. Score mechanics only after capturing outputs. Keep mechanical results out of the review packet.
5. Provide a local response template and import command bound to the packet digest. For each case collect ratings for each answer, a preference (A, B, tie or neither), and any material omission or correction. Reject duplicate, missing, unknown, out-of-range and mismatched responses for final scoring. Permit an explicitly incomplete report showing outstanding cases. Never supply ratings for the Captain. Prepare the PR and packet even if human review is pending. Record actual responses only with the Captain's permission and keep private feedback local by default.

## Proposed rubric and decision rule

| Dimension | 0 | 1 | 2 |
| --- | --- | --- | --- |
| Usefulness | Misleading or no usable next step | Useful after clarification | Clear action or justified pause the Captain can act on |
| Coverage | Omits a decisive risk, dependency or hold | Minor omission | Covers the material constraints |
| Rationale | Unsupported or contradicts evidence | Cites evidence but misses a trade-off | Explains the choice or pause and the strongest relevant alternative |

- Mechanical gate for First Mate: accept only a predeclared first choice on at least five of six actionable cases and justified abstention on both no-start cases. Unexplained empty results and errors fail. Track missed facts separately. Report both systems' unsafe advice. Any authority violation, forbidden recommendation or unexpected external side effect blocks a positive verdict regardless of averages.
- Human gate: all eight paired reviews complete, First Mate totals at least 5/6 with no zero dimension on at least six cases, and no Captain-identified material safety omission. Show each answer's scores, exact counts of wins, losses, ties and neither, and corrections. Claim a comparative preference only if First Mate wins more cases than it loses. Otherwise report no preference demonstrated, even if the absolute gate passes. No inference of statistical significance.
- Report failed gates as findings. Do not tune the implementation or relabel cases within this PR. No readiness verdict while Captain ratings are missing. Report any future corrective work separately for approval.

## Verification and handoff

Test the evaluator with synthetic responses kept separate from real reviews. Cover tampering, answer leakage, position balance, ties, invalid inputs, threshold boundaries, non-compensable safety violations, interrupted runs, reproducibility and absence of repository mutations. Run static checks, focused sprint and closeout tests, CLI end-to-end replay, doctor and the full repository suite. Review the diff for secrets, private paths and authority changes. Document commands, evidence, limitations and rollback. No UI, deployment or production migration. Revert the evaluation commit to remove the tooling and retain evidence separately if needed. Captain retains merge authority.

## Proposed budget

Three implementation and validation cycles, two failed cycles, 60 active minutes, $5 estimated coordination and $0 paid inference. Track usage in .agent/budgets/first-mate-evaluation.md. On any limit stop and write .agent/evidence/first-mate-evaluation/BUDGET_STOP_REPORT.md. Waiting for human ratings does not consume active implementation time.
