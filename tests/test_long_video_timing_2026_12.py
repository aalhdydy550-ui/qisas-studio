#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات توصيل توقيت الكلمات المقاس إلى الفيديو الطويل
(جولة 2026-12-01، v0.1.68).

``measured_word_timings`` من ``lib.caption_timing`` تُستدعى الآن
في بناء العبارات حيث يتوفر ملف سرد wav (فصل نصي / مجلد فصل /
بيان بلا captions.json)، باستدعاء واحد للنص الكامل ثم تقسيم
حسب عدد كلمات كل عبارة؛ وعند تعذّر القياس يرجع البناء إلى
``estimate_word_times`` مع تحذير stderr صريح يسمّي العبارة
والسبب — لا رجوع صامت أبدًا. كل الاختبارات هنا ترقّع
``lib.long_video.measured_word_timings`` (حتمية بلا نموذج
وبلا صوت حقيقي، على نمط tests/test_caption_timing.py).

تعمل بـ `python3 -m unittest discover -s tests -v`.
الوسائط التجريبية صغيرة وتُولَّد بـffmpeg محليًا (بلا شبكة).
"""
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import long_video

ASS_FIXTURE = """[Script Info]
ScriptType: v4.00+
PlayResX: 720
PlayResY: 1280
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Effect, Text
Style: Default,Noto Naskh Arabic,52,&H00FFFFFF,&H000000FF,&H80000000,&H80000000,1,0,0,0,100,100,0,0,1,3,0,2,40,40,64,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
Dialogue: 0,0:00:00.00,0:00:01.50,Default,,0,0,0,,في نص الليل،
Dialogue: 0,0:00:01.50,0:00:02.00,Default,,0,0,0,,طردت الحماة زوجة ابنها.
"""


def _make_wav(path, seconds=2):
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi",
                    "-i", "sine=frequency=440:duration=%d" % seconds,
                    "-c:a", "pcm_s16le", path], check=True, timeout=60)


def _make_jpg(path, width=1280, height=720):
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi",
                    "-i", "testsrc=size=%dx%d:rate=30:duration=1"
                    % (width, height),
                    "-frames:v", "1", path], check=True, timeout=60)


def _measured(text, times):
    """ابنِ مخرجات measured_word_timings مزيفة: كلمة لكل كلمة
    في النص مع (startMs, endMs) من times."""
    words = text.split()
    assert len(words) == len(times), (words, times)
    return ([{"word": w, "startMs": s, "endMs": e,
              "pageBreakAfter": False}
             for w, (s, e) in zip(words, times)], "measured")


class TestMeasuredTimingUsed(unittest.TestCase):
    """القياس يُستخدم عند توفره في البُناة الثلاثة."""

    def test_text_chapter_uses_measured(self):
        with tempfile.TemporaryDirectory() as tmp:
            wav = os.path.join(tmp, "n.wav")
            _make_wav(wav, seconds=2)
            img = os.path.join(tmp, "a.jpg")
            _make_jpg(img)
            info = {"output": wav, "duration": 2.0,
                    "chunks": [
                        {"start": 0.0, "end": 1.0, "text": "ألف باء"},
                        {"start": 1.0, "end": 2.0, "text": "جيم دال"}]}
            fake = _measured("ألف باء جيم دال",
                             [(100, 400), (450, 900),
                              (1100, 1500), (1550, 1950)])
            with mock.patch.object(long_video, "measured_word_timings",
                                   return_value=fake) as m:
                ch = long_video.chapter_from_text(
                    "قصة", "ألف باء جيم دال", info, [img])
            # استدعاء قياس واحد للنص الكامل مع ملف السرد نفسه
            m.assert_called_once()
            args = m.call_args[0]
            self.assertEqual(args[0], wav)
            self.assertEqual(args[1], "ألف باء جيم دال")
            # التحويل مللي ثانية → ثوانٍ، ومقسّم على العبارتين
            self.assertEqual(
                ch["phrases"][0]["words"],
                [{"w": "ألف", "start": 0.1, "end": 0.4},
                 {"w": "باء", "start": 0.45, "end": 0.9}])
            self.assertEqual(
                ch["phrases"][1]["words"],
                [{"w": "جيم", "start": 1.1, "end": 1.5},
                 {"w": "دال", "start": 1.55, "end": 1.95}])

    def test_chapter_dir_uses_measured(self):
        with tempfile.TemporaryDirectory() as tmp:
            ch_dir = os.path.join(tmp, "ch")
            os.makedirs(os.path.join(ch_dir, "images"))
            with open(os.path.join(ch_dir, "title.txt"), "w",
                      encoding="utf-8") as f:
                f.write("حماتي")
            _make_wav(os.path.join(ch_dir, "narration.wav"), seconds=2)
            with open(os.path.join(ch_dir, "phrases.ass"), "w",
                      encoding="utf-8") as f:
                f.write(ASS_FIXTURE)
            _make_jpg(os.path.join(ch_dir, "images", "a.jpg"))
            full = "في نص الليل، طردت الحماة زوجة ابنها."
            fake = _measured(full, [(0, 400), (450, 800), (850, 1450),
                                    (1550, 1700), (1720, 1850),
                                    (1860, 1950), (1960, 2000)])
            with mock.patch.object(long_video, "measured_word_timings",
                                   return_value=fake) as m:
                ch = long_video.load_chapter_dir(ch_dir, work_dir=tmp)
            m.assert_called_once()
            self.assertEqual(m.call_args[0][1], full)
            # العبارة الأولى 3 كلمات، والثانية 4 — بلا تقدير
            self.assertEqual(len(ch["phrases"][0]["words"]), 3)
            self.assertEqual(ch["phrases"][0]["words"][0],
                             {"w": "في", "start": 0.0, "end": 0.4})
            self.assertEqual(len(ch["phrases"][1]["words"]), 4)
            self.assertEqual(ch["phrases"][1]["words"][0],
                             {"w": "طردت", "start": 1.55, "end": 1.7})

    def test_manifest_without_captions_uses_measured(self):
        with tempfile.TemporaryDirectory() as tmp:
            assets = os.path.join(tmp, "assets")
            os.makedirs(os.path.join(assets, "audio"))
            os.makedirs(os.path.join(assets, "images"))
            wav = os.path.join(assets, "audio", "narration-full.wav")
            _make_wav(wav, seconds=2)
            _make_jpg(os.path.join(assets, "images", "img1.jpg"))
            manifest = {
                "project": "test", "hook": "هوك تجريبي",
                "sequence": ["img1.jpg"], "narration_duration": 2.0,
                "phrases": [
                    {"start": 0.0, "end": 1.0, "text": "كلمة أولى"},
                    {"start": 1.0, "end": 2.0, "text": "كلمة ثانية"}]}
            fake = _measured("كلمة أولى كلمة ثانية",
                             [(0, 400), (450, 950),
                              (1050, 1500), (1550, 1950)])
            with mock.patch.object(long_video, "measured_word_timings",
                                   return_value=fake) as m:
                ch = long_video.chapter_from_manifest(manifest, assets)
            m.assert_called_once()
            self.assertEqual(m.call_args[0][0], wav)
            self.assertEqual(ch["phrases"][0]["words"][1],
                             {"w": "أولى", "start": 0.45, "end": 0.95})
            self.assertEqual(ch["phrases"][1]["words"][0],
                             {"w": "كلمة", "start": 1.05, "end": 1.5})

    def test_manifest_with_captions_does_not_measure(self):
        # captions.json يغطي كل العبارات: توقيتات حقيقية أصلًا —
        # لا يُستدعى القياس أبدًا.
        with tempfile.TemporaryDirectory() as tmp:
            assets = os.path.join(tmp, "assets")
            os.makedirs(os.path.join(assets, "audio"))
            os.makedirs(os.path.join(assets, "images"))
            _make_wav(os.path.join(assets, "audio", "narration-full.wav"),
                      seconds=2)
            _make_jpg(os.path.join(assets, "images", "img1.jpg"))
            captions = [
                {"word": "كلمة", "startMs": 0, "endMs": 400},
                {"word": "أولى", "startMs": 400, "endMs": 1000,
                 "pageBreakAfter": True},
                {"word": "كلمة", "startMs": 1000, "endMs": 1500},
                {"word": "ثانية", "startMs": 1500, "endMs": 2000,
                 "pageBreakAfter": True},
            ]
            with open(os.path.join(assets, "captions.json"), "w",
                      encoding="utf-8") as f:
                json.dump(captions, f, ensure_ascii=False)
            manifest = {
                "project": "test", "hook": "هوك تجريبي",
                "sequence": ["img1.jpg"], "narration_duration": 2.0,
                "phrases": [
                    {"start": 0.0, "end": 1.0, "text": "كلمة أولى"},
                    {"start": 1.0, "end": 2.0, "text": "كلمة ثانية"}]}
            with mock.patch.object(long_video, "measured_word_timings") as m:
                ch = long_video.chapter_from_manifest(manifest, assets)
            m.assert_not_called()
            self.assertEqual(ch["phrases"][0]["words"][1]["end"], 1.0)


class TestMeasuredFallback(unittest.TestCase):
    """الرجوع للتقدير عند فشل القياس — مع تحذير يسمّي العبارة
    والسبب، لا رجوع صامت أبدًا."""

    def _text_chapter(self, tmp):
        wav = os.path.join(tmp, "n.wav")
        _make_wav(wav, seconds=2)
        img = os.path.join(tmp, "a.jpg")
        _make_jpg(img)
        info = {"output": wav, "duration": 2.0,
                "chunks": [
                    {"start": 0.0, "end": 1.0, "text": "ألف باء"},
                    {"start": 1.0, "end": 2.0, "text": "جيم دال"}]}
        return info, [img]

    def test_fallback_on_transcription_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            info, images = self._text_chapter(tmp)
            err = io.StringIO()
            with mock.patch.object(
                    long_video, "measured_word_timings",
                    side_effect=RuntimeError(
                        "بيئة faster-whisper غير موجودة")), \
                    redirect_stderr(err):
                ch = long_video.chapter_from_text(
                    "قصة", "ألف باء جيم دال", info, images)
            warning = err.getvalue()
            # التحذير يسمّي كل عبارة والسبب
            self.assertIn("ألف باء", warning)
            self.assertIn("جيم دال", warning)
            self.assertIn("بيئة faster-whisper غير موجودة", warning)
            self.assertIn("مقدَّر", warning)
            # والكلمات هي التقدير التناسبي نفسه
            self.assertEqual(
                ch["phrases"][0]["words"],
                long_video.estimate_word_times("ألف باء", 0.0, 1.0))
            self.assertEqual(
                ch["phrases"][1]["words"],
                long_video.estimate_word_times("جيم دال", 1.0, 2.0))

    def test_fallback_on_estimated_source(self):
        # measured_word_timings نفسها ترجع احتياطًا تناسبيًا مع
        # المصدر "estimated-fallback" عند تعذّر النسخ — البناء
        # لا يقبل توقيتاتها (موزعة على الملف كله) بل يقدّر
        # كل عبارة على حدة مع تحذير.
        with tempfile.TemporaryDirectory() as tmp:
            info, images = self._text_chapter(tmp)
            fake = _measured("ألف باء جيم دال",
                             [(0, 500), (500, 1000),
                              (1000, 1500), (1500, 2000)])
            fake = (fake[0], "estimated-fallback")
            err = io.StringIO()
            with mock.patch.object(long_video, "measured_word_timings",
                                   return_value=fake), \
                    redirect_stderr(err):
                ch = long_video.chapter_from_text(
                    "قصة", "ألف باء جيم دال", info, images)
            warning = err.getvalue()
            self.assertIn("ألف باء", warning)
            self.assertIn("جيم دال", warning)
            self.assertIn("مقدَّر", warning)
            self.assertEqual(
                ch["phrases"][0]["words"],
                long_video.estimate_word_times("ألف باء", 0.0, 1.0))
            self.assertEqual(
                ch["phrases"][1]["words"],
                long_video.estimate_word_times("جيم دال", 1.0, 2.0))

    def test_chapter_dir_fallback_warns_per_phrase(self):
        with tempfile.TemporaryDirectory() as tmp:
            ch_dir = os.path.join(tmp, "ch")
            os.makedirs(os.path.join(ch_dir, "images"))
            with open(os.path.join(ch_dir, "title.txt"), "w",
                      encoding="utf-8") as f:
                f.write("حماتي")
            _make_wav(os.path.join(ch_dir, "narration.wav"), seconds=2)
            with open(os.path.join(ch_dir, "phrases.ass"), "w",
                      encoding="utf-8") as f:
                f.write(ASS_FIXTURE)
            _make_jpg(os.path.join(ch_dir, "images", "a.jpg"))
            err = io.StringIO()
            with mock.patch.object(
                    long_video, "measured_word_timings",
                    side_effect=RuntimeError("فشل النسخ")), \
                    redirect_stderr(err):
                ch = long_video.load_chapter_dir(ch_dir, work_dir=tmp)
            warning = err.getvalue()
            self.assertIn("في نص الليل،", warning)
            self.assertIn("طردت الحماة زوجة ابنها.", warning)
            self.assertIn("فشل النسخ", warning)
            self.assertEqual(len(ch["phrases"][0]["words"]), 3)
            self.assertEqual(len(ch["phrases"][1]["words"]), 4)


class TestDefaultHeadlessEditor(unittest.TestCase):
    """DEFAULT_HEADLESS_EDITOR بلا افتراضي لمسار مالك."""

    def test_default_is_none(self):
        self.assertIsNone(long_video.DEFAULT_HEADLESS_EDITOR)

    def _spec(self, tmp):
        wav = os.path.join(tmp, "intro.wav")
        _make_wav(wav, seconds=2)
        img = os.path.join(tmp, "a.jpg")
        _make_jpg(img)
        ch = {"title": "قصة", "moral": "عبرة", "narration": wav,
              "duration": 2.0, "images": [img],
              "phrases": [{"start": 0.0, "end": 2.0,
                           "text": "نص تجريبي",
                           "words": long_video.estimate_word_times(
                               "نص تجريبي", 0.0, 2.0)}]}
        return {"title": "اختبار", "hook": "هوك",
                "intro": {"text": "هوك", "narration": wav,
                          "duration": 2.0},
                "outro": {"text": "اشترك", "narration": wav,
                          "duration": 2.0},
                "chapters": [ch], "music": None,
                "width": 640, "height": 360, "fps": 30}

    def test_fast_draft_without_editor_raises_clear_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            spec = self._spec(tmp)
            out = os.path.join(tmp, "draft.mp4")
            with mock.patch.object(
                    long_video.headless_stage, "render_project",
                    side_effect=AssertionError(
                        "يجب ألا يُستدعى الريندر بلا محرر")):
                with self.assertRaises(long_video.LongVideoError) as ctx:
                    long_video.build_fast_draft(spec, out)
            msg = str(ctx.exception)
            self.assertIn("headless", msg)
            self.assertIn("editor_path", msg)

    def test_fast_draft_with_explicit_editor_path_uses_it(self):
        with tempfile.TemporaryDirectory() as tmp:
            spec = self._spec(tmp)
            out = os.path.join(tmp, "draft.mp4")
            with mock.patch.object(
                    long_video.headless_stage, "render_project") as render:
                result = long_video.build_fast_draft(
                    spec, out, editor_path="/tmp/fake-editor.py")
            render.assert_called_once()
            self.assertEqual(render.call_args[0][0], "/tmp/fake-editor.py")
            self.assertEqual(result["report"]["format"], "video")


if __name__ == "__main__":
    unittest.main()
