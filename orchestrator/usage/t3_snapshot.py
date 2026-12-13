"""Read-only T3 usage snapshot from local caches and provider logs."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from orchestrator.schemas.validate import validate_document

GATE = "COMPASS_T3_USAGE_ENABLED"
DEFAULT_SUMMARY = "usage-summary-cache-v1.json"
DEFAULT_SCAN = "usage-scan-cache-v18.json"
ACCOUNT_CACHE_PREFIX = "usage-cursor-account-cache"
MAX_BYTES = 8 * 1024 * 1024
MAX_LOG_BYTES = 16 * 1024 * 1024


class UsageError(ValueError):
    """Raised when a snapshot cannot be built from the given sources."""


def require_gate() -> None:
    if os.environ.get(GATE) != "1":
        raise UsageError(f"{GATE}=1 is required")


def _read_json(path: Path) -> Any:
    if path.name.startswith(ACCOUNT_CACHE_PREFIX):
        raise UsageError("account cache is not a usage source")
    if not path.is_file() or path.is_symlink():
        raise UsageError(f"expected a regular file: {path.name}")
    data = path.read_bytes()
    if len(data) > MAX_BYTES:
        raise UsageError(f"{path.name} exceeds {MAX_BYTES} bytes")
    return json.loads(data.decode("utf-8"))


def _as_int(value: Any) -> int | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, int):
        return value if value >= 0 else None
    if isinstance(value, float) and value.is_integer() and value >= 0:
        return int(value)
    return None


def _as_number(value: Any) -> float | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    return None


def _find_named(obj: Any, key: str) -> Any:
    if isinstance(obj, dict):
        if key in obj:
            return obj[key]
        for value in obj.values():
            found = _find_named(value, key)
            if found is not None:
                return found
    elif isinstance(obj, list):
        for item in obj:
            found = _find_named(item, key)
            if found is not None:
                return found
    return None


def _event_payload(line: str) -> tuple[str | None, dict[str, Any] | None]:
    ts = None
    if line.startswith("[") and "]" in line:
        ts = line[1 : line.find("]")]
    marker = "NTIVE: "
    idx = line.find(marker)
    if idx < 0:
        return ts, None
    try:
        obj = json.loads(line[idx + len(marker) :])
    except json.JSONDecodeError:
        return ts, None
    return ts, obj if isinstance(obj, dict) else None


def _model_call(obj: dict[str, Any]) -> dict[str, Any] | None:
    def walk(node: Any) -> dict[str, Any] | None:
        if isinstance(node, dict):
            if node.get("type") == "model-call-completed" and isinstance(node.get("usage"), dict):
                return node
            for value in node.values():
                found = walk(value)
                if found:
                    return found
        return None

    return walk(obj)


def _run_id(obj: dict[str, Any]) -> str | None:
    found = _find_named(obj, "runId")
    return found if isinstance(found, str) and found else None


def _token_usage(obj: dict[str, Any]) -> tuple[str | None, dict[str, Any] | None]:
    payload = obj.get("event", {}).get("payload") if isinstance(obj.get("event"), dict) else None
    if not isinstance(payload, dict):
        payload = obj.get("payload") if isinstance(obj.get("payload"), dict) else obj
    if payload.get("method") != "thread/tokenUsage/updated":
        # method may be nested
        method = _find_named(obj, "method")
        if method != "thread/tokenUsage/updated":
            return None, None
        params = _find_named(obj, "params")
    else:
        params = payload.get("params")
    if not isinstance(params, dict):
        return None, None
    thread_id = params.get("threadId")
    total = None
    usage = params.get("tokenUsage")
    if isinstance(usage, dict):
        total = usage.get("total")
    if not isinstance(total, dict):
        return (thread_id if isinstance(thread_id, str) else None), None
    return (thread_id if isinstance(thread_id, str) else None), total


def _log_paths(log_dir: Path, thread_id: str | None) -> list[Path]:
    if not log_dir.is_dir():
        return []
    names = []
    if thread_id:
        safe = thread_id.replace("mcp:launch:", "mcp-launch-")
        names.append(safe)
        names.append(thread_id)
    matches: list[Path] = []
    for path in sorted(log_dir.iterdir()):
        if path.is_symlink() or not path.is_file():
            continue
        if not path.name.startswith("events."):
            continue
        if not (path.name.endswith(".jsonl") or ".log" in path.name):
            continue
        if thread_id and not any(token in path.name for token in names):
            continue
        matches.append(path)
    return matches


def _parse_logs(paths: list[Path], run_id: str | None) -> dict[str, Any]:
    cursor_calls: list[dict[str, Any]] = []
    seen: set[str] = set()
    last_codex: dict[str, Any] | None = None
    started = None
    completed = None
    cursor_times: list[str] = []
    all_times: list[str] = []
    used_files: list[str] = []
    for path in paths:
        raw = path.read_bytes()
        if len(raw) > MAX_LOG_BYTES:
            raise UsageError(f"{path.name} exceeds {MAX_LOG_BYTES} bytes")
        used_files.append(path.name)
        for line in raw.decode("utf-8", errors="replace").splitlines():
            ts, obj = _event_payload(line)
            if not obj:
                continue
            call = _model_call(obj)
            if call:
                call_run = _run_id(obj)
                if run_id and call_run != run_id:
                    continue
                mid = call.get("modelCallId")
                if isinstance(mid, str):
                    if mid in seen:
                        continue
                    seen.add(mid)
                usage = call.get("usage") or {}
                cursor_calls.append(
                    {
                        "ts": ts,
                        "input": _as_int(usage.get("inputTokens")) or 0,
                        "output": _as_int(usage.get("outputTokens")) or 0,
                        "cache_read": _as_int(usage.get("cacheReadTokens")) or 0,
                        "reasoning": _as_int(usage.get("reasoningTokens")) or 0,
                    }
                )
                if ts:
                    cursor_times.append(ts)
                    all_times.append(ts)
                continue
            _codex_thread, total = _token_usage(obj)
            if total:
                last_codex = total
                if ts:
                    all_times.append(ts)
    result: dict[str, Any] = {
        "provider": "unknown",
        "calls": None,
        "uncached_input_tokens": None,
        "cached_input_tokens": None,
        "output_tokens": None,
        "reasoning_tokens": None,
        "codex_total_tokens": None,
        "codex_input_tokens": None,
        "started_at": min(all_times) if all_times else None,
        "completed_at": max(all_times) if all_times else None,
        "log_files": used_files,
    }
    if cursor_calls:
        cached = sum(item["cache_read"] for item in cursor_calls)
        inputs = sum(item["input"] for item in cursor_calls)
        result.update(
            provider="cursor",
            calls=len(cursor_calls),
            cached_input_tokens=cached,
            uncached_input_tokens=max(0, inputs - cached),
            output_tokens=sum(item["output"] for item in cursor_calls),
            reasoning_tokens=sum(item["reasoning"] for item in cursor_calls),
            started_at=min(cursor_times) if cursor_times else None,
            completed_at=max(cursor_times) if cursor_times else None,
        )
    # A T3 thread can contain later Cursor work and earlier Codex sessions.
    # Cursor call reconstruction wins; Codex totals apply only when no Cursor calls matched.
    if last_codex and not cursor_calls:
        cached = _as_int(last_codex.get("cachedInputTokens"))
        inputs = _as_int(last_codex.get("inputTokens"))
        result.update(
            provider="codex",
            cached_input_tokens=cached,
            uncached_input_tokens=max(0, inputs - cached) if inputs is not None and cached is not None else None,
            output_tokens=_as_int(last_codex.get("outputTokens")),
            reasoning_tokens=_as_int(last_codex.get("reasoningOutputTokens")),
            codex_total_tokens=_as_int(last_codex.get("totalTokens")),
            codex_input_tokens=inputs,
        )
    return result


def _summary_buckets(summary: dict[str, Any], day: str | None) -> tuple[list[dict[str, Any]], float | None, str | None]:
    buckets_in = summary.get("buckets")
    if not isinstance(buckets_in, list):
        return [], None, day
    chosen_day = day or summary.get("untilDay")
    out = []
    cost = 0.0
    saw_cost = False
    for bucket in buckets_in:
        if not isinstance(bucket, dict):
            continue
        if chosen_day and bucket.get("day") != chosen_day:
            continue
        totals = bucket.get("totals") if isinstance(bucket.get("totals"), dict) else {}
        cost_usd = _as_number(bucket.get("costUsd"))
        if cost_usd is not None:
            cost += cost_usd
            saw_cost = True
        out.append(
            {
                "day": str(bucket.get("day") or chosen_day or "unknown"),
                "provider": str(bucket.get("provider") or "unknown"),
                "model": str(bucket.get("model") or "unknown"),
                "cost_usd": cost_usd,
                "cost_source": bucket.get("costSource") if isinstance(bucket.get("costSource"), str) else None,
                "uncached_input_tokens": _as_int(totals.get("uncachedInputTokens")),
                "cached_input_tokens": _as_int(totals.get("cachedInputTokens")),
                "output_tokens": _as_int(totals.get("outputTokens")),
                "reasoning_tokens": _as_int(totals.get("reasoningTokens")),
                "sessions": _as_int(bucket.get("sessions")),
            }
        )
    return out, (round(cost, 4) if saw_cost else None), chosen_day if isinstance(chosen_day, str) else None


def build_snapshot(
    t3_home: Path,
    *,
    day: str | None = None,
    thread_id: str | None = None,
    run_id: str | None = None,
    summary_name: str = DEFAULT_SUMMARY,
    scan_name: str = DEFAULT_SCAN,
) -> dict[str, Any]:
    home = t3_home.expanduser()
    if not home.is_dir() or home.is_symlink():
        raise UsageError("t3 home must be a directory")
    userdata = home / "userdata"
    unavailable: list[str] = []
    summary_path = userdata / summary_name
    scan_path = userdata / scan_name
    log_dir = userdata / "logs" / "provider"
    summary_rel = f"userdata/{summary_name}" if summary_path.is_file() else None
    scan_rel = f"userdata/{scan_name}" if scan_path.is_file() else None
    log_rel = "userdata/logs/provider" if log_dir.is_dir() else None

    summary_block = {
        "present": False,
        "read_at": None,
        "time_zone": None,
        "since_day": None,
        "until_day": None,
        "day": day,
        "day_cost_usd": None,
        "buckets": [],
    }
    if summary_rel:
        raw = _read_json(summary_path)
        entries = raw.get("entries") if isinstance(raw, dict) else None
        summary = None
        if isinstance(entries, list) and entries and isinstance(entries[0], dict):
            summary = entries[0].get("summary")
        if isinstance(summary, dict):
            buckets, day_cost, chosen = _summary_buckets(summary, day)
            summary_block.update(
                present=True,
                read_at=summary.get("readAt") if isinstance(summary.get("readAt"), str) else None,
                time_zone=summary.get("timeZone") if isinstance(summary.get("timeZone"), str) else None,
                since_day=summary.get("sinceDay") if isinstance(summary.get("sinceDay"), str) else None,
                until_day=summary.get("untilDay") if isinstance(summary.get("untilDay"), str) else None,
                day=chosen,
                day_cost_usd=day_cost,
                buckets=buckets,
            )
        else:
            unavailable.append("summary_shape")
    else:
        unavailable.append("summary_cache")

    if not scan_rel:
        unavailable.append("scan_cache")
    elif scan_path.is_file():
        _read_json(scan_path)

    thread_block = None
    if thread_id:
        paths = _log_paths(log_dir, thread_id) if log_rel else []
        parsed = _parse_logs(paths, run_id) if paths else {
            "provider": "unknown",
            "calls": None,
            "uncached_input_tokens": None,
            "cached_input_tokens": None,
            "output_tokens": None,
            "reasoning_tokens": None,
            "codex_total_tokens": None,
            "codex_input_tokens": None,
            "started_at": None,
            "completed_at": None,
            "log_files": [],
        }
        if not paths:
            unavailable.append("thread_logs")
        thread_block = {
            "thread_id": thread_id,
            "run_id": run_id,
            **parsed,
        }
    elif not log_rel:
        unavailable.append("log_dir")

    snapshot = {
        "kind": "t3-usage-snapshot",
        "schema_version": 1,
        "invented": False,
        "cost_is_estimate": True,
        "authority": {"may_grant_approval": False, "may_auto_apply": False},
        "source": {
            "t3_home": str(home),
            "summary_cache": summary_rel,
            "scan_cache": scan_rel,
            "log_dir": log_rel,
            "account_cache_read": False,
        },
        "summary": summary_block,
        "thread": thread_block,
        "unavailable": unavailable,
    }
    validate_document(snapshot, "t3-usage-snapshot.schema.json")
    return snapshot
