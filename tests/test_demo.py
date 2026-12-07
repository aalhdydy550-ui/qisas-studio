#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات القصة التجريبية — بلا Piper حقيقي وبلا ريندر.

بناء المشروع يُختبر بمحاكاة (mock) للسرد؛ والريندر الحقيقي يُتحقق
منه يدويًا عبر `studio.py run --demo` (انظر README).
"""
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import demo


FAKE_CHUNKS = [
    {"text": "جملة أولى.", "start": 0.0, "end": 2.0},
    {"text": "جملة ثانية.", "start": 2.35, "end": 4.5},
]


def _fake_synthesize(text, out_wav, gap=0.35, **kw):
    Path(out_wav).parent.mkdir(parents=True, exist_ok=True)
    Path(out_wav).write_bytes(b"RIFFfake")
    n = len(text.split(".")) if text.strip() else 1
    chunks = [{"text": "جملة %d." % (i + 1),
               "start": round(i * 2.35, 3),
               "end": round(i * 2.35 + 2.0, 3)}
              for i in range(max(n - 1, 1))]
    return {"output": out_wav,
            "duration": round(len(chunks) * 2.35 - 0.35, 3),
            "chunks": chunks}


class TestLoadDemo(unittest.TestCase):
    def test_three_scenes_with_hook_and_moral(self):
        d = demo.load_demo()
        self.assertEqual(len(d["scenes"]), 3)
        self.assertTrue(d["title"])
        self.assertTrue(d["hook"])
        self.assertTrue(d["moral"])
        self.assertIn("سليم", d["scenes"][0])

    def test_hook_never_starts_with_number(self):
        d = demo.load_demo()
        self.assertFalse(d["hook"][:1].isdigit())

    def test_no_scene_contains_license_header(self):
        d = demo.load_demo()
        self.assertTrue(d["scenes"][0].startswith("في قرية صغيرة"))
        for scene in d["scenes"]:
            self.assertFalse(scene.startswith("#"))
        self.assertNotIn("Copyright", d["scenes"][0])
        self.assertNotIn("Licensed", d["scenes"][0])

    def test_story_long_enough_for_duration_gate(self):
        # ج1 — 2026-12-07: الديمو كان 48.5ث فيفشل بوابة المدة
        # 50–60 في `check` و`publish --dry-run`. المعايرة الحية
        # (Piper ‏ar_JO-kareem-medium): القصة القديمة 66 كلمة =
        # 48.5ث (~0.73ث/كلمة)؛ فالحد الأدنى 70 كلمة ≈ 51ث —
        # هامش أمان داخل النطاق. إن قصّرت القصة تحت الحد فشل
        # هذا الاختبار قبل أن يفشل الديمو الحي.
        d = demo.load_demo()
        words = sum(len(s.split()) for s in d["scenes"])
        self.assertGreaterEqual(words, 70, d["scenes"])


class TestSceneImage(unittest.TestCase):
    def test_generates_720x1280_jpeg(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "scene.jpg")
            demo.make_scene_image(path, 720, 1280, "gold")
            self.assertTrue(os.path.isfile(path))
            from PIL import Image
            with Image.open(path) as im:
                self.assertEqual(im.size, (720, 1280))
                self.assertEqual(im.mode, "RGB")


class TestBuildDemoProject(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cfg = {"video": {"width": 720, "height": 1280, "fps": 30}}

    def tearDown(self):
        self.tmp.cleanup()

    def test_project_tracks_cover_narration(self):
        with mock.patch("lib.demo.long_narration.synthesize_long",
                        side_effect=_fake_synthesize), \
             mock.patch("lib.demo.long_narration.concatenate_with_gaps",
                        return_value=10.0):
            project, info = demo.build_demo_project(
                self.cfg, self.tmp.name)
        self.assertEqual(project["width"], 720)
        self.assertEqual(project["height"], 1280)
        images = [t for t in project["tracks"] if t["type"] == "image"]
        self.assertEqual(len(images), 3)
        audios = [t for t in project["tracks"] if t["type"] == "audio"]
        self.assertEqual(len(audios), 1)
        self.assertEqual(audios[0]["src"], info["narration"])
        # الصور تغطي السرد كاملًا بلا فجوة
        self.assertAlmostEqual(images[-1]["start"] + images[-1]["duration"],
                               info["duration"], places=2)
        texts = [t for t in project["tracks"] if t["type"] == "text"]
        # قاعدة دائمة 2026-11-22: لا نص أعلى الشاشة أبدًا — هوك
        # الديمو أسفل فوق الكابشن ("above")، وكل العبارات أسفل.
        self.assertFalse(any(t["position"] == "top" for t in texts))
        hook = [t for t in texts if t["position"] == "above"]
        self.assertEqual(len(hook), 1)
        self.assertEqual((hook[0]["start"], hook[0]["end"]), (0, 4.0))
        bottoms = [t for t in texts if t["position"] == "bottom"]
        self.assertEqual(len(bottoms), len(info["chunks"]))
        for t in bottoms:
            self.assertLess(t["start"], t["end"])
            self.assertLessEqual(t["end"], info["duration"] + 0.01)
        # كل صورة لها Ken Burns
        self.assertTrue(all("ken_burns" in t for t in images))

    def test_run_demo_rejects_other_backends(self):
        with self.assertRaises(demo.DemoError):
            demo.run_demo(self.cfg, "/tmp/x.mp4", backend="mlt")


class TestDemoDryRun(unittest.TestCase):
    """د1: `run --demo --dry-run` لا ينشئ ملف فيديو (كان يُتجاهل
    فيُنتج فيديو حقيقيًا)."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cfg = {"video": {"width": 720, "height": 1280, "fps": 30}}
        self.out = os.path.join(self.tmp.name, "nested", "demo.mp4")

    def tearDown(self):
        self.tmp.cleanup()

    def test_run_demo_dry_run_creates_no_video_file(self):
        result = demo.run_demo(self.cfg, self.out, dry_run=True)
        self.assertTrue(result["dry_run"])
        self.assertEqual(result["output"], self.out)
        self.assertEqual(result["scenes"], 3)
        self.assertFalse(os.path.exists(self.out),
                         "الوضع التجريبي أنشأ ملف فيديو!")
        self.assertFalse(os.path.exists(
            os.path.join(self.tmp.name, "nested")),
            "الوضع التجريبي أنشأ مجلد إخراج!")

    def test_cmd_demo_dry_run_creates_no_video_file(self):
        import studio
        cfg = dict(self.cfg)
        cfg["paths"] = {"videos_dir": self.tmp.name,
                        "runs_dir": self.tmp.name}
        buf = io.StringIO()
        with mock.patch("sys.stdout", buf):
            result = studio.cmd_demo(cfg, self.out, dry_run=True)
        self.assertTrue(result["dry_run"])
        self.assertIn("لن يُنشأ", buf.getvalue())
        self.assertFalse(os.path.exists(self.out),
                         "الوضع التجريبي أنشأ ملف فيديو!")
        self.assertFalse(os.path.exists(
            os.path.join(self.tmp.name, "nested")))

    def test_dry_run_reports_effective_backend(self):
        # ع17: الخطة تسمّي الخلفية الفعلية المتوقعة لا المطلوبة.
        result = demo.run_demo(self.cfg, self.out, dry_run=True)
        self.assertEqual(result["backend"], "mlt")
        cfg = dict(self.cfg)
        cfg["headless"] = {"editor": __file__}
        result = demo.run_demo(cfg, self.out, dry_run=True)
        self.assertEqual(result["backend"], "headless")

    def test_cmd_demo_manifest_records_actual_backend(self):
        # ع17: بيان المصدر يسجّل الخلفية الفعلية (mlt) لا المطلوبة.
        import studio
        cfg = dict(self.cfg)
        cfg["paths"] = {"videos_dir": self.tmp.name,
                        "runs_dir": self.tmp.name}
        cfg["headless"] = {"editor": None}
        cfg["narration"] = {"voice": "piper"}
        fake_result = {"output": self.out, "duration": 48.0,
                       "seconds": 21.0, "size_bytes": 1200000,
                       "backend": "mlt", "title": "عنوان",
                       "hook": "هوك", "moral": "عبرة"}
        captured = {}

        def _capture(output, **kw):
            captured.update(kw.get("extra") or {})
            return {"output": output}

        with mock.patch.object(studio.demo, "run_demo",
                               return_value=fake_result), \
             mock.patch.object(studio.manifest_lib, "build_manifest",
                               side_effect=_capture), \
             mock.patch.object(studio.manifest_lib, "write_manifest",
                               return_value=self.out + ".manifest.json"), \
             mock.patch.object(studio.run_record, "resolve_settings",
                               return_value={}), \
             mock.patch.object(studio.run_record, "print_settings"), \
             mock.patch.object(studio.run_record, "begin_record",
                               return_value=(mock.MagicMock(), None)), \
             mock.patch.object(studio.run_record, "finish_record"), \
             mock.patch("sys.stdout", io.StringIO()):
            studio.cmd_demo(cfg, self.out, backend="headless")
        self.assertEqual(captured.get("backend"), "mlt")

    def test_main_run_demo_dry_run_creates_no_video_file(self):
        """التمرير الكامل: الموزّع يمرر --dry-run إلى cmd_demo."""
        import studio
        buf = io.StringIO()
        with mock.patch.object(sys, "argv",
                               ["studio.py", "--noncommercial", "run",
                                "--demo", "--dry-run", "--out", self.out]), \
             mock.patch("sys.stdout", buf), \
             mock.patch("sys.stderr", io.StringIO()), \
             mock.patch.object(studio, "_ensure_environment"), \
             mock.patch.object(studio.license_lib, "commercial_allowed",
                               return_value=(True, "")), \
             mock.patch.object(studio.star_gate_lib, "check_star_gate",
                               return_value=True):
            rc = studio.main()
        self.assertEqual(rc, 0)
        self.assertIn("لن يُنشأ", buf.getvalue())
        self.assertFalse(os.path.exists(self.out),
                         "run --demo --dry-run أنشأ ملف فيديو!")


if __name__ == "__main__":
    unittest.main()
