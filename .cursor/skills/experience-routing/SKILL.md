---
name: experience-routing
description: Proposes Skill confidence and matcher weight adjustments from Experiences (proposal-only until Captain-flagged apply)
---

# Experience Routing

## Use this Skill when

Closing a workstream with Experiences available, or when the Captain asks for
routing improvements based on historical outcomes.

## Inputs

- One or more Experience JSON files (fixtures or `.agent/experience/`)
- Optional notes

## Procedure

1. Collect Experience paths (prefer committed fixtures for reproducible proposals).
2. Generate a **proposal-only** routing artifact:

   ```bash
   ./scripts/propose-experience-routing.sh \
     --experiences tests/fixtures/experience/contact-counter.json \
     --attempts attempt-bitcoin-phase1-intake-card
   ```

   `--attempts` is optional and **citation-only** (`based_on_attempts`); it never
   changes skill deltas or matcher weight suggestions.

3. Confirm `auto_apply` is `false` and `captain_approved` is `false` by default.
   Optionally record a SIM-style attempt via `northstar attempts append` (requires
   `COMPASS_ATTEMPTS_ENABLED=1`) so rationale → prediction → outcome is retained
   without applying weights.
4. Present skill confidence deltas and weight suggestions to the Captain.
5. To apply weights (Milestone 4 Level 3), Captain sets `captain_approved: true`
   on the proposal JSON, then use Skill `bounded-autonomy` /
   `./scripts/apply-routing-proposal.sh` under an autonomy budget.
   Routing proposals include **decomposition hints** (bounded matcher-factor deltas;
   M17) merged on apply.
6. For **context selection tuning** (M17 — which knowledge/TI slices appear in plans):

   ```bash
   ./scripts/propose-context-selection.sh --experiences tests/fixtures/experience/contact-counter.json
   ```

   Captain sets `captain_approved: true`, then `./scripts/apply-context-selection-proposal.sh`.
7. Optionally record subagent proficiency metadata after Skill training:

   ```bash
   ./scripts/record-agent-proficiency.sh \
     --agent-id compass-evaluator \
     --classifications evaluation,arbitration \
     --skills compass-evaluator,execution-telemetry \
     --level developing \
     --captain-approved false
   ```

   Set `--captain-approved true` only after explicit Captain approval.
7. For persistent specialist roles, use Skill `persistent-role-promotion`
   (staging + PR only).

## Output

- Routing proposal under `.agent/routing/proposals/`
- Optional proficiency draft under `.agent/agents/proficiency/`

## Prohibited actions

- Do not auto-apply matcher weights from proposal generation
- Do not mark proficiency `captain_approved: true` without Captain confirmation
- Do not advance candidates past `SANDBOX_TESTED`
- Do not land persistent roles without a Captain-reviewed PR
