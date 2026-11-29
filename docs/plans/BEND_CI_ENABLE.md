# Bend Strict-Laws CI Enable

> **APPROVED** — plan ID `bend-ci-enable`. Issue [#322](https://github.com/loganware05/captains-compass-cursor/issues/322).
> Budget: `.agent/budgets/bend-ci-enable.md`. Active gate: root `IMPLEMENTATION_PLAN.md`.
> Baseline: `origin/main` @ `23464c7` / **v1.97.0**. Rollback: unset var + `rollback/pre-bend-ci-enable`.

Ops plan to enable repo var `COMPASS_BEND_STRICT_LAWS_CI=1` so the opt-in
`bend-law-integrity` CI job runs. Docs + doctor/verify surface only — no law changes.

See `docs/ops/bend-strict-laws-ci.md`.
