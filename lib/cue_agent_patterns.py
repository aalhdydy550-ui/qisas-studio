#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""أنماط وكيل بهوية خاصة «Cue» — 2026-12-25، من الصفر.

منشور «كل يوم معلومه جديده» 23 ديسمبر 2026 عن
تطبيق Cue من Manus: ادعى رجوعه مجانيًا بخطة
20 دولارًا بلا مقابل، وكلّمه واتساب/تليجرام برقم
خاص وإيميل خاص، وحاسوب سحابي كامل ينفّذ في
الخلفية، وتوليد فيديو وصور مجانًا داخل التطبيق،
ومفتوح للكل بلا قيود دول على أندرويد وآيفون
والويب، وحسابات قديمة رجعت تلقائيًا. التعليقات
29: أغلبها أكواد دعوة إحالة منسوخة بصيغة الشركة
(«انضم بكودي واحصل على إعادة تعيين مجانية»)،
وسبام أدوات أخرى، وتعليق «اشتغل معايا وربطه
ع الواتس وبيتصل بيا»، وآخرون «لايعمل» و«التفعيل
التلقائي لا يعمل» و«يحتاج بطاقة؟» — لا قياس
أداء ولا إثبات خطة مجانية كاملة.

التحقق من مصادر أولية/رسمية الوصف: Cue حقيقي،
أُطلق 28 سبتمبر 2026 مع Manus 2.0 (Butterfly
Effect Pte. Ltd.)، وكل وكيل له إيميل ورقم
ومحفظة وحاسوب خاص، وقنواته واتساب وApple
Messages وتليجرام وLINE وSlack. لكن «خطة
20 دولارًا ببلاش» نصف حقيقة: الدخول المبكر
مجاني بكود دعوة محدود الأماكن وPlus مضمّنة
عند القبول (وصف المتجر الرسمي)، بينما الحاسوب
السحابي شراء داخل التطبيق (39 دولارًا في
المتجر الأمريكي) والرقم الخاص اشتراك منفصل
(9.99 دولارًا) وPro/Max بمبالغ أكبر — التذكرة
مجانية والبنود الكبيرة مدفوعة. لا قائمة دول
رسمية منشورة فـ«بلا قيود دول» و«رجوع الحسابات
القديمة تلقائيًا» و«توليد فيديو مجاني بلا حد»
«لم أتحقق» منها كما هي. الملكية تغيرت مرتين
في 2026، وCue وManus حساب وبيانات واحدة،
وأُبلغ في سبتمبر 2026 عن ثغرة حقن برومبت في
Manus قد تسرّب بيانات تطبيقات موصولة وقيل
أُصلحت — وكيل بهوية ومحفظة وقنوات يضاعف سطح
الخطر لا يلغيه.

