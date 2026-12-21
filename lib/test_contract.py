#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""عقد اختبار مكشوف للوكيل — `lib/test_contract.py` (المرحلة 6، جولة CLI-Anything).

فحوصات عقد رخيصة بلا تشغيل المجموعة الكاملة داخلها وبلا
استيراد ``studio.py`` أبدًا:

- ``check_schema``: الأوامر الأساسية + أوامر الميتا حاضرة
  في المخطط، ورموز الخروج العشرة مكتملة وبقيمها الصحيحة.
- ``check_eval_set``: تحميل ``lib/eval_set.json`` الحقيقي
  وسلامة ``compare_measurement`` على عينة منه.
- ``check_skill_drift``: انحراف التوثيق عبر
  ``lib.skillgen.drift_report``.
- ``check_routed_ids`` (نمط 4.10): كل معرّف موجَّه يحلّ
  إلى مفتاح مضمّن — مفاتيح ``lib.help_ar.COMMANDS`` وأعضاء
  ``lib.command_groups.GROUPS`` مقابل المخطط الحي. بلا
  وسائط يحمّل الجداول الحية باستيراد كسول. **ليس جزءًا من
  ``run_contract_checks`` عمدًا**: مجموعة مفاتيح
  ``run_contract_checks`` مجمّدة بعقد
  ``tests/test_test_contract.py`` (يساوي المفاتيح الأربعة
  حرفيًا) — والمنسّق هو من يوصله بأمر ``contract`` في جولة
  لاحقة بعد تحديث ذلك الاختبار.
- ``check_doctor``: تشغيل ``python3 studio.py doctor``
  كعملية فرعية بمهلة — بلا استيراد studio.
- ``run_contract_checks``: يجمعها في
  ``{"ok": bool, "checks": {...}}``.

كل فحص يرجع قاموسًا فيه ``ok`` و``detail`` — لا فحص يرفع
استثناءً على مدخلات سيئة (مخطط ليس قاموسًا، ملف تقييم
مفقود، مهلة منتهية)؛ بل يرجع ``ok: False`` مع التفصيل.

