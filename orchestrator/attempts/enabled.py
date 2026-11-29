"""Gate for mutating attempt memory (append). Reads stay ungated."""

from __future__ import annotations

import os

GATE = "COMPASS_ATTEMPTS_ENABLED"


def _truthy(name: str) -> bool:
    return (os.environ.get(name) or "").strip().lower() in {"1", "true", "yes", "on"}


def attempts_append_enabled() -> bool:
    return _truthy(GATE)


def require_attempts_append_enabled() -> None:
    if not attempts_append_enabled():
        raise PermissionError(
            f"attempts append disabled — set {GATE}=1 to append attempt records"
        )
