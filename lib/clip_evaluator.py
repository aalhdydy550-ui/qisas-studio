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
import os

from lib.audio_profile import (
    MAX_TRUE_PEAK_DBFS,
    MIN_WPM,
    MAX_WPM,
    TARGET_LUFS,
)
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


# ------------------------------------------------------------------
# المُقيِّم من 120 درجة (story-video §6.12، جولة v0.1.68).
#
# 12 نقطة (قصة 60 + حرفة 60)، كل نقطة 0–10. GOOD تحتاج 84+
# و40+ في كل قسم ولا نقطة تحت 4. وضع تحذير فقط — لا يمنع النشر
# (المنع يحتاج قرار مستخدم صريحًا)؛ فالدالة ترجع الحكم
# والتوصيات ولا ترفع خطأً على درجة منخفضة أبدًا.
#
# المدخل: ملف metrics.json تنتجه حزمة تحضير التقييم (عامل
# آخر) بالمفاتيح التالية بالضبط: duration_seconds،
# cuts_per_10s، static_periods (قائمة {start,end,duration})،
# loudness_lufs، true_peak_dbfs، wpm، timed_text (قائمة
# {start,end,text})، first_frame_path، contact_sheet_path،
# last_6s_path. مفتاح غائب يرفع RateClipError؛ وملف صورة
# غائب/غير مقروء يُسجَّل 5 محايدة مع ملاحظة لا خطأ.
#
# المرجع: أفضل فيديوهات القناة نفسها لا سلسلة أجنبية — لا
# توجد هنا درجة مرجعية خارجية؛ والاستماع البشري لأول 10
# ثوانٍ يبقى خطوة يدوية (manual={"first_10s": "human"|"robot"}).
# نقطة «ثبات الشخصيات» يدوية أصلًا (من ورقة الاتصال) وتُمرَّر
# عبر manual={"character_consistency": 0–10}؛ وبلاها 5 محايدة.
# ------------------------------------------------------------------

RATER_GOOD_MIN_TOTAL = 84
RATER_GOOD_MIN_SECTION = 40
RATER_GOOD_MIN_POINT = 4
RATER_MAX_TOTAL = 120
RATER_POINT_MAX = 10

# عتبات الهوك المقاسة كتحذيرات (shorts §6.2).
HOOK_MIN_WORDS = 3
HOOK_MAX_WORDS = 7
HOOK_WINDOW_SECONDS = 3.0
HOOK_IDEA_SECONDS = 2.5

# عتبات الإيقاع (story-video §6.10).
PACING_MIN_CUTS_PER_10S = 3.3
STATIC_WARN_SECONDS = 2.5
CUT_GAP_WARN_SECONDS = 5.0

# عتبات الصوت في المُقيِّم — مصدرها الوحيد lib.audio_profile
# (عيار H4 ‏2026-12-06: ‏-18 LUFS ±2، ‏70–120 كلمة/دقيقة،
# والقمة خط تحذير -3.3 بلا خصم). الأسماء RATER_* أدناه أسماء
# توافق قديمة تشير للثوابت نفسها — لا تُنسخ القيم هنا أبدًا
# حتى لا تنحرف نسختان عن بعضهما.
RATER_TARGET_LUFS = TARGET_LUFS
RATER_MAX_TRUE_PEAK_DBFS = MAX_TRUE_PEAK_DBFS
RATER_MIN_WPM = MIN_WPM
RATER_MAX_WPM = MAX_WPM

# كلمات وظيفية عربية لا تنتهي بها قطعة كابشن (المقابل العربي
# لقاعدة story-video §6.7).
_FUNCTION_WORDS = ("في", "من", "إلى", "على", "عن", "أن", "ما",
                   "لا", "ثم", "و", "ب", "ك", "ل", "مع", "بعد",
                   "قبل", "حتى", "لكن", "أو", "إن", "إذا", "كل",
                   "هذا", "هذه", "كان", "يكون")

