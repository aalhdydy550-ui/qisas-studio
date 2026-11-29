#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""قوالب كابشن لكل منصة — جولة Hermes (v0.1.66)، المرحلة 2.

قالب واحد لكل منصة (فيسبوك/يوتيوب/TikTok) يولَّد من المقطع نفسه
(عنوان + نص + عبرة اختيارية)، بهوك وطول ودعوة مختلفة لكل منصة.
Instagram خارج النطاق في هذه الجولة — يبقى على النص المشترك
الحالي (انظر خطة Hermes §8).

- فيسبوك: عنوان + نص + دعوة لطيفة لرسائل الصفحة (نفس سطر
  `lib.publish.build_caption` الحالي) + وسمات؛ حد 1024 حرفًا.
- يوتيوب: هوك (العنوان) + ملخص + سطر عبرة + دعوة اشتراك +
  رابط فيسبوك + وسمات؛ حد 5000 حرف.
- TikTok: كابشن قصير يبدأ بالهوك (العنوان)، ثم مقتطف قصير من
  النص، ثم سؤال معضلة لطيف كدعوة — أبدًا بوابة متابعة، وأبدًا
  قمع تعليق-بكلمة-مفتاحية (قائمة المنع الموحدة §3: بندان 2 و10)؛
  حد 2200 حرف (حد `social_publish._validate_text`).

سطر الإفصاح عن الصوت المولّد محفوظ حرفيًا من
`lib.supertonic_voice.DISCLOSURE_LINE` — لفيديوهات Supertonic
فقط، أبدًا Piper. الثوابت هنا مرايا لثوابت `lib.publish` و
`lib.social_publish` (لا استيراد منها لتفادي دورة استيراد —
`lib.publish.build_caption` يفوّض هذا القالب الفيسبوكي)؛
واختبار يثبت تطابق القيم.

