"""Strict, flat handoff schema. No extension fields or nested objects."""

import hashlib
import json
import os
import re
import secrets
import stat
import unicodedata
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from orchestrator.execution.contract import validate_identifier
from orchestrator.kernel.authority import parse_plan_document, revision_hash, valid_id

IDS = ("from_provider", "from_model", "to_provider", "to_model", "task_class")
LISTS = ("completed_checks", "open_risks", "memory_refs", "attempt_refs")
_SECRET = re.compile(
    r"\bsk-[\w-]+|gh[pousr]_[\w-]+|github_pat_\w+|bearer\s+\S+|"
    r"(?:api[-_ ]?key|token|password|passwd|secret|authorization|cookie|private_key)"
    r"[\"']?\s*[:=]|-----BEGIN .*PRIVATE KEY",
    re.I,
)


def locked_handoff_fields():
    return dict(
        approved_for_execution=False,
        authority_mutation=False,
        auto_substituted_provider=False,
        non_authoritative_reference=True,
    )


@contextmanager
def _parent(path):
    """Pin every directory component, including during atomic replacement."""
    path = Path(path)
    if not path.name or path.name == "..":
        raise ValueError("invalid path")
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    fd = os.open(path.anchor or ".", flags)
    try:
        for part in path.parent.parts[bool(path.anchor) :]:
            child = os.open(part, flags, dir_fd=fd)
            os.close(fd)
            fd = child
        try:
            mode = os.stat(path.name, dir_fd=fd, follow_symlinks=False).st_mode
        except FileNotFoundError:
            pass
        else:
            if not stat.S_ISREG(mode):
                raise ValueError("regular file required")
        yield fd, path.name
    finally:
        os.close(fd)


def _read(path):
    with _parent(path) as (fd, name):
        source = os.open(name, os.O_RDONLY | os.O_NOFOLLOW, dir_fd=fd)
        with os.fdopen(source, encoding="utf-8") as stream:
            return stream.read()


def _unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate keys")
    return result


def _digest(packet):
    body = {k: v for k, v in packet.items() if k != "packet_digest"}
    raw = json.dumps(body, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(raw.encode()).hexdigest()


def _text(value):
    if (
        not isinstance(value, str)
        or not value.strip()
        or _SECRET.search(value)
        or any(unicodedata.category(c) in {"Cc", "Cf", "Cs", "Zl", "Zp"} for c in value)
    ):
        raise ValueError("invalid or sensitive text")
    return value


def _validate(packet):
    locks = locked_handoff_fields()
    fields = {
        "schema_version",
        "created_at",
        "plan_id",
        "plan_revision",
        "objective",
        "next_action",
        "packet_digest",
        *IDS,
        *LISTS,
        *locks,
    }
    if set(packet) != fields or packet["schema_version"] != "1":
        raise ValueError("unexpected schema")
    if any(packet[k] is not v for k, v in locks.items()):
        raise ValueError("authority lock mismatch")
    if not valid_id(_text(packet["plan_id"])):
        raise ValueError("invalid plan id")
    if packet["plan_revision"] is not None:
        validate_identifier("plan_revision", _text(packet["plan_revision"]))
    for key in IDS:
        validate_identifier(key, _text(packet[key]))
    for key in ("objective", "next_action"):
        _text(packet[key])
    if datetime.fromisoformat(_text(packet["created_at"])).tzinfo is None:
        raise ValueError("missing timezone")
    for key in LISTS:
        if not isinstance(packet[key], list):
            raise ValueError("list required")
        for item in packet[key]:
            _text(item)


def build_handoff_packet(
    *,
    plan_id=None,
    plan_revision=None,
    plan=None,
    from_provider,
    from_model,
    to_provider,
    to_model,
    task_class,
    objective,
    next_action,
    completed_checks=(),
    open_risks=(),
    memory_refs=(),
    attempt_refs=()
):
    if plan is not None:
        text = _read(plan)
        parsed, _ = parse_plan_document(text)
        revision = revision_hash(text)
        if plan_id not in (None, parsed) or plan_revision not in (None, revision):
            raise ValueError("plan mismatch")
        plan_id, plan_revision = parsed, revision
    packet = dict(
        schema_version="1",
        created_at=datetime.now(timezone.utc).isoformat(),
        plan_id=plan_id,
        plan_revision=plan_revision,
        from_provider=from_provider,
        from_model=from_model,
        to_provider=to_provider,
        to_model=to_model,
        task_class=task_class,
        objective=objective,
        next_action=next_action,
        packet_digest=None,
        **locked_handoff_fields()
    )
    for key, items in zip(
        LISTS, (completed_checks, open_risks, memory_refs, attempt_refs)
    ):
        if not isinstance(items, (tuple, list)):
            raise ValueError("list required")
        packet[key] = list(items)
    _validate(packet)
    packet["packet_digest"] = _digest(packet)
    return packet


def verify_handoff_packet(packet, *, expected_plan_id=None, expected_revision=None):
    errors = []
    match = False
    plan_id = revision = None
    try:
        if not isinstance(packet, dict):
            raise ValueError
        _validate(packet)
        plan_id, revision = packet["plan_id"], packet["plan_revision"]
        match = packet["packet_digest"] == _digest(packet)
        if not match:
            errors.append("digest mismatch")
        if expected_plan_id is not None and plan_id != expected_plan_id:
            errors.append("plan id mismatch")
        if expected_revision is not None and revision != expected_revision:
            errors.append("revision mismatch")
    except (ValueError, TypeError, OverflowError):
        errors.append("invalid packet schema, content or authority locks")
    return dict(
        valid=not errors,
        errors=errors,
        digest_match=match,
        plan_id=plan_id,
        plan_revision=revision,
        **locked_handoff_fields()
    )


def write_handoff_packet(packet, output_path, *, apply=False):
    if not verify_handoff_packet(packet)["valid"] or type(apply) is not bool:
        raise ValueError("invalid packet or apply flag")
    with _parent(output_path) as (fd, name):
        if apply:
            tmp = ".handoff-" + secrets.token_hex(16)
            out = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600, dir_fd=fd)
            try:
                with os.fdopen(out, "w", encoding="utf-8") as stream:
                    json.dump(packet, stream, sort_keys=True)
                    stream.flush()
                    os.fsync(stream.fileno())
                os.replace(tmp, name, src_dir_fd=fd, dst_dir_fd=fd)
            except BaseException:
                os.unlink(tmp, dir_fd=fd)
                raise
            os.fsync(fd)
    return dict(dry_run=not apply, written=apply, **locked_handoff_fields())
