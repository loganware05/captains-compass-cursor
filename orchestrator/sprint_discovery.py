"""Read-only sprint discovery. Only explicit local records supply planning fields."""
import argparse
from pathlib import Path
from datetime import datetime, timedelta, timezone
import json
import os
import re
import subprocess

from orchestrator import sprint
from orchestrator.providers.decision.state import redact_text

DOCS = ("IMPLEMENTATION_PLAN.md", "PROGRESS.md")
FIELDS = {"objective", "status", "outcome", "acceptance", "priority", "risk",
          "effort", "dependencies", "evidence"}
HOLDS = ("unauthorized", "paused", "deferred")
TARGET = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]{0,38}/[A-Za-z0-9_.-]{1,100}")
QUERY = """query($owner:String!, $name:String!, $after:String) {
  repository(owner:$owner,name:$name) {
    nameWithOwner
    issues(first:50,states:OPEN,after:$after,orderBy:{field:CREATED_AT,direction:ASC}) {
      totalCount nodes { number state updatedAt }
      pageInfo { hasNextPage endCursor }
    }
  }
}"""


def require(condition, message="invalid discovery metadata"):
    if not condition:
        raise ValueError(message)


def timestamp(value):
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value[:-1] + "+00:00" if value.endswith("Z") else value)
        return parsed.astimezone(timezone.utc) if parsed.tzinfo else None
    except (ValueError, OverflowError):
        return None


def safe_text(value):
    require(isinstance(value, str) and redact_text(value) == value
            and not re.search(r"github_pat_|-----BEGIN .*PRIVATE KEY", value),
            "remove sensitive values from planning fields")
    return value


def check_target(root, target):
    require(isinstance(target, str) and TARGET.fullmatch(target)
            and target.split("/")[1] not in (".", ".."), "invalid GitHub repository")
    safe_text(target)
    origin = sprint.git(root, "config", "--get", "remote.origin.url").decode().strip().lower()
    expected = target.lower()
    require(any(origin in (prefix + expected, prefix + expected + ".git") for prefix in
                ("https://github.com/", "git@github.com:", "ssh://git@github.com/")),
            "repository does not match GitHub origin")


def page(target, cursor):
    owner, name = target.split("/")
    args = ["gh", "api", "--hostname", "github.com", "graphql", "-f", "query=" + QUERY,
            "-f", "owner=" + owner, "-f", "name=" + name]
    if cursor:
        args.extend(["-f", "after=" + cursor])
    env = dict(os.environ, GH_PROMPT_DISABLED="1", GH_NO_UPDATE_NOTIFIER="1")
    try:
        raw = subprocess.check_output(args, stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                      cwd="/", env=env, timeout=15)
        require(len(raw) <= sprint.LIMIT)
        payload = json.loads(raw, object_pairs_hook=sprint.unique_object)
        require(not payload.get("errors"))
        repo = payload["data"]["repository"]
        require(repo["nameWithOwner"].lower() == target.lower())
        return repo["issues"]
    except (OSError, subprocess.SubprocessError, AttributeError, KeyError, TypeError, ValueError):
        raise ValueError("GitHub read failed. Check gh authentication, access, rate limit and connectivity.") from None


def fetch(target, revision):
    cursor = None
    issues = []
    total = None
    for _ in range(4):
        result = page(target, cursor)
        try:
            count = result["totalCount"]
            require(type(count) is int and 0 <= count <= 200, "GitHub coverage exceeds 200 issues")
            require(total is None or total == count, "issue count changed during discovery")
            total = count
            info = result["pageInfo"]
            require(isinstance(result["nodes"], list) and len(result["nodes"]) <= 50)
            for node in result["nodes"]:
                require(node["state"] == "OPEN" and timestamp(node["updatedAt"]))
                issues.append({"number": node["number"], "state": "open", "updated_at": node["updatedAt"]})
            if info["hasNextPage"] is False:
                require(len(issues) == total, "incomplete GitHub coverage")
                return {"version": "1", "revision": revision, "repository": target,
                        "observed_at": datetime.now(timezone.utc).isoformat(),
                        "complete": True, "issues": issues}
            cursor = info["endCursor"]
            require(info["hasNextPage"] is True and isinstance(cursor, str) and 0 < len(cursor) <= 512)
        except (TypeError, KeyError):
            raise ValueError("malformed GitHub page") from None
    raise ValueError("incomplete GitHub pagination")


def observations(root, doc, revision, now):
    require(isinstance(doc, dict) and doc.get("version") == "1")
    check_target(root, doc.get("repository"))
    require(doc.get("complete") is True, "incomplete snapshot")
    rows = doc.get("issues")
    require(isinstance(rows, list) and len(rows) <= 200)
    seen = timestamp(doc.get("observed_at"))
    fresh = (doc.get("revision") == revision and seen is not None
             and timedelta(0) <= now - seen <= timedelta(hours=24))
    records = {}
    for row in rows:
        require(isinstance(row, dict))
        if "pull_request" in row:
            continue
        number = row.get("number")
        require(type(number) is int and 0 < number < 10**12)
        key = f"issue-{number}"
        require(key not in records and row.get("state") in ("open", "closed"),
                "duplicate or invalid issue")
        updated = timestamp(row.get("updated_at"))
        records[key] = {"state": row["state"], "updated_at": updated.isoformat() if updated else None,
                        "fresh": bool(fresh and updated and updated <= seen)}
    return records, seen.isoformat() if seen else None, fresh


