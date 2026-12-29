"""Offline validation for the redacted candidate login-job report."""
from contextlib import redirect_stdout
import io
import unittest

import trial


class ReportTests(unittest.TestCase):
    def test_refusal_reasons_never_copy_raw_details(self):
        for detail in ("private", "private Guide display proof failed", None):
            with self.subTest(detail=detail), redirect_stdout(io.StringIO()) as out:
                report = {"checks": [
                    {"name": "OS consent (capture)", "ok": True},
                    {"name": "OS consent (accessibility)", "ok": True},
                    {"name": "Desktop", "ok": False, "detail": detail},
                ]}
                self.assertFalse(trial.inspect("doctor", report))
                self.assertNotIn("private", out.getvalue())
                if detail and "Guide" in detail:
                    self.assertIn("Guide display proof failed", out.getvalue())
                else:
                    self.assertIn("withheld", out.getvalue())

    def test_stage_codes_are_redacted(self):
        for stage in trial.PHASES:
            for code in trial.REASONS:
                with redirect_stdout(io.StringIO()) as out:
                    trial.report_failure(f"private Guide {stage} {code}")
                    self.assertEqual(out.getvalue(), f"Refusal: {stage} {code}\n")
        for detail in ("Guide post_capture secret", "Guide secret cursor_listed",
                       "Guide pre_capture cursor_listed_extra"):
            with redirect_stdout(io.StringIO()) as out:
                trial.report_failure(detail)
                self.assertIn("withheld", out.getvalue())

    def test_self_check_requires_four_true_booleans(self):
        flags = dict(captured=True, hud_visible=True, capture_excluded=True, monitor_healthy=True)
        with redirect_stdout(io.StringIO()):
            self.assertTrue(trial.inspect("self-check", flags))
            for field in flags:
                for bad in (False, None, 1, "true"):
                    self.assertFalse(trial.inspect("self-check", {**flags, field: bad}))
                self.assertFalse(trial.inspect("self-check", {k: v for k, v in flags.items() if k != field}))


if __name__ == "__main__":
    unittest.main()
