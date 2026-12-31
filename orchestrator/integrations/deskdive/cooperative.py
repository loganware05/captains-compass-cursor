"""Opt-in cooperative practice. No screen observation or capture fallback."""

import hashlib
import os
from pathlib import Path
import platform
import re
import stat
import subprocess

ROOT = Path.home() / ".local/share/northstar-practice-486"
SANDBOX = '(version 1)(allow default)(deny network-outbound (remote ip "*:*"))'
OUTCOMES = {b"done\n": "confirmed", b"cancelled\n": "cancelled", b"timeout\n": "timeout"}


def _private(path, directory=False):
    info = path.lstat()
    if (
        path.resolve(strict=True) != path
        or info.st_uid != os.getuid()
        or info.st_mode & 0o077
        or not (stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode))
        or (not directory and info.st_nlink != 1)
    ):
        raise ValueError("untrusted practice installation")


def _verify():
    _private(ROOT, True)
    manifest = ROOT / "manifest"
    _private(manifest)
    with manifest.open("rb") as stream:
        raw = stream.read(513)
    if len(raw) > 512 or len(raw.splitlines()) != 2:
        raise ValueError("invalid manifest")
    for name, line in zip(("Supervisor", "Editor"), raw.decode("ascii").splitlines()):
        match = re.fullmatch(name + r" ([a-f0-9]{64}) ([a-f0-9]{40})", line)
        binary = ROOT / name
        _private(binary)
        if not match or hashlib.sha256(binary.read_bytes()).hexdigest() != match[1]:
            raise ValueError("invalid digest")
        rule = f'identifier "local.northstar.practice.{name}" and cdhash H"{match[2]}"'
        subprocess.run(
            ["/usr/bin/codesign", "--verify", "--strict", "-R=" + rule, binary],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            env={}, check=True, timeout=5,
        )


def run(action):
    def report(status):
        return {
            "version": 1,
            "evidence": "cooperative",
            "exercise": "practice",
            "status": status,
            "ok": status in ("ready", "confirmed"),
        }

    if action not in ("status", "guide"):
        raise ValueError("unsupported action")
    if platform.system() != "Darwin" or os.getuid() != os.geteuid():
        return report("unavailable")
    try:
        _verify()
    except (OSError, ValueError, subprocess.SubprocessError, RuntimeError):
        return report("unavailable")
    if action == "status":
        return report("ready")
    try:
        result = subprocess.run(
            ["/usr/bin/sandbox-exec", "-p", SANDBOX, ROOT / "Supervisor"],
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            cwd=ROOT, timeout=68, env={"HOME": str(Path.home()), "PATH": "/usr/bin:/bin"},
        )
    except (OSError, subprocess.SubprocessError):
        return report("failed")
    return report(OUTCOMES.get(result.stdout, "failed") if result.returncode == 0 else "failed")
