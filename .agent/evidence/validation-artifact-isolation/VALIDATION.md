# Validation artifact isolation for issue #366

Baseline `85b46f2`. Standalone doctor created the compiled registry and both UI preview artifacts. The C7 redaction test created a training export even with an explicit alternate export directory. Inspection also identified compiled registry writes from the shell suite and four class setups in the matcher, resolver and manifest tests.

## Implementation review

- Doctor compiles against the actual checkout's Skills and verifies that its temporary JSON registry contains skills. The operator's existing no-argument compiler command still writes to its canonical location. The suite exercises the same compiler wrapper with a separate output.
- The OpenUI smoke executes the existing preview command against a temporary copy of the checkout's plan. It looks for a plan approval card in the emitted surface and the viewer heading in the HTML. Source layout and gate checks still use the repository being examined.
- Matcher, resolver and manifest tests compile a real registry inside their planning fixtures. Their checks for rankings, determinism, schema conformance and least privilege remain in place.
- C7 directs both canonical and explicit export writes into the test's temporary root. It reads both JSON files back, compares the trajectories to the returned manifest and checks each saved document for redaction and absence of all five original synthetic secret patterns.

## Rollback

Revert the reviewed PR. The rollback checkpoint `rollback/pre-validation-artifact-isolation` points to `85b46f2`.

## Targeted results

Validated implementation `dc22e6e` in a fresh worktree. Two clean passes each ran doctor, the exact shell registry compile block, and 21 C7, assembler and resolver cases. A third pass ran with pre-existing registry, plan surface, HTML preview and training-export sentinel files. The no-argument compiler produced the valid starting registry, which was then marked with extra whitespace. Doctor reported zero errors and warnings on all three passes. The 21 cases passed each time.

For a failure probe, a temporary compiler stand-in exited zero without producing a registry. Doctor reported a compile failure despite the valid registry already present in the source tree. The real wrapper was restored. After each individual probe the temporary parent was empty and Git status was clean. All ten recursive source .agent comparisons matched their respective starting inventories, including modes, modification times, file digests and symlink targets.

A per-method syntax-tree comparison verified all 28 original assembler and resolver assertion calls. Shell syntax and Git whitespace checks passed.

## Full-suite results

In a separate clean worktree all 139 checks passed. The orchestrator suite ran 1,012 cases with 11 skips, and all 43 evaluations passed. Git status was clean. The final .agent inventory had no added or removed paths or changed file contents. Its only difference was the modification time of the existing .agent/evidence/m41-jev-decision-service/shadow directory.
