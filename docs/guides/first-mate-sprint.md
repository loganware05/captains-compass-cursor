# First Mate sprint proposals

Use this preview to decide which candidates deserve a plan. The Captain supplies the objective, candidates, priorities and holds. NorthStar verifies file identity and dependency order. It cannot establish that a file proves a claim, discover live issue changes, grant approval or launch work.

## Try it

Run from the control checkout. This example creates a disposable Git repository with a committed evidence file. Only the setup commands write files. Replace the example facts and candidates for a real decision.

```bash
demo=$(mktemp -d)
git -C "$demo" init -q
printf '%s\n' 'The settings page needs keyboard navigation.' > "$demo/facts.md"
git -C "$demo" add facts.md
git -C "$demo" -c user.name=Example -c user.email=demo@example.invalid commit -qm facts
cat > "$demo/input.json" <<JSON
{
  "version": "1",
  "revision": "$(git -C "$demo" rev-parse HEAD)",
  "candidates": [
    {"id":"focus","objective":"keyboard","outcome":"Fix tab order","acceptance":"Tab visits each field once","dependencies":[],"status":"open","priority":1,"risk":"low","effort":"small","evidence":["facts.md"]},
    {"id":"review","objective":"keyboard","outcome":"Review focus order","acceptance":"Verify the new sequence","dependencies":["focus"],"status":"open","priority":1,"risk":"low","effort":"small","evidence":["facts.md"]},
    {"id":"labels","objective":"keyboard","outcome":"Review labels","acceptance":"Confirm all names","dependencies":[],"status":"open","priority":2,"risk":"low","effort":"medium","evidence":["facts.md"]},
    {"id":"release","objective":"keyboard","outcome":"Release changes","acceptance":"Verify the deployed version","dependencies":[],"status":"paused","priority":1,"risk":"high","effort":"large","evidence":["facts.md"]}
  ]
}
JSON
./scripts/northstar sprint propose --repo "$demo" --objective keyboard --candidates input.json --size 1
./scripts/northstar sprint propose --repo "$demo" --objective keyboard --candidates input.json --size 1 --format json
```

Expect **focus** first because it has the higher Captain priority and clears the last prerequisite for **review**. Review stays conditional until completion. Labels is the strongest ready alternative. Release stays paused even at priority 1. The untracked input makes the checkout dirty without invalidating the committed facts.

For a counterexample, append a line to the evidence file and repeat the preview.

```bash
echo changed >> "$demo/facts.md"
./scripts/northstar sprint propose --repo "$demo" --objective keyboard --candidates input.json --size 1
```

Expect an empty sprint. Reconcile the facts and review the input against the new revision before changing the SHA. No preview can advance the wave ledger.

## Inputs and decisions

- Use a trusted local Git root (default current directory) and a repository-relative candidate file. For recurring use, keep the input untracked or ignored so committing it does not invalidate its own revision. Use a full HEAD hash. Use a stable objective ID and provide the same ID on each relevant candidate.
- The [v1 input schema](../../orchestrator/schemas/sprint-candidates.schema.json) and runtime checks allow 100 candidates in 256 KiB of UTF-8 JSON. IDs are 1–64 ASCII letters, digits, dots, underscores or hyphens, beginning with a letter or digit. Outcome and acceptance are printable single lines of up to 300 characters. Supply public summaries only. Both formats repeat supplied descriptions and paths.
- Provide 1–8 distinct relative evidence paths per item, each up to 240 characters and 8 MiB. Use clean, tracked regular files, without symlinks, traversal or Git metadata. Byte differences, including line ending conversions, can block a recommendation. Other dirty files are reported at repository level. Submodules are excluded. Use a stable checkout during review.
- Include completed prerequisites as candidates. Use open, completed, paused, deferred or unauthorized. A completed prerequisite counts only with current evidence and no conflicting disposition. The optional tracked N1 closeout ledger is matched by exact item ID. Only completed/completed and open/still_actionable agree. A conflicting or unverified disposition blocks the item. Resolve changes to the ledger before running. Missing dependencies, duplicate IDs and cycles invalidate the input.
- Size is 1–20 ready items (default 3). Priority 1 outranks 5. Break ties by number of direct dependents whose last outstanding prerequisite would clear, lower risk, smaller effort, then ID. Exclude holds and blocked branches before counting. Conditional items follow dependency order, including those waiting on reserve work. They never consume ready slots.
- JSON v1 exposes the source and input revisions, dirty flag, objective, size, ordered ready and conditional IDs, first reserve alternative or null, per-item dispositions and evidence checks, and a Captain decision question. Markdown uses the same result. A valid empty sprint exits 0. Invalid input exits 2 with a diagnostic on stderr.
- Review the evidence and request a separate implementation plan for work you want to pursue. The command has no model, agent, network or database dependency. Roll back by reverting the feature commit. There is no state to migrate.
