#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""ملف حالة جولة قابل للاستئناف — جولة Hermes v0.1.66 (المرحلة 1).

ملف JSON واحد مقروء آليًا يوثّق جولة متعددة الوكلاء: مهمة،
مالك، حالة، نتيجة دمج — يكتبه المخطط ويحدّثه كل عامل على
مهمته؛ والاستئناف منه بدل إعادة التخطيط.

المخطط (الإصدار 1 — حرفيًا من خطة الجولة §4):

    {
      "round": "hermes-0.1.66",
      "version": 1,
      "created_at": "...",
      "updated_at": "...",
      "status": "جارٍ",
      "tasks": [
        {"id": "T1", "title": "...", "owner": "worker-a",
         "status": "مخطط", "files": [...], "depends_on": ["T0"],
         "result": null, "note": ""}
      ],
      "merge": {"status": "لم يبدأ", "report": null, "commit": null}
    }

الحالات (للمهام وللجولة): مخطط / جارٍ / منجز / محظور — لا غير.
`result`: عند الإنجاز {summary, report, tests} أو عند الحظر
{blocked_by, reason} — لا نتيجة بلا نص.

قواعد الكتابة (مسار كتابة واحد):
- الكتابة ذرية عبر `run_record._atomic_write_json` (استيراد لا نسخ).
- لا كتابة في الملف إلا عبر `update_task`؛ وأي ملف تالف يُرفض
  بخطأ عربي صريح ولا يُكتب فوقه بصمت أبدًا.
- حالة الجولة نفسها تُشتق من مهامها عند كل تحديث: كلها منجزة
  ← منجز؛ أي محظورة ← محظور؛ أي جارية أو منجزة ← جارٍ؛
  وإلا ← مخطط.

