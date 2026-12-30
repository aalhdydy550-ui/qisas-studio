#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""أنماط توليد فيديو Vivix — 2026-12-25، من الصفر.

منشور «كل يوم معلومه جديده» 22 ديسمبر 2026 عن
Vivix Studio بموديل W1.2: ادعى 240 كريديت مجاني
بأي إيميل، وفيديو 15 ثانية 720p بـ100 كريديت فيكفي
فيديوهين كاملين، وعربي ممتاز مع حوار وصوت وموسيقى
ومؤثرات مدمجة متزامنة، ونص/صورة لفيديو مع تثبيت
الفريم الأول والأخير، ومقاسات 9:16 و16:9 و1:1،
وحثّ على الاستغلال قبل تشديد القيود. التعليقات صفر.

التحقق من الوثائق الرسمية (docs.vivix.ai، قُرئت
25 ديسمبر 2026): الموديل حقيقي، مقاطع 5–15 ثانية،
720p/1080p/1440p، فريم أول/أخير أو مراجع (حتى
8 صور و4 صوت و4 فيديو) ولا يجتمعان. لكن عملتين
منفصلتين: جواهر Studio (240 عند التسجيل تنتهي بعد
7 أيام، و7,000 جوهرة ≈ 1,166 ثانية فيقدَّر الرصيد
المجاني بنحو 40 ثانية لا «فيديوهين مضمونين» عند
كل إعداد) وكريديت API ‏W بسعر 0.003 دولار ولا
مجاني فيه، وأسعار الثانية (0.005 دولار 720p
بالسرعة العادية) خصم Black Friday مؤقت بلا تاريخ
انتهاء، ورسوم مراجع فوق الأساس (صور 0.015 دولار
للطلب، صوت 0.003 لكل 5 ثوانٍ، فيديو مرجعي 0.06
دولار للثانية عند 720p) فالفيديو المرجعي أغلى
بكثير من التوليد نفسه، ودرجات السرعة أغلى بلا
فرق جودة معلن. جودة العربية والحوار «لم أتحقق»
منها بلا تجربة على حسابه.

الحد الفاصل عندنا: لا تسجيل باسمه ولا «بأي إيميل»
لتجميع رصيد ولا مبلغ بلا موافقة تسمي الخدمة
والمبلغ، والصوت المدمج المولّد لا يحل محل تسجيل
عمر الأصلي المطابق أبدًا — المقطع صورة متحركة
يُكتم صوتها ويُركَّب عمر فوقها. المفيد المشروع:
حساب رصيد مجاني بثوانيه وانتهائه لا بعدد فيديوهات
تسويقي، فصل العملات، تقدير تكلفة شامل رسوم
المراجع والسرعة قبل أي توليد، اختيار وضع واحد
(فريمات أو مراجع) وربط كل مرجع بدور مسمّى في
البرومت، وحياة مهمة غير متزامنة بلا إعادة مدفوعة
تلقائية عند الفشل.

