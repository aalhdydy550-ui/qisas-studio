#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""أنماط تنسيق وكلاء ADK — 2026-12-25، من الصفر.

منشور 24 ديسمبر 2026 عن Google Agent Development
Kit (ADK) لTypeScript: لبنات بناء وكلاء وربطهم
بأدوات خارجية وتنسيق أكثر من وكيل، ودعم لغات
متعددة وتكاملات بحث Google وMCP. التعليقات 5
قُرئت 4: رابط المستودع، ونصيحتان عمليتان (ابدأ
بوكيل واحد ومهمة قابلة للقياس ثم أضف، واختبر
السلوك قبل الربط ببيانات حقيقية)، واسم.

التحقق من المستودع الرسمي google/adk-js في
25 ديسمبر 2026: حقيقي Apache-2.0، إصدار 2.7.0،
Node.js ‏20.19+، أدوات مدمجة (بحث Google وخرائط
وVertex AI Search وسياق URL) وMCP وأدوات دالة
بمخططات Zod، وتنسيق متسلسل/متوازٍ/حلقي/موجّه
وتفويض بعيد A2A، وتقييم مسارات. لكن التشغيل
يحتاج مفتاح Gemini أو مشروع Vertex — «مفتوح
المصدر» لا يعني نموذجًا مجانيًا، وأداة تنفيذ كود
ووصول شبكة/شل في حزمة الوكيل سطح خطر لا يُفتح
بلا بوابة. أداء عربي مقارنة بأطر أخرى «لم أتحقق».

