"""Generate host fragments and run explicitly requested local diagnostics."""

import json
import math
import os
import re
import shutil
import subprocess

from . import locked_deskdive_fields
from .manifest import _open_regular

HOSTS = ("cursor", "codex", "antigravity")


def _checked_path(value):
    path = os.fspath(value)
    if not re.fullmatch(r"/[a-zA-Z0-9_./+-]+", path):
        raise ValueError("expected an absolute local path")
    try:
        with _open_regular(path):
            pass
    except (OSError, ValueError):
        raise ValueError("unsafe or missing local file") from None
    return path


def generate_mcp_config(host, *, binary_path="deskdive", config_path=None):
    if host not in HOSTS:
        raise ValueError("unsupported MCP host")
    command = "deskdive" if binary_path == "deskdive" else _checked_path(binary_path)
    args = ["mcp"]
    if config_path is not None:
        args.extend(["--config", _checked_path(config_path)])
    key = "mcp_servers" if host == "codex" else "mcpServers"
    return {key: {"deskdive": dict(command=command, args=args)}}


def _healthy(output):
    if not output or len(output) > 65536:
        return False
    report = json.loads(output)
    return (
        isinstance(report, dict)
        and report.get("status") == "ok"
        and isinstance(report.get("checks"), list)
        and bool(report["checks"])
        and all(
            isinstance(item, dict) and item.get("ok") is True
            for item in report["checks"]
        )
    )


def run_preflight(binary_path, *, runner=None, timeout_seconds=15.0):
    if not math.isfinite(timeout_seconds) or timeout_seconds <= 0:
        raise ValueError("invalid timeout")
    if runner is None and os.environ.get("CI"):
        raise ValueError("live diagnostics disabled in CI")
    if binary_path == "deskdive":
        command = (
            "deskdive"
            if runner is not None
            else _checked_path(shutil.which("deskdive") or "")
        )
    else:
        command = _checked_path(binary_path)
    execute = subprocess.run if runner is None else runner
    checks = []
    for args in (["self-check"], ["doctor", "--json"]):
        # Never forward process output, exception details, paths or environment.
        try:
            result = execute(
                [command, *args],
                timeout=timeout_seconds,
                check=False,
                stdout=subprocess.PIPE if args[0] == "doctor" else subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                stdin=subprocess.DEVNULL,
                shell=False,
            )
            passed = result.returncode == 0 and (
                args[0] != "doctor" or _healthy(result.stdout)
            )
            status = "passed" if passed else "failed"
        except (TimeoutError, subprocess.TimeoutExpired):
            status = "timeout"
        except (
            OSError,
            subprocess.SubprocessError,
            ValueError,
            RecursionError,
            TypeError,
        ):
            status = "failed"
        checks.append(dict(check=args[0], status=status))
        if status != "passed":
            break
    return dict(
        ok=checks[-1]["status"] == "passed", checks=checks, **locked_deskdive_fields()
    )
