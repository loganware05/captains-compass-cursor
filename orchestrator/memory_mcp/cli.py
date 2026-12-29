"""CLI for the memory MCP server and the Obsidian mirror."""

from __future__ import annotations

import argparse
import json
import sys

from orchestrator.memory_mcp import MemoryMcpError, export_obsidian_mirror, serve


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="northstar memory-mcp", allow_abbrev=False)
    sub = parser.add_subparsers(dest="command", required=True)

    serve_p = sub.add_parser("serve", help="Run the stdio MCP server", allow_abbrev=False)
    serve_p.add_argument("--repo", default=".", help="Repository to serve")

    export_p = sub.add_parser(
        "export-obsidian", help="Plan or write the Obsidian mirror", allow_abbrev=False
    )
    export_p.add_argument("--repo", required=True, help="Repository to read")
    export_p.add_argument("--output-dir", required=True, help="Folder outside the repository")
    export_p.add_argument("--apply", action="store_true", help="Write files (default: dry run)")
    export_p.add_argument("--include-session-memory", action="store_true")
    export_p.add_argument("--json", action="store_true", help="Print the result as JSON")

    args = parser.parse_args(argv)
    try:
        if args.command == "serve":
            serve(args.repo)
            return 0
        result = export_obsidian_mirror(
            args.repo,
            args.output_dir,
            apply=args.apply,
            include_session_memory=args.include_session_memory,
        )
    except MemoryMcpError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        return 130
    except Exception as exc:
        print(f"error: command failed ({type(exc).__name__})", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(result, indent=2, sort_keys=True))
        return 0
    print("Wrote:" if result["written"] else "Dry run, nothing written. Would write:")
    for item in result["files"]:
        print(f"  {item['path']} ({item['bytes']} bytes, {item['redactions']} redactions)")
    if result["session_memory"] == "skipped_gate_disabled":
        print("Session memory skipped: its environment gates are not set.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
