#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""بوابة ما قبل الدفع — تمنع دفع «نص تغيير» (درس CI #401).

المشكلة (2026-12-13): دفعة حملت نصف تغيير تسعيرة Veo Lite
(الكود بسقف 50 واختبارات ما زالت تتوقع 120) ففشل CI بـ11
اختبارًا. الدفع عندنا عبر push-files بقائمة ملفات يدوية، فلا
git diff محلي يفرض فحصًا — هذه البوابة تسد الفجوة:

1. تحدد الملفات المعدّلة منذ آخر دفع ناجح (علامة زمنية في
   ``~/.config/qisas-studio/last-push-marker`` خارج المستودع،
   أو ``--since`` صريح، أو قائمة ``--files``).
2. تربط كل ملف بمجموعات الاختبار المتأثرة (خريطة ملف←اختبارات:
   ``lib/X.py`` ← ``tests/test_X*.py`` وكل اختبار يستورد
   ``lib.X``؛ ``tests/test_Y.py`` ← نفسه؛ ``studio.py`` ←
   عدّ الأوامر والمساعدة والمخطط).
3. تشغّل دائمًا: عدّ الأوامر (الأربعة) + ترويسات الترخيص +
   help-ar — مهما كانت الملفات.
4. تفشل مغلقة: أي اختبار فاشل = كود خروج 1 ورسالة عربية
   تمنع الدفع؛ وغياب العلامة بلا ``--since`` = رفض لا تخمين.

الاستخدام (إلزامي قبل push-files — AGENTS.md §9)::

    python3 scripts/pre_push_gate.py            # فحص منذ العلامة
    python3 scripts/pre_push_gate.py --mark     # بعد دفع ناجح فقط
    python3 scripts/pre_push_gate.py --since "2026-12-13 17:34"
    python3 scripts/pre_push_gate.py --files lib/daily.py,studio.py
    python3 scripts/pre_push_gate.py --dry-run  # عرض الخطة فقط
