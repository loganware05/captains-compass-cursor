"""Read-only NorthStar mission-control briefing."""

from __future__ import annotations

import argparse
import html
import json
import math
import sys
from collections.abc import Mapping
from datetime import datetime
from pathlib import Path

from orchestrator.calibration import load_outcome_ledger, score_outcomes
from orchestrator.portfolio import coordinate_portfolio, load_portfolio_manifest

from .snapshot import build_bridge_snapshot
from .watch import (
    _MACOS_SYSTEM_SYMLINKS,
    _atomic_write_text,
    _load_previous_snapshot,
    _reject_symlink_path,
    build_action_checklist,
    diff_snapshots,
)

SCHEMA_VERSION = "northstar.mission_control.v1"
_INPUT_ERRORS = (OSError, ValueError, TypeError, OverflowError, RecursionError)
_FORBIDDEN = ("--apply", "--force", "COMPASS_CAPTAIN_APPROVE=1")


def _guard(path: Path) -> Path:
    # Check before abspath collapses a potential symlink/.. traversal.
    if ".." in path.parts:
        for parent in reversed(path.absolute().parents):
            if parent.is_symlink() and str(parent) not in _MACOS_SYSTEM_SYMLINKS:
                raise ValueError("unsafe parent")
    _reject_symlink_path(path, "file")
    return path


def build_mission_control(
    repo_root: Path,
    *,
    previous_snapshot: Mapping | Path | None = None,
    portfolio_manifest: Path | None = None,
    allowed_root: Path | None = None,
    calibration_ledger: Path | None = None,
    min_samples: int = 3,
    stale_minutes: int = 30,
    log_limit: int = 10,
    codex_weekly_remaining: float | None = None,
    now: datetime | None = None,
) -> dict:
    snapshot = build_bridge_snapshot(
        repo_root, stale_minutes=stale_minutes, log_limit=log_limit, now=now
    )
    checklist = build_action_checklist(snapshot)
    encoded = json.dumps(checklist)
    if any(flag in encoded for flag in _FORBIDDEN):
        raise AssertionError("unsafe action checklist")

    alerts = set(snapshot["alerts"])
    diff = portfolio = calibration = None
    if previous_snapshot is not None:
        try:
            previous = (
                dict(previous_snapshot)
                if isinstance(previous_snapshot, Mapping)
                else _load_previous_snapshot(_guard(Path(previous_snapshot)))
            )
            if previous.get("schema_version") == SCHEMA_VERSION:
                previous = previous.get("snapshot")
            if (
                not isinstance(previous, dict)
                or previous.get("schema_version") != snapshot["schema_version"]
            ):
                raise ValueError("expected a bridge snapshot")
            diff = diff_snapshots(previous, snapshot)
        except _INPUT_ERRORS:
            alerts.add("previous_snapshot_error")

    if portfolio_manifest is not None:
        try:
            entries = load_portfolio_manifest(
                _guard(Path(portfolio_manifest)), allowed_root=allowed_root
            )
            portfolio = coordinate_portfolio(
                entries,
                stale_minutes=stale_minutes,
                log_limit=log_limit,
                codex_weekly_remaining=codex_weekly_remaining,
                now=now,
            )
            alerts.update(portfolio["portfolio_alerts"])
        except _INPUT_ERRORS:
            alerts.add("portfolio_error")

    if calibration_ledger is not None:
        try:
            records = load_outcome_ledger(_guard(Path(calibration_ledger)))
            calibration = score_outcomes(records, min_samples=min_samples)
        except _INPUT_ERRORS:
            alerts.add("calibration_error")

    return {
        "schema_version": SCHEMA_VERSION,
        "checked_at": snapshot["checked_at"],
        "read_only": True,
        "authority_mutation": False,
        "auto_dispatched": False,
        "auto_applied": False,
        "emits_mutating_flags": False,
        "alerts": sorted(alerts),
        "attention_required": bool(alerts),
        "snapshot": snapshot,
        "checklist": checklist,
        "diff": diff,
        "portfolio": portfolio,
        "calibration": calibration,
    }


