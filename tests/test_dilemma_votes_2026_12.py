#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات dilemma-votes: عدّ أصوات «اكتب 1 أو 2» من التعليقات."""
import json
import os
import pathlib
import tempfile
import unittest

from lib import dilemma_votes as dv


class TestClassify(unittest.TestCase):
    def test_plain_and_arabic_digits(self):
        self.assertEqual(dv.classify_comment("1")[1], "1")
        self.assertEqual(dv.classify_comment("٢")[1], "2")
        self.assertEqual(dv.classify_comment("۲")[1], "2")
        self.assertEqual(dv.classify_comment("(2).")[1], "2")
        self.assertEqual(dv.classify_comment("1️⃣")[1], "1")

    def test_digit_inside_sentence_counts(self):
        self.assertEqual(
            dv.classify_comment("اخترت 2 لأنه أرحم")[1], "2")

    def test_longer_number_is_not_a_vote(self):
        self.assertEqual(dv.classify_comment("12")[0], "none")
        self.assertEqual(
            dv.classify_comment("سنة 2026")[0], "none")

    def test_word_aliases_short_reply_only(self):
        self.assertEqual(dv.classify_comment("واحد")[1], "1")
        self.assertEqual(dv.classify_comment("اتنين")[1], "2")
        self.assertEqual(dv.classify_comment("الثاني")[1], "2")
        # «أول» في جملة طويلة كلمة عادية لا اختيار.
        self.assertEqual(
            dv.classify_comment("أول مرة أشوف قصة زي دي")[0],
            "none")

    def test_both_options_ambiguous(self):
        self.assertEqual(
            dv.classify_comment("اكتب 1 أو 2")[0], "ambiguous")
        self.assertEqual(
            dv.classify_comment("محتار بين 1 و2")[0], "ambiguous")

    def test_negation_ambiguous(self):
        self.assertEqual(
            dv.classify_comment("مش 1")[0], "ambiguous")

    def test_keyword_compact_and_fuzzy(self):
        opts = ("free llm", "later")
        self.assertEqual(
            dv.classify_comment("freellm", opts),
            ("vote", "free llm", False))
        self.assertEqual(
            dv.classify_comment("Free LLM", opts)[1], "free llm")
        status, key, fuzzy = dv.classify_comment("freelim", opts)
        self.assertEqual((status, key), ("vote", "free llm"))
        self.assertTrue(fuzzy)

    def test_unrelated_is_none(self):
        self.assertEqual(dv.classify_comment("قصة جميلة")[0],
                         "none")
        self.assertEqual(dv.classify_comment("")[0], "none")


class TestTally(unittest.TestCase):
    def test_counts_shares_winner(self):
        comments = ["1", "٢", "2", "اتنين", "جميل", "1 أو 2"]
        r = dv.tally(comments)
        self.assertEqual(r["votes"], {"1": 1, "2": 3})
        self.assertEqual(r["counted"], 4)
        self.assertEqual(r["winner"], "2")
        self.assertEqual(r["margin"], 2)
        self.assertEqual(r["shares_pct"]["2"], 75.0)
        self.assertIn("أغلبكم اختار 2", r["verdict"])
        self.assertTrue(r["small_sample"])

    def test_tie_no_winner(self):
        r = dv.tally(["1", "2"])
        self.assertIsNone(r["winner"])
        self.assertIn("تعادل", r["verdict"])

    def test_no_votes(self):
        r = dv.tally(["جميل"])
        self.assertEqual(r["counted"], 0)
        self.assertIn("لا أصوات", r["verdict"])

    def test_duplicate_author_first_vote_only(self):
        comments = [
            {"text": "1", "author_id": "a"},
            {"text": "2", "author_id": "a"},
            {"text": "2", "author_id": "b"},
        ]
        r = dv.tally(comments)
        self.assertEqual(r["votes"], {"1": 1, "2": 1})
        self.assertEqual(r["duplicate_authors_skipped"], 1)
        r2 = dv.tally(comments, dedupe_authors=False)
        self.assertEqual(r2["votes"], {"1": 1, "2": 2})

    def test_comment_id_is_not_author(self):
        # شكل مخرجات فيسبوك: id معرّف التعليق لا المؤلف —
        # لا يجوز اعتباره مؤلفًا فيُحذف صوت مشروع.
        comments = [{"text": "1", "id": "x"},
                    {"text": "1", "id": "x"}]
        self.assertEqual(dv.tally(comments)["votes"]["1"], 2)

    def test_bad_options_raise_arabic(self):
        with self.assertRaises(dv.DilemmaVotesError):
            dv.tally(["1"], options=("1",))
        with self.assertRaises(dv.DilemmaVotesError):
            dv.tally(["1"], options=("1", "واحد"))


class TestLoadAndReport(unittest.TestCase):
    def test_load_facebook_shape(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "c.json")
            pathlib.Path(path).write_text(json.dumps(
                {"data": [{"text": "1"}, {"text": "2"}]}),
                encoding="utf-8")
            self.assertEqual(len(dv.load_comments(path)), 2)

    def test_load_jsonl_and_plain_lines(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "c.txt")
            pathlib.Path(path).write_text(
                '{"text": "1"}\n2\n', encoding="utf-8")
            comments = dv.load_comments(path)
            self.assertEqual(dv.tally(comments)["counted"], 2)

    def test_missing_file_arabic_error(self):
        with self.assertRaises(dv.DilemmaVotesError):
            dv.load_comments("/nonexistent/comments.json")

    def test_report_mentions_small_sample(self):
        report = dv.format_report(dv.tally(["1", "2", "2"]))
        self.assertIn("عينة صغيرة", report)
        self.assertIn("2: 2 صوتًا", report)


if __name__ == "__main__":
    unittest.main()