من الصفر بالكامل — بلا كود منسوخ من أي مستودع.
"""
import os
import subprocess
import sys

try:
    from lib import eval_set as _eval_set
except ImportError:  # استخدام مستقل بلا حزمة lib
    import eval_set as _eval_set

try:
    from lib import skillgen as _skillgen
except ImportError:  # استخدام مستقل بلا حزمة lib
    import skillgen as _skillgen

try:
    from lib.cli_output import EXIT_CODES as _EXIT_CODES
except ImportError:  # استخدام مستقل بلا حزمة lib
    from cli_output import EXIT_CODES as _EXIT_CODES

# الأوامر الأساسية التسعة بعقد JSON الموحد (الموجتان أ وب).
CORE_COMMANDS = ("run", "produce", "assemble", "publish", "script",
                 "check", "queue", "batch", "daily")

# أوامر الميتا: مخطط الأوامر وسجل الإضافات وأوامر القصص
# الرسمية وتوليد التوثيق (المراحل 2–5).
META_COMMANDS = ("schema", "registry", "publish-meta", "templates",
                 "skillgen")

# رموز الخروج العشرة المتوقعة — نسخة احتياطية إن تعذّر
# استيرادها من lib.cli_output (القيم نفسها في الحالتين).
_FALLBACK_EXIT_CODES = {
    "ok": 0,
    "failure": 1,
    "bad_cli": 2,
    "needs_human": 3,
    "login_timeout": 4,
    "forbidden": 5,
    "busy": 6,
    "not_found": 7,
    "data_error": 8,
    "interrupted": 130,
}

# مهلة افتراضية لفحص doctor (ثوانٍ) — أمر واحد سريع، لا
# المجموعة الكاملة.
DEFAULT_DOCTOR_TIMEOUT = 120

_STUDIO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _expected_exit_codes():
    """رموز الخروج المرجعية (نسخة — تعديلها لا يغيّر المرجع)."""
    try:
        return dict(_EXIT_CODES)
    except (TypeError, NameError):
        return dict(_FALLBACK_EXIT_CODES)


def check_schema(schema):
    """افحص مخطط أوامر: الأوامر الأساسية + رموز الخروج.

    يرجع ``{"ok", "missing_commands", "missing_exit_codes",
    "wrong_exit_codes", "detail"}``: الأوامر الناقصة من
    ``CORE_COMMANDS`` + ``META_COMMANDS``، ورموز الخروج
    الغائبة عن ``schema["exitCodes"]``، والرموز الحاضرة
    بقيمة مخالفة للمرجع (``{"name", "expected", "actual"}``).
    مخطط ليس قاموسًا يرجع ``ok: False`` بلا استثناء.
    """
    expected_codes = _expected_exit_codes()
    expected_commands = list(CORE_COMMANDS) + list(META_COMMANDS)
    if not isinstance(schema, dict):
        return {"ok": False,
                "missing_commands": expected_commands,
                "missing_exit_codes": sorted(expected_codes),
                "wrong_exit_codes": [],
                "detail": "المخطط ليس قاموسًا — لا أوامر ولا "
                          "رموز خروج لفحصها"}
    names = {entry.get("name") for entry in schema.get("commands") or []
             if isinstance(entry, dict)}
    missing_commands = [cmd for cmd in expected_commands
                        if cmd not in names]
    codes = schema.get("exitCodes") or {}
    if not isinstance(codes, dict):
        codes = {}
    missing_codes = [name for name in sorted(expected_codes)
                     if name not in codes]
    wrong_codes = [{"name": name, "expected": expected_codes[name],
                    "actual": codes[name]}
                   for name in sorted(expected_codes)
                   if name in codes and codes[name] != expected_codes[name]]
    ok = not missing_commands and not missing_codes and not wrong_codes
    if ok:
        detail = ("المخطط مكتمل: الأوامر الأساسية التسعة + أوامر "
                  "الميتا الخمسة حاضرة، ورموز الخروج العشرة مكتملة")
    else:
        parts = []
        if missing_commands:
            parts.append("أوامر ناقصة: %s"
                         % ", ".join(missing_commands))
        if missing_codes:
            parts.append("رموز خروج ناقصة: %s" % ", ".join(missing_codes))
        if wrong_codes:
            parts.append("رموز خروج بقيم مخالفة: %s"
                         % ", ".join("%s (المتوقع %s، الفعلي %s)"
                                     % (w["name"], w["expected"],
                                        w["actual"])
                                     for w in wrong_codes))
        detail = "؛ ".join(parts)
    return {"ok": ok,
            "missing_commands": missing_commands,
            "missing_exit_codes": missing_codes,
            "wrong_exit_codes": wrong_codes,
            "detail": detail}


def check_eval_set(path=None):
    """افحص مجموعة التقييم: تحميل الملف + سلامة المقارنة.

    يحمّل ``lib/eval_set.json`` (أو ``path`` المعطى) ويتحقق
    أن فيه فيديوهات، وأن ``compare_measurement`` على أول
    فيديو مع نفسه بلا تغييرات، ومع نسخة معدَّلة يكتشف
    التغيير. يرجع ``{"ok", "videos", "sample_diffs",
    "detail"}``؛ وملف مفقود/تالف يرجع ``ok: False``.
    """
    try:
        data = _eval_set.load_eval_set(path)
        videos = _eval_set.eval_videos(data)
    except (OSError, ValueError) as exc:
        return {"ok": False, "videos": 0, "sample_diffs": [],
                "detail": "تعذّر تحميل مجموعة التقييم: %s" % exc}
    if not videos:
        return {"ok": False, "videos": 0, "sample_diffs": [],
                "detail": "مجموعة التقييم بلا فيديوهات"}
    sample = videos[0]
    self_diffs = _eval_set.compare_measurement(sample, sample)
    if any(d.get("changed") for d in self_diffs):
        return {"ok": False, "videos": len(videos),
                "sample_diffs": self_diffs,
                "detail": "مقارنة الفيديو بنفسه أظهرت تغييرًا — "
                          "compare_measurement مكسور"}
    mutated = dict(sample)
    for metric in ("hook_score", "duration_seconds", "shot_count",
                   "wpm"):
        if mutated.get(metric) is not None:
            mutated[metric] = mutated[metric] + 1
            break
    else:
        mutated["silence_ok"] = not sample.get("silence_ok", True)
    changed_diffs = _eval_set.compare_measurement(sample, mutated)
    if not any(d.get("changed") for d in changed_diffs):
        return {"ok": False, "videos": len(videos),
                "sample_diffs": changed_diffs,
                "detail": "مقارنة الفيديو بنسخة معدَّلة لم تكتشف "
                          "أي تغيير — compare_measurement مكسور"}
    return {"ok": True, "videos": len(videos),
            "sample_diffs": self_diffs,
            "detail": "مجموعة التقييم سليمة: %d فيديوهات، "
                      "والمقارنة على عينة (%s) صحيحة"
                      % (len(videos), sample.get("id", "?"))}


def check_skill_drift(schema, skill_text):
    """افحص انحراف توثيق SKILL.md عن المخطط الحي.

    يرجع تقرير ``lib.skillgen.drift_report`` نفسه:
    ``{"missing", "extra", "version", "documented_version",
    "version_ok", "ok"}`` — أوامر في المخطط بلا توثيق،
    وأوامر موثقة ليست في المخطط، وترويسة نسخة قديمة/غائبة.
    """
    return _skillgen.drift_report(schema, skill_text or "")


def _load_routed_tables():
    """حمّل الجداول الحية للمعرّفات الموجَّهة باستيراد كسول.

    يرجع ``(COMMANDS, GROUPS)`` من ``lib.help_ar`` و
    ``lib.command_groups`` (أو استيرادهما المستقل بلا حزمة
    ``lib``)؛ ويرفع ``ImportError`` إن تعذّر تحميل أي منهما
    — ففشل التحميل نفسه يُبلَّغ لا أن يُمرَّر بصمت.
    """
    try:
        from lib.help_ar import COMMANDS as _commands
    except ImportError:
        from help_ar import COMMANDS as _commands
    try:
        from lib.command_groups import GROUPS as _groups
    except ImportError:
        from command_groups import GROUPS as _groups
    return _commands, _groups


def check_routed_ids(schema, commands_help=None, groups=None):
    """افحص أن كل معرّف موجَّه يحلّ إلى مفتاح مضمّن (نمط 4.10).

    يفوّض إلى ``lib.skillgen.check_routed_ids``: مفاتيح
    ``COMMANDS`` وأعضاء ``GROUPS`` مقابل المخطط الحي. بلا
    وسائط يحمّل الجداول الحية (``lib.help_ar.COMMANDS`` و
    ``lib.command_groups.GROUPS``)؛ والوسائط الصريحة
    للاستخدام الوحدوي على مخطط وهمي. يرجع تقرير skillgen
    نفسه ``{"ok", "unresolved", "routed", "detail"}`` — ومخطط
    ليس قاموسًا أو تعذّر تحميل الجداول الحية يرجع
    ``ok: False`` بلا استثناء (مثل باقي فحوصات هذا العقد).
    """
    if commands_help is None or groups is None:
        try:
            live_commands, live_groups = _load_routed_tables()
        except ImportError as exc:
            return {"ok": False, "unresolved": [], "routed": 0,
                    "detail": "تعذّر تحميل الجداول الحية للمعرّفات "
                              "الموجَّهة: %s" % exc}
        if commands_help is None:
            commands_help = live_commands
        if groups is None:
            groups = live_groups
    try:
        return _skillgen.check_routed_ids(schema, commands_help,
                                          groups)
    except TypeError as exc:
        return {"ok": False, "unresolved": [], "routed": 0,
                "detail": "مدخلات غير صالحة لفحص المعرّفات "
                          "الموجَّهة: %s" % exc}


def check_doctor(timeout=DEFAULT_DOCTOR_TIMEOUT):
    """شغّل ``python3 studio.py doctor`` كعملية فرعية بمهلة.

    بلا استيراد studio — العملية الفرعية وحدها هي من
    تشغّله. يرجع ``{"ok", "returncode", "stdout", "stderr",
    "timed_out", "detail"}``؛ و``ok`` صحيح فقط عند رمز
    خروج 0. انتهاء المهلة أو تعذّر التشغيل يرجعان
    ``ok: False`` مع ``returncode`` بلا قيمة.
    """
    cmd = [sys.executable, "studio.py", "doctor"]
    try:
        proc = subprocess.run(cmd, cwd=_STUDIO_ROOT,
                              capture_output=True, text=True, errors="replace",
                              timeout=timeout)
    except subprocess.TimeoutExpired as exc:
        return {"ok": False, "returncode": None,
                "stdout": exc.stdout or "" if isinstance(exc.stdout, str)
                          else "",
                "stderr": exc.stderr or "" if isinstance(exc.stderr, str)
                          else "",
                "timed_out": True,
                "detail": "انتهت مهلة doctor (%s ث) قبل انتهائه"
                          % timeout}
    except OSError as exc:
        return {"ok": False, "returncode": None,
                "stdout": "", "stderr": "",
                "timed_out": False,
                "detail": "تعذّر تشغيل doctor: %s" % exc}
    ok = proc.returncode == 0
    return {"ok": ok, "returncode": proc.returncode,
            "stdout": proc.stdout or "", "stderr": proc.stderr or "",
            "timed_out": False,
            "detail": ("doctor ناجح (رمز 0)" if ok else
                       "doctor فشل (رمز %s)" % proc.returncode)}


def run_contract_checks(schema, skill_text, timeout=DEFAULT_DOCTOR_TIMEOUT):
    """اجمع فحوصات العقد الأربعة في ``{"ok", "checks"}``.

    ``checks`` مفاتيحها ``schema`` و``eval_set`` و
    ``skill_drift`` و``doctor``؛ و``ok`` صحيح فقط عند نجاح
    الفحوصات الأربعة كلها.
    """
    checks = {
        "schema": check_schema(schema),
        "eval_set": check_eval_set(),
        "skill_drift": check_skill_drift(schema, skill_text),
        "doctor": check_doctor(timeout=timeout),
    }
    return {"ok": all(result.get("ok") for result in checks.values()),
            "checks": checks}
