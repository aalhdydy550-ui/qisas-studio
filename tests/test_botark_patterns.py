# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
import unittest

from lib import botark_patterns as b


class TestBotarkPatterns(unittest.TestCase):
    def test_role_contract_and_unknown_rejected(self):
        hook = b.role_contract("hook")
        self.assertIn("hook_text", hook["outputs"])
        self.assertEqual(
            b.role_contract("publish")["gate"],
            "publish_approval")
        with self.assertRaises(ValueError):
            b.role_contract("director")
        with self.assertRaises(ValueError):
            b.role_contract(None)

    def test_default_schedule_batches_respect_needs(self):
        sched = b.schedule_tasks()
        self.assertEqual(sched["task_count"], 7)
        seen = []
        for batch in sched["batches"]:
            self.assertLessEqual(len(batch), b.MAX_PARALLEL)
            for item in batch:
                for need in item["needs"]:
                    self.assertIn(need, seen)
            seen.extend(i["task"] for i in batch)
        self.assertEqual(seen[-1], "publish")

    def test_schedule_cycle_and_unknown_need(self):
        with self.assertRaises(ValueError):
            b.schedule_tasks([
                {"task": "a", "role": "hook", "needs": ["b"]},
                {"task": "b", "role": "hook", "needs": ["a"]}])
        with self.assertRaises(ValueError):
            b.schedule_tasks([
                {"task": "a", "role": "hook",
                 "needs": ["ghost"]}])
        with self.assertRaises(ValueError):
            b.schedule_tasks([])
        with self.assertRaises(ValueError):
            b.schedule_tasks(max_parallel=True)

    def test_schedule_parallel_cap(self):
        tasks = [{"task": "t%d" % i, "role": "hook",
                  "needs": []} for i in range(5)]
        sched = b.schedule_tasks(tasks, max_parallel=2)
        self.assertEqual(
            [len(x) for x in sched["batches"]], [2, 2, 1])

    def test_handoff_contract_and_secret_keys(self):
        ok = b.handoff("hook", "retention", ["hook_text"])
        self.assertTrue(ok["accepted"])
        missing = b.handoff("hook", "retention", [])
        self.assertFalse(missing["accepted"])
        self.assertEqual(missing["missing"], ["hook_text"])
        secret = b.handoff(
            "hook", "retention", ["hook_text", "session_token"])
        self.assertFalse(secret["accepted"])
        self.assertEqual(secret["secret_like_keys"],
                         ["session_token"])

    def test_account_gate_official_only(self):
        gate = b.account_gate("meta_muse",
                              "official_login_by_user")
        self.assertFalse(gate["connected"])
        self.assertIn("user_login_step_required",
                      gate["blocked_reasons"])
        done = b.account_gate("meta_muse",
                              "official_login_by_user",
                              user_logged_in=True)
        self.assertTrue(done["connected"])
        for method in b.CONNECT_METHODS_REJECTED:
            bad = b.account_gate("gemini_web", method,
                                 user_logged_in=True)
            self.assertFalse(bad["connected"], method)
        with self.assertRaises(ValueError):
            b.account_gate("unknown_platform",
                           "official_login_by_user")

    def test_account_gate_truthiness_not_approval(self):
        gate = b.account_gate("hark", "official_login_by_user",
                              user_logged_in="true")
        self.assertFalse(gate["connected"])

    def test_action_gate_fail_closed(self):
        self.assertFalse(b.action_gate("publish")["allowed"])
        self.assertFalse(
            b.action_gate("publish", approved="yes")["allowed"])
        self.assertTrue(
            b.action_gate("publish", approved=True)["allowed"])
        spend = b.action_gate("spend", approved=True)
        self.assertFalse(spend["allowed"])
        self.assertIn("amount_required",
                      spend["blocked_reasons"])
        ok = b.action_gate("spend", approved=True,
                           amount_usd=5)
        self.assertTrue(ok["allowed"])
        with self.assertRaises(ValueError):
            b.action_gate("spend", approved=True,
                          amount_usd=float("nan"))
        with self.assertRaises(ValueError):
            b.action_gate("launch_missiles", approved=True)

    def test_retry_policy_429_hard_stop(self):
        stop = b.retry_policy(429, 0)
        self.assertFalse(stop["retry"])
        self.assertFalse(stop["switch_provider"])
        self.assertTrue(b.retry_policy(503, 0)["retry"])
        self.assertFalse(
            b.retry_policy(503, b.MAX_RETRIES)["retry"])
        self.assertFalse(b.retry_policy(404, 0)["retry"])

    def test_room_plan_accounts_unconnected(self):
        room = b.room_plan("قصة اليوم")
        self.assertEqual(len(room["roles"]), 6)
        self.assertEqual(len(room["accounts"]), 8)
        self.assertFalse(any(
            a["connected"] for a in room["accounts"].values()))
        self.assertTrue(room["handoff_example"]["accepted"])

    def test_plan_shape_and_manifest(self):
        plan = b.plan_botark_patterns(title="خراف العيد")
        self.assertFalse(plan["paid"])
        self.assertFalse(plan["network"])
        self.assertEqual(plan["accounts_connected"], 0)
        self.assertIn("auto_otp", plan["rejected"])
        text = b.manifest_json(plan)
        self.assertIn("botark_patterns_plan", text)
        self.assertNotIn("NaN", text)


if __name__ == "__main__":
    unittest.main()
