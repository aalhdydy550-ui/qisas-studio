#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""فحص جاهزية قبل الموعد (درس تأخر 25 ديسمبر 2026).

حاتم 16:18 بدل 15:00 ورجع مراته 20:51 بدل 20:30:
العائق اكتُشف عند الموعد. الفحص قبل الموعد بـ45 دقيقة:
تسجيل عمر مطابق، حزمة كاملة، كابشنات بلا «اكتب 1 أو 2»،
جلسة نشر متاحة — وكل تعثر سجل بصيغة publish_lateness.
بلا نشر فعلي وبلا شبكة (مجسّات محقونة).
"""
import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

sys.path.insert(
    0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import prepublish_reminder
from lib import publish_readiness as readiness
from lib import self_improvement

CAIRO = ZoneInfo("Africa/Cairo")
# قبل موعد 15:00 بـ135 دقيقة — فوق هامش بطاقة الموافقة
# الآمن (120) الذي فرضه تأخر 27 ديسمبر 2026.
NOW = datetime(2026, 12, 26, 12, 45, tzinfo=CAIRO)
CLEAN_CAPTION = "رجل باع بيته عشان ينقذ أخوه. تفتكر عمل الصح؟"


def _spec(root, **overrides):
    video = os.path.join(root, "video.mp4")
    caption = os.path.join(root, "caption.txt")
    for path in (video, caption):
        with open(path, "wb") as fh:
            fh.write(b"x" * 16)
    spec = {
        "slot": "أعلى شورت",
        "planned": "15:00",
        "platform": "facebook",
        "script_text": "نص القصة المجمّد كاملًا",
        "required_files": [video, caption],
        "caption": CLEAN_CAPTION,
    }
    spec.update(overrides)
    return spec


def _ok_omar(script):
    return "/recordings/omar-original.wav"


def _ok_session(platform):
    return {"ok": True, "detail": "جلسة متاحة"}


class TestReadinessSuccess(unittest.TestCase):
    def test_ready_when_all_conditions_satisfied(self):
        with tempfile.TemporaryDirectory() as root:
            result = readiness.check_readiness(
                _spec(root), now=NOW, omar_fn=_ok_omar,
                session_probe=_ok_session)
            self.assertTrue(result["ready"])
            self.assertEqual(result["status"], "ready")
            self.assertEqual(result["minutes_until"], 135)
            self.assertIsNone(result["lateness_record"])
            self.assertTrue(all(
                c["ok"] for c in result["checks"]))

    def test_reminder_consumer_merges_slot(self):
        with tempfile.TemporaryDirectory() as root:
            spec = _spec(root)
            del spec["slot"], spec["planned"]
            result = prepublish_reminder.readiness_for_slot(
                {"time": "15:00", "label": "أعلى شورت"}, spec,
                now=NOW, omar_fn=_ok_omar,
                session_probe=_ok_session)
            self.assertTrue(result["ready"])
            self.assertEqual(result["planned"], "15:00")


class TestReadinessFailures(unittest.TestCase):
    def _run(self, root, spec, **kwargs):
        kwargs.setdefault("omar_fn", _ok_omar)
        kwargs.setdefault("session_probe", _ok_session)
        return readiness.check_readiness(spec, now=NOW, **kwargs)

    def test_missing_omar_recording_blocks(self):
        with tempfile.TemporaryDirectory() as root:
            result = self._run(
                root, _spec(root), omar_fn=lambda script: None)
            self.assertFalse(result["ready"])
            self.assertEqual(result["status"], "not_ready")
            self.assertIn(
                "omar_recording_missing",
                [c["reason_code"] for c in result["blockers"]])
            record = result["lateness_record"]
            self.assertEqual(record["actual"], None)
            self.assertIn("عمر", record["reason"])

    def test_no_script_is_fail_closed(self):
        with tempfile.TemporaryDirectory() as root:
            result = self._run(root, _spec(root, script_text=""))
            self.assertFalse(result["ready"])
            self.assertIn(
                "omar_script_missing",
                [c["reason_code"] for c in result["blockers"]])

    def test_incomplete_pack_blocks(self):
        with tempfile.TemporaryDirectory() as root:
            spec = _spec(root, required_files=[
                os.path.join(root, "video.mp4"),
                os.path.join(root, "missing-tiktok.mp4")])
            result = self._run(root, spec)
            self.assertFalse(result["ready"])
            self.assertIn(
                "pack_incomplete",
                [c["reason_code"] for c in result["blockers"]])
            self.assertIn("missing-tiktok.mp4",
                          result["lateness_record"]["reason"])

    def test_dilemma_caption_blocks_all_variants(self):
        for caption in (
                "اكتب 1 أو 2 في التعليقات",
                "اكتب ١ أو ٢",
                "اختار 2 ولا 1؟",
                "قصة مؤثرة. 1 أو 2؟"):
            with tempfile.TemporaryDirectory() as root:
                result = self._run(
                    root, _spec(root, caption=caption))
                self.assertFalse(result["ready"], caption)
                self.assertIn(
                    "caption_invalid",
                    [c["reason_code"]
                     for c in result["blockers"]], caption)

    def test_open_question_caption_passes(self):
        self.assertIsNone(readiness.caption_dilemma(CLEAN_CAPTION))

    def test_session_unavailable_blocks_with_reason(self):
        def probe(platform):
            raise RuntimeError("توكن منتهٍ — أعد الربط من الهاتف")

        with tempfile.TemporaryDirectory() as root:
            result = self._run(root, _spec(root),
                               session_probe=probe)
            self.assertFalse(result["ready"])
            self.assertIn("توكن منتهٍ",
                          result["lateness_record"]["reason"])

    def test_youtube_default_session_is_unproven_not_assumed(self):
        # بلا مصدر محقون: «غير متاح» صراحة بالسبب عبر
        # as_session_probe(None) — لا استثناء ولا افتراض
        # نجاح، ولا مفتاح API/توكن قديم يثبت الجلسة.
        with tempfile.TemporaryDirectory() as root:
            result = readiness.check_readiness(
                _spec(root, platform="youtube"), now=NOW,
                omar_fn=_ok_omar)
            self.assertFalse(result["ready"])
            self.assertIn(
                "session_unavailable",
                [c["reason_code"] for c in result["blockers"]])
            self.assertIn("غير متاح",
                          result["lateness_record"]["reason"])
            self.assertIn("لا مصدر فحص موثوق محقون",
                          result["lateness_record"]["reason"])

    def test_youtube_browser_check_source_proves_session(self):
        # نقطة الحقن: browser_check لحظي قبل الموعد عبر
        # readiness_for_slot يثبت الجلسة بدليل مكتمل.
        def source():
            return {"kind": "browser_check",
                    "authenticated": True,
                    "handle": "@zoozka-o3f",
                    "evidence": "صفحة القناة مفتوحة مسجلة",
                    "checked_at": "2026-12-26 14:00"}

        with tempfile.TemporaryDirectory() as root:
            spec = _spec(root, platform="youtube")
            del spec["slot"], spec["planned"]
            result = prepublish_reminder.readiness_for_slot(
                {"time": "15:00", "label": "شورت يوتيوب"},
                spec, now=NOW, omar_fn=_ok_omar,
                youtube_session_source=source)
            self.assertTrue(result["ready"], result["detail_ar"])
            session = [c for c in result["checks"]
                       if c["name"] == "publish_session"][0]
            self.assertIn("مثبتة بدليل browser_check",
                          session["detail_ar"])

    def test_youtube_api_key_source_never_authenticates(self):
        # مفتاح Data API للبيانات العامة فقط: مصدر يدّعي
        # authenticated به مرفوض بالاسم، لا جلسة مثبتة.
        def source():
            return {"kind": "api_key",
                    "authenticated": True,
                    "handle": "@zoozka-o3f",
                    "evidence": "مفتاح API يعمل"}

        with tempfile.TemporaryDirectory() as root:
            result = readiness.check_readiness(
                _spec(root, platform="youtube"), now=NOW,
                omar_fn=_ok_omar,
                youtube_session_source=source)
            self.assertFalse(result["ready"])
            self.assertIn("غير متاح",
                          result["lateness_record"]["reason"])
            self.assertIn("مصدر فحص غير موثوق",
                          result["lateness_record"]["reason"])

    def test_late_check_named_even_when_conditions_ok(self):
        with tempfile.TemporaryDirectory() as root:
            result = readiness.check_readiness(
                _spec(root),
                now=datetime(2026, 12, 26, 14, 50, tzinfo=CAIRO),
                omar_fn=_ok_omar, session_probe=_ok_session)
            self.assertFalse(result["ready"])
            self.assertEqual(result["status"], "late_check")
            self.assertEqual(result["minutes_until"], 10)

    def test_invalid_planned_is_unknown_fail_closed(self):
        with tempfile.TemporaryDirectory() as root:
            result = self._run(root, _spec(root, planned="25:99"))
            self.assertFalse(result["ready"])
            self.assertEqual(result["status"], "unknown")

    def test_lateness_record_feeds_publish_lateness(self):
        with tempfile.TemporaryDirectory() as root:
            result = self._run(
                root, _spec(root), omar_fn=lambda script: None)
            measured = self_improvement.publish_lateness(
                [result["lateness_record"]])
            self.assertEqual(measured["counts"]["missed"], 1)
            self.assertEqual(measured["reason_missing"], 0)
            self.assertIn(
                "عمر", measured["slots"][0]["reason"])

    def test_log_writes_jsonl_only_on_block(self):
        with tempfile.TemporaryDirectory() as root:
            log = os.path.join(root, "logs", "lateness.jsonl")
            blocked = self._run(
                root, _spec(root), omar_fn=lambda script: None)
            self.assertEqual(
                readiness.log_readiness(blocked, log), log)
            with open(log, encoding="utf-8") as fh:
                rows = [json.loads(line) for line in fh]
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["planned"], "15:00")
            self.assertEqual(rows[0]["actual"], None)
            self.assertIn("omar_recording_missing",
                          rows[0]["blockers"])
            ready = self._run(root, _spec(root))
            self.assertIsNone(
                readiness.log_readiness(ready, log))
            with open(log, encoding="utf-8") as fh:
                self.assertEqual(len(fh.readlines()), 1)


class TestTiktokRouteTokenBlocker(unittest.TestCase):
    """حاجب توكن تيك توك (26 ديسمبر 2026): الرفع الفعلي
    من متصفح صاحب الحساب، فغياب توكن API لا يحجب."""

    def _no_token(self, platform):
        return {"platform": platform, "saved": None,
                "age_days": None, "max_days": 1,
                "stale": None,
                "message": "لا يوجد ملف توكن لـ تيك توك"}

    def test_tiktok_browser_default_no_token_not_blocked(self):
        with tempfile.TemporaryDirectory() as root:
            orig = readiness.social_publish_lib \
                .check_token_freshness
            readiness.social_publish_lib \
                .check_token_freshness = self._no_token
            try:
                result = readiness.check_readiness(
                    _spec(root, platform="tiktok"), now=NOW,
                    omar_fn=_ok_omar)
            finally:
                readiness.social_publish_lib \
                    .check_token_freshness = orig
            self.assertTrue(result["ready"],
                            result["detail_ar"])
            session = [c for c in result["checks"]
                       if c["name"] == "publish_session"][0]
            self.assertTrue(session["advisory"])
            self.assertIn("لا توكن API مطلوب",
                          session["detail_ar"])
            self.assertIn("تُثبت لحظة الرفع",
                          session["detail_ar"])

    def test_tiktok_api_route_token_still_blocks(self):
        with tempfile.TemporaryDirectory() as root:
            orig = readiness.social_publish_lib \
                .check_token_freshness
            readiness.social_publish_lib \
                .check_token_freshness = self._no_token
            try:
                result = readiness.check_readiness(
                    _spec(root, platform="tiktok",
                          publish_route="api"),
                    now=NOW, omar_fn=_ok_omar)
            finally:
                readiness.social_publish_lib \
                    .check_token_freshness = orig
            self.assertFalse(result["ready"])
            self.assertIn(
                "session_unavailable",
                [c["reason_code"] for c in result["blockers"]])

    def test_unknown_route_fail_closed(self):
        with tempfile.TemporaryDirectory() as root:
            result = readiness.check_readiness(
                _spec(root, platform="tiktok",
                      publish_route="carrier-pigeon"),
                now=NOW, omar_fn=_ok_omar)
            self.assertFalse(result["ready"])
            self.assertIn(
                "publish_route_unknown",
                [c["reason_code"] for c in result["blockers"]])


class TestApprovalCardLead(unittest.TestCase):
    """درس 27 ديسمبر 2026: فيسبوك 09:00 نُشر 10:52؛
    الرندر 5 دقائق وبطاقتا الموافقة 107 دقائق (مهلة
    منتهية ثم انتظار موافقة). الجاهزية بلا منشور مجدول
    داخل هامش البطاقة الآمن ليست جاهزية."""

    def test_facebook_inside_card_lead_blocks(self):
        with tempfile.TemporaryDirectory() as root:
            result = readiness.check_readiness(
                _spec(root),
                now=datetime(2026, 12, 27, 8, 15, tzinfo=CAIRO),
                omar_fn=_ok_omar, session_probe=_ok_session)
            # موعد _spec ‏15:00 فالهامش هنا 405 — لا حاجز؛
            # الحالة الحقيقية موعد 09:00 وفحص 08:15.
            self.assertTrue(result["ready"])
            result = readiness.check_readiness(
                _spec(root, planned="09:00"),
                now=datetime(2026, 12, 27, 8, 15, tzinfo=CAIRO),
                omar_fn=_ok_omar, session_probe=_ok_session)
            self.assertFalse(result["ready"])
            self.assertIn(
                "approval_card_lead_short",
                [c["reason_code"] for c in result["blockers"]])
            self.assertIn("منشورًا مجدولًا",
                          result["lateness_record"]["reason"])
            plan = result["schedule_plan"]
            self.assertEqual(plan["verdict"], "schedule_now")
            self.assertEqual(plan["latest_card_open_at"],
                             "07:00")
            slot = datetime(2026, 12, 27, 9, 0, tzinfo=CAIRO)
            self.assertEqual(plan["scheduled_publish_time"],
                             int(slot.timestamp()))

    def test_scheduled_post_clears_card_lead(self):
        with tempfile.TemporaryDirectory() as root:
            result = readiness.check_readiness(
                _spec(root, planned="09:00",
                      scheduled_post_id="122100000000000000"),
                now=datetime(2026, 12, 27, 8, 15, tzinfo=CAIRO),
                omar_fn=_ok_omar, session_probe=_ok_session)
            self.assertTrue(result["ready"],
                            result["detail_ar"])
            self.assertEqual(
                result["schedule_plan"]["verdict"],
                "already_scheduled")

    def test_card_plan_past_schedule_minimum(self):
        plan = readiness.approval_card_plan(
            {"platform": "facebook", "planned": "09:00"},
            now=datetime(2026, 12, 27, 8, 55, tzinfo=CAIRO))
        self.assertEqual(plan["verdict"],
                         "publish_now_late_risk")
        plan = readiness.approval_card_plan(
            {"platform": "tiktok", "planned": "09:00"},
            now=datetime(2026, 12, 27, 8, 55, tzinfo=CAIRO))
        self.assertEqual(plan["verdict"], "not_applicable")


class TestAudit20261229(unittest.TestCase):
    """عيوب تدقيق 29 ديسمبر 2026: كل إصلاح باختباره."""

    def _run(self, root, spec, **kwargs):
        kwargs.setdefault("now", NOW)
        kwargs.setdefault("omar_fn", _ok_omar)
        kwargs.setdefault("session_probe", _ok_session)
        return readiness.check_readiness(spec, **kwargs)

    def _codes(self, result):
        return [c["reason_code"] for c in result["blockers"]]

    # (1) recording_path: مطابقة لا أي ملف غير فارغ
    def test_recording_path_must_be_the_matched_original(self):
        with tempfile.TemporaryDirectory() as root:
            other = os.path.join(root, "any-file.wav")
            with open(other, "wb") as fh:
                fh.write(b"x" * 16)
            result = self._run(
                root, _spec(root, recording_path=other))
            self.assertFalse(result["ready"])
            self.assertIn("omar_recording_mismatch",
                          self._codes(result))

    def test_recording_path_alone_is_existence_not_match(self):
        with tempfile.TemporaryDirectory() as root:
            rec = os.path.join(root, "omar.wav")
            with open(rec, "wb") as fh:
                fh.write(b"x" * 16)
            result = self._run(
                root, _spec(root, script_text="",
                            recording_path=rec))
            self.assertFalse(result["ready"])
            self.assertIn("omar_recording_unmatched",
                          self._codes(result))
            self.assertIn("وجود لا مطابقة",
                          result["lateness_record"]["reason"])

    def test_recording_path_matching_original_passes(self):
        with tempfile.TemporaryDirectory() as root:
            rec = os.path.join(root, "omar.wav")
            with open(rec, "wb") as fh:
                fh.write(b"x" * 16)
            result = self._run(
                root, _spec(root, recording_path=rec),
                omar_fn=lambda script: rec)
            self.assertTrue(result["ready"],
                            result["detail_ar"])

    # (2) _entry_day: إزاحة تُحوَّل لقاهرة أولًا
    def test_entry_day_offset_converted_to_cairo(self):
        spec = {"platform": "facebook", "title": "الحلاق"}
        now = datetime(2026, 12, 27, 12, 0, tzinfo=CAIRO)
        # 01:30+05:00 = 22:30 أمس قاهرةً: ليس منشور اليوم
        guard = readiness.duplicate_today_guard(
            spec, now=now, todays_posts=[{
                "title": "الحلاق",
                "published_at": "2026-12-27T01:30:00+05:00"}])
        self.assertEqual(guard["status"], "clear")
        self.assertEqual(guard["checked_count"], 0)
        # 23:30-02:00 أمس = 03:30 اليوم قاهرةً: مكرر اليوم
        guard = readiness.duplicate_today_guard(
            spec, now=now, todays_posts=[{
                "title": "الحلاق",
                "published_at": "2026-12-26T23:30:00-02:00"}])
        self.assertEqual(guard["status"], "duplicate_blocked")
        # التاريخ المجرد وحده اختصار مسموح
        guard = readiness.duplicate_today_guard(
            spec, now=now, todays_posts=[{
                "title": "الحلاق",
                "published_at": "2026-12-27"}])
        self.assertEqual(guard["status"], "duplicate_blocked")

    # (3) دقائق بقاهرة والثواني، lead، حد جدولة 10
    def test_minutes_until_cairo_and_seconds(self):
        with tempfile.TemporaryDirectory() as root:
            # 10:45:30 UTC = 12:45:30 قاهرة: بقي 134 كاملة
            result = self._run(
                root, _spec(root),
                now=datetime(2026, 12, 26, 10, 45, 30,
                             tzinfo=timezone.utc))
            self.assertEqual(result["minutes_until"], 134)
            self.assertTrue(result["ready"])

    def test_approval_plan_never_schedules_under_10_minutes(self):
        plan = readiness.approval_card_plan(
            {"platform": "facebook", "planned": "09:00"},
            now=datetime(2026, 12, 27, 8, 50, 30,
                         tzinfo=CAIRO),
            minutes_until=10)  # قيمة ممرَّرة لا تغلب الساعة
        self.assertEqual(plan["verdict"],
                         "publish_now_late_risk")
        self.assertIsNone(plan["scheduled_publish_time"])
        self.assertEqual(plan["minutes_until"], 9)

    def test_card_lead_exemption_follows_lead_minutes(self):
        with tempfile.TemporaryDirectory() as root:
            # lead=10 وبقي 30: لا استثناء 45 ثابت، البطاقة تحجب
            result = self._run(
                root, _spec(root),
                now=datetime(2026, 12, 26, 14, 30,
                             tzinfo=CAIRO),
                lead_minutes=10)
            self.assertFalse(result["ready"])
            self.assertIn("approval_card_lead_short",
                          self._codes(result))
            # lead=180 وبقي 135: late_check وحده بلا حاجب بطاقة
            result = self._run(root, _spec(root),
                               lead_minutes=180)
            self.assertEqual(result["status"], "late_check")
            self.assertNotIn("approval_card_lead_short",
                             self._codes(result))

    # (4) مدخلات نصية كقوائم حروف / كابشنات قائمة: فشل مغلق
    def test_string_required_files_fail_closed(self):
        with tempfile.TemporaryDirectory() as root:
            result = self._run(
                root, _spec(root, required_files="ab"))
            self.assertFalse(result["ready"])
            self.assertIn("pack_spec_invalid",
                          self._codes(result))

    def test_list_captions_fail_closed_no_exception(self):
        with tempfile.TemporaryDirectory() as root:
            result = self._run(
                root, _spec(root, captions=[CLEAN_CAPTION]))
            self.assertFalse(result["ready"])
            self.assertIn("caption_invalid", self._codes(result))
            result = self._run(
                root, _spec(root,
                            captions={"facebook": ["نص"]}))
            self.assertFalse(result["ready"])
            self.assertIn("caption_invalid", self._codes(result))

    # (5) معضلة كلمات، تعداد سليم، أول تعليق يُفحص
    def test_dilemma_word_numbers_and_enumeration(self):
        self.assertIsNotNone(readiness.caption_dilemma(
            "اكتب واحد أو اثنين في التعليقات"))
        self.assertIsNotNone(readiness.caption_dilemma(
            "اختار اتنين ولا واحد؟"))
        self.assertIsNone(readiness.caption_dilemma(
            "علّق 1، 2 أسباب خلّت البطل يرجع"))
        self.assertIsNone(readiness.caption_dilemma(
            "علق 1, 2 أسباب"))

    def test_first_comment_dilemma_blocks(self):
        with tempfile.TemporaryDirectory() as root:
            result = self._run(
                root, _spec(root,
                            first_comment="اكتب 1 أو 2"))
            self.assertFalse(result["ready"])
            self.assertIn("caption_invalid", self._codes(result))
            self.assertIn("أول تعليق",
                          result["lateness_record"]["reason"])
            result = self._run(
                root, _spec(
                    root,
                    first_comment="تفتكر البطل عمل الصح؟ ليه؟"))
            self.assertTrue(result["ready"],
                            result["detail_ar"])

    # (6) أسماء منصة بديلة تُطبَّع والمجهول حاجب
    def test_platform_aliases_normalized(self):
        now = datetime(2026, 12, 27, 12, 0, tzinfo=CAIRO)
        for alias in ("fb", "Facebook Page", "FB-page"):
            guard = readiness.duplicate_today_guard(
                {"platform": alias, "title": "الحلاق"},
                now=now, todays_posts=[{
                    "title": "الحلاق",
                    "published_at": "2026-12-27"}])
            self.assertEqual(guard["status"],
                             "duplicate_blocked", alias)
            self.assertEqual(guard["platform"], "facebook")
        plan = readiness.approval_card_plan(
            {"platform": "Facebook Page", "planned": "15:00"},
            now=NOW)
        self.assertEqual(plan["verdict"], "schedule_now")

    def test_unknown_platform_blocked_not_not_applicable(self):
        guard = readiness.duplicate_today_guard(
            {"platform": "myspace", "title": "الحلاق"},
            now=NOW, todays_posts=[])
        self.assertEqual(guard["status"], "unknown_platform")
        self.assertTrue(guard["blocked"])
        with tempfile.TemporaryDirectory() as root:
            result = self._run(
                root, _spec(root, platform="myspace"))
            self.assertFalse(result["ready"])
            self.assertIn("platform_unknown",
                          self._codes(result))
            self.assertEqual(
                result["schedule_plan"]["verdict"],
                "unknown_platform")



if __name__ == "__main__":
    unittest.main()
