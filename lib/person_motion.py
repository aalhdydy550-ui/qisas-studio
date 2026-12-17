#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""تحريك الأشخاص داخل الصورة نفسها (2026-12-17).

توضيح المستخدم: «قصدي خلي الصورة كأنها أشخاص تتحرك» —
لا كاميرا تنزلق ولا طبقات عمق فقط، بل رؤوس تنحني وتدور
قليلًا، وصدور تتنفس، وأيدٍ تضغط، وأجساد تتمايل داخل
الإطار بينما تبقى الخلفية شبه ثابتة.

التنفيذ محلي مجاني: حقل إزاحة ناعم (Gaussian) حول نقاط
تحكم على الرأس/الكتف/الصدر/اليد، يُطبَّق بتشويه عكسي
واستيفاء ثنائي. هذا «دمية» 2D صادقة الحدود: لا يولّد
أطرافًا جديدة ولا يفتح عينًا ولا يدير وجهًا ثلاثي الأبعاد؛
التحريك التوليدي الحقيقي (Wan/LTX) يحتاج GPU وذاكرة
أكبر بكثير من جهازنا الحالي (CPU و7.8GB بلا GPU).
النقاط تُمرَّر صراحة أو تُشتق من صناديق أشخاص معروفة من
بيانات توليد المشهد — لا ادعاء كشف تلقائي غير مقاس.
"""
import math
import os
import subprocess

__all__ = ["KINDS", "landmarks_from_boxes", "displacement",
           "warp_frame", "render_person_clip", "PersonMotionError"]


class PersonMotionError(RuntimeError):
    """خطأ تحريك أشخاص (رسالته عربية)."""


# kind -> (سرعة افتراضية بالدورة/ثانية، وصف عربي)
KINDS = {
    "head_nod": (0.28, "انحناء رأس"),
    "head_turn": (0.18, "التفات رأس خفيف"),
    "breathe": (0.22, "تنفس صدر"),
    "hand_press": (0.35, "ضغط يد"),
    "sway": (0.16, "تمايل جسد"),
    "shoulder": (0.22, "حركة كتف"),
}


def _check_point(p):
    try:
        x, y = float(p["x"]), float(p["y"])
        radius = float(p.get("radius", 0.16))
        dx, dy = float(p.get("dx", 0.0)), float(p.get("dy", 0.0))
    except (KeyError, TypeError, ValueError) as exc:
        raise PersonMotionError("نقطة تحكم غير صالحة: %r" % (p,)) from exc
    kind = str(p.get("kind", "sway"))
    if kind not in KINDS:
        raise PersonMotionError("نوع حركة شخص غير معروف: %s" % kind)
    if not (0.0 <= x <= 1.0 and 0.0 <= y <= 1.0):
        raise PersonMotionError("نقطة التحكم خارج الصورة")
    if not (0.03 <= radius <= 0.60):
        raise PersonMotionError("نصف قطر نقطة التحكم غير معقول")
    if abs(dx) > 0.08 or abs(dy) > 0.08:
        raise PersonMotionError(
            "إزاحة نقطة التحكم أكبر من حد الأمان (8% من العرض)")
    return {"x": x, "y": y, "radius": radius, "dx": dx, "dy": dy,
            "kind": kind,
            "phase": float(p.get("phase", 0.0)),
            "speed": float(p.get("speed", KINDS[kind][0]))}


def landmarks_from_boxes(boxes):
    """نقاط تحكم من صناديق أشخاص {x0,y0,x1,y1} بنسب 0..1.

    لكل شخص: رأس ينحني، وكتفان يتحركان عكسيًا قليلًا، وصدر
    يتنفس، ويد تضغط — بأطوار مختلفة حتى لا يتحرك الجميع
    كدمية واحدة متزامنة.
    """
    points = []
    for i, box in enumerate(boxes or []):
        try:
            x0, y0 = float(box["x0"]), float(box["y0"])
            x1, y1 = float(box["x1"]), float(box["y1"])
        except (KeyError, TypeError, ValueError) as exc:
            raise PersonMotionError(
                "صندوق شخص غير صالح: %r" % (box,)) from exc
        if not (0 <= x0 < x1 <= 1 and 0 <= y0 < y1 <= 1):
            raise PersonMotionError("صندوق الشخص خارج الصورة أو مقلوب")
        w, h = x1 - x0, y1 - y0
        cx = (x0 + x1) / 2.0
        phase = i * 0.37
        points += [
            {"x": cx, "y": y0 + 0.16 * h, "radius": max(0.10, w * 0.55),
             "dx": 0.006, "dy": 0.014, "kind": "head_nod",
             "phase": phase},
            {"x": x0 + 0.22 * w, "y": y0 + 0.34 * h,
             "radius": max(0.10, w * 0.5), "dx": -0.004, "dy": 0.007,
             "kind": "shoulder", "phase": phase + 0.5},
            {"x": x0 + 0.78 * w, "y": y0 + 0.34 * h,
             "radius": max(0.10, w * 0.5), "dx": 0.004, "dy": 0.007,
             "kind": "shoulder", "phase": phase},
            {"x": cx, "y": y0 + 0.52 * h, "radius": max(0.13, w * 0.7),
             "dx": 0.0, "dy": -0.008, "kind": "breathe",
             "phase": phase + 0.25},
            {"x": cx, "y": y0 + 0.72 * h, "radius": max(0.09, w * 0.45),
             "dx": 0.005, "dy": 0.006, "kind": "hand_press",
             "phase": phase + 0.75},
        ]
    if not points:
        raise PersonMotionError("لا صناديق أشخاص لتحريكها")
    return [_check_point(p) for p in points]


def displacement(point, t):
    """إزاحة نقطة عند زمن t بالثواني (بنسب من عرض الصورة)."""
    p = _check_point(point)
    a = 2.0 * math.pi * (p["speed"] * float(t) + p["phase"])
    kind = p["kind"]
    if kind == "head_nod":
        # نزول ثم عودة، لا اهتزاز جيبي حول الصفر فقط.
        pulse = 0.5 - 0.5 * math.cos(a)
        return p["dx"] * math.sin(a), p["dy"] * pulse
    if kind == "hand_press":
        pulse = max(0.0, math.sin(a)) ** 2
        return p["dx"] * pulse, p["dy"] * pulse
    if kind == "breathe":
        return p["dx"] * math.sin(a), p["dy"] * math.sin(a)
    return p["dx"] * math.sin(a), p["dy"] * math.sin(a + 0.6)


def _weights(size, points):
    import numpy as np
    w, h = size
    yy, xx = np.mgrid[0:h, 0:w].astype("float32")
    xx /= max(w - 1, 1)
    yy /= max(h - 1, 1)
    weights = []
    for p in points:
        # المسافة بوحدات العرض حتى لا تتمدد الدائرة عموديًا.
        d2 = ((xx - p["x"]) ** 2
              + ((yy - p["y"]) * h / w) ** 2)
        sigma = p["radius"]
        weights.append(np.exp(-d2 / (2.0 * sigma * sigma))
                       .astype("float32"))
    return xx, yy, weights


def warp_frame(image, landmarks, t, strength=1.0):
    """إطار واحد: الأشخاص يتحركون والخلفية شبه ثابتة."""
    import numpy as np
    from PIL import Image
    points = [_check_point(p) for p in (landmarks or [])]
    if not points:
        raise PersonMotionError("لا نقاط تحكم لتحريك الأشخاص")
    img = image.convert("RGB")
    w, h = img.size
    xx, yy, weights = _weights((w, h), points)
    total = np.zeros((h, w), dtype="float32")
    for weight in weights:
        total += weight
    denom = np.maximum(total, 1.0)
    move_x = np.zeros((h, w), dtype="float32")
    move_y = np.zeros((h, w), dtype="float32")
    for point, weight in zip(points, weights):
        dx, dy = displacement(point, t)
        move_x += weight * (dx * strength)
        move_y += weight * (dy * strength)
    move_x /= denom
    move_y /= denom
    # تشويه عكسي: كل بكسل ناتج يقرأ من موضعه قبل الحركة.
    src_x = np.clip((xx - move_x) * (w - 1), 0, w - 1)
    src_y = np.clip((yy - move_y * w / h) * (h - 1), 0, h - 1)
    x0 = np.floor(src_x).astype("int32")
    y0 = np.floor(src_y).astype("int32")
    x1 = np.minimum(x0 + 1, w - 1)
    y1 = np.minimum(y0 + 1, h - 1)
    fx = (src_x - x0)[..., None]
    fy = (src_y - y0)[..., None]
    arr = np.asarray(img).astype("float32")
    top = arr[y0, x0] * (1 - fx) + arr[y0, x1] * fx
    bottom = arr[y1, x0] * (1 - fx) + arr[y1, x1] * fx
    out = top * (1 - fy) + bottom * fy
    return Image.fromarray(np.clip(out, 0, 255).astype("uint8"))


def render_person_clip(image_path, duration, out_path, landmarks,
                       size=(720, 1280), fps=24, strength=1.0):
    """يرندر مقطع أشخاص يتحركون من صورة واحدة إلى mp4 صامت."""
    from PIL import Image
    if duration <= 0:
        raise PersonMotionError("مدة تحريك الأشخاص يجب أن تكون موجبة")
    if not os.path.isfile(image_path):
        raise PersonMotionError(
            "صورة تحريك الأشخاص غير موجودة: %s" % image_path)
    points = [_check_point(p) for p in (landmarks or [])]
    if not points:
        raise PersonMotionError("لا نقاط تحكم لتحريك الأشخاص")
    base = Image.open(image_path).convert("RGB").resize(size)
    frames = max(2, int(round(duration * fps)))
    os.makedirs(os.path.dirname(os.path.abspath(out_path)),
                exist_ok=True)
    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo",
         "-pix_fmt", "rgb24", "-s", "%dx%d" % size,
         "-r", str(fps), "-i", "-", "-an", "-c:v", "libx264",
         "-pix_fmt", "yuv420p", "-crf", "19", out_path],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL)
    try:
        for i in range(frames):
            t = i / fps
            proc.stdin.write(
                warp_frame(base, points, t, strength).tobytes())
        proc.stdin.close()
    except BrokenPipeError as exc:
        raise PersonMotionError("فشل ترميز مقطع الأشخاص") from exc
    if proc.wait() != 0:
        raise PersonMotionError("فشل ترميز مقطع الأشخاص")
    kinds = sorted({KINDS[p["kind"]][1] for p in points})
    return {"out": out_path, "frames": frames,
            "duration": float(duration), "points": len(points),
            "detail_ar": "أشخاص يتحركون داخل الصورة: "
                         + "، ".join(kinds)
                         + " (تشويه موضعي محلي، لا توليد Wan/LTX)"}
