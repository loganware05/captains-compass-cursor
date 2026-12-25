"""Read-only CLI for `northstar bridge snapshot`."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from orchestrator.bridge.render import render_html, render_markdown
from orchestrator.bridge.snapshot import build_bridge_snapshot


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="northstar bridge")
    sub = parser.add_subparsers(dest="command", required=True)

    snap_p = sub.add_parser("snapshot", help="Emit read-only Captain's Bridge snapshot")
    snap_p.add_argument("--repo", default=".", help="Repository path to inspect")
    snap_p.add_argument("--stale-minutes", type=int, default=30, help="Staleness threshold in minutes")
    snap_p.add_argument("--log-limit", type=int, default=10, help="Recent audit entries to include")
    snap_p.add_argument(
        "--format",
        choices=("markdown", "json", "html"),
        default="markdown",
        help="Output format",
    )

    args = parser.parse_args(argv)
    if args.stale_minutes <= 0:
        print("error: --stale-minutes must be > 0", file=sys.stderr)
        sys.exit(2)
    if args.log_limit < 0:
        print("error: --log-limit must be >= 0", file=sys.stderr)
        sys.exit(2)

    snap = build_bridge_snapshot(
        Path(args.repo),
        stale_minutes=args.stale_minutes,
        log_limit=args.log_limit,
    )
    if args.format == "json":
        print(json.dumps(snap, indent=2, sort_keys=True))
    elif args.format == "html":
        print(render_html(snap), end="")
    else:
        print(render_markdown(snap), end="")


if __name__ == "__main__":
    main()
