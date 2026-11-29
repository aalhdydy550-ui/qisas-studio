#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""مُقيّم مقاطع قبل القص — جولة Hermes v0.1.66 (المرحلة 0، T1).

يقيّم مرشحات خط القص (نوافذ `shorts_cut` أو أجزاء
`scene_shorts`) على ثلاثة أبعاد (0..1 لكل بُعد)، ويخرج قائمة
مرتبة يختار منها القصّاص — بلا تغيير في منطق اختيار
`cut_shorts`/`cut_scene_shorts`، وبلا شبكة، وبلا استدعاء
نموذج؛ حتمي (نفس المدخلات ← نفس المخرجات).

الأبعاد والأوزان (ثابتة):
- الهوك 0.40 — `lib.dna.score_hook` على العبارة الافتتاحية
  للمقطع، مع `story_text` = نص عبارات المقطع كاملًا (ليُقاس
  بُعد العائد داخل المقطع)، مطبَّعًا 0–10 ← 0–1. إعادة
  استخدام لا قائمة كلمات جديدة؛ وبلا عبارات تكون الدرجة 0.0
  (لا خطأ).
- الاكتفاء الذاتي 0.30 — على مستوى المقطع، من نص عباراته:
  الإعداد في النصف الأول من النص (سؤال/موقف: كلمة استفهام
  أو صراع أو تشويق من قوائم `dna` نفسها) + الحل في النصف
  الثاني (انقلاب/جواب/عبرة: كلمة من `dna.TWIST_WORDS` أو
  `dna.PAYOFF_WORDS`)؛ كل نصف 0.5. وإحالة معلّقة لخارج
  المقطع («الجزء اللي فات» أو «زي ما قلنا» — نفس عبارتي
  فحص القائم بذاته في `dna.score_hook`) تُصفّر البُعد كاملًا.
  بلا عبارات تكون الدرجة 0.0.
- ذروة القيمة 0.30 — وجود عائد/انقلاب/عبرة داخل المقطع
  (كلمة من `dna.TWIST_WORDS` أو `dna.PAYOFF_WORDS` في إحدى
  عباراته) وموضعه: في وسط المقطع (بعد أول 20% وقبل آخر
  10%) = 1.0؛ وإن وُجد فقط في الثواني الأخيرة (آخر 10%)
  = 0.5؛ وإن وُجد فقط في أول 20% (إعداد صرف لا ذروة)
  = 0.25؛ وبلا عائد/انقلاب/عبرة = 0.0. الموضع من منتصف
  العبارة الزمني نسبةً إلى المقطع (أو من ترتيب العبارة إن
  غاب توقيتها). بلا قوائم كلمات جديدة.

المجموع: مجموع موزون مقرّب لـ4 منازل (نفس اتفاقية
`score_window`/`score_part`) + سبب عربي يسرد قيم الأبعاد
الثلاث.

