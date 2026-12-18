"""Read-only quota and recommendation commands."""
import argparse
import json
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from orchestrator.route.enabled import require_route_enabled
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
    now = int(time.time())
    try:
        windows = report(args.t3_home, now, args.reading, args.confirm_single_account)
    except (ValueError, OSError, OverflowError):
        parser.error("invalid quota input or unsafe local source")
    result = dict(checked_at=now, windows=windows)
    if route:
        from orchestrator.route.providers import recommend
        result["recommendation"] = recommend(
            args.task, args.available, windows, high_risk=args.high_risk,
            cost=args.cost, concurrent=args.concurrent,
            probed=[p for p in PROVIDERS if p != args.probe_unused])
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
