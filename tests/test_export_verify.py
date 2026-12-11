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

try:
    import fontTools  # noqa: F401
    HAS_FONTTOOLS = True
except ImportError:
    HAS_FONTTOOLS = False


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


# ------------------------------------------------------------------
# جولة أنماط stickman-video-director (س4 + س5)
# ------------------------------------------------------------------
NOTO_BOLD = "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Bold.ttf"
DEJAVU = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
ARABIC_TEXT = "قَالَ الرَّجُلُ قِصَّةً عَنِ الصَّبْرِ"
# نص عربي بهمزة الوصل العلوية (U+0671 «ٱ» — شائع في الرسم
# القرآني): Noto Naskh يغطيها، وDejaVuSans في هذا الجهاز لا
# يغطيها (تغطيته العربية جزئية — انظر تقرير الجولة).
QURANIC_TEXT = "ٱقْرَأْ بِٱسْمِ رَبِّكَ"


def _make_moving_clip(path, width=320, height=240, duration=4):
    """كليب متحرك (testsrc) — إطارات أول 3ث مختلفة فعلًا."""
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error",
         "-f", "lavfi", "-i",
         "testsrc=size=%dx%d:rate=30:duration=%d"
         % (width, height, duration),
         "-f", "lavfi", "-i", "sine=frequency=440:duration=%d"
         % duration,
         "-c:v", "libx264", "-preset", "veryfast",
         "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", path],
        check=True, timeout=120)


def _make_static_clip(path, width=320, height=240, duration=4):
    """كليب ثابت (لون واحد) — إطارات أول 3ث متطابقة تمامًا."""
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error",
         "-f", "lavfi", "-i",
         "color=c=black:size=%dx%d:rate=30:duration=%d"
         % (width, height, duration),
         "-c:v", "libx264", "-preset", "veryfast",
         "-pix_fmt", "yuv420p", path],
        check=True, timeout=120)


class TestVerifyOpening(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.moving = os.path.join(cls.tmp.name, "moving.mp4")
        _make_moving_clip(cls.moving)
        cls.static = os.path.join(cls.tmp.name, "static.mp4")
        _make_static_clip(cls.static)
        cls.short = os.path.join(cls.tmp.name, "short.mp4")
        _make_small_clip(cls.short)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_moving_clip_passes(self):
        result = export_verify.verify_opening(self.moving)
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["failures"], [])
        self.assertGreater(result["diffs"]["frame_0_3"], 2.0)
        self.assertEqual(result["reveal_seconds"], 0.3)
        self.assertEqual(result["hold_seconds"], 0.5)

    def test_identical_frames_fail(self):
        result = export_verify.verify_opening(self.static)
        self.assertFalse(result["ok"])
        self.assertIn("opening_change", result["failures"])
        self.assertEqual(result["diffs"]["frame_0_3"], 0.0)

    def test_missing_file_fails_closed(self):
        result = export_verify.verify_opening(
            os.path.join(self.tmp.name, "no-such-file.mp4"))
        self.assertFalse(result["ok"])
        self.assertIn("exists", result["failures"])

    def test_short_video_fails_closed(self):
        # كليب ثانية واحدة: بلا نافذة 3ث للبوابة.
        result = export_verify.verify_opening(self.short)
        self.assertFalse(result["ok"])
        self.assertIn("opening_window", result["failures"])

    def test_bad_params_fail_closed(self):
        result = export_verify.verify_opening(
            self.moving, reveal_seconds=2.0, hold_seconds=2.0)
        self.assertFalse(result["ok"])
        self.assertIn("opening_params", result["failures"])


