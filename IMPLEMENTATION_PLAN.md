# Isolate registry, OpenUI preview and C7 validation outputs

**Approved by the Captain for issue #366.** Plan ID `validation-artifact-isolation`. Baseline `85b46f2`, the merge of PR #365.

## Reproduction

On a clean planning worktree, doctor passed with zero errors and warnings and created three ignored files: .agent/capabilities/compiled/registry.json, .agent/ui/plan.openui and .agent/ui/preview.html. Running the C7 redaction case alone added one training-export manifest. Git status stayed clean after both checks. The full-suite shell runner separately invokes the registry compiler and checks its output in the source checkout.

## Approved scope requested

1. After approval, create the issue, implementation branch, rollback checkpoint, worktree and budget ledger.
2. Run the doctor registry and OpenUI smoke checks with disposable output locations. Exercise the real registry compiler against the checkout's Skills, and the real OpenUI CLI against representative plan input. Verify newly produced registry content and preview artifacts. Keep source layout checks, feature gates, failure diagnostics and the control/installed-product distinction. Preserve normal user-facing compiler and preview output defaults.
3. Isolate the shell suite's separate registry compile and output assertion. Direct the C7 redaction case's repository store and explicit export directory into its temporary workspace. Assert that persisted content is redacted in both locations and retain all existing secret-pattern checks.
4. Run doctor twice, the shell compile smoke and the C7 case on a clean baseline. Compare recursive source .agent inventories and Git status after each run. Repeat with pre-existing sentinel outputs to detect overwrite, deletion or stale-file false positives. Exercise a failing probe to verify error reporting and temporary cleanup.
5. Run the full suite in a fresh checkout. Verify the four named outputs remain absent, or byte-identical if seeded. Record any unrelated metadata changes separately. Review assertions, update testing guidance, and open a PR with evidence and rollback instructions.

Scope is limited to these reproduced writes. Prefer existing output controls or a temporary fixture repository; any necessary optional compiler destination must preserve the no-argument workflow. Roll back by reverting the reviewed PR. Proposed limits are two iterations, one failed validation cycle, 45 minutes and zero paid external calls.

## Outcome

Local acceptance is complete. The assembler and resolver tests were additional writers of the same registry path. They now compile and consume real registries inside their temporary planning fixtures. [Results and rollback](.agent/evidence/validation-artifact-isolation/VALIDATION.md).
