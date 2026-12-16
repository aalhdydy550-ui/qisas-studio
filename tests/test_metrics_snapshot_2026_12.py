#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات اللقطة اليومية الثابتة (تحسينات 2026-12-16 بند 2).

أول عرض للوحة في اليوم يثبّت لقطة المنصات الثلاث بتاريخها
ولا تُستبدل في اليوم نفسه، فيعمل تنبيه التراجع الأسبوعي
فعليًا؛ وغياب رقم يُسجَّل «غير متاح» بسببه (بند 6).
"""
import json
import os
import tempfile
import unittest
from datetime import datetime, timedelta, timezone

from lib import metrics_board as mb

NOW = datetime(2026, 12, 16, 6, 0, tzinfo=timezone.utc)


def _board(fb_views=8000, fb_followers=276, yt_median=120.0,
           yt_subs=69, tt_followers=19, tt_likes=95):
    return {
        "facebook": {"available": True, "insights": {"results": [
            {"metrics": [
                {"field": "views", "value": None,
                 "rendered_text": "%s vs prior" % format(fb_views, ",")},
                {"field": "follower_count", "value": None,
                 "rendered_text": str(fb_followers)}]}]}},
        "youtube": {"available": True,
                    "median_views_latest": yt_median,
                    "subscribers": yt_subs, "video_count": 81},
        "tiktok": {"available": True, "followers": tt_followers,
                   "likes": tt_likes, "record_date": "2026-12-16"},
    }


class TestDailySnapshotFixed(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.history = os.path.join(self.tmp, "history.jsonl")

    def test_first_of_day_recorded_with_three_platforms(self):
        snap = mb.record_snapshot(_board(), path=self.history, now=NOW)
        self.assertTrue(snap["recorded"])
        self.assertEqual(snap["date"], "2026-12-16")
        self.assertEqual(snap["facebook_views_7d"], 8000.0)
        self.assertEqual(snap["facebook_followers"], 276.0)
        self.assertEqual(snap["youtube_median_views"], 120.0)
        self.assertEqual(snap["youtube_subscribers"], 69)
        self.assertEqual(snap["tiktok_followers"], 19)
        self.assertEqual(snap["tiktok_likes"], 95)
        self.assertEqual(snap["tiktok_record_date"], "2026-12-16")
        self.assertIn("YouTube Data API", snap["sources"]["youtube"])
        self.assertNotIn("unavailable", snap)

    def test_same_day_never_replaced(self):
        first = mb.record_snapshot(_board(), path=self.history, now=NOW)
        later = NOW + timedelta(hours=9)
        second = mb.record_snapshot(
            _board(fb_views=100, yt_median=1.0, tt_followers=1),
            path=self.history, now=later)
        self.assertFalse(second["recorded"])
        self.assertIn("لا تُستبدل", second["reason"])
        # اللقطة الثابتة هي الأولى بأرقامها ووقتها.
        self.assertEqual(second["facebook_views_7d"], 8000.0)
        self.assertEqual(second["ts"], first["ts"])
        with open(self.history, encoding="utf-8") as fh:
            self.assertEqual(len(fh.readlines()), 1)
        rows = mb.load_history(self.history)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["tiktok_followers"], 19)

    def test_next_day_new_snapshot(self):
        mb.record_snapshot(_board(), path=self.history, now=NOW)
        snap = mb.record_snapshot(
            _board(fb_views=9000), path=self.history,
            now=NOW + timedelta(days=1))
        self.assertTrue(snap["recorded"])
        self.assertEqual(
            [r["date"] for r in mb.load_history(self.history)],
            ["2026-12-16", "2026-12-17"])

    def test_legacy_duplicates_first_wins(self):
        # سجل قديم بلقطات مكررة لليوم نفسه: الأولى هي الثابتة.
        with open(self.history, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(
                {"date": "2026-12-13", "facebook_views_7d": 10000.0,
                 "youtube_median_views": 100.0}) + "\n")
            fh.write(json.dumps(
                {"date": "2026-12-13", "facebook_views_7d": 1.0,
                 "youtube_median_views": 1.0}) + "\n")
        rows = mb.load_history(self.history)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["facebook_views_7d"], 10000.0)

    def test_unavailable_recorded_with_reason_not_invented(self):
        board = _board()
        board["youtube"] = {"available": False,
                            "reason": "غير متاح: لا مفتاح"}
        board["tiktok"] = {"available": False,
                           "reason": "غير متاح: لا سجل تحليل يومي"}
        snap = mb.record_snapshot(board, path=self.history, now=NOW)
        self.assertTrue(snap["recorded"])
        self.assertIsNone(snap["youtube_median_views"])
        self.assertIsNone(snap["tiktok_followers"])
        self.assertIn("لا مفتاح", snap["unavailable"]["youtube"])
        self.assertIn("غير متاح", snap["unavailable"]["tiktok"])
        self.assertEqual(snap["facebook_views_7d"], 8000.0)

    def test_weekly_decline_works_from_fixed_snapshots(self):
        # أسبوع لقطات ثابتة: أساس قبل 7 أيام ثم تراجع -40%.
        mb.record_snapshot(_board(fb_views=10000, tt_followers=100),
                           path=self.history,
                           now=NOW - timedelta(days=7))
        report = mb.decline_report(
            _board(fb_views=6000, tt_followers=60),
            history=mb.load_history(self.history), now=NOW)
        self.assertTrue(report["has_basis"])
        self.assertEqual(report["baseline_date"], "2026-12-09")
        labels = [a for a in report["alerts"]]
        self.assertTrue(any("فيسبوك" in a for a in labels))
        self.assertTrue(any("تيك توك" in a for a in labels))

    def test_build_board_wiring_snapshot_line(self):
        # الربط بمسار اللوحة القائم: build_board(record_history)
        # يثبّت مرة واحدة ويعلن ذلك في النص، والثانية لا تستبدل.
        def runner(argv):
            return 0, json.dumps({"results": [{"metrics": [
                {"field": "views", "value": None,
                 "rendered_text": "8,000 vs prior"}]}]}), ""

        class Client:
            def channel(self, handle, latest=10):
                return {"title": "قناة", "handle": handle,
                        "subscribers": 69, "video_count": 81,
                        "total_views": 9000, "quota_units": 3,
                        "latest_videos": [
                            {"title": "أ", "views": 120,
                             "views_per_day": 5.0,
                             "published_at": "", "url": ""}]}

        kwargs = dict(channel="@test", fb_page_id="123",
                      yt_client=Client(), fb_runner=runner,
                      tiktok_dir=os.path.join(self.tmp, "missing"),
                      ledger_path=os.path.join(self.tmp, "ledger.jsonl"),
                      history_path=self.history, record_history=True)
        first = mb.build_board(now=NOW, **kwargs)
        self.assertTrue(first["snapshot"]["recorded"])
        self.assertIn("ثُبّتت", mb.format_board(first))
        second = mb.build_board(now=NOW + timedelta(hours=5), **kwargs)
        self.assertFalse(second["snapshot"]["recorded"])
        self.assertIn("لم تُستبدل", mb.format_board(second))
        self.assertEqual(len(mb.load_history(self.history)), 1)

    def test_youtube_primary_note_until_vidiq_returns(self):
        # بند 6: المسار الأساسي المؤقت موثّق في الكود نفسه.
        self.assertIn("YouTube Data API", mb.YOUTUBE_PRIMARY_NOTE)
        self.assertIn("2026-12-28", mb.YOUTUBE_PRIMARY_NOTE)
        self.assertIn("غير متاح", mb.YOUTUBE_PRIMARY_NOTE)


if __name__ == "__main__":
    unittest.main()
