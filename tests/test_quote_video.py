#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات مولّد فيديو الاقتباس (lib.quote_video).

تغطي: اشتقاق المدة من طول الاقتباس، قراءة الاقتباس برقمه من
البنك (ورفض رقم خارج النطاق والحالة المستخدمة)، حارس النطاق
الأوسط، الملاءمة التلقائية (أرضية 56 وتفضيل سطرين)، وتطبيع
النص — إضافة إلى فحص إطار واحد مولَّد (أبعاد، شريط تقدم،
بلا نص في الثلث العلوي).

تعمل بـ `python3 -m unittest tests.test_quote_video -v` من
~/workspace/studio/. بلا شبكة وبلا ريندر فيديو كامل — إطار
PIL واحد فقط في مجلد مؤقت.
"""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import quote_video
from lib.quote_video import QuoteVideoError

STUDIO_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORKSPACE_DIR = os.path.dirname(STUDIO_DIR)
REAL_BANK = os.path.join(
    WORKSPACE_DIR, "studio-work", "quotes-daily", "QUOTES-AR.md")

BANK_TEXT = """# بنك تجريبي

| # | النوع | السطر | المصدر | الحالة |
|---|---|---|---|---|
| 1 | عبرة | الصبر مفتاح الفرج. | مثل شعبي | غير مستخدم |
| 2 | حكمة | من جدّ وجد ومن زرع حصد ومن سار على الدرب وصل إلى مبتغاه أخيرًا. | مثل شعبي | مستخدم (نُشر 1 ديسمبر) |
| 3 | موعظة | لا يحتاج الإنسان أن يكون غنيًا ليغيّر حياة أحد. | الكيس الأسود | غير مستخدم |
"""


def _write_bank(tmpdir, text=BANK_TEXT, name="QUOTES-AR.md"):
    path = os.path.join(tmpdir, name)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return path


def _quote(number=1, text="الصبر مفتاح الفرج.", kind="عبرة"):
    return {"number": number, "kind": kind, "text": text,
            "source": "اختبار", "status": "غير مستخدم"}


class TestDuration(unittest.TestCase):
    def test_short_quote_six_seconds(self):
        for n in (1, 5, 8):
            self.assertEqual(
                quote_video.duration_for_word_count(n), 6)

    def test_mid_quote_seven_seconds(self):
        for n in (9, 10, 12):
            self.assertEqual(
                quote_video.duration_for_word_count(n), 7)

    def test_long_quote_eight_seconds(self):
        for n in (13, 14, 25):
            self.assertEqual(
                quote_video.duration_for_word_count(n), 8)

    def test_zero_or_negative_rejected(self):
        for n in (0, -3):
            with self.assertRaises(QuoteVideoError):
                quote_video.duration_for_word_count(n)

    def test_non_numeric_rejected(self):
        with self.assertRaises(QuoteVideoError):
            quote_video.duration_for_word_count("تسع")


class TestLoadQuote(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.bank = _write_bank(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_reads_quote_by_number(self):
        q = quote_video.load_quote(self.bank, 1)
        self.assertEqual(q["number"], 1)
        self.assertEqual(q["kind"], "عبرة")
        self.assertEqual(q["text"], "الصبر مفتاح الفرج.")
        self.assertEqual(q["source"], "مثل شعبي")
        self.assertEqual(q["status"], "غير مستخدم")

    def test_number_out_of_range_rejected(self):
        for bad in (0, 4, 30, 99, -1):
            with self.assertRaises(QuoteVideoError, msg="رقم %d" % bad):
                quote_video.load_quote(self.bank, bad)

    def test_used_quote_rejected(self):
        with self.assertRaises(QuoteVideoError):
            quote_video.load_quote(self.bank, 2)

    def test_missing_bank_rejected(self):
        with self.assertRaises(QuoteVideoError):
            quote_video.load_quote(
                os.path.join(self.tmp.name, "لا-يوجد.md"), 1)

    def test_real_bank_quote_five(self):
        # البنك الحقيقي خارج المستودع وحالته تتغير مع النشر اليومي:
        # غيابه (CI) تخطٍّ، وصيرورة الاقتباس «مستخدمًا» سلوك صحيح
        # يُتحقق منه بدل افتراض «غير مستخدم» للأبد.
        if not os.path.exists(REAL_BANK):
            self.skipTest("بنك الاقتباسات الحقيقي غير موجود")
        try:
            q = quote_video.load_quote(REAL_BANK, 5)
        except QuoteVideoError as e:
            self.assertIn("مستخدم", str(e))
            return
        self.assertEqual(q["kind"], "عبرة")
        self.assertEqual(
            q["text"],
            "لا يحتاج الإنسان أن يكون غنيًا ليغيّر حياة أحد.")
        self.assertEqual(q["source"], "الكيس الأسود")
        self.assertEqual(q["status"], "غير مستخدم")


class TestNormalize(unittest.TestCase):
    def test_dashes_become_arabic_comma(self):
        for dash in ("—", "–", "‐"):
            self.assertEqual(
                quote_video.normalize_quote_text("أ %s ب" % dash),
                "أ ، ب")

    def test_ellipsis_becomes_arabic_comma(self):
        self.assertEqual(
            quote_video.normalize_quote_text("الأمانة أغلى… ومن ردّها"),
            "الأمانة أغلى، ومن ردّها")

    def test_percent_becomes_arabic_percent(self):
        self.assertIn("٪", quote_video.normalize_quote_text("نسبة 50%"))
        self.assertNotIn(
            "%", quote_video.normalize_quote_text("نسبة 50%"))

    def test_ascii_quotes_become_arabic_quotes(self):
        out = quote_video.normalize_quote_text("قال 'نعم' ثم 'لا'")
        self.assertEqual(out, "قال «نعم» ثم «لا»")

    def test_clean_text_unchanged(self):
        text = "لا يحتاج الإنسان أن يكون غنيًا ليغيّر حياة أحد."
        self.assertEqual(quote_video.normalize_quote_text(text), text)


class TestMiddleGuard(unittest.TestCase):
    def _spec(self, **over):
        spec = {"y0": 732, "y1": 1189, "lines": ["سطر واحد"],
                "fontsize": 96, "duration_seconds": 7,
                "render_text": "نص سليم"}
        spec.update(over)
        return spec

    def test_valid_spec_passes(self):
        self.assertEqual(
            quote_video.validate_quote_spec(self._spec()), [])

    def test_top_third_rejected(self):
        problems = quote_video.validate_quote_spec(
            self._spec(y0=639, y1=1100))
        self.assertTrue(any("الثلث العلوي" in p for p in problems))

    def test_bottom_overflow_rejected(self):
        problems = quote_video.validate_quote_spec(
            self._spec(y0=1200, y1=1681))
        self.assertTrue(any("1680" in p for p in problems))

    def test_build_spec_stays_in_middle(self):
        spec = quote_video.build_quote_spec(_quote(
            3, "لا يحتاج الإنسان أن يكون غنيًا ليغيّر حياة أحد."))
        self.assertGreaterEqual(spec["y0"], quote_video.MIDDLE_TOP)
        self.assertLessEqual(spec["y1"], quote_video.MIDDLE_BOTTOM)
        self.assertEqual(spec["duration_seconds"], 7)
        self.assertEqual(spec["frames"], 210)


class TestAutofit(unittest.TestCase):
    def test_two_lines_preferred_over_three(self):
        size, lines = quote_video.autofit_lines(
            "لا يحتاج الإنسان أن يكون غنيًا ليغيّر حياة أحد.")
        self.assertEqual(len(lines), 2)
        self.assertGreaterEqual(size, 56)

    def test_short_quote_one_line_at_start_size(self):
        size, lines = quote_video.autofit_lines("الصبر مفتاح الفرج.")
        self.assertEqual(lines, ["الصبر مفتاح الفرج."])
        self.assertEqual(size, quote_video.AUTOFIT_START_SIZE)

    def test_floor_never_below_56(self):
        # 25 كلمة — أطول حد مسموح في البنك — يجب أن يتسع
        # عند الأرضية أو يُرفَض، لا أن ينزل دون 56 أبدًا.
        text = ("كلمة " * 24 + "نهاية.").strip()
        try:
            size, lines = quote_video.autofit_lines(text)
        except QuoteVideoError:
            return  # الرفض عند الأرضية سلوك صحيح أيضًا
        self.assertGreaterEqual(size, quote_video.AUTOFIT_MIN_SIZE)
        self.assertLessEqual(len(lines), quote_video.MAX_LINES)

    def test_unfittable_text_rejected_not_shrunk(self):
        text = ("كلمةطويلةجدًاجدًا " * 30).strip()
        with self.assertRaises(QuoteVideoError):
            quote_video.autofit_lines(text)

    def test_empty_text_rejected(self):
        with self.assertRaises(QuoteVideoError):
            quote_video.autofit_lines("   ")

    def test_start_below_floor_rejected(self):
        with self.assertRaises(QuoteVideoError):
            quote_video.autofit_lines("نص قصير", start_size=40,
                                      min_size=56)


class TestFrameRender(unittest.TestCase):
    def test_mid_frame_dimensions_and_progress(self):
        spec = quote_video.build_quote_spec(_quote(
            3, "لا يحتاج الإنسان أن يكون غنيًا ليغيّر حياة أحد."))
        bg = quote_video.fallback_background()
        bg = quote_video.apply_readability(bg)
        layer = quote_video.build_text_layer(spec)
        self.assertEqual(bg.size, (quote_video.WIDTH,
                                   quote_video.HEIGHT))
        self.assertEqual(layer.size, (quote_video.WIDTH,
                                      quote_video.HEIGHT))
        mid = quote_video.render_frame(
            spec, bg, layer, spec["frames"] // 2)
        self.assertEqual(mid.size, (quote_video.WIDTH,
                                    quote_video.HEIGHT))
        # شريط التقدم في المنتصف: ذهبي حتى نصف العرض تقريبًا.
        y = quote_video.HEIGHT - 24
        gold_px = mid.getpixel((quote_video.WIDTH // 4, y))
        self.assertEqual(gold_px, quote_video.GOLD)
        black_px = mid.getpixel((quote_video.WIDTH - 10, y))
        self.assertEqual(black_px, (0, 0, 0))
        # أول إطار: شريط التقدم ذهبيه صفر (أسود كامل).
        first = quote_video.render_frame(spec, bg, layer, 0)
        self.assertEqual(first.getpixel((10, y)), (0, 0, 0))

    def test_cover_fit_keeps_frame_full(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "wide.jpg")
            Image.new("RGB", (1920, 1280), (200, 30, 30)).save(src)
            bg = quote_video.cover_fit_background(src)
            self.assertEqual(bg.size, (quote_video.WIDTH,
                                       quote_video.HEIGHT))


class TestFramesDirFingerprint(unittest.TestCase):
    """انحدار 15 ديسمبر 2026: إطارات أمس في مجلد مشترك
    خرجت نسخة مطابقة لفيديو اليوم."""

    def _seed(self, frames_dir, count):
        os.makedirs(frames_dir, exist_ok=True)
        for i in range(count):
            with open(os.path.join(
                    frames_dir, "frame_%04d.png" % i), "wb") as fh:
                fh.write(b"old")

    def test_new_fingerprint_clears_stale_frames(self):
        with tempfile.TemporaryDirectory() as tmp:
            frames = os.path.join(tmp, "frames")
            self._seed(frames, 5)
            quote_video.prepare_frames_dir(frames, "quote-8", 5)
            # لا بصمة سابقة: الإطارات القديمة تُمسح كلها.
            self.assertEqual(
                [n for n in os.listdir(frames)
                 if n.startswith("frame_")], [])
            self._seed(frames, 5)
            quote_video.prepare_frames_dir(frames, "quote-9", 5)
            self.assertEqual(
                [n for n in os.listdir(frames)
                 if n.startswith("frame_")], [])

    def test_same_fingerprint_keeps_frames_for_resume(self):
        with tempfile.TemporaryDirectory() as tmp:
            frames = os.path.join(tmp, "frames")
            quote_video.prepare_frames_dir(frames, "quote-9", 5)
            self._seed(frames, 7)
            quote_video.prepare_frames_dir(frames, "quote-9", 5)
            kept = sorted(n for n in os.listdir(frames)
                          if n.startswith("frame_"))
            # الخمسة المطلوبة تبقى للاستئناف، والزائد يُمسح.
            self.assertEqual(len(kept), 5)
            self.assertEqual(kept[-1], "frame_0004.png")


if __name__ == "__main__":
    unittest.main()
