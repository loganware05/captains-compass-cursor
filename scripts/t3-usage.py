"""Isolated Python entry point for northstar usage snapshot."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from orchestrator.usage.t3_snapshot import UsageError, build_snapshot, require_gate

parser = argparse.ArgumentParser(description="Snapshot local T3 usage without inventing figures.")
parser.add_argument("--t3-home", type=Path, default=Path.home() / ".t3")
parser.add_argument("--day")
parser.add_argument("--thread")
parser.add_argument("--run")
parser.add_argument("--summary-cache", default="usage-summary-cache-v1.json")
parser.add_argument("--scan-cache", default="usage-scan-cache-v18.json")
parser.add_argument("--out", type=Path)
args = parser.parse_args()
try:
    require_gate()
    snapshot = build_snapshot(
        args.t3_home,
        day=args.day,
        thread_id=args.thread,
        run_id=args.run,
        summary_name=args.summary_cache,
        scan_name=args.scan_cache,
    )
except (OSError, UsageError, ValueError, RecursionError, json.JSONDecodeError) as exc:
    parser.exit(2 if "COMPASS_T3_USAGE_ENABLED" in str(exc) else 1, f"usage: {exc}\n")
text = json.dumps(snapshot, indent=2, sort_keys=True) + "\n"
if args.out:
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(text, encoding="utf-8")
print(text, end="")
