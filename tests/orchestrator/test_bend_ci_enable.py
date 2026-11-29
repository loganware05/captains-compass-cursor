"""Bend CI enable wiring tests (#322)."""

from __future__ import annotations

import subprocess
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
WORKFLOW = REPO / ".github" / "workflows" / "ci.yml"
VERIFY = REPO / "scripts" / "verify-bend-ci-var.sh"
OPS_DOC = REPO / "docs" / "ops" / "bend-strict-laws-ci.md"


class BendCiEnableTests(unittest.TestCase):
    def test_workflow_opt_in_gate(self) -> None:
        text = WORKFLOW.read_text(encoding="utf-8")
        self.assertIn("bend-law-integrity:", text)
        self.assertIn("vars.COMPASS_BEND_STRICT_LAWS_CI == '1'", text)

    def test_ops_doc_present(self) -> None:
        self.assertTrue(OPS_DOC.is_file())
        body = OPS_DOC.read_text(encoding="utf-8")
        self.assertIn("COMPASS_BEND_STRICT_LAWS_CI", body)
        self.assertIn("gh variable set", body)
        self.assertIn("gh variable delete", body)

    def test_verify_script_workflow_check(self) -> None:
        self.assertTrue(VERIFY.is_file())
        completed = subprocess.run(
            ["bash", str(VERIFY)],
            cwd=str(REPO),
            check=False,
            capture_output=True,
            text=True,
            timeout=60,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr or completed.stdout)
        self.assertIn("ok: workflow gates bend-law-integrity", completed.stdout)


if __name__ == "__main__":
    unittest.main()
