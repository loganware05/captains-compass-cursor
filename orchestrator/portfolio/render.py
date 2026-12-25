"""Safe Markdown and zero-JS CSP-restricted HTML renderers for portfolio reports."""

from __future__ import annotations

import html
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


def _fmt_remaining(value: Any) -> str:
    if value is None:
        return "unknown"
    try:
        number = float(value)
    except (TypeError, ValueError):
        return "unknown"
    if number.is_integer():
        return f"{int(number)}%"
    return f"{number:g}%"


def render_portfolio_markdown(report: dict[str, Any]) -> str:
    summary = report.get("summary") or {}
    contention = report.get("contention") or {}
    portfolio_alerts = report.get("portfolio_alerts") or []
    repos = report.get("repos") or []

    alerts_md = ", ".join(_esc_md(a) for a in portfolio_alerts) or "none"
    requesters_md = ", ".join(_esc_md(r) for r in contention.get("codex_requesters") or []) or "none"

    lines = [
        "# Global Portfolio Coordination",
        "",
        f"- Checked at: `{_esc_md(report.get('checked_at'))}`",
        f"- Schema: `{_esc_md(report.get('schema_version'))}`",
        f"- Attention required: `{str(bool(report.get('attention_required'))).lower()}`",
        f"- Portfolio alerts: {alerts_md}",
        "- Mode: read-only (`authority_mutation=false`, `auto_dispatched=false`, `cross_repo_writes=false`)",
        "",
        "## Summary",
        "",
        (
            f"total={int(summary.get('total', 0))} · "
            f"critical={int(summary.get('critical', 0))} · "
            f"warning={int(summary.get('warning', 0))} · "
            f"ready={int(summary.get('ready', 0))} · "
            f"idle={int(summary.get('idle', 0))} · "
            f"errors={int(summary.get('errors', 0))}"
        ),
        "",
        "## Codex Resource Contention",
        "",
        "| Field | Value |",
        "| --- | --- |",
        f"| Provider | {_esc_md(contention.get('provider'))} |",
        f"| Requesters | {requesters_md} |",
        f"| Contention | {str(bool(contention.get('codex_contention'))).lower()} |",
        f"| Reserve risk | {str(bool(contention.get('codex_reserve_risk'))).lower()} |",
        f"| Weekly remaining | {_esc_md(_fmt_remaining(contention.get('codex_weekly_remaining')))} |",
        f"| Early stop threshold | {_esc_md(_fmt_remaining(contention.get('early_stop_threshold')))} |",
        f"| Protected reserve | {_esc_md(_fmt_remaining(contention.get('protected_threshold')))} |",
        "",
        "## Attention-Ranked Repositories",
        "",
    ]

    if repos:
        lines.extend(
            [
                "| Rank | Repo | Level | Priority | Plan | Title | T3 Start | Runtime (A/S/T/C) | Codex | Alerts | Tags |",
                "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
            ]
        )
        for item in repos:
            plan = item.get("plan") or {}
            rt = item.get("runtime_summary") or {}
            t3 = plan.get("t3_start") or {}
            item_alerts = ", ".join(_esc_md(a) for a in item.get("alerts") or []) or "none"
            tags = ", ".join(_esc_md(t) for t in item.get("tags") or []) or "none"
            runtime_txt = (
                f"{int(rt.get('active', 0))}/"
                f"{int(rt.get('stale', 0))}/"
                f"{int(rt.get('terminal', 0))}/"
                f"{int(rt.get('corrupt', 0))}"
            )
            plan_label = plan.get("plan_id") or "(none)"
            title_label = plan.get("title") or "(none)"
            lines.append(
                f"| {int(item.get('rank', 0))} "
                f"| {_esc_md(item.get('id'))} "
                f"| {_esc_md(item.get('attention_level'))} "
                f"| {int(item.get('priority', 0))} "
                f"| {_esc_md(plan_label)} "
                f"| {_esc_md(title_label)} "
                f"| {_esc_md(t3.get('reason'))} "
                f"| {runtime_txt} "
                f"| {str(bool(item.get('requests_codex'))).lower()} "
                f"| {item_alerts} "
                f"| {tags} |"
            )
    else:
        lines.append("No repositories configured.")

    lines.append("")
    return "\n".join(lines)


