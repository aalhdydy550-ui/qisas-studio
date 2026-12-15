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
        "GPT-code-video-skills (مهارة خاصة، فحص ساكن 2026-12-16)"],
    "taken": ["خطة لقطات مربوطة بسطور السرد وخطّاف 3 ثوانٍ",
              "استعارة بصرية من طبيعة الفكرة وبذرة مشهد مسجلة",
              "بوابة قراءة/مناطق أمان هندسية قبل الرندر",
              "خطة طبقات parallax بمخاطر وعلاج وهامش أمان محسوب",
              "فحص إعادة تركيب SSIM/MAE مقابل الأصل",
              "مسبار مرجع محلي لملف نملكه يغذّي html-frame fidelity",
              "بوابة تصنيف أمان ساكنة لمهارة خارجية قبل تجربتها"],
    "rejected": ["تنفيذ كود المصادر أو تثبيت أدواتها/حزمها",
                 "فصل طبقات توليدي مدفوع بلا موافقة مبلغ",
                 "كوكيز/جلسات حساب جوجل أو أي خدمة توليد",
                 "تقليد هوية قناة أو إعادة بناء مادة بلا حقوق",
                 "عتبة LUFS جديدة — موجودة في lib.audio_qc"],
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
            capture_output=True, text=True, timeout=120)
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
        "recompose", "ref-probe", "skill-gate"])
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
        lines += ["  ⚠ " + w for w in result["warnings"]]
        return "\n".join(lines)
    return json.dumps(result, ensure_ascii=False, indent=1)
