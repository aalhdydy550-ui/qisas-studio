#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""خطة بصرية وبواباتها قبل الرندر — أنماط ثلاث مهارات من الصفر.

المصادر المفحوصة ساكنًا (2026-12-16، مهارات خاصة مثبّتة):
explainer-video (خطة لقطات مربوطة بالسرد وخطّاف 3 ثوانٍ
واستعارة بصرية وبذرة حتمية وبوابة قراءة/مناطق أمان)،
وbanana3-25d-parallax (خطة طبقات ومخاطرها وفحص إعادة تركيب
وكاميرا متعددة المستويات بهامش أمان)، وGPT-code-video-skills
(مسبار مرجع محلي وبوابة تصنيف أمان لمهارة خارجية). لا كود ولا
نص من أيٍّ منها، ولا تنفيذ لأدواتها، ولا شبكة ولا توليد مدفوع.

أمر واحد متماسك ``visual-plan`` — تخطيط وفحص قبل أي رندر:
- ``explainer``: سطور سرد ← لقطات موقوتة بتناسب الكلمات،
  استعارة بصرية لكل سطر (خريطة/خط زمني/مقياس/عداد/مقارنة/
  مشهد)، خطّاف أول 3 ثوانٍ يُحذَّر إن ضعف، وبذرة مشهد
  مسجلة (ممرَّرة أو مشتقة حتميًا من النص) لإعادة إنتاج مطابقة.
- ``readcheck``: بوابة قراءة هندسية لعناصر بكسور 0–1 من
  الإطار: مناطق أمان، منع نص أعلى، تداخل نصوص، حد خط
  أدنى، وكثافة حروف — تكمل فحص html-frame البنيوي.
- ``parallax``: خطة طبقات عمق (3–6 غالبًا) بمخاطر معلنة
  وعلاجها، وتحويل كاميرا لكل طبقة بحسب عمقها، وهامش أمان
  (overscan) محسوب يمنع ظهور حواف فارغة.
- ``recompose``: مقارنة أصل بصورة إعادة تركيب طبقاته
  (MAE وSSIM عالمي وPSNR) بعتبات قبول/تحذير/رفض — الأصل
  مرجع، وأي انزياح أو إعادة رسم ملامح تُرفض قبل الحركة.
- ``ref-probe``: مسبار ملف محلي نملكه فقط (إقرار --owned):
  بيانات ffprobe إن وُجدت وحدود لقطات معلنة ← مواصفة مرجع
  بنيوية تغذّي فحص مطابقة html-frame fidelity. بنية وإيقاع
  فقط، لا نسخ مادة.
- ``skill-gate``: تصنيف أمان ساكن لأي مهارة/مجلد خارجي قبل
  أي تجربة: ترخيص وشبكة وكوكيز ودفع وتنفيذ وأسرار بيئة —
  حكم SAFE/CAUTION/REJECT بأدلة، بلا تنفيذ أي شيء منه.

