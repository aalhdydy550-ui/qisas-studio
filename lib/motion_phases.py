#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""مراحل حركة المشاهد من عبارات الكابشن المقاسة.

نمط مسح claude-ai ‏#3: يُقسَّم المشهد إلى مراحل موقَّتة، كل مرحلة
مربوطة بعبارة منطوقة. هذا الموديول يبني تلك المراحل من عبارات
``captions.json`` المقاسة (أو من توقيتات الكلمات المقاسة في
``lib.caption_timing``) + خطة لقطات، بلا إعادة قياس للتوقيت:
المدخلات توقيتات مقاسة جاهزة، والمخرجات مراحل حتمية.

قواعد صارمة (كل مخالفة ترفع ``ValueError`` برسالة واضحة):

* الحركة تتبع الكلام ولا تسبقه أبدًا: لا مرحلة تبدأ قبل بداية
  عبارتها (``phase.start >= phrase.start`` دائمًا).
* لا تداخل أبدًا بين مرحلتين على العنصر نفسه.
* الفجوات بين العبارات تصبح مراحل ``hold`` (العنصر ثابت بلا
  حركة) — فلا فراغ بلا مرحلة يغطيه.
* مدخلات غير صالحة مرفوضة: عبارات فارغة، ``end <= start``،
  حركة خارج المفردات، عنصر خارج العناصر، فهرس عبارة خارج النطاق.

