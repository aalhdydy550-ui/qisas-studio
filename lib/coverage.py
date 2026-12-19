#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""تأكيدات تغطية وحدود آمنة — جولة v0.1.37 (مقترح tinker رقم 3).

تعمل على بيان مصدر الفيديو (scenes بتوقيتات + مدة السرد)
وفترات الصمت المكتشفة من الصوت. تُستدعى من `check` فقط
عند وجود بيان فيه مشاهد موقَّتة؛ بلا بيان تُتخطى بصمت.

انحراف موثق عن صيغة التقرير الحرفية: «مجموع مدد المشاهد =
مدة الفيديو ±0.15ث» لا ينطبق حرفيًا على خط الإنتاج الحقيقي
(قيس على العنزة ج1: مجموع العبارات 54.246ث مقابل فيديو
56.96ث — فرق 2.7ث): العبارات تترك فجوات تنفس مقصودة
0.3ث بينها، والريندر يضيف حشو ~1ث، والبطاقات الختامية
9ث خارج السرد. القاعدة المنفذة تحفظ قصد الفحص — المشاهد
تبلّط السرد كاملًا بلا فجوة ولا تداخل — بسماحيات يقيسها
خط الإنتاج فعلًا: رأس ≤0.15ث، ذيل ≤0.5ث، فجوة بين
مشهدين ≤0.5ث، بلا تداخل.

