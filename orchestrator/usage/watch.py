"""Foreground monitoring. Never advance a provider's observation timestamp."""
from __future__ import annotations

from contextlib import contextmanager
import signal
import time


@contextmanager
def deadline(seconds=5):
    """Bound one local CLI read on POSIX, including a stalled filesystem."""
    def expired(*_):
        raise TimeoutError

    previous = signal.signal(signal.SIGALRM, expired)
    signal.setitimer(signal.ITIMER_REAL, seconds)
    try:
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)


def watch(read, emit, interval=60, sleep=time.sleep):
    previous = None
    delay = interval
    while True:
        try:
            result = read()
            rows = result["windows"]
            state = tuple((r["provider"], r["window"], r["remaining"], r["status"],
                           r["reset_at"], r["source"]) for r in rows)
            state += (result.get("refresh"),)
            failed = any(r["provider"] != "codex" and r["status"] == "unknown" for r in rows)
        except (OSError, ValueError, OverflowError):
            state = "unavailable"
            result = {"checked_at": int(time.time()), "error": "quota refresh failed"}
            failed = True
        if state != previous:
            emit(result)
            previous = state
        if not failed:
            delay = interval
        sleep(delay)
        if failed:
            delay = min(delay * 2, interval * 5)
