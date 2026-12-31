"""Control-side provisioning only. Never import or execute a product's kit."""

import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile

CONTROL = Path(__file__).resolve().parents[1]
SOURCE = CONTROL / "examples/cooperative-guidance"
# Oldest first. Preserve reviewed pins when appending a new release.
RELEASES = json.loads((CONTROL / "scripts/cooperative-kit.json").read_bytes())
CURRENT = RELEASES[-1]
MANIFEST = "manifest.json"
COMMANDS = {
    ("install", "--with-cooperative"): "combined",
    ("install", "--cooperative-only"): "add",
    ("doctor", "--cooperative"): "inspect",
    ("uninstall", "--yes", "--cooperative-only"): "remove",
}


class Refusal(Exception):
    pass


def require(condition, message="changed or unsafe kit"):
    if not condition:
        raise Refusal(message)


def directory(path):
    require(stat.S_ISDIR(path.lstat().st_mode), "changed or unsafe directory")


def regular(path):
    info = path.lstat()
    require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1)


def read(path, limit=1024 * 1024):
    regular(path)
    with os.fdopen(
        os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb"
    ) as f:
        info = os.fstat(f.fileno())
        require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1)
        data = f.read(limit + 1)
    require(len(data) <= limit)
    return data


def git(root, flag):
    return Path(
        subprocess.check_output(
            ["git", "-C", root, "rev-parse", flag], stderr=subprocess.DEVNULL, text=True
        ).removesuffix("\n")
    )


def product(target):
    require(target and not target.startswith("-"), "expected an explicit product root")
    root = Path(target).absolute()
    # The base shell installer captures pwd via command substitution.
    require("\n" not in str(root), "unsupported newline in product path")
    for part in (*reversed(root.parents), root):
        directory(part)
    root = root.resolve(strict=True)
    require(git(root, "--show-toplevel").samefile(root), "expected Git checkout root")
    common = root / git(root, "--git-common-dir")
    require(
        not common.samefile(CONTROL / git(CONTROL, "--git-common-dir")),
        "refusing control checkout or linked worktree",
    )
    return root


def manifest(release):
    return (json.dumps(release, sort_keys=True, indent=2) + "\n").encode()


def verified_files(path, release):
    result = {}
    for name, digest in release["files"].items():
        require(Path(name).name == name and name not in ("", ".", "..", MANIFEST))
        data = read(path / name)
        require(hashlib.sha256(data).hexdigest() == digest, "changed kit contents")
        result[name] = data
    return result


def inspect(kit):
    if not os.path.lexists(kit):
        return None
    directory(kit)
    names = set(os.listdir(kit))
    require(MANIFEST in names, "changed or unrecognized kit")
    raw = read(kit / MANIFEST, 16384)
    for release in RELEASES:
        if raw == manifest(release):
            require(names == set(release["files"]) | {MANIFEST})
            verified_files(kit, release)
            return release
    try:
        candidate = json.loads(raw)
    except (ValueError, RecursionError):
        raise Refusal("changed manifest") from None
    if isinstance(candidate, dict) and not any(
        (candidate.get("format"), candidate.get("revision"))
        == (r["format"], r["revision"])
        for r in RELEASES
    ):
        raise Refusal("unsupported kit format or revision")
    raise Refusal("changed manifest")


def preflight_base(root):
    # Only the combined command calls the existing base installer. Check
    # destinations it may traverse, including broken links and special files.
    if os.path.lexists(root / ".agent"):
        directory(root / ".agent")
    for name in (
        "AGENTS.md PROJECT_CONTEXT.md IMPLEMENTATION_PLAN.md INTENT_PACK.md "
        "DECISIONS.md PROGRESS.md TESTING.md CHANGELOG.md CLAUDE.md "
        ".cursorignore .gitignore .agent/COMPASS_VERSION"
    ).split():
        if os.path.lexists(root / name):
            regular(root / name)
    for name in (".cursor", ".agent", "docs"):
        path = root / name
        if os.path.lexists(path):
            directory(path)
            check_tree(path, root / ".agent/cooperative")


