#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""مشهد بصري محلي احتياطي — توليد برمجي من الصفر بـPillow.

الهدف (قرار المستخدم 2026-12-13 «كلها»): بديل مجاني محلي عند
نفاد حصص التوليد (Veo Lite بسقف 50 كريدت/يوم، أو غياب صور
مشاهد OpenMontage) حتى لا يتوقف خط النشر اليومي. لا نموذج
محلي للصور مثبت فعليًا في البيئة (Wan/LTX مذكوران كبديل
فيديو مستقبلي فقط، وOllama نصي)، فالبديل العملي بلا تنزيل
نماذج كبيرة وبلا خدمة مدفوعة هو رسم مشهد برمجي: تدرّج سماء
وشمس/قمر وتلال وبيوت ونخيل وظلال، حتمي بالبذرة (نفس العنوان
+ رقم المشهد = نفس الصورة)، مع نص عربي في لوحة أسفل الشاشة
فقط (قاعدة الصيغة الدائمة: لا نص أعلى الشاشة أبدًا) وشعار
الصفحة إن وُجد.

صدق التسمية: هذا رسم برمجي توضيحي، لا فن AI ولا رسم بشري،
ويُسجَّل في البيان باسم ``local-procedural-fallback`` حتى لا
يُقدَّم على أنه غير ذلك. حدوده: مشاهد رمزية عامة (قرية/واحة/
ليل) لا تجسّد شخصيات القصة ولا أحداثها — يكفي لاستمرار النشر
عند نفاد الحصة، ولا ينافس صور Veo/OpenMontage.

نقطة السقوط في خط الإنتاج: ``lib.openmontage_stage.stage``
يستدعي ``generate_scene_set`` عند غياب مجلد الصور أو خلوّه،
فيُنتج صور مشاهد من عبارات الكابشن بدل الفشل.

