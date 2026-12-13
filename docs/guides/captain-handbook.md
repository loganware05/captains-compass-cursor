# Captain Handbook — Using NorthStar

One-page operating guide for the human Captain. Use this after **v1.59.0**.
Deep dives live in linked docs; this handbook is the map.

## What NorthStar is

NorthStar (control repo: `captains-compass-cursor`) is an **approval-gated Cursor
workflow**. It owns rules, Skills, hooks, docs templates, and operator CLIs.
Product application code lives in other repos; those repos receive Skills via
`install.sh` / `update.sh`.

You are the **Captain**. Agents are the **First Mate** and specialists. Nothing
that mutates Skills, Policies, or authority proceeds without your explicit gate.

## Topology (required)

```text
CONTROL  = /path/to/captains-compass-cursor     # scripts/northstar, doctor, learning CLIs
SANDBOX  = /path/to/captain-compass-sandbox     # disposable product for learn/promote
PRODUCT  = /path/to/<your-app>                  # real work after install/update
```

| Lives in | What |
|---|---|
| **Control** | `scripts/northstar`, orchestrator, doctor, Learning Loop, review/repair CLIs |
| **Sandbox / product** | `.cursor/` Skills/rules/agents, memory docs, `.agent/` — **not** control `scripts/` |

Always run learning and TI from **control**, pointing `--repo` at sandbox/product:

```bash
CONTROL=/path/to/captains-compass-cursor
SANDBOX=/path/to/captain-compass-sandbox

"$CONTROL/scripts/doctor.sh"
"$CONTROL/scripts/northstar" help
"$CONTROL/scripts/northstar" skills learn --repo "$SANDBOX" --objective "…"
```

## Day-to-day surfaces

Launcher: `"$CONTROL/scripts/northstar" <surface> …`