def render_portfolio_html(report: dict[str, Any]) -> str:
    summary = report.get("summary") or {}
    contention = report.get("contention") or {}
    portfolio_alerts = report.get("portfolio_alerts") or []
    repos = report.get("repos") or []

    alert_items = "".join(
        f"<li class='alert'>{_esc_html(a)}</li>" for a in portfolio_alerts
    ) or "<li class='ok'>none</li>"

    requesters_html = ", ".join(
        f"<code>{_esc_html(r)}</code>" for r in contention.get("codex_requesters") or []
    ) or "none"

    repo_rows = "".join(
        _render_repo_row_html(item) for item in repos
    ) or "<tr><td colspan='11'>No repositories configured.</td></tr>"

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>Global Portfolio Coordination</title>
<style>
  body {{ font-family: -apple-system, BlinkMacSystemFont, sans-serif; margin: 2rem; color: #111827; background: #f8fafc; }}
  h1, h2 {{ margin-top: 1.5rem; }}
  table {{ border-collapse: collapse; width: 100%; background: #fff; margin-top: 0.5rem; }}
  th, td {{ border: 1px solid #cbd5e1; padding: 0.45rem 0.65rem; text-align: left; font-size: 0.9rem; }}
  th {{ background: #e2e8f0; }}
  .alert {{ color: #991b1b; font-weight: 600; }}
  .ok {{ color: #166534; font-weight: 600; }}
  .meta {{ color: #475569; font-size: 0.9rem; }}
</style>
</head>
<body>
  <h1>Global Portfolio Coordination</h1>
  <p class="meta">Checked at: <code>{_esc_html(report.get('checked_at'))}</code> · Schema: <code>{_esc_html(report.get('schema_version'))}</code> · Read-only (<code>authority_mutation=false</code>, <code>auto_dispatched=false</code>, <code>cross_repo_writes=false</code>)</p>
  <h2>Portfolio Alerts</h2>
  <ul>{alert_items}</ul>
  <h2>Summary</h2>
  <p>total={int(summary.get('total', 0))} · critical={int(summary.get('critical', 0))} · warning={int(summary.get('warning', 0))} · ready={int(summary.get('ready', 0))} · idle={int(summary.get('idle', 0))} · errors={int(summary.get('errors', 0))}</p>
  <h2>Codex Resource Contention</h2>
  <table>
    <tr><th>Provider</th><td>{_esc_html(contention.get('provider'))}</td></tr>
    <tr><th>Requesters</th><td>{requesters_html}</td></tr>
    <tr><th>Contention</th><td>{_esc_html(str(bool(contention.get('codex_contention'))).lower())}</td></tr>
    <tr><th>Reserve risk</th><td>{_esc_html(str(bool(contention.get('codex_reserve_risk'))).lower())}</td></tr>
    <tr><th>Weekly remaining</th><td>{_esc_html(_fmt_remaining(contention.get('codex_weekly_remaining')))}</td></tr>
    <tr><th>Early stop threshold</th><td>{_esc_html(_fmt_remaining(contention.get('early_stop_threshold')))}</td></tr>
    <tr><th>Protected reserve</th><td>{_esc_html(_fmt_remaining(contention.get('protected_threshold')))}</td></tr>
  </table>
  <h2>Attention-Ranked Repositories</h2>
  <table>
    <thead>
      <tr>
        <th>Rank</th><th>Repo</th><th>Level</th><th>Priority</th>
        <th>Plan</th><th>Title</th><th>T3 Start</th>
        <th>Runtime (A/S/T/C)</th><th>Codex</th><th>Alerts</th><th>Tags</th>
      </tr>
    </thead>
    <tbody>{repo_rows}</tbody>
  </table>
</body>
</html>
"""


def _render_repo_row_html(item: dict[str, Any]) -> str:
    plan = item.get("plan") or {}
    rt = item.get("runtime_summary") or {}
    t3 = plan.get("t3_start") or {}
    item_alerts = ", ".join(_esc_html(a) for a in item.get("alerts") or []) or "none"
    tags = ", ".join(_esc_html(t) for t in item.get("tags") or []) or "none"
    runtime_txt = (
        f"{int(rt.get('active', 0))}/"
        f"{int(rt.get('stale', 0))}/"
        f"{int(rt.get('terminal', 0))}/"
        f"{int(rt.get('corrupt', 0))}"
    )
    return (
        "<tr>"
        f"<td>{int(item.get('rank', 0))}</td>"
        f"<td>{_esc_html(item.get('id'))}</td>"
        f"<td>{_esc_html(item.get('attention_level'))}</td>"
        f"<td>{int(item.get('priority', 0))}</td>"
        f"<td>{_esc_html(plan.get('plan_id') or '(none)')}</td>"
        f"<td>{_esc_html(plan.get('title') or '(none)')}</td>"
        f"<td>{_esc_html(t3.get('reason'))}</td>"
        f"<td>{runtime_txt}</td>"
        f"<td>{_esc_html(str(bool(item.get('requests_codex'))).lower())}</td>"
        f"<td>{item_alerts}</td>"
        f"<td>{tags}</td>"
        "</tr>"
    )
