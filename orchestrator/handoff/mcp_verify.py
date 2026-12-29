"""Static inspection only. Findings contain no host-supplied text."""

import ipaddress
import json
import re
import tomllib
from urllib.parse import urlsplit

from .packet import _read, _unique, locked_handoff_fields

HOSTS = ("cursor", "codex", "antigravity")
_PLACEHOLDER = re.compile(r"(?:Bearer )?\$\{(?:env:)?[A-Za-z_][A-Za-z0-9_]*\}", re.I)


def _local(url):
    parsed = urlsplit(url)
    if parsed.scheme not in ("http", "https", "sse") or parsed.username is not None:
        return False
    if parsed.hostname == "localhost":
        return True
    try:
        return ipaddress.ip_address(parsed.hostname or "").is_loopback
    except ValueError:
        return False


def verify_mcp_config(config_path, *, host="cursor"):
    findings = []
    memory = desk = False

    def flag(code, severity="error"):
        findings.append(dict(code=code, severity=severity))

    try:
        if host not in HOSTS:
            raise ValueError
        raw = _read(config_path)
        if host == "codex":
            servers = tomllib.loads(raw)["mcp_servers"]
        else:
            servers = json.loads(raw, object_pairs_hook=_unique)["mcpServers"]
        if not isinstance(servers, dict):
            raise ValueError
        for name, entry in servers.items():
            if not isinstance(entry, dict):
                raise ValueError
            command, args = entry.get("command", ""), entry.get("args", [])
            if (
                not isinstance(command, str)
                or not isinstance(args, list)
                or not all(isinstance(a, str) for a in args)
            ):
                raise ValueError
            endpoints = ("url", "serverUrl", "server_url", "sseUrl")
            if not command.strip() and not any(key in entry for key in endpoints):
                flag("missing_transport")
            exe = re.split(r"[/\\]", command)[-1]
            enabled = (
                entry.get("enabled", True) is True
                and entry.get("disabled", False) is False
            )
            if enabled and exe == "northstar" and args[:2] == ["memory-mcp", "serve"]:
                memory = True
            if enabled and exe == "deskdive" and args[:1] == ["mcp"]:
                desk = True
            elif "deskdive" in name.lower():
                flag("unexpected_deskdive", "warning")
            line = " ".join([command, *args])
            if re.search(r"--review-policy(?:\s+|=)[\"']?unattended\b", line, re.I):
                flag("unattended")
            if re.search(
                r"\b(?:(?:ba|z|da|k)?sh(?:\.exe)?\s+-\w*c\w*\b|cmd(?:\.exe)?(?:\s+/[ds])*\s+/c\b|curl\b.*\|)",
                line,
                re.I,
            ):
                flag("shell_wrapper")
            for key in endpoints:
                if key in entry and (
                    not isinstance(entry[key], str) or not _local(entry[key])
                ):
                    flag("remote_url")
            for url in re.findall(r"(?:https?|sse)://[^\s\"']+", line, re.I):
                if not _local(url):
                    flag("remote_url")
            for key in ("env", "headers", "http_headers"):
                values = entry.get(key, {})
                if not isinstance(values, dict):
                    raise ValueError
                for field, value in values.items():
                    if not isinstance(value, str):
                        raise ValueError
                    if (
                        re.search("key|token|secret|password|auth|cookie", field, re.I)
                        and value
                        and not _PLACEHOLDER.fullmatch(value)
                    ):
                        flag("plaintext_secret")
    except (OSError, KeyError, TypeError, ValueError, RecursionError):
        flag("invalid_config")
    if not memory:
        flag("missing_memory_mcp")
    return dict(
        valid=not any(f["severity"] == "error" for f in findings),
        host=host if host in HOSTS else None,
        has_memory_mcp=memory,
        has_deskdive=desk,
        findings=findings,
        **locked_handoff_fields()
    )
