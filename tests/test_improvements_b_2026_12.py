#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات تحسينات «كلها» جولة 2 — الجزء ب.

تنبيه تراجع أسبوعي، اختبار دخان (بمحقونات، بلا Piper حقيقي)،
وحارس انحراف مرجع الأوامر العربي عن help-ar.
"""
import json
import os
import tempfile
import unittest
from datetime import datetime, timezone

from lib import commands_doc, help_ar, metrics_board as mb, smoke_test

NOW = datetime(2026, 12, 13, 6, 0, tzinfo=timezone.utc)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _board(fb_views, yt_median):
    return {
        "facebook": {"available": True, "insights": {"results": [
            {"metrics": [{"field": "views", "value": None,
                          "rendered_text": "%s vs prior (-49%%)"
                                           % format(fb_views, ",")}]}]}},
        "youtube": {"available": True,
                    "median_views_latest": yt_median}}


class TestDeclineAlert(unittest.TestCase):
    def test_alert_over_threshold(self):
        history = [{"date": "2026-12-06",
                    "facebook_views_7d": 10000.0,
                    "youtube_median_views": 100.0}]
        report = mb.decline_report(_board(6000, 95), history, now=NOW)
        self.assertTrue(report["has_basis"])
        self.assertEqual(len(report["alerts"]), 1)
        self.assertIn("فيسبوك", report["alerts"][0])
        self.assertIn("-40.0%", report["alerts"][0])
        self.assertIn("⚠", mb.format_decline(report))

    def test_no_alert_within_threshold(self):
        history = [{"date": "2026-12-06",
                    "facebook_views_7d": 10000.0,
                    "youtube_median_views": 100.0}]
        report = mb.decline_report(_board(9000, 120), history, now=NOW)
        self.assertEqual(report["alerts"], [])
        self.assertIn("لا تراجع فوق الحد", mb.format_decline(report))

    def test_no_basis_named_not_invented(self):
        report = mb.decline_report(_board(6000, 95), [], now=NOW)
        self.assertFalse(report["has_basis"])
        self.assertIn("لا أساس للمقارنة", mb.format_decline(report))
        # لقطة حديثة جدًا ليست أساسًا أسبوعيًا
        recent = [{"date": "2026-12-12",
                   "facebook_views_7d": 10000.0,
                   "youtube_median_views": 100.0}]
        self.assertFalse(
            mb.decline_report(_board(1, 1), recent, now=NOW)
            ["has_basis"])

    def test_custom_threshold_and_missing_numbers(self):
        history = [{"date": "2026-12-06",
                    "facebook_views_7d": None,
                    "youtube_median_views": 100.0}]
        report = mb.decline_report(_board(6000, 80), history,
                                   threshold=-10, now=NOW)
        self.assertEqual(len(report["alerts"]), 1)
        self.assertIn("يوتيوب", report["alerts"][0])
        self.assertIn("لا مقارنة", mb.format_decline(report))

    def test_history_roundtrip_and_board_wiring(self):
        tmp = tempfile.mkdtemp()
        history = os.path.join(tmp, "history.jsonl")
        with open(history, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(
                {"date": "2026-12-06", "facebook_views_7d": 10000.0,
                 "youtube_median_views": 100.0}) + "\n")
            fh.write("سطر تالف\n")

        def runner(argv):
            return 0, json.dumps({"results": [{"metrics": [
                {"field": "views", "value": None,
                 "rendered_text": "5,000 vs prior"}]}]}), ""

        class Client:
            def channel(self, handle, latest=10):
                return {"title": "قصص وعبر", "handle": handle,
                        "subscribers": 62, "video_count": 72,
                        "total_views": 9000, "quota_units": 3,
                        "latest_videos": [
                            {"title": "أ", "views": 50,
                             "views_per_day": 5.0,
                             "published_at": "", "url": ""}]}

        board = mb.build_board(
            channel="@test", fb_page_id="123",
            yt_client=Client(), fb_runner=runner,
            tiktok_dir=os.path.join(tmp, "missing"),
            ledger_path=os.path.join(tmp, "ledger.jsonl"), now=NOW,
            history_path=history, record_history=True)
        self.assertTrue(board["decline"]["has_basis"])
        self.assertTrue(board["decline"]["alerts"])
        self.assertIn("تنبيه تراجع", mb.format_board(board))
        rows = mb.load_history(history)
        self.assertEqual([r["date"] for r in rows],
                         ["2026-12-06", "2026-12-13"])
        self.assertEqual(rows[-1]["facebook_views_7d"], 5000.0)


class TestSmokeTest(unittest.TestCase):
    def test_smoke_with_injected_runner(self):
        tmp = tempfile.mkdtemp()
        model = os.path.join(tmp, "model.onnx")
        with open(model, "wb") as fh:
            fh.write(b"x")

        def runner(argv, timeout=180, stdin_text=None):
            if argv[0] == "piper":
                out = argv[argv.index("--output_file") + 1]
                with open(out, "wb") as fh:
                    fh.write(b"0" * 2000)
                return 0, "", ""
            if argv[0] == "ffmpeg":
                with open(argv[-1], "wb") as fh:
                    fh.write(b"0" * 5000)
                return 0, "", ""
            if argv[0] == "ffprobe":
                return 0, json.dumps({
                    "streams": [{"width": 540, "height": 960}],
                    "format": {"duration": "3.2"}}), ""
            raise AssertionError(argv)

        result = smoke_test.run_smoke(
            tmp, model=model, runner=runner,
            qc=lambda path: {"ok": True, "level": "ok",
                             "loudness_lufs": -18.0, "checks": []})
        self.assertTrue(result["ok"], result["steps"])
        self.assertEqual(len(result["steps"]), 5)
        self.assertIn("نجاح", smoke_test.format_smoke(result))

    def test_smoke_failure_named_not_raised(self):
        tmp = tempfile.mkdtemp()
        result = smoke_test.run_smoke(
            tmp, model=os.path.join(tmp, "missing.onnx"))
        self.assertFalse(result["ok"])
        failed = [s for s in result["steps"] if not s["ok"]]
        self.assertTrue(failed)
        self.assertIn("فشل", smoke_test.format_smoke(result))


class TestCommandsDoc(unittest.TestCase):
    def test_doc_matches_help_ar(self):
        path = os.path.join(ROOT, "docs", "commands-ar.md")
        with open(path, encoding="utf-8") as fh:
            current = fh.read()
        self.assertEqual(
            current, commands_doc.render_commands_md(),
            "docs/commands-ar.md منحرف عن help-ar — شغّل "
            "scripts/gen_commands_ar.py --write")

    def test_doc_covers_every_entry(self):
        rendered = commands_doc.render_commands_md()
        from lib import command_groups
        for cmd, _desc, example in help_ar.COMMANDS:
            # العنوان باسم العرض: التجريبي معلَّم «(تجريبي)».
            self.assertIn("## `%s`"
                          % command_groups.display_name(cmd),
                          rendered)
            self.assertIn(example, rendered)


if __name__ == "__main__":
    unittest.main()