ما لم يُبنَ عمدًا: عتبة LUFS موجودة أصلًا في lib.audio_qc
(تحذير خارج -21..-15 ورفض تحت -40) فلا تكرار؛ وكتالوج
الأساليب موجود في scene-style؛ وفصل الطبقات التوليدي
المدفوع مرفوض بلا موافقة مبلغ — هنا خطته وفحصه فقط.
"""
import hashlib
import json
import math
import os
import re
import shutil
import subprocess

CARD = {
    "sources": [
        "explainer-video (مهارة خاصة، فحص ساكن 2026-12-16)",
        "banana3-25d-parallax (مهارة خاصة، فحص ساكن 2026-12-16)",
        "GPT-code-video-skills (مهارة خاصة، فحص ساكن 2026-12-16)",
        "animation-skills/claude-animation-skills/Invokard/"
        "Motion Master/Madhav/TikTok Video Skills/VYBE "
        "(فحص ساكن 2026-12-17)",
        "Fouda Studio — صفحة هبوط برنامج ويندوز مدفوع مغلق "
        "(فحص ساكن 2026-12-17؛ المستودع صفحة فقط)"],
    "taken": ["خطة لقطات مربوطة بسطور السرد وخطّاف 3 ثوانٍ",
              "استعارة بصرية من طبيعة الفكرة وبذرة مشهد مسجلة",
              "بوابة قراءة/مناطق أمان هندسية قبل الرندر",
              "خطة طبقات parallax بمخاطر وعلاج وهامش أمان محسوب",
              "فحص إعادة تركيب SSIM/MAE مقابل الأصل",
              "مسبار مرجع محلي لملف نملكه يغذّي html-frame fidelity",
              "بوابة تصنيف أمان ساكنة لمهارة خارجية قبل تجربتها",
              "buckets تراخيص وspec مشهد وcontact sheet أمان",
              "interrupts كل ≤5ث وعداد إطاري وأسماء سفلية",
              "QC بميزانية إصلاح وصدق تدهور وseries bible",
              "كاميرا وجه منعمّة بلا هوية وتدقيق easing",
              "beat-map قص على الإيقاع وحماية الهوك",
              "dub-plan تفريغ/ترجمة/صوت/ترجمة ببوابة حقوق",
              "image-studio وfx-catalog وkeyframe-timeline",
              "audio-chain وexport-presets وstudio-map صادقة"],
    "rejected": ["تنفيذ كود المصادر أو تثبيت أدواتها/حزمها",
                 "فصل طبقات توليدي مدفوع بلا موافقة مبلغ",
                 "كوكيز/جلسات حساب جوجل أو أي خدمة توليد",
                 "تقليد هوية قناة أو إعادة بناء مادة بلا حقوق",
                 "عتبة LUFS جديدة — موجودة في lib.audio_qc",
                 "تحميل/تشغيل برنامج Fouda أو اشتراكه المدفوع "
                 "بلا موافقة مبلغ صريحة",
                 "تفعيل بكود جهاز عبر واتساب أو أي بصمة جهاز",
                 "استنساخ صوت/وجه غيرنا في الدبلجة أو الصور"],
    "verdict": "تخطيط وفحص محليان فقط؛ الرندر يبقى خط "
               "melt/Concat، والسرد راوٍ رجل ونص أسفل الصورة.",
}

# استعارات بصرية: كلمات مفتاحية عربية ← شكل بصري واحد واضح.
_METAPHORS = (
    ("map", "خريطة مسار", ("سافر", "رحلة", "طريق", "مدينة",
                           "قرية", "مسافة", "وصل", "غادر")),
    ("timeline", "خط زمني", ("سنة", "عام", "تاريخ", "قبل",
                             "بعد", "جيل", "قرن", "أيام")),
    ("scale", "مقارنة بالمقياس", ("أكبر", "أضعاف", "ضعف",
                                  "متر", "كيلو", "ثروة",
                                  "مليون", "ألف")),
    ("counter", "عداد تراكم", ("كل يوم", "زاد", "تراكم",
                               "عدد", "جمع", "ادّخر", "ادخر")),
    ("compare", "مقارنة وجهين", ("مقابل", "بينما", "أما",
                                 "لكن", "في المقابل")),
)
_HOOK_MARKS = ("؟", "?", "فجأة", "لكن", "سر", "لماذا", "كيف",
               "ماذا", "تخيّل", "تخيل")
_DIGITS = re.compile(r"[0-9٠-٩]")


class VisualPlanError(ValueError):
    """خطأ مدخل خطة بصرية (رسالته عربية)."""


def _seed_for(text, seed=None):
    if seed is not None:
        return int(seed)
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    return int(digest[:8], 16)


def explainer_plan(lines, duration=55.0, seed=None, title=""):
    """خطة لقطات مربوطة بسطور السرد — بلا رندر وبلا شبكة.

    التوقيت بتناسب عدد كلمات كل سطر داخل المدة الكلية،
    واللقطة الأولى خطّافًا: تُحذَّر إن خلت من سؤال/مفارقة/
    رقم. البذرة واحدة للخطة ولكل لقطة بذرة مشتقة منها
    حتميًا، فإعادة التشغيل بنفس المدخلات تعطي نفس الخطة.
    """
    lines = [str(x).strip() for x in (lines or []) if str(x).strip()]
    if not lines:
        raise VisualPlanError("explainer يحتاج سطر سرد واحدًا على الأقل")
    duration = float(duration)
    if not 5 <= duration <= 180:
        raise VisualPlanError("المدة بين 5 و180 ثانية")
    base_seed = _seed_for("\n".join(lines), seed)
    weights = [max(1, len(x.split())) for x in lines]
    total_w = float(sum(weights))
    shots, start, warnings = [], 0.0, []
    for i, (line, weight) in enumerate(zip(lines, weights)):
        span = duration * weight / total_w
        if i == len(lines) - 1:
            span = duration - start
        metaphor, visual = "scene", "مشهد قصصي واحد واضح"
        for key, label, words in _METAPHORS:
            if any(w in line for w in words):
                metaphor, visual = key, label
                break
        shots.append({
            "index": i + 1, "start": round(start, 2),
            "end": round(start + span, 2),
            "duration": round(span, 2), "narration": line,
            "metaphor": metaphor, "visual_ar": visual,
            "text_zone": "bottom",
            "transition": "قطع" if i else "افتتاحية خطّاف",
            "seed": (base_seed + i * 7919) % (2 ** 31)})
        start += span
    hook = lines[0]
    if not (any(m in hook for m in _HOOK_MARKS)
            or _DIGITS.search(hook)):
        warnings.append(
            "اللقطة الأولى بلا خطّاف ظاهر (سؤال/مفارقة/رقم) — "
            "أعد صياغة أول سطر ليشدّ في أول 3 ثوانٍ")
    if shots[0]["duration"] > 6:
        warnings.append(
            "اللقطة الأولى %.1fث — الخطّاف يُفهم في أول 3 ثوانٍ؛ "
            "قصّر السطر الأول" % shots[0]["duration"])
    return {"title": title, "duration": duration,
            "seed": base_seed, "shots": shots,
            "warnings": warnings,
            "note_ar": "خطة فقط — راجع لقطات ثابتة وبوابة "
                       "readcheck قبل أي رندر"}


# بوابة القراءة: كسور إطار 0–1، هامش أمان جانبي 5%، ونص
# لا يبدأ فوق 35% من الارتفاع (وسط/أسفل فقط أبدًا أعلى).
SAFE_MARGIN = 0.05
TEXT_TOP_LIMIT = 0.35
MIN_FONT_PX = 28.0          # عند عرض 720؛ يُقاس تناسبيًا
OVERLAP_LIMIT = 0.25        # نسبة من مساحة العنصر الأصغر


def readcheck(elements, width=720, height=1280):
    """فحص قراءة/مناطق أمان هندسي لعناصر مرسومة بالكود.

    كل عنصر: id/kind/text/x/y/w/h (كسور 0–1) وfont_px
    اختياري. أخطاء تمنع التصدير، وتحذيرات تُراجع بصريًا.
    """
    if not isinstance(elements, list) or not elements:
        raise VisualPlanError("readcheck يحتاج قائمة عناصر غير فارغة")
    width, height = float(width), float(height)
    if width <= 0 or height <= 0:
        raise VisualPlanError("أبعاد إطار غير صالحة")
    min_font = MIN_FONT_PX * width / 720.0
    errors, warnings, boxes = [], [], []
    for pos, el in enumerate(elements):
        if not isinstance(el, dict):
            raise VisualPlanError("عنصر %d ليس قاموسًا" % (pos + 1))
        eid = str(el.get("id") or "el-%d" % (pos + 1))
        try:
            x, y = float(el["x"]), float(el["y"])
            w, h = float(el["w"]), float(el["h"])
        except (KeyError, TypeError, ValueError):
            errors.append("%s: صندوق x/y/w/h مفقود أو غير رقمي" % eid)
            continue
        boxes.append((eid, el, x, y, w, h))
        if w <= 0 or h <= 0 or x < 0 or y < 0 \
                or x + w > 1 or y + h > 1:
            errors.append("%s: خارج الإطار أو بلا مساحة" % eid)
            continue
        if x < SAFE_MARGIN or x + w > 1 - SAFE_MARGIN:
            warnings.append(
                "%s: يلامس منطقة قصّ المنصة الجانبية (هامش %.0f%%)"
                % (eid, SAFE_MARGIN * 100))
        if el.get("kind") == "text":
            if y < TEXT_TOP_LIMIT:
                errors.append(
                    "%s: نص أعلى الشاشة ممنوع — وسط/أسفل فقط" % eid)
            font = el.get("font_px")
            if font is not None and float(font) < min_font:
                errors.append(
                    "%s: خط %.0fpx دون حد القراءة %.0fpx على الهاتف"
                    % (eid, float(font), min_font))
            text = str(el.get("text") or "")
            if text and font:
                # تقدير عرض عربي تقريبي: 0.55×حجم الخط للحرف.
                per_line = max(1.0, (w * width)
                               / (0.55 * float(font)))
                lines_needed = math.ceil(len(text) / per_line)
                if lines_needed > 2:
                    warnings.append(
                        "%s: نص يحتاج ~%d أسطر — قصّره أو كبّر "
                        "الصندوق (سطرا كابشن حدًّا)" % (eid, lines_needed))
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            a, b = boxes[i], boxes[j]
            if a[1].get("kind") != "text" \
                    or b[1].get("kind") != "text":
                continue
            ox = max(0.0, min(a[2] + a[4], b[2] + b[4])
                     - max(a[2], b[2]))
            oy = max(0.0, min(a[3] + a[5], b[3] + b[5])
                     - max(a[3], b[3]))
            smaller = min(a[4] * a[5], b[4] * b[5])
            if smaller > 0 and ox * oy / smaller > OVERLAP_LIMIT:
                errors.append(
                    "%s يتداخل مع %s بنسبة %.0f%% — نصان لا "
                    "يُقرآن معًا" % (a[0], b[0],
                                     100 * ox * oy / smaller))
    return {"ok": not errors, "errors": errors,
            "warnings": warnings, "elements": len(elements),
            "width": int(width), "height": int(height)}


# مخاطر فصل طبقات معروفة وعلاج كلٍّ منها قبل أي توليد.
LAYER_RISKS = {
    "frame": "إطار خارجي: اقصصه قبل الفصل حتى لا يصير طبقة",
    "watermark": "علامة مائية: لا تستخدم الصورة أو أعد توليدها "
                 "بملكيتنا — لا إزالة لعلامة الغير",
    "water-reflection": "انعكاس ماء: أبقه مع الخلفية لا طبقة مستقلة",
    "rain": "مطر مرسوم: يتشوّه عند الفصل — أبقه خلفية أو احذفه",
    "crossing": "عناصر متقاطعة: افصل المتقاطع الأمامي أولًا "
                "وراجع الحواف عند نقطة التقاطع",
    "hair": "شعر/حواف دقيقة: راجع قناع الشفافية مكبّرًا قبل الحركة",
    "text": "نص مدمج: لا يفصل — النص العربي يُضاف أسفل الصورة "
            "في الاستوديو لاحقًا",
    "face": "وجه: أي إعادة رسم ملامح عند الفصل سبب رفض للطبقة",
}
CAMERA_MOVES = ("push-in", "pull-out", "pan", "orbit-lite",
                "loop-sway")


def parallax_plan(layers, camera="push-in", shift_pct=4.0,
                  zoom_pct=6.0, margin_pct=None):
    """خطة طبقات parallax وكاميرا متعددة المستويات.

    كل طبقة: name وdepth ‏(0 خلفية بعيدة – 1 مقدمة) وrisks
    اختيارية من LAYER_RISKS. إزاحة كل طبقة = shift×depth،
    وهامش الأمان المطلوب = أقصى إزاحة + نصف زوم، فلا تظهر
    حواف فارغة عند أقصى حركة. بلا توليد وبلا رندر.
    """
    if camera not in CAMERA_MOVES:
        raise VisualPlanError(
            "حركة كاميرا غير معروفة: %s (المتاح: %s)"
            % (camera, "، ".join(CAMERA_MOVES)))
    if not isinstance(layers, list) or len(layers) < 2:
        raise VisualPlanError("parallax يحتاج طبقتين على الأقل")
    shift_pct, zoom_pct = float(shift_pct), float(zoom_pct)
    if not 0 <= shift_pct <= 20 or not 0 <= zoom_pct <= 30:
        raise VisualPlanError("إزاحة 0–20% وزوم 0–30% فقط")
    warnings, planned, depths = [], [], []
    if not 3 <= len(layers) <= 6:
        warnings.append(
            "%d طبقات — الغالب المفيد 3–6؛ أكثر من ذلك يرفع "
            "كلفة الفصل وخطأ الحواف" % len(layers))
    for pos, layer in enumerate(layers):
        if isinstance(layer, str):
            layer = {"name": layer,
                     "depth": pos / max(1, len(layers) - 1)}
        name = str(layer.get("name") or "طبقة-%d" % (pos + 1))
        try:
            depth = float(layer["depth"])
        except (KeyError, TypeError, ValueError):
            raise VisualPlanError(
                "طبقة %s بلا depth رقمي 0–1" % name)
        if not 0 <= depth <= 1:
            raise VisualPlanError(
                "عمق طبقة %s خارج 0–1: %s" % (name, depth))
        depths.append(depth)
        risks = []
        for risk in layer.get("risks") or []:
            if risk in LAYER_RISKS:
                risks.append({"risk": risk,
                              "mitigation_ar": LAYER_RISKS[risk]})
            else:
                warnings.append(
                    "%s: خطر غير معروف %r — سمّه من: %s"
                    % (name, risk, "، ".join(sorted(LAYER_RISKS))))
        planned.append({
            "name": name, "depth": depth,
            "shift_pct": round(shift_pct * depth, 2),
            "scale_from": 1.0,
            "scale_to": round(1 + zoom_pct / 100.0 * depth, 4)
            if camera in ("push-in", "orbit-lite") else
            round(1 + zoom_pct / 100.0 * (1 - depth), 4),
            "risks": risks})
    if len(set(depths)) != len(depths):
        warnings.append("أعماق مكررة — طبقتان بنفس السرعة لا "
                        "تصنعان عمقًا؛ فرّق الأعماق")
    required = round(max(p["shift_pct"] for p in planned)
                     + zoom_pct / 2.0, 2)
    errors = []
    if margin_pct is not None and float(margin_pct) < required:
        errors.append(
            "هامش أمان %.1f%% دون المطلوب %.1f%% — ستظهر حواف "
            "فارغة عند أقصى حركة" % (float(margin_pct), required))
    return {"ok": not errors, "errors": errors,
            "warnings": warnings, "camera": camera,
            "layers": planned,
            "required_margin_pct": required,
            "overscan_scale": round(1 + 2 * required / 100.0, 4),
            "note_ar": "خطة فقط — فصل الطبقات التوليدي مدفوع "
                       "ويحتاج موافقة مبلغ، ثم recompose قبل الحركة"}


def compare_pixels(a, b):
    """MAE/PSNR/SSIM عالمي لقائمتين رماديتين بنفس الطول (خالصة)."""
    if not a or len(a) != len(b):
        raise VisualPlanError("مقارنة بكسلات تحتاج قائمتين بنفس الطول")
    n = len(a)
    mae = sum(abs(x - y) for x, y in zip(a, b)) / n
    mse = sum((x - y) ** 2 for x, y in zip(a, b)) / n
    psnr = float("inf") if mse == 0 else 10 * math.log10(
        255.0 ** 2 / mse)
    ma, mb = sum(a) / n, sum(b) / n
    va = sum((x - ma) ** 2 for x in a) / n
    vb = sum((y - mb) ** 2 for y in b) / n
    cov = sum((x - ma) * (y - mb) for x, y in zip(a, b)) / n
    c1, c2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    ssim = ((2 * ma * mb + c1) * (2 * cov + c2)
            / ((ma ** 2 + mb ** 2 + c1) * (va + vb + c2)))
    return {"mae": round(mae, 3),
            "psnr": None if psnr == float("inf") else round(psnr, 2),
            "ssim": round(ssim, 4), "pixels": n}


def _load_gray(path):
    """بكسلات رمادية (قائمة، عرض، ارتفاع): Pillow أو PPM خام."""
    path = os.path.abspath(os.path.expanduser(path))
    if not os.path.isfile(path):
        raise VisualPlanError("ملف الصورة غير موجود: %s" % path)
    try:
        from PIL import Image
        with Image.open(path) as img:
            gray = img.convert("L")
            flat = getattr(gray, "get_flattened_data", None)
            pixels = list(flat()) if flat else list(gray.getdata())
            return pixels, gray.width, gray.height
    except ImportError:
        pass
    with open(path, "rb") as fh:
        data = fh.read()
    match = re.match(rb"(P[56])\s+(\d+)\s+(\d+)\s+(\d+)\s", data)
    if not match or int(match.group(4)) != 255:
        raise VisualPlanError(
            "بلا Pillow لا تُقرأ إلا PPM ‏(P5/P6) بعمق 255: %s" % path)
    kind = match.group(1)
    w, h = int(match.group(2)), int(match.group(3))
    raw = data[match.end():]
    if kind == b"P5":
        pixels = list(raw[:w * h])
    else:
        pixels = [round(0.299 * raw[i] + 0.587 * raw[i + 1]
                        + 0.114 * raw[i + 2])
                  for i in range(0, w * h * 3, 3)]
    if len(pixels) != w * h:
        raise VisualPlanError("PPM ناقص البكسلات: %s" % path)
    return pixels, w, h


def recompose_check(original, recomposed):
    """حكم إعادة تركيب طبقات مقابل الأصل قبل أي حركة."""
    a, wa, ha = _load_gray(original)
    b, wb, hb = _load_gray(recomposed)
    if (wa, ha) != (wb, hb):
        raise VisualPlanError(
            "أبعاد مختلفة: أصل %dx%d وإعادة تركيب %dx%d — "
            "الطبقات بنفس أبعاد الأصل شرطًا" % (wa, ha, wb, hb))
    metrics = compare_pixels(a, b)
    if metrics["ssim"] >= 0.95 and metrics["mae"] <= 6:
        level, ok = "ok", True
        verdict = "إعادة التركيب مطابقة — امضِ للحركة"
    elif metrics["ssim"] >= 0.90 and metrics["mae"] <= 12:
        level, ok = "warn", True
        verdict = "انحراف ملحوظ — راجع الحواف والوجه مكبّرًا قبل الحركة"
    else:
        level, ok = "reject", False
        verdict = "إعادة التركيب لا تطابق الأصل — أعد الطبقة المنزاحة وحدها"
    return {"ok": ok, "level": level, "verdict_ar": verdict,
            "width": wa, "height": ha, **metrics}


def ref_probe(path, owned=False, cuts=None):
    """مسبار مرجع محلي لملف نملكه ← مواصفة تغذّي fidelity.

    بلا إقرار ملكية/ترخيص يُرفض. ملف JSON يُقرأ كبيانات
    مسبار جاهزة (duration/width/height/fps/has_audio/cuts)؛
    وملف وسائط يُفحص بـffprobe إن وُجد، وغيابه يرجع «غير
    مقاس» صريحًا لا ادعاء. العناصر بنيوية (لقطة/بداية/مدة)
    فقط — لا محتوى يُنسخ.
    """
    if not owned:
        raise VisualPlanError(
            "ref-probe لملف نملكه أو مرخّص لنا فقط — مرّر "
            "--owned إقرارًا بذلك")
    path = os.path.abspath(os.path.expanduser(path))
    if not os.path.isfile(path):
        raise VisualPlanError("ملف المرجع غير موجود: %s" % path)
    info = {"duration": None, "width": None, "height": None,
            "fps": None, "has_audio": None}
    measured = False
    if path.lower().endswith(".json"):
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        for key in info:
            if data.get(key) is not None:
                info[key] = data[key]
        if cuts is None:
            cuts = data.get("cuts")
        measured = info["duration"] is not None
    elif shutil.which("ffprobe"):
        proc = subprocess.run(
            ["ffprobe", "-v", "quiet", "-print_format", "json",
             "-show_format", "-show_streams", path],
            capture_output=True, text=True, errors="replace", timeout=120)
        if proc.returncode == 0 and proc.stdout.strip():
            data = json.loads(proc.stdout)
            fmt = data.get("format") or {}
            if fmt.get("duration"):
                info["duration"] = round(float(fmt["duration"]), 2)
            for stream in data.get("streams") or []:
                if stream.get("codec_type") == "video":
                    info["width"] = stream.get("width")
                    info["height"] = stream.get("height")
                    rate = str(stream.get("avg_frame_rate") or "")
                    if "/" in rate:
                        num, den = rate.split("/", 1)
                        if float(den or 0):
                            info["fps"] = round(
                                float(num) / float(den), 2)
                elif stream.get("codec_type") == "audio":
                    info["has_audio"] = True
            if info["has_audio"] is None:
                info["has_audio"] = False
            measured = info["duration"] is not None
    cuts = sorted(float(c) for c in (cuts or []))
    duration = info["duration"]
    bounds = [0.0] + [c for c in cuts
                       if duration is None or 0 < c < duration]
    if duration:
        bounds.append(float(duration))
    elements = []
    for i in range(len(bounds) - 1):
        elements.append({
            "id": "shot-%d" % (i + 1), "component": "scene",
            "kind": "scene", "start": round(bounds[i], 2),
            "duration": round(bounds[i + 1] - bounds[i], 2)})
    return {"measured": measured, **info,
            "hook_window_seconds": 3.0,
            "elements": elements,
            "note_ar": "بنية وإيقاع فقط لفحص مطابقة html-frame "
                       "fidelity — لا إعادة بناء مادة بلا حقوق"
            if measured else
            "غير مقاس: لا ffprobe ولا بيانات JSON — العناصر من "
            "حدود لقطات معلنة فقط"}


# بوابة مهارة خارجية: أنماط ساكنة في نص/كود، لا تنفيذ أبدًا.
_GATE_SIGNALS = (
    ("cookies", "reject", re.compile(
        r"cookie|session[_-]?token|browser[_-]?session", re.I),
     "كوكيز/جلسة متصفح — خطر على حساب جوجل الواحد"),
    ("secrets-env", "caution", re.compile(
        r"os\.environ|getenv|process\.env", re.I),
     "قراءة متغيرات بيئة — قد تصل لأسرار"),
    ("network", "caution", re.compile(
        r"\brequests\.|urllib|socket\.|fetch\(|https?://", re.I),
     "اتصال شبكي"),
    ("exec", "caution", re.compile(
        r"subprocess|os\.system|\beval\(|\bexec\(|child_process",
        re.I), "تنفيذ أوامر/كود"),
    ("download-install", "caution", re.compile(
        r"pip install|npm install|npx |curl |wget ", re.I),
     "تنزيل/تثبيت تلقائي"),
    ("paid", "caution", re.compile(
        r"api[_-]?key|pricing|subscription|paid plan", re.I),
     "مفتاح/خدمة مدفوعة محتملة — بوابة مبلغ"),
    ("destructive", "reject", re.compile(
        r"rm -rf|shutil\.rmtree|os\.remove|unlink\(", re.I),
     "حذف ملفات في الكود"),
)
_LICENSE_RE = re.compile(
    r"\b(MIT|Apache-2\.0|GPL|LGPL|AGPL|BSD|PolyForm|MPL)\b")


def skill_gate(path, max_files=200, max_bytes=2_000_000):
    """تصنيف أمان ساكن لملف/مجلد مهارة خارجية قبل أي تجربة.

    يقرأ نصوصًا محدودة الحجم فقط ولا ينفّذ شيئًا. غياب
    ترخيص معلن = CAUTION على الأقل؛ كوكيز/حذف = REJECT؛
    وأسرار بيئة مع شبكة معًا = REJECT (تسريب محتمل).
    """
    path = os.path.abspath(os.path.expanduser(path))
    if not os.path.exists(path):
        raise VisualPlanError("مسار المهارة غير موجود: %s" % path)
    files = []
    if os.path.isfile(path):
        files = [path]
    else:
        for root, dirs, names in os.walk(path):
            dirs[:] = [d for d in dirs
                       if d not in (".git", "__pycache__",
                                    "node_modules")]
            for name in sorted(names):
                files.append(os.path.join(root, name))
    findings, licenses, scanned, total = [], set(), 0, 0
    hit_keys = set()
    for file_path in files[:max_files]:
        try:
            if os.path.getsize(file_path) > 512_000:
                continue
            with open(file_path, encoding="utf-8",
                      errors="strict") as fh:
                text = fh.read()
        except (OSError, UnicodeDecodeError):
            continue
        scanned += 1
        total += len(text)
        if total > max_bytes:
            break
        licenses.update(_LICENSE_RE.findall(text))
        base = os.path.basename(file_path)
        if base.upper().startswith(("LICENSE", "LICENCE")):
            licenses.add("ملف ترخيص: %s" % base)
        for key, severity, pattern, label in _GATE_SIGNALS:
            if key not in hit_keys and pattern.search(text):
                hit_keys.add(key)
                findings.append({"signal": key,
                                 "severity": severity,
                                 "detail_ar": label,
                                 "file": os.path.relpath(
                                     file_path, path)
                                 if os.path.isdir(path) else base})
    if not licenses:
        findings.append({"signal": "no-license",
                         "severity": "caution",
                         "detail_ar": "لا ترخيص معلن وُجد في "
                                      "النصوص المفحوصة",
                         "file": ""})
    if "secrets-env" in hit_keys and "network" in hit_keys:
        findings.append({"signal": "secret+network",
                         "severity": "reject",
                         "detail_ar": "أسرار بيئة + شبكة معًا — "
                                      "مسار تسريب محتمل",
                         "file": ""})
    if any(f["severity"] == "reject" for f in findings):
        verdict = "REJECT"
    elif findings:
        verdict = "CAUTION"
    else:
        verdict = "SAFE"
    return {"verdict": verdict, "licenses": sorted(licenses),
            "findings": findings, "files_scanned": scanned,
            "note_ar": "فحص ساكن فقط — لا تنفيذ ولا تثبيت؛ "
                       "CAUTION تعني مراجعة بشرية قبل أي تجربة"}


# --- أنماط مهارات الفيديو العشر (منشور 2026-12-15، فحص ساكن
# 2026-12-17): الثلاث الأولى أعلاه، والسبع الباقية هنا من
# الصفر: animation-skills (buckets تراخيص/preflight)،
# claude-animation-skills (spec مشهد/kit/contact sheet)،
# Invokard (جملة=مقطع/قص على الكلمة/معاينة وتحقق)،
# Motion Master (كاميرا وجه منعمّة/easing/سطوع)،
# Madhav (storyboard/كشف على الكلمة/ملف قضية)،
# TikTok Video Skills (interrupts/كاراوكي عبارات/عداد إطاري/
# اسم سفلي)، VYBE (QC بميزانية إصلاح/صدق تدهور/series bible/
# manifest). لا محرك HyperFrames/Remotion/GSAP، لا تقليد
# أسلوب مسمى بعلامة، لا وجه/صوت مستنسخ، لا مدفوع/كوكيز.

LICENSE_BUCKETS = ("oss", "source-available", "proprietary-free",
                   "unknown")


def license_buckets(skills):
    """تصنيف تراخيص مهارات قبل أي اعتماد (نمط Hmzbo).

    كل مهارة: name/license/status؛ المقيد أو stub يُوسم ولا
    يدخل خط الربح صامتًا.
    """
    out, blocked = [], []
    for s in skills or []:
        lic = str(s.get("license", "")).strip()
        low = lic.lower()
        if any(k in low for k in ("mit", "apache", "bsd",
                                  "mpl", "ofl", "public")):
            bucket = "oss"
        elif "source-available" in low or "remotion" in low:
            bucket = "source-available"
        elif "proprietary" in low or "gsap" in low:
            bucket = "proprietary-free"
        else:
            bucket = "unknown"
        status = str(s.get("status", "ready"))
        usable = bucket == "oss" and status != "stub"
        row = {"name": s.get("name", ""), "license": lic,
               "bucket": bucket, "status": status,
               "usable_in_monetised_line": usable}
        out.append(row)
        if not usable:
            blocked.append(row["name"])
    return {"skills": out, "blocked": blocked,
            "note_ar": "المقيد الترخيص أو stub لا يدخل خط "
                       "الربح؛ الأنماط فقط تُبنى من الصفر"}


def interrupt_schedule(shots, duration=55.0, max_gap=5.0):
    """جدول pattern interrupts: لا فجوة بصرية > max_gap.

    shots: [{start,end,kind}]؛ kind بصري/سؤال/انقلاب/كشف.
    يرجع الفجوات واقتراح لحظات إدخال، وحلقة ختامية تعيد الهوك.
    """
    items = sorted(shots or [], key=lambda s: s["start"])
    gaps, prev = [], 0.0
    for s in items:
        if s["start"] - prev > max_gap:
            gaps.append({"from": round(prev, 2),
                         "to": round(s["start"], 2),
                         "suggest_at": round(prev + max_gap, 2)})
        prev = max(prev, float(s["end"]))
    if duration - prev > max_gap:
        gaps.append({"from": round(prev, 2),
                     "to": round(duration, 2),
                     "suggest_at": round(prev + max_gap, 2)})
    return {"ok": not gaps, "gaps": gaps, "max_gap": max_gap,
            "loop_close_ar": "آخر جملة تعيد لفظ الهوك "
                             "(العبرة تفتح القصة من جديد)"}


def counter_plan(start_value, end_value, start_s, end_s,
                 fps=30):
    """عداد مشتق من رقم الإطار بلا انحراف (نمط TikTok/VYBE).

    القيمة عند إطار f تُحسب من f نفسه لا من مؤقّت، فلا
    تتراكم أخطاء تزامن مع الصوت.
    """
    if end_s <= start_s or fps <= 0:
        raise VisualPlanError("عداد يحتاج مدة وfps موجبين")
    frames = int(round((end_s - start_s) * fps))
    keys = []
    for i in range(frames + 1):
        if i in (0, frames) or i % fps == 0:
            frac = i / frames if frames else 1.0
            keys.append({"frame": i,
                         "at_s": round(start_s + i / fps, 3),
                         "value": round(start_value +
                                        (end_value - start_value)
                                        * frac, 2)})
    return {"frames": frames, "fps": fps, "keys": keys,
            "drift_free": True,
            "note_ar": "القيمة من رقم الإطار لا من مؤقّت"}


def lower_third_plan(characters, hook_end_s=2.0):
    """أسماء سفلية للشخصيات عند أول ظهور (بعد الهوك).

    characters: [{name, role, first_seen_s}]؛ زمن بقاء مقاس
    لطول الاسم، أسفل الصورة، لا يزاحم الكابشن في الهوك.
    """
    out = []
    for c in characters or []:
        name = str(c.get("name", "")).strip()
        if not name:
            continue
        seen = float(c.get("first_seen_s", hook_end_s))
        start = max(seen, hook_end_s)
        dwell = min(4.0, 1.6 + 0.12 * len(name))
        out.append({"name": name, "role": c.get("role", ""),
                    "start_s": round(start, 2),
                    "end_s": round(start + dwell, 2),
                    "position": "bottom-safe",
                    "deferred_past_hook": seen < hook_end_s})
    return {"lower_thirds": out,
            "note_ar": "أسفل الصورة فقط، بعد أول ثانيتين"}


def scene_spec_check(spec):
    """تحقق spec مشهد/قصة قبل الرندر (artem/Madhav/VYBE).

    spec: {duration, scenes:[{start,end,kind,caption_pos,
    narration}]}؛ يفحص التوقيت والرتابة والنص الأسفل وربط
    كل عنصر بصري بكلمة منطوقة.
    """
    spec = spec or {}
    scenes = spec.get("scenes") or []
    duration = float(spec.get("duration", 55.0))
    errors, warnings = [], []
    if not scenes:
        errors.append("لا مشاهد في spec")
    kinds = []
    for i, s in enumerate(scenes):
        kinds.append(s.get("kind", ""))
        if float(s.get("end", 0)) <= float(s.get("start", 0)):
            errors.append("مشهد %d زمنه غير صالح" % i)
        if s.get("caption_pos", "bottom") != "bottom":
            errors.append("مشهد %d نصه ليس أسفل الصورة" % i)
        if not str(s.get("narration", "")).strip():
            warnings.append("مشهد %d بلا سرد — عنصر بصري "
                            "بلا كلمة منطوقة يُحذف" % i)
    if scenes and float(scenes[-1].get("end", 0)) > duration:
        errors.append("المشاهد تتجاوز مدة الفيديو")
    if len(scenes) >= 4 and len(set(kinds)) == 1:
        warnings.append("رتابة: كل المشاهد نوع واحد (%s)"
                        % kinds[0])
    return {"ok": not errors, "errors": errors,
            "warnings": warnings, "scenes": len(scenes)}


def qc_plan(max_fixes=3):
    """بوابة QC قبل/بعد الرندر بميزانية إصلاح (VYBE/Invokard).

    صدق التدهور: مزوّد مختار لا يسقط صامتًا لبديل، وكاراوكي
    بلا توقيت كلمات ينزل لمستوى العبارة ويُعلن.
    """
    return {"pre_render": ["lint spec", "contact sheet "
                           "بمنطقة أمان", "تباين وقراءة",
                           "هوك ظاهر أول ثانيتين"],
            "post_render": ["مدة ومقاس وترميز",
                            "إطارات سوداء/تجميد",
                            "علو وذروة (audio_qc)",
                            "لقطات موزعة من الملف النهائي"],
            "max_fixes": int(max_fixes),
            "honest_degradation_ar":
                "لا سقوط صامت لبديل؛ أي نزول مستوى يُعلن "
                "في التقرير ولا تُخترع توقيتات",
            "manifest_ar": "مصدر وترخيص كل أصل في ملف مرافق"}


def face_camera_keys(samples, width=720, height=1280):
    """مفاتيح كاميرا من عينات وجه منعمّة (Motion Master).

    samples: [{t, x, y, faces}] كسور 0-1؛ إحداثيات فقط بلا
    هوية. لا وجه/وجوه متعددة = تثبيت مركز، لا مطاردة خطأ.
    """
    keys, prev = [], None
    for s in samples or []:
        faces = int(s.get("faces", 1))
        if faces != 1:
            cx, cy, mode = 0.5, 0.42, "hold-center"
        else:
            cx = min(0.75, max(0.25, float(s.get("x", 0.5))))
            cy = min(0.6, max(0.25, float(s.get("y", 0.42))))
            mode = "track"
            if prev is not None:
                cx = prev[0] + (cx - prev[0]) * 0.35
                cy = prev[1] + (cy - prev[1]) * 0.35
        prev = (cx, cy)
        keys.append({"t": float(s.get("t", 0)),
                     "cx": round(cx, 3), "cy": round(cy, 3),
                     "mode": mode})
    return {"keys": keys, "identity": "none-coordinates-only",
            "note_ar": "تنعيم ومنع اهتزاز؛ منطقة الكلمات "
                       "والشعار تبقى آمنة"}


def easing_audit(curves):
    """تدقيق منحنيات حركة: الخطي الروبوتي مرفوض."""
    out = []
    for c in curves or []:
        name = str(c.get("name", ""))
        kind = str(c.get("kind", "")).lower()
        ok = kind not in ("linear", "خطي", "")
        out.append({"name": name, "kind": kind, "ok": ok,
                    "fix_ar": "" if ok else
                    "استخدم ease-out بذيل طويل وتداخل بسيط"})
    return {"curves": out,
            "ok": all(c["ok"] for c in out) if out else False}


def series_bible_check(bible, episode):
    """ثبات شخصيات/أماكن/صوت عبر حلقات (VYBE series bible)."""
    bible, episode = bible or {}, episode or {}
    errors = []
    for field in ("characters", "places"):
        locked = set(bible.get(field) or [])
        used = set(episode.get(field) or [])
        extra = sorted(used - locked)
        if locked and extra:
            errors.append("%s خارج القفل: %s"
                          % (field, "، ".join(extra)))
    if bible.get("narrator") and episode.get("narrator") \
            and bible["narrator"] != episode["narrator"]:
        errors.append("الراوي تغيّر عن قفل السلسلة")
    return {"ok": not errors, "errors": errors}


# --- أنماط Fouda Studio من الصفر (فحص ساكن 2026-12-17) ---
# صفحة هبوط برنامج ويندوز مدفوع مغلق المصدر (64 أداة معلنة:
# مونتاج متعدد الطبقات/كي فريمز، دبلجة وترجمة آلية، استوديو
# موسيقى VST، beat marker يوزّع الصور على النغمات، استوديو
# صور، مؤثرات/3D/خرائط، عناوين، تصدير 4K، عمل بلا إنترنت).
# المستودع العام صفحة هبوط وصور فقط — لا مصدر. لم يُحمَّل
# البرنامج ولم يُشغَّل ولم يُدفع اشتراك؛ الأنماط فقط أدناه.


def beat_map(cuts, bpm=None, beats=None, duration=55.0,
             tolerance=0.18, offset=0.0):
    """قصّ على الإيقاع (beat marker) مع حماية الهوك.

    cuts لحظات قص مقترحة؛ beats لحظات بيت مقاسة أو bpm
    يولّدها من offset. قص داخل أول ثانيتين لا يتحرك (الهوك
    مقاس من الصوت لا من الموسيقى)، وما بعدها يُلصق بأقرب
    بيت إن كان ضمن tolerance وإلا يبقى ويُحذَّر صراحة.
    الموسيقى عندنا تحت الراوي، فالبيت إيقاع بصري لا قائد.
    """
    if beats:
        grid = sorted(float(b) for b in beats)
    elif bpm and float(bpm) > 0:
        step = 60.0 / float(bpm)
        grid, t = [], float(offset)
        while t <= float(duration):
            grid.append(round(t, 3))
            t += step
    else:
        raise VisualPlanError("beat-map يحتاج beats مقاسة أو bpm")
    out, warnings = [], []
    for cut in sorted(float(c) for c in cuts or []):
        if cut <= 2.0:
            out.append({"cut": round(cut, 3), "snapped_to": None,
                        "protected_hook": True})
            continue
        nearest = min(grid, key=lambda b: abs(b - cut))
        if abs(nearest - cut) <= tolerance:
            out.append({"cut": round(cut, 3),
                        "snapped_to": round(nearest, 3),
                        "shift_s": round(nearest - cut, 3),
                        "protected_hook": False})
        else:
            warnings.append("قص %.2fث بعيد عن أقرب بيت %.2fث "
                            "— يبقى كما هو" % (cut, nearest))
            out.append({"cut": round(cut, 3), "snapped_to": None,
                        "protected_hook": False})
    points = [0.0] + [c["snapped_to"] or c["cut"] for c in out] \
        + [float(duration)]
    images = [{"image": i + 1, "from_s": round(points[i], 3),
               "to_s": round(points[i + 1], 3)}
              for i in range(len(points) - 1)
              if points[i + 1] > points[i]]
    return {"beats": len(grid), "cuts": out, "images": images,
            "warnings": warnings,
            "note_ar": "الهوك أول ثانيتين لا يُلصق ببيت؛ "
                       "الموسيقى تحت الراوي عند ‎-26dB"}


def dub_plan(segments, source_lang="en", target_lang="ar",
             rights_owned=False):
    """خطة دبلجة/ترجمة آلية ببوابة حقوق وتوقيت محفوظ.

    مراحل: تفريغ مقاس ← ترجمة ← صوت بديل ← ترجمة سفلية.
    بلا إقرار حقوق لا خطة تنفيذ؛ الصوت صوتنا/موافقة موثقة
    فقط، وكثافة النص الهدف تُفحص ضد مدة كل مقطع.
    """
    errors, warnings, rows = [], [], []
    if not rights_owned:
        errors.append("لا دبلجة بلا إقرار ملكية/ترخيص المادة")
    for i, s in enumerate(segments or []):
        start, end = float(s.get("start", 0)), float(s.get("end", 0))
        text = str(s.get("target_text", "")).strip()
        dur = end - start
        if dur <= 0:
            errors.append("مقطع %d مدته غير صالحة" % i)
            continue
        cps = len(text) / dur if text else 0.0
        if cps > 18:
            warnings.append("مقطع %d كثيف %.1f حرف/ث — "
                            "اختصر الترجمة" % (i, cps))
        rows.append({"index": i, "start": start, "end": end,
                     "chars_per_s": round(cps, 1),
                     "subtitle_pos": "bottom"})
    if not rows:
        errors.append("لا مقاطع دبلجة")
    return {"ok": not errors, "errors": errors,
            "warnings": warnings, "segments": rows,
            "stages": ["تفريغ بتوقيت مقاس (faster-whisper)",
                       "ترجمة تحفظ المعنى والمدة",
                       "صوت بديل: صوتنا أو موافقة موثقة فقط",
                       "ترجمة عبارات أسفل الصورة"],
            "source_lang": source_lang,
            "target_lang": target_lang,
            "note_ar": "لا استنساخ صوت صاحب المادة الأصلي"}


_IMAGE_OPS = ("bg-remove", "smart-crop", "color", "paint",
              "composite", "upscale")


def image_studio_plan(ops, width=720, height=1280,
                      purpose="thumbnail"):
    """خطة استوديو صور: ترتيب عمليات وهامش أمان وحقوق.

    قص/إزالة خلفية قبل التركيب واللون أخيرًا؛ نص المصغّرة
    أسفل فقط؛ تبديل وجه/هوية مرفوض صراحة.
    """
    errors, steps = [], []
    order = {name: i for i, name in enumerate(_IMAGE_OPS)}
    last = -1
    for op in ops or []:
        kind = str(op.get("kind", "")).strip()
        if kind in ("face-swap", "identity"):
            errors.append("تبديل وجه/هوية مرفوض")
            continue
        if kind not in order:
            errors.append("عملية صور مجهولة: %s" % kind)
            continue
        if order[kind] < last:
            errors.append("ترتيب عمليات خاطئ عند %s" % kind)
        last = max(last, order[kind])
        steps.append({"kind": kind,
                      "note_ar": str(op.get("note", ""))})
    if not steps and not errors:
        errors.append("لا عمليات صور")
    return {"ok": not errors, "errors": errors, "steps": steps,
            "canvas": {"width": int(width), "height": int(height)},
            "safe_margin_pct": 5, "purpose": purpose,
            "text_pos": "bottom",
            "note_ar": "أصل كل صورة وترخيصها في manifest؛ "
                       "لا توليد مدفوع بلا موافقة مبلغ"}


_FX_CATALOG = {
    "fade": {"max_s": 0.6, "pos": "none"},
    "slide-bottom": {"max_s": 0.5, "pos": "bottom"},
    "zoom-punch": {"max_s": 0.4, "pos": "none"},
    "split-screen": {"max_s": 8.0, "pos": "none"},
    "chroma-frame": {"max_s": 55.0, "pos": "none"},
    "map-move": {"max_s": 6.0, "pos": "none"},
    "title-bottom": {"max_s": 4.0, "pos": "bottom"},
    "spark-wipe": {"max_s": 0.5, "pos": "none"},
}


def fx_catalog(requests=None):
    """كتالوج مؤثرات/انتقالات أصلي بحدود مدة وموضع.

    كل طلب يُفحص: معروف، ضمن حد مدته، بلا نص أعلى وبلا
    وميض سريع (strobe) — اسحب وأفلت بلا فوضى بصرية.
    """
    errors, chosen = [], []
    for req in requests or []:
        name = str(req.get("name", "")).strip()
        if name == "strobe":
            errors.append("وميض سريع مرفوض (سلامة/احتفاظ)")
            continue
        spec = _FX_CATALOG.get(name)
        if not spec:
            errors.append("مؤثر مجهول: %s" % name)
            continue
        dur = float(req.get("duration_s", spec["max_s"]))
        if dur > spec["max_s"]:
            errors.append("%s مدته %.1fث فوق حد %.1fث"
                          % (name, dur, spec["max_s"]))
        if str(req.get("pos", spec["pos"])) == "top":
            errors.append("%s نصه/موضعه أعلى الصورة" % name)
        chosen.append({"name": name, "duration_s": dur,
                       "pos": spec["pos"]})
    return {"ok": not errors, "errors": errors,
            "catalog": _FX_CATALOG, "chosen": chosen,
            "note_ar": "مؤثر واحد لكل لحظة؛ الهوك بلا مؤثر "
                       "يخفي الصدمة"}


def keyframe_timeline(layers, duration=55.0):
    """تايم لاين متعدد الطبقات بكي فريمز مدققة.

    كل طبقة مفاتيح مرتبة داخل المدة، easing غير خطي،
    وطبقة النص أسفل الصورة (y كسر من الأعلى ≥0.62).
    """
    errors, out = [], []
    for layer in layers or []:
        name = str(layer.get("name", ""))
        kind = str(layer.get("kind", "image"))
        keys = sorted(layer.get("keys") or [],
                      key=lambda k: float(k.get("t", 0)))
        if not keys:
            errors.append("طبقة %s بلا مفاتيح" % name)
            continue
        for k in keys:
            t = float(k.get("t", 0))
            if t < 0 or t > duration:
                errors.append("مفتاح %s عند %.1fث خارج المدة"
                              % (name, t))
            if str(k.get("easing", "")).lower() in (
                    "linear", "خطي", ""):
                errors.append("مفتاح %s easing خطي/غائب" % name)
            if kind == "text" and float(k.get("y", 0.8)) < 0.62:
                errors.append("نص %s ليس أسفل الصورة" % name)
        out.append({"name": name, "kind": kind, "keys": len(keys)})
    if not out and not errors:
        errors.append("لا طبقات")
    return {"ok": not errors, "errors": errors, "layers": out,
            "duration": float(duration),
            "note_ar": "قص دقيق على حدود العبارات المقاسة، "
                       "لا على تخمين"}


_AUDIO_CHAIN = ("eq", "de-ess", "compressor", "limiter")


def audio_chain_plan(plugins):
    """سلسلة صوت (نمط VST) بترتيب وحدود سلامة.

    إضافة مجهولة المصدر/ثنائية غير موثقة تُرفض؛ العلو
    النهائي يُقاس بـaudio_qc الموجود لا بعتبة جديدة.
    """
    errors, steps = [], []
    order = {name: i for i, name in enumerate(_AUDIO_CHAIN)}
    last = -1
    for p in plugins or []:
        kind = str(p.get("kind", "")).strip()
        if kind not in order:
            errors.append("إضافة صوت مجهولة: %s" % kind)
            continue
        if not str(p.get("source", "")).strip():
            errors.append("إضافة %s بلا مصدر موثق" % kind)
        if order[kind] < last:
            errors.append("ترتيب سلسلة خاطئ عند %s" % kind)
        last = max(last, order[kind])
        steps.append({"kind": kind,
                      "source": str(p.get("source", ""))})
    return {"ok": not errors and bool(steps), "errors": errors,
            "steps": steps,
            "music_under_narrator_db": -26,
            "note_ar": "القياس النهائي lib.audio_qc؛ لا تشغيل "
                       "ثنائيات VST مجهولة"}


def export_presets():
    """إعدادات تصدير محلية: عمودي يومي حتى 4K عند الحاجة."""
    return {"presets": [
        {"name": "daily-vertical", "width": 720,
         "height": 1280, "fps": 30, "use_ar": "النشر اليومي"},
        {"name": "hd-vertical", "width": 1080,
         "height": 1920, "fps": 30, "use_ar": "أرشيف/إعادة"},
        {"name": "uhd-vertical", "width": 2160,
         "height": 3840, "fps": 30,
         "use_ar": "4K فقط إن كان المصدر يستحق الحجم"}],
        "note_ar": "تصدير محلي بلا إنترنت؛ الحجم لا يصنع "
                   "احتفاظًا — الهوك أولًا"}


def studio_map():
    """خريطة «استوديو كامل في مكان واحد» مقابل موجودنا بصدق.

    كل فئة معلنة عند المصدر تقابل أمرًا/خطًا قائمًا أو فجوة
    مسماة — لا ادعاء تغطية كاملة ولا أداة مقفولة للتجربة.
    """
    rows = [
        ("مونتاج متعدد الطبقات وكي فريمز",
         "daily + keyframe-timeline + melt", "مغطى تخطيطًا/رندرًا"),
        ("دبلجة وترجمة آلية", "dub-plan + faster-whisper/Piper",
         "مغطى ببوابة حقوق"),
        ("استوديو موسيقى وVST", "موسيقى محلية + audio-chain",
         "جزئي: لا بيانو/آلات، لا حاجة لقصصنا"),
        ("beat marker", "beat-map", "مغطى"),
        ("استوديو صور", "image-studio + مصغّرات الاستوديو",
         "مغطى تخطيطًا"),
        ("مؤثرات وانتقالات و3D وخرائط", "fx-catalog + parallax",
         "جزئي: 3D/خرائط تكتيكية فجوة معلنة لا تلزمنا"),
        ("عناوين وتايتلات", "title-bottom + lower-thirds",
         "مغطى أسفل الصورة فقط"),
        ("تصدير 4K وبلا إنترنت", "export-presets + خط محلي",
         "مغطى"),
        ("تفعيل/اشتراك", "لا شيء — خطنا محلي مفتوح",
         "مرفوض: مدفوع وكود جهاز بلا موافقة مبلغ"),
    ]
    return {"rows": [{"category_ar": a, "ours": b, "status_ar": c}
                     for a, b, c in rows],
            "note_ar": "تجربة كاملة بلا أداة مقفولة نمط صادق "
                       "لمنتجاتنا؛ اشتراك المصدر نفسه مرفوض "
                       "بلا موافقة صريحة على المبلغ والخدمة"}


def _load_json(path):
    with open(os.path.expanduser(path), encoding="utf-8") as fh:
        return json.load(fh)


def register(subparsers):
    p = subparsers.add_parser(
        "visual-plan",
        help="خطة بصرية وبواباتها قبل الرندر (أنماط explainer/"
             "parallax/فيديو بالكود من الصفر): explainer لقطات "
             "مربوطة بالسرد وبذرة، readcheck مناطق أمان، "
             "parallax طبقات وهامش، recompose SSIM/MAE، "
             "ref-probe مرجع نملكه، skill-gate أمان مهارة خارجية")
    p.add_argument("action", choices=[
        "card", "explainer", "readcheck", "parallax",
        "recompose", "ref-probe", "skill-gate", "licenses",
        "interrupts", "counter", "lower-thirds", "scene-spec",
        "qc-plan", "face-camera", "easing", "series-bible",
        "beat-map", "dub-plan", "image-studio", "fx-catalog",
        "keyframe-timeline", "audio-chain", "export-presets",
        "studio-map"])
    p.add_argument("--file", default="",
                   help="ملف: سطور سرد/مواصفة JSON/مرجع/مهارة")
    p.add_argument("--text", default="",
                   help="سطور سرد مفصولة بـ| (explainer)")
    p.add_argument("--title", default="")
    p.add_argument("--duration", type=float, default=55.0)
    p.add_argument("--seed", type=int, default=None,
                   help="بذرة مشهد مسجلة (explainer)")
    p.add_argument("--layers", default="",
                   help="طبقات اسم:عمق مفصولة بفواصل (parallax)")
    p.add_argument("--camera", default="push-in",
                   choices=list(CAMERA_MOVES))
    p.add_argument("--shift-pct", type=float, default=4.0)
    p.add_argument("--zoom-pct", type=float, default=6.0)
    p.add_argument("--margin-pct", type=float, default=None)
    p.add_argument("--original", default="",
                   help="الصورة الأصل (recompose)")
    p.add_argument("--recomposed", default="",
                   help="صورة إعادة التركيب (recompose)")
    p.add_argument("--owned", action="store_true",
                   help="إقرار ملكية/ترخيص المرجع (ref-probe)")
    p.add_argument("--cuts", default="",
                   help="حدود لقطات بالثواني مفصولة بفواصل")
    return p


def dispatch(args):
    if args.action == "card":
        return {"card": CARD}
    if args.action == "explainer":
        if args.file:
            with open(os.path.expanduser(args.file),
                      encoding="utf-8") as fh:
                lines = fh.read().splitlines()
        elif args.text:
            lines = args.text.split("|")
        else:
            raise VisualPlanError(
                "explainer يحتاج --text بسطور مفصولة بـ| أو --file")
        return explainer_plan(lines, args.duration, args.seed,
                              args.title)
    if args.action == "readcheck":
        if not args.file:
            raise VisualPlanError("readcheck يحتاج --file مواصفة JSON")
        spec = _load_json(args.file)
        if isinstance(spec, list):
            spec = {"elements": spec}
        return readcheck(spec.get("elements"),
                         spec.get("width", 720),
                         spec.get("height", 1280))
    if args.action == "parallax":
        if args.file:
            spec = _load_json(args.file)
            layers = spec.get("layers") if isinstance(
                spec, dict) else spec
        elif args.layers:
            layers = []
            for part in args.layers.split(","):
                name, _, depth = part.partition(":")
                layers.append({"name": name.strip(),
                               "depth": float(depth or 0)})
        else:
            raise VisualPlanError(
                "parallax يحتاج --layers اسم:عمق,... أو --file JSON")
        return parallax_plan(layers, args.camera, args.shift_pct,
                             args.zoom_pct, args.margin_pct)
    if args.action == "recompose":
        if not args.original or not args.recomposed:
            raise VisualPlanError(
                "recompose يحتاج --original و--recomposed")
        return recompose_check(args.original, args.recomposed)
    if args.action == "ref-probe":
        if not args.file:
            raise VisualPlanError("ref-probe يحتاج --file")
        cuts = [float(x) for x in args.cuts.split(",") if x] \
            or None
        return ref_probe(args.file, owned=args.owned, cuts=cuts)
    if args.action == "qc-plan":
        return qc_plan()
    if args.action == "counter":
        spec = _load_json(args.file) if args.file else {}
        return counter_plan(spec.get("from", 0),
                            spec.get("to", 12),
                            spec.get("start_s", 2.0),
                            spec.get("end_s", 8.0),
                            spec.get("fps", 30))
    if args.action == "export-presets":
        return export_presets()
    if args.action == "studio-map":
        return studio_map()
    if args.action == "fx-catalog" and not args.file:
        return fx_catalog()
    if args.action in ("beat-map", "dub-plan", "image-studio",
                       "fx-catalog", "keyframe-timeline",
                       "audio-chain"):
        if not args.file:
            raise VisualPlanError(
                "%s يحتاج --file مواصفة JSON" % args.action)
        spec = _load_json(args.file)
        if args.action == "beat-map":
            return beat_map(spec.get("cuts", []),
                            spec.get("bpm"), spec.get("beats"),
                            spec.get("duration", args.duration),
                            spec.get("tolerance", 0.18),
                            spec.get("offset", 0.0))
        if args.action == "dub-plan":
            return dub_plan(spec.get("segments", []),
                            spec.get("source_lang", "en"),
                            spec.get("target_lang", "ar"),
                            bool(spec.get("rights_owned")))
        if args.action == "image-studio":
            return image_studio_plan(
                spec.get("ops", spec) if isinstance(spec, dict)
                else spec,
                spec.get("width", 720) if isinstance(spec, dict)
                else 720,
                spec.get("height", 1280)
                if isinstance(spec, dict) else 1280,
                spec.get("purpose", "thumbnail")
                if isinstance(spec, dict) else "thumbnail")
        if args.action == "fx-catalog":
            return fx_catalog(spec.get("requests", spec)
                              if isinstance(spec, dict) else spec)
        if args.action == "keyframe-timeline":
            return keyframe_timeline(
                spec.get("layers", []),
                spec.get("duration", args.duration))
        return audio_chain_plan(spec.get("plugins", spec)
                                if isinstance(spec, dict) else spec)
    if args.action in ("licenses", "interrupts",
                       "lower-thirds", "scene-spec",
                       "face-camera", "easing",
                       "series-bible"):
        if not args.file:
            raise VisualPlanError(
                "%s يحتاج --file مواصفة JSON" % args.action)
        spec = _load_json(args.file)
        if args.action == "licenses":
            return license_buckets(
                spec.get("skills", spec)
                if isinstance(spec, dict) else spec)
        if args.action == "interrupts":
            return interrupt_schedule(
                spec.get("shots", []),
                spec.get("duration", args.duration))
        if args.action == "lower-thirds":
            return lower_third_plan(
                spec.get("characters", spec)
                if isinstance(spec, dict) else spec)
        if args.action == "scene-spec":
            return scene_spec_check(spec)
        if args.action == "face-camera":
            return face_camera_keys(
                spec.get("samples", spec)
                if isinstance(spec, dict) else spec)
        if args.action == "easing":
            return easing_audit(
                spec.get("curves", spec)
                if isinstance(spec, dict) else spec)
        return series_bible_check(spec.get("bible", {}),
                                  spec.get("episode", {}))
    if not args.file:
        raise VisualPlanError("skill-gate يحتاج --file مسار مهارة")
    return skill_gate(args.file)


def _human(result):
    if "card" in result:
        c = result["card"]
        return "%s\nأُخذ: %s\nرُفض: %s\n%s" % (
            "؛ ".join(c["sources"]), "؛ ".join(c["taken"]),
            "؛ ".join(c["rejected"]), c["verdict"])
    if "shots" in result:
        lines = ["خطة %d لقطة، بذرة %d" % (len(result["shots"]),
                                            result["seed"])]
        lines += ["  %.1f–%.1fث [%s] %s" % (
            s["start"], s["end"], s["visual_ar"], s["narration"])
            for s in result["shots"]]
        lines += ["  ⚠ " + w for w in result["warnings"]]
        return "\n".join(lines)
    if "verdict" in result and "findings" in result:
        lines = ["حكم الأمان: %s (تراخيص: %s)" % (
            result["verdict"],
            "، ".join(result["licenses"]) or "لا شيء")]
        lines += ["  [%s] %s (%s)" % (f["severity"],
                                      f["detail_ar"], f["file"])
                  for f in result["findings"]]
        return "\n".join(lines)
    if "ssim" in result:
        return "%s — SSIM %.3f، MAE %.2f" % (
            result["verdict_ar"], result["ssim"], result["mae"])
    if "layers" in result:
        lines = ["كاميرا %s، هامش أمان مطلوب %.1f%%" % (
            result["camera"], result["required_margin_pct"])]
        lines += ["  %s عمق %.2f إزاحة %.1f%%" % (
            layer["name"], layer["depth"], layer["shift_pct"])
            for layer in result["layers"]]
        lines += ["  ✗ " + e for e in result["errors"]]
        lines += ["  ⚠ " + w for w in result["warnings"]]
        return "\n".join(lines)
    if "elements" in result and "measured" in result:
        return "مرجع %s: %d لقطة، مدة %s" % (
            "مقاس" if result["measured"] else "غير مقاس",
            len(result["elements"]), result["duration"])
    if "errors" in result:
        lines = ["سليم ✅" if result["ok"] else "أخطاء ❌"]
        lines += ["  ✗ " + e for e in result["errors"]]
        lines += ["  ⚠ " + w for w in result.get("warnings", [])]
        return "\n".join(lines)
    return json.dumps(result, ensure_ascii=False, indent=1, allow_nan=False)


_NAME_RE = re.compile(
    r"(?:اسمه|اسمها|يُدعى|تدعى|يدعى)\s+([\u0621-\u064A]{2,20})")


def daily_visual_qc(segments, duration=None, note="",
                    title=""):
    """تطبيق أنماط المهارات العشر في خط الفيديو اليومي.

    segments مقاطع timing مقاسة [{start,end,text}]؛ كل مقطع
    مشهد مربوط بكلمته المنطوقة، فحص spec + interrupts
    (فجوة >5ث) + أسماء سفلية مستخرجة من «اسمه/اسمها» في
    السرد/الملاحظة + readcheck لصناديق الكابشن والاسم أسفل
    الصورة + خطة QC. بلا مقاطع = غير مقاس صريح لا نجاح.
    """
    segs = []
    for s in segments or []:
        try:
            start, end = float(s["start"]), float(s["end"])
        except (KeyError, TypeError, ValueError):
            continue
        if end > start:
            segs.append({"start": start, "end": end,
                         "text": str(s.get("text") or "")})
    segs.sort(key=lambda s: s["start"])
    if not segs:
        return {"measured": False, "ok": None,
                "detail_ar": "فحص بصري غير مقاس: لا مقاطع "
                             "timing — لا نجاح مُدّعى",
                "qc": qc_plan()}
    dur = float(duration or segs[-1]["end"])
    scenes = []
    for i, s in enumerate(segs):
        kind = ("hook" if i == 0 else
                "question" if "؟" in s["text"] or "?" in s["text"]
                else "reveal" if _DIGITS.search(s["text"])
                else "scene")
        scenes.append({"start": s["start"], "end": s["end"],
                       "kind": kind, "caption_pos": "bottom",
                       "narration": s["text"]})
    spec = scene_spec_check({"duration": dur, "scenes": scenes})
    interrupts = interrupt_schedule(
        [{"start": s["start"], "end": s["start"]}
         for s in scenes],
        duration=dur, max_gap=5.0)
    characters, seen_names = [], set()
    haystack = [(s["text"], s["start"]) for s in segs]
    haystack.append((str(note or ""), 2.0))
    haystack.append((str(title or ""), 2.0))
    for text, at in haystack:
        for name in _NAME_RE.findall(text):
            if name not in seen_names:
                seen_names.add(name)
                characters.append({"name": name, "role": "",
                                   "first_seen_s": at})
    thirds = lower_third_plan(characters, hook_end_s=2.0)
    elements = [{"id": "caption", "kind": "text",
                 "text": segs[0]["text"][:60],
                 "x": 0.08, "y": 0.78, "w": 0.84, "h": 0.14,
                 "font_px": 44}]
    if thirds["lower_thirds"]:
        elements.append(
            {"id": "lower-third", "kind": "text",
             "text": thirds["lower_thirds"][0]["name"],
             "x": 0.08, "y": 0.66, "w": 0.5, "h": 0.07,
             "font_px": 36})
    read = readcheck(elements)
    warnings = list(spec["warnings"]) + list(read["warnings"])
    if interrupts["gaps"]:
        warnings.append(
            "فجوات بصرية >5ث: %s — أضف interrupt بصريًا عند "
            "اللحظات المقترحة" % "، ".join(
                "%.1fث" % g["suggest_at"]
                for g in interrupts["gaps"]))
    errors = list(spec["errors"]) + list(read["errors"])
    return {"measured": True, "ok": not errors,
            "errors": errors, "warnings": warnings,
            "scenes": len(scenes), "duration": round(dur, 2),
            "scene_spec": spec, "interrupts": interrupts,
            "lower_thirds": thirds["lower_thirds"],
            "readcheck": read, "qc": qc_plan(),
            "detail_ar": "فحص بصري يومي: %d مشهدًا مربوطًا "
                         "بالسرد، %d اسمًا سفليًا، فجوات %d"
                         % (len(scenes),
                            len(thirds["lower_thirds"]),
                            len(interrupts["gaps"]))}


def daily_fouda_plan(segments, duration=None, bpm=None,
                     beats=None, width=None, height=None,
                     music_db=-26):
    """تطبيق أنماط Fouda في خط الفيديو اليومي فعليًا.

    من مقاطع timing المقاسة: قصّات المشاهد على الإيقاع
    (beat_map، الهوك محمي؛ بلا bpm/beats = غير مقاس صريح
    والقص يبقى مربوطًا بالسرد)، مؤثر واحد لكل مشهد من
    الكتالوج (الهوك بلا مؤثر يخفي الصدمة)، سلسلة صوت
    محلية موثقة بموسيقى ‎-26dB تحت الراوي، ومطابقة أبعاد
    الفيديو الفعلية بإعداد تصدير. أخطاء المؤثر/الصوت/
    التصدير تحجب، وفجوات الإيقاع تحذير مسجّل.
    """
    segs = []
    for s in segments or []:
        try:
            start, end = float(s["start"]), float(s["end"])
        except (KeyError, TypeError, ValueError):
            continue
        if end > start:
            segs.append({"start": start, "end": end,
                         "text": str(s.get("text") or "")})
    segs.sort(key=lambda s: s["start"])
    if not segs:
        return {"measured": False, "ok": None,
                "detail_ar": "خطة Fouda غير مقاسة: لا مقاطع "
                             "timing — لا نجاح مُدّعى"}
    dur = float(duration or segs[-1]["end"])
    warnings, errors = [], []
    cuts = [s["start"] for s in segs[1:]]
    if bpm or beats:
        beat = beat_map(cuts, bpm=bpm, beats=beats,
                        duration=dur)
        warnings += beat["warnings"]
    else:
        beat = {"measured": False, "cuts": [
            {"cut": round(c, 3), "snapped_to": None,
             "protected_hook": c <= 2.0} for c in cuts],
            "warnings": []}
        warnings.append(
            "قص على الإيقاع غير مقاس: لا bpm/beats في "
            "الإعداد — القص مربوط بحدود العبارات المقاسة")
    # إلغاء التحرك 2026-12-17: لا zoom-punch ولا حركة
    # كاميرا في اليومي — صور ثابتة، وfade/title-bottom فقط.
    fx_by_kind = {"question": ("fade", 0.4),
                  "reveal": ("title-bottom", 2.0),
                  "scene": ("fade", 0.4)}
    requests, assignments = [], []
    for i, s in enumerate(segs):
        if i == 0:
            assignments.append({"scene": 1, "at_s": s["start"],
                                "fx": None,
                                "note_ar": "هوك بلا مؤثر"})
            continue
        kind = ("question" if "؟" in s["text"]
                or "?" in s["text"]
                else "reveal" if _DIGITS.search(s["text"])
                else "scene")
        name, fx_dur = fx_by_kind[kind]
        requests.append({"name": name, "duration_s": fx_dur})
        assignments.append({"scene": i + 1,
                            "at_s": round(s["start"], 3),
                            "fx": name, "duration_s": fx_dur})
    fx = fx_catalog(requests)
    fx["assignments"] = assignments
    errors += fx["errors"]
    chain = audio_chain_plan([
        {"kind": "eq", "source": "local ffmpeg"},
        {"kind": "compressor", "source": "local ffmpeg"},
        {"kind": "limiter", "source": "local ffmpeg"}])
    errors += chain["errors"]
    if float(music_db) != -26.0:
        warnings.append(
            "موسيقى عند %sdB لا ‎-26dB تحت الراوي" % music_db)
    chain["music_db_actual"] = float(music_db)
    presets = export_presets()["presets"]
    matched = None
    if width and height:
        for p in presets:
            if (p["width"], p["height"]) == (int(width),
                                              int(height)):
                matched = p["name"]
        if not matched:
            errors.append(
                "أبعاد %sx%s لا تطابق أي إعداد تصدير عمودي"
                % (width, height))
    else:
        warnings.append("أبعاد الفيديو غير مقاسة — "
                        "مطابقة التصدير غير مؤكدة")
    export = {"width": width, "height": height,
              "preset": matched, "presets": presets}
    return {"measured": True, "ok": not errors,
            "errors": errors, "warnings": warnings,
            "beat_map": beat, "fx": fx, "audio_chain": chain,
            "export": export, "duration": round(dur, 2),
            "detail_ar": "خطة Fouda يومية: %d قصًا، %d مؤثرًا "
                         "من الكتالوج، سلسلة صوت محلية، "
                         "تصدير %s"
                         % (len(cuts), len(requests),
                            matched or "غير مطابق")}
