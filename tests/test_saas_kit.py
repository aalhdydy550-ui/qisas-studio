#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
import unittest

from lib import saas_kit


class SaasKitTests(unittest.TestCase):
    def test_mvp_plan(self):
        plan = saas_kit.mvp_plan("جدولة قصص", "صناع قصص")
        self.assertEqual(len(plan["stages"]), 5)
        with self.assertRaises(ValueError):
            saas_kit.mvp_plan("", "x")

    def test_free_stack_warns(self):
        self.assertIn("warning", saas_kit.free_stack())

    def test_validation_gate(self):
        self.assertTrue(saas_kit.validation_gate(20, 4)["build"])
        self.assertFalse(saas_kit.validation_gate(100, 5)["build"])
        with self.assertRaises(ValueError):
            saas_kit.validation_gate(1, 2)

    def test_launch_checklist_honest(self):
        items = saas_kit.launch_checklist()
        self.assertTrue(any("link" in i for i in items))

    def test_pricing(self):
        self.assertEqual(saas_kit.pricing_hypothesis(2, 0.5)["price"], 4.0)
        with self.assertRaises(ValueError):
            saas_kit.pricing_hypothesis(-1)


if __name__ == "__main__":
    unittest.main()
