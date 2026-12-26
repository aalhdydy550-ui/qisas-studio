#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""حارس ترتيب خطوات الدفع: اختبار التوقع وملفه في خطوة واحدة.

درس CI #545 (26 ديسمبر 2026): دُفع ``.github/workflows/ci.yml``
الجديد (شظايا متوازية) عبر الويب في خطوة، وبقي
``tests/test_ci_skips.py`` المتوقع نصه في خطوة أخرى، فبقي رأس
أحمر ساعات بين الخطوتين. القاعدة: اختبار يقرأ ملفًا نصيًا
ويتوقع محتواه (``ci.yml`` مثالًا) وملفُه المتوقَّع لا يسبق
أحدهما الآخر ولا يتأخر عنه — إن كانا معًا في خطة دفع متعددة
الخطوات (بطاقات push-files وخطوات ويب) وجب أن يكونا في
الخطوة نفسها، وإلا رفض قبل فتح أي بطاقة/خطوة أولى.

لماذا سكربت مستقل لا تعديل في ``lib/push_batch_guard.py``:
ذلك الملف داخل دفعة الـ24 الجارية (26 ديسمبر 2026) فلم يُلمس.
نقطة التوصيل الدقيقة بعد هبوط الدفعة: انقل
``extract_text_references`` و``check_step_order`` إلى
``lib/push_batch_guard.py``، واستدعِ ``check_step_order`` من
``lib/pre_push_gate.py:check_batch_completeness`` بجانب
``check_card_plan`` (الخطوات = بطاقات ``--cards`` مضافًا إليها
خطوة الويب إن وُجدت في موضعها من الترتيب)، وأضف
``tests.test_push_step_order_guard_2026_12`` إلى
``ALWAYS_TESTS`` بوسمها في ``MODULE_TAGS``، ثم احذف هذا
السكربت وحدّث استيراد اختباره. حتى ذلك الحين يُشغَّل يدويًا:

    python3 scripts/push_step_order_guard.py \\
        --steps ".github/workflows/ci.yml;tests/test_ci_skips.py"

الخطوات مفصولة بـ``;`` وملفات كل خطوة بفواصل، بترتيب التنفيذ.
الخروج 1 عند أي مشكلة (فشل مغلق)، و0 إن سلم الترتيب.

حدود صريحة:
- المراجع النصية تُستخرج ساكنًا من AST: سلاسل مسار حرفية
  (امتداد نصي معروف أو ``/``) ووسائط ``os.path.join`` الحرفية
  المتتالية في آخر النداء (نمط ``join(STUDIO_DIR, ".github",
  "workflows", "ci.yml")``). المسارات المبنية ديناميكيًا
  (f-string/تجميع/متغير) لا تُكشف.
- المشكلة القاطعة: الطرفان في الخطة وفي خطوتين مختلفتين.
  طرف واحد فقط في الخطة تحذير لا رفض: تغيير ملف بلا اختباره
  القارئ قد يكسر اختبار البعيد القديم، وتغيير اختبار بلا ملفه
  يعني توقعه على نسخة البعيد الحالية — كلاهما قرار منسّق
  موثّق، لا كسر ترتيب مؤكد كحالة الخطوتين.
- لا يفحص محتوى التوقع نفسه؛ بوابة ما قبل الدفع والمجموعة
  الكاملة على شجرة الخطوة الواحدة يفعلان ذلك.
"""
import argparse
import ast
import os
import sys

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


def _main(argv=None):
    parser = argparse.ArgumentParser(
        description="حارس ترتيب خطوات الدفع: اختبار التوقع "
                    "وملفه في خطوة واحدة (درس CI #545)")
    parser.add_argument("--root", default=".",
                        help="جذر شجرة الاستوديو")
    parser.add_argument(
        "--steps", required=True,
        help="خطوات بترتيب التنفيذ مفصولة بـ; وملفاتها بفواصل")
    args = parser.parse_args(argv)
    steps = [[path.strip() for path in step.split(",")
              if path.strip()]
             for step in args.steps.split(";")]
    report = check_step_order(args.root, steps)
    for warning in report["warnings"]:
        print("تحذير: " + warning)
    for problem in report["problems"]:
        print("مشكلة: " + problem)
    if report["ok"]:
        print("ترتيب الخطوات سليم: لا اختبار توقع منفصل عن ملفه "
              "بخطوة (أزواج مفحوصة: %d)" % len(report["pairs"]))
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(_main())
