# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""أنماط بوابة نماذج واحدة بمفتاح واحد — من الصفر.

منشور فيسبوك 24 ديسمبر 2026: صانع ربط مساعده ببوابة
Arena API فصار يستدعي 42 نموذجًا (Claude/GPT/Gemini/
Qwen/DeepSeek/Kimi/Meta) من محادثة واحدة، بمفتاح في
خزنة آمنة لا يظهر في المحادثة، وراوتر ``arena-auto``
يختار النموذج عنك، وكل استدعاء بتكلفته بالضبط ويُخصم
من الرصيد فلا يُستدعى نموذج إلا بطلبه، ونص/برمجة فقط
لا فيديو. ادعى 75$ توكن مجانًا.

التحقق 24 ديسمبر 2026 من مساعدة Arena الرسمية: بوابة
واحدة بمفتاح وفاتورة واحدة، نموذج مباشر أو راوتر يختار
لكل طلب، تسعير المختبر بلا هامش للنماذج المباشرة
وللراوتر أسعاره، القائمة الحية من ``/v1/models``،
والكريدت المقيد بالراوتر لا يدفع للنماذج المباشرة،
والطلب الفاشل قبل الإنتاج لا يُحاسب. موقع المنتج
الرسمي: 40+ نموذجًا ومضاعفة كريدت الشراء حتى 250$.
مبلغ 75$ المجاني لم يظهر في مصدر رسمي: مصادر مستقلة
تذكر 50$ رصيد بداية غير مضمون (تقارير 0–50) و25$
للحسابات المبكرة بصلاحية 30 يومًا — فالـ75 قد تكون
مجموعهما عند صاحب المنشور، غير مضمونة لغيره.