تحسين 2026-12-30 (سبب الجديد): منشور مجموعة
24 ديسمبر «Omni Flash 1.2 Unlimited» بلقطة شاشة
(22 يومًا متبقية، Ingredients to Video، بورتريه
720p/1080p، مقطع 15 ثانية) وخطة شهر «تستحق»
وحلقة بيع وصول في التعليقات (رابط/كيف/بكم/راسلني
أعلّمك) واتهام تعديل صورة — فأُضيفت بوابات ادعاء
«لامحدود» وخطة حلقة بمقاطع ومكونات بحقوق، بدل
وحدة مكررة؛ ولا قديم أُزيل لأن بوابات الرصيد
حاكمة. هوية الأداة وسعرها وحدود «اللامحدود»
الحقيقية «لم أتحقق» بلا مصدر رسمي.
"""

import math

CHECKED = "2026-12-25"

REJECTED = [
    "تسجيل باسمه أو «بأي إيميل» لتجميع رصيد مجاني",
    "حوار/صوت مولّد بديل عن تسجيل عمر الأصلي",
    "مبلغ أو باقة بلا موافقة تسمي الخدمة والمبلغ",
    "سعر خصم مؤقت يُقدَّم سعرًا دائمًا في خطة",
    "نسخ كود أو نص المنشور",
    "شراء وصول/حساب مشترك من بائع تعليقات أو رسائل",
    "تعليق «رابط/كيف» طُعمًا لاستلام أداة",
    "«لامحدود» بلقطة شاشة يُبنى عليه خط إنتاج",
]

# أسعار رسمية مؤقتة (خصم Black Friday) بالدولار/ثانية
BASE_RATE = {
    ("standard", "720p"): 0.005, ("standard", "1080p"): 0.010,
    ("standard", "1440p"): 0.015,
    ("auto", "720p"): 0.009, ("auto", "1080p"): 0.019,
    ("auto", "1440p"): 0.0285,
    ("fast", "720p"): 0.016, ("fast", "1080p"): 0.030,
    ("fast", "1440p"): 0.045,
    ("ultrafast", "720p"): 0.028, ("ultrafast", "1080p"): 0.040,
    ("ultrafast", "1440p"): 0.060,
}
REF_VIDEO_RATE = {"720p": 0.06, "1080p": 0.09, "1440p": 0.12}


def _num(v):
    return type(v) in (int, float) and math.isfinite(v)


def credit_math(gems, gems_per_second, clip_seconds,
                expiry_days=None):
    """رصيد مجاني بثوانيه وانتهائه لا بعدد تسويقي."""
    if not (_num(gems) and gems >= 0
            and _num(gems_per_second) and gems_per_second > 0
            and _num(clip_seconds) and clip_seconds > 0):
        return {"ok": False, "reason": "invalid_numbers"}
    total_seconds = gems / gems_per_second
    clips = int(total_seconds // clip_seconds)
    leftover = total_seconds - clips * clip_seconds
    return {
        "ok": True,
        "total_seconds": round(total_seconds, 1),
        "full_clips": clips,
        "leftover_seconds": round(leftover, 1),
        "expiry_days": expiry_days,
        "warning_ar": ("الرصيد ينتهي بعد %s أيام؛ خطط "
                       "المقاطع قبل التسجيل لا بعده"
                       % expiry_days) if expiry_days else
                      "انتهاء الرصيد غير موثق: لم أتحقق",
    }


def currency_scope_gate(balance_currency, charge_currency):
    """جواهر Studio لا تدفع كريديت API والعكس."""
    known = {"gems", "w_credits", "a_credits"}
    if balance_currency not in known \
            or charge_currency not in known:
        return {"ok": False, "reason": "unknown_currency"}
    if balance_currency != charge_currency:
        return {"ok": False, "reason": "currency_mismatch",
                "detail_ar": "عملتان منفصلتان لا تتبادلان"}
    return {"ok": True}


def cost_estimate(seconds, resolution="720p", speed="standard",
                  ref_images=0, ref_audio_seconds=0,
                  ref_video_seconds=0):
    """تكلفة شاملة رسوم المراجع، بسعر مؤقت موسوم."""
    if not (_num(seconds) and 5 <= seconds <= 15):
        return {"ok": False, "reason": "duration_5_15_only"}
    rate = BASE_RATE.get((speed, resolution))
    if rate is None or resolution not in REF_VIDEO_RATE:
        return {"ok": False, "reason": "unknown_rate"}
    if not all(_num(v) and v >= 0 for v in
               (ref_images, ref_audio_seconds,
                ref_video_seconds)):
        return {"ok": False, "reason": "invalid_references"}
    if ref_images > 8 or ref_audio_seconds > 20 \
            or ref_video_seconds > 20:
        return {"ok": False, "reason": "reference_limits"}
    base = seconds * rate
    images = 0.0
    if ref_images:
        images = 0.015 + 0.015 * max(0, ref_images - 5)
    audio = 0.003 * math.ceil(ref_audio_seconds / 5) \
        if ref_audio_seconds else 0.0
    video = ref_video_seconds * REF_VIDEO_RATE[resolution]
    total = base + images + audio + video
    return {
        "ok": True,
        "base_usd": round(base, 4),
        "reference_usd": round(images + audio + video, 4),
        "total_usd": round(total, 4),
        "temporary_pricing": True,
        "warning_ar": "سعر خصم مؤقت بلا تاريخ انتهاء؛ "
                      "لا تُبنَ خطة دائمة عليه",
        "speed_note_ar": "درجة سرعة أغلى بلا فرق جودة "
                         "معلن؛ العادية هي الافتراض"
        if speed != "standard" else "",
    }


def mode_gate(first_frame=False, last_frame=False,
              references=0):
    """فريمات أو مراجع: وضع واحد لا يجتمعان."""
    if (first_frame or last_frame) and references:
        return {"ok": False, "reason": "modes_exclusive",
                "detail_ar": "الفريمات والمراجع وضعان "
                             "منفصلان؛ اختر واحدًا"}
    mode = "frames" if (first_frame or last_frame) else \
        "references" if references else "text"
    return {"ok": True, "mode": mode}


def prompt_binding(references):
    """كل مرجع بدور مسمّى وموضوع مربوط، لا ترتيب رفع."""
    if not isinstance(references, list) or not references:
        return {"ok": False, "reason": "no_references"}
    unbound = [i for i, r in enumerate(references)
               if not isinstance(r, dict)
               or not str(r.get("role", "")).strip()
               or not str(r.get("subject", "")).strip()]
    if unbound:
        return {"ok": False, "reason": "unbound_references",
                "indexes": unbound}
    return {"ok": True, "bound": len(references)}


def native_audio_gate(generated_dialogue, omar_recording):
    """الصوت المدمج المولّد لا يحل محل عمر أبدًا."""
    if not omar_recording:
        return {"ok": False, "reason": "omar_recording_missing",
                "detail_ar": "بلا تسجيل عمر الأصلي المطابق "
                             "لا نشر، والصوت المولّد ليس بديلًا"}
    return {"ok": True, "mute_generated": bool(generated_dialogue),
            "detail_ar": "يُكتم صوت المقطع المولّد ويُركَّب "
                         "تسجيل عمر الأصلي فوقه"}


def job_next_action(status):
    """حياة مهمة غير متزامنة بلا إعادة مدفوعة تلقائية."""
    actions = {
        "queued": "انتظر واستعلم دوريًا",
        "processing": "انتظر واستعلم دوريًا",
        "succeeded": "نزّل المقطع وتحقق منه قبل التركيب",
        "failed": "اقرأ الخطأ وسجّله؛ لا إعادة توليد "
                  "مدفوعة تلقائيًا بلا قرار",
    }
    if status not in actions:
        return {"ok": False, "reason": "unknown_status"}
    return {"ok": True, "action_ar": actions[status],
            "auto_retry_paid": False}


def unlimited_claim_gate(official_source=False,
                         price_known=False,
                         days_left=None,
                         seller_pm_only=False,
                         screenshot_only=False):
    """«لامحدود» بلقطة وبائع رسائل ادعاء لا خطة."""
    if seller_pm_only:
        return {"ok": False, "reason": "seller_pm_access",
                "detail_ar": "وصول يُباع بالرسائل بلا مصدر "
                             "رسمي: لم أتحقق، ولا شراء "
                             "حساب مشترك"}
    if screenshot_only or not official_source \
            or not price_known:
        return {"ok": False,
                "reason": "unlimited_unverified",
                "detail_ar": "«لامحدود» بلا مصدر رسمي "
                             "وسعر وحدود مكتوبة: لم أتحقق"}
    if days_left is not None and not (
            _num(days_left) and days_left >= 0):
        return {"ok": False, "reason": "invalid_days_left"}
    return {"ok": True, "days_left": days_left,
            "warning_ar": "خطة تنتهي؛ الحلقات قبل الانتهاء "
                          "لا بعده" if days_left else ""}


def episode_clip_plan(episode_seconds, clip_seconds=15,
                      gen_minutes_per_clip=None,
                      portrait=True, resolution="720p"):
    """حلقة بمقاطع 15 ثانية: عدد وزمن توليد صريحان."""
    if not (_num(episode_seconds) and episode_seconds > 0
            and _num(clip_seconds) and 5 <= clip_seconds <= 15):
        return {"ok": False, "reason": "invalid_duration"}
    if resolution not in ("720p", "1080p"):
        return {"ok": False, "reason": "unknown_resolution"}
    clips = math.ceil(episode_seconds / clip_seconds)
    if gen_minutes_per_clip is not None and not (
            _num(gen_minutes_per_clip)
            and gen_minutes_per_clip > 0):
        return {"ok": False, "reason": "invalid_gen_time"}
    return {
        "ok": True, "clips": clips,
        "portrait": bool(portrait),
        "resolution": resolution,
        "gen_minutes_total": round(
            clips * gen_minutes_per_clip, 1)
        if gen_minutes_per_clip else None,
        "warning_ar": "" if gen_minutes_per_clip else
        "زمن توليد المقطع غير مقاس: لم أتحقق، "
        "فلا وعد «حلقة سريعة» قبل قياس مقطع واحد",
    }


def ingredients_gate(ingredients):
    """مكونات مرجعية: دور وحقوق لكل مكوّن."""
    bound = prompt_binding(ingredients)
    if not bound["ok"]:
        return bound
    no_rights = [i for i, r in enumerate(ingredients)
                 if r.get("rights") is not True]
    if no_rights:
        return {"ok": False,
                "reason": "ingredient_rights_unknown",
                "indexes": no_rights,
                "detail_ar": "مكوّن بلا حقوق مثبتة لا "
                             "يدخل خط الربح"}
    return {"ok": True, "bound": bound["bound"]}


def plan_vivix_patterns(cfg=None):
    return {
        "paid": False,
        "network": False,
        "checked": CHECKED,
        "rejected": list(REJECTED),
        "gates": ["credit_math", "currency_scope_gate",
                  "cost_estimate", "mode_gate",
                  "prompt_binding", "native_audio_gate",
                  "job_next_action",
                  "unlimited_claim_gate",
                  "episode_clip_plan",
                  "ingredients_gate"],
        "audio_rule_ar": "مقطع مولّد صورة متحركة يُكتم "
                         "صوتها؛ عمر الأصلي وحده يُنشر",
        "detail_ar": "أنماط Vivix: رصيد بثوانيه وانتهائه، "
                     "عملتان منفصلتان، تكلفة شاملة المراجع، "
                     "وضع واحد ومرجع مربوط بدور، بلا تسجيل "
                     "باسمه ولا صوت مولّد بديل عن عمر",
    }
