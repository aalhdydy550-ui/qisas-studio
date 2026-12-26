# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات أنماط رابط وكيل آمن — 2026-12-26."""
import unittest

from lib.pcp_link_patterns import (
    PhoneLinkState, link_safety_gate, plan_pcp_link_patterns)


class PhoneLinkStateTest(unittest.TestCase):
    def setUp(self):
        self.state = PhoneLinkState(token="tok-123")

    def test_read_requires_token(self):
        self.assertFalse(self.state.read("wrong")["ok"])
        self.assertFalse(self.state.read("")["ok"])
        page = self.state.read("tok-123")
        self.assertTrue(page["ok"])
        self.assertEqual(page["actions"], ["add_note"])

    def test_prefetch_get_never_changes_state(self):
        # معاينة تلقائية تفتح رابط الكتابة: طلب معلّق فقط
        res = self.state.request_write(
            "tok-123", "add_note", "ملاحظة من الوكيل")
        self.assertTrue(res["ok"])
        self.assertFalse(res["executed"])
        self.assertEqual(self.state.notes, [])
        self.assertEqual(
            self.state.read("tok-123")["pending_count"], 1)

    def test_owner_approval_executes_once(self):
        req = self.state.request_write(
            "tok-123", "add_note", "اشتري خشب")
        done = self.state.approve(req["id"])
        self.assertTrue(done["executed"])
        self.assertEqual(self.state.notes, ["اشتري خشب"])
        self.assertFalse(self.state.approve(req["id"])["ok"])

    def test_reject_discards(self):
        req = self.state.request_write(
            "tok-123", "add_note", "لا")
        self.assertTrue(self.state.reject(req["id"])["ok"])
        self.assertEqual(self.state.notes, [])

    def test_revoke_kills_old_token_and_pending(self):
        self.state.request_write("tok-123", "add_note", "x")
        new = self.state.revoke()
        self.assertNotEqual(new, "tok-123")
        self.assertFalse(self.state.read("tok-123")["ok"])
        self.assertTrue(self.state.read(new)["ok"])
        self.assertEqual(
            self.state.read(new)["pending_count"], 0)

    def test_bad_action_and_empty_text(self):
        self.assertFalse(self.state.request_write(
            "tok-123", "delete_all", "x")["ok"])
        self.assertFalse(self.state.request_write(
            "tok-123", "add_note", "  ")["ok"])


class LinkSafetyGateTest(unittest.TestCase):
    def test_our_bounds_pass(self):
        gate = link_safety_gate(
            public_url=False, write_via_get=True,
            owner_approval_in_app=True, revocable=True,
            scoped_permissions=True, secrets_in_link=False)
        self.assertTrue(gate["ok"])

    def test_silent_get_write_fails(self):
        gate = link_safety_gate(
            public_url=False, write_via_get=True,
            owner_approval_in_app=False, revocable=True,
            scoped_permissions=True, secrets_in_link=False)
        self.assertFalse(gate["ok"])

    def test_public_and_secret_fail(self):
        gate = link_safety_gate(
            public_url=True, write_via_get=False,
            owner_approval_in_app=True, revocable=True,
            scoped_permissions=True, secrets_in_link=True)
        self.assertFalse(gate["ok"])
        self.assertEqual(len(gate["problems"]), 2)

    def test_plan_is_free_and_offline(self):
        plan = plan_pcp_link_patterns()
        self.assertFalse(plan["paid"])
        self.assertFalse(plan["network"])


if __name__ == "__main__":
    unittest.main()
