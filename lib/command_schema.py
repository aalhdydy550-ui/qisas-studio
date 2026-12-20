#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""مصدّر مخطط أوامر آلي (جولة CLI-Anything، المرحلة 2).

يبني مخطط JSON للأوامر من أي محلل ``argparse`` — بلا استيراد
``studio.py`` وبلا أي اعتماد على تعريفاته: يقرأ أفعال المحلل
(``parser._actions``) مباشرة، فيطابق المخطط المصدَّر المحلل
حرفيًا، بما فيه الأوامر المجمّعة المتداخلة (مثل
``approval``/``team``/``usage``/``models``/``keys``/``routines``/
``round-pack`` — و``usage caps`` المتداخلة مرتين).

شكل المخطط::

    {
      "version": "0.1.63",
      "rootArgs": [...],        # رايات الجذر (--json/--quiet/--lang/...)
      "commands": [...],        # أوامر المستوى الأعلى
      "exitCodes": {...},       # نسخة من lib.cli_output.EXIT_CODES
    }

كل أمر::

    {"name": "doctor", "help": "...", "args": [...],
     "subcommands": [...]}      # [] للأمر الورقة

كل وسيط::

    {"name": "--json", "flags": ["--json"], "dest": "json",
     "type": "bool", "action": "store_true", "default": False,
     "choices": None, "nargs": None, "help": "...",
     "required": False, "positional": False}

قرارات التمثيل (موثقة هنا لأنها جزء من العقد):

- الوسيط الموضعي (مثل ``file`` في ``team apply``): ``flags``
  قائمة فارغة، و``name`` هو اسمه (``dest``)، و``positional``
  ``True``؛ أما الاختياري فـ``name`` أطول راية فيه (``--json``)
  و``flags`` كل راياته، و``positional`` ``False``.
- الافتراضي ``argparse.SUPPRESS`` (مثل ``--json`` في ``doctor``
  حتى لا يمحو راية الجذر): يُمثَّل بالسلسلة ``"SUPPRESS"`` —
  JSON لا يحمل قيمة الحارس نفسها، وهذه السلسلة لا تظهر
  افتراضيًا لأي وسيط في الاستوديو. (أما فعلا ``help``/
  ``version`` فبلا قيمة أصلًا، فافتراضيهما الداخلي SUPPRESS
  لا معنى له ويُمثَّل ``None``.)
- ``type``: اسم النوع الفعّال — ``"str"`` عند غياب ``type``
  (افتراضي argparse)، و``"bool"`` لـ``store_true``/``store_false``
  (بلا قيمة)، و``None`` لأفعال بلا قيمة إطلاقًا (``help``/
  ``version``)؛ و``action`` يحمل اسم فعل argparse
  (``store``/``store_true``/``append``/``version``/``help``/...).
- رايات الجذر (``--json``/``--quiet``/``--lang``/
  ``--noncommercial``/``--version``) لا تنتمي لأي أمر، فتُصدَّر
  في ``rootArgs`` في المستوى الأعلى — مرة واحدة فقط — بدل
  تكرارها في كل أمر.
- راية ``--help`` التلقائية من argparse وسيط حقيقي يقبله
  المحلل، فتظهر في كل أمر كما في المحلل حرفيًا.
- ``exitCodes`` نسخة (لا مرجع) من ``lib.cli_output.EXIT_CODES``
  بأسمائها: ok/failure/bad_cli/needs_human/login_timeout/
  forbidden/busy/not_found/data_error/interrupted.

