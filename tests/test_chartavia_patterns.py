# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))
from lib import chartavia_patterns as cp  # noqa: E402


class TestChartaviaPatterns(unittest.TestCase):
    def test_banned_rejected(self):
        for m in cp.REJECTED:
            self.assertFalse(cp.reject_banned(m)["allowed"], m)
        self.assertTrue(
            cp.reject_banned("free_claim_audit")["allowed"])

    def test_unbounded_free_hidden_limits_misleading(self):
        a = cp.free_claim_audit(
            "المنصة مجاني تمامًا وكل حاجة ببلاش",
            known_limits=["10 تحليلات يوميًا",
                          "كل المزايا مجانية السنة الأولى"])
        self.assertEqual(a["verdict"], "misleading_unbounded")
        self.assertFalse(a["ok"])

    def test_free_with_disclosed_limits_ok(self):
        a = cp.free_claim_audit(
            "مجاني، وكل المزايا مجانية في السنة الأولى "
            "بحد 10 تحليلات في اليوم",
            known_limits=["10 تحليلات يوميًا"])
        self.assertEqual(a["verdict"], "free_with_limits")
        self.assertTrue(a["ok"])

    def test_free_clean(self):
        a = cp.free_claim_audit("قصص يومية مجانية")
        self.assertEqual(a["verdict"], "free_clean")
        self.assertTrue(a["ok"])

    def test_sacrifice_hook_unverified_numbers_fail(self):
        t = ("صرفت 4000 دولار، أنا مش مبرمج وبقالي 14 سنة "
             "في الشغل، واترفض التطبيق، وعملتها ببلاش "
             "للناس، الفلوس راحت في مكانها؟")
        self.assertFalse(cp.sacrifice_hook_gate(t)["ok"])
        self.assertIn(
            "numbers_verified",
            cp.sacrifice_hook_gate(t)["missing"])
        self.assertTrue(cp.sacrifice_hook_gate(
            t, numbers_verified=True)["ok"])

    def test_sacrifice_hook_missing_parts(self):
        g = cp.sacrifice_hook_gate("عملت حاجة حلوة")
        self.assertFalse(g["ok"])
        self.assertIn("free_benefit", g["missing"])

    def test_feature_inventory_drift_and_invite_gate(self):
        feats = [{"name": "a", "status": "live"},
                 {"name": "b", "status": "live"},
                 {"name": "chat", "status": "beta",
                  "invite_gated": True},
                 {"name": "c", "status": "planned"}]
        inv = cp.feature_inventory(feats, claimed_count=222)
        self.assertEqual(inv["live"], 2)
        self.assertEqual(inv["count_drift"], 220)
        self.assertEqual(inv["invite_gated"], ["chat"])
        self.assertFalse(inv["ok"])
        ok = cp.feature_inventory(feats[:2], claimed_count=2)
        self.assertTrue(ok["ok"])

    def test_simple_mode_five_primary(self):
        p = cp.simple_mode_plan(
            ["متابعة", "مؤشرات", "رسم", "تنبيهات", "بحث",
             "أخبار", "إعدادات"])
        self.assertEqual(len(p["primary"]), 5)
        self.assertEqual(p["overflow"], ["أخبار", "إعدادات"])
        self.assertFalse(cp.simple_mode_plan([])["ok"])

    def test_replay_backtest_verdicts(self):
        rows = [{"pattern": "فعل+نتيجة",
                 "retention_pct": v, "threshold_pct": 35}
                for v in (70.3, 56.5, 60.0, 40.0, 38.0)]
        b = cp.replay_backtest(rows, "فعل+نتيجة")
        self.assertEqual(b["verdict"], "keep")
        self.assertEqual(b["wins"], 5)
        small = cp.replay_backtest(rows[:2], "فعل+نتيجة")
        self.assertEqual(small["verdict"],
                         "insufficient_sample")
        weak = cp.replay_backtest(
            [{"pattern": "جملة عامة", "retention_pct": v,
              "threshold_pct": 35}
             for v in (26.1, 20.0, 30.0, 25.0, 28.0)],
            "جملة عامة")
        self.assertEqual(weak["verdict"],
                         "change_first_two_seconds")

    def test_quota_risk_plan_reserve(self):
        q = cp.quota_risk_plan(50, ["صباحي", "Top Shorts",
                                    "مسائي"])
        self.assertTrue(q["ok"])
        self.assertEqual(q["reserve"], 10.0)
        self.assertAlmostEqual(q["per_slot"], 13.33, places=2)
        self.assertFalse(cp.quota_risk_plan(0, ["مسائي"])["ok"])
        self.assertFalse(cp.quota_risk_plan(2, ["أ", "ب", "ج"])
                         ["ok"])

    def test_queue_heatmap_crowded_family(self):
        h = cp.queue_heatmap(
            [{"family": "كرم"}] * 3 + [{"family": "وفاء"}])
        self.assertEqual(h["crowded_families"], ["كرم"])
        self.assertFalse(h["ok"])
        self.assertTrue(cp.queue_heatmap(
            [{"family": "كرم"}, {"family": "وفاء"}])["ok"])

    def test_plan_lists_gates_and_voice_rule(self):
        p = cp.plan_chartavia_patterns()
        self.assertIn("free_claim_audit", p["gates"])
        self.assertIn("عمر محسن", p["voice_rule_ar"])


if __name__ == "__main__":
    unittest.main()
