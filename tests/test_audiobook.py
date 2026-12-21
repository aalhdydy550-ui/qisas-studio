#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات وضع الكتاب الصوتي (lib.audiobook) — جولة Mimvox، نمط 3.

تعمل بـ `python3 -m unittest tests.test_audiobook -v`.
كل اختبارات البناء تستخدم مركّبًا بديلًا يكتب موجة جيبية حقيقية
(بلا Piper)؛ والتسوية الحقيقية عبر ffmpeg على ملفات قصيرة.
اختبار Piper الحي وحده يتخطى عند غياب Piper.
"""
import json
import math
import os
import shutil
import struct
import sys
import tempfile
import unittest
import wave

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import audiobook
from lib import long_narration

_FFMPEG_OK = bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))
# الثنائي والموديل اللذان يستخدمهما الكود فعلًا، لا piper على PATH.
_PIPER_OK = bool(
    os.path.isfile(long_narration.PIPER_BIN)
    and os.path.isfile(long_narration.PIPER_MODEL))

# موجة جيبية 440 هرتز، سعة 0.1، 22050 هرتز أحادي — RMS ≈ -23 dB.
_SAMPLE_RATE = 22050


def _write_sine_wav(path, seconds=1.0, amplitude=0.1, freq=440.0):
    frames = int(_SAMPLE_RATE * seconds)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(_SAMPLE_RATE)
        data = bytearray()
        for i in range(frames):
            sample = int(amplitude * 32767.0
                         * math.sin(2.0 * math.pi * freq * i
                                    / _SAMPLE_RATE))
            data += struct.pack("<h", sample)
        w.writeframes(bytes(data))
    return path


def _stub_synthesizer(calls, seconds=1.0, fail_on=None):
    """مركّب بديل: يكتب موجة جيبية ويرجع مدتها؛ وfail_on رقم فصل يفشل."""

    def _synth(text, out_wav):
        calls.append(text)
        number = len(calls)
        if fail_on is not None and number in fail_on:
            raise RuntimeError("فشل تركيب تجريبي للفصل %d" % number)
        _write_sine_wav(out_wav, seconds=seconds)
        return {"output": out_wav, "duration": seconds}

    return _synth


_CHAPTER_1 = """# الفصل الأول — صمت الرخام

## كهف الأسرار — رواية أيمن الحديدي

طقطقة منتظمة كانت الصوت الوحيد الذي يكسر سكون الورشة.
حاتم كان يميل بجسده فوق قطعة كبيرة من الحجر الكلسي.
"""

_CHAPTER_2 = """## الفصل الثاني — ثمن الكلمة

كانت العتبة الفاصلة بين ضوء القمر وظلام الكهف تبدو كخط مالح.
وضع حاتم قدمه الأولى داخل الكهف فشعر ببرودة مفاجئة.
"""

_BOOK_TWO_CHAPTERS = """# كهف الأسرار

الفصل الأول — صمت الرخام

طقطقة منتظمة كانت الصوت الوحيد الذي يكسر سكون الورشة.
حاتم كان يميل بجسده فوق قطعة كبيرة من الحجر الكلسي.

## الفصل الثاني — ثمن الكلمة