_RATER_FIXES = {
    "الهوك": "أعد صياغة أول 3 ثوانٍ: سؤال + حقيقة محددة في 3–7 "
              "كلمات.",
    "المعضلة": "اجعل المعضلة في النصف الأول: سؤال أو صراع واضح "
               "يثمّن المساعدة.",
    "الانقلاب": "انقل الانقلاب إلى 30–70% من المدة — انقلاب "
                "مبكر إعداد لا ذروة.",
    "الثمن والتفصيل": "أضف ثمنًا يدفعه البطل وحقيقة برقم "
                      "تُقال على الشاشة.",
    "النهاية المفتوحة": "اختم بصورة أو حوار مفتوح بدل حلّ "
                        "كامل.",
    "تقسيم التعليقات": "اختم بسؤال ختامي بخيارين متقابلين "
                       "يقسّم التعليقات.",
    "الإطار الأول": "أعد توليد الإطار الأول: البطل والخطر "
                    "كبيران في الإطار مع كابشن على الشاشة.",
    "الإيقاع": "قصّر اللقطات: ≥3.3 قطعة كل 10 ثوانٍ، ولا فترة "
               "ثابتة >2.5ث.",
    "ثبات الشخصيات": "راجع ورقة الاتصال: نفس ملامح البطل "
                     "وعلامته في كل لقطة.",
    "الكابشن": "قطّع الكابشن بالمعنى: لا قطعة تنتهي بحرف جر أو "
               "«أنْ/ما»، ولا فجوة >1ث بين القطع.",
    "الصوت": "طبّع الجهارة إلى -18 LUFS (±2)، والقمة الحقيقية "
             "فوق -3.3 dBFS تحذير فقط لا يمنع النشر، وسرعة "
             "الكلام 70–120 كلمة/دقيقة.",
    "الطول": "أعد القصّ إلى 50–60 ثانية (أو 60–100 للشورت "
             "المقطوع).",
}

_METRICS_KEYS = ("duration_seconds", "cuts_per_10s",
                 "static_periods", "loudness_lufs",
                 "true_peak_dbfs", "wpm", "timed_text",
                 "first_frame_path", "contact_sheet_path",
                 "last_6s_path")


class RateClipError(Exception):
    """خطأ في تقييم المقطع من metrics.json (رسالته عربية)."""


def load_metrics(path):
    """اقرأ metrics.json؛ ارجع القاموس. يرفع RateClipError."""
    if not os.path.isfile(path):
        raise RateClipError("ملف المقاييس غير موجود: %s" % path)
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError) as e:
        raise RateClipError(
            "تعذّرت قراءة ملف المقاييس %s: %s" % (path, e))
    if not isinstance(data, dict):
        raise RateClipError(
            "ملف المقاييس يجب أن يحوي قاموسًا واحدًا")
    missing = [k for k in _METRICS_KEYS if k not in data]
    if missing:
        raise RateClipError(
            "ملف المقاييس ينقصه: %s" % "، ".join(missing))
    return data


def _timed_words(timed_text):
    """كل كلمات النص المزمّن + النص الكامل."""
    texts = [(p.get("text") or "").strip()
             for p in timed_text or []
             if (p.get("text") or "").strip()]
    return texts, " ".join(texts)


def _segment_mid(phrase, duration):
    try:
        return ((float(phrase["start"]) + float(phrase["end"])) / 2.0
                / duration)
    except (KeyError, TypeError, ValueError, ZeroDivisionError):
        return None


