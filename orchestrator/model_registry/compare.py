"""Pure, proposal-only model comparator compatible with calibration ledgers (#466)."""

from __future__ import annotations

import math
import statistics
from collections.abc import Iterable, Mapping
from typing import Any

from orchestrator.calibration import OutcomeRecord
from orchestrator.model_registry.schema import (
    ModelRegistryError,
    _validate_safe_id,
    locked_registry_fields,
)

COMPARE_SCHEMA_VERSION = "northstar.model_comparison.v1"


def _finite_non_negative(value: Any) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    if not isinstance(value, (int, float)):
        return None
    number = float(value)
    if not math.isfinite(number) or number < 0.0:
        return None
    return number


def _normalize_record(record: Any) -> dict[str, Any]:
    """Extract comparable fields from an OutcomeRecord or mapping without inventing values."""
    if isinstance(record, OutcomeRecord):
        elapsed_s = (
            record.duration_minutes * 60.0
            if record.duration_minutes is not None
            else None
        )
        rework = (not record.first_pass_ci) or (
            record.human_edits is not None and record.human_edits > 0
        )
        return {
            "model": record.model,
            "task": record.task,
            "success": record.merged,
            "rework": rework,
            "elapsed_s": _finite_non_negative(elapsed_s),
            "quota_pts_delta": _finite_non_negative(record.quota_pts_delta),
        }

    if isinstance(record, Mapping):
        task_value = record["task_class"] if "task_class" in record else record.get("task")
        model_value = record.get("model")

        if "success" in record:
            raw_success = record["success"]
        else:
            raw_success = record.get("merged")
        success = raw_success if isinstance(raw_success, bool) else None

        if "rework" in record:
            raw_rework = record["rework"]
            rework = raw_rework if isinstance(raw_rework, bool) else None
        else:
            first_pass = record.get("first_pass_ci")
            human_edits = record.get("human_edits")
            has_human_edits = (
                isinstance(human_edits, int)
                and not isinstance(human_edits, bool)
                and human_edits >= 0
            )
            if isinstance(first_pass, bool):
                rework = (not first_pass) or (has_human_edits and human_edits > 0)
            elif has_human_edits:
                rework = human_edits > 0
            else:
                rework = None

        if "elapsed_s" in record:
            elapsed_s = _finite_non_negative(record["elapsed_s"])
        elif "duration_minutes" in record:
            duration_min = _finite_non_negative(record["duration_minutes"])
            elapsed_s = duration_min * 60.0 if duration_min is not None else None
        else:
            elapsed_s = None

        quota_pts = _finite_non_negative(record.get("quota_pts_delta"))

        return {
            "model": model_value,
            "task": task_value,
            "success": success,
            "rework": rework,
            "elapsed_s": elapsed_s,
            "quota_pts_delta": quota_pts,
        }

    raise ModelRegistryError(
        "ledger_records entries must be OutcomeRecord instances or mappings"
    )


def _summarize_model(model: str, rows: list[dict[str, Any]]) -> dict[str, Any]:
    success_values = [r["success"] for r in rows if r["success"] is not None]
    rework_values = [r["rework"] for r in rows if r["rework"] is not None]
    elapsed_values = [r["elapsed_s"] for r in rows if r["elapsed_s"] is not None]
    quota_values = [
        r["quota_pts_delta"] for r in rows if r["quota_pts_delta"] is not None
    ]

    success_rate = (
        round(sum(1 for v in success_values if v) / len(success_values), 4)
        if success_values
        else None
    )
    rework_rate = (
        round(sum(1 for v in rework_values if v) / len(rework_values), 4)
        if rework_values
        else None
    )
    median_elapsed_s = (
        round(float(statistics.median(elapsed_values)), 4)
        if elapsed_values
        else None
    )
    median_quota_pts_delta = (
        round(float(statistics.median(quota_values)), 4)
        if quota_values
        else None
    )

    return {
        "model": model,
        "sample_count": len(rows),
        "success_rate": success_rate,
        "rework_rate": rework_rate,
        "median_elapsed_s": median_elapsed_s,
        "median_quota_pts_delta": median_quota_pts_delta,
        "measured_counts": {
            "success": len(success_values),
            "rework": len(rework_values),
            "elapsed_s": len(elapsed_values),
            "quota_pts_delta": len(quota_values),
        },
    }


