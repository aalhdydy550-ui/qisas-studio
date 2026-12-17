#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""تحريك داخل الصورة نفسها ببارالاكس طبقات (2026-12-17).

تصحيح المستخدم: «مش تخلي الفيديوهات تتحرك ولكن خلي الصور
كأنها تتحرك» — أي عناصر الصورة تتحرك نسبة لبعضها، لا كاميرا
تنزلق فوق صورة جامدة. هنا عمق تقديري محلي (أسفل الصورة
أقرب، المركز أقرب، التفاصيل الحادة أقرب) يُقسّم الصورة ثلاث
طبقات مريّشة الحواف: خلفية مموّهة مكتملة، ووسط، ومقدّمة.
كل طبقة تنزاح بمقدار مختلف وتتنفس المقدّمة بحجم طفيف،
فتتحرك العناصر داخل الإطار فعلًا. بلا نموذج مدفوع وبلا
شبكة؛ العمق تقدير معلن لا قياس، والوجوه لا تُعاد رسمها.
"""
import math
import os
import subprocess

__all__ = ["estimate_depth", "split_layers", "render_parallax_clip",
           "ParallaxError"]


class ParallaxError(RuntimeError):
    """خطأ بارالاكس الصورة (رسالته عربية)."""


def estimate_depth(image):
    """خريطة عمق تقديرية 0..1 (1 = الأقرب) من صورة PIL."""
    import numpy as np
    from PIL import ImageFilter
    small = image.convert("RGB").resize((180, 320))
    arr = np.asarray(small).astype("float32") / 255.0
    h, w = arr.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype("float32")
    vertical = yy / max(h - 1, 1)              # الأسفل أقرب
    cx, cy = (xx / w - 0.5) * 2, (yy / h - 0.45) * 2
    center = 1.0 - np.clip(np.sqrt(cx ** 2 + cy ** 2) / 1.4, 0, 1)
    gray = arr.mean(axis=2)
    blur = np.asarray(small.convert("L").filter(
        ImageFilter.GaussianBlur(3))).astype("float32") / 255.0
    detail = np.clip(np.abs(gray - blur) * 6.0, 0, 1)
    sat = arr.max(axis=2) - arr.min(axis=2)
    depth = (0.45 * vertical + 0.30 * center
             + 0.15 * detail + 0.10 * sat)
    lo, hi = float(depth.min()), float(depth.max())
    if hi - lo < 1e-6:
        return np.full((h, w), 0.5, dtype="float32")
    return ((depth - lo) / (hi - lo)).astype("float32")


def split_layers(image, size=(720, 1280)):
    """ثلاث طبقات RGBA مريّشة: (خلفية مكتملة، وسط، مقدّمة)."""
    import numpy as np
    from PIL import Image, ImageFilter
    base = image.convert("RGB").resize(size)
    depth = np.asarray(Image.fromarray(
        (estimate_depth(base) * 255).astype("uint8")).resize(
            size, Image.BILINEAR)).astype("float32") / 255.0

    def band(lo, hi, feather=0.12):
        a = np.clip((depth - lo) / feather, 0, 1) * np.clip(
            (hi - depth) / feather + 1, 0, 1)
        return (a * 255).astype("uint8")

    bg = base.filter(ImageFilter.GaussianBlur(6)).convert("RGBA")
    layers = [bg]
    for lo, hi in ((0.38, 0.72), (0.62, 1.01)):
        layer = base.convert("RGBA")
        alpha = Image.fromarray(band(lo, hi)).filter(
            ImageFilter.GaussianBlur(4))
        layer.putalpha(alpha)
        layers.append(layer)
    return layers


def _frame(layers, size, t, strength=1.0):
    """إطار واحد: كل طبقة تنزاح بقدر عمقها + تنفس المقدّمة."""
    from PIL import Image
    w, h = size
    sway = math.sin(t * math.pi)          # ذهاب وعودة ناعمة
    push = t                              # تقدم للأمام
    shifts = [(-6 * sway - 2 * push), (4 * sway),
              (14 * sway + 6 * push)]
    canvas = Image.new("RGBA", size)
    for layer, dx in zip(layers, shifts):
        scale = 1.04 + (0.03 * push if layer is layers[-1] else 0)
        nw, nh = int(w * scale), int(h * scale)
        big = layer.resize((nw, nh), Image.BILINEAR)
        x = int((w - nw) / 2 + dx * strength)
        y = int((h - nh) / 2 - (3 * sway if layer is layers[-1]
                                else 0))
        canvas.alpha_composite(big, (x, y))
    return canvas.convert("RGB")


def render_parallax_clip(image_path, duration, out_path,
                         size=(720, 1280), fps=24, strength=1.0):
    """يرندر مقطع بارالاكس من صورة واحدة إلى mp4 صامت."""
    from PIL import Image
    if duration <= 0:
        raise ParallaxError("مدة البارالاكس يجب أن تكون موجبة")
    if not os.path.isfile(image_path):
        raise ParallaxError("صورة البارالاكس غير موجودة: %s"
                            % image_path)
    layers = split_layers(Image.open(image_path), size)
    frames = max(2, int(round(duration * fps)))
    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", "%dx%d" % size, "-r", str(fps), "-i", "-",
         "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20",
         out_path],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL)
    try:
        for i in range(frames):
            t = i / max(frames - 1, 1)
            proc.stdin.write(_frame(layers, size, t,
                                    strength).tobytes())
        proc.stdin.close()
    except BrokenPipeError as exc:
        raise ParallaxError("فشل ترميز مقطع البارالاكس") from exc
    if proc.wait() != 0:
        raise ParallaxError("فشل ترميز مقطع البارالاكس")
    return {"out": out_path, "frames": frames, "duration": duration,
            "detail_ar": "بارالاكس طبقات داخل الصورة: مقدّمة "
                         "ووسط وخلفية تتحرك بنسب مختلفة"}
