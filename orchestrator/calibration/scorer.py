"""Read-only, proposal-only scorer for measured outcome calibration ledgers."""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

from orchestrator.calibration.ledger import (
    CalibrationError,
    OutcomeRecord,
    load_outcome_ledger,
)
from orchestrator.calibration.render import (
    render_calibration_html,
    render_calibration_markdown,
)

SCHEMA_VERSION = "northstar.outcome_calibration.v1"


def score_outcomes(
    records: list[OutcomeRecord],
    *,
    min_samples: int = 3,
) -> dict[str, Any]:
    """Aggregate measured outcomes by (provider, model, task) without mutating routing.

    Never invents missing measurements: optional metrics stay ``None`` when no
    measured values exist, and ``quota_pts_per_merged`` stays ``None`` when no
    merged records have a measured ``quota_pts_delta``.
    """
    if isinstance(min_samples, bool) or not isinstance(min_samples, int) or min_samples < 1:
        raise CalibrationError("min_samples must be an integer >= 1")

    grouped: dict[tuple[str, str, str], list[OutcomeRecord]] = defaultdict(list)
    for record in records:
        grouped[(record.provider, record.model, record.task)].append(record)

    groups: list[dict[str, Any]] = []
    calibration_notes: list[dict[str, Any]] = []

    for provider, model, task in sorted(grouped):
        bucket = grouped[(provider, model, task)]
        count = len(bucket)
        merged_count = sum(1 for r in bucket if r.merged)
        conflict_free_count = sum(1 for r in bucket if r.conflict_free)
        first_pass_ci_count = sum(1 for r in bucket if r.first_pass_ci)

        merge_rate = round(merged_count / count, 4)
        conflict_free_rate = round(conflict_free_count / count, 4)
        first_pass_ci_rate = round(first_pass_ci_count / count, 4)

        duration_values = [
            r.duration_minutes for r in bucket if r.duration_minutes is not None
        ]
        avg_duration_minutes = (
            round(sum(duration_values) / len(duration_values), 4)
            if duration_values
            else None
        )

        human_edit_values = [
            r.human_edits for r in bucket if r.human_edits is not None
        ]
        avg_human_edits = (
            round(sum(human_edit_values) / len(human_edit_values), 4)
            if human_edit_values
            else None
        )

        tests_values = [r.tests_added for r in bucket if r.tests_added is not None]
        total_tests_added = sum(tests_values) if tests_values else None

        merged_quota_values = [
            r.quota_pts_delta
            for r in bucket
            if r.merged and r.quota_pts_delta is not None
        ]
        quota_samples = len(merged_quota_values)
        quota_pts_per_merged = (
            round(sum(merged_quota_values) / quota_samples, 4)
            if quota_samples > 0
            else None
        )

        status = "advisory" if count >= min_samples else "insufficient_samples"

        groups.append(
            {
                "provider": provider,
                "model": model,
                "task": task,
                "count": count,
                "merged_count": merged_count,
                "merge_rate": merge_rate,
                "conflict_free_rate": conflict_free_rate,
                "first_pass_ci_rate": first_pass_ci_rate,
                "avg_duration_minutes": avg_duration_minutes,
                "avg_human_edits": avg_human_edits,
                "total_tests_added": total_tests_added,
                "quota_pts_per_merged": quota_pts_per_merged,
                "quota_samples": quota_samples,
                "status": status,
            }
        )

        if status == "insufficient_samples":
            message = (
                f"Observed {count}/{min_samples} samples; keep current routing "
                "until enough measured outcomes accumulate."
            )
        else:
            message = (
                f"Observed {count} samples (merge_rate={merge_rate:.2f}, "
                f"conflict_free_rate={conflict_free_rate:.2f}, "
                f"first_pass_ci_rate={first_pass_ci_rate:.2f}); "
                "advisory only — routing is not mutated."
            )

        calibration_notes.append(
            {
                "provider": provider,
                "model": model,
                "task": task,
                "count": count,
                "min_samples": min_samples,
                "status": status,
                "message": message,
            }
        )

    summary = {
        "total_records": len(records),
        "total_groups": len(groups),
        "advisory_groups": sum(1 for g in groups if g["status"] == "advisory"),
        "insufficient_sample_groups": sum(
            1 for g in groups if g["status"] == "insufficient_samples"
        ),
    }

    return {
        "schema_version": SCHEMA_VERSION,
        "min_samples": min_samples,
        "proposal_only": True,
        "auto_applied": False,
        "routing_mutated": False,
        "scores_invented": False,
        "authority_mutation": False,
        "summary": summary,
        "groups": groups,
        "calibration_notes": calibration_notes,
    }


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        prog="python3 -m orchestrator.calibration.scorer",
        description="Emit a read-only, proposal-only outcome calibration report.",
    )
    parser.add_argument(
        "--ledger",
        required=True,
        help="Path to measured outcome ledger JSON",
    )
    parser.add_argument(
        "--min-samples",
        type=int,
        default=3,
        help="Minimum samples required for advisory status (default: 3)",
    )
    parser.add_argument(
        "--format",
        choices=("markdown", "json", "html"),
        default="markdown",
        help="Output format (default: markdown)",
    )

    args = parser.parse_args(argv)
    try:
        records = load_outcome_ledger(Path(args.ledger))
        report = score_outcomes(records, min_samples=args.min_samples)
    except CalibrationError as exc:
        print(f"error: {exc}", file=sys.stderr)
        sys.exit(2)

    if args.format == "json":
        print(json.dumps(report, indent=2, sort_keys=True, allow_nan=False))
    elif args.format == "html":
        print(render_calibration_html(report), end="")
    else:
        print(render_calibration_markdown(report), end="")


if __name__ == "__main__":
    main()
