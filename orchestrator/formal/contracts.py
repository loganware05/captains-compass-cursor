"""Exhaustive checks over finite Python input tables, independent of Bend/Lean."""

from __future__ import annotations

import argparse
from itertools import product
import json

from orchestrator.domain_sdk import contract
from orchestrator.kernel import authority
from orchestrator.runtime import state

SCHEMA_VERSION = "northstar.formal_contracts.v1"


def _result(name: str, rows: int, violations: list[dict]) -> dict:
    return {"name": name, "passed": not violations, "rows_checked": rows, "violations": violations}


def check_runtime_transitions() -> dict:
    """Terminal replays are idempotent. No terminal can change state."""
    terminals = {"completed", "cancelled", "failed"}
    known = state.ACTIVE_STATES | state.TERMINAL_STATES | terminals
    states = sorted(known | {"<unknown>"})
    violations = []
    for current, target in product(states, repeat=2):
        listed = target in state.ALLOWED_TRANSITIONS.get(current, ())
        try:
            state.validate_transition(current, target)
            accepted = True
        except state.TransitionError:
            accepted = False
        expected = listed
        if current not in known or target not in known:
            expected = False
        elif current in terminals:
            expected = current == target
        if accepted != expected or listed != expected:
            violations.append(dict(current=current, target=target, listed=listed,
                                   expected=expected, accepted=accepted))
    return _result("runtime_transitions", len(states) ** 2, violations)


def check_kernel_authority() -> dict:
    """Exercise the public parser and decision together against K1 policy."""
    variants = {
        "approved": "Status: APPROVED",
        "in_progress": "Status: IN PROGRESS",
        "validating": "Status: VALIDATING",
        "awaiting": "Status: AWAITING APPROVAL",
        "paused": "Status: PAUSED",
        "negated": "Status: NOT APPROVED",
        "conflict": "Status: APPROVED\nStatus: PAUSED",
        "missing": "",
        "indented": "    Status: APPROVED",
        "comment": "<!--\nStatus: APPROVED\n-->",
        "fence": "```\nStatus: APPROVED\n```",
    }
    ids = ("sample", "other", "")
    violations = []
    for action, variant, plan_id in product(authority.Action, variants, ids):
        document = f"Plan ID: {plan_id}\n{variants[variant]}\n"
        expected = plan_id == "sample" and (
            variant in {"approved", "in_progress"}
            or (variant == "validating" and action is authority.Action.T3_START)
        )
        eligible = authority.decide(action, "sample", document).eligible
        if eligible is not expected:
            violations.append(dict(action=action.value, variant=variant, plan_id=plan_id,
                                   expected=expected, eligible=eligible))
    return _result("kernel_authority", len(authority.Action) * len(variants) * len(ids), violations)


def check_domain_pack_invariants() -> dict:
    """Exercise construction with clean capabilities and individual unsafe claims."""
    flags = (None, "auto_execute_live", "bypass_captain_gate",
             "authority_mutation", "approved_for_execution")
    booleans = (False, True)
    violations = []
    for tier, effects, approval, flag in product(contract.RISK_TIERS, booleans, booleans, flags):
        expected = flag is None and (approval or (not effects and tier not in {"high", "critical"}))
        try:
            contract.DomainPack(
                domain_id="sample", title="Sample", description="Offline fixture",
                risk_tier=tier, allows_external_effects=effects, requires_approval=approval,
                capabilities={flag: True} if flag else {},
            )
            accepted = True
        except contract.DomainError:
            accepted = False
        if accepted != expected:
            violations.append(dict(tier=tier, effects=effects, approval=approval,
                                   flag=flag, expected=expected, accepted=accepted))
    return _result("domain_pack_invariants", len(contract.RISK_TIERS) * 4 * len(flags), violations)


def run_all_contract_checks() -> dict:
    checks = {
        "runtime_transitions": check_runtime_transitions(),
        "kernel_authority": check_kernel_authority(),
        "domain_pack_invariants": check_domain_pack_invariants(),
    }
    return {
        "schema_version": SCHEMA_VERSION,
        "all_passed": all(check["passed"] for check in checks.values()),
        "total_rows_checked": sum(check["rows_checked"] for check in checks.values()),
        "checks": checks,
        "lean_proved": False,
        "authority_mutation": False,
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    report = run_all_contract_checks()
    if args.json:
        print(json.dumps(report, sort_keys=True))
    else:
        print("Exhaustive Python checks (lean_proved=false)")
        for name, check in report["checks"].items():
            status = "PASS" if check["passed"] else "FAIL"
            print(f"{name}: {status} ({check['rows_checked']} rows)")
            for violation in check["violations"]:
                print(json.dumps(violation, sort_keys=True))
    return 0 if report["all_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
