"""Display only generated documents, never raw evidence."""

import html
import json
import re


def render_json(document):
    return (
        json.dumps(document, indent=2, allow_nan=False)
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("&", "\\u0026")
    )


def _escape(value):
    text = html.escape(str(value)).replace("\n", " ").replace("\r", " ")
    return re.sub(r"([\\`*_{}\[\]()#+.!|~:-])", r"\\\1", text)


def render_markdown(document):
    title = "scorecard" if "verdict" in document else "pilot plan"
    lines = [f"# DeskDive {title}", ""]
    for key, value in document.items():
        if key == "policy":
            lines.extend(["", "## Policy", ""])
            for field, setting in value.items():
                if isinstance(setting, list):
                    setting = ", ".join(setting) or "[]"
                lines.append(f"- **{_escape(field)}** {_escape(setting)}")
            lines.append("")
        elif key in ("steps", "checks"):
            lines.extend(["", f"## {key.title()}", ""])
            for row in value:
                lines.append("- " + " — ".join(_escape(v) for v in row.values()))
            lines.append("")
        else:
            if isinstance(value, (list, dict)):
                value = json.dumps(value)
            lines.append(f"- **{_escape(key)}** {_escape(value)}")
    return "\n".join(lines)
