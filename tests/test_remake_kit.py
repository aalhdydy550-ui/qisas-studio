#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
import unittest

from lib import remake_kit as rk


class StructureTests(unittest.TestCase):
    def test_beats_cover_duration(self):
        r = rk.structure(55)
        self.assertEqual(r["beats"][0]["start_s"], 0)
        self.assertEqual(r["beats"][-1]["end_s"], 55)
        self.assertGreaterEqual(r["suggested_shots"], 5)

    def test_bad_duration(self):
        with self.assertRaises(ValueError):
            rk.structure(0)


class CarouselTests(unittest.TestCase):
    def test_roles_and_bottom_text(self):
        r = rk.carousel(["خطّاف", "متن", "اكتب 1 أو 2"])
        self.assertEqual([s["role"] for s in r["slides"]],
                         ["hook", "body", "cta"])
        self.assertTrue(all(s["text_zone"] == "bottom"
                            for s in r["slides"]))

    def test_too_few_lines(self):
        with self.assertRaises(ValueError):
            rk.carousel(["واحد"])


class ProjectExportGateTests(unittest.TestCase):
    def test_project_and_export_plan(self):
        proj = rk.project("قصة", ["أ", "ب", "ج"])
        plan = rk.export_plan(proj)
        self.assertEqual(plan["network"], "none")
        self.assertTrue(proj["owned_assets_only"])

    def test_gate_rejects_copied(self):
        self.assertEqual(rk.gate(True, False, True)["verdict"],
                         "REJECT")
        self.assertEqual(rk.gate(True, False, False)["verdict"],
                         "PASS")
        self.assertEqual(rk.gate(False, False, False)["verdict"],
                         "REJECT")


if __name__ == "__main__":
    unittest.main()
