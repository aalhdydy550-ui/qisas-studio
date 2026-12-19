# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))
from lib import google_vids_patterns as gv  # noqa: E402


class TestGoogleVidsPatterns(unittest.TestCase):
    def test_quota_base_and_promo(self):
        q = gv.vids_quota_plan(6, 3)
        self.assertEqual(q["base_clips_monthly"], 10)
        self.assertEqual(q["promo_clips_monthly"], 25)

    def test_router_flow_primary(self):
        r = gv.surface_router(3, 6)
        self.assertEqual(r["flow_clips_per_day"], 5)
        self.assertTrue(r["flow_covers"])
        self.assertFalse(r["gemini_api_free"])

    def test_export_gate(self):
        self.assertFalse(gv.export_gate("google_vids", False)["ok"])
        self.assertTrue(gv.export_gate("google_vids", True)["ok"])
        self.assertFalse(gv.export_gate("gemini_api", True)["ok"])

    def test_retry_policy(self):
        self.assertEqual(gv.retry_policy("429 quota")["action"],
                         "stop")
        self.assertEqual(gv.retry_policy("peak")["action"], "wait")
        self.assertEqual(gv.retry_policy("upgrade")["action"],
                         "stop")
        self.assertEqual(gv.retry_policy("x")["action"],
                         "fallback_still")

    def test_provenance_no_local_detection_claim(self):
        p = gv.provenance_note("SynthID")
        self.assertTrue(p["synthid_always"])
        self.assertFalse(p["locally_detectable"])

    def test_session_manifest_range(self):
        m = gv.session_manifest("rainy alley", clip_seconds=6)
        self.assertTrue(m["within_vids_range"])
        with self.assertRaises(ValueError):
            gv.session_manifest("")

    def test_daily_plan(self):
        plan = gv.plan_google_vids(clips_needed=3)
        self.assertEqual(plan["primary"], "google_flow")
        self.assertEqual(plan["vids_role"], "monthly_backup")
        self.assertFalse(plan["paid"])
        self.assertFalse(plan["network"])
        for banned in ("cookies_sessions", "multi_account_quota",
                       "watermark_removal"):
            self.assertIn(banned, plan["rejected"])


if __name__ == "__main__":
    unittest.main()
