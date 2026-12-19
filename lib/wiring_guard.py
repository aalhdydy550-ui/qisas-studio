# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""حارس التوصيل وعقد خطوات اليومي — قراءة ملفات فقط، بلا شبكة.

عيبان تكررا فبُني لهما حارس دائم (2026-12-20):

1. وحدات ``lib`` جديدة تُبنى وتُختبر ولا تُوصَّل بأي كود إنتاجي،
   فتتراكم ميتة بصمت (وُثّقت 13 وحدة قديمة بلا مرجع خارج
   اختباراتها). القياس هنا وجد القديم 15 لا 13: الثلاث عشرة بلا
   أي ذكر إنتاجي، زائد ``smoke_report`` التي مدخلها اليدوي الوحيد
   تشغيلها كوحدة (``python -m``) ولا مستورد إنتاجي لها، و
   ``scene_motion`` الموثقة في AGENTS §11 غير موصولة باليومي
   عمدًا — فدخلتا القائمة بسببهما الصريح بدل إخفائهما. وثلاث
   وحدات جديدة في جولة 20 ديسمبر نفسها بلا مستورد إنتاجي بعد
   (``wiring_guard`` هذا، و``strict``، و``defect_ratchet``؛
   لا أمر CLI جديد وتوصيلها ببوابة ما قبل الدفع أو هجرة
   المستهلكين إليها قرار المنسّق) فهي في القائمة حتى تُوصَّل،
   وحينها يفرض الراتشت حذف بنودها.
2. خطوات ``steps.*`` في ``lib/daily.py`` تُبنى بشكل لا يقرأه أي
   مستهلك (حادثة SFX: مفاتيح داخلية مختلفة عن المتوقع فإشارة
   صفر دائمًا). هذا الحارس يفحص المفتاح الخارجي على الأقل: كل
   مفتاح مكتوب إما مذكور بالاسم في ``tests/test_daily*.py`` أو
   مستهلَك بالاسم في كود إنتاجي خارج ``daily.py``، وإما مسمّى في
   قائمة استثناء موثقة بالسبب.

الراتشت في الاتجاهين: ميت جديد خارج القائمة = فشل، ووحدة في
القائمة صارت موصولة (أو حُذفت) = فشل حتى تُحذف من القائمة،
فيضيق الاستثناء ولا يتسع بصمت. وبالمثل لمفاتيح الخطوات.

كيف يُكشف التوصيل (AST فقط، لا بحث نصي):
- ``import lib.X`` / ``from lib import X`` / ``from lib.X import``
  والاستيراد النسبي، والاستيراد المجرد ``import X`` إن كان X وحدة
  في ``lib`` وليس اسمًا في المكتبة القياسية (حتى لا يُحسب
  ``import queue`` القياسي توصيلًا لوحدة ``queue`` عندنا).
- سلسلة ثابتة تساوي تمامًا اسم الوحدة مؤهلًا بحزمة ``lib``
  (نمط التحميل الكسول ``_LazyModule`` في ``studio.py``)، وسلسلة
  ثابتة تساوي تمامًا اسم ملف الوحدة بامتداده (تحميل بالمسار أو
  تنفيذ بعملية فرعية، مثل ``heretic_local`` و``youtube_upload``).
  المطابقة تامة للسلسلة كلها، فذكر الاسم داخل docstring أو نص
  مساعدة لا يُحسب توصيلًا.
