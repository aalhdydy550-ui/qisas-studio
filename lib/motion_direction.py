#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""بوابة إخراج حركة موحّدة للمشاهد الداعمة والكشف — من الصفر.

المناسبة: منشور 23 ديسمبر 2026 يجمع 20 «مهارة موشن» لوكلاء البرمجة
(إعلانات إطلاق، محركات HTML/React، تفكيك حركة، مؤثرات، ريلز).
أغلبها مغطّى عندنا أصلًا: HyperFrames في ``lib.html_frame``، وCinetic
وExplainer وStickman كمهارات/أنماط، وFFmpeg محلي. الفجوة الحقيقية
التي لا يغطيها أيٌّ منها منفردًا: **قرار إخراج واحد قبل أي رندر** —
شخصية حركة واحدة للفيديو، منحنى توقيع واحد يهيمن، اتجاه تخفيف حسب
الدخول/الخروج، سقف تجاوز (overshoot)، تمثيل لحظة الكشف
(استعداد/تجميد/استرداد)، ميزانية انتقالات، وحتمية ببذرة — ثم حلقة
«ارندر/انظر/أصلح الأسوأ/أعد الفحص» موثقة لا ادعاء جودة.

حدودنا ثابتة: الحركة المحلية للمشهد الداعم أسفل الصورة فقط (بند 56)،
لا تحريك محلي لشخصيات ولا zoom-pan/بارالاكس، لا نص أعلى الصورة،
والفيلم المتحرك من Flow/Vids. لا تثبيت أي مهارة/محرك من القائمة:
التراخيص متفاوتة (HyperFrames وPixelFX وLottieFiles وCinetic
Apache/MIT، وRemotion ترخيص مصدر متاح لا مفتوح OSI ومجاني للأفراد
والفرق الصغيرة فقط، وGSAP بترخيصه القياسي) — الأنماط وحدها تُبنى هنا.

