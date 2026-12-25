#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات أنماط تصميم الواجهة — 2026-12-25."""

import unittest

from lib import ui_design_patterns as u


class BriefTests(unittest.TestCase):
    def test_complete(self):
        r = u.design_brief("صفحة قصص", "جمهور عربي",
                           ["دافئ"], "html")
        self.assertTrue(r["ok"])

    def test_missing_and_stack_not_assumed(self):
        r = u.design_brief()
        self.assertFalse(r["ok"])
        self.assertIn("لا يُفترض", r["stack"])


class SystemTests(unittest.TestCase):
    def test_known_domain_rtl(self):
        r = u.design_system("قصص")
        self.assertTrue(r["ok"])
        self.assertTrue(r["rtl"])
        self.assertIn("RTL مرآة كاملة", r["checklist"])

    def test_unknown_domain_no_invention(self):
        self.assertFalse(u.design_system("فضاء")["ok"])


class ContrastTests(unittest.TestCase):
    def test_black_on_white(self):
        r = u.contrast_gate("#000000", "#FFFFFF")
        self.assertTrue(r["ok"])
        self.assertAlmostEqual(r["ratio"], 21.0, delta=0.1)

    def test_low_contrast_fails(self):
        self.assertFalse(
            u.contrast_gate("#AAAAAA", "#BBBBBB")["ok"])

    def test_invalid_color(self):
        self.assertFalse(u.contrast_gate("red", "#FFF")["ok"])


class OverrideRedesignTests(unittest.TestCase):
    def test_override_needs_master(self):
        self.assertFalse(u.page_override(None, {})["ok"])
        r = u.page_override({"a": 1}, {"a": 2})
        self.assertTrue(r["ok"])
        self.assertEqual(r["changed"], ["a"])

    def test_redesign_preserves_logic(self):
        self.assertFalse(u.redesign_gate()["ok"])
        self.assertTrue(
            u.redesign_gate(True, ["نشر", "بحث"])["ok"])


class ClaimPlanTests(unittest.TestCase):
    def test_catalog_numbers_not_quality(self):
        r = u.catalog_claim_audit({"styles": 80},
                                  {"styles": 51})
        self.assertFalse(r["ok"])
        self.assertEqual(r["inflated"], ["styles"])

    def test_plan_shape(self):
        p = u.plan_ui_design_patterns()
        self.assertFalse(p["paid"])
        self.assertFalse(p["network"])
        self.assertIn("contrast_gate", p["gates"])


if __name__ == "__main__":
    unittest.main()
