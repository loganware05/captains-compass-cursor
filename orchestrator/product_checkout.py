"""Physical product roots for control-side commands."""

import os
from pathlib import Path
import stat
import subprocess


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def git(root, *args, data=None):
    env = {
        k: v
        for k, v in os.environ.items()
        if not k.startswith("GIT_") and k != "COMPASS_CAPTAIN_APPROVE"
    }
    result = subprocess.run(
        ["git", "--no-pager", "-C", root, *args],
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        input=data if data is not None else b"",
    )
    require(result.returncode == 0, f"git {args[0]} failed")
    return result.stdout


def regular(path):
    info = path.lstat()
    require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1, "unsafe file")


def checkout(path):
    root = Path(path).absolute()
    for part in (*reversed(root.parents), root):
        require(stat.S_ISDIR(part.lstat().st_mode), "unsafe checkout path")
    root = root.resolve(strict=True)
    top = os.fsdecode(git(root, "rev-parse", "--show-toplevel")).removesuffix("\n")
    require(root.samefile(top), "expected Git checkout root")
    return root
