# Cooperative guidance contract for product repositories

Captain approved · 2026-12-31 · plan ID `deskdive-cooperative-contract`

## Outcome

A product team can define a guided workflow, implement its local checks in
its own language and run a compatibility check without installing the
NorthStar orchestrator, sharing application data or enabling capture.
Deliver a versioned specification, portable starter kit, runnable reference
adapter and conformance tests. Prove reuse with two different workflows.

[Practice](../../guides/deskdive-cooperative.md) currently combines
editor-specific events with general session rules. Keep its installed
v1 binary, protocol, result fields, CLI and signed launch boundary
compatible. The [attended result](../../../.agent/evidence/deskdive-cooperative-guide/README.md)
remains evidence for that version only.

## Scope and setup after approval

Open a follow-up to #486. Branch and create a dedicated worktree and
rollback checkpoint from 11c5448. Prepare a dependent draft PR against
feature/486-cooperative-guide. Restrict changes to DeskDive contract
modules and tests, portable examples, CLI help, documentation, plan and
evidence. No writes to real product repos, automatic installer changes,
new app launches, permission requests or changes to existing helpers,
capture policy, scoring, provider routing or memory.

## Contract design

1. Publish a language-neutral contract, machine-readable workflow schema
   and valid and invalid JSON fixtures. Version the new protocol separately
   from practice v1. Bind a session to exactly one pre-approved app ID,
   workflow ID and immutable workflow revision. Reject unknown versions
   and incompatible capabilities before Start. No silent downgrade.
2. Separate the lifecycle from product semantics. NorthStar enforces
   consent, ordered progress, invalidation, explicit confirmation,
   cancellation, expiry and clean termination. The application owns
   predicates, display strings, accessibility and local state. A bounded
   ordered list of step IDs and instruction codes defines a workflow.
   No executable expressions, commands, paths, URLs or arbitrary prompts.
   Reject unknown fields, duplicate keys and IDs, invalid references,
   empty flows and oversized definitions. Keep the protocol closed to
   free-form user data. Document what each state can reveal.
3. Specify framing, direction, size limits, session challenge, strictly
   increasing message sequence, application state revision, reply
   correlation and deadlines. Any edit invalidating step N clears that
   step and all later evidence. Require fresh local validation and a
   separate user confirmation bound to the current revision. Stop,
   disconnect, timeout, cleanup failure and replay cannot produce success.
   Keep evidence bounded and distinct from visual verification. Workflow
   completion grants no authority to approve plans, commit or deploy.
4. Separate compatibility from trust. A descriptor has no authority to
   register or launch a program. Document the independent runtime review
   for identity, local transport, isolation, termination and redaction.
   Never accept arbitrary executables, import product modules, follow
   symlinks or execute repository-supplied code in the checker.

## Implementation and adoption

- Provide a dependency-free Python reference state machine, strict
  validator and shared vectors in a portable directory under
  `examples/cooperative-guidance/`. Keep one implementation for the kit
  and control-repo checks. Include a command that runs in a clean copy,
  with stable redacted errors, machine-readable results and nonzero
  exit for invalid definitions or transcripts.
- Add `./scripts/northstar deskdive cooperative check` for explicit
  offline validation of a descriptor and optional synthetic transcript.
  Bound file reads, validate regular files and reject unsafe inputs.
  Keep the existing status and guide commands strict. Never make a
  compatibility result look like an attended completion.
- Model practice via an explicit v1 mapping. Test equivalent behavior
  against the existing Swift state machine using shared vectors, including
  its legal shortcuts and invalidation rules. Document any non-equivalent
  cases. Keep the installed Swift implementation unchanged.
- Include a second, runnable, headless project-setup checklist with
  synthetic local predicates, three ordered steps and correction of an
  earlier step. Demonstrate confirmation, cancellation and recovery
  without text-selection events, GUI dependencies or real project edits.
  Show how a product team substitutes its predicates and local messages.
- Document opt-in adoption, compatibility policy, migration, privacy
  review, example invocation and removal. The default installer stays
  unchanged. Product teams copy or vendor the kit explicitly.

## Acceptance and review

Run both workflows from the checkout and a clean temporary product-style
directory with no NorthStar installation. Test schema and reference
validator agreement on shared cases, invalid sequence and state revisions,
wrong app/session/workflow, replay, reordered and truncated messages,
malformed and oversized data, cancellation races, stale confirmation,
failed teardown and output redaction. Verify checker behavior with a
sentinel file, symlink, nonregular input and an untrusted working directory.
Check exit codes and that product fixtures remain unchanged.

Run existing DeskDive, launcher and signed practice regressions, including
offline status. Review security, plain-text accessibility, documentation
and final diff. No UI or browser change. Record aggregate evidence,
limitations and rollback in the dependent draft PR. Passing synthetic
tests does not authorize an application for live use.

## Rollback and autonomy budget

Revert scoped commits to the new checkpoint and remove only owned
temporary fixtures. No installed binary, credential or product repository
should need restoration. Approved eight implementation and validation
iterations, five failed cycles, 75 active minutes and $0 incremental spend.
Track each cycle in .agent/budgets/deskdive-cooperative-contract.md.
Stop at the first limit, scope expansion, destructive action or unresolved
high security risk. Write a stop report under
.agent/evidence/deskdive-cooperative-contract/ if required.

## Outcome · 2026-12-31

Issue #488, feature/488-cooperative-contract, checkpoint 11c5448.
The [starter kit](../../../examples/cooperative-guidance/README.md) and
[validation results](../../../.agent/evidence/deskdive-cooperative-contract/README.md)
cover both workflows. No live v2 integration was enabled.
