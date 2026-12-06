#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""عيّنة المشهد الأول في وضع dry-run — جولة v0.1.37 (مقترح tinker رقم 7).

بعد طباعة الخطة في `batch --dry-run` و`daily --dry-run`، تُطبع
عيّنة المشهد الأول: نص الكابشن الأول كما سيظهر على الشاشة +
أول جملة سرد منطوقة + مدة المقطع الخام + سرعة atempo — ليمسك
أخطاء الصياغة قبل أي إنفاق Veo.

انحراف موثق عن صيغة التقرير: «مدة المقطع الخام (ffprobe)»
لا تنطبق حرفيًا على مشاريع OpenMontage — مشاهدها صور لا
مقاطع فيديو (ffprobe يعطي ~0.04ث للصورة، رقم مضلل). الرقم
المعروض هو مدة عرض الصورة من الإعدادات (image_clip_seconds)،
موسومًا صراحةً «صورة» لا فيديو.
"""
import os
import re

from lib import openmontage_stage

# --- إطار بداية أولًا (جولة أنماط v0.1.68) ---
# flow-agent §6.5: خطوتان منفصلتان — صورة مشهد ثم تحريك
# 8 ثوانٍ — مع حفظ مسار إطار البداية وإعادة استخدامه بدل
# إعادة التوليد. وgoogle-flow-mcp §6.5: انتقال 8 ثوانٍ بين
# صورتين ثابتتين (أول/أخير) كمدخل لتوليد الحركة.
# المقاس الافتراضي من الخريطة المركزية (lib.capabilities):
# 1024×1792 عمودي 9:16.
FIRST_FRAME_SECONDS = 8
FIRST_FRAME_SIZE = {"width": 1024, "height": 1792}
DEFAULT_ASPECT_RATIO = "9:16"


class FirstFrameError(Exception):
    """خطأ مواصفة إطار البداية — رسالة عربية."""


def _non_empty(value, name):
    """نص غير فارغ وإلا خطأ عربي."""
    if not isinstance(value, str) or not value.strip():
        raise FirstFrameError(
            "«%s» فارغ — اكتب وصفًا غير فارغ" % name)
    return value.strip()


def build_first_frame_spec(frame_prompt, aspect_ratio=None,
                           frame_path=None):
    """مواصفة إطار البداية (الخطوة الأولى قبل أي تحريك).

    frame_prompt: برومبت صورة المشهد الإنجليزي (غير فارغ).
    aspect_ratio: نسبة التوليد (الافتراضي 9:16 ← 1024×1792
    من الخريطة المركزية؛ ونسبة مجهولة تُرفض).
    frame_path: مسار الصورة المتوقع (أو None قبل التوليد).
    يرجع قاموسًا {frame_prompt, aspect_ratio, size,
    frame_path, duration_seconds} — وduration_seconds هنا
    مدة التحريك اللاحقة (8 ثوانٍ).
    """
    from lib import capabilities as caps_lib
    size = caps_lib.generation_size(aspect_ratio)
    ratio = (aspect_ratio.strip()
             if isinstance(aspect_ratio, str) and aspect_ratio.strip()
             else caps_lib.DEFAULT_ASPECT_RATIO)
    return {
        "frame_prompt": _non_empty(frame_prompt, "برومبت إطار البداية"),
        "aspect_ratio": ratio,
        "size": size,
        "frame_path": frame_path,
        "duration_seconds": FIRST_FRAME_SECONDS,
    }


def build_first_last_frame_spec(first_prompt, last_prompt,
                                duration_seconds=FIRST_FRAME_SECONDS,
                                aspect_ratio=None):
    """مواصفة انتقال إطار أول/أخير (8 ثوانٍ بين صورتين
    ثابتتين — مدخل توليد الحركة).

    first_prompt/last_prompt: برومبتا الصورتين الإنجليزيان
    (غير فارغين). duration_seconds: يجب أن تكون 8 ثوانٍ
    بالضبط (الانتقال المحدد في المسح) — غيرها تُرفض.
    aspect_ratio: نسبة التوليد (الافتراضي 9:16).
    يرجع قاموسًا {first_frame_prompt, last_frame_prompt,
    duration_seconds, aspect_ratio, size, transition}.
    """
    if isinstance(duration_seconds, bool) \
            or not isinstance(duration_seconds, (int, float)) \
            or duration_seconds != FIRST_FRAME_SECONDS:
        raise FirstFrameError(
            "انتقال الإطار الأول/الأخير 8 ثوانٍ بالضبط "
            "(وصلت: %s)" % (duration_seconds,))
    from lib import capabilities as caps_lib
    size = caps_lib.generation_size(aspect_ratio)
    ratio = (aspect_ratio.strip()
             if isinstance(aspect_ratio, str) and aspect_ratio.strip()
             else caps_lib.DEFAULT_ASPECT_RATIO)
    return {
        "first_frame_prompt": _non_empty(first_prompt,
                                         "برومبت الإطار الأول"),
        "last_frame_prompt": _non_empty(last_prompt,
                                        "برومبت الإطار الأخير"),
        "duration_seconds": FIRST_FRAME_SECONDS,
        "aspect_ratio": ratio,
        "size": size,
        "transition": ("first-to-last frame interpolation over "
                       "8 seconds, vertical 9:16"),
    }


def first_frame_record(frame_prompt, frame_path):
    """سجّل إطار بداية مولَّد: {frame_prompt, frame_path,
    aspect_ratio, size, exists} — exists تعني أن الملف
    موجود فعلًا على القرص (قابل لإعادة الاستخدام)."""
    spec = build_first_frame_spec(frame_prompt,
                                  frame_path=frame_path)
    spec["exists"] = (isinstance(frame_path, str)
                      and os.path.isfile(frame_path))
    return spec


def load_first_frame(frame_path):
    """أعد استخدام إطار بداية محفوظ: يرجع مساره إن كان
    الملف موجودًا، وإلا None (إشارة لإعادة التوليد —
    بلا توليد هنا)."""
    if isinstance(frame_path, str) and frame_path.strip() \
            and os.path.isfile(frame_path):
        return frame_path
    return None


def reuse_first_frame(frame_path):
    """اسم بديل لـ load_first_frame — إعادة استخدام مسار
    إطار بداية بدل إعادة توليده (أو None إن غاب الملف)."""
    return load_first_frame(frame_path)


def _first_sentence(text):
    """أول جملة غير فارغة في نص السرد."""
    for piece in re.split(r"[.!؟\n]+", text or ""):
        piece = piece.strip()
        if piece:
            return piece
    return ""


def first_scene_sample(cfg, project_name):
    """عيّنة المشهد الأول لمشروع OpenMontage جاهز.

    يرجع قاموسًا {hook, first_caption, first_sentence,
    clip_file, clip_seconds, clip_kind, atempo}، أو None إن
    كان المشروع غير موجود أو ناقصًا (لا استثناءات — العيّنة
    تجميلية ولا تفشل الخطة أبدًا).
    """
    cfg = cfg or {}
    root = ((cfg.get("openmontage") or {}).get("root")
            or "~/workspace/openmontage")
    try:
        project_path = openmontage_stage.find_project(root, project_name)
        hook, full_text = openmontage_stage.load_script(project_path)
        phrases = openmontage_stage.build_phrases(
            os.path.join(project_path, "artifacts", "captions.json"))
    except (ValueError, openmontage_stage.StageError):
        return None
    if not phrases:
        return None
    images_dir = os.path.join(project_path, "assets", "images")
    images = []
    if os.path.isdir(images_dir):
        images = sorted(
            f for f in os.listdir(images_dir)
            if f.lower().endswith((".jpg", ".jpeg", ".png")))
    clip_seconds = ((cfg.get("video") or {}).get("image_clip_seconds")
                    or 5)
    try:
        clip_seconds = float(clip_seconds)
    except (TypeError, ValueError):
        clip_seconds = 5
    atempo = ((cfg.get("narration") or {}).get("atempo") or 1.0)
    try:
        atempo = float(atempo)
    except (TypeError, ValueError):
        atempo = 1.0
    return {
        "project": project_name,
        "hook": hook,
        "first_caption": phrases[0]["text"],
        "first_sentence": _first_sentence(full_text),
        "clip_file": images[0] if images else None,
        "clip_seconds": clip_seconds,
        "clip_kind": "image",
        "atempo": atempo,
    }


def format_sample(sample):
    """نص عربي للعيّنة (للطباعة بعد الخطة في dry-run)."""
    lines = ["-- عيّنة المشهد الأول (قبل أي إنفاق) --",
             "الكابشن الأول كما سيظهر: «%s»"
             % sample["first_caption"],
             "أول جملة سرد منطوقة: «%s»"
             % sample["first_sentence"]]
    if sample.get("clip_file"):
        lines.append("المقطع الخام: صورة %s (تُعرض %.0f ثوانٍ)"
                     % (sample["clip_file"], sample["clip_seconds"]))
    else:
        lines.append("المقطع الخام: بلا صور في المشروع")
    lines.append("سرعة السرد atempo: %s" % (sample["atempo"],))
    return "\n".join(lines)