def local_records(root, problems):
    for path in DOCS:
        file = sprint.local_path(root, path)
        if not file.exists() and problems.get(path) == "missing or untracked":
            continue
        require(path not in problems and file.stat().st_size <= sprint.LIMIT,
                "reconcile dirty or oversized plan and progress records")
        text = file.read_text(encoding="utf-8")
        # Only explicit top-level records outside Markdown examples are candidates.
        fence = None
        header_lines = []
        in_header = True
        for n, line in enumerate(text.splitlines(), 1):
            mark = re.match(r"^ {0,3}(`{3,}|~{3,})", line)
            if fence:
                if line.strip().startswith(fence) and not line.strip().strip(fence[0]):
                    fence = None
            elif mark:
                fence = mark[1]
            elif line.startswith("## "):
                in_header = False
            elif line.startswith("Sprint: "):
                row = json.loads(line[8:], object_pairs_hook=sprint.unique_object)
                require(isinstance(row, dict) and "id" in row)
                yield row.pop("id"), row, f"{path}#{n}"
            elif in_header:
                header_lines.append(line)
        if path == "IMPLEMENTATION_PLAN.md":
            header = "\n".join(header_lines)
            match = re.search(r"(?mi)^- Issue: #([1-9][0-9]*)\s*$", header)
            if match:
                status = re.search(r"(?mi)^- Status: (paused|deferred|unauthorized|completed|stopped)\b", header)
                value = status[1].lower() if status else None
                yield "issue-" + match[1], ({"status": "paused" if value == "stopped" else value}
                                            if value else {}), path


def collect(root, problems, remote, annotations, revision, target):
    records = {}

    def add(key, fields, source):
        require(sprint.IDENTIFIER.fullmatch(safe_text(key)))
        if key.startswith("issue-"):
            require(re.fullmatch(r"issue-[1-9][0-9]{0,11}", key), "use a canonical issue number")
        require(isinstance(fields, dict) and set(fields) <= FIELDS)
        rec = records.setdefault(key, {"values": {}, "sources": [], "origins": {},
                                       "conflicts": set(), "holds": set()})
        rec["sources"].append(source)
        for field, value in fields.items():
            rec["origins"].setdefault(field, []).append(source)
            if field in ("dependencies", "evidence"):
                require(isinstance(value, list))
                for part in value:
                    safe_text(part)
                    if field == "evidence":
                        sprint.local_path(root, part)
            elif field == "priority":
                require(type(value) is int and 1 <= value <= 5)
            else:
                safe_text(value)
            if field == "status":
                require(value in (*HOLDS, "open", "completed"))
                if value in HOLDS:
                    rec["holds"].add(value)
            if field in rec["values"] and rec["values"][field] != value:
                rec["conflicts"].add(field)
            rec["values"][field] = value

    ledger = sprint.closeout(root, problems)
    for key, status in ledger.items():
        disposition = {"still_actionable": "open", "open_unverified": "deferred"}.get(status, status)
        add(key, {"status": disposition if disposition in (*HOLDS, "completed", "open") else "deferred"},
            sprint.LEDGER)
    for key, fields, source in local_records(root, problems):
        add(key, fields, source)
    for key, observation in remote.items():
        add(key, {"status": "open" if observation["state"] == "open" else "completed"},
            f"https://github.com/{target}/issues/{key[6:]}")
    if annotations is not None:
        notes = sprint.read_json(sprint.local_path(root, annotations))
        require(isinstance(notes, dict) and notes.get("version") == "1" and notes.get("revision") == revision,
                "annotations require the current revision")
        check_target(root, notes.get("repository"))
        require(isinstance(notes.get("items"), dict))
        for key, fields in notes["items"].items():
            require(key in records, "annotation must refer to a discovered record")
            add(key, fields, "Captain annotations")
    require(len(records) <= 500, "too many discovered records")
    return records


