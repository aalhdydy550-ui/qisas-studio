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


class TestSlotPlan(unittest.TestCase):
    def test_plan_rotates_evenly(self):
        r = gk.slot_experiment_plan([9, 17, 22], days=3, per_day=3)
        self.assertEqual(r["trials_per_hour"], {9: 3, 17: 3, 22: 3})
        with self.assertRaises(gk.GrowthKitError):
            gk.slot_experiment_plan([25, 9])
        with self.assertRaises(gk.GrowthKitError):
            gk.slot_experiment_plan([9])

    def test_evaluate_needs_samples_and_source(self):
        trials = ([{"hour": 21, "views": v, "source": "tiktok"}
                   for v in (100, 300, 200)]
                  + [{"hour": 9, "views": 999, "source": "tiktok"}])
        r = gk.evaluate_slot_trials(trials)
        self.assertEqual(r["best_hours"], [21])
        self.assertEqual(r["insufficient"][0]["hour"], 9)
        with self.assertRaises(gk.GrowthKitError):
            gk.evaluate_slot_trials(
                [{"hour": 9, "views": 5}])

    def test_duration_ladder_stages(self):
        self.assertEqual(gk.duration_ladder(12)["stage"], "بداية")
        self.assertEqual(gk.duration_ladder(5000)["stage"], "نمو")
        with self.assertRaises(gk.GrowthKitError):
            gk.duration_ladder(-1)


if __name__ == "__main__":
    unittest.main()
