"""Pure eligibility checks for the current implementation plan."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from enum import Enum


class Action(Enum):
    T3_START = "t3_start"
    WAVE_INIT = "wave_init"
    WAVE_ADVANCE = "wave_advance"
    WAVE_CONTINUE = "wave_continue"


@dataclass(frozen=True)
class Decision:
    action: Action
    observed_id: str
    state: str
    revision: str
    reason: str

    @property
    def eligible(self) -> bool:
        return self.reason == "eligible"


def revision_hash(text: str) -> str:
    return hashlib.sha256((text or "").encode("utf-8")).hexdigest()[:16]


def valid_id(value: str) -> bool:
    return bool(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", value))


_FIELD = re.compile(r"(?:-\s+)?(plan\s+id|status)\s*:(.*)", re.I | re.ASCII)
_ROW = re.compile(r"\|\s*(plan\s+id|status)\s*\|(.*)", re.I | re.ASCII)
_FENCE = re.compile(r"(`{3,}|~{3,})")


def _unwrap(value: str) -> str:
    value = value.strip()
    for marker in ("**", "*", "`"):
        if value.startswith(marker) and value.endswith(marker):
            return value[len(marker):-len(marker)].strip()
    return value


def _fields(text: str) -> tuple[set[str], set[str]]:
    ids, states = set(), set()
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
        value = _unwrap(value)
        if key.lower() == "status":
            states.add(" ".join(value.split()).upper() if value.isascii() else "")
        else:
            ids.add(value)
    return ids, states


def parse_plan_document(text: str) -> tuple[str, str]:
    ids, states = _fields(text)
    return (next(iter(ids)) if len(ids) == 1 else "",
            next(iter(states)) if len(states) == 1 else "")


def allows(action: Action, state: str) -> bool:
    return isinstance(action, Action) and (
        state in {"APPROVED", "IN PROGRESS"}
        or (action is Action.T3_START and state == "VALIDATING")
    )


def decide(action: Action, expected_id: str, text: str) -> Decision:
    ids, states = _fields(text)
    observed = next(iter(ids)) if len(ids) == 1 else ""
    state = next(iter(states)) if len(states) == 1 else ""
    if len(ids) > 1 or len(states) > 1:
        reason = "conflicting_metadata"
    elif not observed or not state:
        reason = "missing_metadata"
    elif not valid_id(observed) or observed != expected_id:
        reason = "invalid_or_mismatched_id"
    elif not allows(action, state):
        reason = "state_denied"
    else:
        reason = "eligible"
    known = {"APPROVED", "IN PROGRESS", "VALIDATING", "PAUSED", "STOPPED",
             "COMPLETE", "REJECTED", "DRAFT"}
    return Decision(action, observed if valid_id(observed) else "",
                    state if state in known else "UNKNOWN", revision_hash(text), reason)