الحد الفاصل عندنا: لا تسجيل باسمه ولا كود
إحالة من تعليقات ولا ربط واتساب/تليجرام
بحساباته ولا محفظة/دفع وكيل ولا مكالمات
نيابة عنه ولا مبلغ بلا موافقة صريحة تسمي
الخدمة والمبلغ. المفيد المشروع من الفكرة:
هوية وكيل منفصلة محدودة النطاق بدل حساباته
الشخصية، تدقيق «مجاني» بمكوّناته (تذكرة
دخول مقابل إضافات مدفوعة)، سقف ميزانية
وإلغاء فوري لكل هوية، إفصاح ذكاء اصطناعي
عند مخاطبة طرف ثالث، عمل خلفي بسجل ومفتاح
إيقاف وموافقة قبل دفع/نشر/إرسال/اتصال،
وقناة وصول واحدة موثقة بدل ربط كل شيء.
"""

import math

CHECKED = "2026-12-25"

REJECTED = [
    "تسجيل Cue أو أي وكيل بهوية باسمه أو بكود إحالة من تعليقات",
    "ربط واتساب/تليجرام/إيميل حساباته بوكيل خارجي",
    "محفظة وكيل تدفع أو مكالمات/رسائل نيابة عنه بلا إفصاح وموافقة",
    "حاسوب سحابي أو رقم خاص مدفوع بلا موافقة تسمي الخدمة والمبلغ",
    "ادعاء خطة مدفوعة مجانًا كاملة أو بلا قيود دول بلا مصدر رسمي",
    "حصد أكواد دعوة/إحالات أو نسخ صيغة الشركة التسويقية",
]

_IDENTITY_PARTS = ("email", "phone", "wallet", "computer")
_CHANNELS = ("whatsapp", "telegram", "imessage", "line",
             "slack", "email", "web")
_APPROVAL_ACTIONS = ("pay", "publish", "send", "call",
                     "book", "delete")


def _finite(value):
    return type(value) in (int, float) and math.isfinite(value)


def free_ticket_audit(claim_free, components):
    """تدقيق «مجاني» بمكوّناته: تذكرة دخول مجانية
    لا تعني إضافات مجانية. components قائمة
    {name, price_usd, included} — أي مكوّن مدفوع
    غير مضمّن يجعل ادعاء «الكل مجانًا» مضللًا،
    وسعر خطة مضمّنة لا يُقدَّم نقدًا في اليد."""
    if not isinstance(components, list) or not components:
        raise ValueError("مكوّنات العرض مطلوبة للتدقيق")
    paid = []
    included_value = 0.0
    for c in components:
        if not isinstance(c, dict) or not c.get("name"):
            raise ValueError("مكوّن باسم مطلوب")
        price = c.get("price_usd")
        if price is not None and (not _finite(price)
                                  or price < 0):
            raise ValueError("سعر مكوّن غير صالح")
        if c.get("included") and _finite(price):
            included_value += float(price)
        elif _finite(price) and price > 0:
            paid.append({"name": c["name"],
                         "price_usd": float(price)})
    misleading = bool(claim_free) and bool(paid)
    return {"claim_free": bool(claim_free),
            "paid_addons": paid,
            "included_value_usd": round(included_value, 2),
            "misleading": misleading,
            "verdict_ar": (
                "التذكرة مجانية والبنود الكبيرة مدفوعة: "
                + "، ".join(p["name"] for p in paid)
                if misleading else
                "لا مكوّن مدفوعًا خارج الادعاء")}


def agent_identity_gate(identity):
    """بوابة هوية وكيل منفصلة فشل مغلق: كل جزء
    (إيميل/رقم/محفظة/حاسوب) بنطاق مكتوب وسقف
    وإلغاء فوري، ولا انتحال لشخص المستخدم،
    وإفصاح ذكاء اصطناعي عند مخاطبة طرف ثالث،
    ولا بيانات حساباته الشخصية داخل الهوية."""
    if not isinstance(identity, dict):
        raise ValueError("هوية وكيل مطلوبة")
    problems = []
    if identity.get("impersonates_user"):
        problems.append("انتحال شخص المستخدم ممنوع")
    if identity.get("uses_personal_accounts"):
        problems.append("حساباته الشخصية داخل هوية الوكيل")
    if not identity.get("ai_disclosure"):
        problems.append("لا إفصاح ذكاء اصطناعي لطرف ثالث")
    if not identity.get("revoke_immediate"):
        problems.append("لا إلغاء فوري للهوية")
    parts = identity.get("parts") or {}
    for part in _IDENTITY_PARTS:
        spec = parts.get(part)
        if spec is None:
            continue
        if not isinstance(spec, dict) \
                or not spec.get("scope"):
            problems.append("جزء بلا نطاق مكتوب: " + part)
            continue
        if part == "wallet":
            cap = spec.get("budget_cap_usd")
            if not _finite(cap) or cap <= 0:
                problems.append("محفظة بلا سقف ميزانية")
            if not spec.get("approval_per_payment"):
                problems.append("دفع محفظة بلا موافقة لكل عملية")
    return {"allowed": not problems, "problems": problems}


def channel_reach_plan(channels, opt_in, referral_codes=0):
    """قنوات وصول الوكيل: قناة واحدة موثقة أولًا
    وبموافقة صريحة، لا ربط كل شيء دفعة واحدة،
    ولا حصد أكواد إحالة، ولا رسائل جماعية."""
    if not isinstance(channels, list) or not channels:
        raise ValueError("قنوات مطلوبة")
    unknown = [c for c in channels if c not in _CHANNELS]
    if unknown:
        raise ValueError("قناة غير معروفة: " + str(unknown))
    problems = []
    if not opt_in:
        problems.append("ربط قناة بلا موافقة صريحة")
    if len(channels) > 2:
        problems.append("ربط أكثر من قناتين دفعة واحدة")
    if referral_codes:
        problems.append("حصد أكواد إحالة ممنوع")
    return {"allowed": not problems, "problems": problems,
            "first_channel": channels[0]}


def background_task_gate(task):
    """عمل خلفي دائم التشغيل: سجل كامل ومفتاح
    إيقاف ومهلة، وموافقة بشرية قبل دفع/نشر/
    إرسال/اتصال/حجز/حذف، ومدخلات خارجية
    (إيميل/رسائل) تُعامل بيانات لا أوامر —
    حقن البرومبت عبر تطبيق موصول خطر موثق."""
    if not isinstance(task, dict) or not task.get("name"):
        raise ValueError("مهمة باسم مطلوبة")
    problems = []
    if not task.get("log"):
        problems.append("عمل خلفي بلا سجل")
    if not task.get("kill_switch"):
        problems.append("لا مفتاح إيقاف")
    timeout = task.get("timeout_minutes")
    if not _finite(timeout) or timeout <= 0:
        problems.append("لا مهلة للمهمة")
    if task.get("external_input_as_command"):
        problems.append("مدخل خارجي يُعامل أمرًا: حقن برومبت")
    actions = task.get("actions") or []
    gated = [a for a in actions if a in _APPROVAL_ACTIONS]
    if gated and not task.get("human_approval"):
        problems.append("فعل محفوظ بلا موافقة بشرية: "
                        + "، ".join(gated))
    return {"allowed": not problems, "problems": problems,
            "approval_actions": gated}


def invite_claim_audit(official_code, comment_codes,
                       country_list_published):
    """ادعاء دعوة/دول: كود رسمي محدود الأماكن
    لا وعد دخول، وأكواد تعليقات إحالة لا تُحصد
    ولا تُجرَّب، و«بلا قيود دول» بلا قائمة دول
    رسمية ادعاء غير متحقق."""
    problems = []
    if comment_codes:
        problems.append("أكواد تعليقات إحالة لا تُحصد")
    if not country_list_published:
        problems.append("لا قائمة دول رسمية: «بلا قيود» لم أتحقق")
    return {"official_code_limited": bool(official_code),
            "problems": problems,
            "verdict_ar": ("دخول مبكر محدود لا وعد عام"
                           if official_code else
                           "لا كود رسمي موثق")}


def plan_cue_agent_patterns(cfg=None):
    """خطة الجولة: بوابات فقط، بلا تسجيل ولا ربط
    قنوات ولا محفظة ولا شبكة."""
    return {"paid": False, "network": False,
            "checked": CHECKED,
            "detail_ar": ("وكيل بهوية منفصلة محدودة "
                          "النطاق وسقف محفظة وإلغاء "
                          "فوري وإفصاح ذكاء اصطناعي، "
                          "وتدقيق مجاني بمكوّناته "
                          "(تذكرة مقابل إضافات مدفوعة)، "
                          "وعمل خلفي بسجل وإيقاف "
                          "وموافقة قبل فعل محفوظ؛ لا "
                          "تسجيل باسمه ولا كود إحالة"),
            "rejected": list(REJECTED),
            "gates": ["free_ticket_audit",
                      "agent_identity_gate",
                      "channel_reach_plan",
                      "background_task_gate",
                      "invite_claim_audit"],
            "identity_rule_ar": (
                "هوية الوكيل منفصلة عن حساباته "
                "الشخصية دائمًا، وكل فعل دفع/نشر/"
                "إرسال/اتصال بموافقته وإفصاح صريح")}
