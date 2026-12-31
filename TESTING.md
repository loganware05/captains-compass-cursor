# Testing

## NorthStar 2027 Batch 6 (#473–#475, #479)

Run 37 tests covering briefing (14), handoff (8), pilot (9) and launcher (6).

```sh
PYTHONPATH=. python3 -B -m unittest tests.orchestrator.test_captain_briefing tests.orchestrator.test_crew_handoff tests.orchestrator.test_deskdive_pilot tests.orchestrator.test_northstar_batch6_cli -v
```

Exercise the read-only and preview paths from the repository root. Supply local packet, MCP configuration and pilot evidence files for the three checks that read JSON.

```sh
./scripts/northstar briefing show --format json
printf 'Review test results\n' | ./scripts/northstar briefing import-dictation --stdin --json
./scripts/northstar handoff create --plan-id batch-6 --from-provider cursor --from-model a --to-provider codex --to-model b --task-class review --objective 'Check logs' --next-action 'Review findings'
./scripts/northstar handoff verify --path packet.json
./scripts/northstar handoff check-mcp --path mcp.json
./scripts/northstar deskdive-pilot prepare --format json
./scripts/northstar deskdive-pilot score --evidence evidence.json --format json
```

Unknown subcommands and unsafe evidence exit 2. Valid evidence exits 0 even when the verdict is `hold`.

## NorthStar 2027 Batch 5 (#465–#467, #471)

Run the memory MCP, registry, DeskDive, launcher and cognitive retrieval suites together (79 tests).

```bash
PYTHONPATH=. python3 -B -m unittest tests.orchestrator.test_memory_mcp tests.orchestrator.test_model_registry tests.orchestrator.test_deskdive_adapter tests.orchestrator.test_northstar_batch5_cli tests.orchestrator.test_c2_cognitive_core_memory_retrieval -v
```

Exercise the launcher from the control repository. The mirror defaults to a dry run. The registry and configuration commands print results without changing routing or registering a host.

```bash
./scripts/northstar memory-mcp serve --repo . < /dev/null
./scripts/northstar memory-mcp export-obsidian --repo . --output-dir ../northstar-mirror --json
./scripts/northstar models list --json
./scripts/northstar models compare --ledger tests/fixtures/calibration/northstar-2027-batches.json --task-class execution-registry --primary claude-opus-5-6 --challenger gemini-helium --json
./scripts/northstar deskdive policy --format json
./scripts/northstar deskdive config --host codex --json
```

Use `northstar deskdive verify --artifact PATH --json` with a local release archive. Only run `northstar deskdive preflight --binary PATH --json` outside CI with a trusted executable. The launcher suite checks CI refusal, artifact mismatch, unknown subcommands (exit 2), MCP version negotiation, export errors and ADR boundaries.

## Post-`v1.103.0` Closeout (#461)

Verified test surfaces added after `v1.103.0`:

