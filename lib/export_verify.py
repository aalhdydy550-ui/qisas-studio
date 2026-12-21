#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""التحقق من التصدير — «لا تدّعِ التصدير ما لم يكتمل الرندر».

نمط مسح claude-ai ‏#8: لا يُقال «تم التصدير» إلا بعد فحص
الفيديو المُنتَج نفسه. هذا الموديول هو الحارس: ``verify_export``
يفحص ملف الفيديو بـffprobe (مدة، أبعاد، وجود صوت) ويرجع
نتيجة منظمة تمر/تفشل مع تسمية كل فحص فاشل؛ و``run_studio_check``
يشغّل أمر فحص الاستوديو (``studio.py check --video``) ويبلّغ
كود خروجه.

جولة أنماط stickman-video-director (س4 + س5):

- ``verify_opening``: بوابة أول 3 ثوانٍ — إطاران أول/أخير
  مختلفان فعلًا (تصعيد بصري: كشف متحرك ثم تثبيت مقروء).
- ``review_export``: مراجعتان مستقلتان من ملفين حقيقيين —
  مراجعة صورة (إطارات فعلية + ffprobe) ومراجعة نص (الكابشن/
  الهوك الممرَّر) — ولا تغني إحداهما عن الأخرى.
- ``check_font_coverage``: فحص تغطية الخط قبل الترميز
  (عبر cmap الخط بـfontTools) — أي حرف غير مغطى = فشل.

