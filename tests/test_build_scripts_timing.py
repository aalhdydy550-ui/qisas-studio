#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبار ثابت: سكربتات البناء الستة تستخدم توقيت الكلمات المقاس.

السكربتات الستة في ~/workspace/videos/ (خارج المستودع) كانت تعرّف
دالة word_timings محلية بتقدير تناسبي (انحراف مقاس 3.15ث مقابل
0.043ث للتوقيت المقاس، جولة 29 نوفمبر 2026)؛ وأُعيد ربطها إلى
lib.caption_timing.measured_word_timings على نمط السكربتين
الشقيقين build-husn-zann.py وbuild-adas.py (عيب خفي H5).

الاختبار ثابت: يقرأ ملفات السكربتات كنص ولا ينفّذها أبدًا.
تُتخطى الاختبارات في checkout نظيف بلا ~/workspace/videos
(سكربتات خارج المستودع) — نفس نمط skipUnless في
tests/test_ass_shaping.py.
"""
import os
import re
import unittest

VIDEOS_DIR = os.path.expanduser("~/workspace/videos")

SCRIPTS = (
    "build-asmaei-part2.py",
    "build-bukhari.py",
    "build-bukhari-fixed.py",
    "build-masajid.py",
    "build-sanaei-part1.py",
    "build-sanaei-part2.py",
)

_SCRIPTS_PRESENT = all(
    os.path.isfile(os.path.join(VIDEOS_DIR, name)) for name in SCRIPTS)


def _read(name):
    with open(os.path.join(VIDEOS_DIR, name), encoding="utf-8") as f:
        return f.read()


class TestBuildScriptsTiming(unittest.TestCase):
    @unittest.skipUnless(
        _SCRIPTS_PRESENT,
        "سكربتات البناء الستة غائبة (~/workspace/videos) — بيئة CI")
    def test_all_six_import_measured_word_timings(self):
        """كل سكربت يستورد measured_word_timings من lib.caption_timing."""
        for name in SCRIPTS:
            text = _read(name)
            self.assertIn(
                "from lib.caption_timing import measured_word_timings",
                text, "%s: بلا استيراد measured_word_timings" % name)

    @unittest.skipUnless(
        _SCRIPTS_PRESENT,
        "سكربتات البناء الستة غائبة (~/workspace/videos) — بيئة CI")
    def test_no_local_word_timings_definition(self):
        """لا سكربت يعرّف دالة word_timings محلية (ولا يستدعيها)."""
        for name in SCRIPTS:
            text = _read(name)
            self.assertIsNone(
                re.search(r"^def word_timings\s*\(", text, re.M),
                "%s: ما زال يعرّف word_timings محلية" % name)
            # استدعاء عارٍ لـ word_timings (لا measured_word_timings):
            # «measured_» قبلها تستثنى بـ lookbehind.
            self.assertIsNone(
                re.search(r"(?<!measured_)word_timings\s*\(", text),
                "%s: ما زال يستدعي word_timings المحلية" % name)

    @unittest.skipUnless(
        _SCRIPTS_PRESENT,
        "سكربتات البناء الستة غائبة (~/workspace/videos) — بيئة CI")
    def test_call_site_uses_measured_timing_and_prints_source(self):
        """موضع الاستدعاء يستخدم measured_word_timings ويطبع المصدر."""
        for name in SCRIPTS:
            text = _read(name)
            self.assertIn(
                "timed, timing_source = measured_word_timings(",
                text, "%s: موضع الاستدعاء ليس بنمط الشقيقين" % name)
            self.assertIn(
                "timing_source", text,
                "%s: لا يطبع timing_source" % name)
            self.assertIn(
                "captions.extend(timed)",
                text, "%s: لا يمدّ الكابشنات بنتيجة التوقيت المقاس" % name)


if __name__ == "__main__":
    unittest.main()
