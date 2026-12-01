#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""مزامنة أرقام الوثائق مع الواقع الحيّ — مصدر واحد للحقيقة.

يحسب الأرقام الأربعة حيًا من الشجرة (بلا تشغيل اختبارات) ويحدّث
مواضع «الأحدث/الحالي» فقط في README.md وREADME-AR.md
وdocs/getting-started.md وdocs/getting-started-en.md.

طريقة العدّ لكل رقم (موثّقة هنا لأنها عقدة السكربت):
- النسخة: سطر ``VERSION = "..."`` في studio.py.
- الأوامر: أطول قائمة أقواس ``{...}`` في مخرجات
  ``python3 studio.py --help`` — وهي قائمة الأوامر العلوية كما عدّها
  تقييم المستخدم الجديد (ن2) — وعددها عدد العناصر المفصولة بفواصل.
- الاختبارات: اكتشاف unittest دون تشغيل
  (``TestLoader().discover("tests")`` وعدّ الحالات) + اكتشاف
  ``tests/test_studio.py`` وحده بالنمط نفسه. **كل** العمليات الفرعية
  للسكربت (``--help`` واكتشاف الاختبارات و``doctor --json``) تجري
  **بلا** ``PYTHONNOUSERSITE`` — مطابقةً لـCI
  (``env -u PYTHONNOUSERSITE python -m unittest discover -s tests``) —
  لأن بيئة الوكيل تضبط ``PYTHONNOUSERSITE=1`` فيخفي حزم ``~/.local``
  (anyio/mcp) فيفشل استيراد ``test_studio.py`` ويُعدّ اختبارًا واحدًا
  بدل 117، ويهبط العدّ الكلي إلى 4910 بدل الرقم الصحيح. أي وحدة
  اختبار يفشل استيرادها توقف السكربت بخطأ بدل كتابة رقم ناقص.
- فحوصات doctor: طول قائمة ``checks`` في
  ``python3 studio.py doctor --json``.
- تاريخ «الأحدث»: من CHANGELOG.md — سطر ``## <النسخة> — YYYY-MM-DD``؛
  إن غاب التاريخ يُبقي السكربت التاريخ المكتوب في الوثيقة ولا يخترع
  تاريخًا.

ما لا يمسّه السكربت إطلاقًا: الأرقام التاريخية — أقسام الجولات
السابقة (مثل ``## Highlights (v0.1.67)`` أو ``### أوامر جولة
Ibrahim (0.1.67)`` أو سطور سجل التغييرات ``- **0.1.67** — ...``) —
لأن أنماط الاستبدال مثبّتة على سياق «الحالي» لا على الرقم وحده.

الاستخدام:
  python3 scripts/sync_doc_numbers.py --check   # جاف (افتراضي):
                                                # يطبع ما سيتغيّر
                                                # ويخرج 1 عند أي انحراف
  python3 scripts/sync_doc_numbers.py --write   # يكتب فعليًا
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STUDIO_PY = ROOT / "studio.py"
CHANGELOG = ROOT / "CHANGELOG.md"

FILES = [
    ROOT / "README.md",
    ROOT / "README-AR.md",
    ROOT / "docs" / "getting-started.md",
    ROOT / "docs" / "getting-started-en.md",
]

_COUNT_SNIPPET = (
    "import json, unittest\n"
    "loader = unittest.TestLoader()\n"
    "suite = loader.discover('tests')\n"
    "single = loader.discover('tests', pattern='test_studio.py')\n"
    "def _walk(s):\n"
    "    for t in s:\n"
    "        if hasattr(t, '_tests'):\n"
    "            yield from _walk(t)\n"
    "        else:\n"
    "            yield t\n"
    "failed = [str(t) for t in _walk(suite)\n"
    "          if t.__class__.__name__ == '_FailedTest']\n"
    "print(json.dumps({'total': suite.countTestCases(),\n"
    "                  'test_studio': single.countTestCases(),\n"
    "                  'failed': failed}))\n"
)


def _clean_env(env=None):
    """بيئة عمليات فرعية بلا PYTHONNOUSERSITE (مطابقة CI) — انظر docstring."""
    cleaned = dict(os.environ if env is None else env)
    cleaned.pop("PYTHONNOUSERSITE", None)
    return cleaned


