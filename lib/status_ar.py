#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""أسطر `status` بلغة مفهومة — مزودون ومسارات وذاكرة بسياق.

المصدر القديم كله داخل studio.py::_cmd_status_body: سطر
مزودين خام من مخرجات omniroute (كل الصفوف ملصوقة)، ومسارات
مطلقة طويلة، ورقم ذاكرة بلا سياق («المتاح: 1234 ميجا»).
هذه الدوال النقية تنسّق الثلاثة؛ توصيل المنسّق في
_cmd_status_body باستبدال الطباعة المباشرة بها:

    rows = status_ar.clean_provider_rows(out.stdout)
    print(status_ar.providers_line(rows))
    print(status_ar.path_line(root, os.path.isdir(root)))
    free, total = status_ar.read_memory_mb()
    print(status_ar.memory_line(free, total))
"""
import os
import re

_ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")
_PROVIDER_NOISE = ("Loaded", "📋", "STORAGE",
                   "OmniRoute Providers", "⚠")


def clean_provider_rows(raw_text):
    """نظّف مخرجات `omniroute providers list` إلى صفوف مزودين."""
    clean = _ANSI_RE.sub("", raw_text or "")
    return [line.strip() for line in clean.splitlines()
            if line.strip()
            and not line.strip().startswith(_PROVIDER_NOISE)]


def providers_line(rows, limit=6):
    """سطر مزودين ملخّص: العدد + أول أسماء + «وN آخرون».

    لا جدار خام: كل صف يُختصر إلى 40 حرفًا، وما زاد عن
    limit يُلخَّص بعدده. بلا مزودين: خطوة تالية واضحة.
    """
    rows = [str(r).strip() for r in (rows or []) if str(r).strip()]
    if not rows:
        return ("  المزودون: لا يوجد مزود مفعّل — فعّل مزودًا "
                "واحدًا على الأقل في OmniRoute قبل الإنتاج")
    shown = [(r if len(r) <= 40 else r[:37].rstrip() + "…")
             for r in rows[:limit]]
    text = "  المزودون المفعّلون: %d — %s" % (
        len(rows), "؛ ".join(shown))
    if len(rows) > limit:
        text += "؛ و%d آخرون" % (len(rows) - limit)
    return text


def short_path(path, home=None):
    """اختصر مسارًا مطلقًا إلى صيغة ~/… إن كان داخل البيت."""
    if not path:
        return "غير مضبوط"
    path = os.path.expanduser(str(path))
    home = os.path.expanduser(home or "~")
    if path == home:
        return "~"
    if path.startswith(home.rstrip("/") + "/"):
        return "~" + path[len(home.rstrip("/")):]
    return path


def path_line(path, exists, home=None):
    """سطر مسار مختصر مع حكم وجود واضح."""
    return "  %s — %s" % (
        short_path(path, home=home),
        "موجود ✅" if exists else "غير موجود ❌")


def read_memory_mb(meminfo_text=None):
    """(المتاح، الكلي) بالميجا من /proc/meminfo أو نص محقون.

    أي غياب/فساد يرجع (None, None) — لا رقم مخترع.
    """
    try:
        if meminfo_text is None:
            with open("/proc/meminfo", encoding="utf-8") as f:
                meminfo_text = f.read()
        fields = {}
        for line in meminfo_text.splitlines():
            if ":" in line:
                key, value = line.split(":", 1)
                fields[key.strip()] = value.strip()
        free = int(fields["MemAvailable"].split()[0]) // 1024
        total = int(fields["MemTotal"].split()[0]) // 1024
        return free, total
    except (OSError, KeyError, ValueError, IndexError):
        return None, None


def memory_line(free_mb, total_mb=None):
    """سطر ذاكرة بسياق: جيجا + نسبة + هل تكفي للإنتاج."""
    if free_mb is None:
        return "  الذاكرة: تعذّرت قراءتها من هذا الجهاز"
    free_gb = free_mb / 1024.0
    text = "  الذاكرة المتاحة: %.1f جيجا" % free_gb
    if total_mb:
        text += " من %.1f جيجا (%d%%)" % (
            total_mb / 1024.0, round(100.0 * free_mb / total_mb))
    if free_mb >= 2048:
        text += " — تكفي للإنتاج والريندر"
    elif free_mb >= 1024:
        text += " — ضيقة؛ أغلق ما لا تحتاجه قبل الريندر"
    else:
        text += " — قليلة جدًا؛ الريندر قد يفشل، حرّر ذاكرة أولًا"
    return text
