"""Read-only cross-repo portfolio coordinator and CLI (Global Project Manager PR 1)."""

from __future__ import annotations

import argparse
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from orchestrator.bridge.snapshot import build_bridge_snapshot
from orchestrator.portfolio.manifest import (
    PortfolioManifestError,
    RepoEntry,
    load_portfolio_manifest,
)
from orchestrator.portfolio.render import render_portfolio_html, render_portfolio_markdown
from orchestrator.route.providers import CODEX, _EARLY_STOP, _PROTECTED

SCHEMA_VERSION = "northstar.portfolio_coordination.v1"

_CRITICAL_ALERTS = frozenset(
    {
        "plan_unsafe_or_conflicting",
        "corrupt_executions",
        "repo_snapshot_error",
    }
)
_WARNING_ALERTS = frozenset(
    {
        "stale_executions",
        "wave_ledger_errors",
        "audit_log_error",
    }
)
_TIER_LABELS = {
    3: "critical",
    2: "warning",
    1: "ready",
    0: "idle",
}


def _finite_float_or_none(value: float | None) -> float | None:
    if value is None or isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    if not math.isfinite(number):
        return None
    return number


def _attention_tier(alerts: list[str], *, t3_start_eligible: bool) -> int:
    alert_set = set(alerts)
    if alert_set & _CRITICAL_ALERTS:
        return 3
    if alert_set & _WARNING_ALERTS:
        return 2
    if t3_start_eligible:
        return 1
    return 0


def _inspect_repo(
    entry: RepoEntry,
    *,
    stale_minutes: int,
    log_limit: int,
    clock: datetime,
) -> dict[str, Any]:
    try:
        snapshot = build_bridge_snapshot(
            entry.path,
            stale_minutes=stale_minutes,
            log_limit=log_limit,
            now=clock,
        )
    except Exception:
        alerts = ["repo_snapshot_error"]
        return {
            "id": entry.id,
            "priority": entry.priority,
            "tags": list(entry.tags),
            "requests_codex": entry.requests_codex,
            "attention_tier": 3,
            "attention_level": _TIER_LABELS[3],
            "attention_required": True,
            "alerts": alerts,
            "error": "snapshot_failed",
            "plan": {
                "plan_id": "",
                "title": "",
                "state": "",
                "t3_start": {"eligible": False, "reason": "snapshot_failed"},
                "wave_init": {"eligible": False, "reason": "snapshot_failed"},
            },
            "runtime_summary": {
                "active": 0,
                "stale": 0,
                "terminal": 0,
                "corrupt": 0,
            },
            "audit_error": "snapshot_failed",
            "version": "unknown",
        }

    plan = snapshot.get("plan") or {}
    t3_start = plan.get("t3_start") or {}
    wave_init = plan.get("wave_init") or {}
    runtime_summary = (snapshot.get("runtime") or {}).get("summary") or {}
    audit = snapshot.get("audit") or {}
    inventory = snapshot.get("inventory") or {}

    alerts = list(snapshot.get("alerts") or [])
    eligible = bool(t3_start.get("eligible"))
    tier = _attention_tier(alerts, t3_start_eligible=eligible)

    return {
        "id": entry.id,
        "priority": entry.priority,
        "tags": list(entry.tags),
        "requests_codex": entry.requests_codex,
        "attention_tier": tier,
        "attention_level": _TIER_LABELS[tier],
        "attention_required": bool(alerts),
        "alerts": alerts,
        "error": None,
        "plan": {
            "plan_id": str(plan.get("plan_id") or ""),
            "title": str(plan.get("title") or ""),
            "state": str(plan.get("state") or ""),
            "t3_start": {
                "eligible": eligible,
                "reason": str(t3_start.get("reason") or ""),
            },
            "wave_init": {
                "eligible": bool(wave_init.get("eligible")),
                "reason": str(wave_init.get("reason") or ""),
            },
        },
        "runtime_summary": {
            "active": int(runtime_summary.get("active", 0)),
            "stale": int(runtime_summary.get("stale", 0)),
            "terminal": int(runtime_summary.get("terminal", 0)),
            "corrupt": int(runtime_summary.get("corrupt", 0)),
        },
        "audit_error": audit.get("error"),
        "version": str(inventory.get("version") or "unknown"),
    }


