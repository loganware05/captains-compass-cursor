"""Plan-approval binding for T3 execution starts."""

from __future__ import annotations

from pathlib import Path

from orchestrator.kernel.authority import Action, allows, decide, valid_id
from orchestrator.kernel.authority import parse_plan_document as parse_plan_document


class PlanGateError(ValueError):
    """Raised when a T3 start would bypass the plan gate."""


def plan_status_allows_dispatch(status: str) -> bool:
    return bool(status and status.isascii() and allows(
        Action.T3_START, " ".join(status.split()).upper()
    ))


def require_plan_binding(
    repo_root: Path,
    *,
    plan_id: str,
    allow_fixture_plan: bool = False,
) -> dict[str, str]:
    """Ensure referenced plan_id is the active approved plan (unless fixture escape)."""
    path = Path(repo_root) / "IMPLEMENTATION_PLAN.md"
    if path.is_symlink() or not valid_id(plan_id):
        raise PlanGateError("invalid plan path or ID")
    if allow_fixture_plan and not path.exists() and not (path.parent / ".git").exists():
        return {
            "plan_id": plan_id,
            "plan_status": "FIXTURE",
            "binding": "fixture-allow",
            "bypassed_plan_gate": "false",
        }
    if not path.is_file():
        raise PlanGateError("IMPLEMENTATION_PLAN.md missing — cannot bind T3 start")
    result = decide(Action.T3_START, plan_id, path.read_text(encoding="utf-8"))
    if not result.eligible:
        raise PlanGateError(f"T3 dispatch refused ({result.reason})")
    return {
        "plan_id": plan_id,
        "plan_status": result.state,
        "binding": "implementation-plan",
        "bypassed_plan_gate": "false",
    }