def check_hook_thresholds(timed_text):
    """عتبات الهوك المقاسة كتحذيرات (shorts §6.2).

    الهوك 3–7 كلمات؛ الفكرة الأساسية تُقال بنحو 2.5 ثانية
    (نهاية أول قطعة مزمّنة)؛ ونافذة الهوك أول 3 ثوانٍ.
    يرجع {"ok","hook_words","idea_seconds","warnings"} — تحذيرات
    فقط، لا درجات ولا منع.
    """
    warnings = []
    segments = [p for p in timed_text or []
                if (p.get("text") or "").strip()]
    if not segments:
        return {"ok": None, "hook_words": 0, "idea_seconds": None,
                "warnings": ["بلا نص مزمّن — عتبات الهوك غير مقاسة"]}
    first = segments[0]
    hook_words = len((first.get("text") or "").split())
    try:
        idea_seconds = round(float(first.get("end", 0)), 2)
    except (TypeError, ValueError):
        idea_seconds = None
    if hook_words < HOOK_MIN_WORDS or hook_words > HOOK_MAX_WORDS:
        warnings.append("الهوك %d كلمات — المتوقع 3–7 كلمات"
                        % hook_words)
    if idea_seconds is not None \
            and idea_seconds > HOOK_WINDOW_SECONDS:
        warnings.append("الفكرة الأساسية تُقال عند %.1fث — المتوقع "
                        "بنحو %.1fث داخل نافذة أول %.0fث"
                        % (idea_seconds, HOOK_IDEA_SECONDS,
                           HOOK_WINDOW_SECONDS))
    return {"ok": not warnings, "hook_words": hook_words,
            "idea_seconds": idea_seconds, "warnings": warnings}


def check_pacing_metrics(metrics):
    """فحص الإيقاع من المقاييس (story-video §6.10).

    ≥3.3 قطعة كل 10 ثوانٍ؛ تحذير عند فترة ثابتة >2.5 ثانية بلا
    حركة وعند فجوة >5 ثوانٍ بلا قطع (فترة ثابتة >5ث تُعدّ
    فجوة). يرجع {"ok","cuts_per_10s","static_warnings",
    "gap_warnings","static_periods"}.
    """
    try:
        cuts = float(metrics.get("cuts_per_10s"))
    except (TypeError, ValueError):
        cuts = 0.0
    static_warnings = []
    gap_warnings = []
    periods = []
    for period in metrics.get("static_periods") or []:
        try:
            start = float(period["start"])
            end = float(period["end"])
            dur = float(period.get("duration", end - start))
        except (KeyError, TypeError, ValueError):
            continue
        periods.append({"start": round(start, 1),
                        "end": round(end, 1),
                        "duration": round(dur, 1)})
        if dur > CUT_GAP_WARN_SECONDS:
            gap_warnings.append("فجوة %.1fث بلا قطع عند %.1f–%.1fث"
                                % (dur, start, end))
        elif dur > STATIC_WARN_SECONDS:
            static_warnings.append("فترة ثابتة %.1fث بلا حركة عند "
                                   "%.1f–%.1fث" % (dur, start, end))
    warnings = []
    if cuts < PACING_MIN_CUTS_PER_10S:
        warnings.append("الإيقاع %.2f قطعة كل 10 ثوانٍ — أقل من "
                        "%.1f" % (cuts, PACING_MIN_CUTS_PER_10S))
    warnings += static_warnings + gap_warnings
    return {"ok": not warnings, "cuts_per_10s": round(cuts, 2),
            "static_warnings": static_warnings,
            "gap_warnings": gap_warnings,
            "static_periods": periods, "warnings": warnings}


def _score_hook_point(timed_text, full_text):
    """نقطة الهوك (0–10): dna.score_hook على أول قطعة."""
    texts, _full = _timed_words(timed_text)
    if not texts:
        return 0, "بلا نص مزمّن — الهوك غير مقاس"
    try:
        scored = score_hook(texts[0], story_text=full_text)
    except DnaError:
        return 0, "تعذّر تقييم الهوك"
    return (scored["total"],
            "الهوك %d/%d (%s)" % (scored["total"], scored["max"],
                                  scored["verdict"]))


