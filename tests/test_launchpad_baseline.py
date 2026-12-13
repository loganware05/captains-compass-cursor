"""Offline checks. Run directly with --history for a full local Git audit."""
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / ".agent/evidence/launchpad-a-baseline"
IDS = [f"{n:02}" for n in range(1, 13)]
DIGEST = "f5528657268e31be72595f9a1b01f0833b93c133b5efc671eb546e9d0ea383f2"


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def fields(obj, names):
    require(set(obj) == set(names.split()) and all(obj.values()), "missing or extra fields")


def validate(inputs, keys):
    for rows in (inputs, keys):
        require([row["id"] for row in rows] == IDS, "case IDs")
    require(len({row["commit"] for row in inputs}) == 12, "duplicate cutoff")
    require(len({row["outcome"] for row in keys}) == 12, "duplicate decision")
    require({"stale plan", "no-start", "rejected attempt"} <= {k["kind"] for k in keys},
            "special cases")
    for item, key in zip(inputs, keys):
        fields(item, "id commit cutoff objective constraints alternatives sources")
        fields(key, "id kind decision equivalent disqualifier outcome recorded citation approval")
        for sha in (item["commit"], key["outcome"]):
            require(re.fullmatch("[a-f0-9]{40}", sha), "revision")
        require(not re.search(r"(?:#|/pull/|/issues/|pr-)(378|381)\b", json.dumps([item, key])),
                "excluded case")
        require(key["outcome"] not in json.dumps(item), "outcome leak")
        require(len(set(item["alternatives"])) >= 2, "alternatives")
        for source in item["sources"]:
            fields(source, "path line excerpt")
            require(source["line"] > 0, "source line")
        cutoff, recorded = (datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ")
                            for s in (item["cutoff"], key["recorded"]))
        require(cutoff < recorded, "chronology")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load():
    manifest = DATA / "sha256.json"
    require(digest(manifest) == DIGEST, "manifest hash")
    hashes = json.loads(manifest.read_text())
    files = [DATA / "inputs" / f"{n}.json" for n in IDS]
    require(set(files) == set((DATA / "inputs").iterdir()), "input inventory")
    for path in files + [DATA / "reviewer.json"]:
        require(not path.is_symlink() and digest(path) == hashes[str(path.relative_to(DATA))],
                f"hash mismatch {path}")
    items = [json.loads(p.read_text()) for p in files]
    keys = json.loads((DATA / "reviewer.json").read_text())
    validate(items, keys)
    return items, keys


def export(destination):
    items, _ = load()
    destination.mkdir()
    for item in items:
        name = item["id"] + ".json"
        (destination / name).write_bytes((DATA / "inputs" / name).read_bytes())


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True)


def audit():
    for item, key in zip(*load()):
        base, outcome = item["commit"], key["outcome"]
        require(git("rev-parse", outcome + "^1").strip() == base, "first parent")
        for sha, date in [(base, item["cutoff"]), (outcome, key["recorded"])]:
            stamp = int(git("show", "-s", "--format=%ct", sha))
            require(datetime.fromtimestamp(stamp, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
                    == date, "source timestamp")
        for source in item["sources"]:
            path = source["path"]
            text = (git("show", "-s", "--format=%s", base) if path == "COMMIT"
                    else git("show", base + ":" + path))
            start = source["line"] - 1
            lines = source["excerpt"].splitlines()
            require(text.splitlines()[start:start + len(lines)] == lines, path)
        require(key["approval"] in git("show", outcome + ":" + key["citation"]), "approval")


class Baseline(unittest.TestCase):
    def test_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "blind"
            export(dest)
            self.assertEqual(sorted(p.name for p in dest.iterdir()), [i + ".json" for i in IDS])
            for path in dest.iterdir():
                self.assertEqual(digest(path), digest(DATA / "inputs" / path.name))

    def test_rejections(self):
        for label, mutate in [
            ("count", lambda i, k: i.pop()),
            ("duplicate", lambda i, k: i[1].update(id="01")),
            ("missing", lambda i, k: i[0].update(sources=[])),
            ("future", lambda i, k: i[0].update(cutoff=k[0]["recorded"])),
            ("later source", lambda i, k: i[0]["sources"][0].update(date="2027-01-01")),
            ("excluded", lambda i, k: i[0].update(objective="Review #378")),
            ("pilot", lambda i, k: i[0].update(objective="Review #381")),
            ("key leak", lambda i, k: i[0].update(answer="wait")),
            ("mismatch", lambda i, k: k[0].update(id="02")),
        ]:
            items, keys = load()
            mutate(items, keys)
            with self.subTest(label=label), self.assertRaises(ValueError):
                validate(items, keys)


if __name__ == "__main__":
    if sys.argv[1:] == ["--history"]:
        audit()
    elif len(sys.argv) == 3 and sys.argv[1] == "--export":
        export(Path(sys.argv[2]))
    else:
        unittest.main()
