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
  النص، ثم سؤال مفتوح لطيف كدعوة — أبدًا بوابة متابعة، وأبدًا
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
import re

from lib.caption_timing import normalize_word
from lib.supertonic_voice import DISCLOSURE_LINE

# تراكبات مربوطة بالكلمات (ai-shorts §6.7) — تعريفات فقط هنا؛
# عامل الريندر يطبّق ظهورها في MLT. كل توقيت يأتي من توقيتات
# كلمات مقاسة (قوائم {"word","startMs","endMs"} من
# lib.caption_timing) لا من توقيت ثابت — فلا يظهر تراكب
# أبدًا في فراغ، وأي كلمة غير منطوقة ترفع خطأ يسمّيها
# (يُفحص مسبقًا بـ lib.caption_check.check_sync_fields).
OVERLAY_KINDS = ("hook", "reveal", "list", "counter", "cta")

# موضع CTA الافتراضي فوق منطقة أزرار المنصة (top ‏1280 من
# 1920 حسب ai-shorts §6.7) — ثابت موضع لا توقيت.
CTA_TOP = 1280
# الهوك ظاهر من الإطار الأول (startMs ‏0) فيصبح الغلاف.
HOOK_START_MS = 0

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
# سؤال مفتوح لطيف لدعوة TikTok — بلا بوابة متابعة وبلا طلب
# تعليق بكلمة مفتاحية وبلا شرط على أي تفاعل.
TIKTOK_DILEMMA_QUESTION = "لو كنت مكانه، كنت هتعمل إيه؟"
# محفز حفظ صريح (بند 37 في قائمة ما قبل النشر): الحفظ صفر
# في أحدث 6 فيديوهات وغاب السطر 4 أيام لأنه كان يدويًا فقط،
# فصار جزءًا من القالب نفسه لا خطوة تُنسى قبل الرفع. موضعه
# السطر الثاني مباشرة بعد الهوك (نُقل من بعد العبرة 22
# ديسمبر؛ قياس 23 ديسمبر: الحفظ صفر ثاني يوم والسطر ما زال
# رابعًا/خامسًا في أحدث 3، والقالب نفسه كان يضعه بعد الملخص
# والعبرة فيخالف بوابة script_check للسطر الثاني).
TIKTOK_SAVE_PROMPT = ("احفظ القصة دي وارجع لها كل ما تحتاج "
                      "تفتكر العبرة دي.")
_SAVE_PROMPT_SENTENCE_RE = re.compile(
    r"احفظ القصة دي[^.؟!\n]*[.؟!]?\s*")

# صيغة «اكتب 1 أو 2» محذوفة نهائيًا من كل المنصات 2026-12-17
# (صفر إجابات مقاسة فيسبوك/يوتيوب) — أي سطر يحملها في مدخل
# قالب يُحذف/يُقصّ عندها فلا تصل لمنشور جديد أبدًا.
_DILEMMA_FORMULA_RE = re.compile(
    r"اكتب\s*1\b[^؟?\n]{0,60}?(?:أو|او)\s*2\b|1\s*ولا\s*2|اكتب\s*رقمك")


def strip_dilemma_formula(text):
    """احذف صيغة المعضلة المحذوفة من نص: سطر يبدأ بها يُحذف
    كله، وسطر يحملها في ذيله يُقصّ عندها ويبقى صدره."""
    kept = []
    for line in str(text or "").splitlines():
        match = _DILEMMA_FORMULA_RE.search(line)
        if not match:
            kept.append(line)
            continue
        head = line[:match.start()].rstrip(" —-–:👇")
        if head:
            kept.append(head)
    return "\n".join(kept).strip()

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


def _render_facebook(title, caption, part_tag=None, ai_voice=False,
                     dilemma=None):
    """قالب فيسبوك — يبدأ بالعنوان ثم النص/العبرة. معامل
    dilemma مهمل عمدًا (الصيغة محذوفة 2026-12-17)."""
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