من الصفر بالكامل — بلا كود منسوخ من أي مستودع.
"""
import argparse
import json
import re

try:
    from lib.cli_output import EXIT_CODES
except ImportError:  # استخدام مستقل بلا حزمة lib
    from cli_output import EXIT_CODES


def _action_name(action):
    """اسم فعل argparse بصيغة snake_case (``store_true``، ``append``...)."""
    name = type(action).__name__
    if name.startswith("_"):
        name = name[1:]
    if name.endswith("Action"):
        name = name[:-len("Action")]
    name = re.sub(r"(?<!^)(?=[A-Z])", "_", name).lower()
    if name == "store_const":
        return "store_const"
    if name == "sub_parsers":
        return "subparsers"
    return name


def _jsonable(value):
    """حوّل قيمة افتراضية/اختيار إلى قيمة صالحة لـJSON.

    القيم الأولية تُعاد كما هي؛ والقوائم/الصفوف تُحوَّل عنصريًا؛
    و``argparse.SUPPRESS`` يُمثَّل بالسلسلة ``"SUPPRESS"``؛ وأي
    قيمة أخرى غير أولية تُحوَّل إلى نصها.
    """
    if value is argparse.SUPPRESS:
        return "SUPPRESS"
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, (list, tuple)):
        return [_jsonable(item) for item in value]
    return str(value)


def _type_name(action):
    """اسم النوع الفعّال للوسيط، أو None لأفعال بلا قيمة."""
    kind = _action_name(action)
    if kind in ("store_true", "store_false"):
        return "bool"
    if kind in ("help", "version"):
        return None
    if kind in ("store_const", "append_const"):
        const = getattr(action, "const", None)
        return type(const).__name__ if const is not None else "str"
    type_ = getattr(action, "type", None)
    if type_ is None:
        return "str"
    return getattr(type_, "__name__", str(type_))


def _arg_entry(action):
    """مثّل فعل argparse واحدًا كقاموس وسيط في المخطط."""
    option_strings = list(getattr(action, "option_strings", []) or [])
    positional = not option_strings
    if positional:
        name = action.dest
    else:
        name = max(option_strings, key=len)
    choices = getattr(action, "choices", None)
    if choices is not None:
        try:
            choices = [_jsonable(choice) for choice in choices]
        except TypeError:
            choices = [_jsonable(choice) for choice in list(choices)]
    # فعلا help/version بلا قيمة أصلًا: افتراضي argparse الداخلي
    # (SUPPRESS) لا معنى له للمستخدم، فيُمثَّل None.
    kind = _action_name(action)
    default = (None if kind in ("help", "version")
               else _jsonable(getattr(action, "default", None)))
    return {
        "name": name,
        "flags": option_strings,
        "dest": action.dest,
        "type": _type_name(action),
        "action": _action_name(action),
        "default": default,
        "choices": choices,
        "nargs": getattr(action, "nargs", None),
        "help": action.help or "",
        "required": bool(getattr(action, "required", False)),
        "positional": positional,
    }


def _subparsers_action(parser):
    """ارجع فعل subparsers في محلل، أو None إن لم يوجد."""
    for action in parser._actions:
        if isinstance(action, argparse._SubParsersAction):
            return action
    return None


def _command_entry(name, help_text, subparser):
    """مثّل أمرًا فرعيًا (مع أوامره الفرعية المتداخلة تكراريًا)."""
    entry = {
        "name": name,
        "help": help_text or "",
        "args": [],
        "subcommands": [],
    }
    nested = _subparsers_action(subparser)
    seen = set()
    for action in subparser._actions:
        if isinstance(action, argparse._SubParsersAction):
            continue
        entry["args"].append(_arg_entry(action))
    if nested is not None:
        helps = {}
        for choice_action in nested._choices_actions:
            helps.setdefault(choice_action.dest, choice_action.help or "")
        for sub_name, sub in nested.choices.items():
            if id(sub) in seen:
                continue  # اسم مستعار لنفس المحلل — مرة واحدة فقط
            seen.add(id(sub))
            entry["subcommands"].append(
                _command_entry(sub_name, helps.get(sub_name, ""), sub))
    return entry


def export_schema(parser, version):
    """صدّر مخطط أوامر محلل ``argparse`` كقاموس.

    ``parser`` محلل argparse (عادة محلل الجذر من ``main()``)؛
    و``version`` سلسلة إصدار الاستوديو (مثل ``"0.1.63"``).
    يرفع ``TypeError`` إن لم يكن ``parser`` محلل argparse.
    """
    if not isinstance(parser, argparse.ArgumentParser):
        raise TypeError("parser must be an argparse.ArgumentParser")
    schema = {
        "version": version,
        "rootArgs": [],
        "commands": [],
        "exitCodes": dict(EXIT_CODES),
    }
    root_sub = _subparsers_action(parser)
    for action in parser._actions:
        if isinstance(action, argparse._SubParsersAction):
            continue
        schema["rootArgs"].append(_arg_entry(action))
    if root_sub is not None:
        helps = {}
        for choice_action in root_sub._choices_actions:
            helps.setdefault(choice_action.dest, choice_action.help or "")
        seen = set()
        for name, sub in root_sub.choices.items():
            if id(sub) in seen:
                continue  # اسم مستعار — مرة واحدة فقط
            seen.add(id(sub))
            schema["commands"].append(
                _command_entry(name, helps.get(name, ""), sub))
    return schema


def schema_to_json(parser, version):
    """صدّر مخطط أوامر محلل ``argparse`` كسلسلة JSON.

    ``ensure_ascii=False`` فيبقى النص العربي (وغيره) كما هو
    بلا هروب ``\\uXXXX``، و``indent=2`` لقراءة بشرية.
    """
    return json.dumps(export_schema(parser, version),
                      ensure_ascii=False, indent=2, allow_nan=False)