def _sections(briefing: dict):
    snap = briefing["snapshot"]
    plan = snap["plan"]
    yield "Alerts", briefing["alerts"] or ["No alerts"]
    yield "Bridge", [
        f"Checked {snap['checked_at']}",
        f"Plan {plan.get('title') or plan.get('plan_id') or 'unavailable'}",
        f"T3 start eligibility — {plan['t3_start']['reason']}",
        *(f"{key}: {value}" for key, value in snap["runtime"]["summary"].items()),
    ]
    yield "Read-only checklist", [
        f"{item['summary']} — {item['command']}"
        for item in briefing["checklist"]["items"]
    ] or ["No actions suggested"]
    diff = briefing["diff"]
    if diff:
        yield "Changes", [
            f"Changed: {diff['changed']}",
            *(f"New alert: {a}" for a in diff["alerts_added"]),
            *(f"Resolved: {a}" for a in diff["alerts_resolved"]),
            *(
                f"{key}: {value:+d}"
                for key, value in diff["execution_changes"]["summary_deltas"].items()
            ),
        ]
    portfolio = briefing["portfolio"]
    if portfolio:
        yield "Portfolio", [
            f"{repo['id']} — {repo['attention_level']} — {', '.join(repo['alerts']) or 'no alerts'}"
            for repo in portfolio["repos"]
        ] or ["No repositories"]
    calibration = briefing["calibration"]
    if calibration:
        yield "Calibration", [
            f"{note['provider']} / {note['model']} / {note['task']} — {note['message']}"
            for note in calibration["calibration_notes"]
        ] or ["No measured outcomes"]


def _markdown(text: str) -> str:
    escaped = html.escape(" ".join(text.splitlines()), quote=True)
    return escaped.translate(str.maketrans({c: f"&#{ord(c)};" for c in "\\[]()|*_`~!"}))


def render_mission_control_markdown(briefing: dict) -> str:
    lines = ["# NorthStar mission control"]
    for title, rows in _sections(briefing):
        lines.extend(["", f"## {title}", ""])
        lines.extend(f"- {_markdown(row)}" for row in rows)
    return "\n".join(lines) + "\n"


def render_mission_control_html(briefing: dict) -> str:
    parts = [
        """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>NorthStar mission control</title>
<style>
body{font:1rem/1.55 system-ui;background:#102238;color:#f4f8fc;margin:4vw}
main{max-width:74rem;margin:auto;display:grid;gap:1rem;
grid-template-columns:repeat(auto-fit,minmax(min(100%,23rem),1fr))}
h1{grid-column:1/-1}h2{color:#8eeade;margin:0}
section{background:#193550;border-radius:.6rem;padding:1rem;overflow-wrap:anywhere}
li+li{margin-top:.4rem}
</style></head><body><main><h1>NorthStar mission control</h1>"""
    ]
    for title, rows in _sections(briefing):
        parts.append(f"<section><h2>{title}</h2><ul>")
        parts.extend(f"<li>{html.escape(row, quote=True)}</li>" for row in rows)
        parts.append("</ul></section>")
    return "\n".join(parts) + "</main></body></html>\n"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--repo", type=Path, default=Path("."))
    parser.add_argument("--previous", type=Path, dest="previous_snapshot")
    parser.add_argument("--portfolio-manifest", type=Path)
    parser.add_argument("--allowed-root", type=Path)
    parser.add_argument("--calibration-ledger", type=Path)
    parser.add_argument("--min-samples", type=int, default=3)
    parser.add_argument("--stale-minutes", type=int, default=30)
    parser.add_argument("--log-limit", type=int, default=10)
    parser.add_argument("--codex-weekly-remaining", type=float)
    parser.add_argument(
        "--format", choices=("markdown", "json", "html"), default="markdown"
    )
    parser.add_argument("--out", type=Path)
    args = parser.parse_args(argv)
    if args.min_samples < 1 or args.stale_minutes < 1 or args.log_limit < 0:
        parser.error(
            "sample and stale limits must be positive and log limit nonnegative"
        )
    if args.codex_weekly_remaining is not None and not math.isfinite(
        args.codex_weekly_remaining
    ):
        parser.error("weekly remaining must be finite")
    try:
        if not args.repo.is_dir():
            parser.error("expected a repository directory")
        options = vars(args).copy()
        repo, fmt, out = options.pop("repo"), options.pop("format"), options.pop("out")
        briefing = build_mission_control(repo, **options)
        if fmt == "json":
            output = (
                json.dumps(briefing, indent=2, sort_keys=True, allow_nan=False) + "\n"
            )
        elif fmt == "html":
            output = render_mission_control_html(briefing)
        else:
            output = render_mission_control_markdown(briefing)
        if out is None:
            sys.stdout.write(output)
        else:
            _atomic_write_text(_guard(out), output)
    except (OSError, ValueError, AssertionError):
        print("error: unable to build or safely write briefing", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
