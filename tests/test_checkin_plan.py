#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات checkin-plan — مخطط مقاطعات/متابعات (نمط Duet).

وقت مُحقن دائمًا: 2026-12-14 12:00 بتوقيت +2 (خارج الهدوء)
ما لم يُذكر غيره.
"""
import datetime
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from lib import checkin_plan as cp  # noqa: E402

TZ = datetime.timezone(datetime.timedelta(hours=2))


def at(hour, day=14, minute=0):
    return datetime.datetime(
        2026, 12, day, hour, minute, tzinfo=TZ).timestamp()


NOON = at(12)


def decisions(result):
    return {c["title"]: c["decision"] for c in result["cards"]}


class TestCheckinPlan(unittest.TestCase):
    def test_urgency_tiers_split_three_ways(self):
        r = cp.plan([
            {"title": "حرج", "urgency": 3, "recommendation": "اعتمد"},
            {"title": "مهم", "urgency": 2},
            {"title": "عادي", "urgency": 1},
            {"title": "خفيف", "urgency": 0},
        ], NOON)
        self.assertEqual(decisions(r), {
            "حرج": "now", "مهم": "digest",
            "عادي": "morning_brief", "خفيف": "morning_brief"})
        self.assertEqual(r["counts"],
                         {"now": 1, "digest": 1, "morning_brief": 2})
        self.assertFalse(r["quiet"])

    def test_every_card_carries_ready_recommendation(self):
        r = cp.plan([
            {"title": "أ", "urgency": 3, "recommendation": "وافق"},
            {"title": "ب", "urgency": 0},
        ], NOON)
        for card in r["cards"]:
            self.assertTrue(card["recommendation"])
            self.assertIn(card["recommendation"],
                          card["quick_decision"])
        self.assertEqual(r["cards"][0]["recommendation"], "وافق")

    def test_quiet_hours_block_except_critical_imminent(self):
        night = at(23, minute=30)
        r = cp.plan([
            {"title": "أقصى بلا موعد", "urgency": 3},
            {"title": "حرج وشيك", "urgency": 3,
             "deadline": night + 3600},
            {"title": "فات موعده", "urgency": 2,
             "deadline": night - 3600},
        ], night)
        self.assertTrue(r["quiet"])
        self.assertEqual(decisions(r), {
            "أقصى بلا موعد": "morning_brief",
            "حرج وشيك": "now",
            "فات موعده": "digest"})  # موعده قبل الموجز: ملخص لا صباح

    def test_quiet_window_wraps_midnight_and_empty_window(self):
        self.assertTrue(cp.plan([], at(3))["quiet"])
        self.assertFalse(cp.plan([], at(7))["quiet"])  # الحد مفتوح
        self.assertFalse(cp.plan(
            [], at(3), quiet_start=0, quiet_end=0)["quiet"])
        r = cp.plan([], NOON, quiet_start=12, quiet_end=13)
        self.assertTrue(r["quiet"])

    def test_daily_budget_demotes_overflow_to_digest(self):
        items = [{"title": "ع%d" % i, "urgency": 3}
                 for i in range(5)]
        r = cp.plan(items, NOON, daily_budget=2)
        self.assertEqual(r["counts"]["now"], 2)
        self.assertEqual(r["counts"]["digest"], 3)
        self.assertEqual(r["budget"]["remaining_after"], 0)
        demoted = [c for c in r["cards"]
                   if c["decision"] == "digest"]
        self.assertTrue(all(c["reason"] == "budget_exhausted"
                            for c in demoted))

    def test_used_today_consumes_budget_and_priority_wins(self):
        r = cp.plan([
            {"title": "وارد أولًا", "urgency": 3,
             "deadline": NOON + 10 * 3600},
            {"title": "أقرب موعدًا", "urgency": 3,
             "deadline": NOON + 3600},
        ], NOON, daily_budget=3, used_today=2)
        self.assertEqual(decisions(r), {
            "أقرب موعدًا": "now", "وارد أولًا": "digest"})
        self.assertEqual(r["budget"]["used_before"], 2)

    def test_zero_budget_never_interrupts(self):
        r = cp.plan([{"title": "حرج", "urgency": 3}], NOON,
                    daily_budget=0)
        self.assertEqual(r["cards"][0]["decision"], "digest")

    def test_deadline_escalations(self):
        r = cp.plan([
            {"title": "فات", "urgency": 1, "deadline": NOON - 60},
            {"title": "وشيك", "urgency": 1,
             "deadline": NOON + 3600},
            {"title": "خلال يوم", "urgency": 2,
             "deadline": NOON + 20 * 3600},
            {"title": "بعيد", "urgency": 1,
             "deadline": NOON + 10 * 24 * 3600},
        ], NOON, daily_budget=10)
        self.assertEqual(decisions(r), {
            "فات": "now", "وشيك": "now", "خلال يوم": "now",
            "بعيد": "morning_brief"})

    def test_brief_delivery_is_next_morning_slot(self):
        # 19:00: الموجز التالي غدًا 08:00؛ موعد بعيد (>48 ساعة)
        # بإلحاح صفر يبقى موجزًا صباحيًا لا ملخصًا.
        evening = at(19)
        r = cp.plan([
            {"title": "بعد أيام", "urgency": 0,
             "deadline": at(20, day=17)},
        ], evening)
        self.assertEqual(r["cards"][0]["decision"], "morning_brief")
        self.assertEqual(r["cards"][0]["deliver_at"], at(8, day=15))

    def test_arabic_keys_and_iso_deadline_and_wrapper(self):
        r = cp.plan({"items": [
            {"عنوان": "قرار", "إلحاح": 3, "توصية": "وافق الآن",
             "موعد_نهائي": "2026-12-14T13:00:00+02:00"},
        ]}, NOON)
        card = r["cards"][0]
        self.assertEqual(card["decision"], "now")
        self.assertEqual(card["deadline"], at(13))
        self.assertEqual(card["recommendation"], "وافق الآن")

    def test_deterministic_same_input_same_output(self):
        items = [{"title": "ب", "urgency": 2},
                 {"title": "أ", "urgency": 2}]
        self.assertEqual(cp.plan(items, NOON), cp.plan(items, NOON))

    def test_invalid_inputs_rejected(self):
        for bad in (
                [{"urgency": 1}],                       # بلا عنوان
                [{"title": "أ", "urgency": 4}],          # فوق النطاق
                [{"title": "أ", "urgency": -1}],
                [{"title": "أ", "urgency": 1.5}],
                [{"title": "أ", "urgency": True}],
                [{"title": "أ", "deadline": "غدًا"}],
                ["ليس كائنًا"],
                {"nope": []},
                "نص"):
            with self.assertRaises(ValueError, msg=repr(bad)):
                cp.plan(bad, NOON)
        with self.assertRaises(ValueError):
            cp.plan([], NOON, quiet_start=24)
        with self.assertRaises(ValueError):
            cp.plan([], NOON, daily_budget=-1)
        with self.assertRaises(ValueError):
            cp.plan([], NOON, used_today=-1)

    def test_empty_plan_is_quiet_noop(self):
        r = cp.plan([], NOON)
        self.assertEqual(r["cards"], [])
        self.assertEqual(sum(r["counts"].values()), 0)
        self.assertEqual(r["budget"]["remaining_after"], 3)


if __name__ == "__main__":
    unittest.main()
