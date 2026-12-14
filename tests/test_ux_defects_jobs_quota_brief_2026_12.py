#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""انحدار عيوب تجربة مثبتة (2026-12-14):

1. `jobs`/`groups` بلا فعل فرعي = list افتراضيًا لا خطأ.
2. `studio-ai quota` بشري عربي بلا مفاتيح خام، و--json كما هو.
3. `brief` عناوين عربية، و«يومك» يجمع المتماثل بعدّاد تكرار.
4. `--json` بعد الأمر: رسالة قصيرة بالمثال الصحيح، بلا جدار
   استخدام وبلا اقتراح عبثي «هل تقصد --json؟».
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from lib import argparse_ar, daily_brief, studio_ai


def _cli(*args):
    return subprocess.run(
        [sys.executable, "studio.py", *args],
        cwd=ROOT, capture_output=True, text=True, timeout=120)


class TestBareJobsGroups(unittest.TestCase):
    def test_bare_jobs_defaults_to_list(self):
        bare = _cli("jobs")
        listed = _cli("jobs", "list")
        self.assertEqual(bare.returncode, 0, bare.stderr)
        self.assertEqual(listed.returncode, 0, listed.stderr)
        self.assertEqual(bare.stdout, listed.stdout)

    def test_bare_groups_defaults_to_list(self):
        bare = _cli("groups")
        listed = _cli("groups", "list")
        self.assertEqual(bare.returncode, 0, bare.stderr)
        self.assertEqual(listed.returncode, 0, listed.stderr)
        self.assertEqual(bare.stdout, listed.stdout)
        self.assertIn("video:", bare.stdout)


class TestQuotaArabic(unittest.TestCase):
    STATUS = {
        "date": "2026-12-14",
        "providers": {
            "gemini-lite": {"used": 8, "limit": 500,
                            "remaining": 492,
                            "used_ratio": 0.016,
                            "remaining_ratio": 0.984,
                            "warning_ar": None},
            "nemotron": {"used": 1, "limit": None,
                         "remaining": None, "used_ratio": None,
                         "remaining_ratio": None,
                         "warning_ar": None},
        },
        "warnings_ar": [],
    }

    def test_format_quota_ar_no_raw_keys(self):
        text = studio_ai.format_quota_ar(self.STATUS)
        self.assertIn("اليوم 2026-12-14", text)
        self.assertIn("gemini-lite: استُخدم 8 من 500", text)
        self.assertIn("المتبقي 492", text)
        self.assertIn("nemotron: استُخدم 1 (لا حد يومي معلن)",
                      text)
        for raw in ("date:", "providers:", "used:", "limit:",
                    "remaining", "used_ratio"):
            self.assertNotIn(raw, text)

    def test_quota_cli_human_arabic_json_unchanged(self):
        human = _cli("studio-ai", "quota")
        self.assertEqual(human.returncode, 0, human.stderr)
        self.assertIn("حصة مساعد الاستوديو", human.stdout)
        self.assertIn("استُخدم", human.stdout)
        for raw in ("date:", "providers:", "used:", "limit:"):
            self.assertNotIn(raw, human.stdout)
        proc = _cli("--json", "studio-ai", "quota")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        doc = json.loads(proc.stdout)
        self.assertIn("date", doc)
        self.assertIn("providers", doc)
        for info in doc["providers"].values():
            self.assertIn("used", info)
            self.assertIn("limit", info)


