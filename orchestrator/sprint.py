"""Read-only First Mate recommendations over explicit, revision-bound candidates."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

from orchestrator.planner.validate_graph import validate_task_graph
from orchestrator.schemas.validate import ValidationError, validate_document
from orchestrator.status.closeout import DEFAULT_LEDGER_REL

IDENTIFIER = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,63}")
LEDGER = DEFAULT_LEDGER_REL.as_posix()
LIMIT = 256 * 1024


def local_path(root, name):
    if (not 1 <= len(name) <= 240 or not name.isprintable() or "\\" in name
            or any(p.lower() in ("", ".", "..", ".git") for p in name.split("/"))):
        raise ValueError("use repository-relative file paths without traversal")
    path = root
    for part in name.split("/"):
        path = path / part
        if path.is_symlink():
            raise ValueError("symbolic links are not allowed")
    return path


def unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate JSON field")
    return result


def read_json(path):
    if not path.is_file():
        raise ValueError("expected a regular JSON file")
    with path.open("rb") as handle:
        raw = handle.read(LIMIT + 1)
    if len(raw) > LIMIT:
        raise ValueError("JSON exceeds 256 KiB")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object)


def validate_input(data, objective):
    try:
        validate_document(data, "sprint-candidates.schema.json")
    except ValidationError:
        raise ValueError("check fields against sprint-candidates.schema.json") from None
    rows = data["candidates"]
    if len(rows) > 100 or not re.fullmatch(r"[a-f0-9]{40}(?:[a-f0-9]{24})?", data["revision"]):
        raise ValueError("expected at most 100 candidates and a full Git revision")
    if not IDENTIFIER.fullmatch(objective):
        raise ValueError("invalid objective ID")
    for row in rows:
        for key in [row["id"], row["objective"], *row["dependencies"]]:
            if not IDENTIFIER.fullmatch(key):
                raise ValueError("invalid ID")
        for field in ("outcome", "acceptance"):
            text = row[field]
            if not text.strip() or not text.isprintable() or len(text) > 300:
                raise ValueError("expected short single-line descriptions")
        for field in ("dependencies", "evidence"):
            if len(set(row[field])) != len(row[field]):
                raise ValueError("duplicate dependency or evidence")
        if row["priority"] > 5 or len(row["evidence"]) > 8:
            raise ValueError("priority must be 1–5 and evidence limited to eight files")
    if rows:
        validate_task_graph(rows)


def git(root, *args):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_ALLOW_PROTOCOL="", GIT_NO_REPLACE_OBJECTS="1", GIT_TERMINAL_PROMPT="0")
    return subprocess.check_output(
        ["git", "--no-optional-locks", "--literal-pathspecs", "-c", "core.fsmonitor=false",
         "-c", "core.hooksPath=/dev/null", *args], cwd=root, env=env,
        stderr=subprocess.DEVNULL, timeout=15)


def repository(root, paths):
    if git(root, "rev-parse", "--show-prefix").strip():
        raise ValueError("select the repository root")
    revision = git(root, "rev-parse", "--verify", "HEAD").decode().strip()
    # Never run configured clean filters while inspecting a checkout.
    filters = git(root, "config", "--name-only", "--list").decode().splitlines()
    overrides = []
    for name in filters:
        if name.startswith("filter.") and name.endswith((".clean", ".process", ".required")):
            overrides.extend(["-c", name + ("=false" if name.endswith(".required") else "=")])
    status = git(root, *overrides, "status", "--porcelain=v1", "-z", "--no-renames",
                 "--ignore-submodules=all", "--untracked-files=normal")
    dirty = {os.fsdecode(entry[3:]) for entry in status.split(b"\0") if entry}
    tree = {}
    for record in git(root, "ls-tree", "-rz", revision).split(b"\0"):
        if record:
            meta, path = record.split(b"\t", 1)
            name = os.fsdecode(path)
            if name in paths:
                tree[name] = meta.split()
    problems = {}
    for name in paths:
        path = local_path(root, name)
        if name in dirty or (name in tree and not path.is_file()):
            problems[name] = "dirty"
        elif name not in tree or tree[name][0] not in (b"100644", b"100755") or not path.is_file():
            problems[name] = "missing or untracked"
        else:
            # Also catch assume-unchanged files and staged content hidden by index flags.
            size = path.stat().st_size
            if size > 8 * 1024 * 1024:
                problems[name] = "oversized"
                continue
            digest = hashlib.new("sha1" if len(revision) == 40 else "sha256")
            digest.update(f"blob {size}\0".encode())
            with path.open("rb") as handle:
                digest.update(handle.read(size + 1))
            if digest.hexdigest().encode() != tree[name][2]:
                problems[name] = "dirty"
    if git(root, "rev-parse", "HEAD").decode().strip() != revision:
        raise ValueError("revision changed during inspection")
    return revision, bool(dirty) or "dirty" in problems.values(), problems


def closeout(root, problems):
    path = local_path(root, LEDGER)
    if not path.exists() and problems.get(LEDGER) == "missing or untracked":
        return {}
    if LEDGER in problems:
        raise ValueError("reconcile the dirty or unavailable closeout ledger first")
    doc = read_json(path)
    items = doc.get("items") if isinstance(doc, dict) else doc
    if not isinstance(items, list):
        raise ValueError("invalid closeout ledger")
    result = {}
    for item in items:
        if (not isinstance(item, dict) or not isinstance(item.get("item_id"), str)
                or not isinstance(item.get("status"), str) or item["item_id"] in result):
            raise ValueError("invalid or duplicate closeout entry")
        if not IDENTIFIER.fullmatch(item["status"]):
            raise ValueError("invalid closeout disposition")
        result[item["item_id"]] = item["status"]
    return result


def propose(root, objective, data, size):
    validate_input(data, objective)
    if not 1 <= size <= 20:
        raise ValueError("choose a sprint size from 1 to 20")
    items = {row["id"]: dict(row) for row in sorted(data["candidates"], key=lambda r: r["id"])}
    paths = {path for row in items.values() for path in row["evidence"]}
    for path in paths:
        local_path(root, path)
    revision, dirty, problems = repository(root, paths | {LEDGER})
    ledger = closeout(root, problems)
    complete, eligible = set(), set()
    for key, row in items.items():
        status = row["status"]
        prior = ledger.get(key)
        row["evidence_checks"] = {p: problems.get(p, "matches HEAD") for p in row["evidence"]}
        row["closeout_status"] = prior
        issues = [problems[path] for path in row["evidence"] if path in problems]
        if status in ("deferred", "paused", "unauthorized"):
            reason = f"{status}. Ask the Captain to review the hold."
        elif data["revision"] != revision:
            reason = "Stale revision. Which evidence applies at HEAD?"
        elif issues:
            reason = f"Evidence is {issues[0]}. Can you supply clean tracked evidence?"
        elif prior is not None and (status, prior) not in {("completed", "completed"), ("open", "still_actionable")}:
            reason = "Closeout conflict. Which disposition is current?"
        elif status == "completed":
            complete.add(key)
            reason = "Completed according to the supplied record."
        elif row["objective"] != objective:
            reason = "Outside the selected objective."
        else:
            eligible.add(key)
            continue
        row.update(disposition="excluded", reason=reason)

    def pending(key):
        return set(items[key]["dependencies"]) - complete

    # Propagate holds to descendants before counting useful follow-ups.
    while True:
        blocked = {k for k in eligible if pending(k) - eligible}
        if not blocked:
            break
        for key in blocked:
            blockers = ", ".join(sorted(pending(key) - eligible))
            items[key].update(disposition="excluded", reason=f"Resolve blocked prerequisites {blockers} first.")
        eligible -= blocked

    ready = [k for k in eligible if not pending(k)]

    def rank(key):
        row = items[key]
        unlocks = sum(pending(other) == {key} for other in eligible)
        return (row["priority"], -unlocks, ("low", "medium", "high").index(row["risk"]),
                ("small", "medium", "large").index(row["effort"]), key)

    ready.sort(key=rank)
    selected = ready[:size]
    for index, key in enumerate(ready, 1):
        row = items[key]
        row.update(disposition="ready" if index <= size else "reserve",
                   reason=f"Rank {index} by priority {row['priority']}, {-rank(key)[1]} immediate unlocks, "
                          f"{row['risk']} risk, {row['effort']} effort and ID.")
    conditional = []
    remaining = eligible - set(ready)
    while remaining:
        key = min((k for k in remaining if not pending(k) & remaining), key=rank)
        remaining.remove(key)
        conditional.append(key)
        items[key].update(disposition="conditional",
                          reason="Wait for completion of " + ", ".join(sorted(pending(key))) + ".")
    decision = ("Should the First Mate draft a plan for " + ", ".join(selected) + "?"
                if selected else "No eligible work. Which hold should we review or new candidate should we consider?")
    return {"version": "1", "objective": objective, "revision": revision, "dirty": dirty,
            "input_revision": data["revision"], "size": size, "ready": selected,
            "conditional": conditional, "alternative": next(iter(ready[size:]), None),
            "items": items, "decision": decision}


# Named HTML references preserve the displayed text without introducing
# Markdown delimiters. Escape the original ampersand in the same pass.
MARKDOWN_ESCAPES = str.maketrans({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", "`": "&grave;", "#": "&num;",
    "[": "&lbrack;", "]": "&rbrack;", "|": "&vert;", "*": "&ast;", "_": "&lowbar;",
    "~": "&#126;", "\\": "&bsol;", "!": "&excl;",
    "+": "&plus;", "-": "&#45;", ".": "&period;", "=": "&equals;",
})


def literal(text):
    return text.translate(MARKDOWN_ESCAPES)


def markdown(result):
    lines = [f"# Sprint proposal for {result['objective']}", "", result["decision"], "",
             f"HEAD {result['revision']} · Input {result['input_revision']} · "
             f"Dirty tree {result['dirty']} · Capacity {result['size']}",
             "", "Candidate claims are supplied by the Captain. Git verifies file identity only.",
             "", "Strongest reserve candidate — " + (result["alternative"] or "none")]
    items = result["items"]
    for title, keys in [("Ready", result["ready"]), ("Conditional", result["conditional"]),
                        ("Reserve and exclusions", [k for k in items if items[k]["disposition"] in ("reserve", "excluded")])]:
        lines.extend(["", "## " + title, ""])
        if not keys:
            lines.append("None")
        for key in keys:
            row = items[key]
            lines.extend([f"### {key} · {row['disposition']}", "",
                          literal(row["outcome"]), "", row["reason"], "",
                          f"- Priority {row['priority']} · Risk {row['risk']} · Effort {row['effort']}",
                          "- Dependencies — " + (", ".join(row["dependencies"]) or "none"),
                          "- Acceptance — " + literal(row["acceptance"]),
                          "- Closeout — " + (row["closeout_status"] or "no matching entry"),
                          "- Evidence — " + ", ".join(
                              f"{literal(path)} ({state})" for path, state in row["evidence_checks"].items()), ""])
    return "\n".join(lines)


def main():
    if sys.argv[1:2] == ["discover"]:
        from orchestrator.sprint_discovery import main as discover
        return discover(sys.argv[2:])
    parser = argparse.ArgumentParser(prog="northstar sprint", description="Use northstar sprint discover --help for discovery.")
    parser.add_argument("action", choices=["propose"])
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    parser.add_argument("--objective", required=True)
    parser.add_argument("--candidates", required=True)
    parser.add_argument("--size", type=int, default=3)
    parser.add_argument("--format", choices=["markdown", "json"], default="markdown")
    args = parser.parse_args()
    try:
        root = args.repo.resolve(strict=True)
        data = read_json(local_path(root, args.candidates))
        result = propose(root, args.objective, data, args.size)
    except (OSError, subprocess.SubprocessError, UnicodeError, RecursionError, json.JSONDecodeError):
        parser.error("unable to read local Git or JSON inputs")
    except ValueError as exc:
        parser.error(str(exc))
    print(markdown(result) if args.format == "markdown" else json.dumps(result, indent=2))
