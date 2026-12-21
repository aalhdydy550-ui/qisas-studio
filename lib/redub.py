#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""إعادة دبلجة فيديو بسرد جديد مع فصل الصوت عن الموسيقى — جولة Mimvox.

نمط مسح رقم 4 (أُعيد بناؤه من الصفر داخل خط الاستوديو):
دبلجة فيديو بسرد جديد (للقناة الدرامية الإنجليزية المخططة)
مع بقاء الموسيقى الأصلية بمستواها الأصلي.

حدّ الصدق — اقرأ قبل الاستخدام:
-------------------------------
فصلٌ حقيقي لمسار صوتي مخلوط (Demucs وأمثاله) يحتاج نماذج
مدربة + GPU لا نملكهما — هذه الوحدة لا تفصل مسارًا مخلوطًا
أبدًا ولا تدّعي ذلك. المسار الصادق الوحيد هنا هو إعادة بناء
المزيج من المسارات المنفصلة (stems):

- الفيديو المصدر يجب أن يحمل بيانًا جانبيًا
  ``<الفيديو>.manifest.json`` (lib/manifest.py) يسجّل مساراته
  المنفصلة: ملف السرد الأصلي (WAV) تحت ``narration.file``
  (أو ``narration.path``)، وملف الموسيقى الأصلي (WAV) تحت
  ``music.file`` (أو ``music.path``) — مسارات مطلقة أو نسبية
  إلى مجلد الفيديو. تُقبل أيضًا ``extra.stems.narration``
  و``extra.stems.music`` بالصيغة نفسها.
- عندها يُعاد بناء المزيج بـffmpeg: مسار الفيديو يُنسخ دون
  إعادة ترميز (``-c:v copy``)، والسرد الجديد هو مسار الصوت،
  والموسيقى الأصلية تُبقى بمستواها الأصلي تمامًا (تُستخدم
  ملف الـstem نفسه بلا أي تغيير في الكسب).
- إن مُرّر ``music_wav`` صراحةً: يُمزج بمستوى الموسيقى
  الأصلية المقاس من الـstem المصدر (يُقاس RMS الـstem
  وRMS الملف الممرَّر ويُطبَّق الكسب الفرق)؛ وإن لم يوجد
  stem موسيقى أصلًا يُمزج بمستوى افتراضي موثق
  (``DEFAULT_MUSIC_RMS``) لا يُرفع عنه أبدًا.
- إن لم توجد مسارات/بيان (فيديو أجنبي أو مخلوط بالكامل):
  ترفض الوحدة رفضًا مهذبًا برسالة عربية واضحة (``RedubError``)
  — fail-closed: لا يُنتَج فيديو أبدًا والصوت القديم ما زال
  مسموعًا تحت الجديد. الاستثناء الوحيد: فيديو بلا أي مسار
  صوتي أصلًا (صامت) — فلا صوت قديم يُخشى بقاؤه، فيُقبل
  السرد الجديد (والموسيقى الممرَّرة صراحةً) مباشرةً.

لا تُضاف أي موسيقى جديدة هنا أبدًا: مسار الموسيقى إما
الـstem الأصلية بمستواها أو ملف ``music_wav`` الممرَّر
صراحةً بالمستوى المقاس — لا توليد ولا إضافة من عند الوحدة.
ولا يُحرَق أي نص على الشاشة: الفيديو يُنسخ كما هو.

