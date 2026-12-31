"""Offline cooperative conformance checker. No application discovery or launch."""

import json
import os
import re
import stat
import sys
from pathlib import Path

VERSION = "cooperative.v2"
ID = re.compile("[a-z][a-z0-9_]{0,31}")
CHALLENGE = re.compile("[0-9a-f]{32}")
FRAME = 512
LIMIT = 256


class Invalid(ValueError):
    pass


def require(condition):
    if not condition:
        raise Invalid()


def read_file(name, limit):
    """Walk relative to open directories, refusing symlinks at every level."""
    require(
        os.name == "posix"
        and hasattr(os, "O_NOFOLLOW")
        and os.open in os.supports_dir_fd
    )
    path = Path(name)
    require(".." not in path.parts and path.name)
    directory = os.O_DIRECTORY | os.O_RDONLY | os.O_NOFOLLOW
    fd = os.open(path.anchor or ".", directory)
    try:
        for part in path.parts[int(path.is_absolute()) : -1]:
            child = os.open(part, directory, dir_fd=fd)
            os.close(fd)
            fd = child
        flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
        # Avoid opening devices or FIFOs even when their names look like JSON.
        info = os.stat(path.name, dir_fd=fd, follow_symlinks=False)
        require(stat.S_ISREG(info.st_mode) and info.st_size <= limit)
        with os.fdopen(os.open(path.name, flags, dir_fd=fd), "rb") as stream:
            actual = os.fstat(stream.fileno())
            require(stat.S_ISREG(actual.st_mode) and os.path.samestat(info, actual))
            data = stream.read(limit + 1)
            require(len(data) <= limit)
            return data
    finally:
        os.close(fd)


def unique(items):
    result = dict(items)
    require(len(result) == len(items))
    return result


def decode(raw):
    value = json.loads(raw.decode("utf-8"), object_pairs_hook=unique)
    require(type(value) is dict)
    return value


def descriptor(value):
    require(
        type(value) is dict
        and set(value) == {"protocol", "app", "workflow", "release", "steps"}
    )
    require(value["protocol"] == VERSION)
    steps = value["steps"]
    require(type(steps) is list and 1 <= len(steps) <= 16)
    for code in [value["app"], value["workflow"], value["release"], *steps]:
        require(type(code) is str and ID.fullmatch(code))
    require(len(set(steps)) == len(steps))
    return value


class Session:
    """Single-use state machine. A rejected transition poisons the session."""

    def __init__(self, definition, challenge):
        descriptor(definition)
        require(type(challenge) is str and CHALLENGE.fullmatch(challenge))
        self.binding = {
            k: definition[k] for k in ("protocol", "app", "workflow", "release")
        }
        self.binding["session"] = challenge
        self.steps = tuple(definition["steps"])
        self.phase = "new"
        self.seq = self.rev = self.completed = self.elapsed = 0

    def apply(self, event, seq, rev, ms, step=None):
        try:
            return self._apply(event, seq, rev, ms, step)
        except Invalid:
            self.phase = "failed"
            raise

    def _apply(self, event, seq, rev, ms, step):
        require(self.phase not in ("closed", "failed"))
        require(all(type(n) is int for n in (seq, rev, ms)))
        require(seq == self.seq < LIMIT and self.elapsed <= ms <= 62000)
        require(type(event) is str)
        if event in ("advance", "invalidate"):
            require(type(step) is str and step in self.steps and rev == self.rev + 1)
        else:
            require(step is None and rev == self.rev)
        if event not in ("cancel", "expire", "close"):
            require(ms < 60000)
        if event in ("cancel", "expire"):
            require(self.phase != "stopping" and (event != "expire" or ms >= 60000))
            self.phase = "stopping"
            prompt = "stop"
        elif event == "close":
            require(self.phase in ("pending", "stopping"))
            require(self.phase != "pending" or ms < 60000)
            prompt = "complete" if self.phase == "pending" else "cancelled"
            self.phase = "closed"
        elif event == "ready":
            require(self.phase == "new" and ms == 0)
            self.phase = "consent"
            prompt = "ask"
        elif event == "confirm":
            require(self.phase == "active" and self.completed == len(self.steps))
            self.phase = "pending"
            prompt = "finish"
        else:
            if event == "start":
                require(self.phase == "consent")
                self.phase = "active"
            else:
                require(self.phase == "active")
                index = self.steps.index(step) if step in self.steps else -1
                if event == "advance":
                    require(index == self.completed)
                    self.completed += 1
                else:
                    require(event == "invalidate" and 0 <= index < self.completed)
                    self.completed = index
            prompt = (
                "review"
                if self.completed == len(self.steps)
                else "do_" + self.steps[self.completed]
            )
        self.seq += 1
        self.rev, self.elapsed = rev, ms
        return prompt


def replay(definition, raw):
    require(raw.endswith(b"\n") and len(raw) <= FRAME * LIMIT * 2)
    lines = raw[:-1].split(b"\n")
    require(0 < len(lines) <= 2 * LIMIT and len(lines) % 2 == 0)
    require(all(0 < len(line) < FRAME and b"\r" not in line for line in lines))
    session = None
    for i in range(0, len(lines), 2):
        request, reply = map(decode, lines[i : i + 2])
        if session is None:
            session = Session(definition, request.get("session"))
        event = request.get("event")
        keys = set(session.binding) | {"seq", "rev", "ms", "event"}
        if event in ("advance", "invalidate"):
            keys.add("step")
        require(set(request) == keys)
        require(all(request[k] == v for k, v in session.binding.items()))
        code = session.apply(
            event, request["seq"], request["rev"], request["ms"], request.get("step")
        )
        expected = dict(
            session.binding, seq=request["seq"], rev=request["rev"], prompt=code
        )
        require(
            type(reply.get("seq")) is int
            and type(reply.get("rev")) is int
            and reply == expected
        )
    require(session.phase == "closed")


def check(path, transcript=None):
    reason = "descriptor"
    try:
        definition = descriptor(decode(read_file(path, 4096)))
        if transcript is not None:
            reason = "transcript"
            replay(definition, read_file(transcript, FRAME * LIMIT * 2))
    except (OSError, ValueError, RecursionError, OverflowError):
        return report(reason)
    return report("compatible")


def report(status):
    return {
        "kind": "cooperative.compatibility",
        "protocol": VERSION,
        "status": status,
        "ok": status == "compatible",
    }


def main(args):
    if len(args) == 1:
        result = check(args[0])
    elif len(args) == 3 and args[1] == "--transcript":
        result = check(args[0], args[2])
    else:
        result = report("usage")
    print(json.dumps(result, sort_keys=True))
    return 0 if result["ok"] else 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
