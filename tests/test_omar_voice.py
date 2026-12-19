#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات صوت عمر محسن — الأصلي فقط (قرار 2026-12-17)."""
import hashlib
import os
import tempfile
import unittest
from unittest import mock

from lib import long_narration, omar_voice


def _pack(tmp, consent="consented", text="قصة أصلية واحدة."):
    rec = os.path.join(tmp, "recordings")
    os.makedirs(rec)
    with open(os.path.join(tmp, "consent.txt"), "w",
              encoding="utf-8") as fh:
        fh.write(consent + "\n")
    wav = os.path.join(rec, "story.wav")
    with open(wav, "wb") as fh:
        fh.write(b"RIFF-original-bytes")
    with open(os.path.join(rec, "story.txt"), "w",
              encoding="utf-8") as fh:
        fh.write(text)
    return wav


class TestOmarOriginalOnly(unittest.TestCase):
    def test_pack_missing_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(omar_voice.OmarVoiceError):
                omar_voice.check_pack(tmp)

    def test_pack_without_consent_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            _pack(tmp, consent="own")
            with self.assertRaises(omar_voice.OmarVoiceError):
                omar_voice.check_pack(tmp)

    def test_empty_text_refused(self):
        with self.assertRaises(omar_voice.OmarVoiceError):
            omar_voice.synthesize("  ")

    def test_original_copied_byte_for_byte(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = _pack(tmp)
            out = os.path.join(tmp, "out.wav")
            # ترقيم مختلف لا يغيّر الكلمات: نفس التسجيل الأصلي.
            omar_voice.synthesize("قصة أصلية واحدة", out_path=out,
                                  pack_dir=tmp)
            with open(src, "rb") as a, open(out, "rb") as b:
                self.assertEqual(
                    hashlib.sha256(a.read()).hexdigest(),
                    hashlib.sha256(b.read()).hexdigest())

    def test_new_text_without_recording_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            _pack(tmp)
            with self.assertRaises(omar_voice.OmarVoiceError) as ctx:
                omar_voice.synthesize(
                    "قصة جديدة لم يسجلها عمر.",
                    out_path=os.path.join(tmp, "out.wav"),
                    pack_dir=tmp)
            self.assertIn("لا يوجد تسجيل أصلي", str(ctx.exception))
            self.assertIn("بلا توليد أو استنساخ", str(ctx.exception))

    def test_no_generation_engine_left(self):
        self.assertTrue(omar_voice.ORIGINAL_ONLY)
        for gone in ("STABLE_PROFILE", "profile_fingerprint",
                     "_phase_generate", "_normalize_level"):
            self.assertFalse(hasattr(omar_voice, gone), gone)

    def test_long_narration_omar_whole_text_no_resample(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "out.wav")
            seen = []

            def fake(text, out_path=None):
                seen.append(text)
                open(out_path, "wb").write(b"RIFF-original")
                return out_path

            with mock.patch.object(
                    omar_voice, "resolve_adopted",
                    return_value={"voice": "omar",
                                  "original": "x.wav",
                                  "fallback_reason": None,
                                  "recording_requirement": None}), \
                    mock.patch.object(omar_voice, "synthesize", fake), \
                    mock.patch.object(
                        long_narration, "_resample_to_22050_mono",
                        side_effect=AssertionError("resample")), \
                    mock.patch.object(
                        long_narration, "probe_duration",
                        return_value=1.0):
                result = long_narration.synthesize_long(
                    "جملة واحدة. وجملة ثانية.", out, voice="omar")
            self.assertEqual(seen, ["جملة واحدة. وجملة ثانية."])
            self.assertEqual(result["chunks"][0]["text"],
                             "جملة واحدة. وجملة ثانية.")
            self.assertEqual(result["voice_used"], "omar")
            self.assertIsNone(result["fallback_reason"])

    def test_adopted_without_recording_falls_back_explicitly(self):
        # الاعتماد في الفيديوهات ضمن حد الأصلي: بلا تسجيل
        # مطابق لا استنساخ، ورجوع مسجَّل إلى Piper.
        with tempfile.TemporaryDirectory() as tmp:
            _pack(tmp)
            resolved = omar_voice.resolve_adopted(
                "سكربت جديد لم يسجله عمر.", pack_dir=tmp)
            self.assertTrue(omar_voice.ADOPTED_IN_VIDEOS)
            self.assertEqual(resolved["voice"], "piper")
            self.assertIn("لا يوجد تسجيل أصلي",
                          resolved["fallback_reason"])
            self.assertIn("كل سكربت جديد يحتاج تسجيل عمر",
                          resolved["recording_requirement"])
            matched = omar_voice.resolve_adopted(
                "قصة أصلية واحدة", pack_dir=tmp)
            self.assertEqual(matched["voice"], "omar")
            self.assertTrue(matched["original"].endswith("story.wav"))

    def test_long_narration_omar_without_recording_uses_piper(self):
        # «اعتمد الصوت بدون مشاكل» (2026-12-18): غياب التسجيل
        # المطابق لا يوقف الإنتاج؛ synthesize_long نفسه يرجع
        # إلى Piper ويسجّل السبب بدل رفع خطأ.
        seen = []

        def fake_chunk(text, out_wav, piper_bin=None, model=None,
                       timeout=120, voice="piper", lang="ar"):
            seen.append((text, voice))
            open(out_wav, "wb").write(b"RIFF-piper")
            return out_wav

        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(
                    omar_voice, "resolve_adopted",
                    return_value={
                        "voice": "piper", "original": None,
                        "fallback_reason": (
                            "لا يوجد تسجيل أصلي لعمر محسن "
                            "لهذا النص بعد"),
                        "recording_requirement": (
                            omar_voice.SCRIPT_REQUIREMENT)}), \
                mock.patch.object(
                    long_narration, "synthesize_chunk", fake_chunk), \
                mock.patch.object(
                    long_narration, "probe_duration",
                    return_value=1.0):
            result = long_narration.synthesize_long(
                "سكربت جديد بلا تسجيل.",
                os.path.join(tmp, "out.wav"), voice="omar")
        self.assertEqual(seen, [("سكربت جديد بلا تسجيل.", "piper")])
        self.assertEqual(result["voice_requested"], "omar")
        self.assertEqual(result["voice_used"], "piper")
        self.assertIn("لا يوجد تسجيل أصلي",
                      result["fallback_reason"])


class TestAuditFixes20261218(unittest.TestCase):
    """عيوب تدقيق 2026-12-18: حزمة تالفة لا تكسر رجوع Piper."""

    def test_corrupt_transcript_falls_back_to_piper(self):
        with tempfile.TemporaryDirectory() as tmp:
            _pack(tmp)
            with open(os.path.join(tmp, "recordings", "story.txt"),
                      "wb") as fh:
                fh.write(b"\xff\xfe not utf-8")
            with self.assertRaises(omar_voice.OmarVoiceError):
                omar_voice.check_pack(tmp)
            resolved = omar_voice.resolve_adopted(
                "قصة أصلية واحدة.", pack_dir=tmp)
            self.assertEqual(resolved["voice"], "piper")
            self.assertIn("غير قابل للقراءة",
                          resolved["fallback_reason"])

    def test_empty_or_directory_wav_is_not_a_recording(self):
        with tempfile.TemporaryDirectory() as tmp:
            wav = _pack(tmp)
            open(wav, "wb").close()
            self.assertEqual(omar_voice.recordings(tmp), [])
            with self.assertRaises(omar_voice.OmarVoiceError):
                omar_voice.check_pack(tmp)
        with tempfile.TemporaryDirectory() as tmp:
            os.makedirs(os.path.join(tmp, "recordings", "a.wav"))
            with open(os.path.join(tmp, "consent.txt"), "w",
                      encoding="utf-8") as fh:
                fh.write("consented\n")
            with open(os.path.join(tmp, "recordings", "a.txt"),
                      "w", encoding="utf-8") as fh:
                fh.write("قصة")
            self.assertEqual(omar_voice.recordings(tmp), [])

    def test_orthographic_variants_match_same_recording(self):
        with tempfile.TemporaryDirectory() as tmp:
            _pack(tmp, text="ذهب أحمد إلى البيت ٣ مرات.")
            matched = omar_voice.resolve_adopted(
                "ذهب احمد الى البيت 3 مرات", pack_dir=tmp)
            self.assertEqual(matched["voice"], "omar")

    def test_duplicate_recordings_same_text_ambiguous(self):
        with tempfile.TemporaryDirectory() as tmp:
            _pack(tmp)
            rec = os.path.join(tmp, "recordings")
            with open(os.path.join(rec, "take2.wav"), "wb") as fh:
                fh.write(b"RIFF-other-take")
            with open(os.path.join(rec, "take2.txt"), "w",
                      encoding="utf-8") as fh:
                fh.write("قصة أصلية واحدة.")
            resolved = omar_voice.resolve_adopted(
                "قصة أصلية واحدة.", pack_dir=tmp)
            self.assertEqual(resolved["voice"], "piper")
            self.assertIn("متعددة", resolved["fallback_reason"])

    def test_consent_with_bom_accepted(self):
        with tempfile.TemporaryDirectory() as tmp:
            _pack(tmp)
            with open(os.path.join(tmp, "consent.txt"), "wb") as fh:
                fh.write(b"\xef\xbb\xbfconsented\n")
            self.assertTrue(omar_voice.check_pack(tmp))

    def test_synthesize_to_directory_refused_cleanly(self):
        with tempfile.TemporaryDirectory() as tmp:
            _pack(tmp)
            with self.assertRaises(omar_voice.OmarVoiceError):
                omar_voice.synthesize(
                    "قصة أصلية واحدة.", out_path=tmp, pack_dir=tmp)



class TestOmarMkstempDefault(unittest.TestCase):
    """انحدار 2026-12-19: المخرج الافتراضي mkstemp لا mktemp."""

    def test_default_output_is_created_safely(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = _pack(tmp)
            out = omar_voice.synthesize("قصة أصلية واحدة.",
                                        pack_dir=tmp)
            try:
                self.assertTrue(os.path.isfile(out))
                with open(src, "rb") as a, open(out, "rb") as b:
                    self.assertEqual(a.read(), b.read())
                self.assertEqual(
                    os.stat(out).st_mode & 0o777, 0o600)
            finally:
                if os.path.isfile(out):
                    os.unlink(out)

    def test_no_mktemp_left_in_source(self):
        path = os.path.join(os.path.dirname(__file__), "..",
                            "lib", "omar_voice.py")
        with open(path, encoding="utf-8") as fh:
            self.assertNotIn("tempfile.mktemp", fh.read())


if __name__ == "__main__":
    unittest.main()
