#!/usr/bin/env bash
# tests/evals/run.sh — Deterministic harness sensor evals (no LLM-in-CI).
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
PASS=0
FAIL=0

assert_true() {
  local name="$1"
  shift
  if "$@"; then
    echo "PASS: $name"
    PASS=$((PASS + 1))
  else
    echo "FAIL: $name" >&2
    FAIL=$((FAIL + 1))
  fi
}

assert_contains() {
  local name="$1" needle="$2" haystack="$3"
  if grep -Eq -- "$needle" <<< "$haystack"; then
    echo "PASS: $name"
    PASS=$((PASS + 1))
  else
    echo "FAIL: $name (missing '$needle')" >&2
    FAIL=$((FAIL + 1))
  fi
}

# An early grep match must pass even when the remaining output exceeds a pipe buffer.
assert_contains "early match in large output" '^MATCH$' "$(awk 'BEGIN { print "MATCH"; for (i=0; i<90000; i++) print "remaining data" }')"

chmod +x "$ROOT/.cursor/hooks/"*.sh "$ROOT/scripts/"*.sh 2>/dev/null || true

echo "=== eval: failClosed policy ==="
out="$(python3 - "$ROOT/.cursor/hooks.json" <<'PY'
import json, sys
data = json.load(open(sys.argv[1]))
entries = [e for group in data.get("hooks", {}).values() for e in group]
by = {e.get("command"): e.get("failClosed") for e in entries}
critical = [
  ".cursor/hooks/secret-protection.sh",
  ".cursor/hooks/protected-branch.sh",
  ".cursor/hooks/plan-approval-check.sh",
]
soft = [
  ".cursor/hooks/branch-name-validation.sh",
  ".cursor/hooks/pre-commit-formatting.sh",
  ".cursor/hooks/pre-push-tests.sh",
  ".cursor/hooks/pr-evidence-validation.sh",
]
ok = all(by.get(c) is True for c in critical) and all(by.get(c) is False for c in soft)
print("ok" if ok else "bad")
sys.exit(0 if ok else 1)
PY
)" || true
assert_contains "failClosed critical/soft split" '^ok$' "$(echo "$out" | head -n1)"

echo "=== eval: plan-approval DRAFT vs APPROVED ==="
TMP="$(mktemp -d "${TMPDIR:-/tmp}/compass-eval-XXXXXX")"
cleanup() { rm -rf "$TMP"; }
trap cleanup EXIT
git -C "$TMP" init -q
git -C "$TMP" checkout -b feature/eval -q 2>/dev/null || true
echo x > "$TMP/f"
git -C "$TMP" add f
git -C "$TMP" -c user.email=t@t.com -c user.name=t commit -q -m init
(
  cd "$TMP"
  git checkout -B feature/eval >/dev/null
  cat > IMPLEMENTATION_PLAN.md <<'PLAN'
# Implementation Plan
## Metadata
| Field | Value |
|---|---|
| Status | DRAFT |
PLAN
  git add IMPLEMENTATION_PLAN.md
  git -c user.email=t@t.com -c user.name=t commit -q -m 'draft plan'
  out="$(echo '{"path":"src/App.tsx"}' | "$ROOT/.cursor/hooks/plan-approval-check.sh")"
  echo "$out" > /tmp/compass-eval-draft.out
  cat > IMPLEMENTATION_PLAN.md <<'PLAN'
# Implementation Plan
## Metadata
| Field | Value |
|---|---|
| Status | APPROVED |
| Approved by | Logan Ware |
| Approval date | 2026-07-30 |
## Approval Record
Approved.
PLAN
  git add IMPLEMENTATION_PLAN.md
  git -c user.email=t@t.com -c user.name=t commit -q -m 'approved plan'
  out2="$(echo '{"path":"src/App.tsx"}' | "$ROOT/.cursor/hooks/plan-approval-check.sh")"
  echo "$out2" > /tmp/compass-eval-approved.out
)
assert_contains "eval denies DRAFT src edit" 'deny' "$(cat /tmp/compass-eval-draft.out)"
assert_contains "eval allows APPROVED src edit" 'allow' "$(cat /tmp/compass-eval-approved.out)"