| Surface | When to use | Gate |
|---|---|---|
| `skills` | Star → TI → draft Skill → promote proposal | Captain PR to `.cursor/skills/`; `--captain-approved` for late stages |
| `review` | Detect→investigate→verify→report on a product PR/checkout | Evidence-only by default |
| `evaluate` / `learn` / `instructions` / `prompt-eval` / `policy` | Behavior Loop (observe → pattern → compose → eval → promote policy) | Each needs `COMPASS_*_ENABLED=1`; never auto-promotes Skills |
| `status` | Project Overseer snapshot / explain / reconcile | `COMPASS_STATUS_ENABLED=1`; proposal-only reconcile |
| `oversight` / `status post-merge` | Read-only persistent oversight compose | `COMPASS_STATUS_ENABLED=1`; optional brain; never auto-applies |
| `specialized` | Specialized Model L0/L1/L2 + optional local student | `COMPASS_SPECIALIZED_MODEL_ENABLED=1`; `COMPASS_SPECIALIZED_STUDENT` / `_URL` opt-in; weights outside repo; GPU non-dry-run needs `--cost-ack` |
| `brain` | Cognitive Core project-state + memory/retrieval + optional session memory | `COMPASS_BRAIN_ENABLED=1`; C1 snapshots under `.agent/project-state/`; C2 `brain context --query`; session memory also needs `COMPASS_SESSION_MEMORY_ENABLED=1` (`brain memory …`, `--include-session-memory`) |
| `assess` | Cognitive Core difficulty / capability-fit | `COMPASS_ASSESS_ENABLED=1`; advisory score/band only — never bypasses approval |
| `cycle` / `learning` | Cognitive Core Adaptive Development Loop (begin→checkpoint→close + Learning Review) | `COMPASS_CYCLE_ENABLED=1`; begin also needs assess flag; draft proposals only — never auto-promote |
| `model` | Cognitive Core Adaptive routing (`route` / `evaluate`) | `COMPASS_ROUTE_ENABLED=1`; advisory local/hosted/premium — never auto-switch live models |
| `rea` | Cognitive Core REA deep analysis (`investigate`) | `COMPASS_REA_ENABLED=1`; hermetic fixture default; live needs checklist + `--allow-live` |
| `train` | Cognitive Core Training bridge (`export` / `review`) | `COMPASS_TRAIN_BRIDGE_ENABLED=1`; local hand-off only — never auto-uploads or changes weights |
| `provenance` / `examples` | Explain run-to-run prompt/policy lineage; curate exemplars | `COMPASS_PROVENANCE_ENABLED=1`; `auto_promoted: false` |
| `attempts` | SIM-style attempt memory (rationale → prediction → outcome) | Append: `COMPASS_ATTEMPTS_ENABLED=1`; list/show/compare ungated; `auto_apply: false` |
| `learning review` + attempts | C4 review surfaces bounded `attempt_refs` | `COMPASS_CYCLE_ENABLED=1`; read-only |
| `brain context --include-attempts` | C2 cites matching attempt records | `COMPASS_BRAIN_ENABLED=1`; ungated attempt read |
| `status` / `oversight` + attempts | Overseer snapshots + oversight compose cite `attempt_refs` | `COMPASS_STATUS_ENABLED=1`; read-only; install lays out `.agent/attempts/` |
| `conversation` | Ingest ChatGPT / Obsidian AI Exporter trajectories | `COMPASS_CONVERSATION_INGEST_ENABLED=1`; external evidence only |
| `sentry` | Read-only Sentry incident evidence packets | `COMPASS_SENTRY_INGEST_ENABLED=1`; live needs `COMPASS_SENTRY_LIVE=1`; `--window-hours` → `lastSeen:-Nh` |
| `profile` | Additive gate bundles (`core` / `integrations`) | `COMPASS_PROFILE=…`; individual flags win; never enables live dual-gates |
| `ui` | Open UI emitters + local preview/serve | `COMPASS_OPENUI_ENABLED=1`; `ui preview` → `.agent/ui/preview.html`; serve localhost-only; approve needs `COMPASS_CAPTAIN_APPROVE=1` |
| `t3` | T3 Code ExecutionAdapter (plan-bound) | `COMPASS_T3_EXEC_ENABLED=1`; never bypasses plan gate |
| `apify` | Apify research / TI (fixture-first) | `COMPASS_APIFY_ENABLED=1`; never auto-runs Actors |
| `explain` | Scrimba Explain packets (≠ status explain) | `COMPASS_EXPLAIN_ENABLED=1`; never auto-publishes |
| `identity` | WorkOS AuthKit identity/RBAC evidence | `COMPASS_IDENTITY_ENABLED=1`; never grants Captain approval |
| `validate` | I6 hermetic I1–I5 cross-provider scorecard | `COMPASS_I6_VALIDATE_ENABLED=1`; no live network |
| `context` | Filesystem-gated context inodes | Build/walk only |
| `intent` / `outcomes` / `repair` / `precision` | Review intent packs, triage, repair packets, precision ledger | Never Captain approval substitutes |

Full operator map: [`docs/INDEX.md`](../INDEX.md).

## Core loop: design → issue → plan → approve → implement → evidence → PR

1. Inspect repo + memory (`PROJECT_CONTEXT.md`, `PROGRESS.md`, `DECISIONS.md`).
2. For non-trivial / creative work: `/design-feature` (Skill `design-before-plan`) —
   approaches + short design → your design approval. Skip only for fully-specified
   quick tasks.
3. Write/update `IMPLEMENTATION_PLAN.md` → **AWAITING APPROVAL** (`/plan-feature`).
4. You set Status → **APPROVED** (explicit).
5. Branch + rollback tag (never implement on `main`).
6. Implement within plan boundaries; run doctor/tests; store evidence under `.agent/evidence/`.
   Agents must use Skill `verification-before-completion` before claiming green.
7. First Mate **commits and opens the PR** (standing order — no separate ask).
   Skill `finishing-a-development-branch` presents integration options; merge stays yours.
