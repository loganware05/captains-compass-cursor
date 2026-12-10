"""Capture or check the source .agent tree from the checkout root."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
import sys


def inventory(root: Path) -> dict:
    entries = {}
    pending = [root]
    while pending:
        path = pending.pop()
        info = path.lstat()
        entry = {"mode": info.st_mode, "mtime_ns": info.st_mtime_ns}
        if stat.S_ISDIR(info.st_mode):
            pending.extend(path.iterdir())
        elif stat.S_ISLNK(info.st_mode):
            entry["target"] = os.readlink(path)
        elif stat.S_ISREG(info.st_mode):
            digest = hashlib.sha256()
            with path.open("rb") as stream:
                for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                    digest.update(chunk)
            entry["sha256"] = digest.hexdigest()
        entries[path.as_posix()] = entry
    return entries


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("capture", "check"))
    parser.add_argument("baseline", type=Path)
    args = parser.parse_args()
    if args.baseline.resolve().is_relative_to(Path.cwd()):
        parser.error("place the baseline outside the checkout")

    current = inventory(Path(".agent"))
    if args.action == "capture":
        with args.baseline.open("x", encoding="utf-8") as stream:
            json.dump(current, stream, sort_keys=True)
        return 0

    with args.baseline.open(encoding="utf-8") as stream:
        baseline = json.load(stream)
    changed = False
    for path in sorted(baseline.keys() | current.keys()):
        if path not in current:
            change = "removed"
        elif path not in baseline:
            change = "added"
        else:
            before, after = baseline[path], current[path]
            fields = sorted(k for k in before.keys() | after.keys() if before.get(k) != after.get(k))
            if not fields:
                continue
            change = "modified (" + ", ".join(fields) + ")"
        print(f"{change}: {json.dumps(path)}", file=sys.stderr)
        changed = True
    if not changed:
        print(f"Inventory matched for {len(current)} entries.")
    return int(changed)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError) as error:
        sys.exit(f"Inventory check failed: {error}")
