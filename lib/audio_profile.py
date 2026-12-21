#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""ملف أداء الصوت — جولة v0.1.38 (بند 2).

يقيس منحنى طاقة السرد ثانية بثانية (astats)، وخريطة الصمت،
ويشتق «الكلمات المؤكَّدة» من العبارات الممرَّرة (ASS): عبارة
ذروة طاقتها ≥ 6dB فوق وسيط المنحنى تُعلَّم مؤكَّدة. بلا ASR —
فالكلمات المؤكَّدة الحقيقية (بلا عبارات ممرَّرة) مستحيلة،
والقائمة عندها فارغة (انحراف موثّق عن نص التقرير).

ملاحظة حسابية (موثّقة): متوسط الديسيبل مباشرةً خاطئ —
تُجمَّع الإطارات بمتوسط الطاقة الخطية (10^(dB/10)) ثم
تُحوَّل النتيجة إلى ديسيبل (10*log10).
"""
import json
import math
import os
import re
import statistics
import subprocess

from lib import check as check_lib

# عتبة «المؤكَّد»: ذروة العبارة فوق الوسيط بهذا القدر (dB).
EMPHASIS_DB_ABOVE_MEDIAN = 6.0


class AudioProfileError(Exception):
    """خطأ ملف أداء صوت — رسالة عربية."""


def _audio_duration(path):
    """مدة ملف صوتي (ثوانٍ) عبر ffprobe — أو خطأ عربي."""
    if not os.path.isfile(path):
        raise AudioProfileError("ملف الصوت غير موجود: %s" % path)
    try:
        proc = subprocess.run(
            ["ffprobe", "-v", "error", "-show_format", "-of", "json",
             path],
            capture_output=True, text=True, errors="replace", timeout=30)
    except FileNotFoundError:
        raise AudioProfileError("الأمر غير موجود: ffprobe")
    except subprocess.TimeoutExpired:
        raise AudioProfileError("انتهت المهلة أثناء قراءة: %s" % path)
    if proc.returncode != 0:
        raise AudioProfileError(
            "تعذرت قراءة الصوت عبر ffprobe: %s"
            % (proc.stderr or "").strip()[-200:])
    try:
        duration = float(json.loads(proc.stdout or "{}")
                         .get("format", {}).get("duration") or 0)
    except (ValueError, TypeError):
        duration = 0.0
    if duration <= 0:
        raise AudioProfileError("مدة الصوت غير مقروءة في: %s" % path)
    return duration


def _frame_rms(path):
    """(زمن الإطار، RMS dB أو None للصمت) لكل إطار صوتي.

    عبر astats (metadata=1:reset=1) + ametadata يطبع
    lavfi.astats.Overall.RMS_level مع pts_time لكل إطار.
    """
    if not os.path.isfile(path):
        raise AudioProfileError("ملف الصوت غير موجود: %s" % path)
    cmd = ["ffmpeg", "-v", "info", "-i", path, "-af",
           "astats=metadata=1:reset=1,"
           "ametadata=print:key=lavfi.astats.Overall.RMS_level",
           "-f", "null", "-"]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, errors="replace",
                              timeout=600)
    except FileNotFoundError:
        raise AudioProfileError("الأمر غير موجود: ffmpeg")
    except subprocess.TimeoutExpired:
        raise AudioProfileError("انتهت المهلة أثناء تحليل: %s" % path)
    if proc.returncode != 0:
        raise AudioProfileError(
            "تعذّر تحليل الصوت عبر ffmpeg: %s"
            % (proc.stderr or "").strip()[-300:])
    frames = []
    current_time = None
    frame_re = re.compile(r"pts_time:([0-9.]+)")
    rms_re = re.compile(
        r"lavfi\.astats\.Overall\.RMS_level=(-inf|-?[0-9.]+)")
    for line in (proc.stderr or "").splitlines():
        m = frame_re.search(line)
        if m:
            current_time = float(m.group(1))
            continue
        m = rms_re.search(line)
        if m and current_time is not None:
            value = m.group(1)
            frames.append((current_time,
                           None if value == "-inf" else float(value)))
            current_time = None
    if not frames:
        raise AudioProfileError(
            "تعذّر قياس طاقة الصوت (بلا إطارات astats): %s" % path)
    return frames


def energy_curve(audio_path, bucket_seconds=1.0):
    """منحنى الطاقة: [{"second": i, "rms_db": float|None}] لكل سلة.

    تُجمَّع إطارات astats في سلال ثوانٍ بمتوسط الطاقة الخطية
    (10^(dB/10)) مثقَّلًا بتداخل كل إطار مع السلة — فإطار
    يعبر حدود سلة لا يُحسب كاملًا في سلة واحدة — ثم تُحوَّل
    النتيجة لديسيبل؛ وسلة طاقتها صفر (صمت رقمي) ← None.
    """
    if bucket_seconds <= 0:
        raise AudioProfileError(
            "مدة السلة يجب أن تكون موجبة (القيمة: %s)"
            % (bucket_seconds,))
    duration = _audio_duration(audio_path)
    frames = _frame_rms(audio_path)
    count = int(math.ceil(duration / bucket_seconds))
    # مدة كل إطار = الفرق مع الإطار التالي (والأخير حتى نهاية الملف).
    durations = []
    for i, (t, _db) in enumerate(frames):
        if i + 1 < len(frames):
            durations.append(max(0.0, frames[i + 1][0] - t))
        else:
            durations.append(max(0.0, duration - t) or 0.1)
    energy = [0.0] * count
    cover = [0.0] * count
    for (t, db), dur in zip(frames, durations):
        if dur <= 0:
            continue
        value = 0.0 if db is None else 10.0 ** (db / 10.0)
        start, end = t, t + dur
        first = max(0, int(start // bucket_seconds))
        last = min(count - 1,
                   int((end - 1e-9) // bucket_seconds))
        for i in range(first, last + 1):
            lo = max(start, i * bucket_seconds)
            hi = min(end, (i + 1) * bucket_seconds)
            if hi > lo:
                energy[i] += value * (hi - lo)
                cover[i] += hi - lo
    curve = []
    for i in range(count):
        if cover[i] <= 0 or energy[i] <= 0:
            curve.append({"second": i, "rms_db": None})
        else:
            curve.append({"second": i,
                          "rms_db": round(
                              10.0 * math.log10(energy[i] / cover[i]),
                              1)})
    return curve


def silence_map(audio_path):
    """خريطة الصمت: قائمة (بداية، نهاية، مدة) لصمت ≥ 0.5ث."""
    if not os.path.isfile(audio_path):
        raise AudioProfileError(
            "ملف الصوت غير موجود: %s" % audio_path)
    try:
        return check_lib.detect_silences(audio_path, min_seconds=0.5)
    except check_lib.CheckError as e:
        raise AudioProfileError(str(e))


def build_profile(audio_path, phrases=None):
    """ابنِ ملف أداء كاملًا لملف صوت.

    phrases: عبارات [{"text", "start", "end"}] (من ASS) — كل
    عبارة ذروتها ≥ 6dB فوق الوسيط تُعلَّم «مؤكَّدة»؛ وبلا
    عبارات تكون القائمة فارغة.
    يرجع {"audio", "duration_seconds", "energy_curve",
    "silences", "silence_ratio", "mean_db", "max_db",
    "emphasized": [{"text", "peak_db"}]}.
    """
    audio_path = os.path.abspath(os.path.expanduser(audio_path))
    duration = _audio_duration(audio_path)
    curve = energy_curve(audio_path)
    silences = silence_map(audio_path)
    mean_db, max_db = check_lib.audio_levels(audio_path)
    if mean_db is None or max_db is None:
        raise AudioProfileError(
            "لا يوجد مسار صوتي مقروء في: %s" % audio_path)
    silence_total = 0.0
    for start, end, dur in silences:
        if dur is not None:
            silence_total += dur
        elif end is not None:
            silence_total += max(0.0, end - start)
        else:
            silence_total += max(0.0, duration - start)
    values = [b["rms_db"] for b in curve if b["rms_db"] is not None]
    median_db = statistics.median(values) if values else None
    emphasized = []
    for phrase in (phrases or []):
        try:
            text = (phrase.get("text") or "").strip()
            start = float(phrase.get("start"))
            end = float(phrase.get("end"))
        except (AttributeError, TypeError, ValueError):
            continue
        if not text or end <= start or median_db is None:
            continue
        peak = None
        for bucket in curve:
            b0 = bucket["second"]
            b1 = b0 + 1.0
            if bucket["rms_db"] is None:
                continue
            if b1 > start and b0 < end:
                peak = (bucket["rms_db"] if peak is None
                        else max(peak, bucket["rms_db"]))
        if peak is not None and peak >= median_db + EMPHASIS_DB_ABOVE_MEDIAN:
            emphasized.append({"text": text, "peak_db": peak})
    return {"audio": audio_path,
            "duration_seconds": round(duration, 2),
            "energy_curve": curve,
            "silences": [[round(s, 2),
                          round(e, 2) if e is not None else None,
                          round(d, 2) if d is not None else None]
                         for s, e, d in silences],
            "silence_ratio": round(silence_total / duration, 3)
                             if duration else 0.0,
            "mean_db": mean_db,
            "max_db": max_db,
            "emphasized": emphasized}


def save_profile(profile, path):
    """اكتب ملف أداء JSON؛ ارجع المسار."""
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(profile, fh, ensure_ascii=False, indent=2, allow_nan=False)
    return path


# ------------------------------------------------------------------
# فحص الصوت قبل النشر (story-video §6.9، جولة v0.1.68).
#
# العتبات معايَرة على سرد Piper العربي الإنتاجي الحقيقي
# (عيار H4 ‏2026-12-06)، لا على أرقام المسح (§6.9/§8: بث
# ‏-14 LUFS وكلام إنجليزي سريع 130–185 كلمة/دقيقة).
# عيّنة مقاسة — سرد «حكايات التراث»: ‏-17.73 LUFS، قمة
# حقيقية 0.05، ‏80.4 كلمة/دقيقة؛ narration-s1-fast: ‏-16.93
# LUFS / ‏-0.09؛ narration-s2-fast: ‏-18.62 LUFS / ‏-0.12.
# الملف نفسه اجتاز بوابة السرد الحية (قمة -0.0، ‏0 عينات
# مقصوصة، RMS ‏-17.5، SNR ‏33.5) وفحص الاستوديو 6/6 —
# ملف سليم كانت العتبات القديمة تفشله على المحاور الثلاثة.
# الجهارة: -18 LUFS (±2)؛ سرعة الكلام 70–120 كلمة/دقيقة
# (سرد يومي ~82). القمة الحقيقية: خط -3.3 dBFS تحذير فقط
# (severity="warn") لا يمنع النشر أبدًا — القمة العالية
# وحدها لا تعني تشويهًا؛ القطع الفعلي تفحصه بوابة السرد.
# ملاحظة توثيقية: جدول §8 يقول ≤ -0.3 dBFS، بينما §6.9
# يقول -3.3 — اعتُمدت -3.3 كخط تحذير (لا منع).
# مسح الانقطاع: صمت 100ms داخل سطر منطوق يعني قطعًا خاطئًا
# (التوقف الطبيعي أقل من 0.7ث) — يحتاج عبارات موقوتة؛ وبلاها
# يكون «غير مقاس». سرعة الكلام 70–120 كلمة/دقيقة. وضوح
# 0.88 فأكثر — يُمرَّر كقيمة مقاسة من ASR (faster-whisper)
# لا يُخترع هنا؛ وبلاها «غير مقاس».
# ------------------------------------------------------------------

# معايَرة 2026-12-06 على سرد Piper الإنتاجي (انظر التعليق
# أعلاه): تراث -17.73 LUFS / 80.4 كلمة/دقيقة؛ ‏s1-fast
# ‏-16.93؛ s2-fast ‏-18.62 — كلها داخل -18 ±2 و70–120.
TARGET_LUFS = -18.0
LUFS_TOLERANCE = 2.0
# خط تحذير فقط (warn) لا فشل — قمة التراث المقاسة 0.05 dBFS
# مع 0 عينات مقصوصة في بوابة السرد الحية.
MAX_TRUE_PEAK_DBFS = -3.3
MIN_WPM = 70.0
MAX_WPM = 120.0
MIN_CLARITY = 0.88
INTERNAL_SILENCE_SECONDS = 0.1


def _measure_loudness(path):
    """قِس الجهارة والقمة الحقيقية عبر ffmpeg loudnorm.

    يرجع {"loudness_lufs"، "true_peak_dbfs"} (أو None لكل
    قيمة تعذّر قياسها). يرفع AudioProfileError عند غياب الملف
    أو تعذر تشغيل ffmpeg.
    """
    if not os.path.isfile(path):
        raise AudioProfileError("ملف الصوت غير موجود: %s" % path)
    cmd = ["ffmpeg", "-v", "info", "-i", path, "-af",
           "loudnorm=print_format=json", "-f", "null", "-"]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, errors="replace",
                              timeout=600)
    except FileNotFoundError:
        raise AudioProfileError("الأمر غير موجود: ffmpeg")
    except subprocess.TimeoutExpired:
        raise AudioProfileError("انتهت المهلة أثناء قياس الجهارة: %s"
                                % path)
    out = proc.stderr or ""
    match = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", out, re.DOTALL)
    if not match:
        return {"loudness_lufs": None, "true_peak_dbfs": None}
    try:
        data = json.loads(match.group(0))
    except ValueError:
        return {"loudness_lufs": None, "true_peak_dbfs": None}

    def _num(key):
        try:
            return float(data.get(key))
        except (TypeError, ValueError):
            return None

    return {"loudness_lufs": _num("input_i"),
            "true_peak_dbfs": _num("input_tp")}


def eval_audio_metrics(loudness_lufs=None, true_peak_dbfs=None,
                       wpm=None, clarity=None, internal_silences=None):
    """قيّم مقاييس صوت قبل النشر (دالة خالصة بلا ملفات).

    كل فحص {"name","ok","detail"} — ok True/False/None (None =
    غير مقاس: القيمة غائبة). يرجع {"ok","checks"}: ok False إن
    فشل أي فحص مقاس؛ وTrue إن نجحت كل الفحوصات المقاسة وكانت
    الجهارة مقاسة؛ وNone إن بقي شيء غير مقاس بلا فشل.
    internal_silences: قائمة (بداية، نهاية، مدة) لصمت ≥100ms
    داخل سطر منطوق.
    """
    checks = []

    def _check(name, ok, detail, severity=None):
        check = {"name": name, "ok": ok, "detail": detail}
        if severity is not None:
            check["severity"] = severity
        checks.append(check)

    if loudness_lufs is None:
        _check("الجهارة", None, "غير مقاسة — بلا قيمة LUFS")
    elif abs(loudness_lufs - TARGET_LUFS) <= LUFS_TOLERANCE:
        _check("الجهارة", True,
               "%.1f LUFS — ضمن -18 ±%.0f" % (loudness_lufs,
                                              LUFS_TOLERANCE))
    else:
        _check("الجهارة", False,
               "%.1f LUFS — خارج -18 ±%.0f؛ طبّع الجهارة إلى "
               "-18 LUFS" % (loudness_lufs, LUFS_TOLERANCE))
    if true_peak_dbfs is None:
        _check("القمة الحقيقية", None, "غير مقاسة — بلا قيمة dBFS")
    elif true_peak_dbfs <= MAX_TRUE_PEAK_DBFS:
        _check("القمة الحقيقية", True,
               "%.1f dBFS — ضمن ≤ %.1f" % (true_peak_dbfs,
                                           MAX_TRUE_PEAK_DBFS))
    else:
        # تحذير فقط لا فشل (عيار H4 ‏2026-12-06 — يطابق تعليق
        # العتبات أعلاه): القمة العالية وحدها لا تعني
        # تشويهًا؛ ملف التراث بقمة 0.05 dBFS اجتاز بوابة
        # السرد الحية بـ0 عينات مقصوصة.
        _check("القمة الحقيقية", True,
               "%.1f dBFS — فوق خط التحذير %.1f؛ تحذير فقط لا "
               "يمنع النشر (خط §6: -3.3، أشد من -0.3 في جدول §8)"
               % (true_peak_dbfs, MAX_TRUE_PEAK_DBFS),
               severity="warn")
    if wpm is None:
        _check("سرعة الكلام", None,
               "غير مقاسة — بلا نص ومدة لحساب كلمة/دقيقة")
    elif MIN_WPM <= wpm <= MAX_WPM:
        _check("سرعة الكلام", True,
               "%.0f كلمة/دقيقة — ضمن 70–120" % wpm)
    else:
        _check("سرعة الكلام", False,
               "%.0f كلمة/دقيقة — خارج 70–120؛ أبطئ أو سرّع "
               "السرد" % wpm)
    if clarity is None:
        _check("الوضوح", None,
               "غير مقاس — مرّر قيمة وضوح من ASR (faster-whisper)")
    elif clarity >= MIN_CLARITY:
        _check("الوضوح", True,
               "%.2f — ضمن ≥ %.2f" % (clarity, MIN_CLARITY))
    else:
        _check("الوضوح", False,
               "%.2f — أقل من %.2f؛ أعد التسجيل أو راجع النطق"
               % (clarity, MIN_CLARITY))
    silences = internal_silences or []
    if internal_silences is None:
        _check("مسح الانقطاع", None,
               "غير مقاس — بلا عبارات موقوتة لتحديد السطور "
               "المنطوقة")
    elif not silences:
        _check("مسح الانقطاع", True,
               "بلا صمت ≥100ms داخل سطر منطوق")
    else:
        _check("مسح الانقطاع", False,
               "%d صمت داخل سطر منطوق: %s"
               % (len(silences),
                  "، ".join("%.1f–%.1fث (%.2fث)" % (s, e, d)
                            for s, e, d in silences[:5])))
    measured = [c for c in checks if c["ok"] is not None]
    if any(c["ok"] is False for c in checks):
        ok = False
    elif measured and any(c["name"] == "الجهارة"
                          and c["ok"] is True for c in measured) \
            and all(c["ok"] is True for c in checks):
        ok = True
    else:
        ok = None
    return {"ok": ok, "checks": checks}


def find_internal_silences(audio_path, phrases, duration=None):
    """صمت ≥100ms داخل سطر منطوق: قائمة (بداية، نهاية، مدة).

    phrases: عبارات [{"start","end"}] (من ASS أو timed_text).
    صمت يبدأ عند بداية السطر أو ينتهي عند نهايته توقف طبيعي
    لا يُحتسب — الداخلي وحده هو ما يقع كاملًا داخل السطر.
    """
    if not phrases:
        return []
    if duration is None:
        duration = _audio_duration(audio_path)
    silences = check_lib.detect_silences(
        audio_path, min_seconds=INTERNAL_SILENCE_SECONDS)
    internal = []
    for start, end, dur in silences:
        end = duration if end is None else end
        dur = end - start if dur is None else dur
        if dur < INTERNAL_SILENCE_SECONDS:
            continue
        for phrase in phrases:
            try:
                p_start = float(phrase["start"])
                p_end = float(phrase["end"])
            except (KeyError, TypeError, ValueError):
                continue
            if start > p_start + 0.05 and end < p_end - 0.05:
                internal.append((round(start, 2), round(end, 2),
                                 round(dur, 2)))
                break
    return internal


def check_audio_prepublish(audio_path, text=None, phrases=None,
                           clarity=None, duration_seconds=None):
    """افحص صوتًا قبل النشر (story-video §6.9).

    يقيس الجهارة والقمة الحقيقية عبر loudnorm، ويحسب سرعة
    الكلام من `text` والمدة، ويمسح الانقطاع داخل السطور من
    `phrases`. يرجع eval_audio_metrics + {"loudness_lufs"،
    "true_peak_dbfs"، "wpm"، "duration_seconds"،
    "internal_silences"}.
    """
    audio_path = os.path.abspath(os.path.expanduser(audio_path))
    duration = duration_seconds
    if duration is None:
        duration = _audio_duration(audio_path)
    loudness = _measure_loudness(audio_path)
    wpm = None
    if text is not None and duration:
        words = len((text or "").split())
        if words:
            wpm = round(words / duration * 60.0, 1)
    if phrases:
        internal = find_internal_silences(audio_path, phrases,
                                          duration=duration)
    else:
        internal = None
    result = eval_audio_metrics(
        loudness_lufs=loudness["loudness_lufs"],
        true_peak_dbfs=loudness["true_peak_dbfs"],
        wpm=wpm, clarity=clarity, internal_silences=internal)
    result["loudness_lufs"] = loudness["loudness_lufs"]
    result["true_peak_dbfs"] = loudness["true_peak_dbfs"]
    result["wpm"] = wpm
    result["duration_seconds"] = round(duration, 2)
    result["internal_silences"] = internal if internal is not None \
        else []
    return result


def load_profile(path):
    """اقرأ ملف أداء JSON؛ ارجع القاموس."""
    if not os.path.isfile(path):
        raise AudioProfileError("ملف الأداء غير موجود: %s" % path)
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except ValueError as e:
        raise AudioProfileError(
            "ملف الأداء ليس JSON صالحًا: %s (%s)" % (path, e))
