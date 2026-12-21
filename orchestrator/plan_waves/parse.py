"""Parse wave definitions from IMPLEMENTATION_PLAN.md."""

from __future__ import annotations

import re
from typing import Any

from orchestrator.kernel.authority import Action, decide, revision_hash
from orchestrator.plan_waves.errors import PlanWavesError

_WAVE_HEADING = re.compile(
    r"^#{2,3}\s+Wave\s+([A-Za-z0-9]+)\s*[—\-–:]\s*(.+?)\s*$",
    re.MULTILINE,
)
_OPTIONAL = re.compile(r"\boptional\b", re.IGNORECASE)
_YAML_WAVES = re.compile(
    r"```ya?ml\s*\nwaves:\s*\n((?:[ \t]+.+\n)+)```",
    re.IGNORECASE,
)


def require_approved_plan(
    text: str, plan_id: str, action: Action = Action.WAVE_INIT
) -> tuple[str, str]:
    result = decide(action, plan_id, text)
    if not result.eligible:
        raise PlanWavesError(f"wave refused ({result.reason}) — never forge APPROVED")
    return result.observed_id, result.state


def _wave_from_yaml_block(text: str) -> list[dict[str, Any]] | None:
    match = _YAML_WAVES.search(text or "")
    if not match:
        return None
    waves: list[dict[str, Any]] = []
    for line in match.group(1).splitlines():
        line = line.strip()
        if not line.startswith("-"):
            continue
        # - id: A  title: Foo  optional: true
        wid = ""
        title = ""
        optional = False
        body = line.lstrip("-").strip()
        for part in re.split(r"\s{2,}|\s+(?=\w+:)", body):
            if ":" not in part:
                continue
            key, val = part.split(":", 1)
            key = key.strip().lower()
            val = val.strip().strip("\"'")
            if key in ("id", "wave_id", "wave"):
                wid = val
            elif key == "title":
                title = val
            elif key == "optional":
                optional = val.lower() in ("1", "true", "yes", "on")
        if not wid:
            continue
        waves.append(
            {
                "wave_id": wid if wid.lower().startswith("wave") else f"wave-{wid}",
                "title": title or f"Wave {wid}",
                "optional": optional,
            }
        )
    return waves or None


def parse_waves_from_plan(text: str) -> list[dict[str, Any]]:
    yaml_waves = _wave_from_yaml_block(text)
    if yaml_waves:
        return yaml_waves
    found: list[dict[str, Any]] = []
    for match in _WAVE_HEADING.finditer(text or ""):
        label = match.group(1).strip()
        title = match.group(2).strip()
        optional = bool(_OPTIONAL.search(title))
        found.append(
            {
                "wave_id": f"wave-{label.lower()}",
                "title": f"Wave {label} — {title}",
                "optional": optional,
            }
        )
    if not found:
        raise PlanWavesError(
            "no Wave headings (##/### Wave X — …) or yaml waves: block found"
        )
    return found
