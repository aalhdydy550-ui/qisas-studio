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

القاعدة الذهبية — فشل مغلق (fail closed): أي تعذّر (ملف
مفقود، ffprobe غائب أو فاشل، مخرجات غير قابلة للقراءة، ملف
ليس فيديو) = فشل، أبدًا نجاح. لا تنتج هذه الدوال أي سلسلة
نجاح بلا ريندر مكتمل ومفحوص.
"""
import json
import os
import subprocess
import sys

__all__ = ["verify_export", "run_studio_check", "ExportCheckError"]

_FFPROBE_TIMEOUT = 60
_STUDIO_CHECK_TIMEOUT = 600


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
            capture_output=True, text=True, timeout=_FFPROBE_TIMEOUT)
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
                  require_audio=True):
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
        proc = subprocess.run(cmd, capture_output=True, text=True,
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