echo "=== eval: soft-hook command-string skip ==="
skip_out="$(echo '{"command":"COMPASS_SKIP_FORMAT=1 git commit -m x","cwd":"'"$TMP"'"}' | "$ROOT/.cursor/hooks/pre-commit-formatting.sh")"
assert_contains "format skip via command string" 'allow' "$skip_out"
skip_out2="$(echo '{"command":"COMPASS_SKIP_TESTS=1 git push","cwd":"'"$TMP"'"}' | "$ROOT/.cursor/hooks/pre-push-tests.sh")"
assert_contains "tests skip via command string" 'allow' "$skip_out2"
mkdir -p "$TMP/.agent"
touch "$TMP/.agent/COMPASS_SKIP_HOOKS"
skip_out3="$(echo '{"command":"gh pr create","cwd":"'"$TMP"'"}' | "$ROOT/.cursor/hooks/pr-evidence-validation.sh")"
assert_contains "pr-evidence skip via marker file" 'allow' "$skip_out3"
rm -f "$TMP/.agent/COMPASS_SKIP_HOOKS"
printf 'COMPASS_SKIP_PR_EVIDENCE=1\n' > "$TMP/.agent/compass-skip.env"
skip_out4="$(echo '{"command":"gh pr create","cwd":"'"$TMP"'"}' | "$ROOT/.cursor/hooks/pr-evidence-validation.sh")"
assert_contains "pr-evidence skip via compass-skip.env" 'allow' "$skip_out4"
rm -f "$TMP/.agent/compass-skip.env"

echo "=== eval: control assets present ==="
assert_true "harness-gc skill" test -f "$ROOT/.cursor/skills/harness-gc/SKILL.md"
assert_true "dependency-supply-chain skill" test -f "$ROOT/.cursor/skills/dependency-supply-chain/SKILL.md"
assert_true "session note template" test -f "$ROOT/templates/agent/SESSION_NOTE.md"
assert_true "structural-tests example" test -f "$ROOT/examples/structural-tests/README.md"
assert_true "capability-planning skill" test -f "$ROOT/.cursor/skills/capability-planning/SKILL.md"
assert_true "execution-telemetry skill" test -f "$ROOT/.cursor/skills/execution-telemetry/SKILL.md"
assert_true "candidate-promotion skill" test -f "$ROOT/.cursor/skills/candidate-promotion/SKILL.md"
assert_true "experience-skill-training skill" test -f "$ROOT/.cursor/skills/experience-skill-training/SKILL.md"
assert_true "skill-learning-loop skill" test -f "$ROOT/.cursor/skills/skill-learning-loop/SKILL.md"
assert_true "compass-evaluator skill" test -f "$ROOT/.cursor/skills/compass-evaluator/SKILL.md"
assert_true "experience-routing skill" test -f "$ROOT/.cursor/skills/experience-routing/SKILL.md"
assert_true "compass-evaluator agent" test -f "$ROOT/.cursor/agents/compass-evaluator.md"
assert_true "capability-plan.sh" test -x "$ROOT/scripts/capability-plan.sh"
assert_true "record-execution-run.sh" test -x "$ROOT/scripts/record-execution-run.sh"
assert_true "run-evaluation.sh" test -x "$ROOT/scripts/run-evaluation.sh"
assert_true "propose-experience-routing.sh" test -x "$ROOT/scripts/propose-experience-routing.sh"
assert_true "technology-intelligence doc" test -f "$ROOT/docs/integrations/technology-intelligence.md"
assert_true "experience.schema.json" test -f "$ROOT/orchestrator/schemas/experience.schema.json"
assert_true "evaluation.schema.json" test -f "$ROOT/orchestrator/schemas/evaluation.schema.json"
template="$ROOT/templates/docs/IMPLEMENTATION_PLAN.md"
assert_contains "template has Required Capabilities" '## Required Capabilities' "$(cat "$template")"
assert_contains "template has Task Graph" '## Task Graph' "$(cat "$template")"
assert_contains "template has Proposed Agent Configuration" '## Proposed Agent Configuration' "$(cat "$template")"
assert_contains "template has Approval Boundary" '## Approval Boundary' "$(cat "$template")"

