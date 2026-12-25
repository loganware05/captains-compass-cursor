"""Safe Markdown and zero-JS CSP-restricted HTML renderers for Captain's Bridge."""

from __future__ import annotations

import html
from typing import Any


def _esc_md(value: Any) -> str:
    text = str(value if value is not None else "")
    text = text.replace("\r", " ").replace("\n", " ")
    return (
        html.escape(text, quote=True)
        .replace("|", "&#124;")
        .replace("[", "&#91;")
        .replace("]", "&#93;")
        .replace("`", "&#96;")
    )


def _esc_html(value: Any) -> str:
    return html.escape(str(value if value is not None else ""), quote=True)


def render_markdown(snapshot: dict[str, Any]) -> str:
    plan = snapshot["plan"]
    rt = snapshot["runtime"]
    s = rt["summary"]
    audit = snapshot["audit"]
    inv = snapshot["inventory"]
    alerts = ", ".join(_esc_md(a) for a in snapshot.get("alerts") or []) or "none"

    lines = [
        "# Captain's Bridge Snapshot",
        "",
        f"- Checked at: `{_esc_md(snapshot['checked_at'])}`",
        f"- Attention required: `{str(bool(snapshot['attention_required'])).lower()}`",
        f"- Alerts: {alerts}",
        f"- Mode: read-only (`authority_mutation=false`, `auto_resumed=false`, `auto_cancelled=false`)",
        "",
        "## Plan Authority",
        "",
        "| Field | Value |",
        "| --- | --- |",
        f"| Title | {_esc_md(plan['title'])} |",
        f"| Plan ID | {_esc_md(plan['plan_id'] or '(none)')} |",
        f"| State | {_esc_md(plan['state'] or '(missing/conflicting)')} |",
        f"| Revision | {_esc_md(plan['revision'] or '(none)')} |",
        f"| T3 Start | {_esc_md(plan['t3_start']['reason'])} |",
        f"| Wave Init | {_esc_md(plan['wave_init']['reason'])} |",
        "",
        "## Runtime Recovery",
        "",
        f"active={s['active']} · stale={s['stale']} · terminal={s['terminal']} · corrupt={s['corrupt']}",
        "",
    ]

    execs = rt.get("executions") or []
    if execs:
        lines.extend(
            [
                "| Execution | Class | Status | Recommended |",
                "| --- | --- | --- | --- |",
            ]
        )
        for item in execs:
            lines.append(
                f"| {_esc_md(item['execution_id'])} | {_esc_md(item['classification'])} | "
                f"{_esc_md(item['status'])} | {_esc_md(item['recommended_action'])} |"
            )
    else:
        lines.append("No recorded executions.")

    lines.extend(["", "## Audit Log", ""])
    if audit.get("error"):
        lines.append(f"Error: `{_esc_md(audit['error'])}`")
    elif audit.get("recent"):
        lines.append(f"Total entries: {audit['count']}")
        for entry in audit["recent"]:
            lines.append(
                f"- `{_esc_md(entry.get('at'))}` {_esc_md(entry.get('action'))} "
                f"{_esc_md(entry.get('target'))} ({_esc_md(entry.get('reason'))})"
            )
    else:
        lines.append("No recovery audit entries.")

    lines.extend(
        [
            "",
            "## Inventory",
            "",
            f"VERSION={_esc_md(inv['version'])} · agents={inv['agents']} · "
            f"skills={inv['skills']} · hooks={inv['hooks']}",
            "",
        ]
    )
    return "\n".join(lines)


def render_html(snapshot: dict[str, Any]) -> str:
    plan = snapshot["plan"]
    rt = snapshot["runtime"]
    s = rt["summary"]
    audit = snapshot["audit"]
    inv = snapshot["inventory"]

    alert_items = "".join(
        f"<li class='alert'>{_esc_html(a)}</li>" for a in snapshot.get("alerts") or []
    ) or "<li class='ok'>none</li>"

    exec_rows = "".join(
        "<tr>"
        f"<td>{_esc_html(item['execution_id'])}</td>"
        f"<td>{_esc_html(item['classification'])}</td>"
        f"<td>{_esc_html(item['status'])}</td>"
        f"<td>{_esc_html(item['recommended_action'])}</td>"
        "</tr>"
        for item in rt.get("executions") or []
    ) or "<tr><td colspan='4'>No recorded executions.</td></tr>"

    if audit.get("error"):
        audit_html = f"<p class='alert'>Audit error: {_esc_html(audit['error'])}</p>"
    elif audit.get("recent"):
        items = "".join(
            f"<li><code>{_esc_html(e.get('at'))}</code> "
            f"{_esc_html(e.get('action'))} {_esc_html(e.get('target'))} "
            f"({_esc_html(e.get('reason'))})</li>"
            for e in audit["recent"]
        )
        audit_html = f"<p>Total entries: {int(audit['count'])}</p><ul>{items}</ul>"
    else:
        audit_html = "<p>No recovery audit entries.</p>"

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>Captain's Bridge Snapshot</title>
<style>
  body {{ font-family: -apple-system, BlinkMacSystemFont, sans-serif; margin: 2rem; color: #111827; background: #f8fafc; }}
  h1, h2 {{ margin-top: 1.5rem; }}
  table {{ border-collapse: collapse; width: 100%; background: #fff; margin-top: 0.5rem; }}
  th, td {{ border: 1px solid #cbd5e1; padding: 0.45rem 0.65rem; text-align: left; font-size: 0.92rem; }}
  th {{ background: #e2e8f0; }}
  .alert {{ color: #991b1b; font-weight: 600; }}
  .ok {{ color: #166534; font-weight: 600; }}
  .meta {{ color: #475569; font-size: 0.9rem; }}
</style>
</head>
<body>
  <h1>Captain's Bridge Snapshot</h1>
  <p class="meta">Checked at: <code>{_esc_html(snapshot['checked_at'])}</code> · Read-only (<code>authority_mutation=false</code>, <code>auto_resumed=false</code>, <code>auto_cancelled=false</code>)</p>
  <h2>Alerts</h2>
  <ul>{alert_items}</ul>
  <h2>Plan Authority</h2>
  <table>
    <tr><th>Title</th><td>{_esc_html(plan['title'])}</td></tr>
    <tr><th>Plan ID</th><td>{_esc_html(plan['plan_id'] or '(none)')}</td></tr>
    <tr><th>State</th><td>{_esc_html(plan['state'] or '(missing/conflicting)')}</td></tr>
    <tr><th>Revision</th><td><code>{_esc_html(plan['revision'] or '(none)')}</code></td></tr>
    <tr><th>T3 Start</th><td>{_esc_html(plan['t3_start']['reason'])}</td></tr>
    <tr><th>Wave Init</th><td>{_esc_html(plan['wave_init']['reason'])}</td></tr>
  </table>
  <h2>Runtime Recovery</h2>
  <p>active={int(s['active'])} · stale={int(s['stale'])} · terminal={int(s['terminal'])} · corrupt={int(s['corrupt'])}</p>
  <table>
    <thead><tr><th>Execution</th><th>Class</th><th>Status</th><th>Recommended</th></tr></thead>
    <tbody>{exec_rows}</tbody>
  </table>
  <h2>Recovery Audit Log</h2>
  {audit_html}
  <h2>Inventory</h2>
  <p>VERSION={_esc_html(inv['version'])} · agents={int(inv['agents'])} · skills={int(inv['skills'])} · hooks={int(inv['hooks'])}</p>
</body>
</html>
"""
