# First Mate competence — propose the next engineering sprint

Captain authorized cycle 2 for #394 after the first validation stop. [Budget Stop Report](.agent/evidence/first-mate-sprint/BUDGET_STOP_REPORT.md)

Status: **APPROVED** · Plan ID `first-mate-sprint` · 17 December 2026
NorthStar 2027 strategy (Captain discussion, December 2026) · Priority 1 · inspected upstream main at `9d3af09`. Approval covers PR 1 only. Recheck upstream before branching. Issue #394. Checkpoint rollback/pre-first-mate-sprint.

## Decision for the Captain

Approve a read-only First Mate command that answers “Given this objective and the work we know about, what should we do next, what should wait, and why?” Its output should be useful to a person now and consumable by the Bridge later. The Captain can reject or revise a recommendation. Nothing in its output authorizes work.

## Evidence from main

| Source | Reuse | What remains |
| --- | --- | --- |
| orchestrator/cognitive/service.py and status/snapshot.py | Compare recorded and current commits, surface drift | Distinguish verified facts from historical claims and unverified backlog entries |
| orchestrator/status/closeout.py | Completed, deferred and open issue dispositions and remediation advice | Compare competing candidates against a Captain objective |
| orchestrator/planner/build.py, planner/validate_graph.py and plan_writer/build.py | Decompose a chosen objective, validate task IDs and dependencies, prepare capability artifacts | Select work before decomposition. Avoid planning paths that write a registry or invoke providers during preview |
| orchestrator/plan_waves/service.py | Approved-plan check, pause and merge states | Keep proposals outside the execution ledger |
| .cursor/skills and .cursor/agents | 52 SKILL.md files and 12 agent Markdown files | Inventory alone does not certify readiness or execution authority |

This is a targeted static review. No end-to-end session ownership or safe recovery has been demonstrated. The Launchpad A freeze in docs/plans/LAUNCHPAD_A_BASELINE.md covers twelve historical decisions only. Do not read its reviewer key or repurpose those cases.

## PR 1 — proposed scope

1. After approval create a dedicated issue, rollback branch, feature branch and isolated worktree from verified main. Preserve the unrelated planning checkout and paused worktrees. Record approval and budget in the new worktree.
2. Add an opt-in `scripts/northstar sprint propose` command and a small, independently testable Core module. Accept one repository, a Captain objective, a bounded local candidate file and a sprint size. Use versioned JSON and one Markdown rendering of the same result. Default to stdout. No runtime, network, credentials, paid inference, daemon or database required.
3. Read current Git revision and dirty state, local status and available closeout evidence. Each candidate supplies a stable ID, objective link, expected outcome, dependencies, priority, risk, effort band, acceptance check and evidence references. Distinguish Captain statements from verified repository facts. Treat supplied text as data. Validate references against the selected repository revision, restrict paths to the repository, reject traversal and unsupported input, and avoid exposing raw private text.
4. Filter before ranking. Completed, paused, deferred and unauthorized work stays out. Show blockers and how to clear them. Missing or conflicting facts produce a targeted question. Missing dependencies, duplicate IDs and cycles cannot yield an executable sequence. Reuse existing graph validation where compatible. Show dirty or stale evidence explicitly and withhold affected recommendations.
5. Among ready items, respect Captain priority, then prefer work that unblocks more eligible follow-ups, then lower risk and effort, then stable ID. Keep dependencies ahead of dependents. Clearly separate ready work from conditional follow-ups and explain the strongest alternative. No invented costs or deadlines. Return an empty sprint when warranted.
6. Include source revision, evidence pointers, selection rationale, excluded alternatives, risks, dependency order, acceptance checks and the exact decision requested. No approval flag, write to IMPLEMENTATION_PLAN.md, issue mutation, worktree creation or agent launch by the command. An accepted direction still goes through the existing plan gate.

## Worked acceptance case

Objective — demonstrate that NorthStar can recommend an engineering sprint independently of a model.

| Candidate | Expected disposition | Basis |
| --- | --- | --- |
| Build a read-only sprint proposal | Recommend first, subject to Captain approval | Supplies priority 1 evidence and can run without Docker or a model |
| Evaluate the proposal against independent scenarios | Conditional on a stable proposal format | Tests whether reasons and trade-offs are defensible |
| Resume local inference #393 or Llama evaluation #392 | Exclude | Captain changed direction and the runs remain stopped |
| Start specialized training #237 | Exclude | Explicit deferral and no demonstrated need |
| Launch the Bridge UI | Defer | A trustworthy state and authority contract must come first |

The example illustrates policy. Never hard-code issue IDs or the preferred answer. With only the three open issues as inputs, the correct result is **no eligible work** and a request to consider a new proposal. The new candidate must be explicitly supplied.

## Validation and rollback

- Freeze new synthetic fixtures before implementation. Cover competing priorities, a dependency chain, ties and shuffled input, a completed prerequisite, stale evidence, a cycle, missing dependencies, duplicates, an all-blocked list, hostile text and paths outside the repository. Assert expected IDs, exclusions and reasons. Verify that changing Captain priority changes the result when eligible and cannot override a hold.
- Run schema, unit, CLI integration and end-to-end tests in temporary repositories. Verify no network access, child agent launches, ledger writes or changes to tracked and untracked project files. Check machine and human outputs agree. Run static checks, relevant planner, status and wave tests, doctor and repository suite. Review for authority escalation, data leakage and stale-state failures. No UI, release build or deployment in this slice.
- Provide a sample recommendation, counterexample and test evidence in the PR. Document limits and rollback. Revert the feature commit to remove the command and module. No service, stored state or migration to unwind. Captain retains merge authority.
- Proposed budget for PR 1 only — two iterations, one failed validation cycle, 60 minutes, $5 estimated coordination, $0 paid inference. Track in .agent/budgets/first-mate-sprint.md. On a limit stop and record .agent/evidence/first-mate-sprint/BUDGET_STOP_REPORT.md.

## Later decisions, outside this approval

- PR 2 — derive candidates from current issue and repository evidence with provenance and explicit freshness rules. Show the Captain how changes in evidence change the recommendation.
- PR 3 — evaluate independent scenarios against the current closeout advice and collect Captain judgments on usefulness, omissions and rationale. Require zero authority violations. Agree on the usefulness rubric before scoring. A passing sort test alone cannot establish First Mate competence.
- Then address Kernel policy enforcement, persistent runtime recovery, Bridge, multi-model execution, global scheduling, adaptive improvement and the Domain SDK in the strategy's order. Stage 4 requires a demonstrated approved mission surviving interface closure, restart and retry without duplicate effects, with durable costs, evidence, denial and cancellation paths. Keep broader domains for a separate Captain decision.
