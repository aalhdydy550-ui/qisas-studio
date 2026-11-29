#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""مجموعات أوامر اسمية — `lib/command_groups.py` (المرحلة 6، جولة CLI-Anything).

دوال نقية فوق قاموس مخطط من ``lib.command_schema.export_schema`` —
بلا استيراد ``studio.py``: المجموعات الأربع (``video`` و``growth``
و``reliability`` و``team``) أسماء أوامر عليا موجودة فعلًا في
المخطط، وتُكتشف عبره — أي أن ``list_groups`` و``commands_in_group``
ترجعان فقط الأوامر الحاضرة في المخطط المعطى، فمخطط أقدم (أو
وهمي) بلا أمر ما لا يظهره في مجموعته. الأسماء القديمة تبقى
أوامر عليا كما هي؛ المجموعات إضافية فقط ولا تستبدل شيئًا.

المجموعة المجهولة ترجع ``[]`` (و``group_of`` ترجع ``None``)
بلا استثناء أبدًا؛ والمخطط غير القاموس يرفع ``TypeError``
(مثل ``lib.skillgen``).

من الصفر بالكامل — بلا كود منسوخ من أي مستودع.
"""

# مجموعات اسمية: كل قيمة قائمة أسماء أوامر عليا (بالترتيب المقصود
# للعرض)، وكل اسم فيها أمر حقيقي في `studio.py` — لا أمر مخترع.
# المجموعات منفصلة: لا أمر في مجموعتين.
GROUPS = {
    # خط إنتاج الفيديو: الأوامر الأساسية التسعة بعقد JSON
    # (run/produce/assemble/publish/script/check/queue/batch/daily)
    # + run-queue (تشغيل الطابور).
    "video": ["run", "produce", "assemble", "publish", "script",
              "check", "queue", "run-queue", "batch", "daily"],
    # النمو/SEO: فحوصات العناوين والهوك والانتشار والكلمات
    # المفتاحية وتحليل المنافسين والأفكار.
    "growth": ["seo-check", "title-lint", "hook-score", "viral-rank",
               "retention-read", "channel-audit", "trend-scout",
               "keyword-analyze", "keyword-generate",
               "content-optimize", "micro-niche", "page-analyze",
               "fresh-keywords", "topical-authority", "topic-brief",
               "hook-title", "analyze", "analyze-ref", "tiktok-check",
               "ab", "ab-results", "ideas"],
    # الموثوقية/SRE: فحص البيئة وتقارير الأعطال والتدريبات
    # والحدود والنسخ الاحتياطي.
    "reliability": ["doctor", "status", "reliability-report",
                    "failure-classify", "incident-probe",
                    "runbook-check", "failure-drill", "sentinel",
                    "balance", "usage", "models", "logs", "jobs",
                    "routines", "check-back", "update", "restore",
                    "backup", "export"],
    # الفريق/التنسيق: ملف الفريق والموافقات والطلبات
    # والتسليمات والوصفات والفرز.
    "team": ["team", "approval", "orders", "client-run",
             "process-queue", "handoffs", "brief", "workers",
             "send-work", "wait-job", "interrupt-job", "wait",
             "events", "inspect", "control", "recipe", "triage",
             "round-pack"],
}


def _top_level_names(schema):
    """مجموعة أسماء الأوامر العليا في المخطط."""
    if not isinstance(schema, dict):
        raise TypeError("schema must be a dict from export_schema")
    return {entry.get("name") for entry in schema.get("commands") or []
            if isinstance(entry, dict)}


def list_groups(schema):
    """ارجع ``{المجموعة: [الأوامر الحاضرة في المخطط]}``.

    كل مجموعة من ``GROUPS`` تظهر دائمًا (ولو بقائمة فارغة إن
    لم يحضر أي أمر من أوامرها في المخطط)؛ والترتيب داخل كل
    قائمة هو ترتيب ``GROUPS``. القوائم نسخ — تعديلها لا يغيّر
    ``GROUPS``.
    """
    present = _top_level_names(schema)
    return {group: [cmd for cmd in members if cmd in present]
            for group, members in GROUPS.items()}


def group_of(command, schema):
    """ارجع مجموعة أمر، أو ``None`` إن لم يوجد.

    ``command`` اسم أمر علوي (``"run"``) أو مسار كامل
    (``"queue add"`` — تُؤخذ كلمته الأولى)؛ وأمر ليس في
    المخطط المعطى يرجع ``None`` حتى لو كان في ``GROUPS``
    (المجموعات مكتشفة عبر المخطط). اسم غير نصي أو فارغ
    يرجع ``None`` بلا استثناء.
    """
    if not isinstance(command, str):
        return None
    words = command.strip().split()
    if not words:
        return None
    name = words[0]
    if name not in _top_level_names(schema):
        return None
    for group, members in GROUPS.items():
        if name in members:
            return group
    return None


def commands_in_group(group, schema):
    """ارجع أوامر مجموعة الحاضرة في المخطط، بالترتيب.

    المجموعة المجهولة (أو غير النصية) ترجع ``[]`` بلا
    استثناء؛ والقائمة نسخة — تعديلها لا يغيّر ``GROUPS``.
    """
    if not isinstance(group, str) or group not in GROUPS:
        return []
    present = _top_level_names(schema)
    return [cmd for cmd in GROUPS[group] if cmd in present]
