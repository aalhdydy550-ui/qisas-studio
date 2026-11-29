#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات أمر الحالة — جولة Ibrahim (v0.1.67)، المرحلة 7.

كلها على ملفات وهمية (سجل وقائع + ملف لوحة + متعقّب)
في مجلد runs مؤقت؛ بلا شبكة.
"""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import ops_status
from lib import pending_tracker
from lib import schedule_watch


FAKE_DASHBOARD = {
    "schema_version": 1,
    "generated_at": "2026-11-29T12:00:00+02:00",
    "date": "2026-11-29",
    "stocks": [
        {"name": "رواية الاختبار", "kind": "novel", "ready": 8,
         "published": 3, "remaining": 5,
         "exhaustion_date": "2026-12-03", "coverage_days": 5,
         "alert": True,
         "alert_message": "تنبيه: مخزون «رواية الاختبار» يكفي "
                          "5 أيام فقط — ينفد في 2026-12-03",
         "rate_per_day": 1},
        {"name": "الريلز الجاهزة", "kind": "reels", "ready": 3,
         "published": 0, "remaining": 3,
         "exhaustion_date": None, "coverage_days": None,
         "alert": False, "alert_message": None,
         "rate_per_day": None},
    ],
    "coverage": [],
    "alerts": [{"stock": "رواية الاختبار",
                "message": "تنبيه: مخزون «رواية الاختبار» يكفي "
                           "5 أيام فقط — ينفد في 2026-12-03",
                "coverage_days": 5}],
    "changes": [],
    "notes": [],
}


def _write_dashboard(runs_dir, name="stock-dashboard-20261129-120000.json",
                     data=None):
    path = os.path.join(runs_dir, name)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data if data is not None else FAKE_DASHBOARD,
                  fh, ensure_ascii=False)
    return path


def _seed_ledger(runs_dir):
    schedule_watch.append_ledger(
        runs_dir, "qisas-morning-publish", "ran", "completed",
        ts="2026-11-29T09:00:00+02:00")
    schedule_watch.append_ledger(
        runs_dir, "novel-daily-chapter", "failed", "check_failed",
        ts="2026-11-28T21:00:00+02:00")


class TestFindLatestDashboard(unittest.TestCase):
    def test_latest_by_name(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            _write_dashboard(tmpdir, "stock-dashboard-20261128-120000.json")
            latest = _write_dashboard(
                tmpdir, "stock-dashboard-20261129-120000.json")
            self.assertEqual(ops_status.find_latest_dashboard(tmpdir),
                             latest)

    def test_missing_dashboard_returns_none(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            self.assertIsNone(ops_status.find_latest_dashboard(tmpdir))

    def test_corrupt_dashboard_skipped(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            bad = os.path.join(
                tmpdir, "stock-dashboard-20261129-120000.json")
            with open(bad, "w", encoding="utf-8") as fh:
                fh.write("{not json")
            good = _write_dashboard(
                tmpdir, "stock-dashboard-20261128-120000.json")
            self.assertEqual(ops_status.find_latest_dashboard(tmpdir),
                             good)

    def test_wrong_schema_skipped(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            data = dict(FAKE_DASHBOARD)
            data["schema_version"] = 99
            _write_dashboard(tmpdir, "stock-dashboard-20261129-120000.json",
                             data=data)
            self.assertIsNone(ops_status.find_latest_dashboard(tmpdir))


class TestSummarizeSchedule(unittest.TestCase):
    def test_summarizes_routines_and_latest(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            _seed_ledger(tmpdir)
            summary = ops_status.summarize_schedule(tmpdir)
            self.assertTrue(summary["ledger_available"])
            self.assertEqual(summary["total_entries"], 2)
            by_name = {r["routine"]: r
                       for r in summary["routines"]}
            self.assertEqual(by_name["qisas-morning-publish"]
                             ["latest_state"], "ran")
            self.assertEqual(by_name["novel-daily-chapter"]
                             ["latest_state"], "failed")
            self.assertEqual(by_name["qisas-morning-publish"]
                             ["counts"], {"ran": 1})

    def test_missing_ledger_is_empty(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            summary = ops_status.summarize_schedule(tmpdir)
            self.assertFalse(summary["ledger_available"])
            self.assertEqual(summary["routines"], [])
            self.assertEqual(summary["total_entries"], 0)


class TestNextSlot(unittest.TestCase):
    def test_next_slot_today(self):
        moment = "2026-11-29T08:00:00+02:00"
        nxt = ops_status.next_slot(moment)
        self.assertIsNotNone(nxt)
        self.assertEqual(nxt["time"], "09:00")
        self.assertEqual(nxt["label"], "النشر الصباحي")
        self.assertTrue(nxt["due"].startswith("2026-11-29T09:00"))

    def test_next_slot_after_last_is_tomorrow(self):
        moment = "2026-11-29T22:00:00+02:00"
        nxt = ops_status.next_slot(moment)
        self.assertIsNotNone(nxt)
        self.assertEqual(nxt["time"], "09:00")
        self.assertTrue(nxt["due"].startswith("2026-11-30T09:00"))


class TestBuildStatus(unittest.TestCase):
    def test_summarizes_schedule_stocks_and_pending(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            _seed_ledger(tmpdir)
            _write_dashboard(tmpdir)
            pending_tracker.add_decision(
                "كلمة سر فيسبوك", detail="حساب Yahoo",
                due="2026-11-30", runs_dir=tmpdir)
            status = ops_status.build_status(
                tmpdir, now="2026-11-29T08:00:00+02:00")
            self.assertEqual(status["schedule"]["total_entries"], 2)
            self.assertEqual(status["schedule"]["next"]["time"],
                             "09:00")
            self.assertTrue(status["stocks"]["available"])
            self.assertEqual(status["stocks"]["date"], "2026-11-29")
            names = [s["name"] for s in status["stocks"]["stocks"]]
            self.assertIn("رواية الاختبار", names)
            novel = [s for s in status["stocks"]["stocks"]
                     if s["name"] == "رواية الاختبار"][0]
            self.assertEqual(novel["remaining"], 5)
            self.assertEqual(novel["coverage_days"], 5)
            self.assertTrue(novel["alert"])
            self.assertEqual(len(status["stocks"]["alerts"]), 1)
            self.assertEqual(status["pending"]["count"], 1)
            self.assertEqual(status["pending"]["items"][0]["title"],
                             "كلمة سر فيسبوك")

    def test_missing_dashboard_is_not_invented(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            status = ops_status.build_status(
                tmpdir, now="2026-11-29T08:00:00+02:00")
            self.assertFalse(status["stocks"]["available"])
            self.assertEqual(status["stocks"]["reason"],
                             "اللوحة غير مولّدة بعد")
            self.assertIn("لوحة المخزون غير مولّدة بعد",
                          " ".join(status["notes"]))

    def test_empty_tracker_and_ledger(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            status = ops_status.build_status(
                tmpdir, now="2026-11-29T08:00:00+02:00")
            self.assertEqual(status["pending"]["count"], 0)
            self.assertEqual(status["schedule"]["routines"], [])
            self.assertIn("لا قرارات معلّقة.",
                          status["notes"])

    def test_format_status_text(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            _seed_ledger(tmpdir)
            _write_dashboard(tmpdir)
            status = ops_status.build_status(
                tmpdir, now="2026-11-29T08:00:00+02:00")
            text = ops_status.format_status(status)
            self.assertIn("التالي: النشر الصباحي (09:00)", text)
            self.assertIn("رواية الاختبار", text)
            self.assertIn("متبقٍ 5", text)
            self.assertIn("القرارات المعلّقة: 0", text)

    def test_status_json_round_trip(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            _write_dashboard(tmpdir)
            status = ops_status.build_status(
                tmpdir, now="2026-11-29T08:00:00+02:00")
            parsed = json.loads(ops_status.status_to_json(status))
            self.assertTrue(parsed["stocks"]["available"])
            self.assertEqual(parsed["pending"]["count"], 0)


class TestNoExternalSend(unittest.TestCase):
    def test_modules_have_no_publish_or_external_send(self):
        here = os.path.dirname(os.path.abspath(__file__))
        lib_dir = os.path.join(os.path.dirname(here), "lib")
        forbidden = ("subprocess", "requests.", "urlopen",
                     "whatsapp", "facebook-cli", "send_message",
                     "http.client", "socket.")
        for name in ("ops_status.py", "pending_tracker.py",
                     "prepublish_reminder.py"):
            with open(os.path.join(lib_dir, name),
                      encoding="utf-8") as fh:
                source = fh.read()
            for token in forbidden:
                self.assertNotIn(token, source,
                                 "%s يحوي %s" % (name, token))


if __name__ == "__main__":
    unittest.main()
