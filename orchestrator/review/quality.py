"""Offline PR evidence reports. Source quotes are resolved at the reviewed head."""
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
from urllib.parse import quote as urlquote

from orchestrator.schemas.validate import load_schema, validate_document

MAX_BYTES = 1024 * 1024
SHA = re.compile(r"[0-9a-f]{40}")


def build_report(repo: Path, manifest: Path) -> dict:
    if not manifest.is_file():
        raise ValueError("manifest must be a regular file")
    with manifest.open("rb") as source:
        data = source.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("manifest exceeds 1 MiB")
    report = json.loads(data)
    validate_document(report, "pr-quality-manifest.schema.json")

    def git(*args):
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env.update(GIT_NO_LAZY_FETCH="1", GIT_TERMINAL_PROMPT="0")
        proc = subprocess.run(["git", "--no-replace-objects", "-c", "protocol.allow=never",
                               "-C", str(repo), *args],
                              env=env, capture_output=True)
        if proc.returncode:
            raise ValueError(f"git {args[0]} failed: check repository and pinned object availability")
        return proc.stdout.decode("utf-8")

    slug = report["repository"]
    if not re.fullmatch(r"[\w-]+/[\w.-]+", slug, re.ASCII) or slug.split("/")[1] in (".", ".."):
        raise ValueError("invalid GitHub owner/repository")
    base = f"https://github.com/{slug}"
    api = f"https://api.github.com/repos/{slug}"
    pr = report["pr"]
    if report["pr_url"] != f"{base}/pull/{pr}":
        raise ValueError("PR URL disagrees with repository or PR number")
    head, merge = report["head"], report["merge"]
    for sha in (head, merge):
        if not SHA.fullmatch(sha) or git("cat-file", "-t", sha).strip() != "commit":
            raise ValueError("expected a full commit SHA")
    # An offline clone may have no configured remote. When it does identify
    # GitHub repositories, require an origin or upstream matching the snapshot.
    github_remotes = set()
    for remote in git("remote").splitlines():
        url = git("remote", "get-url", "--", remote).strip()
        match = re.fullmatch(r"(?:https://github\.com/|git@github\.com:|ssh://git@github\.com/)([^/]+/[^/]+?)(?:\.git)?/?", url, re.I)
        if match:
            github_remotes.add(match[1].casefold())
    if github_remotes and slug.casefold() not in github_remotes:
        raise ValueError("repository disagrees with configured GitHub remotes")
    parents = [line[7:] for line in git("cat-file", "-p", merge).split("\n\n", 1)[0].splitlines()
               if line.startswith("parent ")]
    if len(parents) > 1 and head not in parents[1:]:
        raise ValueError("PR head disagrees with merge parents")

    cache = {}
    citations = 0

    def resolve(ref):
        nonlocal citations
        citations += 1
        if citations > 256:
            raise ValueError("manifest exceeds 256 citations")
        path = ref["path"]
        if (PurePosixPath(path).as_posix() != path or PurePosixPath(path).is_absolute()
                or any(p in ("", ".", "..") for p in path.split("/"))
                or any(ord(char) < 32 or char in "\\:" for char in path)):
            raise ValueError("expected a canonical repository-relative artifact path")
        if path not in cache:
            oid = f"{head}:{path}"
            if git("cat-file", "-t", oid).strip() != "blob" or int(git("cat-file", "-s", oid)) > MAX_BYTES:
                raise ValueError(f"expected a text artifact of at most 1 MiB: {path}")
            if len(cache) >= 32:
                raise ValueError("manifest references more than 32 artifacts")
            cache[path] = git("cat-file", "blob", oid)
        body = cache[path]
        quote = ref["quote"]
        offset = body.find(quote)
        if offset < 0 or body.find(quote, offset + 1) >= 0:
            raise ValueError(f"expected one matching quote in {path}")
        line = body.count("\n", 0, offset) + 1
        ref["url"] = f"{base}/blob/{head}/{urlquote(path)}#L{line}"

    resolve(report["approval"])
    for criterion in report["criteria"]:
        resolve(criterion["requirement"])
        for ref in criterion["evidence"]:
            resolve(ref)
    observations = report.setdefault("observations", {})
    props = load_schema("pr-quality-report.schema.json")["properties"]["observations"]["properties"]
    for field in props:
        refs = observations.get(field) or None
        observations[field] = refs
        for ref in refs or []:
            resolve(ref)
    for check in report.setdefault("checks", None) or []:
        if check["head"] != head or not check["url"].startswith(base + "/"):
            raise ValueError("hosted check disagrees with repository or PR head")
    for review in report.setdefault("reviews", None) or []:
        if not review["url"].startswith(report["pr_url"] + "#pullrequestreview-"):
            raise ValueError("review URL disagrees with PR")
    report.update(issue_url=f"{base}/issues/{report['issue']}",
                  checks_source=f"{api}/commits/{head}/check-runs",
                  reviews_source=f"{api}/pulls/{pr}/reviews")
    validate_document(report, "pr-quality-report.schema.json")
    return report
