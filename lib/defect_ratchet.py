# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""راتشت العيوب: منع تكرار فئات عيوب مقاسة، لا إصلاح موضعي (2026-12-20).

المصدر: جولات 19-20 ديسمبر 2026 أظهرت فئات عيوب تتكرر في ملفات
جديدة (بوابات موافقة truthiness بدل ``is True``، وfail-open في
``except``، وابتلاع صامت، وملفات مؤقتة بلا تنظيف مضمون، وفحص
``isinstance`` مع float يفتح ثغرة bool، وJSON بلا ``allow_nan=False``
يمرّر NaN/Infinity). إصلاح كل موضع وحده لا يمنع الموضع التالي؛
هذا الماسح يجعل الفئة نفسها قابلة للقياس والمنع:

- **صفر-تسامح:** أي ظهور جديد = انتهاك. الاستثناء الوحيد مواضع
  قائمة موثقة بالاسم والسبب في ``KNOWN_EXCEPTIONS`` (مقصودة
  تصميميًا أو عيب معروف بانتظار إصلاح ملفه)؛ وإن اختفى موضع
  مستثنى صار الاستثناء نفسه انتهاكًا «قديمًا» يجب حذفه، فلا
  يتحول الاستثناء إلى تصريح دائم لموضع جديد في الدالة نفسها.
- **راتشت بسقف:** فئات قائمة بعدد كبير لا تُصلح دفعة واحدة؛
  سقفها ``BASELINE`` مقاس فعليًا بتاريخه على النطاق أدناه.
  تجاوز السقف انتهاك، والنزول عنه انتهاك أيضًا حتى يُخفَض
  السقف في التعديل نفسه — الراتشت يضيق دائمًا ولا يتراخى.

النطاق: ``lib/**/*.py`` + ``studio.py`` تحت جذر الاستوديو.
المسح AST ساكن فقط: لا شبكة، ولا تنفيذ لأي كود ممسوح، ولا
استيراد له. ``audit(root)`` يعدّ ويعطي أمثلة ``file:line``،
و``check(root)`` يرجع قائمة انتهاكات نصية (فارغة = ناجح).

حدود صريحة (لا ادعاء فوقها):
- بوابة الموافقة تُفحص حين يظهر ``.get()`` بمفتاح موافقة مباشرة
  داخل شرط (if/while/تعبير شرطي/assert/if في comprehension)
  دون مقارنة ``is True``/``is not True``. لا تتبع تدفق بيانات:
  إسناد النتيجة لمتغير ثم فحصه، أو ``d["approved"]``، خارج
  الفحص — يبقى ``is True`` واجبًا هناك بقاعدة المراجعة.
- أسماء مستعارة للوحدات (``import json as _json`` و
  ``from pickle import loads``) تُتتبع على مستوى الملف كله؛
  لا تحليل نطاقات ولا تظليل أسماء محلية.
- ``shell`` بقيمة غير ثابتة يُعدّ انتهاكًا (غير مثبت أنه مغلق)،
  و``allow_nan`` بقيمة غير الثابت False أو عبر ``**kwargs``
  يُعدّ ناقصًا للسبب نفسه: الإثبات على الكود لا على النية.
- فئة ``text_no_errors_replace``: استدعاء بـ``text=True`` أو
  ``universal_newlines=True`` (ثابت) بلا ``errors="replace"``
  ثابتة — بما فيه errors عبر ``**kwargs`` أو بقيمة أخرى
  (strict/ignore/متغير) غير مثبتة. وقيمة text غير ثابتة
  تُعدّ فقط في استدعاء subprocess معروف (run/Popen/...) حتى
  لا تُحسب وسائط text النصية في دوال أخرى.
- فئة الملفات المؤقتة تعدّ الملفات الحاوية على لاحقة المؤقت
  في نصها (لا عدد الوقوعات)، بما فيها التعليقات — مؤشر راتشت
  لا حكم على كل موضع.
