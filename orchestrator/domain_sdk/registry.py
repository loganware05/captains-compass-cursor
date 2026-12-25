"""Opt-in registry and Kernel K1-gated action evaluator for domains (issue #433).

Registered domains are disabled by default. Every evaluation is pure dry-run:
it never performs network calls, filesystem writes, or live execution.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from orchestrator.domain_sdk.contract import (
    DomainAdapter,
    DomainError,
    DomainPack,
    assert_no_forbidden_authority_flags,
    locked_domain_authority_fields,
    requires_k1_gate,
    thaw_mapping,
    validate_action,
    validate_capabilities,
    validate_domain_id,
    validate_domain_pack,
    validate_single_line_text,
)
from orchestrator.kernel.authority import Action, decide, revision_hash, valid_id

_OPERATIONS = ("capabilities", "plan", "validate_evidence")


class DomainRegistry:
    """Explicit registry of non-engineering domain adapters.

    Packs are re-validated and snapshotted on registration so later mutations on
    an adapter cannot bypass safety gates. Adapters start disabled unless the
    caller explicitly opts in with ``enabled=True`` or ``enable(domain_id)``.
    """

    def __init__(self) -> None:
        self._entries: dict[str, tuple[DomainAdapter, DomainPack]] = {}
        self._enabled: set[str] = set()

    def register(self, adapter: DomainAdapter, *, enabled: bool = False) -> None:
        if type(enabled) is not bool:
            raise DomainError("enabled must be a boolean")
        if (
            isinstance(adapter, type)
            or not isinstance(adapter, DomainAdapter)
            or not all(callable(getattr(adapter, name, None)) for name in _OPERATIONS)
        ):
            raise DomainError("adapter does not implement DomainAdapter")
        pack = validate_domain_pack(adapter.pack)
        if pack.domain_id in self._entries:
            raise DomainError(f"domain already registered: {pack.domain_id}")
        try:
            adapter_caps = adapter.capabilities()
        except Exception as exc:
            raise DomainError("adapter capabilities check failed") from exc
        validate_capabilities(adapter_caps, where="adapter.capabilities")
        self._entries[pack.domain_id] = (adapter, pack)
        if enabled:
            self._enabled.add(pack.domain_id)

    def _entry(self, domain_id: str) -> tuple[DomainAdapter, DomainPack]:
        validate_domain_id(domain_id)
        if domain_id not in self._entries:
            raise DomainError(f"unknown domain: {domain_id}")
        return self._entries[domain_id]

    def enable(self, domain_id: str) -> None:
        self._entry(domain_id)
        self._enabled.add(domain_id)

    def disable(self, domain_id: str) -> None:
        self._entry(domain_id)
        self._enabled.discard(domain_id)

    def is_enabled(self, domain_id: str) -> bool:
        try:
            validate_domain_id(domain_id)
        except DomainError:
            return False
        return domain_id in self._entries and domain_id in self._enabled

    def get(self, domain_id: str) -> DomainAdapter:
        return self._entry(domain_id)[0]

    def get_pack(self, domain_id: str) -> DomainPack:
        return self._entry(domain_id)[1]

    def list_domains(self) -> list[str]:
        return sorted(self._entries)

    def capabilities_matrix(self) -> dict[str, dict[str, Any]]:
        """Describe registered domains; registry facts and locks override adapter claims."""
        matrix: dict[str, dict[str, Any]] = {}
        for domain_id in self.list_domains():
            adapter, pack = self._entries[domain_id]
            base = {
                "domain_id": pack.domain_id,
                "title": pack.title,
                "risk_tier": pack.risk_tier,
                "description": pack.description,
                "requires_approval": pack.requires_approval,
                "allows_external_effects": pack.allows_external_effects,
                "enabled": domain_id in self._enabled,
                "pack_capabilities": thaw_mapping(pack.capabilities),
            }
            try:
                adapter_caps = validate_capabilities(
                    adapter.capabilities(), where="adapter.capabilities"
                )
            except Exception:
                matrix[domain_id] = {
                    **base,
                    "capabilities_error": "invalid_or_unavailable",
                    **locked_domain_authority_fields(),
                }
                continue
            matrix[domain_id] = {
                **thaw_mapping(adapter_caps),
                **base,
                **locked_domain_authority_fields(),
            }
        return matrix


def evaluate_domain_action(
    domain_id: str,
    action: str,
    objective: str,
    plan_text: str,
    plan_id: str,
    registry: DomainRegistry,
    *,
    context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Evaluate one domain planning request. Always fails closed and never executes."""
    safe_domain_id = domain_id if _is_safe_domain_id(domain_id) else ""
    safe_action = action if _is_safe_action(action) else ""
    safe_plan_id = plan_id if isinstance(plan_id, str) and valid_id(plan_id) else ""

    if not isinstance(registry, DomainRegistry):
        return _hold(safe_domain_id, safe_action, "invalid_registry", plan_id=safe_plan_id)
    if not safe_domain_id:
        return _hold(safe_domain_id, safe_action, "invalid_domain_id", plan_id=safe_plan_id)
    try:
        adapter = registry.get(safe_domain_id)
        pack = registry.get_pack(safe_domain_id)
    except DomainError:
        return _hold(safe_domain_id, safe_action, "domain_not_registered", plan_id=safe_plan_id)

    meta = {
        "risk_tier": pack.risk_tier,
        "requires_approval": pack.requires_approval,
    }
    if not registry.is_enabled(safe_domain_id):
        return _hold(safe_domain_id, safe_action, "domain_disabled", plan_id=safe_plan_id, **meta)
    if not safe_action:
        return _hold(safe_domain_id, safe_action, "invalid_action", plan_id=safe_plan_id, **meta)
    try:
        validate_single_line_text("objective", objective)
    except DomainError:
        return _hold(safe_domain_id, safe_action, "invalid_objective", plan_id=safe_plan_id, **meta)
    if context is not None and not isinstance(context, Mapping):
        return _hold(safe_domain_id, safe_action, "invalid_context", plan_id=safe_plan_id, **meta)

    k1_checked = False
    plan_revision = ""
    if requires_k1_gate(pack):
        k1_checked = True
        try:
            decision = decide(Action.T3_START, plan_id, plan_text)
        except (AttributeError, TypeError, UnicodeError):
            return _hold(
                safe_domain_id,
                safe_action,
                "unreadable_plan_text",
                k1_checked=True,
                plan_id=safe_plan_id,
                **meta,
            )
        plan_revision = decision.revision
        if not decision.eligible:
            return _hold(
                safe_domain_id,
                safe_action,
                decision.reason,
                k1_checked=True,
                plan_id=safe_plan_id,
                plan_revision=plan_revision,
                **meta,
            )
    else:
        if isinstance(plan_id, str) and plan_id != "" and not safe_plan_id:
            return _hold(
                safe_domain_id,
                safe_action,
                "invalid_plan_id",
                k1_checked=False,
                plan_id="",
                **meta,
            )
        if plan_text is not None and not isinstance(plan_text, str):
            return _hold(
                safe_domain_id,
                safe_action,
                "unreadable_plan_text",
                k1_checked=False,
                plan_id=safe_plan_id,
                **meta,
            )
        plan_revision = revision_hash(plan_text) if isinstance(plan_text, str) and plan_text else ""

    ctx_copy = dict(context) if context is not None else None
    try:
        raw_plan = adapter.plan(objective, ctx_copy)
    except Exception:  # Adapter boundary: hold without echoing exception text or tracebacks.
        return _hold(
            safe_domain_id,
            safe_action,
            "adapter_plan_failed",
            k1_checked=k1_checked,
            plan_id=safe_plan_id,
            plan_revision=plan_revision,
            **meta,
        )

    if not isinstance(raw_plan, Mapping):
        return _hold(
            safe_domain_id,
            safe_action,
            "adapter_plan_rejected",
            k1_checked=k1_checked,
            plan_id=safe_plan_id,
            plan_revision=plan_revision,
            **meta,
        )
    try:
        assert_no_forbidden_authority_flags(raw_plan, where="adapter.plan")
    except DomainError:
        return _hold(
            safe_domain_id,
            safe_action,
            "adapter_plan_rejected",
            k1_checked=k1_checked,
            plan_id=safe_plan_id,
            plan_revision=plan_revision,
            **meta,
        )

    safe_plan = {**dict(raw_plan), **locked_domain_authority_fields()}
    return {
        "status": "planned",
        "domain_id": pack.domain_id,
        "action": safe_action,
        "risk_tier": pack.risk_tier,
        "requires_approval": pack.requires_approval,
        "k1_checked": k1_checked,
        "plan_id": safe_plan_id,
        "plan_revision": plan_revision,
        "plan": safe_plan,
        **locked_domain_authority_fields(),
    }


def _is_safe_domain_id(value: Any) -> bool:
    try:
        validate_domain_id(value)
        return True
    except DomainError:
        return False


def _is_safe_action(value: Any) -> bool:
    try:
        validate_action(value)
        return True
    except DomainError:
        return False


def _hold(
    domain_id: str,
    action: str,
    reason: str,
    *,
    risk_tier: str | None = None,
    requires_approval: bool | None = None,
    k1_checked: bool = False,
    plan_id: str = "",
    plan_revision: str = "",
) -> dict[str, Any]:
    return {
        "status": "held",
        "domain_id": domain_id,
        "action": action,
        "risk_tier": risk_tier,
        "requires_approval": requires_approval,
        "k1_checked": k1_checked,
        "plan_id": plan_id,
        "plan_revision": plan_revision,
        "reason": reason,
        "plan": None,
        **locked_domain_authority_fields(),
    }
