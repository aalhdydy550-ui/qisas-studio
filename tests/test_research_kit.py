#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات research-kit — خطة بحث متوازية وسجل مصادر وتحقق.

أنماط Parallel Search/Grok X من الصفر: بلا شبكة وبلا مفاتيح؛
وقت مُحقن والحالة في مجلد مؤقت لكل اختبار.
"""
import argparse
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from lib import research_kit as rk  # noqa: E402

T0 = 1_800_000_000.0


class TestResearchKit(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.dir.name, "research.json")
        self.kit = rk.ResearchKit(self.path)

    def tearDown(self):
        self.dir.cleanup()

    def _init(self, **kw):
        return self.kit.init(
            "حقيقة قصة العنزة المباركة",
            ["أصل الحكاية|حكاية العنزة المباركة;العنزة المباركة تراث",
             "أين وقعت|قرية العنزة المباركة",
             "من رواها|راوي العنزة المباركة",
             "عبرتها|عبرة العنزة المباركة"],
            T0, max_parallel=2, **kw)

    def test_parallel_waves_and_limits(self):
        plan = self._init()
        self.assertEqual(len(plan["waves"]), 2)
        self.assertEqual(len(plan["waves"][0]), 2)
        self.assertEqual(plan["limits"]["max_queries"], 5)
        self.assertIn("تغادر الجهاز", plan["provider_needs_ar"])
        with self.assertRaises(rk.ResearchError):
            rk.ResearchKit(self.path).init("ثانٍ", ["سؤال"], T0)

    def test_plan_validation_and_privacy(self):
        with self.assertRaises(rk.ResearchError):
            self.kit.init("", ["سؤال"], T0)
        with self.assertRaises(rk.ResearchError):
            self.kit.init("هدف", [], T0)
        with self.assertRaises(rk.ResearchError):
            self.kit.init("هدف", ["سؤال|أ;ب;ج;د;هـ;و"], T0)
        with self.assertRaises(rk.ResearchError):
            self.kit.init("هدف", ["سؤال", "سؤال"], T0)
        # بريد/سر في الاستعلام لا يغادر الجهاز
        with self.assertRaises(rk.ResearchError):
            self.kit.init("هدف", ["راسل a@b.com عن القصة"], T0)
        with self.assertRaises(rk.ResearchError):
            self.kit.init("هدف", ["سؤال"], T0, max_parallel=99)

    def test_source_ledger_rules(self):
        self._init(max_sources=2, max_fetches=1)
        src = self.kit.add_source(
            "https://www.example.com/story", "الحكاية", T0,
            publisher="موقع تراث", excerpt="عادت العنزة إلى صاحبها",
            question="أصل الحكاية")
        self.assertEqual(src["id"], "s1")
        self.assertEqual(src["domain"], "example.com")
        with self.assertRaises(rk.ResearchError):  # مكرر
            self.kit.add_source("https://www.example.com/story/",
                                "مكرر", T0)
        with self.assertRaises(rk.ResearchError):  # توكن في الرابط
            self.kit.add_source(
                "https://example.org/x?token=abc", "سر", T0)
        with self.assertRaises(rk.ResearchError):  # سؤال مجهول
            self.kit.add_source("https://example.org/y", "ي", T0,
                                question="لا يوجد")
        self.kit.add_source("https://archive.org/z", "أرشيف", T0)
        with self.assertRaises(rk.ResearchError):  # سقف المصادر
            self.kit.add_source("https://third.net/a", "ثالث", T0)
        # جلب الصفحات منفصل بسقفه
        self.assertEqual(
            self.kit.record_fetch("https://example.com/story")
            ["fetches_left"], 0)
        with self.assertRaises(rk.ResearchError):
            self.kit.record_fetch("https://example.com/other")

    def _two_sources(self):
        self._init()
        self.kit.add_source(
            "https://example.com/a", "أ", T0,
            excerpt="عَادَتِ الْعَنْزَةُ إِلَى صَاحِبِهَا ليلًا",
            question="أصل الحكاية")
        self.kit.add_source(
            "https://archive.org/b", "ب", T0,
            excerpt="رجعت العنزة الى صاحبها في الليل",
            question="أصل الحكاية")

    def test_claim_verified_across_domains_arabic_match(self):
        self._two_sources()
        # اقتباس بلا تشكيل يطابق مقتطفًا مشكولًا بعد التطبيع
        self.kit.add_claim(
            "عادت العنزة لصاحبها ليلًا",
            ["s1:عادت العنزة إلى صاحبها", "s2:العنزة الى صاحبها"])
        result = self.kit.verify()
        self.assertEqual(result["claims"][0]["state"], "verified")
        self.assertEqual(
            result["claims"][0]["support_domains"],
            ["archive.org", "example.com"])
        # أسئلة بلا مصدر تمنع الجاهزية رغم تأكد الادعاء
        self.assertFalse(result["ready_for_story"])
        self.assertEqual(len(result["unanswered_questions"]), 3)

    def test_claim_states_block_story(self):
        self._two_sources()
        self.kit.add_claim("ادعاء بمصدر واحد",
                           ["s1:عادت العنزة إلى صاحبها"])
        self.kit.add_claim("اقتباس مختلق",
                           ["s1:نص غير موجود أصلًا"])
        self.kit.add_claim(
            "ادعاء متنازع",
            ["s1:عادت العنزة إلى صاحبها",
             "s2:!رجعت العنزة الى صاحبها"])
        states = [c["state"] for c in self.kit.verify()["claims"]]
        self.assertEqual(states, ["single_source",
                                  "quote_mismatch", "contested"])
        self.assertFalse(self.kit.verify()["ready_for_story"])
        with self.assertRaises(rk.ResearchError):  # بلا اقتباس
            self.kit.add_claim("بلا مصدر", [])
        with self.assertRaises(rk.ResearchError):  # مصدر مجهول
            self.kit.add_claim("مجهول", ["s9:نص"])

    def test_ready_when_all_answered_and_verified(self):
        self.kit.init("هدف", ["سؤال واحد|استعلام"], T0)
        self.kit.add_source("https://example.com/a", "أ", T0,
                            excerpt="الحقيقة ثابتة هنا",
                            question="سؤال واحد")
        self.kit.add_source("https://archive.org/b", "ب", T0,
                            excerpt="الحقيقة ثابتة هنا أيضًا",
                            question="سؤال واحد")
        self.kit.add_claim("الحقيقة ثابتة",
                           ["s1:الحقيقة ثابتة", "s2:الحقيقة ثابتة"])
        result = rk.ResearchKit(self.path).verify()  # استمرارية
        self.assertTrue(result["ready_for_story"])


class TestSocialPlan(unittest.TestCase):
    def test_x_plan_declares_subscription_never_executes(self):
        plan = rk.social_plan(
            "x", "ردود فعل قصة العنزة", handles=["@qisas"],
            since="2026-12-01", until="2026-12-14",
            max_results=10, per_day=2)
        self.assertTrue(plan["read_only"])
        self.assertFalse(plan["executed"])
        self.assertEqual(plan["status"], "blocked_pending_access")
        self.assertIn("اشتراك", plan["requires_ar"])
        self.assertIn("لم يُنفَّذ", plan["next_ar"])
        self.assertIn("like", plan["forbidden_actions"])
        self.assertEqual(plan["handles"], ["@qisas"])

    def test_social_plan_rejects_writes_and_wide_scope(self):
        with self.assertRaises(rk.ResearchError):
            rk.social_plan("x", "انشر post عن القصة")
        with self.assertRaises(rk.ResearchError):
            rk.social_plan("x", "قصة", max_results=500)
        with self.assertRaises(rk.ResearchError):
            rk.social_plan("x", "قصة", per_day=100)
        with self.assertRaises(rk.ResearchError):
            rk.social_plan("x", "قصة", since="2026-12-14",
                           until="2026-12-01")
        with self.assertRaises(rk.ResearchError):
            rk.social_plan("myspace", "قصة")
        with self.assertRaises(rk.ResearchError):
            rk.social_plan("x", "راسل a@b.com")


class TestCli(unittest.TestCase):
    def test_register_and_main_roundtrip(self):
        ap = argparse.ArgumentParser()
        rk.register(ap.add_subparsers(dest="command"))
        args = ap.parse_args(["research-kit", "verify"])
        self.assertEqual(args.action, "verify")
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "r.json")
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = rk.main([
                    "research-kit", "init", "--file", path,
                    "--objective", "هدف قصة",
                    "--subquestion", "أصلها|أصل القصة",
                    "--now", str(T0), "--json"])
            self.assertEqual(code, 0)
            self.assertIn("waves", json.loads(out.getvalue()))
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = rk.main([
                    "research-kit", "social-plan",
                    "--platform", "x", "--query", "ردود القصة",
                    "--json"])
            self.assertEqual(code, 0)
            self.assertFalse(json.loads(out.getvalue())["executed"])
            # verify بلا ادعاءات: غير جاهز → خروج 1
            with contextlib.redirect_stdout(io.StringIO()):
                code = rk.main(["research-kit", "verify",
                                "--file", path])
            self.assertEqual(code, 1)


if __name__ == "__main__":
    unittest.main()
