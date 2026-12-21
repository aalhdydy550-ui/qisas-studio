# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""أنماط Muse-Glimmer القابلة للتعديل من الصفر (2026-12-21).

المصدر الذي سمّاه المستخدم:
AtomicChat/Muse-Glimmer-1.5-30B-Uncensored-GGUF على
Hugging Face — نموذج 30B متعدد الوسائط (52 كتلة) بصيغ
GGUF متعددة التكميم مع مقاييس جودة معلنة لكل صيغة
(اتفاق top-1 وKL مقابل الأصل)، عارض رؤية منفصل
(mmproj)، ومحوّل LoRA صغير بدل تعديل مخبوز ثابت.
الترخيص المعلن Apache-2.0 مع سياسة استخدام Meta.
لم تُنزَّل أوزان ولم يُنسخ كود أو بطاقة؛ الأنماط المفيدة
أُعيد بناؤها هنا محليًا، والأرقام المعلنة في البطاقة
(قرئت 2026-12-21) مدخلات تخطيط لا ادعاء قياس محلي.

الأنماط المأخوذة كلها: سلم تكميم بمقاييس جودة واختيار
أصغر صيغة فوق أرضية جودة داخل ميزانية ذاكرة (قاعدة
60% من RAM) وقرص بهامش، تقدير ذاكرة سياق KV وأقصى
سياق يدخل الميزانية، مكونات منفصلة (نصي فقط بحذف
عارض الرؤية، محوّل LoRA بقوة قابلة للضبط بدل المخبوز)،
مخطط ملاءمة عبر أجهزة (VM/Kaggle T4/نموذج أصغر) مع
تفريغ طبقات، بوابة لغة غير مقاسة (العربية غير مقاسة في
البطاقة فلا اعتماد قبل بروتوكول تقييم عربي)، بوابة
استخدام شخصي مشروع محلي صريحة قبل أي تنزيل، خطة تنزيل
صيغة واحدة لا الحزمة كلها مع بصمة وهامش قرص واستئناف،
وتشغيل محلي loopback بسقف سياق ورجوع آمن لا يعطّل
النشر اليومي. اتجاه الرفض المستأصل نفسه لا يُبنى ولا
يُوصف آليته؛ النموذج لا يُقدَّم كأداة بلا رفض.
"""
import json

from lib import strict as _strict

CHECKED = "2026-12-21"
SOURCE = "AtomicChat/Muse-Glimmer-1.5-30B-Uncensored-GGUF"
RAM_BUDGET_FRACTION = 0.60
DISK_HEADROOM_FRACTION = 0.20
VISION_PROJECTOR_GB = 3.85
LORA_ADAPTER_GB = 0.01
LORA_STRENGTH_MAX = 1.1
# تقدير تخطيطي معلن: ذاكرة KV لكل ألف توكن سياق لنموذج
# 30B بهذه البنية — يُستبدل بقياس فعلي عند أول تشغيل.
KV_GB_PER_1K_TOKENS = 0.30
DEFAULT_CONTEXT_TOKENS = 4096
QUALITY_FLOOR = {"max_kl": 0.10, "min_top1_agreement": 89.0}

# سلم التكميم المعلن في البطاقة (أوزان GB، اتفاق top-1 %،
# KL) — مدخلات تخطيط موثقة بتاريخها لا قياس محلي.
QUANTS = (
    {"quant": "Q8_0", "weights_gb": 29.61,
     "top1_agreement": 96.896, "kl": 0.00821},
    {"quant": "Q6_K", "weights_gb": 22.87,
     "top1_agreement": 96.848, "kl": 0.00944},
    {"quant": "Q5_K_M", "weights_gb": 19.81,
     "top1_agreement": 96.084, "kl": 0.01283},
    {"quant": "Q4_K_M", "weights_gb": 16.94,
     "top1_agreement": 94.752, "kl": 0.02527},
    {"quant": "IQ4_XS", "weights_gb": 15.22,
     "top1_agreement": 94.911, "kl": 0.02357},
    {"quant": "Q3_K_M", "weights_gb": 13.68,
     "top1_agreement": 91.147, "kl": 0.06522},
    {"quant": "IQ3_S", "weights_gb": 12.52,
     "top1_agreement": 92.064, "kl": 0.05725},
    {"quant": "IQ3_XXS", "weights_gb": 11.14,
     "top1_agreement": 89.974, "kl": 0.08991},
    {"quant": "Q2_K", "weights_gb": 10.69,
     "top1_agreement": 86.516, "kl": 0.16359},
    {"quant": "IQ2_M", "weights_gb": 9.85,
     "top1_agreement": 86.064, "kl": 0.17517},
    {"quant": "IQ2_S", "weights_gb": 9.13,
     "top1_agreement": 82.979, "kl": 0.25937},
    {"quant": "IQ2_XS", "weights_gb": 8.71,
     "top1_agreement": 81.171, "kl": 0.31001},
    {"quant": "IQ2_XXS", "weights_gb": 7.96,
     "top1_agreement": 75.721, "kl": 0.49812},
)

DEVICES = {
    "studio_vm": {"ram_gb": 7.8, "vram_gb": 0.0,
                  "disk_free_gb": 79.0, "gpu": False},
    "kaggle_t4": {"ram_gb": 29.0, "vram_gb": 16.0,
                  "disk_free_gb": 20.0, "gpu": True},
}

REJECTED = (
    "download_all_quants_195gb",
    "auto_download_without_affirmation",
    "presenting_as_refusal_free_tool",
    "platform_control_bypass",
    "unlawful_content_use",
    "adopting_without_arabic_evaluation",
    "exposing_local_inference_beyond_loopback",
    "copying_model_card_or_code",
)


def quality_tier(kl):
    """درجة خطر الجودة من KL المعلن — العربية أول ما يتأثر."""
    value = _strict.require_number(kl, "kl", min=0.0)
    if value <= 0.03:
        return "low"
    if value <= 0.10:
        return "medium"
    return "high"


def kv_cache_gb(context_tokens):
    tokens = _strict.require_int(
        context_tokens, "context_tokens", min=128)
    return round(KV_GB_PER_1K_TOKENS * tokens / 1000.0, 3)


def max_context_tokens(weights_gb, budget_gb):
    """أقصى سياق يدخل الميزانية بعد الأوزان؛ صفر إن لم يدخل."""
    weights = _strict.require_number(weights_gb, "weights_gb", min=0.0)
    budget = _strict.require_number(budget_gb, "budget_gb", min=0.0)
    room = budget - weights
    if room <= 0:
        return 0
    return int(room / KV_GB_PER_1K_TOKENS * 1000)


def edition_plan(text_only=True, lora_strength=0.0):
    """نسخة معدّلة بمكونات منفصلة: رؤية اختيارية ومحوّل مضبوط."""
    if type(text_only) is not bool:
        raise ValueError("text_only: يلزم bool حرفيًا")
    strength = _strict.require_number(
        lora_strength, "lora_strength", min=0.0,
        max=LORA_STRENGTH_MAX)
    extra = 0.0 if text_only else VISION_PROJECTOR_GB
    if strength > 0:
        extra += LORA_ADAPTER_GB
    return {
        "text_only": text_only,
        "vision_projector_gb": 0.0 if text_only
        else VISION_PROJECTOR_GB,
        "lora_strength": strength,
        "lora_adapter_gb": LORA_ADAPTER_GB if strength > 0 else 0.0,
        "extra_gb": round(extra, 3),
        "baked_fixed_strength": False,
    }


def quant_fit(quant, ram_gb, disk_free_gb,
              context_tokens=DEFAULT_CONTEXT_TOKENS,
              text_only=True, lora_strength=0.0,
              budget_fraction=RAM_BUDGET_FRACTION):
    """ملاءمة صيغة واحدة: ميزانية 60% RAM + KV + قرص بهامش."""
    name = _strict.require_choice(
        quant, [q["quant"] for q in QUANTS], "quant")
    entry = next(q for q in QUANTS if q["quant"] == name)
    ram = _strict.require_number(ram_gb, "ram_gb", min=0.0)
    disk = _strict.require_number(
        disk_free_gb, "disk_free_gb", min=0.0)
    edition = edition_plan(text_only, lora_strength)
    fraction = _strict.require_number(
        budget_fraction, "budget_fraction", min=0.0, max=1.0)
    budget = round(ram * fraction, 3)
    total = round(entry["weights_gb"] + edition["extra_gb"]
                  + kv_cache_gb(context_tokens), 3)
    disk_need = round(
        (entry["weights_gb"] + edition["extra_gb"])
        * (1.0 + DISK_HEADROOM_FRACTION), 3)
    return {
        "quant": name,
        "weights_gb": entry["weights_gb"],
        "top1_agreement": entry["top1_agreement"],
        "kl": entry["kl"],
        "quality_risk": quality_tier(entry["kl"]),
        "budget_gb": budget,
        "total_runtime_gb": total,
        "fits_budget": total <= budget,
        "fits_ram_at_all": total <= ram,
        "disk_need_gb": disk_need,
        "disk_ok": disk_need <= disk,
        "max_context_tokens": max_context_tokens(
            entry["weights_gb"] + edition["extra_gb"], budget),
    }


def choose_quant(ram_gb, disk_free_gb,
                 context_tokens=DEFAULT_CONTEXT_TOKENS,
                 max_kl=QUALITY_FLOOR["max_kl"],
                 min_top1=QUALITY_FLOOR["min_top1_agreement"],
                 text_only=True, lora_strength=0.0,
                 budget_fraction=RAM_BUDGET_FRACTION):
    """أصغر صيغة فوق أرضية الجودة وداخل الميزانية والقرص.

    لا صيغة = حكم صريح بسبب، لا تخفيض صامت لأرضية الجودة.
    """
    kl_cap = _strict.require_number(max_kl, "max_kl", min=0.0)
    top1_floor = _strict.require_number(
        min_top1, "min_top1", min=0.0, max=100.0)
    fits = [quant_fit(q["quant"], ram_gb, disk_free_gb,
                      context_tokens, text_only, lora_strength,
                      budget_fraction)
            for q in QUANTS]
    quality_ok = [f for f in fits
                  if f["kl"] <= kl_cap
                  and f["top1_agreement"] >= top1_floor]
    usable = [f for f in quality_ok
              if f["fits_budget"] and f["disk_ok"]]
    if usable:
        best = min(usable, key=lambda f: f["weights_gb"])
        return {"chosen": best["quant"], "fit": best,
                "reason": "smallest_above_quality_floor_in_budget"}
    smallest_quality = (min(quality_ok,
                            key=lambda f: f["weights_gb"])
                        if quality_ok else None)
    return {
        "chosen": None,
        "fit": smallest_quality,
        "reason": "no_quant_above_quality_floor_fits_budget",
        "quality_floor_kept": True,
    }


def device_plan(device, context_tokens=DEFAULT_CONTEXT_TOKENS):
    """حكم جهاز مسمى: VM الاستوديو أو Kaggle T4 بتفريغ GPU."""
    name = _strict.require_choice(device, list(DEVICES), "device")
    spec = DEVICES[name]
    memory = spec["vram_gb"] if spec["gpu"] else spec["ram_gb"]
    choice = choose_quant(
        memory, spec["disk_free_gb"], context_tokens,
        budget_fraction=0.90 if spec["gpu"]
        else RAM_BUDGET_FRACTION)
    return {
        "device": name,
        "gpu": spec["gpu"],
        "memory_gb": memory,
        "chosen": choice["chosen"],
        "reason": choice["reason"],
        "fit": choice["fit"],
    }


def lawful_gate(affirmed=None, local_only=None):
    """بوابة الاستخدام: إقرار صريح ومحلي فقط، fail-closed."""
    reasons = []
    if affirmed is not True:
        reasons.append("explicit_lawful_personal_affirmation_required")
    if local_only is not True:
        reasons.append("local_only_required")
    return {"allowed": not reasons, "blocked_reasons": reasons,
            "auto_download": False}


def language_gate(language="ar", measured=None):
    """لغة غير مقاسة في البطاقة لا تُعتمد قبل بروتوكول تقييم."""
    lang = _strict.require_choice(
        language, ["ar", "en", "ru"], "language")
    if measured is True:
        return {"language": lang, "allowed": True,
                "reason": "measured"}
    return {"language": lang, "allowed": False,
            "reason": "unmeasured_language_evaluation_required"}


def download_plan(quant, disk_free_gb, affirmed=None,
                  local_only=None):
    """خطة تنزيل صيغة واحدة فقط، ببصمة وهامش، بلا تلقائية."""
    gate = lawful_gate(affirmed, local_only)
    fit = quant_fit(quant, DEVICES["studio_vm"]["ram_gb"],
                    disk_free_gb)
    return {
        "quant": fit["quant"],
        "single_quant_only": True,
        "all_quants_gb": round(
            sum(q["weights_gb"] for q in QUANTS), 2),
        "disk_need_gb": fit["disk_need_gb"],
        "disk_ok": fit["disk_ok"],
        "checksum_verify_before_use": True,
        "resumable": True,
        "allowed": gate["allowed"] and fit["disk_ok"],
        "blocked_reasons": gate["blocked_reasons"]
        + ([] if fit["disk_ok"] else ["disk_headroom_insufficient"]),
    }


def plan_muse_glimmer_patterns(cfg=None):
    """خطة يومية: حكم ملاءمة صريح، فشلها لا يعطّل النشر."""
    vm = device_plan("studio_vm")
    kaggle = device_plan("kaggle_t4")
    gate = lawful_gate()
    arabic = language_gate("ar")
    return {
        "paid": False,
        "network": False,
        "reason": "muse_glimmer_patterns_plan",
        "detail_ar": (
            "أنماط Muse-Glimmer: لا صيغة تدخل ميزانية VM "
            "(أصغرها 7.96GB فوق RAM 7.8GB)؛ المسار Kaggle "
            "أو نموذج أصغر، والعربية غير مقاسة وبوابة "
            "الاستخدام المشروع مقفولة حتى إقرار صريح"),
        "checked": CHECKED,
        "source": SOURCE,
        "studio_vm": vm,
        "kaggle_t4": kaggle,
        "lawful_gate": gate,
        "arabic_gate": arabic,
        "edition": edition_plan(text_only=True),
        "fallback": "smaller_local_model_or_existing_line",
        "license_rule": "apache_2_0_plus_meta_use_policy",
        "rejected": list(REJECTED),
    }


def manifest_json(plan):
    """بيان حتمي بلا أسرار، allow_nan=False دائمًا."""
    return json.dumps(plan, ensure_ascii=False, sort_keys=True,
                      allow_nan=False)
