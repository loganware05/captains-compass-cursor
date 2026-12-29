"""Safe Markdown and JSON renderers for Captain briefings (zero external assets)."""

from __future__ import annotations

import html
import json
from typing import Any


def _esc_md(value: Any) -> str:
    """Escape untrusted text for safe inline Markdown output."""
    text = str(value if value is not None else "")
    text = text.replace("\r", " ").replace("\n", " ")
    return (
        html.escape(text, quote=True)
        .replace("|", "&#124;")
        .replace("[", "&#91;")
        .replace("]", "&#93;")
        .replace("`", "&#96;")
    )


def render_json(briefing: dict[str, Any]) -> str:
    """Render a briefing or dictation result as deterministic indented JSON."""
    return json.dumps(briefing, indent=2, sort_keys=True) + "\n"


def render_markdown(briefing: dict[str, Any]) -> str:
    """Render a Captain briefing as escaped Markdown with zero scripts/external assets."""
    bridge = briefing.get("bridge") or {}
    plan = bridge.get("plan") or {}
    rt = bridge.get("runtime") or {}
    summary = rt.get("summary") or {}
    alerts = ", ".join(_esc_md(a) for a in bridge.get("alerts") or []) or "none"

    lines = [
        "# Captain Briefing",
        "",
        f"- Checked at: `{_esc_md(briefing.get('checked_at'))}`",
    ]
    if briefing.get("objective"):
        lines.append(f"- Objective: {_esc_md(briefing.get('objective'))}")
    lines.extend(
        [
            "- Mode: read-only "
            f"(`non_authoritative_reference={str(bool(briefing.get('non_authoritative_reference', True))).lower()}`, "
            f"`approved_for_execution={str(bool(briefing.get('approved_for_execution', False))).lower()}`, "
            f"`authority_mutation={str(bool(briefing.get('authority_mutation', False))).lower()}`)",
            "",
            "## Bridge Status & Alerts",
            "",
            f"- Attention required: `{str(bool(bridge.get('attention_required'))).lower()}`",
            f"- Alerts: {alerts}",
            "",
            "| Field | Value |",
            "| --- | --- |",
            f"| Plan Title | {_esc_md(plan.get('title') or '(none)')} |",
            f"| Plan ID | {_esc_md(plan.get('plan_id') or '(none)')} |",
            f"| State | {_esc_md(plan.get('state') or '(missing/conflicting)')} |",
            f"| Revision | {_esc_md(plan.get('revision') or '(none)')} |",
            f"| T3 Start | {_esc_md((plan.get('t3_start') or {}).get('reason') or '(unknown)')} |",
            f"| Wave Init | {_esc_md((plan.get('wave_init') or {}).get('reason') or '(unknown)')} |",
            "",
            f"Runtime: active={int(summary.get('active') or 0)} · "
            f"stale={int(summary.get('stale') or 0)} · "
            f"terminal={int(summary.get('terminal') or 0)} · "
            f"corrupt={int(summary.get('corrupt') or 0)}",
            "",
        ]
    )

    brain = briefing.get("brain_context") or {}
    lines.extend(["## Brain Context", ""])
    if not brain.get("enabled"):
        lines.append("Disabled (`COMPASS_BRAIN_ENABLED=1` required for keyword context).")
    elif brain.get("error"):
        lines.append(f"Error: `{_esc_md(brain.get('error'))}`")
    else:
        lines.append(
            f"Status: `{_esc_md(brain.get('status'))}` · "
            f"Mode: `{_esc_md(brain.get('mode') or 'keyword')}` · "
            f"Freshness: `{_esc_md(brain.get('freshness') or 'unknown')}` · "
            f"Evidence linked: `{str(bool(brain.get('evidence_linked'))).lower()}`"
        )
        hits = brain.get("hits") or []
        if hits:
            lines.append("")
            for hit in hits:
                lines.append(
                    f"- `{_esc_md(hit.get('item_id'))}` ({_esc_md(hit.get('kind'))}): "
                    f"{_esc_md(hit.get('title'))} — {_esc_md(hit.get('summary'))}"
                )
        else:
            lines.append("No keyword knowledge hits.")

    adrs = briefing.get("recent_adrs") or {}
    lines.extend(["", "## Recent Decisions (ADRs)", ""])
    if adrs.get("error"):
        lines.append(f"Error: `{_esc_md(adrs.get('error'))}`")
    elif adrs.get("items"):
        for adr in adrs["items"]:
            lines.append(
                f"- `{_esc_md(adr.get('adr_id'))}` — **{_esc_md(adr.get('title'))}**: "
                f"{_esc_md(adr.get('summary'))}"
            )
    else:
        lines.append("No ADR entries found.")

    attempts = briefing.get("recent_attempts") or {}
    lines.extend(["", "## Recent Attempts", ""])
    if attempts.get("error"):
        lines.append(f"Error: `{_esc_md(attempts.get('error'))}`")
    elif attempts.get("items"):
        lines.extend(
            [
                "| Attempt | Problem | Disposition | Outcome |",
                "| --- | --- | --- | --- |",
            ]
        )
        for item in attempts["items"]:
            lines.append(
                f"| {_esc_md(item.get('attempt_id'))} | {_esc_md(item.get('problem_id'))} | "
                f"{_esc_md(item.get('disposition'))} | {_esc_md(item.get('observed_outcome'))} |"
            )
    else:
        lines.append("No recorded attempts.")

    obs = briefing.get("session_observations") or {}
    lines.extend(["", "## Session Observations", ""])
    if not obs.get("enabled"):
        lines.append(
            "Disabled (`COMPASS_BRAIN_ENABLED=1` and `COMPASS_SESSION_MEMORY_ENABLED=1` required)."
        )
    elif obs.get("error"):
        lines.append(f"Error: `{_esc_md(obs.get('error'))}`")
    elif obs.get("items"):
        for item in obs["items"]:
            lines.append(
                f"- `{_esc_md(item.get('observation_id'))}` ({_esc_md(item.get('created_at'))}) "
                f"**{_esc_md(item.get('title'))}**: {_esc_md(item.get('summary'))}"
            )
    else:
        lines.append("No session observations found.")

    prompts = briefing.get("learning_prompts") or []
    lines.extend(["", "## Socratic Learning Prompts", ""])
    if prompts:
        for prompt in prompts:
            lines.append(
                f"- `{_esc_md(prompt.get('category'))}` ({_esc_md(prompt.get('source_ref'))}): "
                f"{_esc_md(prompt.get('question'))}"
            )
            if prompt.get("verification_hint"):
                lines.append(f"  - Verify: {_esc_md(prompt.get('verification_hint'))}")
    else:
        lines.append("No learning prompts generated from current repository facts.")

    lines.append("")
    return "\n".join(lines)
