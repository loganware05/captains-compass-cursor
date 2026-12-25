"""Offline fixture domain adapters for testing and dry-run demos (issue #433)."""

from __future__ import annotations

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


def _is_non_empty_str_list(value: Any) -> bool:
    return (
        isinstance(value, (list, tuple))
        and len(value) > 0
        and all(isinstance(item, str) and bool(item.strip()) for item in value)
    )


class ResearchBriefAdapter:
    """Low-risk, read-only offline research brief planning fixture."""

    pack = DomainPack(
        domain_id="research-brief",
        title="Research Brief",
        risk_tier="low",
        description="Offline research synthesis and brief drafting with no external effects.",
        requires_approval=False,
        allows_external_effects=False,
        capabilities={
            "dry_run_only": True,
            "read_only": True,
            "supported_actions": ("plan", "synthesize", "summarize"),
            "output_formats": ("markdown", "json"),
        },
    )

    def capabilities(self) -> dict[str, Any]:
        return {
            "domain_id": self.pack.domain_id,
            "dry_run_only": True,
            "read_only": True,
            "supported_actions": ["plan", "synthesize", "summarize"],
            "output_formats": ["markdown", "json"],
            **locked_domain_authority_fields(),
        }

    def plan(self, objective: str, context: dict[str, Any] | None = None) -> dict[str, Any]:
        validate_single_line_text("objective", objective)
        if context is not None and not isinstance(context, Mapping):
            raise DomainError("context must be a mapping or None")
        raw_sources = context.get("sources", ()) if context else ()
        if not isinstance(raw_sources, (list, tuple)) or not all(
            isinstance(item, str) for item in raw_sources
        ):
            raise DomainError("context['sources'] must be a list or tuple of strings")
        sources = list(raw_sources)
        return {
            "domain_id": self.pack.domain_id,
            "mode": "dry_run",
            "objective": objective,
            "sources_requested": sources,
            "external_effects": False,
            "steps": [
                "Collect provided offline source excerpts",
                "Extract key findings and open questions",
                "Draft structured research brief with citations",
            ],
            **locked_domain_authority_fields(),
        }

    def validate_evidence(self, artifact: dict[str, Any]) -> dict[str, Any]:
        errors: list[str] = []
        if not isinstance(artifact, dict):
            return {
                "valid": False,
                "domain_id": self.pack.domain_id,
                "errors": ["artifact must be a dict"],
                **locked_domain_authority_fields(),
            }
        try:
            assert_no_forbidden_authority_flags(artifact, where="artifact")
        except DomainError:
            return {
                "valid": False,
                "domain_id": self.pack.domain_id,
                "errors": ["forbidden authority flag in artifact"],
                **locked_domain_authority_fields(),
            }
        for key in ("title", "summary"):
            value = artifact.get(key)
            if not isinstance(value, str) or not value.strip():
                errors.append(f"missing or empty field: {key}")
        if not _is_non_empty_str_list(artifact.get("sources")):
            errors.append("sources must be a non-empty list of strings")
        return {
            "valid": len(errors) == 0,
            "domain_id": self.pack.domain_id,
            "errors": errors,
            **locked_domain_authority_fields(),
        }


class OpsRunbookAdapter:
    """High-risk operational runbook planning fixture gated on Kernel K1 approval."""

    pack = DomainPack(
        domain_id="ops-runbook",
        title="Operations Runbook",
        risk_tier="high",
        description="High-risk operational runbook planning requiring Kernel K1 approval.",
        requires_approval=True,
        allows_external_effects=True,
        capabilities={
            "dry_run_only": True,
            "requires_k1_approval": True,
            "rollback_required": True,
            "supported_actions": ("plan", "dry_run", "review_runbook"),
        },
    )

    def capabilities(self) -> dict[str, Any]:
        return {
            "domain_id": self.pack.domain_id,
            "dry_run_only": True,
            "requires_k1_approval": True,
            "rollback_required": True,
            "supported_actions": ["plan", "dry_run", "review_runbook"],
            **locked_domain_authority_fields(),
        }

    def plan(self, objective: str, context: dict[str, Any] | None = None) -> dict[str, Any]:
        validate_single_line_text("objective", objective)
        if context is not None and not isinstance(context, Mapping):
            raise DomainError("context must be a mapping or None")
        raw_service = context.get("service", "unspecified") if context else "unspecified"
        service = validate_single_line_text("service", raw_service)
        return {
            "domain_id": self.pack.domain_id,
            "mode": "dry_run",
            "objective": objective,
            "target_service": service,
            "external_effects": False,
            "requires_human_execution": True,
            "steps": [
                "Verify pre-change health metrics and rollback checkpoint",
                "Stage runbook checklist for operator review",
                "Await explicit Captain confirmation before any live step",
            ],
            "rollback_plan": [
                "Stop rollout immediately on alert threshold breach",
                "Restore prior known-good configuration or checkpoint",
                "Confirm service health and record incident note",
            ],
            **locked_domain_authority_fields(),
        }

    def validate_evidence(self, artifact: dict[str, Any]) -> dict[str, Any]:
        errors: list[str] = []
        if not isinstance(artifact, dict):
            return {
                "valid": False,
                "domain_id": self.pack.domain_id,
                "errors": ["artifact must be a dict"],
                **locked_domain_authority_fields(),
            }
        try:
            assert_no_forbidden_authority_flags(artifact, where="artifact")
        except DomainError:
            return {
                "valid": False,
                "domain_id": self.pack.domain_id,
                "errors": ["forbidden authority flag in artifact"],
                **locked_domain_authority_fields(),
            }
        runbook_id = artifact.get("runbook_id")
        if not isinstance(runbook_id, str) or not runbook_id.strip():
            errors.append("missing or empty field: runbook_id")
        if not _is_non_empty_str_list(artifact.get("rollback_steps")):
            errors.append("rollback_steps must be a non-empty list of strings")
        if not _is_non_empty_str_list(artifact.get("verification_steps")):
            errors.append("verification_steps must be a non-empty list of strings")
        return {
            "valid": len(errors) == 0,
            "domain_id": self.pack.domain_id,
            "errors": errors,
            **locked_domain_authority_fields(),
        }


def build_fixture_domain_registry(*, enable_all: bool = False) -> DomainRegistry:
    """Register fixture domain adapters; disabled by default unless ``enable_all=True``."""
    if type(enable_all) is not bool:
        raise DomainError("enable_all must be a boolean")
    registry = DomainRegistry()
    registry.register(ResearchBriefAdapter(), enabled=enable_all)
    registry.register(OpsRunbookAdapter(), enabled=enable_all)
    return registry
