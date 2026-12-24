#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات قوالب الكابشن لكل منصة — جولة Hermes (v0.1.66).

حتمية بلا شبكة وبلا عشوائية وبلا اعتماد على زمن.
"""
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import caption_check as check_lib
from lib import caption_templates as templates
from lib import publish
from lib import social_publish as sp
from lib.supertonic_voice import DISCLOSURE_LINE

TITLE = "رجلٌ باع كل شيء ليشتري بيتًا قديمًا"
CAPTION = (
    "في قرية صغيرة على أطراف الوادي، عاش رجل فقير يعمل حارسًا "
    "لمخزن قديم، وكان يحلم ببيت صغير يجمع فيه أولاده. وبعد سنوات "
    "من الادخار، باع كل ما يملك ليشتري بيتًا قديمًا مهجورًا على "
    "طرف القرية. وفي أول ليلة له في البيت، سمع صوت طرق خافت يأتي "
    "من تحت الأرضية الخشبية. رفع لوحًا من الخشب فوجد صندوقًا "
    "صغيرًا مغلقًا بقفل صدئ، وبداخله رسالة بخط صاحب البيت الأول. "
    "قرأ الرسالة فتغير وجهه، وعرف أن البيت يخفي سرًا لم يعرفه "
    "أحد منذ خمسين سنة.")
MORAL = "من ترك شيئًا لله عوّضه الله خيرًا منه"
PART_TAG = "الجزء الأول"


def _mp4(td):
    path = os.path.join(td, "v.mp4")
    Path(path).write_bytes(b"fake")
    return path


class TestRenderPlatformCaption(unittest.TestCase):
    def test_unknown_platform_raises_arabic(self):
        with self.assertRaises(templates.CaptionTemplateError) as cm:
            templates.render_platform_caption("instagram", TITLE,
                                              CAPTION)
        msg = str(cm.exception)
        self.assertIn("منصة غير معروفة", msg)
        self.assertIn("instagram", msg)

    def test_dilemma_formula_never_rendered(self):
        # حذف نهائي 2026-12-17: معامل dilemma وسطر الصيغة في
        # المدخلات لا يصلان لأي منصة، والبداية عنوان/عبرة.
        for platform in ("facebook", "youtube", "tiktok"):
            text = templates.render_platform_caption(
                platform, TITLE + " — اكتب 1 أو 2",
                "اكتب 1 أو 2 👇 1: زيّه — 2: غيره\n" + CAPTION,
                moral=MORAL, dilemma="اكتب 1 أو 2 👇")
            self.assertNotIn("اكتب 1 أو 2", text, platform)
            self.assertTrue(text.startswith(TITLE), platform)
        yt = publish.build_youtube_description(
            TITLE, CAPTION, moral=MORAL,
            dilemma="اكتب 1 أو 2 👇 1: زيّه — 2: غيره")
        self.assertTrue(yt.startswith(TITLE))
        self.assertNotIn("اكتب 1 أو 2", yt)

    def test_tiktok_save_prompt_always_once(self):
        # بند 37: محفز الحفظ في القالب نفسه (غاب يدويًا 4 أيام
        # والحفظ صفر في أحدث 6) — مرة واحدة دائمًا، بلا تكرار
        # إن حمله المدخل، وفي السطر الثاني مباشرة بعد الهوك
        # لا بعد الملخص والعبرة (قياس 23 ديسمبر: صفر حفظ
        # ثاني يوم والسطر رابع/خامس في أحدث 3).
        cases = ((TITLE, CAPTION, MORAL, PART_TAG),
                 (TITLE, "قصة قصيرة.", "", None),
                 ("", "أول جملة هنا. وباقي القصة.", MORAL, None),
                 (TITLE, "احفظ القصة دي وارجع لها. " + CAPTION,
                  MORAL, None))
        for title, caption, moral, part in cases:
            text = templates.render_platform_caption(
                "tiktok", title, caption, moral=moral,
                part_tag=part)
            self.assertEqual(text.count("احفظ القصة دي"), 1)
            self.assertIn("احفظ القصة دي",
                          text.splitlines()[1])
            self.assertLess(text.index("احفظ القصة دي"),
                            text.index("#قصص_وعبر"))

    def test_templates_differ_in_hook_length_and_cta(self):
        """القوالب الثلاثة ليست ثلاث نسخ من نص واحد."""
        fb = templates.render_platform_caption(
            "facebook", TITLE, CAPTION, moral=MORAL, part_tag=PART_TAG)
        yt = templates.render_platform_caption(
            "youtube", TITLE, CAPTION, moral=MORAL, part_tag=PART_TAG)
        tt = templates.render_platform_caption(
            "tiktok", TITLE, CAPTION, moral=MORAL, part_tag=PART_TAG)
        # نصوص مختلفة تمامًا لا نسخة واحدة مكررة.
        self.assertNotEqual(fb, yt)
        self.assertNotEqual(fb, tt)
        self.assertNotEqual(yt, tt)
        # الهوك: TikTok يبدأ بالعنوان كهوك أول سطر.
        self.assertEqual(tt.splitlines()[0], TITLE)
        # الطول: TikTok قصير (مقتطف) ثم فيسبوك ثم يوتيوب الأطول.
        self.assertLess(len(tt), len(fb))
        self.assertLess(len(fb), len(yt))
        # الدعوة: لكل منصة دعوتها — ولا دعوة منصة في قالب أخرى.
        self.assertIn("ابعتها في رسائل الصفحة", fb)
        self.assertIn("اشترك في القناة", yt)
        self.assertIn(publish.PAGE_URL, yt)
        self.assertIn(templates.TIKTOK_DILEMMA_QUESTION, tt)
        self.assertNotIn("ابعتها في رسائل الصفحة", tt)
        self.assertNotIn("ابعتها في رسائل الصفحة", yt)
        self.assertNotIn("اشترك في القناة", tt)
        self.assertNotIn(publish.PAGE_URL, tt)
        # TikTok: أبدًا بوابة متابعة وأبدًا قمع تعليق-بكلمة-مفتاحية.
        self.assertNotIn("متابعة", tt)
        self.assertNotIn("تابع", tt)
        self.assertNotIn("اكتب", tt)

    def test_each_template_within_platform_limit(self):
        cases = (("facebook", templates.FB_CAPTION_LIMIT),
                 ("youtube", templates.YT_DESC_LIMIT),
                 ("tiktok", templates.TIKTOK_CAPTION_LIMIT))
        for platform, limit in cases:
            text = templates.render_platform_caption(
                platform, TITLE, CAPTION, moral=MORAL,
                part_tag=PART_TAG, ai_voice=True)
            self.assertLessEqual(len(text), limit, platform)

    def test_check_caption_clean_on_all_three(self):
        for platform in templates.PLATFORMS:
            text = templates.render_platform_caption(
                platform, TITLE, CAPTION, moral=MORAL,
                part_tag=PART_TAG, ai_voice=True)
            result = check_lib.check_caption(text)
            self.assertTrue(result["ok"], (platform, result["issues"]))
            self.assertEqual(result["issues"], [])

    def test_disclosure_line_preserved_verbatim(self):
        for platform in templates.PLATFORMS:
            with_voice = templates.render_platform_caption(
                platform, TITLE, CAPTION, moral=MORAL,
                ai_voice=True)
            self.assertIn(DISCLOSURE_LINE, with_voice, platform)
            self.assertEqual(with_voice.count(DISCLOSURE_LINE), 1,
                             platform)
            without_voice = templates.render_platform_caption(
                platform, TITLE, CAPTION, moral=MORAL,
                ai_voice=False)
            self.assertNotIn(DISCLOSURE_LINE, without_voice, platform)
            # أبدًا Piper — الإفصاح Supertonic فقط.
            self.assertNotIn("Piper", with_voice, platform)

    def test_facebook_matches_build_caption_byte_identical(self):
        cases = [
            (TITLE, CAPTION, "", None, False),
            (TITLE, CAPTION, MORAL, PART_TAG, True),
            ("", CAPTION, "", None, False),
            ("عنوان فقط", "", "", "الجزء الثاني", True),
        ]
        for title, caption, moral, part_tag, ai_voice in cases:
            rendered = templates.render_platform_caption(
                "facebook", title, caption, moral=moral,
                part_tag=part_tag, ai_voice=ai_voice)
            built = publish.build_caption(title, caption,
                                          part_tag=part_tag,
                                          ai_voice=ai_voice)
            self.assertEqual(rendered, built)

    def test_youtube_matches_build_youtube_description(self):
        rendered = templates.render_platform_caption(
            "youtube", TITLE, CAPTION, moral=MORAL, ai_voice=True)
        built = publish.build_youtube_description(
            TITLE, CAPTION, moral=MORAL, ai_voice=True)
        self.assertEqual(rendered, built)

    def test_overflow_errors_are_arabic(self):
        with self.assertRaises(templates.CaptionTemplateError) as cm:
            templates.render_platform_caption("facebook", "t",
                                              "x" * 2000)
        self.assertIn("1024", str(cm.exception))
        with self.assertRaises(templates.CaptionTemplateError) as cm:
            templates.render_platform_caption("youtube", "t",
                                              "x" * 6000)
        self.assertIn("5000", str(cm.exception))
        with self.assertRaises(templates.CaptionTemplateError) as cm:
            templates.render_platform_caption("tiktok", "x" * 3000,
                                              CAPTION)
        self.assertIn("2200", str(cm.exception))
        # build_caption المُفوَّض ما زال يرفع PublishError.
        with self.assertRaises(publish.PublishError):
            publish.build_caption("t", "x" * 2000)

    def test_render_all_returns_three_matching_templates(self):
        all_templates = templates.render_all(
            TITLE, CAPTION, moral=MORAL, part_tag=PART_TAG,
            ai_voice=True)
        self.assertEqual(set(all_templates), {"facebook", "youtube",
                                              "tiktok"})
        for platform in templates.PLATFORMS:
            self.assertEqual(
                all_templates[platform],
                templates.render_platform_caption(
                    platform, TITLE, CAPTION, moral=MORAL,
                    part_tag=PART_TAG, ai_voice=True))

    def test_tiktok_hook_without_title_uses_first_sentence(self):
        text = templates.render_platform_caption("tiktok", "",
                                                 CAPTION)
        self.assertTrue(text.startswith("في قرية صغيرة على أطراف "
                                       "الوادي"))
        # المقتطف القصير: أقصر من النص الكامل.
        self.assertLess(len(text), len(CAPTION))

    def test_constants_mirror_publish_and_social_publish(self):
        self.assertEqual(templates.FB_CAPTION_LIMIT,
                         publish.FB_CAPTION_LIMIT)
        self.assertEqual(templates.YT_DESC_LIMIT,
                         publish.YT_DESC_LIMIT)
        self.assertEqual(templates.TIKTOK_CAPTION_LIMIT,
                         sp.TIKTOK_TITLE_LIMIT)
        self.assertEqual(templates.HASHTAGS, publish.HASHTAGS)
        self.assertEqual(templates.PAGE_URL, publish.PAGE_URL)


class TestSocialPayloadTemplate(unittest.TestCase):
    def test_default_build_social_payload_unchanged(self):
        with tempfile.TemporaryDirectory() as td:
            video = _mp4(td)
            default = sp.build_social_payload("tiktok", video, TITLE,
                                              CAPTION)
            explicit = sp.build_social_payload(
                "tiktok", video, TITLE, CAPTION,
                caption_template=None)
            self.assertEqual(default, explicit)
            ig_default = sp.build_social_payload(
                "instagram", video, TITLE, CAPTION, "123456789")
            ig_explicit = sp.build_social_payload(
                "instagram", video, TITLE, CAPTION, "123456789",
                caption_template=None)
            self.assertEqual(ig_default, ig_explicit)

    def test_tiktok_template_payload_uses_tiktok_template(self):
        with tempfile.TemporaryDirectory() as td:
            video = _mp4(td)
            payload = sp.build_social_payload(
                "tiktok", video, TITLE, CAPTION,
                caption_template="tiktok")
            expected = templates.render_platform_caption(
                "tiktok", TITLE, CAPTION)
            self.assertEqual(payload["body"]["post_info"]["title"],
                             expected)
            default = sp.build_social_payload("tiktok", video, TITLE,
                                              CAPTION)
            self.assertNotEqual(
                payload["body"]["post_info"]["title"],
                default["body"]["post_info"]["title"])
            # بقية الحمولة كما هي (نفس الفيديو ونفس خطوات الرفع).
            self.assertEqual(payload["upload"],
                             default["upload"])

    def test_unknown_template_raises_arabic(self):
        with tempfile.TemporaryDirectory() as td:
            video = _mp4(td)
            with self.assertRaises(sp.SocialPublishError) as cm:
                sp.build_social_payload("tiktok", video, TITLE,
                                        CAPTION,
                                        caption_template="facebook")
            self.assertIn("قالب الكابشن غير معروف",
                          str(cm.exception))

    def test_template_on_instagram_raises_arabic(self):
        with tempfile.TemporaryDirectory() as td:
            video = _mp4(td)
            with self.assertRaises(sp.SocialPublishError) as cm:
                sp.build_social_payload("instagram", video, TITLE,
                                        CAPTION, "123456789",
                                        caption_template="tiktok")
            self.assertIn("إنستغرام", str(cm.exception))

    def test_tiktok_init_payload_accepts_ready_text(self):
        with tempfile.TemporaryDirectory() as td:
            video = _mp4(td)
            payload = sp.tiktok_init_payload(video, TITLE, CAPTION,
                                             text="نص جاهز")
            self.assertEqual(payload["body"]["post_info"]["title"],
                             "نص جاهز")
            # بلا نص جاهز: السلوك الحالي (عنوان + كابشن).
            payload2 = sp.tiktok_init_payload(video, TITLE, CAPTION)
            self.assertEqual(payload2["body"]["post_info"]["title"],
                             TITLE + "\n" + CAPTION)


if __name__ == "__main__":
    unittest.main()
