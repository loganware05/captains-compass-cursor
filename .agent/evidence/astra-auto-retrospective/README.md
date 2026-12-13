# Astra 6.2 vs Cursor Auto — retrospective (unmatched)

Date: 2026-12-12. Authority: `origin/main` @ `7626ba1` / VERSION **1.102.0**.

This is **not** a matched pilot. The two workflows ran different tasks, dates, and process notes. Use it to choose the next matched pair, not to rank models.

## Attribution (evidence-backed)

| Workflow | Recorded implementer | PRs with a direct quote |
|---|---|---|
| GPT-6.2 Astra | Session notes / issue plan / quality README | #338 (issue plan, effort unknown); #359, #361, #363, #367, #369, #371, #373, #375 (session: Astra); #378, #380 (**GPT-6.2 Astra (high)**) |
| Cursor Auto | This T3 Auto harness; Git session notes usually omit the model | Continuous wave #311–#324 and this Auto thread’s #340–#343. **No merged PR body names Cursor Auto as implementer.** |
| Codex (neither) | Session notes | #345, #347, #351, #355 |
| Unknown | Missing model field | Most of #326–#343, #349, #353, #357, #365, #376 |

Thread pins (T3, not Git): [Apply AI Operator and RSI to NorthStar](t3-thread://v2/6f2ef0e3-84db-45f4-b721-1941b59842dd/6e26b124-e208-4376-905f-0088b54b8bd9) ran Codex `gpt-6.2-astra`. [Audit NorthStar Feature Gaps](t3-thread://v2/6f2ef0e3-84db-45f4-b721-1941b59842dd/5465d230-f117-41c5-80c9-a7705e76123b) later ran Astra/high on #377–#380. The current Auto refresh is this run (`cursor` / `default`).

## Observational comparison (different tasks)

| Measure | Astra 6.2 (recorded waves) | Cursor Auto (recorded waves) |
|---|---|---|
| Typical work | Test isolation, CI guards, C2 capture, PR quality report | XRV ops, B4 repair, Bend CI, attempts↔EER, release closeout |
| Governance | Approval gate, worktrees, validation files, session notes that name the model | Same gate. Model identity often missing in Git |
| Cadence | Many small PRs (Dec 5–11), Captain merge between | Same-day product + closeout pairs (Nov 29–Dec 2) |
| Validation record | Full-suite counts, inventory, fixture cleanliness | Focused tests + doctor. #342 CI failed once on stale skill inodes; fixed before merge |
| Release hygiene | Tip still **1.102.0** after #345, #378, #380. CHANGELOG Unreleased empty. GitHub Latest still v1.102.0 | Product waves bumped VERSION and tagged after merge |
| Quality instrumentation | Built `northstar review quality` (#380). First report on #378. Matched Auto run left as follow-up | Did not build the comparator |
| Known rework | C2 smoke searched a body-only word (`Astra`); search is title/summary/keywords | #317 rebase to v1.97.0; #342 inode CI |

## What cannot be concluded

- Which model writes better NorthStar code.
- Tokens, quota, or wall-clock across the two workflows (mostly unknown).
- That Codex isolation PRs belong to either arm.

## Next measurement

Follow the handbook matched-pilot protocol: one frozen task, one starting commit, two worktrees, frozen acceptance tests and rubric, then `northstar review quality` on each resulting PR.

Proposed first task (bounded, already named after #378): make captured closeout notes searchable by model / issue / PR so a body-only model name is findable.
