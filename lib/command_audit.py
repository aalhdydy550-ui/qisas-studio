#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""تدقيق الأوامر الميتة — تقرير فقط، بلا حذف ولا إخفاء.

يحلّل أوامر help-ar ويبحث عن ذكر كل أمر (بحدود كلمة) في:
أجسام الكرونات (استخدام حي مجدول)، وثائق الاستوديو (عدا
المرجع المولّد commands-ar.md وhelp_ar نفسه)، واختبارات
الاستوديو. أمر بلا ذكر في أيٍّ منها مرشح للإخفاء/الدمج —
والقرار للمستخدم، فهذا التقرير لا يغيّر شيئًا.
"""
import glob
import os
import re

STUDIO_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORKSPACE_DIR = os.path.dirname(STUDIO_DIR)

CRON_GLOBS = (
    os.path.join(WORKSPACE_DIR, "goals", "*", "crons", "**", "*.md"),
    os.path.join(WORKSPACE_DIR, "cron.d", "**", "*.md"),
)
DOC_GLOBS = (
    os.path.join(STUDIO_DIR, "docs", "**", "*.md"),
    os.path.join(STUDIO_DIR, "README*.md"),
    os.path.join(STUDIO_DIR, "AGENTS.md"),
    os.path.join(STUDIO_DIR, "CHANGELOG.md"),
)
TEST_GLOBS = (os.path.join(STUDIO_DIR, "tests", "*.py"),)
# مرجع مولّد من help-ar — ذكره لا يعني استخدامًا.
DOC_EXCLUDE = {"commands-ar.md"}


def command_names():
    """أسماء الأوامر الأساسية الفريدة من help-ar (بلا أفعال فرعية)."""
    from lib.help_ar import COMMANDS
    seen = []
    for entry in COMMANDS:
        base = entry[0].split()[0]
        if base not in seen:
            seen.append(base)
    return seen


def _read_corpus(globs, exclude=()):
    texts = []
    for pattern in globs:
        for path in glob.glob(pattern, recursive=True):
            if os.path.basename(path) in exclude:
                continue
            try:
                with open(path, encoding="utf-8",
                          errors="replace") as fh:
                    texts.append(fh.read())
            except OSError:
                continue
    return "\n".join(texts), len(texts)


def audit(names=None, cron_text=None, doc_text=None, test_text=None):
    """عدّ ذكر كل أمر في الكرونات/الوثائق/الاختبارات وتصنيفه."""
    names = names if names is not None else command_names()
    if cron_text is None:
        cron_text, _ = _read_corpus(CRON_GLOBS)
    if doc_text is None:
        doc_text, _ = _read_corpus(DOC_GLOBS, exclude=DOC_EXCLUDE)
    if test_text is None:
        test_text, _ = _read_corpus(TEST_GLOBS)
    rows = []
    for name in names:
        pattern = re.compile(r"(?<![\w-])" + re.escape(name)
                             + r"(?![\w-])")
        cron_hits = len(pattern.findall(cron_text))
        doc_hits = len(pattern.findall(doc_text))
        test_hits = len(pattern.findall(test_text))
        if cron_hits:
            tier = "حي مجدول"
        elif doc_hits or test_hits:
            tier = "موثّق/مختبَر بلا جدولة"
        else:
            tier = "مرشح إخفاء/دمج"
        rows.append({"command": name, "cron": cron_hits,
                     "docs": doc_hits, "tests": test_hits,
                     "tier": tier})
    return rows


def format_audit(rows):
    total = len(rows)
    live = [r for r in rows if r["tier"] == "حي مجدول"]
    documented = [r for r in rows
                  if r["tier"] == "موثّق/مختبَر بلا جدولة"]
    candidates = [r for r in rows if r["tier"] == "مرشح إخفاء/دمج"]
    lines = [
        "تدقيق الأوامر — %d أمرًا: %d حي مجدول في الكرونات، "
        "%d موثّق/مختبَر بلا جدولة، %d مرشح إخفاء/دمج"
        % (total, len(live), len(documented), len(candidates)),
        "(تقرير فقط — لا حذف ولا إخفاء بلا قرار المستخدم)",
        "",
        "الأوامر الحية مجدولة (%d): %s"
        % (len(live), "، ".join(r["command"] for r in live)),
        "",
        "مرشحو الإخفاء/الدمج — بلا ذكر في كرونات أو وثائق أو "
        "اختبارات (%d):" % len(candidates),
    ]
    for r in candidates:
        lines.append("- %s" % r["command"])
    lines.append("")
    weakest = sorted(documented,
                       key=lambda r: (r["docs"] + r["tests"]))[:15]
    lines.append("الأضعف أثرًا (بلا جدولة وأقل ذكر في الوثائق/"
                 "الاختبارات) — أول مرشحين عند قرار إخفاء/دمج:")
    for r in weakest:
        lines.append("- %s (وثائق %d، اختبارات %d)"
                     % (r["command"], r["docs"], r["tests"]))
    lines.append("")
    lines.append("موثّقة/مختبَرة بلا جدولة (%d) — تُبقى ما لم "
                 "يقرر المستخدم غير ذلك:" % len(documented))
    for r in documented:
        lines.append("- %s (وثائق %d، اختبارات %d)"
                     % (r["command"], r["docs"], r["tests"]))
    return "\n".join(lines)
