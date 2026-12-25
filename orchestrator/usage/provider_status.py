"""Read the local T3 provider status snapshots. Never export their metadata."""
from __future__ import annotations

from datetime import datetime
import json
import os
from pathlib import Path
import stat

MODELS = {
    "cursor": "claude-opus-5-6",
    "antigravity": "gemini-helium",
    "codex": "gpt-6.3-astra",
}
# Distinct pools can have the same duration. Keep unscoped windows separate.
POOLS = {
    "cursor": {
        "totalPercentUsed": ("monthly", "monthly"),
        "autoPercentUsed": ("monthly", "monthly-cursor"),
        "apiPercentUsed": ("monthly", "monthly-other"),
    },
    "antigravity": {
        "gemini-5h": ("session", "short"),
        "gemini-weekly": ("weekly", "weekly"),
    },
    "codex": {
        "primary": ("session", "short"),
        "secondary": ("weekly", "weekly"),
    },
}
MAX_BYTES = 2 * 1024 * 1024


def _timestamp(value):
    if not isinstance(value, str):
        raise ValueError
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        raise ValueError
    return int(dt.timestamp())


def _read(home: Path, provider):
    # Fixed names, refuse symlinks and non-regular sources even during rotation.
    directory = os.open(home / "caches", os.O_DIRECTORY | os.O_NOFOLLOW | os.O_RDONLY)
    try:
        fd = os.open(provider + ".json", os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK,
                     dir_fd=directory)
    finally:
        os.close(directory)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_BYTES or info.st_nlink != 1:
            raise ValueError
        data = stream.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            raise ValueError
        return json.loads(data)


def _matches(item, key, target):
    if key not in item:
        return True
    values = item[key]
    if not isinstance(values, list) or not values or not all(isinstance(x, str) for x in values):
        raise ValueError
    return target in values


def _parse(data, provider):
    model = MODELS[provider]
    if (data["instanceId"] != provider or data["driver"] != provider
            or data["enabled"] is not True or data["installed"] is not True
            or data["status"] != "ready" or data["auth"]["status"] != "authenticated"
            or not any(m["slug"] == model for m in data["models"])):
        raise ValueError
    limits = data["usageLimits"]
    if any(key in obj for obj in (data, limits) for key in ("accounts", "accountId")):
        raise ValueError
    observed = _timestamp(limits["checkedAt"])
    seen = set()
    for item in limits["windows"]:
        if not (_matches(item, "modelIds", model) and _matches(item, "providerIds", provider)):
            continue
        kind, label = POOLS[provider][item["id"]]
        if label in seen or item["kind"] != kind or "accountId" in item:
            raise ValueError
        seen.add(label)
        used = item["usedPercent"]
        if type(used) not in (int, float) or not 0 <= used <= 100:
            raise ValueError
        reset = item.get("resetsAt")
        yield label, 100 - used, observed, _timestamp(reset) if reset is not None else None


def snapshots(home, make_window):
    """Validate a provider atomically so one bad pool cannot hide exhaustion."""
    for provider in MODELS:
        try:
            rows = [make_window(provider, *fields) for fields in _parse(_read(home, provider), provider)]
        except TimeoutError:
            raise
        except (OSError, KeyError, TypeError, ValueError, OverflowError, RecursionError, AttributeError):
            continue
        yield from rows
