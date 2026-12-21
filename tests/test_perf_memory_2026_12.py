#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات محاكاة النشر وذاكرة الأداء والجدولة الذكية."""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))

from lib import perf_memory as pm
from lib import publish_sim as ps

PAYLOAD = {"title": "جوّزوها غصب عنها", "text": "اكتب 1 أو 2",
           "video_ref": "v1.mp4"}


def _rec(hour=20, views=100, hook="هوك قصير صادم", duration=55,
         day=1):
    return {"platform": "youtube", "title": "قصة %d" % day,
            "hook": hook, "duration_s": duration,
            "published_at": "2026-12-%02dT%02d:00:00" % (day, hour),
            "measured_at": "2026-12-%02dT%02d:00:00"
                           % (day + 1, hour),
            "views": views, "source": "yt-research"}


class TestPublishSim(unittest.TestCase):
    def test_success_all_platforms(self):
        plats = {n: ps.SimulatedPlatform(n, ["success"])
                 for n in ps.PLATFORMS}
        report = ps.run_publish(PAYLOAD, plats, {})
        self.assertTrue(report["all_published"])
        self.assertEqual(sorted(report["published"]),
                         sorted(ps.PLATFORMS))

    def test_rerun_no_double_publish(self):
        plat = ps.SimulatedPlatform("tiktok", ["success", "success"])
        store = {}
        first = ps.run_publish(PAYLOAD, {"tiktok": plat}, store)
        second = ps.run_publish(PAYLOAD, {"tiktok": plat}, store)
        self.assertEqual(first["results"]["tiktok"]["status"],
                         "published")
        self.assertEqual(second["results"]["tiktok"]["status"],
                         "skipped_duplicate")
        self.assertEqual(plat.calls, 1)

    def test_unknown_not_success_and_blocks_retry(self):
        plat = ps.SimulatedPlatform("facebook",
                                    ["unknown", "success"])
        store = {}
        first = ps.run_publish(PAYLOAD, {"facebook": plat}, store)
        self.assertEqual(first["results"]["facebook"]["status"],
                         "unconfirmed")
        self.assertFalse(first["all_published"])
        second = ps.run_publish(PAYLOAD, {"facebook": plat}, store)
        self.assertEqual(second["results"]["facebook"]["status"],
                         "needs_verify")
        self.assertEqual(plat.calls, 1)

    def test_captcha_and_session_blocked_human(self):
        for outcome in ("captcha", "session_expired"):
            plat = ps.SimulatedPlatform("tiktok", [outcome])
            report = ps.run_publish(PAYLOAD, {"tiktok": plat}, {})
            result = report["results"]["tiktok"]
            self.assertEqual(result["status"], "blocked_human")
            self.assertEqual(result["reason"], outcome)
            self.assertFalse(report["all_published"])

    def test_rejected_is_explicit_failure(self):
        plat = ps.SimulatedPlatform("youtube", ["rejected"])
        report = ps.run_publish(PAYLOAD, {"youtube": plat}, {})
        self.assertEqual(report["results"]["youtube"]["status"],
                         "failed")

    def test_text_limit_preflight_no_call(self):
        plat = ps.SimulatedPlatform("facebook", ["success"])
        payload = dict(PAYLOAD, text="x" * 2000)
        report = ps.run_publish(payload, {"facebook": plat}, {})
        result = report["results"]["facebook"]
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["reason"], "text_limit")
        self.assertEqual(plat.calls, 0)

    def test_platform_text_limit_outcome(self):
        plat = ps.SimulatedPlatform("tiktok", ["text_limit"])
        report = ps.run_publish(PAYLOAD, {"tiktok": plat}, {})
        self.assertEqual(report["results"]["tiktok"]["reason"],
                         "text_limit")

    def test_bad_inputs_named(self):
        with self.assertRaises(ps.PublishSimError):
            ps.SimulatedPlatform("snapchat", [])
        with self.assertRaises(ps.PublishSimError):
            ps.SimulatedPlatform("tiktok", ["explode"])
        with self.assertRaises(ps.PublishSimError):
            ps.run_publish({"title": ""},
                           {"tiktok": ps.SimulatedPlatform(
                               "tiktok", [])}, {})