الدوال المعدّة لأمر المعاينة `caption-templates` (يُربط في T4):
`render_platform_caption` لمنصة واحدة و`render_all` للثلاث معًا.
"""
from lib.supertonic_voice import DISCLOSURE_LINE

PLATFORMS = ("facebook", "youtube", "tiktok")
PLATFORM_NAMES_AR = {"facebook": "فيسبوك",
                     "youtube": "يوتيوب",
                     "tiktok": "تيك توك"}

# حدود المنصات بالحروف — مرايا لثوابت lib.publish وlib.social_publish.
FB_CAPTION_LIMIT = 1024
YT_DESC_LIMIT = 5000
TIKTOK_CAPTION_LIMIT = 2200

HASHTAGS = ["#قصص_وعبر", "#قصص_واقعية", "#قصص_مؤثرة", "#حكايات"]
PAGE_URL = "https://www.facebook.com/1048148471706586"

# دعوة فيسبوك المعتمدة — نفس سطر lib.publish.build_caption حرفيًا.
FACEBOOK_INVITE_LINE = ("عندك قصة حصلتلك؟ ابعتها في رسائل الصفحة "
                        "وهنحكيها باسمك أو بدون اسم.")
YOUTUBE_SUBSCRIBE_LINE = ("اشترك في القناة عشان قصة جديدة توصلك "
                          "كل يوم.")
# سؤال معضلة لطيف لدعوة TikTok — بلا بوابة متابعة وبلا طلب
# تعليق بكلمة مفتاحية وبلا شرط على أي تفاعل.
TIKTOK_DILEMMA_QUESTION = "لو كنت مكانه، كنت هتعمل إيه؟"

# طول المقتطف القصير في قالب TikTok (كابشن قصير يبدأ بالهوك).
TIKTOK_EXCERPT_LIMIT = 200


class CaptionTemplateError(Exception):
    """خطأ في قالب كابشن (رسالته عربية)."""


def _clean(value):
    return (value or "").strip()


def _first_sentence(text):
    """أول جملة في نص (للهوك الاحتياطي عند غياب العنوان)."""
    text = _clean(text)
    if not text:
        return ""
    for sep in ("؟", "!", ".", "\n"):
        idx = text.find(sep)
        if idx > 0:
            return text[:idx].strip()
    return text


def _short_excerpt(caption, limit=TIKTOK_EXCERPT_LIMIT):
    """مقتطف قصير من النص: كاملًا إن كان قصيرًا، وإلا يُقطع عند
    آخر مسافة داخل الحد وتُلحق «…» — حتمي بلا شبكة وبلا زمن."""
    text = _clean(caption)
    if len(text) <= limit:
        return text
    cut = text[:limit]
    space = cut.rfind(" ")
    if space > 0:
        cut = cut[:space]
    return cut + "…"


def _check_length(platform, text):
    """ارفض نصًا تجاوز حد منصته — برسالة عربية تذكر الحد."""
    limit = {"facebook": FB_CAPTION_LIMIT,
             "youtube": YT_DESC_LIMIT,
             "tiktok": TIKTOK_CAPTION_LIMIT}[platform]
    if len(text) > limit:
        if platform == "facebook":
            raise CaptionTemplateError(
                "الكابشن أطول من حد فيسبوك (1024 حرفًا): %d حرفًا — "
                "قصّره %d حرفًا" % (len(text), len(text) - limit))
        if platform == "youtube":
            raise CaptionTemplateError(
                "الوصف أطول من حد يوتيوب (5000 حرف): %d حرفًا"
                % len(text))
        raise CaptionTemplateError(
            "كابشن تيك توك أطول من حد المنصة (2200 حرفًا): %d حرفًا "
            "— قصّره %d حرفًا" % (len(text), len(text) - limit))
    return text


def _render_facebook(title, caption, part_tag=None, ai_voice=False):
    """قالب فيسبوك — مطابق بايتًا بايتًا لـ build_caption."""
    lines = []
    if title:
        lines.append(title)
    if caption:
        lines.append(caption)
    lines.append(FACEBOOK_INVITE_LINE)
    if part_tag:
        lines.append(part_tag)
    if ai_voice:
        lines.append(DISCLOSURE_LINE)
    lines.append(" ".join(HASHTAGS))
    return _check_length("facebook", "\n".join(lines))


def _render_youtube(title, caption, moral="", ai_voice=False):
    """قالب يوتيوب — هوك + ملخص + عبرة + اشتراك + رابط + وسمات."""
    lines = []
    if title:
        lines.append(title)
    if caption:
        lines.append(caption)
    if moral:
        lines.append("العبرة: %s" % moral)
    lines.append(YOUTUBE_SUBSCRIBE_LINE)
    lines.append("صفحة فيسبوك: %s" % PAGE_URL)
    if ai_voice:
        lines.append(DISCLOSURE_LINE)
    lines.append(" ".join(HASHTAGS))
    return _check_length("youtube", "\n".join(lines))


def _render_tiktok(title, caption, moral="", part_tag=None,
                   ai_voice=False):
    """قالب TikTok — كابشن قصير يبدأ بالهوك ثم سؤال معضلة."""
    hook = title or _first_sentence(caption)
    lines = []
    if hook:
        lines.append(hook)
    excerpt = _short_excerpt(caption)
    if excerpt and excerpt != hook:
        lines.append(excerpt)
    if moral:
        lines.append("العبرة: %s" % moral)
    if part_tag:
        lines.append(part_tag)
    lines.append(TIKTOK_DILEMMA_QUESTION)
    if ai_voice:
        lines.append(DISCLOSURE_LINE)
    lines.append(" ".join(HASHTAGS))
    return _check_length("tiktok", "\n".join(lines))


def render_platform_caption(platform, title, caption, moral="",
                            part_tag=None, ai_voice=False):
    """ابنِ كابشن منصة واحدة من المقطع نفسه.

    platform في {facebook, youtube, tiktok}؛ غيرها يرفع
    CaptionTemplateError برسالة عربية. moral سطر العبرة
    (يوتيوب وTikTok)؛ وpart_tag وسم الجزء (فيسبوك وTikTok)؛
    وai_voice=True يلحق سطر الإفصاح «صوت مولّد بالذكاء
    الاصطناعي» (Supertonic فقط، أبدًا Piper).
    """
    if platform not in PLATFORMS:
        raise CaptionTemplateError(
            "منصة غير معروفة: %s — المنصات المدعومة: فيسبوك "
            "(facebook)، يوتيوب (youtube)، تيك توك (tiktok)"
            % (platform,))
    title = _clean(title)
    caption = _clean(caption)
    moral = _clean(moral)
    part_tag = _clean(part_tag) or None
    if platform == "facebook":
        return _render_facebook(title, caption, part_tag=part_tag,
                                ai_voice=ai_voice)
    if platform == "youtube":
        return _render_youtube(title, caption, moral=moral,
                               ai_voice=ai_voice)
    return _render_tiktok(title, caption, moral=moral,
                          part_tag=part_tag, ai_voice=ai_voice)


def render_all(title, caption, moral="", part_tag=None, ai_voice=False):
    """ابنِ القوالب الثلاثة معًا — لأمر المعاينة caption-templates.

    يرجع {"facebook": ..., "youtube": ..., "tiktok": ...}.
    """
    return {platform: render_platform_caption(
                platform, title, caption, moral=moral,
                part_tag=part_tag, ai_voice=ai_voice)
            for platform in PLATFORMS}
