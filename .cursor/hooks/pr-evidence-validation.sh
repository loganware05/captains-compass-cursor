#!/usr/bin/env bash
# Before gh pr create, require an approved/complete plan and evidence files.
# Skip with COMPASS_SKIP_PR_EVIDENCE=1.
# Standalone (copied to product repos without orchestrator/); keeps parity with
# orchestrator/kernel/authority.py (Kernel K1/K2).
set -euo pipefail
HOOK_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=/dev/null
source "$HOOK_DIR/_common.sh"

compass_parse_input

if ! echo "$COMPASS_COMMAND" | grep -Eqi '(^|[[:space:]])gh[[:space:]]+pr[[:space:]]+create'; then
  compass_allow
fi

if compass_soft_skip PR_EVIDENCE; then
  compass_allow
fi

repo_dir="$(compass_repo_dir)"
plan_path="$repo_dir/IMPLEMENTATION_PLAN.md"

if [[ -L "$plan_path" || ! -f "$plan_path" ]]; then
  compass_deny "PR evidence hook: IMPLEMENTATION_PLAN.md missing or symlinked in $repo_dir. Complete the Compass workflow before opening a PR."
fi

plan_check="$(python3 - "$plan_path" <<'PY'
from __future__ import annotations
import re, sys
from pathlib import Path

ALLOWED_STATES = {"APPROVED", "IN PROGRESS", "VALIDATING", "COMPLETE"}
_FENCE = re.compile(r"(`{3,}|~{3,})")
_FIELD = re.compile(r"(?:-\s+)?(status)\s*:(.*)", re.I | re.ASCII)
_ROW = re.compile(r"\|\s*(status)\s*\|(.*)", re.I | re.ASCII)


def _unwrap(value: str) -> str:
    value = value.strip()
    for marker in ("**", "*", "`"):
        if value.startswith(marker) and value.endswith(marker):
            return value[len(marker):-len(marker)].strip()
    return value


def _extract_statuses(text: str) -> set[str]:
    states: set[str] = set()
    comment = False
    fence = ""
    for line in (text or "").splitlines():
        stripped = line.strip()
        if fence:
            if stripped.startswith(fence) and not stripped.strip(fence[0]):
                fence = ""
            continue
        if comment:
            if "-->" in line:
                comment = line.rfind("<!--") > line.rfind("-->")
            continue
        opening = _FENCE.match(stripped)
        if opening:
            fence = opening[1]
            continue
        if line.startswith("    ") or line.lstrip(" ").startswith("\t"):
            continue
        # A comment after a declaration must not hide a conflicting value.
        comment = line.rfind("<!--") > line.rfind("-->")
        match = _FIELD.fullmatch(stripped)
        if match:
            value = match.group(2)
        else:
            row = _ROW.fullmatch(stripped)
            if not row:
                continue
            cell = row.group(2)
            value = cell[:-1] if cell.endswith("|") and cell.count("|") == 1 else ""
        value = _unwrap(value)
        states.add(" ".join(value.split()).upper() if value.isascii() else "")
    return states


path = Path(sys.argv[1])
try:
    text = path.read_text(encoding="utf-8")
except OSError:
    print("unreadable")
    sys.exit(0)

states = _extract_statuses(text)
if len(states) > 1:
    print("conflicting_metadata")
elif not states:
    print("missing_metadata")
else:
    state = next(iter(states))
    if state in ALLOWED_STATES:
        print("ok")
    else:
        print(f"state_denied:{state or 'UNKNOWN'}")
PY
)"

if [[ "$plan_check" != "ok" ]]; then
  compass_deny "PR evidence hook: plan status must be an unambiguous APPROVED, IN PROGRESS, VALIDATING, or COMPLETE before gh pr create (reason: ${plan_check:-unknown})."
fi

if [[ ! -d "$repo_dir/.agent/evidence" ]]; then
  compass_deny "PR evidence hook: .agent/evidence/ missing in $repo_dir. Record validation evidence before opening a PR."
fi

if [[ -z "$(find "$repo_dir/.agent/evidence" -type f 2>/dev/null | head -1)" ]]; then
  compass_deny "PR evidence hook: .agent/evidence/ has no files in $repo_dir. Add test/screenshot/security evidence before gh pr create."
fi

compass_allow
