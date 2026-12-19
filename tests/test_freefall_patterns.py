# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))
from lib import freefall_patterns as ff  # noqa: E402


class TestFreefallPatterns(unittest.TestCase):
    def test_router_fast_for_quick_judgment(self):
        r = ff.route_judgment("classify", complexity=1, steps=1)
        self.assertEqual(r["tier"], "fast_local")
        self.assertEqual(r["role"], "quick_judgment")

    def test_router_big_only_for_planning(self):
        r = ff.route_judgment("multi_step", complexity=2, steps=5)
        self.assertEqual(r["tier"], "big_planner")
        self.assertEqual(r["role"], "planning_only")
        self.assertTrue(r["fast_for_execution_checks"])

    def test_select_model_secret_local_first(self):
        m = ff.select_model("plan", sensitivity="secret",
                            local_available=True,
                            big_local_available=False, steps=4)
        self.assertTrue(m["ok"])
        self.assertEqual(m["tier"], "fast_local")
        self.assertEqual(m["privacy"], "local")
        self.assertTrue(m["planning_deferred"])

    def test_select_model_secret_no_local_fail_closed(self):
        m = ff.select_model("classify", sensitivity="secret",
                            local_available=False)
        self.assertFalse(m["ok"])
        self.assertIsNone(m["tier"])

    def test_select_model_budget_downgrade_not_silent(self):
        m = ff.select_model("plan", sensitivity="normal",
                            budget_tier=0, local_available=True,
                            steps=4)
        self.assertEqual(m["tier"], "fast_local")
        self.assertTrue(m["downgraded_for_budget"])

    def test_classify_unknown_is_dangerous(self):
        self.assertEqual(ff.classify_step("read")["risk"], "safe")
        self.assertEqual(ff.classify_step("publish")["risk"],
                         "dangerous")
        self.assertEqual(ff.classify_step("something_new")["risk"],
                         "dangerous")

    def test_monitor_never_executes(self):
        g = ff.approval_gate("monitor", "read", approved=True,
                             input_complete=True)
        self.assertFalse(g["ok"])
        self.assertEqual(g["decision"], "observe_only")

    def test_safe_step_starts_early_during_speech(self):
        g = ff.approval_gate("assist", "draft", input_complete=False)
        self.assertTrue(g["ok"])
        self.assertEqual(g["decision"], "may_start_early")

    def test_dangerous_waits_input_complete(self):
        g = ff.approval_gate("execute_with_approval", "publish",
                             approved=True, input_complete=False)
        self.assertFalse(g["ok"])
        self.assertEqual(g["decision"], "wait_input_complete")

    def test_dangerous_needs_per_step_approval(self):
        g = ff.approval_gate("execute_with_approval", "publish",
                             approved=False, input_complete=True)
        self.assertFalse(g["ok"])
        self.assertEqual(g["decision"], "needs_approval")
        g2 = ff.approval_gate("execute_with_approval", "publish",
                              approved=True, input_complete=True)
        self.assertTrue(g2["ok"])

    def test_assist_never_executes_dangerous(self):
        g = ff.approval_gate("assist", "send", approved=True,
                             input_complete=True)
        self.assertFalse(g["ok"])
        self.assertEqual(g["decision"], "needs_approval")

    def test_share_screen_needs_explicit_consent(self):
        g = ff.approval_gate("execute_with_approval", "share_screen",
                             approved=True, input_complete=True,
                             external_consent=False)
        self.assertFalse(g["ok"])
        self.assertEqual(g["decision"], "needs_external_consent")

    def test_unknown_mode_fail_closed(self):
        g = ff.approval_gate("yolo", "read", approved=True,
                             input_complete=True)
        self.assertFalse(g["ok"])
        self.assertEqual(g["decision"], "blocked_unknown_mode")

    def test_streaming_plan_splits_early_and_waiting(self):
        p = ff.streaming_execution_plan(
            ["classify", "draft", "publish"], mode="assist",
            input_complete=False)
        self.assertEqual(len(p["start_early"]), 2)
        self.assertEqual(len(p["wait_for_complete_or_approval"]), 1)
        self.assertFalse(
            p["wait_for_complete_or_approval"][0]["ready"])

    def test_streaming_approved_step_ready(self):
        p = ff.streaming_execution_plan(
            ["draft", "publish"], mode="execute_with_approval",
            input_complete=True, approved_steps=("publish",))
        self.assertEqual(len(p["start_early"]), 1)
        self.assertTrue(
            p["wait_for_complete_or_approval"][0]["ready"])

    def test_manifest_stores_no_content(self):
        m = ff.session_manifest(
            "daily", mode="assist", screen=True, audio=True,
            external_consent=False,
            transcript_text="my password is hunter2")
        self.assertFalse(m["content_stored"])
        self.assertFalse(m["external_send_allowed"])
        self.assertTrue(m["sensitive_detected"])
        self.assertNotIn("hunter2", str(m))
        self.assertNotIn("password is", str(m))

    def test_manifest_external_only_with_consent_and_not_secret(self):
        ok = ff.session_manifest(screen=True, external_consent=True)
        self.assertTrue(ok["external_send_allowed"])
        secret = ff.session_manifest(
            screen=True, external_consent=True,
            sensitivity="secret")
        self.assertFalse(secret["external_send_allowed"])

    def test_daily_plan_shape_and_rejected(self):
        plan = ff.plan_freefall_patterns()
        self.assertFalse(plan["paid"])
        self.assertFalse(plan["network"])
        self.assertFalse(plan["device_control"])
        self.assertIn("detail_ar", plan)
        self.assertTrue(plan["detail_ar"])
        for banned in ("device_control",
                       "auto_click_outside_approved_browser",
                       "cookies_sessions",
                       "screen_audio_external_without_consent",
                       "approval_bypass"):
            self.assertIn(banned, plan["rejected"])

    def test_daily_plan_secret_input_not_echoed(self):
        plan = ff.plan_freefall_patterns(
            partial_input="token abc123", sensitivity="normal")
        self.assertTrue(plan["sensitive_detected"])
        self.assertNotIn("abc123", str(plan))
        self.assertEqual(plan["model"]["privacy"], "local")

    def test_daily_plan_unknown_mode_falls_back_to_assist(self):
        plan = ff.plan_freefall_patterns(mode="yolo")
        self.assertEqual(plan["mode"], "assist")


if __name__ == "__main__":
    unittest.main()
