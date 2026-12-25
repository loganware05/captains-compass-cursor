"""Offline provider bridge for T3. Preparation never creates an execution."""

from __future__ import annotations

from typing import Any

from orchestrator.execution.contract import (
    ExecutionError,
    ExecutionRequest,
    dry_run_fields,
    locked_authority_fields,
    validate_identifier,
)
from orchestrator.integrations.t3.adapter import (
    ExecutionAdapter,
    FixtureT3ExecutionAdapter,
    LiveT3ExecutionAdapter,
)


class T3ProviderExecutionAdapter:
    """Bind one exact provider and its models to a local T3 adapter."""

    def __init__(
        self,
        provider: str,
        supported_models: tuple[str, ...] | list[str],
        inner_adapter: ExecutionAdapter | None = None,
    ) -> None:
        self.provider = validate_identifier("provider", provider)
        if not isinstance(supported_models, (tuple, list)) or not supported_models:
            raise ExecutionError("supported_models must be a non-empty tuple or list")
        self.supported_models = tuple(validate_identifier("model", m) for m in supported_models)
        if len(set(self.supported_models)) != len(self.supported_models):
            raise ExecutionError("supported_models must not repeat a model")
        if inner_adapter is None:
            inner_adapter = FixtureT3ExecutionAdapter()
        if isinstance(inner_adapter, type) or not isinstance(inner_adapter, ExecutionAdapter):
            raise ExecutionError("inner_adapter must implement ExecutionAdapter")
        # Even capabilities() probes the remote service on the concrete live client.
        if isinstance(inner_adapter, LiveT3ExecutionAdapter):
            raise ExecutionError("the T3 bridge requires an offline adapter")
        self._inner = inner_adapter
        self.inner_adapter_name = validate_identifier("adapter", inner_adapter.name)

    def _read(self, operation: str, *args: str) -> dict[str, Any]:
        try:
            raw = getattr(self._inner, operation)(*args)
            result = dict(raw) if isinstance(raw, dict) else None
        except Exception:
            raise ExecutionError(f"T3 {operation} failed") from None
        if result is None:
            raise ExecutionError(f"T3 {operation} must return a dictionary")
        if any(result.get(key) is True for key in locked_authority_fields()):
            raise ExecutionError(f"T3 {operation} claimed forbidden authority")
        return {
            **result,
            "adapter": self.inner_adapter_name,
            "provider": self.provider,
            **locked_authority_fields(),
        }

    def capabilities(self) -> dict[str, Any]:
        caps = self._read("capabilities")
        return {
            "adapter": self.inner_adapter_name,
            "inner_adapter_name": self.inner_adapter_name,
            "provider": self.provider,
            "supported_models": list(self.supported_models),
            "mode": caps.get("mode", "unknown"),
            "live": caps.get("live") is True,
            "dry_run_prepare": True,
            **locked_authority_fields(),
        }

    def prepare(self, request: ExecutionRequest) -> dict[str, Any]:
        if not isinstance(request, ExecutionRequest):
            raise ExecutionError("prepare requires an ExecutionRequest")
        if request.provider != self.provider or request.model not in self.supported_models:
            raise ExecutionError("unsupported provider or model")
        caps = self.capabilities()
        return {
            "task": request.task,
            "plan_id": request.plan_id,
            "plan_revision": request.plan_revision,
            "objective": request.objective,
            "provider": request.provider,
            "model": request.model,
            "execution_id": request.execution_id,
            "inner_adapter": self.inner_adapter_name,
            "mode": caps["mode"],
            "live": caps["live"],
            **dry_run_fields(),
        }

    def status(self, execution_id: str) -> dict[str, Any]:
        return self._read("status", validate_identifier("execution_id", execution_id))

    def collect(self, execution_id: str) -> dict[str, Any]:
        return self._read("collect", validate_identifier("execution_id", execution_id))

    def cancel(self, execution_id: str) -> dict[str, Any]:
        return self._read("cancel", validate_identifier("execution_id", execution_id))


def build_fixture_t3_bridge_adapter(
    provider: str = "cursor", supported_models: tuple[str, ...] = ("claude-opus-5-6",)
) -> T3ProviderExecutionAdapter:
    return T3ProviderExecutionAdapter(provider, supported_models)
