#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات التثبيت الكسول — جولة v0.1.41 (بند د).

ensure() تُحاكى دائمًا (بلا أي تثبيت حقيقي): يُختبر أن
الوحدات تستدعيها عند الحاجة، وأن الفشل الأصلي يبقى كما هو.
"""
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import moviepy_fx
from lib import ref_analyzer
from lib import whisper_captions


class TestLazyEnsure(unittest.TestCase):
    def _existing_audio(self):
        fh = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
        fh.write(b"RIFF")
        fh.close()
        self.addCleanup(os.unlink, fh.name)
        return fh.name

    def test_transcribe_via_venv_ensures_before_missing_error(self):
        with mock.patch("lib.ensure_env.ensure",
                        return_value=(False, "تعذّر")) as ensure:
            with mock.patch.object(ref_analyzer, "VENV_PYTHON",
                                   "/nonexistent/venv/bin/python"):
                with self.assertRaises(ref_analyzer.RefError):
                    ref_analyzer.transcribe_via_venv(
                        self._existing_audio())
            ensure.assert_called_once_with("whisper")

    def test_transcribe_via_venv_missing_audio_never_ensures(self):
        # انحدار CI #494: ملف مفقود يُرفض فورًا ولا يطلق
        # التثبيت الكسول (~478M) في بيئة نظيفة.
        with mock.patch("lib.ensure_env.ensure") as ensure:
            with self.assertRaises(ref_analyzer.RefError) as cm:
                ref_analyzer.transcribe_via_venv(
                    "/tmp/no-such-audio-ci494.wav")
            self.assertIn("غير موجود", str(cm.exception))
            ensure.assert_not_called()

    def test_require_moviepy_ensures_on_import_error(self):
        with mock.patch("lib.ensure_env.ensure",
                        return_value=(True, "جاهز")) as ensure:
            with mock.patch.dict(sys.modules, {"moviepy": None}):
                with self.assertRaises(moviepy_fx.MoviePyFxError):
                    moviepy_fx._require_moviepy()
            ensure.assert_called_once_with("moviepy")

    def test_transcribe_words_ensures_on_import_error(self):
        with mock.patch("lib.ensure_env.ensure",
                        return_value=(True, "جاهز")) as ensure:
            with mock.patch.dict(sys.modules, {"faster_whisper": None}):
                with self.assertRaises(whisper_captions.WhisperError):
                    whisper_captions.transcribe_words(
                        self._existing_audio())
            ensure.assert_called_once_with("whisper")

    def test_transcribe_words_missing_audio_never_ensures(self):
        # انحدار CI #494: karaoke-ass بملف مفقود في بيئة نظيفة
        # كان يعلّق في إنشاء .venv-whisper حتى مهلة الاختبار
        # (120ث) بدل الرفض الفوري.
        with mock.patch("lib.ensure_env.ensure") as ensure:
            with mock.patch.dict(sys.modules, {"faster_whisper": None}):
                with self.assertRaises(
                        whisper_captions.WhisperError) as cm:
                    whisper_captions.transcribe_words(
                        "/tmp/no-such-audio-ci494.wav")
            self.assertIn("غير موجود", str(cm.exception))
            ensure.assert_not_called()


if __name__ == "__main__":
    unittest.main()
