"""Read-only quota and recommendation commands."""
import argparse
import json
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from orchestrator.route.enabled import require_route_enabled
from orchestrator.usage.refresh import refresh
from orchestrator.usage.watch import deadline, watch
from orchestrator.usage.quota import PROVIDERS, report
from orchestrator.usage.t3_snapshot import UsageError, require_gate


def main():
    route = sys.argv[1] == "provider"
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("--t3-home", type=Path, default=Path.home() / ".t3")
    parser.add_argument("--confirm-single-account", action="store_true",
                        help="use T3 global Codex events only after verifying account continuity")
    parser.add_argument("--reading", action="append", default=[],
                        metavar="PROVIDER,WINDOW,REMAINING,OBSERVED_EPOCH,RESET_EPOCH")
    parser.add_argument("--passive", action="store_true", help="read status without requesting refresh")
    parser.add_argument("--no-provider-status", action="store_true",
                        help="disable automatic Cursor and Antigravity observations")
    if not route:
        parser.add_argument("--watch", action="store_true", help="print changes until interrupted")
        parser.add_argument("--interval", type=int, default=60, help="watch interval in seconds (1–3600)")
    if route:
        parser.add_argument("--task", required=True, choices=("coding", "review", "execution", "decision"))
        parser.add_argument("--available", action="append", required=True, metavar="MODEL_ID")
        parser.add_argument("--high-risk", action="store_true")
        parser.add_argument("--cost", type=float, help="upper bound in Codex percentage points")
        parser.add_argument("--concurrent", action="store_true")
        parser.add_argument("--probe-unused", choices=PROVIDERS,
                            help="confirm a single bounded probe is still available")
    args = parser.parse_args(sys.argv[2:])
    try:
        require_gate()
        if route:
            require_route_enabled()
    except (UsageError, PermissionError) as exc:
        parser.error(str(exc))

    def snapshot():
        with deadline():
            now = int(time.time())
            windows = report(args.t3_home, now, args.reading, args.confirm_single_account,
                             automatic=not args.no_provider_status)
            exhausted = [r["provider"] + "/" + r["window"] for r in windows
                         if r["status"] == "fresh" and r["remaining"] == 0]
            return dict(checked_at=now, windows=windows, exhausted=exhausted)

    def read():
        result = snapshot()
        if args.passive or args.no_provider_status or args.reading:
            return result
        try:
            with deadline(21):
                outcomes = refresh(args.t3_home, result["windows"])
        except (OSError, ValueError):
            outcomes = {"status": "unavailable"}
        if outcomes:
            result = snapshot()
            result["refresh"] = outcomes
        return result

    if not route and args.watch:
        if not 1 <= args.interval <= 3600:
            parser.error("interval must be between 1 and 3600 seconds")
        try:
            watch(read, lambda result: print(json.dumps(result, allow_nan=False), flush=True),
                  args.interval)
        except (KeyboardInterrupt, BrokenPipeError):
            pass
        return
    try:
        result = read()
    except (ValueError, OSError, OverflowError):
        parser.error("invalid quota input or unsafe local source")
    if route:
        from orchestrator.route.providers import recommend
        result["recommendation"] = recommend(
            args.task, args.available, result["windows"], high_risk=args.high_risk,
            cost=args.cost, concurrent=args.concurrent,
            probed=[p for p in PROVIDERS if p != args.probe_unused])
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