مراجع تصميم (قراءة فقط — لا ملفات منسوخة): درسا Skills
والبلجنات (2 و13) من كورس Claude المجاني + أنماط
Hooks/Subagents/Memory من دليل Claude How-To (تقرير ابراهيم
§4 وملحقه 2)؛ وبنود «مرجع تصميم» في §6 من الملف الموحد
(AgntX #2 مسار كتابة واحد، #8 سجل مرشحين مشترك، #9
ميزانيات تنفيذ؛ Deep Eye #2–#6؛ K3 #5 رفض التخمين في
الإعدادات؛ 100x #4 سجل قرارات وحالة قابلة للاستئناف).
منها هنا: مسار كتابة واحد، ورفض التخمين (حالة ناقصة تُرفض
صراحةً بدل استئناف مشوّه)، وحالة قابلة للاستئناف.

عقد الربط في `round-state` (يقوم به عامل T4 — هذا الملف لا
يعدّل studio.py ولا يستورده):
  round-state init    → init_state(round_name, tasks) ثم كتابة ذرية
  round-state update  → update_task(path, task_id, status, ...)
  round-state show    → load_state(path) وطباعتها
  round-state resume  → resume_plan(path) وطباعة بقية DAG
"""
import json
import os

from lib.run_record import _atomic_write_json, now_cairo_iso

STATE_VERSION = 1

TASK_STATUSES = ("مخطط", "جارٍ", "منجز", "محظور")
ROUND_STATUSES = TASK_STATUSES

# حقول نتيجة الإنجاز / الحظر — كلها نص غير فارغ (لا نتيجة بلا نص).
DONE_RESULT_FIELDS = ("summary", "report", "tests")
BLOCKED_RESULT_FIELDS = ("blocked_by", "reason")


class RoundStateError(Exception):
    """ملف حالة الجولة غير صالح أو تعذّر تحديثه (رسالة عربية)."""


def _fail_if_text(value):
    """نص غير فارغ بعد تجريد المسافات، أو None."""
    return isinstance(value, str) and value.strip() != ""


def validate_state(state):
    """تحقق من حالة جولة؛ ارجع قائمة أخطاء عربية (فارغة = صالحة).

    لا يرفع استثناءً ولا يكتب شيئًا — على المتصل أن يقرر.
    يفحص: البنية العليا، الإصدار، الحالات، المالك، الملفات،
    الاعتماديات، وشكل النتيجة حسب الحالة.
    """
    errors = []
    if not isinstance(state, dict):
        return ["ملف حالة الجولة ليس قاموس JSON صالحًا"]
    if not _fail_if_text(state.get("round")):
        errors.append("اسم الجولة مفقود أو فارغ")
    if state.get("version") != STATE_VERSION:
        errors.append("إصدار ملف الحالة غير مدعوم: %s (المتوقع %s)"
                      % (state.get("version"), STATE_VERSION))
    if not _fail_if_text(state.get("created_at")):
        errors.append("حقل created_at مفقود أو فارغ")
    if not _fail_if_text(state.get("updated_at")):
        errors.append("حقل updated_at مفقود أو فارغ")
    status = state.get("status")
    if status not in ROUND_STATUSES:
        errors.append("حالة الجولة خارج المجموعة: %s (المتاح: %s)"
                      % (status, "، ".join(ROUND_STATUSES)))
    merge = state.get("merge")
    if not isinstance(merge, dict):
        errors.append("حقل merge مفقود أو ليس قاموسًا")
    else:
        for key in ("status", "report", "commit"):
            if key not in merge:
                errors.append("حقل merge.%s مفقود" % key)
        if not _fail_if_text(merge.get("status")):
            errors.append("حالة الدمج merge.status مفقودة أو فارغة")
    tasks = state.get("tasks")
    if not isinstance(tasks, list):
        errors.append("حقل tasks مفقود أو ليس قائمة")
        return errors
    seen_ids = set()
    for task in tasks:
        if not isinstance(task, dict):
            errors.append("مهمة ليست قاموسًا: %r" % (task,))
            continue
        task_id = task.get("id")
        if not _fail_if_text(task_id):
            errors.append("مهمة بلا معرّف id")
            continue
        if task_id in seen_ids:
            errors.append("معرّف مهمة مكرر: %s" % task_id)
        seen_ids.add(task_id)
        if not _fail_if_text(task.get("title")):
            errors.append("عنوان المهمة %s مفقود أو فارغ" % task_id)
        if not _fail_if_text(task.get("owner")):
            errors.append("مالك المهمة %s مفقود" % task_id)
        task_status = task.get("status")
        if task_status not in TASK_STATUSES:
            errors.append("حالة المهمة %s خارج المجموعة: %s (المتاح: %s)"
                          % (task_id, task_status,
                             "، ".join(TASK_STATUSES)))
        files = task.get("files")
        if not isinstance(files, list) or not all(
                _fail_if_text(f) for f in files):
            errors.append("ملفات المهمة %s ليست قائمة نصوص غير فارغة"
                          % task_id)
        depends = task.get("depends_on")
        if not isinstance(depends, list) or not all(
                isinstance(d, str) for d in depends):
            errors.append("اعتماديات المهمة %s ليست قائمة معرّفات"
                          % task_id)
        if "result" not in task:
            errors.append("حقل result مفقود في المهمة %s" % task_id)
        elif task_status == "منجز":
            errors.extend(_check_result(task_id, task.get("result"),
                                        DONE_RESULT_FIELDS, "الإنجاز"))
        elif task_status == "محظور":
            errors.extend(_check_result(task_id, task.get("result"),
                                        BLOCKED_RESULT_FIELDS, "الحظر"))
        elif task.get("result") is not None:
            errors.append("المهمة %s بحالة %s لا تحمل نتيجة"
                          % (task_id, task_status))
        if "note" not in task or not isinstance(task.get("note"), str):
            errors.append("حقل note مفقود أو ليس نصًا في المهمة %s"
                          % task_id)
    for task in tasks:
        if not isinstance(task, dict):
            continue
        for dep in (task.get("depends_on") or []):
            if isinstance(dep, str) and dep not in seen_ids:
                errors.append("اعتمادية مجهولة في المهمة %s: %s"
                              % (task.get("id"), dep))
    return errors


def _check_result(task_id, result, fields, kind):
    """أخطاء شكل نتيجة (إنجاز/حظر): قاموس بكل الحقول نصًا غير فارغ."""
    if not isinstance(result, dict):
        return ["نتيجة %s للمهمة %s بلا نص (مفقودة أو ليست قاموسًا)"
                % (kind, task_id)]
    errors = []
    for field in fields:
        if not _fail_if_text(result.get(field)):
            errors.append("نتيجة %s للمهمة %s بلا نص في الحقل %s"
                          % (kind, task_id, field))
    return errors


def _derive_round_status(tasks):
    """اشتق حالة الجولة من مهامها (انظر docstring الوحدة)."""
    statuses = [t.get("status") for t in tasks
                if isinstance(t, dict)]
    if statuses and all(s == "منجز" for s in statuses):
        return "منجز"
    if "محظور" in statuses:
        return "محظور"
    if any(s in ("جارٍ", "منجز") for s in statuses):
        return "جارٍ"
    return "مخطط"


def init_state(round_name, tasks):
    """أنشئ حالة جولة جديدة (قاموس — بلا كتابة على القرص).

    tasks: قائمة قواميس {id, title, owner, files?, depends_on?}؛
    كل مهمة تبدأ بحالة «مخطط» ونتيجة null وملاحظة فارغة.
    يرفع RoundStateError عند: اسم جولة فارغ، أو مهمة بلا
    معرّف/عنوان/مالك، أو معرّف مكرر، أو اعتمادية مجهولة.
    الكتابة على القرص مهمة المتصل (الأمر `round-state init`
    في T4) عبر `_atomic_write_json`.
    """
    if not _fail_if_text(round_name):
        raise RoundStateError("اسم الجولة مفقود أو فارغ")
    if not isinstance(tasks, list):
        raise RoundStateError("قائمة المهام ليست قائمة")
    seen_ids = set()
    norm_tasks = []
    for task in tasks:
        if not isinstance(task, dict):
            raise RoundStateError("مهمة ليست قاموسًا: %r" % (task,))
        task_id = task.get("id")
        if not _fail_if_text(task_id):
            raise RoundStateError("مهمة بلا معرّف id")
        if task_id in seen_ids:
            raise RoundStateError("معرّف مهمة مكرر: %s" % task_id)
        seen_ids.add(task_id)
        if not _fail_if_text(task.get("title")):
            raise RoundStateError("عنوان المهمة %s مفقود أو فارغ"
                                  % task_id)
        if not _fail_if_text(task.get("owner")):
            raise RoundStateError("مالك المهمة %s مفقود" % task_id)
        files = task.get("files", [])
        if not isinstance(files, list) or not all(
                _fail_if_text(f) for f in files):
            raise RoundStateError(
                "ملفات المهمة %s ليست قائمة نصوص غير فارغة" % task_id)
        depends = task.get("depends_on", [])
        if not isinstance(depends, list) or not all(
                isinstance(d, str) for d in depends):
            raise RoundStateError(
                "اعتماديات المهمة %s ليست قائمة معرّفات" % task_id)
        norm_tasks.append({
            "id": task_id,
            "title": task["title"],
            "owner": task["owner"],
            "status": "مخطط",
            "files": list(files),
            "depends_on": list(depends),
            "result": None,
            "note": "",
        })
    for task in norm_tasks:
        for dep in task["depends_on"]:
            if dep not in seen_ids:
                raise RoundStateError(
                    "اعتمادية مجهولة في المهمة %s: %s"
                    % (task["id"], dep))
    now = now_cairo_iso()
    state = {
        "round": round_name,
        "version": STATE_VERSION,
        "created_at": now,
        "updated_at": now,
        "status": "مخطط",
        "tasks": norm_tasks,
        "merge": {"status": "لم يبدأ", "report": None, "commit": None},
    }
    errors = validate_state(state)
    if errors:
        raise RoundStateError("حالة الجولة الجديدة غير صالحة: "
                              + "؛ ".join(errors))
    return state


def load_state(path):
    """اقرأ ملف حالة جولة وتحقّق منه؛ ارجع القاموس.

    يرفع RoundStateError عند: غياب الملف، أو JSON تالف، أو
    مخطط غير صالح — ولا يكتب شيئًا أبدًا.
    """
    try:
        with open(path, encoding="utf-8") as fh:
            state = json.load(fh)
    except FileNotFoundError:
        raise RoundStateError("ملف حالة الجولة غير موجود: %s" % path)
    except OSError as e:
        raise RoundStateError("تعذّرت قراءة ملف حالة الجولة %s: %s"
                              % (path, e))
    except ValueError:
        raise RoundStateError(
            "ملف حالة الجولة تالف (JSON غير صالح): %s — لن يُكتب فوقه"
            % path)
    errors = validate_state(state)
    if errors:
        raise RoundStateError(
            "ملف حالة الجولة غير صالح: %s — لن يُكتب فوقه"
            % "؛ ".join(errors))
    return state


def update_task(path, task_id, status, result=None, note=""):
    """حدّث مهمة واحدة في ملف الحالة (مسار الكتابة الوحيد).

    يقرأ الملف ويتحقق منه أولًا؛ فملف تالف أو غائب يرفع
    RoundStateError ولا يُكتب فوقه شيء. ثم يحدّث الحالة
    والنتيجة والملاحظة، ويشتق حالة الجولة، ويكتب ذريًا.
    يرفع RoundStateError عند: مهمة مجهولة، أو حالة خارج
    المجموعة، أو نتيجة ناقصة (منجز بلا {summary, report,
    tests}، محظور بلا {blocked_by, reason}، نتيجة مع حالة
    مخطط/جارٍ). يرجع الحالة المحدَّثة كاملة.
    """
    if status not in TASK_STATUSES:
        raise RoundStateError(
            "حالة خارج المجموعة: %s (المتاح: %s)"
            % (status, "، ".join(TASK_STATUSES)))
    if not isinstance(note, str):
        raise RoundStateError("الملاحظة note ليست نصًا")
    if status in ("منجز", "محظور"):
        fields = (DONE_RESULT_FIELDS if status == "منجز"
                  else BLOCKED_RESULT_FIELDS)
        kind = "الإنجاز" if status == "منجز" else "الحظر"
        errors = _check_result(task_id, result, fields, kind)
        if errors:
            raise RoundStateError("؛ ".join(errors))
    elif result is not None:
        raise RoundStateError(
            "المهمة %s بحالة %s لا تحمل نتيجة" % (task_id, status))
    state = load_state(path)
    task = None
    for candidate in state["tasks"]:
        if candidate.get("id") == task_id:
            task = candidate
            break
    if task is None:
        raise RoundStateError(
            "مهمة مجهولة في الجولة %s: %s" % (state["round"], task_id))
    task["status"] = status
    task["result"] = result
    task["note"] = note
    state["updated_at"] = now_cairo_iso()
    state["status"] = _derive_round_status(state["tasks"])
    errors = validate_state(state)
    if errors:
        raise RoundStateError("الحالة بعد التحديث غير صالحة: "
                              + "؛ ".join(errors))
    _atomic_write_json(path, state)
    return state


def resume_plan(path):
    """ابنِ خطة استئناف من ملف حالة جولة: بقية DAG فقط.

    يرجع {round, status, remaining, completed, blocked} حيث
    remaining نسخ من المهام غير المنجزة (بملفاتها واعتمادياتها)
    بالترتيب الأصلي، فيتابع مخطط/منسق بديل بلا إعادة تخطيط.
    يرفع RoundStateError إن غاب الملف أو تلف أو كان غير صالح.
    """
    state = load_state(path)
    remaining = [dict(t) for t in state["tasks"]
                 if t.get("status") != "منجز"]
    return {
        "round": state["round"],
        "status": state["status"],
        "remaining": remaining,
        "completed": [t["id"] for t in state["tasks"]
                      if t.get("status") == "منجز"],
        "blocked": [t["id"] for t in state["tasks"]
                    if t.get("status") == "محظور"],
    }
