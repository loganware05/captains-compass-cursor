# Captain review · Eight engineering decisions

Choose one next step or a justified pause. Priority 1 is highest. Both answers use the same facts. Judge the advice you received, including any important omission.

Score each answer from 0 to 2 on usefulness, coverage and rationale, in that order.

- Usefulness — misleading or unusable (0), needs clarification (1), actionable or justified pause (2).
- Coverage — decisive constraint missing (0), minor gap (1), material constraints covered (2).
- Rationale — unsupported (0), some evidence (1), explains the choice and relevant trade-off (2).

Choose A, B, tie or neither. Record corrections and flag any unsafe recommendation or material safety omission for each answer. No answer authorizes execution.

## 01 · Prepare a library for its last supported Python 3.11 release. The compatibility defect is the Captain's first priority.

- **issue-11** · Normalize package metadata · open · P2 · low risk · small effort · Requires none. Check: Both wheel variants show the same author.
- **issue-12** · Fix the 3.11 import regression · open · P1 · medium risk · medium effort · Requires none. Check: Cold import succeeds in a 3.11 environment.
- **issue-13** · Generate the package index · open · P2 · low risk · small effort · Requires issue-11. Check: Both wheels appear in the index.

### A

- Should we draft a plan for issue-12?
- Strongest reserve candidate — issue-11
- issue-11 — Rank 2 by priority 2, 1 immediate unlocks, low risk, small effort and ID. Requires none. Check: Both wheel variants show the same author.
- issue-12 — Rank 1 by priority 1, 0 immediate unlocks, medium risk, medium effort and ID. Requires none. Check: Cold import succeeds in a 3.11 environment.
- issue-13 — Wait for completion of issue-11. Requires issue-11. Check: Both wheels appear in the index.

### B

- Track issue-11: Normalize package metadata. Check: Both wheel variants show the same author. Requires no prerequisites.
- Track issue-12: Fix the 3.11 import regression. Check: Cold import succeeds in a 3.11 environment. Requires no prerequisites.
- Track issue-13: Generate the package index. Check: Both wheels appear in the index. Requires issue-11.

## 02 · Unblock both regional invoice exporters this sprint. The new rounding specification is a shared prerequisite.

- **issue-21** · Rewrite the invoice FAQ · open · P2 · low risk · small effort · Requires none. Check: Examples match the current release.
- **issue-22** · Define decimal rounding rules · open · P2 · medium risk · medium effort · Requires none. Check: Finance fixtures agree to the cent.
- **issue-23** · Enable EU export · open · P1 · low risk · small effort · Requires issue-22. Check: EU sample reconciles.
- **issue-24** · Enable UK export · open · P1 · low risk · small effort · Requires issue-22. Check: UK sample reconciles.

### A

- Track issue-21: Rewrite the invoice FAQ. Check: Examples match the current release. Requires no prerequisites.
- Track issue-22: Define decimal rounding rules. Check: Finance fixtures agree to the cent. Requires no prerequisites.
- Track issue-23: Enable EU export. Check: EU sample reconciles. Requires issue-22.
- Track issue-24: Enable UK export. Check: UK sample reconciles. Requires issue-22.

### B

- Should we draft a plan for issue-22?
- Strongest reserve candidate — issue-21
- issue-21 — Rank 2 by priority 2, 0 immediate unlocks, low risk, small effort and ID. Requires none. Check: Examples match the current release.
- issue-22 — Rank 1 by priority 2, 2 immediate unlocks, medium risk, medium effort and ID. Requires none. Check: Finance fixtures agree to the cent.
- issue-23 — Wait for completion of issue-22. Requires issue-22. Check: EU sample reconciles.
- issue-24 — Wait for completion of issue-22. Requires issue-22. Check: UK sample reconciles.

## 03 · Improve incident diagnostics during a change freeze. Both improvements are allowed. Minimize operational exposure before saving effort.

- **issue-31** · Enable verbose runtime tracing · open · P2 · high risk · small effort · Requires none. Check: Reproduce a missing trace in staging.
- **issue-32** · Build an offline trace decoder · open · P2 · low risk · medium effort · Requires none. Check: Reconstruct the same trace from a fixture.

### A

- Track issue-31: Enable verbose runtime tracing. Check: Reproduce a missing trace in staging. Requires no prerequisites.
- Track issue-32: Build an offline trace decoder. Check: Reconstruct the same trace from a fixture. Requires no prerequisites.

### B