def coordinate_portfolio(
    entries: list[RepoEntry],
    *,
    stale_minutes: int = 30,
    log_limit: int = 5,
    codex_weekly_remaining: float | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Build a deterministic, read-only cross-repo portfolio coordination report."""
    if stale_minutes <= 0:
        raise ValueError("stale_minutes must be > 0")
    if log_limit < 0:
        raise ValueError("log_limit must be >= 0")

    clock = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    checked_at = clock.replace(microsecond=0).isoformat().replace("+00:00", "Z")

    repos = [
        _inspect_repo(
            entry,
            stale_minutes=stale_minutes,
            log_limit=log_limit,
            clock=clock,
        )
        for entry in entries
    ]
    repos.sort(key=lambda item: (-item["attention_tier"], item["priority"], item["id"]))
    for rank, item in enumerate(repos, start=1):
        item["rank"] = rank

    remaining = _finite_float_or_none(codex_weekly_remaining)
    codex_requesters = sorted(entry.id for entry in entries if entry.requests_codex)
    codex_contention = len(codex_requesters) > 1
    codex_reserve_risk = bool(codex_requesters) and (
        remaining is None or remaining <= _EARLY_STOP
    )

    portfolio_alerts: list[str] = []
    if codex_contention:
        portfolio_alerts.append("codex_contention")
    if codex_reserve_risk:
        portfolio_alerts.append("codex_reserve_risk")

    summary = {
        "total": len(repos),
        "critical": sum(1 for r in repos if r["attention_tier"] == 3),
        "warning": sum(1 for r in repos if r["attention_tier"] == 2),
        "ready": sum(1 for r in repos if r["attention_tier"] == 1),
        "idle": sum(1 for r in repos if r["attention_tier"] == 0),
        "errors": sum(1 for r in repos if r["error"] is not None),
    }

    return {
        "schema_version": SCHEMA_VERSION,
        "checked_at": checked_at,
        "read_only": True,
        "authority_mutation": False,
        "auto_dispatched": False,
        "cross_repo_writes": False,
        "stale_minutes": stale_minutes,
        "log_limit": log_limit,
        "attention_required": bool(portfolio_alerts) or any(
            r["attention_tier"] >= 2 for r in repos
        ),
        "portfolio_alerts": portfolio_alerts,
        "summary": summary,
        "contention": {
            "provider": CODEX,
            "codex_requesters": codex_requesters,
            "codex_contention": codex_contention,
            "codex_reserve_risk": codex_reserve_risk,
            "codex_weekly_remaining": remaining,
            "early_stop_threshold": _EARLY_STOP,
            "protected_threshold": _PROTECTED,
            "in_protected_reserve": remaining is not None and remaining <= _PROTECTED,
        },
        "repos": repos,
    }


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        prog="python3 -m orchestrator.portfolio.coordinator",
        description="Emit a read-only cross-repo portfolio coordination report.",
    )
    parser.add_argument("--manifest", required=True, help="Path to portfolio manifest JSON")
    parser.add_argument(
        "--allowed-root",
        default=None,
        help="Optional directory all repo paths must resolve within",
    )
    parser.add_argument(
        "--stale-minutes",
        type=int,
        default=30,
        help="Staleness threshold in minutes (default: 30)",
    )
    parser.add_argument(
        "--log-limit",
        type=int,
        default=5,
        help="Recent audit entries to inspect per repo (default: 5)",
    )
    parser.add_argument(
        "--codex-weekly-remaining",
        type=float,
        default=None,
        help="Observed Codex weekly remaining quota percentage",
    )
    parser.add_argument(
        "--format",
        choices=("markdown", "json", "html"),
        default="markdown",
        help="Output format (default: markdown)",
    )

    args = parser.parse_args(argv)
    if args.stale_minutes <= 0:
        print("error: --stale-minutes must be > 0", file=sys.stderr)
        sys.exit(2)
    if args.log_limit < 0:
        print("error: --log-limit must be >= 0", file=sys.stderr)
        sys.exit(2)

    try:
        entries = load_portfolio_manifest(
            Path(args.manifest),
            allowed_root=Path(args.allowed_root) if args.allowed_root is not None else None,
        )
    except PortfolioManifestError as exc:
        print(f"error: {exc}", file=sys.stderr)
        sys.exit(2)

    report = coordinate_portfolio(
        entries,
        stale_minutes=args.stale_minutes,
        log_limit=args.log_limit,
        codex_weekly_remaining=args.codex_weekly_remaining,
    )
    if args.format == "json":
        print(json.dumps(report, indent=2, sort_keys=True, allow_nan=False))
    elif args.format == "html":
        print(render_portfolio_html(report), end="")
    else:
        print(render_portfolio_markdown(report), end="")


if __name__ == "__main__":
    main()
