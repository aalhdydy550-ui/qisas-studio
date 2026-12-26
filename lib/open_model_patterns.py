#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""أنماط نموذج مفتوح ضخم — 2026-12-26، من الصفر.

منشور Md Ismail Sojal ‏26 ديسمبر 2026 03:09 القاهرة:
Ling-3.3-flash من inclusionAI (Ant Group) «يغلب Claude
Opus 5.5 وGPT-6.2» في بعض المقاييس، 560B معاملًا إجمالًا
و25B نشطًا (MoE)، سياق 1M، متعدد الوسائط أصلًا، يبني
ألعاب 3D ويعيد بناء عمارة ومهام متعددة الخطوات، ورابطه
huggingface.co/inclusionAI/Ling-3.3-flash.

التحقق من المصدر الأصلي 26 ديسمبر 2026: المستودع حقيقي
أُنشئ 24 ديسمبر وبطاقة النموذج اكتملت 25 ديسمبر، الترخيص
MIT بلا بوابة ولا طلب، لكن الأوزان FP8 بحجم 566.7GB في
53 ملفًا ووصفة السياق الكامل 8×H200/B200 أو 4×GB300،
ولا ملف LICENSE منفصلًا في المستودع، والمعالج متعدد
الوسائط يحتاج trust_remote_code (كود المستودع يُنفَّذ)،
واللغتان المعلنتان الإنجليزية والصينية فجودة العربية
«لم أتحقق»، وسعر API غير منشور. الدرجات ذاتية الإبلاغ،
والبطاقة نفسها تفصح تعديل مهام SkillsBench وToolathlon
قبل القياس، والمقارنة بنماذج لم تُتحقق إتاحتها «لم أتحقق».

