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
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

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
_SKIP_DIRS = {"__pycache__", ".git", "runs", "backups",
              ".ruff_cache", "queue"}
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

# البعيد الذي تُقارَن ضده البصمات — مصدر الحقيقة، لا العلامة.
DEFAULT_OWNER = "aalhdydy550-ui"
DEFAULT_REPO = "qisas-studio"
DEFAULT_GITHUB_CLI = "/opt/hatch/bin/github"


def _is_skipped_dir(name):
    return name in _SKIP_DIRS or name.startswith(".venv")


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
    try:
        os.remove(os.path.join(os.path.dirname(marker_path),
                               REMOTE_CACHE_NAME))
    except OSError:
        pass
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
    try:
        os.makedirs(os.path.dirname(cache_path), exist_ok=True)
        tmp = cache_path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(state, f, ensure_ascii=False,
                      sort_keys=True, allow_nan=False)
        os.replace(tmp, cache_path)
    except OSError:
        pass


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
    try:
        with open(os.path.join(root, ".gitignore"),
                  encoding="utf-8", errors="ignore") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#"):
                    patterns.append(line)
    except OSError:
        pass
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
