"""Shared per-test workspace for planning tests using real registry inputs."""

import shutil
import tempfile
import unittest
from pathlib import Path

from orchestrator.registry.compiler import write_registry

ROOT = Path(__file__).resolve().parents[2]


class PlanningWorkspaceTestCase(unittest.TestCase):
    def setUp(self) -> None:
        workspace = tempfile.TemporaryDirectory(prefix="northstar-planning-")
        self.addCleanup(workspace.cleanup)
        self.repo = Path(workspace.name)
        for relative in (".cursor/skills", "orchestrator/reference-profiles"):
            shutil.copytree(ROOT / relative, self.repo / relative)


class CompiledRegistryTestCase(PlanningWorkspaceTestCase):
    def setUp(self) -> None:
        super().setUp()
        write_registry(self.repo)
