#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""حارس اكتمال دفعة الدفع وترتيب بطاقاتها — قراءة ملفات فقط.

درسان (26 ديسمبر 2026):

1. CI #541 أحمر: دُفع توصيل ``pcp_link_patterns`` في
   ``lib/daily.py`` و``lib/wiring_guard.py`` دون الوحدة نفسها
   ``lib/pcp_link_patterns.py``، فكانت الحالة على البعيد
   موصولةً بوحدة مفقودة. بوابة ما قبل الدفع المحلية لم ترَ
   المشكلة لأن الوحدة موجودة محليًا — الفحص الناقص كان
   مقارنة «ما توصّله ملفات الدفعة» بما في الدفعة نفسها أو
   على البعيد، لا بما على القرص المحلية.
2. تقسيم دفعة كبيرة على بطاقتين (حد push-files ‏20 ملفًا/
   900KB) قد يترك حالة وسيطة مكسورة بين البطاقتين:
   ``studio.py`` يستورد ``lib.cli_parser_tail``، فدفع
   ``studio.py`` في البطاقة الأولى ودفع الوحدة في الثانية
   يكسر البعيد بينهما، والعكس آمن. الترتيب الصحيح يُفحص
   قبل فتح أي بطاقة، لا يُكتشف من CI أحمر بعد الأولى.

فحصان قابلان للاستدعاء من بوابة ما قبل الدفع:

- ``check_wired_modules_in_batch(root, batch_files,
  remote_files)``: كل وحدة ``lib`` موصولة في ملفات التوصيل
  الداخلة في الدفعة (افتراضيًا ``lib/daily.py`` و
  ``lib/wiring_guard.py`` إن كانا فيها: استيراد، أو تسجيل
  مفتاح ``steps`` باسم الوحدة، أو بند في
  ``STEPS_EXCEPTIONS``/``STEP_SHAPES``) يجب أن يكون ملفها
  في الدفعة نفسها أو موجودًا على البعيد قبلها، وإلا مشكلة
  تسمّي الوحدة ومن وصّلها. ملف توصيل غير داخل في الدفعة لا
  يُفحص: نسخته على البعيد هي السارية، وفحص النسخة المحلية
  المعدّلة كان سيمنع بطاقة أولى متماسكة لمجرد أن توصيلًا
  لاحقًا لم يحن دوره بعد (ترتيب البطاقات يحرسه الفحص
  الثاني). من يعرف أن ملف توصيل سارٍ على البعيد بلا وحدته
  يمرّره صراحة في ``wiring_files`` فيُفحص قسرًا.
- ``check_card_plan(root, cards, remote_files)``: خطة بطاقات
  مرتبة؛ كل بطاقة على حدة حالة متماسكة — كل ما تستورده
  ملفاتها البايثونية من وحدات ``lib`` (و``studio.py``) موجود
  فيها أو على البعيد قبلها (البعيد الأصلي + البطاقات
  السابقة). وحدة لا تصل إلا في بطاقة لاحقة مشكلة تسمّي رقم
  تلك البطاقة، فإعادة الترتيب إصلاح معروف لا تخمين. بطاقة
  فارغة، أو ملف مكرر بين بطاقتين، أو ملف في بطاقة غير
  موجود محليًا: مشكلات أيضًا (فشل مغلق قبل أي بطاقة).

حدود صريحة (فحص محافظ كحارس التوصيل):
- الاستيراد داخل ``try/except`` يُحسب توصيلًا كاملًا ولا
  يُعفى: استيراد ``pcp_link_patterns`` في daily محروس
  بمعالج خطأ، ومع ذلك أسقط غياب الوحدة CI #541 عبر عقد
  التوصيل/الخطوات — الإعفاء كان سيعيد الحادثة نفسها.
- ``from lib import X`` و``import lib.X`` و
  ``from lib.X import ...`` والاستيراد النسبي داخل ``lib``
  تُحسب حتى لو غاب ملف X محليًا أيضًا (وحدة مفقودة في كل
  مكان = مشكلة، لا صمت). الاستيراد المجرد ``import X`` لا
  يُحسب إلا إن كان X وحدة ``lib`` محلية وليس اسم مكتبة
  قياسية (حتى لا يُحسب ``import queue`` القياسي). السلاسل
  الثابتة ``"lib.X"``/``"X.py"`` (تحميل كسول/بالنص) ومفاتيح
  ``steps`` تُحسب فقط إن طابقت وحدة محلية معروفة، فذكر
  اسم في نص مساعدة لا يصنع مشكلة وهمية. الأسماء المبنية
  ديناميكيًا (تجميع سلاسل/f-string) لا تُكشف.
