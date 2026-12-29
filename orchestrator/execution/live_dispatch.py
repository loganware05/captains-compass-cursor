"""Explicit, supervised execution through a caller-supplied T3 adapter."""

from __future__ import annotations

import json
import os
from pathlib import Path
import tempfile
from uuid import uuid4

from orchestrator.execution.contract import ExecutionError, locked_authority_fields
from orchestrator.execution.receipts import _reject_symlink_path, create_receipt, verify_receipt
from orchestrator.execution.router_bridge import build_dispatch_plan
from orchestrator.integrations.t3.adapter import ExecutionAdapter
from orchestrator.kernel.attestation import verify_approval_attestation

SCHEMA_VERSION = "northstar.supervised_dispatch.v1"
ENV_T3_LIVE = "COMPASS_T3_EXEC_LIVE"
ENV_M5_LIVE = "COMPASS_M5_LIVE_DISPATCH_ENABLED"


def _publish(path: Path, receipt: dict) -> None:
    # Check raw components before mkstemp can normalize a parent containing '..'.
    _reject_symlink_path(path)
    if path.exists() and not path.is_file():
        raise ExecutionError("invalid receipt destination")
    fd, temporary = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(receipt, stream, sort_keys=True, allow_nan=False)
            stream.flush()
            os.fsync(stream.fileno())
        _reject_symlink_path(path)
        os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)


def _start(adapter: ExecutionAdapter, payload: dict) -> dict:
    execution_id = payload["execution_id"]
    try:
        response = adapter.start(payload)
    except Exception:
        # Raise outside the handler so even __context__ omits adapter details.
        pass
    else:
        if type(response) is not dict or any(
            response.get(key, False) is not False for key in locked_authority_fields()
        ):
            raise ExecutionError("live adapter response rejected")
        # Only expose local correlation data and recognized lifecycle states.
        result = {"execution_id": execution_id}
        status = response.get("status")
        if type(status) is str and status in {
            "started", "queued", "running", "completed", "cancelled", "failed"
        }:
            result["status"] = status
        return result
    raise ExecutionError("live adapter start failed")


def dispatch_supervised(
    task, available, windows, plan_text, plan_id, registry, live_adapter, *,
    confirm_live=False, high_risk=False, cost=None, concurrent=False, probed=(),
    objective="", attestation=None, secret_key=None, receipt_path=None, env=None,
    created_at=None,
) -> dict:
    """Plan and receipt an attempt. Only explicit, fully gated requests can start."""
    plan = build_dispatch_plan(
        task, available, windows, plan_text, plan_id, registry,
        high_risk=high_risk, cost=cost, concurrent=concurrent, probed=probed,
        objective=objective,
    )
    result = {
        "schema_version": SCHEMA_VERSION, "status": "held", "dispatched": False,
        "provider": plan["provider"], "model": plan["model"],
        "plan_id": plan["plan_id"], "plan_revision": plan["plan_revision"],
        "receipt": None, "receipt_valid": False, **locked_authority_fields(),
    }
    prepared = plan["status"] == "prepared"
    if prepared:
        if attestation is not None and (
            not isinstance(secret_key, bytes)
            or verify_approval_attestation(
                attestation, plan_text, plan_id, secret_key
            )["valid"] is not True
        ):
            return {**result, "reason": "invalid_attestation"}
        # Bind the caller's request even if preparation omitted or changed these fields.
        plan["task"] = task
        plan["objective"] = objective or f"{task} for plan {plan_id}"

    try:
        receipt = create_receipt(plan, created_at=created_at)
        if verify_receipt(receipt)["valid"] is not True:
            return {**result, "reason": "invalid_receipt"}
    except (ValueError, TypeError, RecursionError):
        return {**result, "reason": "invalid_receipt"}
    result.update(receipt=receipt, receipt_valid=True)
    if not prepared:
        return {**result, "reason": plan["reason"]}
    if receipt_path is not None:
        try:
            _publish(Path(receipt_path), receipt)
        except (OSError, ValueError, TypeError):
            return {**result, "reason": "receipt_write_failed"}
    if confirm_live is not True:
        return {**result, "status": "dry_run"}
    env = os.environ if env is None else env
    if env.get(ENV_T3_LIVE) != "1" or env.get(ENV_M5_LIVE) != "1":
        return {**result, "reason": "live_dispatch_gate_closed"}
    if (
        isinstance(live_adapter, type)
        or not isinstance(live_adapter, ExecutionAdapter)
        or not all(callable(getattr(live_adapter, method, None))
                   for method in ("capabilities", "start", "status", "collect", "cancel"))
    ):
        return {**result, "reason": "invalid_live_adapter"}

    payload = {key: plan[key] for key in (
        "task", "plan_id", "plan_revision", "objective", "provider", "model"
    )}
    payload.update(execution_id=f"t3-exec-{uuid4().hex}", receipt_digest=receipt["receipt_digest"])
    started = _start(live_adapter, payload)
    return {**result, "status": "dispatched", "dispatched": True, "start_result": started}
