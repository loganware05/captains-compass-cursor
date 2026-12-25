#!/usr/bin/env bash
# Before Write/StrReplace on product source, require a *committed* APPROVED plan.
# Writing APPROVED into IMPLEMENTATION_PLAN.md requires COMPASS_CAPTAIN_APPROVE=1
# so the agent cannot self-serve the fail-closed gate by editing the exempt plan file.
# Standalone (copied to product repos without orchestrator/); keeps parity with
# orchestrator/kernel/authority.py (Kernel K1/K2).
set -euo pipefail

input="$(cat)"
export COMPASS_HOOK_INPUT="$input"

python3 - <<'PY'
from __future__ import annotations
import json, os, re, subprocess, sys

PROTECTED = {"main", "master", "develop", "release", "production"}
ALLOWED_STATES = {"APPROVED", "IN PROGRESS", "VALIDATING", "COMPLETE"}
PLACEHOLDER_BY = re.compile(
    r"(?i)^(tbd|todo|n/?a|none|unknown|<\s*captain\s*>|your name|changeme|\s*)$"
)
PLACEHOLDER_DATE = re.compile(
    r"(?i)^(tbd|todo|n/?a|none|unknown|yyyy-mm-dd|\s*)$"
)
_FENCE = re.compile(r"(`{3,}|~{3,})")
_FIELD = re.compile(
    r"(?:-\s+)?(status|approved\s+by|approval\s+date)\s*:(.*)",
    re.I | re.ASCII,
)
_ROW = re.compile(
    r"\|\s*(status|approved\s+by|approval\s+date)\s*\|(.*)",
    re.I | re.ASCII,
)
_CMD_STATUS = re.compile(
    r"(?i)(?:\|\s*status\s*\|\s*([^|\r\n]+?)\s*\||(?:-\s+)?status\s*:\s*([^\r\n\"';|]+))"
)


def allow():
    print(json.dumps({"permission": "allow"}))
    sys.exit(0)


def deny(msg: str):
    print(json.dumps({
        "permission": "deny",
        "user_message": msg,
        "agent_message": msg,
    }))
    sys.exit(0)


def load() -> dict:
    raw = os.environ.get("COMPASS_HOOK_INPUT") or ""
    try:
        return json.loads(raw) if raw else {}
    except json.JSONDecodeError:
        return {}


def tool_path(d: dict) -> str:
    path = (
        d.get("file_path")
        or d.get("path")
        or (d.get("tool_input") or {}).get("path")
        or (d.get("input") or {}).get("path")
        or ""
    )
    args = d.get("arguments")
    if not path and isinstance(args, dict):
        path = args.get("path") or args.get("file_path") or ""
    return str(path or "")


def tool_payload(d: dict) -> str:
    """Best-effort new file contents from Write / StrReplace hook payloads."""
    ti = d.get("tool_input") if isinstance(d.get("tool_input"), dict) else {}
    inp = d.get("input") if isinstance(d.get("input"), dict) else {}
    args = d.get("arguments") if isinstance(d.get("arguments"), dict) else {}
    for blob in (d, ti, inp, args):
        for key in ("contents", "content", "new_string", "new_str", "text"):
            val = blob.get(key)
            if isinstance(val, str) and val.strip():
                return val
    return ""


def shell_command(d: dict) -> str:
    return str(
        d.get("command")
        or d.get("cmd")
        or (d.get("tool_input") or {}).get("command")
        or (d.get("input") or {}).get("command")
        or ""
    )


def _unwrap(value: str) -> str:
    value = value.strip()
    for marker in ("**", "*", "`"):
        if value.startswith(marker) and value.endswith(marker):
            return value[len(marker):-len(marker)].strip()
    return value


def _norm_status(value: str) -> str:
    return " ".join(value.split()).upper() if value.isascii() else ""


def _extract_fields(text: str) -> dict[str, set[str]]:
    """Extract Status / Approved by / Approval date using K1-equivalent rules."""
    found: dict[str, set[str]] = {
        "status": set(),
        "approved by": set(),
        "approval date": set(),
    }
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
            key, value = match.groups()
        else:
            row = _ROW.fullmatch(stripped)
            if not row:
                continue
            key, cell = row.groups()
            value = cell[:-1] if cell.endswith("|") and cell.count("|") == 1 else ""
        norm_key = " ".join(key.lower().split())
        value = _unwrap(value)
        if norm_key == "status":
            found["status"].add(_norm_status(value))
        else:
            found[norm_key].add(value)
    return found


