#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
import unittest

from lib import defense_kit as dk


class TestDefenseKit(unittest.TestCase):
    def test_audit_full(self):
        answers = {k: True for k, _ in dk.AUDIT_ITEMS}
        r = dk.audit("google", answers)
        self.assertEqual(r["missing"], [])
        self.assertEqual(r["verdict"], "محمي")

    def test_audit_missing(self):
        r = dk.audit("facebook", {"two_factor": True})
        self.assertTrue(r["missing"])
        self.assertIn("نواقص", r["verdict"])

    def test_incident_undecided_asks_first(self):
        self.assertEqual(dk.incident("login", None)["status"], "open")

    def test_incident_was_user_closes(self):
        self.assertEqual(dk.incident("login", True)["status"], "closed")

    def test_incident_not_user_steps(self):
        r = dk.incident("cancel", False)
        self.assertEqual(len(r["steps"]), 5)

    def test_benchmark_cost_per_success(self):
        r = dk.benchmark([
            {"model": "a", "total": 100, "success": 37, "first_try": 28, "cost_total": 39.96},
            {"model": "b", "total": 100, "success": 20, "first_try": 10, "cost_total": 100},
        ])
        self.assertEqual(r["cheapest_effective"]["model"], "a")
        self.assertAlmostEqual(r["rows"][0]["cost_per_success"], 1.08, places=2)

    def test_gate_rejects_cookies(self):
        r = dk.gate("tool", True, True, True, True)
        self.assertFalse(r["approved"])

    def test_gate_approves_clean(self):
        self.assertTrue(dk.gate("tool", True, False, True, True)["approved"])


if __name__ == "__main__":
    unittest.main()
