#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""فحص جودة قبل النشر — `studio.py check --video FILE`.

يفحص فيديوًا جاهزًا قبل رفعه ويطبع تقريرًا عربيًا PASS/FAIL
لكل فحص، ويرجع كود خروج غير صفري عند أي فشل:

  1. المدة: 50–60 ثانية للعمودي اليومي، أو 60–100 ثانية
     للشورت المقطوع من فيديو طويل، أو 4–12 دقيقة للأفقي الطويل
     (الهدف الإنتاجي 8–12 دقيقة في lib.long_video، لكن منتجات
     long-video الفعلية اليومية ~4:40–6:35 — قياس 2026-12-16
     على ملفات ~/workspace/videos/long-video-2026-12-*.mp4:
     ‏279.9–395.4ث، وأقدمها 479.3ث — فالبوابة تقبل الواقع
     ‏240–720ث ولا تخلط الهدف الطموح بشرط القبول).
  2. الصمت عند فواصل المشاهد: أي صمت شبه كامل ≥1 ثانية في
     منتصف الفيديو يُبلَّغ (فكرة من تجربة ViralForge 2026-11-21:
     مقاطع Veo تترك ~ثانيتين صمت عند كل فاصل مشهد). صمت البداية
     والنهاية (مقدمة/خاتمة) لا يُحتسب.
  3. الصوت: وجود مسار صوتي ومستوى معقول (أقصى ≥ -25 ديسيبل،
     ومتوسط ≥ -40 ديسيبل).
  4. المقاس: 720×1280 عمودي (أو 1280×720 للطويل).
  5. الشعار: شارة «قصص وعبر» الذهبية أعلى اليمين — تُفحص
     بكسلات المنطقة العلوية اليمنى في إطارين (بداية ومنتصف)؛
     الشارة ثابتة في كل الإطارات فلا بد أن تظهر في الإطارين
     معًا (مشهد ذهبي عابر في إطار واحد لا يكفي).
  6. النص والمنطقة الآمنة (`qa_safe_area`): على إطارات فعلية
     (25% و50% و75% من المدة، أو منتصفات عبارات ASS عند
     وجود ملف ASS بجانب الفيديو): لا نص في الثلث العلوي،
     والنص الظاهر داخل هوامش 5% من كل جهة ولا يلامس حافة
     الإطار، والشعار (إن وُجد) داخل موضعه أعلى اليمين ولا
     يغطي نصًا. الكشف البكسلي إرشادي — انظر docstring في
     `qa_safe_area` للحدود.

إضافة (جولة v0.1.55): مقروئية الكابشن — سرعة قراءة عبارات
ملف ASS الشقيق (حرف/ثانية، عبر `lib.caption_readability`).
معلومة تحذيرية فقط في التقرير (`caption_readability`)، ليست
فحص PASS/FAIL سابعًا ولا تؤثر في `passed` أو كود الخروج
أبدًا؛ والعبارة الوامضة (>17 حرف/ث) تُذكر بنصها وسرعتها.
بلا ملف ASS شقيق يُتخطى الفحص بصمت.

إضافة (جولة v0.1.69 — عيب H1): الإيقاع — أزمنة القطع عبر
`dna.detect_cuts` (قطعة/10ث + أطول فجوة + فترات ثابتة).
معلومة تحذيرية فقط في التقرير (`pacing`)، ليست فحصًا سابعًا
ولا تؤثر في `passed` أو كود الخروج أبدًا — عتبة 3.3 قطعة/10ث
أسرع من إيقاع الإنتاج الفعلي (قياس حي على تراث ح1: 0.87
قطعة/10ث، أطول فجوة 11.9ث). تعذّر القياس يرجع
`{"ok": None, ...}` لا استثناء.

يُستخدم أيضًا كفحص مسبق افتراضي في `studio.py publish`
(مع --skip-check للتجاوز).

