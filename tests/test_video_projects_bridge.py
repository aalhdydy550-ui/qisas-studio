# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
import unittest

from lib import video_projects_bridge as vpb


class TestVideoProjectsBridge(unittest.TestCase):
    def test_catalog_comprehensive(self):
        items = vpb.catalog()
        self.assertGreaterEqual(len(items), 100)
        cats = {i["category"] for i in items}
        for cat in ("motion", "editing", "captions", "voice",
                    "avatar", "enhance", "shorts", "programmatic"):
            self.assertIn(cat, cats)

    def test_every_project_has_route_consumer_pattern(self):
        audit = vpb.audit_coverage()
        self.assertTrue(audit["ok"], audit["problems"])
        self.assertEqual(audit["total"], len(vpb.catalog()))

    def test_unknown_fail_closed(self):
        found = vpb.route_project("NoSuchTool9000")
        self.assertFalse(found["ok"])
        self.assertEqual(found["route"], "rejected")
        self.assertFalse(vpb.route_project("")["ok"])
        self.assertFalse(vpb.route_project(None)["ok"])

    def test_monetization_routes(self):
        self.assertEqual(
            vpb.route_project("Google Flow / Veo Lite")["route"],
            "official_his_account")
        self.assertEqual(
            vpb.route_project("Dreamina / Seedance")["route"],
            "draft_only")
        self.assertEqual(
            vpb.route_project("cookie-based Flow clients")["route"],
            "rejected")
        self.assertEqual(
            vpb.route_project("MusicGen")["route"], "rejected")

    def test_daily_needs_covered_with_backup(self):
        plan = vpb.plan_video_projects_bridge()
        self.assertTrue(plan["coverage_ok"])
        self.assertFalse(plan["paid"])
        self.assertFalse(plan["network"])
        for need, pair in plan["daily_needs"].items():
            self.assertTrue(pair["primary"]["ok"], need)
            self.assertTrue(pair["backup"]["ok"], need)
            self.assertNotIn(pair["primary"]["route"],
                             ("rejected", "closed"))

    def test_catalog_is_copy(self):
        items = vpb.catalog()
        items[0]["name"] = "tampered"
        self.assertNotEqual(vpb.catalog()[0]["name"], "tampered")


if __name__ == "__main__":
    unittest.main()
