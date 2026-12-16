#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""انحدار عيوب تجربة الاستخدام اليومي (2026-12-13):
معضلة daily أول سطر، افتراضيات Veo Lite، help-ar لأمر واحد،
تغطية groups للـ197، افتراضيات طبيعية، --json في
version/status، وسطر حكم status."""
import contextlib
import datetime
import io
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))

from lib import command_groups, daily, help_ar
import studio


def _capture(fn, *args, **kwargs):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = fn(*args, **kwargs)
    return rc, buf.getvalue()


class TestDailyDilemma(unittest.TestCase):
    def test_dilemma_line_forms(self):
        # صيغة قصيرة v2 (2026-12-16): خط الأساس صفر إجابات.
        self.assertEqual(
            daily.dilemma_line(""),
            "اكتب 1 أو 2 👇 1: زيّه — 2: غيره")
        self.assertEqual(
            daily.dilemma_line("لو كنت مكانه؟"),
            "اكتب 1 أو 2 👇 لو كنت مكانه؟ 1: زيّه — 2: غيره")
        self.assertEqual(
            daily.dilemma_line("اكتب 1 أو 2: 1 = أ، 2 = ب؟"),
            "اكتب 1 أو 2 👇 1: أ — 2: ب")

    def test_first_comment_dilemma_first_no_follow_gate(self):
        text = daily.build_first_comment("قصة", "عبرة.", "", 2)
        self.assertTrue(text.splitlines()[0].startswith(
            "اكتب 1 أو 2"))
        self.assertNotIn("اعمل متابعة عشان", text)
        self.assertIn("لو حابب", text)

    def test_plan_caption_first_line_and_warnings(self):
        with tempfile.TemporaryDirectory() as tmp:
            queue = os.path.join(tmp, "queue.md")
            with open(queue, "w", encoding="utf-8") as f:
                f.write("# طابور\n\n## في الانتظار\n\n"
                        "1. **قصة** — منشور واحد\n")
            cfg = {"paths": {"queue_file": queue,
                             "videos_dir": tmp},
                   "publish": {"page_id": "1"},
                   "veo": {"balance_units": 750}}
            plan = daily.plan_daily(cfg, "morning", moral="عبرة.")
            self.assertTrue(plan["caption"].splitlines()[0]
                            .startswith("اكتب 1 أو 2"))
            self.assertEqual(plan["caption"].splitlines()[0],
                             plan["first_comment"].splitlines()[0])
            joined = "\n".join(plan["warnings"])
            self.assertIn("50 كريدت/يوم", joined)
            self.assertIn("updated_at", joined)
            self.assertIn("تنبيه:", daily.format_plan(plan))

    def test_default_slot_by_time(self):
        self.assertEqual(daily.default_slot(
            datetime.datetime(2026, 12, 13, 9)), "morning")
        self.assertEqual(daily.default_slot(
            datetime.datetime(2026, 12, 13, 21)), "evening")

    def test_veo_defaults_lite(self):
        self.assertEqual(studio.DEFAULTS["veo"]["daily_cost_min"], 10)
        self.assertEqual(studio.DEFAULTS["veo"]["daily_cost_max"], 50)


class TestDiscovery(unittest.TestCase):
    def test_help_ar_single_command(self):
        text = help_ar.command_help("daily")
        self.assertIn("مساعدة «daily»", text)
        self.assertNotIn("مساعدة «doctor»", text)
        self.assertIsNone(help_ar.command_help("لا-يوجد-أمر"))
        rc, out = _capture(help_ar.print_help, "daily")
        self.assertTrue(rc)
        self.assertIn("daily", out)

    def test_groups_cover_all_195(self):
        flat = [c for members in command_groups.GROUPS.values()
                for c in members]
        self.assertEqual(len(flat), 203)
        self.assertEqual(len(set(flat)), 203)
        self.assertEqual(sorted(command_groups.GROUPS),
                         ["ai", "audio", "growth", "meta", "publish",
                          "reliability", "team", "video"])


class TestNaturalDefaultsAndJson(unittest.TestCase):
    def test_version_json(self):
        rc, out = _capture(studio.cmd_version, as_json=True)
        self.assertEqual(rc, 0)
        self.assertEqual(json.loads(out)["version"], studio.VERSION)

    def test_status_verdict_and_json(self):
        cfg = json.loads(json.dumps(studio.DEFAULTS))
        cfg["omniroute"]["base_url"] = "http://127.0.0.1:9"
        cfg["openmontage"]["root"] = "/nonexistent-om"
        cfg["concat"]["bin"] = "/nonexistent-concat"
        cfg["headless"]["editor"] = "/nonexistent-headless"
        rc, out = _capture(studio.cmd_status, cfg)
        self.assertTrue(out.splitlines()[0].startswith(
            "الحكم: ينقصك كذا"), out)
        rc, out = _capture(studio.cmd_status, cfg, as_json=True)
        data = json.loads(out)
        self.assertFalse(data["ok"])
        self.assertTrue(data["missing"])

    def test_queue_pending_all_platforms(self):
        with tempfile.TemporaryDirectory() as tmp:
            queue = os.path.join(tmp, "queue.md")
            with open(queue, "w", encoding="utf-8") as f:
                f.write("# طابور\n\n## في الانتظار\n\n"
                        "1. **قصة** — منشور واحد\n")
            cfg = {"paths": {"queue_file": queue}}
            rc, out = _capture(studio.cmd_queue_pending, cfg, None)
            self.assertEqual(rc, 0)
            for plat in ("facebook", "youtube", "tiktok",
                         "instagram"):
                self.assertIn(plat, out)


if __name__ == "__main__":
    unittest.main()