echo "=== eval: orchestrator schemas present ==="
for schema in capability.schema.json task.schema.json agent-manifest.schema.json; do
  assert_true "schema $schema" test -f "$ROOT/orchestrator/schemas/$schema"
done

PLAN_REPO="$TMP/planning"
mkdir -p "$PLAN_REPO/.cursor" "$PLAN_REPO/orchestrator"
cp -R "$ROOT/.cursor/skills" "$PLAN_REPO/.cursor/"
cp -R "$ROOT/orchestrator/reference-profiles" "$PLAN_REPO/orchestrator/"

echo "=== eval: stub TI provider isolation ==="
stub_out="$(PYTHONPATH="$ROOT" python3 - "$PLAN_REPO" <<'PY'
import os
import sys
from pathlib import Path
from orchestrator.plan_writer.build import build_capability_plan
from orchestrator.plan_writer.render import render_capability_plan_sections

os.environ.pop("COMPASS_TI_PROVIDER", None)
root = Path(sys.argv[1])
artifacts = build_capability_plan(root, "Build a React dashboard", plan_id="eval-stub-ti")
markdown = render_capability_plan_sections(artifacts)
assert artifacts.technology_intelligence_candidates == []
assert "NOT APPROVED FOR EXECUTION" in markdown
assert "stub" in markdown.lower()
print("ok")
PY
)"
assert_contains "stub TI returns no candidates" '^ok$' "$stub_out"

echo "=== eval: file TI provider isolation ==="
file_out="$(COMPASS_TI_PROVIDER=file PYTHONPATH="$ROOT" python3 - "$PLAN_REPO" <<'PY'
import os
import sys
from pathlib import Path
from orchestrator.plan_writer.build import build_capability_plan
from orchestrator.plan_writer.render import render_capability_plan_sections

assert os.environ.get("COMPASS_TI_PROVIDER") == "file"
root = Path(sys.argv[1])
artifacts = build_capability_plan(root, "accessible forms", plan_id="eval-file-ti")
markdown = render_capability_plan_sections(artifacts)
assert len(artifacts.technology_intelligence_candidates) >= 1
assert "NOT APPROVED FOR EXECUTION" in markdown
assert "stars-redacted" in markdown
for c in artifacts.technology_intelligence_candidates:
    assert c.get("approved_for_execution") is False
print("ok")
PY
)"
assert_contains "file TI returns redacted candidates" '^ok$' "$file_out"

echo "=== eval: routing proposal does not mutate weights ==="
route_out="$(PYTHONPATH="$ROOT" python3 - "$ROOT" <<'PY'
import sys
from pathlib import Path
from orchestrator.matcher.score import WEIGHTS
from orchestrator.routing.propose import build_routing_proposal, load_experiences

root = Path(sys.argv[1])
before = dict(WEIGHTS)
experiences = load_experiences([root / "tests" / "fixtures" / "experience" / "contact-counter.json"])
proposal = build_routing_proposal(experiences)
assert proposal["auto_apply"] is False
assert dict(WEIGHTS) == before
print("ok")
PY
)"
assert_contains "routing proposal leaves WEIGHTS unchanged" '^ok$' "$route_out"

echo "=== eval: record-execution-run smoke ==="
SMOKE="$(mktemp -d "${TMPDIR:-/tmp}/compass-telemetry-XXXXXX")"
mkdir -p "$SMOKE/.agent/runs" "$SMOKE/.agent/experience"
smoke_out="$("$ROOT/scripts/record-execution-run.sh" \
  --plan-id eval-smoke \
  --outcome success \
  --objective "eval smoke" \
  --skills "execution-telemetry" \
  --repo-root "$SMOKE" 2>&1)"
