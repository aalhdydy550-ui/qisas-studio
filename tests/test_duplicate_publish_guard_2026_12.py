#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""حارس منع نشر مكرر فيسبوك (درس «الحلاق» 27 ديسمبر 2026).

«الحلاق» نُشر مرتين 22:33 بفارق 4 ثوانٍ لأن بطاقتين
معلّقتين نُفذتا، وانقسمت مشاهداته 263+235. الحارس داخل
publish_readiness (بلا أمر جديد وبلا اتصال حي): عنوان/هوك
الموعد يُقارَن بقائمة منشورات الصفحة اليوم المحقونة،
فالتطابق duplicate_blocked يحظر فتح بطاقة/نشر ثانٍ
ويُسجَّل بالسبب، وتعذّر القائمة «غير متاح» بعدّاد None
لا صفرًا ولا حظر.
"""
import json
import os
import sys
import tempfile
import unittest
from datetime import datetime
from zoneinfo import ZoneInfo

sys.path.insert(
    0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import prepublish_reminder
from lib import publish_readiness as readiness

CAIRO = ZoneInfo("Africa/Cairo")
# مساء 27 ديسمبر 2026 قبل موعد 20:30 بهامش فوق حد بطاقة
# الموافقة (120 دقيقة) فلا حاجب آخر يخفي حكم المكرر.
NOW = datetime(2026, 12, 27, 18, 0, tzinfo=CAIRO)
HOOK = "حلاق رفض ياخد أجرته من يتيم وبكى قدام الزبائن؟"
CAPTION = HOOK + "\nتفتكر عمل الصح؟ #قصص_وعبر"


def _spec(root, **overrides):
    video = os.path.join(root, "video.mp4")
    with open(video, "wb") as fh:
        fh.write(b"x" * 16)
    spec = {
        "slot": "مسائي",
        "planned": "20:30",
        "platform": "facebook",
        "title": "الحلاق",
        "hook": HOOK,
        "script_text": "نص القصة المجمّد كاملًا",
        "required_files": [video],
        "caption": CAPTION,
    }
    spec.update(overrides)
    return spec


def _ok_omar(script):
    return "/recordings/omar-original.wav"


def _ok_session(platform):
    return {"ok": True, "detail": "جلسة متاحة"}


def _run(root, spec, **kwargs):
    kwargs.setdefault("omar_fn", _ok_omar)
    kwargs.setdefault("session_probe", _ok_session)
    return readiness.check_readiness(spec, now=NOW, **kwargs)


class TestDuplicateBlocked(unittest.TestCase):
    def test_same_title_today_blocks_card_and_publish(self):
        with tempfile.TemporaryDirectory() as root:
            result = _run(root, _spec(root), todays_posts=[
                {"id": "1221", "title": "الحلاق",
                 "published_at": "2026-12-27 22:33:00"}])
            self.assertFalse(result["ready"])
            self.assertEqual(result["status"], "not_ready")
            self.assertIn(
                "duplicate_blocked",
                [c["reason_code"] for c in result["blockers"]])
            guard = result["duplicate_guard"]
            self.assertEqual(guard["status"],
                             "duplicate_blocked")
            self.assertTrue(guard["blocked"])
            self.assertEqual(guard["matched"]["id"], "1221")
            self.assertIn("duplicate_blocked",
                          result["lateness_record"]["reason"])
            plan = result["schedule_plan"]
            self.assertFalse(plan["needs_card"])
            self.assertEqual(plan["verdict"],
                             "duplicate_blocked")

    def test_hook_inside_caption_despite_decoration(self):
        # تشكيل وترقيم وهاشتاج لا تُفلت المكرر: الهوك نفسه
        # داخل كابشن منشور اليوم بزخرفة سطحية.
        posts = [{"id": "1222",
                  "caption": "حَلّاق رفض ياخد أجرته من يتيم، "
                             "وبكى قدام الزبائن؟! "
                             "#قصص_وعبر\nتفتكر عمل الصح؟",
                  "published_at": "2026-12-27T20:30:00+02:00"}]
        with tempfile.TemporaryDirectory() as root:
            result = _run(root, _spec(root, title=""),
                          todays_posts=posts)
            self.assertTrue(
                result["duplicate_guard"]["blocked"],
                result["detail_ar"])
            self.assertEqual(
                result["duplicate_guard"]["matched"]
                ["candidate_kind"], "hook")

    def test_scheduled_duplicate_today_blocks_second_card(self):
        # أصل الدرس بطاقتان معلّقتان: مجدول اليوم بنفس
        # الهوك يحظر إنشاء مجدول ثانٍ قبل أن يُنشر أيهما.
        plan = readiness.approval_card_plan(
            {"platform": "facebook", "planned": "20:30",
             "hook": HOOK,
             "todays_posts": [
                 {"id": "1223", "hook": HOOK,
                  "status": "scheduled",
                  "published_at": "2026-12-27 20:30:00"}]},
            now=NOW)
        self.assertFalse(plan["needs_card"])
        self.assertEqual(plan["verdict"], "duplicate_blocked")
        self.assertIn("مجدولًا", plan["detail_ar"])

    def test_blocked_is_logged_with_reason(self):
        with tempfile.TemporaryDirectory() as root:
            log = os.path.join(root, "lateness.jsonl")
            result = _run(root, _spec(root), todays_posts=[
                {"title": "الحلاق",
                 "published_at": "2026-12-27"}])
            self.assertEqual(
                readiness.log_readiness(result, log), log)
            with open(log, encoding="utf-8") as fh:
                row = json.loads(fh.readline())
            self.assertIn("duplicate_blocked", row["blockers"])
            self.assertEqual(
                row["duplicate_guard"]["status"],
                "duplicate_blocked")
            self.assertIn("duplicate_blocked", row["reason"])


class TestDuplicateClear(unittest.TestCase):
    def test_different_posts_today_clear(self):
        with tempfile.TemporaryDirectory() as root:
            result = _run(root, _spec(root), todays_posts=[
                {"title": "القاضي",
                 "published_at": "2026-12-27 09:00:00"},
                {"caption": "تاجر خسر كل ماله في ليلة واحدة؟",
                 "published_at": "2026-12-27 15:00:00"}])
            self.assertTrue(result["ready"],
                            result["detail_ar"])
            guard = result["duplicate_guard"]
            self.assertEqual(guard["status"], "clear")
            self.assertEqual(guard["checked_count"], 2)

    def test_same_title_yesterday_does_not_block(self):
        with tempfile.TemporaryDirectory() as root:
            result = _run(root, _spec(root), todays_posts=[
                {"title": "الحلاق", "hook": HOOK,
                 "published_at": "2026-12-26 20:30:00"}])
            self.assertTrue(result["ready"],
                            result["detail_ar"])
            self.assertEqual(
                result["duplicate_guard"]["checked_count"], 0)

    def test_empty_list_is_real_zero_clear(self):
        with tempfile.TemporaryDirectory() as root:
            result = _run(root, _spec(root), todays_posts=[])
            self.assertTrue(result["ready"],
                            result["detail_ar"])
            guard = result["duplicate_guard"]
            self.assertEqual(guard["status"], "clear")
            self.assertEqual(guard["checked_count"], 0)

    def test_own_scheduled_post_is_not_duplicate(self):
        with tempfile.TemporaryDirectory() as root:
            result = _run(
                root,
                _spec(root, scheduled_post_id="1224"),
                todays_posts=[
                    {"id": "1224", "title": "الحلاق",
                     "hook": HOOK, "status": "scheduled",
                     "published_at": "2026-12-27 20:30:00"}])
            self.assertTrue(result["ready"],
                            result["detail_ar"])
            self.assertEqual(
                result["duplicate_guard"]["status"], "clear")

    def test_deleted_post_does_not_block(self):
        guard = readiness.duplicate_today_guard(
            {"platform": "facebook", "title": "الحلاق"},
            todays_posts=[{"title": "الحلاق",
                           "status": "deleted",
                           "published_at": "2026-12-27"}],
            now=NOW)
        self.assertEqual(guard["status"], "clear")

    def test_generic_word_inside_other_caption_no_block(self):
        # حدّ مقصود: «الحلاق» كلمة واحدة داخل كابشن قصة
        # أخرى لا تحظر؛ مساواتها لعنوان منشور تحظر (أعلاه).
        guard = readiness.duplicate_today_guard(
            {"platform": "facebook", "title": "الحلاق"},
            todays_posts=[{
                "caption": "رجل زار الحلاق قبل فرحه بيوم؟",
                "published_at": "2026-12-27"}],
            now=NOW)
        self.assertEqual(guard["status"], "clear")


class TestDuplicateUnavailable(unittest.TestCase):
    def test_no_list_unavailable_not_zero_not_blocked(self):
        with tempfile.TemporaryDirectory() as root:
            result = _run(root, _spec(root))
            self.assertTrue(result["ready"],
                            result["detail_ar"])
            guard = result["duplicate_guard"]
            self.assertEqual(guard["status"], "unavailable")
            self.assertIsNone(guard["checked_count"])
            self.assertFalse(guard["blocked"])
            check = [c for c in result["checks"]
                     if c["name"] == "duplicate_today"][0]
            self.assertTrue(check["ok"])
            self.assertTrue(check["advisory"])
            self.assertIn("غير متاح", check["detail_ar"])
            self.assertIn("لا صفرًا", check["detail_ar"])

    def test_failing_source_unavailable_not_blocked(self):
        def source():
            raise RuntimeError("قراءة الصفحة تعذرت")

        with tempfile.TemporaryDirectory() as root:
            result = _run(root, _spec(root),
                          todays_posts=source)
            self.assertTrue(result["ready"],
                            result["detail_ar"])
            guard = result["duplicate_guard"]
            self.assertEqual(guard["status"], "unavailable")
            self.assertIsNone(guard["checked_count"])
            self.assertIn("قراءة الصفحة تعذرت",
                          guard["detail_ar"])

    def test_malformed_list_unavailable_not_blocked(self):
        guard = readiness.duplicate_today_guard(
            {"platform": "facebook", "hook": HOOK},
            todays_posts="الحلاق", now=NOW)
        self.assertEqual(guard["status"], "unavailable")
        self.assertIsNone(guard["checked_count"])
        self.assertFalse(guard["blocked"])

    def test_no_title_or_hook_unavailable(self):
        guard = readiness.duplicate_today_guard(
            {"platform": "facebook"},
            todays_posts=[{"title": "الحلاق"}], now=NOW)
        self.assertEqual(guard["status"], "unavailable")
        self.assertIn("غير متاح", guard["detail_ar"])

    def test_non_facebook_not_applicable(self):
        guard = readiness.duplicate_today_guard(
            {"platform": "tiktok", "title": "الحلاق"},
            todays_posts=[{"title": "الحلاق"}], now=NOW)
        self.assertEqual(guard["status"], "not_applicable")
        self.assertFalse(guard["blocked"])


class TestDuplicateWiring(unittest.TestCase):
    """حارس توصيل: الحارس موصول بفحص الجاهزية وبمستهلكه
    الإنتاجي وبخطة البطاقة، بلا أمر جديد وبلا اتصال حي."""

    def test_readiness_for_slot_forwards_todays_posts(self):
        with tempfile.TemporaryDirectory() as root:
            spec = _spec(root)
            del spec["slot"], spec["planned"]
            result = prepublish_reminder.readiness_for_slot(
                {"time": "20:30", "label": "مسائي"}, spec,
                now=NOW, omar_fn=_ok_omar,
                session_probe=_ok_session,
                todays_posts=[{"title": "الحلاق",
                               "published_at":
                                   "2026-12-27 22:33:00"}])
            self.assertFalse(result["ready"])
            self.assertEqual(
                result["duplicate_guard"]["status"],
                "duplicate_blocked")
            self.assertFalse(
                result["schedule_plan"]["needs_card"])

    def test_spec_carried_list_also_guards(self):
        with tempfile.TemporaryDirectory() as root:
            spec = _spec(root, todays_posts=[
                {"hook": HOOK,
                 "published_at": "2026-12-27"}])
            result = _run(root, spec)
            self.assertTrue(
                result["duplicate_guard"]["blocked"])

    def test_check_present_in_every_readiness_result(self):
        with tempfile.TemporaryDirectory() as root:
            result = _run(root, _spec(root), todays_posts=[])
            self.assertIn(
                "duplicate_today",
                [c["name"] for c in result["checks"]])
            self.assertIn("duplicate_guard", result)
            self.assertIn("duplicate_guard",
                          result["schedule_plan"])

    def test_no_live_network_inside_guard_module(self):
        path = os.path.join(
            os.path.dirname(os.path.dirname(
                os.path.abspath(__file__))),
            "lib", "publish_readiness.py")
        with open(path, encoding="utf-8") as fh:
            source = fh.read()
        for forbidden in ("import requests", "urllib",
                          "import socket", "http.client",
                          "facebook.com"):
            self.assertNotIn(forbidden, source)


if __name__ == "__main__":
    unittest.main()