كانت العتبة الفاصلة بين ضوء القمر وظلام الكهف تبدو كخط مالح.
وضع حاتم قدمه الأولى داخل الكهف فشعر ببرودة مفاجئة.
"""


class TestSplitBook(unittest.TestCase):
    def test_markers_hash_and_bare(self):
        chapters = audiobook.split_book(_BOOK_TWO_CHAPTERS)
        self.assertEqual(len(chapters), 2)
        self.assertEqual(chapters[0]["number"], 1)
        self.assertEqual(chapters[0]["title"],
                         "الفصل الأول — صمت الرخام")
        self.assertEqual(chapters[1]["title"],
                         "الفصل الثاني — ثمن الكلمة")
        self.assertIn("طقطقة منتظمة", chapters[0]["text"])
        self.assertIn("العتبة الفاصلة", chapters[1]["text"])

    def test_headings_and_rules_stripped_from_body(self):
        chapters = audiobook.split_book(_BOOK_TWO_CHAPTERS)
        self.assertNotIn("كهف الأسرار", chapters[0]["text"])
        self.assertNotIn("#", chapters[0]["text"])

    def test_explicit_chapter_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            p1 = os.path.join(tmp, "chapter-01.md")
            p2 = os.path.join(tmp, "chapter-02.md")
            with open(p1, "w", encoding="utf-8") as fh:
                fh.write(_CHAPTER_1)
            with open(p2, "w", encoding="utf-8") as fh:
                fh.write(_CHAPTER_2)
            chapters = audiobook.split_book(chapter_files=[p1, p2])
        self.assertEqual(len(chapters), 2)
        self.assertEqual(chapters[0]["title"],
                         "الفصل الأول — صمت الرخام")
        self.assertEqual(chapters[1]["title"],
                         "الفصل الثاني — ثمن الكلمة")
        self.assertIn("طقطقة منتظمة", chapters[0]["text"])
        self.assertIn("العتبة الفاصلة", chapters[1]["text"])

    def test_chapter_file_without_marker_uses_filename(self):
        with tempfile.TemporaryDirectory() as tmp:
            p1 = os.path.join(tmp, "prologue.md")
            with open(p1, "w", encoding="utf-8") as fh:
                fh.write("نص بلا علامة فصل إطلاقًا.\n")
            chapters = audiobook.split_book(chapter_files=[p1])
        self.assertEqual(len(chapters), 1)
        self.assertEqual(chapters[0]["title"], "prologue")

    def test_no_markers_is_one_chapter(self):
        chapters = audiobook.split_book("نص طويل بلا علامات.\nسطر ثانٍ.\n")
        self.assertEqual(len(chapters), 1)
        self.assertEqual(chapters[0]["number"], 1)
        self.assertIn("نص طويل", chapters[0]["text"])

    def test_empty_chapters_skipped_and_renumbered(self):
        text = ("الفصل الأول — فارغ\n\n"
                "الفصل الثاني — فيه نص\n\nنص حقيقي هنا.\n")
        chapters = audiobook.split_book(text)
        self.assertEqual(len(chapters), 1)
        self.assertEqual(chapters[0]["number"], 1)
        self.assertIn("الثاني", chapters[0]["title"])

    def test_empty_book_raises(self):
        with self.assertRaises(audiobook.AudiobookError):
            audiobook.split_book("")
        with self.assertRaises(audiobook.AudiobookError):
            audiobook.split_book(chapter_files=[])
        with self.assertRaises(audiobook.AudiobookError):
            audiobook.split_book()

    def test_preface_before_first_marker(self):
        text = ("مقدمة الكتاب هنا.\n\n"
                "الفصل الأول — البداية\n\nنص الفصل.\n")
        chapters = audiobook.split_book(text)
        self.assertEqual(len(chapters), 2)
        self.assertEqual(chapters[0]["title"], "مقدمة")
        self.assertEqual(chapters[1]["number"], 2)

    def test_book_title_extraction(self):
        self.assertEqual(
            audiobook.extract_book_title(_BOOK_TWO_CHAPTERS),
            "كهف الأسرار")


class TestLevellingMath(unittest.TestCase):
    def test_compute_gain_db(self):
        self.assertEqual(audiobook.compute_gain_db(-23.5, -20.0), 3.5)
        self.assertEqual(audiobook.compute_gain_db(-17.0, -20.0), -3.0)
        self.assertEqual(audiobook.compute_gain_db(-20.0, -20.0), 0.0)

    def test_compute_gain_silent_raises(self):
        with self.assertRaises(audiobook.AudiobookError):
            audiobook.compute_gain_db(None, -20.0)

    def test_within_tolerance(self):
        self.assertTrue(audiobook.within_tolerance(-20.0, -20.0))
        self.assertTrue(audiobook.within_tolerance(-21.5, -20.0))
        self.assertTrue(audiobook.within_tolerance(-18.5, -20.0))
        self.assertFalse(audiobook.within_tolerance(-21.6, -20.0))
        self.assertFalse(audiobook.within_tolerance(-18.4, -20.0))
        self.assertFalse(audiobook.within_tolerance(None, -20.0))


@unittest.skipUnless(_FFMPEG_OK, "ffmpeg/ffprobe غير متوفر")
class TestBuildAudiobook(unittest.TestCase):
    def _run(self, out_dir, chapters, **kwargs):
        calls = []
        result = audiobook.build_audiobook(
            chapters, out_dir, synthesizer=_stub_synthesizer(calls),
            **kwargs)
        return calls, result

    def test_build_two_chapters_levelled(self):
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = os.path.join(tmp, "book")
            chapters = audiobook.split_book(_BOOK_TWO_CHAPTERS)
            calls, result = self._run(out_dir, chapters)
            self.assertTrue(result["ok"], result)
            self.assertEqual(len(calls), 2)
            # مدخل قائمة فصول (بلا مسار كتاب) بلا عنوان كتاب معروف.
            self.assertEqual(result["title"], "كتاب صوتي")
            self.assertEqual(result["voice"], "piper")
            for number in (1, 2):
                wav = os.path.join(out_dir, "chapter-%02d.wav" % number)
                self.assertTrue(os.path.isfile(wav), wav)
                self.assertGreater(os.path.getsize(wav), 44)
            manifest_path = os.path.join(out_dir, "manifest.json")
            self.assertTrue(os.path.isfile(manifest_path))
            with open(manifest_path, encoding="utf-8") as fh:
                manifest = json.load(fh)
            self.assertEqual(manifest["title"], "كتاب صوتي")
            self.assertEqual(manifest["voice"], "piper")
            self.assertEqual(manifest["target_rms_db"], -20.0)
            self.assertEqual(manifest["tolerance_db"], 1.5)
            self.assertEqual(len(manifest["chapters"]), 2)
            for entry in manifest["chapters"]:
                self.assertEqual(entry["status"], "done")
                self.assertIsNotNone(entry["duration_seconds"])
                self.assertGreater(entry["duration_seconds"], 0)
                self.assertIsNotNone(entry["rms_db_before"])
                self.assertIsNotNone(entry["rms_db_after"])
                self.assertTrue(
                    abs(entry["rms_db_after"] - (-20.0)) <= 1.5,
                    entry)

    def test_resume_skips_done_chapters(self):
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = os.path.join(tmp, "book")
            chapters = audiobook.split_book(_BOOK_TWO_CHAPTERS)
            calls1, result1 = self._run(out_dir, chapters)
            self.assertTrue(result1["ok"])
            self.assertEqual(len(calls1), 2)
            calls2, result2 = self._run(out_dir, chapters)
            self.assertTrue(result2["ok"])
            self.assertEqual(len(calls2), 0)
            self.assertTrue(all(e.get("skipped")
                                for e in result2["chapters"]))

    def test_resume_rebuilds_when_wav_deleted(self):
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = os.path.join(tmp, "book")
            chapters = audiobook.split_book(_BOOK_TWO_CHAPTERS)
            calls1, result1 = self._run(out_dir, chapters)
            self.assertTrue(result1["ok"])
            os.remove(os.path.join(out_dir, "chapter-02.wav"))
            calls2, result2 = self._run(out_dir, chapters)
            self.assertTrue(result2["ok"])
            self.assertEqual(len(calls2), 1)
            self.assertIn("الفصل الثاني", calls2[0])
            self.assertTrue(os.path.isfile(
                os.path.join(out_dir, "chapter-02.wav")))

    def test_failure_recorded_no_wav_no_delete_done(self):
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = os.path.join(tmp, "book")
            chapters = audiobook.split_book(_BOOK_TWO_CHAPTERS)
            calls = []
            result = audiobook.build_audiobook(
                chapters, out_dir,
                synthesizer=_stub_synthesizer(calls, fail_on={2}))
            self.assertFalse(result["ok"])
            self.assertEqual(result["failed"], [2])
            self.assertEqual(len(calls), 2)
            # الفصل الأول المكتمل باقٍ على القرص.
            self.assertTrue(os.path.isfile(
                os.path.join(out_dir, "chapter-01.wav")))
            # الفصل الفاشل: بلا WAV.
            self.assertFalse(os.path.isfile(
                os.path.join(out_dir, "chapter-02.wav")))
            state_path = os.path.join(out_dir, "state.json")
            with open(state_path, encoding="utf-8") as fh:
                state = json.load(fh)
            self.assertEqual(state["chapters"]["1"]["status"], "done")
            self.assertEqual(state["chapters"]["2"]["status"], "failed")
            self.assertIn("فشل تركيب تجريبي",
                          state["chapters"]["2"]["error"])
            with open(os.path.join(out_dir, "manifest.json"),
                      encoding="utf-8") as fh:
                manifest = json.load(fh)
            by_number = {e["number"]: e
                         for e in manifest["chapters"]}
            self.assertEqual(by_number[2]["status"], "failed")
            self.assertIsNone(by_number[2]["file"])

    def test_failed_chapter_retried_on_next_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = os.path.join(tmp, "book")
            chapters = audiobook.split_book(_BOOK_TWO_CHAPTERS)
            calls = []
            result = audiobook.build_audiobook(
                chapters, out_dir,
                synthesizer=_stub_synthesizer(calls, fail_on={2}))
            self.assertFalse(result["ok"])
            calls2 = []
            result2 = audiobook.build_audiobook(
                chapters, out_dir,
                synthesizer=_stub_synthesizer(calls2))
            self.assertTrue(result2["ok"])
            # الفصل الأول تُخطّى؛ الفصل الثاني أُعيد وحده.
            self.assertEqual(len(calls2), 1)
            self.assertIn("الفصل الثاني", calls2[0])

    def test_build_from_book_file_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            book_path = os.path.join(tmp, "book.md")
            with open(book_path, "w", encoding="utf-8") as fh:
                fh.write(_BOOK_TWO_CHAPTERS)
            out_dir = os.path.join(tmp, "out")
            calls, result = self._run(out_dir, book_path)
            self.assertTrue(result["ok"])
            self.assertEqual(len(calls), 2)
            self.assertEqual(result["title"], "كهف الأسرار")

    def test_unknown_voice_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(audiobook.AudiobookError):
                audiobook.build_audiobook(
                    [{"title": "الفصل الأول", "text": "نص."}],
                    os.path.join(tmp, "out"), voice="nope")

    def test_silent_synthesis_fails_closed(self):
        def _silent_synth(text, out_wav):
            _write_sine_wav(out_wav, seconds=1.0, amplitude=0.0)
            return {"output": out_wav, "duration": 1.0}

        with tempfile.TemporaryDirectory() as tmp:
            out_dir = os.path.join(tmp, "out")
            result = audiobook.build_audiobook(
                [{"title": "الفصل الأول", "text": "نص قصير."}],
                out_dir, synthesizer=_silent_synth)
            self.assertFalse(result["ok"])
            self.assertEqual(result["failed"], [1])
            self.assertFalse(os.path.isfile(
                os.path.join(out_dir, "chapter-01.wav")))


@unittest.skipUnless(_PIPER_OK and _FFMPEG_OK,
                     "Piper أو ffmpeg غير متوفر")
class TestBuildAudiobookRealPiper(unittest.TestCase):
    def test_one_short_chapter_with_real_piper(self):
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = os.path.join(tmp, "out")
            result = audiobook.build_audiobook(
                [{"title": "الفصل الأول",
                  "text": "طقطقة منتظمة كانت الصوت الوحيد."}],
                out_dir)
            self.assertTrue(result["ok"], result)
            wav = os.path.join(out_dir, "chapter-01.wav")
            self.assertTrue(os.path.isfile(wav))
            entry = result["chapters"][0]
            self.assertGreater(entry["duration_seconds"], 0)
            self.assertTrue(
                abs(entry["rms_db_after"] - (-20.0)) <= 1.5, entry)



class TestAudiobookPathContainment(unittest.TestCase):
    """انحدار مسارات 2026-12-19: مانيفست/روابط لا تهرب من
    out_dir، وكتابة JSON بلا اسم مؤقت متوقع."""

    def test_resume_rejects_traversal_and_symlink_escape(self):
        with tempfile.TemporaryDirectory() as td:
            out_dir = os.path.join(td, "book")
            os.makedirs(out_dir)
            outside = os.path.join(td, "outside.wav")
            with open(outside, "wb") as fh:
                fh.write(b"RIFF" + b"\x00" * 100)
            state = {"status": "done"}
            for name in ("../outside.wav", "/etc/passwd"):
                entry = {"status": "done", "file": name,
                         "duration_seconds": 1.0}
                self.assertFalse(audiobook._is_resumable(
                    state, entry, out_dir), name)
            os.symlink(outside,
                       os.path.join(out_dir, "chapter-01.wav"))
            entry = {"status": "done", "file": "chapter-01.wav",
                     "duration_seconds": 1.0}
            self.assertFalse(audiobook._is_resumable(
                state, entry, out_dir))

    def test_atomic_json_ignores_planted_tmp_symlink(self):
        with tempfile.TemporaryDirectory() as td:
            target = os.path.join(td, "victim.txt")
            with open(target, "w", encoding="utf-8") as fh:
                fh.write("original")
            path = os.path.join(td, "manifest.json")
            os.symlink(target, path + ".tmp")
            audiobook._atomic_write_json(path, {"ok": True})
            with open(target, encoding="utf-8") as fh:
                self.assertEqual(fh.read(), "original")
            with open(path, encoding="utf-8") as fh:
                self.assertEqual(json.load(fh), {"ok": True})

    def test_symlinked_manifest_outside_out_dir_refused(self):
        with tempfile.TemporaryDirectory() as td:
            out_dir = os.path.join(td, "book")
            os.makedirs(out_dir)
            outside = os.path.join(td, "outside.json")
            with open(outside, "w", encoding="utf-8") as fh:
                fh.write("original")
            os.symlink(outside, os.path.join(out_dir,
                                             "manifest.json"))
            with self.assertRaises(audiobook.AudiobookError):
                audiobook.build_audiobook(
                    [{"title": "الفصل الأول", "text": "نص."}],
                    out_dir,
                    synthesizer=lambda text, out: {"duration": 1.0})
            with open(outside, encoding="utf-8") as fh:
                self.assertEqual(fh.read(), "original")

    def test_negative_chapter_number_rejected(self):
        with self.assertRaises(audiobook.AudiobookError):
            audiobook._normalize_chapters(
                [{"number": -1, "title": "ف", "text": "نص."}])


if __name__ == "__main__":
    unittest.main()