الحد الفاصل عندنا: لا تثبيت ADK (الاستوديو بايثون
وعندنا وكلاء فرعيون يعملون)، لا مفتاح جديد ولا
حساب باسمه، لا تفويض A2A لوكيل بعيد مجهول، لا
أداة تنفيذ كود/شل مفتوحة لوكيل، ولا نسخ كود.
المفيد المشروع: انضباط تنسيق وكلائنا أنفسهم —
وكيل واحد بمهمة قابلة للقياس أولًا، أدوار متخصصة
مسمّاة، اختيار نمط تنسيق بمعيار، مخطط أداة صارم
قبل الربط، تقييم مسار قبل بيانات حقيقية، تمرير
حالة بمفتاح مخرج واحد، وموافقة بشرية قبل فعل
محفوظ.
"""

RESERVED_ACTIONS = frozenset({
    "publish", "send", "pay", "delete", "approve",
    "login", "register",
})
PATTERNS = frozenset({
    "single", "sequential", "parallel", "loop", "routed",
})


def _bad(reason):
    return {"ok": False, "reason_ar": reason}


def start_small_gate(agents, measurable_task,
                     stable_single=False):
    """وكيل واحد ومهمة قابلة للقياس قبل أي منظومة."""
    if not isinstance(agents, (list, tuple)) or not agents:
        return _bad("لا وكلاء في الخطة")
    if not str(measurable_task or "").strip():
        return _bad("مهمة بلا معيار قياس: لا تبدأ")
    if len(agents) > 1 and not stable_single:
        return _bad("أكثر من وكيل قبل استقرار وكيل واحد "
                    "على مهمة مقاسة: تعقيد تنسيق مبكر")
    return {"ok": True, "agents": len(agents),
            "task": str(measurable_task).strip()}


def role_plan(agents):
    """كل وكيل بدور متخصص مسمّى ومدخل ومخرج واحد."""
    if not isinstance(agents, (list, tuple)) or not agents:
        return _bad("لا وكلاء")
    seen = set()
    for a in agents:
        if not isinstance(a, dict):
            return _bad("وكيل بلا وصف منظم")
        name = str(a.get("name") or "").strip()
        role = str(a.get("role") or "").strip()
        out = str(a.get("output_key") or "").strip()
        if not name or not role or not out:
            return _bad("وكيل بلا اسم/دور/مفتاح مخرج")
        if name in seen:
            return _bad("اسم وكيل مكرر: " + name)
        seen.add(name)
    return {"ok": True, "agents": len(agents),
            "output_keys": [str(a["output_key"]).strip()
                            for a in agents]}


def orchestration_choice(pattern, *, dependent=False,
                         independent=False, iterative=False,
                         max_iterations=None):
    """نمط التنسيق بمعيار: تسلسل لاعتماد، توازٍ لاستقلال،
    حلقة بسقف، توجيه لقرار مسمّى."""
    if pattern not in PATTERNS:
        return _bad("نمط تنسيق غير معروف")
    if pattern == "parallel" and dependent:
        return _bad("مهام معتمدة على بعضها لا تتوازى")
    if pattern == "sequential" and independent and not dependent:
        return {"ok": True, "pattern": pattern,
                "warning_ar": "مهام مستقلة: التوازي أسرع "
                              "إن لم تتشارك ملفات حالة"}
    if pattern == "loop":
        if not iterative:
            return _bad("حلقة بلا تحسين تكراري معلن")
        if not isinstance(max_iterations, int) \
                or isinstance(max_iterations, bool) \
                or max_iterations < 1:
            return _bad("حلقة بلا سقف تكرار: لا تبدأ")
    return {"ok": True, "pattern": pattern}


def tool_schema_gate(tool):
    """أداة بمخطط صارم قبل ربطها بوكيل: اسم ووصف
    ومدخلات مكتوبة الأنواع وحدود، بلا شل/كود مفتوح."""
    if not isinstance(tool, dict):
        return _bad("أداة بلا وصف منظم")
    name = str(tool.get("name") or "").strip()
    if not name:
        return _bad("أداة بلا اسم")
    if tool.get("kind") in ("shell", "code_exec", "eval"):
        return _bad("أداة تنفيذ مفتوحة لوكيل: مرفوضة "
                    "بلا بوابة منفصلة")
    params = tool.get("params")
    if not isinstance(params, dict) or not params:
        return _bad("أداة بلا مخطط مدخلات")
    for key, spec in params.items():
        if not isinstance(spec, dict) \
                or spec.get("type") not in (
                    "string", "number", "boolean",
                    "array", "object"):
            return _bad("مدخل بلا نوع صارم: " + str(key))
    return {"ok": True, "tool": name,
            "params": sorted(params)}


def eval_before_real_gate(eval_cases, *,
                          real_data=False):
    """تقييم مسار قبل بيانات حقيقية: حالات نجاح وفشل
    وخطأ أداة، وإلا لا ربط."""
    if not isinstance(eval_cases, (list, tuple)) \
            or not eval_cases:
        return _bad("لا حالات تقييم: لا ربط ببيانات حقيقية")
    kinds = {str(c.get("kind") or "") for c in eval_cases
             if isinstance(c, dict)}
    missing = {"happy", "failure", "tool_error"} - kinds
    if missing:
        return _bad("حالات تقييم ناقصة: "
                    + "، ".join(sorted(missing)))
    return {"ok": True, "cases": len(eval_cases),
            "real_data_allowed": True}


def delegation_gate(target, *, known_owner=False,
                    reserved_action=None,
                    human_approved=False):
    """تفويض لوكيل آخر: مالك معروف، وفعل محفوظ
    بموافقة بشرية حاضرة فقط."""
    if not str(target or "").strip():
        return _bad("تفويض بلا هدف مسمّى")
    if not known_owner:
        return _bad("وكيل بعيد مجهول المالك: لا تفويض")
    if reserved_action in RESERVED_ACTIONS \
            and not human_approved:
        return _bad("فعل محفوظ (" + reserved_action
                    + ") بلا موافقة بشرية حاضرة")
    return {"ok": True, "target": str(target).strip()}


def cost_key_gate(*, needs_key=False, key_in_vault=False,
                  amount_approved=False):
    """مفتوح المصدر لا يعني نموذجًا مجانيًا: مفتاح
    من الخزنة ومبلغ موافق عليه قبل أي تشغيل مدفوع."""
    if needs_key and not key_in_vault:
        return _bad("تشغيل يحتاج مفتاحًا وليس في الخزنة")
    if needs_key and not amount_approved:
        return _bad("مفتاح بلا موافقة مبلغ/حد: لا تشغيل")
    return {"ok": True}


def plan_adk_agent_patterns(cfg=None):
    return {
        "paid": False,
        "network": False,
        "gates": ["start_small_gate", "role_plan",
                  "orchestration_choice", "tool_schema_gate",
                  "eval_before_real_gate", "delegation_gate",
                  "cost_key_gate"],
        "detail_ar": "أنماط وكلاء ADK: ابدأ صغيرًا بمهمة "
                     "قابلة للقياس، أدوار وتنسيق معلن، "
                     "تقييم قبل الحقيقي، وتفويض ومفتاح "
                     "ببوابة، بلا تسجيل باسمه",
    }