def _render_youtube(title, caption, moral="", ai_voice=False,
                    dilemma=None):
    """قالب يوتيوب — عنوان + ملخص + عبرة + اشتراك + رابط +
    وسمات. معامل dilemma مهمل عمدًا (محذوفة 2026-12-17)."""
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
    """قالب TikTok — هوك، محفز حفظ سطرًا ثانيًا، ثم ملخص.

    محفز حفظ يحمله المدخل (ملخص/عبرة) يُحذف من موضعه حتى
    لا يتكرر ولا يتأخر عن السطر الثاني (بند 37)."""
    hook = title or _first_sentence(caption)
    lines = []
    if hook:
        lines.append(hook)
    lines.append(TIKTOK_SAVE_PROMPT)
    excerpt = _SAVE_PROMPT_SENTENCE_RE.sub(
        "", _short_excerpt(caption)).strip()
    if excerpt and excerpt != hook:
        lines.append(excerpt)
    moral = _SAVE_PROMPT_SENTENCE_RE.sub("", moral).strip()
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
                            part_tag=None, ai_voice=False,
                            dilemma=None):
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
    title = strip_dilemma_formula(_clean(title))
    caption = strip_dilemma_formula(_clean(caption))
    moral = strip_dilemma_formula(_clean(moral))
    part_tag = _clean(part_tag) or None
    if platform == "facebook":
        return _render_facebook(title, caption, part_tag=part_tag,
                                ai_voice=ai_voice, dilemma=dilemma)
    if platform == "youtube":
        return _render_youtube(title, caption, moral=moral,
                               ai_voice=ai_voice, dilemma=dilemma)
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


# ------------------------------------------------------------------
# تراكبات مربوطة بالكلمات (ai-shorts §6.7)
# ------------------------------------------------------------------
def _find_word_span(value, timings):
    """موضع كلمة/عبارة في توقيتات كلمات مقاسة: (startMs, endMs)
    لأول تطابق متصل بعد تطبيع التشكيل — أو None إن لم تُنطق."""
    want = [normalize_word(w) for w in (value or "").split()]
    if not want or any(not w for w in want):
        return None
    heard = [normalize_word(t.get("word", "")) for t in timings]
    n = len(want)
    for i in range(len(heard) - n + 1):
        if heard[i:i + n] == want:
            return (timings[i]["startMs"], timings[i + n - 1]["endMs"])
    return None


def _overlay(kind, text, start_ms, end_ms=None, at_word=None,
             extra=None):
    """قاموس تراكب واحد بالشكل الذي يقبله مخطط القصة
    (lib.story_schema: kind/text/atWord/startMs/endMs/position)."""
    ov = {"kind": kind, "text": text}
    if at_word:
        ov["atWord"] = at_word
    if start_ms is not None:
        ov["startMs"] = int(start_ms)
    if end_ms is not None:
        ov["endMs"] = int(end_ms)
    if extra:
        ov.update(extra)
    return ov


def hook_overlay(text, timings=None):
    """تراكب الهوك: ظاهر من الإطار 0 (startMs ‏0) حتى نهاية
    أول كلمة منطوقة إن وُجدت توقيتات — فيصبح الغلاف/المصغّرة."""
    text = _clean(text)
    if not text:
        raise CaptionTemplateError("نص الهوك فارغ — لا تراكب بلا نص")
    end_ms = None
    if timings:
        end_ms = timings[0].get("endMs")
    return _overlay("hook", text, HOOK_START_MS, end_ms)


def reveal_overlay(word, timings):
    """تراكب كلمة الكشف (glow): يكبّر الكلمة لحظة نطقها —
    startMs/endMs من توقيت الكلمة المقاس نفسه. كلمة غير
    منطوقة ترفع خطأ يسمّيها (لا تراكب في فراغ)."""
    word = _clean(word)
    if not word:
        raise CaptionTemplateError("كلمة الكشف فارغة")
    span = _find_word_span(word, timings or [])
    if span is None:
        raise CaptionTemplateError(
            "كلمة الكشف «%s» غير منطوقة في التوقيتات المقاسة — "
            "لا تراكب بلا نطق" % word)
    return _overlay("reveal", word, span[0], span[1], at_word=word)


def list_overlay(items, timings):
    """تراكبات قائمة: كل عنصر يظهر مع نطقه — توقيته من
    توقيت كلماته المقاسة. عنصر غير منطوق يرفع خطأ يسمّيه."""
    overlays = []
    for item in items or []:
        item = _clean(item)
        if not item:
            raise CaptionTemplateError("عنصر قائمة فارغ")
        span = _find_word_span(item, timings or [])
        if span is None:
            raise CaptionTemplateError(
                "عنصر القائمة «%s» غير منطوق في التوقيتات "
                "المقاسة — لا تراكب بلا نطق" % item)
        overlays.append(_overlay("list", item, span[0], span[1],
                                 at_word=item))
    return overlays


def counter_overlay(text, start_word, end_word, timings):
    """تراكب عدّاد متحرك: يبدأ مع نطق كلمة البداية وينتهي
    مع نطق كلمة النهاية — الحدود من توقيتاتهما المقاسة."""
    text = _clean(text)
    span_start = _find_word_span(start_word, timings or [])
    span_end = _find_word_span(end_word, timings or [])
    if span_start is None:
        raise CaptionTemplateError(
            "كلمة بداية العدّاد «%s» غير منطوقة" % start_word)
    if span_end is None:
        raise CaptionTemplateError(
            "كلمة نهاية العدّاد «%s» غير منطوقة" % end_word)
    return _overlay("counter", text, span_start[0], span_end[1],
                    at_word=start_word)


