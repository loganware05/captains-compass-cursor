# Review Evidence: m8-first-real-domain-pack (#463)

- Branch: `feature/463-m8-real-domain-pack`
- Base: `origin/main` @ `906c37e1bce202170fd5a3f61bac3741122deec0`
- Rollback tag: `rollback/pre-m8-first-real-domain-pack` @ `906c37e1bce202170fd5a3f61bac3741122deec0`

## Scope Verification

Exact 7 new files added; zero edits to existing modules:
- `examples/domain-packs/northstar-domains.json`
- `orchestrator/domain_sdk/research_audit.py`
- `tests/orchestrator/test_m8_real_domain_pack.py`
- `docs/guides/m8-real-domain-pack.md`
- `.agent/budgets/m8-first-real-domain-pack.md`
- `.agent/evidence/m8-first-real-domain-pack/review.md`
- `.agent/sessions/m8-first-real-domain-pack.md`

## Safety & Authority Review

- Manifest contains zero credential-like keys and sets `enabled_by_default: false` for both domains.
- `prizepicks-research-audit` enforces `risk_tier: "high"`, `requires_approval: true`, `allows_external_effects: true`, `research_only: true`, `live_wagers_denied: true`, `slack_approves_plans: false`.
- `PrizePicksResearchAuditAdapter.validate_evidence` hard-denies `live_wager_placed`, `auto_entry`, `deposit_initiated`, `slack_approved_control_plan`, `approved_for_execution`, and `authority_mutation` when present and not `false`, and rejects non-mappings, missing `generated_at`, `research_only != true`, `disclaimer_present != true`, and non-list `suggestions`.
- `OpsHealthBriefingAdapter` enforces `risk_tier: "low"`, `requires_approval: false`, `allows_external_effects: false`, `read_only: true`, `executes_shell: false`, and rejects bool-as-number, negative values, non-int `alert_count`, `read_only != true`, and forbidden authority flags.
- Zero network calls, zero Slack calls, zero shell execution, zero filesystem writes in adapter code.
- All outputs include `locked_domain_authority_fields()` set to `false`.

## Validation Results

| Check | Result |
| --- | --- |
| `PYTHONPATH=. python3 -B -m unittest tests.orchestrator.test_m8_real_domain_pack tests.orchestrator.test_domain_manifest tests.orchestrator.test_domain_sdk -v` | 46 passed, 0 failed |
| `./scripts/northstar domain audit --manifest examples/domain-packs/northstar-domains.json --format json` | exit 0, `passed: true`, `findings: []`, `high=1`, `low=1` |
| `./scripts/doctor.sh` | pass |
| `./tests/run.sh` | 150 passed, 0 failed |
| `./tests/evals/run.sh` | 44 passed, 0 failed |
| `python3 tests/agent_inventory.py check` | matched 1605 entries |
| `git status --porcelain=v1 --untracked-files=no -- tests/fixtures` | clean |
