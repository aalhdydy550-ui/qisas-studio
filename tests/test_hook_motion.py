#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات عنوان الهوك المتحرك (lib.hook_motion).

تعمل بـ `python3 -m unittest tests.test_hook_motion -v` من مجلد
studio. الاختبارات الحتمية بلا ريندر؛ واختبار ريندر واحد (يُتخطى
بلا melt/PIL/numpy) يثبت بالبكسلات أن الحركة تظهر فعلًا: انزلاق
للأعلى + تلاشٍ للداخل + نبضة على الكلمة المفتاحية.

توقيتات الكلمات المستخدمة هي توقيتات s01 المقاسة فعلًا من
`measured_word_timings` (نموذج small) على سرد تراث الحلقة 1 —
مثبّتة هنا كثوابت حتى تبقى الاختبارات حتمية بلا نموذج.
"""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import hook_motion, hook_title  # noqa: E402

try:
    from PIL import Image
    import numpy as np
    _HAS_IMG = True
except ImportError:  # pragma: no cover
    _HAS_IMG = False

TITLE = "ناسك رجع بيته..."
# العبارة الأولى الكاملة من تراث الحلقة 1 (73 حرفًا — تقرير
# الجولة قال 75 تقريبًا؛ العدّ المقاس هنا 73).
FULL_TITLE = ("ناسك رجع بيته... لقى الدم على فم حيوانه الأليف "
              "— فرفع عصاه وقتله في لحظة!")
# توقيتات s01 المقاسة (captions.json schema — مللي ثانية).
S01_TIMINGS = [
    {"word": "ناسك", "startMs": 0, "endMs": 400,
     "pageBreakAfter": False},
    {"word": "رجع", "startMs": 400, "endMs": 740,
     "pageBreakAfter": False},
    {"word": "بيته...", "startMs": 740, "endMs": 1140,
     "pageBreakAfter": True},
    {"word": "لقى", "startMs": 1140, "endMs": 1380,
     "pageBreakAfter": False},
    {"word": "الدم", "startMs": 1380, "endMs": 1620,
     "pageBreakAfter": False},
    {"word": "على", "startMs": 1620, "endMs": 1860,
     "pageBreakAfter": False},
    {"word": "فم", "startMs": 1860, "endMs": 2180,
     "pageBreakAfter": False},
    {"word": "حيوانه", "startMs": 2180, "endMs": 2920,
     "pageBreakAfter": False},
    {"word": "الأليف", "startMs": 2920, "endMs": 3360,
     "pageBreakAfter": False},
    {"word": "—", "startMs": 3360, "endMs": 3700,
     "pageBreakAfter": False},
    {"word": "فرفع", "startMs": 3700, "endMs": 4040,
     "pageBreakAfter": False},
    {"word": "عصاه", "startMs": 4040, "endMs": 4440,
     "pageBreakAfter": False},
    {"word": "وقتله", "startMs": 4440, "endMs": 4880,
     "pageBreakAfter": False},
    {"word": "في", "startMs": 4880, "endMs": 5140,
     "pageBreakAfter": False},
    {"word": "لحظة!", "startMs": 5140, "endMs": 5709,
     "pageBreakAfter": True},
]
KEYWORD = "الدم"


def _spec(title=TITLE):
    return hook_title.hook_title_spec(title, 720, 1280)


def _plan(**kwargs):
    kwargs.setdefault("word_timings", S01_TIMINGS)
    kwargs.setdefault("keyword", KEYWORD)
    return hook_motion.motion_spec(_spec(), **kwargs)


class TestEnterSync(unittest.TestCase):
    def test_enter_ends_at_first_measured_chunk(self):
        plan = _plan()
        # أول مقطع مقاس «ناسك رجع بيته...» ينتهي 1.14ث.
        self.assertAlmostEqual(plan["enter_end"], 1.14, places=2)
        self.assertEqual(plan["enter_source"], "measured-chunk")

    def test_enter_scales_descend_within_bounds(self):
        plan = _plan()
        segs = plan["lines"][0]["segments"]
        enter = [s for s in segs if s["t0"] < plan["enter_end"]]
        self.assertEqual(len(enter), hook_motion.ENTER_STEPS)
        sizes = [s["size"] for s in enter]
        self.assertEqual(sizes[0], 67)   # 58 × 1.15
        self.assertEqual(sizes[-1], 58)  # حجم الأساس
        self.assertEqual(sizes, sorted(sizes, reverse=True))
        for size in sizes:
            self.assertGreaterEqual(size, 58)
            self.assertLessEqual(size, 67)

    def test_enter_alpha_ascends_to_full(self):
        plan = _plan()
        segs = plan["lines"][0]["segments"]
        enter = [s for s in segs if s["t0"] < plan["enter_end"]]
        alphas = [s["alpha"] for s in enter]
        self.assertEqual(alphas, sorted(alphas))
        self.assertLess(alphas[0], 255)
        self.assertEqual(alphas[-1], 255)

    def test_enter_slides_up(self):
        plan = _plan()
        segs = plan["lines"][0]["segments"]
        enter = [s for s in segs if s["t0"] < plan["enter_end"]]
        ys = [s["y"] for s in enter]
        self.assertGreater(ys[0], ys[-1])
        self.assertEqual(ys[0] - ys[-1], plan["slide_px"])
        self.assertEqual(plan["slide_px"], hook_motion.ENTER_SLIDE_PX)

    def test_fallback_without_timings(self):
        plan = hook_motion.motion_spec(_spec(), word_timings=None)
        self.assertAlmostEqual(plan["enter_end"], 1.0, places=2)
        self.assertEqual(plan["enter_source"], "fallback")
        self.assertIsNone(plan["pulse"])


class TestMiddleBandAndDuration(unittest.TestCase):
    def test_all_segments_in_middle_band_only(self):
        plan = _plan()
        spec = _spec()
        for line in plan["lines"]:
            for seg in line["segments"]:
                self.assertGreaterEqual(seg["y"], spec["top_limit"])
                self.assertLessEqual(
                    seg["y"] + 150, spec["caption_zone_top"])

    def test_duration_at_most_three_seconds(self):
        plan = _plan()
        self.assertAlmostEqual(plan["start"], 0.0)
        self.assertAlmostEqual(plan["end"], 3.0)
        self.assertLessEqual(plan["end"] - plan["start"], 3.0)

    def test_segments_contiguous_covering_full_window(self):
        plan = _plan()
        for line in plan["lines"]:
            segs = line["segments"]
            self.assertAlmostEqual(segs[0]["t0"], 0.0, places=3)
            self.assertAlmostEqual(segs[-1]["t1"], 3.0, places=3)
            for prev, cur in zip(segs, segs[1:]):
                self.assertAlmostEqual(cur["t0"], prev["t1"], places=3)

    def test_two_line_title_keeps_both_lines_in_band(self):
        spec = hook_title.hook_title_spec("قصة الملك والوزير العادل",
                                          720, 1280)
        plan = hook_motion.motion_spec(spec, word_timings=S01_TIMINGS,
                                       keyword=KEYWORD)
        self.assertEqual(len(plan["lines"]), 2)
        self.assertEqual(hook_motion.validate_plan(plan, spec), [])


class TestFullTitleAutofit(unittest.TestCase):
    """العنوان الكامل: 3 سطور + ملاءمة تلقائية (قرار 6 ديسمبر
    2026 — «اعمل الانسب»)."""

    def test_full_title_plan_three_lines_at_44(self):
        plan = hook_motion.full_title_motion_spec(
            FULL_TITLE, word_timings=S01_TIMINGS, keyword=KEYWORD)
        self.assertEqual(len(plan["lines"]), 3)
        self.assertEqual([ln["text"] for ln in plan["lines"]], [
            "ناسك رجع بيته... لقى الدم",
            "على فم حيوانه الأليف —",
            "فرفع عصاه وقتله في لحظة!"])
        # حجم الأساس 44 في مقاطع الثبات (مقاطع النبضة أعلى
        # قليلًا: 44 × 1.04–1.06، ضمن سقف 44 × 1.15).
        for line in plan["lines"]:
            after = [s for s in line["segments"]
                     if s["t0"] >= plan["enter_end"]]
            self.assertTrue(all(44 <= s["size"] <= 51
                                for s in after))
            tail = [s for s in line["segments"]
                    if s["t0"] >= plan["pulse"]["end"]]
            self.assertTrue(all(s["size"] == 44 for s in tail))
        self.assertAlmostEqual(plan["enter_end"], 1.14, places=2)
        self.assertEqual(plan["enter_source"], "measured-chunk")
        self.assertEqual(plan["pulse"], {"start": 1.38, "end": 1.62})
        self.assertGreaterEqual(plan["scale_from"], 1.0)
        self.assertLessEqual(plan["scale_from"], 1.15)
        self.assertEqual(plan["slide_px"], hook_motion.ENTER_SLIDE_PX)

    def test_full_title_plan_validates(self):
        spec = hook_title.autofit_hook_title_spec(FULL_TITLE)
        plan = hook_motion.full_title_motion_spec(
            FULL_TITLE, word_timings=S01_TIMINGS, keyword=KEYWORD)
        self.assertEqual(hook_motion.validate_plan(plan, spec), [])

    def test_full_title_all_segments_in_middle_band(self):
        spec = hook_title.autofit_hook_title_spec(FULL_TITLE)
        plan = hook_motion.full_title_motion_spec(
            FULL_TITLE, word_timings=S01_TIMINGS, keyword=KEYWORD)
        for line in plan["lines"]:
            for seg in line["segments"]:
                self.assertGreaterEqual(seg["y"], spec["top_limit"])
                self.assertLessEqual(seg["y"] + 150,
                                     spec["caption_zone_top"])

    def test_full_title_too_long_raises(self):
        long_title = FULL_TITLE + " وندم ندمًا شديدًا جدًا"
        with self.assertRaises(hook_motion.HookMotionError):
            hook_motion.full_title_motion_spec(
                long_title, word_timings=S01_TIMINGS)

    def test_full_title_filters_stay_inside_frame(self):
        spec = hook_title.autofit_hook_title_spec(FULL_TITLE)
        plan = hook_motion.full_title_motion_spec(
            FULL_TITLE, word_timings=S01_TIMINGS, keyword=KEYWORD)
        root = ET.Element("tractor")
        hook_motion.motion_text_filters(root, spec, plan)
        for filt in root.findall("filter"):
            props = {p.get("name"): p.text
                     for p in filt.findall("property")}
            x, _y, w, _h = [int(v) for v in
                            props["geometry"].split()]
            self.assertGreaterEqual(x, 0)
            self.assertLessEqual(x + w, 720)


class TestPulse(unittest.TestCase):
    def test_pulse_window_matches_spoken_keyword(self):
        plan = _plan()
        # «الدم» تُنطق 1.38–1.62ث — بعد الدخول وداخل النافذة.
        self.assertEqual(plan["pulse"], {"start": 1.38, "end": 1.62})
        segs = plan["lines"][0]["segments"]
        pulse = [s for s in segs
                 if 1.38 <= s["t0"] < 1.62]
        self.assertEqual(len(pulse), hook_motion.PULSE_STEPS)
        self.assertEqual([s["size"] for s in pulse], [60, 63, 60])
        self.assertTrue(all(s["alpha"] == 255 for s in pulse))

    def test_unspoken_keyword_skipped_with_warning(self):
        plan = _plan(keyword="الملك")
        self.assertIsNone(plan["pulse"])
        self.assertTrue(any("الملك" in w and "لم تُنطق" in w
                            for w in plan["warnings"]))

    def test_keyword_spoken_outside_window_skipped(self):
        # «وقتله» تُنطق 4.44–4.88ث — بعد نهاية العنوان (3.0ث).
        plan = _plan(keyword="وقتله")
        self.assertIsNone(plan["pulse"])
        self.assertTrue(any("وقتله" in w for w in plan["warnings"]))

    def test_keyword_with_diacritics_matches(self):
        plan = _plan(keyword="الدَّم")
        self.assertIsNotNone(plan["pulse"])


class TestInvalidInput(unittest.TestCase):
    def test_invalid_spec_rejected(self):
        bad = {"text": "x", "lines": ["x"], "width": 720,
               "height": 1280, "fontsize": 58, "font": "f",
               "fontfile": "f", "fontcolor": "white",
               "bordercolor": "black", "borderw": 2, "start": 0.0,
               "end": 3.0, "max_lines": 2, "top_limit": 426.67,
               "caption_zone_top": 1112, "y0": 0, "y1": 58,
               "line_y": [0], "max_chars_per_line": 19}
        with self.assertRaises(hook_motion.HookMotionError):
            hook_motion.motion_spec(bad, word_timings=S01_TIMINGS)

    def test_bad_fps_rejected(self):
        with self.assertRaises(hook_motion.HookMotionError):
            _plan(fps=0)
        with self.assertRaises(hook_motion.HookMotionError):
            _plan(fps="x")

    def test_bad_word_timing_rejected(self):
        bad = [{"word": "x", "startMs": 2000, "endMs": 1000}]
        with self.assertRaises(hook_motion.HookMotionError):
            _plan(word_timings=bad)
        with self.assertRaises(hook_motion.HookMotionError):
            _plan(word_timings=[{"word": "x", "start": "soon"}])

    def test_non_string_keyword_rejected(self):
        with self.assertRaises(hook_motion.HookMotionError):
            _plan(keyword=42)

    def test_whisper_schema_timings_accepted(self):
        # مخطط Whisper بلا pageBreakAfter — يُقبل وتُستخدم نهاية
        # الدخول الافتراضية (لا فواصل مقاطع فيه).
        whisper = [{"w": "ناسك", "start": 0.0, "end": 0.4},
                   {"w": "رجع", "start": 0.4, "end": 0.74},
                   {"w": "بيته...", "start": 0.74, "end": 1.14}]
        plan = hook_motion.motion_spec(_spec(), word_timings=whisper,
                                       keyword=None)
        self.assertAlmostEqual(plan["enter_end"], 1.0, places=2)
        self.assertEqual(plan["enter_source"], "fallback")


class TestScaleCap(unittest.TestCase):
    def test_wide_title_caps_scale_so_text_stays_centered(self):
        # سطر عريض قريب من الحد: سقف التكبير < 1.15 حتى لا يتجاوز
        # الصندوق عرض الإطار فيلتصق النص باليسار.
        spec = hook_title.hook_title_spec("قصة الملك والوزير العادل",
                                          720, 1280)
        plan = hook_motion.motion_spec(spec, word_timings=S01_TIMINGS,
                                       keyword=None)
        self.assertLessEqual(plan["scale_from"], 1.15)
        self.assertGreaterEqual(plan["scale_from"], 1.0)
        # كل هندسة مرشح داخل الإطار (بلا التصاق بالحافة).
        root = ET.Element("tractor")
        hook_motion.motion_text_filters(root, spec, plan)
        for filt in root.findall("filter"):
            props = {p.get("name"): p.text
                     for p in filt.findall("property")}
            x, _y, w, _h = [int(v) for v in
                            props["geometry"].split()]
            self.assertGreaterEqual(x, 0)
            self.assertLessEqual(x + w, 720)

    def test_pilot_title_keeps_full_scale(self):
        plan = _plan()
        self.assertAlmostEqual(plan["scale_from"], 1.15, places=2)


class TestFilterEmission(unittest.TestCase):
    def test_filters_cover_window_with_unique_ids(self):
        spec = _spec()
        plan = _plan()
        root = ET.Element("tractor")
        ids = hook_motion.motion_text_filters(root, spec, plan)
        filters = root.findall("filter")
        total = sum(len(ln["segments"]) for ln in plan["lines"])
        self.assertEqual(len(filters), total)
        self.assertEqual(len(set(ids)), len(ids))
        for filt in filters:
            props = {p.get("name"): p.text
                     for p in filt.findall("property")}
            self.assertEqual(props["mlt_service"], "dynamictext")
            self.assertEqual(props["argument"], TITLE)
            fg = props["fgcolour"]
            self.assertRegex(fg, r"^#[0-9a-f]{8}$")
            # الحدود تتلاشى مع الحشوة: ألفا olcolour = ألفا fgcolour.
            ol = props["olcolour"]
            self.assertRegex(ol, r"^#[0-9a-f]{8}$")
            self.assertEqual(ol[1:3], fg[1:3])
            self.assertTrue(ol.endswith("000000"))
            y = int(props["geometry"].split()[1])
            self.assertGreaterEqual(y, spec["top_limit"])

    def test_invalid_plan_rejected_at_emission(self):
        spec = _spec()
        plan = _plan()
        plan["lines"][0]["segments"][0]["y"] = 0  # الثلث العلوي
        root = ET.Element("tractor")
        with self.assertRaises(hook_motion.HookMotionError):
            hook_motion.motion_text_filters(root, spec, plan)


@unittest.skipUnless(shutil.which("melt") and shutil.which("xvfb-run")
                     and _HAS_IMG, "يحتاج melt + xvfb + PIL/numpy")
class TestRenderMotion(unittest.TestCase):
    """ريندر حي 3ث: يثبت بالبكسلات أن العنوان ينزلق للأعلى
    ويتلاشى للداخل وينبض على الكلمة المفتاحية."""

    def _render(self, path, spec=None, plan=None):
        spec = spec if spec is not None else _spec()
        plan = plan if plan is not None else _plan()
        root = ET.Element("mlt", {"LC_NUMERIC": "C", "version": "7.0",
                                  "title": "motion-test",
                                  "producer": "main_bin"})
        ET.SubElement(root, "profile", {
            "width": "720", "height": "1280",
            "display_aspect_num": "9", "display_aspect_den": "16",
            "sample_aspect_num": "1", "sample_aspect_den": "1",
            "frame_rate_num": "30", "frame_rate_den": "1",
            "colorspace": "709"})
        prod = ET.SubElement(root, "producer",
                             {"id": "bg", "in": "00:00:00.000",
                              "out": "00:00:02.966"})
        for name, value in (("resource", "0x2a2a2a"),
                            ("mlt_service", "color")):
            el = ET.SubElement(prod, "property", {"name": name})
            el.text = value
        playlist = ET.SubElement(root, "playlist", {"id": "playlist0"})
        ET.SubElement(playlist, "entry",
                      {"producer": "bg", "in": "00:00:00.000",
                       "out": "00:00:02.966"})
        tractor = ET.SubElement(root, "tractor",
                                {"id": "timeline", "title": "t"})
        ET.SubElement(tractor, "track", {"producer": "playlist0"})
        hook_motion.motion_text_filters(tractor, spec, plan)
        main_bin = ET.SubElement(root, "playlist", {"id": "main_bin"})
        ET.SubElement(main_bin, "entry",
                      {"producer": "timeline", "in": "00:00:00.000",
                       "out": "00:00:02.966"})
        mlt_path = os.path.join(os.path.dirname(path), "test.mlt")
        ET.ElementTree(root).write(mlt_path, encoding="unicode",
                                   xml_declaration=True)
        subprocess.run(["xvfb-run", "-a", "melt", mlt_path,
                        "-consumer", "avformat:%s" % path,
                        "vcodec=libx264", "preset=veryfast", "crf=20",
                        "pix_fmt=yuv420p"],
                       check=True, timeout=300, capture_output=True,
                       text=True)

    @staticmethod
    def _frame_stats(video, frame_no, out):
        # استخراج برقم الإطار (لا بالزمن — أدق مع طوابع melt).
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", video,
                        "-vf", "select='eq(n\\,%d)'" % frame_no,
                        "-frames:v", "1", out],
                       check=True, timeout=60)
        a = np.asarray(Image.open(out).convert("L"), dtype=float)
        # القص يبدأ فوق y0 للعنوان (677 بعد اعتماد منطقة
        # الكابشن الآمنة 2026-12-18 التي رفعت الهوك) — قص
        # يبدأ عند 740 كان يقص أعلى النص نفسه فيتساوى
        # y_top في الوسط والثبات ويفشل إثبات الانزلاق
        # (فشل CI #487/#488 حيث melt حاضر، وتخطٍّ محليًا
        # حيث غاب عن PATH).
        tight = a[620:900, 100:620]
        m = tight > 150
        if not m.any():
            return {"count": 0, "y_top": None, "max": float(tight.max())}
        ys, _xs = np.where(m)
        return {"count": int(m.sum()),
                "y_top": int(ys.min()) + 620,
                "max": float(tight.max())}

    def test_rendered_title_slides_fades_and_pulses(self):
        with tempfile.TemporaryDirectory() as tmp:
            video = os.path.join(tmp, "motion.mp4")
            self._render(video)
            # إطارات: 3 (0.10ث — أول الدخول)، 21 (0.70ث — وسط
            # الدخول)، 45 (1.50ث — ذروة النبضة)، 75 (2.50ث — ثبات).
            early = self._frame_stats(
                video, 3, os.path.join(tmp, "f-early.png"))
            mid = self._frame_stats(
                video, 21, os.path.join(tmp, "f-mid.png"))
            peak = self._frame_stats(
                video, 45, os.path.join(tmp, "f-peak.png"))
            hold = self._frame_stats(
                video, 75, os.path.join(tmp, "f-hold.png"))
            # تلاشٍ للداخل: أقصى سطوع يتصاعد 142 ← 254 ← 255.
            self.assertLess(early["max"], mid["max"])
            self.assertLessEqual(mid["max"], hold["max"])
            self.assertEqual(hold["max"], 255.0)
            # انزلاق للأعلى: أعلى النص يصعد (y تتناقص).
            self.assertIsNotNone(mid["y_top"])
            self.assertIsNotNone(hold["y_top"])
            self.assertGreater(mid["y_top"], hold["y_top"])
            # نبضة: ذروة 1.5ث (حجم 63) أكثر بكسلات ساطعة من
            # الثبات (حجم 58).
            self.assertGreater(peak["count"], hold["count"])
            # لا نص في الثلث العلوي أبدًا.
            for stats in (early, mid, peak, hold):
                if stats["y_top"] is not None:
                    self.assertGreaterEqual(stats["y_top"], 427)

    @staticmethod
    def _band_stats(video, frame_no, out):
        # بكسلات ساطعة (>150) في الثلث العلوي مقابل النطاق
        # الأوسط — لعنوان كامل 3 سطور.
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", video,
                        "-vf", "select='eq(n\\,%d)'" % frame_no,
                        "-frames:v", "1", out],
                       check=True, timeout=60)
        a = np.asarray(Image.open(out).convert("L"), dtype=float)
        top = (a[0:427, :] > 150).sum()
        mid = a[427:1112, :] > 150
        ys = None
        if mid.any():
            ys = np.where(mid)[0] + 427
        return {"top_count": int(top),
                "mid_count": int(mid.sum()),
                "mid_y_min": int(ys.min()) if ys is not None else None,
                "mid_y_max": int(ys.max()) if ys is not None else None}

    def test_rendered_full_title_stays_in_middle_band(self):
        with tempfile.TemporaryDirectory() as tmp:
            video = os.path.join(tmp, "motion-full.mp4")
            plan = hook_motion.full_title_motion_spec(
                FULL_TITLE, word_timings=S01_TIMINGS, keyword=KEYWORD)
            spec = hook_title.autofit_hook_title_spec(FULL_TITLE)
            self._render(video, spec=spec, plan=plan)
            # إطارات: 3 (0.10ث — أول الدخول)، 45 (1.50ث —
            # ذروة النبضة)، 75 (2.50ث — ثبات).
            early = self._band_stats(
                video, 3, os.path.join(tmp, "full-early.png"))
            peak = self._band_stats(
                video, 45, os.path.join(tmp, "full-peak.png"))
            hold = self._band_stats(
                video, 75, os.path.join(tmp, "full-hold.png"))
            # لا نص في الثلث العلوي أبدًا (0 بكسل ساطع).
            for stats in (early, peak, hold):
                self.assertEqual(stats["top_count"], 0)
            # العنوان ظاهر في النطاق الأوسط عند الثبات،
            # وكتلته 3 سطور (703–835) داخل [427، 1112].
            self.assertGreater(hold["mid_count"], 0)
            self.assertIsNotNone(hold["mid_y_min"])
            self.assertGreaterEqual(hold["mid_y_min"], 427)
            self.assertLessEqual(hold["mid_y_max"], 1112)
            # تلاشٍ للداخل: النطاق الأوسط أكثر سطوعًا عند
            # الثبات منه في أول الدخول.
            self.assertGreater(hold["mid_count"], early["mid_count"])


if __name__ == "__main__":
    unittest.main()
