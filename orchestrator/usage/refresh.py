"""Refresh due T3 observations without elevating stale snapshots to fresh."""
from __future__ import annotations

import fcntl
import os
from pathlib import Path
import stat
import subprocess
import sys
import time

from .quota import report

REFRESH_PROVIDERS = ("cursor", "antigravity")
CLIENT = Path(__file__).resolve().parents[2] / "scripts/t3-limits-client.py"


def send(providers):
    try:
        action = subprocess.run([sys.executable, "-IB", str(CLIENT), *providers],
                                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                timeout=13, text=True)
    except subprocess.TimeoutExpired:
        return dict.fromkeys(providers, "timeout")
    default = {3: "missing_dependency", 4: "permission_denied", 5: "timeout"}
    outcomes = dict.fromkeys(providers, default.get(action.returncode, "unavailable"))
    for line in action.stdout.splitlines():
        parts = line.split()
        if len(parts) == 2 and parts[0] in outcomes and parts[1] in ("accepted", "refused"):
            outcomes[parts[0]] = parts[1]
    return outcomes


def stamps(rows):
    return {r["provider"]: r["observed_at"] for r in rows if r["provider"] in REFRESH_PROVIDERS
            and r["source"] == "t3-status"}


def refresh(home, rows, *, request=send, clock=time.time, sleep=time.sleep, cache=None):
    if home != Path.home() / ".t3" and cache is None:
        return {}
    before = stamps(rows)
    due = [p for p in REFRESH_PROVIDERS if p not in before or clock() - before[p] >= 240
           or any(r["provider"] == p and r["status"] == "expired" for r in rows)]
    if not due:
        return {}
    root = cache or Path.home() / ".cache/northstar/limits"
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    info = root.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
        return dict.fromkeys(due, "unsafe_lock")
    fd = os.open(root / "refresh", os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600)
    with os.fdopen(fd, "r+") as lock:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_nlink != 1:
            return dict.fromkeys(due, "unsafe_lock")
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return dict.fromkeys(due, "in_progress")
        # Only store retry times and failure counts, never observations or credentials.
        retry = {}
        for line in lock.read(512).splitlines():
            parts = line.split()
            if len(parts) == 3 and parts[0] in REFRESH_PROVIDERS and all(x.isdecimal() for x in parts[1:]):
                retry[parts[0]] = tuple(map(int, parts[1:]))
        outcome = {p: "backoff" for p in due if retry.get(p, (0, 0))[0] > clock()}
        targets = [p for p in due if p not in outcome]
        if not targets:
            return outcome
        outcome.update(request(targets))
        pending = {p for p in targets if outcome[p] == "accepted"}
        for attempt in range(25):
            if not pending:
                break
            if attempt:
                sleep(0.25)
            now = int(clock())
            after = report(home, now)
            observed = stamps(after)
            for p in list(pending):
                if (observed.get(p, 0) > before.get(p, 0)
                        and all(r["status"] == "fresh" for r in after if r["provider"] == p)):
                    outcome[p] = "updated"
                    pending.remove(p)
        for p in targets:
            if p in pending:
                outcome[p] = "unchanged"
            failures = 0 if outcome[p] == "updated" else min(4, retry.get(p, (0, 0))[1]+1)
            retry[p] = (int(clock()) + min(300, 30 * 2**failures), failures)
        lock.seek(0)
        lock.truncate()
        for p, (until, failures) in retry.items():
            lock.write(f"{p} {until} {failures}\n")
        return outcome