كل فحص فاشل مغلق: ``validate_motion_plan`` يرجع أخطاء صريحة،
والغياب (بذرة/شخصية/منحنى) خطأ لا نجاح صامت.
"""
import math

__all__ = ["PERSONALITIES", "EASINGS", "ease", "validate_motion_plan",
           "review_loop_verdict", "route_engine"]

# شخصية واحدة لكل فيديو: مدة دخول نموذجية وسقف تجاوز ومنحنى توقيع.
PERSONALITIES = {
    "calm_story": {"enter_s": (0.35, 0.60), "overshoot_cap_pct": 3.0,
                   "signature": "ease_out_cubic",
                   "note_ar": "قصة هادئة/عبرة: حركة تشرح ولا تستعرض"},
    "tense_reveal": {"enter_s": (0.20, 0.40), "overshoot_cap_pct": 12.0,
                     "signature": "ease_out_back",
                     "note_ar": "كشف/اتهام/مهلة: دخول أسرع وتجاوز محسوب"},
    "heritage_warm": {"enter_s": (0.40, 0.70), "overshoot_cap_pct": 5.0,
                      "signature": "ease_out_cubic",
                      "note_ar": "تراثي/ديني: إيقاع أبطأ ووقار بصري"},
}

EASINGS = frozenset({"linear", "ease_out_cubic", "ease_in_cubic",
                     "ease_in_out_cubic", "ease_out_back",
                     "ease_out_expo"})
_ENTER_EASINGS = frozenset({"ease_out_cubic", "ease_out_back",
                            "ease_out_expo"})
_EXIT_EASINGS = frozenset({"ease_in_cubic"})
_SPATIAL_KINDS = frozenset({"enter", "exit", "move"})
_KINDS = _SPATIAL_KINDS | {"counter", "progress"}
_ZONES = frozenset({"below_picture", "supporting_strip", "generated_film"})


def ease(name, t, overshoot_pct=0.0):
    """قيمة منحنى عند t في [0,1] — دالة نقية قابلة للبحث الزمني."""
    if name not in EASINGS:
        raise ValueError("منحنى تخفيف مجهول: %r" % (name,))
    if type(t) not in (int, float) or isinstance(t, bool) \
            or not math.isfinite(t) or not 0.0 <= t <= 1.0:
        raise ValueError("t يجب أن يكون رقمًا في [0,1]: %r" % (t,))
    t = float(t)
    if name == "linear":
        return t
    if name == "ease_out_cubic":
        return 1.0 - (1.0 - t) ** 3
    if name == "ease_in_cubic":
        return t ** 3
    if name == "ease_in_out_cubic":
        return 4 * t ** 3 if t < 0.5 else 1 - ((-2 * t + 2) ** 3) / 2
    if name == "ease_out_expo":
        return 1.0 if t == 1.0 else 1.0 - 2 ** (-10 * t)
    # ease_out_back: التجاوز من النسبة المعلنة لا ثابت منسوخ.
    s = max(0.0, float(overshoot_pct)) / 100.0 * 1.70158 / 0.10 \
        if overshoot_pct else 0.0
    return 1.0 + (s + 1.0) * (t - 1.0) ** 3 + s * (t - 1.0) ** 2


def _num(value):
    return type(value) in (int, float) and not isinstance(value, bool) \
        and math.isfinite(value)


def validate_motion_plan(plan):
    """افحص خطة حركة قبل الرندر. يرجع dict: ok/errors/warnings/stats."""
    errors, warnings = [], []
    if not isinstance(plan, dict):
        return {"ok": False, "errors": ["الخطة يجب أن تكون قاموسًا"],
                "warnings": [], "stats": {}}
    personality = plan.get("personality")
    if personality not in PERSONALITIES:
        errors.append("شخصية حركة واحدة معلنة مطلوبة من %s (جاء %r)"
                      % (sorted(PERSONALITIES), personality))
        personality = None
    signature = plan.get("signature_easing")
    if signature not in EASINGS or signature == "linear":
        errors.append("منحنى توقيع غير خطي مطلوب (جاء %r)" % (signature,))
    if not isinstance(plan.get("seed"), int) \
            or isinstance(plan.get("seed"), bool):
        errors.append("بذرة حتمية (seed صحيح) مطلوبة: لا عشوائية بلا بذرة")
    if plan.get("local_character_animation"):
        errors.append("تحريك محلي للشخصيات ممنوع (بند 56): الفيلم مولّد "
                      "والمحلي مشهد داعم فقط")
    if plan.get("text_zone") == "top":
        errors.append("نص أعلى الصورة ممنوع أبدًا")
    zone = plan.get("zone", "supporting_strip")
    if zone not in _ZONES:
        errors.append("منطقة حركة غير مسموحة: %r (المسموح %s)"
                      % (zone, sorted(_ZONES)))

    elements = plan.get("elements")
    if not isinstance(elements, list) or not elements:
        errors.append("عناصر حركة غير فارغة مطلوبة")
        elements = []
    spatial = 0
    signature_hits = 0
    groups = {}
    for i, el in enumerate(elements):
        if not isinstance(el, dict):
            errors.append("عنصر %d ليس قاموسًا" % i)
            continue
        kind = el.get("kind")
        easing = el.get("easing")
        duration = el.get("duration_s")
        start = el.get("start_s", 0.0)
        if kind not in _KINDS:
            errors.append("عنصر %d: نوع مجهول %r" % (i, kind))
            continue
        if easing not in EASINGS:
            errors.append("عنصر %d: منحنى مجهول %r" % (i, easing))
            continue
        if not _num(duration) or duration <= 0:
            errors.append("عنصر %d: مدة موجبة مطلوبة" % i)
            continue
        if not _num(start) or start < 0:
            errors.append("عنصر %d: بداية سالبة/غير رقمية" % i)
            continue
        if kind in _SPATIAL_KINDS:
            spatial += 1
            if easing == signature:
                signature_hits += 1
            if easing == "linear":
                errors.append("عنصر %d: خطي لحركة مكانية ممنوع "
                              "(الخطي للعدّاد/التقدم فقط)" % i)
        if kind == "enter":
            if easing not in _ENTER_EASINGS:
                errors.append("عنصر %d: الدخول بمنحنى متباطئ "
                              "(ease_out*) لا %r" % (i, easing))
            if personality:
                lo, hi = PERSONALITIES[personality]["enter_s"]
                if not lo <= duration <= hi:
                    errors.append(
                        "عنصر %d: مدة دخول %.2fث خارج نطاق شخصية %s "
                        "(%.2f–%.2fث)" % (i, duration, personality, lo, hi))
        if kind == "exit":
            if easing not in _EXIT_EASINGS:
                errors.append("عنصر %d: الخروج بمنحنى متسارع "
                              "(ease_in_cubic) لا %r" % (i, easing))
            if duration > 0.45:
                errors.append("عنصر %d: خروج %.2fث أطول من 0.45ث — "
                              "الخروج أسرع من الدخول دائمًا" % (i, duration))
        if kind == "move" and easing != "ease_in_out_cubic":
            errors.append("عنصر %d: النقل المكاني ease_in_out_cubic" % i)
        overshoot = el.get("overshoot_pct", 0.0)
        if not _num(overshoot) or overshoot < 0:
            errors.append("عنصر %d: تجاوز سالب/غير رقمي" % i)
        elif personality and overshoot > \
                PERSONALITIES[personality]["overshoot_cap_pct"]:
            errors.append("عنصر %d: تجاوز %.1f%% فوق سقف شخصية %s "
                          "(%.1f%%)" % (i, overshoot, personality,
                                        PERSONALITIES[personality]
                                        ["overshoot_cap_pct"]))
        group = el.get("group")
        if group:
            groups.setdefault(group, []).append(float(start))
    if spatial and signature in EASINGS:
        share = signature_hits / spatial
        if share < 0.8:
            errors.append("منحنى التوقيع يغطي %.0f%% من الحركة المكانية "
                          "فقط — المطلوب 80%% فأكثر حتى لا تبدو الحركة "
                          "عشوائية" % (share * 100))
    else:
        share = 0.0
    for group, starts in groups.items():
        starts.sort()
        for a, b in zip(starts, starts[1:]):
            step = b - a
            if step and not 0.03 <= step <= 0.12:
                errors.append("مجموعة %r: خطوة تتابع %.3fث خارج "
                              "0.03–0.12ث" % (group, step))
        if starts and starts[-1] - starts[0] > 0.5:
            errors.append("مجموعة %r: تتابع كلي %.2fث فوق 0.5ث"
                          % (group, starts[-1] - starts[0]))

    transitions = plan.get("transitions") or []
    if not isinstance(transitions, list):
        errors.append("transitions يجب أن تكون قائمة")
        transitions = []
    families = {t.get("family") for t in transitions
                if isinstance(t, dict) and t.get("family")}
    if len(families) > 1:
        errors.append("عائلة انتقال واحدة للفيديو (جاء %s)"
                      % sorted(families))
    total_transition = 0.0
    for i, tr in enumerate(transitions):
        if not isinstance(tr, dict) or not _num(tr.get("duration_s")):
            errors.append("انتقال %d بلا مدة رقمية" % i)
            continue
        if tr["duration_s"] > 0.4:
            errors.append("انتقال %d: %.2fث فوق 0.4ث"
                          % (i, tr["duration_s"]))
        total_transition += float(tr["duration_s"])
    video_s = plan.get("video_duration_s", 60.0)
    if _num(video_s) and video_s > 0 \
            and total_transition > 0.02 * video_s:
        errors.append("ميزانية انتقالات %.2fث فوق 2%% من مدة الفيديو"
                      % total_transition)

    reveal = plan.get("reveal")
    if reveal is not None:
        if not isinstance(reveal, dict):
            errors.append("reveal يجب أن يكون قاموس مراحل")
        else:
            # تمثيل لحظة الكشف: استعداد يسبق، تجميد عند الاصطدام،
            # استرداد بعده — بلا أيٍّ منها تبدو اللحظة ملصقًا.
            bounds = {"anticipation_s": (0.08, 0.25),
                      "freeze_s": (0.06, 0.20),
                      "recovery_s": (0.15, 0.50)}
            for key, (lo, hi) in bounds.items():
                value = reveal.get(key)
                if not _num(value) or not lo <= value <= hi:
                    errors.append("كشف: %s مطلوب في %.2f–%.2fث (جاء %r)"
                                  % (key, lo, hi, value))
    elif plan.get("has_reveal_moment"):
        warnings.append("لحظة كشف معلنة بلا مراحل استعداد/تجميد/استرداد")

    return {"ok": not errors, "errors": errors, "warnings": warnings,
            "stats": {"spatial_elements": spatial,
                      "signature_share": round(share, 3),
                      "transition_total_s": round(total_transition, 3),
                      "transition_families": sorted(families)}}


def review_loop_verdict(rounds):
    """حلقة ارندر/انظر/أصلح الأسوأ: جاهز فقط بعد إعادة فحص موثقة.

    كل جولة: contact_sheet (bool)، worst_fix (نص)، rechecked (bool).
    ادعاء «طلع حلو» بلا ورقة اتصال وإعادة فحص = غير جاهز.
    """
    if not isinstance(rounds, list) or not rounds:
        return {"ready": False,
                "reason_ar": "لا جولات مراجعة: ارندر وانظر قبل الادعاء"}
    for i, rnd in enumerate(rounds):
        if not isinstance(rnd, dict) or not rnd.get("contact_sheet"):
            return {"ready": False,
                    "reason_ar": "جولة %d بلا ورقة اتصال/إطارات مفتاحية"
                                 % (i + 1)}
        if not str(rnd.get("worst_fix") or "").strip():
            return {"ready": False,
                    "reason_ar": "جولة %d بلا تسمية أسوأ عيب وإصلاحه"
                                 % (i + 1)}
    last = rounds[-1]
    if not last.get("rechecked"):
        return {"ready": False,
                "reason_ar": "آخر إصلاح لم يُعاد فحصه بعد الرندر"}
    return {"ready": True, "rounds": len(rounds),
            "reason_ar": "مراجعة موثقة بورقة اتصال وإعادة فحص"}


def route_engine(job, team_size=1):
    """توجيه مهمة حركة لمحرك مشروع عندنا + ملاحظة ترخيص صريحة.

    لا تثبيت هنا: التوجيه يسمي الطريق القائم وبوابة الترخيص إن
    اقتُرح محرك خارجي لاحقًا بفحص ساكن وموافقة.
    """
    routes = {
        "data_strip": ("local_deterministic",
                       "مشهد داعم محلي حتمي (html_frame/بند 56) — "
                       "لا محرك خارجي"),
        "story_film": ("flow_veo_lite",
                       "فيلم مولّد مشروع؛ Google Vids احتياطي، "
                       "وثابت عند الفشل"),
        "product_promo": ("local_deterministic",
                          "تكوين تصريحي محلي؛ Remotion ترخيصه مصدر "
                          "متاح لا OSI ومجاني للأفراد/فرق ≤3 فقط، "
                          "وHyperFrames Apache-2.0 — أي تثبيت لاحق "
                          "بفحص ساكن وموافقة لا من قائمة منشور"),
        "reference_study": ("timing_profile_only",
                            "دراسة توقيت مرجع (قطع/ثبات/إيقاع) فقط — "
                            "لا إعادة بناء محتوى الغير ولا نسخ حركة "
                            "بعينها"),
        "pixel_effect": ("original_code_effect",
                         "مؤثر أصلي بالكود ببذرة ومراحل كشف؛ لا مكتبة "
                         "مؤثرات منسوخة ولو MIT"),
    }
    if job not in routes:
        raise ValueError("مهمة حركة مجهولة: %r (المعروف %s)"
                         % (job, sorted(routes)))
    engine, note = routes[job]
    if job == "product_promo" and isinstance(team_size, int) \
            and team_size > 3:
        note += "؛ وفريق >3 خارج مجانية Remotion أصلًا"
    return {"job": job, "engine": engine, "license_note_ar": note,
            "install": False}


def motion_direction_plan(cfg=None):
    """خطة إخراج الحركة اليومية: بوابة قبل الرندر، بلا شبكة/إنفاق."""
    return {
        "paid": False, "network": False,
        "gates": ["validate_motion_plan", "review_loop_verdict",
                  "route_engine"],
        "detail_ar": ("إخراج حركة واحد قبل الرندر: شخصية واحدة "
                      "ومرحلتا استعداد/تجميد/استرداد وحلقة ورقة "
                      "اتصال؛ توجيه محرك بترخيصه وبلا تثبيت من "
                      "قائمة منشور، والحركة أسفل الصورة فقط"),
    }