class TestPerfMemory(unittest.TestCase):
    def test_record_roundtrip_and_bad_lines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "perf.jsonl")
            pm.append_record(_rec(), path)
            with open(path, "a", encoding="utf-8") as fh:
                fh.write("not json\n")
            loaded = pm.load_records(path)
            self.assertEqual(len(loaded["records"]), 1)
            self.assertEqual(loaded["bad_lines"], 1)

    def test_record_requires_source(self):
        rec = _rec()
        del rec["source"]
        with self.assertRaises(pm.PerfMemoryError):
            pm.validate_record(rec)

    def test_suggest_needs_sample(self):
        report = pm.suggest([_rec(day=d) for d in range(1, 5)])
        self.assertEqual(report["suggestions"], [])
        self.assertIn("لا اقتراح", report["note"])

    def test_suggest_hook_bucket_with_sample_sizes(self):
        records = ([_rec(day=d, views=1000,
                         hook="صدمة واحدة قصيرة")
                    for d in range(1, 5)]
                   + [_rec(day=d, views=100,
                           hook=" ".join(["كلمة"] * 15))
                      for d in range(5, 9)])
        report = pm.suggest(records)
        self.assertTrue(report["suggestions"])
        self.assertIn("عينة 4", report["suggestions"][0])

    def test_suggest_units_and_sample_sizes(self):
        # وحدة + حجم عينة كل شريحة والكلية (UX 2026-12-14).
        records = ([_rec(day=d, views=1000,
                         hook="صدمة واحدة قصيرة")
                    for d in range(1, 5)]
                   + [_rec(day=d, views=100,
                           hook=" ".join(["كلمة"] * 15))
                      for d in range(5, 9)])
        report = pm.suggest(records)
        self.assertEqual(report["unit"], "مشاهدة/يوم")
        self.assertIn("مشاهدة/يوم", report["suggestions"][0])
        self.assertIn("عينة 4 سجلات", report["suggestions"][0])
        self.assertIn("عينة كلية 8 سجلات",
                      report["suggestions"][0])
        text = pm.format_suggest(report)
        self.assertTrue(text.startswith(
            "ذاكرة الأداء: عينة 8 سجلات، وحدة المقارنة مشاهدة/يوم"))

    def test_suggest_raw_unit_without_measured_at(self):
        records = [_rec(day=d, views=100) for d in range(1, 9)]
        for rec in records:
            del rec["measured_at"]
        report = pm.suggest(records)
        self.assertIn("خام", report["unit"])
        self.assertIn("الوحدة:", report["note"])

    def test_schedule_keeps_current_without_evidence(self):
        records = [_rec(day=d, hour=20, views=100)
                   for d in range(1, 13)]
        report = pm.schedule(records)
        self.assertTrue(report["keep_current"])
        self.assertEqual(report["suggested_hours"], [])

    def test_schedule_suggests_strong_hour_only(self):
        records = ([_rec(day=d, hour=13, views=1000)
                    for d in range(1, 5)]
                   + [_rec(day=d, hour=20, views=100)
                      for d in range(5, 13)])
        report = pm.schedule(records)
        self.assertFalse(report["keep_current"])
        self.assertEqual(report["suggested_hours"][0]["hour"], 13)
        self.assertEqual(report["suggested_hours"][0]["n"], 4)

    def test_schedule_needs_sample(self):
        report = pm.schedule([_rec(day=d) for d in range(1, 6)])
        self.assertTrue(report["keep_current"])
        self.assertIn("تبقى", report["note"])



class TestScheduleCairoHour(unittest.TestCase):
    """تدقيق 2026-12-20: ساعة UTC تُقارن بمواعيد قاهرة."""

    def test_zulu_evening_bucket_is_20_cairo(self):
        records = []
        for day in range(1, 13):
            rec = _rec(day=day, views=1000)
            rec["published_at"] = (
                "2026-12-%02dT18:30:00Z" % day)
            rec["measured_at"] = (
                "2026-12-%02dT18:30:00Z" % (day + 1))
            records.append(rec)
        report = pm.schedule(records)
        self.assertIn("20", report["by_hour"])
        self.assertNotIn("18", report["by_hour"])
        self.assertEqual(report["suggested_hours"], [])

if __name__ == "__main__":
    unittest.main()
