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

    def test_adopted_without_recording_refuses_no_substitute(self):
        # «خلي الصوت دائما عمر محسن» (2026-12-21): بلا تسجيل
        # مطابق لا استنساخ ولا بديل Piper — رفض بمتطلب التسجيل.
        with tempfile.TemporaryDirectory() as tmp:
            _pack(tmp)
            self.assertTrue(omar_voice.ADOPTED_IN_VIDEOS)
            with self.assertRaises(omar_voice.OmarVoiceError) as ctx:
                omar_voice.resolve_adopted(
                    "سكربت جديد لم يسجله عمر.", pack_dir=tmp)
            self.assertIn("لا يوجد تسجيل أصلي", str(ctx.exception))
            self.assertIn("كل سكربت جديد يحتاج تسجيل عمر",
                          str(ctx.exception))
            self.assertIn("لا يُنتج الفيديو بصوت بديل",
                          str(ctx.exception))
            matched = omar_voice.resolve_adopted(
                "قصة أصلية واحدة", pack_dir=tmp)
            self.assertEqual(matched["voice"], "omar")
            self.assertTrue(matched["original"].endswith("story.wav"))

    def test_long_narration_omar_without_recording_refuses(self):
        # الصوت الدائم عمر: غياب التسجيل المطابق يوقف السرد
        # صراحة، ولا يُستدعى أي محرك بديل.
        seen = []

        def fake_chunk(text, out_wav, piper_bin=None, model=None,
                       timeout=120, voice="piper", lang="ar"):
            seen.append((text, voice))
            open(out_wav, "wb").write(b"RIFF-piper")
            return out_wav

        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(
                    omar_voice, "resolve_adopted",
                    side_effect=omar_voice.OmarVoiceError(
                        "لا يوجد تسجيل أصلي لعمر محسن لهذا النص "
                        "بعد — " + omar_voice.SCRIPT_REQUIREMENT)), \
                mock.patch.object(
                    long_narration, "synthesize_chunk", fake_chunk):
            with self.assertRaises(
                    long_narration.LongNarrationError) as ctx:
                long_narration.synthesize_long(
                    "سكربت جديد بلا تسجيل.",
                    os.path.join(tmp, "out.wav"), voice="omar")
        self.assertEqual(seen, [])
        self.assertIn("لا يوجد تسجيل أصلي", str(ctx.exception))
        self.assertIn("لا يُنتج الفيديو بصوت بديل",
                      str(ctx.exception))


class TestAuditFixes20261218(unittest.TestCase):
    """عيوب تدقيق 2026-12-18: حزمة تالفة تُرفض صراحة."""

    def test_corrupt_transcript_refuses_no_substitute(self):
        with tempfile.TemporaryDirectory() as tmp:
            _pack(tmp)
            with open(os.path.join(tmp, "recordings", "story.txt"),
                      "wb") as fh:
                fh.write(b"\xff\xfe not utf-8")
            with self.assertRaises(omar_voice.OmarVoiceError):
                omar_voice.check_pack(tmp)
            with self.assertRaises(omar_voice.OmarVoiceError) as ctx:
                omar_voice.resolve_adopted(
                    "قصة أصلية واحدة.", pack_dir=tmp)
            self.assertIn("غير قابل للقراءة", str(ctx.exception))
            self.assertIn("لا يُنتج الفيديو بصوت بديل",
                          str(ctx.exception))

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
            with self.assertRaises(omar_voice.OmarVoiceError) as ctx:
                omar_voice.resolve_adopted(
                    "قصة أصلية واحدة.", pack_dir=tmp)
            self.assertIn("متعددة", str(ctx.exception))
            self.assertIn("لا يُنتج الفيديو بصوت بديل",
                          str(ctx.exception))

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