"""

import ast
import os

BASELINE_DATE = "2026-12-20"
# مقاس فعليًا في BASELINE_DATE على lib/**/*.py + studio.py بهذا
# الماسح نفسه. أي تعديل يغيّر عددًا يحدّث سقفه هنا في التعديل
# نفسه (خفضًا عند الإصلاح، ولا رفع أبدًا بلا قرار موثق).
BASELINE = {
    # خُفض 2026-12-24 من 135 إلى 122: 13 موضعًا أُصلحت فعليًا
    # (cost_ledger إعادة هيكلة تحويل + تحذير عكس صريح،
    # secret_guard غياب/عطل gitignore مميَّز وقفل مجلد فشل
    # مغلق ومؤقت mkstemp، backup_snapshot تقليم صريح الفشل،
    # وnotify/pending_tracker حذف قفل زائد بعد mkstemp،
    # وتنظيفات حذف بـsuppress موثقة). وقبله 2026-12-23 من 141.
    "except_pass": 122,
    # خُفض 2026-12-24 من 51 إلى 50: secret_guard لم يعد يكتب
    # مؤقتًا باسم متوقع (mkstemp عشوائي 0600). وقبله 21 ديسمبر.
    "tmp_files": 50,
    # خُفض 20 ديسمبر من 110: استُبدل فحص النوع الرقمي بـtype()
    # في كل النطاق؛ الباقي 2 موضعا فحص قيمة قياسية
    # (str, int, float, bool) في command_schema وstudio.py
    # يقبلان bool قصدًا كقيمة قياسية لا كرقم.
    "isinstance_float": 2,
    # خُفض 20 ديسمبر من 242 إلى صفر بإضافة allow_nan=False
    # لكل json.dump/dumps في النطاق كله.
    "json_no_allow_nan": 0,
    # أُضيفت 21 ديسمبر بسقف صفر بعد إصلاح المواضع كلها:
    # كانت 104 من 108 عملية text=True بلا errors="replace"
    # (فك ترميز صارم يفجّر communicate عند بايتات تالفة من
    # أدوات خارجية)؛ أُضيف errors="replace" لها كلها في
    # التعديل نفسه فصار العدد صفرًا من أول قياس للفئة.
    "text_no_errors_replace": 0,
}

ZERO_TOLERANCE_CATEGORIES = (
    "shell_true",
    "dangerous_call",
    "bare_except",
    "mktemp",
    "except_fail_open",
    "approval_truthiness",
    "parse_error",
)
RATCHET_CATEGORIES = tuple(BASELINE)
ALL_CATEGORIES = ZERO_TOLERANCE_CATEGORIES + RATCHET_CATEGORIES

APPROVAL_KEYS = frozenset(
    ("approved", "consent", "allow", "authorized", "confirmed"))
_FAIL_OPEN_DICT_KEYS = frozenset(
    ("ok", "allowed", "allow", "approved", "ready", "success"))
# مجمّعة عمدًا حتى لا يعدّ الماسح تعريف النمط نفسه ملفًا مؤقتًا؛
# الملف لا يستخدم أي ملف مؤقت، واختبار المسح الذاتي يثبت ذلك.
_TMP_NEEDLE = "." + "tmp"
_EXAMPLE_LIMIT = 10

# مواضع قائمة عند القياس، كلٌّ بسببها. المفتاح (فئة، ملف، دالة)
# لا رقم سطر حتى لا تنكسر بإزاحة أسطر، والعدد سقف للموضع نفسه:
# ظهور إضافي في الدالة نفسها انتهاك، واختفاء الموضع يجعل
# الاستثناء قديمًا يجب حذفه (يفشل check حتى يُحذف).
KNOWN_EXCEPTIONS = (
    {
        "category": "except_fail_open",
        "path": "lib/fetch_public.py",
        "function": "_robots_allows",
        "count": 1,
        "reason": "robots.txt تالف يُسمح مع تسجيل صريح؛ بوابة "
                  "أدب جلب لا بوابة موافقة أو مال",
    },
    {
        "category": "except_fail_open",
        "path": "lib/round_pack.py",
        "function": "_is_binary",
        "count": 1,
        "reason": "فشل فك UTF-8 يعني ثنائيًا بالتعريف؛ True هنا "
                  "تصنيف لا سماح",
    },
    {
        "category": "except_fail_open",
        "path": "lib/run_record.py",
        "function": "is_process_alive",
        "count": 1,
        "reason": "PermissionError من kill(pid, 0) تعني "
                  "العملية موجودة بلا صلاحية؛ True صحيحة دلاليًا",
    },
    {
        "category": "except_fail_open",
        "path": "lib/star_gate.py",
        "function": "check_star_gate",
        "count": 2,
        "reason": "fail-open مقصود وموثق بتحذير stderr عند "
                  "تعذر السؤال/الفحص؛ بوابة نجمة لا موافقة مال",
    },
)


def _dotted_name(node):
    """اسم منقط لعقدة Name/Attribute، أو None لغيرهما."""
    parts = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if not isinstance(node, ast.Name):
        return None
    parts.append(node.id)
    return ".".join(reversed(parts))


def _alias_maps(tree):
    """خرائط أسماء مستعارة على مستوى الملف: وحدات ودوال مستوردة."""
    modules = {}   # اسم محلي -> وحدة أصلية (json/os/pickle/tempfile)
    functions = {}  # اسم محلي -> (وحدة، دالة) من from-import
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.asname:
                    modules[alias.asname] = alias.name
                else:
                    modules[alias.name.split(".")[0]] = \
                        alias.name.split(".")[0]
        elif isinstance(node, ast.ImportFrom) and node.module:
            for alias in node.names:
                functions[alias.asname or alias.name] = (
                    node.module, alias.name)
    return modules, functions


def _resolved_call(node, modules, functions):
    """(وحدة، دالة) لاستدعاء بعد حل الأسماء المستعارة، أو None."""
    func = node.func
    if isinstance(func, ast.Name):
        if func.id in functions:
            return functions[func.id]
        return (None, func.id)
    if isinstance(func, ast.Attribute):
        dotted = _dotted_name(func)
        if dotted is None:
            return (None, func.attr)
        head, _, rest = dotted.partition(".")
        module = modules.get(head, head)
        return (module, rest)
    return None


def _contains_float(node):
    """هل عقدة نوع isinstance تحوي float (مباشرة/ tuple / اتحاد)؟"""
    if isinstance(node, ast.Name):
        return node.id == "float"
    if isinstance(node, ast.Tuple):
        return any(_contains_float(elt) for elt in node.elts)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr):
        return _contains_float(node.left) or _contains_float(node.right)
    return False


def _is_fail_open_value(node):
    """قيمة إرجاع تفتح الباب: True أو allow أو ما يبدأ/يعلن بها."""
    if isinstance(node, ast.Constant):
        return node.value is True or node.value == "allow"
    if isinstance(node, (ast.Tuple, ast.List)) and node.elts:
        return _is_fail_open_value(node.elts[0])
    if isinstance(node, ast.Dict):
        for key, value in zip(node.keys, node.values):
            if (isinstance(key, ast.Constant)
                    and key.value in _FAIL_OPEN_DICT_KEYS
                    and isinstance(value, ast.Constant)
                    and value.value is True):
                return True
    return False


class _Scanner:
    """زائر AST واحد لملف واحد؛ يجمع (فئة، سطر، دالة)."""

    def __init__(self, tree):
        self.findings = []
        self.modules, self.functions = _alias_maps(tree)
        self._approval_checked = set()

    def _add(self, category, node, function):
        self.findings.append(
            (category, getattr(node, "lineno", 0), function))

    def scan(self, tree):
        self._visit(tree, function="<module>", in_except=False)
        return self.findings

    def _visit(self, node, function, in_except):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            qualname = node.name if function == "<module>" else \
                function + "." + node.name
            for child in node.decorator_list + list(node.args.defaults):
                self._visit(child, function, in_except)
            for child in node.body:
                # إرجاع داخل دالة متداخلة ليس إرجاع المعالج نفسه.
                self._visit(child, qualname, in_except=False)
            return
        if isinstance(node, ast.ClassDef):
            qualname = node.name if function == "<module>" else \
                function + "." + node.name
            for child in node.decorator_list + node.bases:
                self._visit(child, function, in_except)
            for child in node.body:
                self._visit(child, qualname, in_except=False)
            return
        if isinstance(node, ast.Lambda):
            self._visit(node.body, function, in_except=False)
            return
        if isinstance(node, ast.ExceptHandler):
            if node.type is None:
                self._add("bare_except", node, function)
            if len(node.body) == 1 and (
                    isinstance(node.body[0], ast.Pass)
                    or (isinstance(node.body[0], ast.Expr)
                        and isinstance(node.body[0].value, ast.Constant)
                        and node.body[0].value.value is Ellipsis)):
                self._add("except_pass", node, function)
            if node.type is not None:
                self._visit(node.type, function, in_except)
            for child in node.body:
                self._visit(child, function, in_except=True)
            return
        if isinstance(node, ast.Return) and in_except:
            if node.value is not None and _is_fail_open_value(node.value):
                self._add("except_fail_open", node, function)
        if isinstance(node, ast.Call):
            self._check_call(node, function)
        for test in self._condition_tests(node):
            self._check_approval(test, function)
        for child in ast.iter_child_nodes(node):
            self._visit(child, function, in_except)

    @staticmethod
    def _condition_tests(node):
        if isinstance(node, (ast.If, ast.While, ast.IfExp, ast.Assert)):
            return [node.test]
        if isinstance(node, ast.comprehension):
            return list(node.ifs)
        return []

    def _check_approval(self, test, function):
        # عقد .get() المستثناة: طرف مباشر في مقارنة is/is not True.
        exempt = set()
        for sub in ast.walk(test):
            if isinstance(sub, ast.Compare):
                operands = [sub.left] + list(sub.comparators)
                for op, left, right in zip(
                        sub.ops, operands, operands[1:]):
                    if not isinstance(op, (ast.Is, ast.IsNot)):
                        continue
                    for side, other in ((left, right), (right, left)):
                        if (isinstance(other, ast.Constant)
                                and other.value is True):
                            exempt.add(id(side))
        for sub in ast.walk(test):
            if id(sub) in exempt or id(sub) in self._approval_checked:
                continue
            if (isinstance(sub, ast.Call)
                    and isinstance(sub.func, ast.Attribute)
                    and sub.func.attr == "get"
                    and sub.args
                    and isinstance(sub.args[0], ast.Constant)
                    and sub.args[0].value in APPROVAL_KEYS):
                self._approval_checked.add(id(sub))
                self._add("approval_truthiness", sub, function)

    def _check_call(self, node, function):
        for keyword in node.keywords:
            if keyword.arg == "shell":
                value = keyword.value
                proven_off = isinstance(value, ast.Constant) and (
                    value.value is False or value.value is None
                    or value.value == 0)
                if not proven_off:
                    self._add("shell_true", node, function)
        resolved = _resolved_call(node, self.modules, self.functions)
        if resolved is None:
            return
        module, name = resolved
        # text/universal_newlines بلا errors="replace" ثابتة:
        # فك ترميز مخرجات أداة خارجية بالصارم الافتراضي يفجّر
        # communicate عند أول بايت تالف.
        keywords = {keyword.arg: keyword.value
                    for keyword in node.keywords if keyword.arg}
        text_value = keywords.get("text")
        if text_value is None:
            text_value = keywords.get("universal_newlines")
        if text_value is not None:
            proven_text = isinstance(text_value, ast.Constant) \
                and text_value.value is True
            unproven_subprocess = (
                module == "subprocess"
                and name in ("run", "Popen", "check_output",
                             "check_call", "call", "getoutput",
                             "getstatusoutput")
                and not (isinstance(text_value, ast.Constant)
                         and text_value.value in (False, None, 0)))
            errors_value = keywords.get("errors")
            proven_replace = isinstance(errors_value, ast.Constant) \
                and errors_value.value == "replace"
            if (proven_text or unproven_subprocess) \
                    and not proven_replace:
                self._add("text_no_errors_replace", node, function)
        if module in (None, "builtins") and name in ("eval", "exec"):
            self._add("dangerous_call", node, function)
        elif module == "os" and name == "system":
            self._add("dangerous_call", node, function)
        elif module == "pickle" and name in ("loads", "load"):
            self._add("dangerous_call", node, function)
        if name == "mktemp" and module in (None, "tempfile"):
            self._add("mktemp", node, function)
        elif (isinstance(node.func, ast.Attribute)
                and node.func.attr == "mktemp"):
            self._add("mktemp", node, function)
        if (module is None and name == "isinstance"
                and len(node.args) >= 2
                and _contains_float(node.args[1])):
            self._add("isinstance_float", node, function)
        if module == "json" and name in ("dump", "dumps"):
            proven = any(
                keyword.arg == "allow_nan"
                and isinstance(keyword.value, ast.Constant)
                and keyword.value.value is False
                for keyword in node.keywords)
            if not proven:
                self._add("json_no_allow_nan", node, function)


def _scan_files(root):
    """قائمة ملفات النطاق مرتبة، أو ValueError إن غاب الجذر/أجزاؤه."""
    root = os.fspath(root)
    lib_dir = os.path.join(root, "lib")
    studio_py = os.path.join(root, "studio.py")
    if not os.path.isdir(lib_dir):
        raise ValueError("لا مجلد lib تحت الجذر: %s" % root)
    if not os.path.isfile(studio_py):
        raise ValueError("لا studio.py تحت الجذر: %s" % root)
    paths = []
    for dirpath, dirnames, filenames in os.walk(lib_dir):
        dirnames[:] = sorted(
            name for name in dirnames if name != "__pycache__")
        for filename in sorted(filenames):
            if filename.endswith(".py"):
                paths.append(os.path.join(dirpath, filename))
    paths.append(studio_py)
    return root, paths


def _scan(root):
    """نتائج خام: {فئة: [(مسار نسبي، سطر، دالة)]} وعدد الملفات."""
    root, paths = _scan_files(root)
    results = {category: [] for category in ALL_CATEGORIES}
    for path in paths:
        relative = os.path.relpath(path, root).replace(os.sep, "/")
        try:
            with open(path, "rb") as handle:
                data = handle.read()
        except OSError as exc:
            results["parse_error"].append(
                (relative, 0, "<unreadable: %s>" % exc.__class__.__name__))
            continue
        text = data.decode("utf-8", errors="replace")
        for lineno, line in enumerate(text.splitlines(), 1):
            if _TMP_NEEDLE in line:
                results["tmp_files"].append(
                    (relative, lineno, "<module>"))
                break
        try:
            tree = ast.parse(data, filename=relative)
        except (SyntaxError, ValueError):
            results["parse_error"].append((relative, 0, "<module>"))
            continue
        for category, lineno, function in _Scanner(tree).scan(tree):
            results[category].append((relative, lineno, function))
    for category in results:
        results[category].sort()
    return results, len(paths)


def audit(root, example_limit=_EXAMPLE_LIMIT):
    """عدّ كل فئة مع أمثلة file:line (حتى example_limit لكل فئة).

    يرجع قاموسًا: كل فئة -> {"count": عدد, "examples": [...]}،
    إضافة إلى "_meta" بالنطاق وعدد الملفات وتاريخ السقف.
    """
    if type(example_limit) is not int or example_limit < 0:
        raise ValueError("example_limit عدد صحيح غير سالب")
    results, files_scanned = _scan(root)
    report = {}
    for category in ALL_CATEGORIES:
        findings = results[category]
        report[category] = {
            "count": len(findings),
            "examples": [
                "%s:%d" % (path, lineno)
                for path, lineno, _function in findings[:example_limit]
            ],
        }
    report["_meta"] = {
        "root": os.fspath(root),
        "scope": "lib/**/*.py + studio.py",
        "files_scanned": files_scanned,
        "baseline_date": BASELINE_DATE,
    }
    return report


def _validate_baseline(baseline):
    problems = []
    if not isinstance(baseline, dict):
        return ["baseline ليس قاموسًا"]
    for category in RATCHET_CATEGORIES:
        if category not in baseline:
            problems.append("baseline ينقصه سقف %s" % category)
        elif type(baseline[category]) is not int \
                or baseline[category] < 0:
            problems.append(
                "سقف %s ليس عددًا صحيحًا غير سالب" % category)
    for category in baseline:
        if category not in RATCHET_CATEGORIES:
            problems.append("baseline فيه فئة غير راتشت: %s" % category)
    return problems


def _validate_exceptions(exceptions):
    """يرجع (مشكلات، {(فئة، ملف، دالة): عدد مسموح})."""
    problems = []
    allowed = {}
    if exceptions is None:
        return ["exceptions ليست قائمة"], allowed
    for entry in exceptions:
        if not isinstance(entry, dict):
            problems.append("استثناء ليس قاموسًا: %r" % (entry,))
            continue
        category = entry.get("category")
        path = entry.get("path")
        function = entry.get("function")
        count = entry.get("count")
        reason = entry.get("reason")
        if category not in ZERO_TOLERANCE_CATEGORIES:
            problems.append(
                "استثناء لفئة ليست صفر-تسامح: %r" % (category,))
            continue
        if not isinstance(path, str) or not path \
                or not isinstance(function, str) or not function:
            problems.append("استثناء بلا ملف/دالة: %r" % (entry,))
            continue
        if type(count) is not int or count < 1:
            problems.append(
                "عدد استثناء %s في %s ليس صحيحًا موجبًا"
                % (category, path))
            continue
        if not isinstance(reason, str) or not reason.strip():
            problems.append(
                "استثناء %s في %s بلا سبب موثق" % (category, path))
            continue
        key = (category, path, function)
        if key in allowed:
            problems.append("استثناء مكرر للموضع نفسه: %r" % (key,))
            continue
        allowed[key] = count
    return problems, allowed


def check(root, baseline=None, exceptions=None):
    """قائمة انتهاكات نصية؛ فارغة تعني النطاق ملتزم بالراتشت.

    صفر-تسامح: أي ظهور فوق الاستثناءات الموثقة، وأي استثناء
    قديم اختفى موضعه. راتشت: العدد يجب أن يساوي السقف تمامًا؛
    فوقه تجاوز، وتحته واجب خفض السقف في التعديل نفسه.
    """
    if baseline is None:
        baseline = BASELINE
    if exceptions is None:
        exceptions = KNOWN_EXCEPTIONS
    violations = _validate_baseline(baseline)
    problems, allowed = _validate_exceptions(exceptions)
    violations.extend(problems)
    results, _files = _scan(root)

    for category in ZERO_TOLERANCE_CATEGORIES:
        grouped = {}
        for path, lineno, function in results[category]:
            grouped.setdefault((path, function), []).append(lineno)
        for (path, function), linenos in sorted(grouped.items()):
            allowance = allowed.get((category, path, function), 0)
            if len(linenos) > allowance:
                excess = linenos[allowance:]
                violations.append(
                    "صفر-تسامح %s: %d ظهورًا غير مستثنى في %s "
                    "(%s) أسطر %s"
                    % (category, len(excess), path, function,
                       ", ".join(str(line) for line in excess[:5])))
        for (exc_category, path, function), allowance in \
                sorted(allowed.items()):
            if exc_category != category:
                continue
            actual = len(grouped.get((path, function), []))
            if actual < allowance:
                violations.append(
                    "استثناء قديم %s في %s (%s): المسموح %d "
                    "والموجود %d — احذف الاستثناء أو اخفض عدده، "
                    "الراتشت يضيق ولا يحتفظ بتصريح فارغ"
                    % (category, path, function, allowance, actual))

    if isinstance(baseline, dict):
        for category in RATCHET_CATEGORIES:
            ceiling = baseline.get(category)
            if type(ceiling) is not int or ceiling < 0:
                continue
            actual = len(results[category])
            if actual > ceiling:
                examples = ", ".join(
                    "%s:%d" % (path, lineno)
                    for path, lineno, _fn in results[category][:5])
                violations.append(
                    "راتشت %s: العدد %d تجاوز سقف %d (منذ %s) — "
                    "أصلح المواضع الجديدة؛ أمثلة: %s"
                    % (category, actual, ceiling, BASELINE_DATE,
                       examples))
            elif actual < ceiling:
                violations.append(
                    "راتشت %s: العدد %d نزل عن سقف %d — اخفض "
                    "BASELINE[%r] إلى %d في التعديل نفسه حتى "
                    "يضيق الراتشت ولا يتراخى"
                    % (category, actual, ceiling, category, actual))
    return violations
