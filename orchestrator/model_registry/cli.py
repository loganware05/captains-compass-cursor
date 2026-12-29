"""Standalone CLI for the NorthStar model experiment registry (#466).

Subcommands:
  list    [--catalog PATH] [--provider P] [--role R] [--task-class T] [--json]
  compare --ledger PATH --task-class T --primary M1 --challenger M2
          [--min-samples N] [--json]

Fails closed with exit code 2 on invalid arguments or validation errors.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Sequence

from orchestrator.calibration import CalibrationError, load_outcome_ledger
from orchestrator.model_registry.catalog import (
    credential_presence,
    default_catalog,
    filter_models,
    load_catalog,
)
from orchestrator.model_registry.compare import compare_models
from orchestrator.model_registry.schema import (
    SCHEMA_VERSION,
    ModelEntry,
    ModelRegistryError,
    entry_to_dict,
    locked_registry_fields,
)


class _FailClosedParser(argparse.ArgumentParser):
    def error(self, message: str) -> Any:  # type: ignore[override]
        raise ModelRegistryError(message)


def _fmt_metric(value: float | None) -> str:
    if value is None:
        return "n/a"
    return f"{value:g}"


def _render_list_text(entries: tuple[ModelEntry, ...]) -> str:
    if not entries:
        return "No matching model entries.\nauto_promote: false\n"

    lines = [
        "PROVIDER     MODEL                  ROLE        TASKS                 QUOTA%  ENV_PRESENT",
        "-----------  ---------------------  ----------  --------------------  ------  -----------",
    ]
    for entry in entries:
        tasks = ",".join(entry.task_classes)
        quota = "n/a" if entry.max_quota_pct is None else f"{entry.max_quota_pct:g}"
        presence = credential_presence(entry)
        env_summary = (
            ",".join(f"{k}={str(v).lower()}" for k, v in presence.items())
            if presence
            else "-"
        )
        lines.append(
            f"{entry.provider:<11}  {entry.model_id:<21}  {entry.role:<10}  "
            f"{tasks:<20}  {quota:<6}  {env_summary}"
        )
    lines.append("auto_promote: false | authority_mutation: false | auto_substituted_provider: false")
    return "\n".join(lines) + "\n"


def _render_compare_text(result: dict[str, Any]) -> str:
    primary = result["primary"]
    challenger = result["challenger"]
    lines = [
        f"Task class: {result['task_class']} (min_samples={result['min_samples']})",
        (
            f"Primary ({primary['model']}): samples={primary['sample_count']} "
            f"success_rate={_fmt_metric(primary['success_rate'])} "
            f"rework_rate={_fmt_metric(primary['rework_rate'])} "
            f"median_elapsed_s={_fmt_metric(primary['median_elapsed_s'])} "
            f"median_quota_pts_delta={_fmt_metric(primary['median_quota_pts_delta'])}"
        ),
        (
            f"Challenger ({challenger['model']}): samples={challenger['sample_count']} "
            f"success_rate={_fmt_metric(challenger['success_rate'])} "
            f"rework_rate={_fmt_metric(challenger['rework_rate'])} "
            f"median_elapsed_s={_fmt_metric(challenger['median_elapsed_s'])} "
            f"median_quota_pts_delta={_fmt_metric(challenger['median_quota_pts_delta'])}"
        ),
        f"Recommendation: {result['recommendation']}",
    ]
    for reason in result["reasons"]:
        lines.append(f"- {reason}")
    lines.append(
        "auto_promote: false | authority_mutation: false | auto_substituted_provider: false"
    )
    return "\n".join(lines) + "\n"


def _build_parser() -> _FailClosedParser:
    parser = _FailClosedParser(
        prog="python3 -m orchestrator.model_registry.cli",
        description="Read-only NorthStar model experiment registry CLI.",
    )
    subparsers = parser.add_subparsers(dest="command")

    list_parser = subparsers.add_parser(
        "list",
        help="List validated model registry entries.",
    )
    list_parser.add_argument(
        "--catalog",
        default=None,
        help="Optional path to model registry catalog JSON (defaults to ADR-126 seed).",
    )
    list_parser.add_argument("--provider", default=None, help="Filter by provider.")
    list_parser.add_argument("--role", default=None, help="Filter by role.")
    list_parser.add_argument(
        "--task-class",
        dest="task_class",
        default=None,
        help="Filter by task class.",
    )
    list_parser.add_argument(
        "--json",
        action="store_true",
        help="Emit JSON output.",
    )

    compare_parser = subparsers.add_parser(
        "compare",
        help="Compare a challenger model against a primary model on a calibration ledger.",
    )
    compare_parser.add_argument(
        "--ledger",
        required=True,
        help="Path to measured outcome calibration ledger JSON.",
    )
    compare_parser.add_argument(
        "--task-class",
        dest="task_class",
        required=True,
        help="Task class or outcome ledger task identifier to compare.",
    )
    compare_parser.add_argument(
        "--primary",
        required=True,
        help="Primary model identifier.",
    )
    compare_parser.add_argument(
        "--challenger",
        required=True,
        help="Challenger model identifier.",
    )
    compare_parser.add_argument(
        "--min-samples",
        dest="min_samples",
        type=int,
        default=3,
        help="Minimum measured samples per model (default: 3).",
    )
    compare_parser.add_argument(
        "--json",
        action="store_true",
        help="Emit JSON output.",
    )

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the model registry CLI and return an exit status (0 or 2)."""
    parser = _build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return 0 if exc.code == 0 else 2
    except ModelRegistryError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.command is None:
        print("error: subcommand required (list or compare)", file=sys.stderr)
        return 2

    try:
        if args.command == "list":
            catalog = (
                default_catalog()
                if args.catalog is None
                else load_catalog(Path(args.catalog))
            )
            entries = filter_models(
                catalog,
                provider=args.provider,
                role=args.role,
                task_class=args.task_class,
            )
            if args.json:
                payload = {
                    "schema_version": SCHEMA_VERSION,
                    "count": len(entries),
                    "entries": [entry_to_dict(e) for e in entries],
                    **locked_registry_fields(),
                }
                print(json.dumps(payload, indent=2, sort_keys=True, allow_nan=False))
            else:
                print(_render_list_text(entries), end="")
            return 0

        if args.command == "compare":
            records = load_outcome_ledger(Path(args.ledger))
            result = compare_models(
                records,
                task_class=args.task_class,
                primary_model=args.primary,
                challenger_model=args.challenger,
                min_samples=args.min_samples,
            )
            if args.json:
                print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))
            else:
                print(_render_compare_text(result), end="")
            return 0

        print(f"error: unknown subcommand: {args.command}", file=sys.stderr)
        return 2
    except (ModelRegistryError, CalibrationError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