def check_tree(path, excluded):
    for child in path.iterdir():
        if child == excluded:
            continue
        if stat.S_ISDIR(child.lstat().st_mode):
            check_tree(child, excluded)
        else:
            regular(child)


def discard(path, release):
    # Never recursively delete a directory supplied by a checkout.
    require(inspect(path) == release)
    for name in (*release["files"], MANIFEST):
        (path / name).unlink()
    path.rmdir()


def publish(kit, previous, files):
    # Keep the backup and staged copy on the destination filesystem.
    directory(kit.parent.parent)
    directory(kit.parent)
    transaction = Path(tempfile.mkdtemp(prefix=".northstar-", dir=kit.parent))
    new, old = transaction / "new", transaction / "old"
    try:
        if files is not None:
            new.mkdir()
            for name, data in files.items():
                with (new / name).open("xb") as f:
                    f.write(data)
            require(inspect(new) == CURRENT)
        require(inspect(kit) == previous)
        if previous:
            kit.rename(old)
        try:
            if files is not None:
                require(not os.path.lexists(kit))
                new.rename(kit)
        except BaseException:
            if previous and not os.path.lexists(kit):
                old.rename(kit)
            raise
        if previous:
            discard(old, previous)
    finally:
        if os.path.lexists(new):
            directory(new)
            for name, data in files.items():
                dest = new / name
                if os.path.lexists(dest) and read(dest) == data:
                    dest.unlink()
            new.rmdir()
        transaction.rmdir()


def run(root, action):
    agent = root / ".agent"
    parent = agent / "cooperative"
    kit = parent / "kit"
    for path in (agent, parent):
        if os.path.lexists(path):
            directory(path)
    if parent.exists():
        require(
            not any(p.name.startswith(".northstar-") for p in parent.iterdir()),
            "changed state, review interrupted .northstar- transaction",
        )
    previous = inspect(kit)
    if action == "inspect":
        status = (
            "absent"
            if previous is None
            else "current" if previous == CURRENT else "outdated"
        )
        print("Cooperative kit", status)
        return int(previous != CURRENT)
    if action == "remove":
        if previous:
            publish(kit, previous, None)
        print("Cooperative kit absent. Product workflows preserved.")
        return 0

    directory(SOURCE.parent)
    directory(SOURCE)
    files = verified_files(SOURCE, CURRENT)
    files[MANIFEST] = manifest(CURRENT)
    if action == "add":
        marker = agent / "COMPASS_VERSION"
        require(
            os.path.lexists(marker)
            and re.fullmatch(rb"\d+\.\d+\.\d+\n?", read(marker, 128)),
            "expected NorthStar installation",
        )
    else:
        preflight_base(root)
        subprocess.run([CONTROL / "scripts/install.sh", root], cwd=CONTROL, check=True)
    try:
        if previous != CURRENT:
            directory(agent)
            parent.mkdir(exist_ok=True)
            directory(parent)
            publish(kit, previous, files)
    except (OSError, Refusal):
        if action == "combined":
            print(
                "Base installed. Optional publication failed, inspect with doctor.sh --cooperative.",
                file=sys.stderr,
            )
        raise
    print(
        "Cooperative kit current. See .agent/cooperative/kit/README.md and verify with doctor.sh --cooperative PRODUCT."
    )
    return 0


def main(args):
    action = COMMANDS.get(tuple(args[:-1]))
    require(action is not None, "invalid cooperative arguments, see --help")
    require(sys.version_info >= (3, 10), "Python 3.10+ required")
    for key in list(os.environ):
        if key.startswith("GIT_") or key in ("CDPATH", "BASH_ENV", "ENV"):
            del os.environ[key]
    root = product(args[-1])
    fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        mode = fcntl.LOCK_SH if action == "inspect" else fcntl.LOCK_EX
        fcntl.flock(fd, mode | fcntl.LOCK_NB)
        return run(root, action)
    finally:
        os.close(fd)


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Refusal as exc:
        sys.exit(f"Cooperative kit refused: {exc}")
    except BlockingIOError:
        sys.exit("Cooperative kit busy")
    except (OSError, subprocess.CalledProcessError, RecursionError, UnicodeError):
        sys.exit(
            "Cooperative kit check or operation failed. Verify Git roots, paths and permissions."
        )
