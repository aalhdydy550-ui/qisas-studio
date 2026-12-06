#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""محرك نص عربي صغير للاستوديو — تشكيل وتخطيط BiDi واقتطاع آمن.

نمطان من مسح AlphaCLI (``~/workspace/studio-work/alphacli-survey/
REPORT-AR.md`` §4.9 و§4.13)، منفَّذان من الصفر ببايثون خالص
(المكتبة القياسية فقط، بلا اعتماديات جديدة):

- §4.9: التشكيل العربي وتخطيط BiDi (UAX #9) محرك أصلي له
  اختبارات RTL خاصة به، مع عزل المقاطع غير العربية عن التشكيل،
  ومحاذاة مؤشر دقيقة على مستوى الغرافيم.
- §4.13: الاقتطاع دائمًا على حدود الأحرف لا البايتات — اقتطاع
  البايتات يكسر UTF-8 متعدد البايتات (والعربية كلها متعددة
  البايتات).

الاستوديو دفع ثمن افتراضات خاطئة في العرض قبلًا: الواصلة ``-``
وعلامة الحذف ``…`` تظهران كمربع فارغ في Noto Naskh (خط بطاقات
الحكم والكابشن). لذا يطبّع هذا المحرك الحروف المعروفة السيئة
قبل الرسم، بدل تمرير النص كما هو.

الدوال:
  - ``normalize_for_render(text)`` — تطبيع حروف سيئة العرض
    (شرطات، حذف) + تحويل Arabic Presentation Forms إلى نص منطقي.
  - ``isolate_latin_spans(text)`` — لفّ الروابط والمسارات ومقاطع
    الكود بمعزلات UAX #9 (FSI … PDI).
  - ``truncate_chars(text, max_chars)`` — اقتطاع واعٍ للغرافيم
    على حدود الأحرف (لا يقطع داخل غرافيم ولا بايتًا).
  - ``spoken_form(text)`` — صيغة منطوقة (say) للأرقام والأوقات
    («11:58 م» → «الحادية عشرة وثمانٍ وخمسون دقيقة مساءً»)
    بينما يبقى نص الكابشن (text) بالأرقام — نمط story-video
    §6.8 (الأرقام مرتين text/say).
  - ``number_to_arabic_words(n, feminine=False)`` — عدد صحيح
    إلى كلمات عربية (0–999999).
  - ``detect_text_lang(text)`` — تصنيف ar/en/mixed/other بعدّ
    الحروف العربية مقابل اللاتينية.
  - ``check_rtl(text)`` — فحص RTL: سطر عربي يبدأ برقم/لاتيني،
    تقسيم تلوين في سطر عربي، كلمة وظيفية يتيمة في نهاية سطر.

نقطة دخول سطر الأوامر المقترحة (يربطها T-wire في ``studio.py``
كأمر ``arabic-text``): ``main(argv=None)`` — انظر ``--help``.

ما ليس هنا عمدًا: تشكيل OpenType الحقيقي (توليد أشكال الحروف
المتصلة) يبقى على العارض (libass / Pillow raqm)؛ هذا المحرك
يجهّز النص المنطقي السليم ويعزل المقاطع ويقطع بأمان، ولا يعيد
اختراع العارض.
"""
import argparse
import re
import sys
import unicodedata

__all__ = [
    "check_rtl",
    "detect_text_lang",
    "isolate_latin_spans",
    "main",
    "normalize_for_render",
    "number_to_arabic_words",
    "spoken_form",
    "truncate_chars",
]

# معزلات UAX #9: FSI (أول معزِل قوي) … PDI (إنهاء المعزِل).
_FSI = "\u2068"
_PDI = "\u2069"

# نطاقات الحروف العربية (الأساسية + الملحقة + الموسعة).
_ARABIC_RE = re.compile(r"[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF]")
_LATIN_RE = re.compile(r"[A-Za-z]")
_DIGITS = set("0123456789٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹")

# شرطات تُستبدل بفاصلة عربية «،» عندما تعمل فاصلًا نثريًا بين
# كلمات عربية (الواصلة نفسها مربع فارغ في Noto Naskh):
# em dash —، en dash –، horizontal bar ―، hyphen ‐، non-breaking
# hyphen ‑، figure dash ‒. الواصلة ASCII ‏- تُعامل بالقاعدة نفسها
# (انظر _normalize_dashes).
_DASH_CHARS = "—–―‐‑‒"
_ELLIPSIS = "…"

# كلمات وظيفية عربية (21 كلمة) لا تُترك يتيمة في نهاية سطر
# مرئي ليس الأخير — القاعدة نفسها في lib/ass_shaping.py.
_FUNCTION_WORDS = frozenset([
    "في", "من", "على", "إلى", "عن", "مع", "أو", "ثم", "أن", "إن",
    "لا", "ما", "كل", "هل", "بل", "قد", "لم", "لن", "بين", "حتى",
    "منذ", "لدى",
])
_ORPHAN_PUNCT = "،؛؟.!"

# وسوم ASS للتلوين: {\c...} ... {\r...} داخل سطر عربي تقلب
# libass ترتيب مقاطعه عند العرض.
_COLOUR_TAG_RE = re.compile(r"\{\\c[^}]*\}")
_RESET_TAG_RE = re.compile(r"\{\\r[^}]*\}")

# -- كشف المقاطع غير العربية لعزلها ---------------------------------
# رابط: http(s)://… أو www.… أو بريد إلكتروني. علامات الترقيم
# اللاحقة (.,;:!?،؟) وأقواس الإغلاق تُستثنى من المطابقة.
_URL_RE = re.compile(
    r"(?:https?://[^\s\)\]\}]+|www\.[^\s\)\]\}]+"
    r"|[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,})")
# مسار ملف: مطلق (/… أو ~/… أو ./… أو ../…) أو Windows (C:\…)
# أو مسار نسبي بجزأين لاتينيين على الأقل أو بامتداد ملف.
# الشرطة المفردة بين كلمتين عربيتين («اليوم/غدًا») ليست مسارًا.
_PATH_RE = re.compile(
    r"(?:(?:[A-Za-z]:[\\/]|~\/|\.{0,2}\/|\/)"
    r"[^\s\)\]\}]*[A-Za-z0-9_.\-]"
    r"|(?:[A-Za-z0-9_.\-]+/){1,}[A-Za-z0-9_.\-]+"
    r"(?:\.[A-Za-z0-9]+)?)")
_CODE_RE = re.compile(r"`[^`\n]+`")

# حروف تُلصق بالحرف السابق في الغرافيم نفسه (علامات تشكيل،
# محددات، علامة keycap). تُفحص عبر unicodedata أيضًا.
_COMBINING_CATEGORIES = frozenset({"Mn", "Me", "Mc"})
_ZWJ = "\u200d"
_VARIATION_SELECTORS = range(0xFE00, 0xFE10)
_EMOJI_MODIFIERS = range(0x1F3FB, 0x1F400)
_REGIONAL_INDICATORS = range(0x1F1E6, 0x1F200)
_KEYCAP = "\u20e3"


def _is_arabic_char(ch):
    return bool(_ARABIC_RE.match(ch))


def _is_latin_char(ch):
    return bool(_LATIN_RE.match(ch))


def _is_combining(ch):
    """حرف يلتصق بالسابق: علامة تشكيل، محدد تنويع، معدِّل إيموجي."""
    if unicodedata.combining(ch):
        return True
    if unicodedata.category(ch) in _COMBINING_CATEGORIES:
        return True
    code = ord(ch)
    return (code in _VARIATION_SELECTORS
            or code in _EMOJI_MODIFIERS)


def _grapheme_clusters(text):
    """قسّم نصًا إلى غرافيمات (تقريب UAX #29 يكفي العربية).

    كل غرافيم: حرف أساس + ما يلتصق به (علامات تشكيل، محددات
    تنويع، معدِّلات) + أي تسلسل مربوط بـ ZWJ (الحرف بعد ZWJ
    وما يلتصق به جزء من الغرافيم نفسه) + زوج مؤشرات إقليمية
    (علم) + keycap. لا يقطع داخل أيٍّ منها أبدًا.
    """
    clusters = []
    current = ""
    i = 0
    n = len(text)
    prev_was_ri = False  # مؤشر إقليمي مفرد ينتظر زوجه (علم)
    while i < n:
        ch = text[i]
        code = ord(ch)
        if not current:
            current = ch
            prev_was_ri = code in _REGIONAL_INDICATORS
            i += 1
            continue
        joins = (
            _is_combining(ch)
            or ch == _KEYCAP
            or ch == _ZWJ
            or (prev_was_ri and code in _REGIONAL_INDICATORS)
            or current.endswith(_ZWJ)
        )
        if joins:
            current += ch
            prev_was_ri = code in _REGIONAL_INDICATORS
            i += 1
            continue
        clusters.append(current)
        current = ch
        prev_was_ri = code in _REGIONAL_INDICATORS
        i += 1
    if current:
        clusters.append(current)
    return clusters


def _normalize_dashes(text):
    """استبدل الشرطات بفاصلة عربية «،» حيث تعمل فاصلًا نثريًا.

    القاعدة (موثّقة لأن البديل يعتمد على السياق):
    - الشرطة غير ASCII (— – ― ‐ ‑ ‒) تُستبدل دائمًا بـ «،» —
      فهي في النص العربي فاصل نثري حصرًا تقريبًا.
    - الواصلة ASCII ‏- تُستبدل بـ «،» فقط عندما يجاورها حرف
      عربي (أو فراغ يجاوره عربي) — أي حين تفصل كلامًا عربيًا.
      وتُحفَظ كما هي داخل الرموز (تواريخ «2026-11-29»، كلمات
      لاتينية «well-known»، روابط) لأنها هناك جزء من الرمز لا
      فاصل نثري، ولأن ``isolate_latin_spans`` يعزل تلك المقاطع.
    """
    out = []
    n = len(text)
    for i, ch in enumerate(text):
        if ch in _DASH_CHARS:
            out.append("،")
            continue
        if ch == "-":
            prev_ch = text[i - 1] if i > 0 else ""
            next_ch = text[i + 1] if i + 1 < n else ""
            prev_ar = _is_arabic_char(prev_ch) or (
                prev_ch == " " and any(_is_arabic_char(c)
                                       for c in text[max(0, i - 3):i]))
            next_ar = _is_arabic_char(next_ch) or (
                next_ch == " " and any(_is_arabic_char(c)
                                       for c in text[i + 1:i + 4]))
            if prev_ar or next_ar:
                out.append("،")
            else:
                out.append(ch)
            continue
        out.append(ch)
    return "".join(out)


def normalize_for_render(text):
    """طبّع نصًا عربيًا قبل الرسم/العرض.

    1. NFKC: يحوّل Arabic Presentation Forms (U+FE80–U+FEFF)
       إلى نص منطقي (مثلًا ﻻ ← لا، ﷲ ← الله) — النص يجب أن
       يكون بترتيب منطقي ويشكّله العارض، لا حروفًا مشكّلة مسبقًا.
       ويُحذف BOM ‏(U+FEFF) صراحة (NFKC وحده لا يزيله).
    2. الشرطات (— – ― ‐ ‑ ‒ و- العربية السياق) ← فاصلة عربية «،».
    3. علامة الحذف … ← ثلاث نقاط ASCII «...» (موجودة في
       Noto Naskh؛ «…» نفسها تظهر مربعًا فارغًا فيه).
    4. عزل المقاطع غير العربية (روابط/مسارات/كود) بـ FSI…PDI
       حتى لا يقلب التشكيل ترتيبها.

    حرف الاستبدال U+FFFD يُترك كما هو عمدًا — علامة تلف ترميز
    يجب أن تُرى لا أن تُخفى. النص الفارغ/None يرجع "".
    يعمل على أي نص (عربي أو مختلط أو لاتيني)؛ واللاتيني الخالص
    يمر بلا تغيير عدا NFKC والعزل.
    """
    if not text:
        return ""
    text = unicodedata.normalize("NFKC", text)
    text = text.replace("\ufeff", "")
    text = _normalize_dashes(text)
    text = text.replace(_ELLIPSIS, "...")
    text = isolate_latin_spans(text)
    return text


def _strip_trailing_punct(span):
    """أعد علامات الترقيم اللاحقة (.,;:!?،؟) وأقواس الإغلاق إلى
    خارج المقطع المعزول — فهي ليست جزءًا من الرابط/المسار."""
    cut = len(span)
    while cut > 0 and span[cut - 1] in ".,;:!?،؟)]}":
        cut -= 1
    return span[:cut], span[cut:]


def _wrap_span(match):
    span = match.group(0)
    core, tail = _strip_trailing_punct(span)
    if not core:
        return span
    return _FSI + core + _PDI + tail


def _inside_isolate(text, start):
    """هل موضع ما داخل معزِل FSI…PDI موجود أصلًا؟ (لمنع العزل
    المزدوج عند تمرير أكثر من نمط على النص نفسه)."""
    before = text[:start]
    return before.count(_FSI) > before.count(_PDI)


def isolate_latin_spans(text):
    """لفّ المقاطع غير العربية بمعزلات UAX #9 (FSI … PDI).

    تُعزل: روابط URL (مع البريد الإلكتروني)، مسارات الملفات
    (مطلقة/نسبية/Windows)، ومقاطع الكود بين backticks. المعزِل
    FSI يجعل المقطع وحدة اتجاه واحدة فلا يقلب التشكيل العربي
    ترتيب حروفه ولا موضعه في السطر. مقطع معزول أصلًا (بين
    FSI…PDI) لا يُعزل مرتين. الكلمات اللاتينية المفردة بلا
    رابط/مسار/كود لا تُعزل — خوارزمية BiDi تدبّرها، و``check_rtl``
    يعلّم بدء السطر العربي بها.
    """
    if not text:
        return ""
    # الكود أولًا حتى لا تُعزل روابط داخله مرتين.
    text = _CODE_RE.sub(_wrap_span, text)

    def _wrap_url(match):
        # لا تعزل داخل معزِل موجود أصلًا (كود أو رابط سابق).
        if _inside_isolate(text, match.start()):
            return match.group(0)
        return _wrap_span(match)

    text = _URL_RE.sub(_wrap_url, text)
    text = _PATH_RE.sub(_wrap_url, text)
    return text


def truncate_chars(text, max_chars, ellipsis=""):
    """اقتطع نصًا على حدود الغرافيم (الأحرف) لا البايتات.

    بايثون خالص: ``str`` هنا نقاط شفرة لا بايتات أصلًا، لكن
    القطع الساذج ``text[:n]`` ما زال يقطع داخل غرافيم (علامة
    تشكيل يتيمة، نصف تسلسل ZWJ، نصف علم) — فيُرجع هذا نصًا
    منتهيًا عند حد غرافيم كامل، بطول ≤ ``max_chars`` حرفًا
    (يُحتسب بالحروف لا بالغرافيم، فيبقى ``len`` مألوفًا).

    - النص الأقصر من الحد يرجع كما هو (بلا ellipsis).
    - ``ellipsis`` (افتراضي "") يُلحق بعد القطع، ويُحجز له
      مكانه من الحد؛ فإن لم يتسع الحد له وحده يرجع مقطوعًا
      منه على حد غرافيم.
    - ``max_chars`` سالب يرفع ValueError؛ وغير str يرفع
      TypeError؛ وNone مرفوض (مرّر "" صراحة).
    """
    if not isinstance(text, str):
        raise TypeError("truncate_chars يتوقع str لا %s"
                        % type(text).__name__)
    if max_chars < 0:
        raise ValueError("max_chars يجب أن يكون ≥ 0")
    if len(text) <= max_chars and not ellipsis:
        return text
    if len(ellipsis) > max_chars:
        # الحد نفسه أضيق من اللاحقة: اقتطع اللاحقة وحدها.
        return _truncate_to(ellipsis, max_chars)
    budget = max_chars - len(ellipsis)
    kept = _truncate_to(text, budget)
    if len(kept) == len(text):
        return text
    return kept + ellipsis


def _truncate_to(text, budget):
    """اقتطع نصًا إلى ``budget`` حرفًا كحد أقصى على حد غرافيم."""
    clusters = _grapheme_clusters(text)
    kept = []
    used = 0
    for cluster in clusters:
        if used + len(cluster) > budget:
            break
        kept.append(cluster)
        used += len(cluster)
    return "".join(kept)


def detect_text_lang(text):
    """صنّف نصًا: "ar" (عربي خالص) أو "en" (إنجليزي خالص) أو
    "mixed" (اللغتان معًا) أو "other" (بلا حروف من اللغتين —
    أرقام/رموز فقط). بعدّ الحروف العربية مقابل اللاتينية."""
    if not text:
        return "other"
    arabic = sum(1 for c in text if _is_arabic_char(c))
    latin = sum(1 for c in text if _is_latin_char(c))
    if arabic and latin:
        return "mixed"
    if arabic:
        return "ar"
    if latin:
        return "en"
    return "other"


# -- الأرقام مرتين: text/say (نمط story-video §6.8) ----------------
# سطر الكابشن يحمل الأرقام كما تُعرض (text: «11:58 م»)، والراوي
# ينطقها كلمات (say: «الحادية عشرة وثمانٍ وخمسون دقيقة مساءً»).
# `spoken_form` تحوّل الأوقات والأرقام مع وحداتها والأرقام
# المفردة إلى كلمات عربية؛ وما لا يُعرف جنسه أو يخرج عن
# النطاق يبقى أرقامًا كما هو (لا تخمين بصوت خاطئ).
# بايثون خالص بلا اعتماديات، والأرقام العربية المشرقية
# (٠١٢٣) والإيرانية (۰۱۲۳) تُطبَّع إلى غربية أولًا.

_ARABIC_DIGITS = str.maketrans(
    "٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")
_DIACRITICS_RE = re.compile(r"[\u064b-\u0652\u0670\u0640]")

_ONES_M = ["", "واحد", "اثنان", "ثلاثة", "أربعة", "خمسة",
           "ستة", "سبعة", "ثمانية", "تسعة", "عشرة"]
_ONES_F = ["", "واحدة", "اثنتان", "ثلاث", "أربع", "خمس",
           "ست", "سبع", "ثمانٍ", "تسع", "عشر"]
_TEENS_M = {11: "أحد عشر", 12: "اثنا عشر", 13: "ثلاثة عشر",
            14: "أربعة عشر", 15: "خمسة عشر", 16: "ستة عشر",
            17: "سبعة عشر", 18: "ثمانية عشر", 19: "تسعة عشر"}
_TEENS_F = {11: "إحدى عشرة", 12: "اثنتا عشرة", 13: "ثلاث عشرة",
            14: "أربع عشرة", 15: "خمس عشرة", 16: "ست عشرة",
            17: "سبع عشرة", 18: "ثماني عشرة", 19: "تسع عشرة"}
_TENS = {20: "عشرون", 30: "ثلاثون", 40: "أربعون", 50: "خمسون",
         60: "ستون", 70: "سبعون", 80: "ثمانون", 90: "تسعون"}
_HUNDREDS = {100: "مئة", 200: "مئتان", 300: "ثلاثمئة",
             400: "أربعمئة", 500: "خمسمئة", 600: "ستمئة",
             700: "سبعمئة", 800: "ثمانمئة", 900: "تسعمئة"}
# الساعات بصيغة المؤنث (الساعة مؤنثة): 11 → الحادية عشرة.
_HOURS_F = {1: "الواحدة", 2: "الثانية", 3: "الثالثة",
            4: "الرابعة", 5: "الخامسة", 6: "السادسة",
            7: "السابعة", 8: "الثامنة", 9: "التاسعة",
            10: "العاشرة", 11: "الحادية عشرة",
            12: "الثانية عشرة"}
# وحدة تتبع الرقم → جنسها (m/f) لاتفاق العدد مع المعدود.
# المفتاح بالصيغة المجرّدة من التشكيل؛ والصيغ المنوّنة
# («لترًا») تُجرَّد عند البحث. وحدة غير معروفة = الرقم
# يبقى أرقامًا (لا تخمين جنس).
_SPOKEN_UNITS = {
    "لتر": "m", "لترات": "m", "كيلو": "m", "كيلوغرام": "m",
    "كيلوغرامات": "m", "غرام": "m", "متر": "m", "أمتار": "m",
    "كيلومتر": "m", "كيلومترات": "m", "جنيه": "m", "دولار": "m",
    "ريال": "m", "يوم": "m", "أيام": "m", "شهر": "m",
    "أشهر": "m", "عام": "m", "أعوام": "m", "أسبوع": "m",
    "كتاب": "m", "رجل": "m", "رجال": "m", "بيت": "m",
    "باب": "m", "شارع": "m", "طفل": "m", "ولد": "m",
    "مليون": "m", "مليار": "m",
    "سنة": "f", "سنوات": "f", "ساعة": "f", "ساعات": "f",
    "دقيقة": "f", "دقائق": "f", "ثانية": "f", "ثوان": "f",
    "صفحة": "f", "صفحات": "f", "سيارة": "f", "ليلة": "f",
    "ليال": "f", "مرة": "f", "مرات": "f",
}

_TIME_RE = re.compile(
    r"(\d{1,2}):(\d{2})(?![:\d])\s*"
    r"(م|ص|مساءً|صباحًا|PM|AM)?")
_NUM_UNIT_RE = re.compile(r"(\d+)\s+([^\s\d،؛؟.!…]+)")
_NUM_RE = re.compile(r"\d+")


def _under_100(n, feminine=False):
    """عدد 0–99 كلمات (feminine: اتفاق مع معدود مؤنث)."""
    if n == 0:
        return "صفر"
    if n <= 10:
        return (_ONES_F if feminine else _ONES_M)[n]
    if n <= 19:
        return (_TEENS_F if feminine else _TEENS_M)[n]
    tens, ones = (n // 10) * 10, n % 10
    if ones == 0:
        return _TENS[tens]
    one = (_ONES_F if feminine else _ONES_M)[ones]
    return "%s و%s" % (one, _TENS[tens])


def number_to_arabic_words(n, feminine=False):
    """حوّل عددًا صحيحًا 0–999999 إلى كلمات عربية.

    feminine=True للاتفاق مع معدود مؤنث (ثلاث/ثمانٍ…).
    خارج النطاق أو غير عدد صحيح يرجع None (يبقى أرقامًا).
    """
    if isinstance(n, bool) or not isinstance(n, int):
        return None
    if n < 0 or n > 999999:
        return None
    if n < 100:
        return _under_100(n, feminine)
    if n < 1000:
        hundreds, rest = (n // 100) * 100, n % 100
        out = _HUNDREDS[hundreds]
        if rest:
            out += " و" + _under_100(rest, feminine)
        return out
    thousands, rest = n // 1000, n % 1000
    if thousands == 1:
        out = "ألف"
    elif thousands == 2:
        out = "ألفان"
    elif thousands <= 10:
        out = "%s آلاف" % _ONES_M[thousands]
    elif thousands < 100:
        out = "%s ألفًا" % _under_100(thousands)
    else:
        out = "%s ألف" % number_to_arabic_words(thousands)
    if rest:
        out += " و" + number_to_arabic_words(rest, feminine)
    return out


def _time_to_words(hour, minute, period):
    """وقت «11:58 م» → «الحادية عشرة وثمانٍ وخمسون دقيقة
    مساءً». بلا فترة: 0–11 صباحًا، 12 ظهرًا، 13–23 مساءً."""
    period_word = {"م": "مساءً", "ص": "صباحًا",
                   "مساءً": "مساءً", "صباحًا": "صباحًا",
                   "PM": "مساءً", "AM": "صباحًا"}.get(period)
    if period_word is None:
        if hour == 0:
            hour, period_word = 12, "صباحًا"
        elif hour == 12:
            period_word = "ظهرًا"
        elif hour > 12:
            hour, period_word = hour - 12, "مساءً"
        else:
            period_word = "صباحًا"
    if hour < 1 or hour > 12 or minute < 0 or minute > 59:
        return None
    hour_word = _HOURS_F[hour]
    if minute == 0:
        return "%s تمامًا %s" % (hour_word, period_word)
    if minute == 1:
        return "%s ودقيقة واحدة %s" % (hour_word, period_word)
    if minute == 2:
        return "%s ودقيقتان %s" % (hour_word, period_word)
    minutes = _under_100(minute, feminine=True)
    # 3–10: جمع «دقائق»؛ 11 فأكثر: مفرد «دقيقة».
    minute_noun = "دقائق" if 3 <= minute <= 10 else "دقيقة"
    return "%s و%s %s %s" % (hour_word, minutes, minute_noun,
                             period_word)


def _unit_key(word):
    """مفتاح وحدة مجرّد من التشكيل والتنوين للبحث في
    _SPOKEN_UNITS (مثل «لترًا» → «لتر»)."""
    w = _DIACRITICS_RE.sub("", word or "")
    for cand in (w, w[:-1] if w.endswith("ا") else w):
        if cand in _SPOKEN_UNITS:
            return cand
    return None


def spoken_form(text):
    """حوّل الأرقام والأوقات في نص عربي إلى صيغة منطوقة
    (say) للراوي، مع إبقاء النص الأصلي للكابشن (text).

    - «11:58 م» → «الحادية عشرة وثمانٍ وخمسون دقيقة مساءً»
    - «150 لترًا» → «مئة وخمسون لترًا»
    - رقم مفرد بلا معدود («رقم 7») → «سبعة»
    - رقم متبوع بكلمة غير معروفة الجنس يبقى أرقامًا،
      والأرقام فوق 999999 تبقى أرقامًا.
    النص بلا أرقام يرجع كما هو.
    """
    if not text:
        return ""
    text = text.translate(_ARABIC_DIGITS)

    def _time_repl(m):
        words = _time_to_words(int(m.group(1)), int(m.group(2)),
                               m.group(3))
        return words if words is not None else m.group(0)

    text = _TIME_RE.sub(_time_repl, text)

    def _num_unit_repl(m):
        key = _unit_key(m.group(2))
        if key is None:
            return m.group(0)
        n = int(m.group(1))
        # 1 و2 بعد المعدود لا قبله («سنة واحدة»)؛ والمثنى لا
        # يُشتق آليًا بأمان فيُترك الرقم كما هو.
        if n == 1:
            one = ("واحدة" if _SPOKEN_UNITS[key] == "f" else "واحد")
            return "%s %s" % (m.group(2), one)
        if n == 2:
            return m.group(0)
        words = number_to_arabic_words(
            n, feminine=_SPOKEN_UNITS[key] == "f")
        if words is None:
            return m.group(0)
        return "%s %s" % (words, m.group(2))

    text = _NUM_UNIT_RE.sub(_num_unit_repl, text)

    def _num_repl(m):
        # رقم متبوع بكلمة مباشرة (معدود مجهول الجنس) يُترك
        # أرقامًا؛ الرقم المفرد أو المتبوع بترقيم/نهاية يُنطق.
        rest = text[m.end():].lstrip()
        if rest and (rest[0].isalpha() or "\u0600" <= rest[0] <= "\u06ff"):
            return m.group(0)
        words = number_to_arabic_words(int(m.group(0)))
        return words if words is not None else m.group(0)

    return _NUM_RE.sub(_num_repl, text)


def _bidi_applies(text):
    """هل تنطبق قاعدة bidi على سطر؟ العربي، والمختلط الغالب
    عربيًا (حروف عربية أكثر من اللاتينية). الإنجليزي الخالص
    LTR سليم دائمًا، والمختلط الغالب لاتينيًا يبدأ بكلمة
    إنجليزية بلا خلل."""
    arabic = sum(1 for c in text if _is_arabic_char(c))
    latin = sum(1 for c in text if _is_latin_char(c))
    return bool(arabic) and arabic > latin


def check_rtl(text):
    """افحص نصًا (سطر أو أسطر) بقواعد RTL.

    يرجع قائمة مشاكل، كل منها {"line_no", "kind", "detail"}؛
    والقائمة الفارغة تعني سليمًا. الأسطر المرئية تُقسَّم على
    ``\\n`` وعلى فاصل ASS ‏``\\N``. الأنواع:
    - "bidi_start": سطر عربي يبدأ برقم أو حرف لاتيني.
    - "rtl_highlight_split": تقسيم تلوين ASS (``{\\c}...{\\r}``)
      في سطر عربي.
    - "wrap_orphan_function_word": كلمة وظيفية يتيمة في نهاية
      سطر مرئي ليس الأخير.
    - "presentation_form": حرف من Arabic Presentation Forms
      (U+FE80–U+FEFF) — يجب أن يكون النص منطقيًا.
    - "replacement_char": حرف الاستبدال U+FFFD (تلف ترميز).
    فحص حروف Presentation Forms والاستبدال على كل سطر؛ أما
    قواعد bidi واليتيم فعلى العربي/الغالب عربيًا فقط.
    """
    if not text:
        return []
    visual = re.split(r"\n|\\[Nn]", text)
    last_nonempty = max(
        (i for i, line in enumerate(visual) if line.strip()),
        default=-1)
    issues = []
    for line_no, raw_line in enumerate(visual, 1):
        line = raw_line.strip()
        if not line:
            continue
        bad = [c for c in line if "\ufe80" <= c <= "\ufeff"]
        if bad:
            issues.append({
                "line_no": line_no, "kind": "presentation_form",
                "detail": "السطر يحتوي %d حرفًا من Arabic Presentation "
                          "Forms (U+FE80–U+FEFF) مثل %r — النص يجب أن "
                          "يكون بترتيب منطقي" % (len(bad), bad[0]),
            })
        if "\ufffd" in line:
            issues.append({
                "line_no": line_no, "kind": "replacement_char",
                "detail": "السطر يحتوي حرف الاستبدال U+FFFD "
                          "(ملف تالف أو ترميز مكسور)",
            })
        if not _bidi_applies(line):
            continue
        first = line[0]
        if first in _DIGITS or _is_latin_char(first):
            issues.append({
                "line_no": line_no, "kind": "bidi_start",
                "detail": "سطر عربي يبدأ بـ %r (رقم أو حرف لاتيني) — "
                          "خلل bidi" % first,
            })
        if (_COLOUR_TAG_RE.search(raw_line)
                and _RESET_TAG_RE.search(raw_line)):
            issues.append({
                "line_no": line_no, "kind": "rtl_highlight_split",
                "detail": "سطر عربي يحوي تقسيم تلوين ({\\c}...{\\r}) — "
                          "العارض يقلب ترتيب مقاطع السطر عند العرض",
            })
        if line_no - 1 < last_nonempty:
            words = line.split()
            if words:
                orphan = words[-1].strip(_ORPHAN_PUNCT)
                if orphan in _FUNCTION_WORDS:
                    issues.append({
                        "line_no": line_no,
                        "kind": "wrap_orphan_function_word",
                        "detail": "سطر مرئي ينتهي بالكلمة الوظيفية %r — "
                                  "يتيمة في نهاية السطر (انقلها إلى السطر "
                                  "التالي مع ما بعدها)" % orphan,
                    })
    return issues


def main(argv=None):
    """نقطة دخول سطر الأوامر (الأمر المقترح ``arabic-text``).

    --normalize TEXT: طبّع نصًا واطبعه.
    --isolate TEXT: اعزل مقاطعه اللاتينية واطبعه.
    --truncate TEXT --max-chars N [--ellipsis ...]: اقتطعه واطبعه.
    --check TEXT: افحص RTL واطبع المشاكل؛ يرجع 1 إن وُجدت.
    يرجع 0 عند النجاح.
    """
    ap = argparse.ArgumentParser(
        description="محرك النص العربي: تطبيع وعزل BiDi واقتطاع آمن "
                    "وفحص RTL.")
    group = ap.add_mutually_exclusive_group(required=True)
    group.add_argument("--normalize", metavar="TEXT",
                       help="طبّع النص قبل الرسم واطبعه")
    group.add_argument("--isolate", metavar="TEXT",
                       help="اعزل المقاطع اللاتينية واطبع النص")
    group.add_argument("--truncate", metavar="TEXT",
                       help="اقتطع النص على حدود الغرافيم واطبعه")
    group.add_argument("--check", metavar="TEXT",
                       help="افحص النص بقواعد RTL واطبع المشاكل")
    ap.add_argument("--max-chars", type=int, default=100,
                    help="حد الاقتطاع مع --truncate (افتراضي 100)")
    ap.add_argument("--ellipsis", default="",
                    help="لاحقة الاقتطاع مع --truncate (افتراضي بلا)")
    args = ap.parse_args(argv)
    if args.normalize is not None:
        print(normalize_for_render(args.normalize))
        return 0
    if args.isolate is not None:
        print(isolate_latin_spans(args.isolate))
        return 0
    if args.truncate is not None:
        print(truncate_chars(args.truncate, args.max_chars,
                             ellipsis=args.ellipsis))
        return 0
    issues = check_rtl(args.check)
    if not issues:
        print("سليم — لا مشاكل RTL.")
        return 0
    for issue in issues:
        print("سطر %d [%s] %s"
              % (issue["line_no"], issue["kind"], issue["detail"]))
    return 1


if __name__ == "__main__":
    sys.exit(main())
