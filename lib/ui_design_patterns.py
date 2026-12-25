#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""أنماط تصميم واجهة بقواعد — 2026-12-25، من الصفر.

منشور إبراهيم خليل 24 ديسمبر 2026 عن UI UX Pro Max:
مهارة مفتوحة المصدر تعطي وكيل البرمجة مكتبة تصميم
قابلة للبحث (80 أسلوبًا منها 51 نشطة، 194 لوحة ألوان،
74 زوج خطوط، 25 نوع رسم، 194 قاعدة استدلال، 141 دليل
UX، 22 مكدسًا) ومولّد نظام تصميم في v2.0 يختار أسلوبًا
وألوانًا وخطوطًا وترتيب أقسام وأخطاء يتجنبها من وصف
المشروع، ونسخة Premium إضافية. التعليقان: رابط مقال
وقلب، بلا قياس نتيجة.

التحقق (المستودع الرسمي nextlevelbuilder/
ui-ux-pro-max-skill ومراجعات مستقلة قُرئت 25 ديسمبر
2026): حقيقي MIT، مهارة + سكربت بحث Python بمكتبة
قياسية بلا شبكة + بيانات CSV نحو 3MB، والأرقام
العنوانية كما في المنشور تقريبًا لكنها تتفاوت بين
النسخ والملفات (79/80 أسلوبًا، 119/141 دليلًا،
22/23 مكدسًا) فهي أرقام كتالوج لا قياس جودة، ونسخة
npm متأخرة عن المستودع. «ذكاء تصميم» استرجاع
وتصنيف كلمات لا توليد: الوكيل هو المصمم. جودة
الناتج العربي وRTL «لم أتحقق» منها بلا تجربة.

