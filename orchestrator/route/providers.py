"""Quota-aware provider recommendation (issue #399).

Pure function: it does not read logs, environment gates, or dispatch work.
A usable choice sets provider and model. A hold sets both to None so a blocked
route cannot fall through to another provider.
"""

from __future__ import annotations

import math
import time
from typing import Mapping

CURSOR = "cursor"
ANTIGRAVITY = "antigravity"
CODEX = "codex"

MODEL_GROK = "grok-4.7"
MODEL_HYDROGEN = "gemini-4-hydrogen"
MODEL_ASTRA = "gpt-6.3-astra"

_MODELS = {
    CURSOR: MODEL_GROK,
    ANTIGRAVITY: MODEL_HYDROGEN,
    CODEX: MODEL_ASTRA,
}
_TASKS = {
    "coding": CURSOR,
    "review": CURSOR,
    "execution": ANTIGRAVITY,
    "decision": CODEX,
}
_PURPOSE = {
    "coding": "bounded coding",
    "review": "independent review",
    "execution": "scripted validation",
    "decision": "decision",
}
_BAD_STATUS = ("conflict", "expired", "stale", "missing_reset")
_EARLY_STOP = 12.0
_PROTECTED = 10.0
_REQUIRED = ("weekly", "short")


def recommend(task, available, windows, *, high_risk=False, cost=None, concurrent=False, probed=()):
    """Choose one exact model, or hold.

    ``cost`` is the projected Codex spend in percentage points for every Codex
    window. ``probed`` lists non-Codex providers whose one unknown-capacity
    probe is already used. Codex is never probed: unknown, stale, conflicting,
    expired, or past-reset readings refresh or defer. Weekly Codex remaining
    at or below 12% is the early stop (10% protected plus two points).
    """
    if task not in _TASKS:
        return _hold("held: task must be coding, review, execution, or decision")
    provider = CODEX if high_risk else _TASKS[task]
    model = _MODELS[provider]
    try:
        models = set(available)
    except TypeError:
        models = set()
    if model not in models:
        return _hold(f"held: {model} is not available; not switching providers")
    try:
        rows = [
            row for row in windows
            if isinstance(row, Mapping) and row.get("provider") == provider
        ]
    except TypeError:
        return _hold("refresh: windows are unusable", "refresh")
    for row in rows:
        if row.get("status") == "fresh":
            remaining = _num(row.get("remaining"))
            if (remaining is None or not 0 <= remaining <= 100
                    or _num(row.get("reset_at")) is None):
                return _hold("refresh required for invalid capacity or reset time", "refresh")
    if provider == CODEX:
        purpose = "high-risk decision" if high_risk else _PURPOSE[task]
        if high_risk and task != "decision":
            purpose = "high-risk work"
        return _codex(model, rows, cost=cost, concurrent=bool(concurrent), purpose=purpose)
    return _other(provider, model, rows, probed, _PURPOSE[task])


def _result(provider, model, reason, next_check, limiting_window):
    return {
        "provider": provider,
        "model": model,
        "reason": reason,
        "next_check": next_check,
        "limiting_window": limiting_window,
    }


def _hold(reason, next_check="before_retry", limiting_window=None):
    return _result(None, None, reason, next_check, limiting_window)