class TestReviewExport(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.studio_clip = os.path.join(cls.tmp.name, "studio.mp4")
        _make_moving_clip(cls.studio_clip, width=720, height=1280,
                          duration=4)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_both_reviews_pass(self):
        result = export_verify.review_export(
            self.studio_clip, caption_text="قصة قصيرة عن الصبر",
            hook_text="هل تعلم؟")
        self.assertTrue(result["ok"], result)
        self.assertTrue(result["image_review"]["ok"])
        self.assertTrue(result["text_review"]["ok"])
        self.assertIn("verify_opening",
                      result["image_review"]["source"])
        self.assertIn("نص", result["text_review"]["source"])
        self.assertEqual(result["image_review"]["width"], 720)
        self.assertEqual(result["image_review"]["height"], 1280)

    def test_empty_caption_fails_text_review_only(self):
        result = export_verify.review_export(
            self.studio_clip, caption_text="   ",
            hook_text="هل تعلم؟")
        self.assertFalse(result["ok"])
        self.assertTrue(result["image_review"]["ok"])
        self.assertFalse(result["text_review"]["ok"])
        self.assertIn("caption_present",
                      result["text_review"]["failures"])

    def test_missing_video_fails_image_review(self):
        result = export_verify.review_export(
            os.path.join(self.tmp.name, "no-such-file.mp4"),
            caption_text="قصة قصيرة عن الصبر")
        self.assertFalse(result["ok"])
        self.assertFalse(result["image_review"]["ok"])

    def test_hook_optional(self):
        result = export_verify.review_export(
            self.studio_clip, caption_text="قصة قصيرة عن الصبر")
        self.assertTrue(result["ok"], result)
        self.assertTrue(result["text_review"]["ok"])

    def test_top_marker_fails_text_review(self):
        result = export_verify.review_export(
            self.studio_clip,
            caption_text="قصة قصيرة عن الصبر أعلى الشاشة")
        self.assertFalse(result["ok"])
        self.assertIn("no_top_text",
                      result["text_review"]["failures"])


@unittest.skipUnless(os.path.isfile(NOTO_BOLD),
                     "خط Noto Naskh Arabic-Bold غائب")
@unittest.skipUnless(os.path.isfile(DEJAVU),
                     "خط DejaVuSans غائب")
class TestCheckFontCoverage(unittest.TestCase):
    @unittest.skipUnless(HAS_FONTTOOLS, "fontTools غائبة — بيئة CI")
    def test_arabic_text_passes_on_noto(self):
        result = export_verify.check_font_coverage(
            NOTO_BOLD, ARABIC_TEXT)
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["missing"], [])

    @unittest.skipUnless(HAS_FONTTOOLS, "fontTools غائبة — بيئة CI")
    def test_quranic_alef_passes_on_noto(self):
        result = export_verify.check_font_coverage(
            NOTO_BOLD, QURANIC_TEXT)
        self.assertTrue(result["ok"], result)

    @unittest.skipUnless(HAS_FONTTOOLS, "fontTools غائبة — بيئة CI")
    def test_same_text_fails_on_dejavu_and_lists_missing(self):
        result = export_verify.check_font_coverage(
            DEJAVU, QURANIC_TEXT)
        self.assertFalse(result["ok"])
        self.assertIn("font_coverage", result["failures"])
        self.assertIn("ٱ", result["missing"])

    def test_missing_font_file_fails_closed(self):
        result = export_verify.check_font_coverage(
            "/no/such/font.ttf", ARABIC_TEXT)
        self.assertFalse(result["ok"])
        self.assertIn("font_file", result["failures"])
        self.assertEqual(result["missing"], [])

    def test_empty_text_passes(self):
        result = export_verify.check_font_coverage(NOTO_BOLD, "")
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["missing"], [])

    def test_not_a_font_fails_closed(self):
        junk = os.path.join(tempfile.gettempdir(),
                            "not-a-font-%d.ttf" % os.getpid())
        with open(junk, "w", encoding="utf-8") as f:
            f.write("ليس خطًا\n")
        try:
            result = export_verify.check_font_coverage(
                junk, ARABIC_TEXT)
            self.assertFalse(result["ok"])
            self.assertIn("font_coverage", result["failures"])
        finally:
            os.unlink(junk)


@unittest.skipUnless(os.path.isfile(NOTO_BOLD),
                     "خط Noto Naskh Arabic-Bold غائب")
class TestVerifyExportFontParams(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.small = os.path.join(cls.tmp.name, "small.mp4")
        _make_small_clip(cls.small)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def _names(self, result):
        return [c["name"] for c in result["checks"]]

    @unittest.skipUnless(HAS_FONTTOOLS, "fontTools غائبة — بيئة CI")
    def test_both_params_pass(self):
        result = export_verify.verify_export(
            self.small, expect_width=320, expect_height=240,
            font_path=NOTO_BOLD, caption_text="قصة عن الصبر")
        self.assertTrue(result["ok"], result)
        self.assertIn("font_coverage", self._names(result))

    def test_font_path_alone_fails_closed(self):
        result = export_verify.verify_export(
            self.small, expect_width=320, expect_height=240,
            font_path=NOTO_BOLD)
        self.assertFalse(result["ok"])
        self.assertIn("font_coverage", result["failures"])

    def test_caption_text_alone_fails_closed(self):
        result = export_verify.verify_export(
            self.small, expect_width=320, expect_height=240,
            caption_text="قصة عن الصبر")
        self.assertFalse(result["ok"])
        self.assertIn("font_coverage", result["failures"])

    def test_missing_char_fails_via_verify_export(self):
        result = export_verify.verify_export(
            self.small, expect_width=320, expect_height=240,
            font_path=DEJAVU, caption_text=QURANIC_TEXT)
        self.assertFalse(result["ok"])
        self.assertIn("font_coverage", result["failures"])


if __name__ == "__main__":
    unittest.main()
