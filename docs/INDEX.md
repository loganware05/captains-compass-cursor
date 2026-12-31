# NorthStar docs index

Operator map for the **NorthStar** control repository.
Launcher: `scripts/northstar` (control repo only).

## Start here

| Goal | Doc / command |
|---|---|
| **Captain Handbook (start here)** | [`guides/captain-handbook.md`](guides/captain-handbook.md) |
| Check quota before delegation | [First Mate provider checks](guides/provider-routing.md) |
| Check plan eligibility | [Kernel authority](guides/kernel-plan-authority.md) |
| Inspect execution recovery | [Runtime recovery](guides/runtime-recovery.md) |
| Mission-control snapshot | [Captain's Bridge](guides/captains-bridge.md) |
| Bridge diff & dry-run checklist | [Captain's Bridge Watch](guides/captains-bridge-watch.md) |
| Multi-model dispatch planning | [Execution Registry](guides/multi-model-execution.md) |
| Cross-repo portfolio briefing | [Global Project Manager](guides/global-project-manager.md) |
| T3 execution bridge | [Multi-Model T3 Bridge](guides/multi-model-t3-bridge.md) |
| Outcome calibration ledger | [Outcome Calibration](guides/outcome-calibration.md) |
| Non-engineering domain packs | [Domain SDK](guides/domain-sdk.md) |
| Unified mission-control briefing | [Mission Control](guides/mission-control.md) |
| Content-addressed dispatch receipts | [Execution Receipts](guides/execution-receipts.md) |
| Domain manifest loader & audit | [Domain Manifest](guides/domain-manifest.md) |
| Exhaustive Python formal contracts | [Formal Contracts](guides/formal-contracts.md) |
| Dry-run-first calibration ledger writer | [Calibration Writer](guides/calibration-writer.md) |
| Offline HMAC K1 approval attestation | [Kernel Attestation](guides/kernel-attestation.md) |
| Supervised live dispatch (dual-gated M5) | [Supervised Live Dispatch](guides/m5-supervised-live-dispatch.md) |
| NorthStar 2027 Batch 1 plan | [Batch 1 Implementation Plan](plans/northstar-2027-batch-1/IMPLEMENTATION_PLAN.md) |
| NorthStar 2027 Batch 2 plan | [Batch 2 Implementation Plan](plans/northstar-2027-batch-2/IMPLEMENTATION_PLAN.md) |
| NorthStar 2027 Batch 3 plan | [Batch 3 Implementation Plan](plans/northstar-2027-batch-3/IMPLEMENTATION_PLAN.md) |
| NorthStar 2027 Batch 6 plan | [Batch 6 Implementation Plan](plans/northstar-2027-batch-6/IMPLEMENTATION_PLAN.md) |
| NorthStar 2027 Batch 5 plan | [Batch 5 Implementation Plan](plans/northstar-2027-batch-5/IMPLEMENTATION_PLAN.md) |
| NorthStar 2027 Batch 4 plan | [Batch 4 Implementation Plan](plans/northstar-2027-batch-4/IMPLEMENTATION_PLAN.md) |
| Sandbox `v1.103.0` rollout plan | [Sandbox v1.103.0 Rollout Plan](plans/sandbox-v1-103-0-rollout/IMPLEMENTATION_PLAN.md) |
| M5 supervised live dispatch plan | [M5 Supervised Live Dispatch Plan](plans/m5-supervised-live-dispatch/IMPLEMENTATION_PLAN.md) |
| Review First Mate decisions | [A/B evaluation guide](guides/first-mate-evaluation.md) |
| Discover sprint candidates | [Local and GitHub discovery](guides/sprint-discovery.md) |
| Propose an engineering sprint | [First Mate sprint proposals](guides/first-mate-sprint.md) |
| Install into a product repo | [`PRODUCT_ONBOARDING.md`](PRODUCT_ONBOARDING.md) · `./scripts/install.sh <repo>` |
| Upgrade an existing install | [`UPGRADING.md`](UPGRADING.md) · `./scripts/update.sh <repo>` |
| Sandbox validation | [`SANDBOX_VALIDATION.md`](SANDBOX_VALIDATION.md) |
| Local workspace layout | [`ops/WORKSPACE_LAYOUT.md`](ops/WORKSPACE_LAYOUT.md) |
| Evidence expectations | [`EVIDENCE_MATRIX.md`](EVIDENCE_MATRIX.md) |
| Star → Skill Learning Run | [`guides/starred-repos-to-skills.md`](guides/starred-repos-to-skills.md) |
| A1 Skills library fill | [`guides/skills-library-fill-a1.md`](guides/skills-library-fill-a1.md) |
| Starred catalog ranking | [`guides/starred-library-ranking.md`](guides/starred-library-ranking.md) · `.agent/intelligence/starred-catalog/` |

## Launcher surfaces (`northstar …`)

| Surface | Purpose | Primary docs |
|---|---|---|
| `skills` | TI refresh, learn, promote, ledger sync, agent routing | [`guides/captain-handbook.md`](guides/captain-handbook.md), [`integrations/technology-intelligence.md`](integrations/technology-intelligence.md) |
| `review` | Code review detect→…→verify→report | [`integrations/code-reviewer.md`](integrations/code-reviewer.md) |
| `intent` | Intent pack export (never Captain approval) | [`integrations/code-reviewer.md`](integrations/code-reviewer.md) |
| `outcomes` | Finding triage → Experience (+ proposal-only routing) | [`integrations/code-reviewer.md`](integrations/code-reviewer.md) |
| `repair` | FIND→PROVE→packet (never auto-merge) | [`integrations/code-reviewer.md`](integrations/code-reviewer.md), [`plans/B4_REPAIR_LOOP.md`](plans/B4_REPAIR_LOOP.md) |
| `precision` | Precision ledger / dashboard from outcomes | [`integrations/code-reviewer.md`](integrations/code-reviewer.md), [`plans/B5_PRECISION_LEDGER.md`](plans/B5_PRECISION_LEDGER.md) |
| `context` | Inode store build + context route walking (M40) | [`integrations/context-inodes.md`](integrations/context-inodes.md) |
| `evaluate` / `learn` / `instructions` / `prompt-eval` / `policy` | Behavior Intelligence Loop (M46–M50) | [`plans/M46_BEHAVIOR_INTELLIGENCE_FOUNDATION.md`](plans/M46_BEHAVIOR_INTELLIGENCE_FOUNDATION.md) |
| `status` | Project Overseer snapshot/explain/compare/reconcile/**closeout** | [`plans/M51_PROJECT_OVERSEER.md`](plans/M51_PROJECT_OVERSEER.md), [`plans/N1_OPERATIONAL_RECONCILIATION.md`](plans/N1_OPERATIONAL_RECONCILIATION.md) |
| `provenance` / `examples` | Execution provenance + exemplars (M53) | [`plans/M53_PROMPT_POLICY_PROVENANCE.md`](plans/M53_PROMPT_POLICY_PROVENANCE.md) |
| `attempts` | SIM attempt memory; C4/C2 + status/oversight bridge | [`plans/SIM_ATTEMPT_MEMORY.md`](plans/SIM_ATTEMPT_MEMORY.md), [`plans/ATTEMPTS_LEARNING_BRIDGE.md`](plans/ATTEMPTS_LEARNING_BRIDGE.md), [`plans/ATTEMPTS_STATUS_OVERSIGHT.md`](plans/ATTEMPTS_STATUS_OVERSIGHT.md) |
| `memory-mcp` | Local stdio memory and one-way Obsidian export | [Memory MCP](guides/memory-mcp.md) |
| `models` | List models and compare calibration outcomes | [Model Experiment Registry](guides/model-experiment-registry.md) |
| `briefing` | Review context and import explicit notes | [Captain Briefing](guides/captain-briefing.md) |
| `handoff` | Create and verify packets and check MCP configuration | [Crew Handoff](guides/crew-handoff.md) |
| `deskdive-pilot` | Prepare a checklist and score offline evidence | [DeskDive sandbox pilot](guides/deskdive-sandbox-pilot.md) |
| `deskdive` | Verify artifacts, generate policy and config, run explicit diagnostics | [DeskDive integration](guides/deskdive-integration.md) |
| `deskdive cooperative` | Run the local practice editor | [Cooperative practice](guides/deskdive-cooperative.md) |
| `deskdive cooperative check` | Validate product workflows offline | [Portable starter kit](../examples/cooperative-guidance/README.md) |
| `formal` | Exhaustive Python contracts (`formal contracts`) + opt-in Bend proof spike (#278) | [`guides/formal-contracts.md`](guides/formal-contracts.md), [`integrations/bend-policy-proof.md`](integrations/bend-policy-proof.md) |
| `kernel` | Offline HMAC-SHA256 verification of K1 approval attestations (`--key-env`) | [`guides/kernel-attestation.md`](guides/kernel-attestation.md) |
| `conversation` | ChatGPT / Obsidian trajectory ingest | [`integrations/conversation-ingest.md`](integrations/conversation-ingest.md) |
| `sentry` | Read-only Sentry incident packets (I1) | [`integrations/sentry.md`](integrations/sentry.md) |
| `profile` | Additive `COMPASS_PROFILE=core\|integrations` expand (v0) | [`integrations/compass-profiles.md`](integrations/compass-profiles.md) |
| `t3` | T3 Code ExecutionAdapter (I2) | [`integrations/t3-code.md`](integrations/t3-code.md) |
| `usage` | Local T3 usage snapshot; never invents figures | [`plans/T3_USAGE_SNAPSHOT.md`](plans/T3_USAGE_SNAPSHOT.md) |
| `apify` | Apify research / TI (I3) | [`integrations/apify.md`](integrations/apify.md) |
| `explain` | Scrimba Explain packets (I4; ≠ status explain) | [`integrations/scrimba-explain.md`](integrations/scrimba-explain.md) |
| `identity` | WorkOS AuthKit identity/RBAC (I5; ≠ Captain approval) | [`integrations/workos.md`](integrations/workos.md) |
| `validate` | I6 cross-provider validation (I1–I5 hermetic) | [`integrations/i6-cross-provider.md`](integrations/i6-cross-provider.md) |
| `evidence` | XRV Experience Evidence Record validate + release drift | [`plans/XRV_CROSS_REPOSITORY_VALIDATION.md`](plans/XRV_CROSS_REPOSITORY_VALIDATION.md) |
| `plan` | Multi-wave ledger + continue-after-merge | [`guides/post-merge-wave-continue.md`](guides/post-merge-wave-continue.md) |
| `assess readiness` | XRV eight-pillar readiness vs NorthStar effectiveness | [`plans/XRV_W2_READINESS_ASSESSOR.md`](plans/XRV_W2_READINESS_ASSESSOR.md) |
| `assess portfolio` | Multi-repo XRV readiness portfolio | [`plans/XRV_W3_PORTFOLIO_READINESS.md`](plans/XRV_W3_PORTFOLIO_READINESS.md) |
| XRV Pilot C | PrizePicksBot onboard/baseline (product) | [`plans/XRV_PILOT_C_PRIZEPICKS_BASELINE.md`](plans/XRV_PILOT_C_PRIZEPICKS_BASELINE.md) |
| `brain` / `assess` / `cycle` / `learning` / `model` / `rea` / `train` | Cognitive Core C1–C7 | [`plans/C1_COGNITIVE_CORE_SOURCE_OF_TRUTH.md`](plans/C1_COGNITIVE_CORE_SOURCE_OF_TRUTH.md) |
| `cognitive` | Hermetic C1–C7 e2e evaluation | [`plans/E2E_COGNITIVE_CORE_EVALUATION.md`](plans/E2E_COGNITIVE_CORE_EVALUATION.md) |
| `oversight` | Read-only persistent oversight compose | [`plans/READ_ONLY_PERSISTENT_OVERSIGHT.md`](plans/READ_ONLY_PERSISTENT_OVERSIGHT.md) |
| `specialized` | Specialized Model Level 0–2 (baseline / LoRA / GPU) | [`plans/SPECIALIZED_MODEL_LEVEL_0.md`](plans/SPECIALIZED_MODEL_LEVEL_0.md) |
| `adaptive` | N3 Adaptive Intelligence scorecard (proposal-only) | [`plans/N3_ADAPTIVE_INTELLIGENCE_VALIDATION.md`](plans/N3_ADAPTIVE_INTELLIGENCE_VALIDATION.md) |
| `benchmark` | N4 cross-stack baseline vs evidence-informed scorecard | [`plans/N4_CROSS_STACK_BENCHMARK.md`](plans/N4_CROSS_STACK_BENCHMARK.md) |
| `feedback` | N5 Skill-fit / routing proposals from N4 deltas (proposal-only) | [`plans/N5_SKILL_ROUTING_FEEDBACK.md`](plans/N5_SKILL_ROUTING_FEEDBACK.md) |
| `ui` | Open UI emitters + local preview/serve + gated approve/reject | [`plans/OPENUI_CONTROL_PLANE.md`](plans/OPENUI_CONTROL_PLANE.md), [`plans/AUDIT_P3_OPENUI_VIEWER.md`](plans/AUDIT_P3_OPENUI_VIEWER.md) |

```bash
# From the control repo
./scripts/northstar help
./scripts/northstar review --repo /path/to/product
./scripts/northstar status closeout --repo .
./scripts/northstar ui emit --surface plan --repo . --enable-gates
./scripts/northstar skills learn --repo /path/to/sandbox --objective "…"
```

## Control vs product

| Lives in | What |
|---|---|
| **Control** (`captains-compass-cursor`) | `scripts/northstar`, orchestrator, doctor, Learning Loop + repair/precision CLIs |
| **Product** (after `install.sh`) | `.cursor/` Skills/rules/agents, memory docs, `.agent/` layout, product-scoped `docs/INDEX.md` from `templates/docs/INDEX.md` — **not** control `scripts/` |

Full product-repo install polish for a specific app (e.g. `bitcoin-data-collector`) is track **`roadmap/C2`** (issue #164 / N2 follow-on) — separate Captain plan. Do not confuse with Cognitive Core **`cognitive/C2`** (memory retrieval).

## Roadmap tracks (namespaces)

Use a track prefix in prose and plan IDs when referring to milestones:

| Track | Example | Meaning |
|---|---|---|
| `roadmap/*` | `roadmap/C2` product-repo install | Historical Captain continuation / product install ladder |
| `cognitive/*` | `cognitive/C2` memory retrieval | Cognitive Core C1–C7 |
| `specialized/*` | `specialized/L3` | Specialized Model Levels 0–3 |
| `consolidation/*` | `consolidation/N1` | N1–N3 closeout / validation track |
| `xrv/*` | `xrv-release-integrity` | Cross-Repository Validation program |

- Continuation roadmap: [`plans/NORTHSTAR_CAPTAIN_CONTINUATION_ROADMAP.md`](plans/NORTHSTAR_CAPTAIN_CONTINUATION_ROADMAP.md)
- Consolidation: [`plans/N1_OPERATIONAL_RECONCILIATION.md`](plans/N1_OPERATIONAL_RECONCILIATION.md) → [`plans/N2_PRODUCT_INTEGRATION_VALIDATION.md`](plans/N2_PRODUCT_INTEGRATION_VALIDATION.md) → [`plans/N3_ADAPTIVE_INTELLIGENCE_VALIDATION.md`](plans/N3_ADAPTIVE_INTELLIGENCE_VALIDATION.md) (**complete**)
- Specialized Model Level 3 remains **DEFERRED**: [`plans/SPECIALIZED_MODEL_LEVEL_3.md`](plans/SPECIALIZED_MODEL_LEVEL_3.md)

## Integrations (selected)

- [`integrations/code-reviewer.md`](integrations/code-reviewer.md)
- [`integrations/compass-profiles.md`](integrations/compass-profiles.md)
- [`integrations/linear-skills-learning-loop.md`](integrations/linear-skills-learning-loop.md)
- [`integrations/linear.md`](integrations/linear.md)
- [`integrations/github.md`](integrations/github.md)
- [`integrations/agent-routing-contract.md`](integrations/agent-routing-contract.md)
- [`integrations/decision-provider.md`](integrations/decision-provider.md)
- [`integrations/northstar-live-ops.md`](integrations/northstar-live-ops.md)
- [`integrations/sentry.md`](integrations/sentry.md)
