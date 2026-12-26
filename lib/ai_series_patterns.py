#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""أنماط مسلسل AI متسلسل — 2026-12-26، من الصفر.

منشور 24 ديسمبر 2026 ادّعى مسلسل AI كاملًا 100 حلقة
«ببلاش» من برنامج واحد (جملة ← قصة ← مشاهد جاهزة ←
كسب يوتيوب/تيك توك/شورت دراما) واسم البرنامج في أول
تعليق. قراءة المنشور وأحدث 20 تعليقًا (26 ديسمبر) لم
تسمِّ البرنامج — طُعم «تفاصيل/تم» وسبام روابط — وبحث
الويب باسم المؤلف + ادعاء 100 حلقة لم يعطِ دليلًا قابلًا
للربط: اسم البرنامج «لم أتحقق» ولا يُخمَّن.

المتحقق من فئة الأدوات عمومًا (مصادر رسمية عبر مقارنات
مؤرخة ديسمبر 2026): «مجاني» دائمًا كريدت محدود بصلاحية
(Flow مثلًا 50 كريدت/يوم لا يترحّل، مقطع Veo Lite ‏10
كريدت = ~5 مقاطع قصيرة/يوم، SynthID دائمًا)، والترخيص
التجاري على المجاني غالبًا غير مصرّح أو ممنوع. وسياسات
يوتيوب: AI وحده لا يمنع الربح، لكن المحتوى غير الأصيل
(inauthentic، أعيدت تسميته 15 يوليو 2025) والمكرر
والمُنتَج جماعيًا بقوالب عامة يمنع، وإفصاح المحتوى
الواقعي المولّد واجب عند الرفع.

