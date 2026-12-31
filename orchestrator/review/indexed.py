"""Ephemeral CLI boundary checks against a pinned Git tree."""

from pathlib import Path
from tempfile import TemporaryDirectory

from orchestrator.context.inodes import (
    build_store,
    DEFAULT_EXCLUDE_DIRS,
    INDEXED_SUFFIXES,
)
from orchestrator.product_checkout import git, require
from orchestrator.review.boundary import emit_boundary_candidates


def commit(root, ref):
    return (
        git(root, "rev-parse", "--verify", "--end-of-options", ref + "^{commit}")
        .decode()
        .strip()
    )


def snapshot(root, revision, target):
    # Read blobs directly. Never check out hooks, follow links or use product filters.
    target.mkdir()
    blobs = []
    for entry in git(root, "ls-tree", "-rz", revision).split(b"\0"):
        if not entry:
            continue
        meta, raw = entry.split(b"\t", 1)
        mode, kind, oid = meta.split()
        rel = Path(raw.decode())
        if (
            rel.suffix.lower() not in INDEXED_SUFFIXES
            or DEFAULT_EXCLUDE_DIRS.intersection(rel.parts)
        ):
            continue
        require(
            not rel.is_absolute()
            and ".." not in rel.parts
            and mode in (b"100644", b"100755"),
            "unsupported source path or mode",
        )
        blobs.append((oid, target / rel))
    # Bound process count without buffering an entire product in memory.
    for start in range(0, len(blobs), 32):
        batch = blobs[start : start + 32]
        payload = git(
            root, "cat-file", "--batch", data=b"".join(oid + b"\n" for oid, _ in batch)
        )
        offset = 0
        for oid, path in batch:
            end = payload.index(b"\n", offset)
            actual, kind, size = payload[offset:end].split()
            require(actual == oid and kind == b"blob", "unexpected Git object")
            offset = end + 1
            stop = offset + int(size)
            require(payload[stop : stop + 1] == b"\n", "incomplete Git object")
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as out:
                out.write(payload[offset:stop])
            offset = stop + 1


def indexed_check(root, revision, paths, diff):
    with TemporaryDirectory(prefix="northstar-review-") as tmp:
        store = Path(tmp) / "index"
        source = root
        if revision:
            source = Path(tmp) / "source"
            snapshot(root, revision, source)
        index = build_store(source, output_dir=store)
        candidates, notes = emit_boundary_candidates(
            source, changed_paths=paths, diff_text=diff, store_dir=store
        )
        checked = sorted(set(paths).intersection(index["files"]))
        missing = sorted(
            p
            for p in paths
            if Path(p).suffix.lower() in INDEXED_SUFFIXES and p not in checked
        )
        require(
            not any("skipped" in note for note in notes), "private index check skipped"
        )
        if not revision:
            notes.append("No verified Git revision. Working tree comparison only.")
        if missing:
            notes.append(
                "Some source paths are absent or excluded at the reviewed revision."
            )
        return (
            candidates,
            notes,
            dict(
                index_prepared=True,
                revision=revision,
                coverage=(
                    "incomplete"
                    if missing or not revision
                    else "checked" if checked else "no-indexable-changes"
                ),
                checked_paths=checked,
                missing_paths=missing,
            ),
        )
