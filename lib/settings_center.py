#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""مركز إعدادات مجمّع للعرض — تكييف نمط Y2A-Auto.

عندهم: مركز إعدادات ويب مجمّع (تشغيل/حسابات/مراجعة/نماذج/
ترجمة/صوت/تحويل/مراقبة/أمان). عندنا (جولة التكييف الشامل
2026-12-12): أمر CLI يعرض إعداد الاستوديو الفعّال مجمّعًا
بأقسام عربية مفهومة، بلا أي سرّ — القيم الحساسة (مفاتيح،
توكنات، كلمات سر، أرقام هواتف/دفع) تُحجب دائمًا ولا تظهر
حتى جزئيًا. يكمل `debug-config` (مصدر كل قيمة) ولا يكرره:
ذاك للتشخيص، وهذا لقراءة الإعداد كإنسان.

وحدة نقية: قاموس إعداد داخل، بنية مجمّعة/نص خارج.
"""
import re

# أقسام config.yaml ← مجموعات عرض عربية. قسم غير معروف يقع
# في «أخرى» لا يختفي — إعداد جديد يجب أن يظهر لا أن يُبتلع.
GROUPS = [
    ("الذكاء والنماذج", ("omniroute", "generation", "veo")),
    ("الفيديو والتجميع", ("video", "headless", "openreel",
                          "concat", "openmontage", "long_video")),
    ("النشر والحسابات", ("publish", "avatar")),
    ("المسارات والدفعات", ("paths", "batch")),
]

_SECRET_KEY = re.compile(
    r"(key|token|secret|password|passwd|credential|auth|"
    r"phone|vodafone|cash|iban|bank)", re.IGNORECASE)
_MASK = "••• محجوب"


def _mask_value(key, value):
    if _SECRET_KEY.search(str(key)):
        return _MASK if value not in (None, "", False) else value
    if isinstance(value, dict):
        return {k: _mask_value(k, v) for k, v in value.items()}
    if isinstance(value, list):
        return [_mask_value(key, item) for item in value]
    if isinstance(value, str) and re.search(
            r"(sk-|ghp_|AIza|Bearer\s)", value):
        return _MASK
    return value


def grouped_settings(cfg):
    """جمّع الإعداد الفعّال بمجموعات عرض مع حجب الأسرار.

    يرجع قائمة [{group, sections: {قسم: {مفتاح: قيمة محجوبة}}}]
    بترتيب GROUPS ثم «أخرى» لأي قسم غير مصنّف.
    """
    cfg = cfg or {}
    grouped, seen = [], set()
    for label, sections in GROUPS:
        present = {}
        for section in sections:
            if isinstance(cfg.get(section), dict):
                present[section] = _mask_value(section,
                                               cfg[section])
                seen.add(section)
        if present:
            grouped.append({"group": label, "sections": present})
    other = {}
    for section, value in cfg.items():
        if section not in seen:
            other[section] = _mask_value(section, value)
    if other:
        grouped.append({"group": "أخرى", "sections": other})
    return grouped


def _format_value(value):
    if isinstance(value, dict):
        inner = "، ".join("%s=%s" % (k, _format_value(v))
                          for k, v in value.items())
        return "{%s}" % inner
    if isinstance(value, list):
        return "[%s]" % "، ".join(_format_value(v) for v in value)
    return str(value)


def format_settings(cfg, group=None):
    """نص عربي للإعداد المجمّع؛ group يصفّي مجموعة واحدة."""
    groups = grouped_settings(cfg)
    if group:
        groups = [g for g in groups if g["group"] == group]
        if not groups:
            names = "، ".join(g["group"]
                              for g in grouped_settings(cfg))
            return ("مجموعة إعدادات غير معروفة: %s — المتاح: %s"
                    % (group, names))
    lines = ["إعدادات الاستوديو (الأسرار محجوبة دائمًا):"]
    for entry in groups:
        lines.append("\n[%s]" % entry["group"])
        for section, values in entry["sections"].items():
            if isinstance(values, dict):
                for key, value in values.items():
                    lines.append("  %s.%s = %s"
                                 % (section, key,
                                    _format_value(value)))
            else:
                lines.append("  %s = %s"
                             % (section, _format_value(values)))
    return "\n".join(lines)
