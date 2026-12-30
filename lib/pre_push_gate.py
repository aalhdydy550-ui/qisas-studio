#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""بوابة ما قبل الدفع — تمنع دفع «نص تغيير» (درس CI #401).

المشكلة (2026-12-13): دفعة حملت نصف تغيير تسعيرة Veo Lite
(الكود بسقف 50 واختبارات ما زالت تتوقع 120) ففشل CI بـ11
اختبارًا. الدفع عندنا عبر push-files بقائمة ملفات يدوية، فلا
git diff محلي يفرض فحصًا — هذه البوابة تسد الفجوة:

1. تحدد الملفات المعدّلة بمقارنة بصمة blob المحلية (SHA-1
   بصيغة git) ضد البعيد نفسه على GitHub — لا بعلامة آخر دفع
   وحدها. الدرس (2026-12-16): علامة الدفع قفزت فوق ملفين
   محليين (``lib/daily_brief.py`` واختباره) فقالت البوابة
   «0 ملفات معدلة» رغم اختلافهما عن البعيد وكاد إصلاح يضيع.
   العلامة الزمنية (``~/.config/qisas-studio/last-push-marker``)
   صارت معلومة مساعدة وتحذيرًا عند اختلافها عن البعيد، لا
   مصدر الحقيقة. إن تعذر الوصول للبعيد تفشل البوابة مغلقة
   برسالة «لم يُتحقق من البعيد» — لا ادعاء صفر تعديلات أبدًا
   (تجاوز صريح فقط بـ``--allow-unverified-remote`` مع قائمة
   العلامة وتحذير ظاهر). تبقى ``--since``/``--files`` متاحة.
   جلب البعيد نفسه هادئ ضد حد معدل GitHub (429): بصمات
   البعيد تُكاش 15 دقيقة (``remote-shas-cache.json`` بجوار
   العلامة) فالتشغيلات المتقاربة لا تنادي GitHub أصلًا،
   وعند 429 لا إعادة محاولة داخل التشغيل ولا في تشغيلات
   لاحقة قبل انتهاء تهدئة محفوظة متصاعدة (15 دقيقة تتضاعف
   حتى ساعتين، أو Retry-After إن أُعلن أيهما أطول) — فشل
   مغلق يذكر موعد المحاولة التالية، بلا طرق متقارب وبلا
   تجاوز حدود. ``--mark`` بعد دفع ناجح يبطل الكاش لأن
   البعيد تغيّر، و``--refresh-remote`` يجبر إعادة جلب
   (لكنه لا يتجاوز تهدئة 429).
2. تربط كل ملف بمجموعات الاختبار المتأثرة (خريطة ملف←اختبارات:
   ``lib/X.py`` ← ``tests/test_X*.py`` وكل اختبار يستورد
   ``lib.X``؛ ``tests/test_Y.py`` ← نفسه؛ ``studio.py`` ←
   عدّ الأوامر والمساعدة والمخطط).
3. تشغّل دائمًا: عدّ الأوامر (الأربعة) + ترويسات الترخيص +
   help-ar — مهما كانت الملفات.
4. تفشل مغلقة: أي اختبار فاشل = كود خروج 1 ورسالة عربية
   تمنع الدفع؛ وغياب العلامة بلا ``--since`` = رفض لا تخمين.
5. وسوم ونطاق (2026-12-23، نمط تصنيف garak بلا تثبيته):
   كل وحدة موسومة بفئة خطر وبند قائمة (``MODULE_TAGS``)،
   والتشغيل متوازٍ معزول (انظر ``run_gate``). **تضييق
   النطاق افتراضيًا لأي مسح**: أي مسح استكشافي أو تطويري
   يبدأ بالأضيق الذي يجيب السؤال — وحدة واحدة، أو فئة
   خطر واحدة (``scope="license"`` مثلًا)، أو المتأثر
   بالتغيير فقط (``scope="dev"``) — ولا يتوسع للكامل
   إلا قبل الدفع أو عند شك حقيقي؛ المسح الواسع المتكرر
   بلا حاجة هو ما جعل البوابة 15–17 دقيقة. النطاق
   الكامل (``scope="full"``) هو الافتراضي في ``run_gate``
   ويبقى إلزاميًا قبل أي دفع — النطاق الضيق للتطوير فقط
   ولا يصلح بديلًا عن بوابة الدفع أبدًا. عزل كل عامل لا
   يقف عند TMPDIR: XDG_CACHE_HOME/XDG_CONFIG_HOME/
   XDG_DATA_HOME/XDG_STATE_HOME وPYTHONPYCACHEPREFIX
   وMPLCONFIGDIR مجلدات خاصة بالعامل تحت مجلده المؤقت
   (انظر ``_clean_env`` لسبب إبقاء HOME الحقيقي وحدّ
   الحالة المشتركة الباقي).
6. سجل إصابة JSONL (2026-12-24، توصيل نمط garak في
   ``lib/token_claim_guard.py`` بمستدعٍ إنتاجي): كل رفض
   بوابة — وحدة اختبار فاشلة، أو نطاق مجهول، أو تعذر
   التحقق من البعيد في سكربت البوابة — يُلحق سطرًا منقّح
   الأسرار بـ``~/.config/qisas-studio/gate-hits.jsonl``
   (يُبدَّل بـ``QISAS_GATE_HIT_LOG``، وقيمته الفارغة
   تعطيل صريح). النجاح لا يكتب شيئًا، وفشل كتابة السجل
   تحذير ظاهر لا يخفي حكم البوابة ولا يقلبه.

7. TMPDIR على قرص مساحة العمل (2026-12-26): مجلد عمال
   البوابة المؤقت كان يُنشأ في ``/tmp`` (tmpfs ‏512M) فامتلأ
   مرتين في يوم واحد وعطّل البوابة، ونجحت يدويًا بـTMPDIR
   على قرص مساحة العمل. الآن القاعدة افتراضيًا
   ``<parent>/.<root-name>-gate-tmp`` (قرص مساحة العمل
   نفسه لكن خارج شجرة الاستوديو: داخلها التقطت فحوص
   الشجرة الحية نسخًا متداخلة وأسقطت test_doctor و
   test_license_headers، 26 ديسمبر 2026) ويُبدَّل بـ
   ``QISAS_GATE_TMPDIR`` خارج الشجرة؛ و
   ``ensure_gate_tmpdir`` يثبّت TMPDIR/TEMP/TMP لعملية
   البوابة نفسها إن غاب أو أشار إلى ``/tmp``، ويحترم قيمة
   صريحة خارج ``/tmp``. التنظيف: مجلد التشغيل يُحذف كله
   عند الانتهاء، ومخلفات تشغيلات مقتولة (بادئة
   ``pre-push-gate-`` وحدها داخل قاعدتنا وعمرها فوق 6
   ساعات) تُنظَّف — لا يُلمس أي ملف آخر أبدًا.

