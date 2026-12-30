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


class TestChatAgentGates20261229(unittest.TestCase):
    """رابط zakadeep1_bot/1535: هوية وبيانات ورصيد ومخرج."""

    def test_similar_username_is_not_documented(self):
        r = zp.identity_gate("zakadeep1_bot", "zakadeep_bot",
                             False)
        self.assertFalse(r["ok"])
        self.assertEqual(r["reason"], "username_mismatch")

    def test_unreadable_message_unverified(self):
        r = zp.identity_gate("zakadeep_bot", "zakadeep_bot",
                             False)
        self.assertEqual(r["reason"], "message_unreadable")
        self.assertTrue(zp.identity_gate(
            "zakadeep_bot", "zakadeep_bot", True)["ok"])

    def test_secrets_and_client_code_forbidden(self):
        for kind in ("secret", "api_key", "env_file",
                     "client_code", "personal_data"):
            self.assertFalse(zp.data_egress_gate(
                True, True, 7, kind)["ok"], kind)

    def test_anonymous_team_prototype_only(self):
        r = zp.data_egress_gate(False, False, "7-90",
                                "prototype_brief")
        self.assertTrue(r["ok"])
        self.assertEqual(r["scope"], "prototype_only")
        self.assertFalse(zp.data_egress_gate(
            False, False, 7, "mystery")["ok"])

    def test_credit_stops_mid_task_without_checkpoint(self):
        self.assertEqual(zp.credit_meter_gate(
            15, 20, False, False)["reason"], "stops_mid_task")
        self.assertTrue(zp.credit_meter_gate(
            15, 20, True, False)["ok"])
        self.assertEqual(zp.credit_meter_gate(
            15, 5, False, False)["tasks_per_day"], 3)

    def test_credit_referral_and_unknown_rejected(self):
        self.assertEqual(zp.credit_meter_gate(
            15, 5, True, True)["reason"],
            "referral_harvesting")
        self.assertFalse(zp.credit_meter_gate(
            None, 5, True, False)["ok"])
        self.assertFalse(zp.credit_meter_gate(
            True, 5, True, False)["ok"])

    def test_url_only_not_foundation(self):
        r = zp.deploy_artifact_gate(False, False, False)
        self.assertFalse(r["ok"])
        self.assertEqual(len(r["missing"]), 3)
        self.assertTrue(zp.deploy_artifact_gate(
            True, True, True)["ok"])

    def test_mid_task_interrupt_at_checkpoint(self):
        r = zp.mid_task_interrupt_plan(
            ["brief", "draft"], "عدّل", True)
        self.assertTrue(r["ok"])
        self.assertFalse(r["restart_from_zero"])
        self.assertFalse(zp.mid_task_interrupt_plan(
            [], "عدّل", True)["ok"])
        self.assertFalse(zp.mid_task_interrupt_plan(
            ["brief"], "عدّل", False)["ok"])

    def test_api_claim_needs_official_paid_vault(self):
        self.assertEqual(zp.api_claim_gate(
            False, 1000000, True, True, True)["reason"],
            "api_claim_unverified")
        self.assertEqual(zp.api_claim_gate(
            True, 1000000, True, False, True)["reason"],
            "paid_unapproved")
        self.assertEqual(zp.api_claim_gate(
            True, 1000000, True, True, False)["reason"],
            "key_not_in_vault")
        self.assertTrue(zp.api_claim_gate(
            True, 1000000, True, True, True)["ok"])

    def test_plan_carries_link_facts(self):
        p = zp.plan_zaka_patterns()
        self.assertIn("identity_gate", p["patterns"])
        self.assertEqual(p["gates"][0]["reason"],
                         "username_mismatch")
        self.assertFalse(p["gates"][3]["ok"])


if __name__ == "__main__":
    unittest.main()


class TestGateHardening20261229(unittest.TestCase):
    """تدقيق 29 ديسمبر: غير مصنّف وNaN وأعلام نصية."""

    def test_unclassified_method_rejected(self):
        self.assertFalse(zp.reject_banned("something_new")["allowed"])
        self.assertFalse(zp.reject_banned(None)["allowed"])
        self.assertFalse(
            zp.reject_banned(" SELF_REFERRAL ")["allowed"])
        self.assertTrue(
            zp.reject_banned(" Style_Memory_Local ")["allowed"])

    def test_credit_nan_and_negative_rejected(self):
        nan = float("nan")
        self.assertFalse(zp.credit_meter_gate(
            nan, 5, True, False)["ok"])
        self.assertFalse(zp.credit_meter_gate(
            15, nan, True, False)["ok"])
        self.assertFalse(zp.credit_meter_gate(
            -15, 5, True, False)["ok"])
        self.assertFalse(zp.credit_meter_gate(
            float("inf"), 5, True, False)["ok"])

    def test_text_flags_do_not_open_gates(self):
        self.assertFalse(zp.credit_meter_gate(
            15, 20, "yes", False)["ok"])
        self.assertFalse(zp.data_egress_gate(
            "false", "false", 7, "prototype_brief")["ok"])
        self.assertEqual(zp.data_egress_gate(
            True, True, 7, " SECRET ")["reason"],
            "payload_forbidden")
        self.assertFalse(zp.deploy_artifact_gate(
            "yes", True, True)["ok"])
        self.assertFalse(zp.api_claim_gate(
            True, float("nan"), True, True, True)["ok"])
        self.assertFalse(zp.identity_gate(
            "zakadeep_bot", "zakadeep_bot", "yes")["ok"])

    def test_text_is_not_a_list(self):
        self.assertFalse(zp.style_memory("نص واحد")["measured"])
        self.assertFalse(zp.mid_task_interrupt_plan(
            "brief", "عدّل", True)["ok"])
        self.assertFalse(zp.deep_search_plan(
            "سؤال", max_sources=float("nan"))["ok"])
        self.assertEqual(zp.award_points(
            {}, "u9", "welcome",
            today_total=float("nan"))["awarded"], 0)