assert_contains "record-execution-run writes experience" 'experience' "$smoke_out"
assert_true "smoke run json exists" test -n "$(find "$SMOKE/.agent/runs" -name '*.json' | head -1)"
assert_true "smoke experience json exists" test -n "$(find "$SMOKE/.agent/experience" -name '*.json' | head -1)"
rm -rf "$SMOKE"

echo "=== eval: golden fixture determinism ==="
golden_out="$(PYTHONPATH="$ROOT" python3 - "$PLAN_REPO" "$ROOT/tests/fixtures/planning" <<'PY'
import json
import sys
from pathlib import Path
from orchestrator.plan_writer.build import build_capability_plan

root = Path(sys.argv[1])
fixtures = sorted(Path(sys.argv[2]).glob("*.json"))
required = {"backend-api", "capability-gap", "frontend-ui", "ml-pipeline", "multi-domain", "security-sensitive"}
assert required <= {path.stem for path in fixtures}, "missing golden planning fixture"
for path in fixtures:
    fixture = json.loads(path.read_text(encoding="utf-8"))
    objective = fixture["objective"]
    context = fixture.get("context", {})
    plan_id = f"eval-{path.stem}"
    first = build_capability_plan(root, objective, context, plan_id=plan_id)
    second = build_capability_plan(root, objective, context, plan_id=plan_id)
    assert first.resolve == second.resolve, path.name
    assert first.task_graph == second.task_graph, path.name
for case in ["stub-ti", "file-ti", *(path.stem for path in fixtures)]:
    plan = root / ".agent" / "plans" / f"eval-{case}"
    for filename in ("resolve.json", "task-graph.json", "manifests.json"):
        assert isinstance(json.loads((plan / filename).read_text(encoding="utf-8")), dict)
print("ok")
PY
)"
assert_contains "golden fixtures deterministic" '^ok$' "$golden_out"

echo "=== eval: M4 apply rejects without captain_approved ==="
m4_out="$(PYTHONPATH="$ROOT" python3 - "$ROOT" <<'PY'
import json
import sys
import tempfile
from pathlib import Path

from orchestrator.matcher.score import DEFAULT_WEIGHTS
from orchestrator.routing.apply import ApplyError, apply_routing_proposal
from orchestrator.routing.propose import build_routing_proposal, load_experiences

root = Path(sys.argv[1])
exp = root / "tests" / "fixtures" / "experience" / "contact-counter.json"
proposal = build_routing_proposal(load_experiences([exp]))
with tempfile.TemporaryDirectory() as tmp:
    repo = Path(tmp)
    prop = repo / "p.json"
    prop.write_text(json.dumps(proposal), encoding="utf-8")
    weights = repo / "w.json"
    weights.write_text(json.dumps(DEFAULT_WEIGHTS), encoding="utf-8")
    try:
        apply_routing_proposal(repo, prop, weights_path=weights, run_eval_gate=False)
    except ApplyError as exc:
        if "captain_approved" in str(exc):
            print("ok")
            raise SystemExit(0)
        print(f"bad:{exc}")
        raise SystemExit(1)
    print("bad:applied")
    raise SystemExit(1)
PY
)"
assert_contains "apply rejects without captain flag" '^ok$' "$m4_out"

echo "=== eval: M18 sandbox smoke catalog ==="
m18_out="$(PYTHONPATH="$ROOT" python3 - "$ROOT" <<'PY'
from orchestrator.release.sandbox_smokes import RELEASE_SMOKE_CATALOG, interactive_smoke_catalog

automated = [s for s in RELEASE_SMOKE_CATALOG if s.mode == "automated"]
interactive = interactive_smoke_catalog()
assert len(automated) >= 9
assert len(interactive) == 9
print("ok")
PY
)"
assert_contains "M18 smoke catalog present" '^ok$' "$m18_out"

