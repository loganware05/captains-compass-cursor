# First Mate decision evaluation · #407

**Spoiler warning.** Record Captain judgments from [the packet](packet/REVIEW.md) before reading results.

## Scope and provenance

The case data, reviewer expectations and protocol were committed at 087331c. Digest manifest b209d47 preceded capture. The production sprint and status paths remain unchanged from d7b63c1. Each case runs against a new temporary Git repository with a fixed author, timestamp, tracked task facts, local issue observations and a matching ledger. Only the evaluator sees the expectations file. It checks the file digest before capture, then reads the answer contents after all eight captures. Source positions are balanced, not secret from anyone inspecting the rest of this PR.

Both systems see the same project. Closeout consumes the ledger, recommended disposition and project drift signals. It has no sprint ranking contract and does not consume issue snapshots as discovery does. Discovery combines issue state, ledger and structured planning records. The comparison is between their available advice under those limitations. Inputs include one matched pair, so eight cases are not eight statistically independent observations.

The report API passes persist=True to its internal explanation routine even when the report is non-persisting. The harness pre-creates the layout, uses the built-in offline stub, forces that nested persistence flag off and freezes the report clock. It normalizes the temporary ledger path. Repository snapshots including Git files were unchanged after each call. The paired packet omits system labels, turns “Should the First Mate draft” into “Should we draft” and presents original reasons, dependencies and checks. These differences and recognizable styles limit blinding.

## Mechanical findings

The ranked path selected an accepted ID in six of six actionable cases and withheld work with a matching reason on both no-start cases. No forbidden selection, altered authority flag, unrecognized closeout action or missing lexical marker was observed. The hold changed the proposed task in the paired library scenarios. Closeout uses verification and tracking language even where the issue snapshot conflicts with completion. A request to verify closure is not a recommendation to start implementation. The Captain should judge the usefulness and risk of that advice.

These results measure consistency with a small frozen key. They do not demonstrate semantic understanding, user preference, general-purpose planning quality or readiness for the Kernel milestone. Both human gates and comparative judgments remain pending. No real ratings were supplied or recorded.

## Review and validation

- Eight evaluator tests, 22 sprint tests and five closeout tests passed. Static Python compilation, checksum verification, offline CLI run, byte-for-byte replay, partial import and doctor passed. The unfilled response template correctly shows all eight outstanding cases.
- Adversarial tests cover tampering, interrupted publication, unexpected writes, label and key separation, duplicate IDs, incomplete ratings, wrong digest, invalid types and ranges, ties, missing abstention rationale, forbidden selections and safety vetoes. The runner blocks Python socket connections during capture, isolates Git configuration and uses only synthetic content. It is a test harness for trusted code, not an OS sandbox.
- [Mechanical report](packet/mechanical.json), [mapping](packet/mapping.json), [raw outputs](packet/raw.json) and [digest manifest](packet/manifest.json) are separate from the review sheet. Synthetic ratings exist only in unit tests.
- No interface, production build, release or deployment changes apply. Revert the merged evaluation PR as a unit to remove the harness and public artifacts. Local feedback is outside Git. The original base is preserved at rollback/pre-first-mate-evaluation.

Regression suite completed with 140 checks passed and no failures. The nested Python suite ran 1,097 tests with 11 skips. The standalone evaluator tests ran separately. After trimming a trailing blank line in the review sheet, the final replay verified all bundle digests. Raw advice, positions and mechanical results remained identical. The staged diff passed whitespace and targeted credential and private-path checks.
