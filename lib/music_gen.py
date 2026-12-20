#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""أنماط توليد موسيقى محلي — فحص وتخطيط فقط، بلا تنزيل وبلا توليد.

مسح ACE-Music/ACE-Music-V1-Flash على Hugging Face (2026-12-13):
نموذج أغاني مفتوح الأوزان (حتى 10 دقائق ستيريو 48kHz، غناء بـ30
لغة أو آلي، من وصف وكلمات اختيارية، مع نوتة ABC قابلة للتحرير
قبل التوليد). الأوزان بترخيص مجتمعي خاص (لا MIT): استخدام
تجاري مسموح حتى إيراد سنوي 500 ألف دولار، وخدمة توليد موسيقى
للغير تحتاج ترخيصًا منفصلًا، ومنتج يستخدمه يعرض رابط إسناد،
وتقليد صوت مغنٍّ معروف يحتاج موافقة. أصغر إعداد يحتاج GPU
بـ8GB ونحو 13GB قرصًا — أثقل من VM الاستوديو الحالية (بلا GPU).
الأنماط القابلة للتكييف أُعيد بناؤها من الصفر هنا: بطاقة نموذج
مُتحقق منها، حكم ملاءمة عتاد لكل إعداد، بوابة ترخيص، تخطيط
طلب خلفية آلية تحت الراوي، وفحص حزمة طلب بحقوق معلنة. التنزيل
والتوليد قرار مستقل للمستخدم، والموسيقى اليومية تبقى مولّدة
محليًا من lib/format_decisions.py.
"""
import json
import os

# حقائق بطاقة النموذج كما قُرئت 2026-12-13 — تُراجع عند أي استخدام.
MODEL_CARD = {
    "id": "ACE-Music/ACE-Music-V1-Flash",
    "source": "https://huggingface.co/ACE-Music/ACE-Music-V1-Flash",
    "surveyed": "2026-12-13",
    "max_seconds": 600,
    "sample_rate_hz": 48000,
    "languages_claimed": 30,
    "inputs": ("description", "lyrics (optional)", "score ABC "
               "(optional, editable)", "cover audio (optional)"),
    "outputs": ("stereo audio up to 10 min",),
    "license": "ACE Music v1 Flash Community License Agreement "
               "(weights); code Apache-2.0",
    "commercial_revenue_cap_usd": 500000,
    "min_vram_gb": 8,
    "disk_gb": 13,
}

# إعدادات الأوزان: مجلد LM + dit ‏5.9 + decoder ‏0.8 (GB من البطاقة).
_SHARED_GB = 5.9 + 0.8
CONFIGS = {
    "lm": {"lm_gb": 3.9, "needs": "NVIDIA/AMD ‏24GB+ أو Apple silicon"},
    "lm-int8": {"lm_gb": 2.6, "needs": "GPU ‏10–20GB (vLLM)"},
    "lm-int4": {"lm_gb": 1.9, "needs": "GPU ‏8GB أو أقل (vLLM)"},
    "lm-fp8": {"lm_gb": 2.6, "needs": "RTX 40 ‏8GB (vLLM)"},
    "lm-mxfp8": {"lm_gb": 2.6, "needs": "RTX 50 ‏8GB (vLLM)"},
    "lm-mlx-4bit": {"lm_gb": 1.1, "needs": "Apple silicon 4-bit"},
    "lm-mlx-8bit": {"lm_gb": 2.1, "needs": "Apple silicon 8-bit"},
}

# مزاجات خلفية قصص جاهزة للتخطيط: آلي فقط، هادئ تحت الراوي.
MOODS = {
    "حزين": "slow solo oud and soft strings, sparse, melancholic",
    "دافئ": "warm acoustic guitar and gentle piano, hopeful",
    "توتر": "low pulsing strings, restrained tension, no drums",
    "فرح": "light plucked strings and soft flute, gentle joy",
    "ليل": "quiet night ambience, slow piano notes, spacious",
    "تراثي": "traditional Arabic maqam phrases, oud and qanun, calm",
}


class MusicGenError(Exception):
    """خطأ فحص/تخطيط موسيقى برسالة عربية واضحة."""


def model_card():
    """بطاقة النموذج الممسوح مع أحجام كل إعداد كاملة."""
    card = dict(MODEL_CARD)
    card["configs"] = {
        name: {"weights_gb": round(cfg["lm_gb"] + _SHARED_GB, 1),
               "needs": cfg["needs"]}
        for name, cfg in CONFIGS.items()}
    card["verdict"] = ("ثقيل على VM بلا GPU — أنماط فحص/تخطيط "
                       "فقط؛ التنزيل والتوليد قرار مستقل")
    return card


def hardware_fit(ram_gb=None, vram_gb=None, disk_free_gb=None):
    """حكم ملاءمة لكل إعداد مقابل عتاد معلن — لا قياس ولا تنزيل."""
    for label, value in (("RAM", ram_gb), ("VRAM", vram_gb),
                         ("القرص الحر", disk_free_gb)):
        if value is not None and value < 0:
            raise MusicGenError(
                "قيمة %s لا تكون سالبة: %s" % (label, value))
    rows = []
    for name, cfg in CONFIGS.items():
        weights = round(cfg["lm_gb"] + _SHARED_GB, 1)
        problems = []
        if not vram_gb:
            problems.append("لا GPU معلنة — الإعداد يحتاج %s"
                            % cfg["needs"])
        elif vram_gb < MODEL_CARD["min_vram_gb"]:
            problems.append("VRAM ‏%.0fGB أقل من حد 8GB" % vram_gb)
        if ram_gb is not None and ram_gb < weights:
            problems.append("RAM ‏%.0fGB أقل من الأوزان %.1fGB"
                            % (ram_gb, weights))
        if (disk_free_gb is not None
                and disk_free_gb < MODEL_CARD["disk_gb"]):
            problems.append("قرص حر %.0fGB أقل من ~13GB"
                            % disk_free_gb)
        rows.append({"config": name, "weights_gb": weights,
                     "needs": cfg["needs"],
                     "verdict": "no" if problems else "maybe",
                     "problems": problems})
    runnable = [r["config"] for r in rows if r["verdict"] != "no"]
    return {"rows": rows, "runnable": runnable,
            "note": ("حكم تخطيطي من بطاقة النموذج، لا قياس تشغيل؛ "
                     "maybe تعني العتاد لا يمنع ظاهريًا فقط")}


def license_gate(annual_revenue_usd=None, hosted_service=False,
                 product_for_others=False, imitates_singer=False,
                 singer_consent=False):
    """بوابة ترخيص الأوزان المجتمعي قبل أي استخدام فعلي."""
    blockers, duties = [], []
    if hosted_service:
        blockers.append("خدمة توليد موسيقى للغير تحتاج ترخيصًا "
                        "منفصلًا عند أي إيراد")
    if (annual_revenue_usd is not None
            and annual_revenue_usd > MODEL_CARD[
                "commercial_revenue_cap_usd"]):
        blockers.append("الإيراد السنوي فوق 500 ألف دولار: إخطار "
                        "كتابي خلال 30 يومًا وترخيص منفصل بعد 90")
    if imitates_singer and not singer_consent:
        blockers.append("تقليد صوت مغنٍّ معروف بلا موافقة موثقة "
                        "ممنوع")
    if product_for_others:
        duties.append("عرض رابط إسناد «ACE Music» ظاهر في المنتج")
    duties.append("حقوق الكلمات/اللحن/الصوت المدخل مسؤوليتك؛ "
                  "لا حقوق يدّعيها المرخّص في المخرجات")
    return {"ok": not blockers, "blockers": blockers,
            "duties": duties,
            "license": MODEL_CARD["license"]}


def plan_background(mood="دافئ", seconds=60, seed=7):
    """خطة خلفية آلية تحت الراوي — وصف جاهز لأي مولّد مستقبلي.

    لا توليد هنا: خطة بوصف إنجليزي (لغة البرومبت الأقوى عادة)
    وقيود صيغة الاستوديو: آلي فقط بلا غناء ينافس الراوي، مستوى
    منخفض، تلاشٍ عند الطرفين، وبذرة ثابتة لقابلية إعادة الإنتاج.
    """
    if mood not in MOODS:
        raise MusicGenError(
            "مزاج غير معروف: %s (المعروف: %s)"
            % (mood, "، ".join(sorted(MOODS))))
    if not 5 <= seconds <= MODEL_CARD["max_seconds"]:
        raise MusicGenError(
            "المدة يجب أن تكون 5–600 ثانية: %s" % seconds)
    prompt = ("Instrumental background music only, no vocals, "
              "no lyrics: %s. Calm and unobtrusive under spoken "
              "Arabic narration, steady dynamics, gentle fade "
              "in and out." % MOODS[mood])
    return {"mood": mood, "seconds": seconds, "seed": seed,
            "prompt": prompt, "instrumental": True,
            "mix_gain_db": -26, "fade_seconds": 2,
            "score_first": ("نمط النوتة أولًا: اطلب ABC قابلًا "
                            "للتحرير قبل التوليد إن دعمه المولّد"),
            "fallback": ("الموسيقى اليومية الحالية من "
                         "format_decisions تبقى الافتراضي")}


def check_pack(pack_dir):
    """فحص حزمة طلب توليد: prompt.txt + rights.txt (+ lyrics.txt).

    rights.txt يعلن مصدر الكلمات/اللحن: original/licensed/
    public-domain، وvoice-imitation: none/consented. بلا إعلان
    حقوق لا حزمة — نفس بوابة موافقة voice-clone بروحها.
    """
    if not os.path.isdir(pack_dir):
        raise MusicGenError("مجلد الحزمة غير موجود: %s" % pack_dir)
    prompt_path = os.path.join(pack_dir, "prompt.txt")
    rights_path = os.path.join(pack_dir, "rights.txt")
    for path, label in ((prompt_path, "prompt.txt"),
                        (rights_path, "rights.txt")):
        if not os.path.isfile(path):
            raise MusicGenError("حزمة ناقصة: لا %s" % label)
    with open(prompt_path, encoding="utf-8") as fh:
        prompt = fh.read().strip()
    if len(prompt) < 10:
        raise MusicGenError("وصف الموسيقى قصير جدًا (%d حرفًا)"
                            % len(prompt))
    rights = {}
    with open(rights_path, encoding="utf-8") as fh:
        for line in fh:
            if ":" in line:
                key, value = line.split(":", 1)
                rights[key.strip().lower()] = value.strip().lower()
    source = rights.get("source", "")
    if source not in ("original", "licensed", "public-domain"):
        raise MusicGenError(
            "إعلان حقوق غير صالح: source=%r (original/licensed/"
            "public-domain)" % source)
    imitation = rights.get("voice-imitation", "none")
    if imitation not in ("none", "consented"):
        raise MusicGenError(
            "تقليد صوت بلا موافقة موثقة: voice-imitation=%r"
            % imitation)
    warnings = []
    lyrics_path = os.path.join(pack_dir, "lyrics.txt")
    has_lyrics = os.path.isfile(lyrics_path)
    if has_lyrics and source == "public-domain":
        warnings.append("كلمات ملك عام: تحقق أن النص نفسه لا "
                        "ترجمة حديثة محمية")
    if "instrumental" not in prompt.lower() and not has_lyrics:
        warnings.append("لا كلمات ولا كلمة instrumental في الوصف "
                        "— قد يولّد غناءً ينافس الراوي")
    return {"ok": True, "prompt_chars": len(prompt),
            "source": source, "voice_imitation": imitation,
            "has_lyrics": has_lyrics, "warnings": warnings}


def paid_plan_gate(service, amount, approved_amount=None):
    """بوابة مبلغ لأي مسار مدفوع (مستضاف/اشتراك) قبل التوليد."""
    from lib import format_decisions as _fd
    try:
        return _fd.require_paid_approval(
            service, amount, approved_amount=approved_amount)
    except _fd.FormatDecisionError as e:
        raise MusicGenError(str(e))


def dump(obj):
    return json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False)