- الفحص مباشر لا متعدٍّ: ما تستورده ملفات البطاقة نفسها.
  وحدة على البعيد بنسخة قديمة تستورد بدورها مفقودًا ليست
  من صنع هذه البطاقة ولا تُنسب إليها.
- ``remote_files`` قائمة مسارات نسبية أو قاموس بصمات
  البعيد نفسه (مفاتيحه المسارات) كما ترجعه
  ``lib.pre_push_gate.fetch_remote_shas`` — تمرير القاموس
  مباشرة مقصود حتى لا يعيد المستدعي تشكيله.

التوصيل الفعلي (26 ديسمبر 2026، جولة «كلها» بند 1 —
بعد اكتمال دفع الـ24 ببطاقتين فلم تعد ملفات البوابة
مشغولة):
1. ``lib/pre_push_gate.py`` يستورد هذه الوحدة في رأسه
   (موصولة إنتاجيًا)، و``resolve_changed`` يرجع
   ``"remote_files": sorted(remote_shas)`` عند نجاح
   البعيد (و``[]`` مع ``remote_verified=False`` عند
   التجاوز غير المتحقق)، و``tests.test_push_batch_guard_2026_12``
   في ``ALWAYS_TESTS`` بوسمها في ``MODULE_TAGS``،
   و``check_batch_completeness`` يلفّ الفحصين: وحدات
   موصولة + خطة بطاقات إن أُعطيت + مطابقة اتحاد الخطة
   للدفعة، و``remote_files=None`` مشكلة صريحة.
2. ``scripts/pre_push_gate.py`` في ``_main``: بعد تحديد
   ``changed`` في فرعي ``--files`` (``_annotate_files``
   يرجع مجموعة البعيد بدل ابتلاعها، وNone عند تعذره)
   والبعيد، وقبل ``gate.map_tests``/أي اختبار، يستدعي
   الحارس ويرفض (خروج 1 + سطر ``record_gate_rejection``)
   عند أي مشكلة — فشل مغلق قبل أي بطاقة، وتعذر التحقق
   من البعيد لا يعفيه (لا «فحص اختباري فقط»).
3. تقسيم الدفعة على بطاقات: خيار ``--cards`` في السكربت
   (بطاقات مفصولة بـ«;» وملفاتها بفواصل) يمرر الخطة
   كاملة إلى ``check_card_plan`` قبل البطاقة الأولى،
   فلا تُفتح بطاقة أولى قبل نجاح الفحص على الخطة كلها.
