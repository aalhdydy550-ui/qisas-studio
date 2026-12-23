#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""أنماط منشور Free YouTube API — تعدين أسئلة/هضم نص/حصص."""
import unittest
from datetime import datetime, timezone

from lib import yt_research as yr


class TestQuestions(unittest.TestCase):
    def test_repeated_questions_grouped(self):
        r = yr.mine_questions([
            {"text": "كيف أبدأ القناة؟", "likes": 3},
            {"text": "كيف ابدا القناة", "likes": 2},
            {"text": "فيديو جميل", "likes": 9},
            {"text": "ليه الصوت واطي؟", "likes": 1}])
        self.assertEqual(r["questions_found"], 3)
        self.assertEqual(r["top"][0]["count"], 2)
        self.assertEqual(r["top"][0]["likes"], 5)

    def test_plain_text_comments(self):
        r = yr.mine_questions(["هل في جزء تاني؟"])
        self.assertEqual(r["unique"], 1)


class TestTranscript(unittest.TestCase):
    SRT = ("1\n00:00:00,000 --> 00:00:05,000\n"
           "الذئب خرج من الغابة ليلا\n\n"
           "2\n00:02:10,000 --> 00:02:15,000\n"
           "الذئب عاد إلى الغابة صباحا\n")

    def test_parse_and_digest(self):
        segs = yr.parse_transcript(self.SRT)
        self.assertEqual(len(segs), 2)
        self.assertEqual(segs[1]["start"], 130.0)
        d = yr.digest_transcript(segs)
        self.assertEqual(len(d["chapters"]), 2)
        self.assertIn("الذيب", d["top_words"])
        self.assertTrue(d["key_sentences"])

    def test_empty(self):
        self.assertEqual(yr.digest_transcript([])["segments"], 0)


class TestQuota(unittest.TestCase):
    def test_limits_and_reset(self):
        now = datetime(2026, 12, 13, 10, 30, tzinfo=timezone.utc)
        events = ["2026-12-13T10:0%d:00+00:00" % i for i in range(3)]
        q = yr.quota_status(events, now=now, per_hour=3, per_day=200)
        self.assertFalse(q["allowed"])
        self.assertEqual(q["left_hour"], 0)
        self.assertTrue(q["resets_at_utc"].startswith("2026-12-14"))

    def test_bad_stamps_ignored(self):
        q = yr.quota_status(["garbage"])
        self.assertTrue(q["allowed"])


class TestAnalysisPlan(unittest.TestCase):
    OFFICIAL = {"source": "youtube_data_api",
                "video_id": "abcDEF123_-",
                "title": "الذئب عاد ليلًا", "channel": "قناة قصص",
                "duration": 55, "views": 999,
                "url": "https://youtu.be/abcDEF123_-?si=x"}

    def test_plan_from_identified_official_no_network(self):
        plan = yr.analysis_plan(dict(self.OFFICIAL))
        self.assertTrue(plan["identified"])
        self.assertFalse(plan["network"])
        self.assertEqual(
            [s["key"] for s in plan["steps"]],
            ["hook", "title", "retention", "lawful_imitation"])
        self.assertEqual(plan["conclusions"], [])
        self.assertEqual(plan["share_url"],
                         "https://youtu.be/abcDEF123_-")
        self.assertIn("الهوك", yr.format_analysis_plan(plan))

    def test_views_optional_not_estimated(self):
        meta = dict(self.OFFICIAL)
        del meta["views"]
        plan = yr.analysis_plan(meta)
        self.assertIsNone(plan["views"])
        self.assertIn("لا تُقدَّر", plan["steps"][2]["action_ar"])

    def test_unidentified_refused_closed(self):
        from lib import yt_official as yo
        for bad in ("abcDEF123_-",
                    "https://youtu.be/abcDEF123_-?si=x",
                    None, {},
                    dict(self.OFFICIAL, title=""),
                    dict(self.OFFICIAL, channel=""),
                    dict(self.OFFICIAL, source="guess"),
                    dict(self.OFFICIAL, duration=None),
                    dict(self.OFFICIAL, duration=0),
                    dict(self.OFFICIAL, views=-1),
                    dict(self.OFFICIAL, views=True)):
            with self.assertRaises(yo.UnidentifiedVideoError):
                yr.analysis_plan(bad)


if __name__ == "__main__":
    unittest.main()
