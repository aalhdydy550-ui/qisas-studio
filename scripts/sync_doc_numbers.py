#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""مزامنة أرقام الوثائق مع الواقع الحيّ — مصدر واحد للحقيقة.

يحسب الأرقام الأربعة حيًا من الشجرة (بلا تشغيل اختبارات) ويحدّث
مواضع «الأحدث/الحالي» فقط في README.md وREADME-AR.md وREADME_EN.md
وdocs/getting-started.md وdocs/getting-started-en.md.

طريقة العدّ لكل رقم (موثّقة هنا لأنها عقدة السكربت):
- النسخة: سطر ``VERSION = "..."`` في studio.py.
- الأوامر: طول قائمة ``commands`` في مخرجات
  ``python3 studio.py schema`` — المخطط الحي نفسه مصدر الحقيقة
  (لا تحليل نص ``--help`` الذي ينكسر مع أي إعادة صياغة).
- الاختبارات: عدّ ساكن حتمي بـ``ast`` (``count_tests_static``):
  يحلّل ``tests/*.py`` ويعدّ طرق ``def test*`` لكل صنف
  ``TestCase`` مع الوراثة — الطريقة الموروثة تُعدّ لكل صنف فرعي
  ملموس، والصنف الأساسي نفسه يُعدّ إن كان صنف ``TestCase`` ملموسًا.
  قواعد الأصناف الموروثة تُحلّ داخل ``tests/*.py`` أو
  ``lib/**/*.py``؛ أي أساس لا يُحلّ في هذين المكانين يُعامل كغير
  اختبار. العدّ الساكن يطابق عدّ ``TestLoader().discover`` محليًا
  لحظةً بلحظة (تحقّق بلا فرق على مستوى الملف لكل وحدات
  ``tests/``)، لكنه — بخلاف الاكتشاف الحيّ — لا يستورد أي وحدة
  ولا يتأثر بالأدوات المتوفرة في البيئة (وحدات تُتخطى في CI لا
  تغيّر الرقم)، فالرقم الواحد في الوثائق صحيح في كل البيئات.
  أي ملف اختبار بخطأ نحوي يوقف السكربت بخطأ بدل كتابة رقم ناقص.
  وعدّ ``tests/test_studio.py`` وحده بنفس الطريقة الساكنة.
- فحوصات doctor: طول قائمة ``checks`` في
  ``python3 studio.py doctor --json``.
- تاريخ «الأحدث»: من CHANGELOG.md — سطر ``## <النسخة> — YYYY-MM-DD``؛
  إن غاب التاريخ يُبقي السكربت التاريخ المكتوب في الوثيقة ولا يخترع
  تاريخًا.

العمليات الفرعية للسكربت (``--help`` و``doctor --json``) تجري
**بلا** ``PYTHONNOUSERSITE`` — مطابقةً لـCI — لأن بيئة الوكيل
تضبط ``PYTHONNOUSERSITE=1`` فيخفي حزم ``~/.local`` (anyio/mcp).
أما عدّ الاختبارات فداخلي ساكن بلا عملية فرعية أصلًا.

قواعد «الإدراج عند الغياب»: بعض القواعد خماسية
(وصف، نمط، بديل، مرساة، نص الإدراج) — إن غاب موضع «الحالي»
من الملف أدرجه السكربت بعد سطر المرساة بدل أن يتجاهله صامتًا
(مثال: سطرا النسخة والاختبارات في دليلي البدء، وقسم «الحالة
الحالية» في README_EN.md). الإدراج لا يمسّ إلا مواضع «الحالي».

ما لا يمسّه السكربت إطلاقًا: الأرقام التاريخية — أقسام الجولات
السابقة (مثل ``## Highlights (v0.1.67)`` أو ``### أوامر جولة
Ibrahim (0.1.67)`` أو سطور سجل التغييرات ``- **0.1.67** — ...``)
أو قسم ``## v0.1.38`` في README_EN.md — لأن أنماط الاستبدال
مثبّتة على سياق «الحالي» لا على الرقم وحده.