عندنا أصلًا موصّل OpenRouter وGemini، فالمضاف ليس
حسابًا جديدًا بل بوابات الانضباط: جرد متحقق لا عدد
معلن، نطاق كريدت (راوتر/كل النماذج) قبل أي استدعاء،
لا استدعاء إلا بطلب صريح وسقف تكلفة، تقرير تكلفة
بالنموذج الفعلي لا المطلوب، مقارنة نموذجين/ثلاثة
بمعايير معلنة وسقف إجمالي، ونظافة مفتاح (خزنة فقط،
مضيف واحد، بلا إعادة توجيه). لا شبكة ولا حساب هنا:
حساب محلي فقط، وفشله لا يعطّل النشر، وصوت عمر
الأصلي لا يمسه أي نموذج نصي.
"""
import math

CHECKED = "2026-12-24"

REJECTED = (
    "register_or_login_on_behalf",
    "paid_amount_without_explicit_approval",
    "referral_or_invite_code_harvesting",
    "region_or_vpn_bypass",
    "cookie_or_session_bridge",
    "key_in_chat_env_log_or_repo",
    "auto_call_without_explicit_request",
    "gateway_for_video_or_voice_replacement",
    "copy_post_or_project_code_or_text",
)

# مهام نصية تصلح لبوابة نماذج؛ الفيديو والصوت خارجها.
_TEXT_TASKS = ("script_review", "hook_review", "caption",
               "novel_review", "code_review", "research_summary",
               "translation_review", "compare_models")
_FORBIDDEN_TASKS = ("video_generation", "voice_generation",
                    "voice_clone", "tts_narration")


def reject_banned(method):
    """رفض صريح للطرق المحظورة؛ غيرها مسموح مبدئيًا."""
    m = str(method or "").strip().lower()
    if m in REJECTED:
        return {"allowed": False, "method": m,
                "reason_ar": "طريقة محظورة في هذه الجولة"}
    return {"allowed": True, "method": m, "reason_ar": ""}


def _finite(value):
    return (type(value) in (int, float)
            and math.isfinite(value))


def gateway_inventory(claimed_count, verified_ids,
                      router_ids=()):
    """عدد النماذج المعلن مقابل الجرد المتحقق فعليًا.

    الراوتر ليس نموذجًا مباشرًا: يُعدّ منفصلًا ولا يضخّم
    العدد. بلا قائمة متحقق منها (من ``/v1/models`` بمفتاح
    المستخدم نفسه) الحكم «لم أتحقق» فشلًا مغلقًا، وعدد
    معلن أكبر من الجرد انجراف لا يُنشر كما هو.
    """
    ids = [str(x).strip() for x in (verified_ids or [])
           if str(x).strip()]
    routers = {str(x).strip() for x in (router_ids or [])
               if str(x).strip()}
    unique = sorted(set(ids))
    direct = [x for x in unique if x not in routers]
    router_found = [x for x in unique if x in routers]
    claimed = claimed_count if _finite(claimed_count) else None
    if not unique:
        verdict = "unverified_no_inventory"
    elif claimed is None:
        verdict = "inventory_only_no_claim"
    elif claimed > len(unique):
        verdict = "claimed_exceeds_verified"
    elif claimed < len(unique):
        verdict = "claimed_below_verified"
    else:
        verdict = "matches_verified"
    return {"verdict": verdict,
            "ok": verdict in ("matches_verified",
                              "inventory_only_no_claim"),
            "claimed": claimed,
            "verified_total": len(unique),
            "direct_models": len(direct),
            "routers": router_found,
            "duplicates_removed": len(ids) - len(unique)}


def credit_scope_gate(credit_scope, target, expired=False):
    """نطاق الكريدت قبل الاستدعاء: المقيد بالراوتر لا
    يدفع لنموذج مباشر (قاعدة رسمية)، والمنتهي لا يدفع
    لشيء. النطاقات: ``all_models``/``paid`` لأي هدف،
    ``router_only`` للراوتر وحده."""
    scope = str(credit_scope or "").strip().lower()
    tgt = str(target or "").strip().lower()
    if expired:
        verdict, ok = "credit_expired", False
    elif scope in ("all_models", "paid"):
        verdict, ok = "scope_covers_target", True
    elif scope == "router_only" and tgt == "router":
        verdict, ok = "scope_covers_target", True
    elif scope == "router_only" and tgt == "direct":
        verdict, ok = "router_credit_cannot_pay_direct", False
    else:
        verdict, ok = "unknown_scope_or_target", False
    return {"verdict": verdict, "ok": ok,
            "credit_scope": scope, "target": tgt}


def free_credit_claim_audit(claimed_usd, components_usd,
                            limits_disclosed):
    """ادعاء كريدت مجاني مقابل مكوناته الموثقة.

    مبلغ يساوي مجموع مكونات موثقة (مثل 50 بداية + 25
    مبكر) مفهوم لكنه غير مضمون لغير صاحبه؛ مبلغ بلا
    مكونات أو أكبر منها ادعاء غير متحقق. وحتى الموثق
    بلا إفصاح عن حدوده (دعوة/انتظار/انتهاء/نطاق) في
    النص نفسه مضلّل إن قُدّم كعرض عام.
    """
    comps = [float(x) for x in (components_usd or [])
             if _finite(x) and x > 0]
    claimed = float(claimed_usd) if _finite(claimed_usd) else None
    total = round(sum(comps), 6)
    if claimed is None or claimed <= 0:
        verdict = "no_claim"
    elif not comps:
        verdict = "unverified_no_components"
    elif abs(claimed - total) <= 0.005:
        verdict = ("documented_components_disclosed"
                   if limits_disclosed
                   else "documented_but_limits_hidden")
    elif claimed > total:
        verdict = "claimed_exceeds_documented"
    else:
        verdict = "claimed_below_documented"
    return {"verdict": verdict,
            "ok": verdict in ("no_claim",
                              "documented_components_disclosed",
                              "claimed_below_documented"),
            "claimed_usd": claimed,
            "documented_total_usd": total,
            "guaranteed_for_others": False}


def explicit_call_gate(request):
    """لا استدعاء نموذج إلا بطلب صريح وسقف تكلفة ونطاق
    كريدت يغطي الهدف ومفتاح من الخزنة ومهمة نصية.

    ``request`` مفاتيحه: explicit_user_request, task,
    model (أو ``router``), target (direct/router),
    cost_ceiling_usd, credit_scope, key_source.
    """
    r = dict(request or {})
    reasons = []
    if r.get("explicit_user_request") is not True:
        reasons.append("no_explicit_user_request")
    task = str(r.get("task") or "").strip().lower()
    if task in _FORBIDDEN_TASKS:
        reasons.append("gateway_not_for_video_or_voice")
    elif task not in _TEXT_TASKS:
        reasons.append("unknown_or_non_text_task")
    if not str(r.get("model") or "").strip():
        reasons.append("model_or_router_not_named")
    ceiling = r.get("cost_ceiling_usd")
    if not _finite(ceiling) or ceiling <= 0:
        reasons.append("no_positive_cost_ceiling")
    scope = credit_scope_gate(r.get("credit_scope"),
                              r.get("target"),
                              expired=bool(r.get("credit_expired")))
    if not scope["ok"]:
        reasons.append(scope["verdict"])
    if str(r.get("key_source") or "").strip() != "secure_vault":
        reasons.append("key_not_from_secure_vault")
    return {"allowed": not reasons, "reasons": reasons,
            "task": task,
            "cost_ceiling_usd": (float(ceiling)
                                 if _finite(ceiling) else None)}


def cost_report_gate(report, cost_ceiling_usd=None):
    """تقرير ما بعد الاستدعاء: النموذج الفعلي الذي أجاب
    (الراوتر قد يختار غير المطلوب)، توكنز الدخل والخرج،
    والتكلفة بالضبط. نقص أي منها = تقرير ناقص فشلًا
    مغلقًا، وتجاوز السقف يُعلن لا يُخفى."""
    r = dict(report or {})
    missing = []
    if not str(r.get("actual_model") or "").strip():
        missing.append("actual_model")
    for field in ("input_tokens", "output_tokens"):
        v = r.get(field)
        if not _finite(v) or v < 0:
            missing.append(field)
    cost = r.get("cost_usd")
    if not _finite(cost) or cost < 0:
        missing.append("cost_usd")
    over = bool(_finite(cost) and _finite(cost_ceiling_usd)
                and cost > cost_ceiling_usd)
    if missing:
        verdict = "incomplete_cost_report"
    elif over:
        verdict = "complete_but_over_ceiling"
    else:
        verdict = "complete_within_ceiling"
    return {"verdict": verdict, "ok": not missing and not over,
            "missing": missing,
            "actual_model": str(r.get("actual_model") or ""),
            "cost_usd": float(cost) if _finite(cost) else None,
            "over_ceiling": over}


def compare_plan(models, criteria, ceiling_per_model_usd,
                 explicit_user_request):
    """مقارنة نموذجين/ثلاثة على نفس المهمة: معايير حكم
    معلنة قبل الاستدعاء (اثنان فأكثر)، سقف لكل نموذج
    وسقف إجمالي محسوب، وطلب صريح — خطة فقط لا تنفيذ."""
    names = [str(x).strip() for x in (models or [])
             if str(x).strip()]
    crit = [str(x).strip() for x in (criteria or [])
            if str(x).strip()]
    reasons = []
    if explicit_user_request is not True:
        reasons.append("no_explicit_user_request")
    if not 2 <= len(set(names)) <= 3:
        reasons.append("need_2_or_3_distinct_models")
    if len(crit) < 2:
        reasons.append("need_at_least_2_criteria")
    ceiling = ceiling_per_model_usd
    if not _finite(ceiling) or ceiling <= 0:
        reasons.append("no_positive_cost_ceiling")
    total = (round(float(ceiling) * len(set(names)), 6)
             if _finite(ceiling) and ceiling > 0 else None)
    return {"allowed": not reasons, "reasons": reasons,
            "models": sorted(set(names)), "criteria": crit,
            "total_ceiling_usd": total,
            "executes": False}


def key_hygiene_gate(config):
    """نظافة مفتاح البوابة: خزنة آمنة فقط، مضيف HTTPS
    واحد مسجل، إعادة التوجيه معطلة على الطلبات
    المصادقة، والمفتاح لا في محادثة ولا بيئة ولا سجل
    ولا مستودع."""
    c = dict(config or {})
    reasons = []
    if str(c.get("key_source") or "").strip() != "secure_vault":
        reasons.append("key_not_from_secure_vault")
    hosts = [str(x).strip() for x in (c.get("hosts") or [])
             if str(x).strip()]
    if len(hosts) != 1 or not hosts[0].startswith("https://"):
        reasons.append("need_exactly_one_https_host")
    if c.get("allow_redirects") is not False:
        reasons.append("redirects_must_be_disabled")
    for flag in ("key_in_chat", "key_in_env", "key_in_log",
                 "key_in_repo"):
        if c.get(flag):
            reasons.append(flag)
    return {"ok": not reasons, "reasons": reasons,
            "hosts": hosts}


def plan_model_gateway_patterns(cfg=None):
    """خطة الجولة: المسموح والمرفوض والبوابات الموصولة.

    لا حساب Arena عندنا ولا يُنشأ باسمه؛ خطوته إن أراد:
    التسجيل بنفسه وإدخال المفتاح في الخزنة الآمنة
    والتحقق من رصيد البداية في لوحته قبل أي اعتماد،
    وأي مبلغ مدفوع بموافقته الصريحة على الخدمة والمبلغ.
    الافتراضي باقٍ: Gemini/OpenRouter المجانيان عندنا.
    """
    return {"paid": False, "network": False,
            "checked": CHECKED,
            "detail_ar": ("بوابة نماذج بمفتاح واحد: جرد "
                          "متحقق ونطاق كريدت ولا استدعاء "
                          "إلا بطلب صريح وسقف وتقرير "
                          "تكلفة بالنموذج الفعلي؛ لا حساب "
                          "ولا مبلغ بلا كلمته"),
            "rejected": list(REJECTED),
            "gates": ["gateway_inventory",
                      "credit_scope_gate",
                      "free_credit_claim_audit",
                      "explicit_call_gate",
                      "cost_report_gate",
                      "compare_plan",
                      "key_hygiene_gate"],
            "voice_rule_ar": "صوت عمر محسن الأصلي فقط، "
                             "لا بديل ولا استنساخ"}
