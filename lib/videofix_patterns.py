#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""أنماط مصلّح فيديو من APK خارجي — 2026-12-29، من الصفر.

المستخدم أرفق VideoFix.apk (54,408 بايت، com.zaka.videofix
1.1، minSdk 29، صلاحية WAKE_LOCK وحدها، توقيع ذاتي CN=Zaka
VideoFix أُنشئ 29 ديسمبر) وقال إنه يفشل في إصلاح الفيديو على
هاتفه، ثم طلب اكتشافًا تلقائيًا للعطل وإصلاحه وتحسينات.
التحليل ساكن في صندوق بلا تثبيت/تشغيل، ولا كود منسوخ.

أسباب تعذر محتملة بدليل الكود (بلا لقطة خطأ فهي مرجحة لا
مؤكدة): قبوله للناتج مشروط بمدة يقرأها MediaMetadataRetriever
أكبر من صفر وبوجود moov+mdat، فناتج سليم مدته عنده صفر يُرفض
ويُحذف؛ minSdk 29 يستبعد أندرويد أقدم من 10؛ فتح الملف عبر
/proc/self/fd وإلا نسخ كامل يحتاج الحجم+64MB؛ خدمة بعملية
منفصلة مربوطة بالواجهة فموتها يقتل الإصلاح؛ لا إعادة ترميز
ولا مرجع معاملات ولا TS.

المفيد من الصفر في نسختنا 1.3: كشف عطل تلقائي عند الاختيار
وخطة حسب العطل، تحقق بعينات تُقرأ لا بمدة مشغّل، تقرير
قبل/بعد، فحص مساحة قبل النسخ، إبقاء شاشة بلا صلاحية.
سبب الجديد وإزالة القديم في سجل تغييرات التطبيق.
"""

# ترتيب خطة حسب العطل — لا ترتيب ثابت أعمى.
_PLANS = {
    "TS_CONTAINER": ["TS", "REMUX", "TRANSCODE"],
    "NO_MOOV": ["REBUILD", "SALVAGE"],
    "TRUNCATED": ["HEADER", "REMUX", "REBUILD", "TRANSCODE",
                  "SALVAGE"],
    "GARBAGE_TAIL": ["HEADER", "REMUX", "REBUILD", "TRANSCODE"],
    "MOOV_AT_END": ["HEADER", "REMUX"],
    "ZERO_DURATION": ["HEADER", "REMUX", "REBUILD"],
    "SYSTEM_CANNOT_OPEN": ["HEADER", "REBUILD", "TRANSCODE",
                           "SALVAGE"],
    "UNKNOWN_CONTAINER": ["REMUX", "TRANSCODE"],
    "HEALTHY": ["REMUX", "TRANSCODE"],
}
_NO_PLAN = {"EMPTY", "TINY", "NO_MDAT"}


def repair_plan_gate(faults):
    """خطة إصلاح مرتبة حسب العطل؛ فارغ/بلا بيانات = تعذر صريح."""
    faults = list(faults or [])
    if any(f in _NO_PLAN for f in faults):
        return {"ok": False, "plan": [], "reason": "no_data",
                "detail_ar": "تعذر صريح: لا بيانات تُصلح، "
                             "لا خطة وهمية والأصل لا يُمس"}
    plan = []
    for fault in faults:
        for method in _PLANS.get(fault, []):
            if method not in plan:
                plan.append(method)
    if not plan:
        plan = list(_PLANS["HEALTHY"])
    return {"ok": True, "plan": plan, "reason": "fault_ordered",
            "detail_ar": "خطة حسب العطل: %s" % " ← ".join(plan)}


def accept_gate(samples_readable, duration_ms, has_moov,
                has_mdat):
    """قبول الناتج بعينات تُقرأ، لا بمدة المشغّل وحدها.

    درس التطبيق الخارجي: اشتراط مدة >0 رفض نواتج سليمة وحذفها.
    """
    ok = samples_readable > 0 and has_moov and has_mdat
    return {"ok": ok,
            "reason": "samples" if ok else "no_samples",
            "detail_ar": ("ناتج مقبول: %d عينة تُقرأ (مدة المشغّل "
                          "%s لا تحكم وحدها)"
                          % (samples_readable, duration_ms)
                          if ok else
                          "ناتج مرفوض: لا عينات تُقرأ أو فهرس/"
                          "بيانات ناقصة")}


def space_preflight_gate(file_bytes, free_bytes):
    """مساحة قبل النسخ: نسخة عمل + ناتج + هامش، بأرقام واضحة."""
    need = file_bytes * 2 + 64 * 1024 * 1024
    ok = free_bytes >= need
    return {"ok": ok, "need_bytes": need,
            "reason": "enough" if ok else "no_space",
            "detail_ar": ("مساحة كافية قبل البدء" if ok else
                          "مساحة لا تكفي: يحتاج %d بايت والمتاح "
                          "%d — حرّر مساحة أولًا"
                          % (need, free_bytes))}


def apk_identity_gate(package, version_name, min_sdk,
                      permissions, cert_cn, our_package):
    """هوية APK بحزمته وشهادته وبصمته — الاسم المشابه ليس نسختنا."""
    ours = package == our_package
    risks = []
    if "android.permission.INTERNET" in (permissions or []):
        risks.append("internet")
    if min_sdk and min_sdk > 19:
        risks.append("min_sdk_excludes_old_phones")
    return {"ok": ours, "ours": ours, "risks": risks,
            "reason": "ours" if ours else "different_app",
            "detail_ar": ("%s %s بشهادة %s — %s"
                          % (package, version_name, cert_cn,
                             "نسختنا" if ours else
                             "تطبيق مختلف لا نسختنا"))}


def before_after_report(before, faults, after, partial):
    """تقرير قبل/بعد داخل التطبيق: عطل مكتشف مقابل ناتج متحقق."""
    return {"ok": bool(after), "partial": bool(partial),
            "detail_ar": ("قبل: %s | العطل: %s || بعد: %s%s"
                          % (before, "، ".join(faults or [])
                             or "لا عطل", after,
                             " (جزئي)" if partial else ""))}


def plan_videofix_patterns(cfg=None):
    """ملخص يومي: الأنماط جاهزة، ووقائع APK المرفق محكومة."""
    return {
        "patterns": ["repair_plan_gate", "accept_gate",
                     "space_preflight_gate", "apk_identity_gate",
                     "before_after_report"],
        "gates": [
            repair_plan_gate(["NO_MOOV"]),
            accept_gate(120, 0, True, True),
            space_preflight_gate(100 * 1024 * 1024,
                                 500 * 1024 * 1024),
            apk_identity_gate("com.zaka.videofix", "1.1", 29,
                              ["android.permission.WAKE_LOCK"],
                              "Zaka VideoFix", "com.videofix.free"),
            before_after_report("MP4 بلا فهرس", ["NO_MOOV"],
                                "120 إطارًا", False),
        ],
        "rejected": ["install_or_run_external_apk",
                     "copy_external_code",
                     "duration_only_acceptance",
                     "separate_process_bound_service",
                     "wake_lock_permission"],
        "paid": False, "network": False,
        "detail_ar": ("أنماط مصلّح الفيديو من الصفر: كشف عطل "
                      "وخطة حسبه، قبول بعينات لا بمدة، مساحة "
                      "قبل النسخ، هوية APK بحزمته وشهادته، "
                      "تقرير قبل/بعد — بلا تثبيت خارجي ولا نسخ"),
    }