8. You merge only after your review.

**Standing order (2026-10-13):** Plan approval authorizes implement → validate →
commit → open PR. It does **not** authorize merge, deploy, or authority mutation.

Agents must stop at the approval gate. Saying “just implement” does not override it.

### Capture a session closeout

To make a completed Markdown note searchable in the product repository's local memory, select it explicitly at closeout. Paths are relative to the repository supplied with `--repo`.

```bash
COMPASS_BRAIN_ENABLED=1 COMPASS_SESSION_MEMORY_ENABLED=1 \
  northstar brain memory capture --repo "$PRODUCT_REPO" --path .agent/sessions/my-plan.md
```

Capture keeps the full UTF-8 note and its repository-relative path. Repeating it returns the same observation ID; editing the note creates a new observation. With the same gates and repository, use `brain memory search --query` to match words in the title or summary, then `brain memory show --id` to read the full note. Secret-shaped content is rejected. Captured notes are advisory.

### Multi-wave plans (T3 settle ≠ stop)

When an APPROVED plan has Wave A, B, … N and an intermediate PR merges, T3 may
**settle** the thread. That is not plan completion. Skill
`post-merge-wave-continue` + `northstar plan waves` / `continue-after-merge`
unsettle (or spawn a continuation thread) and resume the next remaining wave
**without** a new Approve — as long as the wave was in the APPROVED revision.
Hard stops: budget, scope expand, failed validation, security-sensitive surface,
or `pause_between_waves: true`. Never auto-merge; never forge APPROVED.
Guide: [`post-merge-wave-continue.md`](post-merge-wave-continue.md).

## Goal: GitHub repos → portable Skills

### What works today

1. **Star** trusted repos on GitHub (required provenance).
2. From control: refresh TI cache → categorize → `skills learn` → read scorecards.
3. Promote with `--captain-approved` to an **AVAILABLE** proposal.
4. You open a **PR** that copies the draft into control `.cursor/skills/<slug>/`.
5. Run `"$CONTROL/scripts/update.sh" "$PRODUCT"` (or install) so other projects get the Skill.

Step-by-step: [`guides/starred-repos-to-skills.md`](starred-repos-to-skills.md).  
Library-fill ops (A1): [`guides/skills-library-fill-a1.md`](skills-library-fill-a1.md).  
Which Stars first: [`guides/starred-library-ranking.md`](starred-library-ranking.md)
(Wave 1 promoted: `agent-skills-packaging`, `goose-agent-orchestration`,
`security-audit-procedures`).

### Hard non-goals (do not expect these)

| Non-goal | Why |
|---|---|
| Clone / install / execute starred repos | Skills capture *procedure*, not vendor runtimes |
| Auto-install into `.cursor/skills/` | Captain PR only |
| Feed non-starred URLs into TI | Starred-only gate (M23 / ADR-040) |
| Linear / Overseer / Behavior Loop as approval | Human Captain + GitHub evidence remain authority |
| Run reverse-engineering MCP toolchains (e.g. REA) inside NorthStar | Captain-local tools only; Learning Loop is metadata |

**Starred REA (`morluto/rea`)** may enter TI as a **metadata/procedure** candidate after scorecards. It does **not** wire Hopper/Ghidra/IDA or `npx rea-agents` into the sandbox.

## Carry Skills across projects

```bash
CONTROL=/path/to/captains-compass-cursor
PRODUCT=/path/to/product-repo

# First time
"$CONTROL/scripts/install.sh" "$PRODUCT"

# Later (after new Skills land on a control release you choose)
"$CONTROL/scripts/update.sh" "$PRODUCT"
```

See [`PRODUCT_ONBOARDING.md`](../PRODUCT_ONBOARDING.md) and [`UPGRADING.md`](../UPGRADING.md).  
Product memory docs (`PROJECT_CONTEXT.md`, etc.) are preserved by default.

## Behavior Loop (optional operate)

