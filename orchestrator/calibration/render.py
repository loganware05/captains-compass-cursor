"""Safe Markdown and zero-JS CSP-restricted HTML renderers for calibration reports."""

from __future__ import annotations

import html
import math
from typing import Any


def _esc_md(value: Any) -> str:
    text = str(value if value is not None else "")
    text = text.replace("\r", " ").replace("\n", " ")
    return (
        html.escape(text, quote=True)
        .replace("[", "&#91;")
        .replace("]", "&#93;")
        .replace("(", "&#40;")
        .replace(")", "&#41;")
        .replace("|", "&#124;")
        .replace("*", "&#42;")
        .replace("_", "&#95;")
        .replace("`", "&#96;")
    )


def _esc_html(value: Any) -> str:
    return html.escape(str(value if value is not None else ""), quote=True)


def _fmt_rate(value: Any) -> str:
    if value is None or isinstance(value, bool):
        return "n/a"
    if not isinstance(value, (int, float)):
        return "n/a"
    num = float(value)
    if not math.isfinite(num):
        return "n/a"
    return f"{num * 100:.1f}%"


def _fmt_number(value: Any) -> str:
    if value is None or isinstance(value, bool):
        return "n/a"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        if not math.isfinite(value):
            return "n/a"
        return f"{value:g}"
    return "n/a"


def render_calibration_markdown(report: dict[str, Any]) -> str:
    summary = report.get("summary") or {}
    groups = report.get("groups") or []
    notes = report.get("calibration_notes") or []

    lines = [
        "# Measured Outcome Calibration",
        "",
        f"- Schema: `{_esc_md(report.get('schema_version'))}`",
        f"- Min samples: `{int(report.get('min_samples', 0))}`",
        (
            "- Mode: proposal-only ("
            f"`proposal_only={str(bool(report.get('proposal_only', True))).lower()}`, "
            f"`auto_applied={str(bool(report.get('auto_applied', False))).lower()}`, "
            f"`routing_mutated={str(bool(report.get('routing_mutated', False))).lower()}`, "
            f"`scores_invented={str(bool(report.get('scores_invented', False))).lower()}`, "
            f"`authority_mutation={str(bool(report.get('authority_mutation', False))).lower()}`)"
        ),
        "",
        "## Summary",
        "",
        (
            f"records={int(summary.get('total_records', 0))} · "
            f"groups={int(summary.get('total_groups', 0))} · "
            f"advisory={int(summary.get('advisory_groups', 0))} · "
            f"insufficient_samples={int(summary.get('insufficient_sample_groups', 0))}"
        ),
        "",
        "## Outcome Groups",
        "",
    ]

    if groups:
        lines.extend(
            [
                "| Provider | Model | Task | Samples | Merged | Merge Rate | Conflict-Free | First-Pass CI | Avg Duration (min) | Avg Human Edits | Tests Added | Quota/Merged | Quota Samples | Status |",
                "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
            ]
        )
        for group in groups:
            lines.append(
                f"| {_esc_md(group.get('provider'))} "
                f"| {_esc_md(group.get('model'))} "
                f"| {_esc_md(group.get('task'))} "
                f"| {int(group.get('count', 0))} "
                f"| {int(group.get('merged_count', 0))} "
                f"| {_esc_md(_fmt_rate(group.get('merge_rate')))} "
                f"| {_esc_md(_fmt_rate(group.get('conflict_free_rate')))} "
                f"| {_esc_md(_fmt_rate(group.get('first_pass_ci_rate')))} "
                f"| {_esc_md(_fmt_number(group.get('avg_duration_minutes')))} "
                f"| {_esc_md(_fmt_number(group.get('avg_human_edits')))} "
                f"| {_esc_md(_fmt_number(group.get('total_tests_added')))} "
                f"| {_esc_md(_fmt_number(group.get('quota_pts_per_merged')))} "
                f"| {int(group.get('quota_samples', 0))} "
                f"| {_esc_md(group.get('status'))} |"
            )
    else:
        lines.append("No outcome records available.")

    lines.extend(["", "## Calibration Notes", ""])
    if notes:
        lines.extend(
            [
                "| Provider | Model | Task | Samples | Min Samples | Status | Note |",
                "| --- | --- | --- | --- | --- | --- | --- |",
            ]
        )
        for note in notes:
            lines.append(
                f"| {_esc_md(note.get('provider'))} "
                f"| {_esc_md(note.get('model'))} "
                f"| {_esc_md(note.get('task'))} "
                f"| {int(note.get('count', 0))} "
                f"| {int(note.get('min_samples', 0))} "
                f"| {_esc_md(note.get('status'))} "
                f"| {_esc_md(note.get('message'))} |"
            )
    else:
        lines.append("No calibration notes generated.")

    lines.append("")
    return "\n".join(lines)