"""
import ast
import os
import sys

# ملفا التوصيل الافتراضيان: تسجيل خطوات اليومي وعقدها.
DEFAULT_WIRING_FILES = ("lib/daily.py", "lib/wiring_guard.py")

_STDLIB = getattr(sys, "stdlib_module_names", frozenset())


class PushBatchGuardError(Exception):
    """رفض حارس دفعة الدفع (رسالته عربية)."""


def _norm(rel_path):
    """مسار نسبي بصيغة posix موحدة للمقارنة."""
    text = str(rel_path).replace(os.sep, "/").strip()
    while text.startswith("./"):
        text = text[2:]
    return text.lstrip("/")


def _path_set(files):
    """مجموعة مسارات موحدة من قائمة أو قاموس بصمات بعيد."""
    if files is None:
        return set()
    if isinstance(files, dict):
        files = files.keys()
    return {_norm(path) for path in files if _norm(path)}


def _known_lib_modules(root):
    """أسماء وحدات lib المحلية (بلا __init__)."""
    lib_dir = os.path.join(root, "lib")
    if not os.path.isdir(lib_dir):
        return set()
    return {name[:-3] for name in os.listdir(lib_dir)
            if name.endswith(".py") and name != "__init__.py"}


def _module_path(module):
    """مسار ملف وحدة مرجعية: lib.X ← lib/X.py."""
    if module == "studio":
        return "studio.py"
    return "lib/%s.py" % module


def _steps_keys(tree):
    """مفاتيح steps المسجلة حرفيًا في شجرة ملف توصيل.

    يغطي ``...["steps"]["X"] = ...`` و``steps["X"] = ...``
    و``steps.setdefault("X", ...)`` وقواميس
    ``STEPS_EXCEPTIONS``/``STEP_SHAPES`` في حارس التوصيل.
    المفتاح وحده لا يكفي: المستدعي يطابقه بوحدات محلية
    معروفة حتى لا تُحسب مفاتيح خطوات ليست وحدات أصلًا.
    """
    keys = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Subscript) \
                and isinstance(node.slice, ast.Constant) \
                and isinstance(node.slice.value, str):
            inner = node.value
            if isinstance(inner, ast.Subscript) \
                    and isinstance(inner.slice, ast.Constant) \
                    and inner.slice.value == "steps":
                keys.add(node.slice.value)
            elif isinstance(inner, ast.Name) \
                    and inner.id == "steps":
                keys.add(node.slice.value)
        elif isinstance(node, ast.Call) \
                and isinstance(node.func, ast.Attribute) \
                and node.func.attr == "setdefault" \
                and isinstance(node.func.value, ast.Name) \
                and node.func.value.id == "steps" \
                and node.args \
                and isinstance(node.args[0], ast.Constant) \
                and isinstance(node.args[0].value, str):
            keys.add(node.args[0].value)
        elif isinstance(node, ast.Assign):
            targets = {target.id for target in node.targets
                       if isinstance(target, ast.Name)}
            if targets & {"STEPS_EXCEPTIONS", "STEP_SHAPES"} \
                    and isinstance(node.value, ast.Dict):
                for key in node.value.keys:
                    if isinstance(key, ast.Constant) \
                            and isinstance(key.value, str):
                        keys.add(key.value)
    return keys


def extract_references(rel_path, source, known_modules):
    """مراجع وحدات lib/studio في مصدر ملف واحد.

    يرجع {اسم الوحدة: {أنواع المرجع}} حيث النوع واحد من
    import/lazy-string/steps. ``rel_path`` يحدد الاستيراد
    النسبي (داخل lib فقط) وتسجيل الخطوات (ملفا التوصيل).
    """
    rel_path = _norm(rel_path)
    tree = ast.parse(source, filename=rel_path)
    in_lib = rel_path.startswith("lib/")
    is_wiring = rel_path in DEFAULT_WIRING_FILES
    refs = {}

    def add(module, kind):
        if module and module != "__init__":
            refs.setdefault(module, set()).add(kind)

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                parts = alias.name.split(".")
                if parts[0] == "lib" and len(parts) > 1:
                    add(parts[1], "import")
                elif parts[0] == "studio":
                    add("studio", "import")
                elif parts[0] in known_modules \
                        and parts[0] not in _STDLIB:
                    add(parts[0], "import")
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            parts = module.split(".") if module else []
            if node.level > 0:
                # نسبي: داخل lib يعني وحدة شقيقة؛ خارجها لا
                # نعرف الحزمة فلا نخمّن.
                if in_lib:
                    if parts:
                        add(parts[0], "import")
                    else:
                        for alias in node.names:
                            add(alias.name, "import")
            elif parts and parts[0] == "lib":
                if len(parts) > 1:
                    add(parts[1], "import")
                else:
                    for alias in node.names:
                        add(alias.name, "import")
            elif parts and parts[0] == "studio":
                add("studio", "import")
            elif parts and parts[0] in known_modules \
                    and parts[0] not in _STDLIB:
                add(parts[0], "import")
        elif isinstance(node, ast.Constant) \
                and isinstance(node.value, str):
            value = node.value
            if value.startswith("lib."):
                parts = value.split(".")
                if len(parts) >= 2 \
                        and parts[1] in known_modules \
                        and all(part.isidentifier()
                                for part in parts[1:]):
                    add(parts[1], "lazy-string")
            elif value.endswith(".py") and "/" not in value:
                name = value[:-3]
                if name in known_modules:
                    add(name, "lazy-string")
    if is_wiring:
        for key in _steps_keys(tree):
            if key in known_modules:
                add(key, "steps")
    # استيراد الوحدة لنفسها لا يصنع مطلبًا على الدفعة.
    if in_lib:
        refs.pop(os.path.basename(rel_path)[:-3], None)
    if rel_path == "studio.py":
        refs.pop("studio", None)
    return refs


def _read_references(root, rel_path, known_modules):
    """مراجع ملف محلي، أو (None, سبب) إن تعذرت قراءته."""
    full = os.path.join(root, rel_path.replace("/", os.sep))
    try:
        with open(full, encoding="utf-8") as handle:
            source = handle.read()
    except OSError as exc:
        return None, "غير موجود محليًا (%s)" % exc
    try:
        return extract_references(rel_path, source,
                                  known_modules), None
    except SyntaxError as exc:
        return None, "لا يُقرأ بايثونيًا (%s)" % exc


def _missing_entries(root, files, available, known_modules):
    """مراجع ملفات غائبة عن available: قائمة قيود مفقود.

    كل قيد: {module, path, referenced_by, via} مجمعًا
    بالوحدة حتى لا تتكرر الوحدة الواحدة لكل موصِّل.
    """
    by_module = {}
    problems = []
    for rel_path in files:
        if not rel_path.endswith(".py"):
            continue
        refs, error = _read_references(root, rel_path,
                                       known_modules)
        if error is not None:
            problems.append("ملف في الدفعة %s: %s"
                            % (rel_path, error))
            continue
        for module, kinds in sorted(refs.items()):
            path = _module_path(module)
            if path in available:
                continue
            entry = by_module.setdefault(module, {
                "module": module, "path": path,
                "referenced_by": [], "via": set()})
            entry["referenced_by"].append(rel_path)
            entry["via"].update(kinds)
    missing = []
    for module in sorted(by_module):
        entry = by_module[module]
        entry["referenced_by"] = sorted(
            set(entry["referenced_by"]))
        entry["via"] = sorted(entry["via"])
        missing.append(entry)
    return missing, problems


def check_wired_modules_in_batch(root, batch_files,
                                 remote_files,
                                 wiring_files=None):
    """فحص «كل موصول موجود في الدفعة أو على البعيد».

    يرجع {ok, wiring_files, missing, problems}. ملفات
    التوصيل المفحوصة افتراضيًا هي الافتراضية الداخلة في
    الدفعة؛ ``wiring_files`` صريحة تفرض فحصها ولو لم تكن
    في الدفعة (حالة بعيد مكسور أصلًا يراد كشفه).
    """
    root = os.fspath(root)
    batch = _path_set(batch_files)
    remote = _path_set(remote_files)
    if wiring_files is None:
        checked = [path for path in DEFAULT_WIRING_FILES
                   if path in batch]
    else:
        checked = sorted(_path_set(wiring_files))
    known = _known_lib_modules(root)
    missing, problems = _missing_entries(
        root, checked, batch | remote, known)
    for entry in missing:
        problems.append(
            "وحدة موصولة مفقودة من الدفعة والبعيد: %s "
            "(%s) — وصّلها %s عبر %s؛ أضفها إلى الدفعة "
            "نفسها قبل فتح أي بطاقة (درس CI #541)"
            % (entry["module"], entry["path"],
               ", ".join(entry["referenced_by"]),
               "+".join(entry["via"])))
    return {"ok": not problems, "wiring_files": checked,
            "missing": missing, "problems": problems}


def check_card_plan(root, cards, remote_files):
    """فحص ترتيب بطاقات بلا حالة وسيطة مكسورة.

    ``cards`` قائمة قوائم ملفات بترتيب الدفع. يرجع
    {ok, cards: [{index, files, ok, missing, problems}],
    problems} حيث index يبدأ من 1 كما تُسمى البطاقات
    للمنسّق. قيد المفقود يحمل ``later_card``: رقم أول
    بطاقة لاحقة تحمل الملف، أو None إن غاب عن الخطة كلها.
    """
    root = os.fspath(root)
    remote = _path_set(remote_files)
    plan = [sorted(_path_set(card)) for card in cards]
    known = _known_lib_modules(root)
    problems = []
    seen = {}
    for index, card in enumerate(plan, start=1):
        if not card:
            problems.append("البطاقة %d فارغة" % index)
        for rel_path in card:
            if rel_path in seen:
                problems.append(
                    "ملف مكرر بين بطاقتين: %s في %d و%d"
                    % (rel_path, seen[rel_path], index))
            else:
                seen[rel_path] = index
    card_reports = []
    available = set(remote)
    for index, card in enumerate(plan, start=1):
        missing, card_problems = _missing_entries(
            root, card, available | set(card), known)
        for entry in missing:
            later = [other for other in range(index + 1,
                                              len(plan) + 1)
                     if entry["path"] in plan[other - 1]]
            entry["later_card"] = later[0] if later else None
            if entry["later_card"] is not None:
                card_problems.append(
                    "البطاقة %d تترك حالة مكسورة: %s (%s) "
                    "يستورده %s ولا يصل إلا في البطاقة %d — "
                    "قدّم الوحدة إلى بطاقة أبكر أو أخّر "
                    "المستورِد إليها"
                    % (index, entry["module"], entry["path"],
                       ", ".join(entry["referenced_by"]),
                       entry["later_card"]))
            else:
                card_problems.append(
                    "البطاقة %d تستورد مفقودًا من الخطة "
                    "والبعيد: %s (%s) عبر %s — أضفه إلى "
                    "الخطة قبل فتح أي بطاقة"
                    % (index, entry["module"], entry["path"],
                       ", ".join(entry["referenced_by"])))
        card_reports.append({
            "index": index, "files": card,
            "ok": not card_problems, "missing": missing,
            "problems": card_problems})
        problems.extend(card_problems)
        available.update(card)
    return {"ok": not problems, "cards": card_reports,
            "problems": problems}


def require_ok(report):
    """ارفع PushBatchGuardError بمشكلات التقرير إن فشل.

    نقطة الرفض الواحدة لمستدعي البوابة: فشل مغلق برسالة
    عربية تسمّي كل مشكلة، لا حكم صامت.
    """
    if not report.get("ok"):
        raise PushBatchGuardError(
            "حارس دفعة الدفع يرفض قبل فتح أي بطاقة:\n- "
            + "\n- ".join(report.get("problems") or
                          ["مشكلة غير مسماة"]))
    return report

# ------------------------------------------------------------------
# حارس ترتيب الخطوات (درس CI #545، وُصّل 26 ديسمبر 2026 مساءً
# بأمر «لو ضرورية نفذها مباشرة»): اختبار يقرأ ملفًا نصيًا ويتوقع
# محتواه وملفُه المتوقَّع في الخطوة نفسها من خطة دفع متعددة
# الخطوات، وإلا رأس أحمر بين الخطوتين. كان سكربتًا مستقلًا
# scripts/push_step_order_guard.py لأن هذا الملف كان داخل دفعة
# جارية؛ نُقلت دالتاه هنا وحُذف السكربت، ويستدعيه
# lib.pre_push_gate.check_batch_completeness بجانب check_card_plan.
# حدوده: مراجع نصية حرفية من AST فقط (مسار كامل أو ذيل
# os.path.join الحرفي)؛ الديناميكي لا يُكشف. الطرفان في خطوتين
# مختلفتين مشكلة قاطعة، وطرف واحد تحذير قرار منسّق موثّق.

_TEXT_EXTS = (".yml", ".yaml", ".md", ".txt", ".json", ".toml",
              ".sh", ".cfg", ".ini", ".html", ".css", ".js")


def _norm(rel_path):
    """مسار نسبي بصيغة posix موحدة للمقارنة."""
    text = str(rel_path).replace(os.sep, "/").strip()
    while text.startswith("./"):
        text = text[2:]
    return text.lstrip("/")


def _looks_like_text_path(value):
    """سلسلة حرفية تشبه مسار ملف نصي نسبيًا؟"""
    if not value or " " in value or value.startswith(("http:", "https:")):
        return False
    return value.endswith(_TEXT_EXTS)


def extract_text_references(source):
    """مسارات ملفات نصية يقرأها مصدر اختبار، من AST ساكنًا.

    يغطي السلسلة الحرفية الكاملة (``".github/workflows/ci.yml"``)
    وذيل ``os.path.join`` الحرفي المتتالي بعد وسيط غير حرفي
    (``join(STUDIO_DIR, ".github", "workflows", "ci.yml")``).
    """
    refs = set()
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) \
                and isinstance(node.value, str):
            if "/" in node.value and _looks_like_text_path(node.value):
                refs.add(_norm(node.value))
        elif isinstance(node, ast.Call):
            func = node.func
            is_join = (isinstance(func, ast.Attribute)
                       and func.attr == "join")
            if not is_join:
                continue
            tail = []
            for arg in reversed(node.args):
                if isinstance(arg, ast.Constant) \
                        and isinstance(arg.value, str):
                    tail.append(arg.value)
                else:
                    break
            tail.reverse()
            if tail and _looks_like_text_path(tail[-1]):
                refs.add(_norm("/".join(tail)))
    return refs


def check_step_order(root, steps):
    """فحص «اختبار التوقع وملفه في الخطوة نفسها».

    ``steps`` قائمة قوائم مسارات نسبية بترتيب التنفيذ (بطاقات
    وخطوات ويب معًا). يرجع {ok, problems, warnings, pairs}
    حيث كل زوج {test, referenced, test_step, referenced_step}
    وترقيم الخطوات من 1 كما تُسمى للمنسّق.
    """
    root = os.fspath(root)
    plan = [[_norm(path) for path in step] for step in steps]
    step_of = {}
    problems = []
    for index, step in enumerate(plan, start=1):
        if not step:
            problems.append("الخطوة %d فارغة" % index)
        for rel_path in step:
            if rel_path in step_of:
                problems.append(
                    "ملف مكرر بين خطوتين: %s في %d و%d"
                    % (rel_path, step_of[rel_path], index))
            else:
                step_of[rel_path] = index
    pairs = []
    warnings = []
    # اختبارات الخطة، واختبارات محلية خارجها تقرأ ملفًا داخلها:
    # الثانية تحذير طرف واحد (اختبار البعيد القديم على ملف جديد).
    candidates = {path for path in step_of
                  if path.startswith("tests/")
                  and path.endswith(".py")}
    tests_dir = os.path.join(root, "tests")
    if os.path.isdir(tests_dir):
        for name in sorted(os.listdir(tests_dir)):
            if name.startswith("test_") and name.endswith(".py"):
                candidates.add("tests/" + name)
    plan_basenames = {os.path.basename(path) for path in step_of
                      if _looks_like_text_path(path)}
    for test_path in sorted(candidates):
        full = os.path.join(root, test_path.replace("/", os.sep))
        try:
            with open(full, encoding="utf-8") as handle:
                source = handle.read()
            # ترشيح سريع: اختبار خارج الخطة لا يذكر اسم أي ملف
            # نصي فيها لا يمكن أن يقرأه، فلا يُحلَّل AST كاملًا.
            if test_path not in step_of and not any(
                    name in source for name in plan_basenames):
                continue
            refs = extract_text_references(source)
        except (OSError, SyntaxError) as exc:
            if test_path in step_of:
                problems.append(
                    "اختبار في الخطة %s لا يُقرأ: %s"
                    % (test_path, exc))
            continue
        for ref in sorted(refs):
            if ref == test_path:
                continue
            test_step = step_of.get(test_path)
            ref_step = step_of.get(ref)
            if test_step is None and ref_step is None:
                continue
            pairs.append({
                "test": test_path, "referenced": ref,
                "test_step": test_step,
                "referenced_step": ref_step})
            if test_step is not None and ref_step is not None:
                if test_step != ref_step:
                    problems.append(
                        "رأس أحمر بين الخطوات: %s (خطوة %d) "
                        "يتوقع نص %s (خطوة %d) — اختبار التوقع "
                        "وملفه في الخطوة نفسها دائمًا، لا يسبق "
                        "أحدهما الآخر (درس CI #545)"
                        % (test_path, test_step, ref, ref_step))
            elif ref_step is not None:
                warnings.append(
                    "%s يتغير في الخطوة %d واختباره القارئ %s "
                    "خارج الخطة: تحقق أن اختبار البعيد الحالي "
                    "يمر على النص الجديد أو ضمّه للخطوة نفسها"
                    % (ref, ref_step, test_path))
            else:
                warnings.append(
                    "%s في الخطوة %d يتوقع نص %s خارج الخطة: "
                    "التوقع على نسخة البعيد الحالية كما هي"
                    % (test_path, test_step, ref))
    return {"ok": not problems, "problems": problems,
            "warnings": warnings, "pairs": pairs}
