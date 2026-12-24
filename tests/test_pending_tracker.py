#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات متعقّب القرارات المعلّقة — جولة Ibrahim (v0.1.67)،
المرحلة 7.

كلها على ملف متعقّب مؤقت؛ بلا شبكة. التذكير يستخدم
``notify`` الحقيقي (قناة السجل) في مجلد runs مؤقت
لإثبات إزالة التكرار فعلًا.
"""
import json
import os
import stat
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import notify as notify_lib
from lib import pending_tracker


class TestStartsEmpty(unittest.TestCase):
    def test_empty_tracker_file(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            self.assertEqual(pending_tracker.list_decisions(tmpdir),
                             [])
            self.assertEqual(pending_tracker.list_pending(tmpdir),
                             [])
            tracker = pending_tracker.load_tracker(tmpdir)
            self.assertEqual(tracker["schema_version"], 1)
            self.assertEqual(tracker["items"], [])


class TestAddListResolve(unittest.TestCase):
    def test_add_returns_item_with_id(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            item = pending_tracker.add_decision(
                "مفتاح Groq", detail="من كروم الهاتف",
                due="2026-11-30", runs_dir=tmpdir,
                now="2026-11-29T13:00:00+02:00")
            self.assertEqual(item["id"], "dec-001")
            self.assertEqual(item["title"], "مفتاح Groq")
            self.assertEqual(item["status"], "pending")
            self.assertEqual(item["due"], "2026-11-30")
            self.assertIsNone(item["resolved_at"])
            self.assertEqual(item["created_at"],
                             "2026-11-29T13:00:00+02:00")

    def test_ids_are_sequential(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            first = pending_tracker.add_decision("أول", runs_dir=tmpdir)
            second = pending_tracker.add_decision("ثانٍ", runs_dir=tmpdir)
            self.assertEqual(first["id"], "dec-001")
            self.assertEqual(second["id"], "dec-002")

    def test_add_without_title_raises_arabic(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            with self.assertRaises(pending_tracker.PendingTrackerError) \
                    as caught:
                pending_tracker.add_decision("   ", runs_dir=tmpdir)
            self.assertIn("عنوان القرار مفقود", str(caught.exception))

    def test_add_with_bad_due_raises_arabic(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            with self.assertRaises(pending_tracker.PendingTrackerError) \
                    as caught:
                pending_tracker.add_decision("قرار", due="غدًا",
                                             runs_dir=tmpdir)
            self.assertIn("موعد غير صالح", str(caught.exception))

    def test_list_filters_by_status(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            first = pending_tracker.add_decision("أول", runs_dir=tmpdir)
            pending_tracker.add_decision("ثانٍ", runs_dir=tmpdir)
            pending_tracker.resolve_decision(first["id"],
                                             runs_dir=tmpdir)
            self.assertEqual(len(pending_tracker.list_pending(tmpdir)),
                             1)
            resolved = pending_tracker.list_decisions(
                tmpdir, status="resolved")
            self.assertEqual(len(resolved), 1)
            self.assertEqual(resolved[0]["id"], first["id"])

    def test_list_bad_status_raises_arabic(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            with self.assertRaises(pending_tracker.PendingTrackerError) \
                    as caught:
                pending_tracker.list_decisions(tmpdir, status="done")
            self.assertIn("حالة غير صالحة", str(caught.exception))

    def test_resolve_marks_resolved(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            item = pending_tracker.add_decision("قرار", runs_dir=tmpdir)
            resolved = pending_tracker.resolve_decision(
                item["id"], runs_dir=tmpdir,
                now="2026-11-29T14:00:00+02:00")
            self.assertEqual(resolved["status"], "resolved")
            self.assertEqual(resolved["resolved_at"],
                             "2026-11-29T14:00:00+02:00")
            self.assertEqual(pending_tracker.list_pending(tmpdir), [])

    def test_resolve_unknown_raises_arabic(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            with self.assertRaises(pending_tracker.PendingTrackerError) \
                    as caught:
                pending_tracker.resolve_decision("dec-999",
                                                 runs_dir=tmpdir)
            self.assertIn("غير موجود", str(caught.exception))

    def test_resolve_twice_raises_arabic(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            item = pending_tracker.add_decision("قرار", runs_dir=tmpdir)
            pending_tracker.resolve_decision(item["id"],
                                             runs_dir=tmpdir)
            with self.assertRaises(pending_tracker.PendingTrackerError) \
                    as caught:
                pending_tracker.resolve_decision(item["id"],
                                                 runs_dir=tmpdir)
            self.assertIn("محلول أصلًا", str(caught.exception))

    def test_persists_json_schema(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            pending_tracker.add_decision("قرار", runs_dir=tmpdir)
            with open(pending_tracker.tracker_path(tmpdir),
                      encoding="utf-8") as fh:
                data = json.load(fh)
            self.assertEqual(data["schema_version"], 1)
            self.assertEqual(len(data["items"]), 1)


class TestRemindDue(unittest.TestCase):
    def test_reminds_due_item_once(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            item = pending_tracker.add_decision(
                "نموذج الربح", due="2026-11-29", runs_dir=tmpdir)
            result = pending_tracker.remind_due(
                tmpdir, now="2026-11-29T13:00:00+02:00")
            self.assertEqual(result["reminded"], [item["id"]])
            self.assertEqual(result["due"], [item["id"]])
            self.assertTrue(notify_lib.was_notified(
                "pending-decision:%s" % item["id"],
                runs_dir=tmpdir))
            # التشغيل الثاني: لا إعادة تذكير.
            again = pending_tracker.remind_due(
                tmpdir, now="2026-11-29T13:00:00+02:00")
            self.assertEqual(again["reminded"], [])
            self.assertEqual(again["due"], [item["id"]])

    def test_future_due_not_reminded(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            pending_tracker.add_decision(
                "لاحقًا", due="2026-12-05", runs_dir=tmpdir)
            result = pending_tracker.remind_due(
                tmpdir, now="2026-11-29T13:00:00+02:00")
            self.assertEqual(result["reminded"], [])
            self.assertEqual(result["due"], [])

    def test_no_due_not_reminded(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            pending_tracker.add_decision("بلا موعد", runs_dir=tmpdir)
            result = pending_tracker.remind_due(
                tmpdir, now="2026-11-29T13:00:00+02:00")
            self.assertEqual(result["reminded"], [])

    def test_resolved_item_not_reminded(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            item = pending_tracker.add_decision(
                "محلول", due="2026-11-29", runs_dir=tmpdir)
            pending_tracker.resolve_decision(item["id"],
                                             runs_dir=tmpdir)
            result = pending_tracker.remind_due(
                tmpdir, now="2026-11-29T13:00:00+02:00")
            self.assertEqual(result["reminded"], [])
            self.assertEqual(result["due"], [])

    def test_injected_notify_fn_is_used(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            item = pending_tracker.add_decision(
                "قرار", due="2026-11-29", runs_dir=tmpdir)
            calls = []

            def fake_notify(key, message, channel, runs_dir):
                calls.append((key, message, channel))
                return True

            result = pending_tracker.remind_due(
                tmpdir, now="2026-11-29T13:00:00+02:00",
                notify_fn=fake_notify)
            self.assertEqual(result["reminded"], [item["id"]])
            self.assertEqual(len(calls), 1)
            self.assertEqual(calls[0][0],
                             "pending-decision:%s" % item["id"])
            self.assertIn("قرار", calls[0][1])


class TestFormat(unittest.TestCase):
    def test_format_empty_list(self):
        self.assertEqual(pending_tracker.format_list([]),
                         "لا قرارات معلّقة — المتعقّب فارغ.")

    def test_format_decision(self):
        text = pending_tracker.format_decision(
            {"id": "dec-001", "title": "كلمة سر",
             "status": "pending", "due": "2026-11-30",
             "detail": "حساب Yahoo"})
        self.assertIn("[dec-001] كلمة سر — معلّق", text)
        self.assertIn("الموعد: 2026-11-30", text)
        self.assertIn("حساب Yahoo", text)


    def test_tracker_file_is_0600(self):
        # mkstemp ينشئ 0600؛ لا قفل لاحق صامت الفشل (2026-12-24).
        with tempfile.TemporaryDirectory() as runs_dir:
            pending_tracker.add_decision("قرار", runs_dir=runs_dir)
            path = pending_tracker.tracker_path(runs_dir)
            self.assertEqual(
                stat.S_IMODE(os.stat(path).st_mode), 0o600)

if __name__ == "__main__":
    unittest.main()