"""
import os
import re
import subprocess
import sys
import time

# مجموعات تُشغَّل دائمًا مهما تغيّر — عدّ الأوامر الأربعة
# وحارس الترخيص وتغطية المساعدة العربية.
ALWAYS_TESTS = (
    "tests.test_command_schema",
    "tests.test_hermes_cli",
    "tests.test_ibrahim_cli",
    "tests.test_wiring_alphacli",
    "tests.test_license_headers",
    "tests.test_help_ar",
)

# خريطة صريحة مكتبة←اختباراتها (تحسينات UX 2026-12-14):
# مكتبات جديدة اختباراتها لا تحمل اسمها دائمًا (argparse_ar/
# version_info/status_ar داخل test_ux_six) — الربط الصريح
# يضمن تشغيلها عند تغيّر مكتبتها حتى لو تغيّر الاستيراد،
# ويُدمج مع الاكتشاف التلقائي في map_tests لا يستبدله.
LIB_TEST_MAP = {
    "today": ("tests.test_today_2026_12",),
    "argparse_ar": ("tests.test_ux_six_2026_12",),
    "version_info": ("tests.test_ux_six_2026_12",
                     "tests.test_version_help_round8"),
    "status_ar": ("tests.test_ux_six_2026_12",),
    "state_unify": ("tests.test_state_unify",
                    "tests.test_ux_defects_bcd_2026_12"),
    "progress": ("tests.test_progress",),
    "check_cache": ("tests.test_check_cache",),
    "run_record": ("tests.test_long_video_stale_recovery",
                   "tests.test_run_record",
                   "tests.test_run_resume"),
    "concat_mcp": ("tests.test_concat_caption_safe_margin",),
    "command_groups": ("tests.test_command_groups",),
    "help_ar": ("tests.test_help_ar",),
    "daily": ("tests.test_daily", "tests.test_daily_ai"),
}

# ما لا يُعدّ تغييرًا قابلًا للدفع أبدًا.
_SKIP_DIRS = {"__pycache__", ".git", "runs", "backups"}
_SKIP_FILES = {"config.yaml"}
_SKIP_SUFFIXES = (".pyc", ".log", ".tmp")

DEFAULT_MARKER = os.path.join(
    os.path.expanduser("~"), ".config", "qisas-studio",
    "last-push-marker")


class PrePushGateError(Exception):
    """خطأ بوابة الدفع (رسالته عربية)."""


def _is_skipped(rel_path):
    parts = rel_path.split(os.sep)
    if any(p in _SKIP_DIRS for p in parts):
        return True
    if os.path.basename(rel_path) in _SKIP_FILES:
        return True
    return rel_path.endswith(_SKIP_SUFFIXES)


def changed_since(root, since_ts):
    """ملفات معدّلة بعد ``since_ts`` (نسبية، مرتبة، بلا ضجيج)."""
    root = os.path.abspath(root)
    changed = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in _SKIP_DIRS]
        for name in filenames:
            full = os.path.join(dirpath, name)
            rel = os.path.relpath(full, root)
            if _is_skipped(rel):
                continue
            try:
                if os.path.getmtime(full) > since_ts:
                    changed.append(rel)
            except OSError:
                continue
    return sorted(changed)


def _test_module(rel_path):
    """tests/test_x.py ← tests.test_x (أو None لغير الاختبارات)."""
    if rel_path.startswith("tests" + os.sep) \
            and rel_path.endswith(".py") \
            and os.path.basename(rel_path).startswith("test_"):
        return rel_path[:-3].replace(os.sep, ".")
    return None


def _tests_importing(root, lib_stem):
    """اختبارات تستورد lib.<stem> (بحث نصي في tests/)."""
    pattern = re.compile(
        r"(?:from\s+lib\s+import\s+[^\n]*\b%s\b"
        r"|from\s+lib\.%s\s+import"
        r"|import\s+lib\.%s\b)" % (lib_stem, lib_stem, lib_stem))
    found = []
    tests_dir = os.path.join(root, "tests")
    if not os.path.isdir(tests_dir):
        return found
    for name in sorted(os.listdir(tests_dir)):
        if not (name.startswith("test_") and name.endswith(".py")):
            continue
        try:
            with open(os.path.join(tests_dir, name),
                      encoding="utf-8", errors="ignore") as f:
                if pattern.search(f.read()):
                    found.append("tests." + name[:-3])
        except OSError:
            continue
    return found


def map_tests(root, changed_files):
    """خريطة ملف←اختبارات: (وحدات مرتبة، ملفات بلا تغطية).

    ملف lib بلا أي اختبار مرتبط يُبلَّغ في «بلا تغطية» تحذيرًا
    صريحًا — لا يمر بصمت، ولا يُخترع له اختبار.
    """
    root = os.path.abspath(root)
    modules = set(ALWAYS_TESTS)
    uncovered = []
    for rel in changed_files:
        rel = rel.replace("/", os.sep)
        module = _test_module(rel)
        if module:
            modules.add(module)
            continue
        if rel == "studio.py":
            # عدّ/مساعدة/مخطط/ترخيص ضمن ALWAYS أصلًا.
            continue
        if rel.startswith("lib" + os.sep) and rel.endswith(".py"):
            stem = os.path.basename(rel)[:-3]
            linked = list(LIB_TEST_MAP.get(stem, ()))
            linked.extend(_tests_importing(root, stem))
            tests_dir = os.path.join(root, "tests")
            if os.path.isdir(tests_dir):
                for name in os.listdir(tests_dir):
                    if name.startswith("test_" + stem) \
                            and name.endswith(".py"):
                        linked.append("tests." + name[:-3])
            if linked:
                modules.update(linked)
            else:
                uncovered.append(rel)
            continue
        if rel.startswith("scripts" + os.sep) \
                and rel.endswith(".py"):
            stem = os.path.basename(rel)[:-3]
            linked = _tests_importing(root, stem)
            if linked:
                modules.update(linked)
            continue
        # وثائق/إعدادات/أمثلة: حارس الترخيص ضمن ALWAYS يكفي.
    return sorted(modules), uncovered


def build_command(modules, python=None):
    """أمر unittest للوحدات المختارة."""
    return [python or sys.executable, "-m", "unittest"] + list(modules)


def run_gate(root, changed_files, runner=None):
    """شغّل البوابة: يرجع {ok, modules, uncovered, returncode}.

    runner قابل للحقن للاختبارات: runner(cmd, cwd, env) يرجع
    كود خروج. الافتراضي subprocess حقيقي ببيئة نظيفة
    (PYTHONNOUSERSITE محذوف — درس حزم ~/.local).
    """
    modules, uncovered = map_tests(root, changed_files)
    cmd = build_command(modules)
    if runner is None:
        env = dict(os.environ)
        env.pop("PYTHONNOUSERSITE", None)
        env["STUDIO_ENV_RESTORED"] = "1"

        def runner(c, cwd, e):
            return subprocess.run(c, cwd=cwd, env=e).returncode
    else:
        env = None
    rc = runner(cmd, os.path.abspath(root), env)
    return {"ok": rc == 0, "modules": modules,
            "uncovered": uncovered, "returncode": rc,
            "command": cmd}


def read_marker(marker_path=DEFAULT_MARKER):
    """زمن آخر دفع من العلامة، أو None إن غابت (فشل مغلق)."""
    try:
        return os.path.getmtime(marker_path)
    except OSError:
        return None


def write_marker(marker_path=DEFAULT_MARKER, when=None):
    """حدّث علامة آخر دفع — بعد دفع ناجح متحقق فقط."""
    os.makedirs(os.path.dirname(marker_path), exist_ok=True)
    with open(marker_path, "w", encoding="utf-8") as f:
        f.write(time.strftime("%Y-%m-%d %H:%M:%S",
                              time.localtime(when or time.time()))
                + "\n")
    if when is not None:
        os.utime(marker_path, (when, when))
    return marker_path


def parse_since(text):
    """«2026-12-13 17:34» أو «2026-12-13T17:34:00» ← timestamp."""
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M",
                "%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M", "%Y-%m-%d"):
        try:
            return time.mktime(time.strptime(text.strip(), fmt))
        except ValueError:
            continue
    raise PrePushGateError(
        "صيغة --since غير مفهومة: %r — مثال: "
        "\"2026-12-13 17:34\"" % text)
