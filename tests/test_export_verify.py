#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات التحقق من التصدير (lib.export_verify).

الفيديو الحقيقي للقراءة فقط: حلقة التراث الأولى
``turath-main-logo.mp4`` (57.49ث، 720×1280، مع صوت) — يُقرأ
ولا يُعدَّل أبدًا. الحالة السلبية كليب اصطناعي صغير يُولَّد
بـffmpeg في مجلد مؤقت (320×240، ثانية واحدة، مع صوت).
"""
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import export_verify

STUDIO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TURATH = os.path.join(
    os.path.expanduser("~"), "workspace", "videos",
    "2026-12-07-turath-ep01-alajala", "turath-main-logo.mp4")


def _make_small_clip(path):
    """كليب اصطناعي 320×240 ثانية واحدة مع صوت (للحالة السلبية)."""
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error",
         "-f", "lavfi", "-i", "testsrc=size=320x240:rate=30:duration=1",
         "-f", "lavfi", "-i", "sine=frequency=440:duration=1",
         "-c:v", "libx264", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-shortest", path],
        check=True, timeout=60)


@unittest.skipUnless(os.path.isfile(TURATH),
                     "فيديو التراث غائب — بيئة CI")
class TestVerifyExportRealVideo(unittest.TestCase):
    def test_turath_passes(self):
        result = export_verify.verify_export(TURATH)
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["width"], 720)
        self.assertEqual(result["height"], 1280)
        self.assertTrue(result["has_audio"])
        self.assertAlmostEqual(result["duration"], 57.487, places=2)
        self.assertEqual(result["failures"], [])

    def test_turath_duration_bounds(self):
        result = export_verify.verify_export(
            TURATH, min_seconds=50, max_seconds=60)
        self.assertTrue(result["ok"], result)

    def test_turath_duration_bound_fails(self):
        result = export_verify.verify_export(TURATH, max_seconds=30)
        self.assertFalse(result["ok"])
        self.assertIn("duration_max", result["failures"])

    def test_audio_not_required_still_passes(self):
        result = export_verify.verify_export(TURATH, require_audio=False)
        self.assertTrue(result["ok"], result)


class TestVerifyExportFailures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.small = os.path.join(cls.tmp.name, "small.mp4")
        _make_small_clip(cls.small)
        cls.not_video = os.path.join(cls.tmp.name, "notes.txt")
        with open(cls.not_video, "w", encoding="utf-8") as f:
            f.write("هذا ليس فيديو\n")

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_missing_file_fails_closed(self):
        result = export_verify.verify_export(
            os.path.join(self.tmp.name, "no-such-file.mp4"))
        self.assertFalse(result["ok"])
        self.assertIn("exists", result["failures"])
        self.assertIsNone(result["duration"])

    def test_wrong_dimensions_fail_by_name(self):
        result = export_verify.verify_export(self.small)
        self.assertFalse(result["ok"])
        self.assertIn("width", result["failures"])
        self.assertIn("height", result["failures"])
        self.assertEqual(result["width"], 320)
        self.assertEqual(result["height"], 240)
        self.assertTrue(result["has_audio"])
        self.assertAlmostEqual(result["duration"], 1.0, places=2)

    def test_wrong_dimensions_pass_when_expected(self):
        result = export_verify.verify_export(
            self.small, expect_width=320, expect_height=240,
            min_seconds=0.5, max_seconds=2.0)
        self.assertTrue(result["ok"], result)

    def test_non_video_file_fails_closed(self):
        result = export_verify.verify_export(self.not_video)
        self.assertFalse(result["ok"])
        self.assertIn("ffprobe", result["failures"])
        self.assertIsNone(result["width"])

    def test_missing_audio_fails_when_required(self):
        silent = os.path.join(self.tmp.name, "silent.mp4")
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error",
             "-f", "lavfi", "-i",
             "testsrc=size=720x1280:rate=30:duration=1",
             "-c:v", "libx264", "-pix_fmt", "yuv420p", silent],
            check=True, timeout=60)
        result = export_verify.verify_export(silent)
        self.assertFalse(result["ok"])
        self.assertIn("audio", result["failures"])
        self.assertFalse(result["has_audio"])
        ok_without = export_verify.verify_export(
            silent, require_audio=False)
        self.assertTrue(ok_without["ok"], ok_without)

    def test_empty_path_fails_closed(self):
        result = export_verify.verify_export("")
        self.assertFalse(result["ok"])
        self.assertIn("exists", result["failures"])


class TestRunStudioCheck(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.small = os.path.join(cls.tmp.name, "small.mp4")
        _make_small_clip(cls.small)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_small_clip_reports_exit_code_1(self):
        # الكليب 320×240 ثانية واحدة: فحص الاستوديو يفشل في
        # المدة والمقاس — المهم أن يُبلَّغ كود الخروج لا أن ينجح.
        result = export_verify.run_studio_check(self.small)
        self.assertEqual(result["returncode"], 1)
        self.assertFalse(result["ok"])
        self.assertIn("check", result["command"])
        self.assertIn("--video", result["command"])

    def test_missing_file_reports_exit_code_1(self):
        result = export_verify.run_studio_check(
            os.path.join(self.tmp.name, "no-such-file.mp4"))
        self.assertEqual(result["returncode"], 1)
        self.assertFalse(result["ok"])


if __name__ == "__main__":
    unittest.main()
