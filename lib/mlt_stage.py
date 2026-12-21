#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""خلفية تجميع بديلة عبر MLT/melt — تايم لاين XML حقيقي.

يبني ملف `.mlt` من بيان studio (نفس مدخلات headless_stage):
صور التسلسل مقاطع 5 ثوانٍ، السرد مسارًا صوتيًا، الهوك نصًا أسفل
الشاشة فوق العبارات أول 4 ثوانٍ، والعبارات نصوصًا أسفل الشاشة — ثم يريندر
عبر `melt` (إطار الوسائط الذي تقوم عليه Kdenlive وShotcut).

النصوص عبر مرشح `dynamictext` (pango — يشكّل العربية).
الصور عبر منتج `qimage` مع `ttl` بالإطارات. الصوت عبر منتج
`avformat` على مسار ثانٍ مع انتقال `mix`.

نفس ملف `.mlt` يُفتح في Kdenlive/Shotcut على جهاز حقيقي
للتعديل اليدوي لاحقًا — ميزة لا توفرها خلفية headless.
Concat يبقى الافتراضي؛ هذه الخلفية اختيارية عبر
`assemble --backend mlt` أو `run --backend mlt`.
"""
import os
import re
import signal
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from math import gcd

from lib import home_vulkan

try:
    from lib.paths import realpath, resolve_inside, safe_component
except ImportError:  # استيراد نسبي داخل حزمة lib
    from .paths import realpath, resolve_inside, safe_component


class MltError(Exception):
    """خطأ في بناء مشروع MLT أو الريندر (رسالته عربية)."""


HOOK_DURATION_SECONDS = 4.0
HOOK_FONTSIZE = 58
CAPTION_FONTSIZE = 44
# موضع الكابشن المعتمد 2026-12-18 بحكم المستخدم «احسن» على
# فيديو تجريبي أدوات الـ24: هامش سفلي 190px عند 1280
# (حافة سفلى 85.16%). صندوق عبارات MLT كان y=height-230؛
# النص مثبَّت أعلى الصندوق (valign يُتجاهل) فحافته السفلى
# الفعلية نحو height-82 لعبارة سطرين — أُزيح الصندوق
# والأسماء السفلية والهوك الافتراضي والتراكبات كلها 108px
# لأعلى معًا فبقيت علاقتها كما هي، وصارت حافة الكابشن
# السفلى نحو height-190. القيم من الأسفل عند 1280 وتُقاس
# تناسبيًا لأي ارتفاع في build_mlt.
CAPTION_BOX_Y_FROM_BOTTOM = 338
HOOK_Y_FROM_BOTTOM = 528
# قاعدة دائمة 2026-11-22: كل نصوص الشاشة أسفل فقط، ولا نص أعلى
# أبدًا. صندوق الهوك يجلس فوق صندوق العبارات مباشرة (عبارات:
# y=height-338 وارتفاع 170): y=height-528 وارتفاع 150 يترك فجوة
# ~40px بين سطر الهوك الأخير وأول سطر عبارة (هوك سطران ~144px).
# (أُلغي LOGO_RESERVE_PX مع نقل الهوك للأسفل — كان يحجز منطقة
# الشارة أعلى اليمين للهوك حين كان أعلى الشاشة.)
# qimage (Qt) للصور وdynamictext (Qt) للنصوص — كلاهما يحتاج
# جلسة X11، فيُشغَّل melt تحت `xvfb-run -a` (Xvfb مثبّت على
# الـVM). البديل pixbuf لا ينفع هنا: حزمة gdk-pixbuf في هذه
# الصورة بلا loader لـJPEG/PNG أصلًا (اتحقق 2026-11-21).
IMAGE_SERVICE = "qimage"

# هندسة التوسيط (جولة v0.1.62 — عيبا MLT من إنتاج v2 الحي):
# مرشح dynamictext في MLT 7.22 يتجاهل halign تمامًا (اتحقق
# بالريندر: halign ‏0/1/2 تعطي الإخراج نفسه بايتيًا — نص
# ملتصق بالحافة اليسرى x≈26 — عربيًا وإنجليزيًا)، ويتجاهل
# valign كذلك (صندوقا ارتفاع 150 و170 يعطيان إخراجًا متماثلًا
# بايتيًا؛ والنص مثبَّت أعلى الصندوق بإزاحة ثابتة). والتوسيط
# الوحيد الذي يعمل هو التوسيط بالهندسة: قياس عرض النص المرئي
# بـPIL بالخط نفسه الذي يستخدمه المرشح ثم وضع الصندوق
# متمركزًا حوله. وصندوق ارتفاعه = حجم الخط يقصّ النص
# (58 يقصّ سطر «مليون مرة» إلى شريط علوي فقط n=130 بكسلًا
# ساطعًا مقابل n=1005 كاملة) — الارتفاع 150 (كمرشح الهوك
# الافتراضي في الملف نفسه) يمنع القصّ، و170 لا يضيف شيئًا
# (إخراج متماثل بايتيًا مع 150) فلا يُستخدم.
# قياس PIL يبالغ قليلًا في العرض دائمًا (~2–6%: «مليون مرة»
# ‏214 بـPIL مقابل 201 مرسومة) فهو هامش أمان مدمج: ما قال
# PIL إنه يتسع على سطر واحد يتسع فعلًا عند pango.
TEXT_FONT_FILE = ("/usr/share/fonts/truetype/noto/"
                  "NotoNaskhArabic-Bold.ttf")
TEXT_PAD = 20
HOOK_TITLE_BOX_HEIGHT = 150


def _measure_text_width(text, fontsize,
                        font_file=TEXT_FONT_FILE):
    """عرض النص المرئي بالبكسل بخط المرشح نفسه (Noto Naskh
    Arabic ‏Bold — نفس family/weight في _text_filter)، أو
    None عند تعذّر القياس (ملف خط مفقود / خطأ PIL) — فيرجع
    المتصل للهندسة القديمة (fail-open، لا يكسر الإنتاج أبدًا)،
    مع تحذير stderr يسمّي النص والخط والسبب: فالرجوع الصامت
    للهندسة القديمة كان يلصق النص بالحافة اليسرى بدل توسيطه
    (dynamictext يتجاهل halign) بلا أي أثر."""
    try:
        from PIL import ImageFont
        font = ImageFont.truetype(font_file, int(fontsize))
        return float(font.getlength(text or ""))
    except Exception as exc:
        print("تحذير: تعذّر قياس عرض النص «%s» بخط %s "
              "(حجم %s) — يُستخدم صندوق بعرض الإطار كاملًا "
              "بلا توسيط: %s"
              % (text, font_file, fontsize, exc), file=sys.stderr)
        return None


def _centered_geometry(text, fontsize, width, pad=TEXT_PAD):
    """هندسة (x, box_width) متمركزة أفقيًا للنص: الصندوق بعرض
    النص + حاشيتين (pad كما في _text_filter)، متمركز في
    الإطار. إن ضاق النص عن العرض (أو تعذّر قياسه) ترجع
    الهندسة القديمة (0, width) — العبارات الأوسع من العرض
    الآمن حتى وهي متمركزة مشكلة طول محتوى لا عيب هندسة."""
    text_w = _measure_text_width(text, fontsize)
    if text_w is None:
        return 0, int(width)
    box_w = int(round(text_w)) + 2 * pad
    if box_w > int(width):
        return 0, int(width)
    return (int(width) - box_w) // 2, box_w


def format_timecode(seconds):
    """ثوانٍ عشرية → زمن MLT مثل 00:00:04.500."""
    if seconds < 0:
        seconds = 0.0
    total_ms = int(round(seconds * 1000))
    ms = total_ms % 1000
    total_s = total_ms // 1000
    s = total_s % 60
    m = (total_s // 60) % 60
    h = total_s // 3600
    return "%02d:%02d:%02d.%03d" % (h, m, s, ms)


def _prop(parent, name, value):
    el = ET.SubElement(parent, "property", {"name": name})
    el.text = str(value)
    return el


# ------------------------------------------------------------------
# جولة أنماط 2026-12-01 — خريطة الحركة حسب الموقف + عكس
# اتجاه الـpan للعربية (shorts §6.5).
#
# القواعد (من المسح، بأدلتها الموسومة هناك — ليست قوانين):
# - الاقتراب (looming) يشدّ التوتر — فكلما اشتد الموقف زاد
#   التكبير النهائي (setup ‏1.06 ← hook ‏1.12 ← tension ‏1.18).
# - التثبيت (hold) بعد الـpunchline لا قبله: twist تكبّر
#   (punch) في أول 40% ثم تثبّت على التكبير الأقصى — والتثبيت
#   قبل الكشف يقتل المفاجأة.
# - الثبات هو ما يعطي الحركة في غيره معناها: vulnerable
#   تثبيت كامل بلا حركة تقريبًا (zoom ‏1.0 ثابت).
# - اتجاه الـpan يقرأ حسب اتجاه القراءة — وهذا ينعكس
#   للعربية (RTL): اليمين = رجوع/ذكرى، والتقدّم يسير
#   من اليمين إلى اليسار. لذلك الافتراضي الجديد هنا
#   rtl=True: pan «forward» يحرّك المستطيل يسارًا (x
#   تتناقص)، وpan «back» (رجوع/ذكرى) يحرّكه يمينًا (x
#   تتزايد) — والعكس تمامًا عند rtl=False (LTR).
#   التسميات الداخلية إنجليزية كما في المسح (قرار تسميات
#   اللحظات السبع نفسه موقوف — انظر تقرير الجولة).
#
# التطبيق: مرشح MLT ‏`affine` بهندسة keyframes على منتج
# الصورة نفسه (`transition.rect` بصيغة «X/Y:WxH» — انظر
# `_affine_filter`). الصور مقصوصة مسبقًا بمقاس الإطار
# (prepare_fill_images) فالتكبير >1 يملأ الإطار دائمًا
# والـpan يجري ضمن هامش التكبير (لا أشرطة سوداء ما دام
# ‏|dx| ≤ w−W و|dy| ≤ h−H). بلا `moments` في build_mlt لا
# تُرفق أي مرشحات حركة إطلاقًا — سلوك اليوم نفسه.
# ------------------------------------------------------------------

MOMENT_MOTION = {
    # لحظة → {motion, zoom_to / zoom_from, punch_fraction}.
    "hook": {"motion": "zoom_in", "zoom_to": 1.12},
    "setup": {"motion": "zoom_in", "zoom_to": 1.06},
    "tension": {"motion": "zoom_in", "zoom_to": 1.18},
    "twist": {"motion": "punch_hold", "zoom_to": 1.15,
              "punch_fraction": 0.4},
    "vulnerable": {"motion": "hold", "zoom_to": 1.0},
    "payoff": {"motion": "zoom_out", "zoom_from": 1.15,
               "zoom_to": 1.0},
    "cta": {"motion": "drift_up", "zoom_to": 1.08},
}
MOTION_KINDS = ("zoom_in", "zoom_out", "hold", "pan",
                "drift_up", "punch_hold")
# تكبير ثابت لحركات الـpan (هامش للحركة الأفقية).
_PAN_ZOOM = 1.12
# تكبير افتراضي عند تمرير نوع حركة مباشر (بلا لحظة تحمل
# تكبيرها — مثل "zoom_in" وحده): بلا هذا كان zoom_to
# ‏1.0 فيتحول الزوم لثبات صامت (مثبّت بالريندر الحي).
_MOTION_DEFAULT_ZOOM = {"zoom_in": 1.12, "zoom_out": 1.15,
                        "punch_hold": 1.15, "drift_up": 1.08,
                        "hold": 1.0, "pan": _PAN_ZOOM}


def _zoom_rect(width, height, zoom, dx=0, dy=0):
    """مستطيل affine لتكبير zoom متمركز مع إزاحة (dx, dy) —
    بصيغة `rect` في MLT ‏(«X/Y:WxH» — وثائق TransitionAffine
    الرسمية؛ والمرشح `affine` يقرأها من `transition.rect`
    لا من خاصية `geometry` — فـ`geometry` بلا أثر هنا،
    مثبّت بالريندر: فرق بكسلات 0.0 معها)."""
    w = int(round(width * zoom))
    h = int(round(height * zoom))
    x = int(round((width - w) / 2.0 + dx))
    y = int(round((height - h) / 2.0 + dy))
    return "%d/%d:%dx%d" % (x, y, w, h)


def ken_burns_params(moment, duration, width=720, height=1280,
                     fps=30, rtl=True, direction=None,
                     zoom_to=None):
    """معلمات Ken Burns لموقف/حركة — قاموس حتمي خالص.

    moment: اسم لحظة من MOMENT_MOTION (hook/setup/tension/
    twist/vulnerable/payoff/cta) أو نوع حركة مباشر من
    MOTION_KINDS (zoom_in/zoom_out/hold/pan/drift_up/
    punch_hold). duration: مدة المقطع بالثواني.
    rtl=True (الافتراضي الجديد): اتجاه القراءة عربي —
    pan ‏«forward» يتناقص x (من اليمين إلى اليسار)، وpan
    ‏«back» (رجوع/ذكرى) يتزايد x؛ وعند rtl=False ينعكس
    الاثنان (LTR). direction: ‏"forward" (الافتراضي) أو
    "back" — صريح يغلب الافتراضي. zoom_to: تكبير نهائي
    صريح يغلب تكبير اللحظة.
    يرجع {"moment","motion","rtl","direction","zoom_from",
    "zoom_to","keyframes": [(frame, "x/y:wxh"), ...],
    "geometry": "0=...;N=...", "geometry_start",
    "geometry_end"}. يرفع MltError عند لحظة/اتجاه/مدة غير
    صالحة. صيغة الهندسة `rect` في MLT ‏(«X/Y:WxH») وتُمرَّر
    للمرشح عبر `transition.rect` (لا `geometry` — انظر
    `_affine_filter`).
    """
    if moment in MOMENT_MOTION:
        base = dict(MOMENT_MOTION[moment])
        motion = base["motion"]
    elif moment in MOTION_KINDS:
        base = {}
        motion = moment
    else:
        raise MltError("لحظة/حركة غير معروفة: %s (اللحظات: %s؛ "
                       "والحركات: %s)"
                       % (moment, "/".join(sorted(MOMENT_MOTION)),
                          "/".join(MOTION_KINDS)))
    if direction is None:
        direction = "forward"
    if direction not in ("forward", "back"):
        raise MltError("اتجاه pan غير صالح: %s (المقبول: "
                       "forward/back)" % direction)
    try:
        duration = float(duration)
    except (TypeError, ValueError):
        raise MltError("مدة مقطع Ken Burns غير صالحة: %s"
                       % (duration,))
    if duration <= 0:
        raise MltError("مدة مقطع Ken Burns يجب أن تكون موجبة: %s"
                       % duration)
    width = int(width)
    height = int(height)
    fps = int(fps)
    if width <= 0 or height <= 0 or fps <= 0:
        raise MltError("أبعاد/معدل إطارات Ken Burns غير صالح: "
                       "%dx%d @%d" % (width, height, fps))
    end_frame = max(1, int(round(duration * fps)) - 1)
    z_to = float(zoom_to) if zoom_to is not None \
        else float(base.get(
            "zoom_to", _MOTION_DEFAULT_ZOOM.get(motion, 1.0)))
    z_from = float(base.get("zoom_from", 1.0))
    if motion == "zoom_in":
        z_from, z_to = 1.0, z_to
    elif motion == "zoom_out":
        z_from = float(base.get("zoom_from", 1.15))
        z_to = 1.0
    elif motion == "hold":
        z_from = z_to = 1.0
    elif motion == "punch_hold":
        z_from, z_to = 1.0, z_to
    elif motion == "pan":
        z_from = z_to = _PAN_ZOOM
    elif motion == "drift_up":
        z_from = z_to = z_to
    if z_from < 1.0 or z_to < 1.0:
        raise MltError("تكبير Ken Burns لا يقل عن 1.0: %s ← %s"
                       % (z_from, z_to))
    # --- keyframes ---
    keyframes = []
    if motion == "punch_hold":
        # اقتراب سريع ثم تثبيت على الأقصى: التثبيت بعد
        # الـpunchline لا قبله (النقطتان الأخيرتان بنفس
        # التكبير — ثبات تام بعد الكشف).
        punch = max(1, int(round(
            end_frame * float(base.get("punch_fraction", 0.4)))))
        keyframes = [(0, _zoom_rect(width, height, z_from)),
                     (punch, _zoom_rect(width, height, z_to)),
                     (end_frame, _zoom_rect(width, height, z_to))]
    elif motion == "pan":
        # الـpan يجري ضمن هامش التكبير: slack = w − W.
        # RTL: forward ‏(تقدّم) x تتناقص (يمين ← يسار)،
        # وback ‏(رجوع/ذكرى) x تتزايد (يسار ← يمين)؛
        # وLTR عكس ذلك تمامًا.
        w = int(round(width * _PAN_ZOOM))
        slack = w - width
        if rtl:
            x0, x1 = (0, -slack) if direction == "forward" \
                else (-slack, 0)
        else:
            x0, x1 = (-slack, 0) if direction == "forward" \
                else (0, -slack)
        keyframes = [(0, _zoom_rect(width, height, _PAN_ZOOM,
                                    dx=x0)),
                     (end_frame, _zoom_rect(width, height, _PAN_ZOOM,
                                            dx=x1))]
    elif motion == "drift_up":
        # انجراف للأعلى: المستطيل يصعد (y تتناقص) عند
        # forward، ويهبط عند back؛ والعمودي لا يتأثر بـRTL.
        h = int(round(height * z_to))
        slack = (h - height) // 2
        y0, y1 = (slack, -slack) if direction == "forward" \
            else (-slack, slack)
        keyframes = [(0, _zoom_rect(width, height, z_to, dy=y0)),
                     (end_frame, _zoom_rect(width, height, z_to,
                                            dy=y1))]
    else:
        # zoom_in / zoom_out / hold: مستطيل متمركز.
        keyframes = [(0, _zoom_rect(width, height, z_from)),
                     (end_frame, _zoom_rect(width, height, z_to))]
    geometry = ";".join("%d=%s" % (f, r) for f, r in keyframes)
    return {"moment": moment, "motion": motion, "rtl": bool(rtl),
            "direction": direction,
            "zoom_from": z_from, "zoom_to": z_to,
            "keyframes": keyframes, "geometry": geometry,
            "geometry_start": keyframes[0][1],
            "geometry_end": keyframes[-1][1]}


def _affine_filter(parent, fid, params, start_tc, end_tc):
    """مرشح affine بهندسة keyframes على منتج صورة.

    الصيغة الصحيحة (وثائق MLT الرسمية FilterAffine /
    TransitionAffine): المرشح `affine` لا يملك خاصية
    `geometry` إطلاقًا — هندسته تُمرَّر عبر
    `transition.rect` بصيغة «X/Y:WxH» مع keyframes
    «إطار=X/Y:WxH»؛ و`transition.fill=1` يملأ المستطيل
    بالتكبير، و`transition.distort=0` يحفظ نسبة الأبعاد.
    (`geometry` بلا أثر هنا — مثبّت بالريندر الحي: فرق
    بكسلات 0.0 معها مقابل حركة مرئية مع `transition.rect`.)
    """
    filt = ET.SubElement(parent, "filter", {"id": fid})
    _prop(filt, "transition.rect", params["geometry"])
    _prop(filt, "transition.fill", 1)
    _prop(filt, "transition.distort", 0)
    _prop(filt, "mlt_service", "affine")
    _prop(filt, "in", start_tc)
    _prop(filt, "out", end_tc)
    return filt


# ------------------------------------------------------------------
# جولة أنماط 2026-12-01 — تراكبات مربوطة بالكلمات في الريندر
# (ai-shorts §6.7، الجزء الخاص بـlib/mlt_stage.py).
#
# ظهور كل تراكب يُحسب من توقيتات الكلمات المقاسة
# (lib/caption_timing.py — نفس مخطط captions.json:
# {"word","startMs","endMs"} — أو مخطط Whisper {"w",
# "start","end"} بالثواني كما في عبارات البيان) لا من
# توقيت ثابت. تعريفات التراكبات نفسها (kinds وحقولها) في
# lib/caption_templates.py (عامل آخر) — وهنا العقد الذي
# يُقرأ منه: كل تراكب قاموس فيه "kind" (hook/glow/list/
# counter/cta) و"text" وحقل توقيت واحد: "at_word" (نص
# الكلمة المنطوقة) أو "word_index" (فهرسها في توقيتات
# الكلمات) أو "start"/"end" صريحان بالثواني (مطلقان —
# يغلبان الكلمة). "duration" اختياري يغلب مدة النوع
# الافتراضية. كلمة لا تُنطق لا تُسقَط بصمت: تُستبعد من
# الريندر مع تحذير يسمّيها (نمط §6.2 من المسح نفسه).
# موضع CTA الافتراضي فوق منطقة أزرار المنصة: y = ثلثي
# الارتفاع (top ‏1280 من 1920 في المسح — أي الكسر 2/3)،
# داخل النطاق الأوسط فوق منطقة الكابشنات وتحت الثلث
# العلوي المحظور؛ وباقي التراكبات في صندوق الهوك
# الافتراضي أسفل الصورة (y = height−528).
# ------------------------------------------------------------------

OVERLAY_KINDS = ("hook", "glow", "list", "counter", "cta")
OVERLAY_DEFAULT_DURATIONS = {"hook": 3.0, "glow": 1.5,
                             "list": 2.0, "counter": 2.0,
                             "cta": 3.0}
_OVERLAY_FONTSIZE = {"hook": 58, "glow": 58, "cta": 58,
                     "list": 44, "counter": 44}
# كسر موضع CTA: top ‏1280 من 1920 في ai-shorts §6.7.
CTA_Y_FRACTION = 1280.0 / 1920.0


def overlay_cta_y(height):
    """y الافتراضي لتراكب CTA: فوق منطقة أزرار المنصة
    (ثلثا الارتفاع)."""
    return int(int(height) * CTA_Y_FRACTION)


def _overlay_word_time(entry):
    """(نص الكلمة، بداية ث، نهاية ث) من إدخال توقيت —
    يقبل مخطط captions.json (startMs/endMs) ومخطط Whisper
    / عبارات البيان (start/end بالثواني)."""
    word = entry.get("word", entry.get("w", ""))
    if "startMs" in entry or "endMs" in entry:
        start = float(entry.get("startMs", 0)) / 1000.0
        end = float(entry.get("endMs", 0)) / 1000.0
    else:
        start = float(entry.get("start", 0))
        end = float(entry.get("end", 0))
    return (word or ""), start, end


def _normalize_overlay_word(word):
    """تطبيع كلمة للمطابقة — عبر lib.caption_timing
    (تجريد التشكيل والترقيم وتوحيد الألف/الياء/التاء)،
    مع رجوع لتنظيف بسيط عند تعذّر الاستيراد."""
    try:
        from lib.caption_timing import normalize_word
        return normalize_word(word)
    except Exception:
        return (word or "").strip().strip("،؛؟.!…\"'()[]{}«»")


def resolve_overlay_timings(overlays, word_timings,
                            scene_start=0.0, height=1280):
    """احسب ظهور كل تراكب من توقيتات الكلمات المقاسة.

    overlays: قائمة قواميس تراكب (انظر العقد أعلاه).
    word_timings: قائمة توقيتات كلمات (مخطط captions.json
    أو Whisper). scene_start: إزاحة تُضاف لأزمنة الكلمات
    حين تكون نسبية لمشهد (0.0 = مطلقة كما في البيان).
    height: ارتفاع الإطار لحساب y (CTA ثلثا الارتفاع).
    يرجع (resolved, warnings): resolved قواميس {kind,
    text, start, end, y, source} بالثواني المطلقة؛ وكل
    تراكب بلا توقيت (كلمة لم تُنطق / فهرس خارج النطاق)
    يُستبعد مع تحذير عربي يسمّيه. يرفع MltError عند نوع
    تراكب غير معروف أو نص فارغ.
    """
    words = []
    for entry in (word_timings or []):
        try:
            words.append(_overlay_word_time(entry))
        except (TypeError, ValueError, KeyError):
            continue
    norm_words = [_normalize_overlay_word(w) for w, _s, _e in words]
    resolved = []
    warnings = []
    for ov in (overlays or []):
        if not isinstance(ov, dict):
            raise MltError("تعريف التراكب يجب أن يكون قاموسًا "
                           "(وصل: %s)" % type(ov).__name__)
        # تطبيع شكل تراكب مخطط القصة (camelCase/مللي ثانية) إلى
        # شكل هذا المحلل (snake_case/ثوانٍ): lib/caption_templates.py
        # يبني {"kind": "reveal", "atWord": ..., "startMs": ...}
        # ومخطط القصة في lib/story_schema.py يستخدم reveal لا glow.
        ov = dict(ov)
        if ov.get("kind") == "reveal":
            ov["kind"] = "glow"
        if ov.get("at_word") is None and ov.get("atWord") is not None:
            ov["at_word"] = ov.get("atWord")
        if ov.get("word_index") is None and ov.get("wordIndex") is not None:
            ov["word_index"] = ov.get("wordIndex")
        if ov.get("start") is None and ov.get("startMs") is not None:
            try:
                ov["start"] = float(ov["startMs"]) / 1000.0
            except (TypeError, ValueError):
                raise MltError("بداية تراكب %s غير صالحة: %s"
                               % (ov.get("kind"), ov.get("startMs")))
        if ov.get("end") is None and ov.get("endMs") is not None:
            try:
                ov["end"] = float(ov["endMs"]) / 1000.0
            except (TypeError, ValueError):
                raise MltError("نهاية تراكب %s غير صالحة: %s"
                               % (ov.get("kind"), ov.get("endMs")))
        kind = ov.get("kind")
        if kind not in OVERLAY_KINDS:
            raise MltError("نوع التراكب غير معروف: %s (المقبول: %s)"
                           % (kind, "/".join(OVERLAY_KINDS)))
        text = (ov.get("text") or "")
        if not isinstance(text, str):
            text = str(text)
        text = text.strip()
        if not text:
            raise MltError("تراكب %s بلا نص" % kind)
        start = ov.get("start")
        source = "explicit"
        if start is not None:
            try:
                start = float(start)
            except (TypeError, ValueError):
                raise MltError("بداية تراكب %s غير صالحة: %s"
                               % (kind, start))
            word_start = None
        else:
            word_start = None
            if ov.get("at_word") is not None:
                target = _normalize_overlay_word(ov.get("at_word"))
                if target and target in norm_words:
                    word_start = words[norm_words.index(target)][1]
                    source = "word:%s" % ov.get("at_word")
                else:
                    warnings.append(
                        "تراكب «%s» عند كلمة «%s» لم تُنطق — "
                        "يُتخطى" % (kind, ov.get("at_word")))
                    continue
            elif ov.get("word_index") is not None:
                try:
                    idx = int(ov.get("word_index"))
                except (TypeError, ValueError):
                    raise MltError("فهرس كلمة تراكب %s غير صالح: %s"
                                   % (kind, ov.get("word_index")))
                if 0 <= idx < len(words):
                    word_start = words[idx][1]
                    source = "word_index:%d" % idx
                else:
                    warnings.append(
                        "تراكب «%s» عند فهرس كلمة %d خارج "
                        "النطاق (%d كلمة) — يُتخطى"
                        % (kind, idx, len(words)))
                    continue
            else:
                warnings.append(
                    "تراكب «%s» («%s») بلا حقل توقيت "
                    "(at_word/word_index/start) — يُتخطى"
                    % (kind, text[:30]))
                continue
            start = float(word_start) + float(scene_start or 0.0)
        end = ov.get("end")
        if end is not None:
            try:
                end = float(end)
            except (TypeError, ValueError):
                raise MltError("نهاية تراكب %s غير صالحة: %s"
                               % (kind, end))
        else:
            try:
                dur = float(ov.get("duration")) \
                    if ov.get("duration") is not None \
                    else OVERLAY_DEFAULT_DURATIONS[kind]
            except (TypeError, ValueError):
                raise MltError("مدة تراكب %s غير صالحة: %s"
                               % (kind, ov.get("duration")))
            end = start + dur
        if end <= start:
            warnings.append(
                "تراكب «%s» («%s») ينتهي (%.2f) قبل بدايته "
                "(%.2f) — يُتخطى" % (kind, text[:30], end, start))
            continue
        y = overlay_cta_y(height) if kind == "cta" \
            else int(height) - round(
                HOOK_Y_FROM_BOTTOM * int(height) / 1280.0)
        resolved.append({"kind": kind, "text": text,
                         "start": round(float(start), 3),
                         "end": round(float(end), 3), "y": y,
                         "source": source})
    return resolved, warnings


def _manifest_word_timings(manifest):
    """توقيتات كلمات البيان (عبارات → كلمات w/start/end)."""
    timings = []
    for p in (manifest.get("phrases") or []):
        for w in (p.get("words") or []):
            if isinstance(w, dict) and w.get("w") is not None:
                timings.append(w)
    return timings


# ------------------------------------------------------------------
# أسماء سفلية مرسومة فعليًا داخل الفيديو (2026-12-17): خطة
# visual_plan.lower_third_plan كانت تخطط فقط؛ هنا تُحرق في
# تايم لاين MLT نفسه بمرشح dynamictext أسفل الصورة فوق صندوق
# العبارات مباشرة (y = height-448، صندوق 90 ينتهي قبل صندوق
# العبارات height-338 بفجوة 20px)، لا قبل الثانية 2 أبدًا،
# وزمن بقاء مقاس لطول النص المعروض (نفس معادلة الخطة:
# 1.6 + 0.12/حرف، سقف 4ث) ما لم يحمل الإدخال end صريحًا.
# ------------------------------------------------------------------

LOWER_THIRD_MIN_START = 2.0
LOWER_THIRD_FONTSIZE = 36
LOWER_THIRD_BOX_HEIGHT = 90
LOWER_THIRD_Y_FROM_BOTTOM = 448
_LOWER_THIRD_NAME_RE = re.compile(
    r"(?:اسمه|اسمها|يُدعى|تدعى|يدعى)\s+([\u0621-\u064A]{2,20})")


def lower_third_dwell(text):
    """زمن بقاء الاسم السفلي بالثواني — مقاس لطول النص."""
    return round(min(4.0, 1.6 + 0.12 * len(text or "")), 2)


def _lower_third_entries(manifest, lower_thirds):
    """إدخالات الأسماء: صريحة، أو من البيان، أو مستخرجة من
    عبارات السرد الموقوتة («اسمه/اسمها …» عند أول ذكر)."""
    raw = lower_thirds
    if raw is None and isinstance(manifest, dict):
        raw = manifest.get("lower_thirds")
        if raw is None:
            raw = manifest.get("characters")
    if isinstance(raw, dict):
        raw = raw.get("lower_thirds") or raw.get("characters") or []
    if raw is not None:
        return list(raw)
    entries, seen = [], set()
    for p in ((manifest or {}).get("phrases") or []):
        if not isinstance(p, dict):
            continue
        for name in _LOWER_THIRD_NAME_RE.findall(
                str(p.get("text") or "")):
            if name not in seen:
                seen.add(name)
                entries.append(
                    {"name": name, "role": "",
                     "first_seen_s": float(p.get("start") or 0.0)})
    return entries[:3]


def resolve_lower_thirds(manifest, lower_thirds=None, total=None):
    """احسب أسماء سفلية قابلة للرسم: {name, text, start, end,
    dwell}. البداية لا تسبق الثانية 2، والنهاية لا تتجاوز مدة
    الفيديو؛ إدخال خارج المدة يُتخطى مع تحذير يسمّيه."""
    resolved, warnings = [], []
    for entry in _lower_third_entries(manifest, lower_thirds):
        if not isinstance(entry, dict):
            raise MltError("تعريف الاسم السفلي يجب أن يكون "
                           "قاموسًا (وصل: %s)"
                           % type(entry).__name__)
        name = str(entry.get("name") or "").strip()
        if not name:
            continue
        role = str(entry.get("role") or "").strip()
        text = "%s — %s" % (name, role) if role else name
        raw_start = entry.get("start_s", entry.get(
            "start", entry.get("first_seen_s",
                               LOWER_THIRD_MIN_START)))
        try:
            start = max(float(raw_start), LOWER_THIRD_MIN_START)
        except (TypeError, ValueError):
            raise MltError("بداية الاسم السفلي «%s» غير صالحة: %s"
                           % (name, raw_start))
        raw_end = entry.get("end_s", entry.get("end"))
        try:
            if raw_end is not None:
                end = float(raw_end)
            elif entry.get("dwell_s") is not None:
                end = start + float(entry["dwell_s"])
            else:
                end = start + lower_third_dwell(text)
        except (TypeError, ValueError):
            raise MltError("نهاية الاسم السفلي «%s» غير صالحة"
                           % name)
        if total is not None:
            if start >= float(total):
                warnings.append(
                    "اسم سفلي «%s» يبدأ %.2fث خارج مدة الفيديو "
                    "(%.2fث) — يُتخطى" % (name, start, total))
                continue
            end = min(end, float(total))
        if end <= start:
            warnings.append(
                "اسم سفلي «%s» ينتهي (%.2f) قبل بدايته (%.2f) "
                "— يُتخطى" % (name, end, start))
            continue
        resolved.append({"name": name, "role": role, "text": text,
                         "start": round(start, 3),
                         "end": round(end, 3),
                         "dwell": round(end - start, 3)})
    return resolved, warnings


def _image_producer(root, pid, path, ttl_frames, start_tc, end_tc):
    prod = ET.SubElement(root, "producer",
                         {"id": pid, "in": start_tc, "out": end_tc})
    _prop(prod, "resource", path)
    _prop(prod, "mlt_service", IMAGE_SERVICE)
    _prop(prod, "ttl", ttl_frames)
    return prod


def _text_filter(parent, fid, text, start_tc, end_tc, fontsize, y,
                 height, width, x=0):
    filt = ET.SubElement(parent, "filter", {"id": fid})
    _prop(filt, "argument", text)
    # geometry بأربع قيم فقط (x y w h) — قيمة خامسة للشفافية
    # ("100%") تُعطّل المرشح كاملًا في MLT 7.22 فلا يظهر نص.
    # اتحقق 2026-11-21.
    _prop(filt, "geometry", "%d %d %d %d" % (x, y, width, height))
    _prop(filt, "family", "Noto Naskh Arabic")
    _prop(filt, "size", fontsize)
    _prop(filt, "weight", 700)
    _prop(filt, "fgcolour", "#ffffffff")
    _prop(filt, "bgcolour", "#00000000")
    _prop(filt, "olcolour", "#ff000000")
    _prop(filt, "outline", 2)
    _prop(filt, "pad", 20)
    _prop(filt, "halign", 1)
    _prop(filt, "valign", 1)
    _prop(filt, "mlt_service", "dynamictext")
    _prop(filt, "in", start_tc)
    _prop(filt, "out", end_tc)
    return filt


def prepare_fill_images(manifest, assets_dir, out_dir, width, height):
    """قص صور التسلسل لتملأ الإطار (scale-to-cover + قص الوسط).

    منتج qimage يلائم الصورة داخل الإطار بلا قص فيترك أشرطة سوداء
    (letterbox) — ومرشح affine (بصيغه الثلاث: geometry مباشرة،
    وtransition.*، وانتقال affine فوق مسار خلفية) لا يغيّر ذلك في
    MLT 7.22 لأن الصورة تُلائم قبل أن يراها المرشح/الانتقال
    (اتحقق عمليًا 2026-11-21 على ثلاث صيغ — بلا أي أثر). الحل:
    قص نسخ بمقاس الإطار مسبقًا بـffmpeg والإشارة إليها في ملف
    .mlt. النسخ في out_dir (بجانب ملف .mlt) فيبقى المشروع قابلًا
    للفتح في Kdenlive. يرجع قاموس {اسم الصورة: مسار النسخة}.
    """
    import shutil
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise MltError("أمر ffmpeg غير موجود — لا يمكن قص صور MLT")
    seq = list(manifest.get("sequence") or [])
    if not seq:
        raise MltError("لا صور في البيان — لا شيء يُقصّ لـMLT")
    assets_dir = realpath(assets_dir)
    out_dir = realpath(out_dir)
    os.makedirs(out_dir, exist_ok=True)
    out_dir = realpath(out_dir)
    out_paths = {}
    images_dir = os.path.join(assets_dir, "images")
    for name in seq:
        # إصلاح اختبار اختراق 2026-11-21: اسم من البيان بلا تحقق
        # كان يكتب خارج مجلد القصّ (../../escape-target.jpg).
        try:
            safe_component(name, "اسم الصورة")
            src = resolve_inside(images_dir,
                                 os.path.join(images_dir, name),
                                 "صورة MLT")
            dst = resolve_inside(out_dir, os.path.join(out_dir, name),
                                 "نسخة صورة MLT")
        except ValueError as e:
            raise MltError(str(e))
        if not os.path.isfile(src):
            raise MltError("صورة MLT غير موجودة: %s" % src)
        vf = ("scale=%d:%d:force_original_aspect_ratio=increase,"
              "crop=%d:%d" % (width, height, width, height))
        cmd = [ffmpeg, "-y", "-v", "error", "-i", src,
               "-vf", vf]
        if name.lower().endswith((".jpg", ".jpeg")):
            cmd += ["-q:v", "2"]
        cmd += [dst]
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, errors="replace",
                               timeout=120)
        except subprocess.TimeoutExpired:
            raise MltError("انتهت مهلة قص الصورة: %s" % name)
        if r.returncode != 0 or not os.path.isfile(dst):
            raise MltError("تعذر قص الصورة %s: %s"
                           % (name, (r.stderr or "").strip()[:300]))
        out_paths[name] = dst
    return out_paths


def build_mlt(manifest, title, assets_dir, video_cfg, images_dir=None,
              as_hook_title=False, subscribe_cta=False, cold_open=None,
              moments=None, overlays=None, word_timings=None,
              lower_thirds=None):
    """ابنِ نص XML لمشروع MLT من بيان studio (دالة نقية).

    images_dir (اختياري): مجلد فيه نسخ الصور بمقاس الإطار
    (من prepare_fill_images) — تُستخدم مساراته بدل
    assets_dir/images، فيملأ الإطار بلا أشرطة سوداء.
    as_hook_title: عند التفعيل يُحرق العنوان مرة واحدة بهندسة
    `hook_title_spec` (النطاق الأوسط، 0–3ث، مرشح dynamictext
    لكل سطر) بدل عنوان الأسفل 4ث — حرق واحد بلا تضاعف؛
    والافتراضي (False) بلا أي تغيير (عنوان أسفل واحد 0–4ث).
    subscribe_cta: عند التفعيل تُحرق دعوة الاشتراك القياسية
    في آخر 3 ثوانٍ بهندسة النطاق الأوسط نفسها (عبر
    `subscribe_cta_spec` + تجاوز التوقيت لآخر 3ث من المدة
    الكلية)؛ والافتراضي (False) بلا أي تغيير.
    cold_open: عند تمرير {"image": <اسم من sequence>،
    "seconds": 2.0} يُقسَّم المقطع الأول إلى منتجين: صورة
    الصدمة المسماة لأول seconds ثم الصورة الأصلية الأولى
    لباقي مدة المقطع — المدة الكلية بلا تغيير (الافتتاح
    البارد يأكل من رأس المقطع الأول لا يضيف زمنًا)؛ والصورة
    المسماة يجب أن تكون في sequence وإلا MltError عربي.
    (prepare_fill_images يقصّ الصور لتملأ الإطار أصلًا —
    فالافتتاح البارد يستخدم النسخة المقصوصة نفسها.)
    moments (اختياري — جولة أنماط 2026-12-01): لحظة/حركة
    لكل مشهد — قائمة موازية لـsequence (لحظة من
    MOMENT_MOTION أو نوع حركة من MOTION_KINDS) أو قاموس
    {اسم الصورة: لحظة}؛ وكل مقطع يُرفق به مرشح affine
    بمعلمات `ken_burns_params` (اتجاه الـpan افتراضيًا
    RTL معكوس). بلا moments لا مرشحات حركة إطلاقًا —
    سلوك اليوم نفسه. طول قائمة لا يساوي sequence →
    MltError.
    overlays (اختياري — جولة أنماط 2026-12-01): قائمة
    قواميس تراكب (العقد في `resolve_overlay_timings`)؛
    وظهور كل تراكب يُحسب من توقيتات الكلمات المقاسة
    (word_timings — أو كلمات عبارات البيان إن غابت)،
    والـCTA في y الافتراضي فوق منطقة أزرار المنصة
    (overlay_cta_y). تراكب بلا توقيت يُتخطى مع تحذير
    stderr؛ وتراكب يتجاوز المدة الكلية → MltError.
    lower_thirds (اختياري — 2026-12-17): أسماء شخصيات تُحرق
    فعليًا أسفل الصورة فوق صندوق العبارات، لا قبل الثانية 2،
    بزمن بقاء مقاس لطول النص (`resolve_lower_thirds`). بلا
    تمرير تُقرأ من manifest["lower_thirds"/"characters"]،
    وإن غابتا تُستخرج من عبارات السرد الموقوتة («اسمه…»).
    قائمة فارغة صريحة = بلا أسماء سفلية إطلاقًا.
    """
    clip_seconds = float(manifest.get(
        "image_clip_seconds",
        video_cfg.get("image_clip_seconds", 5)))
    width = int(video_cfg["width"])
    height = int(video_cfg["height"])
    fps = int(video_cfg["fps"])
    duration = float(manifest.get("narration_duration") or 0.0)
    seq = list(manifest["sequence"])
    total = clip_seconds * len(seq)
    if duration > 0 and total < duration:
        total = duration
    if total <= 0:
        raise MltError("لا مدة لمشروع MLT — البيان بلا تسلسل ولا سرد")

    root = ET.Element("mlt", {"LC_NUMERIC": "C", "version": "7.0",
                              "title": manifest.get("project", "studio"),
                              "producer": "main_bin"})
    # نسبة العرض تُحسب من الأبعاد نفسها (كانت 9/16 مثبتة — خطأ
    # للأفقي 1280×720 الذي يحتاج 16/9). إصلاح 2026-11-21.
    _g = gcd(width, height)
    ET.SubElement(root, "profile", {
        "width": str(width), "height": str(height),
        "display_aspect_num": str(width // _g),
        "display_aspect_den": str(height // _g),
        "sample_aspect_num": "1", "sample_aspect_den": "1",
        "frame_rate_num": str(fps), "frame_rate_den": "1",
        "colorspace": "709"})
    # ترتيب العناصر إلزامي: محلل XML في melt يحل المراجع بترتيب
    # المستند — مرجع أمامي (قائمة قبل منتجها) يُسقَط بصمت فيترك
    # التايم لاين فارغًا (ريندر 0.04ث). لذا: المنتجات أولًا، ثم
    # القوائم، ثم التراكتور، ثم main_bin أخيرًا. اتحقق 2026-11-21.
    clip_durs = []
    for i, name in enumerate(seq):
        start = i * clip_seconds
        dur = clip_seconds
        if i == len(seq) - 1 and duration > 0 and start + dur < duration:
            dur = duration - start
        clip_durs.append(dur)
    # الافتتاح البارد (جولة يوتيوب للربح 2026-11-30): صورة
    # الصدمة المسماة تأكل أول seconds من رأس المقطع الأول —
    # المدة الكلية ثابتة، والمقاطع التالية بلا تغيير.
    segments = [(name, dur) for name, dur in zip(seq, clip_durs)]
    if cold_open is not None:
        if not isinstance(cold_open, dict):
            raise MltError("مواصفة الافتتاح البارد يجب أن تكون "
                           "قاموسًا {\"image\", \"seconds\"}")
        cold_image = cold_open.get("image")
        try:
            cold_seconds = float(cold_open.get("seconds", 2.0))
        except (TypeError, ValueError):
            raise MltError("مدة الافتتاح البارد غير صالحة: %s"
                           % (cold_open.get("seconds"),))
        if cold_image not in seq:
            raise MltError("صورة الافتتاح البارد «%s» ليست في "
                           "تسلسل البيان — اختر صورة من المشاهد "
                           "نفسها" % (cold_image,))
        if cold_seconds <= 0 or cold_seconds >= clip_durs[0]:
            raise MltError("مدة الافتتاح البارد %.1f ث يجب أن تكون "
                           "بين 0 ومدة المقطع الأول (%.1f ث)"
                           % (cold_seconds, clip_durs[0]))
        segments = ([(cold_image, cold_seconds),
                     (seq[0], clip_durs[0] - cold_seconds)]
                    + segments[1:])
    # خريطة الحركة حسب الموقف (جولة أنماط 2026-12-01):
    # moments قائمة موازية لـsequence أو قاموس بالاسم —
    # تُطبَّع إلى {اسم الصورة: لحظة}؛ والافتتاح البارد يأخذ
    # لحظة صورته نفسها (المطابقة بالاسم لا بالفهرس).
    moment_by_name = None
    if moments is not None:
        if isinstance(moments, dict):
            moment_by_name = dict(moments)
        elif isinstance(moments, (list, tuple)):
            if len(moments) != len(seq):
                raise MltError("عدد اللحظات (%d) لا يساوي عدد "
                               "مشاهد التسلسل (%d)"
                               % (len(moments), len(seq)))
            moment_by_name = {name: moments[i]
                              for i, name in enumerate(seq)}
        else:
            raise MltError("لحظات الحركة يجب أن تكون قائمة موازية "
                           "للتسلسل أو قاموسًا بالاسم (وصل: %s)"
                           % type(moments).__name__)
    for i, (name, dur) in enumerate(segments):
        clip_end_tc = format_timecode(dur - 1.0 / fps)
        # اسم الصورة من البيان (بيانات): مكوّن واحد محصور داخل
        # مجلد الصور بعد حل الروابط — «../»/مطلق/رابط خارجي
        # يُرفض بدل أن يدخل موردًا في XML يشير خارج المشروع.
        base_dir = (images_dir if images_dir
                    else os.path.join(assets_dir, "images"))
        try:
            safe_component(name, "اسم الصورة")
            img_path = resolve_inside(
                base_dir, os.path.join(base_dir, name), "صورة MLT")
        except ValueError as e:
            raise MltError(str(e))
        prod = _image_producer(
            root, "img%d" % i, img_path,
            int(round(dur * fps)),
            format_timecode(0), clip_end_tc)
        if moment_by_name is not None:
            moment = moment_by_name.get(name)
            if moment is not None:
                # قاموس {moment, zoom_to, direction} من خطة
                # scene_motion التلقائية (2026-12-17) أو اسم
                # لحظة/حركة مباشر كما قبل.
                _kw = {}
                if isinstance(moment, dict):
                    _kw = {"zoom_to": moment.get("zoom_to"),
                           "direction": moment.get("direction")}
                    moment = moment.get("moment")
                params = ken_burns_params(moment, dur, width,
                                           height, fps=fps, **_kw)
                _affine_filter(prod, "filter-kb%d" % i, params,
                               format_timecode(0), clip_end_tc)
    # السرد
    if duration > 0:
        try:
            narration = resolve_inside(
                assets_dir,
                os.path.join(assets_dir, "audio",
                             "narration-full.wav"),
                "سرد MLT")
        except ValueError as e:
            raise MltError(str(e))
        prod = ET.SubElement(root, "producer",
                             {"id": "narration",
                              "in": format_timecode(0),
                              "out": format_timecode(duration - 1.0 / fps)})
        _prop(prod, "resource", narration)
        _prop(prod, "mlt_service", "avformat")
    # قائمة الصور — ملحوظة: in/out كل إدخال على زمن المنتج نفسه
    # (0 ← مدة المقطع)، لا زمنًا تراكميًا على التايم لاين.
    playlist = ET.SubElement(root, "playlist", {"id": "playlist0"})
    for i, (name, dur) in enumerate(segments):
        clip_end_tc = format_timecode(dur - 1.0 / fps)
        ET.SubElement(playlist, "entry", {
            "producer": "img%d" % i,
            "in": format_timecode(0),
            "out": clip_end_tc})
    # التايم لاين
    tractor = ET.SubElement(root, "tractor",
                            {"id": "timeline",
                             "title": manifest.get("project", "studio")})
    ET.SubElement(tractor, "track", {"producer": "playlist0"})
    if duration > 0:
        ET.SubElement(tractor, "track",
                      {"producer": "narration", "hide": "video"})
        trans = ET.SubElement(tractor, "transition",
                              {"id": "transition0"})
        _prop(trans, "a_track", 0)
        _prop(trans, "b_track", 1)
        _prop(trans, "mlt_service", "mix")
        _prop(trans, "always_active", 1)
        _prop(trans, "sum", 1)
    # النصوص (هوك + عبارات) — الهوك أسفل الشاشة فوق العبارات
    # مباشرة (قاعدة دائمة 2026-11-22: لا نص أعلى الشاشة أبدًا):
    # صندوقه بعرض الإطار كاملًا (أقل سطورًا) وحافته السفلى فوق
    # صندوق العبارات بفجوة ~40px.
    if title:
        if as_hook_title:
            # حرق واحد بهندسة عنوان الهوك (إصلاح التضاعف —
            # 2026-11-26): سطر لكل سطر من المواصفة، في النطاق
            # الأوسط، 0–3ث — بلا عنوان أسفل إضافي.
            from lib import hook_title as hook_title_lib
            try:
                spec = hook_title_lib.hook_title_spec(
                    title, width, height)
            except hook_title_lib.HookTitleError as e:
                raise MltError(str(e))
            for i, (line, y) in enumerate(zip(spec["lines"],
                                              spec["line_y"])):
                # عيب (أ) 2026-11-26: ارتفاع الصندوق = حجم الخط
                # (58) يقصّ النص؛ وhalign يُتجاهل في MLT 7.22
                # فيلتصق السطر باليسار — فالارتفاع 150 والتوسيط
                # بالهندسة معًا (انظر _centered_geometry).
                hx, hw = _centered_geometry(line, spec["fontsize"],
                                            width)
                _text_filter(
                    tractor, "filter-hook%d" % i, line,
                    format_timecode(spec["start"]),
                    format_timecode(spec["end"] - 1.0 / fps),
                    spec["fontsize"], y, HOOK_TITLE_BOX_HEIGHT, hw, hx)
        else:
            # الهوك الافتراضي: مرشح واحد بالعنوان كاملًا — هو
            # أيضًا ملتصق باليسار (هامشا عنوان «قصتك ممكن
            # تتشاف مليون مرة» 26 يسارًا مقابل 63 يمينًا في
            # ريندر داكن) فيُمركز بالهندسة حين يتسع على سطر
            # واحد، ويرجع للهندسة القديمة حين يلتف (طول محتوى).
            hx, hw = _centered_geometry(title, HOOK_FONTSIZE, width)
            _text_filter(tractor, "filter-hook", title,
                         format_timecode(0),
                         format_timecode(HOOK_DURATION_SECONDS - 1.0 / fps),
                         HOOK_FONTSIZE,
                         height - round(HOOK_Y_FROM_BOTTOM
                                        * height / 1280.0),
                         150, hw, hx)
    if subscribe_cta:
        # دعوة الاشتراك في آخر 3 ثوانٍ (جولة يوتيوب للربح
        # 2026-11-30): هندسة النطاق الأوسط عبر
        # subscribe_cta_spec (المبنية على hook_title_spec)،
        # والتوقيت آخر 3ث من المدة الكلية — مرشح dynamictext
        # لكل سطر، بهندسة متمركزة كالهوك.
        from lib import hook_title as hook_title_lib
        try:
            cta_spec = hook_title_lib.subscribe_cta_spec(
                hook_title_lib.SUBSCRIBE_CTA_TEXT, total, width, height)
        except hook_title_lib.HookTitleError as e:
            raise MltError(str(e))
        for i, (line, y) in enumerate(zip(cta_spec["lines"],
                                          cta_spec["line_y"])):
            cx, cw = _centered_geometry(line, cta_spec["fontsize"],
                                        width)
            _text_filter(
                tractor, "filter-cta%d" % i, line,
                format_timecode(cta_spec["start"]),
                format_timecode(cta_spec["end"] - 1.0 / fps),
                cta_spec["fontsize"], y, HOOK_TITLE_BOX_HEIGHT, cw, cx)
    for i, p in enumerate(manifest.get("phrases", [])):
        # عيب (ب) 2026-11-26: العبارات تتجاهل halign فتلتصق
        # باليسار (x≈22 < هامش 36) — توسيط بالهندسة، والرجوع
        # للهندسة القديمة حين يتعذّر القياس أو يضيق النص.
        # جولة تزامن الكلمات 2026-11-29: عرض تراكمي كلمة
        # بكلمة بدل العبارة كاملة دفعة واحدة (كانت الكلمات
        # تظهر قبل نطقها بمتوسط 3.15ث). الهندسة تُحسب مرة
        # واحدة من نص العبارة الكامل وتُستخدم لكل خطواتها —
        # فلا يقفز موضع الكتلة مع تراكم الكلمات.
        px, pw = _centered_geometry(p["text"], CAPTION_FONTSIZE,
                                     width)
        words = p.get("words") or []
        if not words:
            # بيان قديم بلا توقيتات كلمات: مرشح العبارة الواحد
            # كما قبل (توافق خلفي).
            _text_filter(tractor, "filter-phrase%d" % i, p["text"],
                         format_timecode(float(p["start"])),
                         format_timecode(float(p["end"]) - 1.0 / fps),
                         CAPTION_FONTSIZE,
                         height - round(CAPTION_BOX_Y_FROM_BOTTOM
                                        * height / 1280.0),
                         170, pw, px)
            continue
        phrase_end = float(p["end"])
        for k, w in enumerate(words):
            w_start = float(w["start"])
            w_end = float(w["end"])
            if w_end <= w_start:
                # قاعدة capite نفسها: كلمة بلا مدة تُمدَّد.
                w_end = w_start + 0.10
            if k + 1 < len(words):
                step_end = min(float(words[k + 1]["start"]),
                               phrase_end)
            else:
                step_end = phrase_end
            # نهاية الخطوة = بداية التالية (بلا تداخل)؛ وناقص
            # إطار واحد كما في مرشح العبارة الواحد.
            step_out = step_end - 1.0 / fps
            if step_out < w_start:
                step_out = w_start
            _text_filter(
                tractor,
                ("filter-phrase%d" % i if len(words) == 1
                 else "filter-phrase%d-w%d" % (i, k)),
                " ".join(str(x["w"]) for x in words[:k + 1]),
                format_timecode(w_start),
                format_timecode(step_out),
                CAPTION_FONTSIZE,
                         height - round(CAPTION_BOX_Y_FROM_BOTTOM
                                        * height / 1280.0),
                         170, pw, px)
    if overlays:
        # تراكبات مربوطة بالكلمات (جولة أنماط 2026-12-01):
        # الظهور من توقيتات الكلمات المقاسة لا من توقيت
        # ثابت؛ والـCTA في y الافتراضي فوق منطقة أزرار
        # المنصة. بلا word_timings تُشتق من كلمات عبارات
        # البيان نفسها.
        timings = word_timings if word_timings is not None \
            else _manifest_word_timings(manifest)
        resolved, ov_warnings = resolve_overlay_timings(
            overlays, timings, height=height)
        for warn in ov_warnings:
            print("تحذير: %s" % warn, file=sys.stderr)
        for j, ov in enumerate(resolved):
            if ov["start"] < 0 or ov["end"] > total \
                    or ov["end"] <= ov["start"]:
                raise MltError("توقيت تراكب «%s» («%s»: %.2f–%.2f ث) "
                               "خارج مدة الفيديو (%.2f ث)"
                               % (ov["kind"], ov["text"][:30],
                                  ov["start"], ov["end"], total))
            fontsize = _OVERLAY_FONTSIZE[ov["kind"]]
            ox, ow = _centered_geometry(ov["text"], fontsize, width)
            _text_filter(
                tractor, "filter-overlay-%s%d" % (ov["kind"], j),
                ov["text"], format_timecode(ov["start"]),
                format_timecode(ov["end"] - 1.0 / fps),
                fontsize, ov["y"], HOOK_TITLE_BOX_HEIGHT, ow, ox)
    # الأسماء السفلية (2026-12-17): تُحرق فعليًا أسفل الصورة
    # فوق صندوق العبارات، بعد الثانية 2، بزمن بقاء مقاس —
    # آخر مرشحات النص فتظهر فوق العبارات عند أي تداخل.
    thirds, third_warnings = resolve_lower_thirds(
        manifest, lower_thirds, total=total)
    for warn in third_warnings:
        print("تحذير: %s" % warn, file=sys.stderr)
    for j, third in enumerate(thirds):
        tx, tw = _centered_geometry(
            third["text"], LOWER_THIRD_FONTSIZE, width)
        _text_filter(
            tractor, "filter-lower-third%d" % j, third["text"],
            format_timecode(third["start"]),
            format_timecode(third["end"] - 1.0 / fps),
            LOWER_THIRD_FONTSIZE,
            height - round(LOWER_THIRD_Y_FROM_BOTTOM
                           * height / 1280.0),
            LOWER_THIRD_BOX_HEIGHT, tw, tx)
    # قائمة main_bin أخيرًا: نقطة دخول melt إلى التراكتور.
    main_bin = ET.SubElement(root, "playlist", {"id": "main_bin"})
    ET.SubElement(main_bin, "entry", {
        "producer": "timeline",
        "in": format_timecode(0),
        "out": format_timecode(total - 1.0 / fps)})
    return ET.tostring(root, encoding="unicode", xml_declaration=True)


def find_melt():
    """ابحث عن ثنائي melt على PATH."""
    import shutil
    path = shutil.which("melt")
    if path:
        return path
    raise MltError(
        "ثنائي melt غير موجود — ثبّته عبر apt:\n"
        "  sudo apt-get install -y melt")


def render_mlt(mlt_path, out_path, timeout=900):
    """ريندر ملف .mlt عبر melt إلى mp4. يرجع قاموس النتيجة.

    يُشغَّل melt تحت `xvfb-run -a` لأن منتجات Qt (qimage
    للصور وdynamictext للنصوص) ترفض العمل بلا جلسة X11
    («The MLT Qt module requires a X11 environment») وتترك
    الإطارات شفافة.

    عند انتهاء المهلة يُعاد الريندر مرة واحدة تلقائيًا (بعرض
    X جديد) قبل اعتباره فشلًا — عيب 2026-11-28: ريندر علّق
    900ث مرة واحدة أثناء المجموعة الكاملة تحت ضغط.
    """
    mlt_path = realpath(mlt_path)
    out_path_real = realpath(out_path)
    if not os.path.isfile(mlt_path):
        raise MltError("ملف مشروع MLT غير موجود: %s" % mlt_path)
    melt = find_melt()
    import shutil
    xvfb = shutil.which("xvfb-run")
    cmd = []
    if xvfb:
        cmd += [xvfb, "-a"]
    cmd += [melt, mlt_path, "-consumer",
            "avformat:%s" % out_path_real,
            "vcodec=libx264", "preset=veryfast", "crf=20",
            "acodec=aac"]
    out_dir = os.path.dirname(out_path_real)
    os.makedirs(out_dir, exist_ok=True)
    t0 = time.time()
    # Popen في جلسة عمليات خاصة: عند انتهاء المهلة يجب قتل
    # مجموعة العمليات كلها — subprocess.run يقتل xvfb-run فقط
    # ويترك melt يتيمًا يريندر للأبد (شوهد حيًا 2026-11-22
    # بعد مهلة 900ث، بلا ملف خرج، ويستهلك 120% CPU).
    # إعادة محاولة واحدة عند المهلة (عيب 2026-11-28: ريندر
    # علّق 900ث مرة واحدة أثناء المجموعة الكاملة تحت ضغط —
    # إعادة المحاولة بعرض X جديد تنجح عادة؛ والفشل بعد
    # محاولتين خطأ حقيقي).
    stdout = stderr = ""
    proc = None
    for attempt in (1, 2):
        try:
            proc = subprocess.Popen(cmd, stdout=subprocess.PIPE,
                                    stderr=subprocess.PIPE, text=True, errors="replace",
                                    env=home_vulkan.vulkan_env(),
                                    start_new_session=True)
            stdout, stderr = proc.communicate(timeout=timeout)
            break
        except subprocess.TimeoutExpired:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except (ProcessLookupError, PermissionError):
                pass
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                pass
            if attempt == 1:
                # ملف خرج جزئي محتمل — أزله قبل إعادة المحاولة.
                try:
                    os.remove(out_path_real)
                except OSError:
                    pass
                continue
            raise MltError("انتهت مهلة ريندر melt (%d ثانية) بعد "
                           "محاولتين — أعد المحاولة والجهاز فاضٍ"
                           % timeout)
        except OSError as e:
            raise MltError("تعذر تشغيل melt: %s" % e)
    if proc.returncode != 0:
        tail = ((stderr or "") + (stdout or ""))[-1200:]
        raise MltError("فشل ريندر melt (رمز الخروج %d):\n%s"
                       % (proc.returncode, tail))
    if not os.path.isfile(out_path_real):
        raise MltError("انتهى ريندر melt دون إنشاء ملف الخرج: %s"
                       % out_path)
    return {"output": out_path,
            "seconds": round(time.time() - t0, 1),
            "size_bytes": os.path.getsize(out_path_real)}