- الكود الإنتاجي = ``studio.py`` + ``lib/*.py`` الأخرى +
  ``scripts/*.py`` إن وجدت. الاستيراد الذاتي لا يُحسب،
  و``lib/__init__.py`` ليست وحدة مرشحة لكنها مستورد إنتاجي.

حدود صريحة (فحص محافظ، لا ادعاء فوق ما يُكشف):
- أسماء الوحدات المبنية ديناميكيًا (تجميع سلاسل أو f-string)
  لا تُكشف؛ لا يوجد منها في الشجرة الحالية وقت البناء.
- سلسلة ثابتة مطابقة تمامًا قد تكون نظريًا سجل توثيق لا تحميلًا؛
  في الشجرة الحالية كلها تحميل كسول أو بالمسار فعليًا، وقبولها
  يمنع إيجابيات كاذبة (وحدة موصولة تُسمى ميتة).
- تشغيل يدوي كوحدة أو من كرون/سكربت خارج جذر الاستوديو لا
  يُكشف ولا يُعدّ توصيلًا هنا.
- عقد الخطوات على المفتاح الخارجي فقط: شكل القيمة الداخلية
  (مفاتيح ``steps.sfx_kit`` الداخلية مثلًا) لا يُفحص؛ يُرجع
  ``inner_keys_literal`` للمفاتيح الداخلية المكتوبة بقاموس حرفي
  كمعلومة لمخطط مستقبلي، بلا بوابة عليها. المستهلك العام الذي
  يمر على كل القيم (``lib/runlog.py`` يقرأ ``status``/``error``
  من أي خطوة) لا يُحسب مستهلكًا بالاسم لأنه لا يتحقق من اسم
  المفتاح ولا شكله.
- كتابة مفتاح خطوة بمفتاح محسوب أو ``update`` بمتغير أو بناء
  قاموس الخطوات كله في مكان آخر لا تُكشف؛ الأشكال المكشوفة هي
  الإسناد بفهرس ثابت (ومتغير وسيط مُسند من فهرس ``steps``)،
  و``setdefault``/``update`` بقاموس حرفي/``__setitem__``،
  وقاموس حرفي ابتدائي تحت مفتاح ``steps``.
"""
import ast
import os
import sys

# الوحدات الميتة المقاسة 2026-12-20: 15 قديمة (13 بلا ذكر +
# smoke_report + scene_motion) + 3 جديدة في جولة اليوم بانتظار
# توصيل المنسّق. حذف أي بند يكون بتوصيل الوحدة فعلًا أو حذفها،
# لا بتوسيع القائمة.
DEAD_ALLOWLIST = {
    "command_allowlist": "قائمة سماح أوامر (v0.1.63) لم تُوصل ببوابة الموافقة",
    "defect_ratchet": "ماسح راتشت عيوب 20 ديسمبر؛ يعمل عبر "
                      "اختباراته في ALWAYS_TESTS ببوابة الدفع",
    "doc_to_md": "تحويل مستندات إلى Markdown (W6) بلا مستهلك إنتاجي",
    "export_verify": "حارس تحقق تصدير لم يُوصل بمسار الإنتاج أو النشر",
    "fetch_public": "جلب صفحات عامة (W1) بلا مستهلك إنتاجي",
    "grade_presets": "درجات جهد أصول سرد (W5) نموذج إعدادات فقط",
    "hook_motion": "عنوان هوك متحرك تجريبي (W1) لم يُعتمد في الخط اليومي",
    "html_to_md": "منظف HTML إلى Markdown (W6) بلا مستهلك إنتاجي",
    "memory_store": "مخزن ذاكرة بميزانية (v0.1.63) بلا توصيل",
    "motion_phases": "مراحل حركة مشاهد؛ الحركة المحلية غير موصولة باليومي",
    "routine_reports": "تقارير روتينات NOTHING NEW (v0.1.63) بلا مستهلك",
    "scene_motion": "حركة مشاهد zoompan؛ AGENTS §11: مكتبات الحركة "
                    "تبقى غير موصولة باليومي إلا بأمر صريح",
    "skill_review": "مراجعة مهارات متعلمة (v0.1.63) بلا توصيل",
    "smoke_report": "مولد تقرير دخان؛ مدخله اليدوي تشغيله كوحدة فقط "
                    "ولا مستورد إنتاجي (الفرق عن 13 الموثقة)",
    "test_identity": "مولد هويات اختبار مزروعة؛ أداة اختبارات بطبيعتها",
    "tool_loop": "انضباط حلقة أدوات للمنسق؛ بلا مستهلك إنتاجي",
    "wiring_guard": "هذا الحارس؛ يعمل عبر اختباراته في "
                    "ALWAYS_TESTS ببوابة الدفع (لا أمر CLI جديد)",
}

_PLAN_ONLY = ("خطة/تقرير يُحفظ في نتيجة daily ويُطبع ملخصه؛ "
              "لا مستهلك بالاسم خارج daily، والمستهلك العام "
              "runlog يقرأ status/error فقط")
_RECORD_ONLY = ("سجل نتيجة/حالة في نتيجة daily للقراءة البشرية "
                "وrunlog العام؛ لا مستهلك بالاسم خارج daily")

# مفاتيح steps مكتوبة في daily بلا ذكر في tests/test_daily*.py
# ولا مستهلك إنتاجي بالاسم — كل واحد بسبب. مفتاح جديد بلا ذكر
# ولا بند هنا = فشل، وبند صار مذكورًا أو لم يعد يُكتب = فشل.
STEPS_EXCEPTIONS = {
    "alphacode_audit": _PLAN_ONLY,
    "dilemma_announcement": "سجل استهلاك إعلان معضلة قديم؛ " + _RECORD_ONLY,
    "flow_plan": _PLAN_ONLY,
    "format_decisions": _RECORD_ONLY,
    "fouda_plan": _PLAN_ONLY,
    "free_motion": _PLAN_ONLY,
    "freefall_patterns": _PLAN_ONLY,
    "google_vids": _PLAN_ONLY,
    "hermes_patterns": _PLAN_ONLY,
    "hook_gate": _RECORD_ONLY,
    "paid_gate": "بوابة مبلغ؛ مذكورة في اختبار خارج test_daily* "
                 "فقط، و" + _RECORD_ONLY,
    "probe_error": "نص خطأ فحص مسجل؛ " + _RECORD_ONLY,
    "scene_motion": _PLAN_ONLY,
    "scene_plan": "خطة مشاهد وإنفاق؛ مذكورة في اختبار خارج "
                  "test_daily* فقط، و" + _RECORD_ONLY,
    "sfx_kit": "خطة مؤثرات؛ حادثة الشكل الداخلي موثقة في رأس "
               "الوحدة، و" + _PLAN_ONLY,
    "similarity": _RECORD_ONLY,
    "tiktok_variant": _RECORD_ONLY,
    "timing_file_missing": "نص غياب ملف توقيت مسجل؛ " + _RECORD_ONLY,
    "token_claim_guard": _PLAN_ONLY,
    "veo_spend": "سجل إنفاق Veo؛ مذكور في اختبار خارج "
                 "test_daily* فقط، و" + _RECORD_ONLY,
    "visual_qc": _RECORD_ONLY,
    "zaka_patterns": _PLAN_ONLY,
}

_STDLIB = getattr(sys, "stdlib_module_names", frozenset())
_PARSE_CACHE = {}


def _parse(path):
    """AST لملف، مع تخزين مؤقت بمفتاح (مسار، mtime، حجم)."""
    st = os.stat(path)
    key = (os.path.abspath(path), st.st_mtime_ns, st.st_size)
    if key not in _PARSE_CACHE:
        with open(path, encoding="utf-8", errors="replace") as fh:
            _PARSE_CACHE[key] = ast.parse(fh.read(), filename=path)
    return _PARSE_CACHE[key]


def _py_files(directory):
    if not os.path.isdir(directory):
        return []
    return [os.path.join(directory, name)
            for name in sorted(os.listdir(directory))
            if name.endswith(".py")]


def _production_files(root):
    files = []
    studio = os.path.join(root, "studio.py")
    if os.path.isfile(studio):
        files.append(studio)
    files.extend(_py_files(os.path.join(root, "lib")))
    files.extend(_py_files(os.path.join(root, "scripts")))
    return files


def _rel(root, path):
    return os.path.relpath(path, root)


def _imported_lib_modules(tree, lib_modules):
    """أسماء وحدات lib التي يشير إليها ملف واحد، من AST فقط."""
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                parts = alias.name.split(".")
                if parts[0] == "lib" and len(parts) > 1:
                    if parts[1] in lib_modules:
                        found.add(parts[1])
                elif parts[0] in lib_modules and parts[0] not in _STDLIB:
                    found.add(parts[0])
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            parts = module.split(".") if module else []
            if node.level > 0:
                if parts:
                    if parts[0] in lib_modules:
                        found.add(parts[0])
                else:
                    for alias in node.names:
                        if alias.name in lib_modules:
                            found.add(alias.name)
            elif parts and parts[0] == "lib":
                if len(parts) > 1:
                    if parts[1] in lib_modules:
                        found.add(parts[1])
                else:
                    for alias in node.names:
                        if alias.name in lib_modules:
                            found.add(alias.name)
            elif parts and parts[0] in lib_modules \
                    and parts[0] not in _STDLIB:
                found.add(parts[0])
        elif isinstance(node, ast.Constant) \
                and isinstance(node.value, str):
            value = node.value
            if value.startswith("lib."):
                parts = value.split(".")
                if len(parts) >= 2 and parts[1] in lib_modules \
                        and all(part.isidentifier()
                                for part in parts[1:]):
                    found.add(parts[1])
            elif value.endswith(".py") and "/" not in value:
                name = value[:-3]
                if name in lib_modules:
                    found.add(name)
    return found


def wiring_report(root, allowlist=None):
    """تقرير توصيل وحدات lib في جذر استوديو.

    يرجع قاموسًا: modules وwired (اسم ← ملفات إنتاجية موصِّلة)
    وunwired وnew_dead (ميت خارج القائمة) وallowlist_now_wired
    وallowlist_missing (بند لوحدة محذوفة) وparse_errors وok
    وproblems (أسماء المخالفين بالعربية).
    """
    root = os.fspath(root)
    if allowlist is None:
        allowlist = DEAD_ALLOWLIST
    lib_dir = os.path.join(root, "lib")
    modules = sorted(
        os.path.splitext(os.path.basename(p))[0]
        for p in _py_files(lib_dir)
        if os.path.basename(p) != "__init__.py")
    module_set = set(modules)
    wired = {name: [] for name in modules}
    parse_errors = []
    for path in _production_files(root):
        try:
            tree = _parse(path)
        except (OSError, SyntaxError) as exc:
            parse_errors.append("%s: %s" % (_rel(root, path), exc))
            continue
        for name in _imported_lib_modules(tree, module_set):
            if os.path.abspath(path) == os.path.abspath(
                    os.path.join(lib_dir, name + ".py")):
                continue  # استيراد ذاتي لا يُحسب توصيلًا
            wired[name].append(_rel(root, path))
    unwired = [name for name in modules if not wired[name]]
    new_dead = [name for name in unwired if name not in allowlist]
    now_wired = sorted(name for name in allowlist
                       if name in module_set and wired[name])
    missing = sorted(name for name in allowlist
                     if name not in module_set)
    problems = []
    if new_dead:
        problems.append("وحدات lib ميتة جديدة بلا توصيل ولا بند "
                        "موثق: " + ", ".join(new_dead))
    if now_wired:
        problems.append("وحدات في قائمة الميتة صارت موصولة — "
                        "احذفها من القائمة: " + ", ".join(now_wired))
    if missing:
        problems.append("بنود قائمة ميتة لوحدات محذوفة — احذفها "
                        "من القائمة: " + ", ".join(missing))
    if parse_errors:
        problems.append("ملفات إنتاجية لم تُقرأ: "
                        + "; ".join(parse_errors))
    return {
        "modules": modules,
        "wired": {name: sorted(files)
                  for name, files in wired.items() if files},
        "unwired": unwired,
        "new_dead": new_dead,
        "allowlist_now_wired": now_wired,
        "allowlist_missing": missing,
        "parse_errors": parse_errors,
        "ok": not problems,
        "problems": problems,
    }


def unwired_modules(root):
    """وحدات lib التي لا يستوردها أي كود إنتاجي، مرتبة."""
    return wiring_report(root)["unwired"]


def _is_steps_expr(node, aliases):
    """هل العقدة تعبير عن قاموس الخطوات نفسه؟"""
    if isinstance(node, ast.Subscript) \
            and isinstance(node.slice, ast.Constant) \
            and node.slice.value == "steps":
        return True
    if isinstance(node, ast.Name) and node.id in aliases:
        return True
    if isinstance(node, ast.Call) \
            and isinstance(node.func, ast.Attribute) \
            and node.func.attr == "get" and node.args \
            and isinstance(node.args[0], ast.Constant) \
            and node.args[0].value == "steps":
        return True
    return False


def _steps_aliases(tree):
    """أسماء متغيرات مُسندة من قاموس الخطوات في ملف واحد."""
    aliases = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and len(node.targets) == 1 \
                and isinstance(node.targets[0], ast.Name):
            value = node.value
            if isinstance(value, ast.BoolOp):
                value = value.values[0]
            if _is_steps_expr(value, aliases):
                aliases.add(node.targets[0].id)
    return aliases


def _dict_literal_keys(node):
    if not isinstance(node, ast.Dict):
        return []
    return [key.value for key in node.keys
            if isinstance(key, ast.Constant)
            and isinstance(key.value, str)]


def _written_steps(tree):
    """مفاتيح steps المكتوبة في daily: {مفتاح: [أسطر]} + داخلي حرفي."""
    aliases = _steps_aliases(tree)
    written = {}
    inner = {}

    def record(key, lineno, value=None):
        written.setdefault(key, []).append(lineno)
        for inner_key in _dict_literal_keys(value):
            inner.setdefault(key, set()).add(inner_key)

    for node in ast.walk(tree):
        if isinstance(node, (ast.Assign, ast.AugAssign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) \
                else [node.target]
            value = getattr(node, "value", None)
            for target in targets:
                chain = []
                current = target
                while isinstance(current, ast.Subscript):
                    if isinstance(current.slice, ast.Constant) \
                            and isinstance(current.slice.value, str):
                        chain.append(current.slice.value)
                    else:
                        chain.append(None)
                    current = current.value
                chain.reverse()
                if "steps" in chain:
                    index = chain.index("steps")
                    if index + 1 < len(chain) and chain[index + 1]:
                        record(chain[index + 1], node.lineno,
                               value if index + 2 == len(chain)
                               else None)
                elif isinstance(current, ast.Name) \
                        and current.id in aliases and chain \
                        and chain[0]:
                    record(chain[0], node.lineno,
                           value if len(chain) == 1 else None)
        elif isinstance(node, ast.Call) \
                and isinstance(node.func, ast.Attribute) \
                and _is_steps_expr(node.func.value, aliases):
            if node.func.attr == "setdefault" and node.args \
                    and isinstance(node.args[0], ast.Constant) \
                    and isinstance(node.args[0].value, str):
                record(node.args[0].value, node.lineno,
                       node.args[1] if len(node.args) > 1 else None)
            elif node.func.attr == "update" and node.args:
                for key in _dict_literal_keys(node.args[0]):
                    record(key, node.lineno)
            elif node.func.attr == "__setitem__" and node.args \
                    and isinstance(node.args[0], ast.Constant) \
                    and isinstance(node.args[0].value, str):
                record(node.args[0].value, node.lineno,
                       node.args[1] if len(node.args) > 1 else None)
        elif isinstance(node, ast.Dict):
            for key, value in zip(node.keys, node.values):
                if isinstance(key, ast.Constant) \
                        and key.value == "steps":
                    for step_key in _dict_literal_keys(value):
                        record(step_key, node.lineno)
    return written, {key: sorted(values)
                      for key, values in sorted(inner.items())}


def _consumed_steps(tree):
    """مفاتيح steps المذكورة بالاسم في ملف مستهلك واحد."""
    aliases = _steps_aliases(tree)
    keys = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Subscript) \
                and _is_steps_expr(node.value, aliases) \
                and isinstance(node.slice, ast.Constant) \
                and isinstance(node.slice.value, str):
            keys.add(node.slice.value)
        elif isinstance(node, ast.Compare) \
                and isinstance(node.left, ast.Constant) \
                and isinstance(node.left.value, str):
            for op, comparator in zip(node.ops, node.comparators):
                if isinstance(op, (ast.In, ast.NotIn)) \
                        and _is_steps_expr(comparator, aliases):
                    keys.add(node.left.value)
        elif isinstance(node, ast.Call):
            func = node.func
            if isinstance(func, ast.Attribute) \
                    and func.attr in ("get", "setdefault") \
                    and _is_steps_expr(func.value, aliases) \
                    and node.args \
                    and isinstance(node.args[0], ast.Constant) \
                    and isinstance(node.args[0].value, str):
                keys.add(node.args[0].value)
            elif isinstance(func, ast.Attribute) \
                    and func.attr in ("assertIn", "assertNotIn") \
                    and len(node.args) >= 2 \
                    and isinstance(node.args[0], ast.Constant) \
                    and isinstance(node.args[0].value, str) \
                    and _is_steps_expr(node.args[1], aliases):
                keys.add(node.args[0].value)
    return keys


def steps_contract(root, exceptions=None):
    """عقد مفاتيح steps بين lib/daily.py ومستهلكيها بالاسم.

    المستهلك = ذكر بالاسم في tests/test_daily*.py أو كود إنتاجي
    خارج daily.py نفسه. يرجع written وconsumed وunconsumed
    وnew_unconsumed (بلا ذكر ولا استثناء) وexception_now_consumed
    وexception_not_written وinner_keys_literal وok وproblems.
    """
    root = os.fspath(root)
    if exceptions is None:
        exceptions = STEPS_EXCEPTIONS
    daily_path = os.path.join(root, "lib", "daily.py")
    written, inner = {}, {}
    parse_errors = []
    if os.path.isfile(daily_path):
        try:
            written, inner = _written_steps(_parse(daily_path))
        except (OSError, SyntaxError) as exc:
            parse_errors.append("lib/daily.py: %s" % exc)
    else:
        parse_errors.append("lib/daily.py: غير موجود")
    consumer_files = []
    tests_dir = os.path.join(root, "tests")
    if os.path.isdir(tests_dir):
        consumer_files.extend(
            os.path.join(tests_dir, name)
            for name in sorted(os.listdir(tests_dir))
            if name.startswith("test_daily") and name.endswith(".py"))
    consumer_files.extend(
        path for path in _production_files(root)
        if os.path.abspath(path) != os.path.abspath(daily_path))
    consumed = {}
    for path in consumer_files:
        try:
            keys = _consumed_steps(_parse(path))
        except (OSError, SyntaxError) as exc:
            parse_errors.append("%s: %s" % (_rel(root, path), exc))
            continue
        for key in keys:
            if key in written:
                consumed.setdefault(key, []).append(_rel(root, path))
    unconsumed = sorted(key for key in written if key not in consumed)
    new_unconsumed = [key for key in unconsumed
                      if key not in exceptions]
    now_consumed = sorted(key for key in exceptions
                          if key in consumed)
    not_written = sorted(key for key in exceptions
                         if key not in written)
    problems = []
    if new_unconsumed:
        problems.append("مفاتيح steps مكتوبة بلا مستهلك بالاسم ولا "
                        "استثناء موثق: " + ", ".join(new_unconsumed))
    if now_consumed:
        problems.append("مفاتيح في استثناءات steps صارت مستهلكة — "
                        "احذفها من الاستثناءات: "
                        + ", ".join(now_consumed))
    if not_written:
        problems.append("استثناءات steps لمفاتيح لم تعد تُكتب — "
                        "احذفها: " + ", ".join(not_written))
    if parse_errors:
        problems.append("ملفات لم تُقرأ: " + "; ".join(parse_errors))
    return {
        "written": {key: sorted(lines)
                    for key, lines in sorted(written.items())},
        "consumed": {key: sorted(files)
                     for key, files in sorted(consumed.items())},
        "unconsumed": unconsumed,
        "new_unconsumed": new_unconsumed,
        "exception_now_consumed": now_consumed,
        "exception_not_written": not_written,
        "inner_keys_literal": inner,
        "parse_errors": parse_errors,
        "ok": not problems,
        "problems": problems,
    }


def check_all(root):
    """الحارسان معًا: {ok, problems, wiring, steps}."""
    wiring = wiring_report(root)
    steps = steps_contract(root)
    problems = wiring["problems"] + steps["problems"]
    return {"ok": not problems, "problems": problems,
            "wiring": wiring, "steps": steps}
