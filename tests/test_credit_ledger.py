#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات credit-ledger — دفتر رصيد ترويجي (نمط Duet).

وقت مُحقن دائمًا؛ الحالة في مجلد مؤقت لكل اختبار.
"""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from lib import credit_ledger as cl  # noqa: E402

T0 = 1_800_000_000.0
HOUR = 3600
DAY = 24 * HOUR
WEEK = 7 * DAY


class TestCreditLedger(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.dir.name, "ledger.json")

    def tearDown(self):
        self.dir.cleanup()

    def ledger(self, **kw):
        return cl.CreditLedger(self.path, **kw)

    def test_first_grant_and_not_due_until_week(self):
        led = self.ledger(weekly_amount=50)
        r = led.grant(T0)
        self.assertEqual(r["granted"], 50)
        self.assertEqual(r["balance"], 50)
        self.assertEqual(r["grant_expires_at"], T0 + DAY)
        again = led.grant(T0 + DAY)
        self.assertEqual(again["granted"], 0)
        self.assertFalse(again["due"])
        self.assertEqual(again["next_grant_at"], T0 + WEEK)
        due = led.grant(T0 + WEEK)  # الحد نفسه مستحق
        self.assertEqual(due["granted"], 50)

    def test_credit_spent_before_plan_limit(self):
        led = self.ledger(weekly_amount=50)
        led.grant(T0)
        r = led.spend(70, T0 + HOUR, plan_remaining=100)
        self.assertEqual(r["from_credit"], 50)
        self.assertEqual(r["from_plan"], 20)
        self.assertEqual(r["balance"], 0)
        self.assertEqual(r["plan_remaining_after"], 80)

    def test_spend_within_credit_touches_no_plan(self):
        led = self.ledger(weekly_amount=50)
        led.grant(T0)
        r = led.spend(30, T0 + HOUR, plan_remaining=10)
        self.assertEqual((r["from_credit"], r["from_plan"]), (30, 0))
        self.assertEqual(r["balance"], 20)

    def test_insufficient_total_rejects_whole_spend(self):
        led = self.ledger(weekly_amount=50)
        led.grant(T0)
        with self.assertRaises(ValueError):
            led.spend(70, T0 + HOUR, plan_remaining=10)
        # لا خصم جزئي: الرصيد كما كان.
        self.assertEqual(led.report(T0 + HOUR)["balance"], 50)

    def test_24h_expiry_no_rollover(self):
        led = self.ledger(weekly_amount=50)
        led.grant(T0)
        led.spend(20, T0 + HOUR)
        # بعد 24 ساعة الباقي 30 ينتهي؛ الصرف يقع على الخطة كلها.
        r = led.spend(10, T0 + DAY, plan_remaining=100)
        self.assertEqual(r["expired"], 30)
        self.assertEqual((r["from_credit"], r["from_plan"]), (0, 10))
        self.assertEqual(r["balance"], 0)
        # المنح الأسبوعي التالي مبلغه وحده — لا بقايا تُرحَّل.
        g = led.grant(T0 + WEEK)
        self.assertEqual(g["balance"], 50)
        report = led.report(T0 + WEEK)
        self.assertEqual(report["total_expired"], 30)
        self.assertEqual(report["total_granted"], 100)

    def test_expiry_boundary_exactly_24h(self):
        led = self.ledger(weekly_amount=10)
        led.grant(T0)
        self.assertEqual(
            led.report(T0 + DAY - 1)["balance"], 10)
        self.assertEqual(led.report(T0 + DAY)["balance"], 0)

    def test_spend_auto_grants_when_week_due(self):
        led = self.ledger(weekly_amount=40)
        r = led.spend(15, T0)  # أول صرف: منح تلقائي ثم خصم منه
        self.assertEqual(r["granted"], 40)
        self.assertEqual(r["from_credit"], 15)
        self.assertEqual(r["balance"], 25)
        r2 = led.spend(5, T0 + WEEK + HOUR)
        self.assertEqual(r2["granted"], 40)
        self.assertEqual(r2["expired"], 25)  # بقايا الأسبوع الماضي
        self.assertEqual(r2["balance"], 35)

    def test_forced_grant_forfeits_unexpired_balance(self):
        led = self.ledger(weekly_amount=50)
        led.grant(T0)
        led.spend(10, T0 + HOUR)
        g = led.grant(T0 + 2 * HOUR, force=True)
        self.assertEqual(g["balance"], 50)  # لا 40+50
        self.assertEqual(g["expired"], 40)

    def test_weekly_amount_change_applies_next_grant(self):
        self.ledger(weekly_amount=50).grant(T0)
        led = self.ledger(weekly_amount=80)
        self.assertEqual(led.report(T0)["balance"], 50)
        self.assertEqual(led.grant(T0 + WEEK)["balance"], 80)

    def test_state_persists_across_instances(self):
        led = self.ledger(weekly_amount=50)
        led.grant(T0)
        led.spend(12, T0 + HOUR)
        report = self.ledger().report(T0 + 2 * HOUR)
        self.assertEqual(report["balance"], 38)
        self.assertEqual(report["total_spent_credit"], 12)
        self.assertEqual(report["seconds_to_expiry"], 22 * HOUR)
        self.assertFalse(report["grant_due"])

    def test_report_before_any_grant(self):
        report = self.ledger().report(T0)
        self.assertEqual(report["balance"], 0)
        self.assertTrue(report["grant_due"])
        self.assertIsNone(report["next_grant_at"])

    def test_invalid_amounts_rejected(self):
        led = self.ledger()
        for bad in (0, -5, "10", True, None):
            with self.assertRaises(ValueError, msg=repr(bad)):
                led.spend(bad, T0)
        with self.assertRaises(ValueError):
            led.spend(10, T0, plan_remaining=-1)
        with self.assertRaises(ValueError):
            self.ledger(weekly_amount=0)


if __name__ == "__main__":
    unittest.main()
