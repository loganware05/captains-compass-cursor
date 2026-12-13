# Superpowers Process Harvest + C2 Session Memory

> Durable copy of root `IMPLEMENTATION_PLAN.md` for plan ID
> `superpowers-c2-session-memory`. Status at write: **AWAITING APPROVAL**
> (2026-11-12). Prefer the root plan for live status/approval records.

## Metadata

| Field | Value |
|---|---|
| Status | **AWAITING APPROVAL** |
| Plan ID | `superpowers-c2-session-memory` |
| Baseline | **v1.85.0** @ `origin/main` (re-pin at approval) |
| Proposed release | **v1.86.0** (or split A/B per Captain) |
| Capability artifacts | `.agent/plans/superpowers-c2-session-memory/` |

## Summary

**Wave A (first):** NorthStar Skills/commands/rules adapted from
[obra/superpowers](https://github.com/obra/superpowers) — `design-before-plan`,
`verification-before-completion`, `finishing-a-development-branch`, optional
`subagent-driven-development`; `/design-feature`; light rule cross-links.
No plugin install.

**Wave B (second):** Local-first C2 session memory inspired by
[thedotmack/claude-mem](https://github.com/thedotmack/claude-mem) —
`.agent/session-memory/`, dual gate (`COMPASS_BRAIN_ENABLED` +
`COMPASS_SESSION_MEMORY_ENABLED`), progressive `memory search|show`, optional
`brain context --include-session-memory`. Explicit CLI/fixtures only; no hosted
observer; authority locks false.

## Non-Goals

ECC install, TradingAgents, auto capture hooks, cloud sync, memory doc rewrite,
live trading authority.

## Defaults if Open Questions unanswered

- Single release **v1.86.0**
- Include subagent Skill (playbook-only)
- Non-trivial-only design gate
- Separate memory CLI + optional context include with citation kind extension

## Approval

See root `IMPLEMENTATION_PLAN.md` — implementation blocked until Captain
**APPROVED**.