Hermetic operate (gates default **off**):

```bash
export COMPASS_BEHAVIOR_EVAL_ENABLED=1
export COMPASS_BEHAVIOR_LEARN_ENABLED=1
export COMPASS_INSTRUCTIONS_ENABLED=1
export COMPASS_PROMPT_EVAL_ENABLED=1
export COMPASS_PROVENANCE_ENABLED=1
export COMPASS_STATUS_ENABLED=1
export COMPASS_DECISION_PROVIDER=file

"$CONTROL/scripts/northstar" evaluate run <execution-id> --repo "$CONTROL"
"$CONTROL/scripts/northstar" learn scan --repo "$CONTROL"
"$CONTROL/scripts/northstar" instructions compose --agent implementation-agent --repo "$CONTROL"
"$CONTROL/scripts/northstar" prompt-eval run --repo "$CONTROL"
"$CONTROL/scripts/northstar" status snapshot --repo "$CONTROL"
```

Details: `TESTING.md` (Behavior / Overseer sections).

## Weekly Captain cadence (suggested)

1. `doctor.sh` on control; skim `PROGRESS.md`.
2. Star or unstar repos intentionally; refresh TI when learning.
3. One Learning Run toward A1 (scorecard → at most one promote/PR).
4. `update.sh` any active product repos after Skill merges.
5. Optional: Overseer `status snapshot` (stub) — never auto-rewrites memory.

## Failure modes

| Symptom | Check |
|---|---|
| `skills learn` / `status` exits non-zero | Enable flag missing; or scripts run from product instead of control |
| Draft refused | Missing security or supply-chain scorecard artifact |
| Star not appearing | Repo not starred under the authenticated `gh` account; refresh cache |
| Skill missing in product | Control release not updated into product; re-run `update.sh` |

## Related

- [`guides/starred-repos-to-skills.md`](starred-repos-to-skills.md)
- [`guides/skills-library-fill-a1.md`](skills-library-fill-a1.md)
- [`INDEX.md`](../INDEX.md)
- [`AGENT_INSTALL_PROMPT.md`](../AGENT_INSTALL_PROMPT.md)
- Skill: `.cursor/skills/skill-learning-loop/SKILL.md`
- Skill: `.cursor/skills/project-overseer/SKILL.md`

## Compare engineering quality across workflows

Use `northstar review quality --repo PATH --manifest FILE` to print a JSON report from a local Git checkout and saved PR evidence. The [worked example](../../.agent/evidence/pr-quality-evidence/README.md) includes a reusable manifest. Export the PR head, merge SHA, repository, URL, check runs for that head, and all pages of submitted reviews from GitHub. Keep only the fields shown in the example. Use an explicit issue number and cite the approved plan. The checkout must contain both commits. For squash or rebase merges, the saved PR metadata supplies their association.

Map each requirement to a unique verbatim excerpt at the head and list specific evidence excerpts. An empty evidence list marks a requirement with missing support. Optional observations use quotes with units and context. An unavailable measure or missing hosted export appears as JSON null. An empty hosted array records a completed export with zero entries. The saved manifest is an operator-curated record. Preserve the original check conclusions and dates in the evidence summary.

For a matched pilot, choose one bounded task and starting commit. Freeze acceptance tests and the review rubric before running either workflow. Use separate checkouts with the same repository instructions, tools and budget. Record model/effort when disclosed, criteria met, evidenced defects and rework for each run. Compare timing over the same interval and usage in the same units where available. Keep the individual reports so a reviewer can trace differences back to evidence. Repeat on additional task types before generalizing from a single pair.

Local T3 usage is available only through `COMPASS_T3_USAGE_ENABLED=1 northstar usage snapshot`. The command reads the T3 summary cache and provider event logs. It does not read the Cursor account cache. Missing measures stay unknown. Dollar amounts are T3 estimates, not invoices. Cite unique snapshot excerpts from committed evidence when filling `tokens` or `session_usage`.
