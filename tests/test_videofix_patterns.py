#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات أنماط مصلّح الفيديو — 2026-12-29."""
import unittest

from lib import videofix_patterns as vp


class VideofixPatternsTest(unittest.TestCase):
    def test_no_moov_plan_rebuild_first(self):
        gate = vp.repair_plan_gate(["NO_MOOV"])
        self.assertTrue(gate["ok"])
        self.assertEqual(gate["plan"][0], "REBUILD")

    def test_empty_no_plan(self):
        gate = vp.repair_plan_gate(["EMPTY"])
        self.assertFalse(gate["ok"])
        self.assertEqual(gate["plan"], [])

    def test_accept_samples_despite_zero_duration(self):
        self.assertTrue(vp.accept_gate(120, 0, True, True)["ok"])
        self.assertFalse(vp.accept_gate(0, 4000, True, True)["ok"])

    def test_space_preflight(self):
        self.assertTrue(vp.space_preflight_gate(
            10 * 1024 * 1024, 500 * 1024 * 1024)["ok"])
        gate = vp.space_preflight_gate(500 * 1024 * 1024,
                                       100 * 1024 * 1024)
        self.assertFalse(gate["ok"])
        self.assertGreater(gate["need_bytes"], 100 * 1024 * 1024)

    def test_identity_different_app(self):
        gate = vp.apk_identity_gate(
            "com.zaka.videofix", "1.1", 29,
            ["android.permission.WAKE_LOCK"], "Zaka VideoFix",
            "com.videofix.free")
        self.assertFalse(gate["ours"])
        self.assertIn("min_sdk_excludes_old_phones",
                      gate["risks"])

    def test_plan_shape(self):
        plan = vp.plan_videofix_patterns()
        self.assertFalse(plan["paid"])
        self.assertFalse(plan["network"])
        self.assertTrue(plan["detail_ar"])
        self.assertEqual(len(plan["gates"]), 5)


if __name__ == "__main__":
    unittest.main()
