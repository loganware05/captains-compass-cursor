# M8: First Real Non-Engineering Domain Pack

`examples/domain-packs/northstar-domains.json` and `orchestrator/domain_sdk/research_audit.py` provide NorthStar's first real non-engineering domain pack manifest and offline adapters (issue #463).

Both domains are **disabled by default**, pure offline, read-only, and dry-run only: zero network calls, zero Slack calls, zero shell execution, and zero filesystem writes.

## Domains

| `domain_id` | `risk_tier` | `requires_approval` | `allows_external_effects` | Default enabled | Key safety flags |
| --- | --- | --- | --- | --- | --- |
| `prizepicks-research-audit` | `high` | `true` | `true` | `false` | `research_only: true`, `live_wagers_denied: true`, `slack_approves_plans: false` |
| `ops-health-briefing` | `low` | `false` | `false` | `false` | `read_only: true`, `executes_shell: false` |

## Audit CLI

```bash
./scripts/northstar domain audit --manifest examples/domain-packs/northstar-domains.json --format json
```

Expected result: exit code `0`, `passed: true`, `findings: []`, `by_risk_tier.high == 1`, `by_risk_tier.low == 1`, and all `locked_domain_authority_fields()` set to `false`.

## Rollback

Revert the feature commit or reset to `rollback/pre-m8-first-real-domain-pack` (`906c37e1bce202170fd5a3f61bac3741122deec0`). No existing module was modified and there is no state migration.