- **Worktree installer fix (#457 / PR #458):** `./tests/run.sh` expanded `140 → 150` assertions covering `scripts/install.sh` and `scripts/uninstall.sh` (`pwd -P` + `git -C "$TARGET" rev-parse --show-toplevel`: accepts Git worktrees, rejects fake `.git` files and subdirectories).
- **M5 supervised dual-gated live dispatch (#459 / PR #460):**
  `PYTHONPATH=. python3 -B -m unittest tests.orchestrator.test_m5_supervised_live_dispatch -v` (offline tests verifying the 5 fail-closed gates, dual env gates, exact `confirm_live is True`, K1 + optional HMAC attestation, pre-dispatch verified receipt, and sanitized errors).
- **Sandbox `v1.103.0` rollout (`captain-compass-sandbox#63` / PR #64):** Verified in `loganware05/captain-compass-sandbox` @ `334051d` — K2 hook enforcement (`NOT APPROVED` / `APPROVED+PAUSED` denied, `APPROVED` allowed), `build` / `lint` (0 warnings) / `vitest` (37/37 passed), and real M7 calibration entry (dry-run → `--apply`).

## v1.103.0 release preparation (#455)

Run `./scripts/northstar formal contracts --json` after harness evals to reproduce the new default CI step. Bend law integrity remains opt-in.

## NorthStar 2027 Batch 4 (#447/#448/#449) + Closeout, CLI & ADR-130 (#453)

Run the Track A/B/C unit suites and Batch 4 CLI wiring tests:

- **Formal Contracts (#447):** `PYTHONPATH=. python3 -B -m unittest tests.orchestrator.test_formal_contracts -v` (248 contract checks)
- **Calibration Writer (#448):** `PYTHONPATH=. python3 -B -m unittest tests.orchestrator.test_calibration_writer -v` (15 tests)
- **K1 Attestation (#449):** `PYTHONPATH=. python3 -B -m unittest tests.orchestrator.test_kernel_attestation -v` (14 tests)
- **Batch 4 CLI Wiring (#453):** `PYTHONPATH=. python3 -B -m unittest tests.orchestrator.test_northstar_batch4_cli -v`

Combined command:

```bash
PYTHONPATH=. python3 -B -m unittest tests.orchestrator.test_formal_contracts tests.orchestrator.test_calibration_writer tests.orchestrator.test_kernel_attestation tests.orchestrator.test_northstar_batch4_cli -v
```

New `northstar` CLI commands (profile-bypassing, fail-closed exit 2 on unknown subcommands):

```bash
./scripts/northstar formal contracts --json
./scripts/northstar calibrate append --ledger <ledger.json> --record-json <record.json> [--apply]
./scripts/northstar kernel verify-attestation --plan <IMPLEMENTATION_PLAN.md> --attestation <attestation.json> --plan-id <id> --key-env <ENV_NAME> --json
```

## NorthStar 2027 Batch 3 (#439/#440/#441) + Closeout, CLI & Calibration Fixture (#445)

Run the Track A/B/C unit suites and Batch 3 CLI wiring tests:

- **Mission Control (#439):** `PYTHONPATH=. python3 -B -m unittest tests.orchestrator.test_mission_control -v`
- **Dispatch Receipts (#440):** `PYTHONPATH=. python3 -B -m unittest tests.orchestrator.test_execution_receipts -v` (16 tests)
- **Domain Manifest (#441):** `PYTHONPATH=. python3 -B -m unittest tests.orchestrator.test_domain_manifest -v`
- **Batch 3 CLI Wiring (#445):** `PYTHONPATH=. python3 -B -m unittest tests.orchestrator.test_northstar_batch3_cli -v`

Combined command:

```bash
PYTHONPATH=. python3 -B -m unittest tests.orchestrator.test_mission_control tests.orchestrator.test_execution_receipts tests.orchestrator.test_domain_manifest tests.orchestrator.test_northstar_batch3_cli -v
```

New read-only `northstar` CLI commands (profile-bypassing, zero writes by default, fail-closed exit 2 on unknown subcommands) and factual Batch 1–3 calibration fixture:

```bash
./scripts/northstar bridge mission-control --repo . --format json
./scripts/northstar exec verify-receipt --path <receipts.jsonl> --json
./scripts/northstar domain audit --manifest <manifest.json> --format json
./scripts/northstar calibrate report --ledger tests/fixtures/calibration/northstar-2027-batches.json --format json
```

## NorthStar 2027 Batch 2 (#431/#432/#433) + Unified CLI (#437)

Run the Track A/B/C unit suites and Batch 1+2 CLI wiring tests:

- **T3 Execution Bridge (#431):** `PYTHONPATH=. python3 -B -m unittest tests.orchestrator.test_t3_execution_bridge -v` (50 tests)
- **Outcome Calibration (#432):** `PYTHONPATH=. python3 -B -m unittest tests.orchestrator.test_outcome_calibration -v` (22 tests)
- **Domain SDK (#433):** `PYTHONPATH=. python3 -B -m unittest tests.orchestrator.test_domain_sdk -v` (29 tests)
- **Batch 1+2 CLI Wiring (#437):** `PYTHONPATH=. python3 -B -m unittest tests.orchestrator.test_northstar_batch2_cli -v`

Combined command:

```bash
PYTHONPATH=. python3 -B -m unittest tests.orchestrator.test_t3_execution_bridge tests.orchestrator.test_outcome_calibration tests.orchestrator.test_domain_sdk tests.orchestrator.test_northstar_batch2_cli -v
```

New read-only `northstar` CLI commands (profile-bypassing, zero writes by default, exit 2 on unknown subcommands):

```bash
./scripts/northstar bridge watch --repo . --format json
./scripts/northstar portfolio status --manifest <manifest.json> --format json
./scripts/northstar calibrate report --ledger <ledger.json> --format json
./scripts/northstar domain list --json
```

## NorthStar 2027 Batch 1 (#423/#424/#425)

Run the Track A/B/C unit suites:

- **Bridge Watch (#423):** `PYTHONPATH=. python3 -B -m unittest tests.orchestrator.test_bridge_watch -v` (8 tests — snapshot diff, dry-run checklist, escaping, symlink fail-closed guards).
- **Execution Registry (#424):** `PYTHONPATH=. python3 -B -m unittest tests.orchestrator.test_multi_model_execution -v` (31 tests — `AdapterRegistry`, K1/quota dispatch planning, dry-run locks, large-integer cost guards).
- **Portfolio Coordinator (#425):** `PYTHONPATH=. python3 -B -m unittest tests.orchestrator.test_global_portfolio_coordinator -v` (12 tests — manifest validation, attention ranking, Codex contention/reserve risk, CSP HTML/Markdown escaping, symlink refusal).

Combined command:

```bash
PYTHONPATH=. python3 -B -m unittest tests.orchestrator.test_bridge_watch tests.orchestrator.test_multi_model_execution tests.orchestrator.test_global_portfolio_coordinator -v
```

## Captain's Bridge snapshot (#421)

Run `PYTHONPATH=. python3 -m unittest tests.orchestrator.test_captains_bridge tests.orchestrator.test_openui_control_plane tests.orchestrator.test_openui_preview -v` for snapshot composition, XSS/Markdown escaping, symlink fail-closed alerts, K1 emitter alignment, and read-only CLI checks across all output formats.

## Runtime reconcile actions & audit trail (#419)

Run `PYTHONPATH=. python3 -m unittest tests.orchestrator.test_runtime_reconcile tests.orchestrator.test_runtime_recovery tests.orchestrator.test_i2_t3_execution_adapter -v` for dry-run defaults, `mark-failed` / `quarantine` apply behavior, symlink refusal, audit log guards, safe `collect_execution_refs()`, and CLI round-trip checks.

## Persistent runtime recovery (#417)

Run `PYTHONPATH=. python3 -m unittest tests.orchestrator.test_runtime_recovery tests.orchestrator.test_i2_t3_execution_adapter tests.orchestrator.test_plan_waves -v` for lifecycle transition enforcement, symlink refusal, atomic writes, corrupt-record surfacing, deterministic staleness boundaries, K1 cross-checks, and read-only `northstar runtime status` verification.

## Kernel approval writer (#415)

Run `PYTHONPATH=. python3 -m unittest tests.orchestrator.test_kernel_approval_writer tests.orchestrator.test_openui_control_plane tests.orchestrator.test_openui_preview -v` for symlink refusal, conflict refusal, fenced/commented preservation, feedback-injection containment, `approved_by` validation, revision returns, and K1/K2 round-trip checks.

## Kernel hook authority (#413)

Run `PYTHONPATH=. python3 -m unittest tests.orchestrator.test_kernel_hook_authority tests.orchestrator.test_m36_hook_security_hardening tests.orchestrator.test_m38_shell_forge_gate -v` for K1/K2 parser parity, approval-record hygiene, symlink denial, and standalone installed product-repo execution.

## Kernel plan authority (#409)

Run `python3 -m unittest discover -s tests/orchestrator -p 'test_kernel*.py'` for the [authority matrix](docs/guides/kernel-plan-authority.md) and denial tests. Run `./tests/run.sh` for approval hooks, T3, waves and sprint regressions. Use disposable roots and mocked transports. Keep real execution disabled.

## Provider routing Dec 2026 (#411)

Run `python3 -B -m unittest discover -s tests/orchestrator -p "test_provider_*.py" -v`. Covers `claude-opus-5-6` / `gemini-helium` / `gpt-6.3-astra` defaults, 20% protected / 22% early-stop Codex reserve boundaries, `codex.json` snapshot parsing and symlinks/accountId guards, `t3+t3-status` / `t3-status+manual` conflict source labels, and confirming `refresh.py` never passes `codex` to `t3-limits-client.py`.

## Provider refresh (#403)

Run `python3 -m unittest discover -s tests/orchestrator -p "test_provider_*.py"`. During a local smoke check compare passive timestamps with the active result and verify that fresh windows do not trigger repeat requests.

## Provider monitoring (#401)

Run `python3 -m unittest discover -s tests/orchestrator -p "test_provider_*.py"`. Compare only sanitized windows with T3 status. Verify stale holds, independent pool resets, watch interruption and manual fallback as described in the [runbook](docs/guides/provider-routing.md).

## Provider routing (#399)

Run `python3 -m unittest discover -s tests/orchestrator -p 'test_provider_*.py'`. Fixtures cover structured T3 logs, manual readings, invalid input, gate isolation, window expiry, risk and reserve decisions. See [the runbook](docs/guides/provider-routing.md) for a read-only local smoke check.

## What we test

1. **Doctor script** — expected files, rule frontmatter, Skill structure, hooks,
   failClosed policy, budget templates, VERSION, control CI workflow, orchestrator
   schemas, capability registry compile, TI integration doc, experience layout,
   record-execution-run script
2. **Installer** — copies workflow into a temporary Git repo; refuses overwrite without `--force`;
   creates `.agent/budgets/`, `.agent/capabilities/compiled/`, `.agent/plans/`,
   `.agent/experience/`, and budget templates
3. **Hooks** — secret protection, protected-branch, plan-approval allow/deny cases,
   branch-name, PR evidence; failClosed critical/soft split
4. **Sandbox exercise (manual)** — approval gate, then implement after approval;
   budget stop when limits hit

## Automated tests (local)

```bash
./scripts/doctor.sh
./tests/run.sh
./tests/evals/run.sh
```

Orchestrator schema unit tests (included in `tests/run.sh`):

```bash
PYTHONPATH=. python3 -m unittest discover -s tests/orchestrator -p 'test_*.py' -v
```

Control-repository doctor and suite smoke checks compile the registry and render the OpenUI plan preview in temporary locations. Running the compiler or preview directly still writes its normal repository output.

The doctor-and-tests CI job captures the source `.agent` inventory before doctor and compares it after validation, including when an earlier validation step fails. To run the same check from the checkout root, keep the baseline in a fresh external temporary directory. An exit status of 1 from the comparison indicates differences; its output lists paths and changed fields.

```bash
(
  set -e
  inventory_dir=$(mktemp -d)
  trap 'rm -rf "$inventory_dir"' EXIT
  python3 tests/agent_inventory.py capture "$inventory_dir/before.json"
  validation_status=0
  ./scripts/doctor.sh && ./tests/run.sh && ./tests/evals/run.sh || validation_status=$?
  python3 tests/agent_inventory.py check "$inventory_dir/before.json"
  exit "$validation_status"
)
```

CI also checks tracked paths under `tests/fixtures` after validation. To reproduce that check locally, run `git status --porcelain=v1 --untracked-files=no -- tests/fixtures` from the checkout root. CI requires empty output. The two status columns show changes from HEAD to the index and from the index to the working tree. Local edits that predate validation appear too, so use a clean checkout to attribute changes to a test run.

After orchestrator unit tests, tracked fixtures under `tests/fixtures/**/fixture-adapter/` and
`.agent/evidence/n3-adaptive-intelligence-validation/LATEST_*.json` should remain unmodified
(v1.87.1 / #280). The level 0–2 specialized-model tests write datasets, jobs, dry-run adapters and evidence inside per-case system temporary repositories
that unittest removes after each case.

Doctor Skill discovery is dynamic (`.cursor/skills/*/SKILL.md`); `northstar help` is buffered to a
temp file before grepping (v1.87.2 / #284). UI package CI: `cd orchestrator/ui && npm ci && npm run typecheck && npm test`.

Sentry live list queries embed `--window-hours` as `lastSeen:-Nh` (v1.88.0 / #288). Hermetic:

```bash
PYTHONPATH=. python3 -m unittest tests.orchestrator.test_sentry_window_hours -v
```

Local T3 usage snapshot (#384) is fail-closed without `COMPASS_T3_USAGE_ENABLED=1`. Hermetic fixtures live under `tests/fixtures/t3-usage/home`. The command never reads the Cursor account cache.

```bash
env -u COMPASS_T3_USAGE_ENABLED ./scripts/northstar usage snapshot --t3-home tests/fixtures/t3-usage/home
COMPASS_T3_USAGE_ENABLED=1 ./scripts/northstar usage snapshot --t3-home tests/fixtures/t3-usage/home --day 2026-12-12
PYTHONPATH=. python3 -m unittest tests.orchestrator.test_t3_usage_snapshot -v
```

Additive `COMPASS_PROFILE=core|integrations` (v1.88.0 / #288) — individual flags win; never sets live dual-gates:

```bash
./scripts/northstar profile list
./scripts/northstar profile export integrations
PYTHONPATH=. python3 -m unittest tests.orchestrator.test_env_profiles -v
```

XRV release integrity / Experience Evidence Records (v1.83.1):

```bash
./scripts/northstar evidence drift --repo .
COMPASS_XRV_EER_ENABLED=1 ./scripts/northstar evidence validate --repo .
PYTHONPATH=. python3 -m unittest tests.orchestrator.test_xrv_release_integrity -v
```


XRV ops-verified reconstruct (v1.94.0):

```bash
COMPASS_XRV_EER_ENABLED=1 ./scripts/northstar evidence reconstruct --repo .
COMPASS_XRV_EER_ENABLED=1 ./scripts/northstar evidence validate --repo . \
  --path .agent/evidence/xrv/eer-ops-verified-hermetic.json
PYTHONPATH=. python3 -m unittest tests.orchestrator.test_xrv_ops_verified -v
```


XRV live-local ops smoke (v1.97.0):

```bash
COMPASS_XRV_EER_ENABLED=1 ./scripts/northstar evidence live-local --repo .
PYTHONPATH=. python3 -m unittest tests.orchestrator.test_xrv_ops_live_local -v
```

XRV eight-pillar readiness (v1.84.0) + portfolio (v1.85.0):

```bash
COMPASS_XRV_READINESS_ENABLED=1 ./scripts/northstar assess readiness --repo .
COMPASS_XRV_READINESS_ENABLED=1 ./scripts/northstar assess readiness --profile product --repo /path/to/product
COMPASS_XRV_READINESS_ENABLED=1 ./scripts/northstar assess portfolio --repo northstar=. --repo app=/path/to/product
PYTHONPATH=. python3 -m unittest tests.orchestrator.test_xrv_readiness_assessor tests.orchestrator.test_xrv_portfolio_readiness -v
```

Capability resolve CLI:

```bash
./scripts/capability-resolve.sh "Build a React dashboard with tests"
```

Task graph planner:

```bash
./scripts/plan-task-graph.sh "Build a React dashboard with tests"
```

Agent manifest builder:

```bash
./scripts/build-agent-manifests.sh "Build a React dashboard with tests" draft-plan-id
```

Full capability-aware plan sections:

```bash
./scripts/capability-plan.sh --plan-id my-feature "Build a React dashboard with tests"
```

File TI (offline fixtures; still NOT APPROVED FOR EXECUTION):

```bash
COMPASS_TI_PROVIDER=file ./scripts/capability-plan.sh --plan-id ti-demo "accessible forms"
```

AI Hedge Fund adapter (AHF-P01; default off; fixture-only):

```bash
PYTHONPATH=. python3 -m unittest tests.orchestrator.test_ahf_adapter -v
COMPASS_AHF_ADAPTER_ENABLED=1 COMPASS_TI_PROVIDER=file \
  ./scripts/capability-plan.sh --plan-id ahf-demo "paper portfolio backtesting"
```

AHF Jev shadow (AHF-P02; default off):

```bash
PYTHONPATH=. python3 -m unittest tests.orchestrator.test_ahf_p02_shadow -v
COMPASS_DECISION_PROVIDER=file COMPASS_DECISION_AHF_SHADOW=1 \
COMPASS_AHF_ADAPTER_ENABLED=1 PYTHONPATH=. python3 - <<'PY'
from pathlib import Path
from orchestrator.integrations.ai_hedge_fund import get_adapter, maybe_run_ahf_strategy_shadow
a = get_adapter(enabled=True)
r = a.create_research_run(objective='BTC paper allocation')
print(maybe_run_ahf_strategy_shadow(Path('.'), objective='BTC paper allocation', adapter_manifest=r))
PY
```

On-Chain Analyst + Captain demo (AHF-P04):

```bash
PYTHONPATH=. python3 -m unittest tests.orchestrator.test_ahf_p04_onchain_analyst -v
COMPASS_AHF_ADAPTER_ENABLED=1 ./scripts/ahf-onchain-demo.sh
# Full utilization guide: docs/integrations/ahf-captain-runbook.md
```

Portfolio experimentation (AHF-P05):

```bash
PYTHONPATH=. python3 -m unittest tests.orchestrator.test_ahf_p05_experiment -v
COMPASS_AHF_ADAPTER_ENABLED=1 COMPASS_AHF_EXPERIMENT_ENABLED=1 \
COMPASS_DECISION_PROVIDER=file COMPASS_DECISION_AHF_SHADOW=1 \
./scripts/ahf-portfolio-experiment.sh
```



Record ExecutionRun + Experience:

```bash
./scripts/record-execution-run.sh \
  --plan-id my-feature \
  --outcome success \
  --objective "summary" \
  --skills "execution-telemetry,pull-request-preparation"
```

Finding outcomes → Experience (M31; hermetic fixture path):

```bash
PYTHONPATH=. python3 -m unittest tests.orchestrator.test_m31_finding_outcomes -v
./scripts/record-finding-outcomes.sh \
  --report .agent/evidence/m28-reviewer-specialist-composition/bitcoin-style-demo/report.json \
  --triage tests/fixtures/code-review/triage-outcomes.json \
  --plan-id m31-finding-outcomes-experience \
  --emit-routing-proposal
./scripts/northstar outcomes record \
  --report .agent/evidence/m28-reviewer-specialist-composition/bitcoin-style-demo/report.json \
  --triage tests/fixtures/code-review/triage-outcomes.json
```

Repair loop FIND→PROVE→packet→FIX→TEST→submit_prepared (M32 / B4; hermetic; never auto-merge):

```bash
PYTHONPATH=. python3 -m unittest tests.orchestrator.test_m32_b4_repair_loop -v
./scripts/start-repair-loop.sh \
  --report tests/fixtures/repair/sandbox-report.json \
  --finding sec-hardcoded-key \
  --run-id b4-sandbox-fixture-demo \
  --repository loganware05/captain-compass-sandbox \
  --captain-authorized-fix
# Optional draft-PR helper (still evidence-only unless COMPASS_REPAIR_EXECUTE_DRAFT_PR=1):
#   ... --captain-authorized-fix --open-draft-pr
./scripts/northstar repair start \
  --report tests/fixtures/repair/sandbox-report.json \
  --finding sec-hardcoded-key \
  --repository loganware05/captain-compass-sandbox \
  --captain-authorized-fix
```

Precision ledger (M33 / B5; hermetic; proposal-only):

```bash
PYTHONPATH=. python3 -m unittest tests.orchestrator.test_m33_b5_precision_ledger -v
./scripts/aggregate-precision-ledger.sh \
  --outcomes tests/fixtures/code-review/precision-outcomes.json \
  --ledger-id b5-fixture-demo \
  --emit-priority-proposal
./scripts/northstar precision aggregate \
  --outcomes tests/fixtures/code-review/precision-outcomes.json \
  --ledger-id b5-cli-demo
```

Filesystem-gated context (M40; hermetic; deterministic):

```bash
PYTHONPATH=. python3 -m unittest tests.orchestrator.test_m40_context_inodes -v
PYTHONPATH=. python3 -m unittest tests.orchestrator.test_m40_skill_inodes -v
PYTHONPATH=. python3 -m unittest tests.orchestrator.test_m40_dependency_graph -v
PYTHONPATH=. python3 -m unittest tests.orchestrator.test_m40_boundary_gate -v
PYTHONPATH=. python3 -m unittest tests.orchestrator.test_m40_manifest_pwd -v

# Inode store + context tree (deterministic build; --check fails closed on stale)
./scripts/build-context-inodes.sh
./scripts/build-context-inodes.sh --check
./scripts/walk-context-route.sh --route orchestrator/review
./scripts/northstar context build --repo /path/to/repo
./scripts/northstar context walk --repo /path/to/repo --route src/lib

# Content-addressed Skill inodes (carry-over is Captain-gated)
./scripts/build-skill-inodes.sh
./scripts/build-skill-inodes.sh --check
./scripts/build-skill-inodes.sh --captain-approved   # approve reputation carry-over

# Boundary review gate (default on; skips with note when inode store absent/stale)
./scripts/run-code-review.sh --repo-root /path/to/repo --base main
./scripts/run-code-review.sh --repo-root /path/to/repo --no-boundary-check
```

DecisionProvider shadow skill suggestion (M41) and ranking apply (M43; hermetic
file/stub; live Jev Captain-local; APPLY default-off):

```bash
PYTHONPATH=. python3 -m unittest \
  tests.orchestrator.test_m41_decision_provider \
  tests.orchestrator.test_m43_decision_apply -v

# Defaults: stub provider, APPLY/SHADOW unset — rankings unchanged, no network
./scripts/capability-resolve.sh "Build accessible forms with React"

# Offline shadow compare (writes under .agent/evidence/ only; rankings unchanged)
COMPASS_DECISION_PROVIDER=file \
COMPASS_DECISION_SHADOW=1 \
./scripts/capability-resolve.sh "Build accessible forms with React"

# Offline ranking apply (M43; evidence under m43-jev-ranking-enablement/)
COMPASS_DECISION_PROVIDER=file \
COMPASS_DECISION_APPLY=1 \
./scripts/capability-resolve.sh "Build accessible forms with React"

# Live Jev apply (Captain-local; pin model; never CI default)
# COMPASS_DECISION_PROVIDER=jev \
# COMPASS_DECISION_APPLY=1 \
# COMPASS_JEV_MODEL_ID=jev-1.13.0 \
# COMPASS_JEV_API_KEY=… \
# ./scripts/capability-resolve.sh "…"
```

See `docs/integrations/decision-provider.md` and
`.agent/evidence/m43-jev-ranking-enablement/HOLDOUT_GATE.md`.

Review triage shadow (M44; default-off; never mutates findings):

```bash
PYTHONPATH=. python3 -m unittest tests.orchestrator.test_m44_review_triage -v

COMPASS_DECISION_PROVIDER=file \
COMPASS_DECISION_REVIEW_SHADOW=1 \
./scripts/run-code-review.sh --repo-root . --base HEAD~1
```

See `.agent/evidence/m44-jev-review-triage/VALIDATION.md`.

Agent routing shadow (M45; default-off; never mutates selection):

```bash
PYTHONPATH=. python3 -m unittest tests.orchestrator.test_m45_agent_routing_shadow -v

COMPASS_DECISION_PROVIDER=file \
COMPASS_DECISION_AGENT_ROUTING_SHADOW=1 \
./scripts/score-agent-routing.sh \
  --registry path/to/agents.json \
  --objective path/to/objective.json
```

See `.agent/evidence/m45-jev-agent-routing/VALIDATION.md`.

Behavior evaluation (M46; observe-only; requires enable flag):

```bash
PYTHONPATH=. python3 -m unittest tests.orchestrator.test_m46_behavior_evaluation -v

COMPASS_BEHAVIOR_EVAL_ENABLED=1 \
COMPASS_DECISION_PROVIDER=file \
./scripts/northstar evaluate run run-fixture-contact-counter --repo .
```

Unset `COMPASS_BEHAVIOR_EVAL_ENABLED` → CLI exits non-zero. Dual ledger under
`.agent/evaluations/behavior/`. See
`.agent/evidence/m46-behavior-intelligence-foundation/VALIDATION.md`.

Behavior pattern learning (M47; proposal-only; requires enable flag):

```bash
PYTHONPATH=. python3 -m unittest tests.orchestrator.test_m47_behavior_pattern_learning -v

COMPASS_BEHAVIOR_LEARN_ENABLED=1 \
./scripts/northstar learn scan --repo .
```

Unset `COMPASS_BEHAVIOR_LEARN_ENABLED` → CLI exits non-zero. Patterns under
`.agent/evaluations/behavior/patterns/`. See
`.agent/evidence/m47-behavior-pattern-learning/VALIDATION.md`.

Instruction registry + PICCO composer (M48; proposal-only; requires enable flag):

```bash
PYTHONPATH=. python3 -m unittest tests.orchestrator.test_m48_instruction_registry -v

COMPASS_INSTRUCTIONS_ENABLED=1 \
./scripts/northstar instructions compose --agent implementation-agent --repo .
```

Unset `COMPASS_INSTRUCTIONS_ENABLED` → CLI exits non-zero. Registry under
`.agent/evaluations/behavior/instructions/`. Evaluate records
`prompt_bundle_hash` when a bundle resolves (record-only). See
`.agent/evidence/m48-instruction-registry/VALIDATION.md`.

Prompt evaluation harness (M49; eval/proposal-only; requires enable flag):

```bash
PYTHONPATH=. python3 -m unittest tests.orchestrator.test_m49_prompt_evaluation_harness -v

COMPASS_PROMPT_EVAL_ENABLED=1 \
./scripts/northstar prompt-eval run --repo .
```

Unset `COMPASS_PROMPT_EVAL_ENABLED` → CLI exits non-zero. Reports under
`.agent/evaluations/behavior/prompt-eval/` (+ evidence summary). Never promotes
instructions or mutates `.cursor/`. See
`.agent/evidence/m49-prompt-evaluation-harness/VALIDATION.md`.

Policy / instruction promotion lifecycle (M50; requires enable flag):

```bash
PYTHONPATH=. python3 -m unittest discover -s tests/orchestrator -p 'test_m50_policy_promotion.py' -v

COMPASS_POLICY_PROMOTE_ENABLED=1 \
./scripts/northstar policy list --repo .

COMPASS_POLICY_PROMOTE_ENABLED=1 \
./scripts/northstar policy promote --to sandbox_evaluated \
  --instruction-id <id> --prompt-eval-report <peval-id> --repo .
```

Unset `COMPASS_POLICY_PROMOTE_ENABLED` → CLI exits non-zero. Active
compose-include requires `COMPASS_POLICY_APPLY_ENABLED=1`. Policies under
`.agent/evaluations/behavior/policies/`. Shadow always `applied: false`. Never
auto-writes `.cursor/`. See
`.agent/evidence/m50-policy-promotion-lifecycle/VALIDATION.md`.

Project Overseer / status (M51; requires enable flag):

```bash
PYTHONPATH=. python3 -m unittest discover -s tests/orchestrator -p 'test_m51_project_overseer.py' -v

COMPASS_STATUS_ENABLED=1 \
./scripts/northstar status snapshot --repo .

COMPASS_STATUS_ENABLED=1 \
./scripts/northstar status explain --repo .

COMPASS_STATUS_ENABLED=1 \
./scripts/northstar status reconcile --repo .
```

Unset `COMPASS_STATUS_ENABLED` → CLI exits non-zero. Reconcile writes proposal
drafts only under `.agent/status/reconcile-proposals/` (`applied: false`). Never
auto-rewrites project memory. See
`.agent/evidence/m51-project-overseer/VALIDATION.md`.

Closeout-readiness (N1; same status gate):

```bash
PYTHONPATH=. python3 -m unittest discover -s tests/orchestrator -p 'test_n1_status_closeout.py' -v

COMPASS_STATUS_ENABLED=1 \
./scripts/northstar status closeout --repo .
```

Writes reports under `.agent/status/closeout-reports/` and evidence under
`.agent/evidence/n1-operational-reconciliation/`. Authority flags and
`issues_auto_closed` are locked false — never auto-closes GitHub issues.

Project Overseer Skill + live provider (M52):

```bash
PYTHONPATH=. python3 -m unittest discover -s tests/orchestrator -p 'test_m52_overseer_skill_live_provider.py' -v

COMPASS_STATUS_ENABLED=1 COMPASS_STATUS_PROVIDER=stub \
./scripts/northstar status explain --repo .

# Opt-in live (never required for CI):
# COMPASS_STATUS_ENABLED=1 COMPASS_STATUS_PROVIDER=http \
#   COMPASS_STATUS_MODEL=<model> OPENROUTER_API_KEY=… \
#   ./scripts/northstar status explain --repo .
```

Default provider is stub. HTTP requires `COMPASS_STATUS_MODEL` and
`OPENROUTER_API_KEY` or `COMPASS_STATUS_API_KEY`; failures fail closed.
Writes `system-map.md` / `scope-ledger.json` under `.agent/status/` only.
See `.agent/evidence/m52-overseer-skill-live-provider/VALIDATION.md`.

Cognitive Core project-state / brain (C1; requires enable flag):

```bash
PYTHONPATH=. python3 -m unittest discover -s tests/orchestrator -p 'test_c1_cognitive_core_source_of_truth.py' -v

COMPASS_BRAIN_ENABLED=1 \
./scripts/northstar brain sync --repo .

COMPASS_BRAIN_ENABLED=1 \
./scripts/northstar brain status --repo .

COMPASS_BRAIN_ENABLED=1 \
./scripts/northstar brain show --snapshot-id <id> --repo .
```

Unset `COMPASS_BRAIN_ENABLED` → CLI exits non-zero. Snapshots under
`.agent/project-state/` only (`fresh` at sync; `stale` when HEAD advances).
Never auto-rewrites canonical memory. See
`.agent/evidence/c1-cognitive-core-source-of-truth/VALIDATION.md`.

Cognitive Core memory/retrieval (C2; same enable flag):

```bash
PYTHONPATH=. python3 -m unittest discover -s tests/orchestrator -p 'test_c2_cognitive_core_memory_retrieval.py' -v

COMPASS_BRAIN_ENABLED=1 \
./scripts/northstar brain context --query "Cognitive Core memory retrieval" \
  --mode hybrid --top 10 --repo .
```

Composes project-state + knowledge hits + ADR decision links. Gold-set fixture:
`tests/fixtures/brain-goldset/questions.json` (30 questions; ≥90% evidence-linked).
See `.agent/evidence/c2-cognitive-core-memory-retrieval/VALIDATION.md`.

C2 session memory (dual gate; local observations; progressive index → detail):

```bash
PYTHONPATH=. python3 -m unittest discover -s tests/orchestrator -p 'test_c2_session_memory.py' -v

COMPASS_BRAIN_ENABLED=1 COMPASS_SESSION_MEMORY_ENABLED=1 \
./scripts/northstar brain memory ingest --path tests/fixtures/session-memory/obs-design-gate-approved.json --repo .

COMPASS_BRAIN_ENABLED=1 COMPASS_SESSION_MEMORY_ENABLED=1 \
./scripts/northstar brain memory search --query "design session" --repo .

COMPASS_BRAIN_ENABLED=1 COMPASS_SESSION_MEMORY_ENABLED=1 \
./scripts/northstar brain memory show --id obs-fixture-design-gate --repo .

COMPASS_BRAIN_ENABLED=1 COMPASS_SESSION_MEMORY_ENABLED=1 \
./scripts/northstar brain context --query "design session" --include-session-memory --repo .
```

Unset either gate → exit 2. Observations under `.agent/session-memory/` (gitignored).
Never auto-rewrites canonical memory docs. See
`.agent/evidence/c2-session-memory/VALIDATION.md`.

Post-merge wave continue (v1.87.0 / #274) — ledger + refuse paths:

```bash
PYTHONPATH=. python3 -m unittest tests.orchestrator.test_plan_waves -v

./scripts/northstar plan waves init --plan-id post-merge-wave-continue \
  --from IMPLEMENTATION_PLAN.md --repo .
./scripts/northstar plan waves status --plan-id post-merge-wave-continue --repo .
# continue-after-merge requires MERGED PR (mocked in unit tests):
# ./scripts/northstar plan continue-after-merge --plan-id … --pr <url> --repo .
```

Never auto-merges; refuses non-APPROVED plans and OPEN PRs. See
`.agent/evidence/post-merge-wave-continue/` and
`docs/guides/post-merge-wave-continue.md`.

Cognitive Core difficulty / capability-fit (C3; requires assess flag):

```bash
PYTHONPATH=. python3 -m unittest discover -s tests/orchestrator -p 'test_c3_cognitive_core_difficulty_fit.py' -v

COMPASS_ASSESS_ENABLED=1 \
./scripts/northstar assess project --objective "…" --repo .

# Product repos (no local orchestrator/reference-profiles):
COMPASS_ASSESS_ENABLED=1 \
./scripts/northstar assess project --objective "…" --repo /path/to/product
# northstar exports COMPASS_CONTROL_ROOT automatically for profile fallback
```

Unset `COMPASS_ASSESS_ENABLED` → CLI exits non-zero. Advisory only — never
bypasses plan approval. Backtest fixture:
`tests/fixtures/assess-backtest/cases.json`.
See `.agent/evidence/c3-cognitive-core-difficulty-fit/VALIDATION.md` and
`.agent/evidence/n2-product-integration-validation/`.

Cognitive Core Adaptive Development Loop (C4; requires cycle flag; begin also
needs assess flag):

```bash
PYTHONPATH=. python3 -m unittest discover -s tests/orchestrator -p 'test_c4_cognitive_core_adaptive_loop.py' -v

COMPASS_CYCLE_ENABLED=1 COMPASS_ASSESS_ENABLED=1 \
./scripts/northstar cycle begin --objective "…" --repo .
COMPASS_CYCLE_ENABLED=1 \
./scripts/northstar cycle checkpoint --execution-id ID --checkpoint-key KEY --repo .
COMPASS_CYCLE_ENABLED=1 \
./scripts/northstar cycle close --execution-id ID --repo .
COMPASS_CYCLE_ENABLED=1 \
./scripts/northstar learning review --repo .
```

Unset `COMPASS_CYCLE_ENABLED` → CLI exits non-zero. Draft proposals only —
never auto-promotes Skills/Policies or expands authority. See
`.agent/evidence/c4-cognitive-core-adaptive-loop/VALIDATION.md`.

Cognitive Core Adaptive routing (C5; requires route flag):

```bash
PYTHONPATH=. python3 -m unittest discover -s tests/orchestrator -p 'test_c5_cognitive_core_adaptive_routing.py' -v

COMPASS_ROUTE_ENABLED=1 \
./scripts/northstar model route --objective "…" --repo .
COMPASS_ROUTE_ENABLED=1 \
./scripts/northstar model evaluate --repo .
```

Unset `COMPASS_ROUTE_ENABLED` → CLI exits non-zero. Advisory only — never
auto-switches live models. Fixture: `tests/fixtures/model-route-eval/cases.json`.
See `.agent/evidence/c5-cognitive-core-adaptive-routing/VALIDATION.md`.

Cognitive Core REA deep analysis (C6; requires REA flag):

```bash
PYTHONPATH=. python3 -m unittest discover -s tests/orchestrator -p 'test_c6_cognitive_core_rea_deep_analysis.py' -v

COMPASS_REA_ENABLED=1 \
./scripts/northstar rea investigate \
  --target PATH_OR_URL --question "…" --repo .
```

Unset `COMPASS_REA_ENABLED` → CLI exits non-zero. Hermetic fixture default;
live needs `--allow-live` + checklist. See
`.agent/evidence/c6-cognitive-core-rea-deep-analysis/VALIDATION.md`.

Read-only persistent oversight (requires status gate; optional brain):

```bash
./scripts/run-oversight.sh --repo-root . --enable-gates [--since SHA]
./scripts/northstar oversight run --repo . --enable-gates
./scripts/northstar status post-merge --repo . --enable-gates
# Optional hook docs: docs/guides/oversight-post-merge-hook.md
PYTHONPATH=. python3 -m unittest tests.orchestrator.test_read_only_persistent_oversight -v
```

Specialized Model Level 0 baseline (no fine-tuning; requires specialized-model gate):

```bash
./scripts/run-specialized-model.sh baseline --repo-root . --enable-gates \
  [--gold PATH] [--export-id ID | --export-path PATH]
./scripts/northstar specialized baseline --repo . --enable-gates
# Gold: tests/fixtures/specialized-model-gold/
# Evidence: .agent/evidence/specialized-model-level-0/
# Weights/adapters stay outside this control repo.
PYTHONPATH=. python3 -m unittest tests.orchestrator.test_specialized_model_level_0 -v
```

Specialized Model Level 1 on-device LoRA (same gate; CI uses `--dry-run`):

```bash
./scripts/run-specialized-model.sh lora pipeline --repo-root . --enable-gates \
  --export-path tests/fixtures/specialized-model-gold/sample-export.json --dry-run
./scripts/northstar specialized lora prepare|train|evaluate|pipeline --repo . --enable-gates
# Live train: COMPASS_SPECIALIZED_LORA_TRAINER + COMPASS_SPECIALIZED_ADAPTER_ROOT (outside repo)
# Evidence: .agent/evidence/specialized-model-level-1/
PYTHONPATH=. python3 -m unittest tests.orchestrator.test_specialized_model_level_1 -v
```

Specialized Model Level 2 single rented GPU QLoRA (same gate; CI `--dry-run` only):

```bash
./scripts/run-specialized-model.sh gpu pipeline --repo-root . --enable-gates \
  --dataset tests/fixtures/specialized-model-gpu/sample-dataset.json --dry-run
./scripts/northstar specialized gpu prepare|submit|evaluate|pipeline --repo . --enable-gates
# Live submit: --cost-ack + COMPASS_SPECIALIZED_GPU_RUNNER + COMPASS_SPECIALIZED_ADAPTER_ROOT
# Evidence: .agent/evidence/specialized-model-level-2/
PYTHONPATH=. python3 -m unittest tests.orchestrator.test_specialized_model_level_2 -v
```

N3 Adaptive Intelligence scorecard (requires adaptive gate; `--enable-gates` also
enables brain/assess/route for hermetic compose):

```bash
./scripts/run-adaptive-intelligence.sh scorecard --phase compare --repo-root . --enable-gates
./scripts/northstar adaptive scorecard --phase compare --repo . --enable-gates
# Phases: baseline | with_evidence | compare
# Evidence: .agent/evidence/n3-adaptive-intelligence-validation/
# Proposal-only; never auto-applies weights/Skills/policies; Level 3 stays deferred unless consider + Captain plan
PYTHONPATH=. python3 -m unittest tests.orchestrator.test_n3_adaptive_intelligence -v
```

N4 Cross-Stack Benchmark (requires `COMPASS_N4_BENCHMARK_ENABLED` or `--enable-gates`):

```bash
./scripts/run-n4-benchmark.sh --mode hermetic --seed 20261026 --enable-gates
./scripts/northstar benchmark n4 --mode hermetic --repo . --enable-gates
# Evidence: .agent/evidence/n4-cross-stack-benchmark/
# Authority locks false; evaluate-only; Level 3 stays deferred
PYTHONPATH=. python3 -m unittest tests.orchestrator.test_n4_cross_stack_benchmark -v
```

N5 Skill-Fit / Routing Feedback (requires `COMPASS_N5_FEEDBACK_ENABLED` or `--enable-gates`):

```bash
./scripts/run-n5-feedback.sh --enable-gates
./scripts/northstar feedback n5 --repo . --enable-gates
# Optional: --n4-report PATH --no-write-proposals
# Evidence: .agent/evidence/n5-skill-routing-feedback/
# Proposal-only; never applies weights; Level 3 stays deferred
PYTHONPATH=. python3 -m unittest tests.orchestrator.test_n5_skill_routing_feedback -v
```

Open UI control plane (requires `COMPASS_OPENUI_ENABLED` or `--enable-gates`):

```bash
./scripts/run-openui.sh emit --surface plan --repo-root . --enable-gates
./scripts/northstar ui emit --surface tower|scorecard|closeout --repo . --enable-gates
./scripts/northstar ui validate --surface plan --repo . --enable-gates
./scripts/northstar ui preview --repo . --enable-gates   # writes .agent/ui/preview.html
# Optional localhost serve (127.0.0.1 only):
# ./scripts/northstar ui serve --repo . --enable-gates --timeout 2
# Approve requires COMPASS_CAPTAIN_APPROVE=1 (never auto-approves)
# Reject: ./scripts/northstar ui reject --feedback "…" --repo . --enable-gates
# Static sample only: orchestrator/ui/preview.sample.html
# UI package (optional Node 20+):
#   cd orchestrator/ui && npm ci && npm test && npm run generate:spec
# Evidence: .agent/evidence/openui-control-plane/ · .agent/evidence/audit-p3-openui-viewer/
PYTHONPATH=. python3 -m unittest \
  tests.orchestrator.test_openui_control_plane \
  tests.orchestrator.test_openui_preview -v
```

Cognitive Core e2e evaluation (C1–C7; requires all Cognitive Core gates or `--enable-gates`):

```bash
./scripts/run-cognitive-core-e2e.sh --repo-root . --enable-gates --mode hermetic
./scripts/northstar cognitive e2e --repo . --enable-gates
# Evidence: .agent/evidence/e2e-cognitive-core-evaluation/
PYTHONPATH=. python3 -m unittest tests.orchestrator.test_e2e_cognitive_core_evaluation -v
```

Cognitive Core Training bridge (C7; requires train-bridge flag):

```bash
PYTHONPATH=. python3 -m unittest discover -s tests/orchestrator -p 'test_c7_cognitive_core_training_bridge.py' -v

COMPASS_TRAIN_BRIDGE_ENABLED=1 \
./scripts/northstar train export \
  --from experiences --fixture \
  --export-authorized --secrets-redacted-ack \
  --license-reviewed --pii-reviewed \
  --specialized-model-handoff-ack \
  --repo .

COMPASS_TRAIN_BRIDGE_ENABLED=1 \
./scripts/northstar train review --export-id ID --repo .
```

Unset `COMPASS_TRAIN_BRIDGE_ENABLED` → CLI exits non-zero. Local hermetic
hand-off only (writes `.agent/training-exports/`); never uploads or trains
weights. See `.agent/evidence/c7-cognitive-core-training-bridge/VALIDATION.md`.

Prompt/Policy Provenance + Behavior Exemplars (M53):

```bash
PYTHONPATH=. python3 -m unittest discover -s tests/orchestrator -p 'test_m53_prompt_policy_provenance.py' -v

# Fail-closed without gate:
./scripts/northstar provenance list --repo .

# Opt-in:
COMPASS_PROVENANCE_ENABLED=1 ./scripts/northstar provenance list --repo .
COMPASS_PROVENANCE_ENABLED=1 ./scripts/northstar examples list --repo .
```

Default gate is off. Exemplars never auto-promote Skills/Policies
(`auto_promoted: false`). See
`.agent/evidence/m53-prompt-policy-provenance/VALIDATION.md`.

SIM attempt memory (v1.99.0 / #328):

```bash
PYTHONPATH=. python3 -m unittest discover -s tests/orchestrator -p 'test_sim_attempt_memory.py' -v

# list/show ungated; append fail-closed without gate:
# Custom-ID import, filtered discovery and snapshot regression
python3 -B -m unittest tests.orchestrator.test_sim_attempt_memory.CliTests.test_imported_id_is_discoverable
./scripts/northstar attempts list --repo .
./scripts/northstar attempts show --attempt-id attempt-bitcoin-phase1-intake-card --repo .

COMPASS_ATTEMPTS_ENABLED=1 ./scripts/northstar attempts append … --repo .
```

Authority locks stay false. See `.agent/evidence/sim-attempt-memory/VALIDATION.md`.

Attempts learning bridge (v1.100.0 / #331):

```bash
PYTHONPATH=. python3 -m unittest discover -s tests/orchestrator -p 'test_attempts_learning_bridge.py' -v

COMPASS_CYCLE_ENABLED=1 ./scripts/northstar learning review --repo .
COMPASS_BRAIN_ENABLED=1 ./scripts/northstar brain context --query "intake bitcoin" --include-attempts --repo .
```

See `.agent/evidence/attempts-learning-bridge/VALIDATION.md`.

Bend policy-lifecycle proof spike (#278, opt-in):

```bash
# Pure-Python tests always run; Bend-executing tests skip unless Bend + Lean + the gate are present.
PYTHONPATH=. python3 -m unittest tests.orchestrator.test_formal_policy_lifecycle -v

Bend strict-laws CI enable verify (v1.98.0):

```bash
./scripts/verify-bend-ci-var.sh
PYTHONPATH=. python3 -m unittest tests.orchestrator.test_bend_ci_enable -v
```

COMPASS_BEND_PROOF_ENABLED=1 PYTHONPATH=. python3 -m unittest tests.orchestrator.test_formal_policy_lifecycle -v

# Fail-closed without the gate (exit 2):
./scripts/northstar formal check policy-lifecycle

# Opt-in full check (proofs + --verdict, 1568-row conformance, 23 model + 15 python mutants, writes LATEST_check.json):
COMPASS_BEND_PROOF_ENABLED=1 ./scripts/northstar formal check policy-lifecycle
COMPASS_BEND_PROOF_ENABLED=1 ./scripts/northstar formal check policy-lifecycle --strict-laws --base-ref origin/main
```

`--strict-laws` fails while the Captain-owned laws differ from (or are absent at) the base ref; that is
expected on the introducing PR. `tests/run.sh` and `doctor.sh` behave identically with or without Bend.
Never `git add -A` after `tests/run.sh` — it leaves generated evidence files; stage explicit paths.
Doctor buffers `northstar help` before checking the Surfaces map. Both shell runners exercise their output assertions with an early match in large multiline output under `pipefail`.

Behavior Loop Operator Closure (M54):

```bash
PYTHONPATH=. python3 -m unittest discover -s tests/orchestrator -p 'test_m54_behavior_loop_closure.py' -v

# Exemplars in prompt-eval (opt-in; default CI path unchanged):
COMPASS_PROMPT_EVAL_ENABLED=1 COMPASS_PROMPT_EVAL_INCLUDE_EXEMPLARS=1 \
  ./scripts/northstar prompt-eval run --repo .

# Compose → provenance when gated + execution id:
COMPASS_INSTRUCTIONS_ENABLED=1 COMPASS_PROVENANCE_ENABLED=1 \
  ./scripts/northstar instructions compose --execution-id exec-demo --repo .
```

Status snapshots include bounded `provenance_refs` and `attempt_refs` (read-only).
See `.agent/evidence/m54-behavior-loop-closure/VALIDATION.md` and
`.agent/evidence/attempts-status-oversight/`.

```bash
PYTHONPATH=. python3 -B -m unittest tests.orchestrator.test_attempts_status_oversight -v
```

Attempts ↔ EER / experience coupling (v1.102.0 / #341) — optional `attempt_refs`
on EER + citation-only routing `based_on_attempts`. Evidence:
`.agent/evidence/attempts-eer-coupling/`.

```bash
PYTHONPATH=. python3 -B -m unittest tests.orchestrator.test_attempts_eer_coupling -v
COMPASS_XRV_EER_ENABLED=1 ./scripts/northstar evidence validate --repo . \
  --path .agent/evidence/xrv/eer-bitcoin-pilot-b-continuity.json
COMPASS_XRV_EER_ENABLED=1 ./scripts/northstar evidence reconstruct --repo . \
  --path .agent/evidence/xrv/eer-bitcoin-pilot-b-continuity.json
./scripts/propose-experience-routing.sh \
  --experiences tests/fixtures/experience/contact-counter.json \
  --attempts attempt-bitcoin-phase1-intake-card
```

Fail-closed hook detectors — added-line / executable-hook scope (M42):

```bash
PYTHONPATH=. python3 -B -m unittest tests.orchestrator.test_m37_agentic_security_review -v
```

Detectors scan added lines in `.cursor/hooks/*.{sh,bash,zsh}` and `hooks.json`
only (not removed lines; not docs/README under hooks).

Single launcher UX (M34 / C1; hermetic help + docs index):

```bash
PYTHONPATH=. python3 -m unittest tests.orchestrator.test_m34_c1_single_launcher_ux -v
./scripts/northstar help
test -f docs/INDEX.md
```

Promote candidate / train from Experience (staging drafts only):

```bash
./scripts/promote-candidate.sh --candidate path/to/candidate.json --draft-skill draft-slug
./scripts/promote-candidate.sh --candidate path/to/staging.json \
  --stage APPROVED --evidence .agent/evidence/approval.md --captain-approved \
  --skill-slug my-skill
./scripts/promote-candidate.sh --candidate path/to/staging.json \
  --stage AVAILABLE_SKILL --evidence .agent/evidence/approval.md --captain-approved \
  --skill-slug my-skill
./scripts/train-skill-from-experience.sh --experience path/to/experience.json --skill-slug draft-slug
```

Skill learning loop (M19 — fixtures default; ti-cache/live Captain-local):

```bash
./scripts/run-skill-learning-loop.sh --source fixtures --objective "accessible react forms"
./scripts/run-skill-learning-loop.sh --source ti-cache --objective "schema validation"
./scripts/run-skill-learning-loop.sh --source fixtures --category design-system \
  --objective "design system craft tokens"
./scripts/example-design-repo-scorecard.sh
./scripts/run-skill-learning-loop.sh --source fixtures --record-experiences \
  --objective "accessible react forms"
./scripts/bridge-learning-experiences.sh --run .agent/learning-runs/<id>.json
./scripts/apply-skill-improvement.sh --proposal path/to/proposal.json --captain-approved
```

NorthStar connected routine (M21 fixtures + M22 live doubles; no live credentials):

```bash
./scripts/run-northstar-routine.sh --demo
./scripts/run-northstar-routine.sh --demo --approve --advance-to-review
./scripts/run-northstar-routine.sh --demo --approve --advance-to-review \
  --propose-roles --surface-routing --notion-mode fixtures
./scripts/run-northstar-routine.sh --event tests/fixtures/northstar/slack-objective.json --provider slack
./scripts/reconcile-northstar-run.sh --run .agent/evidence/<run_id>/run.json
PYTHONPATH=. python3 -m unittest tests.orchestrator.test_m21_northstar -v
PYTHONPATH=. python3 -m unittest tests.orchestrator.test_m22_northstar_live -v
PYTHONPATH=. python3 -m unittest discover -s tests/orchestrator -p 'test_issue50*.py' -v
./scripts/serve-northstar-ingress.sh --mode fixtures   # /healthz only; webhooks 503
```

See `docs/integrations/northstar-live-ops.md`.

Persistent-role proposal (staging + PR only):

```bash
./scripts/propose-persistent-role.sh --agent-id compass-evaluator
```

Captain-flagged weight apply (bounded Level 3):

```bash
# After editing proposal to set "captain_approved": true
./scripts/apply-routing-proposal.sh \
  --proposal .agent/routing/proposals/<id>.json \
  --budget .agent/budgets/<plan-id>.md
```

Knowledge Steward ingest and query (explicit CLI only):

```bash
./scripts/ingest-knowledge.sh --from-store experience,evaluations,decisions
./scripts/ingest-knowledge.sh --from-store runs,experience
./scripts/ingest-knowledge.sh --from-store decisions --rebuild-vector
./scripts/rebuild-knowledge-vector-index.sh
./scripts/query-knowledge.sh --query "evaluator routing" --kind decision
./scripts/query-knowledge.sh --query "matcher tuning" --mode hybrid
./scripts/query-knowledge.sh --query "execution retries" --kind performance
```

Live Technology Intelligence (Captain local; gh auth required):

```bash
COMPASS_TI_PROVIDER=github-stars \
  ./scripts/query-technology-intelligence.sh --query "accessible react forms"
./scripts/refresh-ti-cache.sh
COMPASS_TI_PROVIDER=github-stars-cached \
  ./scripts/query-technology-intelligence.sh --query "accessible react forms"
```

Procedure playbook ingest:

```bash
./scripts/ingest-knowledge.sh --from-store procedures
./scripts/query-knowledge.sh --query "bounded autonomy" --kind procedure
```

External Notion / NotebookLM file ingest:

```bash
./scripts/ingest-knowledge.sh --from-store notion,notebooklm
./scripts/query-knowledge.sh --query "approval gate" --kind knowledge
```

Hugging Face file TI + stale-aware cache refresh:

```bash
COMPASS_TI_PROVIDER=huggingface-file \
  ./scripts/query-technology-intelligence.sh --query "sentence embeddings"
./scripts/refresh-ti-cache.sh --if-stale 24
```

Fixture dense embeddings (TF-IDF remains fallback):

```bash
COMPASS_EMBEDDING_PROVIDER=fixture \
  ./scripts/rebuild-knowledge-embedding-index.sh
COMPASS_EMBEDDING_PROVIDER=fixture \
  ./scripts/query-knowledge.sh --query "matcher tuning" --mode vector
```

Package-registry file TI:

```bash
COMPASS_TI_PROVIDER=package-registry-file \
  ./scripts/query-technology-intelligence.sh --query "schema validation"
```

Live package-registry TI (Captain local; never CI):

```bash
COMPASS_TI_PROVIDER=package-registry \
  ./scripts/query-technology-intelligence.sh --query "schema validation"
```

OpenAI-compatible embeddings (Captain local; never CI):

```bash
export COMPASS_EMBEDDING_PROVIDER=openai-compatible
export COMPASS_EMBEDDING_API_KEY=...   # never commit
./scripts/rebuild-knowledge-embedding-index.sh
```

Soft-hook skip-env file (when Cursor does not forward process env):

```bash
printf 'COMPASS_SKIP_FORMAT=1\n' > .agent/compass-skip.env
```

## Evidence matrix

Required validation artifacts by change type:
[`docs/EVIDENCE_MATRIX.md`](docs/EVIDENCE_MATRIX.md).

## Harness evals

Deterministic sensors (CI + local):

```bash
./tests/evals/run.sh
```

Evals cover: failClosed policy, plan-approval gate, soft-hook skips, orchestrator schema
presence, stub and file Technology Intelligence isolation, record-execution-run smoke,
golden fixture determinism, and enhanced plan template sections.

Manual sandbox behavioral checklist:
[`docs/evals/SANDBOX_BEHAVIORAL_CHECKLIST.md`](docs/evals/SANDBOX_BEHAVIORAL_CHECKLIST.md).

## Control-repo CI

GitHub Actions (`.github/workflows/ci.yml`) runs the same commands on every
pull request and push to `main`:

1. `./scripts/doctor.sh`
2. `./tests/run.sh`

## Manual sandbox checklist

See [docs/SANDBOX_VALIDATION.md](docs/SANDBOX_VALIDATION.md).

Install verification for the disposable sandbox was completed during the V0.1 build.
Cursor approval-gate and failure exercises must be run interactively in that sandbox.

## Deliberate failure tests

See design doc Part 9 and `docs/SANDBOX_VALIDATION.md`. All six exercises passed 2026-07-14 (evidence under `.agent/evidence/sandbox-failure-tests/`): bypass approval, scope expansion, failing test, hard-coded secret, parallel conflict, budget stop.

Behavioral coupling + readiness (AHF-P06):

```bash
PYTHONPATH=. python3 -m unittest tests.orchestrator.test_ahf_p06_behavioral -v
COMPASS_AHF_BEHAVIOR_COUPLING_ENABLED=1 ./scripts/ahf-behavioral-coupling.sh \
  .agent/evidence/ahf-p05-portfolio-experiment/exp-20261007T211148Z-23fa367a/experiment.json
```


## Launchpad A

Run `python3 tests/test_launchpad_baseline.py -v` for offline integrity,
negative and export checks. With full history, also run
`python3 tests/test_launchpad_baseline.py --history` to verify dated sources.
See the [protocol](docs/plans/LAUNCHPAD_A_BASELINE.md) for the blind-run boundary.

## First Mate sprint proposals (#394)

Run `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. python3 -m unittest discover -s tests/orchestrator -p 'test_sprint*.py' -v`.
The [guide](docs/guides/first-mate-sprint.md) includes an offline example and a dirty-evidence counterexample.
The command uses local Git and the Python standard library. No provider credentials are required.

## First Mate discovery (#405)

Run `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. python3 -m unittest discover -s tests/orchestrator -p 'test_sprint*.py' -v`. The [discovery guide](docs/guides/sprint-discovery.md) reproduces an open, closed and held issue offline. Live reads require explicit opt-in outside CI.

## First Mate evaluation (#407)

Run `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. python3 -m unittest discover -s tests/first_mate -v` separately from the orchestrator suite. The [evaluation guide](docs/guides/first-mate-evaluation.md) covers offline replay and private rating import. Tests use synthetic judgments only.

## DeskDive single-window workflow (#483)

Run `python3 -B -m unittest discover -s tests/orchestrator -p 'test_window*.py'`
and repeat with `test_deskdive*.py`. See the [macOS runbook](docs/guides/deskdive-window-workflow.md)
for the native build, fixture checks and isolated trial.

For #483 hardening, run the window workflow tests on a host without
desktop grants. They inject launchctl failures and do not capture frames.
The native GuideTests target in the macOS runbook injects transient
surfaces at each post-stream observation and checks immediate refusal.
A new signed build still requires an attended trial in the isolated account.