def _num(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    if not math.isfinite(number):
        return None
    return number


def _fmt(value):
    number = value if isinstance(value, float) else _num(value)
    if number is None:
        return "unknown"
    if number.is_integer():
        return str(int(number))
    return f"{number:g}"


def _shown(label):
    if not isinstance(label, str) or label == "unknown":
        return None
    return label


def _grouped(rows):
    groups = {}
    for row in rows:
        groups.setdefault(row.get("window"), []).append(row)
    resolved = {}
    for label, items in groups.items():
        if len(items) > 1 and len({
            (item.get("status"), item.get("remaining"), item.get("reset_at")) for item in items
        }) > 1:
            resolved[label] = {"window": label, "status": "conflict", "remaining": None, "reset_at": None}
        else:
            resolved[label] = items[-1]
    return resolved


def _past_reset(row):
    reset_at = _num(row.get("reset_at"))
    return reset_at is not None and reset_at <= time.time()


def _codex(model, rows, *, cost, concurrent, purpose):
    grouped = _grouped(rows)
    missing = [label for label in _REQUIRED if label not in grouped]
    if missing:
        return _hold(
            f"refresh: codex {' and '.join(missing)} reading missing",
            "refresh",
            missing[0],
        )
    labels = list(_REQUIRED) + sorted(
        label for label in grouped if label not in _REQUIRED and isinstance(label, str)
    )
    usable = {}
    for label in labels:
        row = grouped[label]
        status = row.get("status")
        if status != "fresh":
            word = status if status in {"stale", "conflict", "expired", "unknown"} else "unusable"
            return _hold(f"refresh: codex {label} reading is {word}", "refresh", _shown(label))
        if _past_reset(row):
            return _hold(
                f"refresh: codex {label} is past reset; remaining is not replenished",
                "refresh",
                _shown(label),
            )
        remaining = _num(row.get("remaining"))
        if remaining is None:
            return _hold(f"refresh: codex {label} remaining is unknown", "refresh", _shown(label))
        usable[label] = remaining

    weekly = usable["weekly"]
    if weekly <= 0:
        return _hold(
            f"held: codex weekly remaining {_fmt(weekly)}% is exhausted",
            "before_retry",
            "weekly",
        )
    if weekly <= _PROTECTED:
        return _hold(
            f"held: codex weekly remaining {_fmt(weekly)}% is inside the protected 10% reserve",
            "before_retry",
            "weekly",
        )
    if weekly <= _EARLY_STOP:
        return _hold(
            f"held: codex weekly remaining {_fmt(weekly)}% is at the 12% early stop",
            "before_retry",
            "weekly",
        )
    for label, remaining in usable.items():
        if label != "weekly" and remaining <= 0:
            return _hold(
                f"held: codex {label} remaining {_fmt(remaining)}% is exhausted",
                "before_retry",
                _shown(label),
            )
    if concurrent:
        return _hold(
            "held: concurrent codex assignment; outstanding work blocks another codex task",
            "before_retry",
            "weekly",
        )
    points = None if cost is None else _num(cost)
    if points is None or points < 0:
        return _hold(
            "held: codex cost is unbounded; measure an upper bound before assigning",
            "before_retry",
            "weekly",
        )
    margin = weekly - _EARLY_STOP
    if points > margin:
        return _hold(
            f"held: codex weekly cost {_fmt(points)} points would pass the 12% early stop; "
            f"discretionary margin is {_fmt(margin)} points",
            "before_retry",
            "weekly",
        )
    for label, remaining in usable.items():
        if label != "weekly" and remaining - points <= 0:
            return _hold(
                f"held: codex {label} remaining {_fmt(remaining)}% would be exhausted by "
                f"{_fmt(points)} points",
                "before_retry",
                _shown(label),
            )
    return _result(
        CODEX,
        model,
        f"{purpose} selects codex {model}; weekly remaining {_fmt(weekly)}% "
        f"leaves {_fmt(margin)} points before the 12% early stop",
        "after_completion",
        _tightest(usable, points),
    )


def _tightest(usable, points):
    best_key = None
    best = None
    for label, remaining in usable.items():
        reserve = _EARLY_STOP if label == "weekly" else 0.0
        rank = 0 if label == "weekly" else 1 if label == "short" else 2
        key = (remaining - reserve - points, rank, str(label))
        if best_key is None or key < best_key:
            best_key = key
            best = label
    return _shown(best)


def _other(provider, model, rows, probed, purpose):
    if not rows:
        return _probe(provider, model, probed)
    grouped = _grouped(rows)
    bad = []
    fresh = []
    unknown = False
    for label, row in grouped.items():
        status = row.get("status")
        if status in _BAD_STATUS:
            bad.append((_BAD_STATUS.index(status), str(label), status))
            continue
        if status == "fresh" and _past_reset(row):
            return _hold(
                f"refresh: {provider} {label} is past reset; remaining is not replenished",
                "refresh",
                _shown(label),
            )
        remaining = _num(row.get("remaining"))
        if status == "fresh" and remaining is not None:
            fresh.append((remaining, label))
            continue
        unknown = True
    if bad:
        _, label, status = min(bad)
        return _hold(
            f"refresh: {provider} {label} reading is {status}",
            "refresh",
            _shown(label),
        )
    exhausted = [item for item in fresh if item[0] <= 0]
    if exhausted:
        remaining, label = min(exhausted)
        return _hold(
            f"held: {provider} {label} remaining {_fmt(remaining)}% is exhausted",
            "before_retry",
            _shown(label),
        )
    usable = [item for item in fresh if item[0] > 0]
    if unknown or not usable:
        return _probe(provider, model, probed)
    _, label = min(usable)
    return _result(
        provider,
        model,
        f"{purpose} selects {provider} {model}",
        "after_completion",
        _shown(label),
    )


def _probe(provider, model, probed):
    try:
        used = set(probed)
    except TypeError:
        used = set()
    if provider in used:
        return _hold(
            f"held: {provider} capacity is unknown and its probe is already used or unconfirmed. "
            "recheck required",
            "refresh",
        )
    return _result(
        provider,
        model,
        f"single bounded probe of {provider} {model}; capacity unknown; no automatic retry",
        "refresh",
        None,
    )
