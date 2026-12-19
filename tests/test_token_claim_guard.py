# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))

from lib import token_claim_guard as tg  # noqa: E402


class TestTokenClaimGuard(unittest.TestCase):
    def test_unlimited_accounts_high_risk(self):
        a = tg.audit_token_claim(
            "ميثود تكريت حسابات لا محدوده بشكل اوتوماتيك "
            "وكذلك تزويد التوكنز")
        self.assertEqual(a["risk"], "high")
        self.assertIn("unlimited_accounts", a["flags"])
        self.assertIn("token_boost", a["flags"])
        self.assertFalse(a["verified"])

    def test_invite_bot_claim_high_risk(self):
        a = tg.audit_token_claim(
            "CLAIM 6 BILLION TOKENS FREE invite code "
            "https://t.me/SomeBot?start=REF-XXXX")
        self.assertEqual(a["risk"], "high")

    def test_clean_text_low_risk(self):
        a = tg.audit_token_claim("قصة اليوم عن الأمانة وعبرتها")
        self.assertEqual(a["risk"], "low")
        self.assertEqual(a["flags"], [])

    def test_rejected_methods_named(self):
        for m in ("unlimited_account_creation",
                  "token_farming_or_boosting",
                  "invite_code_harvesting",
                  "register_on_behalf"):
            self.assertFalse(tg.reject_banned(m)["allowed"])
        self.assertTrue(
            tg.reject_banned("official_subscription")["allowed"])

    def test_comment_spam_triage(self):
        r = tg.comment_spam_triage([
            {"text": "ZWQF87"},
            {"text": "استعمل الكود ده هيديك مليار توكن"},
            {"text": "قصة جميلة، العبرة وصلت"},
        ])
        self.assertEqual(r["spam_count"], 2)
        self.assertEqual(r["genuine_count"], 1)

    def test_budget_plan_low_and_ok(self):
        low = tg.legitimate_budget_plan(100, 60)
        self.assertTrue(low["low"])
        self.assertAlmostEqual(low["days_left"], 1.67, places=2)
        ok = tg.legitimate_budget_plan(1000, 60)
        self.assertFalse(ok["low"])
        zero = tg.legitimate_budget_plan(10, 0)
        self.assertIsNone(zero["days_left"])

    def test_budget_rejects_nan_bool_negative(self):
        for bad in (float("nan"), float("inf"), True, -1):
            with self.assertRaises(ValueError):
                tg.legitimate_budget_plan(bad, 10)
            with self.assertRaises(ValueError):
                tg.legitimate_budget_plan(10, bad)

    def test_plan_summary(self):
        p = tg.plan_token_claim_guard()
        self.assertFalse(p["paid"])
        self.assertFalse(p["network"])
        self.assertIn("audit_token_claim", p["patterns"])
        self.assertIn("unlimited_account_creation",
                      p["rejected"])


if __name__ == "__main__":
    unittest.main()
