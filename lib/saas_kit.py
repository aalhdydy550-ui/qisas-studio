#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""عدّة SaaS من الصفر — أنماط ريل «Age of Automation».

المصدر (2026-12-17): ريل فيسبوك عن بناء SaaS مجانًا
بـClaude/vibe coding، وتعليقاته طلبات «link». لا رابط
ولا أداة محددة في الكابشن، فالمفيد نمط عام: منتج
صغير يُبنى بمساعد برمجة، طبقة مجانية، تحقق قبل بناء،
وإطلاق بقياس — بلا نسخ وبلا وعود دخل.
"""
from __future__ import annotations


def mvp_plan(problem: str, audience: str) -> dict:
    """خطة MVP: مشكلة واحدة وجمهور واحد وميزة جوهرية."""
    if not problem.strip() or not audience.strip():
        raise ValueError("المشكلة والجمهور مطلوبان")
    return {
        "problem": problem.strip(),
        "audience": audience.strip(),
        "core_feature": "نتيجة واحدة قابلة للقياس في جلسة واحدة",
        "stages": ["تحقق بلا بناء", "نموذج أولي", "مستخدمون أوائل",
                   "قياس احتفاظ", "تسعير بعد قيمة مثبتة"],
        "kill_rule": "لا مستخدم عائد خلال 14 يومًا = إيقاف أو تغيير زاوية",
    }


def free_stack() -> dict:
    """طبقة مجانية واقعية بحدود صريحة لا «مجاني للأبد»."""
    return {
        "coding_assistant": "مساعد برمجة بحدود خطة مجانية موثقة",
        "hosting": "استضافة ثابتة/حاويات بطبقة مجانية",
        "database": "قاعدة مُدارة بحد صفوف/اتصالات معلن",
        "auth": "دخول بريد/رابط سحري بلا كلمات سر مخزنة",
        "warning": "الطبقة المجانية تنتهي أو تُقيَّد؛ راقب الحصص قبل الإطلاق",
    }


def validation_gate(interested: int, returned: int) -> dict:
    """بوابة تحقق: اهتمام بلا عودة لا يبرر بناءً كاملًا."""
    if interested < 0 or returned < 0 or returned > interested:
        raise ValueError("أعداد غير صالحة")
    rate = (returned / interested) if interested else 0.0
    return {
        "interested": interested,
        "returned": returned,
        "return_rate": round(rate, 3),
        "build": interested >= 20 and rate >= 0.2,
        "rule": "20 مهتمًا و20% عودة على الأقل قبل بناء كامل",
    }


def launch_checklist() -> list[str]:
    """إطلاق صادق: قيمة ظاهرة قبل طلب أي تفاعل."""
    return [
        "رابط مباشر في المنشور نفسه لا «اكتب link»",
        "عرض نتيجة حقيقية لا وعد دخل",
        "سعر وحدود الطبقة المجانية معلنة",
        "قياس تسجيل وعودة 7/14 يومًا",
        "قناة دعم وسياسة خصوصية منشورة",
    ]


def pricing_hypothesis(cost_per_user: float, margin: float = 0.5) -> dict:
    """فرضية سعر من تكلفة فعلية، لا رقم تسويقي."""
    if cost_per_user < 0 or not 0 <= margin < 1:
        raise ValueError("تكلفة/هامش غير صالح")
    price = cost_per_user / (1 - margin) if cost_per_user else 0.0
    return {"cost_per_user": cost_per_user, "margin": margin,
            "price": round(price, 2),
            "note": "فرضية تُختبر بدفع فعلي لا باستطلاع"}


import json as _json


def dispatch(args):
    action = args.action
    if action == "plan":
        return mvp_plan(args.problem, args.audience)
    if action == "stack":
        return free_stack()
    if action == "validate":
        return validation_gate(args.interested, args.returned)
    if action == "launch":
        return {"checklist": launch_checklist()}
    if action == "pricing":
        return pricing_hypothesis(args.cost, args.margin)
    raise ValueError("إجراء غير معروف: %s" % action)


def _human(result):
    if "stages" in result:
        return ("خطة MVP لـ«%s»: %s — %s"
                % (result["problem"], " ← ".join(result["stages"]),
                   result["kill_rule"]))
    if "warning" in result:
        return result["warning"]
    if "build" in result:
        return ("بوابة التحقق: %s (%d مهتمًا، عودة %.0f%%) — %s"
                % ("ابنِ" if result["build"] else "لا تبنِ بعد",
                   result["interested"], result["return_rate"] * 100,
                   result["rule"]))
    if "checklist" in result:
        return "قائمة إطلاق صادق: " + "؛ ".join(result["checklist"])
    if "price" in result:
        return ("فرضية سعر %.2f (تكلفة %.2f/مستخدم) — %s"
                % (result["price"], result["cost_per_user"],
                   result["note"]))
    return _json.dumps(result, ensure_ascii=False, allow_nan=False)


def register(subparsers):
    p = subparsers.add_parser(
        "saas-kit",
        help="عدّة SaaS أصلية (أنماط ريل بناء SaaS مجانًا من "
             "الصفر بلا وعود دخل ولا «اكتب link»): plan خطة "
             "MVP بمشكلة وجمهور وقاعدة إيقاف، stack طبقة "
             "مجانية بحدود صريحة، validate بوابة تحقق "
             "بالاهتمام والعودة قبل البناء، launch قائمة "
             "إطلاق صادق، pricing فرضية سعر من تكلفة فعلية")
    p.add_argument("action", choices=["plan", "stack", "validate",
                                      "launch", "pricing"])
    p.add_argument("--problem", default="", help="المشكلة (plan)")
    p.add_argument("--audience", default="", help="الجمهور (plan)")
    p.add_argument("--interested", type=int, default=0,
                   help="عدد المهتمين (validate)")
    p.add_argument("--returned", type=int, default=0,
                   help="عدد العائدين (validate)")
    p.add_argument("--cost", type=float, default=0.0,
                   help="تكلفة المستخدم (pricing)")
    p.add_argument("--margin", type=float, default=0.5,
                   help="الهامش 0 إلى أقل من 1 (pricing)")
    return p


__all__ = ["mvp_plan", "free_stack", "validation_gate",
           "launch_checklist", "pricing_hypothesis", "dispatch",
           "register"]
