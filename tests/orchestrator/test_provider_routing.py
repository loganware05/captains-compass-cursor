"""Provider recommendation holds, reserves, and single unknown probes."""

from __future__ import annotations

import os
import unittest

from orchestrator.route.providers import recommend

FUTURE = 4_102_444_800
ALL = ["claude-opus-5-6", "gemini-helium", "gpt-6.3-astra"]
CLI_PROBED = ("codex", "cursor", "antigravity")
FIELDS = {"provider", "model", "reason", "next_check", "limiting_window"}


def window(provider, name, remaining, status="fresh", reset_at=FUTURE, **extra):
    row = {
        "provider": provider,
        "window": name,
        "remaining": remaining,
        "status": status,
        "reset_at": reset_at,
    }
    row.update(extra)
    return row


def codex(weekly, short=90, weekly_status="fresh", short_status="fresh",
          weekly_reset=FUTURE, short_reset=FUTURE):
    return [
        window("codex", "weekly", weekly, weekly_status, weekly_reset),
        window("codex", "short", short, short_status, short_reset),
    ]


class ProviderRoutingTests(unittest.TestCase):
    def assert_shape(self, result):
        self.assertEqual(set(result), FIELDS)

    def test_bounded_coding_selects_opus(self):
        result = recommend("coding", ALL, [window("cursor", "monthly", 40)])
        self.assert_shape(result)
        self.assertEqual(result["provider"], "cursor")
        self.assertEqual(result["model"], "claude-opus-5-6")
        self.assertEqual(result["next_check"], "after_completion")
        self.assertIn("bounded coding", result["reason"])

    def test_review_selects_opus(self):
        result = recommend("review", ALL, [window("cursor", "monthly", 40)])
        self.assertEqual(result["model"], "claude-opus-5-6")
        self.assertIn("independent review", result["reason"])

    def test_scripted_validation_selects_helium(self):
        result = recommend(
            "execution",
            ["gemini-helium"],
            [window("antigravity", "daily", 30)],
            probed=CLI_PROBED,
        )
        self.assertEqual(result["provider"], "antigravity")
        self.assertEqual(result["model"], "gemini-helium")
        self.assertIn("scripted validation", result["reason"])

    def test_twenty_nine_percent_keeps_seven_point_margin(self):
        allowed = recommend("decision", ALL, codex(29, short=98), cost=7)
        self.assertEqual(allowed["model"], "gpt-6.3-astra")
        self.assertEqual(allowed["provider"], "codex")
        self.assertEqual(allowed["limiting_window"], "weekly")
        self.assertIn("7", allowed["reason"])
        blocked = recommend("decision", ALL, codex(29, short=98), cost=8)
        self.assert_shape(blocked)
        self.assertIsNone(blocked["provider"])
        self.assertIsNone(blocked["model"])
        self.assertEqual(blocked["limiting_window"], "weekly")
        self.assertIn("7", blocked["reason"])

    def test_measured_one_point_at_twenty_three_selects_astra(self):
        windows = codex(23, short=98) + [
            window("cursor", "unknown", None, "unknown", None),
            window("antigravity", "unknown", None, "unknown", None),
        ]
        result = recommend(
            "decision", ["gpt-6.3-astra"], windows, cost=1, probed=CLI_PROBED,
        )
        self.assertEqual(result["model"], "gpt-6.3-astra")
        blocked = recommend(
            "decision", ["gpt-6.3-astra"], windows, cost=2, probed=CLI_PROBED,
        )
        self.assertIsNone(blocked["model"])
        self.assertEqual(blocked["limiting_window"], "weekly")
        self.assertIn("22%", blocked["reason"])

    def test_twenty_two_percent_is_the_early_stop(self):
        result = recommend("decision", ALL, codex(22), cost=0)
        self.assertIsNone(result["model"])
        self.assertEqual(result["limiting_window"], "weekly")
        self.assertIn("22%", result["reason"])

    def test_twenty_percent_is_protected(self):
        result = recommend("decision", ALL, codex(20), cost=0)
        self.assertIsNone(result["provider"])
        self.assertIsNone(result["model"])
        self.assertIn("protected", result["reason"])
        self.assertIn("20%", result["reason"])

    def test_short_window_exhaustion_does_not_switch(self):
        empty = recommend("decision", ALL, codex(40, short=0), cost=1)
        exact = recommend("decision", ALL, codex(40, short=5), cost=5)
        for result in (empty, exact):
            self.assertIsNone(result["model"])
            self.assertNotEqual(result["provider"], "cursor")
            self.assertEqual(result["limiting_window"], "short")
            self.assertIn("exhaust", result["reason"])

    def test_stale_or_conflicting_codex_defers(self):
        stale = recommend("decision", ALL, codex(19, weekly_status="stale"), cost=1)
        conflict = recommend("decision", ALL, codex(19, short_status="conflict"), cost=1)
        self.assertIsNone(stale["model"])
        self.assertEqual(stale["next_check"], "refresh")
        self.assertEqual(stale["limiting_window"], "weekly")
        self.assertIn("stale", stale["reason"])
        self.assertIsNone(conflict["model"])
        self.assertIn("conflict", conflict["reason"])
        self.assertEqual(conflict["limiting_window"], "short")

    def test_duplicate_windows_conflict(self):
        windows = codex(19) + [window("codex", "weekly", 40)]
        result = recommend("decision", ALL, windows, cost=1)
        self.assertIsNone(result["model"])
        self.assertIn("conflict", result["reason"])

    def test_concurrent_codex_is_rejected(self):
        result = recommend("decision", ALL, codex(50, short=80), cost=1, concurrent=True)
        self.assertIsNone(result["provider"])
        self.assertIsNone(result["model"])
        self.assertIn("concurrent", result["reason"])

    def test_unbounded_cost_defers(self):
        result = recommend("decision", ALL, codex(50), cost=None)
        self.assertIsNone(result["model"])
        self.assertIn("unbounded", result["reason"])

    def test_past_reset_does_not_replenish(self):
        result = recommend(
            "decision", ALL, codex(100, weekly_reset=1), cost=1,
        )
        self.assertIsNone(result["model"])
        self.assertEqual(result["limiting_window"], "weekly")
        self.assertIn("past reset", result["reason"])
        self.assertIn("not replenished", result["reason"])

    def test_expired_status_does_not_replenish(self):
        result = recommend(
            "decision", ALL, codex(100, weekly_status="expired"), cost=1,
        )
        self.assertIsNone(result["model"])
        self.assertIn("expired", result["reason"])

    def test_missing_model_does_not_switch(self):
        result = recommend("decision", ["claude-opus-5-6"], codex(50), cost=1)
        self.assertIsNone(result["provider"])
        self.assertIsNone(result["model"])
        self.assertIn("not switching", result["reason"])

    def test_high_risk_coding_requires_astra_or_hold(self):
        selected = recommend("coding", ALL, codex(40, short=80), cost=1, high_risk=True)
        self.assertEqual(selected["provider"], "codex")
        self.assertEqual(selected["model"], "gpt-6.3-astra")
        self.assertNotIn("claude-opus-5-6", selected["reason"])
        held = recommend(
            "coding", ["claude-opus-5-6"], codex(40), cost=1, high_risk=True,
        )
        self.assertIsNone(held["provider"])
        self.assertIsNone(held["model"])
        blocked = recommend("coding", ALL, codex(20), cost=1, high_risk=True)
        self.assertIsNone(blocked["model"])
        self.assertNotEqual(blocked["provider"], "cursor")

    def test_exhausted_cursor_does_not_switch_to_helium(self):
        windows = [
            window("cursor", "monthly", 0),
            window("antigravity", "daily", 90),
        ]
        result = recommend("coding", ALL, windows)
        self.assertIsNone(result["provider"])
        self.assertIsNone(result["model"])
        self.assertEqual(result["limiting_window"], "monthly")

    def test_unknown_non_codex_allows_one_probe(self):
        unknown = [window("cursor", "unknown", None, "unknown", None)]
        probe = recommend("coding", ["claude-opus-5-6"], unknown, probed=())
        self.assertEqual(probe["provider"], "cursor")
        self.assertEqual(probe["model"], "claude-opus-5-6")
        self.assertEqual(probe["next_check"], "refresh")
        self.assertIn("single bounded probe", probe["reason"])
        again = recommend("coding", ALL, unknown, probed=("cursor",))
        self.assertIsNone(again["provider"])
        self.assertIsNone(again["model"])
        self.assertIn("already used", again["reason"])
        other = recommend(
            "execution",
            ["gemini-helium"],
            [window("antigravity", "unknown", None, "unknown", None)],
            probed=("cursor",),
        )
        self.assertEqual(other["model"], "gemini-helium")
        self.assertIn("probe", other["reason"])

    def test_unknown_codex_is_not_a_probe(self):
        result = recommend(
            "decision",
            ["gpt-6.3-astra"],
            codex(None, weekly_status="unknown"),
            cost=1,
            probed=(),
        )
        self.assertIsNone(result["model"])
        self.assertNotIn("probe", result["reason"])
        self.assertEqual(result["next_check"], "refresh")

    def test_result_drops_unrelated_window_fields(self):
        secret = "secret-token-should-not-leak"
        result = recommend(
            "coding",
            ALL,
            [window("cursor", "monthly", 40, note=secret)],
        )
        self.assert_shape(result)
        self.assertNotIn(secret, result["reason"])

    def test_recommendation_does_not_read_the_route_gate(self):
        previous = os.environ.get("COMPASS_ROUTE_ENABLED")
        os.environ["COMPASS_ROUTE_ENABLED"] = "0"
        try:
            result = recommend("coding", ALL, [window("cursor", "monthly", 40)])
        finally:
            if previous is None:
                os.environ.pop("COMPASS_ROUTE_ENABLED", None)
            else:
                os.environ["COMPASS_ROUTE_ENABLED"] = previous
        self.assertEqual(result["model"], "claude-opus-5-6")

    def test_invalid_fresh_readings_hold(self):
        for rows in (codex(101), codex(19, weekly_reset=None),
                     [window("cursor", "monthly", 120)]):
            task = "coding" if rows[0]["provider"] == "cursor" else "decision"
            self.assertIsNone(recommend(task, ALL, rows, cost=1)["model"])

    def test_invalid_task_holds(self):
        result = recommend("ship", ALL, codex(50), cost=1)
        self.assertIsNone(result["model"])


if __name__ == "__main__":
    unittest.main()
