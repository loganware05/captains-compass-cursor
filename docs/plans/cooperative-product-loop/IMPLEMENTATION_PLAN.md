# NorthStar cooperative product development trial

Status: APPROVED
Captain decision: Approved in T3 Code on 2026-12-31 for #492. Product decision committed at 1d7ed92.
Plan ID: cooperative-product-loop
Date: 2026-12-31
Control baseline: cf9f274 on #491, follow-up to #490

## Objective and approval boundary

The installer tests verify provisioning. This trial asks whether a fresh product
can go from a feature request through guided use, review, delivery and rollback.
Captain approval covers this exact disposable feature and its tests. After
approval, mirror this plan and the actual decision in the product plan.
Use a separate draft fixture for denial tests. Never simulate human approval.

## Required and reusable capabilities

The capability planner found no gaps. Use capability planning, installed
approval and branch hooks, Git worktrees, Python standard library tests,
the offline v2 contract, trusted checker, NorthStar review, handoff and
briefing tools. The matcher also suggested React and ML, which are outside
this command-line trial. No external technology candidates were queried.

## Task graph and acceptance criteria

1. Open a NorthStar follow-up issue, create a rollback tag and separate
   feature worktree from the baseline. Keep control edits to the approved
   plan, budget, session, sanitized evidence and reproduction instructions.
   Create a private temporary Git product with no external remote or data.
   Install with --with-cooperative on an onboarding branch. Verify both
   doctors, populate product context and testing docs and commit the baseline.
2. Use NorthStar planning on the product request. Verify installed hooks
   deny a draft source edit and protected-branch work using synthetic input.
   Confirm no writes on denial. Record actual Captain authorization for this
   plan, verify an in-scope edit is allowed and use a product feature branch,
   linked worktree and pre-feature checkpoint. Stop on an enforcement failure.
3. Build a small Python setup assistant with a product-owned v2 descriptor.
   First demonstrate a failing feature test. Implement explicit Start, local
   workspace and settings checks, final review, confirmation and cancellation.
   Invalid settings block progress. Changing a reviewed setting invalidates
   dependent checks. Derive fixed-code events from actual application state.
   Keep synthetic transcripts outside the immutable kit. Test the unguided path.
4. Run syntax, unit, integration and subprocess tests. Drive the actual CLI
   with scripted input. Check completion, cancellation, timeout, invalidation
   and correction. Verify expected outcomes separately from protocol compatibility.
   Feed product-generated transcripts to the trusted control checker. Require
   rejection of malformed order, stale revision and missing close. Inspect
   for leaked sentinel values and unchanged kit bytes. No GUI, capture,
   OS permissions, live identity claims, external model calls or deployments.
5. Run NorthStar review against the product diff and inspect it adversarially.
   Fix fixture defects within scope and rerun. Record control defects separately.
   Update product decisions, progress and testing. Create and verify a handoff
   and inspect the Captain briefing for accurate status. Prepare a local PR
   description and patch, validate evidence and rehearse integration on a
   disposable branch. Smoke-test a clean checkout and prove a revert restores
   the baseline tree. Test kit removal on a separate copy and verify workflows survive.
6. Report stage results, failures, skipped checks and manual interventions.
   Preserve sanitized reproduction steps and an inspectable feature patch in
   control evidence. Remove only trial-owned temporary resources after verification.
   Prepare a dependent draft control PR on #491. No hosted product repository,
   push of the disposable checkout, protected branch merge or production change.

## Proposed agent configuration and evaluation strategy

One First Mate performs discovery, implementation, validation and documentation
in sequence. Planner roles are advisory. Record command outcomes and compare
Git snapshots. Report hook invocation separately from interactive Cursor use,
offline replay separately from live guidance, and local integration separately
from hosted CI. A failed required stage prevents a full pass.

## Learning plan, rollback and autonomy budget

Retain planning rationale, observed gaps and results in
.agent/evidence/cooperative-product-loop/README.md. Use the trial checkpoint
for recovery and revert only the evidence PR if necessary. No migrations.
Track .agent/budgets/cooperative-product-loop.md and a session note.
Limits are eight iterations, five failed cycles, 75 active minutes and $0
incremental spend. Expected negative tests are assertions. Stop at the
first limit, scope expansion, destructive operation or unresolved high risk.
Write a Budget Stop Report in the evidence directory on a budget stop.

## Outcome

The local trial passed with operator intervention. See the
[stage results and limitations](../../../.agent/evidence/cooperative-product-loop/README.md).
No live deployment or remote product was created.
