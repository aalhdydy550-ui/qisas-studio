#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات بوابة جودة السرد — جولة الأنماط (مسح #2).

كل الأصوات مولَّدة داخل الاختبار بوحدة wave القياسية (جيب
صوتي/ضجيج/صمت/قطع) — بلا ملفات ثنائية ملتزمة.
"""
import math
import os
import random
import shutil
import struct
import sys
import tempfile
import unittest
import wave

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import narration_gate as gate_lib

RATE = 16000


def _write_wav(path, samples, rate=RATE):
    """اكتب عينات float في [-1, 1] كـ WAV أحادي 16بت."""
    with wave.open(path, "wb") as fh:
        fh.setnchannels(1)
        fh.setsampwidth(2)
        fh.setframerate(rate)
        frames = b"".join(
            struct.pack("<h", max(-32768, min(32767, int(s * 32767))))
            for s in samples)
        fh.writeframes(frames)


def _sine(seconds, amplitude, freq=440.0, rate=RATE):
    count = int(seconds * rate)
    return [amplitude * math.sin(2.0 * math.pi * freq * i / rate)
            for i in range(count)]


def _noise(seconds, amplitude, seed=7, rate=RATE):
    rng = random.Random(seed)
    return [rng.uniform(-amplitude, amplitude)
            for _ in range(int(seconds * rate))]


def _silence(seconds, rate=RATE):
    return [0.0] * int(seconds * rate)


def _clipped_sine(seconds, amplitude=1.2, freq=440.0, rate=RATE):
    """جيب بسعة فوق الامتلاء يُقصّ عند ±1 — عينات قطع حقيقية."""
    return [max(-1.0, min(1.0, amplitude * math.sin(
        2.0 * math.pi * freq * i / rate)))
        for i in range(int(seconds * rate))]


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),
                     "ffmpeg/ffprobe غائبان — بيئة CI")
class TestGateNarration(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def _wav(self, name, samples):
        path = os.path.join(self.dir, name)
        _write_wav(path, samples)
        return path

    def test_good_narration_is_ok(self):
        # نغمة صاخبة + فجوة ضجيج خافت (-50dB) + نغمة: SNR عالٍ.
        wav = self._wav("good.wav", _sine(2, 0.5) + _noise(1, 0.003)
                        + _sine(2, 0.5))
        gate = gate_lib.gate_narration(wav)
        self.assertEqual(gate["verdict"], "ok")
        self.assertAlmostEqual(gate["duration_seconds"], 5.0, places=1)
        self.assertAlmostEqual(gate["peak_dbfs"], -6.0, delta=0.5)
        self.assertAlmostEqual(gate["rms_dbfs"], -10.0, delta=1.5)
        self.assertEqual(gate["clipped_samples"], 0)
        self.assertGreater(gate["snr_db"], 20)
        self.assertAlmostEqual(gate["noise_floor_dbfs"], -55.0,
                               delta=3.0)
        self.assertEqual(gate["issues"], [])
        self.assertIn("سليم", gate["advice"])

    def test_clipped_narration_is_bad(self):
        wav = self._wav("clipped.wav", _clipped_sine(2))
        gate = gate_lib.gate_narration(wav)
        self.assertEqual(gate["verdict"], "bad")
        self.assertGreater(gate["clipped_samples"], 0)
        self.assertGreater(gate["clipped_seconds"], 0)
        self.assertGreater(gate["peak_dbfs"], -1.0)
        self.assertIn("مقطوع", gate["advice"])

    def test_quiet_narration_is_bad(self):
        wav = self._wav("quiet.wav", _sine(3, 0.01))
        gate = gate_lib.gate_narration(wav)
        self.assertEqual(gate["verdict"], "bad")
        self.assertLess(gate["rms_dbfs"], -32.0)
        self.assertIn("أقرب للميكروفون", gate["advice"])

    def test_quiet_borderline_is_warn(self):
        # RMS ‏≈ -29 dBFS: بين -32 و-26 — تحذير لا رفض.
        wav = self._wav("soft.wav", _sine(3, 0.05))
        gate = gate_lib.gate_narration(wav)
        self.assertEqual(gate["verdict"], "warn")
        self.assertLess(gate["rms_dbfs"], -26.0)
        self.assertGreater(gate["rms_dbfs"], -32.0)

    def test_noisy_narration_is_bad(self):
        # فجوة ضجيج -19dB وسط نغمة -9dB: SNR ‏≈ 9 < 12.
        wav = self._wav("noisy.wav", _sine(2, 0.5) + _noise(1, 0.2)
                        + _sine(2, 0.5))
        gate = gate_lib.gate_narration(wav)
        self.assertEqual(gate["verdict"], "bad")
        self.assertIsNotNone(gate["snr_db"])
        self.assertLess(gate["snr_db"], 12.0)
        self.assertIn("أهدأ", gate["advice"])

    def test_long_silence_is_warn(self):
        wav = self._wav("gap.wav", _sine(1, 0.5) + _silence(3)
                        + _sine(1, 0.5))
        gate = gate_lib.gate_narration(wav)
        self.assertEqual(gate["verdict"], "warn")
        self.assertAlmostEqual(gate["longest_silence_seconds"], 3.0,
                               delta=0.3)
        self.assertIn("صمت", gate["advice"])

    def test_leading_and_trailing_silence(self):
        lead = self._wav("lead.wav", _silence(2) + _sine(2, 0.5))
        gate = gate_lib.gate_narration(lead)
        self.assertEqual(gate["verdict"], "warn")
        self.assertAlmostEqual(gate["leading_silence_seconds"], 2.0,
                               delta=0.3)
        trail = self._wav("trail.wav", _sine(2, 0.5) + _silence(2))
        gate = gate_lib.gate_narration(trail)
        self.assertEqual(gate["verdict"], "warn")
        self.assertAlmostEqual(gate["trailing_silence_seconds"], 2.0,
                               delta=0.3)

    def test_pure_silence_is_bad(self):
        wav = self._wav("silent.wav", _silence(3))
        gate = gate_lib.gate_narration(wav)
        self.assertEqual(gate["verdict"], "bad")
        # ffmpeg يبلّغ الصمت الرقمي -91 dB لا -inf.
        self.assertLess(gate["rms_dbfs"], -90.0)

    def test_missing_file_is_bad_fail_closed(self):
        gate = gate_lib.gate_narration(
            os.path.join(self.dir, "nope.wav"))
        self.assertEqual(gate["verdict"], "bad")
        self.assertIsNotNone(gate["error"])

    def test_corrupt_file_is_bad_fail_closed(self):
        path = os.path.join(self.dir, "corrupt.wav")
        with open(path, "wb") as fh:
            fh.write(b"this is not a wav file at all")
        gate = gate_lib.gate_narration(path)
        self.assertEqual(gate["verdict"], "bad")
        self.assertIsNotNone(gate["error"])

    def test_zero_duration_is_bad(self):
        wav = self._wav("empty.wav", [])
        gate = gate_lib.gate_narration(wav)
        self.assertEqual(gate["verdict"], "bad")
        self.assertIsNotNone(gate["error"])

    def test_threshold_constants_match_spec(self):
        self.assertEqual(gate_lib.MAX_PEAK_DBFS_WARN, -1.0)
        self.assertFalse(hasattr(gate_lib, "MAX_PEAK_DBFS_BAD"))
        self.assertEqual(gate_lib.MIN_RMS_DBFS_BAD, -32.0)
        self.assertEqual(gate_lib.MIN_SNR_DB_BAD, 12.0)
        self.assertEqual(gate_lib.MAX_CLIPPED_SAMPLES_BAD, 0)

    def test_loud_unclipped_is_warn_not_bad(self):
        # تصحيح المنسّق: خرج Piper يبلغ قمة ~0 dBFS بلا قطع —
        # قمة عالية بلا عينات قطع تحذير لا رفض (متحقق حيًا على
        # سرد تراث الحلقة 1: قمة -0.0، صفر قطع، ناجح 6/6).
        wav = self._wav("loud.wav", _sine(2, 0.99))
        gate = gate_lib.gate_narration(wav)
        self.assertEqual(gate["verdict"], "warn")
        self.assertEqual(gate["clipped_samples"], 0)
        self.assertGreater(gate["peak_dbfs"], -1.0)

    def test_format_report(self):
        wav = self._wav("good.wav", _sine(2, 0.5) + _noise(1, 0.003)
                        + _sine(2, 0.5))
        report = gate_lib.format_gate_report(gate_lib.gate_narration(wav))
        self.assertIn("سليم", report)
        self.assertIn("القمة", report)
        self.assertIn("النصيحة", report)


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),
                     "ffmpeg/ffprobe غائبان — بيئة CI")
class TestCheckNarrationGate(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = self.tmp.name
        self.video = os.path.join(self.dir, "scene1.mp4")

    def tearDown(self):
        self.tmp.cleanup()

    def _sibling_wav(self, name, samples):
        path = os.path.join(self.dir, name)
        _write_wav(path, samples)
        return path

    def test_no_sibling_returns_none(self):
        self.assertIsNone(
            gate_lib.check_narration_gate(self.video))

    def test_bad_sibling_fails_check(self):
        self._sibling_wav("scene1.wav", _clipped_sine(2))
        check = gate_lib.check_narration_gate(self.video)
        self.assertIsNotNone(check)
        self.assertEqual(set(check), {"name", "ok", "detail", "id",
                                     "severity", "fix"})
        self.assertEqual(check["name"], "جودة السرد")
        self.assertEqual(check["id"], "CHK-NAR-007")
        self.assertFalse(check["ok"])
        self.assertEqual(check["severity"], "high")
        self.assertIn("مقطوع", check["detail"])

    def test_warn_sibling_keeps_passed(self):
        self._sibling_wav("scene1.wav", _sine(3, 0.05))
        check = gate_lib.check_narration_gate(self.video)
        self.assertTrue(check["ok"])
        self.assertEqual(check["severity"], "warn")

    def test_ok_sibling_passes(self):
        self._sibling_wav("scene1.wav", _sine(2, 0.5)
                          + _noise(1, 0.003) + _sine(2, 0.5))
        check = gate_lib.check_narration_gate(self.video)
        self.assertTrue(check["ok"])
        self.assertEqual(check["severity"], "info")

    def test_explicit_wav_argument(self):
        wav = self._sibling_wav("other.wav", _clipped_sine(2))
        check = gate_lib.check_narration_gate(self.video,
                                              narration_wav=wav)
        self.assertIsNotNone(check)
        self.assertFalse(check["ok"])

    def test_explicit_missing_wav_fails_closed(self):
        check = gate_lib.check_narration_gate(
            self.video,
            narration_wav=os.path.join(self.dir, "gone.wav"))
        self.assertIsNotNone(check)
        self.assertFalse(check["ok"])

    def test_discover_narration_prefers_stem(self):
        self._sibling_wav("narration.wav", _sine(1, 0.5))
        stem = self._sibling_wav("scene1.wav", _sine(1, 0.5))
        self.assertEqual(gate_lib.discover_narration(self.video), stem)


if __name__ == "__main__":
    unittest.main()
