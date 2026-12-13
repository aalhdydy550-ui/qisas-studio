#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""واجهة ويب محلية للاستوديو — صفحة HTML واحدة تُفتح كملف.

قراءة فقط وبلا خادم دائم وبلا شبكة خارجية: تُولَّد الصفحة
بسكربت ``scripts/local_dashboard.py`` من حالة الشجرة المحلية
(النسخة، عدد الأوامر من help-ar، عدد الاختبارات بعدّ ساكن،
آخر لقطة أرقام metrics-board من سجلها المحلي وتيك توك من
سجله اليومي إن توفرا، وروابط تقارير محلية نسبية). لا استدعاء
شبكة ولا كتابة إلا ملف الصفحة نفسه عند التوليد الصريح.
"""
import ast
import html
import os
import re
from datetime import datetime

STUDIO_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORKSPACE_DIR = os.path.dirname(STUDIO_DIR)
DEFAULT_OUT = os.path.join(STUDIO_DIR, "dashboard.html")


def _version(studio_dir):
    try:
        with open(os.path.join(studio_dir, "studio.py"),
                  encoding="utf-8") as fh:
            match = re.search(r'^VERSION\s*=\s*"([^"]+)"',
                              fh.read(), re.M)
        return match.group(1) if match else "غير متاحة"
    except OSError:
        return "غير متاحة"


def _commands_count():
    try:
        from lib import help_ar
        return len([c for c in help_ar.COMMANDS if " " not in c[0]])
    except Exception:
        return None


def _tests_count(studio_dir):
    """عدّ ساكن رسمي للاختبارات (نفس عدّاد مزامنة الوثائق).

    العدّ الساذج لطرق test* يفوّت الطرق الموروثة فينقص الرقم
    عن الرسمي؛ نعيد استخدام count_tests_static من سكربت
    المزامنة حتى يطابق الرقمان دائمًا.
    """
    try:
        import importlib.util
        path = os.path.join(studio_dir, "scripts",
                            "sync_doc_numbers.py")
        spec = importlib.util.spec_from_file_location(
            "_sync_doc_numbers", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        total, _studio = module.count_tests_static(
            os.path.join(studio_dir, "tests"))
        return total
    except Exception:
        pass
    # بديل ساذج لشجرة اصطناعية بلا سكربت مزامنة (اختبارات).
    total = 0
    tests_dir = os.path.join(studio_dir, "tests")
    try:
        names = sorted(os.listdir(tests_dir))
    except OSError:
        return None
    for name in names:
        if not (name.startswith("test_") and name.endswith(".py")):
            continue
        try:
            with open(os.path.join(tests_dir, name),
                      encoding="utf-8") as fh:
                tree = ast.parse(fh.read())
        except (OSError, SyntaxError):
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                total += sum(
                    1 for item in node.body
                    if isinstance(item, (ast.FunctionDef,
                                         ast.AsyncFunctionDef))
                    and item.name.startswith("test"))
    return total


def _metrics_lines():
    """آخر أرقام محلية فقط — سجل metrics-board وتيك توك اليومي."""
    lines = []
    try:
        from lib import metrics_board as mb
        history = mb.load_history()
        if history:
            snap = history[-1]
            lines.append(
                "آخر لقطة metrics-board (%s): مشاهدات فيسبوك 7 أيام "
                "%s، وسيط مشاهدات يوتيوب %s"
                % (snap.get("date", "؟"),
                   snap.get("facebook_views_7d", "غير متاح"),
                   snap.get("youtube_median_views", "غير متاح")))
        else:
            lines.append("metrics-board: لا لقطة محلية بعد "
                         "(تُبنى من عرض اللوحة اليومي).")
        tiktok = mb.tiktok_section()
        if tiktok.get("available"):
            lines.append("تيك توك (سجل %s): %s متابعًا، %s إعجابًا"
                         % (tiktok.get("date", "؟"),
                            tiktok.get("followers", "؟"),
                            tiktok.get("likes", "؟")))
        quota = mb.quota_status()
        lines.append("حصة يوتيوب اليوم: %s/%s وحدة"
                     % (quota.get("used_today", "؟"),
                        quota.get("cap", "؟")))
    except Exception as exc:  # اللوحة لا تنهار لغياب مصدر
        lines.append("الأرقام غير متاحة محليًا: %s" % exc)
    return lines


def _report_links(workspace_dir, out_dir):
    """روابط نسبية لأحدث تقارير studio-work (حتى 12)."""
    work = os.path.join(workspace_dir, "studio-work")
    found = []
    try:
        for name in sorted(os.listdir(work)):
            report = os.path.join(work, name, "REPORT-AR.md")
            if os.path.isfile(report):
                found.append((os.path.getmtime(report), name, report))
    except OSError:
        return []
    found.sort(reverse=True)
    links = []
    for _mtime, name, path in found[:12]:
        rel = os.path.relpath(path, out_dir)
        links.append((name, rel))
    return links


def collect_status(studio_dir=None, workspace_dir=None,
                   out_path=None, now=None):
    studio_dir = studio_dir or STUDIO_DIR
    workspace_dir = workspace_dir or WORKSPACE_DIR
    out_path = out_path or DEFAULT_OUT
    return {
        "generated_at": (now or datetime.now()).strftime(
            "%Y-%m-%d %H:%M"),
        "version": _version(studio_dir),
        "commands": _commands_count(),
        "tests": _tests_count(studio_dir),
        "metrics": _metrics_lines(),
        "reports": _report_links(
            workspace_dir, os.path.dirname(os.path.abspath(out_path))),
    }


def render_html(status):
    esc = html.escape
    metrics = "\n".join("<li>%s</li>" % esc(str(line))
                        for line in status["metrics"])
    reports = "\n".join(
        '<li><a href="%s">%s</a></li>' % (esc(rel, quote=True),
                                          esc(name))
        for name, rel in status["reports"]) or "<li>لا تقارير</li>"
    commands = status["commands"]
    tests = status["tests"]
    return ("""<!DOCTYPE html>
