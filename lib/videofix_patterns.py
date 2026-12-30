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

تحسين 29 ديسمبر 2026 مساءً — منشور «كل يوم معلومه جديده»
28 ديسمبر 18:07: رفع فيديو 480p مبكسل إلى 1080p/4K بمهارة
Muse على كارت T4 مجاني في Google Colab وموديل Real-ESRGAN،
باختبار 10 ثوانٍ قبل/بعد وحفظ صوت وفريمات وأبعاد وتوقف عند
نفاد الحصة المجانية. سبب الجديد: رفع الجودة إصلاحٌ بصري فمكانه
هذه الوحدة لا وحدة مكررة، ولا قديم أُزيل لأن بوابات بند 100
حاكمة؛ أُضيفت بوابات رفع جودة فقط. روابط/برومبت أول تعليق لم
تُقرأ رسميًا فهوية المستودعات ونجومها وحصة Colab «لم أتحقق»،
وتعليقاته 15 أغلبها أكواد دعوة وإحالة مرفوضة حصادًا، والمفيد
منها: تشوّه وجوه/نصوص وحركة سريعة يُكشف بالمعاينة أولًا.

إصلاح بوابات 29 ديسمبر 2026 مساءً — سبب الجديد: تدقيق
أثبت أن هوية APK كانت بالحزمة وحدها فشهادة شريرة تمر،
وأن NaN/سالبًا يمر في الحصة والمعاينة، وأن نمط عطل
مجهولًا أو نصًا يُعامل HEALTHY؛ أُزيل منطق القبول
الافتراضي القديم وحلّ محله فحص صريح: شهادة متوقعة
مطابقة، أعلام is True/is False، أرقام منتهية، غير
المصنّف مرفوض، تطبيع حالة، ونص ليس قائمة.
"""


import math


def _finite_number(value):
    return type(value) in (int, float) and math.isfinite(value)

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
    """خطة إصلاح مرتبة حسب العطل؛ فارغ/مجهول = تعذر صريح."""
    if not isinstance(faults, (list, tuple)) or not faults:
        return {"ok": False, "plan": [], "reason": "no_data",
                "detail_ar": "تعذر صريح: لا قائمة أعطال مصنّفة، "
                             "لا خطة وهمية والأصل لا يُمس"}
    norm = [f.strip().upper() if isinstance(f, str) else None
            for f in faults]
    unknown = [f for f in norm
               if f not in _PLANS and f not in _NO_PLAN]
    if unknown:
        return {"ok": False, "plan": [],
                "reason": "unknown_fault",
                "detail_ar": "نمط عطل غير مصنّف %s — لا يُعامل "
                             "HEALTHY ولا خطة بالتخمين"
                             % unknown}
    if any(f in _NO_PLAN for f in norm):
        return {"ok": False, "plan": [], "reason": "no_data",
                "detail_ar": "تعذر صريح: لا بيانات تُصلح، "
                             "لا خطة وهمية والأصل لا يُمس"}
    plan = []
    for fault in norm:
        for method in _PLANS[fault]:
            if method not in plan:
                plan.append(method)
    return {"ok": True, "plan": plan, "reason": "fault_ordered",
            "detail_ar": "خطة حسب العطل: %s" % " ← ".join(plan)}


def accept_gate(samples_readable, duration_ms, has_moov,
                has_mdat):
    """قبول الناتج بعينات تُقرأ، لا بمدة المشغّل وحدها.

    درس التطبيق الخارجي: اشتراط مدة >0 رفض نواتج سليمة وحذفها.
    """
    ok = (_finite_number(samples_readable)
          and samples_readable > 0
          and _finite_number(duration_ms) and duration_ms >= 0
          and has_moov is True and has_mdat is True)
    return {"ok": ok,
            "reason": "samples" if ok else "no_samples",
            "detail_ar": ("ناتج مقبول: %s عينة تُقرأ (مدة المشغّل "
                          "%s لا تحكم وحدها)"
                          % (samples_readable, duration_ms)
                          if ok else
                          "ناتج مرفوض: لا عينات تُقرأ أو فهرس/"
                          "بيانات ناقصة أو أرقام غير صالحة")}


def space_preflight_gate(file_bytes, free_bytes):
    """مساحة قبل النسخ: نسخة عمل + ناتج + هامش، بأرقام واضحة."""
    if not _finite_number(file_bytes) or file_bytes <= 0 \
            or not _finite_number(free_bytes) or free_bytes < 0:
        return {"ok": False, "need_bytes": None,
                "reason": "size_unverified",
                "detail_ar": "حجم/مساحة غير صالحين "
                             "(NaN/سالب مرفوض) — لا بدء"}
    need = file_bytes * 2 + 64 * 1024 * 1024
    ok = free_bytes >= need
    return {"ok": ok, "need_bytes": need,
            "reason": "enough" if ok else "no_space",
            "detail_ar": ("مساحة كافية قبل البدء" if ok else
                          "مساحة لا تكفي: يحتاج %d بايت والمتاح "
                          "%d — حرّر مساحة أولًا"
                          % (need, free_bytes))}


def apk_identity_gate(package, version_name, min_sdk,
                      permissions, cert_cn, our_package,
                      our_cert_cn=None):
    """هوية APK بحزمته وشهادته معًا — الحزمة وحدها لا تكفي.

    شهادة شريرة على حزمتنا ليست نسختنا، وبلا شهادة متوقعة
    مسماة لا يُدّعى «نسختنا» أصلًا (فشل مغلق).
    """
    risks = []
    perms_ok = isinstance(permissions, (list, tuple)) and all(
        isinstance(x, str) for x in permissions)
    if not perms_ok:
        risks.append("permissions_unverified")
    elif "android.permission.INTERNET" in permissions:
        risks.append("internet")
    if type(min_sdk) is not int or min_sdk < 1:
        risks.append("min_sdk_unverified")
    elif min_sdk > 19:
        risks.append("min_sdk_excludes_old_phones")
    pkg = package.strip() if isinstance(package, str) else ""
    ours_pkg = (our_package.strip()
                if isinstance(our_package, str) else "")
    cert = cert_cn.strip() if isinstance(cert_cn, str) else ""
    expected = (our_cert_cn.strip()
                if isinstance(our_cert_cn, str) else "")
    same_package = bool(pkg) and pkg == ours_pkg
    if not same_package:
        ours, reason = False, "different_app"
    elif not expected:
        ours, reason = False, "cert_unverified"
        risks.append("cert_unverified")
    elif cert != expected:
        ours, reason = False, "cert_mismatch"
        risks.append("cert_mismatch")
    else:
        ours, reason = True, "ours"
    if not isinstance(version_name, str) \
            or not version_name.strip():
        ours = False
        risks.append("version_unverified")
        if reason == "ours":
            reason = "version_unverified"
    return {"ok": ours, "ours": ours, "risks": risks,
            "reason": reason,
            "detail_ar": ("%s %s بشهادة %s — %s"
                          % (package, version_name, cert_cn,
                             "نسختنا حزمة وشهادة" if ours else
                             "ليست نسختنا المثبتة (حزمة/شهادة)"))}


def before_after_report(before, faults, after, partial):
    """تقرير قبل/بعد داخل التطبيق: عطل مكتشف مقابل ناتج متحقق."""
    if isinstance(faults, (list, tuple)):
        fault_text = "، ".join(
            str(f) for f in faults) or "لا عطل"
    elif isinstance(faults, str) and faults.strip():
        fault_text = faults.strip()
    else:
        fault_text = "لا عطل"
    is_partial = partial is True
    return {"ok": bool(after), "partial": is_partial,
            "detail_ar": ("قبل: %s | العطل: %s || بعد: %s%s"
                          % (before, fault_text, after,
                             " (جزئي)" if is_partial else ""))}

def upscale_claim_gate(links_official, licence_known,
                       quota_known):
    """ادعاء رفع جودة: روابط تعليق وترخيص وحصة بلا مصدر رسمي
    = «لم أتحقق» فلا تثبيت ولا وعد مجاني."""
    missing = []
    if links_official is not True:
        missing.append("links")
    if licence_known is not True:
        missing.append("licence")
    if quota_known is not True:
        missing.append("quota")
    ok = not missing
    return {"ok": ok, "missing": missing,
            "reason": "verified" if ok else "unverified",
            "detail_ar": ("روابط وترخيص وحصة موثقة رسميًا"
                          if ok else
                          "«لم أتحقق»: %s — لا تثبيت من رابط "
                          "تعليق ولا وعد بلا حدود"
                          % "، ".join(missing))}



def upscale_route_gate(src_h, dst_h, content_kind,
                       preserve_audio, preserve_fps,
                       preserve_aspect):
    """مسار رفع: معامل واقعي وموديل حسب النوع وحفظ صوت/فريم/
    أبعاد — رفع الدقة لا يخترع تفاصيل لم تكن في الأصل."""
    if not _finite_number(src_h) or not _finite_number(dst_h) \
            or src_h <= 0 or dst_h <= src_h:
        return {"ok": False, "scale": None,
                "reason": "no_upscale",
                "detail_ar": "لا رفع: الهدف لا يفوق المصدر "
                             "(NaN/سالب مرفوض)"}
    scale = round(dst_h / src_h, 2)
    if not (preserve_audio is True and preserve_fps is True
            and preserve_aspect is True):
        return {"ok": False, "scale": scale,
                "reason": "preserve_missing",
                "detail_ar": "حفظ الصوت الأصلي والفريمات ونسبة "
                             "الأبعاد شرط قبل أي رفع"}
    kind = (content_kind.strip().lower()
            if isinstance(content_kind, str) else None)
    model = {"anime": "anime", "real": "real"}.get(kind)
    if model is None:
        return {"ok": False, "scale": scale,
                "reason": "kind_unknown",
                "detail_ar": "نوع المحتوى مجهول: واقعي أم أنمي "
                             "يُسمّى قبل اختيار الموديل"}
    warn = scale > 2.5
    return {"ok": True, "scale": scale, "model": model,
            "warn": warn,
            "reason": "route_ok",
            "detail_ar": ("رفع ×%s بموديل %s مع حفظ صوت/فريم/"
                          "أبعاد%s" % (scale, model,
                                       " — معامل كبير فالتفاصيل "
                                       "المخترعة قد تشوّه وجوهًا/"
                                       "نصوصًا" if warn else ""))}


def upscale_preview_gate(preview_seconds, faces_ok, text_ok,
                         fast_motion_ok, approved):
    """معاينة قبل/بعد قصيرة قبل الكامل: وجوه ونصوص وحركة
    سريعة سليمة وموافقة صريحة، وإلا لا يُهدر رصيد/وقت."""
    checks = {"faces": faces_ok, "text": text_ok,
              "fast_motion": fast_motion_ok}
    failed = [k for k, v in checks.items() if v is not True]
    if not _finite_number(preview_seconds) \
            or preview_seconds <= 0 or preview_seconds > 15:
        return {"ok": False, "failed": failed,
                "reason": "preview_length",
                "detail_ar": "معاينة قصيرة موجبة ≤15 ثانية قبل "
                             "معالجة الفيديو كاملًا "
                             "(سالب/NaN مرفوض)"}
    if failed:
        return {"ok": False, "failed": failed,
                "reason": "preview_distortion",
                "detail_ar": "تشوّه في المعاينة: %s — غيّر "
                             "الموديل/المعامل أو ابقَ على الأصل"
                             % "، ".join(failed)}
    if approved is not True:
        return {"ok": False, "failed": [],
                "reason": "not_approved",
                "detail_ar": "معاينة سليمة بانتظار موافقة قبل "
                             "الكامل"}
    return {"ok": True, "failed": [], "reason": "preview_ok",
            "detail_ar": "معاينة %s ثانية سليمة ومعتمدة، "
                         "يكمل الكامل" % preview_seconds}


def upscale_quota_gate(free_quota_left_min, est_minutes,
                       slot_window_min, paid_approved):
    """حصة GPU مجانية: تقدير قبل البدء وتوقف قبل المدفوع
    ونقطة حفظ، والفشل رجوع للأصل لا فوات موعد."""
    if not _finite_number(est_minutes) or est_minutes <= 0 \
            or not _finite_number(slot_window_min) \
            or slot_window_min <= 0 \
            or (free_quota_left_min is not None
                and (not _finite_number(free_quota_left_min)
                     or free_quota_left_min < 0)):
        return {"ok": False, "reason": "no_estimate",
                "detail_ar": "تقدير دقائق ونافذة موعد وحصة "
                             "منتهية غير سالبة قبل البدء، "
                             "بلا تخمين (NaN/سالب مرفوض)"}
    if est_minutes > slot_window_min:
        return {"ok": False, "reason": "over_window",
                "detail_ar": "التقدير %s دقيقة فوق نافذة %s: "
                             "خفّض الهدف أو انشر الأصل"
                             % (est_minutes, slot_window_min)}
    if (free_quota_left_min is None
            or est_minutes > free_quota_left_min):
        if paid_approved is not True:
            return {"ok": False, "reason": "quota_short",
                    "detail_ar": "الحصة المجانية لا تكفي أو "
                                 "مجهولة: توقف قبل أي مدفوع "
                                 "بلا موافقة مبلغ، ونقطة حفظ "
                                 "للاستئناف"}
    return {"ok": True, "reason": "quota_ok",
            "detail_ar": "تقدير داخل الحصة والنافذة، وتوقف "
                         "تلقائي قبل المدفوع"}


def upscale_egress_gate(own_video, sensitive, account_by_user):
    """رفع فيديو لسحابة خروج بيانات: فيديونا فقط، غير حساس،
    والحساب/الدخول بيد المستخدم لا كوكيز ولا باسمه."""
    if type(sensitive) is not bool or type(own_video) is not bool \
            or type(account_by_user) is not bool:
        return {"ok": False, "reason": "flags_unverified",
                "detail_ar": "أعلام خروج بيانات غير صريحة "
                             "(نص «false» ليس False) فشل مغلق"}
    if sensitive is True:
        return {"ok": False, "reason": "sensitive",
                "detail_ar": "فيديو حساس لا يُرفع لسحابة طرف "
                             "ثالث"}
    if own_video is not True:
        return {"ok": False, "reason": "not_ours",
                "detail_ar": "حقوق الفيديو غير مثبتة لنا: "
                             "لا رفع ولا إعادة نشر"}
    if account_by_user is not True:
        return {"ok": False, "reason": "account_step",
                "detail_ar": "حساب Colab ودخوله خطوة المستخدم "
                             "بنفسه، لا تسجيل باسمه ولا كوكيز"}
    return {"ok": True, "reason": "egress_ok",
            "detail_ar": "فيديونا غير الحساس بحساب المستخدم "
                         "نفسه، وخروج البيانات معلن"}

def upscale_accept_gate(samples_readable, dst_h, target_h,
                        fps_match, audio_match):
    """قبول ناتج الرفع: عينات تُقرأ وأبعاد هدف وفريم وصوت
    مطابقان، لا اسم ملف 4K وحده."""
    ok = (_finite_number(samples_readable)
          and samples_readable > 0
          and _finite_number(dst_h) and dst_h > 0
          and _finite_number(target_h) and dst_h == target_h
          and fps_match is True and audio_match is True)
    return {"ok": ok, "reason": "accept" if ok else "reject",
            "detail_ar": ("ناتج مقبول بأبعاده وفريمه وصوته"
                          if ok else
                          "ناتج مرفوض: عينات/أبعاد/فريم/صوت "
                          "لا تطابق الهدف، والأصل باقٍ")}


def plan_videofix_patterns(cfg=None):
    """ملخص يومي: الأنماط جاهزة، ووقائع APK المرفق محكومة."""
    return {
        "patterns": ["repair_plan_gate", "accept_gate",
                     "space_preflight_gate", "apk_identity_gate",
                     "before_after_report", "upscale_claim_gate",
                     "upscale_route_gate", "upscale_preview_gate",
                     "upscale_quota_gate", "upscale_egress_gate",
                     "upscale_accept_gate"],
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
            upscale_claim_gate(False, False, False),
            upscale_route_gate(480, 1080, "real", True, True,
                               True),
            upscale_preview_gate(10, True, True, True, True),
            upscale_quota_gate(60, 20, 120, False),
            upscale_egress_gate(True, False, True),
            upscale_accept_gate(300, 1080, 1080, True, True),
        ],
        "rejected": ["install_or_run_external_apk",
                     "copy_external_code",
                     "duration_only_acceptance",
                     "separate_process_bound_service",
                     "wake_lock_permission",
                     "install_from_comment_links",
                     "invite_code_harvesting",
                     "paid_gpu_without_amount_approval",
                     "upload_sensitive_or_others_video",
                     "account_or_cookies_in_his_name"],
        "paid": False, "network": False,
        "detail_ar": ("أنماط مصلّح الفيديو من الصفر: كشف عطل "
                      "وخطة حسبه، قبول بعينات لا بمدة، مساحة "
                      "قبل النسخ، هوية APK بحزمته وشهادته، "
                      "تقرير قبل/بعد، ورفع جودة بمعاينة 10 "
                      "ثوانٍ وحفظ صوت/فريم/أبعاد وحصة مجانية "
                      "بتوقف قبل المدفوع — بلا تثبيت خارجي "
                      "ولا نسخ ولا حساب باسمه"),
    }
