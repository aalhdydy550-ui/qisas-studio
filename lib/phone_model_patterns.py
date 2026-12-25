#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""أنماط نموذج هاتف محلي GGUF — 2026-12-25، من الصفر.

منشور 24 ديسمبر 2026 عن نموذج على Hugging Face
اسمه يوحي بـDeepSeek V4 Pro بحجم 4B وملف ~2.78GB
يُشغَّل على الهاتف دون إنترنت عبر PocketPal AI،
ونسخة «أقل تقييدًا» في الإجابات؛ والمنشور نفسه
ينبّه أنه ليس النموذج الأصلي كاملًا بل Qwen 4B
مدرّب على إجاباته، وأن السلاسة رهن ذاكرة الهاتف.
التعليقات: رابط المستودع، وسؤال عن بديل، وطلب
أداة صوت، وإعجاب — لا قياس أداء.

التحقق: مستودع التكميم حقيقي (mradermacher،
تكميمات ساكنة من مستودع xtools-at): Q4_K_S ‏2.7GB
وQ4_K_M ‏2.9GB موصى بهما، وأصغر Q2_K ‏2.1GB،
وملحق رؤية mmproj منفصل 0.5–0.8GB لا يدخل حجم
الملف المعلن. PocketPal AI حقيقي MIT بلا حساب
يشغّل GGUF بـllama.cpp من Hugging Face، وقاعدة
الذاكرة العملية: 4GB رام لنماذج ≤1B، و8GB لـ3–4B،
فملف 2.7GB لا يعني تشغيلًا سلسًا على هاتف 4GB.
هواتف المستخدم armeabi-v7a (32-بت) ومحركات
llama.cpp على الهاتف عمليًا arm64، فالملاءمة تُحسم
بالمعمارية قبل الحجم. سلسلة النسب أربع طبقات:
أساس Qwen ثم تقطير/تدريب على إجابات نموذج آخر ثم
تعديل إزالة رقابة ثم تكميم طرف ثالث؛ واسم المنشور
يقدّم الطبقة الثانية كأنها الأصل، وترخيص الأساس
وشروط مصدر الإجابات يرثهما المشتق ولا يلغيهما
التكميم. «بلا رقابة» عندنا بوابة قائمة أصلًا:
استخدام شخصي مشروع محلي فقط بإقرار صريح، بلا
تنزيل تلقائي وبلا تجاوز ضوابط منصات.

