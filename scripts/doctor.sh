#!/usr/bin/env bash
# doctor.sh — Validate Captain's Compass control repository (or an installed product copy).
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

if [[ "${1:-}" == --help || "${1:-}" == -h ]]; then
  echo "Usage: doctor.sh [PRODUCT] | doctor.sh --cooperative PRODUCT (read-only kit check)"
  exit 0
fi

# Dispatch before ordinary parsing or any product checks.
for arg in "$@"; do
  case "$arg" in
    --*cooperative*)
      script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
      exec python3 -I -B -S "$script_dir/cooperative_kit.py" doctor "$@"
      ;;
  esac
done

if [[ $# -gt 0 ]]; then
  ROOT="$(cd "$1" && pwd)"
fi

errors=0
warnings=0

ok() { echo "  ok: $1"; }
fail() { echo "  FAIL: $1" >&2; errors=$((errors + 1)); }
warn() { echo "  warn: $1" >&2; warnings=$((warnings + 1)); }

echo "Captain's Compass doctor"
echo "Root: $ROOT"
echo

# VERSION
if [[ -f "$ROOT/VERSION" ]]; then
  VERSION="$(tr -d '[:space:]' < "$ROOT/VERSION")"
  ok "VERSION=$VERSION"
elif [[ -f "$ROOT/.agent/COMPASS_VERSION" ]]; then
  VERSION="$(tr -d '[:space:]' < "$ROOT/.agent/COMPASS_VERSION")"
  ok "COMPASS_VERSION=$VERSION (installed product)"
else
  fail "VERSION or .agent/COMPASS_VERSION missing"
  VERSION="unknown"
fi

# Core docs
for f in AGENTS.md PROJECT_CONTEXT.md IMPLEMENTATION_PLAN.md DECISIONS.md PROGRESS.md TESTING.md CHANGELOG.md; do
  if [[ -f "$ROOT/$f" ]]; then
    ok "$f"
  else
    fail "missing $f"
  fi
done

# Rules
RULES=(
  00-core-operating-model.mdc
  01-plan-approval-gate.mdc
  02-git-worktree-policy.mdc
  03-validation-definition-of-done.mdc
  04-documentation-memory.mdc
)

for r in "${RULES[@]}"; do
  path="$ROOT/.cursor/rules/$r"
  if [[ ! -f "$path" ]]; then
    fail "missing rule $r"
    continue
  fi
  if ! grep -q "alwaysApply: true" "$path"; then
    fail "rule $r missing alwaysApply: true"
  else
    ok "rule $r"
  fi
  if ! grep -q "^---$" "$path"; then
    fail "rule $r missing frontmatter"
  fi
done

# Skills — discover dynamically (skip content-addressed inode store)
SKILL_COUNT=0
while IFS= read -r -d '' skill_md; do
  s="$(basename "$(dirname "$skill_md")")"
  if [[ "$s" == "inodes" ]]; then
    continue
  fi
  SKILL_COUNT=$((SKILL_COUNT + 1))
  if ! grep -q "^name:" "$skill_md"; then
    fail "Skill $s missing name frontmatter"
  else
    ok "skill $s"
  fi
done < <(find "$ROOT/.cursor/skills" -mindepth 2 -maxdepth 2 -type f -name 'SKILL.md' -print0 | sort -z)
if [[ "$SKILL_COUNT" -lt 1 ]]; then
  fail "no Skills discovered under .cursor/skills/*/SKILL.md"
else
  ok "discovered $SKILL_COUNT Skills"
fi

# Agents
AGENTS=(
  repository-scout.md
  architecture-agent.md
  implementation-agent.md
  test-engineer.md
  security-reviewer.md
  accessibility-reviewer.md
  adversarial-reviewer.md
  documentation-agent.md
  compass-evaluator.md
  knowledge-steward.md
  code-reviewer.md
)

for a in "${AGENTS[@]}"; do
  path="$ROOT/.cursor/agents/$a"
  if [[ ! -f "$path" ]]; then
    fail "missing agent $a"
  else
    ok "agent $a"
  fi
done

# Hooks (V0.2+)
if [[ -f "$ROOT/.cursor/hooks.json" ]]; then
  ok "hooks.json"
else
  fail "missing .cursor/hooks.json"
fi

HOOK_SCRIPTS=(
  secret-protection.sh
  protected-branch.sh
  plan-approval-check.sh
  branch-name-validation.sh
  pre-commit-formatting.sh
  pre-push-tests.sh
  pr-evidence-validation.sh
)
for h in "${HOOK_SCRIPTS[@]}"; do
  path="$ROOT/.cursor/hooks/$h"
  if [[ ! -f "$path" ]]; then
    fail "missing hook $h"
  elif [[ ! -x "$path" ]]; then
    warn "hook $h is not executable"
    ok "hook $h present"
  else
    ok "hook $h"
  fi
done

# C1 closeout / v1.60.1: PEP604 hooks must parse on Py<3.10.
if command -v python3 >/dev/null 2>&1; then
  for pep_hook in plan-approval-check.sh protected-branch.sh; do
    pep_path="$ROOT/.cursor/hooks/$pep_hook"
    if [[ ! -f "$pep_path" ]]; then
      continue
    fi
    if python3 - "$pep_path" <<'PY'
from pathlib import Path
import ast, sys
text = Path(sys.argv[1]).read_text(encoding="utf-8")
marker = "python3 - <<'PY'"
start = text.find(marker)
if start < 0:
    raise SystemExit(1)
start += len(marker)
end = text.find("\nPY", start)
if end < 0:
    raise SystemExit(1)
py = text[start:end]
if "from __future__ import annotations" not in py:
    raise SystemExit(2)
ast.parse(py)
PY
    then
      ok "$pep_hook embedded Python (PEP604 + AST)"
    else
      fail "$pep_hook embedded Python missing future annotations or fails AST parse"
    fi
  done
fi

if [[ -f "$ROOT/.cursor/hooks/_common.sh" ]]; then
  ok "hooks _common.sh"
else
  warn "hooks _common.sh missing (shared helpers)"
fi

if ! command -v python3 >/dev/null 2>&1; then
  warn "python3 not on PATH (hooks require python3 for JSON)"
fi

# Control-repo-only checks
if [[ -d "$ROOT/templates/docs" ]]; then
  doctor_tmp="$(mktemp -d "${TMPDIR:-/tmp}/northstar-doctor.XXXXXX")"
  trap 'rm -rf "$doctor_tmp"' EXIT
  for f in AGENTS.md PROJECT_CONTEXT.md IMPLEMENTATION_PLAN.md DECISIONS.md PROGRESS.md TESTING.md CHANGELOG.md; do
    if [[ -f "$ROOT/templates/docs/$f" ]]; then
      ok "template $f"
    else
      fail "missing template templates/docs/$f"
    fi
  done
  for f in BUDGET_LEDGER.md BUDGET_STOP_REPORT.md SESSION_NOTE.md; do
    if [[ -f "$ROOT/templates/agent/$f" ]]; then
      ok "budget template $f"
    else
      fail "missing template templates/agent/$f"
    fi
  done
  if [[ -f "$ROOT/tests/evals/run.sh" ]]; then
    ok "evals runner"
  else
    fail "missing tests/evals/run.sh"
  fi
  if [[ -f "$ROOT/docs/evals/SANDBOX_BEHAVIORAL_CHECKLIST.md" ]]; then
    ok "sandbox behavioral checklist"
  else
    fail "missing docs/evals/SANDBOX_BEHAVIORAL_CHECKLIST.md"
  fi
  if [[ -f "$ROOT/examples/structural-tests/README.md" ]]; then
    ok "structural-tests example"
  else
    fail "missing examples/structural-tests/README.md"
  fi
  ORCHESTRATOR_SCHEMAS=(
    capability.schema.json
    task.schema.json
    agent-manifest.schema.json
    model-profile.schema.json
    candidate-capability.schema.json
    execution-run.schema.json
    experience.schema.json
    context-inode.schema.json
    context-route.schema.json
    skill-inode.schema.json
  )
  for s in "${ORCHESTRATOR_SCHEMAS[@]}"; do
    if [[ -f "$ROOT/orchestrator/schemas/$s" ]]; then
      ok "orchestrator schema $s"
    else
      fail "missing orchestrator/schemas/$s"
    fi
  done
  if [[ -f "$ROOT/orchestrator/model_profiles/catalog.json" ]]; then
    ok "orchestrator model catalog"
  else
    fail "missing orchestrator/model_profiles/catalog.json"
  fi
  if command -v python3 >/dev/null 2>&1; then
    if PYTHONPATH="$ROOT" python3 -c "from orchestrator.model_profiles import load_catalog; load_catalog()" 2>/dev/null; then
      ok "orchestrator catalog validates"
    else
      fail "orchestrator catalog validation failed"
    fi
    if "$ROOT/scripts/compile-capability-registry.sh" --output "$doctor_tmp/registry.json" >/dev/null &&
       python3 -c 'import json, sys; sys.exit(0 if json.load(sys.stdin)["skills"] else 1)' < "$doctor_tmp/registry.json"; then
      ok "capability registry compiles"
    else
      fail "capability registry compile failed"
    fi
  else
    warn "skip orchestrator catalog validation (no python3)"
  fi
  if [[ -f "$ROOT/scripts/capability-plan.sh" ]]; then
    ok "scripts/capability-plan.sh present"
  else
    fail "missing scripts/capability-plan.sh"
  fi
  if [[ -f "$ROOT/.cursor/skills/capability-planning/capability.yaml" ]]; then
    ok "capability-planning sidecar"
  else
    fail "missing capability-planning/capability.yaml"
  fi
  # M40: content-addressed Skill inodes must be fresh (committed index).
  if [[ -x "$ROOT/scripts/build-skill-inodes.sh" ]]; then
    ok "scripts/build-skill-inodes.sh present"
    if command -v python3 >/dev/null 2>&1; then
      if "$ROOT/scripts/build-skill-inodes.sh" --repo-root "$ROOT" --check >/dev/null 2>&1; then
        ok "skill inodes fresh"
      else
        fail "skill inodes stale — rerun scripts/build-skill-inodes.sh"
      fi
      pending="$(PYTHONPATH="$ROOT" python3 - "$ROOT" <<'PY'
import json, sys
from pathlib import Path
idx = Path(sys.argv[1]) / ".cursor" / "skills" / "inodes" / "index.json"
if idx.is_file():
    data = json.loads(idx.read_text(encoding="utf-8"))
    pending = [
        slug for slug, entry in sorted((data.get("skills") or {}).items())
        if (entry.get("reputation") or {}).get("carry_over_from")
        and not (entry.get("reputation") or {}).get("captain_approved")
    ]
    if pending:
        print(",".join(pending))
PY
)"
      if [[ -n "$pending" ]]; then
        warn "skill inode carry-over pending Captain approval: $pending"
      fi
    fi
  else
    fail "missing scripts/build-skill-inodes.sh"
  fi
  # M40: context inode store, when built, must not be stale (fail closed on staleness).
  if [[ -x "$ROOT/scripts/build-context-inodes.sh" ]]; then
    ok "scripts/build-context-inodes.sh present"
    if [[ -f "$ROOT/.agent/inodes/index.json" ]] && command -v python3 >/dev/null 2>&1; then
      if "$ROOT/scripts/build-context-inodes.sh" --repo-root "$ROOT" --check >/dev/null 2>&1; then
        ok "context inodes fresh"
      else
        fail "context inodes stale — rerun scripts/build-context-inodes.sh"
      fi
    fi
  else
    fail "missing scripts/build-context-inodes.sh"
  fi
  if [[ -f "$ROOT/.agent/experience/.gitkeep" ]]; then
    ok ".agent/experience layout"
  else
    fail "missing .agent/experience/.gitkeep"
  fi
  if [[ -f "$ROOT/scripts/record-execution-run.sh" ]]; then
    ok "scripts/record-execution-run.sh present"
  else
    fail "missing scripts/record-execution-run.sh"
  fi
  if [[ -f "$ROOT/.agent/evaluations/.gitkeep" ]]; then
    ok ".agent/evaluations layout"
  else
    fail "missing .agent/evaluations/.gitkeep"
  fi
  if [[ -f "$ROOT/.agent/evaluations/behavior/.gitkeep" ]]; then
    ok ".agent/evaluations/behavior layout"
  else
    fail "missing .agent/evaluations/behavior/.gitkeep"
  fi
  if [[ -f "$ROOT/orchestrator/schemas/behavior-evaluation.schema.json" ]]; then
    ok "behavior-evaluation.schema.json present"
  else
    fail "missing orchestrator/schemas/behavior-evaluation.schema.json"
  fi
  if [[ -x "$ROOT/scripts/run-behavior-evaluate.sh" ]]; then
    ok "scripts/run-behavior-evaluate.sh present"
  else
    fail "missing executable scripts/run-behavior-evaluate.sh"
  fi
  if [[ -f "$ROOT/orchestrator/schemas/behavior-pattern.schema.json" ]]; then
    ok "behavior-pattern.schema.json present"
  else
    fail "missing orchestrator/schemas/behavior-pattern.schema.json"
  fi
  if [[ -f "$ROOT/orchestrator/schemas/behavior-candidate.schema.json" ]]; then
    ok "behavior-candidate.schema.json present"
  else
    fail "missing orchestrator/schemas/behavior-candidate.schema.json"
  fi
  if [[ -f "$ROOT/.agent/evaluations/behavior/patterns/.gitkeep" ]]; then
    ok ".agent/evaluations/behavior/patterns layout"
  else
    fail "missing .agent/evaluations/behavior/patterns/.gitkeep"
  fi
  if [[ -x "$ROOT/scripts/run-behavior-learn.sh" ]]; then
    ok "scripts/run-behavior-learn.sh present"
  else
    fail "missing executable scripts/run-behavior-learn.sh"
  fi
  if [[ -f "$ROOT/orchestrator/schemas/instruction.schema.json" ]]; then
    ok "instruction.schema.json present"
  else
    fail "missing orchestrator/schemas/instruction.schema.json"
  fi
  if [[ -f "$ROOT/orchestrator/schemas/prompt-bundle.schema.json" ]]; then
    ok "prompt-bundle.schema.json present"
  else
    fail "missing orchestrator/schemas/prompt-bundle.schema.json"
  fi
  if [[ -f "$ROOT/.agent/evaluations/behavior/instructions/.gitkeep" ]]; then
    ok ".agent/evaluations/behavior/instructions layout"
  else
    fail "missing .agent/evaluations/behavior/instructions/.gitkeep"
  fi
  if [[ -x "$ROOT/scripts/run-instructions.sh" ]]; then
    ok "scripts/run-instructions.sh present"
  else
    fail "missing executable scripts/run-instructions.sh"
  fi
  if [[ -f "$ROOT/orchestrator/schemas/prompt-eval-report.schema.json" ]]; then
    ok "prompt-eval-report.schema.json present"
  else
    fail "missing orchestrator/schemas/prompt-eval-report.schema.json"
  fi
  if [[ -f "$ROOT/.agent/evaluations/behavior/prompt-eval/.gitkeep" ]]; then
    ok ".agent/evaluations/behavior/prompt-eval layout"
  else
    fail "missing .agent/evaluations/behavior/prompt-eval/.gitkeep"
  fi
  if [[ -x "$ROOT/scripts/run-prompt-eval.sh" ]]; then
    ok "scripts/run-prompt-eval.sh present"
  else
    fail "missing executable scripts/run-prompt-eval.sh"
  fi
  # Fail-closed smoke: prompt-eval must refuse when enable flag is unset (exit 2).
  set +e
  pe_out="$(env -u COMPASS_PROMPT_EVAL_ENABLED "$ROOT/scripts/run-prompt-eval.sh" run --repo-root "$ROOT" 2>&1)"
  pe_rc=$?
  set -e
  if [[ "$pe_rc" -eq 2 && "$pe_out" == *"COMPASS_PROMPT_EVAL_ENABLED"* ]]; then
    ok "prompt-eval fail-closed when COMPASS_PROMPT_EVAL_ENABLED unset"
  else
    fail "prompt-eval should exit 2 mentioning COMPASS_PROMPT_EVAL_ENABLED when unset (rc=$pe_rc)"
  fi

  # M54: exemplar include remains opt-in (default off) — gate helper present.
  if grep -q "prompt_eval_include_exemplars" "$ROOT/orchestrator/behavior/enabled.py" \
    && grep -q "COMPASS_PROMPT_EVAL_INCLUDE_EXEMPLARS" "$ROOT/orchestrator/behavior/enabled.py"; then
    ok "COMPASS_PROMPT_EVAL_INCLUDE_EXEMPLARS gate present (M54)"
  else
    fail "missing COMPASS_PROMPT_EVAL_INCLUDE_EXEMPLARS gate in enabled.py"
  fi
  if [[ -f "$ROOT/orchestrator/behavior/prompt_eval/exemplars.py" ]]; then
    ok "prompt_eval/exemplars.py present (M54)"
  else
    fail "missing orchestrator/behavior/prompt_eval/exemplars.py"
  fi
  if [[ -f "$ROOT/orchestrator/status/provenance_refs.py" ]]; then
    ok "status/provenance_refs.py present (M54)"
  else
    fail "missing orchestrator/status/provenance_refs.py"
  fi
  if [[ -f "$ROOT/orchestrator/status/attempt_refs.py" ]]; then
    ok "status/attempt_refs.py present (v1.101.0)"
  else
    fail "missing orchestrator/status/attempt_refs.py"
  fi
  if [[ -f "$ROOT/orchestrator/schemas/behavior-policy.schema.json" ]]; then
    ok "behavior-policy.schema.json present"
  else
    fail "missing orchestrator/schemas/behavior-policy.schema.json"
  fi
  if [[ -f "$ROOT/orchestrator/schemas/policy-promotion-event.schema.json" ]]; then
    ok "policy-promotion-event.schema.json present"
  else
    fail "missing orchestrator/schemas/policy-promotion-event.schema.json"
  fi
  if [[ -f "$ROOT/orchestrator/schemas/shadow-report.schema.json" ]]; then
    ok "shadow-report.schema.json present"
  else
    fail "missing orchestrator/schemas/shadow-report.schema.json"
  fi
  if [[ -f "$ROOT/.agent/evaluations/behavior/policies/.gitkeep" ]]; then
    ok ".agent/evaluations/behavior/policies layout"
  else
    fail "missing .agent/evaluations/behavior/policies/.gitkeep"
  fi
  if [[ -x "$ROOT/scripts/run-policy.sh" ]]; then
    ok "scripts/run-policy.sh present"
  else
    fail "missing executable scripts/run-policy.sh"
  fi
  # Fail-closed smoke: policy promote must refuse when enable flag is unset (exit 2).
  set +e
  pol_out="$(env -u COMPASS_POLICY_PROMOTE_ENABLED "$ROOT/scripts/run-policy.sh" list --repo-root "$ROOT" 2>&1)"
  pol_rc=$?
  set -e
  if [[ "$pol_rc" -eq 2 && "$pol_out" == *"COMPASS_POLICY_PROMOTE_ENABLED"* ]]; then
    ok "policy fail-closed when COMPASS_POLICY_PROMOTE_ENABLED unset"
  else
    fail "policy should exit 2 mentioning COMPASS_POLICY_PROMOTE_ENABLED when unset (rc=$pol_rc)"
  fi
  if [[ -f "$ROOT/orchestrator/schemas/project-status-snapshot.schema.json" ]]; then
    ok "project-status-snapshot.schema.json present"
  else
    fail "missing orchestrator/schemas/project-status-snapshot.schema.json"
  fi
  if [[ -f "$ROOT/orchestrator/schemas/status-reconcile-proposal.schema.json" ]]; then
    ok "status-reconcile-proposal.schema.json present"
  else
    fail "missing orchestrator/schemas/status-reconcile-proposal.schema.json"
  fi
  if [[ -f "$ROOT/orchestrator/schemas/status-closeout-report.schema.json" ]]; then
    ok "status-closeout-report.schema.json present"
  else
    fail "missing orchestrator/schemas/status-closeout-report.schema.json"
  fi
  if [[ -f "$ROOT/orchestrator/status/closeout.py" ]]; then
    ok "status/closeout.py present (N1)"
  else
    fail "missing orchestrator/status/closeout.py"
  fi
  if [[ -f "$ROOT/.agent/status/snapshots/.gitkeep" ]]; then
    ok ".agent/status/snapshots layout"
  else
    fail "missing .agent/status/snapshots/.gitkeep"
  fi
  if [[ -f "$ROOT/.agent/status/reconcile-proposals/.gitkeep" ]]; then
    ok ".agent/status/reconcile-proposals layout"
  else
    fail "missing .agent/status/reconcile-proposals/.gitkeep"
  fi
  if [[ -f "$ROOT/.agent/status/closeout-reports/.gitkeep" ]]; then
    ok ".agent/status/closeout-reports layout"
  else
    fail "missing .agent/status/closeout-reports/.gitkeep"
  fi
  if [[ -x "$ROOT/scripts/run-status.sh" ]]; then
    ok "scripts/run-status.sh present"
  else
    fail "missing executable scripts/run-status.sh"
  fi
  # Fail-closed smoke: status must refuse when enable flag is unset (exit 2).
  set +e
  st_out="$(env -u COMPASS_STATUS_ENABLED "$ROOT/scripts/run-status.sh" snapshot --repo-root "$ROOT" 2>&1)"
  st_rc=$?
  set -e
  if [[ "$st_rc" -eq 2 && "$st_out" == *"COMPASS_STATUS_ENABLED"* ]]; then
    ok "status fail-closed when COMPASS_STATUS_ENABLED unset"
  else
    fail "status should exit 2 mentioning COMPASS_STATUS_ENABLED when unset (rc=$st_rc)"
  fi
  set +e
  st_close_out="$(env -u COMPASS_STATUS_ENABLED "$ROOT/scripts/run-status.sh" closeout --repo-root "$ROOT" 2>&1)"
  st_close_rc=$?
  set -e
  if [[ "$st_close_rc" -eq 2 && "$st_close_out" == *"COMPASS_STATUS_ENABLED"* ]]; then
    ok "status closeout fail-closed when COMPASS_STATUS_ENABLED unset"
  else
    fail "status closeout should exit 2 mentioning COMPASS_STATUS_ENABLED when unset (rc=$st_close_rc)"
  fi
  if grep -q 'status closeout' "$ROOT/scripts/northstar" 2>/dev/null; then
    ok "northstar documents status closeout"
  else
    fail "northstar missing status closeout surface"
  fi
  if grep -q 'oversight\|specialized\|brain\|cognitive' "$ROOT/docs/INDEX.md" 2>/dev/null; then
    ok "docs/INDEX.md covers newer northstar surfaces"
  else
    fail "docs/INDEX.md missing oversight/specialized/brain/cognitive coverage"
  fi
  if [[ -f "$ROOT/orchestrator/schemas/oversight-run.schema.json" ]]; then
    ok "oversight-run.schema.json present"
  else
    fail "missing orchestrator/schemas/oversight-run.schema.json"
  fi
  if [[ -x "$ROOT/scripts/run-oversight.sh" ]]; then
    ok "scripts/run-oversight.sh present"
  else
    fail "missing executable scripts/run-oversight.sh"
  fi
  set +e
  ov_out="$(env -u COMPASS_STATUS_ENABLED -u COMPASS_BRAIN_ENABLED "$ROOT/scripts/run-oversight.sh" --repo-root "$ROOT" 2>&1)"
  ov_rc=$?
  set -e
  if [[ "$ov_rc" -eq 2 && "$ov_out" == *"COMPASS_STATUS_ENABLED"* ]]; then
    ok "oversight fail-closed when COMPASS_STATUS_ENABLED unset"
  else
    fail "oversight should exit 2 mentioning COMPASS_STATUS_ENABLED when unset (rc=$ov_rc)"
  fi
  if [[ -f "$ROOT/orchestrator/schemas/specialized-model-baseline-report.schema.json" ]]; then
    ok "specialized-model-baseline-report.schema.json present"
  else
    fail "missing orchestrator/schemas/specialized-model-baseline-report.schema.json"
  fi
  if [[ -x "$ROOT/scripts/run-specialized-model.sh" ]]; then
    ok "scripts/run-specialized-model.sh present"
  else
    fail "missing executable scripts/run-specialized-model.sh"
  fi
  if [[ -f "$ROOT/orchestrator/specialized/student.py" ]]; then
    ok "orchestrator/specialized/student.py present"
  else
    fail "missing orchestrator/specialized/student.py"
  fi
  set +e
  sm_out="$(env -u COMPASS_SPECIALIZED_MODEL_ENABLED "$ROOT/scripts/run-specialized-model.sh" baseline --repo-root "$ROOT" 2>&1)"
  sm_rc=$?
  set -e
  if [[ "$sm_rc" -eq 2 && "$sm_out" == *"COMPASS_SPECIALIZED_MODEL_ENABLED"* ]]; then
    ok "specialized-model fail-closed when COMPASS_SPECIALIZED_MODEL_ENABLED unset"
  else
    fail "specialized-model should exit 2 mentioning COMPASS_SPECIALIZED_MODEL_ENABLED when unset (rc=$sm_rc)"
  fi
  set +e
  sm_stub_out="$(
    env -u COMPASS_SPECIALIZED_STUDENT -u COMPASS_SPECIALIZED_STUDENT_URL \
      COMPASS_SPECIALIZED_MODEL_ENABLED=1 \
      "$ROOT/scripts/run-specialized-model.sh" baseline --repo-root "$ROOT" --no-write-evidence 2>&1
  )"
  sm_stub_rc=$?
  set -e
  if [[ "$sm_stub_rc" -eq 0 && "$sm_stub_out" == *'"student_mode": "stub"'* ]]; then
    ok "specialized baseline defaults to student_mode stub without local student env"
  else
    fail "specialized baseline should default to stub student_mode (rc=$sm_stub_rc)"
  fi
  if [[ -f "$ROOT/orchestrator/schemas/specialized-model-dataset.schema.json" ]]; then
    ok "specialized-model-dataset.schema.json present"
  else
    fail "missing orchestrator/schemas/specialized-model-dataset.schema.json"
  fi
  if [[ -f "$ROOT/orchestrator/schemas/specialized-model-lora-run.schema.json" ]]; then
    ok "specialized-model-lora-run.schema.json present"
  else
    fail "missing orchestrator/schemas/specialized-model-lora-run.schema.json"
  fi
  set +e
  sm1_out="$(env -u COMPASS_SPECIALIZED_MODEL_ENABLED "$ROOT/scripts/run-specialized-model.sh" lora prepare --repo-root "$ROOT" --export-path "$ROOT/tests/fixtures/specialized-model-gold/sample-export.json" 2>&1)"
  sm1_rc=$?
  set -e
  if [[ "$sm1_rc" -eq 2 && "$sm1_out" == *"COMPASS_SPECIALIZED_MODEL_ENABLED"* ]]; then
    ok "specialized-model lora fail-closed when COMPASS_SPECIALIZED_MODEL_ENABLED unset"
  else
    fail "specialized-model lora should exit 2 mentioning COMPASS_SPECIALIZED_MODEL_ENABLED when unset (rc=$sm1_rc)"
  fi
  if [[ -f "$ROOT/orchestrator/schemas/specialized-model-gpu-job.schema.json" ]]; then
    ok "specialized-model-gpu-job.schema.json present"
  else
    fail "missing orchestrator/schemas/specialized-model-gpu-job.schema.json"
  fi
  if [[ -f "$ROOT/orchestrator/schemas/specialized-model-gpu-run.schema.json" ]]; then
    ok "specialized-model-gpu-run.schema.json present"
  else
    fail "missing orchestrator/schemas/specialized-model-gpu-run.schema.json"
  fi
  set +e
  sm2_out="$(env -u COMPASS_SPECIALIZED_MODEL_ENABLED "$ROOT/scripts/run-specialized-model.sh" gpu prepare --repo-root "$ROOT" --dataset "$ROOT/tests/fixtures/specialized-model-gpu/sample-dataset.json" 2>&1)"
  sm2_rc=$?
  set -e
  if [[ "$sm2_rc" -eq 2 && "$sm2_out" == *"COMPASS_SPECIALIZED_MODEL_ENABLED"* ]]; then
    ok "specialized-model gpu fail-closed when COMPASS_SPECIALIZED_MODEL_ENABLED unset"
  else
    fail "specialized-model gpu should exit 2 mentioning COMPASS_SPECIALIZED_MODEL_ENABLED when unset (rc=$sm2_rc)"
  fi
  if [[ -f "$ROOT/orchestrator/schemas/adaptive-intelligence-scorecard.schema.json" ]]; then
    ok "adaptive-intelligence-scorecard.schema.json present"
  else
    fail "missing orchestrator/schemas/adaptive-intelligence-scorecard.schema.json"
  fi
  if [[ -x "$ROOT/scripts/run-adaptive-intelligence.sh" ]]; then
    ok "scripts/run-adaptive-intelligence.sh present"
  else
    fail "missing executable scripts/run-adaptive-intelligence.sh"
  fi
  set +e
  ai_out="$(env -u COMPASS_ADAPTIVE_INTEL_ENABLED "$ROOT/scripts/run-adaptive-intelligence.sh" scorecard --phase baseline --repo-root "$ROOT" 2>&1)"
  ai_rc=$?
  set -e
  if [[ "$ai_rc" -eq 2 && "$ai_out" == *"COMPASS_ADAPTIVE_INTEL_ENABLED"* ]]; then
    ok "adaptive-intelligence fail-closed when COMPASS_ADAPTIVE_INTEL_ENABLED unset"
  else
    fail "adaptive-intelligence should exit 2 mentioning COMPASS_ADAPTIVE_INTEL_ENABLED when unset (rc=$ai_rc)"
  fi
  if [[ -f "$ROOT/orchestrator/schemas/n4-benchmark-report.schema.json" ]]; then
    ok "n4-benchmark-report.schema.json present"
  else
    fail "missing orchestrator/schemas/n4-benchmark-report.schema.json"
  fi
  if [[ -f "$ROOT/orchestrator/benchmark/n4/service.py" ]]; then
    ok "orchestrator/benchmark/n4 present"
  else
    fail "missing orchestrator/benchmark/n4/service.py"
  fi
  if [[ -x "$ROOT/scripts/run-n4-benchmark.sh" ]]; then
    ok "scripts/run-n4-benchmark.sh present"
  else
    fail "missing executable scripts/run-n4-benchmark.sh"
  fi
  task_n="$(find "$ROOT/tests/fixtures/n4/tasks" -name '*.json' 2>/dev/null | wc -l | tr -d ' ')"
  if [[ "${task_n:-0}" -ge 12 ]]; then
    ok "n4 task fixtures present ($task_n)"
  else
    fail "need >=12 n4 task fixtures under tests/fixtures/n4/tasks (found ${task_n:-0})"
  fi
  if grep -q 'benchmark n4' "$ROOT/scripts/northstar" 2>/dev/null; then
    ok "northstar documents benchmark n4"
  else
    fail "northstar missing benchmark n4 surface"
  fi
  set +e
  n4_out="$(env -u COMPASS_N4_BENCHMARK_ENABLED "$ROOT/scripts/run-n4-benchmark.sh" --mode hermetic --repo-root "$ROOT" 2>&1)"
  n4_rc=$?
  set -e
  if [[ "$n4_rc" -eq 2 && "$n4_out" == *"COMPASS_N4_BENCHMARK_ENABLED"* ]]; then
    ok "n4 benchmark fail-closed when COMPASS_N4_BENCHMARK_ENABLED unset"
  else
    fail "n4 benchmark should exit 2 mentioning COMPASS_N4_BENCHMARK_ENABLED when unset (rc=$n4_rc)"
  fi
  if [[ -f "$ROOT/orchestrator/schemas/n5-feedback-report.schema.json" ]]; then
    ok "n5-feedback-report.schema.json present"
  else
    fail "missing orchestrator/schemas/n5-feedback-report.schema.json"
  fi
  if [[ -f "$ROOT/orchestrator/feedback/n5/service.py" ]]; then
    ok "orchestrator/feedback/n5 present"
  else
    fail "missing orchestrator/feedback/n5/service.py"
  fi
  if [[ -x "$ROOT/scripts/run-n5-feedback.sh" ]]; then
    ok "scripts/run-n5-feedback.sh present"
  else
    fail "missing executable scripts/run-n5-feedback.sh"
  fi
  if grep -q 'feedback n5' "$ROOT/scripts/northstar" 2>/dev/null; then
    ok "northstar documents feedback n5"
  else
    fail "northstar missing feedback n5 surface"
  fi
  set +e
  n5_out="$(env -u COMPASS_N5_FEEDBACK_ENABLED "$ROOT/scripts/run-n5-feedback.sh" --repo-root "$ROOT" 2>&1)"
  n5_rc=$?
  set -e
  if [[ "$n5_rc" -eq 2 && "$n5_out" == *"COMPASS_N5_FEEDBACK_ENABLED"* ]]; then
    ok "n5 feedback fail-closed when COMPASS_N5_FEEDBACK_ENABLED unset"
  else
    fail "n5 feedback should exit 2 mentioning COMPASS_N5_FEEDBACK_ENABLED when unset (rc=$n5_rc)"
  fi
  if [[ -f "$ROOT/orchestrator/schemas/conversation-trajectory.schema.json" ]]; then
    ok "conversation-trajectory.schema.json present"
  else
    fail "missing orchestrator/schemas/conversation-trajectory.schema.json"
  fi
  if [[ -f "$ROOT/orchestrator/conversation/service.py" ]]; then
    ok "orchestrator/conversation present"
  else
    fail "missing orchestrator/conversation/service.py"
  fi
  if [[ -x "$ROOT/scripts/run-conversation.sh" ]]; then
    ok "scripts/run-conversation.sh present"
  else
    fail "missing executable scripts/run-conversation.sh"
  fi
  if grep -q 'conversation ingest' "$ROOT/scripts/northstar" 2>/dev/null; then
    ok "northstar documents conversation ingest"
  else
    fail "northstar missing conversation ingest surface"
  fi
  set +e
  conv_out="$(env -u COMPASS_CONVERSATION_INGEST_ENABLED "$ROOT/scripts/run-conversation.sh" list --repo-root "$ROOT" 2>&1)"
  conv_rc=$?
  set -e
  if [[ "$conv_rc" -eq 2 && "$conv_out" == *"COMPASS_CONVERSATION_INGEST_ENABLED"* ]]; then
    ok "conversation ingest fail-closed when COMPASS_CONVERSATION_INGEST_ENABLED unset"
  else
    fail "conversation ingest should exit 2 mentioning COMPASS_CONVERSATION_INGEST_ENABLED when unset (rc=$conv_rc)"
  fi
  if [[ -f "$ROOT/orchestrator/schemas/sentry-incident-packet.schema.json" ]]; then
    ok "sentry-incident-packet.schema.json present"
  else
    fail "missing orchestrator/schemas/sentry-incident-packet.schema.json"
  fi
  if [[ -f "$ROOT/orchestrator/integrations/sentry/service.py" ]]; then
    ok "orchestrator/integrations/sentry present"
  else
    fail "missing orchestrator/integrations/sentry/service.py"
  fi
  if [[ -x "$ROOT/scripts/run-sentry.sh" ]]; then
    ok "scripts/run-sentry.sh present"
  else
    fail "missing executable scripts/run-sentry.sh"
  fi
  if grep -q 'sentry fetch' "$ROOT/scripts/northstar" 2>/dev/null; then
    ok "northstar documents sentry fetch"
  else
    fail "northstar missing sentry fetch surface"
  fi
  if [[ -f "$ROOT/orchestrator/status/development_refs.py" ]]; then
    ok "orchestrator/status/development_refs present"
  else
    fail "missing orchestrator/status/development_refs.py"
  fi
  set +e
  sentry_out="$(env -u COMPASS_SENTRY_INGEST_ENABLED "$ROOT/scripts/run-sentry.sh" list --repo-root "$ROOT" 2>&1)"
  sentry_rc=$?
  set -e
  if [[ "$sentry_rc" -eq 2 && "$sentry_out" == *"COMPASS_SENTRY_INGEST_ENABLED"* ]]; then
    ok "sentry ingest fail-closed when COMPASS_SENTRY_INGEST_ENABLED unset"
  else
    fail "sentry ingest should exit 2 mentioning COMPASS_SENTRY_INGEST_ENABLED when unset (rc=$sentry_rc)"
  fi
  if grep -q 'lastSeen' "$ROOT/orchestrator/integrations/sentry/client.py" 2>/dev/null; then
    ok "sentry client wires window_hours via lastSeen query"
  else
    fail "sentry client missing lastSeen window_hours wiring"
  fi
  if [[ -f "$ROOT/orchestrator/env_profiles.py" ]]; then
    ok "orchestrator/env_profiles.py present"
  else
    fail "missing orchestrator/env_profiles.py"
  fi
  if [[ -x "$ROOT/scripts/run-profile.sh" ]]; then
    ok "scripts/run-profile.sh present"
  else
    fail "missing executable scripts/run-profile.sh"
  fi
  if grep -q 'northstar profile' "$ROOT/scripts/northstar" 2>/dev/null; then
    ok "northstar documents profile surface"
  else
    fail "northstar missing profile surface"
  fi
  set +e
  profile_out="$(
    env -u COMPASS_SENTRY_INGEST_ENABLED -u COMPASS_T3_EXEC_ENABLED \
      -u COMPASS_APIFY_ENABLED -u COMPASS_EXPLAIN_ENABLED \
      -u COMPASS_IDENTITY_ENABLED -u COMPASS_I6_VALIDATE_ENABLED \
      -u COMPASS_CONVERSATION_INGEST_ENABLED -u COMPASS_PROFILE \
      "$ROOT/scripts/northstar" profile export integrations 2>&1
  )"
  profile_rc=$?
  set -e
  if [[ "$profile_rc" -eq 0 && "$profile_out" == *"COMPASS_SENTRY_INGEST_ENABLED=1"* ]]; then
    ok "northstar profile export integrations expands sentry gate"
  else
    fail "northstar profile export integrations failed (rc=$profile_rc)"
  fi
  if [[ -f "$ROOT/orchestrator/schemas/t3-execution-run.schema.json" ]]; then
    ok "t3-execution-run.schema.json present"
  else
    fail "missing orchestrator/schemas/t3-execution-run.schema.json"
  fi
  if [[ -f "$ROOT/orchestrator/integrations/t3/service.py" ]]; then
    ok "orchestrator/integrations/t3 present"
  else
    fail "missing orchestrator/integrations/t3/service.py"
  fi
  if [[ -f "$ROOT/orchestrator/integrations/t3/client.py" ]]; then
    ok "orchestrator/integrations/t3/client.py present"
  else
    fail "missing orchestrator/integrations/t3/client.py"
  fi
  if [[ -x "$ROOT/scripts/run-t3-exec.sh" ]]; then
    ok "scripts/run-t3-exec.sh present"
  else
    fail "missing executable scripts/run-t3-exec.sh"
  fi
  if grep -q 't3 start' "$ROOT/scripts/northstar" 2>/dev/null; then
    ok "northstar documents t3 start"
  else
    fail "northstar missing t3 start surface"
  fi
  if [[ -f "$ROOT/orchestrator/schemas/t3-usage-snapshot.schema.json" ]]; then
    ok "t3-usage-snapshot.schema.json present"
  else
    fail "missing orchestrator/schemas/t3-usage-snapshot.schema.json"
  fi
  if grep -q 'usage snapshot' "$ROOT/scripts/northstar" 2>/dev/null; then
    ok "northstar documents usage snapshot"
  else
    fail "northstar missing usage snapshot surface"
  fi
  set +e
  usage_out="$(env -u COMPASS_T3_USAGE_ENABLED "$ROOT/scripts/northstar" usage snapshot --t3-home "$ROOT/tests/fixtures/t3-usage/home" 2>&1)"
  usage_rc=$?
  set -e
  if [[ "$usage_rc" -eq 2 && "$usage_out" == *"COMPASS_T3_USAGE_ENABLED"* ]]; then
    ok "usage snapshot fail-closed when COMPASS_T3_USAGE_ENABLED unset"
  else
    fail "usage snapshot should exit 2 mentioning COMPASS_T3_USAGE_ENABLED when unset (rc=$usage_rc)"
  fi
  set +e
  t3_out="$(env -u COMPASS_T3_EXEC_ENABLED "$ROOT/scripts/run-t3-exec.sh" list --repo-root "$ROOT" 2>&1)"
  t3_rc=$?
  set -e
  if [[ "$t3_rc" -eq 2 && "$t3_out" == *"COMPASS_T3_EXEC_ENABLED"* ]]; then
    ok "t3 exec fail-closed when COMPASS_T3_EXEC_ENABLED unset"
  else
    fail "t3 exec should exit 2 mentioning COMPASS_T3_EXEC_ENABLED when unset (rc=$t3_rc)"
  fi
  set +e
  t3_live_out="$(
    env -u COMPASS_T3_EXEC_LIVE COMPASS_T3_EXEC_ENABLED=1 \
      "$ROOT/scripts/run-t3-exec.sh" capabilities --repo-root "$ROOT" 2>&1
  )"
  t3_live_rc=$?
  set -e
  if [[ "$t3_live_rc" -eq 0 && "$t3_live_out" == *"fixture"* ]]; then
    ok "t3 capabilities default to fixture when COMPASS_T3_EXEC_LIVE unset"
  else
    fail "t3 capabilities should be fixture when live gate unset (rc=$t3_live_rc)"
  fi
  if [[ -f "$ROOT/orchestrator/schemas/apify-research-packet.schema.json" ]]; then
    ok "apify-research-packet.schema.json present"
  else
    fail "missing orchestrator/schemas/apify-research-packet.schema.json"
  fi
  if [[ -f "$ROOT/orchestrator/providers/technology_intelligence/apify_file_provider.py" ]]; then
    ok "apify TI file provider present"
  else
    fail "missing orchestrator/providers/technology_intelligence/apify_file_provider.py"
  fi
  if [[ -x "$ROOT/scripts/run-apify.sh" ]]; then
    ok "scripts/run-apify.sh present"
  else
    fail "missing executable scripts/run-apify.sh"
  fi
  if grep -q 'apify search' "$ROOT/scripts/northstar" 2>/dev/null; then
    ok "northstar documents apify search"
  else
    fail "northstar missing apify search surface"
  fi
  if [[ -f "$ROOT/orchestrator/providers/technology_intelligence/fixtures/apify/actors.json" ]]; then
    ok "apify TI fixtures present"
  else
    fail "missing apify TI fixtures"
  fi
  set +e
  apify_out="$(env -u COMPASS_APIFY_ENABLED "$ROOT/scripts/run-apify.sh" list --repo-root "$ROOT" 2>&1)"
  apify_rc=$?
  set -e
  if [[ "$apify_rc" -eq 2 && "$apify_out" == *"COMPASS_APIFY_ENABLED"* ]]; then
    ok "apify fail-closed when COMPASS_APIFY_ENABLED unset"
  else
    fail "apify should exit 2 mentioning COMPASS_APIFY_ENABLED when unset (rc=$apify_rc)"
  fi
  if [[ -f "$ROOT/orchestrator/schemas/scrimba-explainer-packet.schema.json" ]]; then
    ok "scrimba-explainer-packet.schema.json present"
  else
    fail "missing orchestrator/schemas/scrimba-explainer-packet.schema.json"
  fi
  if [[ -f "$ROOT/orchestrator/integrations/scrimba/service.py" ]]; then
    ok "orchestrator/integrations/scrimba present"
  else
    fail "missing orchestrator/integrations/scrimba/service.py"
  fi
  if [[ -x "$ROOT/scripts/run-explain.sh" ]]; then
    ok "scripts/run-explain.sh present"
  else
    fail "missing executable scripts/run-explain.sh"
  fi
  if grep -q 'explain create' "$ROOT/scripts/northstar" 2>/dev/null; then
    ok "northstar documents explain create"
  else
    fail "northstar missing explain create surface"
  fi
  set +e
  explain_out="$(env -u COMPASS_EXPLAIN_ENABLED "$ROOT/scripts/run-explain.sh" list --repo-root "$ROOT" 2>&1)"
  explain_rc=$?
  set -e
  if [[ "$explain_rc" -eq 2 && "$explain_out" == *"COMPASS_EXPLAIN_ENABLED"* ]]; then
    ok "explain fail-closed when COMPASS_EXPLAIN_ENABLED unset"
  else
    fail "explain should exit 2 mentioning COMPASS_EXPLAIN_ENABLED when unset (rc=$explain_rc)"
  fi
  if [[ -f "$ROOT/orchestrator/schemas/workos-identity-packet.schema.json" ]]; then
    ok "workos-identity-packet.schema.json present"
  else
    fail "missing orchestrator/schemas/workos-identity-packet.schema.json"
  fi
  if [[ -f "$ROOT/orchestrator/integrations/workos/service.py" ]]; then
    ok "orchestrator/integrations/workos present"
  else
    fail "missing orchestrator/integrations/workos/service.py"
  fi
  if [[ -x "$ROOT/scripts/run-identity.sh" ]]; then
    ok "scripts/run-identity.sh present"
  else
    fail "missing executable scripts/run-identity.sh"
  fi
  if grep -q 'identity sync' "$ROOT/scripts/northstar" 2>/dev/null; then
    ok "northstar documents identity sync"
  else
    fail "northstar missing identity sync surface"
  fi
  if [[ -f "$ROOT/orchestrator/integrations/workos/fixtures/memberships.json" ]]; then
    ok "workos identity fixtures present"
  else
    fail "missing workos identity fixtures"
  fi
  set +e
  identity_out="$(env -u COMPASS_IDENTITY_ENABLED -u COMPASS_WORKOS_ENABLED "$ROOT/scripts/run-identity.sh" list --repo-root "$ROOT" 2>&1)"
  identity_rc=$?
  set -e
  if [[ "$identity_rc" -eq 2 && "$identity_out" == *"COMPASS_IDENTITY_ENABLED"* ]]; then
    ok "identity fail-closed when COMPASS_IDENTITY_ENABLED unset"
  else
    fail "identity should exit 2 mentioning COMPASS_IDENTITY_ENABLED when unset (rc=$identity_rc)"
  fi
  if [[ -f "$ROOT/orchestrator/schemas/i6-cross-provider-scorecard.schema.json" ]]; then
    ok "i6-cross-provider-scorecard.schema.json present"
  else
    fail "missing orchestrator/schemas/i6-cross-provider-scorecard.schema.json"
  fi
  if [[ -f "$ROOT/orchestrator/integrations/i6/service.py" ]]; then
    ok "orchestrator/integrations/i6 present"
  else
    fail "missing orchestrator/integrations/i6/service.py"
  fi
  if [[ -x "$ROOT/scripts/run-i6-validate.sh" ]]; then
    ok "scripts/run-i6-validate.sh present"
  else
    fail "missing executable scripts/run-i6-validate.sh"
  fi
  if grep -q 'validate integrations' "$ROOT/scripts/northstar" 2>/dev/null; then
    ok "northstar documents validate integrations"
  else
    fail "northstar missing validate integrations surface"
  fi
  set +e
  i6_out="$(env -u COMPASS_I6_VALIDATE_ENABLED "$ROOT/scripts/run-i6-validate.sh" run --repo-root "$ROOT" 2>&1)"
  i6_rc=$?
  set -e
  if [[ "$i6_rc" -eq 2 && "$i6_out" == *"COMPASS_I6_VALIDATE_ENABLED"* ]]; then
    ok "i6 validate fail-closed when COMPASS_I6_VALIDATE_ENABLED unset"
  else
    fail "i6 validate should exit 2 mentioning COMPASS_I6_VALIDATE_ENABLED when unset (rc=$i6_rc)"
  fi
  if [[ -f "$ROOT/orchestrator/schemas/experience-evidence-record.schema.json" ]]; then
    ok "experience-evidence-record.schema.json present"
  else
    fail "missing orchestrator/schemas/experience-evidence-record.schema.json"
  fi
  if [[ -f "$ROOT/orchestrator/xrv/eer.py" ]]; then
    ok "orchestrator/xrv present"
  else
    fail "missing orchestrator/xrv/eer.py"
  fi
  if [[ -x "$ROOT/scripts/run-xrv-eer.sh" ]]; then
    ok "scripts/run-xrv-eer.sh present"
  else
    fail "missing executable scripts/run-xrv-eer.sh"
  fi
  if grep -q 'evidence validate' "$ROOT/scripts/northstar" 2>/dev/null; then
    ok "northstar documents evidence validate"
  else
    fail "northstar missing evidence validate surface"
  fi
  if grep -q 'evidence reconstruct' "$ROOT/scripts/northstar" 2>/dev/null; then
    ok "northstar documents evidence reconstruct"
  else
    fail "northstar missing evidence reconstruct surface"
  fi
  if grep -q 'evidence live-local' "$ROOT/scripts/northstar" 2>/dev/null; then
    ok "northstar documents evidence live-local"
  else
    fail "northstar missing evidence live-local surface"
  fi
  if [[ -x "$ROOT/scripts/run-xrv-live-local.sh" ]]; then
    ok "scripts/run-xrv-live-local.sh present"
  else
    fail "missing executable scripts/run-xrv-live-local.sh"
  fi
  if [[ -f "$ROOT/.agent/evidence/xrv/eer-ops-verified-hermetic.json" ]]; then
    ok "ops-verified hermetic EER fixture present"
  else
    fail "missing .agent/evidence/xrv/eer-ops-verified-hermetic.json"
  fi
  if [[ -x "$ROOT/scripts/verify-bend-ci-var.sh" ]]; then
    ok "scripts/verify-bend-ci-var.sh present"
  else
    fail "missing executable scripts/verify-bend-ci-var.sh"
  fi
  if [[ -f "$ROOT/docs/ops/bend-strict-laws-ci.md" ]]; then
    ok "docs/ops/bend-strict-laws-ci.md present"
  else
    fail "missing docs/ops/bend-strict-laws-ci.md"
  fi
  if grep -q "vars.COMPASS_BEND_STRICT_LAWS_CI == '1'" "$ROOT/.github/workflows/ci.yml" 2>/dev/null; then
    ok "ci.yml gates bend-law-integrity on COMPASS_BEND_STRICT_LAWS_CI"
  else
    fail "ci.yml missing COMPASS_BEND_STRICT_LAWS_CI gate"
  fi
  set +e
  bend_ci_out="$("$ROOT/scripts/verify-bend-ci-var.sh" 2>&1)"
  bend_ci_rc=$?
  set -e
  if [[ "$bend_ci_rc" -eq 0 ]]; then
    ok "verify-bend-ci-var.sh (workflow gate)"
  else
    fail "verify-bend-ci-var.sh failed (rc=$bend_ci_rc)"
  fi
  set +e
  eer_out="$(env -u COMPASS_XRV_EER_ENABLED "$ROOT/scripts/run-xrv-eer.sh" validate --repo-root "$ROOT" 2>&1)"
  eer_rc=$?
  set -e
  if [[ "$eer_rc" -eq 2 && "$eer_out" == *"COMPASS_XRV_EER_ENABLED"* ]]; then
    ok "xrv eer fail-closed when COMPASS_XRV_EER_ENABLED unset"
  else
    fail "xrv eer should exit 2 mentioning COMPASS_XRV_EER_ENABLED when unset (rc=$eer_rc)"
  fi
  set +e
  drift_out="$("$ROOT/scripts/run-xrv-eer.sh" drift --repo-root "$ROOT" 2>&1)"
  drift_rc=$?
  set -e
  if [[ "$drift_rc" -eq 0 ]]; then
    ok "release document drift check clean (VERSION ↔ README)"
  else
    fail "release document drift (VERSION ↔ README): $drift_out"
  fi
  if [[ -f "$ROOT/orchestrator/schemas/xrv-readiness-scorecard.schema.json" ]]; then
    ok "xrv-readiness-scorecard.schema.json present"
  else
    fail "missing orchestrator/schemas/xrv-readiness-scorecard.schema.json"
  fi
  if [[ -f "$ROOT/orchestrator/xrv/readiness.py" ]]; then
    ok "orchestrator/xrv/readiness present"
  else
    fail "missing orchestrator/xrv/readiness.py"
  fi
  if [[ -x "$ROOT/scripts/run-xrv-readiness.sh" ]]; then
    ok "scripts/run-xrv-readiness.sh present"
  else
    fail "missing executable scripts/run-xrv-readiness.sh"
  fi
  if grep -q 'assess readiness' "$ROOT/scripts/northstar" 2>/dev/null; then
    ok "northstar documents assess readiness"
  else
    fail "northstar missing assess readiness surface"
  fi
  set +e
  ready_out="$(env -u COMPASS_XRV_READINESS_ENABLED "$ROOT/scripts/run-xrv-readiness.sh" run --repo-root "$ROOT" 2>&1)"
  ready_rc=$?
  set -e
  if [[ "$ready_rc" -eq 2 && "$ready_out" == *"COMPASS_XRV_READINESS_ENABLED"* ]]; then
    ok "xrv readiness fail-closed when COMPASS_XRV_READINESS_ENABLED unset"
  else
    fail "xrv readiness should exit 2 mentioning COMPASS_XRV_READINESS_ENABLED when unset (rc=$ready_rc)"
  fi
  if [[ -f "$ROOT/orchestrator/schemas/xrv-portfolio-scorecard.schema.json" ]]; then
    ok "xrv-portfolio-scorecard.schema.json present"
  else
    fail "missing orchestrator/schemas/xrv-portfolio-scorecard.schema.json"
  fi
  if [[ -f "$ROOT/orchestrator/xrv/portfolio.py" ]]; then
    ok "orchestrator/xrv/portfolio present"
  else
    fail "missing orchestrator/xrv/portfolio.py"
  fi
  if grep -q 'assess portfolio' "$ROOT/scripts/northstar" 2>/dev/null; then
    ok "northstar documents assess portfolio"
  else
    fail "northstar missing assess portfolio surface"
  fi
  if [[ -f "$ROOT/orchestrator/openui/service.py" ]]; then
    ok "orchestrator/openui present"
  else
    fail "missing orchestrator/openui/service.py"
  fi
  if [[ -x "$ROOT/scripts/run-openui.sh" ]]; then
    ok "scripts/run-openui.sh present"
  else
    fail "missing executable scripts/run-openui.sh"
  fi
  if [[ -f "$ROOT/orchestrator/ui/src/library.ts" && -f "$ROOT/orchestrator/ui/openui.spec.json" ]]; then
    ok "orchestrator/ui Open UI library + spec present"
  else
    fail "missing orchestrator/ui library or openui.spec.json"
  fi
  if [[ -f "$ROOT/.cursor/templates/openui-system-prompt.md" ]]; then
    ok "openui-system-prompt.md present"
  else
    fail "missing .cursor/templates/openui-system-prompt.md"
  fi
  if grep -q 'northstar ui' "$ROOT/scripts/northstar" 2>/dev/null; then
    ok "northstar documents ui surface"
  else
    fail "northstar missing ui surface"
  fi
  set +e
  ou_out="$(env -u COMPASS_OPENUI_ENABLED "$ROOT/scripts/run-openui.sh" emit --surface plan --repo-root "$ROOT" 2>&1)"
  ou_rc=$?
  set -e
  if [[ "$ou_rc" -eq 2 && "$ou_out" == *"COMPASS_OPENUI_ENABLED"* ]]; then
    ok "openui fail-closed when COMPASS_OPENUI_ENABLED unset"
  else
    fail "openui should exit 2 mentioning COMPASS_OPENUI_ENABLED when unset (rc=$ou_rc)"
  fi
  if [[ -f "$ROOT/orchestrator/openui/preview.py" ]]; then
    ok "orchestrator/openui/preview.py present"
  else
    fail "missing orchestrator/openui/preview.py"
  fi
  if [[ -f "$ROOT/orchestrator/ui/preview.sample.html" ]]; then
    ok "orchestrator/ui/preview.sample.html present"
  else
    fail "missing orchestrator/ui/preview.sample.html"
  fi
  if grep -q 'ui preview' "$ROOT/scripts/northstar" 2>/dev/null; then
    ok "northstar documents ui preview"
  else
    fail "northstar missing ui preview surface"
  fi
  set +e
  ou_prev="$(
    cp "$ROOT/IMPLEMENTATION_PLAN.md" "$doctor_tmp/IMPLEMENTATION_PLAN.md" &&
    COMPASS_OPENUI_ENABLED=1 "$ROOT/scripts/run-openui.sh" preview \
      --repo-root "$doctor_tmp" --enable-gates 2>&1
  )"
  ou_prev_rc=$?
  set -e
  if [[ "$ou_prev_rc" -eq 0 && "$ou_prev" == *"preview_written"* ]] &&
     grep -Fq 'PlanApprovalCard' "$doctor_tmp/.agent/ui/plan.openui" &&
     grep -Fq 'Live Open UI surfaces' "$doctor_tmp/.agent/ui/preview.html"; then
    ok "openui preview writes .agent/ui/preview.html"
  else
    fail "openui preview failed (rc=$ou_prev_rc)"
  fi
  if [[ -f "$ROOT/orchestrator/schemas/project-state-snapshot.schema.json" ]]; then
    ok "project-state-snapshot.schema.json present"
  else
    fail "missing orchestrator/schemas/project-state-snapshot.schema.json"
  fi
  if [[ -f "$ROOT/orchestrator/schemas/brain-context-response.schema.json" ]]; then
    ok "brain-context-response.schema.json present"
  else
    fail "missing orchestrator/schemas/brain-context-response.schema.json"
  fi
  if [[ -f "$ROOT/orchestrator/schemas/project-difficulty-assessment.schema.json" ]]; then
    ok "project-difficulty-assessment.schema.json present"
  else
    fail "missing orchestrator/schemas/project-difficulty-assessment.schema.json"
  fi
  if [[ -x "$ROOT/scripts/run-assess.sh" ]]; then
    ok "scripts/run-assess.sh present"
  else
    fail "missing executable scripts/run-assess.sh"
  fi
  set +e
  as_out="$(env -u COMPASS_ASSESS_ENABLED "$ROOT/scripts/run-assess.sh" project --objective test --repo-root "$ROOT" 2>&1)"
  as_rc=$?
  set -e
  if [[ "$as_rc" -eq 2 && "$as_out" == *"COMPASS_ASSESS_ENABLED"* ]]; then
    ok "assess fail-closed when COMPASS_ASSESS_ENABLED unset"
  else
    fail "assess should exit 2 mentioning COMPASS_ASSESS_ENABLED when unset (rc=$as_rc)"
  fi
  if [[ -f "$ROOT/orchestrator/schemas/cycle-state.schema.json" ]]; then
    ok "cycle-state.schema.json present"
  else
    fail "missing orchestrator/schemas/cycle-state.schema.json"
  fi
  if [[ -f "$ROOT/orchestrator/schemas/learning-review.schema.json" ]]; then
    ok "learning-review.schema.json present"
  else
    fail "missing orchestrator/schemas/learning-review.schema.json"
  fi
  if [[ -x "$ROOT/scripts/run-cycle.sh" ]]; then
    ok "scripts/run-cycle.sh present"
  else
    fail "missing executable scripts/run-cycle.sh"
  fi
  set +e
  cy_out="$(env -u COMPASS_CYCLE_ENABLED "$ROOT/scripts/run-cycle.sh" review --repo-root "$ROOT" 2>&1)"
  cy_rc=$?
  set -e
  if [[ "$cy_rc" -eq 2 && "$cy_out" == *"COMPASS_CYCLE_ENABLED"* ]]; then
    ok "cycle fail-closed when COMPASS_CYCLE_ENABLED unset"
  else
    fail "cycle should exit 2 mentioning COMPASS_CYCLE_ENABLED when unset (rc=$cy_rc)"
  fi
  if [[ -f "$ROOT/orchestrator/schemas/model-route-proposal.schema.json" ]]; then
    ok "model-route-proposal.schema.json present"
  else
    fail "missing orchestrator/schemas/model-route-proposal.schema.json"
  fi
  if [[ -f "$ROOT/orchestrator/schemas/model-route-eval-report.schema.json" ]]; then
    ok "model-route-eval-report.schema.json present"
  else
    fail "missing orchestrator/schemas/model-route-eval-report.schema.json"
  fi
  if [[ -x "$ROOT/scripts/run-model-route.sh" ]]; then
    ok "scripts/run-model-route.sh present"
  else
    fail "missing executable scripts/run-model-route.sh"
  fi
  set +e
  rt_out="$(env -u COMPASS_ROUTE_ENABLED "$ROOT/scripts/run-model-route.sh" evaluate --repo-root "$ROOT" 2>&1)"
  rt_rc=$?
  set -e
  if [[ "$rt_rc" -eq 2 && "$rt_out" == *"COMPASS_ROUTE_ENABLED"* ]]; then
    ok "model-route fail-closed when COMPASS_ROUTE_ENABLED unset"
  else
    fail "model-route should exit 2 mentioning COMPASS_ROUTE_ENABLED when unset (rc=$rt_rc)"
  fi
  if [[ -f "$ROOT/orchestrator/schemas/rea-evidence-packet.schema.json" ]]; then
    ok "rea-evidence-packet.schema.json present"
  else
    fail "missing orchestrator/schemas/rea-evidence-packet.schema.json"
  fi
  if [[ -x "$ROOT/scripts/run-rea.sh" ]]; then
    ok "scripts/run-rea.sh present"
  else
    fail "missing executable scripts/run-rea.sh"
  fi
  set +e
  rea_out="$(env -u COMPASS_REA_ENABLED "$ROOT/scripts/run-rea.sh" investigate --target /tmp/x --question test --repo-root "$ROOT" 2>&1)"
  rea_rc=$?
  set -e
  if [[ "$rea_rc" -eq 2 && "$rea_out" == *"COMPASS_REA_ENABLED"* ]]; then
    ok "rea fail-closed when COMPASS_REA_ENABLED unset"
  else
    fail "rea should exit 2 mentioning COMPASS_REA_ENABLED when unset (rc=$rea_rc)"
  fi
  if [[ -f "$ROOT/orchestrator/schemas/training-export-manifest.schema.json" ]]; then
    ok "training-export-manifest.schema.json present"
  else
    fail "missing orchestrator/schemas/training-export-manifest.schema.json"
  fi
  if [[ -f "$ROOT/orchestrator/schemas/training-export-review.schema.json" ]]; then
    ok "training-export-review.schema.json present"
  else
    fail "missing orchestrator/schemas/training-export-review.schema.json"
  fi
  if [[ -x "$ROOT/scripts/run-train-bridge.sh" ]]; then
    ok "scripts/run-train-bridge.sh present"
  else
    fail "missing executable scripts/run-train-bridge.sh"
  fi
  set +e
  train_out="$(env -u COMPASS_TRAIN_BRIDGE_ENABLED "$ROOT/scripts/run-train-bridge.sh" export --from experiences --repo-root "$ROOT" 2>&1)"
  train_rc=$?
  set -e
  if [[ "$train_rc" -eq 2 && "$train_out" == *"COMPASS_TRAIN_BRIDGE_ENABLED"* ]]; then
    ok "train fail-closed when COMPASS_TRAIN_BRIDGE_ENABLED unset"
  else
    fail "train should exit 2 mentioning COMPASS_TRAIN_BRIDGE_ENABLED when unset (rc=$train_rc)"
  fi
  if [[ -f "$ROOT/orchestrator/schemas/e2e-cognitive-core-report.schema.json" ]]; then
    ok "e2e-cognitive-core-report.schema.json present"
  else
    fail "missing orchestrator/schemas/e2e-cognitive-core-report.schema.json"
  fi
  if [[ -x "$ROOT/scripts/run-cognitive-core-e2e.sh" ]]; then
    ok "scripts/run-cognitive-core-e2e.sh present"
  else
    fail "missing executable scripts/run-cognitive-core-e2e.sh"
  fi
  set +e
  e2e_out="$(env -u COMPASS_BRAIN_ENABLED -u COMPASS_ASSESS_ENABLED -u COMPASS_CYCLE_ENABLED -u COMPASS_ROUTE_ENABLED -u COMPASS_REA_ENABLED -u COMPASS_TRAIN_BRIDGE_ENABLED "$ROOT/scripts/run-cognitive-core-e2e.sh" --repo-root "$ROOT" 2>&1)"
  e2e_rc=$?
  set -e
  if [[ "$e2e_rc" -eq 2 && "$e2e_out" == *"COMPASS_"* ]]; then
    ok "cognitive e2e fail-closed when COMPASS_* gates unset"
  else
    fail "cognitive e2e should exit 2 mentioning COMPASS_* when gates unset (rc=$e2e_rc)"
  fi
  if [[ -f "$ROOT/.agent/training-exports/.gitkeep" ]]; then
    ok ".agent/training-exports layout"
  else
    fail "missing .agent/training-exports/.gitkeep"
  fi
  if [[ -f "$ROOT/.agent/project-state/snapshots/.gitkeep" ]]; then
    ok ".agent/project-state/snapshots layout"
  else
    fail "missing .agent/project-state/snapshots/.gitkeep"
  fi
  if [[ -x "$ROOT/scripts/run-brain.sh" ]]; then
    ok "scripts/run-brain.sh present"
  else
    fail "missing executable scripts/run-brain.sh"
  fi
  # Fail-closed smoke: brain must refuse when enable flag is unset (exit 2).
  set +e
  br_out="$(env -u COMPASS_BRAIN_ENABLED "$ROOT/scripts/run-brain.sh" sync --repo-root "$ROOT" 2>&1)"
  br_rc=$?
  set -e
  if [[ "$br_rc" -eq 2 && "$br_out" == *"COMPASS_BRAIN_ENABLED"* ]]; then
    ok "brain fail-closed when COMPASS_BRAIN_ENABLED unset"
  else
    fail "brain should exit 2 mentioning COMPASS_BRAIN_ENABLED when unset (rc=$br_rc)"
  fi
  set +e
  br_ctx_out="$(env -u COMPASS_BRAIN_ENABLED "$ROOT/scripts/run-brain.sh" context --query test --repo-root "$ROOT" 2>&1)"
  br_ctx_rc=$?
  set -e
  if [[ "$br_ctx_rc" -eq 2 && "$br_ctx_out" == *"COMPASS_BRAIN_ENABLED"* ]]; then
    ok "brain context fail-closed when COMPASS_BRAIN_ENABLED unset"
  else
    fail "brain context should exit 2 mentioning COMPASS_BRAIN_ENABLED when unset (rc=$br_ctx_rc)"
  fi
  set +e
  br_mem_out="$(env -u COMPASS_SESSION_MEMORY_ENABLED COMPASS_BRAIN_ENABLED=1 "$ROOT/scripts/run-brain.sh" memory search --query test --repo-root "$ROOT" 2>&1)"
  br_mem_rc=$?
  set -e
  if [[ "$br_mem_rc" -eq 2 && "$br_mem_out" == *"COMPASS_SESSION_MEMORY_ENABLED"* ]]; then
    ok "brain memory fail-closed when COMPASS_SESSION_MEMORY_ENABLED unset"
  else
    fail "brain memory should exit 2 mentioning COMPASS_SESSION_MEMORY_ENABLED when unset (rc=$br_mem_rc)"
  fi
  if [[ -f "$ROOT/orchestrator/schemas/session-observation.schema.json" ]]; then
    ok "session-observation.schema.json present"
  else
    fail "missing orchestrator/schemas/session-observation.schema.json"
  fi
  if [[ -f "$ROOT/.cursor/skills/design-before-plan/SKILL.md" ]]; then
    ok "design-before-plan Skill present"
  else
    fail "missing .cursor/skills/design-before-plan/SKILL.md"
  fi
  if [[ -f "$ROOT/.cursor/skills/verification-before-completion/SKILL.md" ]]; then
    ok "verification-before-completion Skill present"
  else
    fail "missing .cursor/skills/verification-before-completion/SKILL.md"
  fi
  if [[ -f "$ROOT/.cursor/skills/post-merge-wave-continue/SKILL.md" ]]; then
    ok "post-merge-wave-continue Skill present"
  else
    fail "missing .cursor/skills/post-merge-wave-continue/SKILL.md"
  fi
  if [[ -x "$ROOT/scripts/run-plan-waves.sh" ]]; then
    ok "scripts/run-plan-waves.sh present"
  else
    fail "missing executable scripts/run-plan-waves.sh"
  fi
  if [[ -f "$ROOT/orchestrator/schemas/wave-ledger.schema.json" ]]; then
    ok "wave-ledger.schema.json present"
  else
    fail "missing orchestrator/schemas/wave-ledger.schema.json"
  fi
  if grep -q 'plan)' "$ROOT/scripts/northstar" && grep -q 'run-plan-waves.sh' "$ROOT/scripts/northstar"; then
    ok "northstar plan waves dispatch present"
  else
    fail "scripts/northstar missing plan waves dispatch"
  fi
  if [[ -f "$ROOT/.cursor/commands/design-feature.md" ]]; then
    ok "design-feature command present"
  else
    fail "missing .cursor/commands/design-feature.md"
  fi
  if [[ -f "$ROOT/orchestrator/schemas/scope-ledger.schema.json" ]]; then
    ok "scope-ledger.schema.json present"
  else
    fail "missing orchestrator/schemas/scope-ledger.schema.json"
  fi
  if [[ -f "$ROOT/.cursor/skills/project-overseer/SKILL.md" ]]; then
    ok "project-overseer Skill present"
  else
    fail "missing .cursor/skills/project-overseer/SKILL.md"
  fi
  if [[ -f "$ROOT/.cursor/agents/project-overseer.md" ]]; then
    ok "project-overseer agent present"
  else
    fail "missing .cursor/agents/project-overseer.md"
  fi
  if [[ -f "$ROOT/orchestrator/schemas/execution-provenance.schema.json" ]]; then
    ok "execution-provenance.schema.json present"
  else
    fail "missing orchestrator/schemas/execution-provenance.schema.json"
  fi
  if [[ -f "$ROOT/orchestrator/schemas/behavior-exemplar.schema.json" ]]; then
    ok "behavior-exemplar.schema.json present"
  else
    fail "missing orchestrator/schemas/behavior-exemplar.schema.json"
  fi
  if [[ -f "$ROOT/.agent/evaluations/behavior/provenance/.gitkeep" ]]; then
    ok ".agent/evaluations/behavior/provenance layout"
  else
    fail "missing .agent/evaluations/behavior/provenance/.gitkeep"
  fi
  if [[ -f "$ROOT/.agent/examples/positive/.gitkeep" && -f "$ROOT/.agent/examples/negative/.gitkeep" ]]; then
    ok ".agent/examples positive/negative layout"
  else
    fail "missing .agent/examples/{positive,negative}/.gitkeep"
  fi
  if [[ -x "$ROOT/scripts/run-provenance.sh" ]]; then
    ok "scripts/run-provenance.sh present"
  else
    fail "missing executable scripts/run-provenance.sh"
  fi
  set +e
  prov_out="$(env -u COMPASS_PROVENANCE_ENABLED "$ROOT/scripts/run-provenance.sh" list --repo-root "$ROOT" 2>&1)"
  prov_rc=$?
  set -e
  if [[ "$prov_rc" -eq 2 && "$prov_out" == *"COMPASS_PROVENANCE_ENABLED"* ]]; then
    ok "provenance fail-closed when COMPASS_PROVENANCE_ENABLED unset"
  else
    fail "provenance should exit 2 mentioning COMPASS_PROVENANCE_ENABLED when unset (rc=$prov_rc)"
  fi
  if [[ -f "$ROOT/orchestrator/schemas/sim-attempt.schema.json" ]]; then
    ok "sim-attempt.schema.json present"
  else
    fail "missing orchestrator/schemas/sim-attempt.schema.json"
  fi
  if [[ -f "$ROOT/.agent/attempts/.gitkeep" ]]; then
    ok ".agent/attempts layout"
  else
    fail "missing .agent/attempts/.gitkeep"
  fi
  if [[ -x "$ROOT/scripts/run-attempts.sh" ]]; then
    ok "scripts/run-attempts.sh present"
  else
    fail "missing executable scripts/run-attempts.sh"
  fi
  set +e
  att_out="$(env -u COMPASS_ATTEMPTS_ENABLED "$ROOT/scripts/run-attempts.sh" append --problem-id x --problem-hypothesis y --candidate-change z --rationale r --prediction p --observed-outcome o --disposition reject --repo-root "$ROOT" 2>&1)"
  att_rc=$?
  set -e
  if [[ "$att_rc" -eq 2 && "$att_out" == *"COMPASS_ATTEMPTS_ENABLED"* ]]; then
    ok "attempts append fail-closed when COMPASS_ATTEMPTS_ENABLED unset"
  else
    fail "attempts append should exit 2 mentioning COMPASS_ATTEMPTS_ENABLED when unset (rc=$att_rc)"
  fi
  set +e
  att_list_out="$("$ROOT/scripts/run-attempts.sh" list --repo-root "$ROOT" 2>&1)"
  att_list_rc=$?
  set -e
  if [[ "$att_list_rc" -eq 0 && "$att_list_out" == *'"status": "ok"'* ]]; then
    ok "attempts list ungated"
  else
    fail "attempts list should succeed ungated (rc=$att_list_rc)"
  fi
  if [[ -f "$ROOT/scripts/run-evaluation.sh" ]]; then
    ok "scripts/run-evaluation.sh present"
  else
    fail "missing scripts/run-evaluation.sh"
  fi
  if [[ -f "$ROOT/.agent/routing/proposals/.gitkeep" ]]; then
    ok ".agent/routing/proposals layout"
  else
    fail "missing .agent/routing/proposals/.gitkeep"
  fi
  if [[ -f "$ROOT/.agent/routing/applied/.gitkeep" ]]; then
    ok ".agent/routing/applied layout"
  else
    fail "missing .agent/routing/applied/.gitkeep"
  fi
  if [[ -f "$ROOT/.agent/agents/proficiency/.gitkeep" ]]; then
    ok ".agent/agents/proficiency layout"
  else
    fail "missing .agent/agents/proficiency/.gitkeep"
  fi
  if [[ -f "$ROOT/.agent/agents/promotions/.gitkeep" ]]; then
    ok ".agent/agents/promotions layout"
  else
    fail "missing .agent/agents/promotions/.gitkeep"
  fi
  if [[ -f "$ROOT/orchestrator/matcher/weights.json" ]]; then
    ok "matcher weights.json"
  else
    fail "missing orchestrator/matcher/weights.json"
  fi
  if [[ -x "$ROOT/scripts/propose-persistent-role.sh" ]]; then
    ok "propose-persistent-role.sh"
  else
    fail "missing executable scripts/propose-persistent-role.sh"
  fi
  if [[ -x "$ROOT/scripts/apply-routing-proposal.sh" ]]; then
    ok "apply-routing-proposal.sh"
  else
    fail "missing executable scripts/apply-routing-proposal.sh"
  fi
  if [[ -x "$ROOT/scripts/propose-context-selection.sh" ]]; then
    ok "propose-context-selection.sh"
  else
    fail "missing executable scripts/propose-context-selection.sh"
  fi
  if [[ -x "$ROOT/scripts/apply-context-selection-proposal.sh" ]]; then
    ok "apply-context-selection-proposal.sh"
  else
    fail "missing executable scripts/apply-context-selection-proposal.sh"
  fi
  if [[ -x "$ROOT/scripts/run-sandbox-release-smokes.sh" ]]; then
    ok "run-sandbox-release-smokes.sh"
  else
    fail "missing executable scripts/run-sandbox-release-smokes.sh"
  fi
  if [[ -x "$ROOT/scripts/validate-sandbox-release-smokes.sh" ]]; then
    ok "validate-sandbox-release-smokes.sh"
  else
    fail "missing executable scripts/validate-sandbox-release-smokes.sh"
  fi
  if [[ -x "$ROOT/scripts/run-northstar-routine.sh" ]]; then
    ok "run-northstar-routine.sh"
  else
    fail "missing executable scripts/run-northstar-routine.sh"
  fi
  if [[ -x "$ROOT/scripts/serve-northstar-ingress.sh" ]]; then
    ok "serve-northstar-ingress.sh"
  else
    fail "missing executable scripts/serve-northstar-ingress.sh"
  fi
  if [[ -x "$ROOT/scripts/example-design-repo-scorecard.sh" ]]; then
    ok "example-design-repo-scorecard.sh"
  else
    fail "missing executable scripts/example-design-repo-scorecard.sh"
  fi
  if [[ -x "$ROOT/scripts/northstar" ]]; then
    ok "northstar launcher"
  else
    fail "missing executable scripts/northstar"
  fi
  # Buffer help once to a file — piping northstar help into grep -q under pipefail
  # causes intermittent SIGPIPE when grep exits early on a match.
  HELP_TMP="$(mktemp "${TMPDIR:-/tmp}/northstar-help.XXXXXX")"
  if ! "$ROOT/scripts/northstar" help >"$HELP_TMP" 2>/dev/null; then
    rm -f "$HELP_TMP"
    fail "northstar help exited non-zero"
  elif [[ ! -s "$HELP_TMP" ]]; then
    rm -f "$HELP_TMP"
    fail "northstar help produced no output"
  else
    if grep -q 'Surfaces (one-line purpose)' "$HELP_TMP"; then
      ok "northstar help surface map"
    else
      fail "northstar help missing Surfaces map (C1)"
    fi
    for surface in skills review intent outcomes repair precision context; do
      if grep -Eq "^  ${surface}[[:space:]]" "$HELP_TMP"; then
        ok "northstar help lists ${surface}"
      else
        fail "northstar help missing surface: ${surface}"
      fi
    done
    if grep -q 'docs/INDEX.md' "$HELP_TMP"; then
      ok "northstar help points to docs/INDEX.md"
    else
      fail "northstar help missing docs/INDEX.md pointer"
    fi
    rm -f "$HELP_TMP"
  fi
  if [[ -f "$ROOT/docs/INDEX.md" ]]; then
    ok "docs/INDEX.md"
  else
    fail "missing docs/INDEX.md"
  fi
  if [[ -f "$ROOT/templates/docs/INDEX.md" ]]; then
    ok "templates/docs/INDEX.md (product-scoped)"
  else
    fail "missing templates/docs/INDEX.md"
  fi
  if grep -q 'Control vs product' "$ROOT/docs/INDEX.md" 2>/dev/null; then
    ok "docs/INDEX.md control vs product section"
  else
    fail "docs/INDEX.md missing Control vs product section"
  fi
  if grep -q 'product install' "$ROOT/templates/docs/INDEX.md" 2>/dev/null; then
    ok "product INDEX marks product install scope"
  else
    fail "templates/docs/INDEX.md missing product install scope marker"
  fi
  if grep -q 'Does NOT copy control-repo scripts' "$ROOT/scripts/install.sh" 2>/dev/null; then
    ok "install.sh control-script boundary help"
  else
    fail "install.sh missing control-script boundary help"
  fi
  if grep -q 'templates/docs/INDEX.md' "$ROOT/scripts/install.sh" 2>/dev/null; then
    ok "install.sh uses product-scoped INDEX template"
  else
    fail "install.sh must copy templates/docs/INDEX.md (not control docs/INDEX.md)"
  fi
  if grep -q 'What install does (and does not)' "$ROOT/docs/PRODUCT_ONBOARDING.md" 2>/dev/null; then
    ok "PRODUCT_ONBOARDING control vs product"
  else
    fail "PRODUCT_ONBOARDING.md missing install boundary section"
  fi
  if [[ -x "$ROOT/scripts/sync-skill-learning-ledger.sh" ]]; then
    ok "sync-skill-learning-ledger.sh"
  else
    fail "missing executable scripts/sync-skill-learning-ledger.sh"
  fi
  if [[ -x "$ROOT/scripts/score-agent-routing.sh" ]]; then
    ok "score-agent-routing.sh"
  else
    fail "missing executable scripts/score-agent-routing.sh"
  fi
  if [[ -x "$ROOT/scripts/run-code-review.sh" ]]; then
    ok "run-code-review.sh"
  else
    fail "missing executable scripts/run-code-review.sh"
  fi
  if [[ -f "$ROOT/orchestrator/review/specialists.py" ]]; then
    ok "review specialists composition module"
  else
    fail "missing orchestrator/review/specialists.py"
  fi
  if [[ -f "$ROOT/orchestrator/review/intent.py" ]]; then
    ok "review intent pack module"
  else
    fail "missing orchestrator/review/intent.py"
  fi
  if [[ -f "$ROOT/orchestrator/review/github_draft.py" ]]; then
    ok "review github draft module"
  else
    fail "missing orchestrator/review/github_draft.py"
  fi
  if [[ -f "$ROOT/orchestrator/review/outcomes.py" ]]; then
    ok "review finding outcomes module"
  else
    fail "missing orchestrator/review/outcomes.py"
  fi
  if [[ -f "$ROOT/orchestrator/repair/loop.py" ]]; then
    ok "repair loop module"
  else
    fail "missing orchestrator/repair/loop.py"
  fi
  if [[ -f "$ROOT/orchestrator/review/precision.py" ]]; then
    ok "review precision ledger module"
  else
    fail "missing orchestrator/review/precision.py"
  fi
  if [[ -f "$ROOT/orchestrator/schemas/code-review-report.schema.json" ]]; then
    ok "code-review-report schema"
  else
    fail "missing orchestrator/schemas/code-review-report.schema.json"
  fi
  if [[ -f "$ROOT/orchestrator/schemas/intent-pack.schema.json" ]]; then
    ok "intent-pack schema"
  else
    fail "missing orchestrator/schemas/intent-pack.schema.json"
  fi
  if [[ -f "$ROOT/orchestrator/schemas/github-allowlist.schema.json" ]]; then
    ok "github-allowlist schema"
  else
    fail "missing orchestrator/schemas/github-allowlist.schema.json"
  fi
  if [[ -f "$ROOT/orchestrator/schemas/agentic-security-allowlist.schema.json" ]]; then
    ok "agentic-security-allowlist schema"
  else
    fail "missing orchestrator/schemas/agentic-security-allowlist.schema.json"
  fi
  if [[ -f "$ROOT/orchestrator/schemas/finding-outcome.schema.json" ]]; then
    ok "finding-outcome schema"
  else
    fail "missing orchestrator/schemas/finding-outcome.schema.json"
  fi
  if [[ -f "$ROOT/orchestrator/schemas/repair-run.schema.json" ]]; then
    ok "repair-run schema"
  else
    fail "missing orchestrator/schemas/repair-run.schema.json"
  fi
  if [[ -f "$ROOT/orchestrator/schemas/precision-ledger.schema.json" ]]; then
    ok "precision-ledger schema"
  else
    fail "missing orchestrator/schemas/precision-ledger.schema.json"
  fi
  if [[ -f "$ROOT/templates/docs/INTENT_PACK.md" ]]; then
    ok "INTENT_PACK.md template"
  else
    fail "missing templates/docs/INTENT_PACK.md"
  fi
  if [[ -f "$ROOT/templates/agent/review/github-allowlist.yml" ]]; then
    ok "github-allowlist template"
  else
    fail "missing templates/agent/review/github-allowlist.yml"
  fi
  if [[ -f "$ROOT/templates/agent/review/agentic-security-allowlist.yml" ]]; then
    ok "agentic-security-allowlist template"
  else
    fail "missing templates/agent/review/agentic-security-allowlist.yml"
  fi
  if [[ -x "$ROOT/scripts/ingest-agentic-security.sh" ]]; then
    ok "ingest-agentic-security.sh"
  else
    fail "missing executable scripts/ingest-agentic-security.sh"
  fi
  if grep -q 'Acceptance Criteria' "$ROOT/templates/docs/IMPLEMENTATION_PLAN.md" 2>/dev/null; then
    ok "IMPLEMENTATION_PLAN.md intent sections"
  else
    fail "templates/docs/IMPLEMENTATION_PLAN.md missing Acceptance Criteria"
  fi
  if [[ -x "$ROOT/scripts/export-intent-from-linear.sh" ]]; then
    ok "export-intent-from-linear.sh"
  else
    fail "missing executable scripts/export-intent-from-linear.sh"
  fi
  if [[ -x "$ROOT/scripts/record-finding-outcomes.sh" ]]; then
    ok "record-finding-outcomes.sh"
  else
    fail "missing executable scripts/record-finding-outcomes.sh"
  fi
  if [[ -x "$ROOT/scripts/start-repair-loop.sh" ]]; then
    ok "start-repair-loop.sh"
  else
    fail "missing executable scripts/start-repair-loop.sh"
  fi
  if grep -q -- '--open-draft-pr' "$ROOT/scripts/start-repair-loop.sh" 2>/dev/null; then
    ok "start-repair-loop documents --open-draft-pr"
  else
    fail "start-repair-loop missing --open-draft-pr"
  fi
  if grep -q 'submit_prepared' "$ROOT/orchestrator/repair/loop.py" 2>/dev/null; then
    ok "repair loop reaches submit_prepared"
  else
    fail "repair loop missing submit_prepared stage"
  fi
  if [[ -x "$ROOT/scripts/aggregate-precision-ledger.sh" ]]; then
    ok "aggregate-precision-ledger.sh"
  else
    fail "missing executable scripts/aggregate-precision-ledger.sh"
  fi
  if [[ -f "$ROOT/orchestrator/reference-profiles/code-reviewer.json" ]]; then
    ok "code-reviewer reference profile"
  else
    fail "missing orchestrator/reference-profiles/code-reviewer.json"
  fi
  if PYTHONPATH="$ROOT" python3 -c "import orchestrator.integrations.ingress" 2>/dev/null; then
    ok "orchestrator.integrations.ingress import"
  else
    fail "orchestrator.integrations.ingress import failed"
  fi
  if [[ -x "$ROOT/scripts/reconcile-northstar-run.sh" ]]; then
    ok "reconcile-northstar-run.sh"
  else
    fail "missing executable scripts/reconcile-northstar-run.sh"
  fi
  if [[ -f "$ROOT/orchestrator/release/sandbox_smokes.py" ]]; then
    ok "sandbox release smokes module"
  else
    fail "missing orchestrator/release/sandbox_smokes.py"
  fi
  if [[ -f "$ROOT/.agent/knowledge/.gitkeep" ]]; then
    ok ".agent/knowledge layout"
  else
    fail "missing .agent/knowledge/.gitkeep"
  fi
  if [[ -x "$ROOT/scripts/ingest-knowledge.sh" ]]; then
    ok "ingest-knowledge.sh"
  else
    fail "missing executable scripts/ingest-knowledge.sh"
  fi
  if [[ -x "$ROOT/scripts/ingest-notion-live.sh" ]]; then
    ok "ingest-notion-live.sh"
  else
    fail "missing executable scripts/ingest-notion-live.sh"
  fi
  if [[ -x "$ROOT/scripts/query-knowledge.sh" ]]; then
    ok "query-knowledge.sh"
  else
    fail "missing executable scripts/query-knowledge.sh"
  fi
  if [[ -x "$ROOT/scripts/rebuild-knowledge-vector-index.sh" ]]; then
    ok "rebuild-knowledge-vector-index.sh"
  else
    fail "missing executable scripts/rebuild-knowledge-vector-index.sh"
  fi
  if [[ -x "$ROOT/scripts/rebuild-knowledge-embedding-index.sh" ]]; then
    ok "rebuild-knowledge-embedding-index.sh"
  else
    fail "missing executable scripts/rebuild-knowledge-embedding-index.sh"
  fi
  if [[ -x "$ROOT/scripts/refresh-ti-cache.sh" ]]; then
    ok "refresh-ti-cache.sh"
  else
    fail "missing executable scripts/refresh-ti-cache.sh"
  fi
  if [[ -f "$ROOT/.agent/intelligence/.gitkeep" ]]; then
    ok ".agent/intelligence layout"
  else
    fail "missing .agent/intelligence/.gitkeep"
  fi
  if [[ -f "$ROOT/.agent/capabilities/compiled/.gitkeep" ]]; then
    ok ".agent/capabilities/compiled layout"
  else
    fail "missing .agent/capabilities/compiled/.gitkeep"
  fi
  if [[ -d "$ROOT/tests/fixtures/planning" ]]; then
    fixture_count="$(find "$ROOT/tests/fixtures/planning" -maxdepth 1 -name '*.json' | wc -l | tr -d ' ')"
    if [[ "$fixture_count" -ge 6 ]]; then
      ok "planning fixtures ($fixture_count)"
    else
      fail "expected at least 6 planning fixtures, found $fixture_count"
    fi
  else
    fail "missing tests/fixtures/planning"
  fi
  if [[ -f "$ROOT/.github/workflows/ci.yml" ]]; then
    ok "control CI workflow"
  else
    fail "missing .github/workflows/ci.yml"
  fi
  COMMANDS=(
    initialize-project.md
    plan-feature.md
    implement-approved-plan.md
    validate-change.md
    prepare-pr.md
    close-workstream.md
  )
  for c in "${COMMANDS[@]}"; do
    if [[ -f "$ROOT/.cursor/commands/$c" ]]; then
      ok "command $c"
    else
      fail "missing command .cursor/commands/$c"
    fi
  done
  if [[ -f "$ROOT/docs/EVIDENCE_MATRIX.md" ]]; then
    ok "docs/EVIDENCE_MATRIX.md"
  else
    fail "missing docs/EVIDENCE_MATRIX.md"
  fi
  if [[ -f "$ROOT/docs/integrations/multi-runtime-agents.md" ]]; then
    ok "docs/integrations/multi-runtime-agents.md"
  else
    fail "missing docs/integrations/multi-runtime-agents.md"
  fi
  if [[ -f "$ROOT/docs/integrations/technology-intelligence.md" ]]; then
    ok "docs/integrations/technology-intelligence.md"
  else
    fail "missing docs/integrations/technology-intelligence.md"
  fi
  if [[ -f "$ROOT/orchestrator/providers/technology_intelligence/validate.py" ]]; then
    ok "TI candidate validation"
  else
    fail "missing orchestrator/providers/technology_intelligence/validate.py"
  fi
  if [[ -f "$ROOT/templates/docs/CLAUDE.md" ]]; then
    ok "template CLAUDE.md"
  else
    fail "missing templates/docs/CLAUDE.md"
  fi
  if [[ -f "$ROOT/.cursor/hooks.json" ]]; then
    if command -v python3 >/dev/null 2>&1; then
      if python3 - "$ROOT/.cursor/hooks.json" <<'PY'
