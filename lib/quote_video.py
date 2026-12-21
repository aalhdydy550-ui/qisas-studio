#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""مولّد فيديو اقتباس صامت فوق رسمة قصة (1080×1920، بلا صوت).

بُني من الصفر في الاستوديو تنفيذًا لمواصفة
``studio-work/status-tool-patterns/PATTERNS-AR.md`` (القسم الأخير):
اقتباس واحد من بنك ``studio-work/quotes-daily/QUOTES-AR.md``
يُعرض نصًا فوق رسمة قصته في فيديو عمودي 6–8 ثوانٍ بلا أي مسار
صوتي، مع تلاشي دخول/خروج وشريط تقدم ذهبي.

ما يُعاد استخدامه من الاستوديو (بلا نسخ كود من أي أداة خارجية):
- لوحة الذهبي الداكن والفاصل الذهبي من ``lib.kinetic_cards``
  (``BG_TOP``/``BG_MID``/``BG_BOTTOM``/``GOLD``/``CREAM``).
- قواعد التطبيع من ``lib.hook_title`` و``lib.arabic_text``
  (الواصلات ← «،»، و``…`` ← «،» بقاعدة البنك، و``%`` ← ``٪``،
  و``'`` ← «») — منفذة هنا كدالة صغيرة مستقلة حتى تبقى الوحدة
  خفيفة الاعتماديات (لا تستورد سلسلة ``hook_title`` الثقيلة).
- الكسر عند حدود عبارات طبيعية وملاءمة تلقائية نزولًا بخطوة 2
  (مبدأ ``lib.hook_title``)، لكن بقياس العرض الحقيقي بخط العرض
  لا بتقدير عدد الحروف.
- مواصفات الترميز نفسها في الاستوديو (libx264 veryfast، CRF 20،
  yuv420p، faststart) وتجميع الإطارات إلى MP4 بلا صوت عبر ffmpeg.

قواعد دائمة مطبقة: لا نص أعلى الشاشة أبدًا (حارس النطاق الأوسط:
أعلى الكتلة ≥ 640 وأسفلها ≤ 1680)، بلا موسيقى، بلا راوٍ،
والاقتباس يُؤخذ برقمه من البنك فقط (لا نص حر)، والرقم
«المستخدم» أو خارج النطاق مرفوض.

تعمل بـ ``python3 -m lib.quote_video --quote 5 --illustration
... --out quote-05-video.mp4`` من ``~/workspace/studio/``،
أو ``python3 -m unittest tests.test_quote_video -v`` للاختبارات.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys

from lib import kinetic_cards as _kinetic

WIDTH = 1080
HEIGHT = 1920
FPS = 30

# وصفة المقروئية (المواصفة): تعتيم 52% + فينييت يخفض سطوع
# الزوايا إلى نحو 47% من الأصل.
DIM = 0.52
VIGNETTE_CORNER_KEEP = 0.47

FONT_BOLD = "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Bold.ttf"
GOLD = _kinetic.GOLD
CREAM = _kinetic.CREAM
BG_TOP = _kinetic.BG_TOP
BG_MID = _kinetic.BG_MID
BG_BOTTOM = _kinetic.BG_BOTTOM

# الملاءمة التلقائية: بداية 100، أرضية 56، خطوة 2؛ عرض أقصى
# 82% من الإطار؛ ارتفاع السطر 1.55 ضعف الحجم؛ ثلاثة سطور حدًا أقصى.
AUTOFIT_START_SIZE = 100
AUTOFIT_MIN_SIZE = 56
AUTOFIT_STEP = 2
MAX_TEXT_WIDTH = int(WIDTH * 0.82)
LINE_HEIGHT_RATIO = 1.55
MAX_LINES = 3

# حارس النطاق الأوسط: أعلى الكتلة ≥ ثلث الارتفاع، وأسفلها ≤ 1680.
MIDDLE_TOP = 640
MIDDLE_BOTTOM = 1680
MIDDLE_CENTER_Y = HEIGHT // 2

# تسمية النوع والفاصل (فوق كتلة النص مباشرة).
TYPE_SIZE = 44
TYPE_GAP = 16
DIVIDER_WIDTH = 192
DIVIDER_HEIGHT = 8
DIVIDER_DOT_RADIUS = 7
DIVIDER_GAP_RATIO = 0.55

# الحركة: تلاشي دخول/خروج 0.5 ثانية مع صعود 40 بكسل (النص فقط).
FADE_SECONDS = 0.5
RISE_PX = 40

# شريط التقدم: أسود في آخر 26 بكسل، وذهبي بارتفاع 5 بكسل فوقه.
PROGRESS_BAR_HEIGHT = 26
PROGRESS_GOLD_HEIGHT = 5

# المدة تُشتق من طول الاقتباس: 6ث حتى 8 كلمات، 7ث لـ 9–12، 8ث لـ 13+.
DURATION_SHORT_MAX_WORDS = 8
DURATION_MID_MAX_WORDS = 12
DURATION_SHORT = 6
DURATION_MID = 7
DURATION_LONG = 8
ALLOWED_DURATIONS = (6, 7, 8)

_STUDIO_DIR = os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))
_OWNER_BANK_PATH = os.path.normpath(os.path.join(
    _STUDIO_DIR, "..", "studio-work", "quotes-daily",
    "QUOTES-AR.md"))