كل عبارة تولّد لكل عنصر مطبَّق عليها ثلاث مراحل بالترتيب:
``enter`` (دخول) ثم ``hold`` (ثبات) ثم ``exit`` (خروج ينتهي
عند نهاية العبارة تمامًا). مدد الدخول/الخروج حتمية ومقيّدة
بثلث مدة العبارة حتى لا تلتهم العبارات القصيرة.
"""
import math

__all__ = ["MOTIONS", "ELEMENTS", "ENTER_SECONDS", "EXIT_SECONDS",
           "build_phases", "phrases_from_word_timings", "to_frames",
           "phases_for_element"]

# مفردات الحركة الوحيدة المسموحة (من مسح «video as code»).
MOTIONS = frozenset({"none", "slide_up", "zoom_in", "fade", "pan"})
# العناصر التي يمكن أن تحمل حركة.
ELEMENTS = frozenset({"title", "caption", "image"})

ENTER_SECONDS = 0.4
EXIT_SECONDS = 0.3

# خطة افتراضية إن لم تُمرَّر خطة لقطات: الكابشن يتلاشى دخولًا،
# والصورة تقترب ببطء. العنوان لا يظهر إلا بخطة تذكره صراحةً.
_DEFAULT_SHOTS = ({"element": "caption", "motion": "fade"},
                  {"element": "image", "motion": "zoom_in"})


def _is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) \
        and math.isfinite(value)


def _validate_phrases(phrases):
    """تحقّق من قائمة عبارات ``captions.json`` (``start``/``end``/
    ``text`` بالثواني) وارجع نسخة مرتبة بالبداية."""
    if not isinstance(phrases, (list, tuple)):
        raise ValueError("العبارات يجب أن تكون قائمة، لا %s"
                         % type(phrases).__name__)
    if not phrases:
        raise ValueError("قائمة العبارات فارغة — لا مراحل بلا كلام")
    clean = []
    for i, p in enumerate(phrases):
        if not isinstance(p, dict):
            raise ValueError("العبارة %d ليست قاموسًا" % i)
        for key in ("start", "end", "text"):
            if key not in p:
                raise ValueError("العبارة %d ناقصة الحقل %r" % (i, key))
        start, end = p["start"], p["end"]
        if not _is_number(start) or not _is_number(end):
            raise ValueError(
                "العبارة %d: start/end يجب أن يكونا رقمين (%r, %r)"
                % (i, start, end))
        if start < 0:
            raise ValueError("العبارة %d: start سالب (%s)" % (i, start))
        if end <= start:
            raise ValueError(
                "العبارة %d: end (%s) يجب أن يكون أكبر من start (%s)"
                % (i, end, start))
        if not isinstance(p["text"], str) or not p["text"].strip():
            raise ValueError("العبارة %d: text فارغ" % i)
        clean.append({"start": float(start), "end": float(end),
                      "text": p["text"]})
    clean.sort(key=lambda p: p["start"])
    for i in range(1, len(clean)):
        if clean[i]["start"] < clean[i - 1]["end"]:
            raise ValueError(
                "العبارة %d تبدأ (%s) قبل نهاية السابقة (%s) — "
                "العبارات المتداخلة مرفوضة"
                % (i, clean[i]["start"], clean[i - 1]["end"]))
    return clean


def _validate_shots(shot_plan, n_phrases):
    """تحقّق من خطة اللقطات وارجعها قائمة موحّدة.

    كل لقطة ``{"element", "motion", "phrase" (اختياري)}``؛ بلا
    ``phrase`` تُطبَّق اللقطة على كل العبارات. ``phrase`` فهرس
    عبارة (0-based) يقيّد اللقطة بتلك العبارة وحدها.
    """
    if shot_plan is None:
        return [dict(s, phrase=None) for s in _DEFAULT_SHOTS]
    if not isinstance(shot_plan, (list, tuple)) or not shot_plan:
        raise ValueError("خطة اللقطات يجب أن تكون قائمة غير فارغة")
    clean = []
    for i, shot in enumerate(shot_plan):
        if not isinstance(shot, dict):
            raise ValueError("اللقطة %d ليست قاموسًا" % i)
        element = shot.get("element")
        motion = shot.get("motion")
        if element not in ELEMENTS:
            raise ValueError(
                "اللقطة %d: عنصر غير معروف %r (المسموح: %s)"
                % (i, element, ", ".join(sorted(ELEMENTS))))
        if motion not in MOTIONS:
            raise ValueError(
                "اللقطة %d: حركة غير معروفة %r (المسموح: %s)"
                % (i, motion, ", ".join(sorted(MOTIONS))))
        phrase = shot.get("phrase")
        if phrase is not None:
            if (not isinstance(phrase, int) or isinstance(phrase, bool)
                    or not 0 <= phrase < n_phrases):
                raise ValueError(
                    "اللقطة %d: فهرس عبارة خارج النطاق %r "
                    "(العبارات: 0..%d)" % (i, phrase, n_phrases - 1))
        clean.append({"element": element, "motion": motion,
                      "phrase": phrase})
    return clean


def _phrase_phases(phrase, index, element, motion):
    """مراحل enter/hold/exit لعبارة واحدة على عنصر واحد."""
    start, end = phrase["start"], phrase["end"]
    dur = end - start
    enter_dur = min(ENTER_SECONDS, dur / 3.0)
    exit_dur = min(EXIT_SECONDS, dur / 3.0)
    enter_end = start + enter_dur
    exit_start = end - exit_dur
    phases = [
        {"element": element, "motion": motion, "kind": "enter",
         "start": start, "end": enter_end,
         "text": phrase["text"], "phrase_index": index},
        {"element": element, "motion": "none", "kind": "hold",
         "start": enter_end, "end": exit_start,
         "text": phrase["text"], "phrase_index": index},
        {"element": element, "motion": motion, "kind": "exit",
         "start": exit_start, "end": end,
         "text": phrase["text"], "phrase_index": index},
    ]
    return phases


def build_phases(phrases, shot_plan=None):
    """ابنِ مراحل الحركة من عبارات مقاسة + خطة لقطات.

    ``phrases``: قائمة ``{"start", "end", "text"}`` بالثواني
    (شكل ``captions.json``). ``shot_plan``: قائمة لقطات
    ``{"element", "motion", "phrase"?}`` أو None للافتراضي.

    يرجع قائمة مراحل مرتبة زمنيًا، كل مرحلة قاموس
    ``{"element", "motion", "kind", "start", "end", "text",
    "phrase_index"}``؛ و``kind`` إما ``enter``/``hold``/``exit``،
    و``phrase_index`` هو فهرس العبارة أو None لمرحلة فجوة.
    مراحل الفجوة ``hold`` بحركة ``none`` ونص فارغ.
    """
    clean_phrases = _validate_phrases(phrases)
    shots = _validate_shots(shot_plan, len(clean_phrases))
    phases = []
    for element in sorted({s["element"] for s in shots}):
        element_shots = [s for s in shots if s["element"] == element]
        for i, phrase in enumerate(clean_phrases):
            applicable = [s for s in element_shots
                          if s["phrase"] is None or s["phrase"] == i]
            for shot in applicable:
                phases.extend(
                    _phrase_phases(phrase, i, element, shot["motion"]))
            # فجوة بعد العبارة تصبح hold — فقط إن كان العنصر
            # ظاهرًا قبل الفجوة وبعدها (لقطة مطبَّقة على
            # العبارتين)؛ وإلا فلا شيء يُثبَّت في الفجوة.
            if i + 1 < len(clean_phrases):
                next_active = any(
                    s["phrase"] is None or s["phrase"] == i + 1
                    for s in element_shots)
                gap_start = phrase["end"]
                gap_end = clean_phrases[i + 1]["start"]
                if applicable and next_active and gap_end > gap_start:
                    phases.append(
                        {"element": element, "motion": "none",
                         "kind": "hold", "start": gap_start,
                         "end": gap_end, "text": "",
                         "phrase_index": None})
    phases.sort(key=lambda p: (p["start"], p["end"], p["element"]))
    # ضمان أخير: لا تداخل على العنصر نفسه مهما كان المدخل.
    last_end = {}
    for p in phases:
        prev = last_end.get(p["element"])
        if prev is not None and p["start"] < prev - 1e-9:
            raise ValueError(
                "تداخل داخلي على العنصر %r عند %s — خطأ في البناء"
                % (p["element"], p["start"]))
        last_end[p["element"]] = max(prev or 0.0, p["end"])
    return phases


def phrases_from_word_timings(timings):
    """جمّع توقيتات كلمات مقاسة (شكل ``lib.caption_timing``:
    ``{"word", "startMs", "endMs", "pageBreakAfter"}``) إلى عبارات
    ``{"start", "end", "text"}`` بالثواني — نفس تقطيع
    ``write_srt``: عبارة تنتهي عند كل ``pageBreakAfter``.

    لا تقيس توقيتًا جديدًا؛ تعيد تشكيل توقيتات مقاسة فقط.
    """
    if not isinstance(timings, (list, tuple)) or not timings:
        raise ValueError("توقيتات الكلمات فارغة — لا عبارات بلا كلمات")
    phrases, cur = [], []
    for i, w in enumerate(timings):
        if not isinstance(w, dict):
            raise ValueError("الكلمة %d ليست قاموسًا" % i)
        for key in ("word", "startMs", "endMs"):
            if key not in w:
                raise ValueError("الكلمة %d ناقصة الحقل %r" % (i, key))
        if not _is_number(w["startMs"]) or not _is_number(w["endMs"]):
            raise ValueError("الكلمة %d: startMs/endMs غير رقميين" % i)
        if w["endMs"] < w["startMs"]:
            raise ValueError("الكلمة %d: endMs قبل startMs" % i)
        cur.append(w)
        if w.get("pageBreakAfter"):
            phrases.append(cur)
            cur = []
    if cur:
        phrases.append(cur)
    out = []
    for p in phrases:
        out.append({"start": p[0]["startMs"] / 1000.0,
                    "end": p[-1]["endMs"] / 1000.0,
                    "text": " ".join(w["word"] for w in p)})
    return out


def phases_for_element(phases, element):
    """مراحل عنصر واحد مرتبة زمنيًا (أو قائمة فارغة)."""
    if element not in ELEMENTS:
        raise ValueError("عنصر غير معروف %r" % (element,))
    return [p for p in sorted(phases, key=lambda p: p["start"])
            if p["element"] == element]


def to_frames(phases, fps=30):
    """حوّل مراحل (ثوانٍ) إلى إطارات حتمية (عدد صحيح، ``fps``).

    يرجع نسخًا من المراحل مع حقلي ``start_frame``/``end_frame``
    (تقريب لأقرب إطار، ``end_frame >= start_frame`` دائمًا).
    """
    if not _is_number(fps) or fps <= 0:
        raise ValueError("fps يجب أن يكون رقمًا موجبًا (%r)" % (fps,))
    out = []
    for p in phases:
        q = dict(p)
        q["start_frame"] = int(round(p["start"] * fps))
        q["end_frame"] = max(q["start_frame"],
                             int(round(p["end"] * fps)))
        out.append(q)
    return out
