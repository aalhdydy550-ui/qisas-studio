#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات وحدة إعادة الدبلجة lib/redub.py — جولة Mimvox (نمط 4).

كل تجهيزة مولّدة بـffmpeg في مجلد مؤقت (فيديو testsrc ‏720×1280
+ مزيج سرد sine ‏440Hz وموسيقى sine ‏880Hz؛ والسرد الجديد sine
‏660Hz) — بلا نسخ أي ملف صوتي إلى شجرة الاستوديو، وبلا فصل
مسار مخلوط (الوحدة لا تدّعيه أصلًا).

العقد المختبر:
- حالة الـstems: الخرج كودك فيديوه منسوخ (h264 نفسه) + مدته
  ضمن ±0.5ث من المصدر + صوته سرد جديد (660Hz) بلا أثر للسرد
  القديم (440Hz) + الموسيقى (880Hz) بمستواها الأصلي (±2 dB).
- غياب الـstems/البيان: رفض RedubError برسالة عربية تشرح
  أن المسارات المنفصلة مطلوبة، وبلا ملف خرج.
- موسيقى ممرَّرة صراحةً: تُمزج بمستوى الـstem الأصلي المقاس
  لا بمستواها الممرَّر.
- بلا stem موسيقى: خرج بسرد فقط.
"""
import array
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import manifest as manifest_lib
from lib.redub import (
    DEFAULT_MUSIC_RMS,
    DURATION_TOLERANCE,
    RedubError,
    find_stems,
    measure_rms,
    redub,
)

FFMPEG = shutil.which("ffmpeg")
FFPROBE = shutil.which("ffprobe")

DURATION = 4.0
SR = 48000
OLD_NARR_FREQ = 440.0
NEW_NARR_FREQ = 660.0
MUSIC_FREQ = 880.0


def _run(cmd, timeout=120):
    subprocess.run(cmd, check=True, timeout=timeout,
                   stdout=subprocess.PIPE, stderr=subprocess.PIPE)


def _ffprobe(path):
    proc = subprocess.run(
        ["ffprobe", "-v", "error", "-show_format", "-show_streams",
         "-of", "json", path],
        check=True, timeout=30, stdout=subprocess.PIPE,
        stderr=subprocess.PIPE)
    return json.loads(proc.stdout or "{}")


def _decode_f32(path, sr=SR):
    proc = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-vn", "-ac", "1",
         "-ar", str(sr), "-f", "f32le", "-"],
        check=True, timeout=120, stdout=subprocess.PIPE,
        stderr=subprocess.PIPE)
    samples = array.array("f")
    samples.frombytes(proc.stdout)
    if sys.byteorder == "big":
        samples.byteswap()
    return samples, sr


def _goertzel(samples, sr, freq):
    """سعة نغمة نقية بتردد freq (بلا numpy)."""
    n = len(samples)
    k = int(round(n * freq / sr))
    w = 2.0 * math.pi * k / n
    coeff = 2.0 * math.cos(w)
    s1 = s2 = 0.0
    for x in samples:
        s0 = x + coeff * s1 - s2
        s2, s1 = s1, s0
    power = s1 * s1 + s2 * s2 - coeff * s1 * s2
    return math.sqrt(max(power, 0.0)) / n


def _tone_amp(path, freq, t0=None, t1=None):
    samples, sr = _decode_f32(path)
    if t0 is not None:
        lo = int(t0 * sr)
        hi = int(t1 * sr) if t1 is not None else len(samples)
        samples = samples[lo:hi]
    return _goertzel(samples, sr, freq)


@unittest.skipIf(not FFMPEG or not FFPROBE,
                 "ffmpeg/ffprobe غير متوفرين في هذه البيئة")
class TestRedub(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="qisas-redub-")
        self.addCleanup(self.tmp.cleanup)
        self.dir = self.tmp.name

    # -- تجهيزات مولّدة بـffmpeg --

    def _make_tone(self, name, freq, level, duration=DURATION):
        # مصدر sine في lavfi بسعة ذاتية 0.125 — فيُضرب المستوى
        # المطلوب (سعة الذروة) في 8 ليكون level هو سعة الذروة.
        path = os.path.join(self.dir, name)
        _run(["ffmpeg", "-y", "-v", "error",
              "-f", "lavfi", "-i",
              "sine=frequency=%g:duration=%g" % (freq, duration),
              "-af", "volume=%g" % (level * 8.0),
              "-c:a", "pcm_s16le", "-ar", str(SR), path])
        return path

    def _make_source_video(self, with_manifest=True, with_music_stem=True,
                           with_narration_stem=True, name="source.mp4"):
        """فيديو مصدر: testsrc ‏720×1280 + مزيج سرد قديم 440Hz
        (0.5) وموسيقى 880Hz ‏(0.2)؛ وبيان جانبي يسجّل الـstems
        (مسارات نسبية إلى مجلد الفيديو) حسب الأعلام."""
        narr = self._make_tone("narr-orig.wav", OLD_NARR_FREQ, 0.5)
        music = self._make_tone("music-orig.wav", MUSIC_FREQ, 0.2)
        video = os.path.join(self.dir, name)
        _run(["ffmpeg", "-y", "-v", "error",
              "-f", "lavfi", "-i",
              "testsrc=size=720x1280:rate=30:duration=%g" % DURATION,
              "-i", narr, "-i", music,
              "-filter_complex",
              "[1:a][2:a]amix=inputs=2:duration=first:normalize=0[a]",
              "-map", "0:v", "-map", "[a]",
              "-c:v", "libx264", "-pix_fmt", "yuv420p",
              "-c:a", "aac", "-b:a", "128k", "-t", str(DURATION),
              video])
        if with_manifest:
            man = manifest_lib.build_manifest(
                video, title="اختبار", hook="",
                narration={"voice": "piper",
                           "file": "narr-orig.wav"}
                if with_narration_stem else {"voice": "piper"})
            if with_music_stem:
                man["music"] = {"file": "music-orig.wav"}
            manifest_lib.write_manifest(video, man)
        return video, narr, music

    def _make_new_narration(self):
        return self._make_tone("narr-new.wav", NEW_NARR_FREQ, 0.5)

    # -- 1) حالة الـstems: نسخ الفيديو + سرد جديد + موسيقى أصلية --

    def test_01_stems_redub_copies_video_and_swaps_voice(self):
        video, _narr, _music = self._make_source_video()
        new_narr = self._make_new_narration()
        out = os.path.join(self.dir, "redubbed.mp4")
        result = redub(video, new_narr, out_path=out)
        self.assertEqual(os.path.abspath(result), os.path.abspath(out))
        self.assertTrue(os.path.exists(out))

        src = _ffprobe(video)
        dst = _ffprobe(out)
        src_v = next(s for s in src["streams"]
                     if s["codec_type"] == "video")
        dst_v = next(s for s in dst["streams"]
                     if s["codec_type"] == "video")
        self.assertEqual(dst_v["codec_name"], src_v["codec_name"],
                         "كودك الفيديو تغيّر — كان يجب نسخه بلا ترميز")
        self.assertEqual(dst_v["codec_name"], "h264")
        self.assertLess(abs(float(dst["format"]["duration"])
                            - float(src["format"]["duration"])),
                        DURATION_TOLERANCE,
                        "مدة الخرج خارج ±%.1fث من المصدر"
                        % DURATION_TOLERANCE)
        self.assertTrue(any(s["codec_type"] == "audio"
                            for s in dst["streams"]),
                        "الخرج بلا مسار صوتي")

        # الصوت: سرد جديد حاضر، سرد قديم غائب، موسيقى أصلية.
        src_music = _tone_amp(video, MUSIC_FREQ)
        new_amp = _tone_amp(out, NEW_NARR_FREQ)
        old_amp = _tone_amp(out, OLD_NARR_FREQ)
        music_amp = _tone_amp(out, MUSIC_FREQ)
        self.assertGreater(new_amp, 0.05,
                           "السرد الجديد غائب من الخرج")
        self.assertLess(old_amp, 0.2 * new_amp,
                        "السرد القديم ما زال مسموعًا في الخرج "
                        "(%.4f مقابل %.4f)" % (old_amp, new_amp))
        self.assertGreater(music_amp, 0.0, "الموسيقى غائبة من الخرج")
        gain_db = 20.0 * math.log10(music_amp / src_music)
        self.assertLess(abs(gain_db), 2.0,
                        "مستوى الموسيقى تغيّر %s dB عن الأصل"
                        % round(gain_db, 2))

    # -- 2) غياب البيان: رفض عربي بلا خرج --

    def test_02_missing_manifest_refuses_arabic(self):
        video, _narr, _music = self._make_source_video(
            with_manifest=False)
        new_narr = self._make_new_narration()
        out = os.path.join(self.dir, "should-not-exist.mp4")
        with self.assertRaises(RedubError) as ctx:
            redub(video, new_narr, out_path=out)
        msg = str(ctx.exception)
        self.assertIn("مسارات", msg, "رسالة الرفض لا تشرح المسارات")
        self.assertIn("سرد", msg, "رسالة الرفض لا تذكر السرد الأصلي")
        self.assertFalse(os.path.exists(out), "ملف خرج رغم الرفض")

    # -- 3) بيان بلا حقل stem للسرد: رفض --

    def test_03_manifest_without_narration_stem_refuses(self):
        video, _narr, _music = self._make_source_video(
            with_narration_stem=False)
        new_narr = self._make_new_narration()
        out = os.path.join(self.dir, "should-not-exist.mp4")
        with self.assertRaises(RedubError) as ctx:
            redub(video, new_narr, out_path=out)
        self.assertIn("مسارات", str(ctx.exception))
        self.assertFalse(os.path.exists(out))

    # -- 4) موسيقى ممرَّرة صراحةً: بمستوى الـstem الأصلي --

    def test_04_explicit_music_mixed_at_source_level(self):
        video, _narr, _music = self._make_source_video()
        new_narr = self._make_new_narration()
        loud_music = self._make_tone("music-loud.wav", MUSIC_FREQ, 0.9)
        out = os.path.join(self.dir, "redubbed-loud.mp4")
        result = redub(video, new_narr, music_wav=loud_music,
                       out_path=out)
        self.assertTrue(os.path.exists(result))
        src_music = _tone_amp(video, MUSIC_FREQ)
        out_music = _tone_amp(out, MUSIC_FREQ)
        gain_db = 20.0 * math.log10(out_music / src_music)
        self.assertLess(abs(gain_db), 2.0,
                        "الموسيقى الممرَّرة لم تُطابَق بمستوى الأصل "
                        "(فرق %s dB)" % round(gain_db, 2))
        # وبلا المطابقة لكانت أعلى بنحو 13 dB (0.9 مقابل 0.2).
        loud_amp = _tone_amp(loud_music, MUSIC_FREQ)
        self.assertGreater(
            20.0 * math.log10(loud_amp / src_music), 10.0,
            "تجهيزة الاختبار نفسها لم تكن أعلى من الأصل")

    # -- 5) بلا stem موسيقى: خرج بسرد فقط --

    def test_05_no_music_stem_narration_only(self):
        video, _narr, _music = self._make_source_video(
            with_music_stem=False)
        new_narr = self._make_new_narration()
        out = os.path.join(self.dir, "redubbed-nomusic.mp4")
        result = redub(video, new_narr, out_path=out)
        self.assertTrue(os.path.exists(result))
        self.assertGreater(_tone_amp(out, NEW_NARR_FREQ), 0.05,
                           "السرد الجديد غائب من الخرج")
        self.assertLess(_tone_amp(out, MUSIC_FREQ), 0.01,
                        "موسيقى في الخرج رغم غياب الـstem الموسيقي")

    # -- 6) موسيقى صريحة بلا stem مصدر: المستوى الافتراضي --

    def test_06_explicit_music_without_source_stem_uses_default(self):
        video, _narr, _music = self._make_source_video(
            with_music_stem=False)
        new_narr = self._make_new_narration()
        passed = self._make_tone("music-passed.wav", MUSIC_FREQ, 0.9)
        out = os.path.join(self.dir, "redubbed-default.mp4")
        result = redub(video, new_narr, music_wav=passed, out_path=out)
        self.assertTrue(os.path.exists(result))
        # مستوى الموسيقى في الخرج قريب من الافتراضي لا من 0.9.
        # القياس من النافذة الوسطى (1–3ث) لتفادي تخفيف AAC عند
        # البداية/النهاية (priming يخفض Goertzel على الملف كله
        # بنحو 2.3 dB)؛ وسعة Goertzel لنغمة ذروتها A هي A/2.
        out_music = _tone_amp(out, MUSIC_FREQ, 1.0, 3.0)
        expected_amp = DEFAULT_MUSIC_RMS * math.sqrt(2.0) / 2.0
        ratio_db = 20.0 * math.log10(out_music / expected_amp)
        self.assertLess(abs(ratio_db), 3.0,
                        "الموسيقى ليست عند المستوى الافتراضي "
                        "(فرق %s dB)" % round(ratio_db, 2))

    # -- 7) مدخلات مفقودة: رفض قبل أي عمل --

    def test_07_missing_inputs_raise(self):
        video, _narr, _music = self._make_source_video()
        new_narr = self._make_new_narration()
        out = os.path.join(self.dir, "should-not-exist.mp4")
        missing = os.path.join(self.dir, "no-such.mp4")
        with self.assertRaises(RedubError):
            redub(missing, new_narr, out_path=out)
        with self.assertRaises(RedubError):
            redub(video, missing, out_path=out)
        with self.assertRaises(RedubError):
            redub(video, new_narr, music_wav=missing, out_path=out)
        self.assertFalse(os.path.exists(out))

    # -- 8) find_stems: عقد قراءة البيان --

    def test_08_find_stems_contract(self):
        video, narr, music = self._make_source_video()
        stems = find_stems(video)
        self.assertTrue(stems["manifest_found"])
        self.assertEqual(os.path.abspath(stems["narration"]),
                         os.path.abspath(narr))
        self.assertEqual(os.path.abspath(stems["music"]),
                         os.path.abspath(music))
        bare, _n, _m = self._make_source_video(with_manifest=False,
                                               name="bare.mp4")
        bare_stems = find_stems(bare)
        self.assertFalse(bare_stems["manifest_found"])
        self.assertIsNone(bare_stems["narration"])
        self.assertIsNone(bare_stems["music"])

    # -- 9) measure_rms: قياس صحيح لنغمة معروفة --

    def test_09_measure_rms_sine(self):
        tone = self._make_tone("tone.wav", 440.0, 0.5)
        rms = measure_rms(tone)
        # RMS لنغمة sine بسعة 0.5 هو 0.5/√2 ≈ ‏0.354.
        self.assertAlmostEqual(rms, 0.5 / math.sqrt(2.0), delta=0.07)
        with self.assertRaises(RedubError):
            measure_rms(os.path.join(self.dir, "no-such.wav"))


if __name__ == "__main__":
    unittest.main()
