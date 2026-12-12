#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""دمج وسوم ثابتة ومولّدة بحدود كل منصة — نمط من مسح Y2A-Auto.

الفكرة المستخرجة (إعادة بناء من الصفر): وسوم ثابتة يختارها
المستخدم تأتي أولًا دائمًا، والمولّد (ذكاء/عنوان) يملأ المقاعد
المتبقية فقط لا يزاحم الثابتة، ولكل منصة سقف عدد وسقف طول
للواحد يُطبَّق عند الدمج لا عند النشر فلا تُرفض دفعة كاملة
بسبب وسم زائد.

يكمل ``lib/publish_meta.py`` (وسوم ثابتة + وسم عنوان) بطبقة
دمج عامة: تحليل قائمة ثابتة بفواصل متعددة، إزالة تكرار بلا
حساسية حالة، وحدود منصاتنا الثلاث قابلة للتعديل.

الأرقام الافتراضية محافظة ومقصودة كسقوف أمان لا كادعاء
بحدود رسمية: فيسبوك 10 وسوم، يوتيوب 15، تيك توك 8 — فوقها
يقلّ أثر الوسم ويبدأ مظهر الحشو.
"""
import re

PLATFORM_CAPS = {
    "facebook": {"max_tags": 10, "max_len": 40},
    "youtube": {"max_tags": 15, "max_len": 40},
    "tiktok": {"max_tags": 8, "max_len": 30},
}

_SEPARATORS = re.compile(r"[,،;؛\n]+")


def parse_preset_tags(text):
    """حلّل نص وسوم ثابتة: سطر لكل وسم أو فواصل عربية/لاتينية."""
    if not text:
        return []
    tags = []
    for part in _SEPARATORS.split(str(text)):
        tag = part.strip().lstrip("#").strip()
        if tag:
            tags.append(tag)
    return tags


def merge_tags(preset, generated, platform, caps=None):
    """ادمج: الثابتة أولًا، المولّدة تملأ الباقي، ضمن سقف المنصة.

    إزالة التكرار بلا حساسية حالة مع إبقاء أول ظهور (فالثابتة
    تكسب شكلها). وسم أطول من سقف المنصة يُستبعد لا يُقصّ —
    القصّ يصنع وسمًا آخر بمعنى آخر.
    """
    limits = (caps or PLATFORM_CAPS).get(
        platform, {"max_tags": 10, "max_len": 40})
    merged, seen = [], set()
    for tag in list(preset or []) + list(generated or []):
        clean = str(tag).strip().lstrip("#").strip()
        if not clean or len(clean) > limits["max_len"]:
            continue
        key = clean.casefold()
        if key in seen:
            continue
        seen.add(key)
        merged.append(clean)
        if len(merged) >= limits["max_tags"]:
            break
    return merged
