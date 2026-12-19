# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""حارس ادعاءات التوكن والحسابات — المشروع فقط، من الصفر.

منشور فيسبوك 2026-12-19 يروّج طريقة إنشاء حسابات
«لا محدودة» تلقائيًا وتزويد توكنز، وتعليقاته مليئة
أكواد دعوة وبوتات تيليجرام تعد بمليارات التوكنز.
قُرئ كاملًا بموصّل فيسبوك مع تعليقاته؛ لم يُستخدم أي
كود أو رابط إحالة، ولم يُتصل بأي بوت، ولم يُنشأ حساب.

المرفوض صريحًا ولا يُنفَّذ هنا ولا في أي مكان: إنشاء
حسابات متعددة/لا محدودة، التسجيل التلقائي، حصد أو
تزويد التوكنز، أكواد الدعوة/الإحالة للحصد، بريدات
متعددة لتجاوز الحصة، بروكسي/تغيير منطقة للتجاوز،
إعادة استخدام بطاقة دفع عبر حسابات، بوتات طرف ثالث
تعد بتوكنز، إرسال أسرار/أكواد تحقق لأي بوت.

المأخوذ أنماط مشروعة مبنية من الصفر: تدقيق ادعاءات
التوكن/الحسابات قبل تصديقها، فرز تعليقات سبام
الأكواد لحماية صفحاتنا، خطة ميزانية رصيد شرعي واحد
بسقف واحتياطي وتنبيه نفاد، ونظافة حساب واحد رسمي.
لا شبكة هنا: تدقيق وحساب محلي فقط، وفشله لا يعطّل
النشر.
"""
import math
import re

CHECKED = "2026-12-19"

REJECTED = (
    "unlimited_account_creation",
    "automated_registration",
    "token_farming_or_boosting",
    "invite_code_harvesting",
    "multi_email_quota_bypass",
    "proxy_or_region_bypass",
    "payment_card_reuse_across_accounts",
    "third_party_token_bot",
    "send_secrets_to_bot",
    "register_on_behalf",
)

ALLOWED = (
    "official_subscription", "official_free_tier",
    "wait_for_quota_reset", "reduce_daily_use",
)

_CLAIM_FLAGS = (
    ("unlimited_accounts", ("حسابات لا محدوده", "حسابات لا محدودة",
                            "unlimited accounts", "تكريت حسابات",
                            "انشاء حسابات", "إنشاء حسابات")),
    ("auto_registration", ("تسجيل تلقائي", "auto register",
                           "automatic registration", "اوتوماتيك")),
    ("token_boost", ("تزويد التوكنز", "مليار توكن", "مليارات",
                     "billion tokens", "token boost", "توكنز مجاني")),
    ("invite_code", ("invite code", "كود دعوة", "استعمل الكود",
                     "ref-", "start=ref", "start=g_")),
    ("multi_email", ("عدة حسابات بريد", "qq邮箱", "qq mail",
                     "بريدات متعددة", "multiple emails")),
    ("proxy_required", ("بروكسي", "proxy", "代理")),
    ("telegram_bot_claim", ("t.me/", "بوت يعطيك", "claim")),
)

_CODE_ONLY = re.compile(r"^[A-Z0-9]{5,8}$")


def reject_banned(method):
    """حكم صريح fail-closed: المجهول لا يُوصف بالمشروع."""
    norm = method.strip().lower() if isinstance(method, str) else ""
    if norm in REJECTED:
        return {"allowed": False, "method": norm,
                "detail_ar": "مرفوض صريحًا: %s — لا يُنفَّذ" % norm}
    if norm in ALLOWED:
        return {"allowed": True, "method": norm,
                "detail_ar": "طريقة مشروعة معروفة"}
    return {"allowed": False, "method": norm,
            "detail_ar": "طريقة غير مصنّفة — لا اعتماد بلا قائمة سماح"}


def audit_token_claim(text):
    """تدقيق ادعاء توكن/حسابات من نص عام — بلا اتصال بمصدره.

    حسابات لا محدودة أو تزويد توكنز أو كود دعوة = خطر
    عالٍ: تجاوز حصة وحصد، وبياناتك عند طرف ثالث مجهول.
    """
    low = text.lower() if isinstance(text, str) else ""
    flags = [name for name, needles in _CLAIM_FLAGS
             if any(n.lower() in low for n in needles)]
    high = {"unlimited_accounts", "auto_registration",
            "token_boost"}
    if high & set(flags) or len(flags) >= 2:
        risk = "high"
    elif flags:
        risk = "medium"
    else:
        risk = "low"
    return {
        "flags": flags, "risk": risk, "verified": False,
        "action_ar": (
            "لا تستخدم الكود ولا الرابط ولا البوت، ولا "
            "تنشئ حسابات إضافية، ولا ترسل كلمة سر أو كود "
            "تحقق أو بيانات دفع — الرصيد الشرعي من القناة "
            "الرسمية لحسابك الواحد فقط"),
        "detail_ar": (
            "ادعاء غير موثق من مصدر مستقل؛ علامات: %s"
            % (", ".join(flags) if flags else "لا علامات")),
    }


def comment_spam_triage(comments):
    """فرز تعليقات صفحاتنا: سبام أكواد/توكنز مقابل حقيقي.

    توصية إشراف فقط (إخفاء/إبلاغ بقرار صاحب الصفحة)،
    لا تنفيذ تلقائي ولا حذف من هنا.
    """
    spam, genuine = [], []
    for c in comments or []:
        text = c.get("text", "") if isinstance(c, dict) else c
        stripped = text.strip() if isinstance(text, str) else ""
        audit = audit_token_claim(stripped)
        if audit["risk"] == "high" or _CODE_ONLY.match(stripped):
            spam.append({"text": stripped[:80],
                         "flags": audit["flags"],
                         "recommend_ar": "إخفاء/إبلاغ سبام"})
        elif stripped:
            genuine.append({"text": stripped[:80],
                            "recommend_ar": "يبقى ويُرد عليه"})
    return {
        "spam": spam, "genuine": genuine,
        "spam_count": len(spam), "genuine_count": len(genuine),
        "detail_ar": "%d سبام أكواد/توكنز و%d تعليق حقيقي"
                     % (len(spam), len(genuine)),
    }


def _finite_nonneg(value, name):
    if isinstance(value, bool) or not isinstance(
            value, (int, float)) or not math.isfinite(value) \
            or value < 0:
        raise ValueError("%s غير صالح" % name)
    return float(value)


def legitimate_budget_plan(balance, daily_need, reserve_days=2):
    """ميزانية رصيد شرعي واحد: أيام تغطية وتنبيه نفاد.

    بلا حصد ولا حسابات إضافية: عند قرب النفاد الخيارات
    الرسمية فقط (انتظار تجدد الحصة، خفض الاستهلاك، أو
    اشتراك بموافقة مبلغ صريحة).
    """
    bal = _finite_nonneg(balance, "balance")
    need = _finite_nonneg(daily_need, "daily_need")
    reserve = _finite_nonneg(reserve_days, "reserve_days")
    if need == 0:
        return {"days_left": None, "low": False,
                "detail_ar": "لا استهلاك يومي — الرصيد لا ينفد"}
    days = bal / need
    if not math.isfinite(days):
        raise ValueError("days_left غير منتهٍ — مدخلات متطرفة")
    low = days <= reserve
    return {
        "days_left": round(days, 2), "low": low,
        "options_ar": ([
            "انتظار تجدد الحصة الرسمية",
            "خفض الاستهلاك اليومي أو تأجيل غير العاجل",
            "اشتراك رسمي بموافقة مبلغ صريحة فقط",
        ] if low else ["الرصيد يكفي — متابعة عادية"]),
        "detail_ar": "رصيد شرعي يكفي %.2f يوم%s"
                     % (days, " — تنبيه نفاد" if low else ""),
    }


def account_hygiene_plan():
    """نظافة حساب واحد رسمي بدل حسابات متعددة."""
    return {
        "steps_ar": [
            "حساب واحد رسمي ببياناتك الحقيقية ومنطقتك الفعلية",
            "تحقق بخطوتين وكلمة سر فريدة في الخزنة",
            "لا أكواد دعوة من تعليقات ولا بوتات توكنز",
            "أي عرض «مليارات مجانًا» يُدقَّق بـaudit_token_claim "
            "ويُرفض عند الخطر العالي",
            "الرصيد يُتابَع بدفتر شرعي وتنبيه قبل النفاد",
        ],
        "detail_ar": "حساب واحد نظيف خير من حسابات محظورة",
    }


def plan_token_claim_guard(cfg=None):
    """ملخص يومي: الحارس جاهز، والمرفوض مسمى بالاسم."""
    return {
        "checked": CHECKED,
        "patterns": ["audit_token_claim", "comment_spam_triage",
                     "legitimate_budget_plan",
                     "account_hygiene_plan"],
        "rejected": list(REJECTED),
        "paid": False, "network": False,
        "detail_ar": (
            "حارس ادعاءات التوكن: تدقيق وفرز سبام أكواد "
            "وميزانية رصيد شرعي — حسابات لا محدودة وتزويد "
            "توكنز وأكواد دعوة مرفوضة"),
    }