تصحيح 2026-11-22 لقاعدة الحدود: الصيغة الأولى كانت تقارب
«حد داخل كلمة» بـ«حد ليس في صمت ≥0.3ث أو قربه» — فأعطت
إيجابًا كاذبًا على فيديو حقيقي (العنزة ج1: حد 48.93ث بين
كلمتي «إيه؟» و«الجزء» — بين كلمتين لا داخل كلمة — لكن
بلا صمت ≥0.3ث قربه لأن السرد متصل). القاعدة الآن حرفية:
إن حمل البيان توقيتات كلمات (عبارات `phrases` بـ`words`)
فالفشل فقط لحد يقع داخل كلمة (بسماحية 80ms من طرفيها)؛
وقاعدة الصمت بديل فقط عند غياب توقيتات الكلمات.
"""
import math

from lib import check as check_lib

BOUNDARY_TOLERANCE = 0.08   # 80ms — حد مشهد داخل كلمة منطوقة
COVERAGE_HEAD_MAX = 0.15    # أول مشهد يبدأ بعد 0.15ث = رأس مفقود
COVERAGE_TAIL_MAX = 0.5     # آخر مشهد ينتهي قبل نهاية السرد بـ0.5ث
COVERAGE_GAP_MAX = 0.5      # فجوة بين مشهدين أكبر من 0.5ث = محتوى مفقود


def _is_bad_number(value):
    """bool أو NaN أو Inf (رقمًا أو نصًّا مثل "nan"/"inf")؟

    هذه القيم الصريحة لا تُتخطى ولا تمرّ: True كان يُقرأ
    توقيتًا 1.0ث، وNaN لا يحقق أي مقارنة فيُسقط المشهد
    صامتًا أو يُنجح التغطية، وInf يبلّط كل شيء وهميًا.
    الغائب/غير الرقمي أصلًا ليس هنا — سلوكه القديم باقٍ
    (تخطٍّ موثق عند غياب البيانات).
    """
    if isinstance(value, bool):
        return True
    if isinstance(value, (int, float)):
        return not math.isfinite(value)
    if isinstance(value, str):
        try:
            return not math.isfinite(float(value.strip()))
        except ValueError:
            return False
    return False


def _finite_float(value):
    """float منتهٍ من قيمة رقمية/نص رقمي — أو None."""
    if value is None or _is_bad_number(value):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _timing_problems(manifest, include_words=False,
                     include_narration=False):
    """توقيتات صريحة bool/NaN/Inf في البيان — أسماؤها وقيمها."""
    problems = []
    manifest = manifest or {}
    for i, scene in enumerate(manifest.get("scenes") or []):
        if not isinstance(scene, dict):
            continue
        for field in ("start", "end"):
            if field in scene and _is_bad_number(scene[field]):
                problems.append("scenes[%d].%s=%r" % (
                    i, field, scene[field]))
    if include_words:
        for section in ("phrases", "scenes"):
            for i, item in enumerate(manifest.get(section) or []):
                if not isinstance(item, dict):
                    continue
                for j, word in enumerate(item.get("words") or []):
                    if not isinstance(word, dict):
                        continue
                    for field in ("start", "end"):
                        if field in word \
                                and _is_bad_number(word[field]):
                            problems.append(
                                "%s[%d].words[%d].%s=%r" % (
                                    section, i, j, field,
                                    word[field]))
    if include_narration:
        narration = (manifest.get("narration") or {}).get(
            "duration_seconds")
        if narration is not None and _is_bad_number(narration):
            problems.append("narration.duration_seconds=%r"
                            % (narration,))
    return problems


def _silence_problems(silences):
    """فواصل صمت بقيم bool/NaN/Inf صريحة — أسماؤها وقيمها."""
    problems = []
    for i, silence in enumerate(silences or []):
        try:
            values = tuple(silence)
        except TypeError:
            continue
        for field, value in zip(("start", "end", "duration"),
                                values):
            if value is not None and _is_bad_number(value):
                problems.append("silences[%d].%s=%r"
                                % (i, field, value))
    return problems


def _bad_timing_result(problems):
    return (False,
            "توقيتات غير صالحة (bool/NaN/Inf مرفوض صراحةً): %s"
            % "، ".join(problems), False)


def _timed_scenes(manifest):
    """مشاهد البيان ذات التوقيتات الرقمية، مرتبة بالبداية."""
    scenes = []
    for s in (manifest or {}).get("scenes") or []:
        if not isinstance(s, dict):
            continue
        start = _finite_float(s.get("start"))
        end = _finite_float(s.get("end"))
        if start is None or end is None:
            continue
        if end > start:
            scenes.append({"start": start, "end": end,
                           "text": (s.get("text") or "")[:40]})
    scenes.sort(key=lambda x: x["start"])
    return scenes


def check_scene_coverage(manifest):
    """هل المشاهد تبلّط السرد كاملًا؟ يرجع (ok, detail, skipped).

    skipped=True إن بلا مشاهد موقَّتة أو بلا مدة سرد في البيان.
    توقيت bool/NaN/Inf صريح فشلٌ واضح لا تخطٍّ ولا نجاح.
    """
    problems = _timing_problems(manifest, include_narration=True)
    if problems:
        return _bad_timing_result(problems)
    scenes = _timed_scenes(manifest)
    narration = ((manifest or {}).get("narration") or {}).get(
        "duration_seconds")
    if not scenes or narration is None:
        return (True, "بلا مشاهد موقَّتة أو مدة سرد في البيان — "
                "يُتخطى", True)
    narration = _finite_float(narration)
    if narration is None:
        return (True, "مدة سرد غير رقمية في البيان — يُتخطى", True)
    problems = []
    if scenes[0]["start"] > COVERAGE_HEAD_MAX:
        problems.append("أول مشهد يبدأ عند %.2fث (رأس مفقود)"
                        % scenes[0]["start"])
    tail = narration - scenes[-1]["end"]
    if tail > COVERAGE_TAIL_MAX:
        problems.append("آخر مشهد ينتهي عند %.2fث قبل نهاية السرد "
                        "(%.2fث) بفارق %.2fث"
                        % (scenes[-1]["end"], narration, tail))
    elif tail < -COVERAGE_TAIL_MAX:
        problems.append("آخر مشهد يتجاوز مدة السرد بـ %.2fث"
                        % (-tail))
    for prev, cur in zip(scenes, scenes[1:]):
        gap = cur["start"] - prev["end"]
        if gap > COVERAGE_GAP_MAX:
            problems.append("فجوة %.2fث بين مشهدين (%.2fث–%.2fث)"
                            % (gap, prev["end"], cur["start"]))
        elif gap < -BOUNDARY_TOLERANCE:
            problems.append("تداخل %.2fث بين مشهدين (%.2fث–%.2fث)"
                            % (-gap, prev["end"], cur["start"]))
    total = sum(s["end"] - s["start"] for s in scenes)
    detail = ("%d مشهدًا، مجموع المدد %.2fث، السرد %.2fث"
              % (len(scenes), total, narration))
    if problems:
        return (False, detail + " — " + "؛ ".join(problems), False)
    return (True, detail + " — التبليط سليم", False)


def _near_silence(moment, silences, tolerance=BOUNDARY_TOLERANCE):
    """هل اللحظة داخل صمت أو على بعد ≤tolerance من حدوده؟"""
    for start, end, _dur in silences:
        if end is None:
            end = start
        if start - tolerance <= moment <= end + tolerance:
            return True
    return False


def _word_spans(manifest):
    """كل توقيتات الكلمات من عبارات/مشاهد البيان (إن وُجدت).

    عبارات `phrases` تحمل `words` (من `build_phrases` في
    openmontage_stage أو `group_words_into_phrases` في
    whisper_captions أو فصول الفيديو الطويل) — قواميس
    {w/start/end} بالثواني. بلا كلمات يرجع [] فيُستخدم
    بديل الصمت.
    """
    spans = []
    for section in ((manifest or {}).get("phrases") or [],
                    (manifest or {}).get("scenes") or []):
        for item in section:
            if not isinstance(item, dict):
                continue
            for w in (item.get("words") or []):
                if not isinstance(w, dict):
                    continue
                start = _finite_float(w.get("start"))
                end = _finite_float(w.get("end"))
                if start is None or end is None:
                    continue
                if end > start:
                    spans.append((start, end))
    return spans


def check_scene_boundaries(manifest, silences):
    """حدود المشاهد آمنة؟ حد نهاية عبارة يقع داخل كلمة منطوقة
    (بسماحية 80ms من طرفي الكلمة) → FAIL؛ حد على حدود كلمة
    (بين كلمتين) سليم حتى بلا صمت قابل للقياس.

    توقيتات الكلمات هي المرجع عند وجودها في البيان؛ وبلا
    كلمات يُستخدم بديل الصمت (حد في صمت ≥0.3ث أو على بعد
    ≤80ms من حدوده)؛ وبلا كلمات وبلا صمت مكتشف أصلًا (سرد
    متصل بلا توقف) يُتخطى — لا يمكن الحكم بلا بيانات.
    توقيت bool/NaN/Inf صريح (مشهد/كلمة/صمت) فشلٌ واضح.
    """
    problems = _timing_problems(manifest, include_words=True) \
        + _silence_problems(silences)
    if problems:
        return _bad_timing_result(problems)
    scenes = _timed_scenes(manifest)
    if len(scenes) < 2:
        return (True, "مشهد واحد أو بلا مشاهد — لا حدود تُفحص", True)
    words = _word_spans(manifest)
    if words:
        bad = []
        for prev, cur in zip(scenes, scenes[1:]):
            boundary = prev["end"]
            for start, end in words:
                if (start + BOUNDARY_TOLERANCE < boundary
                        < end - BOUNDARY_TOLERANCE):
                    bad.append("%.2fث (داخل كلمة %.2fث–%.2fث)"
                               % (boundary, start, end))
                    break
        if bad:
            return (False,
                    "حدود مشاهد داخل كلمات منطوقة: %s"
                    % "، ".join(bad), False)
        return (True, "كل حدود المشاهد (%d) بين كلمات "
                "(لا حد داخل كلمة)" % (len(scenes) - 1), False)
    if not silences:
        return (True, "لا فواصل صمت مكتشفة في الصوت (سرد متصل) — "
                "يُتخطى", True)
    bad = []
    for prev, cur in zip(scenes, scenes[1:]):
        boundary = prev["end"]
        if not _near_silence(boundary, silences):
            bad.append("%.2fث" % boundary)
    if bad:
        return (False,
                "حدود مشاهد داخل كلام منطوق (بلا صمت قريب): %s"
                % "، ".join(bad), False)
    return (True, "كل حدود المشاهد (%d) في صمت أو قربه (≤80ms)"
            % (len(scenes) - 1), False)


def check_phrase_audio(manifest, silences):
    """هل لكل عبارة صوت؟ عبارة واقعة بالكامل داخل صمت = بلا صوت.

    بلا فواصل صمت مكتشفة تُتخطى (كل العبارات لها صوت حتمًا).
    توقيت bool/NaN/Inf صريح (مشهد/صمت) فشلٌ واضح لا تخطٍّ.
    """
    problems = _timing_problems(manifest) \
        + _silence_problems(silences)
    if problems:
        return _bad_timing_result(problems)
    scenes = _timed_scenes(manifest)
    if not scenes:
        return (True, "بلا عبارات موقَّتة — يُتخطى", True)
    if not silences:
        return (True, "لا فواصل صمت — كل العبارات لها صوت", True)
    silent = []
    for s in scenes:
        for start, end, _dur in silences:
            if end is None:
                continue
            if start <= s["start"] and s["end"] <= end:
                silent.append("%.2fث–%.2fث «%s»"
                              % (s["start"], s["end"], s["text"]))
                break
    if silent:
        return (False,
                "عبارات بلا صوت (داخل صمت): %s" % "؛ ".join(silent),
                False)
    return (True, "كل العبارات (%d) لها صوت" % len(scenes), False)


def extra_checks(video_path, manifest):
    """كل تأكيدات التغطية/الحدود لفيديو له بيان.

    يرجع قائمة فحوصات بصيغة check_lib نفسها
    ({name, ok, detail}) — المُتخطى يُسجَّل ok مع ذكر السبب.
    """
    checks = []
    ok, detail, _sk = check_scene_coverage(manifest)
    checks.append({"name": "تغطية المشاهد", "ok": ok, "detail": detail})
    scenes = _timed_scenes(manifest)
    if len(scenes) >= 2:
        silences = check_lib.detect_silences(video_path, min_seconds=0.3)
        ok, detail, _sk = check_scene_boundaries(manifest, silences)
        checks.append({"name": "حدود المشاهد الآمنة", "ok": ok,
                       "detail": detail})
        ok, detail, _sk = check_phrase_audio(manifest, silences)
        checks.append({"name": "صوت العبارات", "ok": ok, "detail": detail})
    return checks
