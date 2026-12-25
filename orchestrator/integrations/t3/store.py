"""Persist T3 execution runs under .agent/executions/t3/ (atomic, symlink-safe)."""

from __future__ import annotations

import json
import os
import re
import tempfile
from pathlib import Path
from typing import Any

from orchestrator.schemas.validate import ValidationError, validate_document

_SAFE_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,160}$")


class T3StoreError(ValueError):
    """Raised when T3 execution store IO fails."""


def executions_root(repo_root: Path) -> Path:
    return Path(repo_root) / ".agent" / "executions" / "t3"


def _checked_dir(repo_root: Path) -> Path:
    cur = Path(repo_root)
    for part in (".agent", "executions", "t3"):
        cur = cur / part
        if cur.is_symlink():
            raise T3StoreError(f"unsafe execution store path (symlink): {cur}")
    return cur


def _checked_run_path(repo_root: Path, exec_id: str) -> Path:
    assert_safe_id(exec_id)
    path = _checked_dir(repo_root) / f"{exec_id}.json"
    if path.is_symlink():
        raise T3StoreError(f"unsafe execution record path (symlink): {path}")
    return path


def ensure_layout(repo_root: Path) -> None:
    root = _checked_dir(repo_root)
    root.mkdir(parents=True, exist_ok=True)


def assert_safe_id(value: str, label: str = "execution_id") -> None:
    if not value or not _SAFE_ID.match(value):
        raise T3StoreError(f"unsafe {label}: {value!r}")


def write_execution(repo_root: Path, doc: dict[str, Any]) -> Path:
    validate_document(doc, "t3-execution-run.schema.json")
    exec_id = str(doc["execution_id"])
    path = _checked_run_path(repo_root, exec_id)
    ensure_layout(repo_root)
    payload = json.dumps(doc, indent=2, sort_keys=True) + "\n"
    fd, tmp_name = tempfile.mkstemp(
        prefix=f".{path.name}.",
        suffix=".tmp",
        dir=str(path.parent),
    )
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_path, path)
    except Exception:
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise
    return path


def load_execution(repo_root: Path, execution_id: str) -> dict[str, Any]:
    path = _checked_run_path(repo_root, execution_id)
    if not path.is_file():
        raise T3StoreError(f"execution not found: {execution_id}")
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise T3StoreError(str(exc)) from exc
    validate_document(doc, "t3-execution-run.schema.json")
    return doc


def scan_executions(repo_root: Path) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    """Read-only scan returning (valid_runs, errors). Never creates directories."""
    try:
        root = _checked_dir(repo_root)
    except T3StoreError:
        return [], [{"file": ".agent/executions/t3", "reason": "symlink_refused"}]
    if not root.is_dir():
        return [], []
    valid: list[dict[str, Any]] = []
    errors: list[dict[str, str]] = []
    for path in sorted(root.iterdir()):
        if not path.name.endswith(".json"):
            continue
        if path.is_symlink():
            errors.append({"file": path.name, "reason": "symlink_refused"})
            continue
        if not path.is_file():
            errors.append({"file": path.name, "reason": "not_a_file"})
            continue
        try:
            doc = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            errors.append({"file": path.name, "reason": "invalid_json"})
            continue
        except OSError:
            errors.append({"file": path.name, "reason": "unreadable"})
            continue
        if not isinstance(doc, dict):
            errors.append({"file": path.name, "reason": "schema_invalid"})
            continue
        try:
            validate_document(doc, "t3-execution-run.schema.json")
        except ValidationError:
            errors.append({"file": path.name, "reason": "schema_invalid"})
            continue
        valid.append(doc)
    return valid, errors


def list_executions(repo_root: Path) -> list[dict[str, Any]]:
    valid, _ = scan_executions(repo_root)
    return valid
