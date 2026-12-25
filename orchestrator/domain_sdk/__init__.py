"""Non-engineering domain adapter contract, registry, and K1 guardrails."""

from orchestrator.domain_sdk.contract import (
    FORBIDDEN_AUTHORITY_KEYS,
    RISK_TIERS,
    DomainAdapter,
    DomainError,
    DomainPack,
    locked_domain_authority_fields,
)
from orchestrator.domain_sdk.fixtures import (
    OpsRunbookAdapter,
    ResearchBriefAdapter,
    build_fixture_domain_registry,
)
from orchestrator.domain_sdk.registry import DomainRegistry, evaluate_domain_action

__all__ = [
    "DomainAdapter",
    "DomainError",
    "DomainPack",
    "DomainRegistry",
    "FORBIDDEN_AUTHORITY_KEYS",
    "OpsRunbookAdapter",
    "RISK_TIERS",
    "ResearchBriefAdapter",
    "build_fixture_domain_registry",
    "evaluate_domain_action",
    "locked_domain_authority_fields",
]
