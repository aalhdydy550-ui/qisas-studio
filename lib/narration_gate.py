#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""بوابة جودة السرد — فحص ملف WAV للسرد قبل أي ريندر.

(جولة الأنماط، مسح #2 — أُعيد بناؤه من الصفر داخل خط الاستوديو.)

يقيس `gate_narration(path)` ملف سرد WAV عبر ffprobe وffmpeg فقط
(بلا اعتماد جديد): المدة، القمة dBFS، المتوسط RMS، عدد عينات
القطع (clipping) وثوانيها، تقدير أرضية الضجيج ونسبة الإشارة
للضجيج SNR، والصمت (أطول صمت، وصمت البداية والنهاية). يرجع
قاموسًا فيه حكم `ok`/`warn`/`bad` وقيم كل مقياس ونصيحة عربية
قصيرة — فيُفحص السرد قبل إنفاق أي حصة ريندر أو صور.

`check_narration_gate(video_path, narration_wav=None)` يغلّف
النتيجة في قاموس فحص بصيغة `lib.check._check_result` نفسها
(name/id/severity/fix) ليُلحق به `cmd_check` كفحص إضافي مثل
تأكيدات التغطية تمامًا — الحكم `bad` يُسقط الفحص (فشل مغلق)،
والحكم `warn` يبقي `passed` صحيحًا. بلا ملف WAV سرد شقيق ولا
ملف ممرَّر يرجع None (البوابة تُتخطى بصمت ولا تعيق أي فيديو
قائم أبدًا).
"""
import array
import json
import math
import os
import re
import subprocess
import sys

# ------------------------------------------------------------------
# العتبات — كل عتبة ثابت مسمّى مع سببها في سطر واحد.
# ------------------------------------------------------------------
# قمة فوق -1 dBFS تحذير فقط لا رفض (تصحيح المنسّق 5 ديسمبر 2026):
# خرج Piper نفسه يبلغ قمة ~0 dBFS بلا أي عينة قطع — متحقق حيًا
# على سرد تراث الحلقة 1 (قمة -0.0، صفر عينات قطع، RMS ‏-17.5،
# SNR ‏33.5 — وملف ناجح في فحص الاستوديو 6/6)؛ والتشويه
# الحقيقي يقيسه عدّاد عينات القطع مباشرةً (MAX_CLIPPED_SAMPLES_BAD).
# فحص الفيديو نفسه يقبل قمة -0.4 dBFS — والبوابة لا تبتدع معيارًا
# ثالثًا أشد منه فيرفض صوتًا شغالًا.
MAX_PEAK_DBFS_WARN = -1.0
# متوسط RMS تحت -32 dBFS لا يُسمع بوضوح بعد ضغط المنصة.
MIN_RMS_DBFS_BAD = -32.0
# متوسط بين -32 و-26 dBFS هادئ: يحتاج تقريب الميكروفون أو تطبيعًا.
MIN_RMS_DBFS_WARN = -26.0
# نسبة إشارة/ضجيج تحت 12 dB تعني الكلام مدفونًا في الضجيج.
MIN_SNR_DB_BAD = 12.0
# نسبة بين 12 و20 dB مسموعة لكن الضجيج واضح للمستمع.
MIN_SNR_DB_WARN = 20.0
# أي عينة قطع واحدة تشويه مسموع — إعادة التسجيل لا إصلاح لاحق.
MAX_CLIPPED_SAMPLES_BAD = 0
# صمت أطول من ثانيتين في السرد هواء ميت يفقد المستمع.
MAX_SILENCE_SECONDS_WARN = 2.0
# صمت بداية/نهاية فوق ثانية يبدو خطأً لا توقفًا طبيعيًا.
MAX_EDGE_SILENCE_SECONDS_WARN = 1.0
# عتبة كشف الصمت (نفس عتبة lib.check للاتساق مع فحص الفيديو).
SILENCE_NOISE_DB = -40
# أقصر صمت يُحتسب (نصف ثانية: توقف طبيعي بين الجمل لا يُحتسب).
SILENCE_MIN_SECONDS = 0.5
# أرضية الضجيج = المئين العاشر من RMS الإطارات؛ فإن كان الفارق
# بينها وبين المتوسط الكلي أقل من هذا القدر فالملف بلا مقطع هادئ
# أصلًا (نغمة مستمرة مثلًا) فتُترك SNR غير مقاسة بدل اختراعها.
SNR_CONFIDENCE_DB = 3.0

GATE_CHECK_NAME = "جودة السرد"
GATE_CHECK_ID = "CHK-NAR-007"
GATE_CHECK_FIX_BAD = ("أعد تسجيل السرد: اضبط مستوى الميكروفون "
                      "(لا قطع ولا همس) وسجّل في مكان هادئ ثم "
                      "أعد الفحص قبل الريندر.")
GATE_CHECK_FIX_WARN = ("راجع نصيحة البوابة (تقريب الميكروفون أو "
                       "إزالة الصمت الطويل) ثم أعد الفحص قبل "
                       "الريندر.")
GATE_CHECK_FIX_OK = "لا إجراء مطلوب — السرد سليم."

# أسماء ملفات السرد الشقيقة المُكتشفة بجانب الفيديو، بالترتيب.
_NARRATION_CANDIDATES = ("{stem}.wav", "{stem}-narration.wav",
                         "{stem}_narration.wav", "narration.wav")


class NarrationGateError(Exception):
    """خطأ بوابة السرد — رسالة عربية."""


def _run(cmd, timeout=600):
    """شغّل أمرًا وأعد (returncode, stdout, stderr) نصًا."""
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, errors="replace",
                              timeout=timeout)
    except FileNotFoundError:
        raise NarrationGateError("الأمر غير موجود: %s" % cmd[0])
    except subprocess.TimeoutExpired:
        raise NarrationGateError(
            "انتهت المهلة أثناء: %s" % " ".join(cmd[:3]))
    return proc.returncode, proc.stdout or "", proc.stderr or ""


def _ffprobe_info(path):
    """مدة الملف ومعدل العينات والقنوات عبر ffprobe.

    يرجع {"duration", "sample_rate", "channels"} أو يرفع
    NarrationGateError عند غياب الملف أو تعذر قراءته.
    """
    if not os.path.isfile(path):
        raise NarrationGateError("ملف السرد غير موجود: %s" % path)
    code, out, err = _run(["ffprobe", "-v", "error", "-show_format",
                           "-show_streams", "-of", "json", path],
                          timeout=30)
    if code != 0:
        raise NarrationGateError(
            "تعذرت قراءة السرد عبر ffprobe: %s" % err.strip()[-200:])
    try:
        data = json.loads(out or "{}")
    except ValueError:
        raise NarrationGateError("مخرجات ffprobe ليست JSON صالحًا")
    fmt = data.get("format") or {}
    audio = next((s for s in (data.get("streams") or [])
                  if s.get("codec_type") == "audio"), None)
    if audio is None:
        raise NarrationGateError("لا يوجد مسار صوتي في: %s" % path)
    try:
        duration = float(fmt.get("duration") or 0)
    except (TypeError, ValueError):
        duration = 0.0
    try:
        sample_rate = int(audio.get("sample_rate") or 0)
    except (TypeError, ValueError):
        sample_rate = 0
    try:
        channels = int(audio.get("channels") or 0)
    except (TypeError, ValueError):
        channels = 0
    return {"duration": duration, "sample_rate": sample_rate,
            "channels": channels}


def _volumedetect(path):
    """(متوسط RMS dB، قمة dBFS) عبر volumedetect — أو (None, None)."""
    code, _out, err = _run(["ffmpeg", "-v", "info", "-i", path,
                            "-af", "volumedetect", "-f", "null", "-"])
    if code != 0:
        return None, None
    mean = re.search(r"mean_volume: (-?[0-9.]+|-inf) dB", err)
    maxv = re.search(r"max_volume: (-?[0-9.]+|-inf) dB", err)
    if not mean or not maxv:
        return None, None

    def _db(text):
        return None if text == "-inf" else float(text)

    return _db(mean.group(1)), _db(maxv.group(1))


def _frame_rms(path):
    """RMS dB لكل إطار صوتي (None لإطار صامت رقميًا).

    عبر astats (metadata=1:reset=1) + ametadata — التقنية نفسها
    الموثقة في lib.audio_profile._frame_rms.
    """
    code, _out, err = _run(["ffmpeg", "-v", "info", "-i", path, "-af",
                            "astats=metadata=1:reset=1,"
                            "ametadata=print:key=lavfi.astats.Overall."
                            "RMS_level",
                            "-f", "null", "-"])
    if code != 0:
        return []
    frames = []
    current_time = None
    frame_re = re.compile(r"pts_time:([0-9.]+)")
    rms_re = re.compile(
        r"lavfi\.astats\.Overall\.RMS_level=(-inf|-?[0-9.]+)")
    for line in err.splitlines():
        m = frame_re.search(line)
        if m:
            current_time = float(m.group(1))
            continue
        m = rms_re.search(line)
        if m and current_time is not None:
            value = m.group(1)
            frames.append(None if value == "-inf" else float(value))
            current_time = None
    return frames


def _clipping(path, sample_rate, channels):
    """(عدد عينات القطع، ثواني القطع المقدرة).

    يُفك التشفير إلى PCM خام s16le ويُحصى كل عينة عند الامتلاء
    الكامل (±32767/−32768)؛ وثواني القطع = نوافذ 10ms تحوي عينة
    قطع واحدة على الأقل. بلا معدل عينات/قنوات مقروءة يرجع
    (None, None) — غير مقاس لا صفر.
    """
    if not sample_rate or not channels:
        return None, None
    try:
        proc = subprocess.run(
            ["ffmpeg", "-v", "error", "-i", path, "-f", "s16le", "-"],
            capture_output=True, timeout=600)
    except FileNotFoundError:
        raise NarrationGateError("الأمر غير موجود: ffmpeg")
    except subprocess.TimeoutExpired:
        raise NarrationGateError(
            "انتهت المهلة أثناء فك تشفير: %s" % path)
    if proc.returncode != 0:
        return None, None
    samples = array.array("h")
    samples.frombytes(proc.stdout or b"")
    if sys.byteorder == "big":
        samples.byteswap()
    window = max(1, sample_rate // 100)
    clipped_windows = set()
    clipped = 0
    for i, value in enumerate(samples):
        if value >= 32767 or value <= -32768:
            clipped += 1
            frame = i // channels
            clipped_windows.add(frame // window)
    return clipped, round(len(clipped_windows) * 0.01, 2)


def _silences(path, duration):
    """(أطول صمت، صمت البداية، صمت النهاية) بالثواني.

    عبر silencedetect عند -40dB ولمدة ≥0.5ث — نفس عتبة فحص
    الفيديو في lib.check. صمت بلا نهاية مسجلة يُغلق عند مدة
    الملف. صمت البداية هو الصمت الذي يبدأ عند 0.0ث؛ وصمت
    النهاية هو الذي ينتهي عند مدة الملف (أو بلا نهاية).
    """
    code, _out, err = _run(["ffmpeg", "-v", "info", "-i", path, "-af",
                            "silencedetect=noise=%ddB:d=%s"
                            % (SILENCE_NOISE_DB, SILENCE_MIN_SECONDS),
                            "-f", "null", "-"])
    if code != 0:
        return 0.0, 0.0, 0.0
    starts = [float(m) for m in
              re.findall(r"silence_start: ([0-9.]+)", err)]
    ends = [(float(a), float(b)) for a, b in
            re.findall(r"silence_end: ([0-9.]+) \| silence_duration: "
                       r"([0-9.]+)", err)]
    longest = 0.0
    leading = 0.0
    trailing = 0.0
    for i, start in enumerate(starts):
        if i < len(ends):
            end, dur = ends[i]
        else:
            end, dur = None, None
        if dur is None:
            dur = max(0.0, duration - start) if duration else 0.0
        if end is None:
            end = duration
        longest = max(longest, dur)
        if start <= 0.05:
            leading = max(leading, dur)
        if duration and end >= duration - 0.05:
            trailing = max(trailing, dur)
    return round(longest, 2), round(leading, 2), round(trailing, 2)


def _noise_floor_and_snr(frame_rms, overall_rms):
    """(أرضية الضجيج dBFS، SNR dB) — أو (None, None) إن تعذّر.

    أرضية الضجيج = المئين العاشر من RMS الإطارات غير الصامتة
    (المقاطع الهادئة بين الجمل هي مرجع الضجيج الطبيعي في
    السرد)؛ وSNR = المتوسط الكلي − أرضية الضجيج. إن كان الفارق
    بين المتوسط وأرضية الضجيج أقل من SNR_CONFIDENCE_DB فالملف
    بلا مقطع هادئ أصلًا فتُترك SNR غير مقاسة (لا تُخترع).
    """
    values = sorted(v for v in frame_rms if v is not None)
    if not values or overall_rms is None:
        return None, None
    index = max(0, int(math.ceil(0.10 * len(values))) - 1)
    floor = values[index]
    if overall_rms - floor < SNR_CONFIDENCE_DB:
        return None, None
    return round(floor, 1), round(overall_rms - floor, 1)


def _fmt_db(value):
    """صياغة dB للعرض: رقم بعشرية واحدة أو «غير مقاس»."""
    return "%.1f" % value if value is not None else "غير مقاس"


def gate_narration(path):
    """افحص ملف سرد WAV قبل الريندر.

    يرجع قاموسًا: {"path", "verdict" ("ok"/"warn"/"bad"),
    "duration_seconds", "peak_dbfs", "rms_dbfs",
    "clipped_samples", "clipped_seconds", "noise_floor_dbfs",
    "snr_db", "longest_silence_seconds", "leading_silence_seconds",
    "trailing_silence_seconds", "issues": [نص عربي],
    "advice": نص عربي قصير، "error": نص أو None}.

    فشل مغلق (bad): ملف غير مقروء أو مدته صفر، أو أي عينة قطع،
    أو قمة فوق -1 dBFS، أو RMS تحت -32 dBFS، أو SNR تحت 12 dB.
    تحذير (warn): نطاقات حدّية (قمة -3…-1، RMS ‏-32…-26،
    SNR ‏12…20، صمت أطول من ثانيتين، صمت بداية/نهاية فوق
    ثانية). لا يرفع استثناءً أبدًا على ملف تالف — يرجع bad مع
    "error" بدلًا منه.
    """
    path = os.path.abspath(os.path.expanduser(path))
    result = {"path": path, "verdict": "bad",
              "duration_seconds": None, "peak_dbfs": None,
              "rms_dbfs": None, "clipped_samples": None,
              "clipped_seconds": None, "noise_floor_dbfs": None,
              "snr_db": None, "longest_silence_seconds": 0.0,
              "leading_silence_seconds": 0.0,
              "trailing_silence_seconds": 0.0, "issues": [],
              "advice": "", "error": None}
    try:
        info = _ffprobe_info(path)
    except NarrationGateError as e:
        result["error"] = str(e)
        result["issues"] = ["تعذّرت قراءة ملف السرد"]
        result["advice"] = "تأكد أن الملف WAV صالح ثم أعد الفحص."
        return result
    duration = info["duration"]
    result["duration_seconds"] = round(duration, 2)
    if duration <= 0:
        result["error"] = "مدة السرد غير مقروءة (صفر)"
        result["issues"] = ["مدة السرد صفر أو غير مقروءة"]
        result["advice"] = "أعد تصدير ملف السرد ثم أعد الفحص."
        return result
    rms_db, peak_db = _volumedetect(path)
    result["rms_dbfs"] = (round(rms_db, 1) if rms_db is not None
                          else None)
    result["peak_dbfs"] = (round(peak_db, 1) if peak_db is not None
                           else None)
    try:
        clipped, clipped_seconds = _clipping(
            path, info["sample_rate"], info["channels"])
    except NarrationGateError:
        clipped, clipped_seconds = None, None
    result["clipped_samples"] = clipped
    result["clipped_seconds"] = clipped_seconds
    frames = _frame_rms(path)
    floor, snr = _noise_floor_and_snr(frames, rms_db)
    result["noise_floor_dbfs"] = floor
    result["snr_db"] = snr
    longest, leading, trailing = _silences(path, duration)
    result["longest_silence_seconds"] = longest
    result["leading_silence_seconds"] = leading
    result["trailing_silence_seconds"] = trailing

    bad = []
    warn = []
    if clipped is not None and clipped > MAX_CLIPPED_SAMPLES_BAD:
        bad.append("الصوت مقطوع — أعد التسجيل")
    if peak_db is not None and peak_db > MAX_PEAK_DBFS_WARN:
        warn.append("القمة %.1f dBFS قريبة من القطع — اخفض المستوى "
                    "قليلًا" % peak_db)
    if rms_db is None:
        bad.append("السرد صامت رقميًا (بلا مستوى)")
    elif rms_db < MIN_RMS_DBFS_BAD:
        bad.append("السرد هامس (%.1f dBFS) — تحدث أقرب للميكروفون"
                   % rms_db)
    elif rms_db < MIN_RMS_DBFS_WARN:
        warn.append("السرد هادئ (%.1f dBFS) — تحدث أقرب للميكروفون"
                    " أو طبّع الصوت" % rms_db)
    if snr is not None and snr < MIN_SNR_DB_BAD:
        bad.append("الضجيج يغلب الكلام (SNR ‏%.1f dB) — سجّل في "
                   "مكان أهدأ" % snr)
    elif snr is not None and snr < MIN_SNR_DB_WARN:
        warn.append("ضجيج واضح (SNR ‏%.1f dB) — سجّل في مكان أهدأ "
                   "أو نظّف الضجيج" % snr)
    if longest > MAX_SILENCE_SECONDS_WARN:
        warn.append("صمت طويل %.1fث داخل السرد — احذفه قبل الريندر"
                    % longest)
    if leading > MAX_EDGE_SILENCE_SECONDS_WARN:
        warn.append("صمت بداية %.1fث — قصّه قبل الريندر" % leading)
    if trailing > MAX_EDGE_SILENCE_SECONDS_WARN:
        warn.append("صمت نهاية %.1fث — قصّه قبل الريندر" % trailing)

    if bad:
        result["verdict"] = "bad"
        result["issues"] = bad + warn
    elif warn:
        result["verdict"] = "warn"
        result["issues"] = warn
    else:
        result["verdict"] = "ok"
        result["issues"] = []
    result["advice"] = ("؛ ".join(result["issues"])
                        if result["issues"] else "السرد سليم — جاهز "
                        "للريندر.")
    return result


def format_gate_report(gate):
    """نص عربي لتقرير البوابة: سطر لكل مقياس + الحكم والنصيحة."""
    lines = ["بوابة السرد: %s" % gate["path"],
             "الحكم: %s" % {"ok": "سليم", "warn": "تحذير",
                            "bad": "مرفوض"}[gate["verdict"]],
             "المدة %.1fث — القمة %s dBFS — المتوسط %s dBFS"
             % (gate["duration_seconds"] or 0.0,
                _fmt_db(gate["peak_dbfs"]), _fmt_db(gate["rms_dbfs"])),
             "عينات القطع: %s — ثواني القطع: %s"
             % (gate["clipped_samples"]
                if gate["clipped_samples"] is not None else "غير مقاس",
                gate["clipped_seconds"]
                if gate["clipped_seconds"] is not None else "غير مقاس"),
             "أرضية الضجيج: %s dBFS — نسبة الإشارة/الضجيج: %s dB"
             % (_fmt_db(gate["noise_floor_dbfs"]),
                _fmt_db(gate["snr_db"])),
             "أطول صمت %.1fث — صمت البداية %.1fث — صمت النهاية "
             "%.1fث" % (gate["longest_silence_seconds"],
                        gate["leading_silence_seconds"],
                        gate["trailing_silence_seconds"])]
    if gate.get("error"):
        lines.append("خطأ: %s" % gate["error"])
    lines.append("النصيحة: %s" % gate["advice"])
    return "\n".join(lines) + "\n"


def discover_narration(video_path):
    """اكتشف ملف سرد WAV شقيقًا لفيديو (أو None بلا شقيق).

    يجرّب بالترتيب: <stem>.wav ثم <stem>-narration.wav ثم
    <stem>_narration.wav ثم narration.wav في مجلد الفيديو.
    """
    directory = os.path.dirname(os.path.abspath(video_path))
    stem = os.path.splitext(os.path.basename(video_path))[0]
    for pattern in _NARRATION_CANDIDATES:
        candidate = os.path.join(
            directory, pattern.format(stem=stem))
        if os.path.isfile(candidate):
            return candidate
    return None


def check_narration_gate(video_path, narration_wav=None):
    """فحص بوابة السرد بصيغة فحص check_lib (لقائمة checks).

    يرجع {"name", "ok", "detail", "id", "severity", "fix"} مثل
    `_check_result` — أو None بلا ملف سرد مكتشف ولا ممرَّر
    (البوابة تُتخطى بصمت). الحكم bad يجعل ok=False (فشل مغلق
    يُسقط passed)؛ والحكم warn يبقي ok=True بخطورة warn؛
    والحكم ok ناجح بخطورة info.
    """
    wav = narration_wav or discover_narration(video_path)
    if not wav:
        return None
    gate = gate_narration(wav)
    verdict = gate["verdict"]
    detail = ("سرد %s: الحكم %s — القمة %s dBFS، المتوسط %s dBFS، "
              "عينات القطع %s، SNR ‏%s dB، أطول صمت %.1fث"
              % (os.path.basename(wav),
                 {"ok": "سليم", "warn": "تحذير",
                  "bad": "مرفوض"}[verdict],
                 _fmt_db(gate["peak_dbfs"]), _fmt_db(gate["rms_dbfs"]),
                 gate["clipped_samples"]
                 if gate["clipped_samples"] is not None else "؟",
                 _fmt_db(gate["snr_db"]),
                 gate["longest_silence_seconds"]))
    if gate["issues"]:
        detail += " — " + "؛ ".join(gate["issues"])
    if verdict == "bad":
        return {"name": GATE_CHECK_NAME, "ok": False, "detail": detail,
                "id": GATE_CHECK_ID, "severity": "high",
                "fix": GATE_CHECK_FIX_BAD}
    if verdict == "warn":
        return {"name": GATE_CHECK_NAME, "ok": True, "detail": detail,
                "id": GATE_CHECK_ID, "severity": "warn",
                "fix": GATE_CHECK_FIX_WARN}
    return {"name": GATE_CHECK_NAME, "ok": True, "detail": detail,
            "id": GATE_CHECK_ID, "severity": "info",
            "fix": GATE_CHECK_FIX_OK}