الاستخدام:
  python3 scripts/sync_doc_numbers.py --check   # جاف (افتراضي):
                                                # يطبع ما سيتغيّر
                                                # ويخرج 1 عند أي انحراف
  python3 scripts/sync_doc_numbers.py --write   # يكتب فعليًا
"""
import ast
import difflib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STUDIO_PY = ROOT / "studio.py"
CHANGELOG = ROOT / "CHANGELOG.md"
TESTS_DIR = ROOT / "tests"
LIB_DIR = ROOT / "lib"

FILES = [
    ROOT / "README.md",
    ROOT / "README-AR.md",
    ROOT / "README_EN.md",
    ROOT / "docs" / "getting-started.md",
    ROOT / "docs" / "getting-started-en.md",
]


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


# ---------------------------------------------------------------------------
# العدّ الساكن للاختبارات (AST) — حتمي ومستقل عن البيئة
# ---------------------------------------------------------------------------

def _ast_dotted(node):
    """اسم منقّط لعقدة أساس صنف (Name/Attribute) أو None."""
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        base = _ast_dotted(node.value)
        return base + "." + node.attr if base else None
    return None


class _ModuleClasses:
    """أصناف ملف واحد: اسمه + استيراداته + أصنافه (قواعدها وطرقها)."""

    def __init__(self, name, path):
        self.name = name
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"),
                             filename=str(path))
        except SyntaxError as exc:
            raise RuntimeError(
                "خطأ نحوي في %s يمنع العدّ الساكن: %s" % (path, exc)
            ) from exc
        # الاسم المحلي -> (الوحدة الكاملة، الصفة المستوردة أو None، مستعار؟)
        self.imports = {}
        self.classes = {}
        for node in tree.body:
            if isinstance(node, ast.Import):
                for alias in node.names:
                    key = alias.asname or alias.name.split(".")[0]
                    self.imports[key] = (alias.name, None, bool(alias.asname))
            elif isinstance(node, ast.ImportFrom):
                for alias in node.names:
                    self.imports[alias.asname or alias.name] = (
                        node.module or "", alias.name, False)
            elif isinstance(node, ast.ClassDef):
                methods = {item.name for item in node.body
                           if isinstance(item, (ast.FunctionDef,
                                               ast.AsyncFunctionDef))}
                self.classes[node.name] = {
                    "bases": [_ast_dotted(base) for base in node.bases],
                    "methods": methods,
                }


def _build_class_registry(tests_dir):
    """سجل الأصناف: tests/test*.py + lib/**/*.py (لقواعد موروثة من lib)."""
    registry = {}
    for path in sorted(tests_dir.glob("test*.py")):
        registry[path.stem] = _ModuleClasses(path.stem, path)
    if LIB_DIR.is_dir():
        for path in sorted(LIB_DIR.rglob("*.py")):
            rel = path.relative_to(LIB_DIR).with_suffix("")
            parts = list(rel.parts)
            if parts and parts[-1] == "__init__":
                parts.pop()
            module = "lib" + ("." + ".".join(parts) if parts else "")
            registry[module] = _ModuleClasses(module, path)
    return registry


def _resolve_base(info, base):
    """(وحدة، صنف) لأساس ما، أو ('unittest', 'TestCase')، أو None."""
    if base is None:
        return None
    if base in ("unittest.TestCase", "TestCase"):
        return ("unittest", "TestCase")
    parts = base.split(".")
    head = parts[0]
    if len(parts) == 1:
        if head in info.classes:
            return (info.name, head)
        if head in info.imports:
            module, attr, _aliased = info.imports[head]
            return (module, attr)
        return None
    if head in info.imports:
        module, attr, aliased = info.imports[head]
        if attr is not None:
            # from m import a — «a.C» تعني الوحدة m والصنف C.
            return (module, parts[-1])
        if aliased:
            # import a.b as c — «c.d.C» تعني الوحدة a.b.d والصنف C.
            full = module
            if len(parts) > 2:
                full = module + "." + ".".join(parts[1:-1])
            return (full, parts[-1])
        # import a.b — «a.b.C» تعني الوحدة a.b والصنف C كما كُتبت.
        return (".".join(parts[:-1]), parts[-1])
    return None


def _is_testcase(info, cls_name, registry, seen):
    """هل الصنف فرع (مباشر أو غير مباشر) من unittest.TestCase؟"""
    key = (info.name, cls_name)
    if key in seen:
        return False
    seen = seen | {key}
    for base in info.classes[cls_name]["bases"]:
        target = _resolve_base(info, base)
        if target is None:
            continue
        module, name = target
        if module == "unittest" and name == "TestCase":
            return True
        if module in registry and name in registry[module].classes:
            if _is_testcase(registry[module], name, registry, seen):
                return True
    return False


def _test_methods(info, cls_name, registry, seen):
    """كل طرق test* للصنف مع الموروثة (بلا تكرار)."""
    key = (info.name, cls_name)
    if key in seen:
        return set()
    seen = seen | {key}
    methods = {m for m in info.classes[cls_name]["methods"]
               if m.startswith("test")}
    for base in info.classes[cls_name]["bases"]:
        target = _resolve_base(info, base)
        if target is None:
            continue
        module, name = target
        if module == "unittest":
            continue
        if module in registry and name in registry[module].classes:
            methods |= _test_methods(registry[module], name, registry, seen)
    return methods


def count_tests_static(tests_dir=None):
    """عدّ الاختبارات ساكنًا بـAST: (الإجمالي، test_studio.py وحده).

    ``tests_dir`` مجلد وحدات الاختبار (افتراضيًا ``tests/``)؛
    يفيد في اختبارات الوحدة على مصادر اصطناعية.
    """
    tests_dir = Path(tests_dir) if tests_dir is not None else TESTS_DIR
    registry = _build_class_registry(tests_dir)
    total = 0
    per_module = {}
    for module_name, info in registry.items():
        if not module_name.startswith("test"):
            continue
        subtotal = 0
        for cls_name in info.classes:
            if _is_testcase(info, cls_name, registry, frozenset()):
                methods = _test_methods(info, cls_name, registry, frozenset())
                if not methods and "runTest" in info.classes[cls_name]["methods"]:
                    methods = {"runTest"}
                subtotal += len(methods)
        per_module[module_name] = subtotal
        total += subtotal
    return total, per_module.get("test_studio", 0)


def collect_numbers():
    """يحسب الأرقام الأربعة حيًا من الشجرة."""
    version_match = re.search(
        r'^VERSION\s*=\s*"([^"]+)"', STUDIO_PY.read_text(encoding="utf-8"),
        re.MULTILINE,
    )
    if not version_match:
        raise RuntimeError("لم يُعثر على سطر VERSION = في studio.py")
    version = version_match.group(1)

    schema = json.loads(
        _run([sys.executable, "studio.py", "schema"], timeout=60))
    commands = len(schema["commands"])
    if commands < 100:
        raise RuntimeError("عدد أوامر غير معقول من schema: %d" % commands)

    total, test_studio = count_tests_static()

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
        "tests": total,
        "test_studio": test_studio,
        "doctor": doctor_checks,
        "date": date,
    }


def rules_for(numbers):
    """أنماط الاستبدال لكل ملف — مواضع «الحالي» فقط، لا التاريخية.

    القاعدة ثلاثية (وصف، نمط، بديل) أو خماسية (وصف، نمط، بديل،
    مرساة، نص إدراج) — الخماسية تُدرج نص الإدراج بعد سطر المرساة
    إن غاب النمط من الملف أصلًا.
    """
    version = numbers["version"]
    total = numbers["tests"]
    test_studio = numbers["test_studio"]
    commands = numbers["commands"]
    doctor = numbers["doctor"]
    date = numbers["date"]

    def latest_replacement(match):
        old_date = match.group(1)
        return "latest: **%s (%s)**" % (version, date or old_date)

    readme_en_status_block = (
        "\n## Current status (unreleased, after v%s)\n"
        "\n"
        "- Latest release: **%s**; counts below are the "
        "unreleased tree after it\n"
        "- Commands: %d top-level commands\n"
        "- Automated tests: **%d/%d green**\n"
        "- Doctor: **%d** checks (pass/warn/fail reported "
        "honestly)"
        % (version, version, commands, total, total, doctor)
    )

    return {
        "README.md": [
            ("عدد الاختبارات الأخضر (سطر الجودة)",
             re.compile(r"\*\*\d+/\d+ automated tests green\*\* "
                        r"\(current tree, unreleased after v[0-9.]+\)"),
             "**%d/%d automated tests green** (current tree, "
             "unreleased after v%s)" % (total, total, version)),
            ("عدد الاختبارات الأخضر (الخلاصة)",
             re.compile(r"(Full test suite \*\*)\d+/\d+(\*\*)"),
             lambda m: "%s%d/%d%s" % (m.group(1), total, total,
                                      m.group(2))),
            ("عدد الأوامر العلوية",
             re.compile(r"(has \*\*)\d+(\s+top-level commands)"),
             lambda m: "%s%d%s" % (m.group(1), commands, m.group(2))),
            ("عدد اختبارات tests/ في بنية المشروع",
             re.compile(r"# \d+ automated tests"),
             "# %d automated tests" % total),
            ("سطر «الأحدث» في سجل التغييرات",
             re.compile(r"latest: \*\*[0-9.]+ \((\d{4}-\d{2}-\d{2})\)\*\*"),
             latest_replacement),
            ("فحوصات doctor (الجودة)",
             re.compile(r"(`doctor` runs )\d+( checks)"),
             lambda m: "%s%d%s" % (m.group(1), doctor, m.group(2))),
            ("فحوصات doctor (الخلاصة)",
             re.compile(r"(`doctor` )\d+( checks)"),
             lambda m: "%s%d%s" % (m.group(1), doctor, m.group(2))),
        ],
        "README-AR.md": [
            ("عدد الاختبارات الآلية الناجحة",
             re.compile(r"\d+ اختبارًا آليًا ناجحًا \(الشجرة الحالية، "
                        r"غير مُصدرة بعد v[0-9.]+\)"),
             "%d اختبارًا آليًا ناجحًا (الشجرة الحالية، غير مُصدرة "
             "بعد v%s)" % (total, version)),
            # أنماط مثبّتة على سياق «الحالي» حرفيًا: النمط العام
            # (\d+ أمرًا) كان سيعيد كتابة أي رقم تاريخي يطابقه.
            ("عدد الأوامر",
             re.compile(r"(الأداة فيها )\d+( أمرًا)"),
             lambda m: "%s%d%s" % (m.group(1), commands, m.group(2))),
            ("عدد اختبارات test_studio.py",
             re.compile(r"\d+ اختبارًا آليًا \(مكتبة قياسية فقط\)"),
             "%d اختبارًا آليًا (مكتبة قياسية فقط)" % test_studio),
            ("فحوصات doctor",
             re.compile(r"(صار )\d+( فحصًا)"),
             lambda m: "%s%d%s" % (m.group(1), doctor, m.group(2))),
            ("إجمالي فحوصات doctor مع المضيف",
             re.compile(r"(والإجمالي )\d+( مع فحوص المضيف)"),
             lambda m: "%s%d%s" % (m.group(1), doctor, m.group(2))),
        ],
        "README_EN.md": [
            ("قسم «الحالة الحالية» (يُدرج إن غاب)",
             re.compile(r"## Current status \(unreleased, after "
                        r"v[0-9.]+\)"),
             "## Current status (unreleased, after v%s)" % version,
             re.compile(r"^the three tools and does not modify them\.$"),
             readme_en_status_block),
            ("النسخة في سطر الحالة الحالية",
             re.compile(r"(- Latest release: \*\*)[0-9.]+(\*\*)"),
             lambda m: "%s%s%s" % (m.group(1), version, m.group(2))),
            ("عدد الأوامر العلوية",
             re.compile(r"(- Commands: )\d+( top-level commands)"),
             lambda m: "%s%d%s" % (m.group(1), commands, m.group(2))),
            ("عدد الاختبارات الأخضر",
             re.compile(r"\*\*\d+/\d+ green\*\*"),
             "**%d/%d green**" % (total, total)),
            # العدد الكلي فقط: المزامنة لا تعرف كم فحصًا نجح
            # فعلًا (قد توجد تحذيرات) فلا تدّعي نسبة نجاح.
            ("فحوصات doctor",
             re.compile(r"(Doctor: \*\*)\d+(\*\* checks)"),
             lambda m: "%s%d%s" % (m.group(1), doctor, m.group(2))),
        ],
        "getting-started.md": [
            ("عدد الأوامر (الخريطة)",
             re.compile(r"(خريطة الـ)\d+( أمرًا)"),
             lambda m: "%s%d%s" % (m.group(1), commands, m.group(2))),
            ("عدد الأوامر (الأداة فيها)",
             re.compile(r"(الأداة فيها )\d+( أمرًا)"),
             lambda m: "%s%d%s" % (m.group(1), commands, m.group(2))),
            ("فحوصات doctor",
             re.compile(r"(doctor` \| )\d+( فحصًا للنظام)"),
             lambda m: "%s%d%s" % (m.group(1), doctor, m.group(2))),
            ("النسخة الحالية (تُدرج إن غابت)",
             re.compile(r"النسخة الحالية: \*\*[0-9.]+\*\*"),
             "النسخة الحالية: **%s**" % version,
             re.compile(r"^### اكتشاف الأوامر — خريطة الـ\d+ أمرًا$"),
             "النسخة الحالية: **%s**." % version),
            ("عدد الاختبارات الآلية الناجحة (يُدرج إن غاب)",
             re.compile(r"الاختبارات الآلية الناجحة: \*\*\d+\*\*"),
             "الاختبارات الآلية الناجحة: **%d**" % total,
             re.compile(r"^### اكتشاف الأوامر — خريطة الـ\d+ أمرًا$"),
             "الاختبارات الآلية الناجحة: **%d**." % total),
        ],
        "getting-started-en.md": [
            ("عدد الأوامر (الخريطة)",
             re.compile(r"(map of the )\d+( commands)"),
             lambda m: "%s%d%s" % (m.group(1), commands, m.group(2))),
            ("عدد الأوامر (الأداة فيها)",
             re.compile(r"(has )\d+( commands)"),
             lambda m: "%s%d%s" % (m.group(1), commands, m.group(2))),
            # جدول الأوامر: كان خارج المزامنة (القاعدة القديمة
            # طابقت «checks passing» غير الموجودة في الملف).
            ("فحوصات doctor",
             re.compile(r"(doctor` \| )\d+( system checks)"),
             lambda m: "%s%d%s" % (m.group(1), doctor, m.group(2))),
            ("النسخة الحالية (تُدرج إن غابت)",
             re.compile(r"Current version: \*\*[0-9.]+\*\*"),
             "Current version: **%s**" % version,
             re.compile(r"^### Discovering commands — a map of the \d+ commands$"),
             "Current version: **%s**." % version),
            ("عدد الاختبارات الآلية الناجحة (يُدرج إن غاب)",
             re.compile(r"Automated tests green: \*\*\d+\*\*"),
             "Automated tests green: **%d**" % total,
             re.compile(r"^### Discovering commands — a map of the \d+ commands$"),
             "Automated tests green: **%d**." % total),
        ],
    }


def _insert_after_anchor(text, anchor, insert_text, skip_patterns):
    """يدرج نصًا بعد أول سطر يطابق المرساة، متجاوزًا سطورًا أُدرجت
    للتو من قواعد الإدراج نفسها (فيحافظ ترتيب السطور المُدرجة)."""
    lines = text.split("\n")
    for index, line in enumerate(lines):
        if anchor.search(line):
            pos = index + 1
            while pos < len(lines) and any(
                    pattern.search(lines[pos]) for pattern in skip_patterns):
                pos += 1
            lines[pos:pos] = insert_text.split("\n")
            return "\n".join(lines)
    raise RuntimeError(
        "لم يُعثر على مرساة الإدراج %r" % anchor.pattern)


def plan_changes(numbers):
    """يعيد قائمة (ملف، نص قديم، نص جديد، [(وصف، عدد الاستبدالات)])."""
    rules = rules_for(numbers)
    changes = []
    for path in FILES:
        if not path.exists():
            raise RuntimeError(
                "ملف وثائق مفقود يمنع المزامنة: %s" % path)
        text = path.read_text(encoding="utf-8")
        new_text = text
        applied = []
        ensure_patterns = [rule[1] for rule in rules[path.name]
                           if len(rule) == 5]
        for rule in rules[path.name]:
            changed = [0]

            def _repl(match, _replacement=rule[2], _changed=changed):
                new = (_replacement(match) if callable(_replacement)
                       else _replacement)
                if new != match.group(0):
                    _changed[0] += 1
                return new

            if len(rule) == 5:
                description, pattern, _replacement, anchor, insert_text = rule
                new_text, total_subs = pattern.subn(_repl, new_text)
                if total_subs == 0:
                    new_text = _insert_after_anchor(
                        new_text, anchor, insert_text, ensure_patterns)
                    applied.append((description, 1))
                elif changed[0]:
                    applied.append((description, changed[0]))
            else:
                description, pattern, _replacement = rule
                new_text, _count = pattern.subn(_repl, new_text)
                if changed[0]:
                    applied.append((description, changed[0]))
        if new_text != text:
            changes.append((path, text, new_text, applied))
    return changes


def line_diffs(old_text, new_text):
    """أسطر متغيّرة (رقم السطر، قديم، جديد) للمطبوعات.

    بمطابقة difflib (لا zip أعمى) فلا تُزاح الأسطر التالية عند
    إدراج سطور جديدة.
    """
    diffs = []
    old_lines = old_text.splitlines()
    new_lines = new_text.splitlines()
    matcher = difflib.SequenceMatcher(a=old_lines, b=new_lines,
                                      autojunk=False)
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            continue
        if tag == "insert":
            for k, line in enumerate(new_lines[j1:j2]):
                diffs.append((j1 + k + 1, "", line.strip()))
        elif tag == "delete":
            for k, line in enumerate(old_lines[i1:i2]):
                diffs.append((i1 + k + 1, line.strip(), ""))
        else:  # replace
            for k in range(max(i2 - i1, j2 - j1)):
                old_line = old_lines[i1 + k].strip() if i1 + k < i2 else ""
                new_line = new_lines[j1 + k].strip() if j1 + k < j2 else ""
                diffs.append((i1 + k + 1, old_line, new_line))
    return diffs


def main(argv):
    if "--help" in argv or "-h" in argv:
        print("مزامنة أرقام الوثائق مع الواقع الحيّ (النسخة + الأوامر +")
        print("الاختبارات + فحوصات doctor) في README.md وREADME-AR.md")
        print("وREADME_EN.md وdocs/getting-started.md")
        print("وdocs/getting-started-en.md.")
        print()
        print("الاستخدام:")
        print("  python3 scripts/sync_doc_numbers.py --check   "
              "# فحص جاف (افتراضي): يطبع ما سيتغيّر، خروج 1 عند انحراف")
        print("  python3 scripts/sync_doc_numbers.py --write   "
              "# كتابة فعلية للأرقام الحية في الوثائق الخمس")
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