class TestBriefArabicDedupe(unittest.TestCase):
    def test_section_titles_arabic_only(self):
        brief = daily_brief.build_brief(
            "2026-12-14", your_day=[{"title": "نشر الشورت"}])
        text = daily_brief.render_brief(brief)
        for title in ("يحتاجك", "يومك", "بريد مهم", "روتينات"):
            self.assertIn("## %s" % title, text)
        for english in ("Needs you", "Your day",
                        "Important emails", "Routines"):
            self.assertNotIn(english, text)

    def test_your_day_dedupes_identical_with_counter(self):
        with tempfile.TemporaryDirectory() as td:
            runs = Path(td) / "runs"
            runs.mkdir()
            same = {"date": "2026-12-14T09:00:00",
                    "facebook": {"views": 181,
                                 "caption": "اكتب 1 أو 2: معضلة"}}
            for i in range(4):
                (runs / ("analyze-20261214-09000%d.json" % i)
                 ).write_text(json.dumps(same, ensure_ascii=False),
                              encoding="utf-8")
            other = {"date": "2026-12-14T10:00:00",
                     "facebook": {"views": 0,
                                  "caption": "تحليل آخر مختلف"}}
            (runs / "analyze-20261214-100000.json").write_text(
                json.dumps(other, ensure_ascii=False),
                encoding="utf-8")
            brief = daily_brief.build_brief_from_runs(
                str(runs), date="2026-12-14")
            rows = brief["sections"]["your_day"]
            self.assertEqual(len(rows), 2)
            repeated = [r for r in rows if "معضلة" in r["title"]]
            self.assertEqual(len(repeated), 1)
            self.assertIn("تكرر 4 مرة", repeated[0]["detail"])
            text = daily_brief.render_brief(brief)
            self.assertEqual(text.count("معضلة"), 1)
            self.assertIn("## يومك", text)


class TestGlobalJsonMisplaced(unittest.TestCase):
    def test_translate_error_global_option_example(self):
        text = argparse_ar.translate_error(
            "unrecognized arguments: --json",
            known_options=["--json", "--quiet"],
            argv=["today", "--json"])
        self.assertIn("عالمي ويوضع قبل الأمر", text)
        self.assertIn("python3 studio.py --json today", text)
        self.assertNotIn("هل تقصد --json", text)
        text = argparse_ar.translate_error(
            "unrecognized arguments: --json",
            known_options=["--json"],
            argv=["studio-ai", "quota", "--json"])
        self.assertIn("python3 studio.py --json studio-ai quota",
                      text)

    def test_suggest_never_suggests_itself(self):
        self.assertIsNone(
            argparse_ar.suggest("--json", ["--json"]))
        self.assertEqual(
            argparse_ar.suggest("--vidoe", ["--video"]), "--video")

    def test_cli_misplaced_json_short_no_wall(self):
        for args, example in (
                (("today", "--json"),
                 "python3 studio.py --json today"),
                (("version", "--json"),
                 "python3 studio.py --json version"),
                (("studio-ai", "quota", "--json"),
                 "python3 studio.py --json studio-ai quota")):
            proc = _cli(*args)
            self.assertEqual(proc.returncode, 2, args)
            self.assertIn(example, proc.stderr)
            self.assertIn("قبل الأمر لا بعده", proc.stderr)
            self.assertNotIn("هل تقصد --json", proc.stderr)
            # بلا جدار: سطر واحد قصير، لا قائمة الأوامر.
            self.assertNotIn("الاستخدام:", proc.stderr)
            self.assertLess(len(proc.stderr), 300)
            self.assertEqual(
                len(proc.stderr.strip().splitlines()), 1)

    def test_cli_arg_error_no_usage_wall(self):
        proc = _cli("queue", "lst")
        self.assertEqual(proc.returncode, 2)
        self.assertIn("هل تقصد «list»؟", proc.stderr)
        self.assertNotIn("الاستخدام:", proc.stderr)
        self.assertEqual(
            len(proc.stderr.strip().splitlines()), 1)


if __name__ == "__main__":
    unittest.main()


class JobsStatusArabic(unittest.TestCase):
    def test_jobs_status_arabic(self):
        from lib.job_registry import format_jobs
        out = format_jobs([{"started_at": "2026-12-14T10:00", "kind": "run",
                            "title": "x", "status": "done", "job_id": "j1"},
                           {"started_at": "2026-12-14T11:00", "kind": "run",
                            "title": "y", "status": "failed", "job_id": "j2"}])
        self.assertIn("ناجح", out)
        self.assertIn("فاشل", out)
        self.assertNotIn("— done", out)
        self.assertNotIn("— failed", out)
