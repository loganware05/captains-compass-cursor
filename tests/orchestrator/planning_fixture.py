"""Shared per-test workspace for planning tests using real registry inputs."""

import shutil
import tempfile
import unittest
from pathlib import Path

from orchestrator.registry.compiler import write_registry

ROOT = Path(__file__).resolve().parents[2]


def temporary_planning_repo(case: unittest.TestCase) -> Path:
    workspace = tempfile.TemporaryDirectory(prefix="northstar-planning-")
    case.addCleanup(workspace.cleanup)
    repo = Path(workspace.name)
    for relative in (".cursor/skills", "orchestrator/reference-profiles"):
        shutil.copytree(ROOT / relative, repo / relative)
    return repo


class PlanningWorkspaceTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self.repo = temporary_planning_repo(self)


class CompiledRegistryTestCase(PlanningWorkspaceTestCase):
    def setUp(self) -> None:
        super().setUp()
        write_registry(self.repo)
