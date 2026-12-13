# Audit P1 Doctor Hygiene & UI CI (durable plan copy)

> **AWAITING APPROVAL** — plan ID `audit-p1-doctor-ui-ci`. Active gate text lives in root
> `IMPLEMENTATION_PLAN.md`. Budget: `.agent/budgets/audit-p1-doctor-ui-ci.md`.

## Goal

Close audit P1: doctor SIGPIPE flake, dynamic Skill discovery (9 Skills currently unchecked),
skill-inode carry-over approval for `github-integration` + `pull-request-preparation`, and CI
coverage for `orchestrator/ui/` typecheck/tests.

## Baseline

`origin/main` @ `266d9e2` / **v1.87.1**. Branch from `main` only. Proposed release **v1.87.2**.

## Out of scope

P2+ unfinished subsystems; OpenUI live viewer; Bend #278; bulk inode approvals beyond the two slugs.

See root `IMPLEMENTATION_PLAN.md` for acceptance criteria and open questions.
