"""In-memory adapters for tests and dry runs (issue #424).

They keep prepared records in a dictionary. They never touch the filesystem,
start a process or use the network.
"""

from __future__ import annotations

import hashlib
from dataclasses import asdict
from typing import Any

from orchestrator.execution.contract import (
    ExecutionError,
    ExecutionRequest,
    dry_run_fields,
    validate_identifier,
)
from orchestrator.execution.registry import AdapterRegistry
from orchestrator.route.providers import (
    ANTIGRAVITY,
    CODEX,
    CURSOR,
    MODEL_ASTRA,
    MODEL_HELIUM,
    MODEL_OPUS,
)


class FixtureExecutionAdapter:
    """Hermetic adapter for one provider."""

    def __init__(self, provider: str, supported_models: tuple[str, ...]) -> None:
        self.provider = provider
        self.supported_models = supported_models
        self._requests: dict[str, ExecutionRequest] = {}
        self._cancelled: set[str] = set()

    def capabilities(self) -> dict[str, Any]:
        return {
            "adapter": f"{self.provider}-fixture",
            "mode": "fixture",
            "live": False,
            "provider": self.provider,
            "supported_models": list(self.supported_models),
            "operations": ["capabilities", "prepare", "status", "collect", "cancel"],
            "plan_gate_required": True,
            **dry_run_fields(),
        }

    def prepare(self, request: ExecutionRequest) -> dict[str, Any]:
        if not isinstance(request, ExecutionRequest):
            raise ExecutionError("request must be an ExecutionRequest")
        if request.provider != self.provider or request.model not in self.supported_models:
            raise ExecutionError("request does not match this adapter's provider and models")
        # Derived from the request so identical dry runs give identical output.
        digest = hashlib.sha256(repr(request).encode("utf-8")).hexdigest()[:12]
        execution_id = request.execution_id or f"{self.provider}-dry-{digest}"
        if self._requests.setdefault(execution_id, request) != request:
            raise ExecutionError("execution_id already belongs to a different request")
        return self._document(execution_id)

    def status(self, execution_id: str) -> dict[str, Any]:
        return self._document(execution_id)

    def collect(self, execution_id: str) -> dict[str, Any]:
        return {
            **self._document(execution_id),
            "artifacts": [],
            "collected_summary": "Nothing to collect: this dry run was never dispatched.",
        }

    def cancel(self, execution_id: str) -> dict[str, Any]:
        self._document(execution_id)
        self._cancelled.add(execution_id)
        return self._document(execution_id)

    def _document(self, execution_id: str) -> dict[str, Any]:
        validate_identifier("execution_id", execution_id)
        if execution_id not in self._requests:
            raise ExecutionError(f"unknown execution_id: {execution_id}")
        return {
            **asdict(self._requests[execution_id]),
            "execution_id": execution_id,
            "status": "cancelled" if execution_id in self._cancelled else "prepared",
            **dry_run_fields(),
        }


def cursor_fixture() -> FixtureExecutionAdapter:
    return FixtureExecutionAdapter(CURSOR, (MODEL_OPUS,))


def antigravity_fixture() -> FixtureExecutionAdapter:
    return FixtureExecutionAdapter(ANTIGRAVITY, (MODEL_HELIUM,))


def codex_fixture() -> FixtureExecutionAdapter:
    return FixtureExecutionAdapter(CODEX, (MODEL_ASTRA,))


def build_fixture_registry() -> AdapterRegistry:
    """Return a new registry holding fresh cursor, antigravity and codex fixtures."""
    registry = AdapterRegistry()
    for adapter in (cursor_fixture(), antigravity_fixture(), codex_fixture()):
        registry.register(adapter)
    return registry
