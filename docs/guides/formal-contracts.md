# Python contract checks

Run from the NorthStar checkout with the standard library alone.

```sh
python3 -m orchestrator.formal.contracts
python3 -m orchestrator.formal.contracts --json
```

Exit 0 means all 248 rows agreed with their contracts. Exit 1 indicates
violations. Inspect each failing row in `checks` for the inputs and the
expected and observed decisions. Reproduce it in a unit test, repair the
implementation under an approved plan, then rerun both commands.

| Check | Finite inputs | Rule |
| --- | --- | --- |
| Runtime | 6 × 6 state pairs including an unknown sentinel | Match `ALLOWED_TRANSITIONS`, reject unknown endpoints and forbid changes from terminal states. Repeating the same terminal status is idempotent. |
| Kernel K1 | 4 actions × 11 status documents × matching, mismatched or empty ID | A matching ID permits approved and in-progress plans. Only T3 start also accepts validating. Negated, conflicting, hidden, missing, paused and awaiting statuses deny access. |
| Domain packs | 4 tiers × 2 external-effect values × 2 approval values × 5 capability variants | High risk, critical risk and external effects require approval. A clean pack must otherwise pass. Each of the four tested true claims must fail. |

The capability cases set one of `auto_execute_live`, `bypass_captain_gate`,
`authority_mutation` or `approved_for_execution` at a time, or leave the map empty.
These tables exhaust the listed combinations only. Arbitrary Markdown and
nested capabilities are outside this model.

The `northstar.formal_contracts.v1` report always sets `lean_proved` and
`authority_mutation` to false. No actual plan is read or approved. For the
separate opt-in policy lifecycle proof workflow, follow the
[Bend verification Skill](../../.cursor/skills/bend-formal-verification/SKILL.md).
