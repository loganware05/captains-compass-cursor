"""Sanitized plan windows from a bounded T3 global event tail and operator readings."""
from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path

from .provider_status import snapshots

PROVIDERS = ("codex", "cursor", "antigravity")
MAX_AGE = 300
TAIL = 8 * 1024 * 1024
PREFIX = re.compile(rb"^\[(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z)\] NTIVE: ")


def _window(provider, window, remaining, observed, reset, now, source):
    labels = ("short", "daily", "weekly", "monthly")
    if provider == "cursor":
        labels += ("monthly-cursor", "monthly-other")
    if provider not in PROVIDERS or window not in labels:
        raise ValueError("invalid provider or window")
    if type(remaining) not in (int, float) or not 0 <= remaining <= 100:
        raise ValueError("invalid percentage")
    if not 0 < observed <= now or (reset is not None and not observed < reset < 4102444800):
        raise ValueError("invalid observation or reset time")
    status = "fresh"
    if reset is None:
        status = "missing_reset"
    elif now >= reset:
        status = "expired"
    elif now - observed > MAX_AGE:
        status = "stale"
    return dict(provider=provider, window=window, remaining=remaining, observed_at=observed,
                age_seconds=now-observed, source=source, status=status, reset_at=reset,
                reset_local=datetime.fromtimestamp(reset).astimezone().isoformat() if reset else None,
                seconds_to_reset=max(0, reset-now) if reset else None)


def _decode(line, now):
    match = PREFIX.match(line)
    if not match or len(line) > 16384:
        return []
    data = json.loads(line[match.end():])
    if (data["provider"], data["protocol"], data["kind"]) != ("codex", "codex.app-server", "protocol"):
        return []
    event = data["event"]
    payload = event["payload"]
    if (event["direction"], event["stage"], payload["method"]) != (
            "incoming", "decoded", "account/rateLimits/updated"):
        return []
    limits = payload["params"]["rateLimits"]
    if limits["limitId"] != "codex":
        return []
    if any(
            "accountId" in obj for obj in (data, event, payload, payload["params"], limits)):
        raise ValueError("unverified account")
    stamp = datetime.strptime(match[1].decode(), "%Y-%m-%dT%H:%M:%S.%f%z").timestamp()
    emitted = payload["emittedAtMs"]
    if type(emitted) is not int or abs(stamp - emitted / 1000) > 30:
        raise ValueError("ambiguous timestamp")
    if limits.get("rateLimitReachedType") or (limits.get("credits") or {}).get("spendControlReached"):
        raise ValueError("provider reports a limit")
    rows = []
    for key, minutes, label in (("primary", 300, "short"), ("secondary", 10080, "weekly")):
        item = limits[key]
        used = item["usedPercent"]
        if (item["windowDurationMins"] != minutes or type(used) not in (int, float)
                or type(item["resetsAt"]) is not int):
            raise ValueError("unrecognized window")
        rows.append(_window("codex", label, 100-used, emitted//1000, item["resetsAt"], now, "t3"))
    return rows


def _events(home: Path, now):
    path = home
    for part in ("userdata", "logs", "provider", "events._global.log"):
        path = path / part
        if path.is_symlink():
            raise ValueError("symlinked usage source")
    if not path.is_file():
        return
    with path.open("rb") as stream:
        size = stream.seek(0, 2)
        stream.seek(max(0, size-TAIL))
        if size > TAIL:
            stream.readline(TAIL)
        for line in stream.read(TAIL).splitlines():
            if b'"account/rateLimits/updated"' not in line[:512]:
                continue
            try:
                yield from _decode(line, now)
            except (ValueError, KeyError, TypeError, OverflowError, RecursionError, AttributeError):
                # A malformed newer rate update must not resurrect earlier headroom.
                yield None


def report(home, now, readings=(), confirmed=False, *, automatic=True):
    """Only consume global log data after confirmation of a single active account."""
    latest = {}
    if confirmed:
        for row in _events(home, now):
            if row is None:
                latest.clear()
                continue
            key = row["provider"], row["window"], row["source"]
            previous = latest.get(key)
            if previous and previous["observed_at"] > row["observed_at"]:
                continue
            if previous and previous["observed_at"] == row["observed_at"] and previous != row:
                row["status"] = "conflict"
            latest[key] = row
    if automatic:
        def make_window(provider, label, remaining, observed, reset):
            return _window(provider, label, remaining, observed, reset, now, "t3-status")

        for row in snapshots(home, make_window):
            latest[row["provider"], row["window"], row["source"]] = row
    for reading in readings:
        provider, window, remaining, observed, reset = reading.split(",")
        row = _window(provider, window, float(remaining), int(observed), int(reset), now, "manual")
        key = provider, window, "manual"
        if key in latest:
            raise ValueError("duplicate manual reading")
        latest[key] = row
    merged = {}
    for row in latest.values():
        key = row["provider"], row["window"]
        prev = merged.get(key)
        if prev and prev["status"] in ("fresh", "conflict") and row["status"] == "fresh":
            if prev["status"] == "conflict":
                prev.update(remaining=None)
                continue
            if (prev["remaining"], prev["reset_at"]) != (row["remaining"], row["reset_at"]):
                sources = "+".join(dict.fromkeys(s for s in (prev["source"], row["source"]) if s))
                prev.update(status="conflict", remaining=None, source=sources)
                continue
        if (not prev or prev["observed_at"] < row["observed_at"]
                or (prev["status"] == "missing_reset" and row["status"] == "fresh")):
            merged[key] = row
    for provider in PROVIDERS:
        for label in (("short", "weekly") if provider == "codex" else ("unknown",)):
            if label == "unknown" and any(p == provider for p, _ in merged):
                continue
            merged.setdefault((provider, label), dict(provider=provider, window=label,
                status="unknown", remaining=None, observed_at=None, age_seconds=None,
                reset_at=None, reset_local=None, seconds_to_reset=None, source=None))
    return [merged[key] for key in sorted(merged)]