القاعدة الذهبية — فشل مغلق (fail closed): أي تعذّر (ملف
مفقود، ffprobe غائب أو فاشل، مخرجات غير قابلة للقراءة، ملف
ليس فيديو) = فشل، أبدًا نجاح. لا تنتج هذه الدوال أي سلسلة
نجاح بلا ريندر مكتمل ومفحوص.
"""
import json
import os
import re
import subprocess
import sys
import tempfile

__all__ = ["verify_export", "run_studio_check", "ExportCheckError",
           "verify_opening", "review_export", "check_font_coverage"]

_FFPROBE_TIMEOUT = 60
_FFMPEG_TIMEOUT = 60
_STUDIO_CHECK_TIMEOUT = 600

# --- بوابة أول 3 ثوانٍ (س4) ---
# نافذة البوابة: أول 3 ثوانٍ فقط (تقرير المسح §3 بند 4: كشف
# موضعي متحرك 0.3ث ثم تثبيت مقروء 0.5ث على الأقل). تُستخرج
# 3 إطارات (0ث، 1.5ث، 3ث)؛ والفحص الحاسم فرق بكسل بين
# الإطارين الأول والأخير فوق العتبة أدناه.
_OPENING_WINDOW_SECONDS = 3.0
_OPENING_SAMPLE_TIMES = (0.0, 1.5, 3.0)
# عتبة فرق الإطارات: متوسط فرق القيم الرمادية (0–255) بعد
# تصغير الإطار إلى 36×64 — إطاران متطابقان يعطيان 0.0 تمامًا،
# وأي كشف حقيقي (عنوان هوك يظهر، مشهد يتبدل) يعطي عشرات.
# 2.0 هامش محافظ فوق الصفر يمتص ضجيج الترميز دون قبول الثبات.
_OPENING_DIFF_THRESHOLD = 2.0
_OPENING_DIFF_SIZE = (36, 64)

# --- مراجعة النص (س4) ---
# حدود طول نصية احترازية (ليست فحص تخطيط): كابشن أطول من
# 500 حرف ليس كابشن شورت، وهوك أطول من 200 حرف لا يتسع في
# سطور عنوان الهوك (≤3 سطور).
_TEXT_MAX_CHARS_CAPTION = 500
_TEXT_MAX_CHARS_HOOK = 200
# إعلان صريح لموضع أعلى الشاشة داخل النص الممرَّر — النص
# الوحيد الذي ترفضه مراجعة النص (الموضع نفسه خاصية بصرية
# يفرضها hook_title بهندسة النطاق الأوسط والكابشن السفلي؛
# والمراجعة النصية لا ترى الإطارات فترفض ما يُعلن الموضع
# المحظور في النص نفسه).
_TOP_MARKER_RE = re.compile(
    r"أعلى\s+الشاش[ةه]|الثلث\s+العلوي|\[top\]|\btop\b",
    re.IGNORECASE)

# --- تغطية الخط (س5) ---
# أقصى حروف مفقودة تُسرد في تفصيل الفحص (القائمة الكاملة في
# حقل "missing" من النتيجة).
_FONT_COVERAGE_MAX_LISTED = 20


class ExportCheckError(Exception):
    """تعذّر فحص التصدير نفسه (لا نتيجة نجاح هنا)."""


def _check(name, ok, detail):
    return {"name": name, "ok": bool(ok), "detail": detail}


def _probe(path):
    """شغّل ffprobe وارجع (width, height, duration, has_audio).

    يرفع ``ExportCheckError`` عند أي تعذّر: ffprobe غائب،
    كود خروج غير صفري، JSON تالف، بلا مسار فيديو، بلا مدة.
    """
    try:
        proc = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries",
             "stream=codec_type,width,height",
             "-show_entries", "format=duration",
             "-of", "json", path],
            capture_output=True, text=True, errors="replace", timeout=_FFPROBE_TIMEOUT)
    except FileNotFoundError:
        raise ExportCheckError("ffprobe غير موجود على PATH")
    except (OSError, subprocess.SubprocessError) as exc:
        raise ExportCheckError("تعذّر تشغيل ffprobe: %s" % exc)
    if proc.returncode != 0:
        raw = (proc.stderr or "").strip()[-300:]
        raise ExportCheckError(
            "ffprobe فشل على %s%s" % (path, (": " + raw) if raw else ""))
    try:
        data = json.loads(proc.stdout or "{}")
    except ValueError:
        raise ExportCheckError("مخرجات ffprobe ليست JSON صالحًا")
    streams = data.get("streams") or []
    video = next((s for s in streams
                  if s.get("codec_type") == "video"), None)
    if video is None:
        raise ExportCheckError("لا يوجد مسار فيديو في %s" % path)
    try:
        duration = float((data.get("format") or {}).get("duration"))
    except (TypeError, ValueError):
        raise ExportCheckError("مدة الفيديو غير مقروءة في %s" % path)
    width = video.get("width")
    height = video.get("height")
    if not isinstance(width, int) or not isinstance(height, int):
        raise ExportCheckError("أبعاد الفيديو غير مقروءة في %s" % path)
    has_audio = any(s.get("codec_type") == "audio" for s in streams)
    return width, height, duration, has_audio


def verify_export(video_path, *, expect_width=720, expect_height=1280,
                  min_seconds=None, max_seconds=None,
                  require_audio=True, font_path=None, caption_text=None):
    """تحقّق من فيديو مُصدَّر عبر ffprobe.

    يرجع قاموسًا منظمًا::

        {"ok": bool, "path": str,
         "duration": float | None, "width": int | None,
         "height": int | None, "has_audio": bool | None,
         "checks": [{"name", "ok", "detail"}],
         "failures": [أسماء الفحوصات الفاشلة]}

    الفحوصات: ``exists`` (الملف موجود)، ``ffprobe`` (القراءة
    نجحت)، ``video_stream``، ``width``، ``height``،
    ``duration_min``/``duration_max`` (إن حُدّدتا)، ``audio``
    (إن طُلب صوت). ``ok`` صحيح فقط إن نجحت كل الفحوصات؛ أي
    تعذّر = فشل مغلق، لا استثناء ولا نجاح صامت.

    ``font_path`` + ``caption_text`` (س5، اختياريان معًا):
    إن مُرّرا معًا يُضاف فحص ``font_coverage`` (تغطية الخط
    لحروف الكابشن قبل الترميز)؛ وإن مُرّر أحدهما وحده فشل
    مغلق بفحص ``font_coverage`` فاشل برسالة واضحة (لا فحص
    ناقص صامت). بلا المعاملين يبقى السلوك الحالي تمامًا.
    """
    path = os.fspath(video_path) if not isinstance(video_path, str) \
        else video_path
    checks = []
    result = {"ok": False, "path": str(path), "duration": None,
              "width": None, "height": None, "has_audio": None,
              "checks": checks, "failures": []}
    if not isinstance(path, str) or not path:
        checks.append(_check("exists", False, "مسار فارغ"))
        result["failures"] = [c["name"] for c in checks if not c["ok"]]
        return result
    if not os.path.isfile(path):
        checks.append(_check("exists", False,
                             "ملف الفيديو غير موجود: %s" % path))
        result["failures"] = [c["name"] for c in checks if not c["ok"]]
        return result
    checks.append(_check("exists", True, "الملف موجود"))
    try:
        width, height, duration, has_audio = _probe(path)
    except ExportCheckError as exc:
        checks.append(_check("ffprobe", False, str(exc)))
        result["failures"] = [c["name"] for c in checks if not c["ok"]]
        return result
    checks.append(_check("ffprobe", True, "قراءة ffprobe نجحت"))
    result.update({"duration": duration, "width": width,
                   "height": height, "has_audio": has_audio})
    checks.append(_check("video_stream", True, "مسار فيديو موجود"))
    checks.append(_check(
        "width", width == expect_width,
        "العرض %d (المتوقع %d)" % (width, expect_width)))
    checks.append(_check(
        "height", height == expect_height,
        "الارتفاع %d (المتوقع %d)" % (height, expect_height)))
    if min_seconds is not None:
        checks.append(_check(
            "duration_min", duration >= min_seconds,
            "المدة %.3fث (الأدنى %.3fث)" % (duration, min_seconds)))
    if max_seconds is not None:
        checks.append(_check(
            "duration_max", duration <= max_seconds,
            "المدة %.3fث (الأقصى %.3fث)" % (duration, max_seconds)))
    if require_audio:
        checks.append(_check(
            "audio", has_audio,
            "مسار صوتي موجود" if has_audio else "لا يوجد مسار صوتي"))
    if font_path is not None and caption_text is not None:
        cov = check_font_coverage(font_path, caption_text)
        detail = "; ".join(c["detail"] for c in cov["checks"]
                           if not c["ok"])
        if cov["ok"]:
            detail = "كل حروف الكابشن مغطاة في الخط"
        checks.append(_check("font_coverage", cov["ok"], detail))
    elif font_path is not None or caption_text is not None:
        which = ("font_path بلا caption_text"
                 if caption_text is None
                 else "caption_text بلا font_path")
        checks.append(_check(
            "font_coverage", False,
            "فحص تغطية خط ناقص: %s — مرّر الاثنين معًا أو لا "
            "تمرّر شيئًا (لا فحص ناقص صامت)" % which))
    result["failures"] = [c["name"] for c in checks if not c["ok"]]
    result["ok"] = not result["failures"]
    return result


# ------------------------------------------------------------------
# بوابة أول 3 ثوانٍ + مراجعتان مستقلتان (س4)
# ------------------------------------------------------------------
def _extract_opening_frame(video_path, t, out_path):
    """استخرج إطارًا واحدًا عند الثانية ``t`` بصيغة PNG.

    يرفع ``ExportCheckError`` عند أي تعذّر (ffmpeg غائب أو
    فاشل أو بلا مخرجات) — فشل مغلق، لا إطار مفترض.
    """
    try:
        proc = subprocess.run(
            ["ffmpeg", "-v", "error", "-ss", str(t), "-i", video_path,
             "-frames:v", "1", "-f", "image2", out_path],
            capture_output=True, text=True, errors="replace", timeout=_FFMPEG_TIMEOUT)
    except FileNotFoundError:
        raise ExportCheckError("ffmpeg غير موجود على PATH")
    except (OSError, subprocess.SubprocessError) as exc:
        raise ExportCheckError("تعذّر تشغيل ffmpeg: %s" % exc)
    if proc.returncode != 0:
        raw = (proc.stderr or "").strip()[-300:]
        raise ExportCheckError(
            "استخراج الإطار عند %.1fث فشل%s"
            % (t, (": " + raw) if raw else ""))
    if not os.path.isfile(out_path):
        raise ExportCheckError(
            "انتهى ffmpeg دون إنشاء إطار عند %.1fث" % t)


def _frame_mean_abs_diff(path_a, path_b):
    """متوسط فرق القيم الرمادية (0–255) بين إطارين بعد تصغيرهما
    إلى ``_OPENING_DIFF_SIZE``. يرفع ``ExportCheckError`` عند
    إطار غير مقروء أو Pillow غائبة — فشل مغلق."""
    try:
        from PIL import Image
    except ImportError:
        raise ExportCheckError(
            "Pillow غير متاحة لقياس فرق الإطارات")
    try:
        with Image.open(path_a) as a, Image.open(path_b) as b:
            ga = a.convert("L").resize(_OPENING_DIFF_SIZE)
            gb = b.convert("L").resize(_OPENING_DIFF_SIZE)
            # Pillow 13+: get_flattened_data (وgetdata مهمل في 14)؛
            # ورجوع لـgetdata في Pillow الأقدم.
            flat = getattr(ga, "get_flattened_data", None)
            pa = list(flat()) if flat is not None \
                else list(ga.getdata())
            flat = getattr(gb, "get_flattened_data", None)
            pb = list(flat()) if flat is not None \
                else list(gb.getdata())
    except (OSError, ValueError) as exc:
        raise ExportCheckError("إطار غير مقروء: %s" % exc)
    if len(pa) != len(pb):
        raise ExportCheckError(
            "أبعاد الإطارات غير متطابقة للقياس")
    return sum(abs(x - y) for x, y in zip(pa, pb)) / float(len(pa))


def _finalize_opening(result, checks):
    result["failures"] = [c["name"] for c in checks if not c["ok"]]
    result["ok"] = not result["failures"]
    return result


def verify_opening(video_path, *, reveal_seconds=0.3, hold_seconds=0.5):
    """بوابة أول 3 ثوانٍ (تصعيد بصري) — كبوابة افتتاحية فقط،
    لا قاعدة شاملة (مشاهد الاستوديو ~9ث للمشهد فلا تُفرض
    3ث على كل شيء).

    تستخرج إطارات من أول 3 ثوانٍ (0ث و1.5ث و3ث) وتتحقق أن
    الإطارين الأول والأخير مختلفان فعلًا (فرق بكسل فوق عتبة
    موثقة) — أي كشف متحرك ثم تثبيت مقروء. ``reveal_seconds``
    مدة الكشف المتحرك و``hold_seconds`` مدة التثبيت المقروء
    (من تقرير المسح §3 بند 4: 0.3ث ثم 0.5ث على الأقل) —
    معاملا نموذج البوابة الموثقان: يجب أن يكونا موجبين
    ومجموعهما ≤ نافذة 3ث، وإلا فشل مغلق؛ وتُسجَّلان في النتيجة.

    يرجع قاموسًا منظمًا على نهج ``verify_export``::

        {"ok", "path", "checks": [...], "failures": [...],
         "reveal_seconds", "hold_seconds",
         "diffs": {"frame_0_1.5", "frame_1.5_3", "frame_0_3"}}

    الفحوصات: ``opening_params`` (معاملا البوابة صالحان)،
    ``exists``، ``ffprobe``، ``opening_window`` (المدة ≥ 3ث)،
    ``frames`` (3 إطارات مقروءة)، ``opening_change`` (فرق
    الأول/الأخير فوق العتبة). أي تعذّر = فشل مغلق.
    """
    path = os.fspath(video_path) if not isinstance(video_path, str) \
        else video_path
    checks = []
    result = {"ok": False, "path": str(path), "checks": checks,
              "failures": [], "reveal_seconds": reveal_seconds,
              "hold_seconds": hold_seconds, "diffs": {}}
    try:
        reveal = float(reveal_seconds)
        hold = float(hold_seconds)
    except (TypeError, ValueError):
        checks.append(_check(
            "opening_params", False,
            "reveal_seconds/hold_seconds غير صالحين: %r / %r"
            % (reveal_seconds, hold_seconds)))
        return _finalize_opening(result, checks)
    if reveal <= 0 or hold <= 0 \
            or reveal + hold > _OPENING_WINDOW_SECONDS:
        checks.append(_check(
            "opening_params", False,
            "الكشف %.2fث والتثبيت %.2fث يجب أن يكونا موجبين "
            "ومجموعهما ≤ %.1fث (نافذة البوابة)"
            % (reveal, hold, _OPENING_WINDOW_SECONDS)))
        return _finalize_opening(result, checks)
    checks.append(_check(
        "opening_params", True,
        "كشف متحرك %.2fث ثم تثبيت مقروء %.2fث في نافذة %.1fث"
        % (reveal, hold, _OPENING_WINDOW_SECONDS)))
    if not isinstance(path, str) or not path:
        checks.append(_check("exists", False, "مسار فارغ"))
        return _finalize_opening(result, checks)
    if not os.path.isfile(path):
        checks.append(_check("exists", False,
                             "ملف الفيديو غير موجود: %s" % path))
        return _finalize_opening(result, checks)
    checks.append(_check("exists", True, "الملف موجود"))
    try:
        _width, _height, duration, _has_audio = _probe(path)
    except ExportCheckError as exc:
        checks.append(_check("ffprobe", False, str(exc)))
        return _finalize_opening(result, checks)
    checks.append(_check("ffprobe", True, "قراءة ffprobe نجحت"))
    if duration < _OPENING_WINDOW_SECONDS:
        checks.append(_check(
            "opening_window", False,
            "مدة الفيديو %.2fث — بوابة أول 3 ثوانٍ تحتاج فيديو "
            "≥ %.1fث" % (duration, _OPENING_WINDOW_SECONDS)))
        return _finalize_opening(result, checks)
    checks.append(_check(
        "opening_window", True,
        "المدة %.2fث تغطي نافذة البوابة" % duration))
    try:
        with tempfile.TemporaryDirectory() as tmp:
            frames = []
            for t in _OPENING_SAMPLE_TIMES:
                out = os.path.join(tmp, "frame-%.1f.png" % t)
                _extract_opening_frame(path, t, out)
                frames.append(out)
            d01 = _frame_mean_abs_diff(frames[0], frames[1])
            d12 = _frame_mean_abs_diff(frames[1], frames[2])
            d02 = _frame_mean_abs_diff(frames[0], frames[2])
    except ExportCheckError as exc:
        checks.append(_check("frames", False, str(exc)))
        return _finalize_opening(result, checks)
    result["diffs"] = {"frame_0_1.5": round(d01, 3),
                       "frame_1.5_3": round(d12, 3),
                       "frame_0_3": round(d02, 3)}
    checks.append(_check(
        "frames", True,
        "استُخرجت 3 إطارات مقروءة (0ث، 1.5ث، 3ث)"))
    checks.append(_check(
        "opening_change", d02 > _OPENING_DIFF_THRESHOLD,
        "فرق الإطارين الأول والأخير %.2f (العتبة %.2f؛ "
        "فرق الوسط %.2f و%.2f)"
        % (d02, _OPENING_DIFF_THRESHOLD, d01, d12)))
    return _finalize_opening(result, checks)


def _text_review(caption_text, hook_text):
    """مراجعة النص المستقلة: من نص الكابشن/الهوك الممرَّر فقط —
    بلا قراءة إطارات. الكابشن مطلوب (فارغ أو غائب = فشل)؛
    والهوك اختياري (غائب يُتخطى، فارغ يفشل، موجود يُفحص
    طوله). فحص «بلا نص أعلى الشاشة» نصي صريح: يرفض أي إعلان
    موضع أعلى الشاشة في النص نفسه (الموضع البصري يفرضه
    ``hook_title`` بهندسة النطاق الأوسط والكابشن السفلي)."""
    checks = []
    review = {"source": "نص الكابشن/الهوك الممرَّر (مراجعة نصية "
                        "مستقلة — بلا قراءة إطارات)",
              "ok": False, "checks": checks, "failures": []}
    caption = caption_text if isinstance(caption_text, str) else None
    hook = hook_text if isinstance(hook_text, str) else None
    if caption is None or not caption.strip():
        checks.append(_check(
            "caption_present", False,
            "لا نص كابشن ممرَّر — مراجعة النص تحتاج نصًا"))
    else:
        checks.append(_check(
            "caption_present", True,
            "نص كابشن موجود (%d حرفًا)" % len(caption.strip())))
        checks.append(_check(
            "caption_length", len(caption) <= _TEXT_MAX_CHARS_CAPTION,
            "طول الكابشن %d حرفًا (الحد %d)"
            % (len(caption), _TEXT_MAX_CHARS_CAPTION)))
    if hook is None:
        checks.append(_check(
            "hook_present", True,
            "بلا نص هوك ممرَّر — يُتخطى فحص الهوك (الكابشن وحده "
            "يكفي لمراجعة النص)"))
    elif not hook.strip():
        checks.append(_check("hook_present", False, "نص هوك فارغ"))
    else:
        checks.append(_check(
            "hook_present", True,
            "نص هوك موجود (%d حرفًا)" % len(hook.strip())))
        checks.append(_check(
            "hook_length", len(hook) <= _TEXT_MAX_CHARS_HOOK,
            "طول الهوك %d حرفًا (الحد %d)"
            % (len(hook), _TEXT_MAX_CHARS_HOOK)))
    combined = " ".join(t for t in (caption, hook) if t)
    if not combined:
        checks.append(_check(
            "no_top_text", False, "بلا نص لفحص الموضع"))
    elif _TOP_MARKER_RE.search(combined):
        checks.append(_check(
            "no_top_text", False,
            "النص يعلن موضعًا أعلى الشاشة — الكتابة أسفل الصورة "
            "فقط (والهوك في النطاق الأوسط)"))
    else:
        checks.append(_check(
            "no_top_text", True,
            "النص بلا إعلان موضع أعلى الشاشة (الكابشن أسفل "
            "الصورة والهوك في النطاق الأوسط)"))
    review["failures"] = [c["name"] for c in checks if not c["ok"]]
    review["ok"] = not review["failures"]
    return review


def _image_review(video_path):
    """مراجعة الصورة المستقلة: من إطارات الفيديو الفعلية عبر
    ``verify_opening`` + أبعاد/مدة من ``verify_export`` —
    بلا قراءة نص. الصوت ليس جزءًا من مراجعة الصورة
    (``require_audio=False``)؛ فحص الصوت مكانه
    ``verify_export``."""
    opening = verify_opening(video_path)
    export = verify_export(video_path, require_audio=False)
    checks = []
    for c in opening["checks"]:
        checks.append(_check("opening/" + c["name"], c["ok"],
                             c["detail"]))
    for c in export["checks"]:
        if c["name"] in ("video_stream", "width", "height"):
            checks.append(_check("export/" + c["name"], c["ok"],
                                 c["detail"]))
    review = {"source": "إطارات الفيديو الفعلية + ffprobe "
                        "(verify_opening + verify_export)",
              "ok": False, "checks": checks, "failures": [],
              "duration": export["duration"],
              "width": export["width"], "height": export["height"],
              "diffs": opening.get("diffs", {})}
    review["failures"] = [c["name"] for c in checks if not c["ok"]]
    review["ok"] = not review["failures"]
    return review


def review_export(video_path, caption_text=None, hook_text=None):
    """مراجعتان مستقلتان للتصدير (تقرير المسح §3 بند 4):
    ``image_review`` من ملف الفيديو الحقيقي و``text_review``
    من نص الكابشن/الهوك الممرَّر — ولا تغني إحداهما عن
    الأخرى: ``ok`` صحيح فقط بنجاح الاثنتين معًا، وكل مراجعة
    تسمّي مصدرها في حقل ``source``.

    يرجع ``{"ok", "path", "image_review", "text_review"}`` —
    وكل مراجعة ``{"source", "ok", "checks", "failures"}``.
    """
    path = os.fspath(video_path) if not isinstance(video_path, str) \
        else video_path
    image = _image_review(path)
    text = _text_review(caption_text, hook_text)
    return {"ok": image["ok"] and text["ok"], "path": str(path),
            "image_review": image, "text_review": text}


# ------------------------------------------------------------------
# فحص تغطية الخط قبل الترميز (س5)
# ------------------------------------------------------------------
def check_font_coverage(font_path, text):
    """فحص تغطية الخط قبل الترميز — فشل مغلق.

    يفحص كل حرف غير فراغ في ``text`` حرفًا حرفًا (العربية
    والتشكيل) مقابل cmap الخط عبر fontTools TTFont: ملف خط
    مفقود ← فشل؛ وحرف غير مغطى ← فشل يسرد الحروف المفقودة
    (مميزة، بترتيب أول ظهور، في حقل ``missing``)؛ وتغطية لا
    يمكن التحقق منها (fontTools غائبة، خط تالف، بلا cmap) ←
    فشل مغلق لا مفتوح. نص فارغ (أو بلا حروف غير فراغ) ←
    نجاح بلا حروف.

    يرجع ``{"ok", "font_path", "checks", "failures",
    "missing": [الحروف المفقودة]}`` على نهج ``verify_export``.
    """
    path = font_path if isinstance(font_path, str) else None
    checks = []
    result = {"ok": False,
              "font_path": str(path) if path is not None else None,
              "checks": checks, "failures": [], "missing": []}
    if path is None or not path:
        checks.append(_check("font_file", False, "مسار خط فارغ"))
        result["failures"] = [c["name"] for c in checks
                              if not c["ok"]]
        return result
    if not os.path.isfile(path):
        checks.append(_check("font_file", False,
                             "ملف الخط غير موجود: %s" % path))
        result["failures"] = [c["name"] for c in checks
                              if not c["ok"]]
        return result
    checks.append(_check("font_file", True, "ملف الخط موجود"))
    if text is None:
        text = ""
    if not isinstance(text, str):
        checks.append(_check(
            "font_coverage", False,
            "النص الممرَّر ليس سلسلة نصية: %r" % (text,)))
        result["failures"] = [c["name"] for c in checks
                              if not c["ok"]]
        return result
    chars = [ch for ch in text if not ch.isspace()]
    distinct = sorted(set(chars), key=chars.index)
    if not distinct:
        checks.append(_check(
            "font_coverage", True, "نص فارغ — بلا حروف للفحص"))
        result["failures"] = []
        result["ok"] = True
        return result
    try:
        from fontTools.ttLib import TTFont
    except ImportError:
        checks.append(_check(
            "font_coverage", False,
            "fontTools غير متاحة — تغطية الخط لا يمكن التحقق منها"))
        result["failures"] = [c["name"] for c in checks
                              if not c["ok"]]
        return result
    try:
        font = TTFont(path)
        cmap = font.getBestCmap()
    except Exception as exc:  # noqa: BLE001 — أي عطل قراءة = مغلق
        checks.append(_check(
            "font_coverage", False,
            "تعذّرت قراءة الخط (%s): %s" % (path, exc)))
        result["failures"] = [c["name"] for c in checks
                              if not c["ok"]]
        return result
    if not cmap:
        checks.append(_check(
            "font_coverage", False,
            "الخط بلا cmap — التغطية لا يمكن التحقق منها"))
        result["failures"] = [c["name"] for c in checks
                              if not c["ok"]]
        return result
    missing = [ch for ch in distinct if ord(ch) not in cmap]
    result["missing"] = missing
    if missing:
        shown = "".join(missing[:_FONT_COVERAGE_MAX_LISTED])
        extra = (" (+%d أخرى)"
                 % (len(missing) - _FONT_COVERAGE_MAX_LISTED)
                 if len(missing) > _FONT_COVERAGE_MAX_LISTED else "")
        checks.append(_check(
            "font_coverage", False,
            "حروف غير مغطاة في الخط (%d): %s%s"
            % (len(missing), shown, extra)))
    else:
        checks.append(_check(
            "font_coverage", True,
            "كل الحروف (%d مميزة) مغطاة في الخط"
            % len(distinct)))
    result["failures"] = [c["name"] for c in checks if not c["ok"]]
    result["ok"] = not result["failures"]
    return result


def run_studio_check(video_path, timeout=_STUDIO_CHECK_TIMEOUT):
    """شغّل أمر فحص الاستوديو على فيديو وبلّغ كود خروجه.

    يشغّل ``python3 studio.py check --video <path>`` من مجلد
    الاستوديو ويرجع::

        {"ok": bool, "returncode": int | None,
         "command": [...], "stdout": str, "stderr": str}

    ``ok`` صحيح فقط إن كان كود الخروج 0. أي تعذّر في التشغيل
    (ملف مفقود، مهلة، خطأ نظام) = ``ok=False`` مع
    ``returncode=None`` — فشل مغلق، لا نجاح مفترض.
    """
    here = os.path.dirname(os.path.abspath(__file__))
    studio = os.path.dirname(here)
    cmd = [sys.executable, os.path.join(studio, "studio.py"),
           "check", "--video", os.fspath(video_path)]
    result = {"ok": False, "returncode": None, "command": cmd,
              "stdout": "", "stderr": ""}
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, errors="replace",
                              timeout=timeout, cwd=studio)
    except FileNotFoundError as exc:
        result["stderr"] = "تعذّر تشغيل فحص الاستوديو: %s" % exc
        return result
    except (OSError, subprocess.SubprocessError) as exc:
        result["stderr"] = "تعذّر تشغيل فحص الاستوديو: %s" % exc
        return result
    result["returncode"] = proc.returncode
    result["stdout"] = (proc.stdout or "")[-2000:]
    result["stderr"] = (proc.stderr or "")[-2000:]
    result["ok"] = proc.returncode == 0
    return result
