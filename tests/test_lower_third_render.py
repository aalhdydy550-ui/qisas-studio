# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات حرق الأسماء السفلية فعليًا في تايم لاين MLT
(2026-12-17): أسفل الصورة فوق صندوق العبارات، لا قبل
الثانية 2، وزمن بقاء مقاس لطول النص. بلا ريندر — بناء XML
نقي؛ والتحقق الحي بإطار فيديو في تقرير الجولة."""
import os
import sys
import unittest
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))

from lib import mlt_stage

VIDEO = {"width": 720, "height": 1280, "fps": 30}


def _manifest(phrases=None, **extra):
    man = {"project": "test-lower-third",
           "sequence": ["scene1.jpg", "scene2.jpg"],
           "image_clip_seconds": 5,
           "narration_duration": 12.0,
           "phrases": phrases or [
               {"text": "عبارة أولى", "start": 0.0, "end": 4.0},
               {"text": "عبارة ثانية", "start": 5.0, "end": 9.0}]}
    man.update(extra)
    return man


def _third_filters(xml_text):
    root = ET.fromstring(xml_text)
    return [f for f in root.findall("tractor/filter")
            if (f.get("id") or "").startswith("filter-lower-third")]


def _prop(filt, name):
    return filt.find("property[@name='%s']" % name).text


class TestLowerThirdRender(unittest.TestCase):
    def test_explicit_name_burned_bottom_after_two_seconds(self):
        xml_text = mlt_stage.build_mlt(
            _manifest(), "هوك", "/tmp/assets", dict(VIDEO),
            lower_thirds=[{"name": "يوسف", "role": "البائع",
                           "first_seen_s": 0.5}])
        filters = _third_filters(xml_text)
        self.assertEqual(len(filters), 1)
        filt = filters[0]
        self.assertEqual(_prop(filt, "argument"), "يوسف — البائع")
        # لا قبل الثانية 2 رغم الظهور عند 0.5.
        self.assertEqual(_prop(filt, "in"), "00:00:02.000")
        dwell = mlt_stage.lower_third_dwell("يوسف — البائع")
        self.assertEqual(
            _prop(filt, "out"),
            mlt_stage.format_timecode(2.0 + dwell - 1.0 / 30))
        x, y, w, h = (int(v) for v in
                      _prop(filt, "geometry").split())
        # أسفل الصورة فوق صندوق العبارات (942، اعتماد 2026-12-18)
        # بلا تداخل، وفي النصف السفلي، ومتمركز أفقيًا.
        self.assertEqual((y, h), (1280 - 448, 90))
        self.assertLess(y + h, 1280 - 338)
        self.assertGreater(y, 1280 // 2)
        self.assertAlmostEqual(x + w / 2, 360, delta=1)
        self.assertEqual(_prop(filt, "size"),
                         str(mlt_stage.LOWER_THIRD_FONTSIZE))

    def test_dwell_measured_by_text_length_with_cap(self):
        short = mlt_stage.lower_third_dwell("عمر")
        longer = mlt_stage.lower_third_dwell("عبد الرحمن الطويل")
        self.assertLess(short, longer)
        self.assertEqual(mlt_stage.lower_third_dwell("ا" * 100), 4.0)
        resolved, warnings = mlt_stage.resolve_lower_thirds(
            {}, [{"name": "عمر", "first_seen_s": 3.0}], total=12.0)
        self.assertEqual(warnings, [])
        self.assertEqual(resolved[0]["start"], 3.0)
        self.assertEqual(resolved[0]["dwell"], short)

    def test_extracted_from_timed_phrases_when_not_explicit(self):
        man = _manifest(phrases=[
            {"text": "كان اسمه يوسف يعمل بائعًا",
             "start": 3.25, "end": 6.0},
            {"text": "ثم قابل اسمها مريم في السوق",
             "start": 7.0, "end": 10.0}])
        filters = _third_filters(mlt_stage.build_mlt(
            man, "هوك", "/tmp/assets", dict(VIDEO)))
        self.assertEqual([_prop(f, "argument") for f in filters],
                         ["يوسف", "مريم"])
        self.assertEqual(_prop(filters[0], "in"), "00:00:03.250")
        self.assertEqual(_prop(filters[1], "in"), "00:00:07.000")

    def test_manifest_characters_and_explicit_empty_disables(self):
        man = _manifest(characters=[{"name": "سارة",
                                     "first_seen_s": 1.0}])
        filters = _third_filters(mlt_stage.build_mlt(
            man, "هوك", "/tmp/assets", dict(VIDEO)))
        self.assertEqual(len(filters), 1)
        self.assertEqual(_prop(filters[0], "in"), "00:00:02.000")
        # قائمة فارغة صريحة توقف الاستخراج أيضًا.
        man2 = _manifest(phrases=[
            {"text": "كان اسمه يوسف", "start": 3.0, "end": 6.0}])
        self.assertEqual(_third_filters(mlt_stage.build_mlt(
            man2, "هوك", "/tmp/assets", dict(VIDEO),
            lower_thirds=[])), [])

    def test_no_name_no_filter_and_out_of_range_skipped(self):
        self.assertEqual(_third_filters(mlt_stage.build_mlt(
            _manifest(), "هوك", "/tmp/assets", dict(VIDEO))), [])
        resolved, warnings = mlt_stage.resolve_lower_thirds(
            {}, [{"name": "متأخر", "first_seen_s": 20.0}],
            total=12.0)
        self.assertEqual(resolved, [])
        self.assertEqual(len(warnings), 1)
        self.assertIn("متأخر", warnings[0])


if __name__ == "__main__":
    unittest.main()
