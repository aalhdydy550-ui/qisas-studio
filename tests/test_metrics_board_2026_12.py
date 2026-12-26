#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات لوحة الأرقام الموحدة وتحليل ما قبل الرفع."""
import contextlib
import io
import json
import os
import sys
import tempfile
import types
import unittest
from unittest import mock
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))

import studio
from lib import metrics_board as mb
from lib import metrics_fallback as mf
from lib import weekly_report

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


class TestFallbackMerge(unittest.TestCase):
    """دمج بدائل القياس في اللوحة (26 ديسمبر 2026).

    قيمة البديل تظهر بمصدرها، وناقصه «غير متاح» بسببه في
    مكانه، والغائب لا يتحول صفرًا (الصفر المقاس وحده صفر).
    """

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.ledger = os.path.join(self.tmp, "ledger.jsonl")
        self.missing_tt = os.path.join(self.tmp, "missing")

    def _report(self, yt_client=None, tt_html=None,
                fb_metrics=None):
        def fetcher(url):
            return 200, tt_html or (
                '{"stats":{"followerCount":24,"heartCount":116,'
                '"videoCount":30,"collectCount":1}}')

        def runner(argv):
            return 0, json.dumps({"results": [{"metrics": [
                {"field": field, "rendered_text": value}
                for field, value in (fb_metrics or {
                    "follower_count": "262", "views": "5000",
                    "unique_viewers": "4000",
                    "engagement_including_clicks": "300",
                }).items()]}]}), ""
        channel = dict(_channel(), subscribers=72, video_count=80)
        return mf.fallback_report(
            youtube_ref="@test", tiktok_handle="qisaswaebareg",
            facebook_page_id="123",
            youtube_client=yt_client or _Client(channel),
            tiktok_fetcher=fetcher, facebook_runner=runner)

    def _board_primary_down(self, report):
        def runner(argv):
            return 1, "", "login required"
        return mb.build_board(
            channel="@test", fb_page_id="123",
            yt_client=_Client(error=ValueError("لا مفتاح")),
            fb_runner=runner, tiktok_dir=self.missing_tt,
            ledger_path=self.ledger, now=NOW, fallback=report)

    def test_fallback_values_shown_with_unavailable_fields(self):
        board = self._board_primary_down(self._report())
        for key in ("youtube", "facebook", "tiktok"):
            self.assertTrue(board[key]["available"], key)
            self.assertTrue(board[key]["fallback"], key)
        text = mb.format_board(board)
        self.assertIn("72 مشترك", text)
        self.assertIn("- المشاهدات: 5000", text)
        self.assertIn("24 متابع، 116 إعجاب", text)
        self.assertIn("- الحفظ: 1", text)
        # ناقص البديل في مكانه صراحة: احتفاظ/VPH وحقل فيسبوك.
        self.assertIn("- الاحتفاظ: غير متاح:", text)
        self.assertIn("- VPH (سرعة المشاهدة): غير متاح:", text)
        self.assertIn("- متابعون جدد: غير متاح:", text)
        views = mb.extract_views(board)
        self.assertEqual(views["facebook_views_7d"], 5000.0)
        self.assertEqual(views["tiktok_saves"], 1)
        self.assertEqual(views["youtube_subscribers"], 72)
        snap = mb.snapshot_from_board(board, now=NOW)
        self.assertTrue(
            snap["unavailable"]["youtube.retention"]
            .startswith("غير متاح"))
        self.assertIn("بديل قياس", snap["sources"]["tiktok"])

    def test_all_unavailable_explicit_never_zero(self):
        def captcha(url):
            return 403, "captcha verify to continue"
        report = mf.fallback_report(
            youtube_ref="@test", tiktok_handle="qisaswaebareg",
            facebook_page_id="123",
            youtube_client=_Client(error=ValueError("حصة انتهت")),
            tiktok_fetcher=captcha,
            facebook_runner=lambda argv: (0, json.dumps(
                {"results": [{"metrics": [
                    {"field": "views",
                     "rendered_text": "1.2K"}]}]}), ""))
        board = self._board_primary_down(report)
        text = mb.format_board(board)
        self.assertIn("لا أرقام اليوم", text)
        self.assertIn("كابتشا", text)
        self.assertGreaterEqual(text.count("غير متاح"), 6)
        self.assertNotIn("0 متابع", text)
        self.assertNotIn("0 مشترك", text)
        views = mb.extract_views(board)
        for key in ("facebook_views_7d", "facebook_followers",
                    "youtube_median_views", "youtube_subscribers",
                    "tiktok_followers", "tiktok_likes",
                    "tiktok_saves"):
            self.assertIsNone(views[key], key)
        snap = mb.snapshot_from_board(board, now=NOW)
        self.assertIsNone(snap["tiktok_followers"])
        self.assertIn("كابتشا", snap["unavailable"]["tiktok"])

    def test_partial_facebook_and_measured_zero_stays_zero(self):
        report = self._report(
            tt_html=('{"stats":{"followerCount":0,'
                     '"heartCount":0,"videoCount":0,'
                     '"collectCount":0}}'),
            fb_metrics={"follower_count": "1.2K",
                        "views": "5000"})
        board = self._board_primary_down(report)
        text = mb.format_board(board)
        # المختصر «غير متاح» في مكانه لا 1.2 ولا صفر.
        self.assertIn("- عدد المتابعين: غير متاح:", text)
        self.assertIn("- المشاهدات: 5000", text)
        # الصفر المقاس فعلًا يظهر صفرًا.
        self.assertIn("0 متابع، 0 إعجاب", text)
        self.assertIn("- الحفظ: 0", text)
        views = mb.extract_views(board)
        self.assertIsNone(views["facebook_followers"])
        self.assertEqual(views["facebook_views_7d"], 5000.0)
        self.assertEqual(views["tiktok_followers"], 0)
        self.assertEqual(views["tiktok_saves"], 0)

    def test_fetch_mode_only_tiktok_no_duplicate_calls(self):
        calls = {"fb": 0, "tt": 0}

        def runner(argv):
            calls["fb"] += 1
            return 0, json.dumps({"results": [{"metrics": [
                {"field": "views", "rendered_text": "5000"},
                {"field": "follower_count",
                 "rendered_text": "262"}]}]}), ""

        def fetcher(url):
            calls["tt"] += 1
            return 200, ('{"stats":{"followerCount":24,'
                         '"heartCount":116,"collectCount":1}}')
        yt_client = _Client(_channel())
        board = mb.build_board(
            channel="@test", fb_page_id="123",
            yt_client=yt_client, fb_runner=runner,
            tiktok_dir=self.missing_tt,
            ledger_path=self.ledger, now=NOW,
            fallback_ports={"tiktok_fetcher": fetcher},
            tiktok_username="qisaswaebareg")
        self.assertEqual(board["tiktok"]["followers"], 24)
        self.assertTrue(board["tiktok"]["fallback"])
        # لا إعادة نداء يوتيوب/فيسبوك: بديلاهما مصدر الأساسي.
        self.assertEqual(yt_client.calls, 1)
        self.assertEqual(calls, {"fb": 1, "tt": 1})
        text = mb.format_board(board)
        self.assertIn("بديل قياس", text)
        self.assertIn("- الاحتفاظ: غير متاح:", text)

    def test_fetch_mode_captcha_is_unavailable_not_zero(self):
        board = mb.build_board(
            channel="@test", fb_page_id="123",
            yt_client=_Client(_channel()),
            fb_runner=lambda argv: (1, "", "login required"),
            tiktok_dir=self.missing_tt,
            ledger_path=self.ledger, now=NOW,
            fallback_ports={"tiktok_fetcher":
                            lambda url: (403, "captcha")},
            tiktok_username="qisaswaebareg")
        self.assertFalse(board["tiktok"]["available"])
        text = mb.format_board(board)
        self.assertIn("كابتشا", text)
        self.assertNotIn("0 متابع", text)
        self.assertIsNone(
            mb.extract_views(board)["tiktok_followers"])

    def test_primary_incomplete_filled_complete_not_glued(self):
        tiktok = os.path.join(self.tmp, "tiktok-daily")
        os.makedirs(tiktok)
        with open(os.path.join(tiktok, "2026-12-26.md"),
                  "w", encoding="utf-8") as fh:
            fh.write("- المتابعون: 24\n")
        board = mb.build_board(
            channel="@test", fb_page_id="123",
            yt_client=_Client(_channel()),
            fb_runner=lambda argv: (1, "", "login required"),
            tiktok_dir=tiktok, ledger_path=self.ledger, now=NOW,
            fallback={"tiktok": self._report()["tiktok"]})
        # الإعجاب والحفظ الناقصان في السجل من البديل.
        self.assertEqual(board["tiktok"]["likes"], 116)
        self.assertEqual(board["tiktok"]["saves"], 1)
        self.assertIn("- الحفظ: 1", mb.format_board(board))
        # أساسي مكتمل متابعين/إعجابًا لكن بلا حفظ (السجل
        # لا يحمله) + بديل غائب: سبب غياب الحفظ يظهر صراحة
        # ولا يُخفى، وأرقام الأساسي تبقى كما هي.
        with open(os.path.join(tiktok, "2026-12-26.md"),
                  "w", encoding="utf-8") as fh:
            fh.write("- المتابعون: 24؛ تسجيلات الإعجاب: 116\n")
        board2 = mb.build_board(
            channel="@test", fb_page_id="123",
            yt_client=_Client(_channel()),
            fb_runner=lambda argv: (1, "", "login required"),
            tiktok_dir=tiktok, ledger_path=self.ledger, now=NOW,
            fallback={"tiktok": {
                "available": False, "source": "tiktok",
                "reason": "غير متاح: كابتشا"}})
        self.assertEqual(board2["tiktok"]["followers"], 24)
        self.assertIsNone(board2["tiktok"].get("saves"))
        self.assertIn("كابتشا",
                      board2["tiktok"]["fallback_reason"])

    def test_fetch_mode_fills_saves_when_daily_complete(self):
        # سجل يومي مكتمل متابعين/إعجابًا بلا حفظ: fallback
        # يجلب الحفظ من مصدره الوحيد فلا يبقى غير مقاس.
        tiktok = os.path.join(self.tmp, "tiktok-daily")
        os.makedirs(tiktok)
        with open(os.path.join(tiktok, "2026-12-26.md"),
                  "w", encoding="utf-8") as fh:
            fh.write("- المتابعون: 24؛ تسجيلات الإعجاب: 116\n")
        calls = []

        def fetcher(url):
            calls.append(url)
            return 200, ('{"stats":{"followerCount":24,'
                         '"heartCount":116,"collectCount":5}}')

        board = mb.build_board(
            channel="@test", fb_page_id="123",
            yt_client=_Client(_channel()),
            fb_runner=lambda argv: (1, "", "login required"),
            tiktok_dir=tiktok, ledger_path=self.ledger,
            now=NOW, fallback=True,
            fallback_ports={"tiktok_fetcher": fetcher},
            tiktok_username="qisaswaebareg")
        self.assertEqual(board["tiktok"]["saves"], 5)
        self.assertEqual(len(calls), 1)
        self.assertIn("- الحفظ: 5", mb.format_board(board))

    def test_consumers_enable_fallback_true(self):
        # المستهلكان الإنتاجيان: weekly_report وstudio.py
        # metrics-board show يمران fallback=True فعليًا.
        board = {"generated_at": NOW.isoformat(),
                 "youtube": {}, "facebook": {}, "tiktok": {}}
        with mock.patch.object(
                weekly_report.metrics_board, "build_board",
                return_value=board) as weekly_build:
            weekly_report.build_weekly_report(
                records=[], backup_dir="/nonexistent", now=NOW)
        self.assertIs(weekly_build.call_args.kwargs["fallback"],
                      True)
        args = types.SimpleNamespace(
            action="show", channel=None, fb_page=None,
            tiktok_dir=None, ledger=None, cap=1000,
            history=None, threshold=None)
        out = types.SimpleNamespace(json_mode=True,
                                    result=lambda doc: None)
        with mock.patch.object(
                mb, "build_board", return_value=board) as build, \
                mock.patch.object(
                    mb, "format_board", return_value="لوحة"), \
                contextlib.redirect_stdout(io.StringIO()):
            rc = studio.cmd_metrics_board(args, out)
        self.assertEqual(rc, 0)
        self.assertIs(build.call_args.kwargs["fallback"], True)

    def test_missing_views_never_zero_in_summary(self):
        channel = {"title": "قناة", "handle": "@x",
                   "subscribers": None, "video_count": None,
                   "total_views": None, "quota_units": 3,
                   "latest_videos": [
                       {"title": "أ", "views": None,
                        "published_at": "2026-12-10T00:00:00Z",
                        "url": "u"}]}
        summary = mb.summarize_channel(channel, now=NOW)
        self.assertIsNone(summary["median_views_latest"])
        self.assertIsNone(summary["latest_video"]["views"])
        text = mb.format_pre_upload(
            dict(summary, available=True, quota={}))
        self.assertIn("غير متاح مشترك", text)
        self.assertIn("غير متاح مشاهدة", text)
        self.assertIn("- وسيط مشاهدات الأحدث: غير متاح", text)
        self.assertNotIn("0 مشاهدة", text)


if __name__ == "__main__":
    unittest.main()