class TestRecordingBottleneckFix20261221(unittest.TestCase):
    """«حل المشكلة»: جلسة مجمّعة + واتساب كما هي + مطابقة."""

    def test_whatsapp_ogg_ingested_byte_for_byte_and_used(self):
        with tempfile.TemporaryDirectory() as tmp:
            _pack(tmp)
            voice_note = os.path.join(tmp, "PTT-20261221.opus")
            payload = b"OggS-whatsapp-voice-note-bytes"
            with open(voice_note, "wb") as fh:
                fh.write(payload)
            dest = omar_voice.ingest_recording(
                voice_note, "قصة واتساب جديدة.", "wa-story",
                pack_dir=tmp)
            self.assertTrue(dest.endswith("wa-story.opus"))
            with open(dest, "rb") as fh:
                self.assertEqual(fh.read(), payload)
            matched = omar_voice.resolve_adopted(
                "قصة واتساب جديدة", pack_dir=tmp)
            self.assertEqual(matched["original"], dest)
            # إعادة الاستقبال نفسها idempotent، والمختلف يُرفض.
            self.assertEqual(
                omar_voice.ingest_recording(
                    voice_note, "قصة واتساب جديدة.", "wa-story",
                    pack_dir=tmp), dest)
            other = os.path.join(tmp, "other.opus")
            with open(other, "wb") as fh:
                fh.write(b"OggS-different-take")
            with self.assertRaises(omar_voice.OmarVoiceError):
                omar_voice.ingest_recording(
                    other, "قصة واتساب جديدة.", "wa-story",
                    pack_dir=tmp)

    def test_ingest_rejects_bad_ext_slug_and_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            _pack(tmp)
            bad = os.path.join(tmp, "note.txt")
            open(bad, "wb").write(b"x")
            with self.assertRaises(omar_voice.OmarVoiceError):
                omar_voice.ingest_recording(
                    bad, "نص", "ok-slug", pack_dir=tmp)
            good = os.path.join(tmp, "note.ogg")
            open(good, "wb").write(b"OggS")
            with self.assertRaises(omar_voice.OmarVoiceError):
                omar_voice.ingest_recording(
                    good, "نص", "../escape", pack_dir=tmp)
            empty = os.path.join(tmp, "empty.ogg")
            open(empty, "wb").close()
            with self.assertRaises(omar_voice.OmarVoiceError):
                omar_voice.ingest_recording(
                    empty, "نص", "ok-slug", pack_dir=tmp)

    def test_transcript_matched_to_batch_script(self):
        scripts = [
            {"slug": "hatem",
             "text": "فرس واحدة أشبعت الحي كله وما ذاقش منها "
                     "لقمة واحدة في عز الليل"},
            {"slug": "qatil",
             "text": "مية قتيل وبشبر واحد اتغفر له سأل راهب "
                     "ليا توبة قال له لا مفيش"},
        ]
        got = omar_voice.match_transcript(
            "فرس واحدة أشبعت الحي كله وما ذاقش منها لقمة "
            "واحدة في عز الليل", scripts)
        self.assertEqual(got["slug"], "hatem")
        self.assertGreaterEqual(got["score"], 0.72)
        with self.assertRaises(omar_voice.OmarVoiceError):
            omar_voice.match_transcript(
                "كلام مختلف تماما عن أي قصة هنا", scripts)

    def test_batch_pack_and_days_cover(self):
        with tempfile.TemporaryDirectory() as tmp:
            _pack(tmp)
            batch = os.path.join(tmp, "batch")
            items = [
                {"slug": "s1", "title": "قصة أصلية واحدة",
                 "slot": "الصبح", "text": "قصة أصلية واحدة."},
                {"slug": "s2", "title": "ثانية", "slot": "المساء",
                 "text": "قصة ثانية لم تسجل بعد أبدا."},
            ]
            summary = omar_voice.make_recording_batch(
                items, batch)
            self.assertEqual(summary["count"], 2)
            self.assertTrue(os.path.isfile(
                os.path.join(batch, "teleprompter.txt")))
            self.assertTrue(os.path.isfile(
                os.path.join(batch, "manifest.json")))
            status = omar_voice.batch_status(
                batch, pack_dir=tmp, videos_per_day=3)
            self.assertEqual(status["ready"], ["s1"])
            self.assertEqual(status["missing"], ["s2"])
            self.assertEqual(status["days_cover"], 0.3)
            self.assertGreater(
                omar_voice.estimate_seconds(" ".join(["كلمة"] * 110)),
                45)


class StockAlertGuardTest(unittest.TestCase):
    """حاجز دائم (2026-12-23): مخزون فارغ يُنذَر قبل
    المواعيد لا عند كل موعد — فاتت مواعيد 22 ديسمبر
    الثلاثة لمخزون 0/6 بلا إنذار مبكر في خطة اليوم."""

    def test_stock_alert_levels_and_next_step(self):
        cases = [
            (0, "critical"), (1, "warn"),
            (3, "notice"), (6, "ok"),
        ]
        for ready, level in cases:
            alert = omar_voice.stock_alert(
                {"ready_count": ready,
                 "missing": ["hatem-omar", "qatil-omar"]})
            self.assertEqual(alert["level"], level, ready)
        empty = omar_voice.stock_alert(
            {"ready_count": 0, "missing": ["hatem-omar"]})
        self.assertEqual(empty["next_missing"], "hatem-omar")
        self.assertIn("hatem-omar", empty["detail_ar"])
        self.assertEqual(empty["days_cover"], 0.0)

    def test_latest_batch_status_discovers_newest(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertIsNone(
                omar_voice.latest_batch_status(pack_dir=tmp))
            batch = os.path.join(tmp, "recording-batch-2026-12-22")
            omar_voice.make_recording_batch(
                [{"slug": "s1", "title": "قصة", "slot": "09:00",
                  "text": "نص القصة الكامل هنا."}], batch)
            found = omar_voice.latest_batch_status(pack_dir=tmp)
            self.assertEqual(found["alert"]["level"], "critical")
            self.assertEqual(found["alert"]["next_missing"], "s1")


if __name__ == "__main__":
    unittest.main()