إضافة (تحسينات UX — بندا 2 و3): مؤشر تقدم على stderr
(`lib.progress`، يُعطَّل مع --json/غير الطرفية/البيئة)
وكاش نتيجة ببصمة ملف خارج المستودع (`lib.check_cache`)
ووضع سريع `quick=True` يتخطى الفحوصات الاستشارية
المكلفة (الإيقاع وجودة الصوت والتشابه) مع إبقاء
الفحوصات الستة الأساسية كاملة — انظر `run_checks`.
"""
import json
import os
import re
import subprocess
import tempfile

from lib import errors as errors_lib

SILENCE_NOISE_DB = -40
SILENCE_MIN_SECONDS = 1.0
# الفيديو الطويل: بطاقات عناوين الفصول حتى 3 ثوانٍ، فلا يُرفض
# إلا صمت أطول من 4 ثوانٍ.
LONG_SILENCE_FAIL_SECONDS = 4.0
VERTICAL_DURATION = (50.0, 60.0)
# الشورت المقطوع من فيديو طويل (60–100ث) — نطاق مستقل عن
# الشورت اليومي؛ يُفحص به فقط مع cut_mode (أمر check --cut).
CUT_VERTICAL_DURATION = (60.0, 100.0)
# نطاق قبول الأفقي الطويل (لا الهدف): الهدف 480–720ث في
# lib.long_video.TARGET_* ويبقى تنبيهًا في cmd_long_video، لكن
# المنتجات الفعلية اليومية أقصر (279.9–395.4ث في ديسمبر 2026،
# و479.3ث في 30 نوفمبر — قياس ffprobe 2026-12-16) فكانت البوابة
# ترفض منتجًا سليمًا ~4:40. الحد الأدنى 240ث = دقيقة كاملة تحت
# أقصر منتج فعلي (279.9ث) بهامش، وما زال بعيدًا عن الشورت
# المقطوع (≤100ث) فلا يبتلع صيغة أخرى؛ والأعلى 720ث = سقف الهدف.
LONG_DURATION = (240.0, 720.0)
VERTICAL_SIZE = (720, 1280)
LONG_SIZE = (1280, 720)
MAX_VOLUME_MIN_DB = -25.0
MEAN_VOLUME_MIN_DB = -40.0
# الشارة 110 بكسل + هامش 20 أعلى اليمين؛ نفحص منطقة أوسع قليلًا
# (140×140) تحسبًا لاختلاف بسيط في الموضع.
LOGO_REGION = 140
LOGO_MIN_GOLD_PIXELS = 300

# --- فحص النص والمنطقة الآمنة (qa_safe_area — جولة v0.1.39) ---
QA_NAME = "النص والمنطقة الآمنة"
QA_SAFE_MARGIN = 0.05      # هوامش المنطقة الآمنة من كل جهة
# موضع الكابشن المعتمد 2026-12-18 («احسن»): الحافة السفلى
# عند 85.16% من الارتفاع = MarginV ‏190 عند 1280. الحد
# القديم 5% كان يقبل MarginV ‏64 (حافة عند 95% ملاصقة
# لواجهة المنصات) — لم يعد مقبولًا.
QA_CAPTION_BOTTOM_FRACTION = 1.0 - 190.0 / 1280.0
QA_CAPTION_MIN_MARGIN_V_FRACTION = 190.0 / 1280.0
QA_TOP_FRACTION = 1.0 / 3.0  # الثلث العلوي — بلا نص أبدًا
QA_LOGO_CORNER = 160       # صندوق زاوية الشعار أعلى اليمين
QA_MIN_BAND_HEIGHT = 10    # شريط نصي أقصر من هذا خط أفقي في المشهد
QA_MAX_BAND_HEIGHT = 70    # وأطول من هذا منطقة مشهد مزدحمة
QA_MIN_BAND_DENSITY = 0.08  # متوسط كثافة الحواف داخل الشريط
QA_MIN_BAND_WIDTH = 0.35   # الشريط النصي يمتد على ≥35% من العرض
QA_MIN_BRIGHT_FRACTION = 0.02  # نص ساطع (حشوة بيضاء) داخل الشريط
QA_EDGE_THRESHOLD = 40     # عتبة تدرج البكسل لحافة
QA_ROW_DENSITY = 0.05      # عتبة كثافة الصف لبدء شريط
QA_BRIGHT_THRESHOLD = 230  # بكسل «ساطع» (حشوة حرف أبيض)
QA_LOGO_MIN_SIZE = 30      # شارة أصغر من هذا ليست شارة
QA_LOGO_MAX_SIZE = 150     # وأكبر من هذا ذهبي مشهد منتشر
QA_LOGO_MIN_DENSITY = 0.5  # كثافة الذهب داخل صندوق الشارة
QA_EDGE_TOLERANCE_PX = 2   # لمس الحافة = مقصوص


class CheckError(Exception):
    """خطأ في فحص الفيديو (رسالته عربية)."""


# قالب نتائج الفحص (جولة الأنماط W8 — نمط semsec §4(3)):
# كل فحص يحمل معرّفًا ثابتًا وخطورة ورسالة إصلاح — تُضاف
# كحقول جديدة في run_checks دون تغيير أي حكم فحص قائم.
# الاسم ← (المعرّف، رسالة الإصلاح عند الفشل).
_CHECK_META = {
    "المدة": ("CHK-DUR-001",
              "أعد إنتاج الفيديو بمدة 50–60 ثانية (عمودي يومي) أو "
              "60–100 ثانية (شورت مقطوع من فيديو طويل) أو 4–12 "
              "دقيقة (طويل) ثم أعد الفحص."),
    "الصمت عند الفواصل": ("CHK-SIL-002",
                          "أعد دمج/توليد المقطع: أزل الصمت عند فاصل "
                          "المشهد ثم أعد الفحص."),
    "الصوت": ("CHK-AUD-003",
              "أعد إنتاج الصوت بمستوى أعلى (أقصى ≥ -25 ديسيبل "
              "ومتوسط ≥ -40 ديسيبل) أو أضف مسارًا صوتيًا ثم أعد "
              "الفحص."),
    "المقاس": ("CHK-SIZE-004",
               "أعد الريندر بالمقاس الصحيح 720×1280 (عمودي) أو "
               "1280×720 (طويل)."),
    "شعار الصفحة": ("CHK-LOGO-005",
                    "أعد الريندر مع شارة «قصص وعبر» الذهبية أعلى "
                    "اليمين في كل الإطارات."),
    QA_NAME: ("CHK-SAFE-006",
              "انقل الكتابة إلى أسفل الشاشة داخل هوامش 5% وأبعدها "
              "عن الشارة، أو صحّح هوامش ASS (MarginL/MarginR "
              "وMarginV ‏190 عند 1280 — حافة سفلى 85.16%) ثم "
              "أعد الفحص."),
}


def _check_result(name, ok, detail):
    """غلّف نتيجة فحص بالقالب: {"name", "ok", "detail",
    "id", "severity", "fix"} — الفاشل خطورته high ومعه رسالة
    إصلاح؛ والناجح خطورته info ولا إجراء عليه."""
    fid, fix = _CHECK_META[name]
    return {"name": name, "ok": ok, "detail": detail,
            "id": fid,
            "severity": "high" if not ok else "info",
            "fix": fix if not ok else "لا إجراء مطلوب — الفحص ناجح."}


def _run(cmd, timeout=300):
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, errors="replace",
                              timeout=timeout)
    except FileNotFoundError:
        raise CheckError("الأمر غير موجود: %s" % cmd[0])
    except subprocess.TimeoutExpired:
        raise CheckError("انتهت المهلة أثناء: %s" % " ".join(cmd[:3]))
    return proc


def probe(path):
    """اقرأ مدة الفيديو وأبعاده ومساراته عبر ffprobe.

    يرجع {"duration", "width", "height", "has_audio"}. يرفع
    CheckError إن لم يكن الملف فيديو صالحًا.
    """
    if not os.path.isfile(path):
        raise CheckError("ملف الفيديو غير موجود: %s" % path)
    proc = _run(["ffprobe", "-v", "error", "-show_format",
                 "-show_streams", "-of", "json", path], timeout=30)
    if proc.returncode != 0:
        raw = (proc.stderr or "").strip()[-300:]
        msg = "تعذر قراءة الفيديو عبر ffprobe: %s" % raw
        if raw:
            # stderr الخام من ffprobe إنجليزي غالبًا — ألحق
            # ترجمته العربية (lib.errors) دون حذف الأصل.
            msg += "\n" + errors_lib.explain_error_text(raw, "ffmpeg")
        raise CheckError(msg)
    try:
        data = json.loads(proc.stdout or "{}")
    except ValueError:
        raise CheckError("مخرجات ffprobe ليست JSON صالحًا")
    fmt = data.get("format") or {}
    streams = data.get("streams") or []
    video = next((s for s in streams if s.get("codec_type") == "video"),
                 None)
    audio = next((s for s in streams if s.get("codec_type") == "audio"),
                 None)
    if video is None:
        raise CheckError("لا يوجد مسار فيديو في الملف: %s" % path)
    try:
        duration = float(fmt.get("duration") or 0)
    except (TypeError, ValueError):
        duration = 0.0
    if duration <= 0:
        raise CheckError("مدة الفيديو غير مقروءة في: %s" % path)
    return {"duration": duration,
            "width": int(video.get("width") or 0),
            "height": int(video.get("height") or 0),
            "has_audio": audio is not None}


def _probe_image_size(path):
    """أبعاد صورة عبر ffprobe (ffprobe يقرأ الصور).

    يرجع (العرض، الارتفاع). يرفع CheckError عند غياب الملف
    أو تعذر قراءته.
    """
    if not os.path.isfile(path):
        raise CheckError("صورة الأفاتار غير موجودة: %s" % path)
    proc = _run(["ffprobe", "-v", "error", "-show_streams",
                 "-of", "json", path], timeout=30)
    if proc.returncode != 0:
        raise CheckError("تعذرت قراءة الصورة عبر ffprobe: %s" % path)
    try:
        data = json.loads(proc.stdout or "{}")
    except ValueError:
        raise CheckError("مخرجات ffprobe ليست JSON صالحًا")
    streams = data.get("streams") or []
    video = next((s for s in streams if s.get("codec_type") == "video"),
                 None)
    if video is None or not video.get("width"):
        raise CheckError("تعذرت قراءة أبعاد الصورة: %s" % path)
    return int(video.get("width")), int(video.get("height"))


# سياسات نسبة أبعاد الأفاتار (نفس مجموعة avatar_settings).
AVATAR_ASPECT_POLICIES = ("native", "crop", "pad", "rotate")
# حد فرق النسبة في سياسة native.
_AVATAR_ASPECT_TOLERANCE = 0.02


def check_avatar_aspect(video_path, image_path, policy="native"):
    """قارن نسبة أبعاد الفيديو بنسبة صورة الأفاتار (جولة v0.1.38 §7).

    يرجع {"level": "ok"|"warn", "detail": str}:
    - native: تحذير إن |نسبة الفيديو − نسبة الصورة| > 0.02.
    - crop: سليم إن كان الفيديو 720×1280 وإلا تحذير.
    - pad: تحذير دائم (سياسة مرفوضة للخط).
    - rotate: تحذير إن كان الفيديو أفقيًا.
    كل النتائج تحذيرات — لا فشل أبدًا. صورة مفقودة →
    CheckError.
    """
    if policy not in AVATAR_ASPECT_POLICIES:
        raise CheckError("سياسة أبعاد غير معروفة: %s" % (policy,))
    info = probe(video_path)
    width, height = info["width"], info["height"]
    img_w, img_h = _probe_image_size(image_path)
    video_ratio = width / height if height else 0.0
    image_ratio = img_w / img_h if img_h else 0.0
    if policy == "pad":
        return {"level": "warn",
                "detail": "سياسة pad مرفوضة للخط — الأشرطة "
                          "الجانبية تشبه أشرطة Veo السوداء"}
    if policy == "crop":
        if (width, height) == VERTICAL_SIZE:
            return {"level": "ok",
                    "detail": "الفيديو 720×1280 — سليم لسياسة crop"}
        return {"level": "warn",
                "detail": "الفيديو %d×%d وليس 720×1280 — "
                          "سياسة crop" % (width, height)}
    if policy == "rotate":
        if width > height:
            return {"level": "warn",
                    "detail": "الفيديو أفقي (%d×%d) — سياسة rotate"
                              % (width, height)}
        return {"level": "ok",
                "detail": "الفيديو عمودي — سليم لسياسة rotate"}
    # native
    if abs(video_ratio - image_ratio) > _AVATAR_ASPECT_TOLERANCE:
        return {"level": "warn",
                "detail": "نسبة الفيديو (%.4f) تختلف عن نسبة "
                          "الصورة (%.4f) — السياسة native"
                          % (video_ratio, image_ratio)}
    return {"level": "ok",
            "detail": "نسبة الفيديو (%.4f) تطابق نسبة الصورة "
                      "(%.4f)" % (video_ratio, image_ratio)}


def detect_silences(path, noise_db=SILENCE_NOISE_DB,
                    min_seconds=SILENCE_MIN_SECONDS):
    """كشف فترات الصمت عبر ffmpeg silencedetect.

    يرجع قائمة (بداية، نهاية، مدة) لكل صمت ≥ min_seconds عند
    عتبة noise_db. صمت بلا نهاية مسجلة يُغلق عند مدة الفيديو.
    """
    # -vn: بلا فك ترميز الفيديو أصلًا (قياس 2026-12-14 على
    # فيديو حقيقي 57ث: 5.6ث ← 0.17ث بنفس النتيجة حرفيًا).
    proc = _run(["ffmpeg", "-v", "info", "-i", path, "-vn", "-af",
                 "silencedetect=noise=%ddB:d=%s" % (noise_db, min_seconds),
                 "-f", "null", "-"], timeout=600)
    return _parse_silences(proc.stderr or "")


def _parse_silences(out):
    """حلّل مخرجات silencedetect: [(بداية، نهاية، مدة)]."""
    starts = [float(m) for m in
              re.findall(r"silence_start: ([0-9.]+)", out)]
    ends = [(float(a), float(b)) for a, b in
            re.findall(r"silence_end: ([0-9.]+) \| silence_duration: "
                       r"([0-9.]+)", out)]
    silences = []
    for i, start in enumerate(starts):
        if i < len(ends):
            end, dur = ends[i]
        else:
            end, dur = None, None
        silences.append((start, end, dur))
    return silences


def audio_levels(path):
    """مستوى الصوت عبر volumedetect: (متوسط، أقصى) بالديسيبل.

    يرجع (None, None) إن تعذرت القراءة (بلا صوت أصلًا).
    """
    proc = _run(["ffmpeg", "-v", "info", "-i", path, "-vn", "-af",
                 "volumedetect", "-f", "null", "-"], timeout=600)
    return _parse_levels(proc.stderr or "")


def _parse_levels(out):
    """حلّل مخرجات volumedetect: (متوسط، أقصى) أو (None, None)."""
    mean = re.search(r"mean_volume: (-?[0-9.]+|-inf) dB", out)
    maxv = re.search(r"max_volume: (-?[0-9.]+|-inf) dB", out)
    if not mean or not maxv:
        return None, None

    def _db(text):
        return None if text == "-inf" else float(text)

    return _db(mean.group(1)), _db(maxv.group(1))


def _silences_and_levels(path):
    """الصمت ومستوى الصوت في تمريرة ffmpeg واحدة (-vn).

    نفس نتيجتي `detect_silences` + `audio_levels` تمامًا
    بنصف التمريرات (تحسينات UX — بند 3). بلا مسار صوتي
    يرجع ([], (None, None)) كما تفعل الدالتان منفصلتين.
    """
    proc = _run(["ffmpeg", "-v", "info", "-i", path, "-vn", "-af",
                 "silencedetect=noise=%ddB:d=%s,volumedetect"
                 % (SILENCE_NOISE_DB, SILENCE_MIN_SECONDS),
                 "-f", "null", "-"], timeout=600)
    out = proc.stderr or ""
    return _parse_silences(out), _parse_levels(out)


def extract_frame(path, seconds, out_path):
    """استخرج إطارًا واحدًا عند ثانية معينة كصورة PNG."""
    proc = _run(["ffmpeg", "-v", "error", "-ss", str(seconds),
                 "-i", path, "-frames:v", "1", "-y", out_path],
                timeout=60)
    if proc.returncode != 0 or not os.path.isfile(out_path):
        raise CheckError("تعذر استخراج إطار عند %.1f ثانية" % seconds)


def sample_video(path, out_dir, allow_write=False):
    """عيّنة سلوكية من فيديو (جولة v0.1.37 — مقترح tinker رقم 6).

    يستخرج 3 لقطات (25% و50% و75% من المدة) + معاينة 3 ثوانٍ
    تبدأ عند 25% من المدة، في `out_dir` (المقصود:
    runs/samples/<اسم الفيديو>/). يرجع قاموسًا بالمسارات.
    يرفع CheckError عند أي فشل — المتصل يقرر إن كان تحذيرًا.

    قراءة فقط افتراضيًا (أمر المستخدم 2026-12-14 «اصلح»):
    الفحص لا يكتب عينات قبل الحكم ولا بعده من تلقاء نفسه —
    بلا `allow_write=True` صريحة (راية --samples عند المنسّق،
    وبعد طباعة الحكم) ترفع الدالة CheckError قبل إنشاء أي
    مجلد أو ملف.
    """
    if not allow_write:
        raise CheckError(
            "كتابة العينات معطّلة افتراضيًا — الفحص قراءة فقط؛ "
            "مرّر allow_write=True صراحةً (راية --samples) "
            "وبعد الحكم لاستخراج العينة")
    path = os.path.abspath(os.path.expanduser(path))
    info = probe(path)
    duration = info["duration"]
    os.makedirs(out_dir, exist_ok=True)
    frames = []
    for frac, name in ((0.25, "frame-25.jpg"), (0.5, "frame-50.jpg"),
                       (0.75, "frame-75.jpg")):
        out_path = os.path.join(out_dir, name)
        extract_frame(path, round(duration * frac, 2), out_path)
        frames.append(out_path)
    preview_path = os.path.join(out_dir, "preview-3s.mp4")
    start = round(duration * 0.25, 2)
    proc = _run(["ffmpeg", "-y", "-v", "error", "-ss", str(start),
                 "-i", path, "-t", "3", "-c:v", "libx264", "-preset",
                 "veryfast", "-crf", "28", "-pix_fmt", "yuv420p",
                 "-c:a", "aac", preview_path], timeout=300)
    if proc.returncode != 0 or not os.path.isfile(preview_path):
        raise CheckError("تعذرت معاينة 3 ثوانٍ من: %s" % path)
    return {"frames": frames, "preview": preview_path,
            "duration": round(duration, 1)}


def count_gold_pixels(image_path, width):
    """عدد البكسلات الذهبية في المنطقة العلوية اليمنى من صورة.

    الذهبي هنا لون الشارة (متوسط RGB ‏224/175/92): أحمر مرتفع،
    وأخضر متوسط، وأزرق منخفض، والأحمر أعلى من الأزرق بفارق واضح.
    """
    try:
        from PIL import Image
    except ImportError:
        raise CheckError("مكتبة PIL غير متاحة — لا يمكن فحص الشعار")
    im = Image.open(image_path).convert("RGB")
    region = im.crop((width - LOGO_REGION, 0, width, LOGO_REGION))
    gold = 0
    # بايتات RGB الخام من tobytes دائمًا: متاحة في كل إصدارات
    # Pillow (بلا getdata المهجورة وبلا get_flattened_data
    # الغائبة قبل Pillow 13) — الثلاثيات نفسها والمنطق
    # الذهبي لم يتغيّر.
    raw = region.tobytes()
    for r, g, b in zip(raw[0::3], raw[1::3], raw[2::3]):
        if r >= 150 and g >= 90 and b <= 130 and r - b >= 40:
            gold += 1
    return gold


def eval_duration(duration, long_mode, cut_mode=False):
    """قيّم المدة: (ناجح؟، تفصيل عربي).

    cut_mode: شورت مقطوع من فيديو طويل — النطاق 60–100 ثانية
    بدل 50–60 ثانية للعمودي اليومي.
    """
    if long_mode:
        low, high = LONG_DURATION
        label = "4–12 دقيقة"
    elif cut_mode:
        low, high = CUT_VERTICAL_DURATION
        label = "60–100 ثانية (مقطوع)"
    else:
        low, high = VERTICAL_DURATION
        label = "50–60 ثانية"
    if low <= duration <= high:
        return True, "المدة %.1f ثانية (ضمن %s)" % (duration, label)
    return False, "المدة %.1f ثانية — خارج النطاق %s" % (duration, label)


def eval_silences(silences, duration, long_mode):
    """قيّم الصمت: (ناجح؟، تفصيل عربي).

    صمت البداية (يبدأ عند 0) وصمت النهاية (ينتهي عند مدة الفيديو)
    لا يُحتسبان — مقدمة/خاتمة. العمودي يفشل عند أي صمت ≥1 ثانية؛
    والطويل يفشل فقط عند صمت ≥4 ثوانٍ (بطاقات العناوين).
    """
    fail_at = (LONG_SILENCE_FAIL_SECONDS if long_mode
               else SILENCE_MIN_SECONDS)
    middle = []
    for start, end, _dur in silences:
        if start <= 0.05:
            continue
        if end is not None and end >= duration - 0.3:
            continue
        middle.append((start, end if end is not None else duration))
    if not middle:
        return True, "لا صمت ≥%.0f ثانية في منتصف الفيديو" % fail_at
    desc = "، ".join("%.1f–%.1f (%.1f ث)" % (s, e, e - s)
                     for s, e in middle)
    bad = [m for m in middle if m[1] - m[0] >= fail_at]
    if bad:
        return False, "صمت في المنتصف: %s" % desc
    return True, "صمت قصير فقط (دون حد الفشل): %s" % desc


def eval_audio(has_audio, mean_db, max_db):
    """قيّم الصوت: (ناجح؟، تفصيل عربي)."""
    if not has_audio:
        return False, "لا يوجد مسار صوتي في الفيديو"
    if mean_db is None or max_db is None:
        return False, "تعذرت قراءة مستوى الصوت"
    detail = "متوسط %.1f ديسيبل، أقصى %.1f ديسيبل" % (mean_db, max_db)
    if max_db < MAX_VOLUME_MIN_DB:
        return False, "الصوت خافت جدًا (%s)" % detail
    if mean_db < MEAN_VOLUME_MIN_DB:
        return False, "متوسط الصوت منخفض جدًا (%s)" % detail
    return True, "مستوى الصوت معقول (%s)" % detail


def eval_size(width, height, long_mode):
    """قيّم المقاس: (ناجح؟، تفصيل عربي)."""
    want = LONG_SIZE if long_mode else VERTICAL_SIZE
    if (width, height) == want:
        return True, "المقاس %dx%d صحيح" % (width, height)
    return False, "المقاس %dx%d — المتوقع %dx%d" % (
        width, height, want[0], want[1])


def eval_logo(gold_counts):
    """قيّم الشعار من عدّادات الذهب في الإطارات: (ناجح؟، تفصيل)."""
    detail = "؛ ".join("إطار %s: %d بكسل ذهبي" % (t, n)
                       for t, n in gold_counts)
    if all(n >= LOGO_MIN_GOLD_PIXELS for _, n in gold_counts):
        return True, "الشارة ظاهرة أعلى اليمين (%s)" % detail
    return False, "الشارة غير ظاهرة أعلى اليمين (%s)" % detail


# ------------------------------------------------------------------
# حارس الطول + فحص الإطار الأول + فحص الإيقاع (جولة v0.1.68).
#
# حارس الطول (shorts §6.19): يُستدعى في خط الإنتاج بعد الصوت
# وقبل الصور — عامل آخر يوصّله؛ وهنا التعريف فقط.
# الإطار الأول (story-video §6.4): وكيل بكسل إرشادي — يقيس
# فراغ الإطار (تشخيص «الإطار الافتتاحي 82% فارغ») ووجود كابشن
# على الشاشة؛ وحجم البطل/الخطر نفسه لا يُقاس بكسلًا فيُراجَع
# بشريًا. الإيقاع (story-video §6.10): من أزمنة القطع
# (dna.detect_cuts) — الفجوة بلا قطع وكيل للفترة الثابتة بلا
# حركة، لا قياس حركة مباشر.
# هذه الفحوصات مستقلة — ليست ضمن فحوصات run_checks الستة
# ولا تؤثر في `passed` أو كود الخروج.
# ------------------------------------------------------------------

# حد الشورت بالثواني لحارس الطول قبل الإنفاق.
SHORT_LIMIT_SECONDS = 60.0
# الإطار الأول: أكثر من نصف صفوفه بلا حواف = إطار فارغ.
FIRST_FRAME_MAX_EMPTY_FRACTION = 0.5
# كثافة حواف الصف ليُحسب «محتوى»: 0.005 (معايرة تجريبية على
# إطارين مولّدين: testsrc فارغ 11% مقابل لون ثابت 97% —
# بعتبة 0.05 القديمة كان testsrc نفسه «فارغًا 98%»).
FIRST_FRAME_ROW_DENSITY = 0.005
# الإيقاع: ≥3.3 قطعة كل 10 ثوانٍ؛ تحذير عند ثابت >2.5ث؛ وفشل
# عند فجوة >5ث بلا قطع.
PACING_MIN_CUTS_PER_10S = 3.3
PACING_STATIC_WARN_SECONDS = 2.5
PACING_GAP_FAIL_SECONDS = 5.0


def guard_duration(total_seconds, limit=60.0, allow_long=False):
    """حارس الطول قبل الإنفاق (shorts §6.19).

    يرفع CheckError (رسالة عربية) عند تجاوز `total_seconds`
    للحد `limit` (60 ثانية افتراضيًا) إلا بإذن صريح
    (`allow_long=True`). يرجع True عند الاجتياز. يُستدعى في
    خط الإنتاج بعد الصوت وقبل الصور.
    """
    if isinstance(total_seconds, bool) \
            or type(total_seconds) not in (int, float):
        raise CheckError("المدة يجب أن تكون رقمًا (وصل: %r)"
                         % (total_seconds,))
    if total_seconds < 0:
        raise CheckError("المدة لا تكون سالبة (وصل: %s)"
                         % (total_seconds,))
    if isinstance(limit, bool) \
            or type(limit) not in (int, float) or limit <= 0:
        raise CheckError("الحد يجب أن يكون رقمًا موجبًا (وصل: %r)"
                         % (limit,))
    if total_seconds > limit and not allow_long:
        raise CheckError(
            "المدة %.1f ثانية تتجاوز حد %.0f ثانية للشورت — "
            "أوقف قبل أي إنفاق؛ قصّر الفيديو أو مرّر "
            "allow_long=True بإذن صريح من المستخدم"
            % (total_seconds, limit))
    return True


def eval_first_frame(image_path, width, height, caption_text=None):
    """قيّم الإطار الأول من صورة: (ناجح؟، تفصيل).

    ناجح إن كان الإطار ممتلئًا (صفوف بلا حواف ≤50% — عكس
    تشخيص «الإطار الافتتاحي 82% فارغ») وكان كابشن ظاهرًا على
    الشاشة (شريط نصي مكتشف بكسلًا، أو `caption_text` معلن).
    يرفع CheckError إن غابت PIL/numpy أو تعذّرت قراءة الصورة.
    """
    if not os.path.isfile(image_path):
        raise CheckError("صورة الإطار الأول غير موجودة: %s"
                         % image_path)
    try:
        from PIL import Image
    except ImportError:
        raise CheckError("مكتبة PIL غير متاحة — لا يمكن فحص "
                         "الإطار الأول")
    try:
        import numpy as np
    except ImportError:
        raise CheckError("مكتبة numpy غير متاحة — لا يمكن فحص "
                         "الإطار الأول")
    im = Image.open(image_path).convert("L")
    a = np.asarray(im, dtype=np.float32)
    gx = np.zeros_like(a)
    gy = np.zeros_like(a)
    gx[:, 1:] = np.abs(np.diff(a, axis=1))
    gy[1:, :] = np.abs(np.diff(a, axis=0))
    edge = (gx > QA_EDGE_THRESHOLD) | (gy > QA_EDGE_THRESHOLD)
    row = edge.mean(axis=1)
    empty_fraction = 1.0 - float(
        (row > FIRST_FRAME_ROW_DENSITY).mean())
    bands = detect_text_bands(image_path)
    has_caption = bool(bands) or bool(
        caption_text and caption_text.strip())
    detail = "الإطار فارغ بنسبة %.0f%%؛ والكابشن %s" % (
        empty_fraction * 100,
        "ظاهر على الشاشة" if has_caption else "غائب عن الشاشة")
    if empty_fraction > FIRST_FRAME_MAX_EMPTY_FRACTION:
        return False, detail + " — إطار افتتاحي فارغ: البطل والخطر ليسا كبيرين في الإطار"
    if not has_caption:
        return False, detail + " — بلا كابشن على الشاشة في الإطار الأول"
    return True, detail


def check_first_frame(video_path, caption_text=None):
    """افحص الإطار الأول لفيديو: (ناجح؟، تفصيل).

    يستخرج إطار الثانية 0 ويقيّمه بـ eval_first_frame.
    """
    path = os.path.abspath(os.path.expanduser(video_path))
    info = probe(path)
    with tempfile.TemporaryDirectory() as td:
        frame = os.path.join(td, "first-frame.png")
        extract_frame(path, 0.0, frame)
        return eval_first_frame(frame, info["width"],
                                info["height"],
                                caption_text=caption_text)


def eval_pacing(cut_times, duration, cuts_per_10s=None):
    """قيّم الإيقاع من أزمنة القطع: (ناجح؟، تفصيل، معلومات).

    معلومات: {"cuts_per_10s"، "max_gap"، "static_periods":
    [{start,end,duration}] — الفترات الثابتة هي الفجوات بين
    القطع >2.5ث (وكيل للفترة بلا حركة). ناجح إن كان الإيقاع
    ≥3.3 قطعة كل 10 ثوانٍ ولا فجوة >5ث بلا قطع؛ وفجوة 2.5–5ث
    تحذير في التفصيل لا فشل.
    """
    if isinstance(duration, bool) \
            or type(duration) not in (int, float) \
            or duration <= 0:
        raise CheckError("مدة الفيديو يجب أن تكون رقمًا موجبًا")
    cuts = sorted(float(t) for t in (cut_times or []))
    if cuts_per_10s is None:
        cuts_per_10s = len(cuts) / duration * 10.0
    bounds = [0.0] + cuts + [duration]
    gaps = [(a, b) for a, b in zip(bounds, bounds[1:])]
    static = [{"start": round(a, 2), "end": round(b, 2),
               "duration": round(b - a, 2)}
              for a, b in gaps
              if b - a > PACING_STATIC_WARN_SECONDS]
    max_gap = max((b - a for a, b in gaps), default=0.0)
    warnings = []
    if cuts_per_10s < PACING_MIN_CUTS_PER_10S:
        warnings.append("الإيقاع %.2f قطعة كل 10 ثوانٍ — أقل من "
                        "%.1f" % (cuts_per_10s,
                                  PACING_MIN_CUTS_PER_10S))
    for period in static:
        warnings.append("فترة ثابتة %.1fث بلا حركة عند %.1f–%.1fث"
                        % (period["duration"], period["start"],
                           period["end"]))
    big_gaps = [p for p in static
                if p["duration"] > PACING_GAP_FAIL_SECONDS]
    ok = cuts_per_10s >= PACING_MIN_CUTS_PER_10S and not big_gaps
    detail = ("الإيقاع %.2f قطعة كل 10 ثوانٍ؛ أطول فجوة بلا قطع "
              "%.1fث" % (cuts_per_10s, max_gap))
    if warnings:
        detail += " — " + "؛ ".join(warnings)
    info = {"cuts_per_10s": round(cuts_per_10s, 2),
            "max_gap": round(max_gap, 2),
            "static_periods": static}
    return ok, detail, info


def check_pacing(video_path):
    """افحص إيقاع فيديو من أزمنة قطعه: (ناجح؟، تفصيل، معلومات).

    يكشف القطع عبر dna.detect_cuts (استيراد كسول — dna يستورد
    check أصلًا). يرفع CheckError عند تعذر القراءة.
    """
    from lib import dna as dna_lib

    path = os.path.abspath(os.path.expanduser(video_path))
    try:
        detected = dna_lib.detect_cuts(path)
    except dna_lib.DnaError as e:
        raise CheckError(str(e))
    return eval_pacing(detected["cuts"], detected["duration"])


# ------------------------------------------------------------------
# فحص النص والمنطقة الآمنة (qa_safe_area — جولة v0.1.39، مقترح
# من `raea check` + OpenCut: القسم 4.6 والقسم 6 بند 5).
#
# طبقتان:
#  (أ) تحليل ملف ASS المرافق (إن وُجد بجانب الفيديو بنفس الاسم
#      أو مُرّر صراحةً): محاذاة كل عبارة (Alignment: 7/8/9
#      علوية = فشل — القاعدة الصارمة: كل الكتابة أسفل فقط)
#      وهوامشها الفعالة (MarginL/MarginR/MarginV من العبارة
#      أو من النمط) مقابل هوامش 5%.
#  (ب) كشف بكسل على إطارات فعلية (PIL + numpy): شريط نصي هو
#      run متصل من الصفوف (10–70 بكسل ارتفاعًا) بكثافة حواف
#      ≥0.08 وعرض ≥35% من العرض وبكسلات ساطعة ≥2% — ثم
#      يُفحص موضعه (ثلث علوي؟) وامتداده الساطع (مقصوص عند
#      الحافة؟ خارج هوامش 5%؟).
#
# حدود موثقة (قيس على فيديو عائشة ج2 الحقيقي 47.6ث + fixtures
# مولّدة محليًا):
#  - الكاشف مضبوط على نمط الخط: نص أبيض ساطع بحواف داكنة
#    (ASS الافتراضي). نص داكن على خلفية فاتحة قد لا يُكتشف.
#  - الامتداد الأفقي يُقاس من البكسلات الساطعة (حشوة الحروف)
#    لا من الحواف — حواف المشهد خلف الكابشن تلوّث امتداد
#    الحواف (في عائشة ج2: امتداد الحواف x=4–715 لكابشن
#    هوامشه 40 بكسلًا؛ الامتداد الساطع x=193–528 سليم).
#  - زاوية الشعار مُستثناة من الكشف (الشارة الذهبية حوافها
#    كثيفة)، وحدود الأشرطة السوداء العلوية/السفلية من Veo
#    (~6 بكسلات) تُستثنى بارتفاع الشريط الأدنى.
#  - قاعدة «الذهبي» تطابق ألوان مشاهد Veo نفسها (غروب/رمل:
#    آلاف البكسلات الذهبية في كل بلاطة) فلا يُمسح الإطار
#    كاملًا بحثًا عن شعار — فحص الشعار يقتصر على صندوق
#    الزاوية، ولا يُعدّ ذهبيًا شارةً إلا إن كان متماسكًا
#    (صندوق 30–150 بكسلًا وكثافة ≥0.5)؛ وذهبي مشهد منتشر
#    في الزاوية يُتخطى لا يُفشل.
#  - بلا ملف ASS وبلا numpy: الفحص البكسلي يُتخطى ويُفحص
#    الشعار فقط (أو يُذكر التخطي في التفصيل).
# ------------------------------------------------------------------


def _parse_ass_time(text):
    """حوّل وقت ASS (h:mm:ss.cs) إلى ثوانٍ، أو None."""
    try:
        parts = (text or "").strip().split(":")
        h = float(parts[0])
        m = float(parts[1])
        s = float(parts[2])
        return h * 3600.0 + m * 60.0 + s
    except (IndexError, ValueError):
        return None


def parse_ass_positions(ass_path):
    """اقرأ مواضع العبارات من ملف ASS.

    يرجع {"dialogues": [{start, end, style, alignment,
    margin_l, margin_r, margin_v, text, line_no}]} — الهوامش
    فعالة (عبارة أو نمط). يرفع CheckError إن غاب الملف؛
    وأسطر تالفة تُتخطى بصمت.
    """
    from lib import ass_shaping as shaping_lib

    path = os.path.abspath(os.path.expanduser(ass_path))
    if not os.path.isfile(path):
        raise CheckError("ملف ASS غير موجود: %s" % path)
    with open(path, encoding="utf-8") as f:
        lines = f.readlines()
    section = None
    style_fmt = []
    event_fmt = []
    styles = {}
    dialogues = []
    for line_no, raw in enumerate(lines, 1):
        line = raw.strip()
        if line.startswith("["):
            section = line
            continue
        if section == "[V4+ Styles]" and line.startswith("Format:"):
            style_fmt = [c.strip() for c in
                         line[len("Format:"):].split(",")]
        elif section == "[V4+ Styles]" and line.startswith("Style:"):
            vals = [v.strip() for v in
                    line[len("Style:"):].split(",")]

            def _idx(name, default=None):
                try:
                    i = style_fmt.index(name)
                except ValueError:
                    return default
                return vals[i] if i < len(vals) else default

            name = _idx("Name", "")
            try:
                styles[name] = {
                    "alignment": int(_idx("Alignment", "2")),
                    "margin_l": int(_idx("MarginL", "0")),
                    "margin_r": int(_idx("MarginR", "0")),
                    "margin_v": int(_idx("MarginV", "0"))}
            except ValueError:
                continue
        elif section == "[Events]" and line.startswith("Format:"):
            event_fmt = [c.strip() for c in
                         line[len("Format:"):].split(",")]
        elif section == "[Events]" and line.startswith("Dialogue:"):
            rest = line[len("Dialogue:"):]
            parts = rest.split(",", 9)
            if len(parts) < 10:
                continue

            def _efield(name):
                try:
                    i = event_fmt.index(name)
                except ValueError:
                    return ""
                return parts[i].strip() if i < len(parts) else ""

            start = _parse_ass_time(_efield("Start"))
            end = _parse_ass_time(_efield("End"))
            if start is None or end is None or end <= start:
                continue
            style = styles.get(_efield("Style"), {
                "alignment": 2, "margin_l": 0, "margin_r": 0,
                "margin_v": 0})
            try:
                m_l = int(_efield("MarginL") or 0)
                m_r = int(_efield("MarginR") or 0)
                m_v = int(_efield("MarginV") or 0)
            except ValueError:
                continue
            text = shaping_lib.strip_ass_tags(parts[9]).strip()
            if not text:
                continue
            dialogues.append({
                "start": start, "end": end,
                "style": _efield("Style"),
                "alignment": style["alignment"],
                "margin_l": m_l or style["margin_l"],
                "margin_r": m_r or style["margin_r"],
                "margin_v": m_v or style["margin_v"],
                "text": text, "line_no": line_no})
    return {"dialogues": dialogues}


def eval_ass_positions(dialogues, width, height):
    """قيّم مواضع عبارات ASS: (ناجح؟، تفصيل عربي).

    محاذاة علوية (7/8/9) = فشل؛ ولسفلية (1/2/3): MarginV
    أقل من الهامش المعتمد (190/1280 من الارتفاع — حافة
    سفلى عند 85.16%؛ القديم 64 عند 1280 يفشل) أو أكبر
    من ثلثي الارتفاع = فشل، وMarginL/MarginR أقل من 5%
    من العرض = فشل. وسطية
    (4/5/6) تُفحص هوامشها الجانبية فقط — موضعها العمودي
    يفحصه الكشف البكسلي على الإطار الفعلي.
    """
    margin_x = QA_SAFE_MARGIN * width
    margin_y = QA_CAPTION_MIN_MARGIN_V_FRACTION * height
    problems = []
    for d in dialogues:
        tag = "سطر %d (%.1fث) «%s»" % (
            d["line_no"], d["start"], d["text"][:25])
        if d["alignment"] in (7, 8, 9):
            problems.append("%s: محاذاة علوية (Alignment %d) — "
                            "الكتابة أسفل فقط"
                            % (tag, d["alignment"]))
            continue
        if d["alignment"] in (1, 2, 3):
            if d["margin_v"] < margin_y:
                problems.append(
                    "%s: MarginV ‏%d بكسل — الحافة السفلى تحت "
                    "الموضع المعتمد 85.16%% (يلزم MarginV ≥ %.0f "
                    "بكسل عند ارتفاع %d؛ القديم 64 مرفوض)"
                    % (tag, d["margin_v"], margin_y, height))
            elif d["margin_v"] > height * 2.0 / 3.0:
                problems.append(
                    "%s: MarginV ‏%d بكسل — يدفع النص إلى الثلث "
                    "العلوي" % (tag, d["margin_v"]))
        if d["margin_l"] < margin_x or d["margin_r"] < margin_x:
            problems.append(
                "%s: هوامش جانبية %d/%d بكسل — خارج المنطقة الآمنة "
                "(هامش 5%% = %.0f بكسل)" % (tag, d["margin_l"],
                                            d["margin_r"], margin_x))
    if problems:
        return False, "مواضع ASS: " + "؛ ".join(problems)
    return True, "مواضع ASS سليمة: %d عبارة داخل المنطقة الآمنة" % (
        len(dialogues))


def detect_text_bands(image_path):
    """اكتشف أشرطة نصية في صورة إطار (PIL + numpy).

    يرجع قائمة {"y0", "y1", "xmin", "xmax", "bxmin", "bxmax"}
    — bxmin/bxmax امتداد البكسلات الساطعة (حشوة الحروف)،
    وxmin/xmax امتداد الحواف. زاوية الشعار أعلى اليمين
    مُستثناة. يرفع CheckError إن غابت PIL أو numpy.
    """
    try:
        from PIL import Image
    except ImportError:
        raise CheckError("مكتبة PIL غير متاحة — لا يمكن فحص النص")
    try:
        import numpy as np
    except ImportError:
        raise CheckError("مكتبة numpy غير متاحة — لا يمكن الكشف "
                         "البكسلي عن النص")
    im = Image.open(image_path).convert("L")
    a = np.asarray(im, dtype=np.float32)
    height, width = a.shape
    gx = np.zeros_like(a)
    gy = np.zeros_like(a)
    gx[:, 1:] = np.abs(np.diff(a, axis=1))
    gy[1:, :] = np.abs(np.diff(a, axis=0))
    edge = (gx > QA_EDGE_THRESHOLD) | (gy > QA_EDGE_THRESHOLD)
    edge[:QA_LOGO_CORNER, width - QA_LOGO_CORNER:] = False
    row = edge.mean(axis=1)
    smooth = np.convolve(row, np.ones(5) / 5.0, mode="same")
    bright = a > QA_BRIGHT_THRESHOLD
    bands = []
    y = 0
    while y < height:
        if smooth[y] > QA_ROW_DENSITY:
            y0 = y
            while y < height and smooth[y] > QA_ROW_DENSITY:
                y += 1
            y1 = y - 1
            band_h = y1 - y0 + 1
            density = float(row[y0:y1 + 1].mean())
            if not (QA_MIN_BAND_HEIGHT <= band_h <= QA_MAX_BAND_HEIGHT
                    and density >= QA_MIN_BAND_DENSITY):
                continue
            sub = edge[y0:y1 + 1, :]
            col = sub.mean(axis=0)
            xs = np.where(col > 0.02)[0]
            bright_frac = float(bright[y0:y1 + 1, :].mean())
            if not len(xs) or bright_frac < QA_MIN_BRIGHT_FRACTION:
                continue
            if (xs[-1] - xs[0]) / width < QA_MIN_BAND_WIDTH:
                continue
            bcol = bright[y0:y1 + 1, :].mean(axis=0)
            bxs = np.where(bcol > 0.01)[0]
            if not len(bxs):
                continue
            bands.append({"y0": y0, "y1": y1,
                          "xmin": int(xs[0]), "xmax": int(xs[-1]),
                          "bxmin": int(bxs[0]),
                          "bxmax": int(bxs[-1])})
        else:
            y += 1
    return bands


def gold_badge_box(image_path, width):
    """صندوق شارة ذهبية متماسكة في زاوية الشعار، أو None.

    ذهبي منتشر (مشهد غروب/رمل يملأ الزاوية) يُرجع None —
    ليس شارة. شارة حقيقية: صندوق 30–150 بكسلًا لكل ضلع
    وكثافة ذهب ≥0.5 داخله.
    """
    try:
        from PIL import Image
    except ImportError:
        raise CheckError("مكتبة PIL غير متاحة — لا يمكن فحص الشعار")
    try:
        import numpy as np
    except ImportError:
        raise CheckError("مكتبة numpy غير متاحة — لا يمكن فحص الشعار")
    im = Image.open(image_path).convert("RGB")
    a = np.asarray(im, dtype=np.int16)
    r, g, b = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    gold = ((r >= 150) & (g >= 90) & (b <= 130)
            & ((r - b) >= 40))
    corner = gold[:QA_LOGO_CORNER, width - QA_LOGO_CORNER:]
    count = int(corner.sum())
    if count < LOGO_MIN_GOLD_PIXELS:
        return None
    ys, xs = np.where(corner)
    x0 = int(xs.min()) + width - QA_LOGO_CORNER
    x1 = int(xs.max()) + width - QA_LOGO_CORNER
    y0, y1 = int(ys.min()), int(ys.max())
    bw, bh = x1 - x0 + 1, y1 - y0 + 1
    density = count / float(bw * bh)
    if not (QA_LOGO_MIN_SIZE <= bw <= QA_LOGO_MAX_SIZE
            and QA_LOGO_MIN_SIZE <= bh <= QA_LOGO_MAX_SIZE
            and density >= QA_LOGO_MIN_DENSITY):
        return None
    return {"x0": x0, "x1": x1, "y0": y0, "y1": y1, "pixels": count}


def eval_qa_bands(bands, badge_box, width, height):
    """قيّم أشرطة نصية مكتشفة + صندوق شارة: (ناجح؟، [مشاكل]).

    نص في الثلث العلوي = فشل؛ وامتداد ساطع يلامس حافة
    الإطار = مقصوص؛ وامتداد ساطع خارج هوامش 5% أو شريط
    يلامس الحافة السفلى = خارج المنطقة الآمنة؛ وشارة تلامس
    حافة الإطار = مقصوصة؛ وتداخل شريط مع الشارة = تغطية.
    """
    margin_x = QA_SAFE_MARGIN * width
    margin_y = QA_SAFE_MARGIN * height
    top_limit = height * QA_TOP_FRACTION
    problems = []
    for band in bands:
        center = (band["y0"] + band["y1"]) / 2.0
        tag = "شريط نصي y=%d–%d" % (band["y0"], band["y1"])
        if center < top_limit:
            problems.append("%s: نص في الثلث العلوي (وسطه %.0f "
                            "بكسل من %d)" % (tag, center, height))
        if (band["bxmin"] <= QA_EDGE_TOLERANCE_PX
                or band["bxmax"] >= width - 1 - QA_EDGE_TOLERANCE_PX):
            problems.append("%s: نص مقصوص عند الحافة "
                            "(x=%d–%d من %d)"
                            % (tag, band["bxmin"], band["bxmax"],
                               width))
        elif (band["bxmin"] < margin_x
                or band["bxmax"] > width - margin_x):
            problems.append("%s: نص خارج المنطقة الآمنة "
                            "(x=%d–%d، الهامش %.0f بكسل)"
                            % (tag, band["bxmin"], band["bxmax"],
                               margin_x))
        if band["y1"] > height - margin_y:
            problems.append("%s: نص يلامس الحافة السفلى "
                            "(y1=%d من %d)"
                            % (tag, band["y1"], height))
        if badge_box and not (
                band["xmax"] < badge_box["x0"]
                or band["xmin"] > badge_box["x1"]
                or band["y1"] < badge_box["y0"]
                or band["y0"] > badge_box["y1"]):
            problems.append("%s: الشعار يغطي نصًا (تداخل مع "
                            "صندوق الشارة)" % tag)
    if badge_box:
        if (badge_box["x1"] >= width - 1 - QA_EDGE_TOLERANCE_PX
                or badge_box["y0"] <= QA_EDGE_TOLERANCE_PX):
            problems.append("الشعار مقصوص عند حافة الإطار "
                            "(x=%d–%d، y=%d–%d)"
                            % (badge_box["x0"], badge_box["x1"],
                               badge_box["y0"], badge_box["y1"]))
    return (not problems), problems


def _qa_frame_times(duration, dialogues):
    """أزمنة إطارات QA: منتصفات عبارات ASS القريبة من
    25%/50%/75% من المدة، أو الكسور نفسها بلا ASS."""
    times = []
    mids = sorted((d["start"] + d["end"]) / 2.0 for d in dialogues
                  if d["end"] > d["start"])
    for frac in (0.25, 0.5, 0.75):
        target = duration * frac
        if mids:
            best = min(mids, key=lambda m: abs(m - target))
            if abs(best - target) <= duration * 0.2:
                target = best
        times.append(round(target, 2))
    seen = set()
    out = []
    for t in times:
        key = round(t, 1)
        if key not in seen:
            seen.add(key)
            out.append(t)
    return out or [round(duration * 0.5, 2)]


def _discover_ass(video_path):
    """ملف ASS بجانب الفيديو بنفس الاسم، أو None."""
    cand = os.path.splitext(video_path)[0] + ".ass"
    return cand if os.path.isfile(cand) else None


def _readability_summary(report, formatted, ass_file):
    """لخّص تقرير المقروئية في قاموس JSON (الشكل نفسه في studio.py)."""
    def _short(phrase):
        return {"text": phrase["text"], "start": phrase["start"],
                "end": phrase["end"], "cps": round(phrase["cps"], 1)}
    return {"ass_path": ass_file, "source": "ass",
            "total": report["total"],
            "flashing": [_short(p) for p in report["flashing"]],
            "borderline": [_short(p) for p in report["borderline"]],
            "max_cps": round(report["max_cps"], 1),
            "median_cps": round(report["median_cps"], 1),
            "report": formatted}


def check_caption_readability(video_path, ass_path=None):
    """مقروئية كابشن الفيديو من ملف ASS الشقيق (تحذير فقط).

    يرجع ملخصًا قاموسيًا، أو None بلا ملف ASS. أي عطل (غياب
    الوحدة، ملف ASS غير قابل للقراءة) يرجع ملخصًا بمفتاح
    "error" بدل رفع استثناء — الفحص لا يفشل تقرير الجودة
    أبدًا. الاستيراد كسول لأن الوحدة اختيارية.
    """
    ass_file = ass_path or _discover_ass(video_path)
    if not ass_file:
        return None
    try:
        from lib import caption_readability as readability_lib
    except ImportError:
        return {"ass_path": ass_file, "source": "ass",
                "error": "وحدة فحص المقروئية غير متاحة"}
    try:
        report = readability_lib.analyze_ass_file(ass_file)
    except (OSError, UnicodeDecodeError) as e:
        return {"ass_path": ass_file, "source": "ass",
                "error": "تعذّرت قراءة ملف ASS (%s)" % e}
    return _readability_summary(
        report, readability_lib.format_report(report), ass_file)


def qa_safe_area(video_path, duration, width, height, ass_path=None):
    """فحص النص والمنطقة الآمنة على إطارات فعلية: (ناجح؟، تفصيل).

    يجمع تحليل ASS المرافق (محاذاة وهوامش العبارات) والكشف
    البكسلي على 3 إطارات (منتصفات عبارات أو 25%/50%/75%)
    وفحص موضع الشعار. بلا ASS يُفحص الشعار والإطارات فقط.
    انظر docstring أعلى هذا القسم للحدود الموثقة.
    """
    problems = []
    notes = []
    dialogues = []
    ass_file = ass_path or _discover_ass(video_path)
    if ass_file:
        try:
            dialogues = parse_ass_positions(ass_file)["dialogues"]
            ok, detail = eval_ass_positions(dialogues, width, height)
            if not ok:
                problems.append(detail)
            notes.append("ASS: %d عبارة" % len(dialogues))
        except CheckError as e:
            notes.append("ASS بجانب الفيديو تعذر تحليله — فحص "
                         "بكسل فقط (%s)" % e)
        except (OSError, UnicodeDecodeError) as e:
            notes.append("ASS بجانب الفيديو تعذر تحليله — فحص "
                         "بكسل فقط (%s)" % e)
    try:
        with tempfile.TemporaryDirectory() as td:
            badge = None
            checked_frames = 0
            for i, t in enumerate(_qa_frame_times(duration,
                                                  dialogues)):
                frame = os.path.join(td, "qa-%d.png" % i)
                extract_frame(video_path, t, frame)
                checked_frames += 1
                bands = detect_text_bands(frame)
                if badge is None:
                    badge = gold_badge_box(frame, width)
                ok, band_problems = eval_qa_bands(
                    bands, badge, width, height)
                for p in band_problems:
                    problems.append("إطار %.1fث: %s" % (t, p))
            if badge is None:
                notes.append("بلا شارة متماسكة في الزاوية — "
                             "فحص موضع الشعار متخطى")
            else:
                notes.append("الشارة في موضعها أعلى اليمين")
    except CheckError as e:
        notes.append("الكشف البكسلي متخطى (%s)" % e)
    if problems:
        return False, "؛ ".join(problems)
    summary = "%d إطارات: لا نص في الثلث العلوي، والنص الظاهر " \
              "داخل المنطقة الآمنة (هوامش 5%%)" % checked_frames
    if notes:
        summary += " — " + "؛ ".join(notes)
    return True, summary


def run_checks(path, long_mode=False, cut_mode=False, ass_path=None,
               story_text=None, caption_text=None, title=None,
               similarity_corpus=None, quick=False, use_cache=False,
               cache_dir=None, progress=None, json_mode=False):
    """شغّل كل فحوصات الجودة على فيديو. يرجع تقريرًا قاموسيًا.

    {"path", "long", "duration", "width", "height",
     "checks": [{"name", "ok", "detail", "id", "severity",
                 "fix"}], "passed": bool,
     "caption_readability": ملخص المقروئية أو None بلا ASS,
     "pacing": ملخص الإيقاع (تحذير فقط — "ok" قد تكون None
              عند تعذّر القياس)}
    long_mode يُستنتج تلقائيًا من المقاس الأفقي إن لم يُمرَّر.
    cut_mode يفحص المدة بنطاق الشورت المقطوع (60–100ث) بدل
    نطاق العمودي اليومي (50–60ث) — للشورتات المقطوعة من
    فيديو طويل فقط (أمر check --cut).
    ass_path ملف ASS اختياري لفحص مواضع العبارات؛ وبلاه
    يُكتشف ملف بجانب الفيديو بنفس الاسم تلقائيًا.
    الفحوصات الأساسية 6 (المدة، الصمت، الصوت، المقاس،
    الشعار، النص والمنطقة الآمنة) — كل منها بمعرّف ثابت
    (CHK-…) وخطورة ورسالة إصلاح (جولة الأنماط W8).
    مقروئية الكابشن معلومة تحذيرية خارج قائمة "checks" —
    لا تؤثر في "passed" أبدًا.
    الإيقاع معلومة تحذيرية خارج قائمة "checks" أيضًا —
    لا يؤثر في "passed" أبدًا (جولة v0.1.69 — عيب H1).

    تحسينات UX (بندا 2 و3 + «اصلح»):
    - قراءة فقط افتراضيًا: بلا كاش لا يكتب الفحص أي ملف
      (الإطارات في مجلد مؤقت يُحذف) ولا يستخرج عينات أبدًا
      — العينة طلب صريح منفصل (`sample_video` بـ
      allow_write=True) بعد الحكم.
    - `progress`: مؤشر `lib.progress.Progress` جاهز، أو
      True لبنائه هنا (يحترم `json_mode` والبيئة والطرفية)،
      أو None/False للصمت. سطوره على stderr فقط.
    - `use_cache=True`: نتيجة محفوظة ببصمة الملف
      (`lib.check_cache`، مجلد خارج المستودع؛ `cache_dir`
      لتجاوزه) تُستعاد بلا مسح إن لم يتغير الفيديو ولا
      ASS المرافق ولا الخيارات، وتُحفَظ النتيجة الجديدة
      بعد المسح. الافتراضي معطَّل حتى لا يتغير سلوك أي
      متصل قائم — المنسّق يفعّله في check/publish.
    - `quick=True`: الفحوصات الستة الأساسية كاملة (حكم
      PASS/FAIL صادق) مع تخطي الاستشاري المكلف — الإيقاع
      وجودة الصوت والتشابه ترجع ok=None بعلامة "skipped"
      — وتفعيل الكاش ضمنًا. النتيجة تحمل "quick"/"cached".
    """
    # مسار مطلق: ملف اسمه يبدأ بشرطة (-test.mp4) كان يُفسَّر
    # كخيار من ffprobe/ffmpeg فيفشل الفحص (اختراق 2026-11-22).
    path = os.path.abspath(os.path.expanduser(path))
    bar = _resolve_progress(progress, json_mode, quick)
    # كاش البصمة: إصابة = نتيجة كاملة بلا أي مسح. بصمة
    # متعذرة (ملف غائب) تسقط للمسح الذي يرفع CheckError
    # العربية المعتادة — الكاش لا يخفي خطأ أبدًا.
    cache_fp = None
    if use_cache or quick:
        cache_fp = _cache_fingerprint(
            path, ass_path, long_mode, cut_mode, quick,
            title, story_text, caption_text, similarity_corpus)
        if cache_fp is not None:
            from lib import check_cache as _cache
            hit = _cache.get(cache_fp, explicit_dir=cache_dir)
            if hit is not None:
                hit = dict(hit)
                hit["path"] = path
                hit["cached"] = True
                hit["quick"] = bool(quick)
                bar.step("نتيجة من كاش الفحص — الملف لم يتغير")
                bar.done()
                return hit
    try:
        result = _run_checks_scan(
            path, long_mode, cut_mode, ass_path, story_text,
            caption_text, title, similarity_corpus, quick, bar)
    except BaseException:
        bar.clear()
        raise
    bar.done()
    if cache_fp is not None:
        from lib import check_cache as _cache
        _cache.put(cache_fp, result, explicit_dir=cache_dir)
    return result


def _resolve_progress(progress, json_mode, quick):
    """مؤشر جاهز كما هو، True يبنيه، وNone/False صامت."""
    from lib import progress as progress_lib
    if progress is True:
        return progress_lib.make_progress(
            total=5 if quick else 8, label="فحص الجودة",
            json_mode=json_mode)
    if progress:
        return progress
    return progress_lib.Progress(enabled=False)


def _cache_fingerprint(path, ass_path, long_mode, cut_mode, quick,
                       title, story_text, caption_text,
                       similarity_corpus):
    """بصمة طلب الفحص أو None عند تعذرها (الكاش زينة سرعة)."""
    try:
        from lib import check_cache as _cache
        return _cache.fingerprint(
            path, ass_path=ass_path or _discover_ass(path),
            options={"long_mode": long_mode,
                     "cut_mode": cut_mode, "quick": quick,
                     "title": title, "story_text": story_text,
                     "caption_text": caption_text,
                     "similarity_corpus": similarity_corpus})
    except Exception:
        return None


def _run_checks_scan(path, long_mode, cut_mode, ass_path,
                     story_text, caption_text, title,
                     similarity_corpus, quick, bar):
    """المسح الفعلي خلف run_checks (كاش/تقدم في الغلاف)."""
    bar.step("قراءة بيانات الفيديو")
    info = probe(path)
    duration = info["duration"]
    width, height = info["width"], info["height"]
    if not long_mode and width > height:
        long_mode = True
    checks = []

    ok, detail = eval_duration(duration, long_mode, cut_mode)
    checks.append(_check_result("المدة", ok, detail))

    bar.step("فحص الصمت ومستوى الصوت")
    silences, (mean_db, max_db) = _silences_and_levels(path)
    if not info["has_audio"]:
        mean_db, max_db = None, None
    ok, detail = eval_silences(silences, duration, long_mode)
    checks.append(_check_result("الصمت عند الفواصل", ok, detail))
    ok, detail = eval_audio(info["has_audio"], mean_db, max_db)
    checks.append(_check_result("الصوت", ok, detail))

    ok, detail = eval_size(width, height, long_mode)
    checks.append(_check_result("المقاس", ok, detail))

    bar.step("فحص شعار الصفحة")
    with tempfile.TemporaryDirectory() as td:
        gold_counts = []
        for t in (min(3.0, duration * 0.25), duration * 0.5):
            frame = os.path.join(td, "frame-%.1f.png" % t)
            extract_frame(path, t, frame)
            gold_counts.append(("%.1fث" % t,
                                count_gold_pixels(frame, width)))
    ok, detail = eval_logo(gold_counts)
    checks.append(_check_result("شعار الصفحة", ok, detail))

    bar.step("فحص النص والمنطقة الآمنة")
    ok, detail = qa_safe_area(path, duration, width, height,
                              ass_path=ass_path)
    checks.append(_check_result(QA_NAME, ok, detail))

    # مقروئية الكابشن (جولة v0.1.55): تحذير + تقرير فقط — خارج
    # قائمة الفحوصات، فلا تؤثر في "passed" أو كود الخروج أبدًا.
    bar.step("مقروئية الكابشن")
    readability = check_caption_readability(path, ass_path=ass_path)

    # الإيقاع (جولة v0.1.69 — عيب H1): تحذير + تقرير فقط — خارج
    # قائمة الفحوصات، فلا يؤثر في "passed" أو كود الخروج أبدًا.
    # عتبة 3.3 قطعة/10ث أسرع من إيقاع الإنتاج الفعلي (قياس حي
    # على تراث ح1: 0.87 قطعة/10ث) — معلومة للمشاهدة لا بوابة.
    # تعذّر القياس يرجع {"ok": None, ...} لا استثناء — بنفس
    # اتفاق مقروئية الكابشن عند تعذّر الفحص.
    if quick:
        pacing = {"ok": None, "skipped": True,
                  "detail": "تخطي في الوضع السريع (--quick) — "
                            "شغّل الفحص الكامل لقياس الإيقاع",
                  "cuts_per_10s": None, "max_gap": None,
                  "static_periods": []}
    else:
        bar.step("قياس إيقاع الفيديو")
        pacing = _measure_pacing(path)
    audio_qc, similarity = _scan_extras(
        path, duration, quick, bar, title, story_text,
        caption_text, similarity_corpus)
    return _scan_result(path, long_mode, duration, width, height,
                        checks, readability, pacing, audio_qc,
                        similarity, quick)


def _measure_pacing(path):
    """ملخص الإيقاع التحذيري (تعذّر القياس ok=None لا استثناء)."""
    try:
        pacing_ok, pacing_detail, pacing_info = check_pacing(path)
        pacing = {"ok": pacing_ok, "detail": pacing_detail}
        pacing.update(pacing_info)
    except CheckError as e:
        pacing = {"ok": None,
                  "detail": "تعذّر قياس الإيقاع (%s)" % e,
                  "cuts_per_10s": None, "max_gap": None,
                  "static_periods": []}
    return pacing


def _scan_extras(path, duration, quick, bar, title, story_text,
                 caption_text, similarity_corpus):
    """جودة الصوت + التشابه (استشاريان — يُتخطيان في quick)."""
    if quick:
        skipped = "تخطي في الوضع السريع (--quick)"
        return ({"ok": None, "level": "skipped", "skipped": True,
                 "checks": [], "detail": skipped},
                {"ok": None, "level": "skipped", "skipped": True,
                 "score": None, "best": None, "detail": skipped})
    bar.step("جودة الصوت")

    # جودة الصوت (2026-12-13): جهارة المزيج النهائي وقمته
    # والقصّ والصمت الطويل عبر lib.audio_qc. التحذير و«غير
    # مقاس» (غياب ffmpeg) لا يكسران الخط؛ الرفض وحده (قصّ
    # فعلي/شبه صمت/فراغ ≥6ث) يدخل passed.
    try:
        from lib import audio_qc as _audio_qc
        audio_qc = _audio_qc.measure_audio_qc(
            path, duration=duration)
    except Exception as e:  # قياس زينة لا يعطّل النشر
        audio_qc = {"ok": None, "level": "unmeasured",
                    "checks": [], "detail": str(e)}

    # تشابه/حقوق قبل النشر (2026-12-13): نص القصة/الكابشن
    # المرشح ضد مدونة منشوراتنا السابقة عبر
    # lib.similarity_guard — تحذير فقط خارج "passed" (قد
    # تكون إعادة مقصودة بقرار)، ولا فحص لمحتوى الغير.
    # بلا نص مرشح يُعلَّم «غير مفحوص» صراحة لا سلامة مدّعاة.
    bar.step("فحص التشابه")
    candidate = "\n".join(
        t for t in (title, story_text, caption_text) if t)
    if candidate.strip():
        try:
            from lib import similarity_guard as _sim
            similarity = _sim.check_against_file(
                candidate, corpus_path=similarity_corpus,
                exclude_title=title)
        except Exception as e:  # فحص مساعِد لا يعطّل النشر
            similarity = {"ok": None, "level": "unmeasured",
                          "score": None, "best": None,
                          "detail": "تعذّر فحص التشابه: %s" % e}
    else:
        similarity = {"ok": None, "level": "unmeasured",
                      "score": None, "best": None,
                      "detail": "لا نص قصة/كابشن مرشح لفحص "
                                "التشابه — مرّر story_text/"
                                "caption_text"}
    return audio_qc, similarity


def _scan_result(path, long_mode, duration, width, height, checks,
                 readability, pacing, audio_qc, similarity, quick):
    """تجميع قاموس نتيجة المسح (شكل run_checks الموثق)."""
    return {"path": os.path.abspath(path),
            "long": long_mode,
            "duration": round(duration, 1),
            "width": width,
            "height": height,
            "checks": checks,
            "passed": all(c["ok"] for c in checks)
                      and audio_qc.get("ok") is not False,
            "caption_readability": readability,
            "pacing": pacing,
            "audio_qc": audio_qc,
            "similarity": similarity,
            "quick": bool(quick),
            "cached": False}


def format_report(result):
    """نص عربي للتقرير: PASS/FAIL لكل فحص + خلاصة.

    الفحص الفاشل يُلحق به سطر «الإصلاح:» برسالته (W8) —
    وسطور PASS/FAIL نفسها دون تغيير.
    """
    lines = ["فحص جودة: %s" % result["path"],
             "المدة %.1f ثانية — %dx%d%s" % (
                 result["duration"], result["width"], result["height"],
                 " (طويل)" if result["long"] else ""),
             ""]
    for c in result["checks"]:
        mark = "PASS" if c["ok"] else "FAIL"
        lines.append("[%s] %s — %s" % (mark, c["name"], c["detail"]))
        if not c["ok"] and c.get("fix"):
            lines.append("    الإصلاح: %s" % c["fix"])
    lines.append("")
    # مقروئية الكابشن (جولة v0.1.55): معلومة تحذيرية فقط —
    # العبارة الوامضة بنصها وسرعتها؛ ولا أثر لها في سطر النتيجة.
    readability = result.get("caption_readability")
    if readability is not None:
        lines.append("مقروئية الكابشن (%s):"
                     % readability.get("ass_path", ""))
        if readability.get("error"):
            lines.append("  تعذّر الفحص: %s" % readability["error"])
        else:
            for line in readability["report"].splitlines():
                lines.append("  " + line)
        lines.append("")
    # الإيقاع (جولة v0.1.69 — عيب H1): معلومة تحذيرية فقط —
    # تفصيله لا أثر له في سطر النتيجة.
    pacing = result.get("pacing")
    if pacing is not None:
        lines.append("إيقاع الفيديو:")
        lines.append("  %s" % pacing.get("detail", ""))
        lines.append("")
    if result.get("cached"):
        lines.append("ملحوظة: نتيجة من كاش الفحص — بصمة الملف "
                     "مطابقة فلم يُعَد المسح (--no-cache لإعادة "
                     "المسح الكامل).")
    if result.get("quick"):
        lines.append("ملحوظة: وضع سريع (--quick) — الفحوصات "
                     "الأساسية كاملة، والاستشارية (الإيقاع/جودة "
                     "الصوت/التشابه) متخطاة.")
    failed = [c["name"] for c in result["checks"] if not c["ok"]]
    if not failed:
        lines.append("النتيجة: كل الفحوصات ناجحة — الفيديو جاهز للنشر")
    else:
        lines.append("النتيجة: فشل في %s" % "، ".join(failed))
    return "\n".join(lines) + "\n"


# --- فحص تصدير فشل مغلق + إيقاع مقاس (Cinetic، 23 ديسمبر) ---
def eval_export(width=None, height=None, fps=None,
                caption_position=None, external_audio_license=None):
    """قبل الرفع لا بعده: مقاس وفريمات وكابشن أسفل وترخيص صوت."""
    checks = []
    def _add(name, ok, detail):
        checks.append({"name": name, "ok": ok, "detail": detail})
    _add("المقاس العمودي", (width, height) == (720, 1280),
         "%sx%s" % (width, height))
    _add("الفريمات", fps in (24, 25, 30, 60), str(fps))
    _add("الكابشن أسفل الصورة", caption_position == "below-picture",
         str(caption_position))
    _add("ترخيص الصوت الخارجي",
         external_audio_license in (None, "CC0", "local", "owned"),
         str(external_audio_license))
    return {"ok": all(c["ok"] for c in checks), "checks": checks}


def rhythm_report(cut_times, duration):
    """إيقاع مقاس: قطع/دقيقة وأطول hold — يُقاس بالاحتفاظ 48س."""
    cuts = sorted(float(t) for t in cut_times or [])
    points = [0.0] + cuts + [float(duration or 0.0)]
    holds = [b - a for a, b in zip(points, points[1:])]
    return {"cuts_per_minute": round(
                len(cuts) * 60.0 / duration, 2) if duration else None,
            "longest_hold_s": round(max(holds), 2) if holds else None,
            "cuts": len(cuts)}


def timing_principles(cut_times, duration, phrase_ends=None):
    """مبادئ توقيت مقاسة (بند 51، نمط Motion Design من الصفر).

    anticipation قصيرة: قطع قبل نهاية عبارة بـ0.12–0.25ث يُحسب
    مقصودًا؛ holds محسوبة على عبارة السرد: hold فوق 6ث بلا قطع
    علم مراجعة لا فشل نشر. يرجع قياسًا صريحًا لا حكم ذوق.
    """
    cuts = sorted(float(t) for t in cut_times or [])
    ends = sorted(float(t) for t in phrase_ends or [])
    anticipations = [round(e - c, 3) for c in cuts for e in ends
                     if 0.12 <= e - c <= 0.25]
    rhythm = rhythm_report(cuts, duration)
    flags = []
    if rhythm["longest_hold_s"] is not None and \
            rhythm["longest_hold_s"] > 6.0:
        flags.append("hold %.2fث فوق 6ث — راجع ثبات المشهد"
                     % rhythm["longest_hold_s"])
    return {"ok": not flags, "flags": flags,
            "anticipations_s": anticipations,
            "longest_hold_s": rhythm["longest_hold_s"],
            "cuts_per_minute": rhythm["cuts_per_minute"]}


def two_number_diagnosis(ctr_percent, retention_30s_percent):
    """تشخيص الرقمين قبل كل رفع (23 ديسمبر 2026).

    نسبة نقر الصورة (نصف القنوات 2–10% رسميًا) ومن يبقى بعد
    30 ثانية؛ الأضعف نسبةً لهدفه هو إصلاح الفيديو التالي
    الوحيد المعلن. غياب رقم = غير مقاس لا تخمين.
    """
    if ctr_percent is None or retention_30s_percent is None:
        return {"ok": None, "weakest": None,
                "detail": "رقم غائب — غير مقاس، لا إصلاح مخترع"}
    ctr_score = float(ctr_percent) / 10.0
    ret_score = float(retention_30s_percent) / 70.0
    weakest = "thumbnail_ctr" if ctr_score <= ret_score \
        else "retention_30s"
    return {"ok": ctr_score >= 0.2 and ret_score >= 0.5,
            "weakest": weakest,
            "next_fix": "صورة/عنوان" if weakest == "thumbnail_ctr"
            else "هوك أول 30 ثانية",
            "ctr_percent": float(ctr_percent),
            "retention_30s_percent": float(retention_30s_percent)}


def survivorship_guard(competitor):
    """قاعدة انحياز البقاء في مقارنة المنافسين (23 ديسمبر).

    لا مقارنة بقناة منفجرة بلا خبرة صاحبها السابقة وموضوعه
    المطلوب وتوقيته؛ المقارنة بمضاعف قناته ووسيط عنقودنا.
    """
    known = [k for k in ("prior_experience", "topic_demand",
                         "timing") if competitor.get(k)]
    return {"ok": len(known) == 3, "known": known,
            "detail": "مقارنة صالحة" if len(known) == 3 else
            "انحياز بقاء: سياق المنافس ناقص (%s) — لا نسخ ولا حكم"
            % ", ".join(set(("prior_experience", "topic_demand",
                             "timing")) - set(known))}


def automation_gate(manual_successes, measured=False):
    """الأتمتة تضاعف الغلط: لا أتمتة قبل يدوي ناجح مقاس."""
    ok = int(manual_successes or 0) >= 1 and measured is True
    return {"ok": ok,
            "detail": "أتمت" if ok else
            "فيديو يدوي واحد ناجح وقياسه أولًا"}


def video_folder_manifest(date, topic):
    """مجلد أربعة ملفات لكل فيديو: سكريبت/صوت/توقيت/نهائي."""
    slug = "%s-%s" % (date, str(topic).strip().replace(" ", "-"))
    return {"folder": slug,
            "files": ["script.md", "voice.wav", "timing.json",
                      "final.mp4"],
            "no_final_final": True}


def weekly_three_numbers(completion, leave_3s, top_video_why):
    """ثلاثة أرقام أسبوعية فقط بدل متابعة يومية مشتتة."""
    values = {"completion": completion, "leave_3s": leave_3s,
              "top_video_why": top_video_why}
    return {"ok": all(v is not None for v in values.values()),
            "numbers": values}
