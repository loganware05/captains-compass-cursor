"""Offline DeskDive integration. No host registration or installation on import."""


def locked_deskdive_fields():
    return dict(
        can_approve_plan=False,
        can_merge_pr=False,
        can_bypass_confirm=False,
        authority_mutation=False,
    )


from .manifest import TARGETS, VERSION, verify_artifact_sha256
from .policy import build_policy, render_policy_toml
from .preflight import generate_mcp_config, run_preflight
from .evidence import build_evidence_record

__all__ = [
    "TARGETS",
    "VERSION",
    "locked_deskdive_fields",
    "verify_artifact_sha256",
    "build_policy",
    "render_policy_toml",
    "generate_mcp_config",
    "run_preflight",
    "build_evidence_record",
]