حدود المدة: 60–100 ثانية — نفس ثوابت
`shorts_cut.SHORT_MIN_SECONDS/SHORT_MAX_SECONDS`. مقطع خارج
الحدود يرفع `ClipEvaluatorError` (رسالة عربية)؛ والمحول
`evaluate_parts` يقيّم الأجزاء المكتملة فقط (60–100ث) لأن
الأجزاء غير المكتملة خارج صيغة القص أصلًا ولا يُقصّ منها
شورت (`cut_scene_shorts` يتركها بلا مخرج).
"""
import json

from lib.dna import (
    CONFLICT_WORDS,
    PAYOFF_WORDS,
    QUESTION_WORDS,
    SUSPENSE_WORDS,
    TWIST_WORDS,
    DnaError,
    score_hook,
)
from lib.scene_shorts import score_part
from lib.shorts_cut import (
    SHORT_MAX_SECONDS,
    SHORT_MIN_SECONDS,
    candidate_windows,
    score_window,
)

# الأوزان الثابتة (مجموعها 1.0) — انظر evaluate_clip.
W_HOOK = 0.40
W_SELF_CONTAINED = 0.30
W_VALUE_PEAK = 0.30

# حدود المدة — نفس ثوابت shorts_cut (إعادة استخدام لا نسخ قيم).
CLIP_MIN_SECONDS = SHORT_MIN_SECONDS
CLIP_MAX_SECONDS = SHORT_MAX_SECONDS

# مواضع ذروة القيمة (نسب من مدة المقطع).
PEAK_EARLY_LIMIT = 0.20
PEAK_LATE_START = 0.90
# درجات موضع الذروة: وسط = 1.0، آخر 10% وحدها = 0.5،
# أول 20% وحدها (إعداد صرف) = 0.25.
PEAK_MIDDLE_SCORE = 1.0
PEAK_LATE_SCORE = 0.5
PEAK_EARLY_SCORE = 0.25

# عبارتا الإحالة المعلّقة — نفس عبارتي فحص القائم بذاته في
# dna.score_hook (إعادة استخدام لا قائمة جديدة).
_DANGLING_REFERENCES = ("الجزء اللي فات", "زي ما قلنا")


class ClipEvaluatorError(Exception):
    """خطأ في تقييم المقاطع (رسالته عربية جاهزة للعرض)."""


def _has_word(text, words):
    """هل تحوي `text` أي كلمة من `words` (مطابقة جزئية)؟

    نفس مطابقة فحص العائد/الانقلاب في `lib.dna` (‏`w in tail`) —
    الكلمات المفتاحية مميزة بما يكفي، والفحص إرشادي لا تنبؤ.
    """
    return any(w in (text or "") for w in words)


def _clip_phrases(candidate, phrases=None):
    """عبارات المقطع: عباراته المرفقة أولًا، وإلا عبارات
    `phrases` المتداخلة زمنيًا مع [start, end].

    مفتاح `phrases` في المرشح نفسه (حتى لو قائمة فارغة) يعني
    أن عبارات المقطع معروفة أصلًا فلا تُستنتج من القائمة
    العامة؛ وغيابه يعني التصفية الزمنية من `phrases`.
    """
    if isinstance(candidate, dict) and "phrases" in candidate:
        return list(candidate.get("phrases") or [])
    start = float(candidate["start"])
    end = float(candidate["end"])
    out = []
    for p in phrases or []:
        try:
            p_start, p_end = float(p["start"]), float(p["end"])
        except (KeyError, TypeError, ValueError):
            continue
        if p_end > start and p_start < end:
            out.append(p)
    return out


def _phrase_texts(clip_phrases):
    return [(p.get("text") or "").strip()
            for p in clip_phrases
            if (p.get("text") or "").strip()]


def _hook_dimension(clip_phrases):
    """بُعد الهوك (0..1): `dna.score_hook` على العبارة
    الافتتاحية مع `story_text` = نص عبارات المقطع كاملًا،
    مطبَّعًا 0–10 ← 0–1. بلا عبارات: 0.0 (لا خطأ)."""
    texts = _phrase_texts(clip_phrases)
    if not texts:
        return 0.0
    full_text = " ".join(texts)
    try:
        scored = score_hook(texts[0], story_text=full_text)
    except DnaError:
        return 0.0
    maximum = scored.get("max") or 10
    return round(scored["total"] / maximum, 4)


def _self_contained_dimension(clip_phrases):
    """بُعد الاكتفاء الذاتي (0..1): إعداد في النصف الأول من
    نص المقطع (0.5) + حل في النصف الثاني (0.5)؛ وإحالة
    معلّقة لخارج المقطع تُصفّر البُعد. بلا عبارات: 0.0."""
    texts = _phrase_texts(clip_phrases)
    if not texts:
        return 0.0
    full_text = " ".join(texts)
    if any(ref in full_text for ref in _DANGLING_REFERENCES):
        return 0.0
    half = len(full_text) // 2
    first_half = full_text[:half]
    second_half = full_text[half:]
    setup_words = QUESTION_WORDS + CONFLICT_WORDS + SUSPENSE_WORDS
    setup = _has_word(first_half, setup_words)
    resolution = _has_word(second_half, TWIST_WORDS + PAYOFF_WORDS)
    return round(0.5 * (1.0 if setup else 0.0)
                 + 0.5 * (1.0 if resolution else 0.0), 4)


def _peak_position(phrase, index, total, start, duration):
    """موضع عبارة نسبةً إلى المقطع (0..1): من منتصفها الزمني،
    أو من ترتيبها إن غاب توقيتها."""
    try:
        mid = (float(phrase["start"]) + float(phrase["end"])) / 2.0
        return (mid - float(start)) / float(duration)
    except (KeyError, TypeError, ValueError, ZeroDivisionError):
        return (index + 0.5) / total if total else 0.5


def _value_peak_dimension(clip_phrases, start, duration):
    """بُعد ذروة القيمة (0..1): وجود عائد/انقلاب/عبرة
    (`dna.TWIST_WORDS`/`dna.PAYOFF_WORDS`) وموضعه — وسط
    المقطع 1.0، آخر 10% وحدها 0.5، أول 20% وحدها 0.25،
    وبلا عائد/انقلاب/عبرة 0.0. بلا عبارات: 0.0."""
    if not clip_phrases:
        return 0.0
    best = 0.0
    total = len(clip_phrases)
    for i, phrase in enumerate(clip_phrases):
        text = (phrase.get("text") or "")
        if not _has_word(text, TWIST_WORDS + PAYOFF_WORDS):
            continue
        pos = _peak_position(phrase, i, total, start, duration)
        if pos < PEAK_EARLY_LIMIT:
            zone = PEAK_EARLY_SCORE
        elif pos >= PEAK_LATE_START:
            zone = PEAK_LATE_SCORE
        else:
            zone = PEAK_MIDDLE_SCORE
        best = max(best, zone)
    return round(best, 4)


def _validate_duration(start, end):
    """مدة المقطع (ثوانٍ) — ترفع خطأً عربيًا خارج 60–100ث."""
    duration = round(float(end) - float(start), 3)
    if duration < CLIP_MIN_SECONDS or duration > CLIP_MAX_SECONDS:
        raise ClipEvaluatorError(
            "مدة المقطع %.1f ثانية خارج حدود 60–100 ثانية"
            % duration)
    return duration


def evaluate_clip(candidate, phrases=None):
    """قيّم مرشحًا واحدًا {start, end, duration?, phrases?}.

    يرجع {"start"، "end"، "duration"، "score"، "dimensions"
    {hook, self_contained, value_peak}، "reason"} — بلا ترتيب
    وبلا درجة أساس (يضيفهما `evaluate_candidates`/المحولات).
    مدة خارج 60–100ث ترفع `ClipEvaluatorError`؛ وبلا عبارات
    تكون الأبعاد منخفضة لا خطأ.
    """
    try:
        start = float(candidate["start"])
        end = float(candidate["end"])
    except (KeyError, TypeError, ValueError):
        raise ClipEvaluatorError(
            "المرشح بلا start/end صالحين: %s" % (candidate,))
    if end <= start:
        raise ClipEvaluatorError(
            "نهاية المقطع قبل بدايته: %.3f–%.3f" % (start, end))
    duration = _validate_duration(start, end)
    clip_phrases = _clip_phrases(candidate, phrases)
    hook = _hook_dimension(clip_phrases)
    self_contained = _self_contained_dimension(clip_phrases)
    value_peak = _value_peak_dimension(clip_phrases, start, duration)
    score = round(W_HOOK * hook
                  + W_SELF_CONTAINED * self_contained
                  + W_VALUE_PEAK * value_peak, 4)
    dimensions = {"hook": hook,
                  "self_contained": self_contained,
                  "value_peak": value_peak}
    reason = ("هوك %.2f + اكتفاء ذاتي %.2f + ذروة قيمة %.2f"
              % (hook, self_contained, value_peak))
    if not clip_phrases:
        reason += " (بلا عبارات — درجة منخفضة)"
    return {"start": round(start, 3), "end": round(end, 3),
            "duration": duration, "score": score,
            "dimensions": dimensions, "reason": reason}


def _rank_entries(entries):
    """رتّب بالدرجة (الأعلى أولًا، ثم الأقدم عند التعادل) —
    نفس اتفاقية `rank_windows` — وأسند `rank` 1..N."""
    entries.sort(key=lambda c: (-c["score"], c["start"]))
    for i, entry in enumerate(entries, 1):
        entry["rank"] = i
    return entries


def evaluate_candidates(candidates, phrases=None):
    """قيّم قائمة مرشحات وأرجعها مرتبة.

    كل عنصر: {rank, start, end, duration, score, dimensions،
    baseline_score (None هنا — يملؤه المحول)، reason}.
    قائمة فارغة ترجع قائمة فارغة (لا خطأ)."""
    entries = []
    for candidate in candidates or []:
        entry = evaluate_clip(candidate, phrases)
        entry["baseline_score"] = None
        entries.append(entry)
    return _rank_entries(entries)


def evaluate_windows(windows, segments, phrases=None):
    """قيّم نوافذ `shorts_cut.candidate_windows` بالمُقيّم الجديد.

    `windows`: قوائم (start, end, speech_seconds) من
    `candidate_windows` (أو قواميس start/end/speech_seconds).
    درجة الأساس `baseline_score` من `shorts_cut.score_window`
    للمقارنة فقط — لا تؤثر في الترتيب الجديد.
    """
    entries = []
    for window in windows or []:
        if isinstance(window, dict):
            start = float(window["start"])
            end = float(window["end"])
            speech = float(window.get("speech_seconds",
                                      end - start))
            window_tuple = (start, end, speech)
        else:
            window_tuple = (float(window[0]), float(window[1]),
                            float(window[2]))
        entry = evaluate_clip({"start": window_tuple[0],
                               "end": window_tuple[1]},
                              phrases)
        baseline, _reason = score_window(window_tuple, segments,
                                         phrases)
        entry["baseline_score"] = baseline
        entries.append(entry)
    return _rank_entries(entries)


def evaluate_parts(plan, phrases=None):
    """قيّم أجزاء `scene_shorts.plan_parts` بالمُقيّم الجديد.

    `plan`: قاموس `plan_parts` (مفتاح "parts") أو قائمة أجزاء
    مباشرة. تُقيَّم الأجزاء المكتملة فقط (60–100ث)؛ والأجزاء
    غير المكتملة خارج صيغة القص فلا تدخل القائمة المرتبة.
    درجة الأساس `baseline_score` من `scene_shorts.score_part`
    للمقارنة فقط.
    """
    parts = plan.get("parts") if isinstance(plan, dict) else plan
    entries = []
    for part in parts or []:
        start = float(part["start"])
        end = float(part["end"])
        duration = round(end - start, 3)
        if duration < CLIP_MIN_SECONDS or duration > CLIP_MAX_SECONDS:
            continue
        entry = evaluate_clip({"start": start, "end": end}, phrases)
        baseline, _reason = score_part(part, phrases)
        entry["baseline_score"] = baseline
        entries.append(entry)
    return _rank_entries(entries)


def format_report(results, source=""):
    """تقرير عربي عن القائمة المرتبة (للقصّاص)."""
    lines = ["== ترتيب المقاطع المرشحة =="]
    if source:
        lines.append("المصدر: %s" % source)
    if not results:
        lines.append("لا مرشحات: لا مقاطع 60–100 ثانية للتقييم.")
        return "\n".join(lines) + "\n"
    lines.append("عدد المرشحات: %d" % len(results))
    for r in results:
        dims = r.get("dimensions") or {}
        baseline = r.get("baseline_score")
        lines.append(
            "%d) %.1f–%.1f ث (%.1f ث) — درجة %.2f "
            "(هوك %.2f، اكتفاء ذاتي %.2f، ذروة قيمة %.2f)%s — %s"
            % (r["rank"], r["start"], r["end"], r["duration"],
               r["score"], dims.get("hook", 0.0),
               dims.get("self_contained", 0.0),
               dims.get("value_peak", 0.0),
               (" — الدرجة القديمة %.2f" % baseline
                if baseline is not None else ""),
               r["reason"]))
    lines.append("تقييم إرشادي (heuristic) وليس تنبؤًا بالمشاهدات — "
                 "درجة منخفضة سبب لإعادة النظر، ودرجة عالية ليست "
                 "وعدًا.")
    return "\n".join(lines) + "\n"


def to_json(results):
    """القائمة المرتبة JSON (للعقد الموحد — `--json` في الأمر)."""
    return json.dumps(results, ensure_ascii=False, indent=2)


__all__ = [
    "CLIP_MAX_SECONDS",
    "CLIP_MIN_SECONDS",
    "ClipEvaluatorError",
    "W_HOOK",
    "W_SELF_CONTAINED",
    "W_VALUE_PEAK",
    "candidate_windows",
    "evaluate_candidates",
    "evaluate_clip",
    "evaluate_parts",
    "evaluate_windows",
    "format_report",
    "score_part",
    "score_window",
    "to_json",
]