import json, sys
path = sys.argv[1]
data = json.load(open(path))
critical = {
    ".cursor/hooks/secret-protection.sh": True,
    ".cursor/hooks/protected-branch.sh": True,
    ".cursor/hooks/plan-approval-check.sh": True,
}
soft = {
    ".cursor/hooks/branch-name-validation.sh": False,
    ".cursor/hooks/pre-commit-formatting.sh": False,
    ".cursor/hooks/pre-push-tests.sh": False,
    ".cursor/hooks/pr-evidence-validation.sh": False,
}
entries = []
for group in data.get("hooks", {}).values():
    for item in group:
        entries.append(item)
by_cmd = {e.get("command"): e.get("failClosed") for e in entries}
errors = []
for cmd, expected in critical.items():
    if by_cmd.get(cmd) is not True:
        errors.append(f"{cmd} expected failClosed true got {by_cmd.get(cmd)!r}")
for cmd, expected in soft.items():
    if by_cmd.get(cmd) is not False:
        errors.append(f"{cmd} expected failClosed false got {by_cmd.get(cmd)!r}")
if errors:
    print("; ".join(errors))
    sys.exit(1)
PY
      then
        ok "hooks.json failClosed policy"
      else
        fail "hooks.json failClosed policy"
      fi
    else
      warn "skip failClosed policy check (no python3)"
    fi
  fi
  if [[ -x "$ROOT/scripts/install.sh" || -f "$ROOT/scripts/install.sh" ]]; then
    ok "scripts/install.sh present"
  else
    fail "scripts/install.sh missing"
  fi
  if [[ -f "$ROOT/scripts/doctor.sh" ]]; then
    ok "scripts/doctor.sh present"
  else
    fail "scripts/doctor.sh missing"
  fi
  if [[ -f "$ROOT/scripts/update.sh" ]]; then
    ok "scripts/update.sh present"
  else
    fail "scripts/update.sh missing"
  fi
  if [[ -f "$ROOT/scripts/uninstall.sh" ]]; then
    ok "scripts/uninstall.sh present"
  else
    fail "scripts/uninstall.sh missing"
  fi
fi

# Installed product: budgets directory expected after install/update
if [[ -f "$ROOT/.agent/COMPASS_VERSION" ]]; then
  if [[ -d "$ROOT/.agent/budgets" ]]; then
    ok ".agent/budgets directory"
  else
    fail "missing .agent/budgets (re-run update/install)"
  fi
fi

echo
if [[ "$errors" -gt 0 ]]; then
  echo "Doctor failed: $errors error(s), $warnings warning(s)"
  exit 1
fi

echo "Doctor passed: 0 errors, $warnings warning(s)"
exit 0