<!-- Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui) -->
<!-- Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE. -->
<!-- Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md. -->
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<title>لوحة qisas-studio المحلية</title>
<style>
body{font-family:system-ui,sans-serif;margin:2rem;background:#111;color:#eee}
.card{background:#1c1c22;border:1px solid #333;border-radius:12px;
padding:1rem 1.25rem;margin:1rem 0}
.big{font-size:2rem;font-weight:700}
a{color:#8ab4ff}
</style>
</head>
<body>
<h1>لوحة qisas-studio المحلية</h1>
<p>وُلّدت __GENERATED__ — قراءة فقط، بلا خادم وبلا شبكة خارجية.
أعد توليدها بـ <code>python3 scripts/local_dashboard.py</code>.</p>
<div class="card"><div>النسخة</div><div class="big">v__VERSION__</div></div>
<div class="card"><div>الأوامر</div><div class="big">__COMMANDS__</div></div>
<div class="card"><div>الاختبارات (عدّ ساكن)</div>
<div class="big">__TESTS__</div></div>
<div class="card"><h2>آخر الأرقام المحلية</h2><ul>
__METRICS__
</ul></div>
<div class="card"><h2>أحدث التقارير</h2><ul>
__REPORTS__
</ul></div>
</body>
</html>
""".replace("__GENERATED__", esc(status["generated_at"]))
        .replace("__VERSION__", esc(str(status["version"])))
        .replace("__COMMANDS__",
                 "غير متاح" if commands is None else str(commands))
        .replace("__TESTS__",
                 "غير متاح" if tests is None else str(tests))
        .replace("__METRICS__", metrics)
        .replace("__REPORTS__", reports))


def generate(out_path=None, studio_dir=None, workspace_dir=None,
             now=None):
    """ولّد الصفحة وارجع (المسار، الحالة)."""
    out_path = os.path.abspath(out_path or DEFAULT_OUT)
    status = collect_status(studio_dir, workspace_dir, out_path, now)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write(render_html(status))
    return out_path, status
