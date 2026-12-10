"""Temporary repository with real specialized-model inputs and local dry-run defaults."""

import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock


class SpecializedModelTestCase(unittest.TestCase):
    def setUp(self) -> None:
        workspace = tempfile.TemporaryDirectory(prefix="northstar-specialized-")
        self.addCleanup(workspace.cleanup)
        self.repo = Path(workspace.name).resolve() / "repo"
        self.repo.mkdir()
        source = Path(__file__).resolve().parents[2]
        shutil.copyfile(source / "VERSION", self.repo / "VERSION")
        for name in ("specialized-model-gold", "specialized-model-lora", "specialized-model-gpu"):
            relative = Path("tests/fixtures") / name
            shutil.copytree(source / relative, self.repo / relative)
        fixtures = self.repo / "tests" / "fixtures"
        self.sample_export = fixtures / "specialized-model-gold" / "sample-export.json"
        self.sample_dataset = fixtures / "specialized-model-gpu" / "sample-dataset.json"
        self.evidence = self.repo / ".agent" / "evidence"
        environment = mock.patch.dict(os.environ, {
            "COMPASS_SPECIALIZED_ADAPTER_ROOT": "",
            "COMPASS_SPECIALIZED_STUDENT": "",
            "COMPASS_SPECIALIZED_STUDENT_URL": "",
        })
        environment.start()
        self.addCleanup(environment.stop)
