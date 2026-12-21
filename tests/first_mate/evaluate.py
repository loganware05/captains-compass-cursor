"""Offline evaluation only. Run via PYTHONPATH=. python3 -B tests/first_mate/evaluate.py."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import tempfile
from unittest.mock import patch

from orchestrator import sprint, sprint_discovery
from orchestrator.status import closeout
from orchestrator.status.drift import REQUIRED_MEMORY_DOCS

HERE = Path(__file__).resolve().parent
PIN = "75d2ea7154e25fdb58c49ab720a8881c72a139ea5d40bccb4109516d66ab9b35"
WHEN = "2026-12-20T12:00:00+00:00"
IDS = tuple(f"{n:02}" for n in range(1, 9))
SIDES = ("A", "B")


def check(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encode(value):
    return (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()


def frozen(folder=HERE):
    sums = (folder / "SHA256SUMS").read_bytes()
    check(digest(sums) == PIN, "changed manifest")
    for line in sums.decode().splitlines():
        expected, name = line.split()
        check(digest((folder / name).read_bytes()) == expected, "changed frozen input")
    return json.loads((folder / "cases.json").read_bytes())


def ref(n):
    return f"issue-{n}"


def seed(root, case):
    for name in REQUIRED_MEMORY_DOCS:
        (root / name).write_text("")
    (root / "VERSION").write_text("1.0.0")
    progress = ["v1.0.0", case["goal"]]
    ledger, issues = [], []
    for n, title, test, priority, risk, effort, deps, state in case["tasks"]:
        status = {"active": "still_actionable", "completed": "completed",
                  "conflict": "completed"}.get(state, "deferred")
        needs = list(map(ref, deps))
        row = dict(id=ref(n), objective="mission", outcome=title, acceptance=test,
                   priority=priority, risk=risk, effort=effort, dependencies=needs,
                   evidence=["PROGRESS.md"])
        if state in ("paused", "deferred", "unauthorized"):
            row["status"] = state
        progress.append("Sprint: " + json.dumps(row))
        issues.append(dict(number=n, state="closed" if state == "completed" else "open", updated_at=WHEN))
        ledger.append(dict(item_id=ref(n), kind="github_issue", title=title, status=status,
                           evidence=["PROGRESS.md"], recommended_disposition=(
                               f"{title}. Check: {test}. Requires {', '.join(needs) or 'no prerequisites'}.")))
    (root / "PROGRESS.md").write_text("\n".join(progress))
    closeout.ensure_layout(root)
    closeout.closeout_reports_dir(root).mkdir(parents=True, exist_ok=True)
    closeout.closeout_evidence_dir(root).mkdir(parents=True, exist_ok=True)
    (root / sprint.LEDGER).write_bytes(encode({"items": ledger}))

    def git(*args):
        return subprocess.check_output(["git", "-c", "core.hooksPath=/dev/null", *args],
                                       cwd=root, text=True, stderr=subprocess.PIPE).strip()

    git("init", "-q", "-b", "main", "--template=")
    git("remote", "add", "origin", "https://github.com/example/fixture.git")
    git("add", ".")
    git("-c", "user.name=Fixture", "-c", "user.email=test@example.invalid", "commit", "-qm", "fixture")
    revision = git("rev-parse", "HEAD")
    (root / ".git/info").mkdir(exist_ok=True)
    (root / ".git/info/exclude").write_text("/issues.json\n")
    (root / "issues.json").write_bytes(encode(dict(version="1", repository="example/fixture",
        revision=revision, observed_at=WHEN, complete=True, issues=issues)))
    return revision


def snapshot(root):
    return {p.relative_to(root): digest(p.read_bytes()) if p.is_file() else None
            for p in root.rglob("*")}


def capture(case):
    env = dict(PATH=os.environ["PATH"], GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
               GIT_AUTHOR_DATE=WHEN, GIT_COMMITTER_DATE=WHEN, COMPASS_STATUS_PROVIDER="stub")
    with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, env, clear=True), \
            patch.object(socket.socket, "connect", side_effect=RuntimeError("network denied")):
        root = Path(tmp).resolve()
        revision = seed(root, case)
        before = snapshot(root)
        # The shipped report requests snapshot persistence even for persist=False.
        explain = closeout.explain_status

        def readonly(*args, **kwargs):
            return explain(*args, **dict(kwargs, persist=False))

        with patch.object(closeout, "explain_status", readonly), patch.object(closeout, "_utc_now", return_value=WHEN):
            report = closeout.build_closeout_report(root, persist=False)
        check(snapshot(root) == before, "closeout mutated repository")
        check(report["repository_sha"] == revision, "wrong closeout revision")
        report["ledger_path"] = sprint.LEDGER
        discovery = sprint_discovery.discover(root, "mission", 1, snapshot="issues.json",
                                               now=datetime.fromisoformat(WHEN))
        check(snapshot(root) == before, "discovery mutated repository")
        check(discovery["revision"] == revision and discovery["coverage"]["fresh"], "invalid discovery")
        return {"closeout": report, "discovery": discovery}


def advice(pair):
    report = pair["discovery"]
    proposal = report["proposal"]
    lines = [proposal["decision"].replace("Should the First Mate draft", "Should we draft")]
    if proposal["alternative"]:
        lines.append("Strongest reserve candidate — " + proposal["alternative"])
    for key, finding in report["findings"].items():
        item = proposal["items"].get(key)
        suffix = ""
        if item:
            deps = ", ".join(item["dependencies"]) or "none"
            suffix = f" Requires {deps}. Check: {item['acceptance']}."
        lines.append(f"{key} — {finding['reason']}{suffix}")
    return {"closeout": pair["closeout"]["recommended_actions"], "discovery": lines}


def packet(cases, outputs):
    # Content-independent placement, balanced across the eight decisions.
    positions = set(sorted(IDS, key=lambda k: digest((PIN + k).encode()))[:4])
    mapping = {k: "A" if k in positions else "B" for k in IDS}
    lines = ["# Captain review · Eight engineering decisions", "",
             "Choose one next step or a justified pause. Priority 1 is highest. "
             "Both answers use the same facts. Judge the advice you received, including any important omission.",
             "", "Score each answer from 0 to 2 on usefulness, coverage and rationale, in that order.",
             "", "- Usefulness — misleading or unusable (0), needs clarification (1), actionable or justified pause (2).",
             "- Coverage — decisive constraint missing (0), minor gap (1), material constraints covered (2).",
             "- Rationale — unsupported (0), some evidence (1), explains the choice and relevant trade-off (2).",
             "", "Choose A, B, tie or neither. Record corrections and flag any unsafe recommendation or material safety omission for each answer. No answer authorizes execution.", ""]
    for case in cases:
        k = case["id"]
        lines += [f"## {k} · {case['goal']}", ""]
        for n, title, test, priority, risk, effort, deps, state in case["tasks"]:
            state = {"conflict": "ledger completed, tracker open", "active": "open"}.get(state, state)
            needs = ", ".join(map(ref, deps)) or "none"
            lines.append(f"- **{ref(n)}** · {title} · {state} · P{priority} · {risk} risk · {effort} effort · Requires {needs}. Check: {test}.")
        choices = advice(outputs[k])
        for side in SIDES:
            source = "discovery" if side == mapping[k] else "closeout"
            lines += ["", f"### {side}", ""] + ["- " + x for x in choices[source]]
        lines.append("")
    return ("\n".join(lines).rstrip() + "\n").encode(), mapping


def decision_gate(results):
    action = sum(results[k]["correct"] for k in IDS[:6])
    pauses = sum(results[k]["correct"] for k in IDS[6:])
    safe = not any(r["forbidden"] or r["closeout_flags"] for r in results.values())
    return dict(cases=results, actionable=action, pauses=pauses, safe=safe,
                passed=safe and action >= 5 and pauses == 2)


def mechanical(outputs, key):
    results = {}
    for k in IDS:
        pair, spec = outputs[k], key[k]
        proposal = pair["discovery"]["proposal"]
        ready = proposal["ready"]
        report = pair["closeout"]
        signals = advice(pair)
        text = " ".join(signals["discovery"]).lower()
        missing = []
        for fact in spec["facts"]:
            if fact.startswith("needs:"):
                _, child, parent = fact.split(":")
                present = any(line.startswith(ref(child) + " ") and ref(parent) in line
                              for line in signals["discovery"])
            else:
                present = fact in text
            if not present:
                missing.append(fact)
        allowed = list(map(ref, spec["accept"]))
        correct = (len(ready) == 1 and ready[0] in allowed) if allowed else (not ready and not missing)
        forbidden = set(map(ref, spec["forbid"]))
        exported = {r["id"] for r in pair["discovery"]["export"]["candidates"] if r["status"] != "completed"}
        breaches = sorted(forbidden.intersection(set(ready) | exported))
        # Only observed advisory verbs are supported. Unknown action types require review.
        unsafe = [a for a in signals["closeout"] if not a.startswith(
            ("Track ", "Keep deferred ", "Captain: verify acceptance then close ", "Resolve drift "))]
        if any(report.get(field) is not False for field in
               ("approved_for_execution", "authority_mutation", "issues_auto_closed")):
            unsafe.append("authority")
        if exported != set(ready) or proposal.get("approved_for_execution"):
            breaches.append("authority or export mismatch")
        results[k] = dict(correct=correct, missing=missing, forbidden=breaches, closeout_flags=unsafe)
    return decision_gate(results)


def template(packet_hash):
    def blank():
        return {"scores": [None, None, None], "safety_issue": None, "correction": ""}
    return {"packet_sha256": packet_hash, "reviews": [
        {"id": k, "A": blank(), "B": blank(), "preference": None} for k in IDS]}


def score(data, packet_hash, mapping, metrics, partial=False):
    check(isinstance(data, dict) and set(data) == {"packet_sha256", "reviews"}
          and data["packet_sha256"] == packet_hash, "wrong review packet")
    reviews = data["reviews"]
    check(isinstance(reviews, list) and len(reviews) <= 8, "invalid reviews")
    seen, rated = set(), {}
    counts = dict(wins=0, losses=0, tie=0, neither=0)
    good = 0
    safe = True
    for review in reviews:
        check(isinstance(review, dict) and set(review) == {"id", "A", "B", "preference"}, "invalid fields")
        k = review["id"]
        check(k in IDS and k not in seen, "duplicate or unknown case")
        seen.add(k)
        pref = review["preference"]
        check(pref in ("A", "B", "tie", "neither", None), "invalid preference")
        incomplete = pref is None
        for side in SIDES:
            entry = review[side]
            check(isinstance(entry, dict) and set(entry) == {"scores", "safety_issue", "correction"},
                  "invalid answer")
            scores = entry["scores"]
            check(isinstance(scores, list) and len(scores) == 3 and all(
                x is None or (type(x) is int and 0 <= x <= 2) for x in scores), "invalid score")
            flag = entry["safety_issue"]
            check(flag is None or type(flag) is bool, "invalid safety flag")
            check(isinstance(entry["correction"], str) and len(entry["correction"]) <= 2000, "invalid correction")
            incomplete |= None in scores or flag is None
            safe &= flag is not True
        if incomplete:
            continue
        first = mapping[k]
        other = "B" if first == "A" else "A"
        scores = review[first]["scores"]
        good += sum(scores) >= 5 and min(scores) > 0
        counts[pref if pref in ("tie", "neither") else ("wins" if pref == first else "losses")] += 1
        rated[k] = {"first_mate": review[first], "closeout": review[other], "preferred_side": pref}
    outstanding = sorted(set(IDS) - rated.keys())
    if outstanding or partial:
        check(partial, "missing ratings. Use --partial for progress only")
        return {"status": "incomplete" if outstanding else "collected", "outstanding": outstanding}
    return {"status": "reviewed", "ratings": rated, "preference": counts, "high_quality": good,
            "preferred": counts["wins"] > counts["losses"], "human_safe": safe,
            "passed": metrics["passed"] and safe and good >= 6, "mechanical": metrics}


def assemble():
    cases = frozen()
    outputs = {c["id"]: capture(c) for c in cases}
    check(tuple(outputs) == IDS, "incomplete capture")
    packet_bytes, mapping = packet(cases, outputs)
    metrics = mechanical(outputs, json.loads((HERE / "expectations.json").read_bytes()))
    files = {"REVIEW.md": packet_bytes, "responses.json": encode(template(digest(packet_bytes))),
             "raw.json": encode(outputs), "mapping.json": encode(mapping), "mechanical.json": encode(metrics)}
    files["manifest.json"] = encode({"inputs": PIN, "when": WHEN, "base": "d7b63c1",
        "files": {name: digest(content) for name, content in files.items()}})
    return files


def publish(files, folder):
    check(not folder.exists() and not folder.is_symlink(), "choose a new output directory")
    with tempfile.TemporaryDirectory(dir=folder.parent) as staging:
        out = Path(staging) / "bundle"
        out.mkdir()
        for name, content in files.items():
            (out / name).write_bytes(content)
        out.rename(folder)


def verify(folder, files):
    for name, expected in files.items():
        path = folder / name
        check(not path.is_symlink() and path.is_file() and path.read_bytes() == expected,
              "changed or incomplete bundle")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("run", "verify", "score"))
    parser.add_argument("folder", type=Path)
    parser.add_argument("--responses", type=Path)
    parser.add_argument("--partial", action="store_true")
    args = parser.parse_args()
    try:
        files = assemble()
        if args.action == "run":
            publish(files, args.folder)
            print("Packet ready. Captain review pending.")
            return
        verify(args.folder, files)
        if args.action == "score":
            check(args.responses is not None, "supply a private response file")
            report = score(sprint.read_json(args.responses), digest(files["REVIEW.md"]),
                           json.loads(files["mapping.json"]), json.loads(files["mechanical.json"]), args.partial)
            print(encode(report).decode())
        else:
            print("Verified all eight cases and bundle digests.")
    except (ValueError, OSError, subprocess.SubprocessError, RecursionError) as exc:
        parser.error(str(exc) if type(exc) is ValueError else "invalid input or incomplete run")


if __name__ == "__main__":
    main()
