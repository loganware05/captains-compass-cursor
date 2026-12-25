"""Dry-run dispatch planning: plan authority, then quota, then adapter (issue #424).

The order matters. An ineligible plan is held before routing is consulted, and a
quota hold is returned before any adapter is touched. No step falls back to a
different provider or model.
"""

from __future__ import annotations

from typing import Any

from orchestrator.execution.contract import ExecutionError, ExecutionRequest, dry_run_fields
from orchestrator.execution.registry import AdapterRegistry
from orchestrator.kernel.authority import Action, decide, valid_id
from orchestrator.route.providers import recommend


def build_dispatch_plan(
    task: str,
    available: Any,
    windows: Any,
    plan_text: str,
    plan_id: str,
    registry: AdapterRegistry,
    *,
    high_risk: bool = False,
    cost: float | None = None,
    concurrent: bool = False,
    probed: Any = (),
    objective: str = "",
) -> dict[str, Any]:
    """Return a ``prepared`` dry-run plan or a ``held`` result. Never dispatches.

    An omitted ``objective`` becomes a short description naming the task and
    plan. Whitespace-only or control-character objectives are held.
    """
    # Only echo a plan ID that is safe to print.
    base = {
        "plan_id": plan_id if isinstance(plan_id, str) and valid_id(plan_id) else "",
        "plan_revision": "",
    }

    try:
        decision = decide(Action.T3_START, plan_id, plan_text)
    except (AttributeError, TypeError, UnicodeError):
        return _hold(base, "unreadable_plan_text")
    base["plan_revision"] = decision.revision
    if not decision.eligible:
        return _hold(base, decision.reason)

    try:
        choice = recommend(
            task, available, windows,
            high_risk=high_risk, cost=cost, concurrent=concurrent, probed=probed,
        )
    except (TypeError, OverflowError):
        return _hold(base, "unusable_routing_input", next_check="refresh")
    provider, model = choice["provider"], choice["model"]
    if provider is None or model is None:
        return _hold(
            base, choice["reason"],
            next_check=choice["next_check"], limiting_window=choice["limiting_window"],
        )

    selected = {
        "recommended_provider": provider,
        "recommended_model": model,
        "limiting_window": choice["limiting_window"],
    }
    try:
        adapter = registry.resolve(provider, model)
    except ExecutionError:
        return _hold(base, "adapter_unavailable_or_model_mismatch", **selected)

    try:
        request = ExecutionRequest(
            task=task,
            plan_id=plan_id,
            plan_revision=decision.revision,
            objective=f"{task} for plan {plan_id}" if objective == "" else objective,
            provider=provider,
            model=model,
            high_risk=bool(high_risk),
            cost=cost,
            concurrent=bool(concurrent),
        )
    except ExecutionError as exc:
        return _hold(base, f"invalid_request: {exc}", **selected)

    try:
        preparation = adapter.prepare(request)
    except Exception:  # Adapter boundary: hold without repeating its error text.
        return _hold(base, "adapter_preparation_failed", **selected)
    if not _is_dry_run_for(preparation, request):
        return _hold(base, "adapter_preparation_rejected", **selected)

    return {
        "status": "prepared",
        **base,
        "provider": provider,
        "model": model,
        "reason": choice["reason"],
        "next_check": choice["next_check"],
        "limiting_window": choice["limiting_window"],
        "preparation": dict(preparation),
        **dry_run_fields(),
    }


def _is_dry_run_for(preparation: Any, request: ExecutionRequest) -> bool:
    """Accept only a preparation that matches the request and affirms every lock."""
    return (
        isinstance(preparation, dict)
        and all(
            preparation.get(name) == getattr(request, name)
            for name in ("provider", "model", "plan_id", "plan_revision")
        )
        and all(preparation.get(name) is value for name, value in dry_run_fields().items())
    )


def _hold(
    base: dict[str, str],
    reason: str,
    *,
    next_check: str = "before_retry",
    limiting_window: str | None = None,
    recommended_provider: str | None = None,
    recommended_model: str | None = None,
) -> dict[str, Any]:
    # provider and model stay None, as in recommend(), so a hold cannot be dispatched.
    return {
        "status": "held",
        **base,
        "provider": None,
        "model": None,
        "recommended_provider": recommended_provider,
        "recommended_model": recommended_model,
        "reason": reason,
        "next_check": next_check,
        "limiting_window": limiting_window,
        "preparation": None,
        **dry_run_fields(),
    }
