#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""بوابة ادعاء تطبيقات الكسب — 2026-12-26، من الصفر.

مناسبة: أمر المستخدم «Attapoll استعمله علي تطبيق».
التحقق 26 ديسمبر 2026: التطبيق Android حقيقي
(com.requapp.requ، AttaPoll Ltd لندن)، ومصر في قائمة
دول الدعم المنشورة لبيانات Google Play، وحد السحب
حوالي 3$ ويختلف بالبلد وطريقة الدفع والرقم الحاكم
شاشة Balance داخل التطبيق، PayPal موثّق وطيب
Revolut/بطاقات هدايا/تبرع حسب البلد، الدفع عادة
دقائق وقد يصل 72 ساعة، وسحب دون الحد قد يُخصم منه
رسم معالجة £3 حسب الشروط المنقولة عن الرسمي.

الحد الفاصل: لا إجابة استطلاعات بالنيابة عن صاحب
الحساب، لا أتمتة/بوت/محاكاة هاتف، لا حسابات متعددة،
لا VPN/تغيير منطقة، لا بيانات ملف كاذبة. المفيد:
بوابة ادعاء قبل أي توصية بتطبيق كسب — حد سحب ورسوم
وسياسة أتمتة وعائد بالساعة بأرقام مسمّاة المصدر،
وناقص = «غير متاح» لا صفر ولا وعد.
"""
import math

MIN_HOURLY_USD = 1.0
MAX_SURVEY_MINUTES = 20


def _num(v):
    return type(v) in (int, float) and not isinstance(v, bool) \
        and math.isfinite(v)


def claim_audit(min_withdrawal_usd, payout_methods,
                fees_named, automation_policy_named,
                country_supported, source_dated):
    """توصية بتطبيق كسب بلا حد/رسوم/سياسة = ادعاء لا دليل."""
    issues = []
    if not _num(min_withdrawal_usd) or min_withdrawal_usd <= 0:
        issues.append("min_withdrawal_unverified")
    if not payout_methods:
        issues.append("payout_methods_unnamed")
    if fees_named is not True:
        issues.append("fees_unnamed")
    if automation_policy_named is not True:
        issues.append("automation_policy_unnamed")
    if country_supported is not True:
        issues.append("country_support_unverified")
    if source_dated is not True:
        issues.append("source_undated")
    return {"ok": not issues, "issues": issues,
            "verdict_ar": "قابل للتوصية المشروطة" if not issues
            else "لم أتحقق: لا توصية قبل إغلاق الناقص"}


def hourly_return(reward_usd, minutes, screenout_share=0.0,
                  screenout_minutes=1.0):
    """عائد ساعة صادق شامل وقت الاستبعاد، لا مكافأة/مدة فقط."""
    if not _num(reward_usd) or reward_usd < 0 \
            or not _num(minutes) or minutes <= 0:
        return {"available": False, "label_ar": "غير متاح"}
    if not _num(screenout_share) \
            or not 0 <= screenout_share < 1:
        return {"available": False, "label_ar": "غير متاح",
                "reason": "screenout_share_invalid"}
    expected_minutes = minutes + (
        screenout_share / (1 - screenout_share)
        * max(screenout_minutes, 0))
    hourly = reward_usd / expected_minutes * 60
    return {"available": True,
            "hourly_usd": round(hourly, 2),
            "expected_minutes": round(expected_minutes, 1),
            "formula_ar": "مكافأة/(مدة+وقت استبعاد متوقع)*60"}


def survey_worth(reward_usd, minutes, stars=None,
                 screenout_share=0.0):
    """استطلاع يستحق وقت صاحب الهاتف أو يُترك بلا ندم."""
    hr = hourly_return(reward_usd, minutes, screenout_share)
    if not hr["available"]:
        return {"worth": False, "reason": "unavailable",
                "detail_ar": "مكافأة/مدة غير متاحة: لا حكم"}
    if minutes > MAX_SURVEY_MINUTES:
        return {"worth": False, "reason": "too_long",
                "hourly_usd": hr["hourly_usd"],
                "detail_ar": "أطول من %d دقيقة: يُترك"
                             % MAX_SURVEY_MINUTES}
    if _num(stars) and stars < 3:
        return {"worth": False, "reason": "low_match_stars",
                "hourly_usd": hr["hourly_usd"],
                "detail_ar": "نجوم مطابقة منخفضة: احتمال "
                             "استبعاد عالٍ"}
    worth = hr["hourly_usd"] >= MIN_HOURLY_USD
    return {"worth": worth,
            "reason": "hourly_ok" if worth else "hourly_low",
            "hourly_usd": hr["hourly_usd"],
            "detail_ar": "يستحق" if worth else
            "عائد ساعة دون %.2f$: وقتك أغلى" % MIN_HOURLY_USD}


def cashout_gate(balance_usd, min_withdrawal_usd,
                 method_available, account_own_name,
                 below_min_fee_usd=None):
    """سحب عند الحد بطريقة متاحة وحساب صاحب الرصيد وحده."""
    if not _num(balance_usd) or not _num(min_withdrawal_usd):
        return {"ok": False, "reason": "amount_unavailable",
                "detail_ar": "رصيد/حد غير متاح لا صفر"}
    if method_available is not True:
        return {"ok": False, "reason": "method_unavailable"}
    if account_own_name is not True:
        return {"ok": False, "reason": "not_own_account",
                "detail_ar": "السحب لحساب صاحب الرصيد فقط"}
    if balance_usd >= min_withdrawal_usd:
        return {"ok": True, "reason": "at_or_above_minimum",
                "detail_ar": "اسحب الآن ولا تكدّس رصيدًا"}
    if _num(below_min_fee_usd) and below_min_fee_usd > 0:
        return {"ok": False, "reason": "below_minimum_fee",
                "fee_usd": below_min_fee_usd,
                "detail_ar": "دون الحد ورسمه يأكل الرصيد: انتظر"}
    return {"ok": False, "reason": "below_minimum",
            "missing_usd": round(
                min_withdrawal_usd - balance_usd, 2)}


def routine_plan(daily_minutes_cap=20):
    """روتين هاتف واقعي: إشعار أولًا وسقف دقائق لا مطاردة."""
    cap = daily_minutes_cap if _num(daily_minutes_cap) \
        and daily_minutes_cap > 0 else 20
    return {"daily_minutes_cap": cap,
            "steps_ar": [
                "إشعارات التطبيق مفعّلة وفحصان قصيران يوميًا",
                "الأعلى نجومًا والأقصر أولًا وعائد ساعة ≥1$",
                "توقف عند سقف الدقائق أو استبعادين متتاليين",
                "سحب فور بلوغ الحد وتسجيل الرقم للمتابعة"],
            "note_ar": "عائد جانبي صغير لا دخل ولا وعد؛ "
                       "الإجابة لصاحب الحساب وحده"}


def plan_earn_app_patterns(cfg=None):
    """خطة: بوابة ادعاء تطبيقات الكسب قبل أي توصية."""
    return {"paid": False, "network": False, "ok": True,
            "detail_ar": "حد سحب ورسوم وسياسة أتمتة وعائد "
                         "ساعة شامل الاستبعاد قبل توصية "
                         "أي تطبيق كسب، وناقص غير متاح"}
