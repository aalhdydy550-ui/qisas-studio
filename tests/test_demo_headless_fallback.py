#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""انحدار جولة v0.1.68: الديمو بلا محرر headless مضبوط.

نسخة جديدة بلا config.yaml تحمل headless.editor=None فكان
`run --demo` يفشل بـTypeError في `os.path.expanduser(None)`.
الإصلاح: `run_demo` يرنّد عبر MLT/melt عند غياب المحرر،
ويبقى مسار headless كما هو عند وجوده؛ والأوامر التي تحتاج
المحرر فعلًا (assemble/long-video) تفشل برسالة عربية صريحة
تسمّي البديلين `--backend mlt` أو `--backend concat`.

الريندر الكامل يُحاكى (mock) لتفادي ريندر بطيء؛ أما بناء
مشروع MLT وقصّ الصور فيجريان حقيقيًا فيُتحقق من ملف .mlt.
"""
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import demo
from lib import headless_stage
from lib import mlt_stage
from lib import openreel_render as openreel_lib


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


def _fake_mlt_render(mlt_path, out_path, timeout=900):
    Path(out_path).write_bytes(b"fake-mp4-mlt")
    return {"output": out_path, "seconds": 1.2,
            "size_bytes": os.path.getsize(out_path)}


def _fake_headless_render(editor_path, project_path, out_path,
                          timeout=900):
    Path(out_path).write_bytes(b"fake-mp4-headless")
    return {"output": out_path, "seconds": 2.5,
            "size_bytes": os.path.getsize(out_path)}


class _DemoBase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.out = os.path.join(self.tmp.name, "demo-out.mp4")

    def tearDown(self):
        self.tmp.cleanup()

    def _cfg(self, editor):
        return {"video": {"width": 720, "height": 1280, "fps": 30},
                "headless": {"editor": editor}}

    def _run_demo(self, cfg):
        with mock.patch("lib.demo.long_narration.synthesize_long",
                        side_effect=_fake_synthesize), \
             mock.patch("lib.demo.long_narration.concatenate_with_gaps",
                        return_value=10.0), \
             mock.patch("lib.demo.watermark.apply_watermark",
                        return_value=None):
            return demo.run_demo(cfg, self.out,
                                 runs_dir=self.tmp.name)


class TestDemoMltFallback(_DemoBase):
    """(أ) `run_demo` بمحرر None/مفقود يأخذ مسار MLT."""

    def test_editor_none_uses_mlt(self):
        with mock.patch.object(mlt_stage, "render_mlt",
                               side_effect=_fake_mlt_render) as render, \
             mock.patch.object(headless_stage, "render_project",
                               side_effect=_fake_headless_render) as head:
            result = self._run_demo(self._cfg(None))
        render.assert_called_once()
        head.assert_not_called()
        self.assertEqual(result["backend"], "mlt")
        self.assertEqual(result["output"], self.out)
        self.assertTrue(os.path.isfile(self.out))
        self.assertGreater(result["size_bytes"], 0)
        self.assertGreater(result["duration"], 0)
        # ملف .mlt الحقيقي الممرَّر للريندر: 720×1280 و3 صور
        # وسرد وعبارات (بناء MLT حقيقي، الريندر وحده محاكى).
        mlt_path = render.call_args.args[0]
        self.assertTrue(os.path.isfile(mlt_path))
        xml = Path(mlt_path).read_text(encoding="utf-8")
        self.assertIn('width="720"', xml)
        self.assertIn('height="1280"', xml)
        self.assertEqual(xml.count('mlt_service">qimage<'), 3)
        self.assertIn("narration-full.wav", xml)
        self.assertIn('mlt_service">dynamictext<', xml)

    def test_editor_missing_path_uses_mlt(self):
        with mock.patch.object(mlt_stage, "render_mlt",
                               side_effect=_fake_mlt_render) as render, \
             mock.patch.object(headless_stage, "render_project",
                               side_effect=_fake_headless_render) as head:
            result = self._run_demo(
                self._cfg("/no/such/editor.py"))
        render.assert_called_once()
        head.assert_not_called()
        self.assertEqual(result["backend"], "mlt")

    def test_mlt_failure_is_demo_error(self):
        with mock.patch.object(
                mlt_stage, "render_mlt",
                side_effect=mlt_stage.MltError("ثنائي melt غير موجود")), \
             mock.patch.object(headless_stage, "render_project",
                               side_effect=_fake_headless_render):
            with self.assertRaises(demo.DemoError) as ctx:
                self._run_demo(self._cfg(None))
        self.assertIn("MLT", str(ctx.exception))


class TestDemoHeadlessPathKept(_DemoBase):
    """(ج) المحرر المضبوط والموجود → مسار headless كما هو."""

    def test_editor_set_uses_headless(self):
        editor = os.path.join(self.tmp.name, "editor.py")
        Path(editor).write_text("# fake editor\n")
        with mock.patch.object(mlt_stage, "render_mlt",
                               side_effect=_fake_mlt_render) as render, \
             mock.patch.object(headless_stage, "render_project",
                               side_effect=_fake_headless_render) as head:
            result = self._run_demo(self._cfg(editor))
        head.assert_called_once()
        render.assert_not_called()
        self.assertEqual(head.call_args.args[0], editor)
        self.assertEqual(result["backend"], "headless")
        self.assertTrue(os.path.isfile(self.out))


class TestMissingEditorMessage(unittest.TestCase):
    """(ب) رسالة عربية صريحة تسمّي البديل عند غياب المحرر."""

    def test_headless_none_names_alternative(self):
        for bad in (None, "", "None"):
            with self.subTest(bad=bad):
                with self.assertRaises(
                        headless_stage.HeadlessError) as ctx:
                    headless_stage.render_project(
                        bad, "/tmp/x.json", "/tmp/y.mp4")
                msg = str(ctx.exception)
                self.assertIn("--backend mlt", msg)
                self.assertIn("--backend concat", msg)
                self.assertNotIn("None", msg)
                self.assertNotIn("TypeError", msg)

    def test_headless_missing_file_names_alternative(self):
        with self.assertRaises(headless_stage.HeadlessError) as ctx:
            headless_stage.render_project("/no/such/editor.py",
                                          "/tmp/x.json", "/tmp/y.mp4")
        self.assertIn("--backend mlt", str(ctx.exception))
        self.assertIn("--backend concat", str(ctx.exception))

    def test_openreel_none_names_alternative(self):
        for bad in (None, "", "None"):
            with self.subTest(bad=bad):
                with self.assertRaises(
                        openreel_lib.OpenReelError) as ctx:
                    openreel_lib.render_project(
                        bad, "/tmp/x.json", "/tmp/y.mp4")
                msg = str(ctx.exception)
                self.assertIn("--backend mlt", msg)
                self.assertIn("--backend concat", msg)
                self.assertNotIn("None", msg)

    def test_openreel_missing_file_names_alternative(self):
        with self.assertRaises(openreel_lib.OpenReelError) as ctx:
            openreel_lib.render_project("/no/such/render.py",
                                        "/tmp/x.json", "/tmp/y.mp4")
        self.assertIn("--backend mlt", str(ctx.exception))
        self.assertIn("--backend concat", str(ctx.exception))

    def test_assemble_headless_without_editor(self):
        """`assemble --backend headless` بلا محرر مضبوط: نفس
        الرسالة الصريحة (لا TypeError ولا «None»)."""
        import studio
        with tempfile.TemporaryDirectory() as td:
            run_dir = os.path.join(td, "run1")
            os.makedirs(run_dir)
            with open(os.path.join(run_dir, "manifest.json"),
                      "w", encoding="utf-8") as f:
                json.dump({"project": "t", "sequence": ["scene1.jpg"],
                           "phrases": [], "narration_duration": 0}, f)
            cfg = {"video": {"width": 720, "height": 1280, "fps": 30},
                   "headless": {"editor": None},
                   "paths": {"runs_dir": td}}
            with self.assertRaises(
                    headless_stage.HeadlessError) as ctx:
                studio.cmd_assemble_headless(
                    cfg, run_dir, "عنوان",
                    os.path.join(td, "out.mp4"))
            msg = str(ctx.exception)
            self.assertIn("--backend mlt", msg)
            self.assertIn("--backend concat", msg)
            self.assertNotIn("None", msg)

    def test_assemble_openreel_without_render(self):
        """`assemble --backend openreel` بلا ريندر مضبوط."""
        import studio
        with tempfile.TemporaryDirectory() as td:
            run_dir = os.path.join(td, "run1")
            os.makedirs(run_dir)
            with open(os.path.join(run_dir, "manifest.json"),
                      "w", encoding="utf-8") as f:
                json.dump({"project": "t", "sequence": ["scene1.jpg"],
                           "phrases": [], "narration_duration": 0}, f)
            cfg = {"video": {"width": 720, "height": 1280, "fps": 30},
                   "openreel": {"render": None},
                   "paths": {"runs_dir": td}}
            with self.assertRaises(
                    openreel_lib.OpenReelError) as ctx:
                studio.cmd_assemble_openreel(
                    cfg, run_dir, "عنوان",
                    os.path.join(td, "out.mp4"))
            msg = str(ctx.exception)
            self.assertIn("--backend mlt", msg)
            self.assertIn("--backend concat", msg)
            self.assertNotIn("None", msg)


if __name__ == "__main__":
    unittest.main()
