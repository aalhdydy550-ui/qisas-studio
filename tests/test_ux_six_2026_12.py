#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات عيوب تجربة ستة (أمر المستخدم «اصلح» 2026-12-14).

(أ) أخطاء argparse عربية — lib.argparse_ar
(ب) version بلا لغة داخلية — lib.version_info
(ج) status مفهوم — lib.status_ar
(د) موجّهات Veo في daily حقيقية أو نقص صريح — lib.daily
(هـ) routines missed مفهوم — lib.schedule_watch
(و) help-ar الافتراضي ملخص مجموعات — lib.help_ar
"""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))

from lib import argparse_ar, daily, help_ar, schedule_watch
from lib import status_ar, version_info


class TestArgparseAr(unittest.TestCase):
    def test_unknown_subcommand_suggests_near(self):
        text = argparse_ar.translate_error(
            "argument cmd: invalid choice: 'dailly' (choose from "
            "'status', 'daily', 'doctor')")
        self.assertIn("ليس أمرًا معروفًا", text)
        self.assertIn("هل تقصد «daily»؟", text)
        self.assertNotIn("invalid choice", text)

    def test_unknown_option_suggests(self):
        text = argparse_ar.translate_error(
            "unrecognized arguments: --vidoe x.mp4",
            known_options=["--video", "--title"])
        self.assertIn("وسيط غير معروف: --vidoe", text)
        self.assertIn("هل تقصد --video؟", text)

    def test_missing_required_and_missing_command(self):
        self.assertIn("ينقص وسيط مطلوب: --video",
                      argparse_ar.translate_error(
                          "the following arguments are required: "
                          "--video"))
        self.assertIn("لم تُحدّد أمرًا",
                      argparse_ar.translate_error(
                          "the following arguments are required: cmd"))

    def test_expected_value_and_bad_number_and_bad_choice(self):
        self.assertIn("يحتاج قيمة",
                      argparse_ar.translate_error(
                          "argument --video: expected one argument"))
        self.assertIn("رقمًا صحيحًا",
                      argparse_ar.translate_error(
                          "argument --count: invalid int value: 'كثير'"))
        text = argparse_ar.translate_error(
            "argument --lang: invalid choice: 'fr' "
            "(choose from 'ar', 'en')")
        self.assertIn("غير مسموحة", text)
        self.assertIn("ar، en", text)

    def test_parser_error_is_arabic_exit2(self):
        parser = argparse_ar.ArabicArgumentParser(prog="studio")
        sub = parser.add_subparsers(
            dest="cmd", required=True,
            parser_class=argparse_ar.ArabicArgumentParser)
        sub.add_parser("daily")
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            with self.assertRaises(SystemExit) as ctx:
                parser.parse_args(["dailly"])
        self.assertEqual(ctx.exception.code, 2)
        self.assertIn("هل تقصد «daily»؟", err.getvalue())
        self.assertNotIn("invalid choice", err.getvalue())
        # انحدار CI (2026-12-15): صيغة choose from بلا اقتباس
        # في إصدارات بايثون أحدث — الاقتراح لا يسقط معها.
        text = argparse_ar.translate_error(
            "argument cmd: invalid choice: 'dailly' "
            "(choose from daily, queue)")
        self.assertIn("هل تقصد «daily»؟", text)

    def test_help_summary_replaces_wall(self):
        parser = argparse_ar.ArabicArgumentParser(prog="studio")
        parser.help_summary = "ملخص قصير\n"
        self.assertEqual(parser.format_help(), "ملخص قصير\n")


class TestVersionInfo(unittest.TestCase):
    def _log(self, entries):
        fd, path = tempfile.mkstemp(suffix=".json")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(entries, f)
        self.addCleanup(os.unlink, path)
        return path

    def test_known_state_simple_language(self):
        path = self._log([
            {"owner": "o", "repo": "r", "commit_sha": "d" * 40},
            {"owner": "aalhdydy550-ui", "repo": "qisas-studio",
             "commit_sha": "abcdef1234567890"}])
        state = version_info.read_sync_state(path)
        text = version_info.format_version("0.2.0", state)
        self.assertIn("الإصدار 0.2.0", text)
        self.assertIn("aalhdydy550-ui/qisas-studio", text)
        self.assertIn("abcdef12", text)
        self.assertIn("update --dry-run", text)
        for jargon in ("سجل المزامنة", "إدخالًا حقيقيًا", "بلا شبكة"):
            self.assertNotIn(jargon, text)

    def test_unknown_state_never_fails(self):
        self.assertIsNone(version_info.read_sync_state(
            "/nonexistent/sync.json"))
        text = version_info.format_version("0.2.0", None)
        self.assertIn("حالة التحديث: غير معروفة", text)
        doc = version_info.version_dict("0.2.0", None)
        self.assertFalse(doc["update"]["known"])


class TestStatusAr(unittest.TestCase):
    def test_providers_summarized_not_raw_wall(self):
        raw = ("\x1b[32mLoaded config\x1b[0m\n📋 Providers\n"
               + "\n".join("provider-%d active" % i
                           for i in range(10)))
        rows = status_ar.clean_provider_rows(raw)
        self.assertEqual(len(rows), 10)
        line = status_ar.providers_line(rows)
        self.assertIn("المزودون المفعّلون: 10", line)
        self.assertIn("و4 آخرون", line)
        self.assertNotIn("provider-9", line)

    def test_no_providers_gives_next_step(self):
        self.assertIn("فعّل مزودًا", status_ar.providers_line([]))

    def test_short_path_and_memory_context(self):
        self.assertEqual(
            status_ar.short_path("/home/user/workspace/videos",
                                 home="/home/user"),
            "~/workspace/videos")
        self.assertIn("غير موجود", status_ar.path_line(
            "/home/user/x", False, home="/home/user"))
        free, total = status_ar.read_memory_mb(
            "MemTotal:       8192000 kB\n"
            "MemAvailable:   4096000 kB\n")
        self.assertEqual((free, total), (4000, 8000))
        line = status_ar.memory_line(free, total)
        self.assertIn("جيجا", line)
        self.assertIn("50%", line)
        self.assertIn("تكفي", line)
        self.assertIn("قليلة جدًا", status_ar.memory_line(512, 8000))


class TestDailyScenePrompts(unittest.TestCase):
    def _plan(self, prompts):
        return {"story_title": "النجار الأمين", "draft_prompts": True,
                "scenes": [{"scene": i + 1, "prompt": p,
                            "duration_seconds": 8, "units": 10}
                           for i, p in enumerate(prompts)]}

    def test_filler_replaced_by_real_story_sentences(self):
        story = {"title": "النجار الأمين",
                 "note": "تحتاج جزأين — وجد النجار محفظة مليئة "
                         "بالذهب في السوق القديم. أعادها إلى "
                         "صاحبها العجوز رغم فقره الشديد."}
        plan = daily.real_scene_prompts(self._plan([
            "مشهد 1 من قصة «النجار الأمين»",
            "مشهد 2 من قصة «النجار الأمين»"]), story)
        prompts = [s["prompt"] for s in plan["scenes"]]
        self.assertIn("محفظة", prompts[0])
        self.assertIn("أعادها", prompts[1])
        self.assertEqual(plan["missing_prompts"], 0)

    def test_no_text_means_explicit_missing_not_filler(self):
        story = {"title": "النجار الأمين", "note": "منشور واحد"}
        plan = daily.real_scene_prompts(self._plan([
            "مشهد 1 من قصة «النجار الأمين»"]), story)
        prompt = plan["scenes"][0]["prompt"]
        self.assertNotIn("مشهد 1 من قصة", prompt)
        self.assertIn("لا يوجد نص قصة", prompt)
        self.assertTrue(plan["scenes"][0]["prompt_missing"])
        self.assertEqual(plan["missing_prompts"], 1)

    def test_plan_daily_veo_has_no_filler(self):
        with tempfile.TemporaryDirectory() as tmp:
            queue = os.path.join(tmp, "queue.md")
            with open(queue, "w", encoding="utf-8") as f:
                f.write("# طابور\n\n## في الانتظار\n\n"
                        "1. **قصة الاختبار** — منشور واحد\n")
            cfg = {"paths": {"queue_file": queue,
                             "videos_dir": tmp},
                   "publish": {"page_id": "1"},
                   "veo": {"balance_units": 750}}
            plan = daily.plan_daily(cfg, "morning")
            text = daily.format_plan(plan)
            self.assertNotIn("مشهد 1 من قصة", text)
            self.assertIn("بلا موجّه حقيقي", text)


class TestRoutinesMissedAr(unittest.TestCase):
    def test_zero_missed_is_good_news(self):
        text = schedule_watch.format_missed_summary([])
        self.assertIn("لا شيء", text)
        self.assertNotIn("صفًا", text)
        self.assertNotIn("منهار", text)

    def test_collapsed_explained_in_plain_words(self):
        entries = [{"routine": "morning", "count": 3,
                    "reason": "missed_window",
                    "ts": "2026-12-14T09:00:00"},
                   {"routine": "evening", "count": 1,
                    "reason": "missed_window",
                    "ts": "2026-12-14T20:30:00"}]
        text = schedule_watch.format_missed_summary(entries)
        self.assertIn("فات موعد 4 مرات", text)
        self.assertIn("تُدمج في سطر واحد", text)
        self.assertNotIn("منهار", text)
        line = schedule_watch.format_missed_entry(entries[0])
        self.assertIn("فات موعده ولم يعمل", line)
        self.assertIn("تكرر 3 مرات", line)

    def test_ledger_entry_translated(self):
        line = schedule_watch.format_ledger_entry(
            {"ts": "2026-12-14T09:00:00", "routine": "morning",
             "state": "skipped", "reason": "no_new_data",
             "count": 1})
        self.assertIn("تُخطّي", line)
        self.assertIn("لا بيانات جديدة", line)


class TestHelpSummary(unittest.TestCase):
    def test_summary_has_eight_groups_and_starters(self):
        text = help_ar.summary_text()
        for label in help_ar.GROUP_LABELS_AR.values():
            self.assertIn(label, text)
        self.assertIn("run --demo", text)
        self.assertIn("help-ar --all", text)
        # ملخص لا جدار: أقصر بكثير من الكامل.
        self.assertLess(len(text), len(help_ar.help_text()) // 4)

    def test_print_help_default_summary_full_on_request(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertTrue(help_ar.print_help())
        self.assertIn("المجموعات الثماني", out.getvalue())
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertTrue(help_ar.print_help(full=True))
        self.assertIn("بداية سريعة", out.getvalue())


if __name__ == "__main__":
    unittest.main()
