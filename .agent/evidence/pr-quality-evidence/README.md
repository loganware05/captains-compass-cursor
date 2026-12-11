# Engineering quality baseline for PR #378

From the NorthStar checkout, run the following with both the reviewed head and merge commit available locally.

```sh
./scripts/northstar review quality --repo . --manifest .agent/evidence/pr-quality-evidence/pr-378.json
```

The five numbered items in the approved capture plan were manually mapped to excerpts from the plan, budget, handbook and validation record. Each excerpt links to its exact line at the reviewed commit. These references let a reviewer judge coverage of each item, including any clauses the cited text leaves open. The saved manifest contains a projection of the GitHub PR, commit check runs and submitted reviews obtained on December 11, 2026. The generator verifies the pinned Git content locally. Hosted outcomes are a saved snapshot.

| Measure | Recorded outcome |
| --- | --- |
| Scope | Issue #377, PR #378, head `6631878`, merge `c6de910` |
| Model and effort | The session note attributes the work to GPT-6.2 Astra (high). |
| Local verification | Eight focused tests. The full harness passed 140 checks. The orchestrator suite ran 1,015 tests with 11 skips. All 44 standalone evals passed. |
| GitHub checks | Three successful jobs and two neutral Cursor checks. |
| Review and rework | GitHub returned zero submitted reviews. A local smoke assertion about body search was corrected. Product defect count is unknown. |
| Time and usage | The ledger records four rounded minutes through local validation. Total engineering time, tokens and session usage are unknown. |

[Pull request](https://github.com/loganware05/captains-compass-cursor/pull/378) · [Reviewed plan](https://github.com/loganware05/captains-compass-cursor/blob/6631878612b754b53f3ac2a9ab7644c5f09e2259/IMPLEMENTATION_PLAN.md)