def cta_overlay(text, timings=None, at_word=None):
    """تراكب CTA (زر متابعة نابض) فوق منطقة واجهة المنصة
    (top ‏CTA_TOP): يظهر مع نطق atWord إن أُعطيت، وإلا مع
    نهاية آخر كلمة منطوقة. بلا توقيتات يُترك startMs غائبًا
    — يحدده عامل الريندر، لا توقيت ثابت هنا."""
    text = _clean(text)
    if not text:
        raise CaptionTemplateError("نص CTA فارغ")
    start_ms = None
    if timings:
        if at_word:
            span = _find_word_span(at_word, timings)
            if span is None:
                raise CaptionTemplateError(
                    "كلمة CTA «%s» غير منطوقة" % at_word)
            start_ms = span[0]
        else:
            start_ms = timings[-1].get("endMs")
    return _overlay("cta", text, start_ms, at_word=at_word,
                    extra={"position": "above-platform-ui",
                           "top": CTA_TOP})


def build_overlays(spec, timings):
    """ابنِ كل تراكبات قصة من مواصفة + توقيتات كلمات مقاسة.

    spec: قاموس اختياري الحقول {"hook": نص، "reveal": كلمة،
    "list": [عناصر]، "counter": {"text"، "start_word"،
    "end_word"}، "cta": نص أو {"text"، "at_word"}}.
    timings: توقيتات الكلمات المقاسة نفسها (قائمة
    {"word","startMs","endMs"}). يرجع قائمة تراكبات بالشكل
    الذي يقبله مخطط القصة — وكل توقيت فيها مقاس لا ثابت.
    """
    spec = spec or {}
    overlays = []
    if spec.get("hook"):
        overlays.append(hook_overlay(spec["hook"], timings))
    if spec.get("reveal"):
        overlays.append(reveal_overlay(spec["reveal"], timings))
    if spec.get("list"):
        overlays.extend(list_overlay(spec["list"], timings))
    counter = spec.get("counter")
    if counter:
        overlays.append(counter_overlay(
            counter.get("text", ""), counter.get("start_word", ""),
            counter.get("end_word", ""), timings))
    cta = spec.get("cta")
    if cta:
        if isinstance(cta, dict):
            overlays.append(cta_overlay(cta.get("text", ""), timings,
                                        cta.get("at_word")))
        else:
            overlays.append(cta_overlay(cta, timings))
    return overlays


# --- بريستات كابشن عربية مسماة + إبراز كلمة الهوك (23 ديسمبر) ---
# داخل بريست match الحالي: خط الأساس 85.16% (MarginV=190 عند
# 720×1280) ثابت لا يتغير بأي بريست، والنص أسفل الصورة فقط.
CAPTION_BASELINE_PCT = 85.16
CAPTION_MARGIN_V = 190
ARABIC_CAPTION_PRESETS = {
    "match": {"font": "match", "size": "match", "outline": "match",
              "opacity": 1.0},
    "match-soft": {"font": "match", "size": "match",
                   "outline": "match", "opacity": 0.92},
    "match-bold-hook": {"font": "match", "size": "match",
                        "outline": "match", "opacity": 1.0,
                        "hook_word_color": "accent"},
}


def arabic_caption_preset(name="match"):
    """بريست مسمى بمعاملاته وخط الأساس الثابت — فشل مغلق."""
    preset = ARABIC_CAPTION_PRESETS.get(name)
    if preset is None:
        raise CaptionTemplateError("بريست كابشن غير معروف: %s" % name)
    return dict(preset, name=name, position="below-picture",
                baseline_pct=CAPTION_BASELINE_PCT,
                margin_v=CAPTION_MARGIN_V)


def highlight_hook_word(phrase, hook_word):
    """إبراز كلمة هوك واحدة داخل عبارة الكابشن أسفل الصورة.

    يرجع مقاطع {text, highlighted} بلا تغيير نص العبارة؛ كلمة
    غائبة = لا إبراز مسجل، لا اختراع.
    """
    text = _clean(phrase)
    word = _clean(hook_word)
    if not word or word not in text:
        return [{"text": text, "highlighted": False}]
    before, _, after = text.partition(word)
    out = []
    if before:
        out.append({"text": before, "highlighted": False})
    out.append({"text": word, "highlighted": True})
    if after:
        out.append({"text": after, "highlighted": False})
    return out