def reconcile(records, remote, using_issues, objective, revision, fresh):
    findings, candidates = {}, {}
    for key, rec in sorted(records.items()):
        fields = rec["values"]
        missing = sorted(FIELDS - fields.keys())
        observation = remote.get(key)
        reason = ""
        if rec["holds"]:
            reason = next(h for h in HOLDS if h in rec["holds"]) + ". Review the hold with the Captain."
        elif rec["conflicts"]:
            reason = "Reconcile conflicting " + ", ".join(sorted(rec["conflicts"])) + "."
        elif not fresh:
            reason = "Refresh stale or undated issue evidence at HEAD."
        elif using_issues and key.startswith("issue-") and not observation and fields.get("status") != "completed":
            reason = "Confirm issue state. Absent from the observed list."
        elif fields.get("status") == "completed" and missing:
            reason = "Completed. Verify prerequisite metadata before reuse."
        elif missing:
            reason = "Can the Captain supply " + ", ".join(missing) + "?"
        elif fields["objective"] != objective and fields["status"] != "completed":
            reason = "Outside the selected objective."
        else:
            row = dict(fields, id=key)
            candidates[key] = row
        findings[key] = {"sources": rec["sources"], "issue": observation, "reason": reason,
                         "disposition": "withheld", "local_and_issue_fields": rec["origins"],
                         "holds": sorted(rec["holds"])}
    # Exclude incomplete branches without dropping prerequisite edges.
    while True:
        removed = set()
        for key, row in candidates.items():
            deps = row["dependencies"]
            require(isinstance(deps, list) and all(isinstance(d, str) and sprint.IDENTIFIER.fullmatch(d)
                                                   for d in deps), "invalid dependencies")
            missing = sorted(set(deps) - candidates.keys())
            if missing:
                findings[key]["reason"] = "Resolve unavailable prerequisites " + ", ".join(missing) + "."
                removed.add(key)
        if not removed:
            break
        for key in removed:
            del candidates[key]
    return findings, {"version": "1", "revision": revision, "candidates": list(candidates.values())}


def discover(root, objective, size, *, snapshot=None, github=None, annotations=None, now=None):
    require(snapshot is None or github is None, "choose one issue source")
    require(sprint.IDENTIFIER.fullmatch(safe_text(objective)) and 1 <= size <= 20, "invalid objective or size")
    revision, _, problems = sprint.repository(root, set(DOCS) | {sprint.LEDGER})
    target, remote, seen, fresh = None, {}, None, True
    if github is not None:
        check_target(root, github)
        doc = fetch(github, revision)
    elif snapshot is not None:
        doc = sprint.read_json(sprint.local_path(root, snapshot))
    now = now or datetime.now(timezone.utc)
    if github is not None or snapshot is not None:
        remote, seen, fresh = observations(root, doc, revision, now)
        target = doc["repository"]
        fresh = fresh and all(obs["fresh"] for obs in remote.values())
    records = collect(root, problems, remote, annotations, revision, target)
    findings, data = reconcile(records, remote, bool(github or snapshot), objective, revision, fresh)
    require(len(json.dumps(data, indent=2).encode()) + 1 <= sprint.LIMIT,
            "candidate export exceeds 256 KiB")
    proposal = sprint.propose(root, objective, data, size)
    require(proposal["revision"] == revision, "HEAD changed during discovery")
    for key, row in proposal["items"].items():
        findings[key].update(reason=row["reason"], disposition=row["disposition"])
    # Export ready work plus only the completed ancestors it needs.
    include = set(proposal["ready"])
    pending = list(include)
    while pending:
        key = pending.pop()
        for dep in proposal["items"][key]["dependencies"]:
            if dep not in include:
                include.add(dep)
                pending.append(dep)
    export = dict(data, candidates=[r for r in data["candidates"] if r["id"] in include])
    sprint.validate_input(export, objective)
    return {"version": "1", "revision": revision, "observed_at": now.isoformat(),
            "coverage": {"mode": "github" if github else "snapshot" if snapshot else "local",
                         "repository": target, "issue_count": len(remote), "issues_observed_at": seen,
                         "fresh": fresh, "documents": [p for p in (*DOCS, sprint.LEDGER) if p not in problems]},
            "findings": findings, "proposal": proposal, "export": export}


def markdown(report):
    coverage = report["coverage"]
    lines = [sprint.markdown(report["proposal"]), "## Discovery evidence", "",
             f"Local observation {report['observed_at']} · Source {coverage['mode']} · "
             f"Issues {coverage['issue_count']} · Observed {coverage['issues_observed_at'] or 'unavailable'}", ""]
    for key, finding in report["findings"].items():
        sources = ", ".join(map(sprint.literal, finding["sources"]))
        obs = finding["issue"]
        update = f" · {obs['state']} updated {obs['updated_at']}" if obs else ""
        lines.append(f"- {key} · {finding['reason']} · {sources}{update}")
    return "\n".join(lines)


def main(argv):
    parser = argparse.ArgumentParser(prog="northstar sprint discover", allow_abbrev=False)
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    parser.add_argument("--objective", required=True)
    parser.add_argument("--size", type=int, default=3)
    sources = parser.add_mutually_exclusive_group()
    sources.add_argument("--snapshot")
    sources.add_argument("--github", metavar="OWNER/REPO")
    parser.add_argument("--annotations")
    parser.add_argument("--format", choices=["markdown", "json", "candidates"], default="markdown")
    args = parser.parse_args(argv)
    try:
        result = discover(args.repo.resolve(strict=True), args.objective, args.size,
                          snapshot=args.snapshot, github=args.github, annotations=args.annotations)
    except (OSError, subprocess.SubprocessError, UnicodeError, RecursionError, json.JSONDecodeError):
        parser.error("unable to read local Git or discovery inputs")
    except ValueError as exc:
        parser.error(str(exc))
    if args.format == "markdown":
        print(markdown(result))
    else:
        print(json.dumps(result["export"] if args.format == "candidates" else result, indent=2))
