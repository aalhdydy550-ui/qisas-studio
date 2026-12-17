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
                open(out_path, "wb").close()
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


if __name__ == "__main__":
    unittest.main()