def render_calibration_html(report: dict[str, Any]) -> str:
    summary = report.get("summary") or {}
    groups = report.get("groups") or []
    notes = report.get("calibration_notes") or []

    group_rows = "".join(
        _render_group_row_html(group) for group in groups
    ) or "<tr><td colspan='14'>No outcome records available.</td></tr>"

    note_rows = "".join(
        _render_note_row_html(note) for note in notes
    ) or "<tr><td colspan='7'>No calibration notes generated.</td></tr>"

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>Measured Outcome Calibration</title>
<style>
  body {{ font-family: -apple-system, BlinkMacSystemFont, sans-serif; margin: 2rem; color: #111827; background: #f8fafc; }}
  h1, h2 {{ margin-top: 1.5rem; }}
  table {{ border-collapse: collapse; width: 100%; background: #fff; margin-top: 0.5rem; }}
  th, td {{ border: 1px solid #cbd5e1; padding: 0.45rem 0.65rem; text-align: left; font-size: 0.9rem; }}
  th {{ background: #e2e8f0; }}
  .advisory {{ color: #166534; font-weight: 600; }}
  .insufficient {{ color: #92400e; font-weight: 600; }}
  .meta {{ color: #475569; font-size: 0.9rem; }}
</style>
</head>
<body>
  <h1>Measured Outcome Calibration</h1>
  <p class="meta">Schema: <code>{_esc_html(report.get('schema_version'))}</code> · Min samples: <code>{int(report.get('min_samples', 0))}</code> · Proposal-only (<code>proposal_only={_esc_html(str(bool(report.get('proposal_only', True))).lower())}</code>, <code>auto_applied={_esc_html(str(bool(report.get('auto_applied', False))).lower())}</code>, <code>routing_mutated={_esc_html(str(bool(report.get('routing_mutated', False))).lower())}</code>, <code>scores_invented={_esc_html(str(bool(report.get('scores_invented', False))).lower())}</code>, <code>authority_mutation={_esc_html(str(bool(report.get('authority_mutation', False))).lower())}</code>)</p>
  <h2>Summary</h2>
  <p>records={int(summary.get('total_records', 0))} · groups={int(summary.get('total_groups', 0))} · advisory={int(summary.get('advisory_groups', 0))} · insufficient_samples={int(summary.get('insufficient_sample_groups', 0))}</p>
  <h2>Outcome Groups</h2>
  <table>
    <thead>
      <tr>
        <th>Provider</th><th>Model</th><th>Task</th><th>Samples</th><th>Merged</th>
        <th>Merge Rate</th><th>Conflict-Free</th><th>First-Pass CI</th>
        <th>Avg Duration (min)</th><th>Avg Human Edits</th><th>Tests Added</th>
        <th>Quota/Merged</th><th>Quota Samples</th><th>Status</th>
      </tr>
    </thead>
    <tbody>{group_rows}</tbody>
  </table>
  <h2>Calibration Notes</h2>
  <table>
    <thead>
      <tr>
        <th>Provider</th><th>Model</th><th>Task</th><th>Samples</th>
        <th>Min Samples</th><th>Status</th><th>Note</th>
      </tr>
    </thead>
    <tbody>{note_rows}</tbody>
  </table>
</body>
</html>
"""


def _render_group_row_html(group: dict[str, Any]) -> str:
    status_class = "advisory" if group.get("status") == "advisory" else "insufficient"
    return (
        "<tr>"
        f"<td>{_esc_html(group.get('provider'))}</td>"
        f"<td>{_esc_html(group.get('model'))}</td>"
        f"<td>{_esc_html(group.get('task'))}</td>"
        f"<td>{int(group.get('count', 0))}</td>"
        f"<td>{int(group.get('merged_count', 0))}</td>"
        f"<td>{_esc_html(_fmt_rate(group.get('merge_rate')))}</td>"
        f"<td>{_esc_html(_fmt_rate(group.get('conflict_free_rate')))}</td>"
        f"<td>{_esc_html(_fmt_rate(group.get('first_pass_ci_rate')))}</td>"
        f"<td>{_esc_html(_fmt_number(group.get('avg_duration_minutes')))}</td>"
        f"<td>{_esc_html(_fmt_number(group.get('avg_human_edits')))}</td>"
        f"<td>{_esc_html(_fmt_number(group.get('total_tests_added')))}</td>"
        f"<td>{_esc_html(_fmt_number(group.get('quota_pts_per_merged')))}</td>"
        f"<td>{int(group.get('quota_samples', 0))}</td>"
        f"<td class='{status_class}'>{_esc_html(group.get('status'))}</td>"
        "</tr>"
    )


def _render_note_row_html(note: dict[str, Any]) -> str:
    status_class = "advisory" if note.get("status") == "advisory" else "insufficient"
    return (
        "<tr>"
        f"<td>{_esc_html(note.get('provider'))}</td>"
        f"<td>{_esc_html(note.get('model'))}</td>"
        f"<td>{_esc_html(note.get('task'))}</td>"
        f"<td>{int(note.get('count', 0))}</td>"
        f"<td>{int(note.get('min_samples', 0))}</td>"
        f"<td class='{status_class}'>{_esc_html(note.get('status'))}</td>"
        f"<td>{_esc_html(note.get('message'))}</td>"
        "</tr>"
    )
