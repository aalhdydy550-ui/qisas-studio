#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات أنماط Open Ultron — 2026-12-25."""
import unittest

from lib import ultron_patterns as up


class PilotGateTests(unittest.TestCase):
    def test_stop_signal_wins(self):
        r = up.pilot_action_gate("click", stop_signal=True)
        self.assertFalse(r["allowed"])

    def test_banking_app_refused(self):
        r = up.pilot_action_gate("click", app_kind="banking",
                                 approved=True)
        self.assertFalse(r["allowed"])

    def test_password_field_never_typed(self):
        r = up.pilot_action_gate("type", field_kind="password",
                                 approved=True)
        self.assertFalse(r["allowed"])

    def test_post_needs_approval(self):
        r = up.pilot_action_gate("post")
        self.assertFalse(r["allowed"])
        self.assertTrue(r["needs_approval"])
        self.assertTrue(up.pilot_action_gate(
            "post", approved=True)["allowed"])

    def test_screen_cap_stops_and_asks(self):
        r = up.pilot_action_gate("click", screens_seen=8)
        self.assertFalse(r["allowed"])
        self.assertTrue(r["needs_user"])

    def test_plain_click_allowed_with_budget(self):
        r = up.pilot_action_gate("click", screens_seen=3)
        self.assertTrue(r["allowed"])
        self.assertEqual(r["screens_left"], 5)

    def test_bad_screens_rejected(self):
        with self.assertRaises(ValueError):
            up.pilot_action_gate("click", screens_seen=True)


class PerceptionTests(unittest.TestCase):
    def test_named_controls_no_screenshot(self):
        r = up.perception_plan([{"name": "نشر"},
                                {"name": "إلغاء"}])
        self.assertFalse(r["screenshot"])
        self.assertEqual(len(r["named_controls"]), 2)

    def test_unnamed_one_window_screenshot(self):
        r = up.perception_plan([{"name": "نشر"},
                                {"kind": "icon"}])
        self.assertTrue(r["screenshot"])
        self.assertEqual(r["screenshot_scope"], "one_window")

    def test_no_screenshot_with_password_visible(self):
        r = up.perception_plan([{"kind": "icon"}],
                               password_visible=True)
        self.assertFalse(r["screenshot"])


class RouteAndListenerTests(unittest.TestCase):
    def test_instant_no_ai_call(self):
        r = up.instant_route("الساعة كام دلوقتي؟")
        self.assertEqual(r["route"], "instant")
        self.assertFalse(r["ai_call"])

    def test_open_request_to_model(self):
        r = up.instant_route("لخص لي القصة دي")
        self.assertEqual(r["route"], "model")
        self.assertTrue(r["ai_call"])

    def test_one_listener_active(self):
        r = up.listener_arbitration([
            {"name": "orb", "priority": 1},
            {"name": "hud", "priority": 2}])
        self.assertEqual(r["active"], "hud")
        self.assertEqual(r["paused"], ["orb"])
        self.assertEqual(r["resume_after_s"], 8)


class MemoryAndScrubTests(unittest.TestCase):
    def test_secret_never_stored(self):
        r = up.memory_gate("افتكر كلمة السر: abc123",
                           explicit=True)
        self.assertFalse(r["allowed"])

    def test_no_store_without_explicit(self):
        self.assertFalse(up.memory_gate(
            "ركنت في الدور التالت")["allowed"])

    def test_explicit_clean_stored(self):
        r = up.memory_gate("ركنت في الدور التالت",
                           explicit=True)
        self.assertTrue(r["allowed"])

    def test_scrub_api_key_and_otp(self):
        r = up.scrub_secrets(
            "المفتاح sk-abcdefgh1234 والكود 482913")
        self.assertNotIn("sk-abcdefgh1234", r["text"])
        self.assertNotIn("482913", r["text"])
        self.assertGreaterEqual(r["redactions"], 1)


class PairingAndClaimTests(unittest.TestCase):
    def test_public_transport_refused(self):
        self.assertFalse(up.pairing_plan("public_cloud")
                         ["allowed"])

    def test_offline_deferred_sync(self):
        r = up.pairing_plan("tailscale", main_online=False)
        self.assertTrue(r["allowed"])
        self.assertEqual(r["mode"], "deferred_sync")

    def test_example_not_result(self):
        r = up.demo_claim_label("example", verified_runs=0)
        self.assertFalse(r["present_as_result"])
        r2 = up.demo_claim_label("real_run", verified_runs=1)
        self.assertTrue(r2["present_as_result"])

    def test_rejected_methods(self):
        for m in ("install_test_apk_on_user_phone",
                  "type_password_pin_card",
                  "always_on_camera_mic"):
            self.assertFalse(up.reject_banned(m)["allowed"])

    def test_plan_shape(self):
        plan = up.plan_ultron_patterns()
        self.assertFalse(plan["paid"])
        self.assertFalse(plan["network"])
        self.assertIn("pilot_action_gate", plan["gates"])
        self.assertIn("عمر", plan["voice_rule_ar"])


if __name__ == "__main__":
    unittest.main()