def _evaluate_recommendation(
    primary: dict[str, Any],
    challenger: dict[str, Any],
    *,
    min_samples: int,
) -> tuple[str, list[str]]:
    reasons: list[str] = []

    p_n = primary["sample_count"]
    c_n = challenger["sample_count"]
    if p_n < min_samples or c_n < min_samples:
        if p_n < min_samples:
            reasons.append(
                f"primary {primary['model']} has {p_n}/{min_samples} samples"
            )
        if c_n < min_samples:
            reasons.append(
                f"challenger {challenger['model']} has {c_n}/{min_samples} samples"
            )
        reasons.append("insufficient measured samples to compare models")
        return "insufficient_data", reasons

    p_succ = primary["success_rate"]
    c_succ = challenger["success_rate"]
    if p_succ is None or c_succ is None:
        if p_succ is None:
            reasons.append(
                f"primary {primary['model']} has no measured success_rate"
            )
        if c_succ is None:
            reasons.append(
                f"challenger {challenger['model']} has no measured success_rate"
            )
        reasons.append("success_rate must be measured for both models")
        return "insufficient_data", reasons

    quality_wins: list[str] = []
    quality_losses: list[str] = []
    cost_wins: list[str] = []
    cost_losses: list[str] = []

    if c_succ > p_succ:
        quality_wins.append(
            f"success_rate improved ({c_succ:.4f} vs {p_succ:.4f})"
        )
    elif c_succ < p_succ:
        quality_losses.append(
            f"success_rate regressed ({c_succ:.4f} vs {p_succ:.4f})"
        )

    p_rework = primary["rework_rate"]
    c_rework = challenger["rework_rate"]
    if p_rework is not None and c_rework is not None:
        if c_rework < p_rework:
            quality_wins.append(
                f"rework_rate improved ({c_rework:.4f} vs {p_rework:.4f})"
            )
        elif c_rework > p_rework:
            quality_losses.append(
                f"rework_rate regressed ({c_rework:.4f} vs {p_rework:.4f})"
            )
    else:
        reasons.append("rework_rate unmeasured for at least one model")

    p_quota = primary["median_quota_pts_delta"]
    c_quota = challenger["median_quota_pts_delta"]
    if p_quota is not None and c_quota is not None:
        if c_quota < p_quota:
            cost_wins.append(
                f"median_quota_pts_delta improved ({c_quota:.4f} vs {p_quota:.4f})"
            )
        elif c_quota > p_quota:
            cost_losses.append(
                f"median_quota_pts_delta regressed ({c_quota:.4f} vs {p_quota:.4f})"
            )
    else:
        reasons.append("median_quota_pts_delta unmeasured for at least one model")

    p_elapsed = primary["median_elapsed_s"]
    c_elapsed = challenger["median_elapsed_s"]
    if p_elapsed is not None and c_elapsed is not None:
        if c_elapsed < p_elapsed:
            cost_wins.append(
                f"median_elapsed_s improved ({c_elapsed:.4f} vs {p_elapsed:.4f})"
            )
        elif c_elapsed > p_elapsed:
            cost_losses.append(
                f"median_elapsed_s regressed ({c_elapsed:.4f} vs {p_elapsed:.4f})"
            )
    else:
        reasons.append("median_elapsed_s unmeasured for at least one model")

    reasons = quality_losses + cost_losses + quality_wins + cost_wins + reasons

    if quality_losses:
        return "hold", reasons

    if quality_wins and not cost_losses:
        return "promote_candidate", reasons

    if not quality_wins and cost_wins and not cost_losses:
        return "promote_candidate", reasons

    if not quality_wins and not cost_wins and cost_losses:
        return "hold", reasons

    if not reasons or not (quality_wins or cost_wins or cost_losses):
        reasons.insert(0, "all measured metrics are tied")

    return "continue_trial", reasons


def compare_models(
    ledger_records: Iterable[OutcomeRecord | Mapping[str, Any]],
    *,
    task_class: str,
    primary_model: str,
    challenger_model: str,
    min_samples: int = 3,
) -> dict[str, Any]:
    """Compare a challenger model against a primary model on measured outcomes.

    Pure, proposal-only comparator. Preserves ``None`` for every unmeasured
    metric and always emits locked governance flags (``auto_promote: False``,
    ``authority_mutation: False``, ``auto_substituted_provider: False``).
    """
    _validate_safe_id(task_class, context="task_class")
    _validate_safe_id(primary_model, context="primary_model")
    _validate_safe_id(challenger_model, context="challenger_model")
    if primary_model == challenger_model:
        raise ModelRegistryError(
            "primary_model and challenger_model must be different"
        )
    if (
        isinstance(min_samples, bool)
        or not isinstance(min_samples, int)
        or min_samples < 1
    ):
        raise ModelRegistryError("min_samples must be an integer >= 1")

    primary_rows: list[dict[str, Any]] = []
    challenger_rows: list[dict[str, Any]] = []

    for record in ledger_records:
        normalized = _normalize_record(record)
        if normalized["task"] != task_class:
            continue
        if normalized["model"] == primary_model:
            primary_rows.append(normalized)
        elif normalized["model"] == challenger_model:
            challenger_rows.append(normalized)

    primary_stats = _summarize_model(primary_model, primary_rows)
    challenger_stats = _summarize_model(challenger_model, challenger_rows)
    recommendation, reasons = _evaluate_recommendation(
        primary_stats,
        challenger_stats,
        min_samples=min_samples,
    )

    return {
        "schema_version": COMPARE_SCHEMA_VERSION,
        "task_class": task_class,
        "min_samples": min_samples,
        "primary": primary_stats,
        "challenger": challenger_stats,
        "recommendation": recommendation,
        "reasons": reasons,
        "proposal_only": True,
        **locked_registry_fields(),
    }
