#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات تذكير ما قبل الموعد — جولة Ibrahim (v0.1.67)،
المرحلة 7.

كلها على فحص حارس وهمي وتنبيه سجل حقيقي في مجلد runs
مؤقت؛ بلا شبكة وبلا نشر.
"""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import notify as notify_lib
from lib import prepublish_reminder
from lib import publish_guard


FAKE_ASSET = {"platform": "facebook", "video": "video.mp4"}


def _ok_check(asset):
    return {"ok": True, "platform": "facebook",
            "checks": ["scope", "asset", "caption", "limits"]}


def _rejecting_check(asset):
    raise publish_guard.PublishGuardError(
        "ملف الفيديو غير موجود: video.mp4")


class TestChecklist(unittest.TestCase):
    def test_ten_items(self):
        self.assertEqual(len(prepublish_reminder.checklist_items()),
                         10)

    def test_named_four_present(self):
        text = prepublish_reminder.checklist_text()
        for title in ("الهوك", "الوضوح", "الكابشن", "أول تعليق"):
            self.assertIn(title, text)
        self.assertIn("قائمة فحص المشاهد قبل النشر:", text)


class TestNormalizeSlot(unittest.TestCase):
    def test_string_slot(self):
        slot = prepublish_reminder.normalize_slot("21:00")
        self.assertEqual(slot, {"time": "21:00", "routine": None,
                                "label": "21:00"})

    def test_dict_slot(self):
        slot = prepublish_reminder.normalize_slot(
            {"time": "09:00", "routine": "qisas-morning-publish",
             "label": "النشر الصباحي"})
        self.assertEqual(slot["routine"], "qisas-morning-publish")
        self.assertEqual(slot["label"], "النشر الصباحي")

    def test_bad_time_raises_arabic(self):
        with self.assertRaises(
                prepublish_reminder.PrepublishReminderError) \
                as caught:
            prepublish_reminder.normalize_slot("25:00")
        self.assertIn("صيغة موعد غير صالحة", str(caught.exception))


class TestRemind(unittest.TestCase):
    def test_prints_checklist_and_ok_asset(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            result = prepublish_reminder.remind(
                {"time": "21:00", "routine": "novel-daily-chapter",
                 "label": "فصل الرواية اليومي"},
                asset=FAKE_ASSET, runs_dir=tmpdir,
                now="2026-11-29T20:00:00+02:00",
                check_fn=_ok_check)
            self.assertTrue(result["notified"])
            self.assertTrue(result["asset_status"]["checked"])
            self.assertTrue(result["asset_status"]["ok"])
            self.assertEqual(result["due"],
                             "2026-11-29T21:00:00+02:00")
            text = result["text"]
            for title in ("الهوك", "الوضوح", "الكابشن",
                          "أول تعليق"):
                self.assertIn(title, text)
            self.assertIn("حالة الأصول: سليمة", text)
            self.assertIn("فصل الرواية اليومي", text)

    def test_reminds_once_per_slot_per_day(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            slot = {"time": "21:00",
                    "routine": "novel-daily-chapter",
                    "label": "فصل الرواية اليومي"}
            first = prepublish_reminder.remind(
                slot, asset=FAKE_ASSET, runs_dir=tmpdir,
                now="2026-11-29T20:00:00+02:00",
                check_fn=_ok_check)
            second = prepublish_reminder.remind(
                slot, asset=FAKE_ASSET, runs_dir=tmpdir,
                now="2026-11-29T20:30:00+02:00",
                check_fn=_ok_check)
            self.assertTrue(first["notified"])
            self.assertFalse(second["notified"])
            self.assertTrue(notify_lib.was_notified(
                first["notify_key"], runs_dir=tmpdir))
            # اليوم التالي: تذكير جديد مسموح.
            third = prepublish_reminder.remind(
                slot, asset=FAKE_ASSET, runs_dir=tmpdir,
                now="2026-11-30T20:00:00+02:00",
                check_fn=_ok_check)
            self.assertTrue(third["notified"])

    def test_rejected_asset_reported_in_text(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            result = prepublish_reminder.remind(
                "21:00", asset=FAKE_ASSET, runs_dir=tmpdir,
                now="2026-11-29T20:00:00+02:00",
                check_fn=_rejecting_check)
            self.assertTrue(result["notified"])
            self.assertTrue(result["asset_status"]["checked"])
            self.assertFalse(result["asset_status"]["ok"])
            self.assertIn("ملف الفيديو غير موجود",
                          result["asset_status"]["error"])
            self.assertIn("حالة الأصول: مرفوضة", result["text"])
            self.assertIn("ملف الفيديو غير موجود", result["text"])

    def test_no_asset_means_unchecked(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            result = prepublish_reminder.remind(
                "09:00", runs_dir=tmpdir,
                now="2026-11-29T08:00:00+02:00",
                check_fn=_ok_check)
            self.assertFalse(result["asset_status"]["checked"])
            self.assertIn("بلا أصل محدد", result["text"])

    def test_format_reminder_standalone(self):
        text = prepublish_reminder.format_reminder({
            "slot": {"time": "15:00", "label": "أعلى شورت"},
            "due": "2026-11-29T15:00:00+02:00",
            "asset_status": {"checked": False,
                             "reason": "بلا أصل محدد"},
            "checklist": prepublish_reminder.checklist_items(),
        })
        self.assertIn("تذكير قبل موعد النشر: أعلى شورت (15:00)",
                      text)
        self.assertIn("الهوك", text)
        self.assertIn("حالة الأصول: بلا أصل محدد", text)

    def test_real_guard_check_used_by_default(self):
        # الفحص الافتراضي هو publish_guard.check فعلًا:
        # أصل بملف غائب يُرفض برسالة الحارس العربية.
        with tempfile.TemporaryDirectory() as tmpdir:
            asset = {"platform": "facebook",
                     "video": os.path.join(tmpdir, "nope.mp4"),
                     "caption": "قصة مؤثرة عن الصبر.",
                     "image": os.path.join(tmpdir, "nope.jpg")}
            result = prepublish_reminder.remind(
                "21:00", asset=asset, runs_dir=tmpdir,
                now="2026-11-29T20:00:00+02:00")
            self.assertFalse(result["asset_status"]["ok"])
            self.assertIn("غير موجود",
                          result["asset_status"]["error"])


class TestAudit20261229(unittest.TestCase):
    """عيوب تدقيق 29 ديسمبر 2026 في التذكير."""

    def test_same_routine_two_slots_both_notified(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            morning = prepublish_reminder.remind(
                {"time": "09:00", "routine": "qisas-publish",
                 "label": "الصباحي"},
                runs_dir=tmpdir,
                now="2026-11-29T08:00:00+02:00",
                check_fn=_ok_check)
            evening = prepublish_reminder.remind(
                {"time": "20:30", "routine": "qisas-publish",
                 "label": "المسائي"},
                runs_dir=tmpdir,
                now="2026-11-29T19:00:00+02:00",
                check_fn=_ok_check)
            self.assertTrue(morning["notified"])
            self.assertTrue(evening["notified"])
            self.assertNotEqual(morning["notify_key"],
                                evening["notify_key"])
            # نفس الموعد بصيغة 9:00: مفتاح واحد، لا تكرار
            again = prepublish_reminder.remind(
                {"time": "9:00", "routine": "qisas-publish",
                 "label": "الصباحي"},
                runs_dir=tmpdir,
                now="2026-11-29T08:30:00+02:00",
                check_fn=_ok_check)
            self.assertFalse(again["notified"])

    def test_late_reminder_marked_late(self):
        sent = []
        def fake_notify(key, message, channel, runs_dir):
            sent.append(message)
            return True
        with tempfile.TemporaryDirectory() as tmpdir:
            result = prepublish_reminder.remind(
                {"time": "21:00", "routine": "novel",
                 "label": "فصل الرواية"},
                runs_dir=tmpdir,
                now="2026-11-29T21:25:00+02:00",
                check_fn=_ok_check, notify_fn=fake_notify)
            self.assertTrue(result["late"])
            self.assertEqual(result["minutes_late"], 25)
            self.assertIn("تنبيه تأخر", result["text"])
            self.assertIn("تذكير متأخر", sent[0])
            early = prepublish_reminder.remind(
                {"time": "21:00", "routine": "novel",
                 "label": "فصل الرواية"},
                runs_dir=tmpdir,
                now="2026-11-30T20:00:00+02:00",
                check_fn=_ok_check, notify_fn=fake_notify)
            self.assertFalse(early["late"])
            self.assertEqual(early["minutes_late"], 0)

    def test_notify_none_is_not_sent(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            result = prepublish_reminder.remind(
                "21:00", runs_dir=tmpdir,
                now="2026-11-29T20:00:00+02:00",
                check_fn=_ok_check,
                notify_fn=lambda *args: None)
            self.assertFalse(result["notified"])
            self.assertTrue(result["notify_unproven"])



if __name__ == "__main__":
    unittest.main()
