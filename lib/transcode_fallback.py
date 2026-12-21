#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""ترميز احتياطي بسلسلة مسارات — تكييف نمط Y2A-Auto.

عندهم: ترميز فيديو يسقط من HEVC إلى H.264 ومن x265 إلى x264
عند غياب المكتبة. عندنا (جولة التكييف الشامل 2026-12-12):
سلسلة ترميز ffmpeg عبر lib.route_fallback — libx264 أولًا
(مواصفة الاستوديو)، ثم libx265، ثم mpeg4 المدمج دائمًا —
بسجل محاولات معلن وتحقق ffprobe من الخرج قبل إعلان النجاح،
فلا يمرّ ملف ناقص على أنه نجاح. يُستخدم لتطبيع أي فيديو
لصيغة قابلة للنشر حين يفشل مسار التجميع الأساسي، ولتجميع
إطارات فيديو الاقتباس إن غاب libx264.

التنفيذ قابل للحقن (runner) للاختبار بلا ffmpeg حقيقي.
"""
import os
import subprocess

from lib import route_fallback

ROUTE_ALIASES = {"auto": "auto", "h264": "libx264",
                 "x264": "libx264", "hevc": "libx265",
                 "x265": "libx265", "mpeg4": "mpeg4"}
KNOWN_ROUTES = ("libx264", "libx265", "mpeg4")
AUTO_ORDER = ["libx264", "libx265", "mpeg4"]


class TranscodeError(Exception):
    """فشل كل مسارات الترميز (رسالته عربية مع سجل المحاولات)."""


def route_order(requested="auto"):
    """ترتيب مسارات لطلب مستخدم: auto=السلسلة، اسم=مسار واحد.

    اسم مجهول ← ValueError عربي (لا تخمين صامت).
    """
    normalized = route_fallback.normalize_route(
        requested, ROUTE_ALIASES, set(KNOWN_ROUTES) | {"auto"})
    if normalized is None:
        raise ValueError(
            "مسار ترميز غير معروف: %s — المتاح: auto, libx264, "
            "libx265, mpeg4" % requested)
    if normalized == "auto":
        return list(AUTO_ORDER)
    return [normalized]


def _ffmpeg_argv(video, out_path, codec, crf=20, fps=None):
    argv = ["ffmpeg", "-y", "-v", "error", "-i", video,
            "-c:v", codec]
    if codec == "libx264":
        argv += ["-profile:v", "high", "-level", "4.0",
                  "-preset", "veryfast", "-crf", str(crf)]
    elif codec == "libx265":
        argv += ["-preset", "veryfast", "-crf", str(crf + 4),
                  "-tag:v", "hvc1"]
    else:
        argv += ["-q:v", "3"]
    argv += ["-pix_fmt", "yuv420p"]
    if fps:
        argv += ["-r", str(fps)]
    argv += ["-c:a", "aac", "-movflags", "+faststart", out_path]
    return argv


def _default_runner(argv):
    return subprocess.run(argv, capture_output=True, text=True, errors="replace",
                          timeout=1800)


def _probe_ok(path, runner):
    try:
        proc = runner(["ffprobe", "-v", "error", "-show_entries",
                       "stream=codec_type", "-of", "csv=p=0", path])
    except Exception:
        return False
    return proc.returncode == 0 and "video" in (proc.stdout or "")


def transcode(video, out_path, requested="auto", crf=20,
              runner=None):
    """رمّز فيديو بسلسلة مسارات؛ أعد {route, output, route_log}.

    نجاح المسار = خروج صفر + ملف موجود + ffprobe يرى مسار
    فيديو. فشل الكل ← TranscodeError بسجل المحاولات.
    """
    if not os.path.isfile(video):
        raise TranscodeError("ملف الفيديو غير موجود: %s" % video)
    run = runner or _default_runner
    order = route_order(requested)
    directory = os.path.dirname(os.path.abspath(out_path))
    os.makedirs(directory, exist_ok=True)

    def attempt(codec):
        try:
            proc = run(_ffmpeg_argv(video, out_path, codec,
                                    crf=crf))
        except Exception as exc:
            return False, "تعذّر تشغيل ffmpeg: %s" % exc
        if proc.returncode != 0:
            return False, (proc.stderr or "ffmpeg فشل").strip()[-300:]
        if not os.path.isfile(out_path):
            return False, "ffmpeg خرج بلا ملف خرج"
        if not _probe_ok(out_path, run):
            return False, "الخرج بلا مسار فيديو مقروء (ffprobe)"
        return True, {"output": out_path, "codec": codec,
                      "size_bytes": os.path.getsize(out_path)}

    route, value, log = route_fallback.run_route_chain(order,
                                                       attempt)
    if route is None:
        details = "؛ ".join("%s: %s" % (e["route"], e["detail"])
                            for e in log)
        raise TranscodeError(
            "فشل الترميز بكل المسارات (%s)" % details)
    return {"route": route, "output": value["output"],
            "codec": value["codec"],
            "size_bytes": value["size_bytes"], "route_log": log}
