"""CLI for Captain Briefing and opt-in dictation note import."""

from __future__ import annotations

import argparse
import sys

from orchestrator.briefing import (
    BriefingError,
    build_captain_briefing,
    import_dictation_note,
    render_json,
    render_markdown,
)
from orchestrator.briefing.dictation import MAX_DICTATION_BYTES


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="northstar briefing", allow_abbrev=False)
    sub = parser.add_subparsers(dest="command", required=True)

    show_p = sub.add_parser(
        "show", help="Emit read-only Captain briefing", allow_abbrev=False
    )
    show_p.add_argument("--repo", default=".", help="Repository path to inspect")
    show_p.add_argument("--objective", default=None, help="Optional current objective")
    show_p.add_argument(
        "--max-adrs", type=int, default=5, help="Maximum recent ADRs to include"
    )
    show_p.add_argument(
        "--max-attempts",
        type=int,
        default=5,
        help="Maximum recent attempts to include",
    )
    show_p.add_argument(
        "--max-observations",
        type=int,
        default=5,
        help="Maximum recent session observations to include",
    )
    show_p.add_argument(
        "--format",
        choices=("markdown", "json"),
        default="markdown",
        help="Output format",
    )

    dict_p = sub.add_parser(
        "import-dictation",
        help="Preview or import an explicit exported dictation note",
        allow_abbrev=False,
    )
    dict_p.add_argument("--repo", default=".", help="Repository path")
    src = dict_p.add_mutually_exclusive_group(required=True)
    src.add_argument("--path", default=None, help="Explicit exported text/markdown file")
    src.add_argument("--stdin", action="store_true", help="Read note text from stdin")
    dict_p.add_argument(
        "--title",
        default="Captain dictation note",
        help="Observation title",
    )
    dict_p.add_argument(
        "--apply",
        action="store_true",
        help="Persist to session memory (default: dry run)",
    )
    dict_p.add_argument("--json", action="store_true", help="Print result as JSON")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        if isinstance(exc.code, int):
            return exc.code
        return 2

    try:
        if args.command == "show":
            briefing = build_captain_briefing(
                args.repo,
                objective=args.objective,
                max_adrs=args.max_adrs,
                max_attempts=args.max_attempts,
                max_observations=args.max_observations,
            )
            if args.format == "json":
                print(render_json(briefing), end="")
            else:
                print(render_markdown(briefing), end="")
            return 0

        if args.command == "import-dictation":
            if args.stdin:
                text = sys.stdin.read(MAX_DICTATION_BYTES + 1)
                result = import_dictation_note(
                    args.repo,
                    text=text,
                    title=args.title,
                    apply=args.apply,
                )
            else:
                result = import_dictation_note(
                    args.repo,
                    source_path=args.path,
                    title=args.title,
                    apply=args.apply,
                )
            if args.json:
                print(render_json(result), end="")
            else:
                print(
                    f"status={result['status']} dry_run={str(result['dry_run']).lower()} "
                    f"written={str(result['written']).lower()} "
                    f"source={result['source_ref']} chars={result['char_count']}"
                )
                if result.get("observation_id"):
                    print(f"observation_id={result['observation_id']}")
                print(
                    "non_authoritative_reference=true "
                    "approved_for_execution=false authority_mutation=false"
                )
            return 0

        print("error: unknown command", file=sys.stderr)
        return 2
    except BriefingError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        return 130
    except Exception as exc:
        print(f"error: command failed ({type(exc).__name__})", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