_SHIPPED_BANK_PATH = os.path.join(_STUDIO_DIR, "assets",
                                  "QUOTES-AR.md")
# بنك المالك خارج المستودع يُفضَّل إن وُجد؛ وإلا البنك
# النموذجي المشحون — فلا ينهار الأمر عند مستخدم جديد
# (تدقيق 12 ديسمبر: الافتراضي كان خارج المستودع فقط).
DEFAULT_BANK_PATH = (_OWNER_BANK_PATH
                     if os.path.isfile(_OWNER_BANK_PATH)
                     else _SHIPPED_BANK_PATH)

# علامات نهاية العبارة (للكسر عند حدود عبارات طبيعية) — قاعدة
# lib.hook_title نفسها.
_PHRASE_END_MARKS = ("...", "…", "،", "؛", "؟", "!", "—")
_DASH_CHARS = "—–―‐‑‒"
_ARABIC_PERCENT = "\u066a"
_ARABIC_QUOTE_OPEN = "\u00ab"
_ARABIC_QUOTE_CLOSE = "\u00bb"

_TABLE_ROW_RE = re.compile(
    r"^\|\s*(\d+)\s*\|\s*([^|]*?)\s*\|\s*([^|]*?)\s*\|\s*([^|]*?)\s*"
    r"\|\s*([^|]*?)\s*\|")


class QuoteVideoError(Exception):
    """خطأ في مواصفة فيديو الاقتباس أو بنائه (رسالته عربية)."""


def duration_for_word_count(word_count):
    """اشتق مدة الفيديو من عدد كلمات الاقتباس: 6ث حتى 8 كلمات،
    7ث لـ 9–12 كلمة، 8ث لـ 13 كلمة فأكثر."""
    try:
        n = int(word_count)
    except (TypeError, ValueError):
        raise QuoteVideoError(
            "عدد كلمات الاقتباس غير صالح: %r" % (word_count,))
    if n <= 0:
        raise QuoteVideoError(
            "عدد كلمات الاقتباس يجب أن يكون موجبًا: %d" % n)
    if n <= DURATION_SHORT_MAX_WORDS:
        return DURATION_SHORT
    if n <= DURATION_MID_MAX_WORDS:
        return DURATION_MID
    return DURATION_LONG


def normalize_quote_text(text):
    """طبّع نص اقتباس قبل الرسم (قواعد البنك و``hook_title``):
    كل صيغ الواصلة ← «،» (خط Noto Naskh يظهر الواصلة مربعًا
    فارغًا)، و«…» ← «،» (قاعدة البنك نفسها في السطرين 23 و25)،
    و``%`` ASCII ← ``٪`` العربية، و``'`` ASCII ← علامتا
    الاقتباس العربيتان «» بالتناوب. النص الأصلي يُحفظ في
    مواصفة الاقتباس تحت ``text`` والمنطَّق في ``render_text``.
    """
    if not text:
        return ""
    out = []
    quote_open = True
    for ch in text:
        if ch in _DASH_CHARS or ch == "-":
            # الواصلة ASCII بين كلمتين عربيتين فاصل نثري؛ أما
            # داخل رمز (تاريخ/لاتيني) فتُحفظ — البنك بلا واصلات
            # أصلًا، فالقاعدة هنا شبكة أمان لا مسار رئيسي.
            out.append("،")
        elif ch == "…":
            out.append("،")
        elif ch == "%":
            out.append(_ARABIC_PERCENT)
        elif ch == "'":
            out.append(_ARABIC_QUOTE_OPEN if quote_open
                       else _ARABIC_QUOTE_CLOSE)
            quote_open = not quote_open
        else:
            out.append(ch)
    return "".join(out).strip()