def _run(cmd, env=None, timeout=300):
    proc = subprocess.run(
        cmd, capture_output=True, text=True, cwd=ROOT,
        env=_clean_env(env), timeout=timeout,
    )
    if proc.returncode != 0:
        raise RuntimeError(
            "فشل الأمر %s (خروج %d):\n%s"
            % (" ".join(cmd), proc.returncode, proc.stderr.strip()[:2000])
        )
    return proc.stdout


def collect_numbers():
    """يحسب الأرقام الأربعة حيًا من الشجرة."""
    version_match = re.search(
        r'^VERSION\s*=\s*"([^"]+)"', STUDIO_PY.read_text(encoding="utf-8"),
        re.MULTILINE,
    )
    if not version_match:
        raise RuntimeError("لم يُعثر على سطر VERSION = في studio.py")
    version = version_match.group(1)

    help_text = _run([sys.executable, "studio.py", "--help"], timeout=60)
    groups = re.findall(r"\{([^{}]+)\}", help_text)
    command_groups = [
        [item.strip() for item in group.split(",") if item.strip()]
        for group in groups
    ]
    command_groups = [
        items for items in command_groups
        if items and all(re.fullmatch(r"[a-z][a-z0-9_-]*", item) for item in items)
    ]
    if not command_groups:
        raise RuntimeError("لم يُعثر على قائمة أوامر في مخرجات --help")
    commands = max(len(items) for items in command_groups)
    if commands < 100:
        raise RuntimeError("عدد أوامر غير معقول من --help: %d" % commands)

    counts_text = _run(
        [sys.executable, "-c", _COUNT_SNIPPET], timeout=300
    )
    counts = json.loads(counts_text)
    if counts["failed"]:
        raise RuntimeError(
            "فشل استيراد وحدات اختبار أثناء الاكتشاف: %s"
            % "; ".join(counts["failed"])
        )

    doctor_text = _run(
        [sys.executable, "studio.py", "doctor", "--json"], timeout=300
    )
    doctor = json.loads(doctor_text)
    doctor_checks = len(doctor["checks"])

    date = None
    if CHANGELOG.exists():
        changelog_match = re.search(
            r"^##\s+%s\s*[—–-]\s*(\d{4}-\d{2}-\d{2})" % re.escape(version),
            CHANGELOG.read_text(encoding="utf-8"), re.MULTILINE,
        )
        if changelog_match:
            date = changelog_match.group(1)

    return {
        "version": version,
        "commands": commands,
        "tests": counts["total"],
        "test_studio": counts["test_studio"],
        "doctor": doctor_checks,
        "date": date,
    }


def rules_for(numbers):
    """أنماط الاستبدال لكل ملف — مواضع «الحالي» فقط، لا التاريخية."""
    version = numbers["version"]
    total = numbers["tests"]
    test_studio = numbers["test_studio"]
    commands = numbers["commands"]
    doctor = numbers["doctor"]
    date = numbers["date"]

    def latest_replacement(match):
        old_date = match.group(1)
        return "latest: **%s (%s)**" % (version, date or old_date)

    return {
        "README.md": [
            ("عدد الاختبارات الأخضر (سطر الجودة)",
             re.compile(r"\*\*\d+/\d+ automated tests green\*\* \(v[0-9.]+\)"),
             "**%d/%d automated tests green** (v%s)" % (total, total, version)),
            ("عدد الاختبارات الأخضر (الخلاصة)",
             re.compile(r"\*\*\d+/\d+\*\*"),
             "**%d/%d**" % (total, total)),
            ("عدد الأوامر العلوية",
             re.compile(r"(\d+)(\s+)top-level commands"),
             lambda m: "%d%stop-level commands" % (commands, m.group(2))),
            ("عدد اختبارات tests/ في بنية المشروع",
             re.compile(r"# \d+ automated tests"),
             "# %d automated tests" % total),
            ("سطر «الأحدث» في سجل التغييرات",
             re.compile(r"latest: \*\*[0-9.]+ \((\d{4}-\d{2}-\d{2})\)\*\*"),
             latest_replacement),
            ("فحوصات doctor",
             re.compile(r"(`doctor` )(\d+)/(\d+)"),
             lambda m: "%s%d/%d" % (m.group(1), doctor, doctor)),
        ],
        "README-AR.md": [
            ("عدد الاختبارات الآلية الناجحة",
             re.compile(r"\d+ اختبارًا آليًا ناجحًا \(v[0-9.]+\)"),
             "%d اختبارًا آليًا ناجحًا (v%s)" % (total, version)),
            ("عدد الأوامر",
             re.compile(r"\d+ أمرًا"),
             "%d أمرًا" % commands),
            ("عدد اختبارات test_studio.py",
             re.compile(r"\d+ اختبارًا آليًا \(مكتبة قياسية فقط\)"),
             "%d اختبارًا آليًا (مكتبة قياسية فقط)" % test_studio),
            ("فحوصات doctor",
             re.compile(r"\d+ فحصًا"),
             "%d فحصًا" % doctor),
        ],
        "getting-started.md": [
            ("عدد الأوامر",
             re.compile(r"\d+ أمرًا"),
             "%d أمرًا" % commands),
            ("فحوصات doctor",
             re.compile(r"\d+ فحصًا"),
             "%d فحصًا" % doctor),
        ],
        "getting-started-en.md": [
            ("عدد الأوامر",
             re.compile(r"\d+ commands"),
             "%d commands" % commands),
            ("فحوصات doctor",
             re.compile(r"\d+/\d+\*?\*? checks passing"),
             "%d/%d** checks passing" % (doctor, doctor)),
        ],
    }


