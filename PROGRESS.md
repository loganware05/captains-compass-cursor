# Progress

## Current status

Issue #364 paused after the first failed validation cycle. [Failure details and proposed correction](.agent/evidence/specialized-model-test-isolation/BUDGET_STOP_REPORT.md).

Issue [#362](https://github.com/loganware05/captains-compass-cursor/issues/362) isolates C1 snapshot and C4 adaptive-cycle tests. [Validation and rollback](.agent/evidence/c1-c4-test-isolation/VALIDATION.md).

Difficulty, session memory and wave fixture isolation merged in [#361](https://github.com/loganware05/captains-compass-cursor/pull/361) at `69cfd91`, closing #360.

Milestone, file-provider and CLI smoke plan isolation merged in [#359](https://github.com/loganware05/captains-compass-cursor/pull/359) at `af12f41`, closing #358.

Shell eval planning isolation merged in [#357](https://github.com/loganware05/captains-compass-cursor/pull/357) at `687566a`, closing #356.

Golden planning integration test isolation merged in [#355](https://github.com/loganware05/captains-compass-cursor/pull/355) at `94ccd67`, closing #354.

Plan-writer test isolation merged in [#353](https://github.com/loganware05/captains-compass-cursor/pull/353) at `4089dc1`, closing #352.

C2 retrieval fixture cleanup merged in [#351](https://github.com/loganware05/captains-compass-cursor/pull/351) at `12b45ce`, closing #350.

Cognitive-core E2E and N3 scorecard isolation merged in [#349](https://github.com/loganware05/captains-compass-cursor/pull/349) at `e645e6d`, closing #348.

Oversight test isolation merged in [#347](https://github.com/loganware05/captains-compass-cursor/pull/347) at `966d517`, closing #346.

The experience-routing reputation transfer merged in [#345](https://github.com/loganware05/captains-compass-cursor/pull/345) at `4a0b058`, closing #344.

## Last merged release

**MERGED:** [#342](https://github.com/loganware05/captains-compass-cursor/pull/342)
for [#341](https://github.com/loganware05/captains-compass-cursor/issues/341)
`attempts-eer-coupling` → **v1.102.0** @ `e82b224`.

| Item | Value |
|---|---|
| Baseline | **v1.101.1** / `dcdc90c` |
| Plan | `attempts-eer-coupling` **COMPLETE** |
| Issue | [#341](https://github.com/loganware05/captains-compass-cursor/issues/341) |
| PR | [#342](https://github.com/loganware05/captains-compass-cursor/pull/342) |
| Merge | `e82b224` |
| Tag | [`v1.102.0`](https://github.com/loganware05/captains-compass-cursor/releases/tag/v1.102.0) @ `e82b224` |
| Rollback | `rollback/pre-attempts-eer-coupling` @ `dcdc90c` |
| Evidence | `.agent/evidence/attempts-eer-coupling/` · `.agent/evidence/release-v1.102.0/` |

### Prior closeout

- Post-Astra hygiene **v1.101.0–v1.101.1** (#339 / #340)
- Attempt discovery **v1.101.1** (#337 / #338)
- Attempts status/oversight **v1.101.0** (#334 / #336)

## Standing order

Approve ⇒ implement → validate → commit → open PR. Merge remains Captain-only.

## Next

- XRV production / remote live deploy (Captain-gated; deferred)
- Specialized Model Level 3 (#237) — paused
- Or a new Captain product objective

## Blockers

None.
