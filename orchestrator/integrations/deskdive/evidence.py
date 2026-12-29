"""Only typed, allowlisted metadata may cross the evidence boundary."""

import re
from datetime import datetime, timezone

from . import locked_deskdive_fields
from .manifest import TARGETS, VERSION
from .policy import MODES

_FORBIDDEN = (
    "screenshot",
    "image",
    "frame",
    "pixels",
    "typedtext",
    "clipboard",
    "prompt",
    "password",
    "apikey",
    "token",
    "secret",
    "authorization",
    "cookie",
)


def _reject_payload(value):
    if isinstance(value, dict):
        for key, child in value.items():
            if not isinstance(key, str) or any(
                term in re.sub("[^a-z]", "", key.lower()) for term in _FORBIDDEN
            ):
                raise ValueError("forbidden evidence key")
            _reject_payload(child)
    elif isinstance(value, (list, tuple)):
        for child in value:
            _reject_payload(child)


def build_evidence_record(
    *,
    target,
    artifact_verified,
    task_kind,
    policy_hash,
    tool_call_count,
    stop_invoked,
    timestamp=None,
    **extra
):
    _reject_payload(
        [
            target,
            artifact_verified,
            task_kind,
            policy_hash,
            tool_call_count,
            stop_invoked,
            timestamp,
            extra,
        ]
    )
    # Closed vocabularies and exact formats leave no free-text secret channel.
    if (
        extra
        or not isinstance(target, str)
        or target not in TARGETS
        or not isinstance(task_kind, str)
        or task_kind not in MODES
        or type(artifact_verified) is not bool
        or type(stop_invoked) is not bool
        or type(tool_call_count) is not int
        or tool_call_count < 0
        or not isinstance(policy_hash, str)
        or not re.fullmatch("[0-9a-f]{64}", policy_hash)
    ):
        raise ValueError("invalid evidence metadata")
    if timestamp is None:
        timestamp = datetime.now(timezone.utc).isoformat()
    if not isinstance(timestamp, str) or not re.fullmatch(
        r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{1,6})?(?:Z|[+-]\d\d:\d\d)", timestamp
    ):
        raise ValueError("invalid timestamp")
    try:
        instant = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
    except ValueError:
        raise ValueError("invalid timestamp") from None
    return dict(
        schema_version=1,
        version=VERSION,
        target=target,
        artifact_verified=artifact_verified,
        task_kind=task_kind,
        policy_hash=policy_hash,
        tool_call_count=tool_call_count,
        stop_invoked=stop_invoked,
        timestamp=instant.astimezone(timezone.utc).isoformat(),
        **locked_deskdive_fields()
    )
