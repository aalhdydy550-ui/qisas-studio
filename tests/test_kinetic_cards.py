#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات البطاقات الحركية (lib.kinetic_cards) — جولة «video as code».

تغطي: تقسيم الكلمات، قراءة مقطع العبرة من توقيتات مقاسة،
توزيع زمن الكلمات (تغطية كاملة، رتابة، تناسب مع الطول، حدود
الإطارات)، مواصفة البطاقة (الأسطر تطابق الكلمات، لا نص أعلى
الشاشة)، HTML المكتفي (بلا رابط خارجي، 8 spans بأزمنة)،
ومشروع MLT (بنية XML، عدد الحالات، رفض المدخلات الفاسدة).

تعمل بـ `python3 -m unittest tests.test_kinetic_cards -v` من
~/workspace/studio/. بلا شبكة وبلا ريندر Chromium — توليد
صور PIL التراكمية فقط في مجلد مؤقت.
"""
import json
import os
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import kinetic_cards
from lib.kinetic_cards import KineticCardError

STUDIO_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORKSPACE_DIR = os.path.dirname(STUDIO_DIR)
REAL_TIMING = os.path.join(
    WORKSPACE_DIR, "videos", "2026-12-07-turath-ep01-alajala",
    "timing.json")


def _write_timing(entries, tmpdir, name="timing.json"):
    path = os.path.join(tmpdir, name)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(entries, f, ensure_ascii=False)
    return path


def _good_entries():
    return [{"key": "s11",
             "text": "العبرة: من لم يتثبّت في أمره... لم يزل نادمًا.",
             "start": 54.19, "end": 57.487}]


def _png_size(path):
    with open(path, "rb") as f:
        header = f.read(33)
    assert header[:8] == b"\x89PNG\r\n\x1a\n", "ليس PNG: %s" % path
    return (int.from_bytes(header[16:20], "big"),
            int.from_bytes(header[20:24], "big"))


class TestSplitWords(unittest.TestCase):
    def test_moral_splits_to_eight_words(self):
        self.assertEqual(
            kinetic_cards.split_words(kinetic_cards.MORAL_TEXT),
            ["من", "لم", "يتثبّت", "في", "أمره", "لم", "يزل", "نادمًا."])

    def test_extra_whitespace_ignored(self):
        self.assertEqual(kinetic_cards.split_words("  من   لم  "),
                         ["من", "لم"])

    def test_empty_rejected(self):
        for bad in ("", "   ", "\n\t"):
            with self.assertRaises(KineticCardError, msg=repr(bad)):
                kinetic_cards.split_words(bad)

    def test_non_string_rejected(self):
        for bad in (None, 42, ["من", "لم"], b"abc"):
            with self.assertRaises(KineticCardError, msg=repr(bad)):
                kinetic_cards.split_words(bad)


class TestLoadMoralSegment(unittest.TestCase):
    # الاختبار الوحيد الذي يقرأ ملف التوقيتات الحقيقي للمضيف؛
    # يُتخطى على CI حيث الملف غائب (نمط test_round9_wiring.py).
    @unittest.skipUnless(os.path.isfile(REAL_TIMING),
                         "ملف توقيتات التراث غائب — بيئة CI")
    def test_real_timing_s11(self):
        seg = kinetic_cards.load_moral_segment(REAL_TIMING, key="s11")
        self.assertEqual(seg["key"], "s11")
        self.assertAlmostEqual(seg["start"], 54.19)
        self.assertAlmostEqual(seg["end"], 57.487)
        self.assertAlmostEqual(seg["duration"], 3.297)

    def test_missing_file_rejected(self):
        with self.assertRaises(KineticCardError):
            kinetic_cards.load_moral_segment("/nonexistent/timing.json")

    def test_bad_json_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "bad.json")
            with open(path, "w", encoding="utf-8") as f:
                f.write("{not json")
            with self.assertRaises(KineticCardError):
                kinetic_cards.load_moral_segment(path)

    def test_missing_key_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = _write_timing(_good_entries(), tmp)
            with self.assertRaises(KineticCardError):
                kinetic_cards.load_moral_segment(path, key="s99")

    def test_end_not_after_start_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            for start, end in ((5.0, 5.0), (6.0, 5.0), (-1.0, 2.0)):
                path = _write_timing(
                    [{"key": "s11", "text": "نص", "start": start,
                      "end": end}], tmp)
                with self.assertRaises(KineticCardError,
                                       msg="%s/%s" % (start, end)):
                    kinetic_cards.load_moral_segment(path, key="s11")

    def test_non_numeric_times_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = _write_timing(
                [{"key": "s11", "text": "نص", "start": "x", "end": 2.0}],
                tmp)
            with self.assertRaises(KineticCardError):
                kinetic_cards.load_moral_segment(path, key="s11")

    def test_empty_text_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = _write_timing(
                [{"key": "s11", "text": "   ", "start": 0.0, "end": 1.0}],
                tmp)
            with self.assertRaises(KineticCardError):
                kinetic_cards.load_moral_segment(path, key="s11")


class TestMapWordTimings(unittest.TestCase):
    def setUp(self):
        # المقطع s11 في الوحدة مطابق لقيم الملف الحقيقي
        # (54.19–57.487) — المنطق يُختبر بوحدة مكتفية لا بملف مضيف.
        self._td = tempfile.TemporaryDirectory()
        self.addCleanup(self._td.cleanup)
        path = _write_timing(_good_entries(), self._td.name)
        self.segment = kinetic_cards.load_moral_segment(path)
        self.timing = kinetic_cards.map_word_timings(self.segment)

    def test_eight_words_in_order(self):
        self.assertEqual(
            [w["word"] for w in self.timing["words"]],
            ["من", "لم", "يتثبّت", "في", "أمره", "لم", "يزل", "نادمًا."])

    def test_full_coverage_no_gaps(self):
        words = self.timing["words"]
        self.assertAlmostEqual(words[0]["start"], 0.0)
        self.assertAlmostEqual(words[-1]["end"],
                               self.timing["duration"])
        for a, b in zip(words, words[1:]):
            self.assertAlmostEqual(a["end"], b["start"])

    def test_duration_matches_segment(self):
        self.assertAlmostEqual(self.timing["duration"], 3.297)

    def test_longer_word_gets_more_time(self):
        by_word = {w["word"]: w for w in self.timing["words"]}
        long_dur = by_word["يتثبّت"]["end"] - by_word["يتثبّت"]["start"]
        short_dur = by_word["من"]["end"] - by_word["من"]["start"]
        self.assertGreater(long_dur, short_dur)
        self.assertAlmostEqual(long_dur / short_dur, 3.0)

    def test_total_frames_and_lead(self):
        # 0.4 مقدمة + 3.297 مدة + 0.7 تثبيت = 4.397 ث × 30 = 132 إطارًا.
        self.assertEqual(self.timing["total_frames"], 132)
        self.assertAlmostEqual(self.timing["total_seconds"], 4.397)
        self.assertEqual(self.timing["frame_starts"][0], 12)

    def test_frame_starts_strictly_increasing(self):
        starts = self.timing["frame_starts"]
        self.assertEqual(len(starts), 8)
        for a, b in zip(starts, starts[1:]):
            self.assertGreater(b, a)
        self.assertLess(starts[-1], self.timing["total_frames"])

    def test_invalid_fps_rejected(self):
        for bad_fps in (0, -1, 121, 30.0, "30", True, None):
            with self.assertRaises(KineticCardError, msg=repr(bad_fps)):
                kinetic_cards.map_word_timings(self.segment, fps=bad_fps)

    def test_negative_hold_or_lead_rejected(self):
        with self.assertRaises(KineticCardError):
            kinetic_cards.map_word_timings(self.segment, hold_seconds=-0.1)
        with self.assertRaises(KineticCardError):
            kinetic_cards.map_word_timings(self.segment, lead_seconds=-0.1)

    def test_bad_segment_rejected(self):
        for bad in (None, {}, {"duration": 0}, {"duration": -1},
                    {"duration": "x"}, {"duration": float("inf")}):
            with self.assertRaises(KineticCardError, msg=repr(bad)):
                kinetic_cards.map_word_timings(bad)

    def test_state_frame_counts(self):
        counts = kinetic_cards.state_frame_counts(self.timing)
        self.assertEqual(len(counts), 9)  # 0..8 كلمات ظاهرة
        self.assertEqual(sum(counts), 132)
        self.assertEqual(counts[0], 12)  # المقدمة الفارغة
        self.assertTrue(all(c >= 1 for c in counts))


class TestCardSpec(unittest.TestCase):
    def test_default_spec_ok(self):
        spec = kinetic_cards.build_card_spec()
        self.assertEqual(spec["width"], 720)
        self.assertEqual(spec["height"], 1280)
        self.assertEqual(spec["title"], "عبرة")
        self.assertEqual(spec["footer"], "قصص وعبر")

    def test_no_text_above_y400(self):
        spec = kinetic_cards.build_card_spec()
        for key in ("title_y", "divider_y", "words_top_y", "footer_y"):
            self.assertGreaterEqual(spec[key], 400, key)

    def test_lines_must_match_words_exactly(self):
        with self.assertRaises(KineticCardError):
            kinetic_cards.build_card_spec(
                lines=[["من", "لم"], ["يزل", "نادمًا."]])  # كلمات ساقطة
        with self.assertRaises(KineticCardError):
            kinetic_cards.build_card_spec(
                lines=[["من", "لم", "يتثبّت", "في", "أمره", "لم", "يزل",
                        "نادمًا.", "نادمًا."]])  # كلمة مكررة

    def test_empty_title_or_footer_rejected(self):
        with self.assertRaises(KineticCardError):
            kinetic_cards.build_card_spec(title="  ")
        with self.assertRaises(KineticCardError):
            kinetic_cards.build_card_spec(footer="")
        with self.assertRaises(KineticCardError):
            kinetic_cards.build_card_spec(lines=[])


class TestHtmlCard(unittest.TestCase):
    def setUp(self):
        # وحدة s11 مكتفية (قيمها مطابقة للملف الحقيقي).
        self._td = tempfile.TemporaryDirectory()
        self.addCleanup(self._td.cleanup)
        path = _write_timing(_good_entries(), self._td.name)
        segment = kinetic_cards.load_moral_segment(path)
        self.timing = kinetic_cards.map_word_timings(segment)
        self.spec = kinetic_cards.build_card_spec()
        self.doc = kinetic_cards.build_html_card(self.spec, self.timing)

    def test_all_words_present_as_spans(self):
        self.assertEqual(self.doc.count('class="w"'), 8)
        for word in ("من", "لم", "يتثبّت", "في", "أمره", "يزل", "نادمًا."):
            self.assertIn(word, self.doc)

    def test_no_external_resource(self):
        for banned in ("http://", "https://", "<link", "<script src",
                       "cdn", "@import", "url("):
            self.assertNotIn(banned, self.doc, banned)

    def test_deterministic_time_source(self):
        self.assertIn("URLSearchParams", self.doc)
        self.assertIn('get("t")', self.doc)
        self.assertNotIn("requestAnimationFrame", self.doc)
        self.assertNotIn("setTimeout", self.doc)
        self.assertNotIn("setInterval", self.doc)
        again = kinetic_cards.build_html_card(self.spec, self.timing)
        self.assertEqual(self.doc, again)

    def test_word_start_attributes_match_timing(self):
        for entry in self.timing["words"]:
            abs_start = (self.timing["lead_seconds"] + entry["start"])
            self.assertIn('data-start="%.3f"' % abs_start, self.doc)

    def test_title_footer_and_rtl(self):
        self.assertIn("عبرة", self.doc)
        self.assertIn("قصص وعبر", self.doc)
        self.assertIn('dir="rtl"', self.doc)
        self.assertIn('lang="ar"', self.doc)

    def test_spec_timing_mismatch_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = _write_timing(_good_entries(), tmp)
            other = kinetic_cards.map_word_timings(
                kinetic_cards.load_moral_segment(path),
                moral_text="كلمة واحدة فقط")
        with self.assertRaises(KineticCardError):
            kinetic_cards.build_html_card(self.spec, other)


class TestMltXml(unittest.TestCase):
    def _images(self, tmpdir, count=3):
        from PIL import Image
        paths = []
        for i in range(count):
            path = os.path.join(tmpdir, "state_%02d.png" % i)
            Image.new("RGB", (720, 1280), (20, 14, 4)).save(path)
            paths.append(path)
        return paths

    def test_xml_structure(self):
        with tempfile.TemporaryDirectory() as tmp:
            images = self._images(tmp, 3)
            out = os.path.join(tmp, "card.mlt")
            kinetic_cards.build_mlt_xml(images, [12, 20, 100], out)
            tree = ET.parse(out)
            root = tree.getroot()
            self.assertEqual(root.tag, "mlt")
            profile = root.find("profile")
            self.assertEqual(profile.get("width"), "720")
            self.assertEqual(profile.get("height"), "1280")
            self.assertEqual(profile.get("frame_rate_num"), "30")
            producers = root.findall("producer")
            self.assertEqual(len(producers), 3)
            self.assertTrue(all(
                p.find("./property[@name='mlt_service']").text == "qimage"
                for p in producers))
            playlist = root.find("playlist")
            self.assertEqual(len(playlist.findall("entry")), 3)
            tractor = root.find("tractor")
            self.assertEqual(tractor.get("id"), "timeline")
            self.assertEqual(len(tractor.findall("track")), 1)

    def test_counts_mismatch_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            images = self._images(tmp, 2)
            with self.assertRaises(KineticCardError):
                kinetic_cards.build_mlt_xml(images, [10], os.path.join(tmp, "x.mlt"))

    def test_bad_counts_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            images = self._images(tmp, 2)
            for bad in ([0, 10], [10, -1], [10, "x"]):
                with self.assertRaises(KineticCardError, msg=repr(bad)):
                    kinetic_cards.build_mlt_xml(
                        images, bad, os.path.join(tmp, "x.mlt"))

    def test_missing_image_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(KineticCardError):
                kinetic_cards.build_mlt_xml(
                    [os.path.join(tmp, "nope.png")], [10],
                    os.path.join(tmp, "x.mlt"))


class TestCumulativeImages(unittest.TestCase):
    def test_nine_states_all_720x1280(self):
        # وحدة s11 مكتفية (قيمها مطابقة للملف الحقيقي).
        with tempfile.TemporaryDirectory() as tmp:
            timing_path = _write_timing(_good_entries(), tmp)
            segment = kinetic_cards.load_moral_segment(timing_path)
            timing = kinetic_cards.map_word_timings(segment)
            spec = kinetic_cards.build_card_spec()
        with tempfile.TemporaryDirectory() as tmp:
            paths = kinetic_cards.render_cumulative_images(spec, timing, tmp)
            self.assertEqual(len(paths), 9)
            for path in paths:
                self.assertEqual(_png_size(path), (720, 1280))
            sizes = [os.path.getsize(p) for p in paths]
            # الحالة الفارغة أصغر من الحالة الكاملة (نص أكثر).
            self.assertLess(sizes[0], sizes[-1])
            with open(paths[0], "rb") as f:
                blank = f.read()
            with open(paths[-1], "rb") as f:
                full = f.read()
            self.assertNotEqual(blank, full)


class TestRenderEntryValidation(unittest.TestCase):
    def test_unknown_backend_rejected(self):
        with self.assertRaises(KineticCardError):
            kinetic_cards.render_kinetic_card(REAL_TIMING, "/tmp/x.mp4",
                                              backend="remotion")

    def test_missing_timing_rejected(self):
        with self.assertRaises(KineticCardError):
            kinetic_cards.render_kinetic_card("/tmp/nope.json", "/tmp/x.mp4",
                                              backend="mlt")

    def test_empty_output_rejected(self):
        with self.assertRaises(KineticCardError):
            kinetic_cards.render_kinetic_card(REAL_TIMING, "",
                                              backend="mlt")


if __name__ == "__main__":
    unittest.main()