_PLAN_FILE = r"IMPLEMENTATION_PLAN\.md"
# Redirects / tee / dd / cp that target the plan file.
_FORGE_WRITE = re.compile(
    rf"(?:>>|>)\s*[\"']?(?:\./)?{_PLAN_FILE}\b"
    rf"|(?:\btee(?:\s+-a)?\s+[\"']?(?:\./)?{_PLAN_FILE}\b)"
    rf"|(?:\bof=[\"']?(?:\./)?{_PLAN_FILE}\b)"
    rf"|(?:\b(?:cp|mv|install)\b[^\n;|&]{{0,160}}[\"']?(?:\./)?{_PLAN_FILE}\b)"
    rf"|(?:\b(?:cat|printf|echo|sed|awk|sponge)\b[^\n;|&]{{0,200}}(?:>>|>)\s*[\"']?(?:\./)?{_PLAN_FILE}\b)",
    re.I,
)


def shell_forges_plan(cmd: str) -> bool:
    if not cmd:
        return False
    # Open UI approve mutates IMPLEMENTATION_PLAN.md to APPROVED (Captain-gated).
    # Reject returns status to AWAITING APPROVAL and is handled in Python without
    # requiring COMPASS_CAPTAIN_APPROVE at the shell forge layer.
    if re.search(
        r"(?i)(?:run-openui\.sh|\bnorthstar\s+ui)\s+approve\b",
        cmd,
    ):
        return True
    if not re.search(_PLAN_FILE, cmd, re.I):
        return False
    if _FORGE_WRITE.search(cmd):
        return True
    if re.search(
        rf"(?:<<|<<-)\s*\S+[^\n]*\n[^\0]{{0,4000}}(?:>>|>)\s*[\"']?(?:\./)?{_PLAN_FILE}\b"
        rf"|(?:<<|<<-)\s*\S+.*?(?:>>|>)\s*[\"']?(?:\./)?{_PLAN_FILE}\b",
        cmd,
        re.I | re.S,
    ):
        return True
    if re.search(
        rf"(?:open|Path\(|write_text|write\()\s*\([^\)]*{_PLAN_FILE}",
        cmd,
        re.I,
    ):
        return True
    return False


def shell_promotes(cmd: str) -> bool:
    if not cmd:
        return False
    expanded = cmd.replace("\\n", "\n")
    for match in _CMD_STATUS.finditer(expanded):
        raw = match.group(1) if match.group(1) is not None else match.group(2)
        if _norm_status(_unwrap(raw)) in ALLOWED_STATES:
            return True
    return False


def check_status(text: str) -> tuple[str, str]:
    """Return (status, reason); reason is '' when status permits product edits."""
    states = _extract_fields(text)["status"]
    if len(states) > 1:
        return "", "conflicting_metadata"
    if not states:
        return "", "missing_metadata"
    state = next(iter(states))
    if state not in ALLOWED_STATES:
        return state, "state_denied"
    return state, ""


def is_approved_status(status: str) -> bool:
    return bool(status and status.isascii() and _norm_status(status) in ALLOWED_STATES)


def approval_record_ok(text: str) -> bool:
    fields = _extract_fields(text)
    bys = fields["approved by"]
    dates = fields["approval date"]
    if len(bys) != 1 or len(dates) != 1:
        return False
    by = next(iter(bys))
    approval_date = next(iter(dates))
    if not by or PLACEHOLDER_BY.match(by.strip()):
        return False
    if not approval_date or PLACEHOLDER_DATE.match(approval_date.strip()):
        return False
    return True