def load_quote(bank_path, number):
    """اقرأ اقتباسًا برقمه من جدول بنك ``QUOTES-AR.md``.

    يرجع ``{"number", "kind", "text", "source", "status"}``.
    يرفع QuoteVideoError عند ملف غائب، أو جدول بلا صفوف، أو رقم
    خارج النطاق، أو حالة «مستخدم» (الاقتباس المنشور لا يُعاد
    توليده فيديو جديدًا بلا قرار — المواصفة)، أو نص فارغ.
    """
    try:
        number = int(number)
    except (TypeError, ValueError):
        raise QuoteVideoError("رقم الاقتباس غير صالح: %r" % (number,))
    bank_path = bank_path or DEFAULT_BANK_PATH
    if not os.path.isfile(bank_path):
        raise QuoteVideoError("ملف بنك الاقتباسات غير موجود: %s"
                              % (bank_path,))
    try:
        with open(bank_path, encoding="utf-8") as fh:
            lines = fh.read().splitlines()
    except OSError as e:
        raise QuoteVideoError("تعذّرت قراءة بنك الاقتباسات: %s" % e)
    rows = {}
    for line in lines:
        m = _TABLE_ROW_RE.match(line.strip())
        if not m:
            continue
        rows[int(m.group(1))] = {
            "number": int(m.group(1)),
            "kind": m.group(2).strip(),
            "text": m.group(3).strip(),
            "source": m.group(4).strip(),
            "status": m.group(5).strip(),
        }
    if not rows:
        raise QuoteVideoError("بنك الاقتباسات بلا صفوف صالحة: %s"
                              % bank_path)
    quote = rows.get(number)
    if quote is None:
        raise QuoteVideoError(
            "رقم الاقتباس %d خارج النطاق (البنك يحوي %d–%d)"
            % (number, min(rows), max(rows)))
    if not quote["status"].startswith("غير مستخدم"):
        raise QuoteVideoError(
            "الاقتباس %d حالته «%s» — لا يُولَّد فيديو جديد لاقتباس "
            "مستخدم" % (number, quote["status"]))
    if not quote["text"]:
        raise QuoteVideoError("نص الاقتباس %d فارغ" % number)
    if not quote["kind"]:
        raise QuoteVideoError("نوع الاقتباس %d فارغ" % number)
    return quote


def _ends_phrase(word):
    """هل تنتهي الكلمة بعلامة نهاية عبارة؟"""
    return bool(word) and (word == "—" or
                           word.endswith(_PHRASE_END_MARKS))


