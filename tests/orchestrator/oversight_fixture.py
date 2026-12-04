"""Create disposable Git repositories for brain and oversight integration tests."""

import shutil
import subprocess
import tempfile
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


@contextmanager
def oversight_repo():
    with tempfile.TemporaryDirectory(prefix="northstar-oversight-") as directory:
        repo = Path(directory)
        for name in ("VERSION", "PROJECT_CONTEXT.md", "PROGRESS.md", "IMPLEMENTATION_PLAN.md"):
            shutil.copyfile(ROOT / name, repo / name)
        attempt = Path(".agent/attempts/attempt-bitcoin-phase1-intake-card.json")
        (repo / attempt.parent).mkdir(parents=True)
        shutil.copyfile(ROOT / attempt, repo / attempt)
        subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
        subprocess.run(["git", "add", "--force", "."], cwd=repo, check=True)
        subprocess.run(
            ["git", "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
             "-c", "commit.gpgsign=false", "commit", "-qm", "Seed oversight fixture"],
            cwd=repo,
            check=True,
        )
        yield repo


@contextmanager
def cognitive_repo():
    with oversight_repo() as repo:
        for name in ("AGENTS.md", "DECISIONS.md", "TESTING.md"):
            shutil.copyfile(ROOT / name, repo / name)
        for relative in (
            ".cursor/skills",
            "orchestrator/reference-profiles",
            "tests/fixtures/experience",
            "tests/fixtures/rea-evidence",
        ):
            shutil.copytree(ROOT / relative, repo / relative)
        yield repo
