# Product loop readiness · #494

Local macOS verification on Python 3.13. Only temporary product repositories
were used. The [operator guide](../../../docs/PRODUCT_ONBOARDING.md#from-product-planning-to-review)
describes the three commands and their failure states.

## Reproduction

From the trusted control checkout run the following in the foreground.

```sh
python3 -B -m unittest discover -s tests/orchestrator -p test_product_loop_readiness.py -v
python3 -B -m unittest discover -s tests/orchestrator -p test_m40_boundary_gate.py -v
./scripts/doctor.sh
bash tests/run.sh
```

The [test module](../../../tests/orchestrator/test_product_loop_readiness.py)
creates disposable local Git fixtures. Approval flags are confined to test
subprocesses. No live approval, external provider, user credential, product
push, browser workflow or deployment was involved.

## Results and adversarial review

- The combined installer produced a current kit. Planning generated three
  artifacts from control profiles. Different project contexts selected
  Python and React in separate worktrees. Reuse of an existing ID, unsafe
  IDs, a linked output directory and a missing marker were refused.
- A synthetic pending plan denied source edits. One explicit CLI invocation
  created the approval commit and the installed hook then allowed the edit.
  Tested missing gates, stale revision, protected and detached branches,
  dirty and staged state, active merge, unsafe or ambiguous metadata and a
  linked plan. A rejecting Git hook kept HEAD unchanged, restored the draft
  and allowed a clean retry. No real Captain flag was requested or persisted.
- The pinned review found a wrong-arity TypeScript call across modules,
  cleared it on repair, covered a newly added source and reproduced the
  defect on the old revision after repair. A stale cache was preserved.
  A separate 70-file review used paths with spaces and preserved the
  current product index checksum. Unsafe source links failed preparation.
  Diff-file mode reported incomplete coverage. The opt-out stayed available.
- The linked trial applied the preserved setup feature, checked four source
  files without an installed index, passed PR evidence, verified the handoff
  against the committed plan revision and read APPROVED in the briefing.
  A clean integration ran seven fast tests and the synthetic replay harness.
  Reverting the merge reproduced the approved tree exactly.
- In a separate fresh opt-in product, the real 60-second partial-input test
  expired and closed cancelled. Five valid sessions passed the trusted
  checker and three malformed transcripts were rejected. See the
  [original harness](../cooperative-product-loop/README.md#reproduce-the-fixture-from-the-trusted-control-root).
- Control doctor returned zero warnings or errors. Bash syntax, Black on
  new modules and tests, and whitespace checks passed.

## Limits and rollback

The planning context is the selected project document. The private review
snapshot covers the supported Python and TypeScript sources and requires
local temporary disk space. Other review stages can use working checkout
context. Git hooks and signing settings are trusted operator configuration.
Concurrent unrelated writers must stay out during approval. The tests
exercise CLI and direct hook invocations, not an IDE session.

Rollback by reverting the scoped control change based on
`rollback/pre-product-loop-readiness-494` at `83e5836`. Existing product
plans and approvals remain product-owned. No migrations or real product
changes require reversal.

The foreground suite passed 150 checks with zero failures. The nested
suite ran 1,506 tests including eight new readiness tests, with 11 skips.
All 11 existing boundary tests also passed independently.
