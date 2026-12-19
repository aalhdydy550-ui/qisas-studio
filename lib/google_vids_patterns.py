# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""أنماط Google Vids/Gemini المبنية من الصفر بعد تحليل ساكن (2026-12-19).

التحليل ساكن فقط: معلومات عامة منشورة + لا ملف مخرَج محلي بعد.
بلا كوكيز حساب، بلا بيانات مطوّر، بلا اتصال بسيرفرات جوجل،
بلا نسخ كود. الخدمة ويب — لا APK/ثنائي محلي، فأدوات
apktool/jadx/androguard/MobSF/Ghidra لا تنطبق.

الخلاصة المقاسة من المنشور (تتغير، تُراجع عند التجربة بحسابه):
- Google Vids: نموذج Gemini Omni Flash، مقاطع 3–15ث، 720p/1080p،
  24fps، 16:9 أو 9:16. مجاني شخصي: 60 ثانية/شهر أساسًا،
  وعرض حتى 31 يناير 2027 يرفعه إلى 25 توليدًا/شهر. تصدير
  المشروع MP4/GIF/Drive/YouTube خاص، لكن صفحة المساعدة تقول
  المقاطع المولّدة للاستخدام داخل Vids — بوابة تصدير صريحة.
- تطبيق Gemini: الفيديو باشتراك Google AI مدفوع، لا مجاني.
- Gemini API: نموذج الفيديو بلا طبقة مجانية (429 حصة صور=0
  على مفتاحنا أيضًا) — لا يُبنى عليه خط مجاني.
- Google Flow: 50 كريدت/يوم بلا اشتراك، Veo 3.1 Lite بـ10
  للمقطع = 5 مقاطع/يوم؛ ذروة ~14:00–17:00 UTC قد تحجب المجاني.
- كل المخرجات SynthID غير مرئية دائمًا؛ جوجل لا تدّعي ملكية
  المخرجات. لا إزالة علامة أبدًا.