المفيد المطبق هنا انضباط بطاقة نموذج هاتف قبل أي
تنزيل: نسب موثق طبقة طبقة واسم صادق، اختيار
تكميم بذاكرة الجهاز ومساحته ومعماريته لا بحجم
الملف وحده، ملحق الرؤية محسوب منفصلًا، بوابة
إزالة رقابة فشل مغلق، تحقق دون اتصال باختبار
وضع طيران وقياس سرعة مقاس لا مقدّر، وبديل مشروع
نموذج أساسي مرخّص بنفس الحجم عند غياب الإقرار.
يكمل llmfit_kit (ملاءمة عتاد عامة) وبند 65
(بوابة ترخيص) وبند 69 (ادعاء مجاني).
"""
import math

CHECKED = "2026-12-25"

REJECTED = (
    "تنزيل نموذج إزالة رقابة تلقائيًا أو بلا إقرار "
    "استخدام شخصي مشروع محلي صريح",
    "تقديم مشتق مقطّر باسم النموذج الأصلي الكامل",
    "حكم ملاءمة هاتف بحجم الملف وحده دون ذاكرة "
    "ومعمارية ومساحة",
    "تجاهل ملحق الرؤية mmproj في حساب الحجم",
    "ادعاء سرعة/سلاسة بلا قياس على الجهاز نفسه",
    "نسخ كود أو أوزان أو بطاقة نموذج أحد",
)

# ذاكرة عملية دنيا (GB) لكل شريحة معاملات على الهاتف:
# الملف يُحمَّل في الذاكرة مع سياق وذاكرة نظام، فحجم
# الملف وحده حد أدنى لا كفاية.
RAM_TIERS = ((1.0, 4.0), (2.0, 6.0), (4.0, 8.0),
             (8.0, 12.0))


def _num(value, name, positive=True):
    if type(value) not in (int, float) \
            or not math.isfinite(value) \
            or (positive and value <= 0):
        raise ValueError("%s رقم موجب مطلوب" % name)
    return float(value)


def provenance_audit(layers, marketed_name,
                     base_name):
    """سلسلة نسب النموذج طبقة طبقة وصدق الاسم.

    كل طبقة: نوعها (base/distill/uncensor/quantize)
    وصاحبها وترخيصها؛ طبقة بلا ترخيص موثق توقف
    الحكم، واسم تسويقي يقدّم المشتق كأصل يُعلَّم."""
    if not isinstance(layers, (list, tuple)) or not layers:
        raise ValueError("طبقات نسب مطلوبة")
    kinds = []
    missing = []
    for layer in layers:
        if not isinstance(layer, dict) \
                or not layer.get("kind") \
                or not layer.get("owner"):
            raise ValueError("كل طبقة بنوع وصاحب")
        kinds.append(str(layer["kind"]).lower())
        if not layer.get("licence"):
            missing.append(layer["kind"])
    name = str(marketed_name or "")
    base = str(base_name or "")
    misleading = bool(name and base
                      and base.lower() not in name.lower()
                      and len(kinds) > 1)
    return {"layers": len(kinds), "kinds": kinds,
            "licence_missing": missing,
            "name_misleading": misleading,
            "honest_label_ar": (
                "مشتق %d طبقات أساسه %s لا النموذج "
                "الأصلي كاملًا" % (len(kinds), base)
                if len(kinds) > 1 else "نموذج أساسي"),
            "downloadable": not missing}


def quant_choice(params_b, ram_gb, storage_free_gb,
                 abi, quants, mmproj_gb=0.0):
    """اختيار تكميم بذاكرة ومعمارية ومساحة الجهاز.

    quants: قائمة (اسم، حجم GB). المعمارية 32-بت
    ترفض محرك arm64 قبل أي حساب حجم، والذاكرة
    تحكم شريحة المعاملات، والمساحة تشمل ملحق
    الرؤية وخدش تنزيل."""
    params = _num(params_b, "المعاملات")
    ram = _num(ram_gb, "الذاكرة")
    storage = _num(storage_free_gb, "المساحة الحرة")
    mmproj = _num(mmproj_gb, "ملحق الرؤية",
                  positive=False)
    if str(abi or "").strip().lower() in (
            "armeabi-v7a", "armeabi", "x86"):
        return {"fits": False, "chosen": None,
                "reason_ar": "معمارية 32-بت: محرك "
                             "الهاتف arm64 عمليًا، "
                             "فلا تشغيل مهما صغر الملف"}
    needed_ram = None
    for cap, tier_ram in RAM_TIERS:
        if params <= cap:
            needed_ram = tier_ram
            break
    if needed_ram is None or ram < needed_ram:
        return {"fits": False, "chosen": None,
                "reason_ar": "ذاكرة %gGB دون شريحة "
                             "%gB العملية (%sGB)"
                             % (ram, params,
                                needed_ram or ">12")}
    options = []
    for name, size in quants or ():
        size = _num(size, "حجم التكميم")
        total = size + mmproj
        if total * 1.2 <= storage:
            options.append((str(name), size, total))
    if not options:
        return {"fits": False, "chosen": None,
                "reason_ar": "لا تكميم يدخل المساحة "
                             "مع الملحق وخدش التنزيل"}
    # أكبر تكميم يدخل المساحة: جودة أعلى بنفس الجهاز.
    chosen = max(options, key=lambda o: o[1])
    return {"fits": True, "chosen": chosen[0],
            "file_gb": chosen[1],
            "total_gb": round(chosen[2], 2),
            "reason_ar": "أكبر تكميم يدخل ذاكرة "
                         "ومساحة الجهاز مع الملحق"}


def uncensored_gate(uncensored, lawful_personal_use,
                    auto_download=False,
                    platform_bypass=False):
    """بوابة إزالة الرقابة: فشل مغلق بلا إقرار.

    النموذج الأساسي المرخّص يمر ببوابة الترخيص
    العادية؛ المعدّل لإزالة الرقابة لا يُنزَّل إلا
    بإقرار استخدام شخصي مشروع محلي صريح، ولا
    تنزيل تلقائي ولا تجاوز ضوابط منصة أبدًا."""
    if auto_download or platform_bypass:
        return {"allowed": False,
                "reason_ar": "لا تنزيل تلقائي ولا "
                             "تجاوز ضوابط منصة"}
    if uncensored and not lawful_personal_use:
        return {"allowed": False,
                "reason_ar": "نموذج إزالة رقابة بلا "
                             "إقرار استخدام شخصي "
                             "مشروع محلي صريح؛ البديل "
                             "الأساسي المرخّص بنفس الحجم"}
    return {"allowed": True, "reason_ar": ""}


def offline_verify(airplane_tested, tokens_per_sec,
                   measured_on_device):
    """تحقق «يعمل دون إنترنت» باختبار لا ادعاء.

    وضع طيران بعد التحميل وقياس سرعة على الجهاز
    نفسه؛ تقدير من حجم الملف لا يُقدَّم مقاسًا."""
    tps = _num(tokens_per_sec, "السرعة",
               positive=False)
    ok = bool(airplane_tested and measured_on_device
              and tps > 0)
    return {"verified_offline": ok,
            "tokens_per_sec": tps if ok else None,
            "label_ar": ("مقاس على الجهاز دون اتصال"
                         if ok else
                         "لم أتحقق: لا اختبار وضع "
                         "طيران ولا قياس جهاز")}


def plan_phone_model_patterns(cfg=None):
    """خطة الجولة: بوابات فقط، بلا تنزيل نموذج ولا
    تثبيت تطبيق ولا شبكة."""
    return {"paid": False, "network": False,
            "checked": CHECKED,
            "detail_ar": ("بطاقة نموذج هاتف بنسب موثق "
                          "واسم صادق واختيار تكميم "
                          "بذاكرة ومعمارية ومساحة "
                          "وملحق رؤية محسوب وبوابة "
                          "إزالة رقابة بإقرار صريح "
                          "وتحقق وضع طيران مقاس؛ لا "
                          "تنزيل تلقائي ولا مشتق باسم "
                          "الأصل"),
            "rejected": list(REJECTED),
            "gates": ["provenance_audit",
                      "quant_choice",
                      "uncensored_gate",
                      "offline_verify"],
            "download_rule_ar": (
                "لا نموذج هاتف يُنزَّل قبل نسب وترخيص "
                "وملاءمة جهاز موثقة، وإزالة الرقابة "
                "بإقرار استخدام شخصي مشروع محلي فقط")}
