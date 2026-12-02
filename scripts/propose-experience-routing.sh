#!/usr/bin/env bash
# propose-experience-routing.sh — Build proposal-only routing suggestions from Experiences.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
EXPERIENCES=""
ATTEMPTS=""
REPO_ROOT="$ROOT"
NOTES=""

usage() {
  cat <<'USAGE'
Usage: propose-experience-routing.sh --experiences <file1.json[,file2.json...]> \
  [--attempts id1[,id2...]] [--repo-root PATH] [--notes TEXT]

Writes a routing proposal with auto_apply=false. Does not mutate matcher WEIGHTS.
--attempts is citation-only (based_on_attempts); never changes deltas/weights.
USAGE
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --experiences) EXPERIENCES="$2"; shift 2 ;;
    --attempts) ATTEMPTS="$2"; shift 2 ;;
    --repo-root) REPO_ROOT="$2"; shift 2 ;;
    --notes) NOTES="$2"; shift 2 ;;
    -h|--help) usage; exit 0 ;;
    *) echo "error: unknown argument: $1" >&2; usage >&2; exit 1 ;;
  esac
done

if [[ -z "$EXPERIENCES" ]]; then
  echo "error: --experiences is required" >&2
  exit 1
fi

export PYTHONPATH="$ROOT${PYTHONPATH:+:$PYTHONPATH}"
python3 - "$REPO_ROOT" "$EXPERIENCES" "$NOTES" "$ATTEMPTS" <<'PY'
import json
import sys
from pathlib import Path

from orchestrator.routing.propose import (
    build_routing_proposal,
    load_experiences,
    write_routing_proposal,
)

repo = Path(sys.argv[1]).resolve()
paths = [Path(p.strip()).resolve() for p in sys.argv[2].split(",") if p.strip()]
notes = sys.argv[3]
attempt_ids = [p.strip() for p in sys.argv[4].split(",") if p.strip()]
experiences = load_experiences(paths)
proposal = build_routing_proposal(
    experiences, notes=notes, based_on_attempts=attempt_ids or None
)
path = write_routing_proposal(repo, proposal)
print(
    json.dumps(
        {
            "proposal": str(path),
            "auto_apply": False,
            "based_on_attempts": proposal.get("based_on_attempts") or [],
        },
        indent=2,
    )
)
PY
