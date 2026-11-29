#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات محرك النص العربي (lib.arabic_text) — جولة أنماط AlphaCLI.

النمطان 4.9 (تشكيل عربي + BiDi كمحرك أصلي، اختبارات RTL صريحة)
و4.13 (اقتطاع على حدود الأحرف لا البايتات) من
~/workspace/studio-work/alphacli-survey/REPORT-AR.md.

تعمل بـ `python3 -m unittest tests.test_arabic_text -v` من
~/workspace/studio/. بلا شبكة وبلا ملفات حقيقية، عدا اختبار
بطاقة الحكم الذي يولّد PNG في مجلد مؤقت.
"""
import os
import sys
import tempfile
import unicodedata
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import arabic_text
from lib import errors
from lib import html_to_md

FSI = "\u2068"
PDI = "\u2069"


def _cut_is_clean(original, out):
    """هل القطع ``out`` من ``original`` على حد غرافيم سليم؟

    بادئة حقيقية، لا تنتهي بـ ZWJ معلّق، والحرف التالي في
    الأصل (إن وُجد) ليس مما يلتصق بالسابق (علامة تشكيل، محدد
    تنويع، معدِّل، keycap، أو ثاني مؤشر إقليمي). ملاحظة: انتهاء
    النص بعلامة تشكيل ليس عيبًا بذاته («بَ» غرافيم كامل ينتهي
    بفتحة) — العيب أن تكون العلامة يتيمة بلا قاعدة.
    """
    if original[:len(out)] != out:
        return False
    if not out:
        return True
    if out[-1] == "\u200d":
        return False
    if len(out) == len(original):
        return True
    nxt = original[len(out)]
    if unicodedata.combining(nxt):
        return False
    if unicodedata.category(nxt) in ("Mn", "Me", "Mc"):
        return False
    if ord(nxt) in range(0xFE00, 0xFE10):
        return False
    if ord(nxt) in range(0x1F3FB, 0x1F400):
        return False
    if nxt == "\u20e3":
        return False
    if (ord(nxt) in range(0x1F1E6, 0x1F200)
            and ord(out[-1]) in range(0x1F1E6, 0x1F200)):
        return False
    return True


class TestNormalizeForRender(unittest.TestCase):
    def test_hyphen_in_arabic_becomes_arabic_comma(self):
        out = arabic_text.normalize_for_render("قصة - عبرة")
        self.assertNotIn("-", out)
        self.assertIn("،", out)

    def test_em_and_en_dash_become_arabic_comma(self):
        out = arabic_text.normalize_for_render("قال — ثم سكت – ومضى")
        self.assertNotIn("—", out)
        self.assertNotIn("–", out)
        self.assertEqual(out.count("،"), 2)

    def test_ellipsis_becomes_ascii_dots(self):
        out = arabic_text.normalize_for_render("انتظر… ثم جاء")
        self.assertNotIn("…", out)
        self.assertIn("...", out)

    def test_hyphen_inside_date_and_latin_token_preserved(self):
        # الواصلة داخل رمز (تاريخ/كلمة لاتينية) جزء من الرمز لا
        # فاصل نثري — تُحفظ.
        out = arabic_text.normalize_for_render("التاريخ 2026-11-29")
        self.assertIn("2026-11-29", out)
        out = arabic_text.normalize_for_render("كلمة well-known هنا")
        self.assertIn("well-known", out)

    def test_presentation_forms_become_logical_text(self):
        out = arabic_text.normalize_for_render("ﻻ تنس ﷲ")
        self.assertNotIn("ﻻ", out)
        self.assertNotIn("ﷲ", out)
        self.assertIn("لا", out)
        self.assertIn("الله", out)

    def test_bom_removed(self):
        out = arabic_text.normalize_for_render("\ufeffقصة")
        self.assertNotIn("\ufeff", out)

    def test_replacement_char_kept_visible(self):
        # U+FFFD علامة تلف ترميز — تُترك لتُرى لا لتُخفى.
        out = arabic_text.normalize_for_render("قصة \ufffd جميلة")
        self.assertIn("\ufffd", out)

    def test_empty_and_none(self):
        self.assertEqual(arabic_text.normalize_for_render(""), "")
        self.assertEqual(arabic_text.normalize_for_render(None), "")

    def test_pure_latin_mostly_unchanged(self):
        out = arabic_text.normalize_for_render("Hello world")
        self.assertEqual(out, "Hello world")


class TestIsolateLatinSpans(unittest.TestCase):
    def test_url_in_mixed_sentence_isolated(self):
        out = arabic_text.isolate_latin_spans(
            "قصة https://example.com/x اليوم")
        self.assertIn(FSI + "https://example.com/x" + PDI, out)
        self.assertTrue(out.startswith("قصة "))
        self.assertTrue(out.endswith(" اليوم"))

    def test_trailing_punctuation_stays_outside_isolate(self):
        out = arabic_text.isolate_latin_spans(
            "اقرأ https://example.com/x. ثم عد")
        self.assertIn(FSI + "https://example.com/x" + PDI + ".", out)

    def test_file_path_isolated(self):
        out = arabic_text.isolate_latin_spans(
            "افتح /usr/share/fonts/x.ttf ثم أكمل")
        self.assertIn(FSI + "/usr/share/fonts/x.ttf" + PDI, out)

    def test_code_span_isolated(self):
        out = arabic_text.isolate_latin_spans("شغّل `make test` الآن")
        self.assertIn(FSI + "`make test`" + PDI, out)

    def test_url_inside_code_span_not_double_wrapped(self):
        out = arabic_text.isolate_latin_spans(
            "راجع `https://example.com/x` الآن")
        self.assertEqual(out.count(FSI), 1)
        self.assertEqual(out.count(PDI), 1)

    def test_already_isolated_not_double_wrapped(self):
        once = arabic_text.isolate_latin_spans(
            "قصة https://example.com/x اليوم")
        twice = arabic_text.isolate_latin_spans(once)
        self.assertEqual(once, twice)
        self.assertEqual(twice.count(FSI), 1)

    def test_plain_arabic_unchanged(self):
        text = "قصة جميلة عن الصبر"
        self.assertEqual(arabic_text.isolate_latin_spans(text), text)

    def test_arabic_slash_not_a_path(self):
        # شرطة مفردة بين كلمتين عربيتين ليست مسار ملفات.
        text = "اليوم/غدًا نلتقي"
        self.assertEqual(arabic_text.isolate_latin_spans(text), text)


class TestTruncateChars(unittest.TestCase):
    def test_arabic_truncates_on_char_boundary(self):
        out = arabic_text.truncate_chars("قصص وعبر جميلة", 5)
        self.assertEqual(out, "قصص و")
        self.assertLessEqual(len(out), 5)

    def test_does_not_orphan_combining_mark(self):
        # "بَ" غرافيم واحد من حرفين؛ حد 5 لا يتسع له بعد "قصة ".
        text = "قصة بَجميلة"
        out = arabic_text.truncate_chars(text, 5)
        self.assertEqual(out, "قصة ")
        self.assertTrue(_cut_is_clean(text, out))
        # والحد 6 يتسع له كاملًا.
        out = arabic_text.truncate_chars(text, 6)
        self.assertEqual(out, "قصة بَ")
        self.assertTrue(_cut_is_clean(text, out))

    def test_zwj_sequence_not_split(self):
        family = "👨‍👩‍👧"  # تسلسل ZWJ من 5 نقاط شفرة
        out = arabic_text.truncate_chars("a" + family + "b", 3)
        self.assertEqual(out, "a")
        out = arabic_text.truncate_chars("a" + family + "b", 6)
        self.assertEqual(out, "a" + family)

    def test_flag_not_split(self):
        out = arabic_text.truncate_chars("🇪🇬xx", 1)
        self.assertEqual(out, "")
        out = arabic_text.truncate_chars("🇪🇬xx", 2)
        self.assertEqual(out, "🇪🇬")

    def test_short_text_unchanged(self):
        self.assertEqual(arabic_text.truncate_chars("قصة", 10), "قصة")

    def test_ellipsis_reserves_room(self):
        out = arabic_text.truncate_chars("abcdefgh", 5, ellipsis="...")
        self.assertEqual(out, "ab...")
        self.assertLessEqual(len(out), 5)

    def test_ellipsis_not_added_when_text_fits(self):
        out = arabic_text.truncate_chars("abc", 10, ellipsis="...")
        self.assertEqual(out, "abc")

    def test_zero_max_chars(self):
        self.assertEqual(arabic_text.truncate_chars("قصة", 0), "")

    def test_negative_max_chars_raises(self):
        with self.assertRaises(ValueError):
            arabic_text.truncate_chars("قصة", -1)

    def test_non_string_raises(self):
        with self.assertRaises(TypeError):
            arabic_text.truncate_chars(b"abc", 2)

    def test_result_is_valid_utf8(self):
        # كل اقتطاع على أي حد يجب أن يبقى UTF-8 سليمًا وعلى
        # حد غرافيم.
        text = "قصّة بَجميلة 👨‍👩‍👧 🇪🇬 café"
        for limit in range(0, len(text) + 1):
            out = arabic_text.truncate_chars(text, limit)
            out.encode("utf-8")
            self.assertTrue(_cut_is_clean(text, out),
                            "limit=%d out=%r" % (limit, out))


class TestDetectTextLang(unittest.TestCase):
    def test_arabic(self):
        self.assertEqual(arabic_text.detect_text_lang("قصة جميلة"), "ar")

    def test_english(self):
        self.assertEqual(arabic_text.detect_text_lang("Hello"), "en")

    def test_mixed(self):
        self.assertEqual(
            arabic_text.detect_text_lang("قصة story جميلة"), "mixed")

    def test_other(self):
        self.assertEqual(arabic_text.detect_text_lang("12345"), "other")
        self.assertEqual(arabic_text.detect_text_lang(""), "other")


class TestCheckRtl(unittest.TestCase):
    def test_arabic_line_starting_with_digit_flagged(self):
        issues = arabic_text.check_rtl("3 قصص جميلة")
        kinds = [i["kind"] for i in issues]
        self.assertIn("bidi_start", kinds)

    def test_arabic_line_starting_with_latin_flagged(self):
        issues = arabic_text.check_rtl(
            "Facebook قصة جميلة عن الصبر والشجاعة")
        kinds = [i["kind"] for i in issues]
        self.assertIn("bidi_start", kinds)

    def test_pure_english_line_not_flagged(self):
        self.assertEqual(arabic_text.check_rtl("Hello world"), [])

    def test_latin_dominant_mixed_line_not_flagged(self):
        # مختلط غالب لاتينيًا يبدأ بكلمة إنجليزية بلا خلل.
        self.assertEqual(
            arabic_text.check_rtl("Hello world قصة"), [])

    def test_orphan_function_word_flagged(self):
        issues = arabic_text.check_rtl("قصة في\nاليوم جميل")
        kinds = [i["kind"] for i in issues]
        self.assertIn("wrap_orphan_function_word", kinds)
        self.assertEqual(issues[0]["line_no"], 1)

    def test_orphan_on_last_line_not_flagged(self):
        self.assertEqual(
            arabic_text.check_rtl("اليوم جميل في"), [])

    def test_highlight_split_flagged(self):
        issues = arabic_text.check_rtl(
            r"قصة {\c&HFF0000&}حمراء{\r} جميلة")
        kinds = [i["kind"] for i in issues]
        self.assertIn("rtl_highlight_split", kinds)

    def test_highlight_split_in_english_not_flagged(self):
        self.assertEqual(
            arabic_text.check_rtl(r"Hello {\c&HFF0000&}red{\r} world"),
            [])

    def test_presentation_form_flagged(self):
        issues = arabic_text.check_rtl("قصة ﻻ جميلة")
        kinds = [i["kind"] for i in issues]
        self.assertIn("presentation_form", kinds)

    def test_replacement_char_flagged(self):
        issues = arabic_text.check_rtl("قصة \ufffd جميلة")
        kinds = [i["kind"] for i in issues]
        self.assertIn("replacement_char", kinds)

    def test_clean_arabic_line_is_clean(self):
        self.assertEqual(
            arabic_text.check_rtl("قصة جميلة عن الصبر"), [])

    def test_issue_shape(self):
        issues = arabic_text.check_rtl("3 قصص")
        self.assertEqual(set(issues[0].keys()),
                         {"line_no", "kind", "detail"})


class TestPatchedTruncationCallSites(unittest.TestCase):
    def test_errors_original_never_splits_grapheme(self):
        # lib/errors.py: حقل original يُقتطع بـ truncate_chars.
        long_text = ("خطأ في قصة بَجميلة 👨‍👩‍👧 " * 400)
        result = errors.explain_error(long_text)
        original = result["original"]
        self.assertLessEqual(len(original), 4000)
        self.assertTrue(_cut_is_clean(long_text, original))
        original.encode("utf-8")

    def test_html_to_md_truncation_never_splits_grapheme(self):
        # lib/html_to_md.py: القطع عند max_chars واعٍ للغرافيم.
        html = "<p>" + "قصّة بَجميلة " * 500 + "</p>"
        full = html_to_md.html_to_markdown(html)
        out = html_to_md.html_to_markdown(html, max_chars=100)
        self.assertIn("مُقتطع", out)
        body = out.split("<!--")[0].rstrip()
        self.assertTrue(_cut_is_clean(full, body))
        out.encode("utf-8")


class TestQuoteCardNormalization(unittest.TestCase):
    def test_make_card_routes_text_through_normalize(self):
        import make_quote_cards
        seen = []
        real = make_quote_cards.normalize_for_render

        def recording(text):
            seen.append(text)
            return real(text)

        make_quote_cards.normalize_for_render = recording
        try:
            with tempfile.TemporaryDirectory() as tmp:
                out_path = os.path.join(tmp, "card.png")
                make_quote_cards.make_card(
                    "عبرة", "قصة — جميلة…", out_path,
                    source="مصدر – قديم")
                self.assertIn("قصة — جميلة…", seen)
                self.assertIn("مصدر – قديم", seen)
                self.assertTrue(os.path.isfile(out_path))
        finally:
            make_quote_cards.normalize_for_render = real

    def test_make_card_renders_with_bad_glyphs(self):
        # توليد فعلي: نص فيه — و… يجب أن ينتج بطاقة 720×1280
        # سليمة (بلا استثناء من الخط).
        import make_quote_cards
        from PIL import Image
        with tempfile.TemporaryDirectory() as tmp:
            out_path = os.path.join(tmp, "card.png")
            make_quote_cards.make_card(
                "عبرة", "قصة — جميلة… والصبر مفتاح", out_path)
            with Image.open(out_path) as img:
                self.assertEqual(img.size, (720, 1280))


class TestCliEntryPoint(unittest.TestCase):
    def test_main_normalize(self):
        import io
        from contextlib import redirect_stdout
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = arabic_text.main(["--normalize", "قصة — جميلة…"])
        self.assertEqual(rc, 0)
        self.assertNotIn("—", buf.getvalue())
        self.assertNotIn("…", buf.getvalue())

    def test_main_check_clean_returns_zero(self):
        rc = arabic_text.main(["--check", "قصة جميلة عن الصبر"])
        self.assertEqual(rc, 0)

    def test_main_check_flagged_returns_one(self):
        rc = arabic_text.main(["--check", "3 قصص جميلة"])
        self.assertEqual(rc, 1)


if __name__ == "__main__":
    unittest.main()