def git_show_plan() -> str | None:
    try:
        meta = subprocess.run(
            ["git", "ls-tree", "HEAD", "--", "IMPLEMENTATION_PLAN.md"],
            capture_output=True,
            text=True,
            check=False,
        )
        if meta.returncode != 0 or not meta.stdout.strip():
            return None
        if meta.stdout.lstrip().startswith("120000"):
            return None
        proc = subprocess.run(
            ["git", "show", "HEAD:IMPLEMENTATION_PLAN.md"],
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError:
        return None
    if proc.returncode != 0:
        return None
    return proc.stdout


def current_branch() -> str:
    try:
        proc = subprocess.run(
            ["git", "rev-parse", "--abbrev-ref", "HEAD"],
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError:
        return ""
    return (proc.stdout or "").strip()


d = load()
cmd = shell_command(d)
path = tool_path(d)

# M38 — beforeShellExecution: deny shell writes that forge IMPLEMENTATION_PLAN.md
# without Captain. Opaque redirects are fail-closed (cannot prove Status is safe).
if cmd and shell_forges_plan(cmd):
    captain = os.environ.get("COMPASS_CAPTAIN_APPROVE", "") == "1"
    if re.search(r"(?:^|[\s;])COMPASS_CAPTAIN_APPROVE=1\b", cmd):
        captain = True
    if captain:
        allow()
    if shell_promotes(cmd):
        deny(
            "Plan-approval hook: refusing shell forge that promotes "
            "IMPLEMENTATION_PLAN.md Status (APPROVED/IN PROGRESS/VALIDATING/"
            "COMPLETE). Captain must set COMPASS_CAPTAIN_APPROVE=1 "
            "(M38 shell forge gate)."
        )
    deny(
        "Plan-approval hook: refusing opaque shell write to "
        "IMPLEMENTATION_PLAN.md without COMPASS_CAPTAIN_APPROVE=1 "
        "(cannot prove Status is not being forged). Use Write/StrReplace "
        "with an inspectable payload, or set COMPASS_CAPTAIN_APPROVE=1."
    )

if not path:
    allow()

rel = path[2:] if path.startswith("./") else path
rel = rel.lstrip("/")

# Memory / workflow exemptions (plan file handled specially below)
if rel in {
    "AGENTS.md",
    "PROJECT_CONTEXT.md",
    "DECISIONS.md",
    "PROGRESS.md",
    "TESTING.md",
    "CHANGELOG.md",
    "README.md",
    "LICENSE",
    "VERSION",
    ".gitignore",
    ".cursorignore",
}:
    allow()

if rel.startswith((".cursor/", ".agent/", "docs/", "templates/", "scripts/", "tests/")):
    allow()

if rel == "IMPLEMENTATION_PLAN.md":
    payload = tool_payload(d)
    captain = os.environ.get("COMPASS_CAPTAIN_APPROVE", "") == "1"
    if not payload:
        # Fail closed on opaque plan writes — cannot prove they do not self-approve.
        deny(
            "Plan-approval hook: refusing opaque Write/StrReplace on "
            "IMPLEMENTATION_PLAN.md (no contents visible). Captain must set "
            "COMPASS_CAPTAIN_APPROVE=1 to promote Status to APPROVED, or edit "
            "with a payload the hook can inspect."
        )
    payload_states = _extract_fields(payload)["status"]
    promotes = any(state in ALLOWED_STATES for state in payload_states)
    if promotes and not captain:
        deny(
            "Plan-approval hook: refusing self-serve approval of "
            "IMPLEMENTATION_PLAN.md. Captain must set COMPASS_CAPTAIN_APPROVE=1 "
            "in the environment before writing an APPROVED/IN PROGRESS/"
            "VALIDATING/COMPLETE status (agents must not forge the gate)."
        )
    allow()

# Non-product markdown elsewhere
if rel.endswith(".md"):
    allow()

# Only gate common product source / config extensions
if not re.search(
    r"\.(ts|tsx|js|jsx|mjs|cjs|py|go|rs|swift|java|kt|css|scss|sass|html|vue|"
    r"svelte|json|yml|yaml|toml|sql|prisma)$",
    rel,
):
    allow()

committed = git_show_plan()
if committed is None:
    deny(
        f"Plan-approval hook: committed IMPLEMENTATION_PLAN.md missing on HEAD. "
        f"Captain must commit an APPROVED plan before changing product files ({rel})."
    )

status, reason = check_status(committed)
if reason:
    deny(
        f"Plan-approval hook: committed IMPLEMENTATION_PLAN.md is not APPROVED "
        f"(reason: {reason}, found Status: {status or 'none'}). Working-tree edits "
        f"to the plan do not unlock product files — commit Captain approval first before editing {rel}."
    )

if not approval_record_ok(committed):
    deny(
        f"Plan-approval hook: committed plan lacks an unambiguous, real Approval Record "
        f"(Approved by + Approval date must be filled once or match, not placeholders) before "
        f"editing {rel}."
    )

branch = current_branch()
if branch in PROTECTED:
    deny(
        f"Plan-approval hook: refuse product edits on protected branch '{branch}'. "
        f"Create a feature/fix branch first."
    )

allow()
PY
