#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات أنماط سلسلة ترحيل الوكلاء Link."""

import unittest

from lib import link_relay_patterns as lr


def _hop(name, kind="device", owner="user", **kw):
    hop = {"name": name, "kind": kind, "owner": owner}
    hop.update(kw)
    return hop


class HopChainTests(unittest.TestCase):
    def test_clean_chain_allowed(self):
        out = lr.hop_chain_audit(
            [_hop("phone"), _hop("server", "server"),
             _hop("app", "app", "provider")],
            kill_switch=True)
        self.assertTrue(out["allowed"])
        self.assertEqual(out["hops"], 3)

    def test_approve_hop_rejected(self):
        out = lr.hop_chain_audit(
            [_hop("phone", can_approve=True)],
            kill_switch=True)
        self.assertFalse(out["allowed"])

    def test_publish_hop_rejected(self):
        out = lr.hop_chain_audit(
            [_hop("bot", "app", can_publish=True)],
            kill_switch=True)
        self.assertFalse(out["allowed"])

    def test_secret_or_session_crossing_rejected(self):
        for flag in ("carries_secrets", "carries_session"):
            out = lr.hop_chain_audit(
                [_hop("relay", "server", **{flag: True})],
                kill_switch=True)
            self.assertFalse(out["allowed"])

    def test_unknown_owner_and_kind_rejected(self):
        out = lr.hop_chain_audit(
            [_hop("x", "mystery", "stranger")],
            kill_switch=True)
        self.assertFalse(out["allowed"])
        self.assertGreaterEqual(len(out["problems_ar"]), 2)

    def test_no_kill_switch_rejected(self):
        out = lr.hop_chain_audit([_hop("phone")])
        self.assertFalse(out["allowed"])

    def test_too_long_and_duplicate_rejected(self):
        with self.assertRaises(ValueError):
            lr.hop_chain_audit(
                [_hop("h%d" % i) for i in range(9)],
                kill_switch=True)
        out = lr.hop_chain_audit(
            [_hop("a"), _hop("a")], kill_switch=True)
        self.assertFalse(out["allowed"])

    def test_empty_rejected(self):
        with self.assertRaises(ValueError):
            lr.hop_chain_audit([], kill_switch=True)


class ApprovalTests(unittest.TestCase):
    def test_automation_never_approves(self):
        for action in ("approve", "publish", "send_as_user",
                       "confirm_payment", "enter_password",
                       "enter_otp"):
            out = lr.approval_preservation(
                action, actor="automation", user_present=True)
            self.assertFalse(out["allowed"], action)

    def test_user_absent_queued_not_executed(self):
        out = lr.approval_preservation(
            "approve", actor="user", user_present=False)
        self.assertFalse(out["allowed"])

    def test_user_present_allowed(self):
        out = lr.approval_preservation(
            "approve", actor="user", user_present=True)
        self.assertTrue(out["allowed"])

    def test_prepare_action_allowed_for_automation(self):
        out = lr.approval_preservation("prepare_draft")
        self.assertTrue(out["allowed"])

    def test_queue_one_review(self):
        out = lr.approval_queue([
            {"title": "دفع", "covers": "11 ملفًا"},
            {"title": "نشر", "covers": "ريل واحد"}])
        self.assertTrue(out["one_review"])
        self.assertEqual(len(out["ready"]), 2)

    def test_undescribed_item_blocks_one_review(self):
        out = lr.approval_queue([
            {"title": "دفع", "covers": ""}])
        self.assertFalse(out["one_review"])
        self.assertEqual(out["undescribed"], ["دفع"])


class CanaryTests(unittest.TestCase):
    def test_exact_echo_passes(self):
        out = lr.canary_loop(
            "Hello", "sent Hello, reply: Hello Ahmed",
            expected_reply="Hello Ahmed")
        self.assertTrue(out["passed"])

    def test_missing_echo_stops(self):
        out = lr.canary_loop("Hello", "nothing here")
        self.assertFalse(out["passed"])
        self.assertIn("توقف", out["action_ar"])

    def test_wrong_reply_fails(self):
        out = lr.canary_loop("Hello", "Hello",
                             expected_reply="مرحبا")
        self.assertFalse(out["passed"])

    def test_rounds_bounded(self):
        with self.assertRaises(ValueError):
            lr.canary_loop("x", "x", max_rounds=9)
        with self.assertRaises(ValueError):
            lr.canary_loop("", "x")


class EnvelopeLatencyBridgeTests(unittest.TestCase):
    def test_idempotency_key_stable_and_scoped(self):
        a = lr.command_envelope("send", "phone")
        b = lr.command_envelope("send", "phone")
        c = lr.command_envelope("send", "laptop")
        self.assertEqual(a["idempotency_key"],
                         b["idempotency_key"])
        self.assertNotEqual(a["idempotency_key"],
                            c["idempotency_key"])

    def test_timeout_bounds(self):
        with self.assertRaises(ValueError):
            lr.command_envelope("x", "y", timeout_s=0)
        with self.assertRaises(ValueError):
            lr.command_envelope("x", "y", timeout_s=9999)

    def test_latency_supported_refuted_unverified(self):
        self.assertEqual(
            lr.latency_claim_audit([100, 200], 3000)["verdict"],
            "supported")
        self.assertEqual(
            lr.latency_claim_audit([2000, 2000], 3000)["verdict"],
            "refuted")
        self.assertEqual(
            lr.latency_claim_audit([100, None], 3000)["verdict"],
            "unverified")

    def test_bridge_gate(self):
        ok = lr.device_bridge_gate(
            own_device=True, screen_lock=True,
            session_minutes=30, physical_disconnect=True)
        self.assertTrue(ok["allowed"])
        bad = lr.device_bridge_gate(
            own_device=True, screen_lock=True,
            credential_fields=True, session_minutes=30,
            physical_disconnect=True)
        self.assertFalse(bad["allowed"])
        long = lr.device_bridge_gate(
            own_device=True, screen_lock=True,
            session_minutes=999, physical_disconnect=True)
        self.assertFalse(long["allowed"])

    def test_plan_shape(self):
        plan = lr.plan_link_relay_patterns()
        self.assertFalse(plan["paid"])
        self.assertFalse(plan["network"])
        self.assertIn("hop_chain_audit", plan["gates"])
        self.assertTrue(plan["rejected"])


if __name__ == "__main__":
    unittest.main()
