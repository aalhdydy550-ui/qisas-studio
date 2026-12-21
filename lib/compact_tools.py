#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""تعليمات أدوات مضغوطة + اكتشاف حسب الطلب (نمط Compact).

من مسح MCP-SuperAssistant-G (``~/workspace/studio-work/
mcp-superassistant-g-survey/REPORT-AR.md``، §3 بند 2)، من
الصفر — بلا سطر منقول من المستودع الممسوح:

- ``compact_instructions``: يرسل الأدوات الأساسية فقط
  (اسم الأمر + سطر مساعدة واحد + المعاملات الإلزامية
  فقط)، بلا معاملات اختيارية وبلا أوصاف مطوّلة — اقتصاد
  سياق للنماذج المجانية في ``model_router`` وعند توجيه
  الوكلاء الفرعيين.
- ``describe_tool`` / ``list_tool_names``: اكتشاف حسب
  الطلب — التفصيل الكامل لأداة واحدة فقط عند طلبها،
  وباقي الأدوات تُكتشف بأسمائها بلا تفاصيل.

معيار «الأساسية» (``DEFAULT_CORE``): دورة الإنتاج اليومية
حسب ``AGENTS.md`` §8 — كتابة (``script``) ← تحقق
(``check``) ← تجهيز أصول (``produce``) ← تجميع
(``assemble``) ← نشر (``publish``) — زائد فحص البيئة
(``doctor``، بوابة قبل أي إنفاق) وزائد خط الإنتاج الكامل
(``run``) وتنسيق اليوم الواحد (``daily``). الترتيب ترتيب
خط الإنتاج لا الأبجدية. تظهر فقط الأوامر الحاضرة في
المخطط المعطى؛ وغياب أمر أساسي من مخطط أقدم لا يكسر
المولّد. القائمة قابلة للتجاوز بمعامل ``core``.

مصدر المواصفات: مخطط ``lib.command_schema.export_schema``
لمحلل ``argparse`` — يُمرَّر المحلل صراحةً عادةً. وبلا
محلل تُؤخذ المواصفات من أمر ``studio.py schema`` للقراءة
فقط (هو نفسه يستدعي ``export_schema`` ويطبع JSON) عبر
عملية فرعية بلا شبكة وبلا كتابة؛ فالمحلل يُبنى داخل
``main()`` في ``studio.py`` بلا دالة مصنع مكشوفة، ولا
سبيل لاستخراجه بلا تشغيل أمر القراءة هذا. وتُثبَّت لغة
المساعدة على العربية في العملية الفرعية (``LANG``/
``LANGUAGE``) لأن ``main()`` يحسم اللغة من البيئة،
فيبقى المخرج حتميًا مهما كانت بيئة المتصل.

الهوية: مسار الأداة مفصول بمسافات (``"usage caps"``،
``"queue add"``) — كما في ``lib.command_groups.group_of``.
الحتمية: نفس المدخل يعطي نفس المخرج — بلا عشوائية وبلا
شبكة وبلا قراءة ملفات خارج مواصفات الأوامر.

