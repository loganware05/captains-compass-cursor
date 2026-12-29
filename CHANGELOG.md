# Changelog

## 1.103.0 — 2026-12-25

### Planning and execution

- First Mate Competence adds sprint proposals, candidate discovery and an eight-pair evaluation (#395, #406, #408).
- Provider routing gains monitoring, refresh support and the December 2026 lineup (#400, #402, #404, #412, ADR-123–126).
- The kernel enforces K1–K3 plan authority (#410, #414, #416) and supports offline HMAC-SHA256 attestation of K1 approval (#450).
- Persistent Runtime enforces state transitions and adds atomic storage, read-only recovery and dry-run reconciliation (#418, #420).
- Multi-Model Execution adds a registry, dry-run T3 bridge and verifiable dispatch receipts (#428, #434, #443).

### Oversight and calibration

- Captain's Bridge adds snapshots, watch diffs and mission control views (#422, #427, #444). Global Project Manager adds portfolio status (#426).
- Outcome Calibration scores proposals (#436) and adds a dry-run-first ledger writer (#448, #451). The Batch 1–3 ledger leaves unmeasured metrics null (#446).
- The Domain SDK adds domain packs, manifest loading and policy audits (#435, #442).
- `scripts/northstar` unifies read-only and dry-run commands across four batches (#430, #438, #446, #454, ADR-127–130).

### Verification

- Formal Contracts adds exhaustive Python checks and the `bend-formal-verification` Skill, bringing the index to 53 Skills (#452).
- Default CI runs `northstar formal contracts --json` after harness evals (#455).

### Workspace and tooling

- Local workspace layout docs: `docs/ops/WORKSPACE_LAYOUT.md` (#396)
- Experience-routing reputation carry-over (#344 / #345)
- C2 closeout note capture: `northstar brain memory capture` (#377 / #378)
- Offline PR quality report: `northstar review quality` (#379 / #380)
- C2 searchable capture fields for model, issue, and PR (#381 / #382). Auto comparison arm remains unmerged.
- Local T3 usage snapshot: `northstar usage snapshot` (#384 / #385).

## 1.102.0 — 2026-12-02

### Added

- **Attempts ↔ EER / experience coupling** (`attempts-eer-coupling` / #341):
  - Optional bounded `attempt_refs` on Experience Evidence Records (cap 10; `auto_apply` false)
  - Validate / reconstruct surface attempt refs (auditor `attempts` stage)
  - Bitcoin Pilot B EER cites reject SIM attempt without promotion
  - Routing proposals may include citation-only `based_on_attempts` (`--attempts` on propose script; no score impact)
  - ADR-121; never auto-applies

## 1.101.1 — 2026-11-29

- Attempt lists, learning reviews and status snapshots now discover existing imported records with custom IDs (#337). No migration is required.

## 1.101.0 — 2026-11-29

### Added

- **Attempts status/oversight bridge** (`attempts-status-oversight` / #334):
  - Status snapshots include bounded `attempt_refs` (cap 10; read-only)
  - Oversight compose surfaces `attempt_ref_count` on the snapshot step
  - Installer creates `.agent/attempts/.gitkeep` for product layouts
  - ADR-120; never auto-applies

## 1.100.0 — 2026-11-29

### Added

- **Attempts learning bridge** (`attempts-learning-bridge` / #331):
  - C4 `learning review` includes bounded `attempt_refs` + citation kind `attempt`
  - C2 `brain context --include-attempts` (ungated read of `.agent/attempts/`)
  - ADR-119; never auto-applies or promotes rejected attempts

## 1.99.0 — 2026-11-29

### Added

- **SIM attempt memory** (`sim-attempt-memory` / #328):
  - Schema `sim-attempt.schema.json` + store `.agent/attempts/`
  - `northstar attempts append|list|show|compare` (`COMPASS_ATTEMPTS_ENABLED=1` for append)
  - Bitcoin Phase 1 intake-card reject fixture; authority locks const false
  - ADR-118

## 1.98.0 — 2026-11-29

### Added

- **Bend strict-laws CI enablement** (`bend-ci-enable` / #322):
  - Ops guide `docs/ops/bend-strict-laws-ci.md` (set/unset `COMPASS_BEND_STRICT_LAWS_CI`)
  - `./scripts/verify-bend-ci-var.sh` (+ doctor surface)
  - Captain/ops sets the repo var; default CI still SKIPPED when unset

## 1.97.0 — 2026-11-29

### Added

- **XRV live-local ops smoke** (`xrv-ops-live-local` / #316):
  - `northstar evidence live-local` / `run-xrv-live-local.sh` binds EER to authentic tip SHA
  - Doctor + reconstruct evidence; `live_deploy=false` (production refused)
  - Gate: `COMPASS_XRV_EER_ENABLED=1`

## 1.96.0 — 2026-11-26

### Added

- **PrizePicks Slack suggestions orchestration** (`prizepicks-slack-suggestions` / #318):
  - Procedure for T3 daily 17:00 America/Chicago + on-demand PrizePicksBot DM cards
  - Docs: `docs/integrations/prizepicks-slack-suggestions.md` (+ Slack.md cross-link)
  - Product companion: PrizePicksBot #4 (compact card CLI; research-only)

## 1.95.0 — 2026-11-25

### Added

- **B4 supervised FIX→TEST→SUBMIT** (`b4-fix-submit-supervised` / #313):
  - Authorized runs reach `submit_prepared` with hermetic FIX/TEST records
  - Draft-PR helper evidence (`draft-pr-helper.json`); `--open-draft-pr` optional (off by default)
  - Execute gated by `COMPASS_REPAIR_EXECUTE_DRAFT_PR=1`; never auto-merge
  - Unauthorized path cannot request draft PR

## 1.94.0 — 2026-11-23

### Added

- **XRV ops-verified hermetic drill** (`xrv-ops-verified` / #310):
  - EER `ops_verification` contract required when `lifecycle_state=operationally_verified`
  - `reconstruct_cycle` / `northstar evidence reconstruct` for auditor stage walk
  - Hermetic fixture `.agent/evidence/xrv/eer-ops-verified-hermetic.json` (`live_deploy=false`)
  - Live deploy drill deferred (Captain Q2)

## 1.93.0 — 2026-11-23

### Added

- **Bend #278 leftovers** (`bend-278-leftovers` / #278):
  - P4′ `p4_forward_sequences` and P5′ `p5_shadow_before_approval_sequences` (whole-history)
  - Lean pin: `COMPASS_LEAN_VERSION` / `COMPASS_LEAN_SHA256` (fail-closed; rechecked at exec)
  - Opt-in CI job `bend-law-integrity` when `vars.COMPASS_BEND_STRICT_LAWS_CI == '1'`
  - ADR-110 amended; default CI stays green without Bend

## 1.92.0 — 2026-11-22

### Added

- **Specialized real local eval** (`specialized-real-local-eval` / #305):
  - Opt-in local student via `COMPASS_SPECIALIZED_STUDENT` (argv) or
    `COMPASS_SPECIALIZED_STUDENT_URL` (HTTPS)
  - L0 baseline + L1 evaluate record `student_mode` + optional `local_student_*` rates
  - Stub remains CI default; doctor asserts stub without student env
  - Local mode holds when local rate trails retrieval by >0.05

## 1.91.0 — 2026-11-22

### Added

- **Bend ADR-110 go + entry-state law** (`bend-adr-110-go` / #278):
  - ADR-110 **Accepted** as conditional-go (opt-in; no CI wire; no target widen)
  - P12 `p12_entry_candidate` (`M.birth` / `S.entry_ok`) closes Finding 001 formally
  - Python probe is conformance (`outside_model: false`); remaining gaps parked (P4/P5 lift, Lean pin, `--strict-laws` CI)

## 1.90.0 — 2026-11-22

### Added

- **T3 MCP/HTTP live adapter** (`t3-mcp-live-adapter` / #300):
  - Injectable HTTPS JSON client for live `capabilities|start|status|collect|cancel`
  - Dual gates: `COMPASS_T3_EXEC_ENABLED` + `COMPASS_T3_EXEC_LIVE`
  - Live credentials: `COMPASS_T3_API_BASE` (https only) + `COMPASS_T3_AUTH_TOKEN`
  - Hermetic `RecordingTransport` tests; fixture path unchanged
  - Authority locks remain false (no auto-merge / no plan-gate bypass)
  - `UrllibTransport` refuses HTTP redirects so Bearer tokens cannot hop origins

## 1.89.2 — 2026-11-22

### Changed

- **Audit P5 leftover remote closeout** (`audit-p5-leftover-remote-closeout` / #297):
  - Deleted 4 superseded dual-land remotes left after P4 (heads **5 → 1** / `main` only)
  - Cherry evidence under `.agent/evidence/audit-p5-leftover-remote-closeout/`
  - Audit train parked until Captain picks next product plan

## 1.89.1 — 2026-11-22

### Changed

- **Audit P4 remote hygiene** (`audit-p4-remote-hygiene` / #294):
  - Pruned 199 merged remote heads (204 → 5; left 4 unmerged + `main`)
  - Enabled GitHub `delete_branch_on_merge`
  - Archived obsolete `P1_`/`P2_AWAITING_APPROVAL.md` stubs under `docs/plans/archive/`

## 1.89.0 — 2026-11-22

### Added

- **Audit P3 OpenUI local viewer** (`audit-p3-openui-viewer` / #291):
  - `northstar ui preview` writes `.agent/ui/preview.html` from persisted `*.openui`
  - Optional `northstar ui serve` on 127.0.0.1 only (`--timeout` for smoke)
  - Static mock moved to `orchestrator/ui/preview.sample.html` (labeled sample)
  - Hermetic emit→preview tests; doctor asserts preview path

## 1.88.0 — 2026-11-21

### Added

- **Audit P2 Sentry polish & COMPASS profiles v0** (`audit-p2-sentry-profiles` / #288):
  - Live Sentry Issues list queries embed `--window-hours` as `lastSeen:-Nh` (1–8760)
  - Additive `COMPASS_PROFILE=core|integrations` expands unset `COMPASS_*` gates only
    (individual flags win; never enables live dual-gates)
  - `northstar profile list|show|export`; auto-apply when `COMPASS_PROFILE` is set
  - Docs: `docs/integrations/compass-profiles.md`; Sentry window note; handbook + TESTING

## 1.87.2 — 2026-11-21

### Fixed

- **Audit P1 doctor hygiene & UI CI** (`audit-p1-doctor-ui-ci` / #284 / #285):
  - Buffer `northstar help` to a temp file in `doctor.sh` (eliminates SIGPIPE flake under `pipefail`)
  - Discover Skills dynamically from `.cursor/skills/*/SKILL.md` (was missing 9 Skills)
  - Captain-approve skill inode carry-over for `github-integration` + `pull-request-preparation`
  - CI Node 22 job for `orchestrator/ui` typecheck + tests

## 1.87.1 — 2026-11-21

### Fixed

- **Audit P0 governance & hygiene** (`audit-p0-governance-hygiene` / #280 / #281):
  - Finding 001: `ensure_policy_for_instruction()` always starts new policies at `candidate`
    (no elevated instruction `approval_state` bypass of Captain/evidence gates)
  - N3 adaptive scorecard tests persist into temp evidence dirs (tracked `LATEST_*.json` stay clean)
  - Specialized LoRA/GPU dry-run adapters write under `.agent/tmp-specialized-dry-run/` instead of
    mutating committed `tests/fixtures/**/fixture-adapter/train-metrics.json`
  - Broader `.gitignore` for leftover `.agent/tmp-*-tests/` dirs
  - Post-merge memory closeout for #279; #247 closed as shipped; #278 kept open for Bend follow-ups

## 1.87.0 — 2026-11-14

### Added

- **Post-merge wave continue** (`post-merge-wave-continue` / #274):
  - Skill `post-merge-wave-continue` — multi-wave T3 continue vs settle decision tree
  - Wave ledger schema + `northstar plan waves init|status|advance` and
    `northstar plan continue-after-merge` (never auto-merge / forge APPROVED)
  - Rule `01-plan-approval-gate` continue note; handbook + github/PR Skill cross-links
  - Guide `docs/guides/post-merge-wave-continue.md` (schedule_task poll ≥60s)
  - Doctor/installer assertions; ADR-109

## 1.86.0 — 2026-11-12

### Added

- **Superpowers process harvest** (`superpowers-c2-session-memory` / #272):
  - Skills `design-before-plan`, `verification-before-completion`,
    `finishing-a-development-branch`, `subagent-driven-development`
  - Command `/design-feature`; rule 01/03 cross-links
  - ADR-107
- **C2 session memory** (same issue):
  - Dual-gated `northstar brain memory ingest|search|timeline|show`
    (`COMPASS_SESSION_MEMORY_ENABLED`)
  - Optional `brain context --include-session-memory`
  - Schema + hermetic fixtures; secret-pattern reject; ADR-108

### Notes

- XRV Pilot C EER (PrizePicksBot [#3](https://github.com/loganware05/PrizePicksBot/pull/3)
  merged): `.agent/evidence/xrv/eer-prizepicks-pilot-c-baseline.json` at
  `lifecycle_state: merged` (#270) — carried from Unreleased.

## 1.85.0 — 2026-11-11

### Added

- **XRV W3 cross-repo readiness portfolio** (`xrv-portfolio-readiness` / #266):
  - Product vs control readiness profiles; assess works on product repos via
    control-root schema/imports
  - `northstar assess portfolio --repo LABEL=PATH …`
  - Pilot EERs for TrapHouse #37 and Bitcoin #18
  - Doctor wiring; ADR-106

## 1.84.0 — 2026-11-11

### Added

- **XRV W2 eight-pillar readiness assessor** (`xrv-readiness-assessor` / #263):
  - Gated `northstar assess readiness` (`COMPASS_XRV_READINESS_ENABLED`)
  - Hermetic path probes for eight Software Factory pillars + separate
    NorthStar effectiveness signals
  - Scorecard schema with authority locks; missing evidence → unscored
    (never invented)
  - Doctor fail-closed; ADR-105

## 1.83.1 — 2026-11-10

### Added

- **XRV W1 release integrity** (`xrv-release-integrity` / #261):
  - `northstar evidence drift` — VERSION ↔ README consistency check
  - Gated `northstar evidence validate` (`COMPASS_XRV_EER_ENABLED`) for
    Experience Evidence Records
  - Schema `experience-evidence-record.schema.json` + I6 reconstruction fixture
  - Doctor fail-closed for EER gate + drift check
  - Program plan `docs/plans/XRV_CROSS_REPOSITORY_VALIDATION.md`; ADR-104

### Fixed

- README current version drifted at 1.76.0 while `VERSION` was 1.83.0

## 1.83.0 — 2026-11-08

### Added

- **I6 cross-provider validation** (`i6-cross-provider-validation` / #259):
  - Gated `northstar validate integrations` (`COMPASS_I6_VALIDATE_ENABLED`)
  - Hermetic fail-closed + fixture probes for I1–I5
  - Scorecards under `.agent/evidence/i6-cross-provider/` with authority locks
  - Doctor fail-closed; `docs/integrations/i6-cross-provider.md`; ADR-103

## 1.82.0 — 2026-11-08

### Added

- **I5 WorkOS AuthKit identity / RBAC** (`i5-workos-identity` / #257):
  - Gated `northstar identity sync|show|list` (`COMPASS_IDENTITY_ENABLED`;
    alias `COMPASS_WORKOS_ENABLED`; live dual-gate skeleton; **no live API**)
  - Fixture packets under `.agent/identity/workos/` with
    `grants_captain_approval: false` and authority locks
  - Overseer `identity_refs` + `dev-workos-identity`
  - Docs state WorkOS ≠ Captain approval; ADR-102

## 1.81.0 — 2026-11-08

### Added

- **I4 Scrimba Explain** (`i4-scrimba-explain` / #255):
  - Gated `northstar explain create|show|list` (`COMPASS_EXPLAIN_ENABLED`;
    live dual-gate skeleton; **no MCP stream / auto-publish**)
  - Fixture packets under `.agent/explainers/` with authority locks
  - Overseer `explainer_refs` + `dev-scrimba-explainers`
  - Distinct from `status explain`; `docs/integrations/scrimba-explain.md`; ADR-101

## 1.80.0 — 2026-11-08

### Added

- **I3 Apify TI provider** (`i3-apify-ti-provider` / #253):
  - `COMPASS_TI_PROVIDER=apify-file` fixture Actor → `CandidateCapability`
  - Gated `northstar apify search|show|list` (`COMPASS_APIFY_ENABLED`;
    live dual-gate skeleton; **no call-actor**)
  - Research packets under `.agent/research/apify/` with authority locks
  - Overseer `research_refs` + `dev-apify-research`
  - Doctor fail-closed; `docs/integrations/apify.md`; ADR-100

## 1.79.0 — 2026-11-07

### Added

- **I2 T3 Code ExecutionAdapter** (`i2-t3-execution-adapter` / #251):
  - Gated `northstar t3 capabilities|start|status|collect|cancel|list|show`
    (`COMPASS_T3_EXEC_ENABLED`; live dual-gate `COMPASS_T3_EXEC_LIVE`)
  - Fixture-first plan-bound runs under `.agent/executions/t3/` with
    `bypassed_plan_gate: false` and authority locks
  - Overseer `execution_refs` + `dev-t3-executions` drift finding
  - Doctor fail-closed; `docs/integrations/t3-code.md`; ADR-099

## 1.78.0 — 2026-11-07

### Added

- **I1 Sentry incident intelligence** (`i1-sentry-incident-intelligence` / #249):
  - Gated `northstar sentry fetch|show|list` (`COMPASS_SENTRY_INGEST_ENABLED`;
    live dual-gate `COMPASS_SENTRY_LIVE`)
  - Fixture-first packets under `.agent/incidents/sentry/` with authority/write
    locks always false
  - Project Overseer attaches `incident_refs` + `conversation_refs` and records
    active-development / external-evidence findings in system-map
  - Doctor fail-closed; hermetic unit tests; `docs/integrations/sentry.md`
  - I2 T3 remains queued

## 1.77.0 — 2026-11-07

### Added

- **Conversation trajectory ingest** (plan `conversation-trajectory-ingest` / #247):
  - Gated `northstar conversation ingest|show|list` / `run-conversation.sh`
    (`COMPASS_CONVERSATION_INGEST_ENABLED`)
  - Obsidian AI Exporter / ChatGPT markdown parser → schema-validated
    trajectories under `.agent/conversations/`
  - Knowledge Steward `know-conv-*` items + optional exemplar drafts
  - Authority locks always false; doctor fail-closed; hermetic fixture tests
  - Queued next: I1 Sentry, then I2 T3 execution adapter (docs only)

## 1.76.0 — 2026-10-26

### Added

- **N5 Skill-Fit / Routing Feedback** (plan `n5-skill-routing-feedback`):
  - Gated `northstar feedback n5` / `run-n5-feedback.sh`
    (`COMPASS_N5_FEEDBACK_ENABLED` or `--enable-gates`)
  - Ingests N4 hermetic report; emits Skill-fit suggestions + optional
    RoutingProposal (`auto_apply=false`, never applied)
  - Schema `n5-feedback-report` with authority locks including
    `weights_applied=false`
  - Evidence under `.agent/evidence/n5-skill-routing-feedback/`
  - ADR-096; doctor fail-closed; unit tests
  - Level 3 remains **DEFERRED**


## 1.75.0 — 2026-10-26

### Added

- **N4 Cross-Stack Benchmark** (plan `n4-cross-stack-benchmark`):
  - Gated `northstar benchmark n4` / `run-n4-benchmark.sh`
    (`COMPASS_N4_BENCHMARK_ENABLED` or `--enable-gates`)
  - Hermetic 15-task pack (TrapHouse / sandbox-as-Verdant / bitcoin pins)
  - Schema `n4-benchmark-report` with primary efficiency + secondaries;
    authority locks (`auto_applied` / `authority_mutation` /
    `approved_for_execution` / `policy_promoted` false)
  - Seeded baseline vs evidence-informed arms; held-out transfer section
  - Evaluate-only; live implement refused; no silent clones
  - Evidence under `.agent/evidence/n4-cross-stack-benchmark/`
  - ADR-095; doctor fail-closed; unit tests
  - Level 3 remains **DEFERRED**; N5 separate


## 1.74.1 — 2026-10-24

### Fixed

- Open UI Lang validator no longer treats `Word (` inside quoted strings as
  component calls (false fail-closed on titles like "Control Plane (v1.74.0)"
  and summaries containing `steward (`).
- Post-merge closeout for `openui-control-plane` after PR #241.


## 1.74.0 — 2026-10-24

### Added

- **Open UI Control Plane** (plan `openui-control-plane`):
  - Gated `northstar ui emit|validate|approve|reject` / `run-openui.sh`
    (`COMPASS_OPENUI_ENABLED` or `--enable-gates`)
  - `orchestrator/openui` OpenUI Lang emitters for plan, control tower,
    hermetic scorecard, and closeout ledger surfaces
  - `orchestrator/ui` React library (`@openuidev/react-lang` / `@openuidev/lang-core`)
    with Targets A–D widgets + checked-in `openui.spec.json`
  - System prompt template `.cursor/templates/openui-system-prompt.md`
  - Approve requires `COMPASS_CAPTAIN_APPROVE=1`; never auto-approves;
    invalid OpenUI Lang fails closed to markdown/CLI
  - Evidence under `.agent/evidence/openui-control-plane/`
  - ADR-094; doctor fail-closed; unit tests
  - WS0 doc closeout: README version aligned after N3 (#240)

## 1.73.0 — 2026-10-22

### Added

- **N3 Adaptive Intelligence Validation** (plan `n3-adaptive-intelligence-validation`):
  - Gated `northstar adaptive scorecard` / `run-adaptive-intelligence.sh`
    (`COMPASS_ADAPTIVE_INTEL_ENABLED` or `--enable-gates`)
  - Schema `adaptive-intelligence-scorecard` with seven metrics + authority
    locks (`auto_applied` / `authority_mutation` / `approved_for_execution` false)
  - Phases `baseline` / `with_evidence` / `compare`; Experiences inform Skill
    reuse scoring only — never auto-apply weights/policies/Skills
  - Explicit `level3_recommendation` (`defer` | `consider`); hermetic compare
    recommends **defer** (stub_student ≈ retrieval)
  - Evidence under `.agent/evidence/n3-adaptive-intelligence-validation/`
  - ADR-093; doctor fail-closed; unit tests; Level 3 remains **DEFERRED**

## 1.72.0 — 2026-10-22

### Added

- **N2 Product Integration Validation** (plan `n2-product-integration-validation`):
  - End-to-end lifecycle evidence against `captain-compass-sandbox` at control
    **v1.71.1** → product refresh + `CompassStatusBadge` feature
  - `COMPASS_CONTROL_ROOT` fallback so `northstar assess --repo <product>` can
    load reference profiles from the control repo (product Skills still local)
  - Evidence under `.agent/evidence/n2-product-integration-validation/`
  - ADR-092; Level 3 remains **DEFERRED**

## 1.71.1 — 2026-10-22

### Added

- **N1 Operational Reconciliation** (plan `n1-operational-reconciliation`):
  - Closeout ledger under `.agent/evidence/n1-operational-reconciliation/`
  - Read-only `northstar status closeout` / `run-status.sh closeout`
    (`status-closeout-report` schema; authority + `issues_auto_closed` locked false)
  - Operator `docs/INDEX.md` coverage for Cognitive Core, oversight, specialized,
    Behavior Loop, and status closeout
  - Track namespaces (`roadmap/*` vs `cognitive/*` vs `specialized/*` vs
    `consolidation/*`) in INDEX + PROJECT_CONTEXT Terminology
  - Skill count verified at **Forty-seven** Skills (`inodes/` is a content
    store under `.cursor/skills/`, not a Skill)
  - N2/N3 follow-on stubs; Specialized Model Level 3 remains **DEFERRED**
  - ADR-091; doctor + unit tests

## 1.71.0 — 2026-10-21

### Added

- **Specialized Model Level 2 — single rented GPU QLoRA harness**
  (plan `specialized-model-level-2`):
  - Gated `./scripts/run-specialized-model.sh gpu prepare|submit|evaluate|pipeline`
    / `northstar specialized gpu …`
  - Job prepare from Level 1 datasets → `.agent/specialized-gpu-jobs/`
  - Non-dry-run submit requires `--cost-ack`; external
    `COMPASS_SPECIALIZED_GPU_RUNNER` or hermetic `--dry-run`
  - Schemas `specialized-model-gpu-job` + `specialized-model-gpu-run`
    (`weights_committed: false`, `auto_promoted: false`)
  - Doctor fail-closed; unit tests; evidence under
    `.agent/evidence/specialized-model-level-2/`
  - ADR-090; cost attestation + weights-outside-repo notes


## 1.70.0 — 2026-10-21

### Added

- **Specialized Model Level 1 — on-device LoRA harness** (plan `specialized-model-level-1`):
  - Gated `./scripts/run-specialized-model.sh lora prepare|train|evaluate|pipeline`
    / `northstar specialized lora …` (same `COMPASS_SPECIALIZED_MODEL_ENABLED`)
  - Dataset prepare from C7 exports → `.agent/specialized-datasets/` (metadata)
  - External trainer via `COMPASS_SPECIALIZED_LORA_TRAINER` or hermetic `--dry-run`
  - Schemas `specialized-model-dataset` + `specialized-model-lora-run`
    (`weights_committed: false`, `auto_promoted: false`)
  - Doctor fail-closed; unit tests; evidence under
    `.agent/evidence/specialized-model-level-1/`
  - ADR-089; weight/adapter binaries gitignored; stay outside control repo


## 1.69.0 — 2026-10-21

### Added

- **Specialized Model Level 0 — local baseline** (#228):
  - Gated `./scripts/run-specialized-model.sh baseline` /
    `northstar specialized baseline` (`COMPASS_SPECIALIZED_MODEL_ENABLED`)
  - Held-out gold set (`tests/fixtures/specialized-model-gold/`, 24 tasks)
  - Schema `specialized-model-baseline-report` (`weights_trained: false`,
    `auto_uploaded: false`, authority locked)
  - Optional C7 training-export attach; license/redaction/provenance checklist
  - Doctor fail-closed check; unit tests; evidence under
    `.agent/evidence/specialized-model-level-0/`
  - ADR-088; weights/adapters remain outside this control repo


## 1.68.0 — 2026-10-21

### Added

- **Read-only persistent oversight** (#225):
  - Gated `./scripts/run-oversight.sh` / `northstar oversight run` /
    `northstar status post-merge`
  - Composes optional brain sync + Overseer snapshot/compare/reconcile
  - Schema `oversight-run` (authority locked; `proposal_applied: false`)
  - Docs-only optional post-merge hook snippet
  - Doctor fail-closed check; unit tests; evidence under
    `.agent/evidence/read-only-persistent-oversight/`
  - ADR-087


## 1.67.0 — 2026-10-20

### Added

- **E2E Cognitive Core evaluation** (#222):
  - Gated hermetic harness `./scripts/run-cognitive-core-e2e.sh` /
    `northstar cognitive e2e` composing C1–C7
  - Schema `e2e-cognitive-core-report` (authority locked false; `auto_uploaded: false`)
  - Baselines: brain goldset, assess backtest, route eval, cycle/REA/train locks
  - Doctor fail-closed gate check; unit tests; evidence under
    `.agent/evidence/e2e-cognitive-core-evaluation/`
  - ADR-086; aspirational metric thresholds warn-only


### Added

- **M55 Captain Handbook + Skills library fill (A1)** (OVA-71):
  - `docs/guides/captain-handbook.md` — day-to-day Captain operating map
  - `docs/guides/skills-library-fill-a1.md` — A1 selection criteria + fixture/live checklists
  - Starred catalog import + library ranking (`docs/guides/starred-library-ranking.md`,
    `.agent/intelligence/starred-catalog/`)
  - INDEX / README start-here links; Stars guide cross-links
  - Evidence: `.agent/evidence/m55-captain-handbook-skills-a1/`
  - **Wave 1 promoted Skills** (live learn → AVAILABLE):
    - `agent-skills-packaging` ← `anthropics/skills`
    - `goose-agent-orchestration` ← `aaif-goose/goose`
    - `security-audit-procedures` ← `cloudflare/security-audit-skill`

### Fixed

- Live GitHub Stars TI fetch: `gh api user/starred` now uses GET query params
  (was `-f` form POST → 404 / empty cache)

## 1.66.1 — 2026-10-20

### Fixed

- **Post-C7 closeout** (#220): reconcile PROGRESS, IMPLEMENTATION_PLAN, README,
  PROJECT_CONTEXT, and C7 plan docs after #219 merged to `main` @ `dbb3b96`.
  README version → 1.66.1; specialist count → twelve. Notion Cognitive Core
  status updated to C1–C7 shipped; next = E2E eval. Evidence:
  `.agent/evidence/post-c7-closeout-state-reconciliation/`. ADR-085.

## 1.66.0 — 2026-10-19

### Added

- **C7 Cognitive Core — Training bridge** (#217):
  - Gated `northstar train export|review` (`COMPASS_TRAIN_BRIDGE_ENABLED`)
  - Schemas `training-export-manifest` / `training-export-review`
    (authority locked false; `auto_uploaded: false`)
  - Permission checklist + secret redaction; hermetic Experience fixture fallback
  - Local hand-off under `.agent/training-exports/` — never trains weights or uploads
  - ADR-084; evidence `.agent/evidence/c7-cognitive-core-training-bridge/`
  - Completes Cognitive Core C1–C7 track

## 1.65.0 — 2026-10-19

### Added

- **C6 Cognitive Core — REA deep analysis** (#214):
  - Gated `northstar rea investigate` (`COMPASS_REA_ENABLED`)
  - Schema `rea-evidence-packet` with observed/hypothesis claim kinds
  - Hermetic fixture default; live needs `--allow-live` + permission checklist
  - ADR-083; evidence `.agent/evidence/c6-cognitive-core-rea-deep-analysis/`

## 1.64.0 — 2026-10-17

### Added

- **C5 Cognitive Core — Adaptive routing** (#211):
  - Gated `northstar model route|evaluate` (`COMPASS_ROUTE_ENABLED`)
  - Schemas `model-route-proposal` / `model-route-eval-report` (authority locked false;
    `auto_switched: false`)
  - Local/hosted/premium adapter classes mapped to model-profile catalog
  - Hermetic evaluate fixture under `tests/fixtures/model-route-eval/`
  - ADR-082; evidence `.agent/evidence/c5-cognitive-core-adaptive-routing/`

## 1.63.0 — 2026-10-17

### Added

- **C4 Cognitive Core — Adaptive Development Loop** (#208):
  - Gated `northstar cycle begin|checkpoint|close` + `learning review`
    (`COMPASS_CYCLE_ENABLED`; begin also needs `COMPASS_ASSESS_ENABLED`)
  - Schemas `cycle-state` / `learning-review` with authority flags locked false
  - Composes C1 snapshot (optional), C3 assessment, Experience similarity,
    ExecutionRun/Experience closeout, and draft-only Learning Review packets
  - Hermetic lifecycle tests; ADR-081; evidence
    `.agent/evidence/c4-cognitive-core-adaptive-loop/`

## 1.62.0 — 2026-10-17

### Added

- **C3 Cognitive Core — Difficulty and capability fit** (#205):
  - Gated `northstar assess project --objective` (`COMPASS_ASSESS_ENABLED`)
  - Schema `project-difficulty-assessment` with Notion-weighted factors
  - SHA-cited score/band/confidence + recommendations (authority flags locked false)
  - Hermetic backtest fixture under `tests/fixtures/assess-backtest/`
  - ADR-080; evidence `.agent/evidence/c3-cognitive-core-difficulty-fit/`

## 1.61.0 — 2026-10-17

### Added

- **C2 Cognitive Core — Memory and Retrieval** (#203):
  - Gated `northstar brain context --query` (`COMPASS_BRAIN_ENABLED`)
  - Composes C1 project-state freshness/SHA + Knowledge Steward hybrid/keyword/vector search
  - Decision/ADR links from `DECISIONS.md` cited in responses
  - Schema `brain-context-response` (authority flags locked false)
  - Hermetic 30-question gold-set harness (target ≥90% evidence-linked)
  - ADR-079; evidence `.agent/evidence/c2-cognitive-core-memory-retrieval/`

## 1.60.1 — 2026-10-16

### Fixed

- **Hook PEP604** — `from __future__ import annotations` in
  `plan-approval-check.sh` and `protected-branch.sh` so Python &lt;3.10 no longer
  crash-fail-closes Shell/Write/git (#201)

### Changed

- C1 closeout memory reconcile (PROGRESS / README / handbook standing order:
  plan approval includes commit + open PR)

## 1.60.0 — 2026-10-13

### Added

- **C1 Cognitive Core — Source of Truth** (OVA-72 / #200):
  - Gated `northstar brain sync|status|show` (`COMPASS_BRAIN_ENABLED`)
  - Schema `project-state-snapshot`; store under `.agent/project-state/`
  - Freshness contract (`fresh` at sync; `stale` when HEAD advances)
  - Optional Overseer status compose when `COMPASS_STATUS_ENABLED=1`
  - ADR-077; evidence `.agent/evidence/c1-cognitive-core-source-of-truth/`

## 1.59.0 — 2026-10-11

### Added

- **M54 Behavior Loop Operator Closure**:
  - Opt-in `COMPASS_PROMPT_EVAL_INCLUDE_EXEMPLARS` (exemplars → prompt-eval cases)
  - Compose `--execution-id` best-effort provenance emit when gated
  - Status `provenance_refs` on snapshots / compare (read-only)
  - ADR-076; plan `m54-behavior-loop-closure` (OVA-70)

## 1.58.0 — 2026-10-11

### Added

- **M53 Prompt/Policy Provenance + Behavior Exemplars**:
  - Schemas `execution-provenance` + `behavior-exemplar`
  - `northstar provenance` / `northstar examples` behind
    `COMPASS_PROVENANCE_ENABLED` (default off)
  - Best-effort provenance emit from behavior evaluate when gated
  - Exemplar drafts under `.agent/examples/` (`auto_promoted: false`)
  - ADR-075; plan `m53-prompt-policy-provenance` (OVA-69)

## 1.57.0 — 2026-10-11

### Added

- **M52 Project Overseer Skill + opt-in live StatusProvider**:
  - Skill `project-overseer` + agent profile (advisory)
  - `COMPASS_STATUS_PROVIDER=stub|http` (default stub; CI hermetic)
  - OpenRouter-compatible HTTP provider (env secrets; https-only; fail closed)
  - Durable `.agent/status/system-map.md` + `scope-ledger.json`
  - Finding `claim_kind` labels (observed / documented / external / proposed)
  - ADR-074; plan `m52-overseer-skill-live-provider` (OVA-68)

## 1.56.0 — 2026-10-11

### Added

- **M51 Kimi K3 Project Overseer** — read-oriented `northstar status` surface:
  - `orchestrator/status/` (snapshot, explain, compare, drift, reconcile,
    stub provider)
  - Schemas `project-status-snapshot` + `status-reconcile-proposal`
  - Operator surface behind `COMPASS_STATUS_ENABLED` (default off)
  - Reconcile drafts under `.agent/status/reconcile-proposals/` only
    (`applied: false`); never auto-rewrites project memory
  - ADR-073; plan `m51-project-overseer` (OVA-67)

## 1.55.0 — 2026-10-11

### Added

- **M50 Policy / Instruction Promotion Lifecycle** — governed promotion from
  candidate → sandbox_evaluated (M49 gate) → shadowed → Captain-approved →
  active → proven:
  - `orchestrator/behavior/policy/` + schemas (`behavior-policy`,
    `policy-promotion-event`, `shadow-report`)
  - Operator surface `northstar policy …` behind
    `COMPASS_POLICY_PROMOTE_ENABLED` (default off)
  - Active compose-include behind `COMPASS_POLICY_APPLY_ENABLED` (default off)
  - Shadow reports always `applied: false`; materialize proposals never write
    `.cursor/`
  - ADR-072; plan `m50-policy-promotion-lifecycle` (OVA-66)

## 1.54.0 — 2026-10-07

### Added

- **AHF-P06 Behavioral coupling + execution readiness** — ingest AHF-P05
  experiment outcomes into ExecutionRun/Experience, optional M46 evaluate,
  and a hard-gated readiness assessor that **never** recommends
  `approved_for_execution` under the current research-only foundation:
  - `orchestrator/integrations/ai_hedge_fund/behavioral.py`
  - Env gate `COMPASS_AHF_BEHAVIOR_COUPLING_ENABLED` (default off)
  - Demo `scripts/ahf-behavioral-coupling.sh`
  - ADR-071; plan `ahf-p06-behavioral-coupling`

## 1.53.0 — 2026-10-07

### Added

- **AHF-P05 Portfolio Experimentation Program** — multi-arm fixture-backed
  backtest compare (baseline vs on-chain vs Jev+on-chain) with deterministic
  acceptance gate before paper:
  - `orchestrator/integrations/ai_hedge_fund/experiment.py`
  - Arm fixtures `fixtures/experiment_arms.json`
  - Env gate `COMPASS_AHF_EXPERIMENT_ENABLED` (default off)
  - Demo `scripts/ahf-portfolio-experiment.sh`
  - ADR-070; plan `ahf-p05-portfolio-experiment`

## 1.52.0 — 2026-10-05

### Added

- **AHF-P04 On-Chain Analyst + Captain runbook** — deterministic analyst over
  normalized BTC on-chain features with evidence refs; compose with AHF adapter
  + optional Jev shadow:
  - `orchestrator/integrations/ai_hedge_fund/onchain_analyst.py`
  - Demo `scripts/ahf-onchain-demo.sh`
  - Captain guide `docs/integrations/ahf-captain-runbook.md`
  - ADR-069; plan `ahf-p04-onchain-analyst` (OVA-65)


## 1.51.0 — 2026-10-05

### Added

- **AHF-P02 Jev shadow over AHF adapter** — observe-only DecisionProvider
  surfaces for strategy/agent selection and signal triage:
  - Types + Protocol methods `suggest_ahf_strategies` / `triage_ahf_signal`
  - Question packs `ahf_strategy_select_v1`, `ahf_signal_triage_v1`
  - Env gate `COMPASS_DECISION_AHF_SHADOW` (default off); file fixtures in CI
  - `orchestrator/integrations/ai_hedge_fund/shadow.py` evidence writer
  - Live Jev path via existing `COMPASS_DECISION_PROVIDER=jev` + pinned
    `jev-1.13.0` (Captain-local API key)
  - ADR-068; plan `ahf-p02-jev-shadow` (OVA-63)


## 1.50.0 — 2026-10-04

### Added

- **AHF-P01 AI Hedge Fund intake + read-only adapter** — research/paper/backtest
  boundary for pinned `virattt/ai-hedge-fund`:
  - Package `orchestrator/integrations/ai_hedge_fund/` (schemas, policy,
    fixture adapter, evaluators, capabilities.yaml)
  - Env gate `COMPASS_AHF_ADAPTER_ENABLED` (default off); optional
    `COMPASS_AHF_LOCAL_PATH` recorded only (not executed in v1)
  - Hard deny for live/broker/wallet/signing modes
  - TI fixture `stars-ai-hedge-fund.json` (`approved_for_execution: false`)
  - Docs `docs/integrations/ai-hedge-fund.md`; ADR-067; OVA-62 / P-OVA-5


## 1.49.0 — 2026-10-01

### Added

- **M49 Prompt Evaluation Harness (eval/proposal-only)** — hermetic
  baseline-vs-candidate prompt scoring via `northstar prompt-eval`:
  - Requires `COMPASS_PROMPT_EVAL_ENABLED=1` (default off) and explicit CLI
  - Baseline compose forces `include_proposals=false`; candidate includes proposals
  - Deterministic fixture metrics: instruction adherence, schema validity,
    hallucinated repository state, unnecessary scope, verified-review precision,
    evidence completeness, approval-boundary compliance
  - Reports under `.agent/evaluations/behavior/prompt-eval/` + evidence summary
  - ADR-066; plan `m49-prompt-evaluation-harness` (OVA-61)


## 1.48.0 — 2026-10-01

### Added

- **M48 Instruction Registry + Prompt Composer (proposal-only)** — PICCO
  bundles + `northstar instructions`:
  - Requires `COMPASS_INSTRUCTIONS_ENABLED=1` (default off) and explicit CLI
  - Registry under `.agent/evaluations/behavior/instructions/`
  - `draft-from-candidates` from M47 `bcand-*`; compose deterministic
    `prompt_bundle_hash`
  - Evaluate records `prompt_bundle_hash` (record-only; no live prompt injection)
  - ADR-065; plan `m48-instruction-registry` (OVA-60)


## 1.47.0 — 2026-10-01

### Added

- **M47 Behavior Pattern Learning (proposal-only)** — ledger scan → patterns +
  candidate guidance via `northstar learn`:
  - Requires `COMPASS_BEHAVIOR_LEARN_ENABLED=1` (default off) and explicit CLI
  - Groups by signal + agent + skill with `polarity` (praise positive / friction
    negative); `min_occurrence` default 3
  - Persist under `.agent/evaluations/behavior/patterns/` (+ `candidates/`)
  - Candidates always `approved_for_execution: false` / `authority_mutation: false`
  - ADR-064; plan `m47-behavior-pattern-learning` (OVA-59)


## 1.46.0 — 2026-10-01

### Added

- **M46 Behavior Intelligence Foundation (observe-only)** — DecisionProvider
  `evaluate_behavior` + dual ledger + `northstar evaluate`:
  - Requires `COMPASS_BEHAVIOR_EVAL_ENABLED=1` (default off) and explicit CLI
  - Packet normalizer from ExecutionRun; stub/file/jev providers; fail closed
  - Persist under `.agent/evaluations/behavior/` (JSON + `ledger.jsonl`)
  - Distinct from M3 Compass Evaluator; never mutates authority
  - ADR-063; plan `m46-behavior-intelligence-foundation` (OVA-58)


## 1.45.0 — 2026-09-25

### Added

- **M45 Jev agent-routing shadow (default-off)** — DecisionProvider
  `suggest_agents` over hard-filtered eligible agents:
  - `COMPASS_DECISION_AGENT_ROUTING_SHADOW` records semantic task-fit without
    mutating selection or `dispatch_ready`
  - Evidence under `.agent/evidence/m45-jev-agent-routing/`; ADR-062; plan
    `m45-jev-agent-routing` (OVA-57)


## 1.44.0 — 2026-09-24

### Added

- **M44 Jev review triage shadow (default-off)** — DecisionProvider
  `triage_review` on the code-review pipeline:
  - `COMPASS_DECISION_REVIEW_SHADOW` records investigation priority /
    specialist-security-warranted signals without mutating findings
  - Compact change state + `review_triage_v1` questions; evidence under
    `.agent/evidence/m44-jev-review-triage/`
  - Docs: `docs/integrations/decision-provider.md`; ADR-061; plan
    `m44-jev-review-triage` (OVA-56)


## 1.43.0 — 2026-09-24

### Added

- **M43 Jev ranking enablement (default-off)** — opt-in DecisionProvider apply:
  - `COMPASS_DECISION_APPLY` may mutate `recommended_skill_ids` when Noul ≥
    `COMPASS_DECISION_NOUL_MIN` (0.70) and Choice confidence ≥
    `COMPASS_DECISION_CONF_MIN` (0.60); pad from matcher; fail closed otherwise
  - APPLY implies paired evidence under
    `.agent/evidence/m43-jev-ranking-enablement/` (trial); `applied: true` only
    when rankings change
  - Holdout gate doc (5% relative wrong/unnecessary skill-load tolerance)
  - Docs: `docs/integrations/decision-provider.md`; ADR-060; plan
    `m43-jev-ranking-enablement` (OVA-55)

## 1.42.1 — 2026-09-24

### Fixed

- **M42 / M37 specialist FP** — fail-closed hook detectors
  (`sec-hook-checkout-shortcircuit` and siblings) now scan **added lines in
  executable hook scripts / `hooks.json` only**. Removed lines and docs/README
  prose describing legacy short-circuits no longer false-positive (closes M40
  sandbox clean FP).

## 1.42.0 — 2026-09-24

### Added

- **M41 Jev Decision Service (shadow skill suggestion)** — optional
  `DecisionProvider` under `orchestrator/providers/decision/`:
  - Stub (CI default), file fixtures, and optional live Jev adapter
    (`POST /v1/systemone`) with injected HTTP for tests
  - Shadow mode (`COMPASS_DECISION_SHADOW`) compares provider vs matcher
    without mutating `recommended_skill_ids`
  - Evidence only under `.agent/evidence/m41-jev-decision-service/`;
    plans reference path/ID only
  - Pinned live model `jev-1.13.0` (aliases refused)
  - Docs: `docs/integrations/decision-provider.md`; ADR-058

### Fixed

- **WS0 / compiler SKILL_SLUGS drift** — register `code-reviewer` and
  `northstar-connected-routine` (compile warnings cleared; 43 Skills)

## 1.41.0 — 2026-09-18

### Added

- **M40 Filesystem-Gated Context & Dependency Architecture** — OS filesystem
  patterns for the orchestrator (plan `m40-filesystem-gated-context`):
  - Inode metadata store (`.agent/inodes/`): content-addressed structural
    metadata (TS interfaces, Python/TS signatures with param optionality,
    declared `@complexity`); deterministic builds; staleness detection
  - Directory-style context route walker (`.agent/context/<domain>/<module>/`)
    returning inode pointers only; measured 52% payload reduction on the
    fixture corpus
  - Typed `task-graph.json` dependencies: hard links (contract coupling) and
    symlinks (path references), backward compatible with string form
  - `orchestrator/dependency_graph.py`: module link graph from inode imports
    with cross-boundary edge flagging
  - `northstar review` boundary gate: unknown imported symbol, call-arity
    mismatch, and declared-complexity amplification checks against inodes;
    precision 1.0 on fixture + sandbox corpora; skips safely when the store
    is absent/stale
  - Content-addressed Skill inodes (`.cursor/skills/inodes/`): Skill identity
    is content; reputation carry-over on edit requires `--captain-approved`
  - Subagent `pwd`: manifests carry `working_context` (scoped route, inode
    refs, scope allow/deny); disjoint-route isolation invariant eval-checked
  - New Skill `context-inodes` (43 Skills); extended `capability-planning`,
    `code-reviewer`, `skill-lifecycle`
  - CLIs: `build-context-inodes.sh`, `walk-context-route.sh`,
    `build-skill-inodes.sh`, `northstar context build|walk`,
    `run-code-review.sh --boundary-check/--no-boundary-check`
  - Schemas: `context-inode`, `context-route`, `skill-inode`; `task` and
    `agent-manifest` extended
  - doctor: skill-inode freshness (fail closed) + context-store staleness

## 1.40.1 — 2026-09-18

### Fixed

- **M38 residual / opaque shell forge** — `plan-approval-check` now **fail-closes**
  all shell writes to `IMPLEMENTATION_PLAN.md` without `COMPASS_CAPTAIN_APPROVE=1`,
  including opaque redirects (`cat file > IMPLEMENTATION_PLAN.md`) that lack
  promote tokens in the command line (closes ADR-055 residual left by #173)
- Hermetic tests extended in `tests/orchestrator/test_m38_shell_forge_gate.py`
- Bare plan reads (`cat`/`grep`) remain allowed

## 1.40.0 — 2026-09-18

### Added

- **M39 / Live Agentic Security ingest (Phase B)** — opt-in
  `northstar review ingest-agentic-security` normalizes Cursor Security
  Reviewer exports into `.agent/evidence/review/<run-id>/agentic-security/`
- Refuse-closed allowlist (`.agent/review/agentic-security-allowlist.yml`,
  `enabled: false` by default) — same posture as M30
- Hermetic fixture + tests; installer copies allowlist template skip-if-exists
- ADR-056

## 1.39.1 — 2026-09-18

### Fixed

- **M38 / Shell forge gate** — `plan-approval-check` also runs on
  `beforeShellExecution` and denies redirects/`tee`/`cp` that promote
  `IMPLEMENTATION_PLAN.md` Status without `COMPASS_CAPTAIN_APPROVE=1`
- Hermetic tests: `tests/orchestrator/test_m38_shell_forge_gate.py`
- ADR-055; product refresh note under `.agent/evidence/m38-shell-forge-gate/`

## 1.39.0 — 2026-09-17

### Added

- **M37 / Agentic security review integration (Phase A)** — hermetic
  `security-review` specialist emits medium fail-closed-control findings for
  Cursor Agentic Security Review classes from bitcoin-data-collector PR #7:
  plan-approval self-serve, protected-branch checkout short-circuit, push
  refspec gaps, missing `git -C`
- Fixtures: `hook-plan-self-serve.diff`, `hook-protected-branch-bypass.diff`,
  `intent-security-hooks.json`
- Tests: `tests/orchestrator/test_m37_agentic_security_review.py`
- Docs: Code Reviewer + security-review Skill agentic-equivalent section
- ADR-054

### Deferred

- Phase B: live Cursor Security Agent / `/review-security` ingestion (M39)
- ~~Phase C: shell redirect forge gate~~ → **M38 / v1.39.1**

## 1.38.1 — 2026-09-16

### Fixed

- **M36 / Hook security hardening** — close two medium findings from Cursor
  Agentic Security Review on bitcoin-data-collector PR #7:
  - `plan-approval-check`: product edits require a **committed** APPROVED plan
    (table Status + real Approved by / Approval date); writing APPROVED into
    `IMPLEMENTATION_PLAN.md` needs `COMPASS_CAPTAIN_APPROVE=1` (no self-serve)
  - `protected-branch`: deny push refspecs to protected branches, honor
    `git -C`, remove `checkout -b feature/` substring short-circuit
- Hermetic tests: `tests/orchestrator/test_m36_hook_security_hardening.py`
- ADR-053

## 1.38.0 — 2026-09-16

### Added

- **M35 / C2 Product-repo install** — NorthStar install into
  `bitcoin-data-collector` proven locally (no control `scripts/` copy)
- `install.sh` rewrites bare `./scripts/` → `$CONTROL/scripts/` in product
  Skills/agents/commands/integrations after copy
- Product INDEX learn example uses `--repo "$(pwd)"`
- Evidence: `.agent/evidence/c2-product-repo-install/` (scrubbed install log,
  SHA-aligned inventory + patch for Captain push — bot lacks write access)
- ADR-052

### Locks (unchanged)

- Control `scripts/` never copied into product repos
- Product memory docs skip-if-exists
- Linear is flight recorder only
- Skill slug remains `code-reviewer`

## 1.37.0 — 2026-09-16

### Added

- **M34 / C1 Single launcher UX** — unified `northstar` help surface map for
  skills / review / intent / outcomes / repair / precision
- Operator docs index: `docs/INDEX.md` (control) + `templates/docs/INDEX.md` (product)
- Clear control vs product install boundary in `install.sh` help +
  `docs/PRODUCT_ONBOARDING.md`
- Product install skip-if-exists copies product-scoped INDEX + selected
  integration docs (never control `scripts/`)
- Doctor checks for help surfaces + INDEX/onboarding boundary
- Hermetic tests for help, control INDEX link integrity, and install boundary
- ADR-051

### Locks (unchanged)

- Control `scripts/` never copied into product repos (C2 remains separate)
- Linear is flight recorder only
- Skill slug remains `code-reviewer`
- Hermetic CI / no model on default path

## 1.36.0 — 2026-09-15

### Added

- **M33 / B5 Precision ledger** — aggregate Code Reviewer finding outcomes into
  skill/specialist precision dashboards (evidence + Experience)
- Schema `precision-ledger.schema.json` (`northstar.precision_ledger.v1`)
- Module `orchestrator/review/precision.py`
- CLI `scripts/aggregate-precision-ledger.sh` / `northstar precision aggregate`
- Optional proposal-only invocation-priority RoutingProposal
  (`--emit-priority-proposal`, min sample default 5)
- Fixture `tests/fixtures/code-review/precision-outcomes.json`
- Tests: `tests/orchestrator/test_m33_b5_precision_ledger.py`
- Evidence: `.agent/evidence/b5-precision-ledger/` +
  `.agent/evidence/precision/b5-fixture-demo/`
- ADR-050

### Locks (unchanged)

- No silent reputation mutation / no auto-apply priority
- Finding outcomes never originate Captain approval
- Linear is flight recorder only
- Skill slug remains `code-reviewer`
- Hermetic CI / no model on default path

## 1.35.0 — 2026-09-15

### Added

- **M32 / B4 Repair loop** — FIND→PROVE→packet starter for verified Code Reviewer findings
- Module `orchestrator/repair/loop.py` (verified-only, allowlist-gated, never auto-merge)
- Schema `repair-run.schema.json` (`northstar.repair_run.v1`)
- CLI `scripts/start-repair-loop.sh` / `northstar repair start`
- Fixture `tests/fixtures/repair/sandbox-report.json`
- Tests: `tests/orchestrator/test_m32_b4_repair_loop.py`
- Evidence: `.agent/evidence/b4-repair-loop/` + `.agent/evidence/repair/b4-sandbox-fixture-demo/`

### Locks (unchanged)

- Never auto-merge repair PRs
- Unverified/discarded findings refused
- Captain FIX authorization required to prepare submit metadata
- Linear is flight recorder only
- Skill slug remains `code-reviewer`

## 1.34.0 — 2026-09-15

### Added

- **M31 Finding outcomes → Experience → RoutingProposal** — record human
  triage of Code Reviewer findings as durable Experience lessons
- Schema `finding-outcome.schema.json` (`northstar.finding_outcome.v1`)
- Module `orchestrator/review/outcomes.py` (normalize, Experience write,
  optional proposal-only RoutingProposal)
- CLI `scripts/record-finding-outcomes.sh` /
  `northstar outcomes record`
- Fixture `tests/fixtures/code-review/triage-outcomes.json`
- Tests: `tests/orchestrator/test_m31_finding_outcomes.py`
- Evidence: `.agent/evidence/m31-finding-outcomes/`

### Changed

- Doctor checks for outcomes module, schema, and record script
- `code-reviewer` Skill + integration docs describe finding outcomes

### Locks (unchanged)

- Hermetic CI / no model on default path
- RoutingProposal always proposal-only (`auto_apply=false`)
- Outcomes never originate Captain approval
- Linear is flight recorder only — never Captain approval
- Skill slug remains `code-reviewer`
- No FIND→FIX repair loop (B4 deferred)
- No auto-merge / no webhooks

## 1.33.0 — 2026-09-13

### Added

- **M30 Opt-in GitHub draft reviews** — allowlist-gated PENDING draft PR reviews
- Module `orchestrator/review/github_draft.py` (never APPROVE / REQUEST_CHANGES)
- Schema `github-allowlist.schema.json` + template `.agent/review/github-allowlist.yml`
- CLI `--post-github-draft` / `--github-repo` / `--pull-number` (off by default)
- Tests: `tests/orchestrator/test_m30_github_draft.py`
- Evidence: `.agent/evidence/m30-github-draft-reviews/`

### Changed

- Code-review report schema allows `github_review_posted: true` when a draft is posted
- Doctor checks for github draft module, allowlist schema/template
- Installer creates `.agent/review/` and installs allowlist skip-if-exists
- `code-reviewer` Skill + integration docs describe opt-in draft posting

### Locks (unchanged)

- Hermetic CI / no model on default path
- Draft posting off by default; sandbox allowlist first
- Linear is flight recorder only — never Captain approval
- Skill slug remains `code-reviewer`
- No auto-merge / no webhooks

## 1.32.0 — 2026-09-13

### Added

- **M29 Intent packs + installer templates** — normalized review intent so Code
  Reviewer can run without hand-written temporary plans
- Schema `intent-pack.schema.json` (`northstar.intent_pack.v1`) + loader
  `orchestrator/review/intent.py` (`captain_approval` always false)
- CLI `--intent-json`; auto-discover `INTENT_PACK.md` / `.agent/intent/current.json`
- Optional Linear export: `scripts/export-intent-from-linear.sh` /
  `northstar intent export` (fixture-first, never approval)
- Installer template `INTENT_PACK.md` + `.agent/intent/` (skip-if-exists)
- Tests: `tests/orchestrator/test_m29_intent_packs.py`

### Changed

- `templates/docs/IMPLEMENTATION_PLAN.md` includes intent-pack sections
- `code-reviewer` Skill + integration docs describe intent packs
- Doctor checks for intent module, schema, template, and export script

### Locks (unchanged)

- Hermetic CI / no model on default path
- No GitHub review posting (M30 deferred)
- Linear is flight recorder only — never Captain approval
- Skill slug remains `code-reviewer`

## 1.31.0 — 2026-09-13

### Added

- **M28 Code Reviewer specialist composition** — hermetic security / adversarial /
  testing emitters (`orchestrator/review/specialists.py`) compose candidate JSON
  into the existing verify → report gate
- CLI `--candidates-mode specialists|heuristics|specialists+heuristics` (default:
  `specialists`); fixtures via `--candidates` remain the CI golden path
- Tests: `tests/orchestrator/test_m28_specialists.py`

### Changed

- Default code-review candidates source is specialists (M27 heuristics retained as
  escape hatch)
- `code-reviewer` Skill + integration docs describe specialist composition
- Doctor checks for `orchestrator/review/specialists.py`

### Locks (unchanged)

- Hermetic CI / no model on default path
- No GitHub review posting (M30 deferred)
- Skill slug remains `code-reviewer`

## Unreleased

## 1.30.0 — 2026-09-12

### Added

- **M27 NorthStar Code Reviewer MVP** — Detection → Investigation → Verification →
  Review pipeline (`orchestrator/review/`) with hermetic CLI
  (`scripts/run-code-review.sh`, `northstar review`)
- Schema `code-review-report.schema.json`; Skill/agent `code-reviewer`; reference profile
- Evidence-only reports under `.agent/evidence/code-review/<run-id>/` (no GitHub posts)
- Fixtures + tests: `tests/orchestrator/test_m27_code_review.py`
- Docs: `docs/integrations/code-reviewer.md`, design archive
- ADR-044; issue #141; rollback tag `rollback/pre-m27-northstar-code-reviewer`

### Changed

- VERSION `1.30.0`
- Doctor lists `code-reviewer` Skill/agent + review CLI/schema checks

## 1.29.1 — 2026-09-11

### Added

- M25 agent router wakeability gate (`orchestrator/routing/agent_router.py`,
  `northstar.agent_router.v1`) — expired/unreachable pins cannot remain
  dispatch-ready when declared `availability=1.0` (OVA-17 learning / OVA-19)
- CLI: `northstar skills route-agents` → `scripts/score-agent-routing.sh`
- Docs: `docs/integrations/agent-routing-contract.md`
- Tests: `tests/orchestrator/test_m25_agent_router_wakeability.py`
- Doctor check for `score-agent-routing.sh`
- ADR-042; evidence `.agent/evidence/m25-agent-router-wakeability/VALIDATION.md`

### Changed

- VERSION `1.29.1`
- PROGRESS: M25 marked shipped (OVA-19)

## 1.29.0 — 2026-09-11

### Added

- M24 Linear Skills Learning Loop flight recorder (H0–H3 + M0 + minimal sync)
- Topology-free launcher `scripts/northstar` (`skills refresh|learn|promote|sync-ledger`)
- Learning-run `ledger` linkage (`orchestrator/integrations/skills_ledger.py`) +
  `scripts/sync-skill-learning-ledger.sh`
- Docs: `docs/integrations/linear-skills-learning-loop.md`,
  `docs/templates/linear/northstar-skill-learning-run.md`
- ADR-041; tests `tests/orchestrator/test_m24_skills_ledger.py`
- Doctor checks for `northstar` + `sync-skill-learning-ledger.sh` executables
- Closeout evidence `.agent/evidence/m24-linear-skills-ledger/VALIDATION.md`
  (doctor/tests green; Run 001 retain via sandbox PR #46)

### Changed

- VERSION `1.29.0`
- Skills `skill-learning-loop`, `technology-intelligence-live` and guide
  `starred-repos-to-skills` lead with control/sandbox topology (`CONTROL` /
  `SANDBOX`, northstar or `--repo-root`); product checkouts do not contain
  learning CLIs
- Linear adapter allowlist includes project **NorthStar Skills Learning Loop**
- PROGRESS: M24 marked shipped; Run 001 closed retained

## 1.28.0 — 2026-09-10

### Added

- M23 TI scorecard + skill flywheel: `design-system` usefulness category
- Starred-provenance gate for external-repo TI entry (fail closed)
- Metadata-only TI scorecard writers (`security-review` +
  `dependency-supply-chain`) required before any Skill draft
- Script `example-design-repo-scorecard.sh` (categorize → scorecard → draft;
  no auto Skill install)
- ADR-040; tests `tests/orchestrator/test_m23_ti_skill_flywheel.py`
- Budget `.agent/budgets/m23-ti-skill-flywheel.md` + evidence pack

### Changed

- VERSION `1.28.0`
- Skills `skill-learning-loop`, `candidate-promotion` document M23 gates
- `apply-skill-improvement` enforces draft evidence + `--captain-approved`
- Learning loop writes scorecard evidence before drafts/proposals
- Docs: technology-intelligence, SANDBOX_VALIDATION, TESTING, PROGRESS

## 1.27.0 — 2026-09-09

### Added

- M22 NorthStar unattended live ops: injectable `HttpTransport`, sandbox product
  allowlist, stdlib GitHub webhook ingress, live adapter factory
- Scripts `serve-northstar-ingress.sh`; routine flags `--mode`, `--product-repo`
- Docs `docs/integrations/northstar-live-ops.md` + ADR-039
- Tests `tests/orchestrator/test_m22_northstar_live.py` + webhook fixtures

### Changed

- VERSION `1.27.0`
- Adapters report `mode` in healthchecks; live outbound via transport
- Live `--approve` shortcut refused (GitHub plan_digest path only)
- Doctor checks ingress script + ingress module import
- Skill `northstar-connected-routine` documents live mode

## 1.26.0 — 2026-09-08


### Added

- NorthStar ↔ M4 bridge (`orchestrator/integrations/m4_bridge.py`) for persistent-role
  propose-only and routing proposal surfacing after `REVIEW_READY` (#50)
- CLI flags `--propose-roles`, `--surface-routing`, `--notion-mode` on
  `run-northstar-routine.sh` (#50)
- Notion fixture research pack + non-authoritative summary mirror payload (#50)
- ADR-038 (#50)

### Changed

- VERSION `1.26.0`
- Skills `northstar-connected-routine`, `persistent-role-promotion`,
  `bounded-autonomy`, and `notion-integration` cross-link the bridge (#50)
- Docs clarify Notion remains research/summary only; GitHub stays approval truth

## 1.25.0 — 2026-09-08

### Added

- **NorthStar** product identity with branding registry and legacy Captain's Compass aliases (`orchestrator/branding.py`)
- Connected operating routine across Slack, Linear, GitHub, and Cursor (`orchestrator/integrations/`)
- Fixture adapters for all four providers (no live credentials in CI)
- State machine, idempotency store, reconcile helpers, and work-packet dispatch with M21 agent identity enforcement
- Scripts `run-northstar-routine.sh`, `reconcile-northstar-run.sh`
- Skill `northstar-connected-routine`
- Docs `docs/integrations/slack.md` (+ GitHub/Linear NorthStar authority notes)
- ADR-037
- Fixture pack `tests/fixtures/northstar/` + `tests/orchestrator/test_m21_northstar.py`

### Changed

- VERSION `1.25.0` (M21 NorthStar connected operations)
- Doctor skill list includes `northstar-connected-routine`
- Human-facing new output prefers NorthStar; machine IDs (repo slug, Skill paths, env vars) remain stable

## 1.24.0 — 2026-09-03

### Added

- Skill learning loop orchestrator (`run-skill-learning-loop.sh`, `orchestrator/learning/`) (#111)
- Skill `skill-learning-loop` — draft new Skills and propose improvements to similar existing Skills (#111)
- Fixture sandbox candidate harness + evidence templates (#111)
- Behavioral checklist item 9 (skill learning loop) (#111)
- Automated release smoke `skill-learning-loop-fixtures` (#111)
- ADR-035 (#111)
- Experience bridge from learning runs (`bridge-learning-experiences.sh`, `--record-experiences`) (#113)
- Captain-gated Skill improvement apply (`apply-skill-improvement.sh`) (#113)
- ADR-036 (#113)

### Changed

- VERSION `1.24.0` (includes M19 / v1.23.0 scope + M20)
- TI docs: mark M14 batch Stars ML as shipped; document M19/M20 learning loop (#111, #113)
- Skill `technology-intelligence-live` cross-links skill learning loop (#111)
- Skill `skill-lifecycle` cross-links learning-run Experiences (#113)

## 1.22.0 — 2026-09-01

### Added

- Required sandbox release smoke runner (`run-sandbox-release-smokes.sh`) (#106)
- Release closeout smoke validator (`validate-sandbox-release-smokes.sh`) (#106)
- Evidence templates under `.agent/evidence/_templates/sandbox-release-smoke/` (#106)
- Behavioral checklist item 8 (post-foundation M13–M17 fixture smokes) (#106)
- ADR-034 (#106)

### Changed

- VERSION `1.22.0`
- `docs/RELEASE_CHECKLIST.md` step 12 gates closeout on smoke evidence (#106)
- Consolidated pending sandbox validation rows (v1.6.0–v1.21.0) (#106)
- Skill `testing-validation` documents release smoke gate (#106)

## 1.21.0 — 2026-09-01

### Added

- Stage 3 context selection proposals (`propose-context-selection.sh`, `apply-context-selection-proposal.sh`) (#102)
- Decomposition hints on experience routing proposals (bounded matcher-factor deltas) (#102)
- ADR-033 (#102)

### Changed

- VERSION `1.21.0`
- Plan builder reads Captain-approved `.agent/routing/context-selection-active.json` (#102)
- Skills `bounded-autonomy` and `experience-routing` document Stage 3 paths (#102)

## 1.20.0 — 2026-09-01

### Added

- Live Hugging Face Hub TI provider (`COMPASS_TI_PROVIDER=huggingface-hub`) (#98)
- Optional `COMPASS_HF_HUB_TOKEN` for authenticated Hub requests (#98)
- ADR-032 (#98)

### Changed

- VERSION `1.20.0`
- Skill `technology-intelligence-live` documents live Hub path (#98)

## 1.19.0 — 2026-08-31

### Added

- Live Notion MCP knowledge ingest with page allowlist (`ingest-notion-live.sh`) (#94)
- Provenance `export_mode: mcp_live` for MCP-fetched Notion pages (#94)
- ADR-031 (#94)

### Changed

- VERSION `1.19.0`
- Skills `external-knowledge-ingest` and `notion-integration` document live MCP path (#94)

## 1.18.0 — 2026-08-31

### Added

- Batch GitHub Star categorization ML pipeline (`categorize-github-stars.sh`) (#89)
- `COMPASS_TI_PROVIDER=github-stars-categorized` offline TI provider (#89)
- Manual label fixtures for Naive Bayes training (#89)
- ADR-030 (#89)

### Changed

- VERSION `1.18.0`
- Skill `technology-intelligence-live` documents categorized Stars path (#89)

## 1.17.0 — 2026-08-31

### Added

- Hosted pgvector/Neon knowledge vector adapter with namespace isolation (#86)
- `COMPASS_VECTOR_PROVIDER=pgvector|mock` with explicit sync/schema CLIs (#86)
- Skill `hosted-vector-db` (39 Skills) + integration docs (#86)
- ADR-029 — Neon/pgvector over Pinecone on cost at scale (#86)

### Changed

- VERSION `1.17.0`
- Query order: hosted pgvector → file dense → TF-IDF fallback (#86)
- Hosted ranking fail-closes on misconfig/live errors (Bugbot #87) (#86)

## 1.16.0 — 2026-08-24

### Added

- OpenAI-compatible embedding provider (`COMPASS_EMBEDDING_PROVIDER=openai-compatible`,
  `COMPASS_EMBEDDING_*` env) with mocked CI tests (#82)
- Live package-registry TI (`COMPASS_TI_PROVIDER=package-registry`) for npm + PyPI (#82)
- Soft-hook skip-env inheritance via `.agent/compass-skip.env` (#82)
- ADR-028 (#82)

### Changed

- VERSION `1.16.0`
- Skills `embedding-providers` / `package-registry-ti` document live paths (#82)
- Soft-hook README documents compass-skip.env (#82)

## 1.15.0 — 2026-08-24

### Added

- Fixture `EmbeddingProvider` + dense embedding index (`COMPASS_EMBEDDING_PROVIDER=fixture`)
  with TF-IDF always as fallback (#78)
- `rebuild-knowledge-embedding-index.sh` (#78)
- `COMPASS_TI_PROVIDER=package-registry-file` offline npm/PyPI-shaped TI (#78)
- Skills `embedding-providers` + `package-registry-ti` (38 Skills) (#78)
- ADR-027 (#78)

### Changed

- VERSION `1.15.0`
- `knowledge-steward` / `technology-intelligence-live` document embedding + package TI (#78)

## 1.14.0 — 2026-08-24

### Added

- File-export Notion + NotebookLM knowledge ingest (`--from-store notion,notebooklm`) (#74)
- `COMPASS_TI_PROVIDER=huggingface-file` offline HF model-card TI (#74)
- TI cache `fetched_at` + `refresh-ti-cache.sh --if-stale <hours>` (#74)
- Skill `external-knowledge-ingest` (36 Skills) (#74)
- ADR-026 (#74)

### Changed

- VERSION `1.14.0`
- `knowledge-steward` / `technology-intelligence-live` document external ingest + HF file TI (#74)
- Stars cache envelope writes `fetched_at` (keeps `refreshed_at` alias) (#74)

## 1.13.0 — 2026-08-24

### Added

- Candidate promotion stages `APPROVED` → `AVAILABLE_SKILL` → `PROVEN_SKILL`
  with `--captain-approved` gates (#70)
- AVAILABLE_SKILL install proposals under
  `.agent/capabilities/candidates/available-proposals/` (#70)
- PROVEN_SKILL requires ≥2 successful Experiences (#70)
- Plan writer **Artifact Context** section (always rendered; empty when none) (#70)
- Skill `skill-lifecycle` (35 Skills) (#70)
- ADR-025 (#70)

### Changed

- VERSION `1.13.0`
- `promote-candidate.sh` supports post-sandbox stages + `--captain-approved` (#70)
- `candidate-promotion` Skill documents pre-sandbox ceiling; defers to
  `skill-lifecycle` for APPROVED+ (#70)

## 1.12.0 — 2026-08-24

### Added

- Procedure playbook ingest (`--from-store procedures`) → `kind: procedure` (#66)
- Plan writer **Procedure Context** section (always rendered; empty when none) (#66)
- Offline TI cache: `refresh-ti-cache.sh`, `COMPASS_TI_PROVIDER=github-stars-cached` (#66)
- Skill `procedure-playbooks` (34 Skills); extends `knowledge-steward`,
  `technology-intelligence-live` (#66)
- ADR-024 (#66)

### Changed

- VERSION `1.12.0`
- `ingest-knowledge.sh` supports `procedures` store root (staging + approved) (#66)
- `select_ti_provider()` accepts repo root for cached Stars TI (#66)

## 1.11.0 — 2026-08-24

### Added

- Performance knowledge ingest: `ExecutionRun` → `kind: performance` with
  `performance_metrics`; enriched Experience performance items (#62)
- Plan writer **Performance Context** section (always rendered; empty when none) (#62)
- Live TI: `GithubStarsTechnologyIntelligenceProvider` via
  `COMPASS_TI_PROVIDER=github-stars` (starred repos only; gh auth required) (#62)
- `query-technology-intelligence.sh` explicit TI CLI (#62)
- Skill `technology-intelligence-live` (33 Skills); extends `knowledge-steward`,
  `candidate-promotion` (#62)
- ADR-023 (#62)

### Changed

- VERSION `1.11.0`; re-ingest overwrites existing `know-run-*` as `performance` (#62)
- `knowledge-item.schema.json` optional `performance_metrics` object (#62)

## 1.10.0 — 2026-08-24

### Added

- TF-IDF file vector index (`.agent/knowledge/vector-index.json`) and
  `FileVectorIndexAdapter` (#58)
- Hybrid knowledge query: `query-knowledge.sh --mode keyword|vector|hybrid` (#58)
- `rebuild-knowledge-vector-index.sh` and `ingest-knowledge.sh --rebuild-vector` (#58)
- Plan writer **hybrid** Knowledge Context when vector index exists (#58)
- ADR-022 (#58)

### Changed

- VERSION `1.10.0`; extends `knowledge-steward` Skill (no new Skill count)
- CLI query default remains `keyword`; plan writer defaults to hybrid when index present

## 1.9.0 — 2026-08-24

### Added

- Knowledge Steward Skill + CLIs (`ingest-knowledge.sh`, `query-knowledge.sh`,
  `propose-procedure-from-knowledge.sh`); explicit CLI ingest only (#54)
- `orchestrator/knowledge/` — ingest, keyword index, query, procedure promotion
  staging; `VectorIndexAdapter` NoOp stub for M6+ (#54)
- Store layout: `.agent/knowledge/items/`, `index.json`, `ingest-log/` (#54)
- Plan writer **Knowledge Context** section (informational only) (#54)
- ADR heading auto-ingest from `DECISIONS.md` (#54)
- `knowledge-steward` subagent + reference profile (#54)
- ADR-021 (#54)

### Changed

- VERSION `1.9.0`; thirty-two Skills; ten reference agent profiles
- Install seeds `.agent/knowledge/` paths

## 1.8.0 — 2026-08-24

### Added

- Persistent-role promotion Skill + CLI (`propose-persistent-role.sh`); staging drafts
  + Captain PR only (#50)
- Bounded Level 3 autonomy: Captain-flagged routing weight apply (`bounded-autonomy`,
  `apply-routing-proposal.sh`) under autonomy budget + eval gate (#50)
- `orchestrator/matcher/weights.json` with loader; apply audit under
  `.agent/routing/applied/` (#50)
- Assembler preference for Captain-approved proficient / persistent-role agents (#50)
- ADR-020 (#50)

### Changed

- VERSION `1.8.0`; thirty-one Skills
- Install seeds `.agent/routing/applied/`, `.agent/agents/promotions/`
- Routing proposals include `captain_approved: false` by default; apply requires
  explicit Captain flag per proposal

## 1.7.0 — 2026-08-24

### Added

- Captain Compass Evaluator Skill + CLI (`run-evaluation.sh`) + `compass-evaluator` subagent (#45)
- Experience-routing proposals (proposal-only; no live matcher weight mutation) (#45)
- Candidate promotion through `SECURITY_REVIEWED` → `SANDBOX_TESTED` with evidence gates (#45)
- Captain-gated subagent proficiency / classification metadata (`record-agent-proficiency.sh`) (#45)
- Plan section **Experience Signals** (informational; does not alter rankings) (#45)
- ADR-019 (#45)

### Changed

- VERSION `1.7.0`; twenty-nine Skills; nine reference agent profiles
- Install seeds `.agent/evaluations/`, `.agent/routing/proposals/`, `.agent/agents/proficiency/`
- Registry compiler allows Skill and reference-profile ids to share names across kinds

## 1.6.0 — 2026-08-23

### Added

- Execution telemetry: `ExecutionRun` + `Experience` store, `record-execution-run.sh`, Skill `execution-telemetry` (#41)
- File Technology Intelligence provider (`COMPASS_TI_PROVIDER=file`) with redacted Stars-shaped offline fixtures (#41)
- Candidate promotion (`DISCOVERED → ANALYZED`) and Captain-gated Skill sidecar drafts; Skill `candidate-promotion` (#41)
- Skill `experience-skill-training` — import product Experience, draft Skill in control-repo staging (#41)
- ADR-018 — execution telemetry, file TI, Experience dual-path (#41)

### Changed

- VERSION `1.6.0`; twenty-seven Skills; install seeds `.agent/experience/`; close-workstream records telemetry (#41)
- `docs/integrations/technology-intelligence.md` documents file provider and promotion ceiling (#41)

## 1.5.0 — 2026-08-19

### Added

- Capability-aware planning orchestrator (`orchestrator/`) — schemas, registry compiler, intent matcher, task graph, agent manifests, plan writer (#35)
- `capability.yaml` sidecars for all Skills (ADR-017) and eight reference agent profiles (#35)
- `capability-planning` Skill, `scripts/capability-plan.sh`, and `/plan-feature` pipeline integration (#35)
- Enhanced `IMPLEMENTATION_PLAN.md` template sections: capabilities, task graph, agent configuration, TI candidates, approval boundary (#35)
- Technology Intelligence provider stub + `docs/integrations/technology-intelligence.md` (no GitHub Stars coupling) (#35)

### Changed

- VERSION `1.5.0`; doctor expects twenty-four Skills; install seeds `.agent/capabilities/compiled/` and `.agent/plans/`
- Installer copies technology-intelligence integration doc when missing
- ADR-017

## 1.4.0 — 2026-07-30

### Added

- Harness evals (`tests/evals/run.sh`) + sandbox behavioral checklist (`docs/evals/`) (#32)
- `harness-gc` Skill — drift detection across rules/Skills/commands/docs (#32)
- `dependency-supply-chain` Skill — labeled guidance for young/low-provenance packages (#32)
- Session notes: `templates/agent/SESSION_NOTE.md`, installer `.agent/sessions/` (#32)
- `examples/structural-tests/` (dependency-cruiser sample) (#32)
- Soft-hook skips via command-string `COMPASS_SKIP_*=1` or `.agent/COMPASS_SKIP_HOOKS` (#32)

### Changed

- VERSION `1.4.0`; doctor expects twenty Skills; install seeds `.agent/sessions/` (#32)
- ADR-016

## 1.3.0 — 2026-07-30

### Added

- Phase commands: `/plan-feature`, `/implement-approved-plan`, `/validate-change`, `/prepare-pr`, `/close-workstream` (#29)
- Evidence matrix (`docs/EVIDENCE_MATRIX.md`) (#29)
- Multi-runtime agent adapters doc (`docs/integrations/multi-runtime-agents.md`) (#29)
- `CLAUDE.md` template for product repos (#29)

### Changed

- VERSION `1.3.0`; doctor expects eighteen Skills (#29)

## 1.2.0 — 2026-07-30

### Added

- Autonomy budget Skill and ledger templates (#26)
- Fail-closed hooks policy documented; control-repo CI workflow (#26)
- Budget stop report procedure (#26)

### Changed

- VERSION `1.2.0`; doctor validates failClosed split (#26)
- ADR-015

## 1.1.0 — 2026-07-28

### Added

- Micky-inspired Skills: `code-structure-cleanup`, `review-fix-loop`, `source-code-context` (#19)
- Structural test example README (#19)

### Changed

- VERSION `1.1.0`; doctor expects sixteen Skills (#19)

## 1.0.0 — 2026-07-11

### Added

- Stable update/uninstall scripts with product memory preservation (#14)
- Product onboarding guide (#14)
- Release checklist and upgrading docs (#14)

### Changed

- VERSION `1.0.0`; template repository enabled (#14)

## 0.7.0 — 2026-07-11

### Added

- iOS engineering Skill and integration doc (#12)

## 0.6.0 — 2026-07-11

### Added

- Python/ML Skill and Cloud MCP Stage 5 docs (#11)

## 0.5.0 — 2026-07-11

### Added

- Linear and Notion MCP integration Skills (#8)

## 0.4.0 — 2026-07-10

### Added

- Docker/cloud deployment Skill (#6)

## 0.3.1 — 2026-07-10

### Added

- Remaining safety hooks (branch name, formatting, pre-push tests, PR evidence) (#5)

## 0.3.0 — 2026-07-10

### Added

- Node engineering and Postgres/Prisma Skills (#3)

## 0.2.0 — 2026-07-10

### Added

- GitHub integration Skill and Stage 1 live docs (#2)

## 0.1.0 — 2026-07-10

### Added

- Initial Captain's Compass control repository: rules, Skills, subagents, hooks, installer