التحقق بعد البناء (ffprobe): مدة الخرج ضمن ±0.5ث من المصدر،
وكودك الفيديو كما هو (نسخ بلا إعادة ترميز)، ومسار صوتي
موجود. أي فشل تحقق يرفع ``RedubError`` ولا يُبقي خرجًا
يُظن سليمًا.
"""
import json
import math
import os
import shutil
import subprocess

from lib import manifest as manifest_lib

DURATION_TOLERANCE = 0.5

# المستوى الافتراضي للموسيقى الممرَّرة صراحةً حين لا يوجد
# stem موسيقى مصدر يُقاس منه: RMS خطي 0.05 ≈ ‎-26 dBFS —
# خلفية هادئة تحت السرد، لا تُرفع عنه أبدًا.
DEFAULT_MUSIC_RMS = 0.05

NO_STEMS_MESSAGE = (
    "لا يمكن إعادة الدبلجة: الفيديو «{video}» بلا مسارات صوتية "
    "منفصلة (سرد أصلي + موسيقى) في بيانه الجانبي. إعادة الدبلجة "
    "تتطلب ملف السرد الأصلي وملف الموسيقى الأصلي منفصلين — فصل "
    "صوت مخلوط جاهز غير ممكن هنا، وأي محاولة ستُبقي الصوت القديم "
    "مسموعًا تحت الجديد. ولّد الفيديو من الاستوديو بمساراته أو "
    "أضف المسارات إلى بيانه الجانبي أولًا."
)


class RedubError(Exception):
    """خطأ إعادة دبلجة — رسالته عربية وموجَّهة للمستخدم."""


def _run(cmd, timeout=300):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, errors="replace",
                              timeout=timeout)
    except FileNotFoundError:
        raise RedubError("الأمر غير موجود: %s" % cmd[0])
    except subprocess.TimeoutExpired:
        raise RedubError("انتهت المهلة أثناء: %s" % " ".join(cmd[:3]))


def _require_ffmpeg():
    if shutil.which("ffmpeg") is None or shutil.which("ffprobe") is None:
        raise RedubError(
            "ffmpeg/ffprobe غير متوفرين على هذا الجهاز — إعادة "
            "الدبلجة تحتاجهما.")


def _ffprobe(path):
    """معلومات ffprobe JSON لملف: المدة وكودك الفيديو ووجود صوت."""
    proc = _run(["ffprobe", "-v", "error", "-show_format",
                 "-show_streams", "-of", "json", path], timeout=30)
    if proc.returncode != 0:
        raise RedubError(
            "تعذرت قراءة الملف عبر ffprobe: %s"
            % (proc.stderr or "").strip()[-200:])
    try:
        data = json.loads(proc.stdout or "{}")
    except ValueError:
        raise RedubError("مخرجات ffprobe ليست JSON صالحًا: %s" % path)
    fmt = data.get("format") or {}
    streams = data.get("streams") or []
    video = next((s for s in streams
                  if s.get("codec_type") == "video"), None)
    audio = next((s for s in streams
                  if s.get("codec_type") == "audio"), None)
    if video is None:
        raise RedubError("لا يوجد مسار فيديو في الملف: %s" % path)
    try:
        duration = float(fmt.get("duration") or 0)
    except (TypeError, ValueError):
        duration = 0.0
    return {"duration": duration,
            "video_codec": video.get("codec_name"),
            "width": int(video.get("width") or 0),
            "height": int(video.get("height") or 0),
            "has_audio": audio is not None}


def measure_rms(path):
    """RMS الخطي لملف صوتي عبر ffmpeg volumedetect.

    يرجع RMS خطيًا (0.0 للصمت). يرفع RedubError عند غياب
    الملف أو تعذر قراءته.
    """
    if not os.path.isfile(path):
        raise RedubError("ملف الصوت غير موجود: %s" % path)
    proc = _run(["ffmpeg", "-v", "info", "-i", path, "-vn", "-sn",
                 "-dn", "-af", "volumedetect", "-f", "null", "-"],
                timeout=120)
    mean_db = None
    for line in (proc.stderr or "").splitlines():
        if "mean_volume:" in line:
            value = line.split("mean_volume:", 1)[1].strip()
            value = value.split()[0]
            if value not in ("-inf", "inf"):
                try:
                    mean_db = float(value)
                except ValueError:
                    mean_db = None
    if mean_db is None:
        return 0.0
    return 10.0 ** (mean_db / 20.0)


def _stem_file(entry):
    """استخرج مسار ملف stem من حقل بيان: نص مباشر أو dict
    بمفتاح file/path. يرجع None إن لم يوجد."""
    if isinstance(entry, str):
        return entry or None
    if isinstance(entry, dict):
        for key in ("file", "path"):
            if entry.get(key):
                return entry[key]
    return None


def find_stems(video_path):
    """ابحث عن المسارات المنفصلة في البيان الجانبي للفيديو.

    يرجع {"narration": مسار|None, "music": مسار|None,
    "manifest_found": bool} — المسارات النسبية تُحلّ بالنسبة
    إلى مجلد الفيديو. لا يرفع عند غياب البيان (يرجع None).
    """
    video_path = os.path.abspath(os.path.expanduser(video_path))
    video_dir = os.path.dirname(video_path)
    manifest = manifest_lib.load_manifest(video_path)
    stems = {"narration": None, "music": None,
             "manifest_found": manifest is not None}
    if manifest is None:
        return stems
    narration = _stem_file((manifest.get("narration") or {}))
    music = _stem_file((manifest.get("music") or {}))
    extra_stems = manifest.get("extra") or {}
    if isinstance(extra_stems, dict):
        extra_stems = extra_stems.get("stems") or {}
    if narration is None and isinstance(extra_stems, dict):
        narration = _stem_file(extra_stems.get("narration"))
    if music is None and isinstance(extra_stems, dict):
        music = _stem_file(extra_stems.get("music"))
    for key, value in (("narration", narration), ("music", music)):
        if not value:
            continue
        candidate = value
        if not os.path.isabs(candidate):
            candidate = os.path.join(video_dir, candidate)
        stems[key] = os.path.abspath(candidate)
    return stems


def _gain_to_match(source_path, target_path):
    """كسب خطي يجعل target_path بمستوى RMS لـsource_path.

    يرجع None إن كان المستوى مطابقًا أصلًا (فرق < 0.1 dB)
    فيُستخدم الملف بلا فلتر كسب.
    """
    src_rms = measure_rms(source_path)
    tgt_rms = measure_rms(target_path)
    if src_rms <= 0 or tgt_rms <= 0:
        return None
    gain = src_rms / tgt_rms
    if abs(20.0 * math.log10(gain)) < 0.1:
        return None
    return gain


def _gain_to_default(target_path):
    """كسب خطي يجعل target_path عند DEFAULT_MUSIC_RMS."""
    tgt_rms = measure_rms(target_path)
    if tgt_rms <= 0:
        return None
    gain = DEFAULT_MUSIC_RMS / tgt_rms
    if abs(20.0 * math.log10(gain)) < 0.1:
        return None
    return gain


def verify_output(source_info, out_path):
    """تحقق من الخرج بـffprobe: المدة ±0.5ث، وكودك الفيديو
    كما هو، ومسار صوتي موجود. يرفع RedubError عند أي فشل."""
    info = _ffprobe(out_path)
    if abs(info["duration"] - source_info["duration"]) \
            > DURATION_TOLERANCE:
        raise RedubError(
            "مدة الخرج (%.2fث) تختلف عن المصدر (%.2fث) بأكثر من "
            "%.1fث — أُلغي الإخراج" % (
                info["duration"], source_info["duration"],
                DURATION_TOLERANCE))
    if info["video_codec"] != source_info["video_codec"]:
        raise RedubError(
            "كودك فيديو الخرج (%s) يختلف عن المصدر (%s) — كان "
            "يجب نسخ الفيديو دون إعادة ترميز"
            % (info["video_codec"], source_info["video_codec"]))
    if not info["has_audio"]:
        raise RedubError("الخرج بلا مسار صوتي: %s" % out_path)
    return info


def redub(video_path, new_narration_wav, music_wav=None, out_path=None):
    """أعد دبلجة فيديو بسرد جديد من مساراته المنفصلة.

    video_path: الفيديو المصدر (يُنسخ مسار فيديوه دون ترميز).
    new_narration_wav: السرد الجديد (WAV) — يحلّ محل السرد
        الأصلي بالكامل؛ الصوت القديم لا يظهر في الخرج أبدًا.
    music_wav: موسيقى تُمرَّر صراحةً (اختياري) — تُمزج بمستوى
        الـstem الموسيقي الأصلي المقاس، أو بالمستوى الافتراضي
        الموثق إن لم يوجد stem موسيقى. بلا هذا المعامل تُستخدم
        موسيقى الـstem الأصلية بمستواها إن وُجدت، وإلا خرج
        بلا موسيقى.
    out_path: ملف الخرج (الافتراضي: <الاسم>.redub.mp4 بجانب
        المصدر).

    يرجع مسار الخرج المطلق. يرفع RedubError (برسالة عربية)
    عند غياب المسارات/البيان، أو غياب أي ملف مدخل، أو فشل
    التحقق من الخرج.
    """
    _require_ffmpeg()
    video_path = os.path.abspath(os.path.expanduser(video_path))
    new_narration_wav = os.path.abspath(
        os.path.expanduser(new_narration_wav))
    if not os.path.isfile(video_path):
        raise RedubError("ملف الفيديو غير موجود: %s" % video_path)
    if not os.path.isfile(new_narration_wav):
        raise RedubError(
            "ملف السرد الجديد غير موجود: %s" % new_narration_wav)
    if music_wav is not None:
        music_wav = os.path.abspath(os.path.expanduser(music_wav))
        if not os.path.isfile(music_wav):
            raise RedubError(
                "ملف الموسيقى غير موجود: %s" % music_wav)
    if out_path is None:
        stem = os.path.splitext(video_path)[0]
        out_path = stem + ".redub.mp4"
    out_path = os.path.abspath(os.path.expanduser(out_path))
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)

    source_info = _ffprobe(video_path)
    duration = source_info["duration"]
    if duration <= 0:
        raise RedubError(
            "مدة الفيديو المصدر غير مقروءة: %s" % video_path)

    stems = find_stems(video_path)
    if source_info["has_audio"]:
        narration_stem = stems["narration"]
        if narration_stem is None:
            raise RedubError(
                NO_STEMS_MESSAGE.format(video=os.path.basename(video_path)))
        if not os.path.isfile(narration_stem):
            raise RedubError(
                "بيان الفيديو يسجّل سردًا أصليًا غير موجود على القرص: "
                "%s — أصلح البيان أو ولّد الفيديو بمساراته أولًا."
                % narration_stem)
    music_stem = stems["music"]
    if music_stem is not None and not os.path.isfile(music_stem):
        raise RedubError(
            "بيان الفيديو يسجّل موسيقى أصلية غير موجودة على القرص: "
            "%s — أصلح البيان أو ولّد الفيديو بمساراته أولًا."
            % music_stem)

    # -- اختيار مسار الموسيقى والكسب (لا إضافة موسيقى أبدًا) --
    music_input = None
    music_gain = None
    if music_wav is not None:
        music_input = music_wav
        if music_stem is not None:
            music_gain = _gain_to_match(music_stem, music_wav)
        else:
            music_gain = _gain_to_default(music_wav)
    elif music_stem is not None:
        music_input = music_stem
        music_gain = None  # الـstem نفسه: مستواه الأصلي بلا كسب

    # -- بناء المزيج: الفيديو منسوخ، والسرد الجديد + الموسيقى --
    dur = "%.3f" % duration
    cmd = ["ffmpeg", "-y", "-v", "error",
           "-i", video_path,
           "-i", new_narration_wav]
    if music_input is not None:
        cmd += ["-stream_loop", "-1", "-i", music_input]
    filt = ("[1:a]aresample=48000,atrim=0:{d},"
            "apad=whole_dur={d}[n]").format(d=dur)
    if music_input is not None:
        vol = ""
        if music_gain is not None:
            vol = ",volume=%.6f" % music_gain
        filt += (";[2:a]aresample=48000{vol},atrim=0:{d},"
                 "apad=whole_dur={d}[m];"
                 "[n][m]amix=inputs=2:duration=first:"
                 "normalize=0[a]").format(vol=vol, d=dur)
        audio_map = "[a]"
    else:
        audio_map = "[n]"
    cmd += ["-filter_complex", filt,
            "-map", "0:v", "-map", audio_map,
            "-c:v", "copy", "-c:a", "aac", "-b:a", "128k",
            "-t", dur, out_path]
    proc = _run(cmd, timeout=600)
    if proc.returncode != 0:
        raise RedubError(
            "فشل ffmpeg أثناء بناء المزيج: %s"
            % (proc.stderr or "").strip()[-300:])
    if not os.path.isfile(out_path):
        raise RedubError("لم يُنتَج ملف الخرج: %s" % out_path)

    verify_output(source_info, out_path)
    print("أُعيدت الدبلجة: %s (فيديو منسوخ بلا إعادة ترميز، "
          "سرد جديد%s)" % (
              out_path,
              " + موسيقى بمستواها الأصلي" if music_input else ""))
    return out_path