من الصفر بالكامل — بلا كود منسوخ من أي مستودع.
"""
import argparse
import json
import os
import subprocess
import sys

try:
    from lib.command_schema import export_schema
except ImportError:  # استخدام مستقل بلا حزمة lib
    from command_schema import export_schema

__all__ = [
    "DEFAULT_CORE",
    "CompactToolsError",
    "UnknownToolError",
    "compact_instructions",
    "describe_tool",
    "list_tool_names",
]

# الأدوات الأساسية — دورة الإنتاج اليومية (انظر docstring
# الوحدة لمعيار الاختيار) بترتيب خط الإنتاج.
DEFAULT_CORE = (
    "script",
    "check",
    "produce",
    "assemble",
    "publish",
    "doctor",
    "run",
    "daily",
)


class CompactToolsError(Exception):
    """خطأ مولّد التعليمات المضغوطة — رسالته عربية دائمًا."""


class UnknownToolError(CompactToolsError):
    """أداة غير معروفة — لا تخمين، بل خطأ واضح."""


def _studio_schema():
    """مخطط أوامر الاستوديو عبر أمر ``studio.py schema``.

    عملية فرعية للقراءة فقط (الأمر نفسه في
    ``_READONLY_COMMANDS`` في ``studio.py``: يبني المحلل
    ويطبع JSON بلا استرداد بيئة)؛ وتُثبَّت لغة المساعدة
    على العربية لحتمية المخرج. فشل التشغيل أو تحليل
    JSON ← ``CompactToolsError`` عربي.
    """
    studio_dir = os.path.dirname(os.path.dirname(
        os.path.abspath(__file__)))
    studio_py = os.path.join(studio_dir, "studio.py")
    env = dict(os.environ)
    env["LANG"] = "ar_EG.UTF-8"
    env["LANGUAGE"] = "ar"
    try:
        proc = subprocess.run(
            [sys.executable, studio_py, "schema"],
            cwd=studio_dir, env=env, capture_output=True,
            text=True, errors="replace", timeout=120)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise CompactToolsError(
            "تعذّر بناء مخطط أوامر الاستوديو (أمر schema): %s"
            % exc)
    if proc.returncode != 0:
        raise CompactToolsError(
            "أمر schema خرج برمز %d: %s"
            % (proc.returncode,
               (proc.stderr or "").strip()[:200]))
    try:
        schema = json.loads(proc.stdout)
    except ValueError as exc:
        raise CompactToolsError(
            "مخرج أمر schema ليس JSON صالحًا: %s" % exc)
    if not isinstance(schema, dict):
        raise CompactToolsError(
            "مخطط أوامر الاستوديو ليس قاموسًا")
    return schema


def _schema(parser):
    """مخطط الأوامر: من محلل معطى، أو من ``studio.py``.

    المحلل غير ``argparse.ArgumentParser`` ← ``TypeError``
    (كما في ``export_schema``).
    """
    if parser is None:
        return _studio_schema()
    if not isinstance(parser, argparse.ArgumentParser):
        raise TypeError("parser must be an argparse.ArgumentParser")
    return export_schema(parser, "0")


def _first_line(text):
    """سطر المساعدة الأول مضغوط المسافات، أو ``""``."""
    if not isinstance(text, str):
        return ""
    first = text.splitlines()[0] if text.splitlines() else ""
    return " ".join(first.split())


def _flatten(commands, prefix=""):
    """سطّح المخطط إلى ``{مسار الأداة: مدخل الأمر}``.

    ترتيب المخطط محفوظ (الأب قبل أوامره الفرعية)؛ والمسار
    مفصول بمسافات (``"usage caps"``).
    """
    flat = {}
    for entry in commands or []:
        if not isinstance(entry, dict):
            continue
        name = entry.get("name") or ""
        if not name:
            continue
        path = (prefix + " " + name).strip()
        flat[path] = entry
        flat.update(_flatten(entry.get("subcommands") or [],
                             prefix=path))
    return flat


def _tools(parser=None):
    """كل الأدوات كقاموس مسطّح ``{المسار: المدخل}``."""
    schema = _schema(parser)
    if not isinstance(schema, dict):
        raise TypeError("schema must be a dict from export_schema")
    return _flatten(schema.get("commands") or [])


def _required_args(entry):
    """المعاملات الإلزامية فقط لمدخل أمر، بترتيب المخطط."""
    return [arg for arg in entry.get("args") or []
            if isinstance(arg, dict) and arg.get("required")]


def _arg_usage(arg):
    """صياغة موجزة لوسيط: الاسم + النوع (+ الخيارات)."""
    name = arg.get("name") or ""
    type_name = arg.get("type") or "str"
    choices = arg.get("choices")
    if choices:
        rendered = "<%s>" % "|".join(str(c) for c in choices)
    elif type_name == "bool":
        rendered = ""
    else:
        rendered = "<%s>" % type_name
    nargs = arg.get("nargs")
    if nargs in ("+", "*") and rendered:
        rendered = rendered[:-1] + "...>"
    return (name + " " + rendered).strip()


def _arg_detail(arg):
    """سطر تفصيل كامل لوسيط واحد (لـ``describe_tool``)."""
    flags = arg.get("flags") or []
    name = arg.get("name") or ""
    if flags:
        shown = ", ".join(flags)
    else:
        shown = name
    type_name = arg.get("type")
    parts = [shown]
    if type_name:
        parts.append("[%s]" % type_name)
    parts.append("(إلزامي)" if arg.get("required")
                 else "(اختياري)")
    choices = arg.get("choices")
    if choices:
        parts.append("خيارات: %s"
                     % ", ".join(str(c) for c in choices))
    default = arg.get("default")
    if default is not None and default != "SUPPRESS":
        parts.append("افتراضي: %s" % default)
    help_text = _first_line(arg.get("help") or "")
    line = " ".join(parts)
    if help_text:
        line += " — %s" % help_text
    return "  " + line


def compact_instructions(parser=None, core=None):
    """تعليمات مضغوطة: الأدوات الأساسية فقط.

    ``parser`` محلل argparse (None = مخطط ``studio.py``)؛
    و``core`` قائمة أسماء أساسية بديلة (None = القائمة
    الافتراضية ``DEFAULT_CORE``). كل أداة أساسية حاضرة
    في المخطط: سطر ``الاسم — سطر مساعدة واحد``، ثم سطر
    المعاملات الإلزامية فقط إن وجدت — بلا اختيارية وبلا
    أوصاف مطوّلة. أداة أساسية غائبة من المخطط تُتخطّى
    بصمت. يرجع نصًا واحدًا حتميًا.
    """
    wanted = DEFAULT_CORE if core is None else tuple(core)
    tools = _tools(parser)
    lines = ["# أدوات studio (مضغوطة — الأساسية فقط)"]
    for name in wanted:
        entry = tools.get(name)
        if entry is None:
            continue
        help_text = _first_line(entry.get("help") or "")
        head = name if not help_text else "%s — %s" % (name,
                                                       help_text)
        lines.append(head)
        required = _required_args(entry)
        if required:
            lines.append("  إلزامي: %s"
                         % ", ".join(_arg_usage(arg)
                                     for arg in required))
    lines.append("للأدوات الأخرى: list_tool_names() ثم "
                 "describe_tool(name).")
    return "\n".join(lines)


def describe_tool(name, parser=None):
    """التفصيل الكامل لأداة واحدة فقط (اكتشاف حسب الطلب).

    ``name`` مسار الأداة (``"doctor"`` أو ``"usage caps"``).
    يرجع: الاسم + الوصف الكامل + كل المعاملات (إلزامي/
    اختياري، النوع، الخيارات، الافتراضي، الوصف) + الأوامر
    الفرعية بأوصافها. أداة مجهولة أو اسم غير نصي/فارغ ←
    ``UnknownToolError`` — بلا تخمين.
    """
    if not isinstance(name, str) or not name.strip():
        raise UnknownToolError(
            "اسم أداة غير صالح — استخدم list_tool_names() لعرض "
            "الأدوات المتاحة")
    key = " ".join(name.strip().split())
    tools = _tools(parser)
    entry = tools.get(key)
    if entry is None:
        raise UnknownToolError(
            "أداة غير معروفة: %s — استخدم list_tool_names() "
            "لعرض الأدوات المتاحة" % key)
    lines = ["أداة: %s" % key]
    help_text = " ".join((entry.get("help") or "").split())
    if help_text:
        lines.append("الوصف: %s" % help_text)
    args = [arg for arg in entry.get("args") or []
            if isinstance(arg, dict)
            and arg.get("action") not in ("help", "version")]
    if args:
        lines.append("المعاملات:")
        lines.extend(_arg_detail(arg) for arg in args)
    else:
        lines.append("المعاملات: بلا معاملات")
    subs = entry.get("subcommands") or []
    if subs:
        lines.append("الأوامر الفرعية:")
        for sub in subs:
            sub_help = _first_line(sub.get("help") or "")
            lines.append("  %s%s" % (
                sub.get("name") or "",
                (" — %s" % sub_help) if sub_help else ""))
    return "\n".join(lines)


def list_tool_names(parser=None):
    """أسماء كل الأدوات بلا تفاصيل، بترتيب المخطط.

    المسارات مفصولة بمسافات (``"usage caps"``)؛ والأب قبل
    أوامره الفرعية. يرجع قائمة جديدة في كل استدعاء.
    """
    return list(_tools(parser).keys())