echo "=== eval: M40 filesystem-gated context sensors ==="
m40_out="$(PYTHONPATH="$ROOT" python3 - "$ROOT" <<'PY'
import json
import shutil
import sys
import tempfile
from pathlib import Path

from orchestrator.assembler.manifest import build_manifest_for_task
from orchestrator.context.inodes import build_store
from orchestrator.context.walker import derive_context_tree, walk_route
from orchestrator.review.boundary import emit_boundary_candidates

root = Path(sys.argv[1])
fixture_src = root / "tests" / "fixtures" / "context" / "src"
boundary = root / "tests" / "fixtures" / "code-review" / "boundary"

with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    repo = tmp / "repo"
    shutil.copytree(fixture_src, repo / "src")

    # Sensor 1: inode build determinism (same sources => byte-identical stores)
    store_a, store_b = tmp / "a", tmp / "b"
    build_store(repo, output_dir=store_a)
    build_store(repo, output_dir=store_b)
    names_a = sorted(p.name for p in store_a.glob("*.json"))
    assert names_a == sorted(p.name for p in store_b.glob("*.json"))
    for name in names_a:
        assert (store_a / name).read_bytes() == (store_b / name).read_bytes(), name

    # Sensors 2-5 use the default store location (what review/manifests read).
    build_store(repo)
    store_a = repo / ".agent" / "inodes"

    # Sensor 2: route walking is sequential and scoped
    derive_context_tree(repo)
    route = walk_route(repo, "src/ui")
    assert route["resolved"] and len(route["steps"]) == 2
    assert len(route["inode_refs"]) == 3
    missing = walk_route(repo, "src/nope")
    assert not missing["resolved"] and missing["failed_segment"] == "nope"

    # Sensor 3: boundary precision = 1.0 on fixture corpus
    bad = (boundary / "bad-change.diff").read_text(encoding="utf-8")
    clean = (boundary / "clean-change.diff").read_text(encoding="utf-8")
    tp, _ = emit_boundary_candidates(repo, changed_paths=["src/api/client.ts"], diff_text=bad)
    fp, _ = emit_boundary_candidates(repo, changed_paths=["src/api/client.ts"], diff_text=clean)
    assert len(tp) == 3 and len(fp) == 0, (len(tp), len(fp))

    # Sensor 4: manifest pwd isolation — disjoint routes share no inode refs
    task_f = {"id": "task-impl-frontend", "objective": "ui", "required_capabilities": []}
    task_b = {"id": "task-impl-backend", "objective": "api", "required_capabilities": []}
    mf = build_manifest_for_task(task_f, [], stacks=["react"], security_sensitive=False, plan_id="eval-m40", repo_root=repo)
    mb = build_manifest_for_task(task_b, [], stacks=["node"], security_sensitive=False, plan_id="eval-m40", repo_root=repo)
    refs_f = set(mf["working_context"]["inode_refs"])
    refs_b = set(mb["working_context"]["inode_refs"])
    assert mf["working_context"]["route_resolved"] and mb["working_context"]["route_resolved"]
    assert refs_f.isdisjoint(refs_b)

    # Sensor 5: measured prompt-payload reduction (walked route vs monolithic dump)
    monolithic = sum(p.stat().st_size for p in store_a.glob("*.json"))
    scoped = sum(
        (store_a / f"{entry['content_hash']}.json").stat().st_size
        for entry in json.loads((store_a / "index.json").read_text())["files"].values()
        if entry["inode_id"] in set(route["inode_refs"])
    )
    assert 0 < scoped < monolithic
    print(f"ok payload_bytes monolithic={monolithic} scoped={scoped} reduction={1 - scoped / monolithic:.0%}")
PY
)"
assert_contains "M40 context sensors (determinism, walk, precision, isolation, payload)" '^ok' "$m40_out"

echo
echo "Eval results: $PASS passed, $FAIL failed"
if [[ "$FAIL" -gt 0 ]]; then
  exit 1
fi
exit 0
