#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""أخطاء وسائط عربية بدل رسائل argparse الإنجليزية الخام.

الاستخدام (توصيل المنسّق في studio.py):
    from lib.argparse_ar import ArabicArgumentParser
    ap = ArabicArgumentParser(prog="studio", ...)
    sub = ap.add_subparsers(dest="cmd", required=True,
                            parser_class=ArabicArgumentParser)

كل محلّل فرعي يرث الترجمة، فأي خطأ وسائط (أمر مجهول، وسيط
ناقص، قيمة غير رقمية…) يخرج بالعربية مع اقتراح «هل تقصد؟»
عند وجود مرشّح قريب، بدل جدار الإنجليزية الخام. رمز الخروج
يبقى 2 كما هو عرف argparse.

`help_summary`: إن ضُبط على المحلّل الجذري (نص ملخص مجموعات
من lib.help_ar.summary_text) فإن `--help` يطبع الملخص بدل
قائمة الأوامر الكاملة؛ والكامل يبقى متاحًا بـ`help-ar --all`.
"""
import argparse
import difflib
import re
import sys

HELP_HINT = "للمساعدة بالعربية: python3 studio.py help-ar"

# وسائط عالمية على الجذر فقط — توضع قبل اسم الأمر لا بعده.
GLOBAL_OPTIONS = ("--json", "--quiet", "--noncommercial")


def suggest(name, candidates, cutoff=0.55):
    """أقرب مرشّح لاسم مكتوب خطأً، أو None. بادئة صريحة تغلب."""
    name = (name or "").strip()
    # لا اقتراح عبثي: المرشّح المطابق للمدخل نفسه ليس اقتراحًا
    # (كان «--json» بعد الأمر يقترح «هل تقصد --json؟»).
    cands = [c for c in (candidates or []) if c and c != name]
    if not name or not cands:
        return None
    prefix = [c for c in cands
              if c.startswith(name) or name.startswith(c)]
    if len(prefix) == 1:
        return prefix[0]
    hits = difflib.get_close_matches(name, cands, n=1, cutoff=cutoff)
    return hits[0] if hits else None


def _choices_from(message):
    """استخرج قائمة الاختيارات من رسالة argparse إن وُجدت.

    صيغة الرسالة تختلف بين إصدارات بايثون: مقتبسة
    «(choose from 'daily', 'queue')» في إصدار، وبلا اقتباس
    «(choose from daily, queue)» في آخر (CI على أحدث 3.12
    أسقط الاقتراح كله لاعتماد الاقتباس وحده) — تُقبل الصيغتان.
    """
    m = re.search(r"\(choose from (.+)\)\s*$", message)
    if not m:
        return []
    quoted = re.findall(r"'([^']*)'", m.group(1))
    if quoted:
        return quoted
    return [c.strip() for c in m.group(1).split(",") if c.strip()]


def _global_option_example(option, argv):
    """مثال صحيح لوسيط عالمي وُضع بعد الأمر: يُنقل قبل الأمر.

    الأمر يُستخرج من argv (أول موضعيين متتاليين بعد وسائط
    الجذر، مثل «studio-ai quota»)؛ وبلا أمر معروف مثال عام.
    """
    tokens = list(argv or [])
    if option in tokens:
        tokens = tokens[:tokens.index(option)]
    command = []
    skip_next = False
    for token in tokens:
        if skip_next:
            skip_next = False
            continue
        if token == "--lang":
            skip_next = True
            continue
        if token.startswith("-"):
            if command:
                break
            continue
        command.append(token)
        if len(command) == 2:
            break
    return "python3 studio.py %s %s" % (
        option, " ".join(command) if command else "today")


def translate_error(message, known_options=None, argv=None):
    """ترجم رسالة خطأ argparse شائعة إلى عربية مفهومة + اقتراح.

    known_options: أسماء وسائط معروفة (مثل «--video») لاقتراح
    الأقرب عند وسيط مجهول؛ اختياري. argv: وسائط التشغيل
    لبناء مثال صحيح عند وسيط عالمي بعد الأمر. رسالة غير
    معروفة النمط ترجع بصياغة عربية عامة مع الأصل بين قوسين
    للتشخيص.
    """
    msg = (message or "").strip()

    # أمر/قيمة غير معروفة من قائمة اختيارات (الأمر الفرعي غالبًا).
    m = re.match(r"argument (?!--)(?:\S+: )?invalid choice: "
                 r"'([^']*)'", msg)
    if m:
        bad = m.group(1)
        near = suggest(bad, _choices_from(msg))
        text = "«%s» ليس أمرًا معروفًا." % bad
        if near:
            text += " هل تقصد «%s»؟" % near
        return text + " " + HELP_HINT

    # وسيط غير معروف.
    m = re.match(r"unrecognized arguments: (.+)$", msg)
    if m:
        bad = m.group(1).split()[0]
        if bad in GLOBAL_OPTIONS:
            return ("الوسيط %s عالمي ويوضع قبل الأمر لا بعده — "
                    "جرّب: %s"
                    % (bad, _global_option_example(bad, argv)))
        text = "وسيط غير معروف: %s." % bad
        near = suggest(bad, known_options)
        if near:
            text += " هل تقصد %s؟" % near
        return text + " " + HELP_HINT

    # وسيط مطلوب ناقص (يشمل غياب الأمر الفرعي نفسه: dest=cmd).
    m = re.match(r"the following arguments are required: (.+)$", msg)
    if m:
        missing = m.group(1).strip()
        if missing in ("cmd", "command"):
            return ("لم تُحدّد أمرًا. جرّب: python3 studio.py daily "
                    "--dry-run — أو " + HELP_HINT)
        return ("ينقص وسيط مطلوب: %s — أضفه ثم أعد المحاولة. %s"
                % (missing, HELP_HINT))

    # وسيط يحتاج قيمة بعده.
    m = re.match(r"argument (\S+): expected one argument$", msg)
    if m:
        return ("الوسيط %s يحتاج قيمة بعده (مثال: %s <قيمة>)."
                % (m.group(1), m.group(1)))

    # قيمة رقمية غير صالحة.
    m = re.match(r"argument (\S+): invalid (int|float) value: "
                 r"'([^']*)'$", msg)
    if m:
        kind = "رقمًا صحيحًا" if m.group(2) == "int" else "رقمًا"
        return ("قيمة %s يجب أن تكون %s (وصل: «%s»)."
                % (m.group(1), kind, m.group(3)))

    # قيمة خارج الاختيارات المسموحة لوسيط بعينه.
    m = re.match(r"argument (\S+): invalid choice: '([^']*)'", msg)
    if m:
        choices = _choices_from(msg)
        near = suggest(m.group(2), choices)
        text = ("قيمة %s «%s» غير مسموحة" % (m.group(1), m.group(2)))
        if choices:
            text += " — المسموح: %s" % "، ".join(choices)
        if near:
            text += ". هل تقصد «%s»؟" % near
        return text + "."

    # اختصار وسيط ملتبس.
    m = re.match(r"ambiguous option: (\S+) could match (.+)$", msg)
    if m:
        return ("الوسيط %s ملتبس — قد يعني: %s. اكتبه كاملًا."
                % (m.group(1), m.group(2)))

    # عدد وسائط موضعية زائد/ناقص.
    m = re.match(r"argument (\S+): expected (at most|at least) "
                 r"(\d+) argument", msg)
    if m:
        bound = "على الأكثر" if m.group(2) == "at most" else "على الأقل"
        return ("الوسيط %s يقبل %s %s قيمة. %s"
                % (m.group(1), bound, m.group(3), HELP_HINT))

    # نمط غير معروف: عربي عام + الأصل للتشخيص (لا خام وحده).
    return "خطأ في الوسائط (%s). %s" % (msg, HELP_HINT)


class ArabicArgumentParser(argparse.ArgumentParser):
    """ArgumentParser يطبع أخطاءه بالعربية ويخرج بـ2 كالمعتاد.

    help_summary: نص اختياري يُطبع عند --help بدل القائمة
    الكاملة (ملخص المجموعات) — يُضبط على الجذر فقط.
    """

    help_summary = None

    def format_usage(self):
        return super().format_usage().replace(
            "usage:", "الاستخدام:", 1)

    def format_help(self):
        if self.help_summary:
            return self.help_summary
        return super().format_help().replace(
            "usage:", "الاستخدام:", 1)

    def error(self, message):
        known = []
        for action in self._actions:
            known.extend(action.option_strings)
        # بلا جدار استخدام: سطر خطأ عربي قصير واحد (الاستخدام
        # الكامل في --help/help-ar) — جدار الـ189 أمرًا كان
        # يبتلع الرسالة نفسها.
        self.exit(2, "خطأ: %s\n" % translate_error(
            message, known_options=known, argv=sys.argv[1:]))
