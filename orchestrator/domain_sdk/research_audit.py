"""First real non-engineering domain adapters (issue #463).

Pure offline, read-only, and dry-run only: performs zero network calls, zero
Slack calls, zero shell execution, and zero filesystem writes.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from typing import Any

from orchestrator.domain_sdk.contract import (
    DomainError,
    DomainPack,
    assert_no_forbidden_authority_flags,
    locked_domain_authority_fields,
    validate_single_line_text,
)
from orchestrator.domain_sdk.registry import DomainRegistry

_HARD_DENY_PACKET_FLAGS: tuple[str, ...] = (
    "live_wager_placed",
    "auto_entry",
    "deposit_initiated",
    "slack_approved_control_plan",
    "approved_for_execution",
    "authority_mutation",
)


def _is_non_empty_str(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _is_non_negative_number(value: Any) -> bool:
    return (
        isinstance(value, (int, float))
        and type(value) is not bool
        and math.isfinite(value)
        and value >= 0
    )


def _is_non_negative_int(value: Any) -> bool:
    return type(value) is int and value >= 0


class PrizePicksResearchAuditAdapter:
    """High-risk offline audit adapter for PrizePicks research packets."""

    pack = DomainPack(
        domain_id="prizepicks-research-audit",
        title="PrizePicks Research Audit",
        risk_tier="high",
        description=(
            "Offline audit of PrizePicks research packets with live wagering "
            "denied and Slack non-authoritative."
        ),
        requires_approval=True,
        allows_external_effects=True,
        capabilities={
            "dry_run_only": True,
            "research_only": True,
            "live_wagers_denied": True,
            "slack_approves_plans": False,
            "requires_k1_approval": True,
            "supported_actions": ("plan", "audit", "validate_evidence"),
        },
    )

    def capabilities(self) -> dict[str, Any]:
        return {
            "domain_id": self.pack.domain_id,
            "dry_run_only": True,
            "research_only": True,
            "live_wagers_denied": True,
            "slack_approves_plans": False,
            "requires_k1_approval": True,
            "supported_actions": ["plan", "audit", "validate_evidence"],
            **locked_domain_authority_fields(),
        }

    def plan(self, objective: str, context: dict[str, Any] | None = None) -> dict[str, Any]:
        validate_single_line_text("objective", objective)
        if context is not None and not isinstance(context, Mapping):
            raise DomainError("context must be a mapping or None")
        packet_id = "unspecified"
        if context and "packet_id" in context:
            packet_id = validate_single_line_text("packet_id", context["packet_id"])
        return {
            "domain_id": self.pack.domain_id,
            "mode": "research_only",
            "objective": objective,
            "packet_id": packet_id,
            "external_effects": False,
            "live_wagers_denied": True,
            "slack_approves_plans": False,
            "requires_human_review": True,
            "checklist": [
                "Verify research packet includes non-empty generated_at timestamp",
                "Confirm research_only=True and disclaimer_present=True",
                "Confirm live_wager_placed, auto_entry, and deposit_initiated are denied",
                "Confirm Slack messages never approve control plans",
                "Validate suggestions list offline with zero network or wager execution",
            ],
            **locked_domain_authority_fields(),
        }

    def validate_evidence(self, artifact: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(artifact, Mapping):
            return {
                "valid": False,
                "domain_id": self.pack.domain_id,
                "errors": ["artifact must be a mapping"],
                "reason": "artifact must be a mapping",
                **locked_domain_authority_fields(),
            }

        errors: list[str] = []
        for flag in _HARD_DENY_PACKET_FLAGS:
            if flag in artifact and artifact[flag] is not False:
                errors.append(f"hard deny: {flag} must be absent or false")

        try:
            assert_no_forbidden_authority_flags(artifact, where="artifact")
        except DomainError as exc:
            msg = f"forbidden authority flag in artifact: {exc}"
            if msg not in errors:
                errors.append(msg)

        if errors:
            return {
                "valid": False,
                "domain_id": self.pack.domain_id,
                "errors": errors,
                "reason": errors[0],
                **locked_domain_authority_fields(),
            }

        if not _is_non_empty_str(artifact.get("generated_at")):
            errors.append("missing or empty field: generated_at")
        if artifact.get("research_only") is not True:
            errors.append("research_only must be true")
        if artifact.get("disclaimer_present") is not True:
            errors.append("disclaimer_present must be true")
        if not isinstance(artifact.get("suggestions"), list):
            errors.append("suggestions must be a list")

        return {
            "valid": len(errors) == 0,
            "domain_id": self.pack.domain_id,
            "errors": errors,
            "reason": errors[0] if errors else "ok",
            **locked_domain_authority_fields(),
        }


class OpsHealthBriefingAdapter:
    """Low-risk offline operational health briefing adapter (zero shell execution)."""

    pack = DomainPack(
        domain_id="ops-health-briefing",
        title="Ops Health Briefing",
        risk_tier="low",
        description=(
            "Offline read-only operational health briefing summary with zero "
            "shell execution."
        ),
        requires_approval=False,
        allows_external_effects=False,
        capabilities={
            "dry_run_only": True,
            "read_only": True,
            "executes_shell": False,
            "supported_actions": ("plan", "brief", "validate_evidence"),
        },
    )

    def capabilities(self) -> dict[str, Any]:
        return {
            "domain_id": self.pack.domain_id,
            "dry_run_only": True,
            "read_only": True,
            "executes_shell": False,
            "supported_actions": ["plan", "brief", "validate_evidence"],
            **locked_domain_authority_fields(),
        }

    def plan(self, objective: str, context: dict[str, Any] | None = None) -> dict[str, Any]:
        validate_single_line_text("objective", objective)
        if context is not None and not isinstance(context, Mapping):
            raise DomainError("context must be a mapping or None")
        host_label = "unspecified"
        if context and "host_label" in context:
            host_label = validate_single_line_text("host_label", context["host_label"])
        return {
            "domain_id": self.pack.domain_id,
            "mode": "read_only",
            "objective": objective,
            "host_label": host_label,
            "external_effects": False,
            "executes_shell": False,
            "summary_steps": [
                "Inspect provided offline health snapshot fields",
                "Check swap_used_mb and alert_count against operator thresholds",
                "Emit read-only briefing summary without running shell commands",
            ],
            **locked_domain_authority_fields(),
        }

    def validate_evidence(self, artifact: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(artifact, Mapping):
            return {
                "valid": False,
                "domain_id": self.pack.domain_id,
                "errors": ["artifact must be a mapping"],
                "reason": "artifact must be a mapping",
                **locked_domain_authority_fields(),
            }

        try:
            assert_no_forbidden_authority_flags(artifact, where="artifact")
        except DomainError as exc:
            msg = f"forbidden authority flag in artifact: {exc}"
            return {
                "valid": False,
                "domain_id": self.pack.domain_id,
                "errors": [msg],
                "reason": msg,
                **locked_domain_authority_fields(),
            }

        errors: list[str] = []
        if not _is_non_empty_str(artifact.get("checked_at")):
            errors.append("missing or empty field: checked_at")
        if not _is_non_negative_number(artifact.get("swap_used_mb")):
            errors.append("swap_used_mb must be a non-negative non-bool number")
        if not _is_non_negative_int(artifact.get("alert_count")):
            errors.append("alert_count must be a non-negative non-bool integer")
        if artifact.get("read_only") is not True:
            errors.append("read_only must be true")

        return {
            "valid": len(errors) == 0,
            "domain_id": self.pack.domain_id,
            "errors": errors,
            "reason": errors[0] if errors else "ok",
            **locked_domain_authority_fields(),
        }


def build_real_domain_registry(*, enable_all: bool = False) -> DomainRegistry:
    """Register real domain adapters; disabled by default unless ``enable_all=True``."""
    if type(enable_all) is not bool:
        raise DomainError("enable_all must be a boolean")
    registry = DomainRegistry()
    registry.register(PrizePicksResearchAuditAdapter(), enabled=enable_all)
    registry.register(OpsHealthBriefingAdapter(), enabled=enable_all)
    return registry
