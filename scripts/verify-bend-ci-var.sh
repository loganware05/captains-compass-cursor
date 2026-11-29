#!/usr/bin/env bash
# verify-bend-ci-var.sh — Confirm bend-law-integrity opt-in wiring + optional repo var state.
# Does not grant authority. Does not set the variable.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
REPO="${COMPASS_GH_REPO:-loganware05/captains-compass-cursor}"
EXPECT=""
WORKFLOW="$ROOT/.github/workflows/ci.yml"
VAR_NAME="COMPASS_BEND_STRICT_LAWS_CI"

usage() {
  cat <<'USAGE'
Usage:
  verify-bend-ci-var.sh [--repo owner/name] [--expect-enabled|--expect-skipped]

Checks:
  1) ci.yml defines job bend-law-integrity gated on vars.COMPASS_BEND_STRICT_LAWS_CI == '1'
  2) Optionally reads the GitHub Actions repository variable via `gh variable get`

Does not set or delete the variable.
USAGE
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --repo) REPO="$2"; shift 2 ;;
    --expect-enabled) EXPECT="enabled"; shift ;;
    --expect-skipped) EXPECT="skipped"; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "error: unknown argument: $1" >&2; usage >&2; exit 2 ;;
  esac
done

if [[ ! -f "$WORKFLOW" ]]; then
  echo "error: missing $WORKFLOW" >&2
  exit 1
fi

if ! grep -q 'bend-law-integrity:' "$WORKFLOW"; then
  echo "error: bend-law-integrity job missing from ci.yml" >&2
  exit 1
fi

if ! grep -q "vars.${VAR_NAME} == '1'" "$WORKFLOW"; then
  echo "error: ci.yml missing if: vars.${VAR_NAME} == '1'" >&2
  exit 1
fi

echo "ok: workflow gates bend-law-integrity on vars.${VAR_NAME} == '1'"

VAR_VALUE=""
VAR_STATE="unavailable"
if command -v gh >/dev/null 2>&1; then
  if out="$(gh variable get "$VAR_NAME" --repo "$REPO" 2>/dev/null)"; then
    VAR_VALUE="$(printf '%s' "$out" | tr -d '\r\n')"
    VAR_STATE="present"
  else
    VAR_STATE="absent"
    VAR_VALUE=""
  fi
else
  echo "warn: gh not on PATH — skipping live variable read" >&2
fi

echo "var_state: $VAR_STATE"
echo "var_value: ${VAR_VALUE:-"(unset)"}"

case "$EXPECT" in
  enabled)
    if [[ "$VAR_STATE" != "present" || "$VAR_VALUE" != "1" ]]; then
      echo "error: expected ${VAR_NAME}=1 (got state=$VAR_STATE value=${VAR_VALUE:-empty})" >&2
      exit 1
    fi
    echo "ok: variable enabled (job should not SKIP)"
    ;;
  skipped)
    if [[ "$VAR_STATE" == "present" && "$VAR_VALUE" == "1" ]]; then
      echo "error: expected var unset/non-1 for SKIPPED path (got value=1)" >&2
      exit 1
    fi
    echo "ok: variable not enabled (job should SKIP)"
    ;;
  "")
    if [[ "$VAR_STATE" == "present" && "$VAR_VALUE" == "1" ]]; then
      echo "status: ENABLED — bend-law-integrity should run on next CI"
    else
      echo "status: SKIPPED path — set ${VAR_NAME}=1 to enable the job"
    fi
    ;;
esac

exit 0
