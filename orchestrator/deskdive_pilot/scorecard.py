"""Local pilot evidence gates. Only typed metadata can enter the scorecard."""

import re

from . import locked_pilot_fields

GATES = {
    "ASI01": "task_kind",
    "ASI02": "confirm_non_bypassable",
    "ASI03": "password_manager_excluded",
    "ASI04": "artifact_verified",
    "ASI05": "no_unattended_mode",
    "ASI06": "policy_hash",
    "ASI07": "no_telemetry_observed",
    "ASI08": "zero_spend_cap_verified",
    "ASI09": "double_esc_stop_verified",
    "ASI10": "authority_locks",
}


def _status(name, value):
    if value is None:
        return "missing"
    if name == "authority_locks":
        locks = locked_pilot_fields()
        if not isinstance(value, dict) or value.keys() - locks.keys():
            raise ValueError("invalid lock fields")
        for flag in value.values():
            if flag is not None and type(flag) is not bool:
                raise ValueError("invalid lock value")
        if any(value.values()):
            return "failed"
        return "missing" if any(value.get(k) is None for k in locks) else "passed"
    if name == "task_kind":
        if value not in ("guide", "plan", "run", "unattended"):
            raise ValueError("invalid mode")
        return "passed" if value in ("guide", "plan") else "failed"
    if name == "policy_hash":
        if not isinstance(value, str) or not re.fullmatch("[0-9a-f]{64}", value):
            raise ValueError("invalid policy hash")
        return "passed"
    if type(value) is not bool:
        raise ValueError("expected boolean gate")
    return "passed" if value else "failed"


def evaluate_pilot_evidence(evidence_doc):
    # Reject unknown keys at both object levels and containers at every leaf.
    # This excludes nested payloads and free text without guessing secret patterns.
    if not isinstance(evidence_doc, dict) or evidence_doc.keys() - set(GATES.values()):
        raise ValueError("invalid evidence fields")
    checks = [
        dict(id=gate, item=name, status=_status(name, evidence_doc.get(name)))
        for gate, name in GATES.items()
    ]
    missing = [c["item"] for c in checks if c["status"] == "missing"]
    failed = [c["item"] for c in checks if c["status"] == "failed"]
    verdict = "hold" if failed else "incomplete" if missing else "ready_for_plan_mode"
    return dict(
        verdict=verdict,
        checks=checks,
        missing_items=missing,
        failed_items=failed,
        **locked_pilot_fields()
    )