def _score_dilemma_point(timed_text, full_text):
    """نقطة المعضلة: سؤال + صراع في النصف الأول من النص."""
    if not full_text:
        return 0, "بلا نص — المعضلة غير مقاسة"
    half = full_text[:len(full_text) // 2]
    has_question = _has_word(half, QUESTION_WORDS)
    has_conflict = _has_word(half, CONFLICT_WORDS + SUSPENSE_WORDS)
    score = 5 * (1 if has_question else 0) \
        + 5 * (1 if has_conflict else 0)
    detail = "النصف الأول: %s%s" % (
        "سؤال حاضر" if has_question else "بلا سؤال",
        " + صراع/تشويق حاضر" if has_conflict
        else " + بلا صراع/تشويق")
    return score, detail


def _score_twist_point(timed_text, duration):
    """نقطة الانقلاب: كلمة انقلاب في 30–70% من المدة."""
    if not timed_text:
        return 0, "بلا نص مزمّن — الانقلاب غير مقاس"
    for phrase in timed_text:
        text = phrase.get("text") or ""
        if not _has_word(text, TWIST_WORDS):
            continue
        frac = _segment_mid(phrase, duration)
        if frac is None:
            return 5, "انقلاب حاضر بلا موضع زمني"
        if 0.30 <= frac <= 0.70:
            return 10, "الانقلاب عند %.0f%% — ضمن 30–70%%" % (
                frac * 100)
        return 5, "الانقلاب عند %.0f%% — خارج 30–70%%" % (frac * 100)
    return 0, "بلا كلمة انقلاب في النص"


def _score_price_point(full_text):
    """نقطة الثمن والتفصيل: عبرة/عائد + رقم في النص."""
    if not full_text:
        return 0, "بلا نص — الثمن غير مقاس"
    has_payoff = _has_word(full_text, PAYOFF_WORDS)
    has_number = any(ch in full_text
                     for ch in "0123456789٠١٢٣٤٥٦٧٨٩")
    score = 5 * (1 if has_payoff else 0) \
        + 5 * (1 if has_number else 0)
    detail = "%s + %s" % (
        "عبرة/عائد حاضر" if has_payoff else "بلا عبرة/عائد",
        "حقيقة برقم حاضرة" if has_number else "بلا حقيقة برقم")
    return score, detail


def _score_open_ending_point(timed_text):
    """نقطة النهاية المفتوحة: آخر قطعة سؤال أو صورة مفتوحة."""
    texts, _full = _timed_words(timed_text)
    if not texts:
        return 0, "بلا نص مزمّن — النهاية غير مقاسة"
    last = texts[-1]
    if _is_question_text(last):
        return 10, "النهاية سؤال مفتوح: «%s»" % last[:40]
    if _has_word(last, PAYOFF_WORDS):
        return 4, "النهاية حلّ كامل بالعبرة — أبقِها مفتوحة"
    return 2, "النهاية جملة عادية لا صورة ولا حوار مفتوح"


def _is_question_text(text):
    if "؟" in text or "?" in text:
        return True
    return any(tok in text.split() for tok in QUESTION_WORDS)


def _score_split_point(timed_text, duration):
    """نقطة تقسيم التعليقات: سؤال ختامي في آخر 6 ثوانٍ."""
    if not timed_text:
        return 0, "بلا نص مزمّن — سؤال الختام غير مقاس"
    for phrase in timed_text:
        try:
            start = float(phrase["start"])
        except (KeyError, TypeError, ValueError):
            continue
        if start >= duration - 6.0 \
                and _is_question_text(phrase.get("text") or ""):
            return 10, "سؤال ختامي في آخر 6 ثوانٍ يقسّم التعليقات"
    if any(_is_question_text(p.get("text") or "")
           for p in timed_text):
        return 5, "سؤال حاضر لكنه ليس في آخر 6 ثوانٍ"
    return 0, "بلا سؤال ختامي"


def _score_first_frame_point(first_frame_path, timed_text):
    """نقطة الإطار الأول: محتوى لا فراغ + كابشن على الشاشة.

    وكيل بكسل إرشادي: كثافة حواف الإطار (البطل والخطر كبيران
    = إطار ممتلئ لا 82% فارغ) + شريط نصي مكتشف أو كابشن
    مزمّن يبدأ ≤1ث. حجم البطل/الخطر نفسه لا يُقاس بكسلًا —
    يُراجَع بشريًا. ملف غائب أو PIL/numpy غائبة ← 5 محايدة.
    """
    try:
        from PIL import Image
        import numpy as np
    except ImportError:
        return 5, "PIL/numpy غير متاحة — الإطار الأول غير مقاس"
    if not first_frame_path or not os.path.isfile(first_frame_path):
        return 5, "ملف الإطار الأول غير موجود — غير مقاس"
    try:
        im = Image.open(first_frame_path).convert("L")
        a = np.asarray(im, dtype=np.float32)
    except (OSError, ValueError):
        return 5, "تعذّرت قراءة الإطار الأول — غير مقاس"
    gx = np.zeros_like(a)
    gy = np.zeros_like(a)
    gx[:, 1:] = np.abs(np.diff(a, axis=1))
    gy[1:, :] = np.abs(np.diff(a, axis=0))
    edge = (gx > 40) | (gy > 40)
    density = float(edge.mean())
    # معايرة تجريبية لكثافة الحواف: إطار testsrc مزدحم 0.013
    # مقابل لون ثابت 0.001 — فالمحتوى الكامل عند 0.015.
    content = 10.0 * min(1.0, density / 0.015)
    has_band = False
    try:
        from lib import check as check_lib
        bands = check_lib.detect_text_bands(first_frame_path)
        has_band = bool(bands)
    except Exception:
        has_band = False
    caption = 10.0 if has_band else 0.0
    if caption == 0.0:
        for phrase in timed_text or []:
            try:
                if float(phrase["start"]) <= 1.0 \
                        and (phrase.get("text") or "").strip():
                    caption = 7.0
                    break
            except (KeyError, TypeError, ValueError):
                continue
        if caption == 0.0:
            caption = 3.0
    score = int(round(0.6 * content + 0.4 * caption))
    detail = "كثافة حواف %.2f (إطار %s) + كابشن %s" % (
        density, "ممتلئ" if density >= 0.05 else "فارغ",
        "ظاهر على الشاشة" if has_band else
        "مزمّن ≤1ث" if caption == 7.0 else "غائب")
    return score, detail


def _score_pacing_point(pacing):
    """نقطة الإيقاع من check_pacing_metrics."""
    cuts = pacing["cuts_per_10s"]
    score = int(round(10.0 * min(1.0, cuts / PACING_MIN_CUTS_PER_10S)))
    penalty = 2 * len(pacing["static_periods"])
    score = max(0, score - penalty)
    detail = "%.2f قطعة كل 10 ثوانٍ؛ %d فترة ثابتة >%.1fث" % (
        cuts, len(pacing["static_periods"]), STATIC_WARN_SECONDS)
    if pacing["gap_warnings"]:
        detail += "؛ " + "؛ ".join(pacing["gap_warnings"])
    return score, detail


def _score_caption_point(timed_text):
    """نقطة الكابشن: لا قطعة تنتهي بكلمة وظيفية، ولا فجوة >1ث."""
    if not timed_text:
        return 0, "بلا نص مزمّن — الكابشن غير مقاس"
    score = 10
    bad_endings = 0
    gaps = 0
    prev_end = None
    for phrase in timed_text:
        text = (phrase.get("text") or "").strip()
        if not text:
            continue
        last_token = text.split()[-1].strip("،؛:؟!.")
        if last_token in _FUNCTION_WORDS:
            bad_endings += 1
        try:
            start = float(phrase["start"])
            end = float(phrase["end"])
        except (KeyError, TypeError, ValueError):
            continue
        if prev_end is not None and start - prev_end > 1.0:
            gaps += 1
        prev_end = end
    score -= min(6, 2 * bad_endings)
    score -= min(3, gaps)
    detail = "%d قطعة تنتهي بكلمة وظيفية، %d فجوة >1ث بين القطع" % (
        bad_endings, gaps)
    return max(0, score), detail


def _score_audio_point(metrics, manual):
    """نقطة الصوت: جهارة -18 LUFS، سرعة كلام 70–120.

    القمة الحقيقية فوق -3.3 dBFS تحذير فقط: تُذكر في التفصيل
    بلا أي خصم من الدرجة (عيار H4 ‏2026-12-06 على سرد Piper
    الإنتاجي — قمة 0.05 dBFS مع 0 عينات مقصوصة).

    الاستماع البشري لأول 10 ثوانٍ خطوة يدوية: manual
    {"first_10s": "human"|"robot"} — "robot" (صوت آلي واضح)
    يحدّ الدرجة بـ4. بلا إدخال يدوي تُذكر الملاحظة في التفصيل.
    """
    try:
        lufs = float(metrics["loudness_lufs"])
    except (KeyError, TypeError, ValueError):
        return 0, "جهارة غير مقاسة"
    diff = abs(lufs - TARGET_LUFS)
    if diff <= 1.0:
        score = 10
    elif diff <= 2.0:
        score = 7
    elif diff <= 3.0:
        score = 4
    else:
        score = 2
    detail = "جهارة %.1f LUFS (الهدف -18)" % lufs
    try:
        peak = float(metrics["true_peak_dbfs"])
        if peak > MAX_TRUE_PEAK_DBFS:
            detail += ("؛ قمة حقيقية %.1f dBFS فوق -3.3 — تحذير "
                       "فقط بلا خصم") % peak
        else:
            detail += "؛ قمة حقيقية %.1f dBFS" % peak
    except (KeyError, TypeError, ValueError):
        detail += "؛ قمة غير مقاسة"
    try:
        wpm = float(metrics["wpm"])
        if not (MIN_WPM <= wpm <= MAX_WPM):
            score = max(0, score - 2)
            detail += "؛ سرعة كلام %.0f كلمة/دقيقة خارج 70–120" % wpm
        else:
            detail += "؛ سرعة كلام %.0f كلمة/دقيقة" % wpm
    except (KeyError, TypeError, ValueError):
        detail += "؛ سرعة كلام غير مقاسة"
    first_10s = (manual or {}).get("first_10s")
    if first_10s == "robot":
        score = min(score, 4)
        detail += "؛ استماع بشري لأول 10ث: صوت آلي واضح"
    elif first_10s == "human":
        detail += "؛ استماع بشري لأول 10ث: صوت بشري"
    else:
        detail += "؛ استماع بشري لأول 10ث: لم يُسمَع بعد — خطوة "
        detail += "يدوية قبل النشر"
    return score, detail


def _score_length_point(duration):
    """نقطة الطول: 50–60ث = 10، و60–100ث (مقطوع) = 7،
    و40–49ث = 5."""
    try:
        duration = float(duration)
    except (TypeError, ValueError):
        return 0, "مدة غير مقاسة"
    if 50.0 <= duration <= 60.0:
        return 10, "المدة %.1fث — ضمن 50–60" % duration
    if 60.0 < duration <= 100.0:
        return 7, "المدة %.1fث — شورت مقطوع (60–100)" % duration
    if 40.0 <= duration < 50.0:
        return 5, "المدة %.1fث — تحت النطاق المثالي (50–60)" % duration
    if 30.0 <= duration < 40.0 or 100.0 < duration <= 120.0:
        return 5, "المدة %.1fث — خارج النطاق المثالي" % duration
    return 2, "المدة %.1fث — بعيدة عن صيغة الشورت" % duration


def rate_clip(metrics_path, manual=None):
    """قيّم مقطعًا من 120 درجة من ملف metrics.json.

    يرجع {"total","max":120,"story_total","craft_total",
    "verdict": "GOOD"|"ASS","points": [12 × {"name","section",
    "score","max":10,"detail","manual"}],"top_fixes": [3 ×
    {"point","score","fix"}],"hook_warnings": [...],"pacing":
    {...},"metrics_path"}. تحذير فقط — لا يمنع النشر؛ والمنع
    يحتاج قرار مستخدم. manual اختياري: {"character_consistency":
    0–10, "first_10s": "human"|"robot"}.
    """
    metrics = load_metrics(metrics_path)
    manual = manual or {}
    try:
        duration = float(metrics["duration_seconds"])
    except (KeyError, TypeError, ValueError):
        raise RateClipError("مدة غير صالحة في ملف المقاييس")
    timed_text = metrics.get("timed_text") or []
    if not isinstance(timed_text, list):
        raise RateClipError("حقل timed_text يجب أن يكون قائمة")
    _texts, full_text = _timed_words(timed_text)
    pacing = check_pacing_metrics(metrics)
    hook_check = check_hook_thresholds(timed_text)

    points = []

    def _add(name, section, score, detail, is_manual=False):
        points.append({"name": name, "section": section,
                       "score": int(score), "max": RATER_POINT_MAX,
                       "detail": detail, "manual": bool(is_manual)})

    score, detail = _score_hook_point(timed_text, full_text)
    _add("الهوك", "story", score, detail)
    score, detail = _score_dilemma_point(timed_text, full_text)
    _add("المعضلة", "story", score, detail)
    score, detail = _score_twist_point(timed_text, duration)
    _add("الانقلاب", "story", score, detail)
    score, detail = _score_price_point(full_text)
    _add("الثمن والتفصيل", "story", score, detail)
    score, detail = _score_open_ending_point(timed_text)
    _add("النهاية المفتوحة", "story", score, detail)
    score, detail = _score_split_point(timed_text, duration)
    _add("تقسيم التعليقات", "story", score, detail)
    score, detail = _score_first_frame_point(
        metrics.get("first_frame_path"), timed_text)
    _add("الإطار الأول", "craft", score, detail)
    score, detail = _score_pacing_point(pacing)
    _add("الإيقاع", "craft", score, detail)
    char_score = manual.get("character_consistency")
    if type(char_score) in (int, float) \
            and not isinstance(char_score, bool) \
            and 0 <= char_score <= 10:
        _add("ثبات الشخصيات", "craft", int(char_score),
             "تقييم يدوي من ورقة الاتصال: %d/10" % char_score,
             is_manual=True)
    else:
        _add("ثبات الشخصيات", "craft", 5,
             "غير مقاس آليًا — قيّمه يدويًا من ورقة الاتصال "
             "(%s) أو مرّر manual={\"character_consistency\": n}"
             % (metrics.get("contact_sheet_path") or "؟"),
             is_manual=True)
    score, detail = _score_caption_point(timed_text)
    _add("الكابشن", "craft", score, detail)
    score, detail = _score_audio_point(metrics, manual)
    _add("الصوت", "craft", score, detail)
    score, detail = _score_length_point(duration)
    _add("الطول", "craft", score, detail)

    story_total = sum(p["score"] for p in points
                      if p["section"] == "story")
    craft_total = sum(p["score"] for p in points
                      if p["section"] == "craft")
    total = story_total + craft_total
    lowest = min(p["score"] for p in points)
    good = (total >= RATER_GOOD_MIN_TOTAL
            and story_total >= RATER_GOOD_MIN_SECTION
            and craft_total >= RATER_GOOD_MIN_SECTION
            and lowest >= RATER_GOOD_MIN_POINT)
    verdict = "GOOD" if good else "ASS"
    worst = sorted(points, key=lambda p: (p["score"], p["name"]))[:3]
    top_fixes = [{"point": p["name"], "score": p["score"],
                  "fix": _RATER_FIXES[p["name"]]} for p in worst]
    return {"total": total, "max": RATER_MAX_TOTAL,
            "story_total": story_total,
            "craft_total": craft_total,
            "verdict": verdict, "points": points,
            "top_fixes": top_fixes,
            "hook_warnings": hook_check["warnings"],
            "pacing": pacing,
            "metrics_path": os.path.abspath(
                os.path.expanduser(metrics_path))}


def format_rater_report(result):
    """نص عربي لتقرير المُقيِّم من 120 درجة."""
    lines = ["== تقييم المقطع قبل النشر (120 درجة) ==",
             "النتيجة: %d/%d — %s"
             % (result["total"], result["max"], result["verdict"]),
             "القصة: %d/60 — الحرفة: %d/60"
             % (result["story_total"], result["craft_total"]),
             ""]
    for point in result["points"]:
        mark = "يدوي" if point["manual"] else ""
        lines.append("  %s: %d/10 %s— %s"
                     % (point["name"], point["score"],
                        ("(%s) " % mark) if mark else "",
                        point["detail"]))
    lines.append("")
    lines.append("-- أهم 3 إصلاحات --")
    for fix in result["top_fixes"]:
        lines.append("  - %s (%d/10): %s"
                     % (fix["point"], fix["score"], fix["fix"]))
    if result.get("hook_warnings"):
        lines.append("")
        lines.append("-- تحذيرات الهوك --")
        for warning in result["hook_warnings"]:
            lines.append("  - %s" % warning)
    lines.append("")
    lines.append("تحذير فقط — لا يمنع النشر؛ والمنع يحتاج قرار "
                 "مستخدم.")
    return "\n".join(lines) + "\n"


def to_json(result):
    """JSON خالص (للعقد الموحد — `--json` في الأمر)."""
    return json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)


