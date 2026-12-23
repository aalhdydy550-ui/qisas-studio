#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""فحص جودة الصوت قبل النشر — جهارة وقمة وقصّ وصمت طويل.

يكمل ``lib.audio_profile`` (معايرة سرد Piper: -18 LUFS ±2)
بفحص للمزيج النهائي (راوٍ + موسيقى مولّدة محليًا منذ قرار
2026-12-13): يقيس عبر ffmpeg وحده — loudnorm للجهارة والقمة
الحقيقية، volumedetect للمتوسط والأقصى، silencedetect للصمت
الطويل — ويحكم بثلاث درجات:

- **رفض** (خلل واضح لا يُنشر): قصّ فعلي (قمة حقيقية فوق
  +0.5 dBTP)، جهارة شبه صامتة (أقل من -40 LUFS)، أو صمت
  داخلي ≥6 ثوانٍ.
- **تحذير** (يُبلَّغ ولا يمنع): جهارة خارج -21..-15 LUFS،
  قمة فوق -1 dBTP (خطر قصّ عند إعادة الترميز)، صمت ≥2.5ث.
- **غير مقاس**: غياب ffmpeg أو تعذّر القياس يرجع ``ok=None``
  بتحذير صريح — لا يكسر خط النشر ولا يدّعي سلامة.

