#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات البديل المحلي لصور المشاهد (2026-12-13 «كلها»)."""
import json
import os
import tempfile
import unittest
import wave

from lib import local_scene, openmontage_stage


def _silent_wav(path, seconds=1.0):
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(8000)
        w.writeframes(b"\x00\x00" * int(8000 * seconds))


def _project(tmp, with_images_dir=True, with_image=False):
    proj = os.path.join(tmp, "proj")
    os.makedirs(os.path.join(proj, "artifacts"))
    os.makedirs(os.path.join(proj, "assets", "audio"))
    if with_images_dir:
        os.makedirs(os.path.join(proj, "assets", "images"))
    if with_image:
        from PIL import Image
        Image.new("RGB", (100, 100), (30, 90, 160)).save(
            os.path.join(proj, "assets", "images", "scene1.jpg"))
    with open(os.path.join(proj, "artifacts", "script.json"),
              "w", encoding="utf-8") as f:
        json.dump({"sections": [
            {"label": "Hook", "text": "رجل طيب أفلس فجأة!"},
            {"label": "Body", "text": "فباع ما يملك وصبر."}]},
            f, ensure_ascii=False)
    words = [{"word": w, "startMs": i * 1000,
              "endMs": i * 1000 + 800, "pageBreakAfter": True}
             for i, w in enumerate(
                 ["رجل", "طيب", "أفلس", "فجأة", "فصبر", "ففرجت"])]
    with open(os.path.join(proj, "artifacts", "captions.json"),
              "w", encoding="utf-8") as f:
        json.dump(words, f, ensure_ascii=False)
    _silent_wav(os.path.join(proj, "assets", "audio",
                             "narration-full.wav"))
    return proj


class TestRenderScene(unittest.TestCase):
    def test_renders_vertical_jpeg_with_metadata(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "scene1.jpg")
            meta = local_scene.render_scene_image(
                "أفلس فخلعت مراته دهبها وقالت له: بيع ده!",
                out, seed="قصة", index=0)
            self.assertEqual(meta["engine"],
                             "local-procedural-fallback")
            self.assertEqual((meta["width"], meta["height"]),
                             (1080, 1920))
            self.assertGreater(meta["bytes"], 20000)
            from PIL import Image
            with Image.open(out) as img:
                self.assertEqual(img.size, (1080, 1920))
                self.assertEqual(img.format, "JPEG")

    def test_text_panel_is_bottom_only(self):
        # قاعدة الصيغة: لا نص أعلى الشاشة — اللوحة تبدأ في
        # الثلث الأسفل حتمًا.
        self.assertGreaterEqual(local_scene.PANEL_TOP_RATIO, 0.66)
        with tempfile.TemporaryDirectory() as tmp:
            meta = local_scene.render_scene_image(
                "عبارة قصيرة", os.path.join(tmp, "s.png"),
                seed="x", index=1)
            self.assertGreaterEqual(meta["panel_top"],
                                    int(1920 * 0.66))

    def test_deterministic_same_seed_same_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            a = os.path.join(tmp, "a.jpg")
            b = os.path.join(tmp, "b.jpg")
            local_scene.render_scene_image(
                "نفس العبارة", a, seed="بذرة", index=2)
            local_scene.render_scene_image(
                "نفس العبارة", b, seed="بذرة", index=2)
            with open(a, "rb") as f:
                first = f.read()
            with open(b, "rb") as f:
                self.assertEqual(first, f.read())

    def test_palette_advances_with_index(self):
        names = [local_scene.palette_for("قصة", i)["name"]
                 for i in range(5)]
        self.assertEqual(len(set(names)), 5)

    def test_empty_text_and_bad_extension_fail_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(local_scene.LocalSceneError):
                local_scene.render_scene_image(
                    "  ", os.path.join(tmp, "s.jpg"))
            with self.assertRaises(local_scene.LocalSceneError):
                local_scene.render_scene_image(
                    "عبارة", os.path.join(tmp, "s.gif"))

    def test_scene_set_skips_blanks_and_caps(self):
        with tempfile.TemporaryDirectory() as tmp:
            names, metas = local_scene.generate_scene_set(
                ["أولى", "", "ثانية"], tmp, seed="قصة")
            self.assertEqual(names, ["scene1.jpg", "scene2.jpg"])
            self.assertEqual(len(metas), 2)
            with self.assertRaises(local_scene.LocalSceneError):
                local_scene.generate_scene_set(["", " "], tmp)


class TestStageFallback(unittest.TestCase):
    def test_missing_images_dir_falls_back_and_logs(self):
        with tempfile.TemporaryDirectory() as tmp:
            proj = _project(tmp, with_images_dir=False)
            run = os.path.join(tmp, "run")
            manifest = openmontage_stage.stage(proj, run)
            self.assertEqual(manifest["image_source"],
                             "local-procedural-fallback")
            self.assertIsNotNone(manifest["image_fallback"])
            self.assertIn("بديل محلي",
                          manifest["image_fallback"]["reason"])
            self.assertTrue(manifest["images"])
            for name in manifest["images"]:
                path = os.path.join(run, "assets", "images", name)
                self.assertTrue(os.path.isfile(path), path)
            self.assertTrue(manifest["sequence"])
            with open(os.path.join(run, "manifest.json"),
                      encoding="utf-8") as f:
                saved = json.load(f)
            self.assertEqual(saved["image_source"],
                             "local-procedural-fallback")

    def test_empty_images_dir_falls_back(self):
        with tempfile.TemporaryDirectory() as tmp:
            proj = _project(tmp, with_images_dir=True)
            manifest = openmontage_stage.stage(
                proj, os.path.join(tmp, "run"))
            self.assertEqual(manifest["image_source"],
                             "local-procedural-fallback")

    def test_fallback_disabled_restores_refusal(self):
        with tempfile.TemporaryDirectory() as tmp:
            proj = _project(tmp, with_images_dir=False)
            with self.assertRaises(openmontage_stage.StageError):
                openmontage_stage.stage(
                    proj, os.path.join(tmp, "run"),
                    local_fallback=False)

    def test_project_images_untouched_no_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            proj = _project(tmp, with_image=True)
            manifest = openmontage_stage.stage(
                proj, os.path.join(tmp, "run"))
            self.assertEqual(manifest["image_source"], "project")
            self.assertIsNone(manifest["image_fallback"])
            self.assertEqual(manifest["images"], ["scene1.jpg"])


if __name__ == "__main__":
    unittest.main()