المرفوض بالاسم: كوكيز/جلسات، واجهات داخلية، حسابات متعددة
لحصد الحصة، تغيير منطقة/VPN للالتفاف، إزالة SynthID/علامة،
دفع بلا موافقة مبلغ.
"""

CHECKED = "2026-12-19"

import math


def _num(value, name, positive=False):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError("%s must be a finite number" % name)
    if positive and value <= 0:
        raise ValueError("%s must be positive" % name)
    return value


SURFACES = {
    "google_vids": {
        "name_ar": "Google Vids — Gemini Omni Flash",
        "free_monthly_seconds": 60,
        "promo_generations_monthly": 25,  # حتى 2027-01-31
        "promo_until": "2027-01-31",
        "clip_seconds": (3, 15),
        "resolutions": ("720p", "1080p"),
        "fps": 24,
        "export_gate_ar": "المقاطع للاستخدام داخل Vids حسب المساعدة؛ تأكد أن تصدير المشروع MP4 متاح قبل الاعتماد",
        "watermark": "synthid_invisible",
        "monetized_line": "conditional_export",
    },
    "google_flow": {
        "name_ar": "Google Flow — Veo 3.1 Lite / Omni",
        "free_daily_credits": 50,
        "veo_lite_credit_per_clip": 10,
        "omni_credit_per_second_720p": 3,
        "avoid_utc": "14:00-17:00",
        "watermark": "synthid_invisible",
        "monetized_line": True,
    },
    "gemini_app": {
        "name_ar": "تطبيق Gemini",
        "free_video": False,
        "note_ar": "الفيديو باشتراك Google AI مدفوع؛ لا مجاني",
    },
    "gemini_api": {
        "name_ar": "Gemini API",
        "free_video": False,
        "note_ar": "نموذج الفيديو بلا طبقة مجانية؛ 429 = إيقاف صلب بلا إعادة",
    },
}

REJECTED = (
    "cookies_sessions", "internal_apis", "multi_account_quota",
    "region_spoofing", "watermark_removal", "paid_without_approval",
)


def vids_quota_plan(clip_seconds=6, clips_wanted=3, promo=True):
    """كم مقطعًا يكفيه مجاني Vids شهريًا، بالعرض وبدونه."""
    _num(clip_seconds, "clip_seconds", positive=True)
    _num(clips_wanted, "clips_wanted")
    base_clips = SURFACES["google_vids"]["free_monthly_seconds"] // clip_seconds
    promo_clips = SURFACES["google_vids"]["promo_generations_monthly"] if promo else base_clips
    return {
        "clip_seconds": clip_seconds,
        "base_clips_monthly": int(base_clips),
        "promo_clips_monthly": int(promo_clips),
        "promo_until": SURFACES["google_vids"]["promo_until"],
        "clips_wanted": clips_wanted,
        "covers_wanted_base": base_clips >= clips_wanted,
        "covers_wanted_promo": promo_clips >= clips_wanted,
        "daily_line_verdict_ar": "Vids شهري لا يومي: تجربة/احتياطي، وFlow اليومي هو الأساسي",
    }


def surface_router(need_clips_per_day=3, clip_seconds=6):
    """أي سطح جوجل مشروع يغطي الحاجة اليومية فعلًا."""
    flow_clips = SURFACES["google_flow"]["free_daily_credits"] // SURFACES["google_flow"]["veo_lite_credit_per_clip"]
    vids = vids_quota_plan(clip_seconds, need_clips_per_day * 30)
    return {
        "need_clips_per_day": need_clips_per_day,
        "flow_clips_per_day": int(flow_clips),
        "flow_covers": flow_clips >= need_clips_per_day,
        "vids_covers_month": vids["covers_wanted_promo"],
        "gemini_app_free": False,
        "gemini_api_free": False,
        "primary_ar": "Google Flow" if flow_clips >= need_clips_per_day else "لا سطح مجاني يكفي؛ رجوع ثابت",
        "fallback_ar": "Google Vids بالعرض الشهري ثم الصور الثابتة؛ النشر لا يتوقف",
    }


def provenance_note(metadata_text=""):
    """SynthID غير مرئية لا تُقرأ من الوسوم؛ لا ندّعي كشفها محليًا."""
    text = (metadata_text or "").lower()
    markers = [m for m in ("synthid", "c2pa", "content credentials", "google") if m in text]
    return {
        "markers_found": markers,
        "synthid_always": True,
        "locally_detectable": False,
        "rule_ar": "لا حذف/تعديل لإخفاء مصدر AI؛ الإفصاح عند النشر حسب سياسة المنصة",
    }


def export_gate(surface="google_vids", export_confirmed=False):
    """بوابة اعتماد سطح لخط الربح قبل صرف الحصة — fail-closed."""
    if surface not in SURFACES:
        return {"ok": False, "reason_ar": "سطح غير معروف/مرفوض: لا اعتماد بلا قائمة سماح"}
    if surface == "google_vids" and export_confirmed is not True:
        return {"ok": False, "reason_ar": SURFACES["google_vids"]["export_gate_ar"]}
    if surface in ("gemini_app", "gemini_api"):
        return {"ok": False, "reason_ar": SURFACES[surface]["note_ar"]}
    return {"ok": True, "reason_ar": "مسموح مشروعًا ضمن الحصة المجانية الرسمية"}


def retry_policy(error_text=""):
    """429/ذروة/بوابة دفع: سياسة بلا إلحاح وبلا تجاوز."""
    t = (error_text or "").lower()
    if "429" in t or "quota" in t:
        return {"action": "stop", "reason_ar": "حصة منتهية/429: إيقاف صلب، لا إعادة ولا تبديل مزوّد للالتفاف"}
    if "peak" in t or "unusual" in t:
        return {"action": "wait", "reason_ar": "ذروة/نشاط غير معتاد: انتظار ومحاولة لاحقة واحدة، والرجوع ثابت الآن"}
    if "pay" in t or "subscribe" in t or "upgrade" in t:
        return {"action": "stop", "reason_ar": "بوابة مدفوعة: توقف، لا دفع بلا موافقة مبلغ"}
    return {"action": "fallback_still", "reason_ar": "فشل غير مصنّف: صور ثابتة، النشر لا يتوقف"}


def session_manifest(prompt, surface="google_vids", clip_seconds=6, aspect="9:16"):
    """مانيفست جلسة قابل لإعادة الإنتاج قبل صرف أي حصة."""
    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("prompt required")
    if surface not in SURFACES:
        raise ValueError("unknown surface")
    _num(clip_seconds, "clip_seconds", positive=True)
    lo, hi = SURFACES["google_vids"]["clip_seconds"]
    return {
        "surface": surface, "prompt": prompt.strip(),
        "clip_seconds": clip_seconds, "aspect": aspect,
        "within_vids_range": lo <= clip_seconds <= hi,
        "checked": CHECKED, "rejected": list(REJECTED),
    }


def plan_google_vids(cfg=None, clips_needed=3, clip_seconds=6,
                     export_confirmed=True, generation_error=""):
    """خطة اليوم: Vids احتياطي شهري مؤكد التصدير، Flow الأساسي.

    التصدير تأكد فعليًا 2026-12-19: توليد 6ث 720p 9:16 بحساب
    المستخدم وتنزيل MP4 بنجاح، والحصة المتبقية وقتها 240 ثانية.
    التوليد يبقى بحسابه في الواجهة الرسمية؛ فشل الخطة أو التوليد
    يرجع للصور الثابتة ولا يعطّل النشر. بلا شبكة وبلا دفع.
    """
    router = surface_router(clips_needed, clip_seconds)
    quota = vids_quota_plan(clip_seconds, clips_needed)
    gate = export_gate("google_vids", export_confirmed)
    retry = retry_policy(generation_error) if generation_error else None
    return {
        "paid": False, "network": False,
        "primary": "google_flow",
        "vids_role": "monthly_backup" if gate["ok"] else "trial_only",
        "export_confirmed": bool(export_confirmed),
        "router": router, "quota": quota, "export_gate": gate,
        "retry": retry,
        "provenance": provenance_note(),
        "rejected": list(REJECTED),
        "detail_ar": (
            "Google Flow أساسي الحركة اليومي (5 مقاطع/يوم)، "
            "وGoogle Vids احتياطي شهري مؤكد التصدير "
            "(%d مقطعًا بالعرض)، وGemini بلا فيديو مجاني؛ "
            "الرجوع ثابت عند الفشل"
            % quota["promo_clips_monthly"]),
    }
