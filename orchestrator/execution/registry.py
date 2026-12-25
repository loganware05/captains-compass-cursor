"""Exact-match registry of provider execution adapters (issue #424)."""

from __future__ import annotations

from typing import Any

from orchestrator.execution.contract import (
    ExecutionError,
    ProviderExecutionAdapter,
    dry_run_fields,
    validate_identifier,
)

_OPERATIONS = ("capabilities", "prepare", "status", "collect", "cancel")


class AdapterRegistry:
    """Maps a provider ID to one adapter.

    Lookups are exact and case-sensitive. A miss raises ``ExecutionError``; it
    never selects another provider or model.
    """

    def __init__(self) -> None:
        # Models are captured at registration so later adapter edits cannot widen them.
        self._entries: dict[str, tuple[ProviderExecutionAdapter, tuple[str, ...]]] = {}

    def register(self, adapter: ProviderExecutionAdapter) -> None:
        if (
            isinstance(adapter, type)
            or not isinstance(adapter, ProviderExecutionAdapter)
            or not all(callable(getattr(adapter, name)) for name in _OPERATIONS)
        ):
            raise ExecutionError("adapter does not implement ProviderExecutionAdapter")
        provider = validate_identifier("provider", adapter.provider)
        models = adapter.supported_models
        if not isinstance(models, tuple) or not models:
            raise ExecutionError("supported_models must be a non-empty tuple")
        for model in models:
            validate_identifier("model", model)
        if len(set(models)) != len(models):
            raise ExecutionError("supported_models must not repeat a model")
        if provider in self._entries:
            raise ExecutionError(f"provider already registered: {provider}")
        self._entries[provider] = (adapter, models)

    def _entry(self, provider: str) -> tuple[ProviderExecutionAdapter, tuple[str, ...]]:
        validate_identifier("provider", provider)
        if provider not in self._entries:
            raise ExecutionError(f"unknown provider: {provider}")
        return self._entries[provider]

    def get(self, provider: str) -> ProviderExecutionAdapter:
        return self._entry(provider)[0]

    def resolve(self, provider: str, model: str) -> ProviderExecutionAdapter:
        adapter, models = self._entry(provider)
        validate_identifier("model", model)
        if model not in models:
            raise ExecutionError(f"provider {provider} does not support model: {model}")
        return adapter

    def list_providers(self) -> list[str]:
        return sorted(self._entries)

    def capabilities_matrix(self) -> dict[str, dict[str, Any]]:
        """Describe each provider. Registry facts and locks override adapter claims."""
        return {
            provider: {
                **self._entries[provider][0].capabilities(),
                "provider": provider,
                "supported_models": list(self._entries[provider][1]),
                **dry_run_fields(),
            }
            for provider in self.list_providers()
        }
