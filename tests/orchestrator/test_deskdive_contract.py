"""Product adoption boundary. No signed installation or network required."""

import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
KIT = ROOT / "examples/cooperative-guidance"
CLI = [str(ROOT / "scripts/northstar"), "deskdive", "cooperative", "check"]
PYTHON = [sys.executable, "-I", "-B", "-S"]


class ContractBoundary(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.repo = Path(temp.name).resolve()
        self.kit = self.repo / "kit"
        shutil.copytree(KIT, self.kit)
        for module in ("sitecustomize", "contract", "json", "orchestrator"):
            (self.repo / (module + ".py")).write_text('open("executed", "w").close()')
        self.env = dict(
            os.environ, PYTHONPATH=str(self.repo), PYTHONSTARTUP="contract.py"
        )

    def launch(self, args, code=0):
        result = subprocess.run(
            args, cwd=self.repo, capture_output=True, timeout=10, env=self.env
        )
        self.assertEqual(result.returncode, code, result.stderr[:160])
        self.assertNotIn(b"sentinel", result.stdout + result.stderr)
        self.assertFalse((self.repo / "executed").exists())
        return result.stdout

    def snapshot(self):
        return {
            p.relative_to(self.repo): p.read_bytes()
            for p in self.repo.rglob("*")
            if p.is_file()
        }

    def test_clean_copy(self):
        before = self.snapshot()
        for program in ("demo.py", "conformance.py"):
            self.launch(PYTHON + ["kit/" + program])
        for name in ("setup", "practice"):
            args = [f"kit/{name}.json", "--transcript", f"kit/{name}.jsonl"]
            portable = json.loads(self.launch(PYTHON + ["kit/contract.py"] + args))
            actual = json.loads(self.launch(CLI + args))
            self.assertEqual(actual, portable)
            self.assertEqual(
                actual,
                {
                    "kind": "cooperative.compatibility",
                    "ok": True,
                    "status": "compatible",
                    "protocol": "cooperative.v2",
                },
            )
        self.assertEqual(before, self.snapshot())

    def test_unsafe_inputs(self):
        (self.repo / "alias").symlink_to(self.kit, target_is_directory=True)
        (self.repo / "file").symlink_to(self.kit / "setup.json")
        os.mkfifo(self.repo / "pipe")
        for arg in [
            "alias/setup.json",
            "file",
            "pipe",
            "kit",
            "kit/invalid.json",
            "kit/../kit/setup.json",
            "missing-sentinel",
        ]:
            self.assertEqual(
                json.loads(self.launch(CLI + [arg], 2))["status"], "descriptor"
            )
        for raw in [b"x" * 4097, b"\xff", b'{"app":"sentinel","app":"x"}', b"[" * 2000]:
            (self.repo / "bad").write_bytes(raw)
            self.launch(CLI + ["bad"], 2)
        (self.repo / "bad").write_bytes(b"x" * 262145)
        for arg in ["bad", "pipe", "file", "kit/practice.jsonl"]:
            args = ["kit/setup.json", "--transcript", arg]
            self.assertEqual(
                json.loads(self.launch(CLI + args, 2))["status"], "transcript"
            )
        self.launch(
            CLI
            + ["kit/setup.json", "--transcript", "sentinel"]
            + ["--transcript", "x"],
            2,
        )

    def test_definition(self):
        contract = runpy.run_path(str(KIT / "contract.py"))
        original = json.loads((KIT / "setup.json").read_bytes())
        for item in invalid_definitions(original):
            with self.assertRaises(ValueError):
                contract["descriptor"](item)

    def test_schema(self):
        try:
            import jsonschema
        except ImportError:
            self.skipTest("Optional JSON Schema comparison requires jsonschema")
        schema = json.loads((KIT / "workflow.schema.json").read_bytes())
        cls = jsonschema.Draft202012Validator
        cls.check_schema(schema)
        validator = cls(schema)
        for name in ("practice", "setup"):
            good = json.loads((KIT / (name + ".json")).read_bytes())
            self.assertTrue(validator.is_valid(good))
            for item in invalid_definitions(good):
                self.assertFalse(validator.is_valid(item))


def invalid_definitions(good):
    yield []
    for key in good:
        yield {k: v for k, v in good.items() if k != key}
    for change in [
        {"app": "file:///x"},
        {"app": "a\n"},
        {"release": True},
        {"steps": []},
        {"steps": ["one", "one"]},
        {"steps": [0]},
        {"steps": [f"s{i}" for i in range(17)]},
        {"workflow": "A"},
        {"protocol": "v1"},
        {"steps": ["a" * 33]},
        {"exec": "sentinel"},
        {"capabilities": ["capture"]},
    ]:
        yield dict(good, **change)
