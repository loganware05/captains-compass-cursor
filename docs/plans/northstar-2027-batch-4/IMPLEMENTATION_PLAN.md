# NorthStar 2027 Batch 4 — Implementation Plan

- Plan ID: `northstar-2027-batch-4`
- Status: **APPROVED**
  Approved by Captain on 2026-12-25 in the coordinating thread; closeout PR for #453.
- Batch rollback tag: `rollback/pre-northstar-2027-batch-4` @ `64ec80d`
- Track D closeout rollback tag: `rollback/pre-batch4-closeout` @ `8f6624f`

## Merged tracks

| Track | Milestone | Issue | PR | Merge SHA | Merged (UTC) | Provider / Model | Validation |
| --- | --- | --- | --- | --- | --- | --- | --- |
| C | M2 K1 Attestation | #449 | [#450](https://github.com/loganware05/captains-compass-cursor/pull/450) | `ab489fc` | `2026-12-25T07:20:33Z` | `antigravity` / `gemini-helium` (`high`) | 14 new tests (20/20 combined w/ `test_kernel_authority`) |
| B | M7 Calibration Writer | #448 | [#451](https://github.com/loganware05/captains-compass-cursor/pull/451) | `056e1bb` | `2026-12-25T07:20:42Z` | `antigravity` / `gemini-helium` (`high`) | 15 new tests (37/37 combined w/ `test_outcome_calibration`) |
| A | Formal Contracts & Bend Proof Skill | #447 | [#452](https://github.com/loganware05/captains-compass-cursor/pull/452) | `8f6624f` | `2026-12-25T07:26:23Z` | `codex` / `gpt-6.3-astra` (`medium`) | 248 contract checks + `bend-formal-verification` Skill (`53` total Skills) |

All three tracks ran with zero file overlap (`OVERLAP_ANY=False`) and merged conflict-free with zero rebases.

> **Registry note on PR #452 (`f3c1c52`):** Commit `f3c1c52` registered the new `bend-formal-verification` Skill in `SKILL_SLUGS` (`orchestrator/registry/compiler.py`), added its `capability.yaml` sidecar, refreshed content-addressed Skill inodes, and updated `tests/orchestrator/test_registry.py` (`52 -> 53`).

## Cumulative Batches 1–4 summary

- **12/12 parallel feature PRs** merged conflict-free across 4 waves (`#426`, `#427`, `#428`, `#434`, `#435`, `#436`, `#442`, `#443`, `#444`, `#450`, `#451`, `#452`).
- `OVERLAP_ANY=False` and zero rebases in every wave.
- Consolidated into 4 closeout PRs (`#429`, `#438`, `#445`, `#453`).
- **53 Skills** indexed in the capability registry.

## Track D closeout, CLI wiring & ADR-130 (#453)

Track D (`feat/453-batch4-closeout`) wires the thin, profile-bypassing `scripts/northstar` dispatchers:

- `northstar formal contracts [--json]` → `orchestrator.formal.contracts:main` (`formal check policy-lifecycle` and `formal lock` unchanged)
- `northstar calibrate append ...` → `orchestrator.calibration.writer:main` (`calibrate report` unchanged; dry-run by default)
- `northstar kernel verify-attestation ...` → `orchestrator.kernel.attestation:main` with `"verify"` prepended (reads key from `--key-env ENV_NAME` only; fail-closed exit `2` otherwise)

Adds `tests/orchestrator/test_northstar_batch4_cli.py`, fixes the stale Batch 1 CLI note in `PROGRESS.md`, updates `TESTING.md`, `docs/INDEX.md`, `DECISIONS.md` (ADR-130), records closeout evidence under `.agent/`, and runs the full integrated validation suite (`doctor.sh`, `tests/run.sh`, `tests/evals/run.sh`) with `.agent` inventory guard.

## Guides

- [Formal Contracts](../../guides/formal-contracts.md)
- [Calibration Writer](../../guides/calibration-writer.md)
- [Kernel Attestation](../../guides/kernel-attestation.md)