__all__ = [
    "CLIP_MAX_SECONDS",
    "CLIP_MIN_SECONDS",
    "ClipEvaluatorError",
    "HOOK_IDEA_SECONDS",
    "HOOK_MAX_WORDS",
    "HOOK_MIN_WORDS",
    "HOOK_WINDOW_SECONDS",
    "PACING_MIN_CUTS_PER_10S",
    "RATER_GOOD_MIN_POINT",
    "RATER_GOOD_MIN_SECTION",
    "RATER_GOOD_MIN_TOTAL",
    "RATER_MAX_TOTAL",
    "RATER_POINT_MAX",
    "RateClipError",
    "W_HOOK",
    "W_SELF_CONTAINED",
    "W_VALUE_PEAK",
    "candidate_windows",
    "check_hook_thresholds",
    "check_pacing_metrics",
    "evaluate_candidates",
    "evaluate_clip",
    "evaluate_parts",
    "evaluate_windows",
    "format_rater_report",
    "format_report",
    "load_metrics",
    "rate_clip",
    "score_part",
    "score_window",
    "to_json",
]


# --- أنماط Auto Reels من الصفر (23 ديسمبر 2026) ---
EXTRACTION_PROMPT = (
    "اختر مقاطع من الفيديو الطويل بمعايير قصص وعبر فقط: خصم "
    "مسمّى وثمن واضح، هوك فعل+نتيجة قابل لإعادة كتابة سطر أول "
    "جديد، قصة مكتملة بلا إحالة لخارج المقطع، ونهاية لا تحرق "
    "العبرة. الحكم باحتفاظ 48 ساعة لا بذوق النموذج.")