الحد الفاصل عندنا: لا تثبيت مهارة خارجية ولا نسخ
بياناتها/نصها ولا Premium بلا موافقة مبلغ، وواجهاتنا
(لوحة الاستوديو، صور مصغرة، صفحات) عربية RTL أولًا.
المفيد المشروع: موجز تصميم مكتوب قبل البناء (نوع
منتج وجمهور وكلمات أسلوب ومكدس مكتشف من ملفات
المشروع لا مفترض)، نظام تصميم واحد محفوظ (أسلوب
ولوحة وخطوط ونمط صفحة وقائمة تجنّب وقائمة فحص)
وتجاوزات صفحة فوقه لا نظام لكل صفحة، بحث محلي
حتمي في كتالوجنا الصغير، تباين مقاس برقم لا ذوق،
وإعادة تصميم تحفظ منطق العمل والوظائف.
"""

CHECKED = "2026-12-25"

REJECTED = [
    "تثبيت مهارة/CLI خارجية أو نسخ بياناتها ونصها",
    "Premium أو أي مبلغ بلا موافقة تسمي الخدمة والمبلغ",
    "أرقام كتالوج تُقدَّم قياس جودة ناتج",
    "تصميم عربي بلا فحص RTL وخط عربي مقاس",
    "إعادة تصميم تمس منطق العمل أو الوظائف",
]

# كتالوجنا الصغير الأصلي: مجال -> لوحة وأسلوب وتجنّب
DOMAIN_CATALOG = {
    "قصص": {"style": "دافئ قصصي، صورة بطل واحدة",
            "palette": ["#1F1B16", "#F5EFE6", "#C98A3D"],
            "avoid": ["ألوان صارخة متزاحمة", "نص فوق الصورة"]},
    "عيادة": {"style": "نظيف هادئ، ثقة ومساحة بيضاء",
              "palette": ["#0F3B4D", "#FFFFFF", "#2E9E8B"],
              "avoid": ["أحمر إنذار في غير موضعه", "ازدحام"]},
    "لوحة": {"style": "كثيف معلومات، أرقام أولًا",
             "palette": ["#14181D", "#E8EDF2", "#4C9AFF"],
             "avoid": ["زخرفة تخفي الرقم", "ألوان حالة متشابهة"]},
    "متجر": {"style": "منتج أولًا، زر شراء واحد واضح",
             "palette": ["#FFFFFF", "#1A1A1A", "#E8590C"],
             "avoid": ["أزرار متنافسة", "سعر مخفي"]},
}


def design_brief(product="", audience="", style_words=None,
                 stack_detected=""):
    """موجز قبل البناء؛ مكدس غير مكتشف لا يُفترض."""
    missing = []
    if not str(product).strip():
        missing.append("نوع المنتج")
    if not str(audience).strip():
        missing.append("الجمهور")
    if not style_words:
        missing.append("كلمات الأسلوب")
    return {"ok": not missing, "missing": missing,
            "stack": stack_detected or "غير مكتشف — يُقرأ من "
                     "ملفات المشروع أو يُسأل، لا يُفترض",
            "detail_ar": "موجز مكتمل" if not missing else
            "موجز ناقص: " + "، ".join(missing)}


def design_system(domain="", rtl=True):
    """نظام واحد من الكتالوج المحلي؛ مجال مجهول يُعلن."""
    entry = DOMAIN_CATALOG.get(str(domain).strip())
    if entry is None:
        return {"ok": False, "known": sorted(DOMAIN_CATALOG),
                "detail_ar": "مجال غير معروف في كتالوجنا؛ "
                             "لا نظام مخترعًا — أضفه بوعي"}
    return {"ok": True, "style": entry["style"],
            "palette": list(entry["palette"]),
            "fonts": "خط عربي واحد للعناوين وآخر للنص، "
                     "مقاس على هاتف فعلي" if rtl else
                     "زوج خطوط واحد ثابت",
            "rtl": bool(rtl), "avoid": list(entry["avoid"]),
            "checklist": ["تباين مقاس", "هدف لمس ≥44px",
                          "حالة فارغة وخطأ", "RTL مرآة كاملة"]
            if rtl else ["تباين مقاس", "هدف لمس ≥44px",
                         "حالة فارغة وخطأ"],
            "detail_ar": "نظام %s: %s" % (domain,
                                           entry["style"])}


def _luminance(hex_color):
    h = str(hex_color).lstrip("#")
    if len(h) != 6:
        return None
    try:
        rgb = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    except ValueError:
        return None
    lin = [c / 12.92 if c <= 0.03928
           else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contrast_gate(fg="", bg="", large_text=False):
    """تباين WCAG برقم؛ نص عادي ≥4.5 وكبير ≥3."""
    lf, lb = _luminance(fg), _luminance(bg)
    if lf is None or lb is None:
        return {"ok": False, "ratio": None,
                "detail_ar": "لون غير صالح؛ لا حكم تباين"}
    hi, lo = max(lf, lb), min(lf, lb)
    ratio = round((hi + 0.05) / (lo + 0.05), 2)
    need = 3.0 if large_text else 4.5
    return {"ok": ratio >= need, "ratio": ratio, "need": need,
            "detail_ar": "تباين %.2f مقابل حد %.1f" %
            (ratio, need)}


def page_override(master=None, overrides=None):
    """تجاوز صفحة فوق نظام رئيسي؛ لا نظام لكل صفحة."""
    if not master:
        return {"ok": False,
                "detail_ar": "لا نظام رئيسي؛ التجاوز بلا "
                             "أساس يصنع فوضى بصرية"}
    merged = dict(master)
    merged.update(overrides or {})
    return {"ok": True, "system": merged,
            "changed": sorted((overrides or {}).keys()),
            "detail_ar": "تجاوزات معلنة فوق الرئيسي فقط"}


def redesign_gate(logic_preserved=False, functions_listed=None):
    """إعادة تصميم شكلًا فقط؛ منطق ووظائف محفوظة ومعدودة."""
    if not logic_preserved or not functions_listed:
        return {"ok": False,
                "detail_ar": "إعادة تصميم بلا حفظ منطق معلن "
                             "وقائمة وظائف مرفوضة"}
    return {"ok": True, "functions": list(functions_listed),
            "detail_ar": "شكل جديد، منطق ووظائف كما هي "
                         "ومعدودة قبل البدء"}


def catalog_claim_audit(claimed=None, active=None,
                        quality_measured=False):
    """رقم كتالوج ليس قياس جودة؛ النشط وحده يُعلن."""
    claimed = claimed or {}
    active = active or {}
    inflated = [k for k in claimed
                if active.get(k, 0) < claimed[k]]
    return {"ok": quality_measured and not inflated,
            "inflated": inflated,
            "detail_ar": "أرقام كتالوج بلا قياس ناتج لا "
                         "تُقدَّم جودة" if not quality_measured
            else "جودة مقاسة وأرقام نشطة معلنة"}


def plan_ui_design_patterns(cfg=None):
    return {
        "paid": False,
        "network": False,
        "checked": CHECKED,
        "rejected": list(REJECTED),
        "gates": ["design_brief", "design_system",
                  "contrast_gate", "page_override",
                  "redesign_gate", "catalog_claim_audit"],
        "rtl_rule_ar": "عربي RTL أولًا: خط عربي ومرآة "
                       "كاملة وتباين مقاس قبل أي نشر",
        "detail_ar": "أنماط تصميم واجهة: موجز مكتوب "
                     "ومكدس مكتشف لا مفترض، نظام واحد "
                     "محفوظ وتجاوزات صفحة فوقه، تباين "
                     "برقم، وإعادة تصميم تحفظ المنطق، "
                     "بلا تثبيت مهارة خارجية ولا نسخ "
                     "بياناتها",
    }
