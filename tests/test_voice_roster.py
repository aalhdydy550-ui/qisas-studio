#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات قائمة الأصوات (lib.voice_roster) — بلا شبكة وبلا توليف.

تعمل بـ:
  env -u PYTHONNOUSERSITE STUDIO_ENV_RESTORED=1 \
      python3 -m unittest tests.test_voice_roster -v
"""
import os
import sys
import tempfile
import unittest
import wave

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import voice_roster
from lib.voice_roster import RosterError

STUDIO_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXAMPLE_PATH = os.path.join(STUDIO_DIR, "config",
                            "voice-roster.example.yaml")

VALID_YAML = """\
voices:
  - id: narrator
    name: "الراوي"
    provider: piper
    model: ar_JO-kareem-medium
    scope: narrator
  - id: hatem
    name: "حاتم"
    provider: piper
    model: ar_JO-kareem-medium
    scope: حاتم
  - id: amina
    name: "آمنة"
    provider: gtts
    reference_clip: amina-ref.wav
    scope: آمنة
"""

DIALOGUE = [
    "في قرية عين الزيتون عاش نحّات شاب اسمه حاتم.",
    "قال حاتم: من دخل الكهف؟",
    "قالت آمنة: أنا دخلته ليلة أمس.",
    "— وماذا وجدتِ هناك؟",
    "— وجدت سرًا لا يُقال.",
    "سكت الجميع لحظة.",
]


def _write_wav(path, seconds, rate=22050):
    """ملف WAV صامت بالمدة المطلوبة (اختبار حدود 15–30ث)."""
    frames = int(seconds * rate)
    with wave.open(path, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(rate)
        wav.writeframes(b"\x00\x00" * frames)


class TestLoadRoster(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="roster-")
        self.addCleanup(lambda: __import__("shutil").rmtree(
            self.tmp, ignore_errors=True))

    def _write(self, name, text):
        path = os.path.join(self.tmp, name)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
        return path

    def test_example_file_loads(self):
        roster = voice_roster.load_roster(EXAMPLE_PATH)
        self.assertEqual(len(roster["voices"]), 1)
        narrator = voice_roster.narrator_voice(roster)
        self.assertEqual(narrator["id"], "narrator")
        self.assertEqual(narrator["provider"], "piper")
        self.assertEqual(narrator["model"], "ar_JO-kareem-medium")
        self.assertEqual(voice_roster.validate_roster(roster), [])

    def test_valid_roster_loads(self):
        _write_wav(os.path.join(self.tmp, "amina-ref.wav"), 20)
        roster = voice_roster.load_roster(
            self._write("roster.yaml", VALID_YAML))
        self.assertEqual([v["id"] for v in roster["voices"]],
                         ["narrator", "hatem", "amina"])
        amina = voice_roster.voice_by_scope(roster, "آمنة")
        self.assertEqual(amina["provider"], "gtts")
        self.assertTrue(amina["reference_clip"].endswith(
            "amina-ref.wav"))
        self.assertEqual(voice_roster.validate_roster(roster), [])

    def test_missing_file(self):
        with self.assertRaises(RosterError) as ctx:
            voice_roster.load_roster(
                os.path.join(self.tmp, "nope.yaml"))
        self.assertIn("غير موجود", str(ctx.exception))

    def test_bad_yaml(self):
        path = self._write("bad.yaml", "voices: [unclosed\n  - :\n")
        with self.assertRaises(RosterError) as ctx:
            voice_roster.load_roster(path)
        self.assertIn("YAML", str(ctx.exception))

    def test_empty_file(self):
        path = self._write("empty.yaml", "")
        with self.assertRaises(RosterError):
            voice_roster.load_roster(path)

    def test_not_a_dict(self):
        path = self._write("list.yaml", "- a\n- b\n")
        with self.assertRaises(RosterError):
            voice_roster.load_roster(path)

    def test_no_voices(self):
        path = self._write("novoices.yaml", "other: 1\n")
        with self.assertRaises(RosterError):
            voice_roster.load_roster(path)

    def test_duplicate_id(self):
        text = VALID_YAML.replace("  - id: hatem",
                                  "  - id: narrator", 1)
        _write_wav(os.path.join(self.tmp, "amina-ref.wav"), 20)
        path = self._write("dup.yaml", text)
        with self.assertRaises(RosterError) as ctx:
            voice_roster.load_roster(path)
        self.assertIn("مكرر", str(ctx.exception))

    def test_unknown_provider(self):
        text = VALID_YAML.replace("provider: gtts",
                                  "provider: mimvox")
        _write_wav(os.path.join(self.tmp, "amina-ref.wav"), 20)
        path = self._write("provider.yaml", text)
        with self.assertRaises(RosterError) as ctx:
            voice_roster.load_roster(path)
        self.assertIn("غير معروف", str(ctx.exception))

    def test_reference_clip_missing(self):
        path = self._write("clip-missing.yaml", VALID_YAML)
        with self.assertRaises(RosterError) as ctx:
            voice_roster.load_roster(path)
        self.assertIn("غير موجود", str(ctx.exception))

    def test_reference_clip_too_short(self):
        _write_wav(os.path.join(self.tmp, "amina-ref.wav"), 14)
        path = self._write("clip-short.yaml", VALID_YAML)
        with self.assertRaises(RosterError) as ctx:
            voice_roster.load_roster(path)
        self.assertIn("قصير", str(ctx.exception))

    def test_reference_clip_too_long(self):
        _write_wav(os.path.join(self.tmp, "amina-ref.wav"), 31)
        path = self._write("clip-long.yaml", VALID_YAML)
        with self.assertRaises(RosterError) as ctx:
            voice_roster.load_roster(path)
        self.assertIn("طويل", str(ctx.exception))

    def test_reference_clip_bounds_ok(self):
        for seconds in (15, 30):
            _write_wav(os.path.join(self.tmp, "amina-ref.wav"),
                       seconds)
            roster = voice_roster.load_roster(
                self._write("clip-ok.yaml", VALID_YAML))
            self.assertEqual(len(roster["voices"]), 3)

    def test_reference_clip_not_wav(self):
        bad = os.path.join(self.tmp, "amina-ref.wav")
        with open(bad, "w", encoding="utf-8") as fh:
            fh.write("not a wav")
        path = self._write("clip-bad.yaml", VALID_YAML)
        with self.assertRaises(RosterError) as ctx:
            voice_roster.load_roster(path)
        self.assertIn("WAV", str(ctx.exception))

    def test_no_narrator(self):
        text = VALID_YAML.replace("    scope: narrator\n",
                                  "    scope: الراوي\n")
        _write_wav(os.path.join(self.tmp, "amina-ref.wav"), 20)
        path = self._write("nonarr.yaml", text)
        with self.assertRaises(RosterError) as ctx:
            voice_roster.load_roster(path)
        self.assertIn("راو", str(ctx.exception))

    def test_narrator_must_be_piper(self):
        text = VALID_YAML.replace("    provider: piper\n"
                                  "    model: ar_JO-kareem-medium\n"
                                  "    scope: narrator",
                                  "    provider: gtts\n"
                                  "    scope: narrator")
        _write_wav(os.path.join(self.tmp, "amina-ref.wav"), 20)
        path = self._write("narr-gtts.yaml", text)
        with self.assertRaises(RosterError) as ctx:
            voice_roster.load_roster(path)
        self.assertIn("piper", str(ctx.exception))

    def test_two_narrators(self):
        text = VALID_YAML.replace("    scope: حاتم",
                                  "    scope: narrator")
        _write_wav(os.path.join(self.tmp, "amina-ref.wav"), 20)
        path = self._write("twonarr.yaml", text)
        with self.assertRaises(RosterError) as ctx:
            voice_roster.load_roster(path)
        self.assertIn("واحد فقط", str(ctx.exception))

    def test_duplicate_character_scope(self):
        text = VALID_YAML.replace("    scope: آمنة",
                                  "    scope: حاتم")
        _write_wav(os.path.join(self.tmp, "amina-ref.wav"), 20)
        path = self._write("dupchar.yaml", text)
        with self.assertRaises(RosterError) as ctx:
            voice_roster.load_roster(path)
        self.assertIn("حاتم", str(ctx.exception))

    def test_supertonic_model_must_be_m1(self):
        text = VALID_YAML.replace(
            "    provider: gtts\n    reference_clip: amina-ref.wav",
            "    provider: supertonic-M1\n    model: M2")
        path = self._write("m2.yaml", text)
        with self.assertRaises(RosterError):
            voice_roster.load_roster(path)


class TestClassifySpeakers(unittest.TestCase):
    def test_dialogue_sample(self):
        got = voice_roster.classify_speakers(DIALOGUE)
        self.assertEqual(
            [g["speaker"] for g in got],
            [None, "حاتم", "آمنة", "حاتم", "آمنة", None])
        self.assertEqual([g["line"] for g in got], DIALOGUE)

    def test_name_colon_form(self):
        got = voice_roster.classify_speakers(
            ["حاتم: سأعود غدًا.", "آمنة: وأنا معك."])
        self.assertEqual([g["speaker"] for g in got],
                         ["حاتم", "آمنة"])

    def test_bare_say_keeps_last_speaker(self):
        got = voice_roster.classify_speakers(
            ["قال حاتم: انتظر.", "قال: بل تعال أنت."])
        self.assertEqual([g["speaker"] for g in got],
                         ["حاتم", "حاتم"])

    def test_dash_without_speaker_is_narrator(self):
        got = voice_roster.classify_speakers(["— من هناك؟"])
        self.assertEqual(got[0]["speaker"], None)

    def test_narration_opener_not_a_speaker(self):
        got = voice_roster.classify_speakers(
            ["في الصباح: خرج حاتم إلى الكهف."])
        self.assertEqual(got[0]["speaker"], None)

    def test_empty_lines_are_narration(self):
        got = voice_roster.classify_speakers(["", "   "])
        self.assertEqual([g["speaker"] for g in got], [None, None])


class TestAssignVoices(unittest.TestCase):
    def _roster(self):
        return {"voices": [
            {"id": "narrator", "name": "الراوي", "provider": "piper",
             "model": "ar_JO-kareem-medium", "reference_clip": None,
             "scope": "narrator", "notes": ""},
            {"id": "hatem", "name": "حاتم", "provider": "piper",
             "model": "ar_JO-kareem-medium", "reference_clip": None,
             "scope": "حاتم", "notes": ""},
            {"id": "amina", "name": "آمنة", "provider": "gtts",
             "model": None, "reference_clip": None,
             "scope": "آمنة", "notes": ""},
        ]}

    def test_assignment_mapping(self):
        assignments, warnings = voice_roster.assign_voices(
            DIALOGUE, self._roster())
        self.assertEqual(
            [a["voice_id"] for a in assignments],
            ["narrator", "hatem", "amina", "hatem", "amina",
             "narrator"])
        self.assertEqual(warnings, [])

    def test_unknown_speaker_falls_back_with_warning(self):
        lines = ["قال سفيان: أنا حيّ.",
                 "قال حاتم: سفيان؟"]
        assignments, warnings = voice_roster.assign_voices(
            lines, self._roster())
        self.assertEqual(assignments[0]["voice_id"], "narrator")
        self.assertEqual(assignments[0]["speaker"], "سفيان")
        self.assertEqual(assignments[1]["voice_id"], "hatem")
        self.assertEqual(len(warnings), 1)
        self.assertIn("سفيان", warnings[0])
        self.assertIn("الراوي", warnings[0])

    def test_unknown_speaker_warned_once(self):
        lines = ["قال سفيان: أ.", "قال سفيان: ب."]
        _, warnings = voice_roster.assign_voices(lines, self._roster())
        self.assertEqual(len(warnings), 1)

    def test_no_narrator_raises(self):
        roster = {"voices": [
            {"id": "hatem", "name": "حاتم", "provider": "piper",
             "model": None, "reference_clip": None,
             "scope": "حاتم", "notes": ""}]}
        with self.assertRaises(RosterError):
            voice_roster.assign_voices(["نص."], roster)


if __name__ == "__main__":
    unittest.main()