8. حارس اكتمال الدفعة وترتيب بطاقاتها (2026-12-26،
   ``lib/push_batch_guard.py`` موصول هنا وفي السكربت):
   بعد تحديد الدفعة وقبل أي اختبار، كل وحدة موصولة في
   ملفات توصيل الدفعة يجب أن تكون فيها أو على البعيد
   (درس CI #541)، وخطة بطاقات ``--cards`` تُفحص كاملة
   قبل البطاقة الأولى فلا حالة وسيطة مكسورة. تعذر
   التحقق من البعيد = فشل مغلق لهذا الفحص أيضًا —
   ``--allow-unverified-remote`` لا يعفيه، لأن «فحص
   اختباري فقط» هو ما مرّر توصيلًا بلا وحدته.

الاستخدام (إلزامي قبل push-files — AGENTS.md §9)::

    python3 scripts/pre_push_gate.py            # مقارنة ضد البعيد
    python3 scripts/pre_push_gate.py --mark     # بعد دفع ناجح فقط
    python3 scripts/pre_push_gate.py --since "2026-12-13 17:34"
    python3 scripts/pre_push_gate.py --files lib/daily.py,studio.py
    python3 scripts/pre_push_gate.py --dry-run  # عرض الخطة فقط
"""
import fnmatch
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import suppress

from lib import push_batch_guard as _push_batch_guard
from lib import token_claim_guard as _token_claim_guard

# مجموعات تُشغَّل دائمًا مهما تغيّر — عدّ الأوامر الأربعة
# وحارس الترخيص وتغطية المساعدة العربية.
ALWAYS_TESTS = (
    "tests.test_command_schema",
    "tests.test_hermes_cli",
    "tests.test_ibrahim_cli",
    "tests.test_wiring_alphacli",
    "tests.test_license_headers",
    "tests.test_help_ar",
    "tests.test_doc_numbers",
    # حواجز دائمة (2026-12-20): راتشت فئات العيوب وحارس
    # التوصيل يعملان في كل دفعة مهما كانت الملفات.
    "tests.test_defect_ratchet",
    "tests.test_wiring_guard",
    "tests.test_permanent_guards",
    # حارس الكود الميت (2026-12-21): استيراد غير مستخدم في
    # cinematic_animation أسقط CI #515/#516 رغم نجاح البوابة.
    "tests.test_dead_code_guard_2026_12",
    # حارس حظر التحريك المحلي في الخط اليومي (2026-12-24):
    # plan_motion_direction احتوت plan_motion فأسقطت CI #530
    # رغم نجاح البوابة لأن الوحدة لم تكن في النطاق.
    "tests.test_scene_motion",
    # حارس اكتمال دفعة الدفع وترتيب بطاقاتها (2026-12-26):
    # توصيل بلا وحدته أسقط CI #541، وترتيب بطاقتين كسر
    # حالة وسيطة — فحصه في كل دفعة مهما كانت الملفات.
    "tests.test_push_batch_guard_2026_12",
    # حارس ترتيب خطوات الدفع (2026-12-26 مساءً): اختبار توقع
    # انفصل عن ملفه بخطوة فبقي CI #545 أحمر — فحصه كل دفعة.
    "tests.test_push_step_order_guard_2026_12",
)

# وسوم تصنيف لكل وحدة دائمة (2026-12-23، نمط garak):
# فئة خطر قصيرة قابلة للتصفية بـscope + بند القائمة الذي
# تحرسه الوحدة. وحدة متأثرة بالتغيير بلا وسم صريح تأخذ
# وسم "affected" الافتراضي في tag_for — لا وحدة بلا وسم.
MODULE_TAGS = {
    "tests.test_command_schema":
        {"risk": "commands", "checklist": "AGENTS §9 عدّ الأوامر"},
    "tests.test_hermes_cli":
        {"risk": "commands", "checklist": "AGENTS §9 عدّ الأوامر"},
    "tests.test_ibrahim_cli":
        {"risk": "commands", "checklist": "AGENTS §9 عدّ الأوامر"},
    "tests.test_wiring_alphacli":
        {"risk": "commands", "checklist": "AGENTS §9 عدّ الأوامر"},
    "tests.test_license_headers":
        {"risk": "license", "checklist": "AGENTS §9 ترويسات الترخيص"},
    "tests.test_help_ar":
        {"risk": "help-ar", "checklist": "AGENTS §9 المساعدة العربية"},
    "tests.test_doc_numbers":
        {"risk": "docs", "checklist": "أرقام الوثائق الحية"},
    "tests.test_defect_ratchet":
        {"risk": "guards", "checklist": "AGENTS §23 راتشت العيوب"},
    "tests.test_wiring_guard":
        {"risk": "wiring", "checklist": "AGENTS §23 حارس التوصيل"},
    "tests.test_permanent_guards":
        {"risk": "guards", "checklist": "AGENTS §23 الحواجز الدائمة"},
    "tests.test_dead_code_guard_2026_12":
        {"risk": "dead-code", "checklist": "حارس الكود الميت"},
    "tests.test_scene_motion":
        {"risk": "motion-ban", "checklist": "حظر التحريك المحلي اليومي"},
    "tests.test_push_batch_guard_2026_12":
        {"risk": "push-batch",
         "checklist": "اكتمال الدفعة وترتيب بطاقاتها (CI #541)"},
    "tests.test_push_step_order_guard_2026_12":
        {"risk": "push-step-order",
         "checklist": "اختبار التوقع وملفه خطوة واحدة (CI #545)"},
}

_DEFAULT_TAG = {"risk": "affected",
                "checklist": "AGENTS §9 متأثر بالتغيير"}

# نطاقات محجوزة: الكامل قبل الدفع، والضيق للتطوير.
SCOPE_FULL = "full"
SCOPE_DEV = "dev"


def tag_for(module):
    """وسم وحدة: {risk, checklist} — لا وحدة بلا وسم."""
    return dict(MODULE_TAGS.get(module, _DEFAULT_TAG))


def tags_for(modules):
    """{وحدة: وسمها} لقائمة وحدات."""
    return {module: tag_for(module) for module in modules}


def risk_categories():
    """فئات الخطر المعروفة القابلة للتصفية بـscope."""
    return sorted({tag["risk"] for tag in MODULE_TAGS.values()}
                  | {_DEFAULT_TAG["risk"]})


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
_SKIP_DIRS = {"__pycache__", ".git", "runs", "backups",
              ".ruff_cache", "queue", ".gate-tmp"}
_SKIP_FILES = {"config.yaml"}
_SKIP_SUFFIXES = (".pyc", ".log", ".tmp")

DEFAULT_MARKER = os.path.join(
    os.path.expanduser("~"), ".config", "qisas-studio",
    "last-push-marker")

# كاش بصمات البعيد وتهدئة حد المعدل (429) — ملف واحد بجوار
# العلامة. الكاش الطازج يغني عن جولة مجلدات كاملة (~36 نداء
# get_file_contents) في كل تشغيل بوابة، والتهدئة المحفوظة
# تمنع إعادة الطرق في التشغيل التالي مباشرة.
REMOTE_CACHE_NAME = "remote-shas-cache.json"
DEFAULT_REMOTE_CACHE = os.path.join(
    os.path.dirname(DEFAULT_MARKER), REMOTE_CACHE_NAME)
REMOTE_CACHE_TTL = 15 * 60          # عمر الكاش المقبول
RATE_LIMIT_BASE_COOLDOWN = 15 * 60  # أول تهدئة بعد 429
RATE_LIMIT_MAX_COOLDOWN = 2 * 3600  # سقف التضاعف

# سجل إصابة البوابة JSONL — بجوار العلامة وكاش البعيد.
# المستدعي الإنتاجي record_gate_rejection أدناه (رفض
# run_gate وسكربت scripts/pre_push_gate.py)؛ الكتابة
# والتنقيح في lib/token_claim_guard.record_gate_hit.
GATE_HIT_LOG_NAME = "gate-hits.jsonl"
DEFAULT_GATE_HIT_LOG = os.path.join(
    os.path.dirname(DEFAULT_MARKER), GATE_HIT_LOG_NAME)
GATE_HIT_LOG_ENV = "QISAS_GATE_HIT_LOG"

# البعيد الذي تُقارَن ضده البصمات — مصدر الحقيقة، لا العلامة.
DEFAULT_OWNER = "aalhdydy550-ui"
DEFAULT_REPO = "qisas-studio"
DEFAULT_GITHUB_CLI = "/opt/hatch/bin/github"


def _is_skipped_dir(name):
    # مؤقتات بوابة قديمة داخل الشجرة (.gate-tmp) أو
    # متداخلة (pre-push-gate-*) لا تُعدّ تغييرًا أبدًا.
    return (name in _SKIP_DIRS or name.startswith(".venv")
            or name.endswith("-gate-tmp")
            or name.startswith(GATE_TMP_PREFIX))


class PrePushGateError(Exception):
    """خطأ بوابة الدفع (رسالته عربية)."""


class RateLimitedError(PrePushGateError):
    """حد معدل GitHub (429) — توقف هادئ لا إعادة متقاربة.

    retry_after: ثواني Retry-After المعلنة إن وُجدت.
    cooldown_until: نهاية التهدئة المحفوظة (timestamp) بعد
    أن يسجلها fetch_remote_shas_info.
    """

    def __init__(self, message, retry_after=None,
                 cooldown_until=None):
        super().__init__(message)
        self.retry_after = retry_after
        self.cooldown_until = cooldown_until


def _is_skipped(rel_path):
    parts = rel_path.replace("/", os.sep).split(os.sep)
    if any(_is_skipped_dir(p) for p in parts):
        return True
    if os.path.basename(rel_path) in _SKIP_FILES:
        return True
    return rel_path.endswith(_SKIP_SUFFIXES)


def changed_since(root, since_ts):
    """ملفات معدّلة بعد ``since_ts`` (نسبية، مرتبة، بلا ضجيج)."""
    root = os.path.abspath(root)
    changed = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames
                       if not _is_skipped_dir(d)]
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


def _tests_referencing_source(root, filename):
    """اختبارات تذكر ملف مصدر باسمه نصيًا (حارس يقرأ المصدر).

    درس CI #530 (2026-12-24): test_scene_motion قرأ
    lib/daily.py بمسار نصي دون استيراده، فلم يدخل نطاق
    البوابة رغم تغيير daily.py وأسقط CI. أي اختبار يذكر
    "daily.py" مقتبسًا يُعدّ متأثرًا بتغييره — إيجابي كاذب
    محتمل أرخص من ثقب نطاق.
    """
    pattern = re.compile(r"[\"'](?:[^\"']*[/\\])?%s[\"']"
                         % re.escape(filename))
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


def _affected_modules(root, changed_files):
    """(وحدات مرتبة، بلا تغطية) للمتأثر بالتغيير وحده،
    بلا ALWAYS_TESTS — أساس نطاق التطوير الضيق."""
    root = os.path.abspath(root)
    modules = set()
    uncovered = []
    for rel in changed_files:
        rel = rel.replace("/", os.sep)
        module = _test_module(rel)
        if module:
            modules.add(module)
            continue
        if rel == "studio.py":
            # عدّ/مساعدة/مخطط/ترخيص ضمن ALWAYS أصلًا، وحراس
            # يقرؤون studio.py نصيًا يدخلون بالإحالة النصية.
            modules.update(
                _tests_referencing_source(root, "studio.py"))
            continue
        if rel.startswith("lib" + os.sep) and rel.endswith(".py"):
            stem = os.path.basename(rel)[:-3]
            linked = list(LIB_TEST_MAP.get(stem, ()))
            linked.extend(_tests_importing(root, stem))
            linked.extend(_tests_referencing_source(
                root, os.path.basename(rel)))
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
            linked.extend(_tests_referencing_source(
                root, os.path.basename(rel)))
            if linked:
                modules.update(linked)
            continue
        # وثائق/إعدادات/أمثلة: حارس الترخيص ضمن ALWAYS يكفي.
    return sorted(modules), uncovered


def map_tests(root, changed_files):
    """خريطة ملف←اختبارات: (وحدات مرتبة، ملفات بلا تغطية).

    المتأثر بالتغيير + ALWAYS_TESTS دائمًا — هذا النطاق
    الكامل الإلزامي قبل الدفع. ملف lib بلا أي اختبار
    مرتبط يُبلَّغ في «بلا تغطية» تحذيرًا صريحًا — لا يمر
    بصمت، ولا يُخترع له اختبار.
    """
    affected, uncovered = _affected_modules(root, changed_files)
    return sorted(set(ALWAYS_TESTS) | set(affected)), uncovered


def select_scope(root, changed_files, scope=SCOPE_FULL):
    """(وحدات مرتبة، بلا تغطية) حسب النطاق المطلوب.

    - "full" (الافتراضي): الكامل قبل الدفع — المتأثر +
      ALWAYS_TESTS، بلا أي تضييق.
    - "dev": ضيق أثناء التطوير — المتأثر بالتغيير فقط.
    - فئة خطر واحدة أو قائمة فئات (من risk_categories):
      وحدات النطاق الكامل الموسومة بتلك الفئات فقط.
    فئة مجهولة أو تصفية بلا أي وحدة = PrePushGateError
    (فشل مغلق: نطاق ضيق صامت فارغ يبدو نجاحًا وهو لا شيء).
    """
    if scope == SCOPE_FULL:
        return map_tests(root, changed_files)
    if scope == SCOPE_DEV:
        return _affected_modules(root, changed_files)
    categories = [scope] if isinstance(scope, str) \
        else list(scope)
    known = risk_categories()
    unknown = [c for c in categories if c not in known]
    if unknown:
        raise PrePushGateError(
            "نطاق/فئة خطر مجهولة: %s — المعروف: full, dev, %s"
            % (", ".join(map(str, unknown)),
               ", ".join(known)))
    modules, uncovered = map_tests(root, changed_files)
    selected = [m for m in modules
                if tag_for(m)["risk"] in categories]
    if not selected:
        raise PrePushGateError(
            "النطاق %s لا يطابق أي وحدة في هذه الدفعة — "
            "لا نجاح فارغ صامت" % ", ".join(categories))
    return selected, uncovered


def build_command(modules, python=None, failfast=True):
    """أمر unittest للوحدات المختارة.

    -v يسمّي كل اختبار قبل تشغيله فيظهر اسم الفاشل فورًا في
    السجل لا بعد 17 دقيقة نقاط؛ و-f يقف عند أول فشل للتشخيص
    (23 ديسمبر 2026: فشل واحد غير مفصّل تجاوز مهلة الجولة).
    إعادة التشغيل بعد الإصلاح تكشف التالي — لا إخفاء، تسلسل.
    """
    cmd = [python or sys.executable, "-m", "unittest", "-v"]
    if failfast:
        cmd.append("-f")
    return cmd + list(modules)


def _default_workers():
    """حد العمال الافتراضي: min(4, عدد الأنوية)."""
    return min(4, os.cpu_count() or 1)


# مجلدات حالة خاصة بكل عامل تحت مجلده المؤقت: متغير
# بيئة ← مجلد فرعي. الكاش والإعداد والبيانات والحالة
# (XDG) وبايت كود بايثون وكاش matplotlib كانت كلها
# مشتركة بين العمال المتوازين رغم عزل TMPDIR وحده —
# تزاحم __pycache__ في شجرة المستودع وكاش ~/.cache
# (منه check_cache) أخطرها.
_WORKER_ENV_DIRS = {
    "XDG_CACHE_HOME": "cache",
    "XDG_CONFIG_HOME": "config",
    "XDG_DATA_HOME": "data",
    "XDG_STATE_HOME": "state",
    "PYTHONPYCACHEPREFIX": "pycache",
    "MPLCONFIGDIR": "mplconfig",
}


# قاعدة مؤقتات البوابة على قرص مساحة العمل (بند 7 أعلاه):
# شقيقة للجذر خارج شجرته افتراضيًا، QISAS_GATE_TMPDIR
# يبدّلها بشرط خارج الشجرة (داخلها يُتجاهل ويُرجع
# للافتراضي فلا تعود النسخ المتداخلة).
GATE_TMP_ENV = "QISAS_GATE_TMPDIR"
GATE_TMP_DIRNAME = ".gate-tmp"
GATE_TMP_PREFIX = "pre-push-gate-"
GATE_TMP_STALE_SECONDS = 6 * 3600


def _inside_tree(path, root):
    """هل path هو root أو داخله؟ (بعد تطبيع المسارين)."""
    root_abs = os.path.abspath(root)
    path_abs = os.path.abspath(path)
    return path_abs == root_abs or path_abs.startswith(
        root_abs + os.sep)


def _default_gate_tmp_base(root):
    """الافتراضي: شقيقة للجذر على قرصه، خارج شجرته.

    ``<parent>/.<root-name>-gate-tmp`` — لاستوديو في
    ``~/workspace/studio`` يعني ``~/workspace/.studio-
    gate-tmp``: قرص مساحة العمل لا tmpfs ‏/tmp، وخارج
    الشجرة فلا تلتقطها فحوص الشجرة الحية ولا تُنسخ
    متداخلة في نسخ ci-tree (26 ديسمبر 2026).
    """
    root_abs = os.path.abspath(root)
    parent = os.path.dirname(root_abs) or root_abs
    name = os.path.basename(root_abs) or "studio"
    return os.path.join(parent, ".%s-gate-tmp" % name)


def gate_tmp_base(root, environ=None):
    """قاعدة مؤقتات البوابة: تجاوز البيئة أو الشقيقة.

    الافتراضي شقيقة للجذر خارج شجرته على قرص مساحة العمل
    لا tmpfs ‏/tmp (512M) الذي عطّل البوابة مرتين
    2026-12-26، ولا داخل الشجرة (نسخ متداخلة أسقطت
    test_doctor/test_license_headers في اليوم نفسه).
    تجاوز صريح فارغ أو داخل الشجرة يُتجاهل ويُرجع
    للافتراضي، لا يُفسَّر مسارًا داخل الشجرة أبدًا.
    """
    env = os.environ if environ is None else environ
    override = str(env.get(GATE_TMP_ENV) or "").strip()
    if override:
        resolved = os.path.abspath(os.path.expanduser(override))
        if not _inside_tree(resolved, root):
            return resolved
    return _default_gate_tmp_base(root)


def _prepare_gate_tmp_base(base, now=None):
    """أنشئ القاعدة ونظّف مخلفاتنا القديمة وحدها.

    يُحذف فقط مجلد (لا رابط رمزي) داخل قاعدتنا اسمه يبدأ
    ببادئة تشغيلاتنا وعمره فوق GATE_TMP_STALE_SECONDS —
    مخلفات تشغيل مقتول. أي اسم آخر، وأي تشغيل حديث (قد
    يكون بوابة متوازية جارية)، لا يُلمس أبدًا.
    """
    os.makedirs(base, exist_ok=True)
    now = time.time() if now is None else now
    try:
        names = os.listdir(base)
    except OSError:
        return base
    for name in names:
        if not name.startswith(GATE_TMP_PREFIX):
            continue
        path = os.path.join(base, name)
        try:
            if os.path.islink(path) or not os.path.isdir(path):
                continue
            if now - os.path.getmtime(path) \
                    <= GATE_TMP_STALE_SECONDS:
                continue
        except OSError:
            continue
        shutil.rmtree(path, ignore_errors=True)
    return base


def ensure_gate_tmpdir(root, environ=None):
    """ثبّت TMPDIR لعملية البوابة على قرص مساحة العمل.

    إن غاب TMPDIR أو أشار إلى /tmp (tmpfs الصغير) أو إلى
    داخل شجرة الاستوديو (نسخ متداخلة) يُوجَّه
    TMPDIR/TEMP/TMP إلى gate_tmp_base ويُصفَّر كاش
    tempfile (لا يُثبَّت) فيُعاد قراءته من البيئة ويسري
    على العملية نفسها وأبنائها؛ قيمة صريحة خارج /tmp
    وخارج الشجرة تُحترم كما هي (تجاوز يدوي مقصود).
    يرجع المسار الساري فعليًا.
    """
    env = os.environ if environ is None else environ
    current = str(env.get("TMPDIR") or "").strip()
    if current:
        resolved = os.path.abspath(os.path.expanduser(current))
        if resolved != "/tmp" and not resolved.startswith(
                "/tmp" + os.sep) \
                and not _inside_tree(resolved, root):
            return resolved
    base = _prepare_gate_tmp_base(gate_tmp_base(root, env))
    for var in ("TMPDIR", "TEMP", "TMP"):
        env[var] = base
    if environ is None:
        # تصفير الكاش لا تثبيته: gettempdir يعيد قراءة
        # TMPDIR من البيئة، فلا يبقى مسار محذوف عالقًا
        # إن استُعيدت البيئة لاحقًا (استدعاء داخل عملية).
        tempfile.tempdir = None
    return base


def _clean_env(tmpdir):
    """بيئة عامل معزولة: بلا PYTHONNOUSERSITE (درس حزم
    ~/.local)، وSTUDIO_ENV_RESTORED=1، وTMPDIR خاص بالعامل
    وحده فلا تتزاحم ملفات tempfile بين العمليات المتوازية،
    ومجلدات _WORKER_ENV_DIRS الخاصة بالعامل تحت tmpdir.

    HOME يبقى الحقيقي قصدًا لا سهوًا: HOME مؤقت يخفي حزم
    ~/.local (سبب حذف PYTHONNOUSERSITE أصلًا)، ويشغّل
    حارس HOME المؤقت في ensure-env/setup-env (فحص فقط/
    رفض، AGENTS §23)، ويمنع studio.py من إضافة مجلدات
    أدوات الـhome إلى PATH. الحد الباقي بصراحة: حالة
    مكتوبة بمسارات expanduser مباشرة (~/.qisas-studio
    و~/.config/qisas-studio في وحدات قديمة) تبقى مشتركة
    بين العمال — عزلها يستلزم HOME مؤقتًا أو ترحيل تلك
    الوحدات إلى XDG، وكلاهما خارج إصلاح آمن بلا كسر.
    QISAS_CHECK_CACHE_DIR يُحذف حتى يسري XDG_CACHE_HOME
    الخاص بالعامل على check_cache بدل كاش مشترك مفروض
    من بيئة الأب.
    """
    env = dict(os.environ)
    env.pop("PYTHONNOUSERSITE", None)
    # سبب الجديد (29 ديسمبر 2026): PYTHONDONTWRITEBYTECODE
    # الموروث يمنع كتابة بايت كود العامل أصلًا فيُحمرّ اختبار
    # عزل البوابة كاذبًا في أي بيئة تضبطه — يُنزع كسابقيه.
    env.pop("PYTHONDONTWRITEBYTECODE", None)
    env.pop("QISAS_CHECK_CACHE_DIR", None)
    env["STUDIO_ENV_RESTORED"] = "1"
    env["TMPDIR"] = tmpdir
    env["TEMP"] = tmpdir
    env["TMP"] = tmpdir
    for var, subdir in _WORKER_ENV_DIRS.items():
        env[var] = os.path.join(tmpdir, subdir)
    return env


def _run_one_module(index, module, root, tmp_root,
                    module_runner, print_lock):
    """وحدة واحدة في عملية مستقلة بمجلد مؤقت خاص بها.

    المخرجات تُطبع كتلة واحدة فور انتهاء الوحدة (لا انتظار
    لنهاية البوابة كلها) فيظهر اسم الفاشل لحظتها، والقفل
    يمنع تداخل كتل العمال المتوازين في السجل.
    """
    tmpdir = os.path.join(
        tmp_root, "%03d-%s" % (index, module))
    os.makedirs(tmpdir, exist_ok=True)
    # مجلدات العزل موجودة فعلًا قبل الإطلاق: أدوات كثيرة
    # تفترض وجود XDG_*/MPLCONFIGDIR ولا تنشئها بنفسها.
    for subdir in _WORKER_ENV_DIRS.values():
        os.makedirs(os.path.join(tmpdir, subdir),
                    exist_ok=True)
    cmd = build_command([module])
    env = _clean_env(tmpdir)
    started = time.perf_counter()
    output = ""
    if module_runner is not None:
        rc = module_runner(module, cmd, root, env)
    else:
        try:
            proc = subprocess.run(
                cmd, cwd=root, env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True, errors="replace")
            rc = proc.returncode
            output = proc.stdout or ""
        except OSError as exc:
            # تعذر إطلاق العملية فشل مغلق باسم الوحدة،
            # لا مرور صامت ولا إسقاط لبقية الوحدات.
            rc = 1
            output = "تعذر تشغيل %s: %s\n" % (module, exc)
    seconds = time.perf_counter() - started
    status = "نجحت" if rc == 0 else "فشلت"
    with print_lock:
        print("[بوابة الدفع] %s %s (%.1f ثانية، كود %d)"
              % (module, status, seconds, rc), flush=True)
        if output:
            print(output, end="" if output.endswith("\n")
                  else "\n", flush=True)
    return {"module": module, "returncode": rc,
            "seconds": seconds}


def _run_modules_parallel(modules, root, max_workers=None,
                          module_runner=None, tmp_base=None):
    """شغّل كل الوحدات متوازية بحد عمال وعزل لكل عامل.

    كل وحدة عملية subprocess مستقلة (module_runner منفذ
    حقن للاختبارات: module_runner(module, cmd, cwd, env)
    يرجع كود خروج) ببيئة _clean_env المعزولة (TMPDIR
    ومجلدات XDG/PYTHONPYCACHEPREFIX خاصة بها). كل
    الوحدات تُشغَّل دائمًا — فشل وحدة لا يلغي الباقي
    (لا إضعاف للبوابة) — وأي فشل يجعل الكود الكلي غير
    صفري. مجلدات العمال المؤقتة تحت مجلد واحد يُنظَّف
    كله عند الانتهاء مهما كانت النتيجة.
    مجلد التشغيل تحت tmp_base أو gate_tmp_base(root)
    (قرص مساحة العمل، لا /tmp — بند 7) ويُنظَّف كله عند
    الانتهاء مهما كانت النتيجة فلا مخلفات.
    يرجع {ok, returncode, failed_modules, timings,
    workers, returncodes, tmp_base} وfailed_modules
    بترتيب الوحدات الأصلي لا ترتيب الانتهاء.
    """
    modules = list(modules)
    if max_workers is None:
        workers = _default_workers()
    else:
        workers = int(max_workers)
    workers = max(1, min(workers, len(modules) or 1))
    print_lock = threading.Lock()
    if tmp_base and _inside_tree(tmp_base, root):
        tmp_base = None  # داخل الشجرة: الافتراضي الخارجي
    base = _prepare_gate_tmp_base(
        tmp_base or gate_tmp_base(root))
    with tempfile.TemporaryDirectory(
            prefix=GATE_TMP_PREFIX, dir=base) as tmp_root:
        with ThreadPoolExecutor(max_workers=workers) as pool:
            results = list(pool.map(
                lambda item: _run_one_module(
                    item[0], item[1], root, tmp_root,
                    module_runner, print_lock),
                enumerate(modules)))
    failed = [r["module"] for r in results
              if r["returncode"] != 0]
    return {"ok": not failed,
            "returncode": 0 if not failed else 1,
            "failed_modules": failed,
            "timings": {r["module"]: r["seconds"]
                        for r in results},
            "workers": workers,
            "returncodes": {r["module"]: r["returncode"]
                            for r in results},
            "tmp_base": base}


def _resolve_hit_log_path(hit_log_path, injected=False):
    """مسار سجل الإصابة الفعلي أو None للتعطيل.

    صريح ("" تعطيل) ← QISAS_GATE_HIT_LOG ("" تعطيل) ←
    الافتراضي بجوار العلامة. injected=True (runner أو
    module_runner محقون، أي منفذ اختبار) بلا صريح وبلا
    متغير بيئة = بلا كتابة، فلا تلوث اختبارات الوحدات
    سجل الإنتاج؛ المسار الإنتاجي الحقيقي (سكربت البوابة
    بلا حقن) يسجل تلقائيًا عند كل رفض.
    """
    if hit_log_path is not None:
        return hit_log_path or None
    env_value = os.environ.get(GATE_HIT_LOG_ENV)
    if env_value is not None:
        return env_value or None
    if injected:
        return None
    return DEFAULT_GATE_HIT_LOG


def record_gate_rejection(input_summary, reason,
                          hit_log_path=None,
                          gate_name="pre_push_gate"):
    """سجّل رفض بوابة سطرَ إصابة JSONL منقّح الأسرار.

    المستدعي الإنتاجي لسجل garak في token_claim_guard:
    run_gate عند فشل وحدة/نطاق مجهول، وسكربت البوابة
    عند تعذر التحقق من البعيد. يرجع المسار المكتوب أو
    None عند التعطيل/فشل الكتابة — فشل السجل تحذير
    ظاهر على stderr ولا يرفع استثناء يخفي حكم البوابة
    الأصلي (الرفض قائم أصلًا، والسجل تدقيق لا حكم).
    """
    path = _resolve_hit_log_path(hit_log_path)
    if not path:
        return None
    try:
        _token_claim_guard.record_gate_hit(
            path, gate_name, input_summary, "rejected",
            reason)
    except OSError as exc:
        print("تحذير: تعذر كتابة سجل إصابة البوابة %s: %s"
              % (path, exc), file=sys.stderr, flush=True)
        return None
    return path


def check_batch_completeness(root, changed_files,
                             remote_files, cards=None):
    """حارس اكتمال الدفعة قبل أي بطاقة — فشل مغلق.

    يلفّ ``lib.push_batch_guard``: فحص الوحدات الموصولة
    في ملفات توصيل الدفعة (فيها أو على البعيد)، وإن
    أُعطيت خطة ``cards`` (قائمة قوائم بترتيب الدفع)
    فحص ترتيبها كاملة ومطابقة اتحادها للدفعة نفسها —
    خطة لغير هذه الدفعة لا تحرسها. ``remote_files``
    None (لم يُتحقق من البعيد) مشكلة صريحة لا إعفاء.
    يرجع {ok, problems, wired, card_plan} ولا يرفع؛
    الرفض والخروج مسؤولية سكربت البوابة.
    """
    problems = []
    wired = None
    card_plan = None
    if remote_files is None:
        problems.append(
            "لم يُتحقق من البعيد فلا يمكن فحص اكتمال "
            "الدفعة (وحدة موصولة بلا ملفها في الدفعة أو "
            "على البعيد درس CI #541) — البوابة تفشل "
            "مغلقة قبل أي بطاقة، و--allow-unverified-"
            "remote لا يعفي هذا الفحص")
        return {"ok": False, "problems": problems,
                "wired": None, "card_plan": None}
    wired = _push_batch_guard.check_wired_modules_in_batch(
        root, changed_files, remote_files)
    problems.extend(wired["problems"])
    if cards is not None:
        planned = [rel for card in cards for rel in card]
        if sorted(set(planned)) != sorted(set(changed_files)):
            problems.append(
                "خطة البطاقات لا تطابق الدفعة: في الخطة "
                "لا الدفعة %s، وفي الدفعة لا الخطة %s — "
                "افحص خطة الدفعة نفسها قبل أي بطاقة"
                % (sorted(set(planned) - set(changed_files)),
                   sorted(set(changed_files) - set(planned))))
        card_plan = _push_batch_guard.check_card_plan(
            root, cards, remote_files)
        problems.extend(card_plan["problems"])
        # اختبار توقع وملفه في الخطوة نفسها (درس CI #545):
        # خطوات الخطة هي البطاقات بترتيبها، وخطوة ويب إن
        # وُجدت تدخل في موضعها من cards نفسها.
        step_order = _push_batch_guard.check_step_order(
            root, cards)
        problems.extend(step_order["problems"])
        card_plan["step_order"] = step_order
    return {"ok": not problems, "problems": problems,
            "wired": wired, "card_plan": card_plan}


def run_gate(root, changed_files, runner=None,
             max_workers=None, module_runner=None,
             scope=SCOPE_FULL, hit_log_path=None):
    """شغّل البوابة: يرجع {ok, modules, uncovered,
    returncode, command, failed_modules, timings, workers,
    parallel, scope, tags, returncodes, hit_log_path,
    gate_hits_logged}.

    scope: "full" افتراضيًا وهو الإلزامي قبل الدفع؛
    "dev" أو فئة/فئات خطر نطاق ضيق أثناء التطوير فقط
    (انظر select_scope ورأس الوحدة بند 5).

    الافتراضي توازٍ آمن (2026-12-23): كل وحدة اختبار في
    عملية subprocess مستقلة بحد عمال min(4, الأنوية)
    وبيئة معزولة لكل عامل (_clean_env: TMPDIR ومجلدات
    XDG/PYTHONPYCACHEPREFIX خاصة، PYTHONNOUSERSITE
    محذوف — درس حزم ~/.local — وSTUDIO_ENV_RESTORED=1)
    تُنظَّف بعده. كل الوحدات تُشغَّل، واسم الفاشل يظهر
    فور انتهاء وحدته، وأي فشل = كود غير صفري. كان
    التشغيل عملية unittest واحدة متسلسلة (15–17 دقيقة)
    وتوازيها بلا عزل غير آمن.

    كل رفض يُسجَّل سطر إصابة JSONL منقّحًا (رأس الوحدة
    بند 6): وحدة فاشلة لكل وحدة، ونطاق مجهول قبل أي
    تشغيل. hit_log_path صريح يفرض المسار ("" تعطيل)؛
    بلا صريح يسري QISAS_GATE_HIT_LOG ثم الافتراضي في
    المسار الإنتاجي وحده — الحقن الاختباري بلا صريح
    وبلا متغير بيئة لا يكتب سجل الإنتاج.

    runner المحقون للاختبارات يبقى المسار القديم كما هو
    حرفيًا: runner(cmd, cwd, env=None) مرة واحدة بالأمر
    الكامل ويرجع كود خروج. module_runner منفذ حقن
    للمسار المتوازي وحده (انظر _run_modules_parallel).
    """
    injected = runner is not None or module_runner is not None
    resolved_hit_log = _resolve_hit_log_path(
        hit_log_path, injected=injected)
    try:
        modules, uncovered = select_scope(
            root, changed_files, scope)
    except PrePushGateError as exc:
        record_gate_rejection(
            "scope=%s changed=%d"
            % (scope, len(changed_files or [])),
            str(exc), hit_log_path=resolved_hit_log or "")
        raise
    cmd = build_command(modules)
    root = os.path.abspath(root)
    if runner is not None:
        rc = runner(cmd, root, None)
        logged = 0
        if rc != 0 and record_gate_rejection(
                "scope=%s modules=%d" % (scope, len(modules)),
                "runner رجع بكود %d — الدفع مرفوض" % rc,
                hit_log_path=resolved_hit_log or ""):
            logged = 1
        return {"ok": rc == 0, "modules": modules,
                "uncovered": uncovered, "returncode": rc,
                "command": cmd, "failed_modules": [],
                "timings": {}, "workers": 1,
                "parallel": False, "scope": scope,
                "tags": tags_for(modules),
                "returncodes": {},
                "hit_log_path": resolved_hit_log,
                "gate_hits_logged": logged,
                "tmp_base": None}
    result = _run_modules_parallel(
        modules, root, max_workers=max_workers,
        module_runner=module_runner)
    logged = 0
    for module in result["failed_modules"]:
        if record_gate_rejection(
                "%s scope=%s changed=%d"
                % (module, scope, len(changed_files or [])),
                "وحدة اختبار فشلت بكود %d — الدفع مرفوض"
                % result["returncodes"].get(module, 1),
                hit_log_path=resolved_hit_log or ""):
            logged += 1
    return {"ok": result["ok"], "modules": modules,
            "uncovered": uncovered,
            "returncode": result["returncode"],
            "command": cmd,
            "failed_modules": result["failed_modules"],
            "timings": result["timings"],
            "workers": result["workers"],
            "parallel": True, "scope": scope,
            "tags": tags_for(modules),
            "returncodes": result["returncodes"],
            "hit_log_path": resolved_hit_log,
            "gate_hits_logged": logged,
            "tmp_base": result.get("tmp_base")}


def read_marker(marker_path=DEFAULT_MARKER):
    """زمن آخر دفع من العلامة، أو None إن غابت (فشل مغلق)."""
    try:
        return os.path.getmtime(marker_path)
    except OSError:
        return None


def write_marker(marker_path=DEFAULT_MARKER, when=None):
    """حدّث علامة آخر دفع — بعد دفع ناجح متحقق فقط.

    الدفع غيّر البعيد، فكاش بصماته المجاور للعلامة صار
    قديمًا حتمًا ويُحذف (يبقى ملف التهدئة؟ لا — ملف واحد؛
    حذفه بعد دفع ناجح آمن لأن الدفع نفسه نجح فلا تهدئة
    قائمة تستحق الحفظ).
    """
    os.makedirs(os.path.dirname(marker_path), exist_ok=True)
    with open(marker_path, "w", encoding="utf-8") as f:
        f.write(time.strftime("%Y-%m-%d %H:%M:%S",
                              time.localtime(when or time.time()))
                + "\n")
    if when is not None:
        os.utime(marker_path, (when, when))
    with suppress(OSError):
        os.remove(os.path.join(os.path.dirname(marker_path),
                               REMOTE_CACHE_NAME))
    return marker_path


# --- المقارنة ضد البعيد (مصدر الحقيقة) -------------------------
#
# بصمة blob بصيغة git: sha1("blob <len>\\0" + المحتوى) — وهي
# نفسها قيمة ``sha`` التي يرجعها GitHub لكل ملف في
# get_file_contents، فالمقارنة مباشرة بلا تنزيل محتوى البعيد.

def blob_sha_bytes(data):
    """بصمة git blob لمحتوى خام."""
    return hashlib.sha1(
        b"blob %d\0" % len(data) + data).hexdigest()


def local_blob_sha(path):
    """بصمة blob لملف محلي (رابط رمزي: محتواه مسار هدفه)."""
    if os.path.islink(path):
        return blob_sha_bytes(os.readlink(path).encode("utf-8"))
    with open(path, "rb") as f:
        return blob_sha_bytes(f.read())


def _parse_retry_after(detail):
    """ثواني Retry-After من نص خطأ، أو None إن لم تُعلن."""
    match = re.search(r"retry[-_ ]after\D{0,3}(\d+)",
                      detail or "", re.IGNORECASE)
    if not match:
        return None
    try:
        return int(match.group(1))
    except ValueError:
        return None


def _load_remote_state(cache_path):
    """حالة الكاش/التهدئة من القرص، أو {} عند غيابها/فسادها.

    ملف فاسد لا يكسر البوابة: يُعامل كلا كاش ولا تهدئة،
    والجلب التالي يعيد كتابته سليمًا.
    """
    if not cache_path:
        return {}
    try:
        with open(cache_path, encoding="utf-8") as f:
            state = json.load(f)
    except (OSError, ValueError):
        return {}
    return state if isinstance(state, dict) else {}


def _save_remote_state(cache_path, state):
    """احفظ الحالة ذريًا (tmp + replace) — فشل الحفظ لا يكسر
    جلبًا ناجحًا، لكنه يعني أن التشغيل التالي سيعيد الجلب."""
    if not cache_path:
        return
    with suppress(OSError):
        os.makedirs(os.path.dirname(cache_path), exist_ok=True)
        tmp = cache_path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(state, f, ensure_ascii=False,
                      sort_keys=True, allow_nan=False)
        os.replace(tmp, cache_path)


def _cooldown_seconds(consecutive, retry_after=None):
    """تهدئة 429: 15 دقيقة تتضاعف مع التكرار حتى ساعتين،
    وRetry-After المعلن حد أدنى لا يُنقص أبدًا."""
    backoff = min(
        RATE_LIMIT_BASE_COOLDOWN * (2 ** max(consecutive - 1, 0)),
        RATE_LIMIT_MAX_COOLDOWN)
    if retry_after:
        backoff = max(backoff, retry_after)
    return backoff


def _github_cli_runner(owner, repo, cli=None):
    """runner افتراضي: أداة github (قراءة فقط) لمجلد واحد.

    يرجع قائمة مدخلات {name, path, type, sha} أو يرفع
    PrePushGateError — أي فشل يعني «لم يُتحقق من البعيد».
    """
    cli = cli or os.environ.get("QISAS_GITHUB_CLI") \
        or DEFAULT_GITHUB_CLI

    def runner(path):
        args = json.dumps({
            "owner": owner, "repo": repo, "path": path,
            "fields": ["name", "path", "type", "sha"]}, allow_nan=False)
        # محاولة واحدة فقط لكل مجلد: عند 429 لا إعادة داخل
        # التشغيل أبدًا (كانت مهلتا 10/30 ثانية لكل مجلد من
        # ~36 مجلدًا متوازيًا = عاصفة طرق تفاقم الحد).
        # التهدئة المتصاعدة المحفوظة في
        # fetch_remote_shas_info هي التراجع الزمني الوحيد.
        try:
            proc = subprocess.run(
                [cli, "call-read-tool", "--name",
                 "get_file_contents",
                 "--arguments-json", args],
                capture_output=True, text=True, errors="replace", timeout=120)
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise PrePushGateError(
                "تعذر تشغيل أداة github (%s): %s" % (cli, exc))
        if proc.returncode != 0:
            detail = (proc.stderr or proc.stdout or "").strip()
            lowered = detail.lower()
            if "429" in detail or "too many" in lowered \
                    or "rate limit" in lowered \
                    or "rate_limit" in lowered:
                raise RateLimitedError(
                    "حدّ معدل GitHub (429) عند %s: %s"
                    % (path, detail[:300]),
                    retry_after=_parse_retry_after(detail))
            raise PrePushGateError(
                "أداة github فشلت (كود %d) عند %s: %s"
                % (proc.returncode, path, detail[:300]))
        try:
            payload = json.loads(proc.stdout)
            entries = json.loads(
                payload["result"]["content"][0]["text"])
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise PrePushGateError(
                "رد github غير مفهوم عند %s: %s" % (path, exc))
        if not payload.get("ok") or not isinstance(entries, list):
            raise PrePushGateError(
                "رد github غير ناجح عند %s" % path)
        return entries

    return runner


def fetch_remote_shas_info(owner=DEFAULT_OWNER,
                           repo=DEFAULT_REPO, runner=None,
                           cli=None, max_workers=2,
                           cache_path=None,
                           cache_ttl=REMOTE_CACHE_TTL,
                           refresh=False, now=None):
    """(بصمات البعيد، معلومات المصدر) بهدوء ضد 429.

    المصدر إما كاش طازج (عمره <= cache_ttl، صفر نداءات
    GitHub) أو جلب حي يجوب الشجرة مجلدًا مجلدًا عبر
    get_file_contents (الأداة القرائية المتاحة؛ لا tree API
    مكشوفة) بعاملين متوازيين كحد أقصى. أي مجلد يفشل =
    فشل كامل مغلق، لا شجرة ناقصة تُدّعى كاملة.

    عند 429: لا إعادة محاولة داخل التشغيل، وتُحفظ تهدئة
    متصاعدة (انظر _cooldown_seconds) في ملف الكاش؛ وأي
    تشغيل لاحق قبل انتهائها يفشل مغلقًا فورًا بلا أي نداء
    GitHub — حتى مع refresh، فالتهدئة احترام لحد معلن لا
    خيار تجاوز. كاش منتهٍ أثناء التهدئة لا يُقدَّم كمتحقق.
    نجاح الجلب يصفّر عدّاد 429 المتتالي ويحدّث الكاش.

    cache_path: None = الافتراضي بجوار العلامة عند الجلب
    الحقيقي (runner غير محقون)، وبلا كاش عند حقن runner
    للاختبارات ما لم يُمرَّر صراحة؛ "" = تعطيل الكاش
    والتهدئة معًا. now قابل للحقن للاختبارات.
    runner قابل للحقن: runner(path) ← مدخلات.
    """
    now = time.time() if now is None else now
    if cache_path is None and runner is None:
        cache_path = DEFAULT_REMOTE_CACHE
    state = _load_remote_state(cache_path)
    if state.get("owner") != owner or state.get("repo") != repo:
        state = {}
    cached = state.get("shas")
    fetched_at = state.get("fetched_at")
    if not refresh and isinstance(cached, dict) and cached \
            and type(fetched_at) in (int, float) \
            and 0 <= now - fetched_at <= cache_ttl:
        return dict(cached), {
            "source": "cache",
            "cache_age_seconds": now - fetched_at,
            "fetched_at": fetched_at}
    cooldown_until = state.get("cooldown_until") or 0
    if now < cooldown_until:
        raise RateLimitedError(
            "حدّ معدل GitHub (429) سابق — تهدئة محفوظة حتى "
            "%s (متبقي %d دقيقة): لا نداءات GitHub ولا "
            "محاولات متقاربة قبلها، والكاش المنتهي لا "
            "يُقدَّم كمتحقق."
            % (time.strftime("%Y-%m-%d %H:%M",
                             time.localtime(cooldown_until)),
               max(1, int((cooldown_until - now + 59) // 60))),
            cooldown_until=cooldown_until)
    if runner is None:
        runner = _github_cli_runner(owner, repo, cli=cli)
    shas = {}
    pending = ["/"]
    try:
        with ThreadPoolExecutor(max_workers=max_workers) as pool:
            while pending:
                results = list(pool.map(runner, pending))
                pending = []
                for entries in results:
                    for entry in entries:
                        path = entry.get("path", "")
                        if entry.get("type") == "dir":
                            pending.append(path)
                        elif entry.get("type") == "file" \
                                and entry.get("sha"):
                            shas[path] = entry["sha"]
    except RateLimitedError as exc:
        consecutive = int(state.get("consecutive_429") or 0) + 1
        cooldown = _cooldown_seconds(consecutive,
                                     exc.retry_after)
        until = now + cooldown
        kept = dict(state)
        kept.update({"owner": owner, "repo": repo,
                     "consecutive_429": consecutive,
                     "cooldown_until": until,
                     "last_429_at": now})
        _save_remote_state(cache_path, kept)
        raise RateLimitedError(
            "%s — توقفت البوابة بلا إعادة محاولة؛ تهدئة "
            "%d دقيقة حتى %s، وأي تشغيل قبلها يفشل مغلقًا "
            "بلا نداء GitHub."
            % (exc, max(1, int((cooldown + 59) // 60)),
               time.strftime("%Y-%m-%d %H:%M",
                             time.localtime(until))),
            retry_after=exc.retry_after, cooldown_until=until)
    if not shas:
        raise PrePushGateError(
            "البعيد %s/%s رجع بلا ملفات — لا يُوثق به"
            % (owner, repo))
    _save_remote_state(cache_path, {
        "owner": owner, "repo": repo, "fetched_at": now,
        "shas": shas, "consecutive_429": 0,
        "cooldown_until": 0})
    return shas, {"source": "live", "cache_age_seconds": 0,
                  "fetched_at": now}


def fetch_remote_shas(owner=DEFAULT_OWNER, repo=DEFAULT_REPO,
                      runner=None, cli=None, max_workers=2,
                      cache_path=None,
                      cache_ttl=REMOTE_CACHE_TTL,
                      refresh=False, now=None):
    """{مسار posix نسبي: بصمة blob} لكل ملفات البعيد.

    غلاف fetch_remote_shas_info لمن لا يحتاج مصدر الجلب
    (كاش/حي) — نفس الكاش والتهدئة ضد 429.
    """
    shas, _info = fetch_remote_shas_info(
        owner, repo, runner=runner, cli=cli,
        max_workers=max_workers, cache_path=cache_path,
        cache_ttl=cache_ttl, refresh=refresh, now=now)
    return shas


def _gitignore_patterns(root):
    """أنماط .gitignore (بلا تعليقات/فراغات) كما هي."""
    patterns = []
    with suppress(OSError):
        with open(os.path.join(root, ".gitignore"),
                  encoding="utf-8", errors="ignore") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#"):
                    patterns.append(line)
    return patterns


def _gitignored(rel_posix, patterns):
    """مطابقة .gitignore مبسطة: مجلد/، نمط بمسار، أو اسم.

    تكفي لأنماط هذا المستودع؛ الملف الموجود بالبعيد أصلًا
    يُقارَن دائمًا ولا يخفيه التجاهل (متتبَّع فعليًا).
    """
    ignored = False
    parts = rel_posix.split("/")
    for pattern in patterns:
        negated = pattern.startswith("!")
        pat = pattern[1:] if negated else pattern
        if pat.endswith("/"):
            pat = pat[:-1]
            hit = any(fnmatch.fnmatchcase(p, pat)
                      for p in parts[:-1]) \
                or fnmatch.fnmatchcase(rel_posix, pat + "/*")
        elif "/" in pat:
            hit = fnmatch.fnmatchcase(rel_posix, pat.lstrip("/"))
        else:
            hit = any(fnmatch.fnmatchcase(p, pat) for p in parts)
        if hit:
            ignored = not negated
    return ignored


def _local_files(root):
    """كل الملفات المحلية في نطاق الدفع (posix نسبية)."""
    root = os.path.abspath(root)
    found = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames
                       if not _is_skipped_dir(d)]
        for name in filenames:
            rel = os.path.relpath(
                os.path.join(dirpath, name), root)
            if not _is_skipped(rel):
                found.append(rel.replace(os.sep, "/"))
    return sorted(found)


def compare_with_remote(root, remote_shas):
    """قارن المحلي ببصمات البعيد.

    يرجع {changed, new, missing_locally, identical}:
    changed = بالبعيد وبصمته المحلية مختلفة؛ new = محلي في
    نطاق الدفع (غير متجاهَل بـ.gitignore) وغائب عن البعيد؛
    missing_locally = بالبعيد وغائب محليًا (حذف محتمل —
    push-files لا يحذف، فيُبلَّغ صراحة لا يُخفى).
    """
    root = os.path.abspath(root)
    patterns = _gitignore_patterns(root)
    changed, missing = [], []
    identical = 0
    for rel, remote_sha in sorted(remote_shas.items()):
        full = os.path.join(root, rel.replace("/", os.sep))
        if not os.path.lexists(full):
            missing.append(rel)
            continue
        try:
            local_sha = local_blob_sha(full)
        except OSError:
            changed.append(rel)
            continue
        if local_sha == remote_sha:
            identical += 1
        else:
            changed.append(rel)
    def _is_source(rel):
        # كود مصدري في مجلدات الكود لا يخفيه نمط تجاهل عام
        # أبدًا: درس 2026-12-19 — نمط ``*token*`` في
        # .gitignore (مقصود به ملفات أسرار) ابتلع
        # lib/token_claim_guard.py واختباره الجديدين ففاتا
        # اكتشاف البوابة التلقائي وكادا لا يُدفعان. الأسرار
        # ليست .py في lib/tests/scripts؛ وحارس الترويسات
        # والأسرار يفحص المحتوى على أي حال.
        if rel.endswith(".py") and rel.split("/")[0] in (
                "lib", "tests", "scripts"):
            return True
        # أصول مصدرية (شعار/موسيقى/خطوط) لا يخفيها *.png/*.mp3
        # العام — نفس درس *token* (حل دائم 2026-12-20).
        return rel.split("/")[0] == "assets"

    new = [rel for rel in _local_files(root)
           if rel not in remote_shas
           and (_is_source(rel)
                or not _gitignored(rel, patterns))]
    return {"changed": changed, "new": new,
            "missing_locally": missing, "identical": identical}


def resolve_changed(root, since_ts=None, owner=DEFAULT_OWNER,
                    repo=DEFAULT_REPO, runner=None, cli=None,
                    allow_unverified=False, cache_path=None,
                    refresh_remote=False, now=None):
    """قائمة المعدّلات المعتمدة للبوابة — البعيد أولًا دائمًا.

    نجاح البعيد: المعدّلات = مختلفة + جديدة + غائبة محليًا،
    و``marker_missed`` = ما اختلف عن البعيد ولم تلتقطه
    العلامة (حالة عمى العلامة 2026-12-16) لتحذير صريح.
    البصمات قد تأتي من كاش طازج (15 دقيقة) بدل جلب حي —
    ``remote_source``/``remote_cache_age_seconds`` يعلنان
    ذلك صراحة فلا يُدّعى جلب لم يحدث. فشل البعيد (ومنها
    تهدئة 429 المحفوظة): رفع PrePushGateError بـ«لم
    يُتحقق من البعيد» (فشل مغلق) إلا بتجاوز صريح
    allow_unverified مع since_ts، وحينها القائمة من
    العلامة وremote_verified=False وتحذير ظاهر — ولا
    يُدّعى صفر تعديلات في أي حال.
    """
    marker_changed = []
    if since_ts is not None:
        marker_changed = [p.replace(os.sep, "/")
                          for p in changed_since(root, since_ts)]
    try:
        remote_shas, remote_info = fetch_remote_shas_info(
            owner, repo, runner=runner, cli=cli,
            cache_path=cache_path, refresh=refresh_remote,
            now=now)
    except PrePushGateError as exc:
        warning = ("لم يُتحقق من البعيد (%s/%s): %s"
                   % (owner, repo, exc))
        if not allow_unverified:
            raise PrePushGateError(
                warning + " — البوابة تفشل مغلقة ولا تدّعي "
                "صفر تعديلات. أعد المحاولة عند عودة الوصول، "
                "أو تجاوز صراحة بـ--allow-unverified-remote "
                "مع --since/علامة قائمة.")
        if since_ts is None:
            raise PrePushGateError(
                warning + " — ولا علامة/--since للرجوع إليها، "
                "فلا أساس لأي قائمة معدّلات.")
        return {"changed": marker_changed,
                "source": "marker-unverified",
                "remote_verified": False,
                "remote_files": [],
                "remote_source": None,
                "remote_cache_age_seconds": None,
                "warning": warning,
                "marker_changed": marker_changed,
                "marker_missed": [],
                "report": None}
    report = compare_with_remote(root, remote_shas)
    changed = sorted(report["changed"] + report["new"]
                     + report["missing_locally"])
    marker_missed = [p for p in changed
                     if since_ts is not None
                     and p not in marker_changed]
    return {"changed": changed,
            "source": "remote",
            "remote_verified": True,
            # مجموعة البعيد لحارس اكتمال الدفعة
            # (lib.push_batch_guard): ما توصّله ملفات
            # الدفعة يجب أن يكون فيها أو على البعيد.
            "remote_files": sorted(remote_shas),
            "remote_source": remote_info["source"],
            "remote_cache_age_seconds":
                remote_info["cache_age_seconds"],
            "warning": None,
            "marker_changed": marker_changed,
            "marker_missed": marker_missed,
            "report": report}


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
