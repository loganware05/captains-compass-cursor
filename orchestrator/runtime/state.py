"""Pure execution lifecycle transition rules and staleness checks."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

ACTIVE_STATES = frozenset({"started", "running"})
TERMINAL_STATES = frozenset({"completed", "cancelled", "failed"})

ALLOWED_TRANSITIONS: dict[str, frozenset[str]] = {
    "started": frozenset({"started", "running", "completed", "cancelled", "failed"}),
    "running": frozenset({"running", "completed", "cancelled", "failed"}),
    "completed": frozenset({"completed"}),
    "cancelled": frozenset({"cancelled"}),
    "failed": frozenset({"failed"}),
}


class TransitionError(ValueError):
    """Raised when an execution lifecycle transition is illegal."""


def validate_transition(current: str, target: str) -> None:
    allowed = ALLOWED_TRANSITIONS.get(current)
    if allowed is None:
        raise TransitionError(f"unknown current execution status: {current!r}")
    if target not in allowed:
        raise TransitionError(
            f"illegal execution transition: {current!r} -> {target!r}"
        )


def parse_utc_timestamp(value: str) -> datetime | None:
    raw = (value or "").strip()
    if not raw:
        return None
    if raw.endswith("Z"):
        raw = raw[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(raw)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def is_stale(
    updated_at: str,
    *,
    now: datetime,
    stale_minutes: int,
) -> tuple[bool, str]:
    if stale_minutes <= 0:
        raise ValueError("stale_minutes must be > 0")
    if not (updated_at or "").strip():
        return True, "missing_timestamp"
    parsed = parse_utc_timestamp(updated_at)
    if parsed is None:
        return True, "invalid_timestamp"
    cutoff = now.astimezone(timezone.utc) - timedelta(minutes=stale_minutes)
    if parsed <= cutoff:
        return True, "stale_heartbeat"
    return False, "ok"