def _wrap_by_width(words, measure, max_width):
    """قسّم كلمات إلى سطور (كلمة كاملة في كل سطر) بقياس العرض
    الحقيقي — نواة التغليف المشتركة. كلمة واحدة أعرض من الحد
    تبقى وحدها في سطر (فيفشل التحقق لاحقًا بدل أن تُكسر)."""
    lines, cur = [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if measure(trial) <= max_width or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines or [""]


def _wrap_phrase_lines(words, measure, max_width, max_lines):
    """قسّم كلمات إلى سطور (≤ max_lines) بقياس العرض الحقيقي،
    مع تفضيل الكسر عند حدود العبارات (قاعدة lib.hook_title):
    البداية تغليف جشع بالعرض؛ ثم يُنقَل كل حد سطر إلى أقرب
    نهاية عبارة داخله إن أمكن بلا زيادة في عدد السطور وبلا
    تجاوز لحد العرض — وإلا يبقى الكسر الجشع."""
    lines = _wrap_by_width(words, measure, max_width)
    for i in range(len(lines) - 1):
        cur_words = lines[i].split()
        cand = [j for j, w in enumerate(cur_words[:-1])
                if _ends_phrase(w)]
        if not cand:
            continue
        j = cand[-1]
        head = " ".join(cur_words[:j + 1])
        rest = cur_words[j + 1:] + " ".join(lines[i + 1:]).split()
        trial = lines[:i] + [head] + _wrap_by_width(
            rest, measure, max_width)
        if (len(trial) <= max_lines
                and all(measure(ln) <= max_width for ln in trial)):
            lines = trial
    return lines


def _measure_with(font):
    """أعد دالة قياس عرض نص بخط معين (PIL + raqm، RTL)."""
    from PIL import Image, ImageDraw
    probe = Image.new("RGB", (1, 1))
    draw = ImageDraw.Draw(probe)

    def measure(text):
        return draw.textlength(text, font=font,
                               direction="rtl", language="ar")
    return measure


def autofit_lines(text, max_width=MAX_TEXT_WIDTH,
                  max_lines=MAX_LINES,
                  start_size=AUTOFIT_START_SIZE,
                  min_size=AUTOFIT_MIN_SIZE):
    """الملاءمة التلقائية: جرّب أحجام الخط من start_size نزولًا
    بخطوة 2 حتى min_size، وأعد أول حجم يتسع نصه في max_lines
    سطور بقياس العرض الحقيقي (الأكبر يتسع أولًا — فالنص الطويل
    يُعرض بأكبر حجم يتسع له، لا بأصغر حجم ممكن). يرجع
    ``(fontsize, lines)``. يُفضَّل أقل عدد سطور (سطر للقصير،
    سطران هدفًا) على أكبر حجم: يُجرَّب أولًا أكبر حجم يتسع في
    سطرين، فإن تعذّر يُجرَّب ثلاثة سطور، فإن تعذّر حتى عند
    أرضية الحجم يُرفَض الاقتباس للتقصير لا يُصغَّر أكثر."""
    if not text or not text.strip():
        raise QuoteVideoError("نص الاقتباس فارغ — لا سطور للملاءمة")
    try:
        start_size = int(start_size)
        min_size = int(min_size)
    except (TypeError, ValueError):
        raise QuoteVideoError("حجم الملاءمة غير صالح: %s–%s"
                              % (start_size, min_size))
    if start_size < min_size:
        raise QuoteVideoError("بداية الملاءمة %d أقل من أرضية الحجم "
                              "%d" % (start_size, min_size))
    from PIL import ImageFont
    words = text.split()
    if not os.path.isfile(FONT_BOLD):
        raise QuoteVideoError("ملف خط Noto Naskh Bold غير موجود: %s"
                              % FONT_BOLD)
    for target_lines in (2, max_lines):
        if target_lines < 2:
            continue
        for size in range(start_size, min_size - 1, -AUTOFIT_STEP):
            font = ImageFont.truetype(FONT_BOLD, size)
            measure = _measure_with(font)
            lines = _wrap_phrase_lines(words, measure, max_width,
                                       target_lines)
            if (len(lines) <= target_lines
                    and all(measure(ln) <= max_width for ln in lines)):
                return size, [ln for ln in lines if ln]
    raise QuoteVideoError(
        "نص الاقتباس (%d كلمة) لا يتسع في %d سطور حتى بحجم %d — "
        "قصّر النص (الملاءمة لا تنزل دون الأرضية)"
        % (len(words), max_lines, min_size))


def validate_quote_spec(spec):
    """تحقق من مواصفة فيديو اقتباس: يرجع قائمة مشاكل عربية
    (فارغة = سليمة). يفحص حارس النطاق الأوسط (أعلى الكتلة ≥ 640
    وأسفلها ≤ 1680 — أبدًا نص في الثلث العلوي)، والسطور (1–3
    سطور، كل سطر ضمن العرض الأقصى)، وحجم الخط (≥ أرضية 56)،
    والمدة (6 أو 7 أو 8 ثوانٍ)، وغياب `%` ASCII و`'` ASCII من
    النص المعروض."""
    problems = []
    y0 = spec.get("y0")
    y1 = spec.get("y1")
    if y0 is None or y1 is None:
        return ["المواصفة بلا هندسة (y0/y1)"]
    if y0 < MIDDLE_TOP:
        problems.append("كتلة النص تبدأ عند y=%d — داخل الثلث العلوي "
                        "المحظور (حده %d)" % (y0, MIDDLE_TOP))
    if y1 > MIDDLE_BOTTOM:
        problems.append("كتلة النص تنتهي عند y=%d — تتجاوز أسفل النطاق "
                        "الأوسط (%d)" % (y1, MIDDLE_BOTTOM))
    if y1 <= y0:
        problems.append("كتلة النص بلا ارتفاع (y0=%d، y1=%d)"
                        % (y0, y1))
    lines = spec.get("lines") or []
    if not lines:
        problems.append("المواصفة بلا سطور")
    if len(lines) > MAX_LINES:
        problems.append("النص %d سطور — الحد %d"
                        % (len(lines), MAX_LINES))
    fontsize = spec.get("fontsize") or 0
    if fontsize < AUTOFIT_MIN_SIZE:
        problems.append("حجم الخط %d دون الأرضية %d"
                        % (fontsize, AUTOFIT_MIN_SIZE))
    duration = spec.get("duration_seconds")
    if duration not in ALLOWED_DURATIONS:
        problems.append("المدة %r ليست 6 أو 7 أو 8 ثوانٍ" % (duration,))
    render_text = spec.get("render_text") or ""
    if "%" in render_text:
        problems.append("النص المعروض يحوي `%` ASCII — يجب تطبيعه "
                        "إلى `٪` قبل الرسم")
    if "'" in render_text:
        problems.append("النص المعروض يحوي `'` ASCII — يجب تطبيعه "
                        "إلى «» قبل الرسم")
    return problems


def build_quote_spec(quote, duration=None):
    """احسب مواصفة فيديو اقتباس (قاموس JSON خالص، حتمي).

    {"number", "kind", "text" (الأصلي)، "render_text" (المطبَّع)،
    "source"، "lines"، "fontsize"، "line_height"، "width"/"height"،
    "duration_seconds"، "frames"، "y0"/"y1" (أعلى/أسفل الكتلة
    كاملة: تسمية النوع + الفاصل + النص)، "type_y"، "divider_y"،
    "text_top"، "line_y" (y كل سطر)}.
    الكتلة ممركزة عموديًا حول منتصف الإطار (y=960) ضمن حارس
    النطاق الأوسط. يرفع QuoteVideoError عند مواصفة تخرج عن
    النطاق أو مدة خارج 6–8.
    """
    if not isinstance(quote, dict):
        raise QuoteVideoError("الاقتباس يجب أن يكون قاموسًا")
    text = (quote.get("text") or "").strip()
    kind = (quote.get("kind") or "").strip()
    if not text:
        raise QuoteVideoError("نص الاقتباس فارغ")
    if not kind:
        raise QuoteVideoError("نوع الاقتباس فارغ")
    render_text = normalize_quote_text(text)
    if duration is None:
        duration = duration_for_word_count(len(render_text.split()))
    try:
        duration = int(duration)
    except (TypeError, ValueError):
        raise QuoteVideoError("مدة الفيديو غير صالحة: %r" % (duration,))
    if duration not in ALLOWED_DURATIONS:
        raise QuoteVideoError("مدة الفيديو %d خارج 6–8 ثوانٍ" % duration)
    fontsize, lines = autofit_lines(render_text)
    line_height = int(round(fontsize * LINE_HEIGHT_RATIO))
    text_h = len(lines) * line_height
    divider_gap = int(round(DIVIDER_GAP_RATIO * line_height))
    type_h = int(round(TYPE_SIZE * 1.2))
    block_h = type_h + TYPE_GAP + DIVIDER_HEIGHT + divider_gap + text_h
    y0 = int(round(MIDDLE_CENTER_Y - block_h / 2.0))
    y1 = y0 + block_h
    type_y = y0
    divider_y = type_y + type_h + TYPE_GAP
    text_top = divider_y + DIVIDER_HEIGHT + divider_gap
    spec = {"number": quote.get("number"),
            "kind": kind, "text": text, "render_text": render_text,
            "source": quote.get("source", ""),
            "lines": lines, "fontsize": fontsize,
            "line_height": line_height,
            "width": WIDTH, "height": HEIGHT,
            "duration_seconds": duration,
            "frames": duration * FPS,
            "y0": y0, "y1": y1, "type_y": type_y,
            "divider_y": divider_y, "text_top": text_top,
            "line_y": [text_top + i * line_height
                       for i in range(len(lines))],
            "max_width": MAX_TEXT_WIDTH}
    problems = validate_quote_spec(spec)
    if problems:
        raise QuoteVideoError("؛ ".join(problems))
    return spec


def cover_fit_background(image_path):
    """ملء الإطار بالصورة مع قصّ مركزي (cover-fit): تُكبَّر الصورة
    حتى يغطي أصغر بُعديها بُعدَ الإطار المقابل، ثم يُقصّ الفائض
    من المنتصف — بلا أشرطة سوداء وبلا تشويه نسب. يرجع صورة RGB
    ‏1080×1920. يرفع QuoteVideoError عند ملف غائب أو صورة فاسدة."""
    if not image_path or not os.path.isfile(image_path):
        raise QuoteVideoError("ملف رسمة القصة غير موجود: %s"
                              % (image_path,))
    from PIL import Image
    try:
        img = Image.open(image_path).convert("RGB")
    except (OSError, ValueError) as e:
        raise QuoteVideoError("رسمة القصة غير صالحة (%s): %s"
                              % (image_path, e))
    scale = max(WIDTH / img.width, HEIGHT / img.height)
    new_size = (max(1, int(round(img.width * scale))),
                max(1, int(round(img.height * scale))))
    img = img.resize(new_size, Image.LANCZOS)
    left = (img.width - WIDTH) // 2
    top = (img.height - HEIGHT) // 2
    return img.crop((left, top, left + WIDTH, top + HEIGHT))


def fallback_background():
    """الخلفية البديلة (بلا رسمة): تدرج عمودي بألوان الاستوديو
    الذهبية الداكنة (من lib.kinetic_cards) مع توهج كريمي خفيف
    في المركز — لا ثيمات خارجية. يرجع صورة RGB ‏1080×1920."""
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (WIDTH, HEIGHT), BG_TOP)
    d = ImageDraw.Draw(img, "RGBA")
    for y in range(HEIGHT):
        if y < HEIGHT // 2:
            t = y / (HEIGHT // 2)
            c = tuple(int(BG_TOP[i] + (BG_MID[i] - BG_TOP[i]) * t)
                      for i in range(3))
        else:
            t = (y - HEIGHT // 2) / (HEIGHT // 2)
            c = tuple(int(BG_MID[i] + (BG_BOTTOM[i] - BG_MID[i]) * t)
                      for i in range(3))
        d.line([(0, y), (WIDTH, y)], fill=c + (255,))
    glow = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([-220, 480, WIDTH + 220, 1440],
               fill=CREAM + (28,))
    img = Image.alpha_composite(img.convert("RGBA"), glow)
    return img.convert("RGB")


def apply_readability(image):
    """وصفة المقروئية فوق الصورة: مزج مع الأسود بنسبة تعتيم 52%،
    ثم فينييت يخفض سطوع الزوايا إلى نحو 47% من الأصل. لا قناع
    بيضاوي إضافي خلف النص ولا توهج ملون (المواصفة)."""
    from PIL import Image, ImageFilter
    darkened = Image.blend(
        image, Image.new("RGB", (WIDTH, HEIGHT), (0, 0, 0)), DIM)
    # radial_gradient: 0 في المركز و255 في الزوايا.
    mask = Image.radial_gradient("L").resize((WIDTH, HEIGHT))
    mask = mask.filter(ImageFilter.GaussianBlur(60))
    keep = int(round(255 * VIGNETTE_CORNER_KEEP))
    alpha = mask.point(
        lambda v: int(round((v / 255.0) * (255 - keep))))
    # alpha: 0 في المركز، (255-keep) في الزوايا — أي الزوايا
    # تحتفظ بـ keep/255 من سطوعها بعد المزج مع الأسود.
    black = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 255))
    base = darkened.convert("RGBA")
    base.paste(black, (0, 0), alpha)
    return base.convert("RGB")