def parse_manual_timestamps(text, duration=None):
    """قائمة توقيتات يدوية «بداية-نهاية» بالثواني — فشل مغلق.

    كل سطر start-end أو start end؛ حدود سالبة أو مقلوبة أو خارج
    مدة الطويل تُرفض بالاسم، والتداخل يُرفض.
    """
    clips, errors = [], []
    for raw in (text or "").splitlines():
        line = raw.strip()
        if not line:
            continue
        parts = line.replace("-", " ").split()
        try:
            start, end = float(parts[0]), float(parts[1])
        except (IndexError, ValueError):
            errors.append(line)
            continue
        if start < 0 or end <= start or (
                duration is not None and end > duration):
            errors.append(line)
            continue
        clips.append({"start": start, "end": end,
                      "duration": round(end - start, 3)})
    clips.sort(key=lambda c: c["start"])
    for a, b in zip(clips, clips[1:]):
        if b["start"] < a["end"]:
            errors.append("تداخل %.1f-%.1f" % (a["start"], b["end"]))
    return {"ok": bool(clips) and not errors, "clips": clips,
            "errors": errors}


def batch_project_manifest(clips, project="long-clips"):
    """مجلد مشروع دفعة واحدة: مقاطع بعناوين وكابشن وحالة نشر.

    مصدر قابل للتعديل: تغيير عنوان/هوك وإعادة رندر مقطع واحد بلا
    إعادة إنتاج كاملة (نمط Cinetic/Explainer من الصفر).
    """
    entries = []
    for i, clip in enumerate(clips or [], 1):
        entries.append({
            "index": i, "file": "clip-%02d.mp4" % i,
            "start": clip.get("start"), "end": clip.get("end"),
            "title": clip.get("title", ""),
            "caption": clip.get("caption", ""),
            "status": clip.get("status", "ready"),
            "editable_source": True})
    return {"project": project, "clips": entries,
            "extraction_prompt": EXTRACTION_PROMPT}
