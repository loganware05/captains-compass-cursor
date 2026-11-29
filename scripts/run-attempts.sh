#!/usr/bin/env bash
# run-attempts.sh — SIM-style attempt memory (append gated; list/show/compare ungated).
#
# Append requires COMPASS_ATTEMPTS_ENABLED=1. Never auto-applies routing or
# grants approved_for_execution.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
REPO_ROOT="$ROOT"
CMD=""
ATTEMPT_ID=""
LEFT_ID=""
RIGHT_ID=""
PROBLEM_ID=""
PROBLEM_HYPOTHESIS=""
CANDIDATE_CHANGE=""
RATIONALE=""
PREDICTION=""
OBSERVED_OUTCOME=""
DISPOSITION=""
EVIDENCE_REFS=""
MODEL=""
REPOSITORY_SHA=""
PLAN_ID=""
NOTES=""
FROM_FILE=""

usage() {
  cat <<'USAGE'
Usage:
  run-attempts.sh append --problem-id ID --problem-hypothesis TEXT \
      --candidate-change TEXT --rationale TEXT --prediction TEXT \
      --observed-outcome TEXT --disposition retain|reject|revise|superseded|pending \
      [--evidence-refs PATHS] [--model TEXT] [--repository-sha SHA] \
      [--plan-id ID] [--notes TEXT] [--from-file PATH] [--repo-root PATH]
  run-attempts.sh list [--problem-id ID] [--repo-root PATH]
  run-attempts.sh show --attempt-id ID [--repo-root PATH]
  run-attempts.sh compare --left ID --right ID [--repo-root PATH]

Append requires COMPASS_ATTEMPTS_ENABLED=1. list/show/compare are ungated.
USAGE
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    append|list|show|compare)
      CMD="$1"
      shift
      ;;
    --repo-root)
      REPO_ROOT="$2"
      shift 2
      ;;
    --attempt-id)
      ATTEMPT_ID="$2"
      shift 2
      ;;
    --left)
      LEFT_ID="$2"
      shift 2
      ;;
    --right)
      RIGHT_ID="$2"
      shift 2
      ;;
    --problem-id)
      PROBLEM_ID="$2"
      shift 2
      ;;
    --problem-hypothesis)
      PROBLEM_HYPOTHESIS="$2"
      shift 2
      ;;
    --candidate-change)
      CANDIDATE_CHANGE="$2"
      shift 2
      ;;
    --rationale)
      RATIONALE="$2"
      shift 2
      ;;
    --prediction)
      PREDICTION="$2"
      shift 2
      ;;
    --observed-outcome)
      OBSERVED_OUTCOME="$2"
      shift 2
      ;;
    --disposition)
      DISPOSITION="$2"
      shift 2
      ;;
    --evidence-refs)
      EVIDENCE_REFS="$2"
      shift 2
      ;;
    --model)
      MODEL="$2"
      shift 2
      ;;
    --repository-sha)
      REPOSITORY_SHA="$2"
      shift 2
      ;;
    --plan-id)
      PLAN_ID="$2"
      shift 2
      ;;
    --notes)
      NOTES="$2"
      shift 2
      ;;
    --from-file)
      FROM_FILE="$2"
      shift 2
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "error: unknown argument: $1" >&2
      usage >&2
      exit 2
      ;;
  esac
done

if [[ -z "$CMD" ]]; then
  usage >&2
  exit 2
fi

export PYTHONPATH="$ROOT${PYTHONPATH:+:$PYTHONPATH}"
python3 - "$ROOT" "$REPO_ROOT" "$CMD" "$ATTEMPT_ID" "$LEFT_ID" "$RIGHT_ID" \
  "$PROBLEM_ID" "$PROBLEM_HYPOTHESIS" "$CANDIDATE_CHANGE" "$RATIONALE" \
  "$PREDICTION" "$OBSERVED_OUTCOME" "$DISPOSITION" "$EVIDENCE_REFS" \
  "$MODEL" "$REPOSITORY_SHA" "$PLAN_ID" "$NOTES" "$FROM_FILE" <<'PY'
import json
import sys
from pathlib import Path

root = Path(sys.argv[1])
repo = Path(sys.argv[2])
cmd = sys.argv[3]
attempt_id = sys.argv[4]
left_id = sys.argv[5]
right_id = sys.argv[6]
problem_id = sys.argv[7]
problem_hypothesis = sys.argv[8]
candidate_change = sys.argv[9]
rationale = sys.argv[10]
prediction = sys.argv[11]
observed_outcome = sys.argv[12]
disposition = sys.argv[13]
evidence_refs = sys.argv[14]
model = sys.argv[15]
repository_sha = sys.argv[16]
plan_id = sys.argv[17]
notes = sys.argv[18]
from_file = sys.argv[19]

sys.path.insert(0, str(root))
from orchestrator.attempts.enabled import GATE
from orchestrator.attempts.service import (
    AttemptServiceError,
    append_attempt,
    compare_attempts,
    list_attempts,
    show_attempt,
)

try:
    if cmd == "append":
        fields = {}
        if from_file:
            fields = json.loads(Path(from_file).read_text(encoding="utf-8"))
        else:
            fields = {
                "problem_id": problem_id,
                "problem_hypothesis": problem_hypothesis,
                "candidate_change": candidate_change,
                "rationale": rationale,
                "prediction": prediction,
                "observed_outcome": observed_outcome,
                "disposition": disposition,
            }
            if evidence_refs:
                fields["evidence_refs"] = evidence_refs
            if model:
                fields["model"] = model
            if repository_sha:
                fields["repository_sha"] = repository_sha
            if plan_id:
                fields["plan_id"] = plan_id
            if notes:
                fields["notes"] = notes
        result = append_attempt(repo, fields)
    elif cmd == "list":
        result = list_attempts(repo, problem_id=problem_id or None)
    elif cmd == "show":
        if not attempt_id:
            raise AttemptServiceError("--attempt-id is required")
        result = show_attempt(repo, attempt_id)
    elif cmd == "compare":
        if not left_id or not right_id:
            raise AttemptServiceError("--left and --right are required")
        result = compare_attempts(repo, left_id, right_id)
    else:
        raise AttemptServiceError(f"unknown command: {cmd}")
except PermissionError as exc:
    print(f"error: {exc}", file=sys.stderr)
    if GATE in str(exc):
        sys.exit(2)
    sys.exit(1)
except AttemptServiceError as exc:
    print(f"error: {exc}", file=sys.stderr)
    sys.exit(1)

print(json.dumps(result, indent=2, sort_keys=True))
PY