الحد الفاصل: لا تنزيل أوزان ولا تشغيل كود مستودع ولا
حساب/مفتاح باسمه ولا مبلغ بلا موافقته، وصوت عمر الأصلي
المطابق وحده. المفيد من الصفر: بوابة تبنّي نموذج مفتوح
(ترخيص مثبت بملف/صفحة مؤرخة لا ادعاء)، بوابة عتاد
(الترخيص المفتوح لا يعني قابلية تشغيل: حجم أوزان وذاكرة
وتكميم مقابل جهازنا الفعلي)، تدقيق مقاييس (ذاتي/معدَّل
المهام/مقارنة غير مثبتة = لا قرار عليه)، خطة فحص بصري
متعدد الوسائط لإطارات الفيديو، وميزانية سياق طويل
للأرشيف بلا حشو، وبوابة كود بعيد.
"""

# عتادنا الفعلي: VM بلا GPU وهواتف 32-بت — أي نموذج
# أوزانه فوق هذا السقف لا يُشغَّل محليًا مهما كان ترخيصه.
LOCAL_WEIGHTS_CAP_GB = 4.0

PERMISSIVE = {"mit", "apache-2.0", "bsd"}


def licence_pin_gate(licence, licence_file_present,
                     dated_snapshot):
    """ترخيص مفتوح مثبت: اسم وملف/لقطة مؤرخة أو «لم أتحقق»."""
    if not licence or licence.lower() == "unknown":
        return {"ok": False, "reason": "licence_unknown",
                "detail_ar": "ترخيص مجهول: فشل مغلق"}
    if not licence_file_present and not dated_snapshot:
        return {"ok": False, "reason": "licence_unpinned",
                "detail_ar": "ادعاء ترخيص بلا ملف ولا لقطة مؤرخة: لم أتحقق"}
    return {"ok": True,
            "commercial": licence.lower() in PERMISSIVE,
            "detail_ar": "ترخيص مثبت بمصدره المؤرخ"}


def hardware_fit_gate(weights_gb, vram_needed_gb,
                      available_vram_gb=0.0,
                      available_ram_gb=6.0):
    """الترخيص المفتوح لا يصغّر فاتورة العتاد."""
    if weights_gb is None or vram_needed_gb is None:
        return {"ok": False, "reason": "hardware_unverified",
                "detail_ar": "حجم/ذاكرة غير مثبتين: لم أتحقق"}
    if weights_gb > LOCAL_WEIGHTS_CAP_GB:
        return {"ok": False, "reason": "weights_too_large",
                "detail_ar": "أوزان %.1fGB فوق سقفنا المحلي %.1fGB"
                             % (weights_gb, LOCAL_WEIGHTS_CAP_GB)}
    if vram_needed_gb > available_vram_gb:
        return {"ok": False, "reason": "vram_insufficient",
                "detail_ar": "يحتاج VRAM أكبر من المتاح"}
    if weights_gb > available_ram_gb:
        return {"ok": False, "reason": "ram_insufficient",
                "detail_ar": "الأوزان أكبر من ذاكرة الجهاز"}
    return {"ok": True, "detail_ar": "يناسب عتادنا الفعلي"}


def benchmark_audit(self_reported, tasks_modified,
                    rival_verified, dated_source):
    """درجة مقياس لا تُبنى عليها قرارات إلا بمصدر مستقل."""
    if not dated_source:
        return {"ok": False, "reason": "undated_benchmark",
                "detail_ar": "درجة بلا مصدر مؤرخ: لم أتحقق"}
    flags = []
    if self_reported:
        flags.append("self_reported")
    if tasks_modified:
        flags.append("tasks_modified_before_scoring")
    if not rival_verified:
        flags.append("rival_unverified")
    return {"ok": not flags, "flags": flags,
            "detail_ar": "درجة مستقلة قابلة للقرار" if not flags
                         else "درجة موصوفة بحدودها لا قرار عليها"}


def remote_code_gate(trust_remote_code, code_reviewed):
    """كود مستودع يُنفَّذ عند التحميل: مراجعة ساكنة أولًا."""
    if trust_remote_code and not code_reviewed:
        return {"ok": False, "reason": "remote_code_unreviewed",
                "detail_ar": "trust_remote_code بلا مراجعة ساكنة: مرفوض"}
    return {"ok": True, "detail_ar": "لا كود بعيد غير مراجع"}


def arabic_gate(declared_languages, arabic_tested):
    """لغة غير معلنة وغير مختبرة عندنا = «لم أتحقق»."""
    langs = [str(x).lower() for x in (declared_languages or [])]
    if "ar" in langs or "arabic" in langs or arabic_tested:
        return {"ok": True, "detail_ar": "عربية معلنة أو مختبرة عندنا"}
    return {"ok": False, "reason": "arabic_unverified",
            "detail_ar": "العربية غير معلنة وغير مختبرة: لم أتحقق"}


def multimodal_qa_plan(frames, checks):
    """فحص إطارات فيديو بنموذج بصري: إطارات مسماة وحكم لكلٍّ."""
    if not frames:
        return {"ok": False, "reason": "no_frames",
                "detail_ar": "لا إطارات للفحص"}
    allowed = {"text_below_picture", "hook_frame_0_5s",
               "scene_matches_phrase", "logo_present",
               "no_top_text"}
    bad = [c for c in (checks or []) if c not in allowed]
    if bad:
        return {"ok": False, "reason": "unknown_check",
                "detail_ar": "فحص غير معرف: %s" % bad[0]}
    return {"ok": True, "frames": list(frames),
            "checks": list(checks or []),
            "voice": "omar_original_only",
            "detail_ar": "فحص بصري للإطارات، الصوت عمر الأصلي وحده"}


def context_budget_plan(context_tokens, corpus_tokens,
                        reserve_ratio=0.2):
    """سياق طويل للأرشيف: حشو كامل ممنوع، احتياطي للرد."""
    if not context_tokens or corpus_tokens is None:
        return {"ok": False, "reason": "context_unverified",
                "detail_ar": "سياق/حجم غير مثبتين: لم أتحقق"}
    usable = int(context_tokens * (1 - reserve_ratio))
    return {"ok": corpus_tokens <= usable,
            "usable_tokens": usable,
            "fits": corpus_tokens <= usable,
            "detail_ar": "الأرشيف يدخل باحتياطي رد" if
                         corpus_tokens <= usable else
                         "الأرشيف أكبر من السياق القابل للاستعمال"}


def plan_open_model_patterns(cfg=None):
    """خطة اليوم: بوابات النموذج المفتوح على حالة Ling المعلنة."""
    return {
        "paid": False, "network": False, "ok": True,
        "detail_ar": "بوابات نموذج مفتوح: ترخيص مثبّت وعتاد "
                     "وعربية وفحص إطارات، بلا تنزيل أوزان",
        "gates": ["licence", "hardware", "benchmark",
                  "remote_code", "arabic", "qa", "context"],
        "licence": licence_pin_gate("mit", False, "2026-12-26"),
        "hardware": hardware_fit_gate(566.7, 8 * 141),
        "benchmark": benchmark_audit(True, True, False,
                                     "2026-12-25"),
        "remote_code": remote_code_gate(True, False),
        "arabic": arabic_gate(["en", "zh"], False),
        "qa": multimodal_qa_plan(["hook_0_5s"],
                                 ["text_below_picture",
                                  "no_top_text"]),
        "context": context_budget_plan(1_000_000, 200_000),
        "voice": "omar_original_only",
    }
