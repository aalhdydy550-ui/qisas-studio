#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""انحدار عيوب تجربة 2026-12-14 (ب–هـ): معدل حديث مضلل،
ثقة perf-memory، تعريب الحالات، علامة الأوامر التجريبية."""
import io
import os
import sys
import unittest
from contextlib import redirect_stderr
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))

from lib import caption_check, command_groups, metrics_board as mb
from lib import perf_memory as pm, state_unify, weekly_report

NOW = datetime(2026, 12, 14, 12, 0, tzinfo=timezone.utc)


def _channel(latest_published, latest_rate=100.0):
    return {"title": "قناة", "handle": "@x", "subscribers": 10,
            "video_count": 5, "total_views": 500, "quota_units": 3,
            "latest_videos": [
                {"title": "جديد", "views": 4,
                 "views_per_day": latest_rate,
                 "published_at": latest_published, "url": "u1"},
                {"title": "قديم", "views": 100,
                 "views_per_day": 10.0,
                 "published_at": "2026-12-01T12:00:00Z",
                 "url": "u2"}]}


class TestFreshVideoRate(unittest.TestCase):
    def test_minutes_old_video_rate_hidden_and_labelled(self):
        s = mb.summarize_channel(
            _channel("2026-12-14T11:50:00Z"), now=NOW)
        latest = s["latest_video"]
        self.assertTrue(latest["fresh"])
        self.assertIsNone(latest["views_per_day"])
        text = mb.format_pre_upload(dict(s, available=True,
                                         quota={}))
        self.assertIn("حديث", text)
        self.assertNotIn("100.0/يوم", text)

    def test_day_old_video_rate_shown(self):
        s = mb.summarize_channel(
            _channel("2026-12-13T11:00:00Z", latest_rate=4.0),
            now=NOW)
        self.assertFalse(s["latest_video"]["fresh"])
        self.assertEqual(s["latest_video"]["views_per_day"], 4.0)

    def test_unknown_age_rate_hidden(self):
        s = mb.summarize_channel(_channel(""), now=NOW)
        self.assertIsNone(s["latest_video"]["views_per_day"])
        self.assertIn("غير معروف", s["latest_video"]["rate_note"])

    def test_fresh_outlier_rate_hidden(self):
        ch = _channel("2026-12-01T12:00:00Z", latest_rate=10.0)
        ch["latest_videos"][0]["views"] = 1000
        ch["latest_videos"].append(
            {"title": "شاذ حديث", "views": 900,
             "views_per_day": 9000.0,
             "published_at": "2026-12-14T11:00:00Z", "url": "u3"})
        for i in range(3):
            ch["latest_videos"].append(
                {"title": "عادي %d" % i, "views": 50,
                 "views_per_day": 5.0,
                 "published_at": "2026-12-01T12:00:00Z",
                 "url": "u%d" % (4 + i)})
        s = mb.summarize_channel(ch, now=NOW)
        fresh = [o for o in s["outliers"] if o["fresh"]]
        self.assertTrue(fresh)
        self.assertIsNone(fresh[0]["views_per_day"])


def _rec(day, hour=20, views=100, hook="هوك قصير صادم"):
    return {"platform": "youtube", "title": "قصة %d" % day,
            "hook": hook, "duration_s": 55,
            "published_at": "2026-11-%02dT%02d:00:00" % (day, hour),
            "measured_at": "2026-11-%02dT%02d:00:00"
                           % (day + 1, hour),
            "views": views, "source": "اختبار"}


class TestPerfConfidence(unittest.TestCase):
    def test_suggest_small_sample_low_confidence(self):
        records = ([_rec(d, views=1000) for d in range(1, 5)]
                   + [_rec(d, views=100,
                           hook=" ".join(["كلمة"] * 15))
                      for d in range(5, 9)])
        report = pm.suggest(records)
        self.assertEqual(report["confidence"], "low")
        self.assertEqual(report["confidence_label_ar"],
                         "ثقة منخفضة")
        self.assertIn("ثقة منخفضة", report["suggestions"][0])
        self.assertIn("لا حكم", report["suggestions"][0])
        self.assertIn("ثقة منخفضة", pm.format_suggest(report))

    def test_suggest_large_sample_not_low(self):
        records = ([_rec(d, views=1000) for d in range(1, 16)]
                   + [_rec(d, views=100,
                           hook=" ".join(["كلمة"] * 15))
                      for d in range(16, 29)])
        # أيام نوفمبر 1..28 فقط في _rec — عينة 28 وشريحة ≥13
        report = pm.suggest(records)
        self.assertNotEqual(report["confidence"], "low")
        self.assertNotIn("ثقة منخفضة", report["suggestions"][0])

    def test_schedule_small_sample_low_confidence(self):
        records = ([_rec(d, hour=13, views=1000)
                    for d in range(1, 5)]
                   + [_rec(d, hour=20, views=100)
                      for d in range(5, 13)])
        report = pm.schedule(records)
        self.assertEqual(report["confidence"], "low")
        self.assertEqual(
            report["suggested_hours"][0]["confidence"], "low")
        self.assertIn("ثقة منخفضة", report["note"])
        self.assertIn("لا حكم", report["note"])
        text = weekly_report.format_perf(records)
        self.assertIn("ثقة منخفضة", text)


class TestArabicStatusLabels(unittest.TestCase):
    def test_status_label_maps_and_passes_arabic(self):
        self.assertEqual(state_unify.status_label("done"), "ناجح")
        self.assertEqual(state_unify.status_label("running"),
                         "جارٍ")
        self.assertEqual(state_unify.status_label("pending"),
                         "معلّق")
        self.assertEqual(state_unify.status_label("جارٍ"), "جارٍ")
        self.assertIn("غير معروفة",
                      state_unify.status_label("weird-state"))
        self.assertEqual(state_unify.status_label(""), "؟")

    def test_caption_warning_is_arabic(self):
        buf = io.StringIO()
        with redirect_stderr(buf):
            caption_check.check_sync_fields(
                ["قال"], {"impactWord": "الظلم"}, scene="م1")
        self.assertIn("تحذير:", buf.getvalue())
        self.assertNotIn("WARNING", buf.getvalue())


class TestExperimentalCommands(unittest.TestCase):
    EXPECTED = {"run-policy", "flow-graph", "agent-ui",
                "mcp-kit", "boundary", "routine-guard"}

    def _schema(self, names=None):
        if names is None:
            names = sorted({c for m in
                            command_groups.GROUPS.values()
                            for c in m})
        return {"commands": [{"name": n} for n in names]}

    def test_experimental_set_exact_and_in_groups(self):
        self.assertEqual(set(command_groups.EXPERIMENTAL),
                         self.EXPECTED)
        flat = {c for m in command_groups.GROUPS.values()
                for c in m}
        self.assertTrue(self.EXPECTED <= flat)

    def test_display_name_labels_only_experimental(self):
        for cmd in self.EXPECTED:
            self.assertEqual(
                command_groups.display_name(cmd),
                "%s (تجريبي)" % cmd)
            self.assertTrue(command_groups.is_experimental(cmd))
        self.assertEqual(command_groups.display_name("run"), "run")
        self.assertFalse(command_groups.is_experimental("run"))
        self.assertFalse(command_groups.is_experimental(None))

    def test_discovery_via_schema_and_detailed_groups(self):
        schema = self._schema()
        self.assertEqual(
            set(command_groups.experimental_commands(schema)),
            self.EXPECTED)
        detailed = command_groups.list_groups_detailed(schema)
        marked = {e["name"] for members in detailed.values()
                  for e in members if e["experimental"]}
        self.assertEqual(marked, self.EXPECTED)
        for members in detailed.values():
            for entry in members:
                if entry["experimental"]:
                    self.assertIn("(تجريبي)", entry["display"])
        # مخطط أقدم بلا أمر تجريبي: لا يظهر
        old = self._schema(["run", "doctor"])
        self.assertEqual(
            command_groups.experimental_commands(old), [])


if __name__ == "__main__":
    unittest.main()
