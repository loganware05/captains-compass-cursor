# Attempts Status / Oversight Bridge (durable plan copy)

> **COMPLETE / MERGED** — plan ID `attempts-status-oversight`.
> Issue [#334](https://github.com/loganware05/captains-compass-cursor/issues/334) ·
> PR [#336](https://github.com/loganware05/captains-compass-cursor/pull/336) @ `ccdfbc3` ·
> Tag [`v1.101.0`](https://github.com/loganware05/captains-compass-cursor/releases/tag/v1.101.0).
> Budget: `.agent/budgets/attempts-status-oversight.md`. ADR-120.
> Duplicate issue [#335](https://github.com/loganware05/captains-compass-cursor/issues/335) closed 2026-12-02.

## Goal

Attach bounded SIM `attempt_refs` to Project Overseer status snapshots, surface
counts in oversight compose, and ensure product installs get `.agent/attempts/`
layout. Read-only; never auto-apply.
