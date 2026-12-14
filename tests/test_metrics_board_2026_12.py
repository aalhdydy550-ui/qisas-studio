#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات لوحة الأرقام الموحدة وتحليل ما قبل الرفع."""
import json
import os
import tempfile
import unittest
from datetime import datetime, timezone

from lib import metrics_board as mb

NOW = datetime(2026, 12, 13, 6, 0, tzinfo=timezone.utc)


def _channel():
    return {
        "title": "قصص وعبر", "handle": "@zoozka-o3f",
        "subscribers": 62, "video_count": 72, "total_views": 9000,
        "quota_units": 3,
        "latest_videos": [
            {"title": "الأحدث", "views": 100, "views_per_day": 50.0,
             "published_at": "2026-12-13T00:00:00Z", "url": "u1"},
            {"title": "ضاربة", "views": 1070, "views_per_day": 1253.0,
             "published_at": "2026-12-12T00:00:00Z", "url": "u2"},
            {"title": "عادي", "views": 90, "views_per_day": 10.0,
             "published_at": "2026-12-11T00:00:00Z", "url": "u3"},
            {"title": "عادي 2", "views": 110, "views_per_day": 9.0,
             "published_at": "2026-12-10T00:00:00Z", "url": "u4"},
        ]}


class _Client:
    def __init__(self, result=None, error=None):
        self.result, self.error, self.calls = result, error, 0

    def channel(self, handle, latest=10):
        self.calls += 1
        if self.error:
            raise self.error
        return self.result


class TestPreUpload(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.ledger = os.path.join(self.tmp, "ledger.jsonl")

    def test_summary_latest_outliers_and_ledger(self):
        client = _Client(_channel())
        s = mb.pre_upload_summary(channel="@test", client=client,
                                  ledger_path=self.ledger, now=NOW)
        self.assertTrue(s["available"])
        self.assertEqual(s["latest_video"]["title"], "الأحدث")
        self.assertEqual(s["outliers"][0]["title"], "ضاربة")
        self.assertGreaterEqual(s["outliers"][0]["multiplier"], 2)
        self.assertEqual(mb.ledger_today(self.ledger, NOW), 3)
        text = mb.format_pre_upload(s)
        self.assertIn("ضاربة", text)
        self.assertIn("حصة اليوم: 3/1000", text)

    def test_failure_never_raises(self):
        s = mb.pre_upload_summary(
            channel="@test",
            client=_Client(error=ValueError("لا مفتاح")),
            ledger_path=self.ledger, now=NOW)
        self.assertFalse(s["available"])
        self.assertIn("غير متاح", s["reason"])
        self.assertEqual(mb.ledger_today(self.ledger, NOW), 0)

    def test_cap_skips_and_records(self):
        mb.ledger_record(999, "search", self.ledger, NOW)
        client = _Client(_channel())
        s = mb.pre_upload_summary(channel="@test", client=client,
                                  ledger_path=self.ledger, now=NOW)
        self.assertFalse(s["available"])
        self.assertEqual(client.calls, 0)
        self.assertIn("سقف الاستوديو", s["reason"])

    def test_quota_status(self):
        mb.ledger_record(103, "search", self.ledger, NOW)
        st = mb.quota_status(path=self.ledger, now=NOW)
        self.assertEqual(st["used_today"], 103)
        self.assertEqual(st["remaining_under_cap"], 897)


class TestBoard(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.ledger = os.path.join(self.tmp, "ledger.jsonl")
        self.tiktok = os.path.join(self.tmp, "tiktok-daily")
        os.makedirs(self.tiktok)
        with open(os.path.join(self.tiktok, "2026-12-13.md"),
                  "w", encoding="utf-8") as fh:
            fh.write("- المتابعون: **12**؛ تسجيلات الإعجاب: **76**\n")

    def test_board_all_sections(self):
        def runner(argv):
            self.assertIn("account-insights", argv)
            return 0, json.dumps({"results": [{"metrics": [
                {"field": "follower_count", "value": None,
                 "rendered_text": "262", "availability": "available"},
                {"field": "views", "value": None,
                 "rendered_text": "7,396 vs 14,512 in prior "
                                  "period (-49%)",
                 "availability": "available"}]}]}), ""
        board = mb.build_board(channel="@test", fb_page_id="123",
                               yt_client=_Client(_channel()),
                               fb_runner=runner,
                               tiktok_dir=self.tiktok,
                               ledger_path=self.ledger, now=NOW)
        self.assertTrue(board["youtube"]["available"])
        self.assertTrue(board["facebook"]["available"])
        self.assertEqual(board["tiktok"]["followers"], 12)
        self.assertEqual(board["tiktok"]["likes"], 76)
        text = mb.format_board(board)
        # سطر الحكم أولًا (UX 2026-12-14) وحقول فيسبوك عربية.
        self.assertTrue(text.startswith("الحكم: 3 من 3 منصات"))
        self.assertIn("مشاهدات فيسبوك (7 أيام) 7,396", text)
        self.assertIn("لوحة الأرقام الموحدة", text)
        self.assertIn("عدد المتابعين: 262", text)
        self.assertNotIn("follower_count", text)
        self.assertIn("7,396", text)
        self.assertIn("12 متابع", text)

    def test_verdict_none_available_and_unknown_field_kept(self):
        board = {"youtube": {"available": False},
                 "facebook": {"available": False},
                 "tiktok": {"available": False}}
        self.assertIn("لا أرقام اليوم", mb.verdict_line(board))
        self.assertEqual(mb.fb_field_label("views"), "المشاهدات")
        self.assertEqual(mb.fb_field_label("mystery_field"),
                         "mystery_field")

    def test_unavailable_sections_named_not_invented(self):
        def runner(argv):
            return 1, "", "login required"
        board = mb.build_board(
            channel="@test", fb_page_id="123",
            yt_client=_Client(error=ValueError("حصة انتهت")),
            fb_runner=runner,
            tiktok_dir=os.path.join(self.tmp, "missing"),
            ledger_path=self.ledger, now=NOW)
        text = mb.format_board(board)
        self.assertEqual(text.count("غير متاح"), 3)


class TestUnconfigured(unittest.TestCase):
    """بلا إعداد metrics: «غير مضبوط» لا أرقام مالك."""

    def test_resolve_settings_empty(self):
        st = mb.resolve_settings({})
        self.assertEqual(st["youtube_channel"], "")
        self.assertEqual(st["facebook_page_id"], "")
        self.assertEqual(st["tiktok_daily_dir"], "")

    def test_sections_unconfigured(self):
        yt = mb.pre_upload_summary(channel="")
        self.assertFalse(yt["available"])
        self.assertIn("غير مضبوط", yt["reason"])
        fb = mb.facebook_section(page_id="")
        self.assertFalse(fb["available"])
        self.assertIn("غير مضبوط", fb["reason"])
        tt = mb.tiktok_section(directory="")
        self.assertFalse(tt["available"])
        self.assertIn("غير مضبوط", tt["reason"])


if __name__ == "__main__":
    unittest.main()
