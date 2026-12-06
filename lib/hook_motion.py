#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""عنوان هوك متحرك — دخول منزلق/مكبّر/متلاشٍ متزامن مع الكابشن المقاس
(جولة «video as code» 2026-12-05 — W1، بوابة النمط #9: تجربة أولى فقط).

المشكلة (من `~/workspace/studio-work/daily-improvement/2026-12-05.md`):
أضعف بُعد في الفيديو المنشور إطاره الافتتاحي، والضعف المزمن في
الاستوديو «بلا حركة حقيقية — صور ثابتة + Ken Burns بطيء». عنوان
الهوك الثابت (`lib.hook_title` — 0–3ث في النطاق الأوسط) موجود أصلًا؛
هذه الوحدة تضيف إليه الحركة فقط، بلا تعميم قبل قياس التجربة.

الحركة (من توقيتات الكلمات المقاسة — `lib.caption_timing` — لا من
تقدير):
- الدخول: انزلاق للأعلى + تكبير 1.15 ← 1.0 + تلاشٍ للداخل، من بداية
  العبارة الأولى حتى نهاية مقطعها الأول المقاس (أول `pageBreakAfter`
  — مثل «ناسك رجع بيته...» 0.0–1.14ث في تراث الحلقة 1).
- الثبات: بعد الدخول حتى نهاية العنوان (3.0ث).
- النبضة (اختيارية): تكبير 1.0 ← 1.08 ← 1.0 على الكلمة المفتاحية
  للعبارة حين تُنطق (مثل «الدم» 1.38–1.62ث) — إن كانت الكلمة
  داخل نافذة العنوان وإلا تُتخطى مع تحذير (نمط تراكبات MLT نفسه:
  كلمة لا تُنطق لا تظهر في فراغ).

التنفيذ (مثبّت بالريندر الحي على melt 7.22 في هذا الجهاز):
- مرشح `dynamictext` لا يقبل keyframes في `size` إطلاقًا (القيمة
  «0=80;30=58» تُفسَّر حجمًا 0 فيُمحى النص كاملًا بلا خطأ) — فالتكبير
  بخطوات متقطعة: مرشح لكل خطوة بحجم ثابت (`ENTER_STEPS` خطوات
  دخول + 3 خطوات نبضة)، كل خطوة ~4 إطارات.
- keyframes في `geometry` تعمل (انزلاق y ‏945 ← ‏645 مثبّت بقياس
  البكسلات) — لكن الخطوات بحجم ثابت أبسط وحتمية في اللقطات،
  فالهندسة ثابتة داخل كل خطوة والانزلاق عبر الخطوات.
- keyframes في `fgcolour` تعمل (ألفا 0x00 ← 0xFF مثبّت) — وهنا
  ألفا ثابتة لكل خطوة (تصاعد خطي) لتبقى كل خطوة حتمية؛
  وألفا `olcolour` (الحدود) تتلاشى مع ألفا الحشوة نفسها —
  وإلا ظهر شبح حدود أسود بكامل قوته من الإطار 0 بينما الحشوة
  شفافة (عيب شوهد في لقطات التجربة الأولى قبل إصلاحه).
- التوسيط بالهندسة كما في `lib.mlt_stage._centered_geometry`
  (`dynamictext` يتجاهل halign) — وسقف التكبير يُحسب من عرض السطر
  حتى لا يتجاوز الصندوق عرض الإطار فيلتصق النص باليسار.

حدود ثابتة (من `lib.hook_title` و`lib.check` — تُقرأ منهما لا تُكتب
هنا): أبدًا في الثلث العلوي، وأبدًا متداخلًا مع منطقة الكابشنات،
والمدة 0–3.0ث بالظبط، وبلا موسيقى، والراوي Piper افتراضيًا دائمًا.

العنوان الكامل (قرار 6 ديسمبر 2026 — «اعمل الانسب»): 3 سطور +
ملاءمة تلقائية للحجم من 58 نزولًا إلى أرضية 44 (انظر
`full_title_motion_spec` + `hook_title.autofit_hook_title_spec`) —
العبارة الأولى الكاملة (73 حرفًا) لا تتسع في سطرين × 19 حرفًا
عند 58pt، وتصغيرها إلى ~30pt كان سيقتل قوة الهوك؛ فالسطور
الثلاثة بحجم لا يقل عن 44 تحفظها، والكسر عند حدود عبارات
كلما أمكن بلا زيادة في عدد السطور.
"""
import xml.etree.ElementTree as ET

from lib import check as check_lib
from lib import hook_title as hook_title_lib
from lib.caption_timing import normalize_word
from lib.mlt_stage import (HOOK_TITLE_BOX_HEIGHT, TEXT_PAD,
                           _centered_geometry, _measure_text_width,
                           format_timecode)

__all__ = ["HookMotionError", "motion_spec", "full_title_motion_spec",
           "validate_plan", "motion_text_filters", "ENTER_SCALE_FROM",
           "ENTER_SLIDE_PX", "ENTER_STEPS", "PULSE_SCALE_PEAK",
           "PULSE_STEPS"]

# دخول: تكبير 1.15 ← 1.0، انزلاق 48px للأعلى، تلاشٍ 0 ← 255.
ENTER_SCALE_FROM = 1.15
ENTER_SLIDE_PX = 48
ENTER_STEPS = 8
# نبضة الكلمة المفتاحية: 1.0 ← 1.08 ← 1.0 في 3 خطوات.
PULSE_SCALE_PEAK = 1.08
PULSE_STEPS = 3
PULSE_SCALES = (1.04, PULSE_SCALE_PEAK, 1.04)
# نهاية الدخول من أول مقطع مقاس، مقيّدة بهذا النطاق (ثوانٍ)؛
# وبلا توقيتات يُستخدم الافتراضي.
ENTER_END_MIN = 0.4
ENTER_END_MAX = 1.5
DEFAULT_ENTER_END = 1.0
# هامش أمان إضافي عند سقف التكبير (تلميح الخط ± بكسلات).
_SCALE_SAFETY_PX = 4


class HookMotionError(Exception):
    """خطأ في مواصفة حركة عنوان الهوك (رسالته عربية)."""


def _word_time(entry):
    """(نص الكلمة، بداية ث، نهاية ث) من إدخال توقيت — يقبل مخطط
    captions.json (startMs/endMs) ومخطط Whisper (start/end
    بالثواني). يرفع HookMotionError عند إدخال تالف."""
    if not isinstance(entry, dict):
        raise HookMotionError("إدخال توقيت كلمات ليس قاموسًا: %r"
                              % (entry,))
    word = entry.get("word", entry.get("w", ""))
    try:
        if "startMs" in entry or "endMs" in entry:
            start = float(entry.get("startMs", 0)) / 1000.0
            end = float(entry.get("endMs", 0)) / 1000.0
        else:
            start = float(entry.get("start", 0))
            end = float(entry.get("end", 0))
    except (TypeError, ValueError):
        raise HookMotionError("زمن كلمة غير صالح في توقيتات "
                              "الكلمات: %r" % (entry,))
    if end < start or start < 0:
        raise HookMotionError("زمن كلمة غير صالح (%s: %.2f–%.2f) — "
                              "يجب أن يكون 0 ≤ بداية ≤ نهاية"
                              % (word, start, end))
    return (word or ""), start, end


def _first_chunk_end(word_timings):
    """نهاية أول مقطع مقاس (أول كلمة `pageBreakAfter`)، أو None
    بلا فواصل."""
    for entry in (word_timings or []):
        if isinstance(entry, dict) and entry.get("pageBreakAfter"):
            _w, _s, end = _word_time(entry)
            return end
    return None


def _max_fitting_scale(spec):
    """أقصى تكبير دخول يبقي كل سطر متمركزًا: عرض الصندوق
    (عرض النص + حاشيتان) يجب ألا يتجاوز عرض الإطار — وإلا رجعت
    `_centered_geometry` للهندسة القديمة (0، width) والتصق النص
    باليسار. يُقاس العرض بخط المرشح نفسه عند الحجم الأساسي
    ويُفترض خطيًا مع الحجم (تلميح الخط ± بكسلات — يغطيه هامش
    الأمان). يرجع قيمة في [1.0, ENTER_SCALE_FROM]."""
    width = spec["width"]
    base = spec["fontsize"]
    cap = ENTER_SCALE_FROM
    for line in spec["lines"]:
        text_w = _measure_text_width(line, base)
        if text_w is None or text_w <= 0:
            continue
        room = width - 2 * TEXT_PAD - _SCALE_SAFETY_PX
        cap = min(cap, room / text_w)
    return max(1.0, cap)


def _slide_px(spec):
    """إزاحة انزلاق الدخول: 48px ما لم تدفع أسفل الكتلة داخل
    منطقة الكابشنات — فتُقلَّص حتى تبقى الكتلة فوقها (0 كحد
    أدنى: انزلاق معدوم خير من تداخل)."""
    last_y = spec["line_y"][-1]
    room = (spec["caption_zone_top"] - last_y
            - HOOK_TITLE_BOX_HEIGHT)
    return max(0, min(ENTER_SLIDE_PX, room))


def motion_spec(spec, word_timings=None, keyword=None, fps=30):
    """احسب خطة حركة عنوان هوك من مواصفته وتوقيتات كلمات مقاسة.

    spec: مواصفة `hook_title.hook_title_spec` (تُتحقق هنا).
    word_timings: قائمة توقيتات كلمات (مخطط captions.json أو
    Whisper) — تُشتق منها نهاية الدخول (نهاية أول مقطع مقاس)
    ونافذة النبضة (زمن الكلمة المفتاحية). بلا توقيتات: دخول
    افتراضي 1.0ث وبلا نبضة.
    keyword: الكلمة المفتاحية للنبضة (تُطبَّع عبر
    `caption_timing.normalize_word`) — بلا مطابقة منطوقة داخل
    نافذة العنوان تُتخطى النبضة مع تحذير في `warnings`.
    fps: معدل الإطارات (لتحويل الأزمنة إلى إطارات عند الحاجة).

    يرجع قاموسًا حتميًا: {"title","start","end","enter_end",
    "enter_source" ("measured-chunk"/"fallback")، "scale_from"،
    "slide_px"، "keyword"، "pulse" ({"start","end"} أو None)،
    "warnings"، "lines": [{"text","y_final","segments":
    [{"t0","t1","size","alpha","y"}...]}]} — مقاطع كل سطر متصلة
    تغطي [start, end] بلا فجوات. يرفع HookMotionError عند
    مواصفة غير صالحة أو مدخلات غير صالحة.
    """
    problems = hook_title_lib.validate_spec(spec)
    if problems:
        raise HookMotionError("مواصفة عنوان غير صالحة: %s"
                              % "؛ ".join(problems))
    try:
        fps = int(fps)
    except (TypeError, ValueError):
        raise HookMotionError("معدل إطارات غير صالح: %s" % (fps,))
    if fps <= 0:
        raise HookMotionError("معدل الإطارات يجب أن يكون موجبًا: %d"
                              % fps)
    if keyword is not None and not isinstance(keyword, str):
        raise HookMotionError("الكلمة المفتاحية يجب أن تكون نصًا "
                              "(وصل: %s)" % type(keyword).__name__)
    start = float(spec["start"])
    end = float(spec["end"])
    if end - start > 3.0 + 0.01 or end <= start:
        raise HookMotionError("مدة العنوان %.2f ث — يجب أن تكون "
                              "0 < مدة ≤ 3.0 ث" % (end - start))
    timings = []
    for entry in (word_timings or []):
        timings.append(_word_time(entry))
    # نهاية الدخول: نهاية أول مقطع مقاس، مقيّدة [0.4, 1.5]ث
    # وداخل نافذة العنوان؛ وبلا توقيتات/فواصل: الافتراضي.
    chunk_end = _first_chunk_end(word_timings)
    warnings = []
    if chunk_end is not None:
        enter_end = min(max(chunk_end, ENTER_END_MIN), ENTER_END_MAX)
        enter_end = min(enter_end, end - 0.2)
        enter_source = "measured-chunk"
    else:
        enter_end = min(DEFAULT_ENTER_END, end - 0.2)
        enter_source = "fallback"
        if word_timings:
            warnings.append("توقيتات الكلمات بلا فاصل مقطع — "
                            "الدخول افتراضي %.1f ث" % enter_end)
    if enter_end <= start:
        raise HookMotionError("نهاية الدخول %.2f لا تتسع داخل نافذة "
                              "العنوان (%.2f–%.2f)"
                              % (enter_end, start, end))
    # النبضة: زمن الكلمة المفتاحية المنطوقة — يجب أن تقع داخل
    # [enter_end, end]؛ وإلا تُتخطى مع تحذير (لا نبضة في فراغ).
    pulse = None
    norm_keyword = normalize_word(keyword) if keyword else ""
    if norm_keyword:
        hit = None
        for word, w_start, w_end in timings:
            if normalize_word(word) == norm_keyword:
                hit = (w_start, w_end)
                break
        if hit is None:
            warnings.append("الكلمة المفتاحية «%s» لم تُنطق في "
                            "التوقيتات المقاسة — بلا نبضة" % keyword)
        elif hit[0] < enter_end - 0.01 or hit[1] > end + 0.01:
            warnings.append("الكلمة المفتاحية «%s» تُنطق %.2f–%.2f ث "
                            "خارج نافذة العنوان بعد الدخول "
                            "(%.2f–%.2f ث) — بلا نبضة"
                            % (keyword, hit[0], hit[1],
                               enter_end, end))
        else:
            pulse = {"start": round(max(hit[0], enter_end), 3),
                     "end": round(min(hit[1], end), 3)}
            if pulse["end"] - pulse["start"] < 0.05:
                warnings.append("نافذة نبضة «%s» أقصر من 0.05 ث — "
                                "بلا نبضة" % keyword)
                pulse = None
    elif keyword:
        warnings.append("الكلمة المفتاحية فارغة بعد التطبيع — بلا نبضة")
    scale_from = _max_fitting_scale(spec)
    pulse_peak = min(PULSE_SCALE_PEAK, scale_from)
    if pulse is not None and pulse_peak <= 1.01:
        warnings.append("سقف التكبير %.2f يلغي النبضة (ذروتها "
                        "≤ 1.01) — بلا نبضة" % scale_from)
        pulse = None
    slide = _slide_px(spec)
    fontsize = spec["fontsize"]
    lines = []
    for line, y_final in zip(spec["lines"], spec["line_y"]):
        segments = []
        # الدخول: ENTER_STEPS خطوات متساوية — تكبير وتناقص
        # انزلاق خطيان، وألفا تصاعدي (i+1)/N.
        step = (enter_end - start) / ENTER_STEPS
        for i in range(ENTER_STEPS):
            frac = i / float(ENTER_STEPS - 1) if ENTER_STEPS > 1 \
                else 1.0
            scale = scale_from + (1.0 - scale_from) * frac
            segments.append({
                "t0": round(start + i * step, 4),
                "t1": round(start + (i + 1) * step, 4),
                "size": int(round(fontsize * scale)),
                "alpha": int(round(255 * (i + 1) / ENTER_STEPS)),
                "y": int(round(y_final + slide * (1.0 - frac)))})
        # الثبات والنبضة: مقاطع بحجم الأساس وألفا كاملة.
        pulse_steps = []
        if pulse is not None:
            p_step = (pulse["end"] - pulse["start"]) / PULSE_STEPS
            for j, p_scale in enumerate(PULSE_SCALES):
                pulse_steps.append({
                    "t0": round(pulse["start"] + j * p_step, 4),
                    "t1": round(pulse["start"] + (j + 1) * p_step, 4),
                    "size": int(round(fontsize
                                      * min(p_scale, pulse_peak))),
                    "alpha": 255, "y": int(y_final)})
        cursor = enter_end
        if pulse is not None:
            if pulse["start"] - cursor > 0.001:
                segments.append({"t0": round(cursor, 4),
                                 "t1": round(pulse["start"], 4),
                                 "size": fontsize, "alpha": 255,
                                 "y": int(y_final)})
            segments.extend(pulse_steps)
            cursor = pulse["end"]
        if end - cursor > 0.001:
            segments.append({"t0": round(cursor, 4),
                             "t1": round(end, 4),
                             "size": fontsize, "alpha": 255,
                             "y": int(y_final)})
        # قصّ دقيق عند نهاية العنوان (أخطاء تقريب عائمة).
        segments[-1]["t1"] = round(end, 4)
        lines.append({"text": line, "y_final": int(y_final),
                      "segments": segments})
    plan = {"title": spec["text"], "start": start, "end": end,
            "enter_end": round(enter_end, 3),
            "enter_source": enter_source,
            "scale_from": round(scale_from, 3),
            "slide_px": slide,
            "keyword": keyword,
            "pulse": pulse, "warnings": warnings,
            "fps": fps, "lines": lines}
    problems = validate_plan(plan, spec)
    if problems:
        raise HookMotionError("خطة حركة غير صالحة: %s"
                              % "؛ ".join(problems))
    return plan


def full_title_motion_spec(title, word_timings=None, keyword=None,
                           fps=30, width=720, height=1280):
    """خطة حركة لعنوان هوك كامل (3 سطور + ملاءمة تلقائية).

    يبني المواصفة بـ `hook_title.autofit_hook_title_spec`
    (3 سطور، الحجم من 58 نزولًا إلى أرضية 44، الكسر عند
    حدود عبارات كلما أمكن بلا زيادة في عدد السطور) ثم يحسب
    الخطة بـ `motion_spec` — نفس الدخول والنبضة والحدود
    (النطاق الأوسط فقط، 0–3.0ث، بلا نص في الثلث العلوي
    أبدًا، بلا تداخل مع منطقة الكابشنات). يرفع
    HookMotionError عند نص لا يتسع حتى عند أرضية الحجم.
    """
    try:
        spec = hook_title_lib.autofit_hook_title_spec(title, width,
                                                      height)
    except hook_title_lib.HookTitleError as e:
        raise HookMotionError(str(e))
    return motion_spec(spec, word_timings=word_timings,
                       keyword=keyword, fps=fps)


def validate_plan(plan, spec=None):
    """تحقق من خطة حركة: يرجع قائمة مشاكل عربية (فارغة =
    سليمة). يفحص: المدة ≤ 3.0ث، وكل y في النطاق الأوسط
    (≥ الثلث العلوي، وأسفل الكتلة فوق منطقة الكابشنات)،
    والأحجام ضمن [الأساس، الأساس × 1.15]، والألفا في
    [0, 255] متصاعدة أثناء الدخول ومنتهية بـ255، ومقاطع كل
    سطر متصلة تغطي [start, end] بلا فجوات أو تداخلات،
    والنبضة (إن وُجدت) داخل [enter_end, end]. spec
    اختياري: يُستخدم لحدود النطاق الأوسط حين يُمرَّر."""
    problems = []
    start = plan.get("start")
    end = plan.get("end")
    enter_end = plan.get("enter_end")
    if start is None or end is None or enter_end is None:
        return ["الخطة بلا توقيت (start/end/enter_end)"]
    if not (0 <= start < enter_end < end):
        problems.append("توقيت الخطة غير مرتب: %.2f/%.2f/%.2f "
                        "(يجب 0 ≤ start < enter_end < end)"
                        % (start, enter_end, end))
    if end - start > 3.0 + 0.01:
        problems.append("مدة الحركة %.2f ث تتجاوز 3.0 ث"
                        % (end - start))
    top = None
    cap_top = None
    if spec is not None:
        top = spec.get("top_limit")
        cap_top = spec.get("caption_zone_top")
    if top is None:
        top = 1280.0 * check_lib.QA_TOP_FRACTION
    fontsize = None
    if spec is not None:
        fontsize = spec.get("fontsize")
    for li, line in enumerate(plan.get("lines") or []):
        segs = line.get("segments") or []
        if not segs:
            problems.append("سطر %d بلا مقاطع حركة" % li)
            continue
        if abs(segs[0]["t0"] - start) > 0.01:
            problems.append("سطر %d يبدأ %.2f لا عند بداية العنوان "
                            "%.2f" % (li, segs[0]["t0"], start))
        if abs(segs[-1]["t1"] - end) > 0.01:
            problems.append("سطر %d ينتهي %.2f لا عند نهاية العنوان "
                            "%.2f" % (li, segs[-1]["t1"], end))
        prev_alpha = -1
        enter_done = False
        for si, seg in enumerate(segs):
            if seg["t1"] <= seg["t0"]:
                problems.append("سطر %d مقطع %d بلا مدة (%.3f–%.3f)"
                                % (li, si, seg["t0"], seg["t1"]))
            if si > 0 and abs(seg["t0"] - segs[si - 1]["t1"]) > 0.01:
                problems.append("سطر %d فجوة/تداخل بين مقطع %d "
                                "(ينتهي %.3f) ومقطع %d (يبدأ %.3f)"
                                % (li, si - 1, segs[si - 1]["t1"],
                                   si, seg["t0"]))
            y = seg.get("y")
            if y is not None:
                if y < top:
                    problems.append("سطر %d مقطع %d عند y=%d — داخل "
                                    "الثلث العلوي المحظور (حده %.0f)"
                                    % (li, si, y, top))
                if cap_top is not None and \
                        y + HOOK_TITLE_BOX_HEIGHT > cap_top:
                    problems.append("سطر %d مقطع %d أسفل كتلته %d — "
                                    "متداخل مع منطقة الكابشنات "
                                    "(تبدأ عند %d)"
                                    % (li, si, y + HOOK_TITLE_BOX_HEIGHT,
                                       cap_top))
            size = seg.get("size")
            if fontsize and size is not None:
                if size < fontsize or size > int(round(fontsize * 1.15)):
                    problems.append("سطر %d مقطع %d حجم %d خارج "
                                    "[%d, %d]"
                                    % (li, si, size, fontsize,
                                       int(round(fontsize * 1.15))))
            alpha = seg.get("alpha")
            if alpha is not None and not (0 <= alpha <= 255):
                problems.append("سطر %d مقطع %d ألفا %s خارج [0, 255]"
                                % (li, si, alpha))
            if seg["t0"] >= enter_end and not enter_done:
                enter_done = True
                if prev_alpha != 255:
                    problems.append("سطر %d ألفا نهاية الدخول %s لا "
                                    "255" % (li, prev_alpha))
            if not enter_done and alpha is not None:
                if alpha < prev_alpha:
                    problems.append("سطر %d ألفا الدخول غير متصاعدة "
                                    "(%d بعد %d)"
                                    % (li, alpha, prev_alpha))
                prev_alpha = alpha
    pulse = plan.get("pulse")
    if pulse is not None:
        if pulse["start"] < enter_end - 0.01 or pulse["end"] > end + 0.01:
            problems.append("النبضة %.2f–%.2f خارج [نهاية الدخول "
                            "%.2f، نهاية العنوان %.2f]"
                            % (pulse["start"], pulse["end"],
                               enter_end, end))
    return problems


def motion_text_filters(parent, spec, plan, fps=30):
    """ألحق مرشحات dynamictext للعنوان المتحرك بعنصر تراكتور
    MLT (parent). مرشح لكل مقطع حركة من كل سطر — بنفس خصائص
    `lib.mlt_stage._text_filter` (الخط والحجم واللون والحدود
    والحشوة)، مع `geometry` متمركزة من `_centered_geometry`
    بحجم المقطع، و`fgcolour` بألفا المقطع (#AARRGGBB)، وin/out
    بطوابع MLT (نهاية المقطع ناقص إطار واحد كما في مرشحات
    الاستوديو). يرجع قائمة معرّفات المرشحات."""
    try:
        fps = int(fps)
    except (TypeError, ValueError):
        raise HookMotionError("معدل إطارات غير صالح: %s" % (fps,))
    if fps <= 0:
        raise HookMotionError("معدل الإطارات يجب أن يكون موجبًا: %d"
                              % fps)
    problems = validate_plan(plan, spec)
    if problems:
        raise HookMotionError("خطة حركة غير صالحة: %s"
                              % "؛ ".join(problems))
    ids = []
    for li, line in enumerate(plan["lines"]):
        for si, seg in enumerate(line["segments"]):
            fid = "filter-hook-motion-l%d-s%d" % (li, si)
            filt = ET.SubElement(parent, "filter", {"id": fid})
            x, w = _centered_geometry(line["text"], seg["size"],
                                      spec["width"])
            geom = "%d %d %d %d" % (x, seg["y"], w,
                                   HOOK_TITLE_BOX_HEIGHT)
            fg = "#%02xffffff" % int(seg["alpha"])
            # الحدود تتلاشى مع الحشوة (ألفا المقطع نفسها) —
            # حدود بكامل قوتها مع حشوة شفافة تُظهر شبحًا أسود.
            ol = "#%02x000000" % int(seg["alpha"])
            for name, value in (
                    ("argument", line["text"]),
                    ("geometry", geom),
                    ("family", "Noto Naskh Arabic"),
                    ("size", seg["size"]),
                    ("weight", 700),
                    ("fgcolour", fg),
                    ("bgcolour", "#00000000"),
                    ("olcolour", ol),
                    ("outline", 2),
                    ("pad", 20),
                    ("halign", 1),
                    ("valign", 1),
                    ("mlt_service", "dynamictext"),
                    ("in", format_timecode(seg["t0"])),
                    ("out", format_timecode(seg["t1"] - 1.0 / fps))):
                el = ET.SubElement(filt, "property", {"name": name})
                el.text = str(value)
            ids.append(fid)
    return ids
