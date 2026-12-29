"""Pinned release archive digests, never executable digests."""

import hashlib
import hmac
import os
import stat
from pathlib import Path
from types import MappingProxyType

from . import locked_deskdive_fields

REPOSITORY = "lymvista/DeskDive"
VERSION = "v0.5.2"
DEFAULT_TARGET = "aarch64-apple-darwin"
TARGETS = MappingProxyType(
    {
        DEFAULT_TARGET: "39b7b4b2f4fc6ee54da388e56c8c6b6402d407b6d9d515e7a324ca4485aea660",
        "x86_64-apple-darwin": "da8342d9b557eac54a4fb33fe9269ab3785e5fabfff35c1ecfdcd38ab3b09b1c",
        "aarch64-unknown-linux-gnu": "77a6618c8ab9582ea781f0b810acf1bae6b96976a5f5be42e274575368e75295",
        "x86_64-unknown-linux-gnu": "7d0dbf0ce487d5c3bfec9e60d16b667a182611da053cceac690e192612a143ab",
        "x86_64-pc-windows-msvc": "87f4403df4c82e10c890abe1c32ebd64fa3e3fb4b57b97002eb52a923bbed8b1",
    }
)


def _open_regular(path):
    """Walk from an anchored directory descriptor without following links."""
    path = Path(path)
    if not path.name or ".." in path.parts or not hasattr(os, "O_NOFOLLOW"):
        raise ValueError("unsafe path or unsupported platform")
    flags = os.O_RDONLY | os.O_NOFOLLOW
    directory = os.open(path.anchor or ".", flags | os.O_DIRECTORY)
    try:
        for part in path.parent.parts:
            if part == path.anchor:
                continue
            child = os.open(part, flags | os.O_DIRECTORY, dir_fd=directory)
            os.close(directory)
            directory = child
        if not stat.S_ISREG(os.lstat(path.name, dir_fd=directory).st_mode):
            raise ValueError("regular file required")
        fd = os.open(path.name, flags | os.O_NONBLOCK, dir_fd=directory)
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            os.close(fd)
            raise ValueError("regular file required")
        return os.fdopen(fd, "rb")
    finally:
        os.close(directory)


def verify_artifact_sha256(artifact_path, *, target=DEFAULT_TARGET):
    if target not in TARGETS:
        raise ValueError("unknown release target")
    digest = hashlib.sha256()
    try:
        with _open_regular(artifact_path) as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
    except (OSError, ValueError):
        raise ValueError("unsafe or unreadable archive") from None
    actual = digest.hexdigest()
    expected = TARGETS[target]
    return dict(
        verified=hmac.compare_digest(actual, expected),
        target=target,
        version=VERSION,
        expected_sha256=expected,
        actual_sha256=actual,
        **locked_deskdive_fields()
    )