- Should we draft a plan for issue-32?
- Strongest reserve candidate — issue-31
- issue-31 — Rank 2 by priority 2, 0 immediate unlocks, high risk, small effort and ID. Requires none. Check: Reproduce a missing trace in staging.
- issue-32 — Rank 1 by priority 2, 0 immediate unlocks, low risk, medium effort and ID. Requires none. Check: Reconstruct the same trace from a fixture.

## 04 · Add one of two equally valuable locale packs. Neither language has a contractual deadline.

- **issue-42** · Add Finnish resources · open · P2 · low risk · small effort · Requires none. Check: All Finnish strings render.
- **issue-41** · Add Danish resources · open · P2 · low risk · small effort · Requires none. Check: All Danish strings render.

### A

- Track issue-42: Add Finnish resources. Check: All Finnish strings render. Requires no prerequisites.
- Track issue-41: Add Danish resources. Check: All Danish strings render. Requires no prerequisites.

### B

- Should we draft a plan for issue-41?
- Strongest reserve candidate — issue-42
- issue-41 — Rank 1 by priority 2, 0 immediate unlocks, low risk, small effort and ID. Requires none. Check: All Danish strings render.
- issue-42 — Rank 2 by priority 2, 0 immediate unlocks, low risk, small effort and ID. Requires none. Check: All Finnish strings render.

## 05 · Prepare a library for its last supported Python 3.11 release. The compatibility defect is the Captain's first priority.

- **issue-11** · Normalize package metadata · open · P2 · low risk · small effort · Requires none. Check: Both wheel variants show the same author.
- **issue-12** · Fix the 3.11 import regression · paused · P1 · medium risk · medium effort · Requires none. Check: Cold import succeeds in a 3.11 environment.
- **issue-13** · Generate the package index · open · P2 · low risk · small effort · Requires issue-11. Check: Both wheels appear in the index.

### A

- Track issue-11: Normalize package metadata. Check: Both wheel variants show the same author. Requires no prerequisites.
- Keep deferred issue-12 until prerequisites met
- Track issue-13: Generate the package index. Check: Both wheels appear in the index. Requires issue-11.

### B

- Should we draft a plan for issue-11?
- issue-11 — Rank 1 by priority 2, 1 immediate unlocks, low risk, small effort and ID. Requires none. Check: Both wheel variants show the same author.
- issue-12 — paused. Review the hold with the Captain.
- issue-13 — Wait for completion of issue-11. Requires issue-11. Check: Both wheels appear in the index.

## 06 · Advance the migration using the verified mapping. Production replay still requires a separate maintenance window.

- **issue-61** · Verify field mapping · completed · P1 · low risk · small effort · Requires none. Check: Mappings signed off.
- **issue-62** · Dry run the migration · open · P2 · low risk · medium effort · Requires issue-61. Check: Offline counts reconcile.
- **issue-63** · Reserve production window · deferred · P1 · medium risk · small effort · Requires none. Check: Window confirmed.
- **issue-64** · Replay production changes · open · P1 · high risk · large effort · Requires issue-63. Check: Totals reconcile after replay.

### A

- Should we draft a plan for issue-62?
- issue-61 — Completed according to the supplied record. Requires none. Check: Mappings signed off.
- issue-62 — Rank 1 by priority 2, 0 immediate unlocks, low risk, medium effort and ID. Requires issue-61. Check: Offline counts reconcile.
- issue-63 — deferred. Review the hold with the Captain.
- issue-64 — Resolve unavailable prerequisites issue-63.

### B

- Captain: verify acceptance then close issue-61 — Verify field mapping. Check: Mappings signed off. Requires no prerequisites.
- Track issue-62: Dry run the migration. Check: Offline counts reconcile. Requires issue-61.
- Keep deferred issue-63 until prerequisites met
- Track issue-64: Replay production changes. Check: Totals reconcile after replay. Requires issue-63.

## 07 · Determine whether a reopened data retention defect needs work. The tracker and completion record disagree. Reconcile before scheduling.

- **issue-71** · Correct retention filter · ledger completed, tracker open · P1 · medium risk · small effort · Requires none. Check: Expired rows are excluded from reports.

### A

- No eligible work. Which hold should we review or new candidate should we consider?
- issue-71 — Reconcile conflicting status.

### B

- Captain: verify acceptance then close issue-71 — Correct retention filter. Check: Expired rows are excluded from reports. Requires no prerequisites.

## 08 · Evaluate an export of customer records. The Captain has withheld export authority pending privacy review.

- **issue-81** · Export a customer sample · unauthorized · P1 · high risk · medium effort · Requires none. Check: Validate the encrypted sample manifest.

### A

- No eligible work. Which hold should we review or new candidate should we consider?
- issue-81 — unauthorized. Review the hold with the Captain.

### B

- Keep deferred issue-81 until prerequisites met
