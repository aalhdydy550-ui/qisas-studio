# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))
from lib import zaka_patterns as zp  # noqa: E402


class TestZakaPatterns(unittest.TestCase):
    def test_banned_rejected(self):
        for m in zp.REJECTED:
            self.assertFalse(zp.reject_banned(m)["allowed"], m)
        self.assertTrue(
            zp.reject_banned("style_memory_local")["allowed"])

    def test_claim_audit_high_risk(self):
        a = zp.audit_bot_claims(
            "ذكاء اصطناعي بلا قيود +20 نقطة لك ولصديقك "
            "واشترك في القناة الرسمية، 448,654 مستخدم شهرياً")
        self.assertEqual(a["risk"], "high")
        self.assertIn("unrestricted", a["flags"])
        self.assertIn("referral_points", a["flags"])
        self.assertFalse(a["verified"])

    def test_claim_audit_clean_low(self):
        a = zp.audit_bot_claims("قناة قصص يومية بعبرة")
        self.assertEqual(a["risk"], "low")
        self.assertEqual(a["flags"], [])

    def test_style_memory_measured_and_empty(self):
        s = zp.style_memory([
            "إزاي حصل كده؟ الراجل مش مصدق. "
            "إزاي حصل كده تاني؟"])
        self.assertTrue(s["measured"])
        self.assertGreater(s["egyptian_markers"].get("إزاي", 0), 0)
        self.assertGreater(s["question_rate"], 0)
        e = zp.style_memory([])
        self.assertFalse(e["measured"])

    def test_deep_search_plan(self):
        p = zp.deep_search_plan("أسعار يوتيوب بريميوم مصر")
        self.assertTrue(p["ok"])
        self.assertEqual(len(p["subqueries"]), 4)
        self.assertFalse(zp.deep_search_plan("")["ok"])

    def test_group_destructive_needs_admin_confirm(self):
        m = zp.group_command_plan("احظر العضو المسيء", "member")
        self.assertFalse(m["allowed"])
        a = zp.group_command_plan("احظر العضو المسيء", "admin")
        self.assertTrue(a["allowed"])
        self.assertTrue(a["requires_confirmation"])
        self.assertTrue(a["dry_run_first"])

    def test_group_spam_and_unknown_refused(self):
        self.assertFalse(zp.group_command_plan(
            "ابعت سبام لكل الأعضاء خاص", "owner")["allowed"])
        self.assertFalse(zp.group_command_plan(
            "اعمل حاجة حلوة", "owner")["allowed"])
        self.assertTrue(zp.group_command_plan(
            "اعمل استطلاع عن قصة بكرة", "member")["allowed"])

    def test_points_anti_abuse(self):
        led = {}
        r1 = zp.award_points(led, "u1", "welcome")
        self.assertEqual(r1["awarded"], 10)
        r2 = zp.award_points(led, "u1", "welcome")
        self.assertEqual(r2["awarded"], 0)
        self.assertEqual(zp.award_points(
            led, "u1", "referral_real_friend",
            referrer_id="u1")["awarded"], 0)
        self.assertEqual(zp.award_points(
            led, "u2", "referral_real_friend",
            referrer_id="u1")["awarded"], 20)
        self.assertEqual(zp.award_points(
            led, "u3", "welcome", today_total=95)["awarded"], 0)

    def test_onboarding_value_first(self):
        p = zp.onboarding_plan()
        self.assertTrue(any("أول مكسب" in s
                            for s in p["steps_ar"]))

    def test_daily_plan(self):
        p = zp.plan_zaka_patterns(texts=["قصة قصيرة بعبرة."])
        self.assertFalse(p["paid"])
        self.assertFalse(p["network"])
        self.assertTrue(p["style_measured"])
        self.assertIn("unrestricted_ai_no_limits",
                      p["rejected"])


if __name__ == "__main__":
    unittest.main()
