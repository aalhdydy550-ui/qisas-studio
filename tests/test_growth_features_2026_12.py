#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات مزايا النمو 2026-12-17 الخمس داخل growth-kit."""
import os
import tempfile
import unittest

from lib import growth_kit as gk


class TestPronunciation(unittest.TestCase):
    def test_applies_seed_and_flags_suspects(self):
        r = gk.pronounce_check("سافر يوسف إلى مكة سنة 2020")
        self.assertIn("يُوسُف", r["text_for_tts"])
        self.assertIn("مَكَّة", r["text_for_tts"])
        self.assertEqual([s["word"] for s in r["suspects"]],
                         ["2020"])

    def test_add_accumulates(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "pron.json")
            gk.pronounce_add("الزقازيق", "الزَّقَازِيق", path=path)
            r = gk.pronounce_check("من الزقازيق", path=path)
            self.assertIn("الزَّقَازِيق", r["text_for_tts"])

    def test_empty_rejected(self):
        with self.assertRaises(gk.GrowthKitError):
            gk.pronounce_check("  ")


class TestRetentionLink(unittest.TestCase):
    def test_weakest_only_with_enough_sample(self):
        recs = ([{"retention_pct": 7,
                  "sentences": [{"kind": "background"}]}] * 6
                + [{"retention_pct": 20,
                    "sentences": [{"kind": "hook"}]}] * 2)
        r = gk.retention_sentence_link(recs)
        self.assertEqual(r["weakest"]["kind"], "background")
        hook = [x for x in r["by_kind"] if x["kind"] == "hook"][0]
        self.assertEqual(hook["verdict"], "عينة غير كافية للحكم")


class TestViralAlert(unittest.TestCase):
    def test_alert_with_action_pack(self):
        r = gk.viral_alert([
            {"title": "طفرة", "views": 900, "hours": 3},
            {"title": "ب", "views": 100, "hours": 10},
            {"title": "ج", "views": 120, "hours": 10}])
        self.assertEqual(len(r["alerts"]), 1)
        self.assertIn("next_slot", r["alerts"][0]["action_pack"])

    def test_needs_three_real_videos(self):
        with self.assertRaises(gk.GrowthKitError):
            gk.viral_alert([{"views": 10, "hours": 1}])


class TestFunnel(unittest.TestCase):
    def test_tag_and_report(self):
        self.assertIn("facebook", gk.funnel_tag(
            "قصة الصبر", "facebook", "2026-12-17"))
        r = gk.funnel_report([
            {"story": "أ", "platform": "facebook", "views": 1000,
             "visits": 20, "interested": 3},
            {"story": "ب", "platform": "youtube", "views": 500,
             "visits": 2, "interested": 0}])
        self.assertEqual(r["best"]["story"], "أ")
        self.assertEqual(r["totals"]["interested"], 3)


class TestQuestionBank(unittest.TestCase):
    def test_real_questions_and_objections_only(self):
        r = gk.question_bank([
            {"text": "ليه ظلم أخوه؟", "likes": 2},
            {"text": "القراءة غلط في الاسم", "likes": 1},
            {"text": "جميل جدًا", "likes": 50}])
        self.assertEqual(r["total"], 2)
        self.assertEqual({e["kind"] for e in r["bank"]},
                         {"سؤال", "اعتراض"})

    def test_empty_is_honest(self):
        r = gk.question_bank([{"text": "تم"}])
        self.assertEqual(r["total"], 0)
        self.assertIn("لا أسئلة", r["note"])


if __name__ == "__main__":
    unittest.main()