def plan_changes(numbers):
    """يعيد قائمة (ملف، نص قديم، نص جديد، [(وصف، عدد الاستبدالات)])."""
    rules = rules_for(numbers)
    changes = []
    for path in FILES:
        text = path.read_text(encoding="utf-8")
        new_text = text
        applied = []
        for description, pattern, replacement in rules[path.name]:
            changed = [0]

            def _repl(match, _replacement=replacement, _changed=changed):
                new = (_replacement(match) if callable(_replacement)
                       else _replacement)
                if new != match.group(0):
                    _changed[0] += 1
                return new

            new_text, _count = pattern.subn(_repl, new_text)
            if changed[0]:
                applied.append((description, changed[0]))
        if new_text != text:
            changes.append((path, text, new_text, applied))
    return changes


def line_diffs(old_text, new_text):
    """أسطر متغيّرة (رقم السطر، قديم، جديد) للمطبوعات."""
    diffs = []
    old_lines = old_text.splitlines()
    new_lines = new_text.splitlines()
    for index, (old_line, new_line) in enumerate(zip(old_lines, new_lines), 1):
        if old_line != new_line:
            diffs.append((index, old_line.strip(), new_line.strip()))
    return diffs


def main(argv):
    if "--help" in argv or "-h" in argv:
        print("مزامنة أرقام الوثائق مع الواقع الحيّ (النسخة + الأوامر +")
        print("الاختبارات + فحوصات doctor) في README.md وREADME-AR.md")
        print("وdocs/getting-started.md وdocs/getting-started-en.md.")
        print()
        print("الاستخدام:")
        print("  python3 scripts/sync_doc_numbers.py --check   "
              "# فحص جاف (افتراضي): يطبع ما سيتغيّر، خروج 1 عند انحراف")
        print("  python3 scripts/sync_doc_numbers.py --write   "
              "# كتابة فعلية للأرقام الحية في الوثائق الأربع")
        return 0
    write = "--write" in argv
    check = "--check" in argv
    if not write and not check:
        check = True  # الافتراضي آمن: فحص جاف بلا كتابة
    unknown = [arg for arg in argv if arg not in ("--write", "--check")]
    if unknown:
        print("رايات غير معروفة: %s — استخدم --help" % " ".join(unknown),
              file=sys.stderr)
        return 2

    numbers = collect_numbers()
    print("الأرقام الحية: النسخة %s، الأوامر %d، الاختبارات %d "
          "(test_studio.py: %d)، فحوصات doctor: %d"
          % (numbers["version"], numbers["commands"], numbers["tests"],
             numbers["test_studio"], numbers["doctor"]))
    changes = plan_changes(numbers)
    if not changes:
        print("الوثائق متزامنة — لا انحراف.")
        return 0
    for path, old_text, new_text, applied in changes:
        print("\n%s:" % path.relative_to(ROOT))
        for description, count in applied:
            print("  - %s (×%d)" % (description, count))
        for line_no, old_line, new_line in line_diffs(old_text, new_text):
            print("    سطر %d:" % line_no)
            print("      - %s" % old_line[:200])
            print("      + %s" % new_line[:200])
    if write:
        for path, _old_text, new_text, _applied in changes:
            path.write_text(new_text, encoding="utf-8")
        print("\nكُتبت الأرقام الحية في %d ملفًا." % len(changes))
        return 0
    print("\nانحراف موجود — شغّل --write للمزامنة.")
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
