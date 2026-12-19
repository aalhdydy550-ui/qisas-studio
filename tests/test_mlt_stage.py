# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات وحدة render_mlt في lib/mlt_stage (بلا ريندر حقيقي):
إعادة المحاولة مرة واحدة عند انتهاء المهلة (عيب 2026-11-28:
ريندر علّق 900ث مرة واحدة أثناء المجموعة الكاملة تحت ضغط)."""
import contextlib
import io
import os
import subprocess
import tempfile
import unittest
from unittest import mock

from lib import mlt_stage

# جولة تزامن الكلمات 2026-11-29: عرض تراكمي كلمة بكلمة في
# ريندر MLT (بدل العبارة كاملة دفعة واحدة — كانت الكلمات تظهر
# قبل نطقها بمتوسط 3.15ث على «حسن الظن»).
import xml.etree.ElementTree as ET

VIDEO = {"width": 720, "height": 1280, "fps": 30}


def _manifest(phrases):
    return {
        "project": "test-words",
        "sequence": ["scene1.jpg", "scene2.jpg"],
        "image_clip_seconds": 5,
        "narration_duration": 12.0,
        "phrases": phrases,
    }


def _phrase_filters(xml_text):
    root = ET.fromstring(xml_text)
    return [f for f in root.findall("tractor/filter")
            if (f.get("id") or "").startswith("filter-phrase")]


def _prop(filt, name):
    return filt.find("property[@name='%s']" % name).text


def _geometry(filt):
    return tuple(int(v) for v in _prop(filt, "geometry").split())


class TestCumulativeWordSteps(unittest.TestCase):
    def test_three_word_phrase_three_cumulative_steps(self):
        # (أ) عبارة من 3 كلمات → 3 مرشحات، أزمنة in تساوي
        # بدايات الكلمات حرفيًا، والنصوص بادئات تراكمية.
        xml_text = mlt_stage.build_mlt(
            _manifest([{"text": "ك1 ك2 ك3", "start": 1.0, "end": 8.0,
                       "words": [{"w": "ك1", "start": 1.0, "end": 1.8},
                                 {"w": "ك2", "start": 2.5, "end": 3.4},
                                 {"w": "ك3", "start": 5.0,
                                  "end": 7.9}]}]),
            "هوك", "/tmp/assets", dict(VIDEO))
        filters = _phrase_filters(xml_text)
        self.assertEqual(len(filters), 3)
        self.assertEqual(
            [_prop(f, "argument") for f in filters],
            ["ك1", "ك1 ك2", "ك1 ك2 ك3"])
        self.assertEqual(
            [_prop(f, "in") for f in filters],
            ["00:00:01.000", "00:00:02.500", "00:00:05.000"])
        # نهاية كل خطوة = بداية التالية ناقص إطار (بلا تداخل).
        self.assertEqual(
            [_prop(f, "out") for f in filters],
            ["00:00:02.467", "00:00:04.967", "00:00:07.967"])

    def test_step_geometry_identical_and_matches_old_phrase(self):
        # (ب) الهندسة متطابقة عبر خطوات العبارة الواحدة
        # وتساوي هندسة مرشح العبارة الواحد القديم (محسوبة
        # مرة واحدة من نص العبارة الكامل).
        words = [{"w": "ك1", "start": 1.0, "end": 1.8},
                 {"w": "ك2", "start": 2.5, "end": 3.4},
                 {"w": "ك3", "start": 5.0, "end": 7.9}]
        new_xml = mlt_stage.build_mlt(
            _manifest([{"text": "ك1 ك2 ك3", "start": 1.0, "end": 8.0,
                       "words": words}]),
            "هوك", "/tmp/assets", dict(VIDEO))
        old_xml = mlt_stage.build_mlt(
            _manifest([{"text": "ك1 ك2 ك3", "start": 1.0, "end": 8.0}]),
            "هوك", "/tmp/assets", dict(VIDEO))
        steps = _phrase_filters(new_xml)
        old = _phrase_filters(old_xml)
        self.assertEqual(len(old), 1)
        old_geo = _geometry(old[0])
        self.assertEqual((old_geo[1], old_geo[3]), (942, 170))
        for filt in steps:
            self.assertEqual(_geometry(filt), old_geo)

    def test_last_step_ends_at_phrase_end(self):
        # (ج) آخر خطوة تنتهي عند نهاية العبارة (ناقص إطار).
        xml_text = mlt_stage.build_mlt(
            _manifest([{"text": "ك1 ك2", "start": 0.5, "end": 6.0,
                       "words": [{"w": "ك1", "start": 0.5, "end": 1.0},
                                 {"w": "ك2", "start": 2.0,
                                  "end": 5.5}]}]),
            "هوك", "/tmp/assets", dict(VIDEO))
        filters = _phrase_filters(xml_text)
        self.assertEqual(len(filters), 2)
        self.assertEqual(_prop(filters[-1], "out"), "00:00:05.967")
        self.assertEqual(_prop(filters[-1], "argument"), "ك1 ك2")

    def test_phrase_without_words_falls_back_to_single_filter(self):
        # (د) عبارة بلا words (بيان قديم) → مرشح واحد كما قبل.
        xml_text = mlt_stage.build_mlt(
            _manifest([{"text": "عبارة قديمة", "start": 0.0,
                       "end": 4.0}]),
            "هوك", "/tmp/assets", dict(VIDEO))
        filters = _phrase_filters(xml_text)
        self.assertEqual(len(filters), 1)
        self.assertEqual(filters[0].get("id"), "filter-phrase0")
        self.assertEqual(_prop(filters[0], "argument"), "عبارة قديمة")
        self.assertEqual(_prop(filters[0], "in"), "00:00:00.000")
        self.assertEqual(_prop(filters[0], "out"), "00:00:03.967")

    def test_all_phrase_steps_in_lower_zone(self):
        # (هـ) كل مرشحات العبارات في النطاق السفلي (y كما قبل).
        xml_text = mlt_stage.build_mlt(
            _manifest([{"text": "ك1 ك2 ك3", "start": 1.0, "end": 8.0,
                       "words": [{"w": "ك1", "start": 1.0, "end": 1.8},
                                 {"w": "ك2", "start": 2.5, "end": 3.4},
                                 {"w": "ك3", "start": 5.0,
                                  "end": 7.9}]},
                      {"text": "عبارة قديمة", "start": 9.0,
                       "end": 11.0}]),
            "هوك", "/tmp/assets", dict(VIDEO))
        filters = _phrase_filters(xml_text)
        self.assertEqual(len(filters), 4)
        for filt in filters:
            x, y, w, h = _geometry(filt)
            self.assertEqual((y, h), (VIDEO["height"] - 338, 170))
            self.assertGreater(y, VIDEO["height"] // 2)

    def test_single_word_phrase_is_one_filter_with_old_id(self):
        # عبارة من كلمة واحدة = مرشح واحد كما قبل تمامًا.
        xml_text = mlt_stage.build_mlt(
            _manifest([{"text": "كلمة", "start": 1.0, "end": 3.0,
                       "words": [{"w": "كلمة", "start": 1.0,
                                  "end": 2.5}]}]),
            "هوك", "/tmp/assets", dict(VIDEO))
        filters = _phrase_filters(xml_text)
        self.assertEqual(len(filters), 1)
        self.assertEqual(filters[0].get("id"), "filter-phrase0")
        self.assertEqual(_prop(filters[0], "argument"), "كلمة")
        self.assertEqual(_prop(filters[0], "in"), "00:00:01.000")
        self.assertEqual(_prop(filters[0], "out"), "00:00:02.967")

    def test_degenerate_word_end_extended(self):
        # كلمة بـ end <= start تُمدَّد إلى start + 0.10 —
        # وخطوتها لا تنهار (out لا يسبق in).
        xml_text = mlt_stage.build_mlt(
            _manifest([{"text": "ك1 ك2", "start": 1.0, "end": 6.0,
                       "words": [{"w": "ك1", "start": 1.0, "end": 1.0},
                                 {"w": "ك2", "start": 3.0,
                                  "end": 5.0}]}]),
            "هوك", "/tmp/assets", dict(VIDEO))
        filters = _phrase_filters(xml_text)
        self.assertEqual(len(filters), 2)
        self.assertEqual(_prop(filters[0], "in"), "00:00:01.000")
        self.assertEqual(_prop(filters[0], "out"), "00:00:02.967")
        self.assertEqual(_prop(filters[1], "out"), "00:00:05.967")


def _hook_filters(xml_text):
    root = ET.fromstring(xml_text)
    return [f for f in root.findall("tractor/filter")
            if (f.get("id") or "").startswith("filter-hook")]


def _cta_filters(xml_text):
    root = ET.fromstring(xml_text)
    return [f for f in root.findall("tractor/filter")
            if (f.get("id") or "").startswith("filter-cta")]


def _image_producers(xml_text):
    root = ET.fromstring(xml_text)
    return [p for p in root.findall("producer")
            if (p.get("id") or "").startswith("img")]


def _playlist_entries(xml_text):
    root = ET.fromstring(xml_text)
    playlist = root.find("playlist[@id='playlist0']")
    return list(playlist.findall("entry"))


class TestAsHookTitleGeometry(unittest.TestCase):
    # جولة يوتيوب للربح 2026-11-30 — cmd_assemble_mlt يمرّر
    # as_hook_title=True: هندسة النطاق الأوسط 0–3ث بدل عنوان
    # الأسفل الافتراضي 0–4ث.
    def test_hook_title_uses_middle_band_0_to_3s(self):
        xml_text = mlt_stage.build_mlt(
            _manifest([]), "فجأة مات الملك", "/tmp/assets",
            dict(VIDEO), as_hook_title=True)
        hooks = _hook_filters(xml_text)
        self.assertEqual(len(hooks), 1)
        self.assertEqual(hooks[0].get("id"), "filter-hook0")
        self.assertEqual(_prop(hooks[0], "in"), "00:00:00.000")
        self.assertEqual(_prop(hooks[0], "out"), "00:00:02.967")
        x, y, w, h = _geometry(hooks[0])
        # النطاق الأوسط: أعلى من 1280/3 وينتهي قبل منطقة
        # الكابشنات (1112)؛ والارتفاع 150 لا 58 (بلا قصّ).
        self.assertGreaterEqual(y, 1280 // 3)
        self.assertLessEqual(y + h, 1112)
        self.assertEqual(h, 150)

    def test_default_hook_stays_bottom_0_to_4s(self):
        xml_text = mlt_stage.build_mlt(
            _manifest([]), "فجأة مات الملك", "/tmp/assets",
            dict(VIDEO))
        hooks = _hook_filters(xml_text)
        self.assertEqual(len(hooks), 1)
        self.assertEqual(hooks[0].get("id"), "filter-hook")
        self.assertEqual(_prop(hooks[0], "in"), "00:00:00.000")
        self.assertEqual(_prop(hooks[0], "out"), "00:00:03.967")
        x, y, w, h = _geometry(hooks[0])
        self.assertEqual((y, h), (VIDEO["height"] - 528, 150))


class TestSubscribeCta(unittest.TestCase):
    # جولة يوتيوب للربح 2026-11-30 — دعوة اشتراك في آخر
    # 3 ثوانٍ بهندسة النطاق الأوسط (المدة الكلية 12ث هنا).
    def test_cta_filters_last_three_seconds_middle_band(self):
        xml_text = mlt_stage.build_mlt(
            _manifest([]), "هوك", "/tmp/assets", dict(VIDEO),
            subscribe_cta=True)
        ctas = _cta_filters(xml_text)
        self.assertGreaterEqual(len(ctas), 1)
        self.assertEqual(_prop(ctas[0], "argument"),
                         "اشترك في القناة")
        self.assertEqual(_prop(ctas[0], "in"), "00:00:09.000")
        self.assertEqual(_prop(ctas[0], "out"), "00:00:11.967")
        for filt in ctas:
            x, y, w, h = _geometry(filt)
            self.assertGreaterEqual(y, 1280 // 3)
            self.assertLessEqual(y + h, 1112)

    def test_cta_absent_by_default(self):
        xml_text = mlt_stage.build_mlt(
            _manifest([]), "هوك", "/tmp/assets", dict(VIDEO))
        self.assertEqual(_cta_filters(xml_text), [])


class TestColdOpen(unittest.TestCase):
    # جولة يوتيوب للربح 2026-11-30 — الافتتاح البارد يأكل
    # من رأس المقطع الأول ولا يضيف زمنًا (المدة الكلية 12ث:
    # مقطعان 5ث + 7ث بعد تمديد الأخير للسرد).
    def test_cold_open_splits_first_clip(self):
        xml_text = mlt_stage.build_mlt(
            _manifest([]), "هوك", "/tmp/assets", dict(VIDEO),
            cold_open={"image": "scene2.jpg", "seconds": 2.0})
        producers = _image_producers(xml_text)
        self.assertEqual(len(producers), 3)
        self.assertTrue(
            _prop(producers[0], "resource").endswith("scene2.jpg"))
        self.assertTrue(
            _prop(producers[1], "resource").endswith("scene1.jpg"))
        self.assertTrue(
            _prop(producers[2], "resource").endswith("scene2.jpg"))
        entries = _playlist_entries(xml_text)
        self.assertEqual(len(entries), 3)
        self.assertEqual(entries[0].get("producer"), "img0")
        self.assertEqual(entries[0].get("out"), "00:00:01.967")
        self.assertEqual(entries[1].get("producer"), "img1")
        self.assertEqual(entries[1].get("out"), "00:00:02.967")
        self.assertEqual(entries[2].get("producer"), "img2")
        self.assertEqual(entries[2].get("out"), "00:00:06.967")
        # المدة الكلية ثابتة: 2 + 3 + 7 = 12ث.
        root = ET.fromstring(xml_text)
        main_bin = root.find("playlist[@id='main_bin']")
        entry = main_bin.find("entry")
        self.assertEqual(entry.get("out"), "00:00:11.967")

    def test_no_cold_open_unchanged(self):
        xml_text = mlt_stage.build_mlt(
            _manifest([]), "هوك", "/tmp/assets", dict(VIDEO))
        producers = _image_producers(xml_text)
        self.assertEqual(len(producers), 2)
        entries = _playlist_entries(xml_text)
        self.assertEqual(len(entries), 2)
        self.assertEqual(entries[0].get("out"), "00:00:04.967")
        self.assertEqual(entries[1].get("out"), "00:00:06.967")

    def test_cold_open_image_must_be_in_sequence(self):
        with self.assertRaises(mlt_stage.MltError) as ctx:
            mlt_stage.build_mlt(
                _manifest([]), "هوك", "/tmp/assets", dict(VIDEO),
                cold_open={"image": "scene9.jpg", "seconds": 2.0})
        self.assertIn("ليست في تسلسل", str(ctx.exception))

    def test_cold_open_seconds_must_fit_first_clip(self):
        with self.assertRaises(mlt_stage.MltError):
            mlt_stage.build_mlt(
                _manifest([]), "هوك", "/tmp/assets", dict(VIDEO),
                cold_open={"image": "scene2.jpg", "seconds": 5.0})


def _proc_mock():
    proc = mock.Mock()
    # pid غير موجود — killpg يرفع ProcessLookupError فيُلتقط.
    proc.pid = 999999
    proc.returncode = 0
    proc.wait.return_value = 0
    return proc


class TestRenderMltRetry(unittest.TestCase):
    def test_timeout_retried_once_then_succeeds(self):
        with tempfile.TemporaryDirectory() as td:
            mlt = os.path.join(td, "t.mlt")
            out = os.path.join(td, "t.mp4")
            with open(mlt, "w", encoding="utf-8") as f:
                f.write("<mlt></mlt>")
            first = _proc_mock()
            first.communicate.side_effect = subprocess.TimeoutExpired(
                cmd="melt", timeout=900)
            second = _proc_mock()

            def _second_communicate(timeout=None):
                with open(out, "wb") as f:
                    f.write(b"fake-mp4")
                return ("", "")

            second.communicate.side_effect = _second_communicate
            with mock.patch("lib.mlt_stage.find_melt",
                            return_value="/usr/bin/melt"), \
                    mock.patch("lib.mlt_stage.subprocess.Popen",
                               side_effect=[first, second]) as popen:
                result = mlt_stage.render_mlt(mlt, out, timeout=900)
            self.assertEqual(popen.call_count, 2)
            self.assertEqual(result["output"], out)
            self.assertTrue(os.path.isfile(out))

    def test_timeout_twice_raises(self):
        with tempfile.TemporaryDirectory() as td:
            mlt = os.path.join(td, "t.mlt")
            out = os.path.join(td, "t.mp4")
            with open(mlt, "w", encoding="utf-8") as f:
                f.write("<mlt></mlt>")
            proc = _proc_mock()
            proc.communicate.side_effect = subprocess.TimeoutExpired(
                cmd="melt", timeout=900)
            with mock.patch("lib.mlt_stage.find_melt",
                            return_value="/usr/bin/melt"), \
                    mock.patch("lib.mlt_stage.subprocess.Popen",
                               return_value=proc):
                with self.assertRaises(mlt_stage.MltError) as ctx:
                    mlt_stage.render_mlt(mlt, out, timeout=900)
            self.assertIn("محاولتين", str(ctx.exception))
            self.assertEqual(proc.communicate.call_count, 2)

    def test_failure_still_raises_without_retry(self):
        with tempfile.TemporaryDirectory() as td:
            mlt = os.path.join(td, "t.mlt")
            out = os.path.join(td, "t.mp4")
            with open(mlt, "w", encoding="utf-8") as f:
                f.write("<mlt></mlt>")
            proc = _proc_mock()
            proc.returncode = 1
            proc.communicate.return_value = ("", "boom")
            with mock.patch("lib.mlt_stage.find_melt",
                            return_value="/usr/bin/melt"), \
                    mock.patch("lib.mlt_stage.subprocess.Popen",
                               return_value=proc) as popen:
                with self.assertRaises(mlt_stage.MltError):
                    mlt_stage.render_mlt(mlt, out, timeout=900)
            self.assertEqual(popen.call_count, 1)


class TestMeasureTextWidthWarning(unittest.TestCase):
    """انحدار: فشل قياس عرض النص كان يُبتلع بصمت (return None)
    فيرجع _centered_geometry للهندسة القديمة (0, width) — ومع
    تجاهل dynamictext لـhalign يلتصق النص بالحافة اليسرى بدل
    توسيطه، بلا أي أثر. الفشل الآن تحذير stderr صريح مع بقاء
    الرجوع الآمن (fail-open)."""

    def test_measure_failure_warns_and_returns_none(self):
        # اسم خط غير موجود إطلاقًا (لا ملف ولا fontconfig) —
        # ملاحظة: اسم «NotoNaskhArabic-Bold.ttf» وحده يُحلّ
        # عبر fontconfig حتى بمسار وهمي، فلا يفشل القياس.
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            result = mlt_stage._measure_text_width(
                "نص تجريبي", 44,
                font_file="/nonexistent/NoSuchFontXYZ.ttf")
        self.assertIsNone(result)
        self.assertIn("تعذّر قياس", err.getvalue())
        self.assertIn("نص تجريبي", err.getvalue())
        self.assertIn("/nonexistent/NoSuchFontXYZ.ttf", err.getvalue())

    def test_measure_success_is_silent(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            result = mlt_stage._measure_text_width("مليون مرة", 44)
        self.assertIsNotNone(result)
        self.assertGreater(result, 0)
        self.assertEqual(err.getvalue(), "")

    def test_centered_geometry_falls_back_with_warning(self):
        # الخط مفقود → تحذير + هندسة قديمة (0, width).
        err = io.StringIO()
        with mock.patch("PIL.ImageFont.truetype",
                        side_effect=OSError("خط مفقود")), \
                contextlib.redirect_stderr(err):
            geometry = mlt_stage._centered_geometry("عبارة", 44, 720)
        self.assertEqual(geometry, (0, 720))
        self.assertIn("تعذّر قياس", err.getvalue())
        self.assertIn("خط مفقود", err.getvalue())

    def test_build_mlt_hook_uncentered_with_warning(self):
        # أثر المخرجات: الهوك بلا قياس يفقد توسيطه (x=0 وعرض
        # كامل) — والآن مع تحذير يسمّي السبب بدل الصمت.
        err = io.StringIO()
        with mock.patch("PIL.ImageFont.truetype",
                        side_effect=OSError("خط مفقود")), \
                contextlib.redirect_stderr(err):
            xml_text = mlt_stage.build_mlt(
                _manifest([]), "فجأة مات الملك", "/tmp/assets",
                dict(VIDEO))
        hooks = _hook_filters(xml_text)
        self.assertEqual(len(hooks), 1)
        x, y, w, h = _geometry(hooks[0])
        self.assertEqual((x, w), (0, 720))
        self.assertIn("تعذّر قياس", err.getvalue())



class TestMltPathContainment(unittest.TestCase):
    """انحدار مسارات 2026-12-19: أسماء صور البيان في build_mlt
    محصورة داخل مجلد الصور (كانت تُضم بلا تحقق)."""

    def _manifest(self, sequence):
        return {"project": "t", "sequence": sequence,
                "image_clip_seconds": 5, "narration_duration": 0,
                "phrases": []}

    def test_sequence_traversal_and_absolute_rejected(self):
        for bad in ("../escape.jpg", "/etc/passwd", "sub/scene.jpg"):
            with self.assertRaises(mlt_stage.MltError, msg=bad):
                mlt_stage.build_mlt(
                    self._manifest([bad]), "هوك", "/tmp/assets",
                    dict(VIDEO))

    def test_sequence_symlink_escaping_images_dir_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            images = os.path.join(td, "assets", "images")
            os.makedirs(images)
            outside = os.path.join(td, "outside.jpg")
            with open(outside, "wb") as fh:
                fh.write(b"jpg")
            os.symlink(outside, os.path.join(images, "scene1.jpg"))
            with self.assertRaises(mlt_stage.MltError):
                mlt_stage.build_mlt(
                    self._manifest(["scene1.jpg"]), "هوك",
                    os.path.join(td, "assets"), dict(VIDEO))


if __name__ == "__main__":
    unittest.main()
