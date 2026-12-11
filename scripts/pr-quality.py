"""Isolated Python entry point for northstar review quality."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from orchestrator.review.quality import build_report

parser = argparse.ArgumentParser(description="Report on a completed PR using saved evidence.")
parser.add_argument("--repo", required=True, type=Path)
parser.add_argument("--manifest", required=True, type=Path)
args = parser.parse_args()
try:
    print(json.dumps(build_report(args.repo, args.manifest), indent=2, sort_keys=True))
except (OSError, ValueError, RecursionError) as exc:
    parser.exit(1, f"quality: {exc}\n")
