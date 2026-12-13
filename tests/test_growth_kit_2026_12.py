#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات growth-kit: مقترحات جمهور، مصغرات A/B، سلاسل."""
import json
import os
import pathlib
import tempfile
import unittest

from lib import growth_kit as gk


class TestProposals(unittest.TestCase):
    def test_ranked_real_comments_only(self):
        comments = [
            {"text": "ليه الأخ ظلم أخوه؟", "likes": 5},
            {"text": "ليه الأخ ظلم أخوه؟", "likes": 3},
            {"text": "عايز قصة عن الصبر", "likes": 9},
            {"text": "جميل", "likes": 100},
        ]
        r = gk.build_proposals(comments, top=5)
        self.assertEqual(r["comments_seen"], 4)
        self.assertEqual(r["proposals"][0]["count"], 2)
        kinds = {p["kind"] for p in r["proposals"]}
        self.assertEqual(kinds, {"سؤال", "طلب"})
        self.assertTrue(all("للمراجعة" in p["status"]
                            for p in r["proposals"]))

    def test_duplicate_flag(self):
        r = gk.build_proposals(
            [{"text": "قصة الصبر؟", "likes": 1}],
            existing_titles=["قصة الصبر"])
        self.assertTrue(r["proposals"][0]["possible_duplicate"])


class TestThumbAb(unittest.TestCase):
    def test_variants_and_choice(self):
        with tempfile.TemporaryDirectory() as d:
            video = os.path.join(d, "v.mp4")
            pathlib.Path(video).write_bytes(b"x")
            made = []

            def fake_make(v, hook, out):
                pathlib.Path(out).write_bytes(b"jpg")
                made.append(hook)
            log = os.path.join(d, "log.jsonl")
            rec = gk.make_thumb_variants(
                video, "قصة", os.path.join(d, "out"), count=3,
                hooks=["هوك أ", "هوك ب", "هوك ج"],
                make_fn=fake_make, log_path=log)
            self.assertEqual(len(rec["variants"]), 3)
            self.assertTrue(os.path.isfile(rec["manifest"]))
            entry = gk.record_thumb_choice(
                "b", views=100, source="يوتيوب رسمي",
                log_path=log)
            self.assertEqual(entry["variant"], "b")
            with self.assertRaises(gk.GrowthKitError):
                gk.record_thumb_choice("b", views=5, log_path=log)


class TestSeries(unittest.TestCase):
    def test_missing_platforms(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "s.jsonl")
            gk.series_add("كهف", 1, "facebook", url="u1", path=path)
            gk.series_add("كهف", 1, "youtube", url="u2", path=path)
            gk.series_add("كهف", 2, "facebook", path=path)
            r = gk.series_show(path=path)
            parts = r["series"][0]["parts"]
            self.assertEqual(parts[0]["missing_on"], ["tiktok"])
            self.assertEqual(parts[1]["missing_on"],
                             ["youtube", "tiktok"])
            with self.assertRaises(gk.GrowthKitError):
                gk.series_add("كهف", 1, "instagram", path=path)


class TestMalformedComments(unittest.TestCase):
    def test_bad_types_do_not_crash(self):
        r = gk.build_proposals(
            [{"text": 5}, {"text": "عايز قصة عن الصبر؟",
                            "likes": "x"}, "str", None])
        self.assertEqual(r["comments_seen"], 2)


if __name__ == "__main__":
    unittest.main()