موصول في ``lib.check.run_checks`` كحقل ``audio_qc`` وحكمُه
الرافض وحده يدخل ``passed`` (نفس اتفاق الإيقاع/المقروئية
للتحذيرات).
"""
import json
import os
import re
import subprocess

# عتبات المزيج النهائي — أوسع من معايرة السرد الخام
# (audio_profile: -18±2) لأن الموسيقى تحت الراوي ترفع
# الجهارة قليلًا؛ الرفض للخلل الواضح فقط.
LUFS_WARN_LOW = -21.0
LUFS_WARN_HIGH = -15.0
LUFS_REJECT_LOW = -40.0
PEAK_WARN_DBTP = -1.0
PEAK_REJECT_DBTP = 0.5
SILENCE_WARN_SECONDS = 2.5
SILENCE_REJECT_SECONDS = 6.0
SILENCE_NOISE_DB = -40


def eval_audio_qc(loudness_lufs=None, true_peak_dbtp=None,
                  mean_db=None, max_db=None, long_silences=None):
    """احكم على مقاييس صوت (دالة خالصة).

    long_silences: قائمة مدد صمت داخلي بالثواني.
    يرجع {"ok": True/False/None, "level": "ok"/"warn"/"reject"/
    "unmeasured", "checks": [{name, ok, severity, detail}]}.
    """
    checks = []

    def _add(name, ok, severity, detail):
        checks.append({"name": name, "ok": ok,
                       "severity": severity, "detail": detail})

    if loudness_lufs is None:
        _add("جهارة المزيج", None, "warn",
             "غير مقاسة — تعذّر قياس LUFS")
    elif loudness_lufs < LUFS_REJECT_LOW:
        _add("جهارة المزيج", False, "reject",
             "%.1f LUFS — شبه صامت؛ أعد إنتاج الصوت أو طبّع "
             "الجهارة إلى نحو -18 LUFS" % loudness_lufs)
    elif LUFS_WARN_LOW <= loudness_lufs <= LUFS_WARN_HIGH:
        _add("جهارة المزيج", True, "info",
             "%.1f LUFS — ضمن %.0f..%.0f"
             % (loudness_lufs, LUFS_WARN_LOW, LUFS_WARN_HIGH))
    else:
        _add("جهارة المزيج", True, "warn",
             "%.1f LUFS — خارج %.0f..%.0f؛ راجع مستوى الراوي "
             "والموسيقى" % (loudness_lufs, LUFS_WARN_LOW,
                            LUFS_WARN_HIGH))

    if true_peak_dbtp is None:
        _add("القمة والقصّ", None, "warn",
             "غير مقاسة — تعذّر قياس القمة الحقيقية")
    elif true_peak_dbtp > PEAK_REJECT_DBTP:
        _add("القمة والقصّ", False, "reject",
             "%.1f dBTP — قصّ فعلي (clipping)؛ اخفض مستوى "
             "المزيج وأعد الريندر" % true_peak_dbtp)
    elif true_peak_dbtp > PEAK_WARN_DBTP:
        _add("القمة والقصّ", True, "warn",
             "%.1f dBTP — فوق %.1f؛ خطر قصّ عند إعادة ترميز "
             "المنصة" % (true_peak_dbtp, PEAK_WARN_DBTP))
    else:
        _add("القمة والقصّ", True, "info",
             "%.1f dBTP — ضمن ≤ %.1f"
             % (true_peak_dbtp, PEAK_WARN_DBTP))

    silences = long_silences or []
    longest = max(silences) if silences else 0.0
    if long_silences is None:
        _add("الصمت الطويل", None, "warn",
             "غير مقاس — تعذّر مسح الصمت")
    elif longest >= SILENCE_REJECT_SECONDS:
        _add("الصمت الطويل", False, "reject",
             "صمت داخلي %.1fث — فراغ ميت في منتصف الفيديو؛ "
             "أعد الدمج" % longest)
    elif longest >= SILENCE_WARN_SECONDS:
        _add("الصمت الطويل", True, "warn",
             "صمت داخلي %.1fث — راجع فواصل المشاهد" % longest)
    else:
        _add("الصمت الطويل", True, "info",
             "أطول صمت داخلي %.1fث" % longest)

    if any(c["severity"] == "reject" for c in checks):
        level, ok = "reject", False
    elif all(c["ok"] is None for c in checks):
        level, ok = "unmeasured", None
    elif any(c["severity"] == "warn" for c in checks):
        level, ok = "warn", True
    else:
        level, ok = "ok", True
    return {"ok": ok, "level": level, "checks": checks,
            "loudness_lufs": loudness_lufs,
            "true_peak_dbtp": true_peak_dbtp,
            "mean_db": mean_db, "max_db": max_db,
            "longest_silence_seconds": round(longest, 2)}


def _run_ffmpeg(args, timeout=600):
    """شغّل ffmpeg؛ يرجع stderr أو None عند غياب الأداة."""
    try:
        proc = subprocess.run(["ffmpeg", "-v", "info"] + args,
                              capture_output=True, text=True, errors="replace",
                              timeout=timeout)
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return None
    return proc.stderr or ""


def measure_audio_qc(path, duration=None):
    """قِس واحكم على صوت ملف (فيديو أو صوت).

    غياب الملف يرفع ValueError برسالة عربية؛ غياب ffmpeg
    يرجع حكم «غير مقاس» بلا كسر الخط.
    """
    path = os.path.abspath(os.path.expanduser(path))
    if not os.path.isfile(path):
        raise ValueError("ملف الصوت/الفيديو غير موجود: %s" % path)

    # تمريرة ffmpeg واحدة بثلاثة فروع (asplit): loudnorm +
    # volumedetect + silencedetect — ثلاث تمريرات منفصلة
    # كلفت ~24ث لفيديو 58ث، والواحدة ~3ث.
    loudness = peak = mean_db = max_db = None
    silences = None
    graph = ("[0:a]asplit=3[a][b][c];"
             "[a]loudnorm=print_format=json[la];"
             "[b]volumedetect[lb];"
             "[c]silencedetect=noise=%ddB:d=%.1f[lc]"
             % (SILENCE_NOISE_DB, SILENCE_WARN_SECONDS))
    out = _run_ffmpeg(["-i", path, "-filter_complex", graph,
                       "-map", "[la]", "-map", "[lb]",
                       "-map", "[lc]", "-f", "null", "-"])
    if out is not None:
        match = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", out,
                          re.DOTALL)
        if match:
            try:
                data = json.loads(match.group(0))
                loudness = float(data.get("input_i"))
                peak = float(data.get("input_tp"))
            except (TypeError, ValueError):
                loudness = peak = None
        m = re.search(r"mean_volume:\s*(-?[0-9.]+) dB", out)
        x = re.search(r"max_volume:\s*(-?[0-9.]+) dB", out)
        mean_db = float(m.group(1)) if m else None
        max_db = float(x.group(1)) if x else None
        # بلا مسار صوتي يفشل الرسم كله: يبقى كل شيء غير
        # مقاس (تحذير) — فحص «الصوت» الأساسي يرفض أصلًا.
        if loudness is not None or mean_db is not None:
            silences = []
        starts = [float(v) for v in
                  re.findall(r"silence_start:\s*([0-9.]+)", out)]
        ends = [(float(e), float(d)) for e, d in re.findall(
            r"silence_end:\s*([0-9.]+)\s*\|\s*"
            r"silence_duration:\s*([0-9.]+)", out)]
        for (end, dur), start in zip(ends, starts):
            # صمت البداية/النهاية مقدمة وخاتمة لا فراغ داخلي.
            if start <= 0.05:
                continue
            if duration and end >= duration - 0.05:
                continue
            if silences is not None:
                silences.append(dur)

    result = eval_audio_qc(loudness_lufs=loudness,
                           true_peak_dbtp=peak,
                           mean_db=mean_db, max_db=max_db,
                           long_silences=silences)
    result["path"] = path
    return result


# --- استقبال تسجيل عمر مقاس لا معدِّل + بريست مسمى (23 ديسمبر) ---
_LOSSLESS = {"wav", "flac", "aiff", "pcm_s16le", "pcm_s24le"}
_LOSSY = {"mp3", "aac", "opus", "vorbis", "amr", "m4a", "ogg"}

# بريستات مسماة بمعاملات للموسيقى/المؤثرات فقط — لا الراوي أبدًا؛
# صوت عمر الأصلي المطابق لا يُعدَّل ولا يُعاد ترميزه بهذه البريستات.
AUDIO_PRESETS = {
    "music-under-narrator": {"target_db": -26.0, "applies_to": "music"},
    "sfx-sparse-low": {"target_db": -30.0, "applies_to": "sfx"},
    "listening-room-ab": {"target_db": -26.0, "applies_to": "music+sfx"},
}


def eval_intake(codec=None, silence_ratio=None, noise_floor_db=None,
                peak_db=None):
    """حكم استقبال تسجيل: قبول أو طلب إعادة، بلا أي تعديل."""
    fmt = ("lossless" if codec in _LOSSLESS else
           "lossy" if codec in _LOSSY else "unknown")
    reasons = []
    if silence_ratio is not None and silence_ratio > 0.45:
        reasons.append("سكوت %.0f%% من التسجيل" % (silence_ratio * 100))
    if noise_floor_db is not None and noise_floor_db > -35.0:
        reasons.append("أرضية ضوضاء عالية %.0f dB" % noise_floor_db)
    if peak_db is not None and peak_db > -0.3:
        reasons.append("ذروة قريبة من القصّ %.1f dB" % peak_db)
    return {"ok": not reasons, "format": fmt, "codec": codec,
            "silence_ratio": silence_ratio,
            "noise_floor_db": noise_floor_db, "peak_db": peak_db,
            "decision": "قبول" if not reasons else "طلب إعادة تسجيل",
            "reasons": reasons, "modified": False}


def intake_report(path):
    """قياس استقبال ملف صوت عبر ffprobe/ffmpeg — قراءة فقط."""
    codec = None
    try:
        proc = subprocess.run(
            ["ffprobe", "-v", "error", "-select_streams", "a:0",
             "-show_entries", "stream=codec_name",
             "-of", "json", path],
            capture_output=True, timeout=60)
        streams = json.loads(proc.stdout.decode("utf-8") or "{}").get("streams") or []
        if streams:
            codec = streams[0].get("codec_name")
    except (FileNotFoundError, subprocess.TimeoutExpired,
            ValueError, UnicodeDecodeError):
        codec = None
    measured = measure_audio_qc(path)
    silences = measured.get("longest_silence_seconds")
    return eval_intake(codec=codec, peak_db=measured.get("max_db")) | {
        "path": path, "loudness_lufs": measured.get("loudness_lufs"),
        "longest_silence_seconds": silences}


def preset_before_after(name, before_lufs, after_lufs):
    """مقياس قبل/بعد لبريست مسمى — للموسيقى/المؤثرات فقط."""
    preset = AUDIO_PRESETS.get(name)
    if preset is None:
        return {"ok": False, "detail": "بريست غير معروف: %s" % name}
    return {"ok": True, "preset": name, "params": preset,
            "before_lufs": before_lufs, "after_lufs": after_lufs,
            "delta": None if before_lufs is None or after_lufs is None
            else round(after_lufs - before_lufs, 2),
            "narrator_touched": False}
