#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات lib/voice_clone — مسح voice-clone-tts 2026-12-13."""
import math
import os
import struct
import tempfile
import unittest
import wave

from lib import voice_clone as vc


def _write_wav(path, seconds=5.0, rate=22050, amplitude=0.5):
    frames = int(seconds * rate)
    with wave.open(path, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(rate)
        samples = [int(amplitude * 32767 *
                       math.sin(2 * math.pi * 220 * i / rate))
                   for i in range(frames)]
        wav.writeframes(struct.pack("<%dh" % frames, *samples))


def _pack(tmp, consent="own", prompt="كان يا ما كان في قديم الزمان رجل طيب القلب يسكن قرية صغيرة"):
    _write_wav(os.path.join(tmp, "ref.wav"))
    with open(os.path.join(tmp, "prompt.txt"), "w",
              encoding="utf-8") as fh:
        fh.write(prompt)
    with open(os.path.join(tmp, "consent.txt"), "w",
              encoding="utf-8") as fh:
        fh.write(consent)
    return tmp


class TestPackCheck(unittest.TestCase):
    def test_valid_own_pack(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = vc.check_pack(_pack(tmp))
            self.assertTrue(report["ok"])
            self.assertEqual(report["consent"], "own")
            self.assertAlmostEqual(report["duration_seconds"], 5.0,
                                   places=1)

    def test_missing_consent_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            _pack(tmp)
            os.remove(os.path.join(tmp, "consent.txt"))
            with self.assertRaises(vc.VoiceCloneError):
                vc.check_pack(tmp)

    def test_invalid_consent_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            _pack(tmp, consent="celebrity")
            with self.assertRaises(vc.VoiceCloneError):
                vc.check_pack(tmp)

    def test_consented_needs_details(self):
        with tempfile.TemporaryDirectory() as tmp:
            _pack(tmp, consent="consented")
            with self.assertRaises(vc.VoiceCloneError):
                vc.check_pack(tmp)
        with tempfile.TemporaryDirectory() as tmp:
            _pack(tmp, consent="consented\nفلان — 2026-12-13 — قصص")
            self.assertTrue(vc.check_pack(tmp)["ok"])

    def test_placeholder_prompt_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            _pack(tmp, prompt="placeholder")
            with self.assertRaises(vc.VoiceCloneError):
                vc.check_pack(tmp)


class TestTextPlan(unittest.TestCase):
    def test_chunks_at_sentence_boundaries(self):
        text = " ".join(["هذه جملة عربية طويلة نسبيًا للاختبار هنا."] * 10)
        plan = vc.plan_text(text)
        self.assertGreater(plan["chunk_count"], 1)
        for chunk in plan["chunks"]:
            self.assertLessEqual(len(chunk), vc.CHUNK_MAX_CHARS)

    def test_warnings_numbers_and_latin(self):
        plan = vc.plan_text("سنة 2026 قابل Ahmed في السوق")
        self.assertEqual(len(plan["warnings"]), 3)

    def test_empty_rejected(self):
        with self.assertRaises(vc.VoiceCloneError):
            vc.plan_text("  ")


class TestSniff(unittest.TestCase):
    def test_mp3_bytes_in_wav_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "out.wav")
            with open(path, "wb") as fh:
                fh.write(b"ID3" + b"\x00" * 32)
            report = vc.sniff_format(path)
            self.assertEqual(report["format"], "mp3")
            self.assertFalse(report["extension_matches"])
            self.assertTrue(report["suggested_path"].endswith(".mp3"))

    def test_real_wav_matches(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "out.wav")
            _write_wav(path, seconds=1.0)
            self.assertTrue(vc.sniff_format(path)["extension_matches"])


if __name__ == "__main__":
    unittest.main()
