"""Provider-neutral execution contract (issue #424).

Everything here is offline. ``prepare`` describes work; nothing in this package
starts it, and no value returned here grants plan or merge authority.
"""

from __future__ import annotations

import re
import sys
import unicodedata
from dataclasses import dataclass
from typing import Any, Protocol, runtime_checkable

from orchestrator.kernel.authority import valid_id

# Model IDs may be namespaced ("vendor/model") or tagged ("model:tag").
_IDENTIFIER = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:/-]*")
# Control, format (including bidi overrides), surrogate, line and paragraph separators.
_UNSAFE_CATEGORIES = frozenset({"Cc", "Cf", "Cs", "Zl", "Zp"})


class ExecutionError(ValueError):
    """Invalid execution input, or an adapter that cannot serve it."""


def locked_authority_fields() -> dict[str, bool]:
    """Return a fresh copy of the authority claims this package may never make."""
    return {
        "approved_for_execution": False,
        "authority_mutation": False,
        "bypassed_plan_gate": False,
        "auto_merged": False,
        "auto_substituted_provider": False,
    }


def dry_run_fields() -> dict[str, bool]:
    """Return the locked authority fields plus the dry-run invariants."""
    return {"dry_run": True, "dispatched": False, **locked_authority_fields()}


def validate_identifier(name: str, value: Any) -> str:
    """Return ``value`` unchanged, or raise. Untrimmed input is never repaired."""
    if not isinstance(value, str) or not _IDENTIFIER.fullmatch(value):
        raise ExecutionError(
            f"{name} must be a non-empty identifier without spaces or control characters"
        )
    return value


def validate_text(name: str, value: Any) -> str:
    """Return non-blank, single-line text unchanged, or raise."""
    if not isinstance(value, str) or not value.strip():
        raise ExecutionError(f"{name} must be non-empty text")
    if any(unicodedata.category(char) in _UNSAFE_CATEGORIES for char in value):
        raise ExecutionError(f"{name} must be a single line without control characters")
    return value


@dataclass(frozen=True)
class ExecutionRequest:
    """One validated request for one exact provider and model."""

    task: str
    plan_id: str
    plan_revision: str
    objective: str
    provider: str
    model: str
    high_risk: bool = False
    cost: float | None = None
    concurrent: bool = False
    execution_id: str = ""

    def __post_init__(self) -> None:
        for name in ("task", "plan_revision", "provider", "model"):
            validate_identifier(name, getattr(self, name))
        # Plan IDs follow the stricter Kernel K1 grammar.
        if not isinstance(self.plan_id, str) or not valid_id(self.plan_id):
            raise ExecutionError("plan_id must be a non-empty Kernel K1 plan identifier")
        validate_text("objective", self.objective)
        if self.execution_id != "":
            validate_identifier("execution_id", self.execution_id)
        for name in ("high_risk", "concurrent"):
            if not isinstance(getattr(self, name), bool):
                raise ExecutionError(f"{name} must be a boolean")
        if self.cost is not None and (
            isinstance(self.cost, bool)
            or not isinstance(self.cost, (int, float))
            # Comparison rejects NaN and infinity, and is safe for huge integers.
            or not 0 <= self.cost <= sys.float_info.max
        ):
            raise ExecutionError("cost must be a finite, non-negative number or None")


@runtime_checkable
class ProviderExecutionAdapter(Protocol):
    """Execution surface for exactly one provider.

    ``capabilities`` and ``prepare`` must be local and side-effect free outside
    the adapter. A preparation must echo the request's ``provider``, ``model``,
    ``plan_id`` and ``plan_revision`` and include every ``dry_run_fields()``
    value; the dispatch planner holds otherwise.
    """

    provider: str
    supported_models: tuple[str, ...]

    def capabilities(self) -> dict[str, Any]:
        ...

    def prepare(self, request: ExecutionRequest) -> dict[str, Any]:
        ...

    def status(self, execution_id: str) -> dict[str, Any]:
        ...

    def collect(self, execution_id: str) -> dict[str, Any]:
        ...

    def cancel(self, execution_id: str) -> dict[str, Any]:
        ...