الحد الفاصل عندنا: لا تعليق «تفاصيل/تم» ولا طُعم تفاعل،
لا تسجيل/دخول باسمه، لا صوت مولّد بديل عن عمر الأصلي،
لا تقديم AI كعمل بشري، ولا اعتماد أداة واحدة بلا بديل.
المفيد المشروع: تحويل ادعاء «مجاني/عدد حلقات» لوحدات
قابلة للحساب قبل الاعتماد، تكلفة حلقة حقيقية، قائمة
إفصاح وأصالة فشل مغلق، ثبات شخصية بمرجع وفحص انحراف،
ورفض الاعتماد الأحادي. مدخل ناقص = «غير متاح» لا صفر.
"""

UNAVAILABLE = "غير متاح"


def _num(value):
    """رقم موجب حقيقي أو None (الناقص غير متاح لا صفر)."""
    if type(value) not in (int, float) or value != value:
        return None
    if value in (float("inf"), float("-inf")) or value <= 0:
        return None
    return float(value)


def free_episodes_claim_gate(claimed_episodes=None,
                             credits_total=None,
                             credits_per_clip=None,
                             clips_per_episode=None,
                             credit_expiry_days=None,
                             watermark=None,
                             commercial_license=None,
                             account_required=None):
    """ادعاء «N حلقة ببلاش» يُحوَّل لوحدات قبل الاعتماد.

    يلزم: كريدت كلي وكلفة مقطع ومقاطع/حلقة وصلاحية
    وعلامة مائية وترخيص تجاري وحاجة حساب. أي ناقص =
    «غير متاح» والحكم «لم أتحقق» فشلًا مغلقًا، لا صفرًا
    يجمّل الادعاء.
    """
    fields = {"claimed_episodes": _num(claimed_episodes),
              "credits_total": _num(credits_total),
              "credits_per_clip": _num(credits_per_clip),
              "clips_per_episode": _num(clips_per_episode),
              "credit_expiry_days": _num(credit_expiry_days)}
    flags = {"watermark": watermark,
             "commercial_license": commercial_license,
             "account_required": account_required}
    missing = [k for k, v in fields.items() if v is None]
    missing += [k for k, v in flags.items()
                if not isinstance(v, bool)]
    if missing:
        return {"ok": False, "verdict": "unverified",
                "reason": "missing_units",
                "missing": sorted(missing),
                "missing_ar": UNAVAILABLE,
                "detail_ar": "ادعاء حلقات مجانية بلا وحدات "
                             "كاملة (كريدت/مقطع/صلاحية/"
                             "علامة/ترخيص): لم أتحقق"}
    per_episode = fields["credits_per_clip"] * \
        fields["clips_per_episode"]
    max_episodes = int(fields["credits_total"] // per_episode)
    blockers = []
    if max_episodes < fields["claimed_episodes"]:
        blockers.append("credits_short")
    if flags["watermark"]:
        blockers.append("watermarked_free")
    if not flags["commercial_license"]:
        blockers.append("no_commercial_license")
    return {"ok": not blockers,
            "verdict": "supported" if not blockers
            else "claim_overstated",
            "claimed_episodes": fields["claimed_episodes"],
            "max_episodes_from_credits": max_episodes,
            "credits_per_episode": per_episode,
            "credit_expiry_days": fields["credit_expiry_days"],
            "account_required": flags["account_required"],
            "blockers": blockers,
            "detail_ar": "الحد الأقصى من الكريدت %d حلقة "
                         "مقابل ادعاء %d"
                         % (max_episodes,
                            fields["claimed_episodes"])}


def episode_true_cost(credits_per_clip=None,
                      clips_per_episode=None,
                      attempts_per_clip=None,
                      price_per_credit=None):
    """تكلفة الحلقة الحقيقية شاملة المحاولات الفاشلة.

    سعر الكريدت ناقص = التكلفة النقدية «غير متاح» لا
    صفر، ويبقى حساب الكريدت وحده.
    """
    cpc = _num(credits_per_clip)
    clips = _num(clips_per_episode)
    attempts = _num(attempts_per_clip)
    if cpc is None or clips is None or attempts is None:
        return {"ok": False, "reason": "missing_units",
                "cost_ar": UNAVAILABLE,
                "detail_ar": "كلفة مقطع/مقاطع/محاولات "
                             "ناقصة: غير متاح"}
    if attempts < 1:
        return {"ok": False, "reason": "attempts_below_one",
                "detail_ar": "محاولات لكل مقطع أقل من 1 "
                             "مستحيلة حسابيًا"}
    credits = cpc * clips * attempts
    price = _num(price_per_credit)
    return {"ok": True, "credits_per_episode": credits,
            "money_cost": (credits * price
                           if price is not None else None),
            "money_cost_ar": ("%.4f" % (credits * price)
                              if price is not None
                              else UNAVAILABLE),
            "detail_ar": "حلقة = %g كريدت بمحاولاتها"
                         % credits}


def publishable_episodes(credits_total=None,
                         credits_per_episode=None,
                         expiry_days=None,
                         episodes_per_day=None):
    """حلقات قابلة للنشر فعليًا قبل انتهاء الكريدت.

    الكريدت المنتهي لا ينتج حلقات: السقف الأصغر بين
    ما يكفيه الكريدت وما يُنتج داخل الصلاحية.
    """
    total = _num(credits_total)
    per = _num(credits_per_episode)
    expiry = _num(expiry_days)
    rate = _num(episodes_per_day)
    if None in (total, per, expiry, rate):
        return {"ok": False, "reason": "missing_units",
                "publishable_ar": UNAVAILABLE,
                "detail_ar": "مدخل ناقص: غير متاح لا صفر"}
    by_credits = int(total // per)
    by_time = int(expiry * rate)
    return {"ok": True,
            "by_credits": by_credits, "by_expiry": by_time,
            "publishable": min(by_credits, by_time),
            "binding": ("credits" if by_credits <= by_time
                        else "expiry"),
            "detail_ar": "قابل للنشر %d (القيد: %s)"
                         % (min(by_credits, by_time),
                            "الكريدت" if by_credits <= by_time
                            else "الصلاحية")}


def disclosure_originality_gate(platform=None, realistic=None,
                                ai_voice=None,
                                omar_original=None,
                                disclosure_done=None,
                                materially_varied=None,
                                human_vision=None,
                                presented_as_human=None):
    """إفصاح AI وأصالة قبل نشر أي حلقة مولّدة — فشل مغلق.

    صوت مولّد بديل عن عمر أو تقديم AI كعمل بشري مرفوض
    دائمًا. محتوى واقعي مولّد بلا إفصاح موقوف. حلقات
    قالب مكرر بلا تنويع مادي ورؤية بشرية = خطر محتوى
    غير أصيل/مكرر على الربح مهما كان الإفصاح سليمًا.
    """
    if presented_as_human:
        return {"ok": False, "reason": "ai_as_human",
                "detail_ar": "تقديم AI كعمل بشري مرفوض"}
    if ai_voice and not omar_original:
        return {"ok": False, "reason": "ai_voice_replaces_omar",
                "detail_ar": "صوت مولّد لا يحل محل تسجيل "
                             "عمر الأصلي المطابق"}
    checks = {"platform": bool(platform),
              "realistic_known": isinstance(realistic, bool),
              "disclosure_known":
                  isinstance(disclosure_done, bool),
              "varied_known":
                  isinstance(materially_varied, bool),
              "vision_known": isinstance(human_vision, bool)}
    missing = [k for k, v in checks.items() if not v]
    if missing:
        return {"ok": False, "reason": "missing_checks",
                "missing": sorted(missing),
                "detail_ar": "فحص إفصاح/أصالة ناقص: موقوف"}
    if realistic and not disclosure_done:
        return {"ok": False, "reason": "disclosure_required",
                "detail_ar": "محتوى واقعي مولّد بلا إفصاح "
                             "عند الرفع: موقوف"}
    if not materially_varied or not human_vision:
        return {"ok": False, "reason": "inauthentic_risk",
                "detail_ar": "قالب مكرر بلا تنويع مادي/"
                             "رؤية بشرية: خطر رفض ربح "
                             "محتوى غير أصيل"}
    return {"ok": True, "platform": str(platform),
            "detail_ar": "إفصاح وأصالة موثقان قبل النشر"}


def character_consistency_gate(reference_fixed=None,
                               drift_checked=None,
                               episodes_checked=None,
                               drift_found=None):
    """ثبات شخصية عبر سلسلة: مرجع ثابت + فحص انحراف.

    بلا مرجع مثبت (وصف/صورة مرجعية واحدة لكل الحلقات)
    أو بلا فحص انحراف على حلقات فعلية لا يُدّعى الثبات.
    """
    if not reference_fixed:
        return {"ok": False, "reason": "no_fixed_reference",
                "detail_ar": "لا مرجع شخصية ثابت: الثبات "
                             "ادعاء بلا أساس"}
    checked = _num(episodes_checked)
    if not drift_checked or checked is None:
        return {"ok": False, "reason": "drift_unchecked",
                "detail_ar": "انحراف الشخصية غير مفحوص "
                             "على حلقات فعلية: لم أتحقق"}
    if drift_found:
        return {"ok": False, "reason": "drift_found",
                "episodes_checked": int(checked),
                "detail_ar": "انحراف شخصية ظاهر: إصلاح "
                             "المرجع قبل حلقة جديدة"}
    return {"ok": True, "episodes_checked": int(checked),
            "detail_ar": "مرجع ثابت وانحراف مفحوص على "
                         "%d حلقة" % int(checked)}


def single_tool_dependency_gate(export_available=None,
                                fallback_route=None,
                                assets_owned=None):
    """رفض الاعتماد على أداة واحدة بلا بديل/تصدير.

    سلسلة 100 حلقة على أداة واحدة بلا تصدير أصول وبلا
    مسار بديل (Flow أساسي وVids احتياطي عندنا) رهينة
    تغيير حدود أو إغلاق.
    """
    blockers = []
    if not export_available:
        blockers.append("no_export")
    if not fallback_route:
        blockers.append("no_fallback")
    if not assets_owned:
        blockers.append("assets_not_owned")
    return {"ok": not blockers, "blockers": blockers,
            "detail_ar": ("تصدير وبديل وأصول مملوكة"
                          if not blockers else
                          "اعتماد أحادي مرفوض: %s"
                          % "، ".join(blockers))}


def plan_ai_series_patterns(cfg=None):
    """خطة يومية: ادعاء حلقات بوحداته وإفصاح وأصالة."""
    return {"paid": False, "network": False, "ok": True,
            "detail_ar": "ادعاء «حلقات ببلاش» بوحدات "
                         "كريدت/صلاحية/علامة/ترخيص أو "
                         "«لم أتحقق»، إفصاح وأصالة قبل "
                         "نشر مولّد، وعمر الأصلي وحده",
            "gates": ["free_episodes_claim_gate",
                      "episode_true_cost",
                      "publishable_episodes",
                      "disclosure_originality_gate",
                      "character_consistency_gate",
                      "single_tool_dependency_gate"]}
