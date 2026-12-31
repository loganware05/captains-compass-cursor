# Product development loop readiness

Status: APPROVED
Approved by: Captain
Approval date: 2026-12-31
Issue: #494
Plan ID: product-loop-readiness
Date: 2026-12-31
Baseline: 83e5836 · follow-up to #492 and #493

## Objective

Remove the three manual recovery steps in the [disposable trial](../../../.agent/evidence/cooperative-product-loop/README.md).
Run the revised workflow on fresh disposable repositories with cooperative
guidance installed. No assignment, changes or credentials for a real product.

## Required capabilities and reuse

Control-side capability planning, product context and artifact isolation,
committed plan authority, Git worktree safety, deterministic review indexing,
negative tests and rollback. Reuse the plan writer, registry compiler,
Open UI approval writer, installed authority hooks, inode builder and review
pipeline. Capability planning on an isolated copy of the baseline reported
no missing capabilities and no external technology candidates. Its ML
classification is irrelevant to this Python and shell integration.

## Task graph and proposed agent configuration

One First Mate handles discovery, contract changes, implementation, validation
and documentation. After approval create an issue, rollback checkpoint,
feature branch and isolated worktree from #493. Keep edits to the affected
commands and modules, focused tests, operator docs, plan, ledger and evidence.

### 1. Plan from the control checkout for an installed product

Add `scripts/capability-plan.sh --repo PRODUCT --plan-id ID "objective"`.
The existing builder uses a single root for profiles, registry, product data
and output. Separate those responsibilities. Resolve trusted profiles and
planning code in control, derive context from the chosen product and place
the resulting planning artifacts under its `.agent/plans/ID/`. Keep control
memory and unrelated product data out. Do not require copying orchestrator
files, running product code or writing a registry back into the control tree.
Preserve existing single-root behavior. Check Git roots, linked worktrees,
installation markers, safe IDs, symlinks and output containment before writing.

### 2. Let the Captain record and commit the exact reviewed plan in one command

Extend `scripts/northstar ui approve --repo PRODUCT` with explicit
`--commit` and a required expected revision for that mode. Document how to
obtain the revision. Existing approval without the flag stays write-only.
Keep both Open UI and Captain gates. Never enable Captain authority for an
agent. Require a clean, non-protected named branch, tracked pending plan,
matching revision and valid approval metadata. Reject stale or conflicting
input, unsafe paths and ongoing Git operations. Commit only the plan, avoid
interactive pagers, retain Git safeguards and verify the resulting HEAD,
branch, parent, diff and plan status. Report success only after verification.
If Git fails, identify the actual committed and working states, preserve
unrelated work and provide safe recovery. Do not push or merge the product.

The previous writer explicitly reported that a commit was required. The
trial observed an uncommitted approval. The reason the helper stopped
between writing and committing was not established.

### 3. Run cross-file checks without manual index preparation

Make the normal product review CLI automatically prepare a fresh private
index when required. Use the existing builder's alternate output directory
and the boundary checker's store parameter. Verify coverage of the reviewed
revision, including new files. Do not trust arbitrary product cache paths,
delete existing indexes or commit derived data. Keep lower-level explicit
skip behavior and the existing opt-out. Report checked files and whether
index preparation occurred. Report incomplete coverage or preparation
failure distinctly from a successful check, including mismatched revisions
and unsupported diff inputs. No automatic external review posting.

## Evaluation strategy and acceptance

- Exercise fresh and linked product checkouts, paths with spaces and two
  distinct product contexts. Verify artifacts, control isolation, bad paths,
  traversal and symlinks. Test existing single-root commands.
- Use isolated automated approval fixtures. Verify denial without authority,
  with the wrong revision, on protected or detached branches, and with
  staged or unrelated edits. Exercise commit failure and retry. Inspect
  the commit and rerun the installed source gate before and after. Only
  the Captain may attest a real supervised trial approval.
- Review with absent, stale and current metadata and an intentional cross-file
  defect. Require detection, then repair and rerun. Check cleanup, opt-out,
  failure reporting and preservation of product-owned files.
- Repeat the disposable CLI rehearsal using the saved feature patch and
  trusted checker. Verify guidance outcomes, PR evidence, handoff, briefing,
  clean integration and exact revert. Run static checks, focused regressions,
  control doctor and tests/run.sh in the foreground. Inspect the final diff
  adversarially. No GUI, deployment or new provider integrations.

## Learning plan, delivery and rollback

Update onboarding and operator instructions. Record outcomes, residual
interventions and limitations under .agent/evidence/product-loop-readiness/.
Prepare a draft control PR stacked on #493. No merge or rollout. Revert
the scoped control commits to restore the prior commands. Rehearse product
rollback only in the disposable checkout. No persistent schema migration.

## Approval boundary and autonomy budget

Captain approval of this plan is required before implementation. This does
not grant product approval or permission to bypass any gate. Track eight
iterations, five failed validation cycles, 90 active minutes and $0
incremental spend in .agent/budgets/product-loop-readiness.md. Record session
notes. Stop on the first limit, destructive action, scope expansion or
unresolved high risk. Write a Budget Stop Report under the evidence directory
when a limit is reached.

## Outcome

Implemented under #494 and verified in disposable repositories.
See [results and limitations](../../../.agent/evidence/product-loop-readiness/README.md).
No real product was assigned or authorized.
