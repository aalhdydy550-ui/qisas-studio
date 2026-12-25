#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات أنماط ضغط السياق (RTK/Headroom) — 2026-12-25."""
import unittest

from lib import context_compress_patterns as cc


class RouteTest(unittest.TestCase):
    def test_terminal_to_existing_compressor(self):
        r = cc.route_payload("terminal")
        self.assertTrue(r["compress"])
        self.assertEqual(r["route"], "output_compress")

    def test_json_and_log_routes(self):
        self.assertEqual(cc.route_payload("json_array")["route"],
                         "json_crush")
        self.assertEqual(cc.route_payload("log")["route"],
                         "dedupe_log")

    def test_never_compress_user_frozen_prose_code(self):
        for kind in ("user_message", "frozen_prefix", "prose",
                     "code", "unknown_kind"):
            self.assertFalse(cc.route_payload(kind)["compress"],
                             kind)

    def test_no_double_compression(self):
        r = cc.route_payload("json_array", already_compressed=True)
        self.assertFalse(r["compress"])


class JsonCrushTest(unittest.TestCase):
    def _items(self):
        items = [{"id": i, "status": "ok", "views": 100 + i,
                  "title": "قصة رقم %d بعنوان طويل متكرر" % i}
                 for i in range(60)]
        items[30] = {"id": 30, "status": "error",
                     "views": 100, "title": "فشل"}
        items[45] = {"id": 45, "status": "ok", "views": 99999,
                     "title": "طفرة"}
        return items

    def test_keeps_errors_outliers_boundaries_counts_omitted(self):
        r = cc.compress_json_array(self._items())
        self.assertTrue(r["compressed"])
        self.assertEqual(r["total"], 60)
        self.assertGreater(r["omitted"], 40)
        ids = [it["id"] for it in r["items"]]
        self.assertIn(0, ids)
        self.assertIn(59, ids)
        self.assertIn(30, ids)   # خطأ
        self.assertIn(45, ids)   # شاذ رقمي
        self.assertIn("views", r["schema"])

    def test_small_array_untouched(self):
        r = cc.compress_json_array([{"a": 1}, {"a": 2}])
        self.assertFalse(r["compressed"])
        self.assertEqual(r["omitted"], 0)

    def test_rejects_non_list(self):
        with self.assertRaises(ValueError):
            cc.compress_json_array({"a": 1})


class DedupeLogTest(unittest.TestCase):
    def test_folds_repeats_keeps_errors(self):
        text = "\n".join(["ok line"] * 5 +
                         ["ERROR boom"] * 3 + ["done"])
        r = cc.dedupe_log_lines(text)
        self.assertEqual(r["folded"], 4)
        self.assertIn("(×5)", r["text"])
        self.assertEqual(r["text"].count("ERROR boom"), 3)


class GainTest(unittest.TestCase):
    def test_dilution_honest_numbers(self):
        # خفض 70% على شريحة 20% من الإدخال = 14% إجمالي
        r = cc.gain_report(2000, 600, 10000)
        self.assertEqual(r["slice_saving_pct"], 70.0)
        self.assertEqual(r["slice_share_pct"], 20.0)
        self.assertEqual(r["total_saving_pct"], 14.0)

    def test_rejects_growth_and_overslice(self):
        with self.assertRaises(ValueError):
            cc.gain_report(100, 200, 1000)
        with self.assertRaises(ValueError):
            cc.gain_report(2000, 100, 1000)
        with self.assertRaises(ValueError):
            cc.gain_report(True, 1, 10)


class ClaimAuditTest(unittest.TestCase):
    def test_95_of_credit_misleading(self):
        r = cc.saving_claim_audit(95, 20, claimed_scope="total")
        self.assertTrue(r["misleading_as_total"])
        self.assertEqual(r["max_total_saving_pct"], 19.0)

    def test_slice_scope_sound(self):
        r = cc.saving_claim_audit(90, 20, claimed_scope="slice")
        self.assertFalse(r["misleading_as_total"])


class PlanTest(unittest.TestCase):
    def test_plan_shape_and_rejected(self):
        p = cc.plan_context_compress_patterns()
        self.assertFalse(p["paid"])
        self.assertFalse(p["network"])
        self.assertEqual(p["checked"], "2026-12-25")
        self.assertTrue(p["rejected"])
        self.assertIn("gain_report", p["gates"])

    def test_reject_banned(self):
        self.assertFalse(cc.reject_banned("install")["allowed"])
        self.assertFalse(cc.reject_banned("hook")["allowed"])
        self.assertTrue(cc.reject_banned("measure")["allowed"])


if __name__ == "__main__":
    unittest.main()