تعمل بـ ``python3 -m lib.local_scene --text "…" --out scene.jpg``
من ``~/workspace/studio/``، أو
``python3 -m unittest tests.test_local_scene_2026_12 -v``.
"""
import argparse
import hashlib
import json
import math
import os
import random
import sys

WIDTH = 1080
HEIGHT = 1920
ENGINE = "local-procedural-fallback"
PAGE_NAME = "قصص وعبر"
MAX_TEXT_CHARS = 220
MAX_SCENES = 24

# لوحة النص أسفل الشاشة فقط: تبدأ عند 68% من الارتفاع فأدنى،
# فلا يقترب أي نص من النصف العلوي أبدًا.
PANEL_TOP_RATIO = 0.685
PANEL_MARGIN = 56
GOLD = (232, 201, 106)
CREAM = (246, 236, 200)

_STUDIO_DIR = os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))
_FONT_CANDIDATES = (
    "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Bold.ttf",
    os.path.join(_STUDIO_DIR, "assets", "fonts",
                 "NotoNaskhArabic-Bold-subset.ttf"),
)
_LOGO_PATH = os.path.join(_STUDIO_DIR, "assets",
                          "qisas-logo-badge.png")

# لوحات زمن اليوم: (سماء علوية، سماء وسطى، أفق، قرص، تل بعيد،
# تل قريب، أرض، نجوم؟، نوافذ مضيئة؟)
_PALETTES = (
    {"name": "dawn", "sky": ((38, 52, 96), (150, 96, 96),
                             (242, 178, 110)),
     "disc": (255, 214, 150), "far": (96, 78, 96),
     "near": (58, 52, 66), "ground": (40, 36, 44),
     "stars": False, "windows": True, "moon": False},
    {"name": "oasis-day", "sky": ((64, 132, 186), (150, 202, 222),
                                  (234, 238, 204)),
     "disc": (255, 240, 190), "far": (110, 150, 128),
     "near": (72, 118, 84), "ground": (52, 92, 62),
     "stars": False, "windows": False, "moon": False},
    {"name": "dusk", "sky": ((46, 38, 88), (146, 78, 96),
                             (238, 158, 102)),
     "disc": (255, 196, 132), "far": (88, 66, 92),
     "near": (54, 44, 66), "ground": (36, 30, 44),
     "stars": True, "windows": True, "moon": False},
    {"name": "night", "sky": ((8, 14, 38), (26, 40, 78),
                              (66, 88, 128)),
     "disc": (238, 240, 226), "far": (34, 46, 74),
     "near": (24, 34, 56), "ground": (16, 24, 40),
     "stars": True, "windows": True, "moon": True},
    {"name": "desert", "sky": ((92, 162, 212), (198, 222, 226),
                               (248, 228, 182)),
     "disc": (255, 246, 204), "far": (216, 178, 118),
     "near": (196, 152, 92), "ground": (172, 128, 74),
     "stars": False, "windows": False, "moon": False},
)


class LocalSceneError(Exception):
    """خطأ في توليد المشهد المحلي (رسالته عربية)."""


def _seed_int(seed, index):
    digest = hashlib.sha256(
        ("%s|%d" % (seed or "", index)).encode("utf-8")).digest()
    return int.from_bytes(digest[:8], "big")


def palette_for(seed, index):
    """لوحة زمن اليوم حتميًا من البذرة ورقم المشهد — تتقدم
    اللوحات مع المشاهد كي لا تبدو الصور نسخة واحدة."""
    base = _seed_int(seed, 0) % len(_PALETTES)
    return _PALETTES[(base + index) % len(_PALETTES)]


def _font_path():
    for path in _FONT_CANDIDATES:
        if os.path.isfile(path):
            return path
    raise LocalSceneError(
        "خط عربي غير موجود في أي من: %s"
        % "، ".join(_FONT_CANDIDATES))


def _lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def _sky(width, height, palette):
    from PIL import Image
    top, mid, horizon = palette["sky"]
    strip = Image.new("RGB", (1, height))
    px = strip.load()
    horizon_y = int(height * 0.62)
    for y in range(height):
        if y < horizon_y // 2:
            color = _lerp(top, mid, y / max(1, horizon_y // 2))
        elif y < horizon_y:
            color = _lerp(mid, horizon,
                           (y - horizon_y // 2)
                           / max(1, horizon_y - horizon_y // 2))
        else:
            color = horizon
        px[0, y] = color
    return strip.resize((width, height))


def _hill(draw, width, base_y, amp, phase, color, height):
    points = []
    for x in range(0, width + 40, 40):
        y = base_y + amp * math.sin(phase + x / width * 5.2) \
            + amp * 0.45 * math.sin(phase * 1.7 + x / width * 11.0)
        points.append((x, y))
    points += [(width, height), (0, height)]
    draw.polygon(points, fill=color)


def _palm(draw, x, ground_y, scale, color, rng):
    top_x = x + int(46 * scale * rng.choice((-1, 1)))
    top_y = ground_y - int(300 * scale)
    draw.line([(x, ground_y), ((x + top_x) // 2,
                               (ground_y + top_y) // 2 + 24),
               (top_x, top_y)],
              fill=color, width=max(6, int(20 * scale)))
    for angle in range(-168, -8, 20):
        rad = math.radians(angle + rng.uniform(-5, 5))
        length = int(200 * scale)
        # سعفة منحنية متدلية: نقاط على قوس يصعد ثم يهبط.
        points = []
        for step in range(9):
            t = step / 8.0
            px = top_x + int(length * t * math.cos(rad))
            py = top_y + int(length * 0.52 * t * math.sin(rad)) \
                + int(118 * scale * t * t)
            points.append((px, py))
        draw.line(points, fill=color,
                  width=max(4, int(10 * scale)), joint="curve")


def _tree(draw, x, ground_y, scale, color):
    trunk_h = int(150 * scale)
    draw.rectangle([x - int(12 * scale), ground_y - trunk_h,
                    x + int(12 * scale), ground_y], fill=color)
    r = int(120 * scale)
    cy = ground_y - trunk_h - int(r * 0.55)
    for dx, dy, rr in ((0, 0, r), (-int(r * 0.62), int(r * 0.3),
                                   int(r * 0.72)),
                       (int(r * 0.62), int(r * 0.3),
                        int(r * 0.72))):
        draw.ellipse([x + dx - rr, cy + dy - rr,
                      x + dx + rr, cy + dy + rr], fill=color)


def _houses(draw, width, ground_y, color, rng, windows):
    x = int(width * 0.06)
    while x < width * 0.92:
        w = rng.randint(120, 210)
        h = rng.randint(110, 190)
        top = ground_y - h
        draw.rectangle([x, top, x + w, ground_y], fill=color)
        # قبة أو سقف مثلث بالتناوب — طابع قرية عربية رمزي.
        if rng.random() < 0.5:
            draw.pieslice([x + w * 0.18, top - h * 0.52,
                           x + w * 0.82, top + h * 0.28],
                          180, 360, fill=color)
        else:
            draw.polygon([(x - 14, top), (x + w + 14, top),
                          (x + w // 2, top - int(h * 0.42))],
                         fill=color)
        if windows:
            for _ in range(rng.randint(2, 5)):
                wx = x + rng.randint(18, max(20, w - 42))
                wy = top + rng.randint(26, max(30, h - 58))
                draw.rectangle([wx, wy, wx + 22, wy + 30],
                               fill=(255, 206, 110))
        x += w + rng.randint(26, 90)


def _wrap(draw, text, font, max_width):
    words = text.split()
    lines, cur = [], ""
    for word in words:
        trial = (cur + " " + word).strip()
        if draw.textlength(trial, font=font) <= max_width or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def _draw_panel(img, text):
    """لوحة النص أسفل الشاشة فقط + شعار الصفحة إن وُجد."""
    from PIL import Image, ImageDraw, ImageFont
    width, height = img.size
    panel_top = int(height * PANEL_TOP_RATIO)
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    od.rounded_rectangle(
        [PANEL_MARGIN, panel_top, width - PANEL_MARGIN,
         height - PANEL_MARGIN],
        radius=36, fill=(14, 12, 10, 205),
        outline=GOLD + (255,), width=3)
    img.paste(Image.alpha_composite(img.convert("RGBA"), overlay)
              .convert("RGB"), (0, 0))
    draw = ImageDraw.Draw(img)
    font_file = _font_path()
    max_width = width - 2 * PANEL_MARGIN - 110
    size, lines = 66, []
    while size >= 40:
        font = ImageFont.truetype(font_file, size)
        lines = _wrap(draw, text, font, max_width)
        if len(lines) <= 3:
            break
        size -= 4
    if len(lines) > 3:
        lines = lines[:3]
        lines[-1] = lines[-1].rstrip("،.") + "…"
    line_h = int(size * 1.5)
    block_h = line_h * len(lines)
    y = panel_top + ((height - PANEL_MARGIN - panel_top)
                     - block_h) // 2 - 26
    # فاصل ذهبي فوق النص داخل اللوحة.
    cx = width // 2
    draw.line([(cx - 110, y - 34), (cx + 110, y - 34)],
              fill=GOLD, width=5)
    draw.ellipse([cx - 9, y - 43, cx + 9, y - 25], fill=GOLD)
    for line in lines:
        draw.text((cx, y), line, font=font, fill=CREAM,
                  anchor="ma", direction="rtl", language="ar")
        y += line_h
    small = ImageFont.truetype(font_file, 38)
    draw.text((cx, height - PANEL_MARGIN - 66), PAGE_NAME,
              font=small, fill=GOLD, anchor="ma",
              direction="rtl", language="ar")
    if os.path.isfile(_LOGO_PATH):
        try:
            logo = Image.open(_LOGO_PATH).convert("RGBA")
            logo = logo.resize((118, 118))
            img.paste(logo, (PANEL_MARGIN + 22,
                             height - PANEL_MARGIN - 140), logo)
        except Exception:
            pass  # الشعار زينة؛ غيابه لا يعطّل البديل
    return panel_top


def render_scene_image(text, out_path, seed="", index=0,
                       width=WIDTH, height=HEIGHT):
    """ارسم مشهدًا محليًا واحدًا واحفظه JPG/PNG.

    يرجع قاموس وصف: المسار والمقاس والمحرك واللوحة — يُسجَّل
    في بيان الإنتاج حتى يظهر أنه بديل محلي لا صورة مولّدة
    بخدمة. يرفع LocalSceneError برسالة عربية عند أي نقص."""
    text = " ".join((text or "").split())
    if not text:
        raise LocalSceneError("نص المشهد فارغ — لا صورة بلا عبارة")
    if len(text) > MAX_TEXT_CHARS:
        text = text[:MAX_TEXT_CHARS].rsplit(" ", 1)[0] + "…"
    if not isinstance(index, int) or index < 0:
        raise LocalSceneError("رقم المشهد غير صالح: %r" % (index,))
    ext = os.path.splitext(out_path or "")[1].lower()
    if ext not in (".jpg", ".jpeg", ".png"):
        raise LocalSceneError(
            "امتداد الصورة غير مدعوم: %s (المسموح jpg/png)"
            % (ext or "بلا امتداد"))
    try:
        from PIL import ImageDraw
    except ImportError:
        raise LocalSceneError(
            "Pillow غير مثبتة — البديل المحلي يحتاجها "
            "(pip install pillow)")
    palette = palette_for(seed or text, index)
    rng = random.Random(_seed_int(seed or text, index))
    img = _sky(width, height, palette)
    draw = ImageDraw.Draw(img, "RGBA")
    horizon_y = int(height * 0.62)
    if palette["stars"]:
        for _ in range(190):
            sx = rng.randint(0, width)
            sy = rng.randint(0, int(height * 0.45))
            r = rng.choice((2, 2, 3))
            draw.ellipse([sx - r, sy - r, sx + r, sy + r],
                         fill=(255, 255, 240, rng.randint(90, 220)))
    # قرص الشمس/القمر مع هالة، موضعه يتحرك مع رقم المشهد.
    disc_r = int(width * (0.085 if palette["moon"] else 0.115))
    disc_x = int(width * (0.24 + 0.13 * (index % 5)))
    disc_y = int(height * (0.30 if palette["moon"] else 0.44))
    for glow_r, alpha in ((disc_r * 2.6, 36), (disc_r * 1.8, 58),
                          (disc_r * 1.35, 84)):
        draw.ellipse([disc_x - glow_r, disc_y - glow_r,
                      disc_x + glow_r, disc_y + glow_r],
                     fill=palette["disc"] + (alpha,))
    draw.ellipse([disc_x - disc_r, disc_y - disc_r,
                  disc_x + disc_r, disc_y + disc_r],
                 fill=palette["disc"] + (255,))
    if palette["moon"]:
        draw.ellipse([disc_x - disc_r + 44, disc_y - disc_r - 12,
                      disc_x + disc_r + 44, disc_y + disc_r - 12],
                     fill=palette["sky"][0] + (255,))
    # غيوم ناعمة.
    for _ in range(6):
        cx = rng.randint(60, width - 60)
        cy = rng.randint(int(height * 0.10), int(height * 0.34))
        cw = rng.randint(190, 380)
        for dx, dy, rr in ((0, 0, cw // 2),
                           (-cw // 3, 16, cw // 3),
                           (cw // 3, 16, cw // 3)):
            draw.ellipse([cx + dx - rr, cy + dy - rr // 3,
                          cx + dx + rr, cy + dy + rr // 3],
                         fill=(255, 255, 255, 44))
    # طيور رمزية بعيدة.
    for _ in range(5):
        bx = rng.randint(90, width - 90)
        by = rng.randint(int(height * 0.14), int(height * 0.30))
        s = rng.randint(16, 30)
        ink = (24, 24, 34, 190)
        draw.arc([bx - s, by - s // 2, bx, by + s // 2],
                 200, 330, fill=ink, width=5)
        draw.arc([bx, by - s // 2, bx + s, by + s // 2],
                 210, 340, fill=ink, width=5)
    _hill(draw, width, horizon_y - 70, 64, rng.uniform(0, 6),
          palette["far"] + (255,), height)
    _hill(draw, width, horizon_y + 46, 52, rng.uniform(0, 6),
          palette["near"] + (255,), height)
    ground_y = int(height * 0.735)
    draw.rectangle([0, ground_y, width, height],
                   fill=palette["ground"] + (255,))
    # طريق/مجرى فاتح من الأفق نحو المشاهد.
    draw.polygon([(int(width * 0.46), horizon_y + 90),
                  (int(width * 0.54), horizon_y + 90),
                  (int(width * 0.72), ground_y + 60),
                  (int(width * 0.28), ground_y + 60)],
                 fill=_lerp(palette["ground"], (238, 220, 180),
                            0.42) + (255,))
    # القرية والنخيل فوق حافة لوحة النص حتى لا تختفي خلفها.
    village_y = int(height * PANEL_TOP_RATIO) + 26
    _houses(draw, width, village_y,
            _lerp(palette["near"], (0, 0, 0), 0.35) + (255,),
            rng, palette["windows"])
    silhouette = _lerp(palette["ground"], (0, 0, 0), 0.45) + (255,)
    for x_ratio, scale in ((0.10, 1.0), (0.88, 1.12),
                           (0.72, 0.72)):
        _palm(draw, int(width * x_ratio), village_y + 30, scale,
              silhouette, rng)
    _tree(draw, int(width * 0.24), village_y + 24, 0.85,
          silhouette)
    _tree(draw, int(width * 0.62), village_y + 20, 0.62,
          silhouette)
    panel_top = _draw_panel(img, text)
    out_dir = os.path.dirname(os.path.abspath(out_path))
    os.makedirs(out_dir, exist_ok=True)
    if ext == ".png":
        img.save(out_path, "PNG")
    else:
        img.save(out_path, "JPEG", quality=90)
    return {"path": os.path.abspath(out_path), "width": width,
            "height": height, "engine": ENGINE,
            "palette": palette["name"], "index": index,
            "panel_top": panel_top,
            "bytes": os.path.getsize(out_path)}


def generate_scene_set(texts, out_dir, seed=""):
    """ولّد مجموعة صور مشاهد (scene1.jpg…) من عبارات القصة.

    نص فارغ يُتخطى؛ بلا أي نص صالح يُرفع خطأ عربي (فشل مغلق
    لا صور صامتة). يرجع (قائمة أسماء الملفات، قائمة الأوصاف)."""
    clean = [" ".join((t or "").split()) for t in (texts or [])]
    clean = [t for t in clean if t][:MAX_SCENES]
    if not clean:
        raise LocalSceneError(
            "لا عبارات مشاهد لتوليد البديل المحلي")
    os.makedirs(out_dir, exist_ok=True)
    names, metas = [], []
    for i, text in enumerate(clean):
        name = "scene%d.jpg" % (i + 1)
        metas.append(render_scene_image(
            text, os.path.join(out_dir, name), seed=seed, index=i))
        names.append(name)
    return names, metas


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="local_scene",
        description="مشهد بصري محلي احتياطي (رسم برمجي، "
                    "بلا خدمة مدفوعة)")
    parser.add_argument("--text", help="عبارة المشهد (أسفل الشاشة)")
    parser.add_argument("--out", help="مسار الصورة الناتجة jpg/png")
    parser.add_argument("--seed", default="",
                        help="بذرة الحتمية (عنوان القصة عادة)")
    parser.add_argument("--index", type=int, default=0,
                        help="رقم المشهد (يغيّر زمن اليوم)")
    args = parser.parse_args(argv)
    if not args.text or not args.out:
        parser.error("--text و--out مطلوبان")
    try:
        meta = render_scene_image(args.text, args.out,
                                  seed=args.seed, index=args.index)
    except LocalSceneError as e:
        print("خطأ: %s" % e, file=sys.stderr)
        return 1
    print(json.dumps(meta, ensure_ascii=False, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