def build_text_layer(spec):
    """ابنِ طبقة النص الشفافة المستقلة (تسمية النوع الذهبية +
    فاصل الاستوديو الذهبي + سطور الاقتباس البيضاء بظل أسود
    مموّه)، بمحرك التشكيل الحديث (RTL). يرجع صورة RGBA
    ‏1080×1920."""
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
    problems = validate_quote_spec(spec)
    if problems:
        raise QuoteVideoError("مواصفة غير صالحة: %s"
                              % "؛ ".join(problems))
    layer = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    # الظل أولًا على طبقة مستقلة ثم تمويه — فيبقى النص نفسه حادًا.
    shadow = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    body_font = ImageFont.truetype(FONT_BOLD, spec["fontsize"])
    for line, y in zip(spec["lines"], spec["line_y"]):
        w = sd.textlength(line, font=body_font,
                          direction="rtl", language="ar")
        sd.text(((WIDTH - w) / 2, y + 4), line, font=body_font,
                fill=(0, 0, 0, 200), direction="rtl", language="ar")
    shadow = shadow.filter(ImageFilter.GaussianBlur(6))
    layer = Image.alpha_composite(layer, shadow)
    d = ImageDraw.Draw(layer)
    type_font = ImageFont.truetype(FONT_BOLD, TYPE_SIZE)
    tw = d.textlength(spec["kind"], font=type_font,
                      direction="rtl", language="ar")
    d.text(((WIDTH - tw) / 2, spec["type_y"]), spec["kind"],
           font=type_font, fill=GOLD + (255,),
           direction="rtl", language="ar")
    cx = WIDTH // 2
    dy = spec["divider_y"]
    d.line([(cx - DIVIDER_WIDTH // 2, dy + DIVIDER_HEIGHT // 2),
            (cx + DIVIDER_WIDTH // 2, dy + DIVIDER_HEIGHT // 2)],
           fill=GOLD + (255,), width=DIVIDER_HEIGHT)
    d.ellipse([cx - DIVIDER_DOT_RADIUS, dy + DIVIDER_HEIGHT // 2
               - DIVIDER_DOT_RADIUS,
               cx + DIVIDER_DOT_RADIUS, dy + DIVIDER_HEIGHT // 2
               + DIVIDER_DOT_RADIUS], fill=GOLD + (255,))
    for line, y in zip(spec["lines"], spec["line_y"]):
        w = d.textlength(line, font=body_font,
                         direction="rtl", language="ar")
        d.text(((WIDTH - w) / 2, y), line, font=body_font,
               fill=(255, 255, 255, 255),
               direction="rtl", language="ar")
    return layer


def _fade_alpha(t, duration):
    """شفافية النص عند الزمن t: دخول 0.5ث، ثبات، خروج 0.5ث."""
    p_in = min(1.0, max(0.0, t / FADE_SECONDS))
    p_out = min(1.0, max(0.0, (duration - t) / FADE_SECONDS))
    return p_in * p_out


def _rise_offset(t):
    """إزاحة الصعود عند الزمن t: 40 بكسل في بداية الدخول → 0."""
    if t >= FADE_SECONDS:
        return 0
    return int(round((1.0 - t / FADE_SECONDS) * RISE_PX))


def render_frame(spec, background, text_layer, frame_index):
    """ريندر إطار واحد: الخلفية الثابتة + طبقة النص (تلاشي/صعود)
    + شريط التقدم الذهبي. يرجع صورة RGB ‏1080×1920."""
    t = frame_index / float(FPS)
    duration = spec["duration_seconds"]
    frame = background.copy()
    alpha = _fade_alpha(t, duration)
    if alpha > 0:
        text_alpha = text_layer.split()[3].point(
            lambda v: int(round(v * alpha)))
        faded = text_layer.copy()
        faded.putalpha(text_alpha)
        frame.paste(faded, (0, _rise_offset(t)), faded)
    from PIL import ImageDraw
    d = ImageDraw.Draw(frame)
    progress = min(1.0, max(0.0, t / duration))
    bar_top = HEIGHT - PROGRESS_BAR_HEIGHT
    d.rectangle([0, bar_top, WIDTH, HEIGHT], fill=(0, 0, 0))
    gold_w = int(round(WIDTH * progress))
    if gold_w > 0:
        d.rectangle([0, bar_top, gold_w, bar_top + PROGRESS_GOLD_HEIGHT],
                    fill=GOLD)
    return frame


def assemble_frames(frames_dir, out_mp4, fps=FPS):
    """اجمع إطارات PNG المتتابعة إلى mp4 عبر ffmpeg (بلا صوت):
    H.264 (profile high، level 4.0)، yuv420p، CRF 20، veryfast،
    faststart — مواصفات الترميز نفسها في الاستوديو."""
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise QuoteVideoError("ثنائي ffmpeg غير موجود على PATH")
    pattern = os.path.join(frames_dir, "frame_%04d.png")
    first = os.path.join(frames_dir, "frame_0000.png")
    if not os.path.isfile(first):
        raise QuoteVideoError("لا إطارات في %s" % frames_dir)
    out_dir = os.path.dirname(os.path.abspath(out_mp4))
    os.makedirs(out_dir, exist_ok=True)
    # ترميز احتياطي (جولة التكييف الشامل — نمط Y2A-Auto):
    # libx264 أولًا بمواصفة الاستوديو، وغيابه/رفضه يسقط إلى
    # mpeg4 المدمج عبر سلسلة مسارات بسجل محاولات.
    from lib import route_fallback as _routes

    def _attempt(codec):
        cmd = [ffmpeg, "-y", "-v", "error",
               "-framerate", str(fps), "-i", pattern,
               "-c:v", codec]
        if codec == "libx264":
            cmd += ["-profile:v", "high", "-level", "4.0",
                    "-preset", "veryfast", "-crf", "20"]
        else:
            cmd += ["-q:v", "3"]
        cmd += ["-pix_fmt", "yuv420p", "-r", str(fps),
                "-movflags", "+faststart", "-an", out_mp4]
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, errors="replace",
                               timeout=600)
        except subprocess.TimeoutExpired:
            return False, "انتهت مهلة تجميع الإطارات عبر ffmpeg"
        except OSError as e:
            return False, "تعذر تشغيل ffmpeg: %s" % e
        if r.returncode != 0 or not os.path.isfile(out_mp4):
            return False, (r.stderr or "").strip()[:400]
        return True, out_mp4

    route, _value, log = _routes.run_route_chain(
        ["libx264", "mpeg4"], _attempt)
    if route is None:
        details = "؛ ".join("%s: %s" % (e["route"], e["detail"])
                            for e in log)
        raise QuoteVideoError("فشل تجميع الإطارات: %s" % details)
    return out_mp4


def prepare_frames_dir(frames_dir, fingerprint, frames_count):
    """جهّز مجلد الإطارات لريندر بصمة معينة.

    إطارات ريندر سابق تُعاد استخدامها فقط إن طابقت بصمتها
    (نفس الاقتباس والمدة والرسمة) — استئناف بعد انقطاع. أي
    اختلاف يمسح الإطارات القديمة كلها قبل الريندر، حتى لا
    يخرج فيديو اليوم نسخة من فيديو أمس (حادثة 15 ديسمبر
    2026: مجلد quote-work مشترك وإطارات موجودة تُتخطى).
    """
    os.makedirs(frames_dir, exist_ok=True)
    marker = os.path.join(frames_dir, "fingerprint.txt")
    previous = None
    if os.path.isfile(marker):
        with open(marker, encoding="utf-8") as fh:
            previous = fh.read()
    if previous != fingerprint:
        for name in os.listdir(frames_dir):
            if name.startswith("frame_") and name.endswith(".png"):
                os.remove(os.path.join(frames_dir, name))
        with open(marker, "w", encoding="utf-8") as fh:
            fh.write(fingerprint)
    else:
        # بصمة مطابقة: امسح أي إطار زائد عن عدد هذا الريندر
        # حتى لا يمدّ ffmpeg المدة بإطارات غريبة.
        for name in os.listdir(frames_dir):
            if name.startswith("frame_") and name.endswith(".png"):
                try:
                    index = int(name[6:-4])
                except ValueError:
                    continue
                if index >= frames_count:
                    os.remove(os.path.join(frames_dir, name))


def render_quote_video(number, illustration_path, out_path,
                       bank_path=None, duration=None, work_dir=None):
    """نقطة الدخول: اقرأ الاقتباس برقمه من البنك، وابنِ مواصفته،
    وريندر إطاراته فوق رسمته (أو الخلفية البديلة إن غابت)،
    واجمعها إلى mp4 بلا صوت.

    يرجع قاموس النتيجة (output، number، kind، duration_seconds،
    frames، width، height، fps، fontsize، lines، size_bytes).
    لا يغيّر حالة الاقتباس في البنك ولا يضيف أي صف تتبع —
    التسجيل بعد التحقق البصري والقبول فقط، بيد المنسّق.
    """
    bank = bank_path or DEFAULT_BANK_PATH
    quote = load_quote(bank, number)
    spec = build_quote_spec(quote, duration=duration)
    if illustration_path:
        background = cover_fit_background(illustration_path)
    else:
        background = fallback_background()
    background = apply_readability(background)
    text_layer = build_text_layer(spec)
    if work_dir is None:
        work_dir = os.path.join(
            os.path.dirname(os.path.abspath(out_path)), "quote-work")
    frames_dir = os.path.join(work_dir, "frames")
    fingerprint = "|".join([
        str(spec["number"]), spec["kind"], spec["text"],
        str(spec["duration_seconds"]),
        os.path.abspath(illustration_path)
        if illustration_path else "fallback"])
    prepare_frames_dir(frames_dir, fingerprint, spec["frames"])
    for i in range(spec["frames"]):
        path = os.path.join(frames_dir, "frame_%04d.png" % i)
        if os.path.isfile(path):
            continue
        render_frame(spec, background, text_layer, i).save(path)
    assemble_frames(frames_dir, out_path)
    return {"output": out_path, "number": spec["number"],
            "kind": spec["kind"], "text": spec["text"],
            "duration_seconds": spec["duration_seconds"],
            "frames": spec["frames"], "width": WIDTH,
            "height": HEIGHT, "fps": FPS,
            "fontsize": spec["fontsize"], "lines": spec["lines"],
            "size_bytes": os.path.getsize(out_path)}


def main(argv=None):
    """CLI صغير على نهج lib.kinetic_cards:
    python3 -m lib.quote_video --quote 5 --illustration رسمة.jpg
    --out quote-05-video.mp4 [--duration 7] [--bank ...].

    الأعلام للحد الأدنى فقط (رقم الاقتباس، رسمة القصة، مسار
    الخرج، مدة اختيارية) — بلا أعلام صوت/ثيم/إيقاع (قراراتها
    محسومة في المواصفة). يُختار هذا الشكل بدل أمر في studio.py
    لأن studio.py ملف مشترك ضخم تُدار أوامره مركزيًا، بينما
    الوحدة هنا مكتفية بذاتها على غرار kinetic_cards (لها main
    الخاص بها ولا أمر لها في studio.py).
    """
    parser = argparse.ArgumentParser(
        description="ريندر فيديو اقتباس صامت (1080×1920، بلا صوت) "
                    "فوق رسمة قصة من بنك الاقتباسات.")
    parser.add_argument("--quote", type=int, required=True,
                        help="رقم الاقتباس في بنك QUOTES-AR.md")
    parser.add_argument("--illustration", default=None,
                        help="مسار رسمة القصة (JPG/PNG/WebP)؛ إن غاب "
                             "يُستخدم تدرج الاستوديو الذهبي الداكن")
    parser.add_argument("--out", required=True,
                        help="مسار ملف MP4 الخرج")
    parser.add_argument("--duration", type=int, default=None,
                        choices=list(ALLOWED_DURATIONS),
                        help="مدة اختيارية 6 أو 7 أو 8 ثوانٍ "
                             "(الافتراضي يُشتق من طول الاقتباس)")
    parser.add_argument("--bank", default=None,
                        help="مسار بنك الاقتباسات "
                             "(الافتراضي بنك الخط اليومي)")
    args = parser.parse_args(argv)
    result = render_quote_video(
        args.quote, args.illustration, args.out,
        bank_path=args.bank, duration=args.duration)
    print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
