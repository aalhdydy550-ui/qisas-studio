#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""سجل مهام دائم — جولة v0.1.39 (مقترح MoneyPrinterTurbo:
دفعات + history — المقارنة القسم 4.1 بند 1 والقسم 6 بند 4).

ملف `runs/jobs.jsonl` (سطر JSON لكل مهمة) يسجّل كل مهمة
تشغيل (نوعها run/batch/assemble، القصة/العنوان، الحالة،
بدأت/انتهت، المخرجات، بصمة المدخلات). يكمل سجل runlog
الحالي ولا يكسره: runlog يقرأ `runs/*/run-log.json` وملفات
`analyze-*.json` كما هو، وهذا السجل ملف مستقل بجانبها.

- الكتابة ذرية (ملف مؤقت + os.replace) وتحت قفل ملف حصري
  (نمط lib/queue.py) فلا تفقد إضافتان متوازيتان إحداهما.
- سطر تالف يُتخطى عند القراءة ولا يُسقط السجل كله.
- الحالات: running / done / failed / skipped / reused
  (reused = أُعيد استخدام مخرج سابق بنفس البصمة بلا إعادة
  ريندر — انظر lib/render_cache.py).
"""
import fcntl
import json
import math
import os
import sqlite3
import tempfile
import threading
import time
import uuid
from datetime import datetime
from zoneinfo import ZoneInfo

# سقوف القوائم مصدرها الوحيد lib.team_file (مالك البند 31)؛
# إعادة التصدير هنا تبقي job_registry.ROSTER_MAX_BOTS صالحة.
from lib.team_file import OTHERS_MIN_BOTS, ROSTER_MAX_BOTS

CAIRO = ZoneInfo("Africa/Cairo")

REGISTRY_FILENAME = "jobs.jsonl"
SCHEMA_VERSION = 1

JOB_KINDS = ("run", "batch", "assemble", "schedule")
JOB_STATUSES = ("running", "done", "failed", "skipped", "reused",
                "cancelled")

# قفل خيوط داخل العملية (يكمل قفل الملف بين العمليات).
_REGISTRY_THREAD_LOCK = threading.Lock()


class JobRegistryError(Exception):
    """خطأ في سجل المهام (رسالته عربية)."""


def now_cairo_iso():
    """الآن بتوقيت القاهرة بصيغة ISO."""
    return datetime.now(tz=CAIRO).isoformat(timespec="seconds")


def registry_path(runs_dir):
    """مسار ملف السجل (runs/jobs.jsonl)."""
    base = os.path.abspath(os.path.expanduser(runs_dir))
    return os.path.join(base, REGISTRY_FILENAME)


def _new_job_id():
    """معرّف مهمة فريد: job-YYYYMMDD-HHMMSS-xxxxxxxx."""
    return "job-%s-%s" % (time.strftime("%Y%m%d-%H%M%S"),
                          uuid.uuid4().hex[:8])


def _read_all_locked(path):
    """اقرأ كل السجلات السليمة (يُستدعى والقفل ممسوك).

    سطر فارغ أو JSON تالف يُتخطى بصمت — بلا إسقاط للسجل.
    """
    jobs = []
    if not os.path.isfile(path):
        return jobs
    try:
        with open(path, encoding="utf-8") as fh:
            lines = fh.readlines()
    except OSError:
        return jobs
    for line in lines:
        line = line.strip()
        if not line:
            continue
        try:
            record = json.loads(line)
        except ValueError:
            continue
        if isinstance(record, dict) and record.get("job_id"):
            jobs.append(record)
    return jobs


def _write_all_locked(path, jobs):
    """اكتب كل السجلات ذريًا (يُستدعى والقفل ممسوك)."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path),
                               prefix=".jobs-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            for job in jobs:
                fh.write(json.dumps(job, ensure_ascii=False,
                                    default=str, allow_nan=False) + "\n")
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _locked(runs_dir):
    """سياق قفل ملف حصري يغطي القراءة والتعديل والكتابة.

    يرجع (مسار السجل، ملف القفل المفتوح) — يُغلق ويُحرَّر
    القفل عند الخروج. نمط lib/queue.py نفسه.
    """
    path = registry_path(runs_dir)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    lock_path = path + ".lock"
    lock_f = open(lock_path, "a+", encoding="utf-8")
    fcntl.flock(lock_f, fcntl.LOCK_EX)
    return path, lock_f


def register_job(runs_dir, kind, story=None, title=None,
                 input_fingerprint=None, job_id=None, source=None,
                 parent_id=None):
    """سجّل مهمة جديدة بحالة running؛ ارجع سجل المهمة.

    kind: run أو batch أو assemble. story: معرّف القصة
    (رقم الطابور أو slug)؛ title: عنوانها للبحث والعرض.
    input_fingerprint: بصمة مدخلات الريندر (انظر
    lib/render_cache.py) — بلا بصمة إن لم تُحسب بعد.
    source: تسمية مصدر اختيارية بصيغة ع11
    `[From <who> · <what> · <authority>]`؛ parent_id: معرّف
    المهمة الأب إن كانت هذه المهمة مفوَّضة منها (للمقاطعة
    الشجرية — انظر interrupt_job).
    """
    if kind not in JOB_KINDS:
        raise JobRegistryError(
            "نوع المهمة غير صالح: %s (المسموح: %s)"
            % (kind, "/".join(JOB_KINDS)))
    record = {
        "schema_version": SCHEMA_VERSION,
        "job_id": job_id or _new_job_id(),
        "kind": kind,
        "story": story,
        "title": title or "",
        "status": "running",
        "started_at": now_cairo_iso(),
        "finished_at": None,
        "outputs": [],
        "input_fingerprint": input_fingerprint,
        "reused": False,
        "error": None,
        "source": source or "",
        "parent_id": parent_id,
    }
    with _REGISTRY_THREAD_LOCK:
        path, lock_f = _locked(runs_dir)
        try:
            jobs = _read_all_locked(path)
            if any(j.get("job_id") == record["job_id"]
                   for j in jobs):
                raise JobRegistryError(
                    "معرّف مهمة مكرر: %s" % record["job_id"])
            jobs.append(record)
            _write_all_locked(path, jobs)
        finally:
            fcntl.flock(lock_f, fcntl.LOCK_UN)
            lock_f.close()
    return record


def update_job(runs_dir, job_id, status=None, outputs=None,
               error=None, reused=None, input_fingerprint=None,
               source=None):
    """حدّث حالة مهمة؛ ارجع سجلها المحدَّث أو None إن غابت.

    status: إحدى الحالات الخمس؛ outputs: قائمة مسارات
    المخرجات (تستبدل القائمة السابقة)؛ error: نص الخطأ
    (يُقصّ إلى 2000 حرف)؛ reused: True تعني أُعيد استخدام
    مخرج سابق. الانتهاء يختم finished_at تلقائيًا عند أول
    انتقال من running إلى حالة نهائية.
    """
    if status is not None and status not in JOB_STATUSES:
        raise JobRegistryError(
            "حالة المهمة غير صالحة: %s (المسموح: %s)"
            % (status, "/".join(JOB_STATUSES)))
    with _REGISTRY_THREAD_LOCK:
        path, lock_f = _locked(runs_dir)
        try:
            jobs = _read_all_locked(path)
            target = None
            for job in jobs:
                if job.get("job_id") == job_id:
                    target = job
                    break
            if target is None:
                return None
            if status is not None:
                if (target.get("status") == "running"
                        and status != "running"
                        and not target.get("finished_at")):
                    target["finished_at"] = now_cairo_iso()
                target["status"] = status
            if outputs is not None:
                target["outputs"] = list(outputs)
            if error is not None:
                target["error"] = str(error)[:2000]
            if reused is not None:
                target["reused"] = bool(reused)
            if input_fingerprint is not None:
                target["input_fingerprint"] = input_fingerprint
            if source is not None:
                target["source"] = str(source)
            _write_all_locked(path, jobs)
            return dict(target)
        finally:
            fcntl.flock(lock_f, fcntl.LOCK_UN)
            lock_f.close()


def get_job(runs_dir, job_id):
    """اجلب مهمة بالمعرّف؛ None إن غابت.

    توحيد الحالة (بند UX 4): معرّف مهمة مولَّفة من سجل
    التشغيلات (كما يعرضها list_jobs) يُجلب أيضًا، فلا يعرض
    `jobs list` معرّفًا يرفضه `jobs show`.
    """
    path = registry_path(runs_dir)
    jobs = _read_all_locked(path)
    for job in jobs:
        if job.get("job_id") == job_id:
            from lib import state_unify
            return state_unify.annotate_job_stale(dict(job))
    from lib import state_unify
    for job in state_unify.synthesized_jobs(runs_dir):
        if job.get("job_id") == job_id:
            return job
    return None


def list_jobs(runs_dir, status=None, story=None, date=None,
              kind=None, limit=None, source=None,
              include_synthesized=True, now=None):
    """قائمة المهام (الأحدث أولًا).

    status: فلترة بالحالة؛ kind: فلترة بالنوع؛ story: فلترة
    بالقصة — يطابق رقم/عنوان القصة (مطابقة جزئية على حقلي
    story وtitle)؛ date: فلترة بتاريخ البدء YYYY-MM-DD؛
    limit: أقصى عدد (بلا حد إن غاب).

    توحيد الحالة (بند UX 4): المسار اليومي لا يسجّل في
    jobs.jsonl (register_job من batch/schedule فقط) فكان
    `jobs` فارغًا و`logs` مليئًا. افتراضيًا تُدمج مهام
    مولَّفة من سجل التشغيلات (lib.state_unify، موسومة
    synthesized) غير الممثلة أصلًا، و«running» العالقة بعد
    المهلة تُعلَّم stale. include_synthesized=False للقراءة
    الخام من jobs.jsonl وحده (مستهلكون داخليون كدمج logs).
    """
    if status is not None and status not in JOB_STATUSES:
        raise JobRegistryError(
            "حالة المهمة غير صالحة: %s (المسموح: %s)"
            % (status, "/".join(JOB_STATUSES)))
    if kind is not None and kind not in JOB_KINDS:
        raise JobRegistryError(
            "نوع المهمة غير صالح: %s (المسموح: %s)"
            % (kind, "/".join(JOB_KINDS)))
    path = registry_path(runs_dir)
    jobs = _read_all_locked(path)
    from lib import state_unify
    for job in jobs:
        state_unify.annotate_job_stale(job, now=now)
    if include_synthesized:
        known_ids = {j.get("job_id") for j in jobs}
        known_minute_title = {
            str(j.get("started_at") or "")[:16] + "|" +
            str(j.get("title") or j.get("story") or "")
            for j in jobs}
        for synth in state_unify.synthesized_jobs(
                runs_dir, now=now):
            if synth.get("job_id") in known_ids:
                continue
            key = (str(synth.get("started_at") or "")[:16]
                   .replace(" ", "T") + "|" +
                   str(synth.get("title") or ""))
            if key in known_minute_title:
                continue
            jobs.append(synth)
    if status is not None:
        jobs = [j for j in jobs if j.get("status") == status]
    if kind is not None:
        jobs = [j for j in jobs if j.get("kind") == kind]
    if story is not None:
        needle = str(story).strip()
        jobs = [j for j in jobs
                if needle in str(j.get("story") or "")
                or needle in str(j.get("title") or "")]
    if date is not None:
        jobs = [j for j in jobs
                if str(j.get("started_at") or "")[:10] == date]
    if source is not None:
        jobs = [j for j in jobs if j.get("source") == source]
    jobs.sort(key=lambda j: j.get("started_at") or "")
    # عكس القائمة بعد فرز مستقر (لا sorted(reverse=True): فهو
    # يُبقي المتساوين في ترتيب الملف — الأقدم أولًا — بينما
    # مهام في الثانية نفسها يجب أن تظهر الأحدث تسجيلًا أولًا).
    jobs.reverse()
    if limit is not None:
        jobs = jobs[:limit]
    return jobs


# ============================================================
# آلة حالات التسليم + سجل الوقوعات + قواعد الرئيس
# (جولة v0.1.63 — البنود 6 و10 و12 و19 و21 و28؛ العقدان ع4 و ع11)
#
# التسليم (handoff/delivery) سجل مستقل عن مهمة التشغيل
# (jobs.jsonl): له حالة واحدة صريحة من آلة الحالات، وحقل
# مصدر إلزامي بصيغة ع11، وعدّاد تنفيذات (runs) يزيد مع كل
# دخول إلى running، وعلامة بلاغ (flagged).
# ============================================================

DELIVERY_FILENAME = "deliveries.jsonl"

# آلة حالات التسليم (ع4): source → queued → running → waiting
# → resume → completed/failed/cancelled. أي انتقال خارج
# الجدول أدناه مرفوض — بلا انتقالات صامتة.
DELIVERY_STATES = ("source", "queued", "running", "waiting",
                   "resume", "completed", "failed", "cancelled")
DELIVERY_TERMINAL_STATES = ("completed", "failed", "cancelled")
DELIVERY_TRANSITIONS = {
    "source": ("queued", "cancelled"),
    "queued": ("running", "cancelled"),
    "running": ("waiting", "completed", "failed", "cancelled"),
    "waiting": ("resume", "failed", "cancelled"),
    "resume": ("running", "completed", "failed", "cancelled"),
    "completed": (),
    "failed": (),
    "cancelled": (),
}

# حالات وقوعات الروتينات (ع4، بند 6) وكلمات السبب الثابتة.
ROUTINE_STATES = ("ran", "failed", "missed", "skipped",
                  "queued", "running")
ROUTINE_REASONS = ("previous_active", "cap_reached", "no_new_data",
                   "check_failed", "missed_window", "busy_wait",
                   "completed", "failed", "manual_skip")
ROUTINE_LEDGER_FILENAME = "routines.ledger.jsonl"

# سقوف القوائم (ع4/ع17، البندان 12 و31) — معرّفة في
# lib.team_file ومستوردة في أعلى الملف (مصدر واحد).

# حالات الانتظار (بند 19/21 — ما يرجعه wait_for_conversation)
# وحالات المهمة التي تُشتق منها.
WAIT_OUTCOMES = ("settled", "needs-user", "failed", "stalled",
                 "timed-out")
WAIT_JOB_STATES = ("completed", "idle", "needs-input", "failed",
                   "stalled", "timed-out")
_WAIT_OUTCOME_BY_JOB_STATE = {
    "completed": "settled",
    "idle": "settled",
    "needs-input": "needs-user",
    "failed": "failed",
    "stalled": "stalled",
    "timed-out": "timed-out",
}

# حالات إيقاف العمال (بند 28): pause يجمّد قابلًا للاستئناف،
# وstop نهائي لا يُستأنف.
WORKER_STATES = ("active", "paused", "stopped")
WORKERS_FILENAME = "workers.json"


def format_source(who, what, authority):
    """ابنِ تسمية مصدر بصيغة ع11.

    `[From <who> · <what> · <authority>]` — توضع على كل نص
    وارد من عامل آخر أو webhook أو بريد.
    """
    return "[From %s · %s · %s]" % (who, what, authority)


def is_valid_source_label(source):
    """هل التسمية بصيغة ع11 (تبدأ بـ [From وتحمل فاصلَي ·)؟"""
    if not isinstance(source, str) or not source.strip():
        return False
    text = source.strip()
    return (text.startswith("[From ") and text.endswith("]")
            and text.count("·") >= 2)


def _delivery_path(runs_dir):
    """مسار ملف سجل التسليمات (runs/deliveries.jsonl)."""
    base = os.path.abspath(os.path.expanduser(runs_dir))
    return os.path.join(base, DELIVERY_FILENAME)


def _locked_file(path):
    """سياق قفل ملف حصري لملف معيّن (نمط _locked نفسه).

    يرجع ملف القفل المفتوح — يُغلق ويُحرَّر عند الخروج.
    """
    os.makedirs(os.path.dirname(path), exist_ok=True)
    lock_path = path + ".lock"
    lock_f = open(lock_path, "a+", encoding="utf-8")
    fcntl.flock(lock_f, fcntl.LOCK_EX)
    return lock_f


def _read_deliveries_locked(path):
    """اقرأ كل التسليمات السليمة (يُستدعى والقفل ممسوك)."""
    deliveries = []
    if not os.path.isfile(path):
        return deliveries
    try:
        with open(path, encoding="utf-8") as fh:
            lines = fh.readlines()
    except OSError:
        return deliveries
    for line in lines:
        line = line.strip()
        if not line:
            continue
        try:
            record = json.loads(line)
        except ValueError:
            continue
        if isinstance(record, dict) and record.get("id"):
            deliveries.append(record)
    return deliveries


def _write_deliveries_locked(path, deliveries):
    """اكتب كل التسليمات ذريًا (يُستدعى والقفل ممسوك)."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path),
                               prefix=".deliveries-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            for record in deliveries:
                fh.write(json.dumps(record, ensure_ascii=False,
                                    default=str, allow_nan=False) + "\n")
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _new_delivery_id():
    """معرّف تسليم فريد: handoff-YYYYMMDD-HHMMSS-xxxxxxxx."""
    return "handoff-%s-%s" % (time.strftime("%Y%m%d-%H%M%S"),
                              uuid.uuid4().hex[:8])


def register_delivery(runs_dir, source, kind=None, title=None,
                      parent_id=None, delivery_id=None):
    """سجّل تسليمًا جديدًا بحالة source؛ ارجع سجله.

    source: تسمية مصدر إلزامية بصيغة ع11 — تسليم بلا مصدر
    مرفوض (بند 10: المنسّق يرفض أي طلب موافقة بلا تسمية
    مصدر صحيحة). kind/title: وصف اختياري للتسليم.
    parent_id: معرّف التسليم الأب إن كان هذا التسليم مفوَّضًا
    منه (للمقاطعة الشجرية).
    """
    if not is_valid_source_label(source):
        raise JobRegistryError(
            "تسمية المصدر غير صالحة — يلزم صيغة ع11: "
            "[From <who> · <what> · <authority>]")
    now = now_cairo_iso()
    record = {
        "schema_version": SCHEMA_VERSION,
        "id": delivery_id or _new_delivery_id(),
        "source": source,
        "state": "source",
        "kind": kind or "",
        "title": title or "",
        "runs": 0,
        "flagged": False,
        "parent_id": parent_id,
        "wait_outcome": None,
        "error": None,
        "created_at": now,
        "updated_at": now,
    }
    with _REGISTRY_THREAD_LOCK:
        path = _delivery_path(runs_dir)
        lock_f = _locked_file(path)
        try:
            deliveries = _read_deliveries_locked(path)
            if any(d.get("id") == record["id"] for d in deliveries):
                raise JobRegistryError(
                    "معرّف تسليم مكرر: %s" % record["id"])
            deliveries.append(record)
            _write_deliveries_locked(path, deliveries)
        finally:
            fcntl.flock(lock_f, fcntl.LOCK_UN)
            lock_f.close()
    return record


def transition_delivery(runs_dir, delivery_id, new_state,
                        error=None):
    """انقل تسليمًا إلى حالة جديدة؛ ارجع سجله أو None إن غاب.

    الانتقال غير المسموح في DELIVERY_TRANSITIONS مرفوض
    بـJobRegistryError (بلا انتقال صامت). الدخول إلى running
    يزيد عدّاد التنفيذات runs. error يُقصّ إلى 2000 حرف.
    """
    if new_state not in DELIVERY_STATES:
        raise JobRegistryError(
            "حالة التسليم غير صالحة: %s (المسموح: %s)"
            % (new_state, "/".join(DELIVERY_STATES)))
    with _REGISTRY_THREAD_LOCK:
        path = _delivery_path(runs_dir)
        lock_f = _locked_file(path)
        try:
            deliveries = _read_deliveries_locked(path)
            target = None
            for record in deliveries:
                if record.get("id") == delivery_id:
                    target = record
                    break
            if target is None:
                return None
            current = target.get("state") or "source"
            if new_state not in DELIVERY_TRANSITIONS.get(current, ()):
                raise JobRegistryError(
                    "انتقال تسليم غير مسموح: %s → %s"
                    % (current, new_state))
            if new_state == "running":
                target["runs"] = int(target.get("runs") or 0) + 1
            target["state"] = new_state
            target["updated_at"] = now_cairo_iso()
            if error is not None:
                target["error"] = str(error)[:2000]
            _write_deliveries_locked(path, deliveries)
            return dict(target)
        finally:
            fcntl.flock(lock_f, fcntl.LOCK_UN)
            lock_f.close()


def get_delivery(runs_dir, delivery_id):
    """اجلب تسليمًا بالمعرّف؛ None إن غاب."""
    path = _delivery_path(runs_dir)
    for record in _read_deliveries_locked(path):
        if record.get("id") == delivery_id:
            return record
    return None


def list_deliveries(runs_dir, state=None, source=None,
                    flagged=None, limit=None):
    """قائمة التسليمات (الأحدث أولًا).

    state: فلترة بالحالة؛ source: فلترة بتسمية المصدر (مطابقة
    تامة)؛ flagged: فلترة بالعلامة؛ limit: أقصى عدد.
    """
    if state is not None and state not in DELIVERY_STATES:
        raise JobRegistryError(
            "حالة التسليم غير صالحة: %s (المسموح: %s)"
            % (state, "/".join(DELIVERY_STATES)))
    path = _delivery_path(runs_dir)
    deliveries = _read_deliveries_locked(path)
    if state is not None:
        deliveries = [d for d in deliveries
                      if d.get("state") == state]
    if source is not None:
        deliveries = [d for d in deliveries
                      if d.get("source") == source]
    if flagged is not None:
        deliveries = [d for d in deliveries
                      if bool(d.get("flagged")) is bool(flagged)]
    deliveries.sort(key=lambda d: d.get("created_at") or "")
    deliveries.reverse()
    if limit is not None:
        deliveries = deliveries[:limit]
    return deliveries


def flag_delivery(runs_dir, delivery_id, flagged=True):
    """ضع علامة بلاغ على تسليم (أو أزلها)؛ ارجع سجله أو None."""
    with _REGISTRY_THREAD_LOCK:
        path = _delivery_path(runs_dir)
        lock_f = _locked_file(path)
        try:
            deliveries = _read_deliveries_locked(path)
            target = None
            for record in deliveries:
                if record.get("id") == delivery_id:
                    target = record
                    break
            if target is None:
                return None
            target["flagged"] = bool(flagged)
            target["updated_at"] = now_cairo_iso()
            _write_deliveries_locked(path, deliveries)
            return dict(target)
        finally:
            fcntl.flock(lock_f, fcntl.LOCK_UN)
            lock_f.close()


def set_delivery_wait_outcome(runs_dir, delivery_id, outcome):
    """سجّل نتيجة انتظار تسليم؛ ارجع سجله أو None إن غاب.

    outcome إحدى حالات الانتظار الخمس (بند 21) — قيمة غيرها
    مرفوضة.
    """
    if outcome not in WAIT_OUTCOMES:
        raise JobRegistryError(
            "نتيجة الانتظار غير صالحة: %s (المسموح: %s)"
            % (outcome, "/".join(WAIT_OUTCOMES)))
    with _REGISTRY_THREAD_LOCK:
        path = _delivery_path(runs_dir)
        lock_f = _locked_file(path)
        try:
            deliveries = _read_deliveries_locked(path)
            target = None
            for record in deliveries:
                if record.get("id") == delivery_id:
                    target = record
                    break
            if target is None:
                return None
            target["wait_outcome"] = outcome
            target["updated_at"] = now_cairo_iso()
            _write_deliveries_locked(path, deliveries)
            return dict(target)
        finally:
            fcntl.flock(lock_f, fcntl.LOCK_UN)
            lock_f.close()


def wait_outcome_for_state(job_state):
    """حوّل حالة مهمة إلى نتيجة انتظار (بند 19).

    completed/idle → settled، وneeds-input → needs-user،
    والباقي بنفس الاسم. حالة مجهولة مرفوضة.
    """
    if job_state not in _WAIT_OUTCOME_BY_JOB_STATE:
        raise JobRegistryError(
            "حالة مهمة غير صالحة للانتظار: %s (المسموح: %s)"
            % (job_state, "/".join(WAIT_JOB_STATES)))
    return _WAIT_OUTCOME_BY_JOB_STATE[job_state]


def format_deliveries(deliveries):
    """نص عربي لقائمة تسليمات (لعرض `handoffs list`)."""
    if not deliveries:
        return "لا تسليمات مسجلة بعد"
    lines = []
    for record in deliveries:
        created = str(record.get("created_at") or "؟")[:16].replace(
            "T", " ")
        line = "%s — %s — %s — تنفيذات %s" % (
            created, record.get("title") or record.get("kind") or "؟",
            record.get("state") or "؟",
            record.get("runs") or 0)
        if record.get("id"):
            line += " — %s" % record["id"]
        if record.get("flagged"):
            line += " (مُبلَّغ عنه)"
        if record.get("wait_outcome"):
            line += " — انتظار: %s" % record["wait_outcome"]
        lines.append(line)
    return "\n".join(lines)


# --- سجل وقوعات الروتينات (بند 6) ---

def routine_ledger_path(runs_dir):
    """مسار سجل وقوعات الروتينات (runs/routines.ledger.jsonl)."""
    base = os.path.abspath(os.path.expanduser(runs_dir))
    return os.path.join(base, ROUTINE_LEDGER_FILENAME)


def append_routine_ledger(runs_dir, routine, state, reason,
                          job_id=None, count=1):
    """ألحق سطر وقوع واحد بسجل الروتينات؛ ارجع السطر.

    السطر معرّفات وأوقات وعدّادات فقط — أبدًا مطالبات أو
    مخرجات (ع4). state إحدى حالات الوقوعات الست، وreason
    إحدى كلمات السبب الثابتة — غيرهما مرفوض.
    """
    if state not in ROUTINE_STATES:
        raise JobRegistryError(
            "حالة وقوع غير صالحة: %s (المسموح: %s)"
            % (state, "/".join(ROUTINE_STATES)))
    if reason not in ROUTINE_REASONS:
        raise JobRegistryError(
            "كلمة سبب غير صالحة: %s (المسموح: %s)"
            % (reason, "/".join(ROUTINE_REASONS)))
    entry = {
        "ts": now_cairo_iso(),
        "routine": routine,
        "state": state,
        "reason": reason,
        "job_id": job_id,
        "count": int(count),
    }
    with _REGISTRY_THREAD_LOCK:
        path = routine_ledger_path(runs_dir)
        lock_f = _locked_file(path)
        try:
            with open(path, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(entry, ensure_ascii=False, allow_nan=False) + "\n")
        finally:
            fcntl.flock(lock_f, fcntl.LOCK_UN)
            lock_f.close()
    return entry


def read_routine_ledger(runs_dir, routine=None, state=None,
                        limit=200):
    """اقرأ سجل الوقوعات (الأحدث أولًا، بحد 200 سطرًا).

    سطر تالف يُتخطى ولا يُسقط السجل.
    """
    path = routine_ledger_path(runs_dir)
    entries = []
    if os.path.isfile(path):
        try:
            with open(path, encoding="utf-8") as fh:
                lines = fh.readlines()
        except OSError:
            lines = []
        for line in lines:
            line = line.strip()
            if not line:
                continue
            try:
                entry = json.loads(line)
            except ValueError:
                continue
            if isinstance(entry, dict) and entry.get("routine"):
                entries.append(entry)
    if routine is not None:
        entries = [e for e in entries if e.get("routine") == routine]
    if state is not None:
        entries = [e for e in entries if e.get("state") == state]
    entries.reverse()
    if limit is not None:
        entries = entries[:limit]
    return entries


# --- سقوف القوائم وتوجيه الطلب الجماعي (البندان 12 و31) ---

def enforce_roster_size(total_bots):
    """ارفض قائمة فوق سقف 40 عاملًا؛ ارجع العدد إن كان مسموحًا."""
    if int(total_bots) > ROSTER_MAX_BOTS:
        raise JobRegistryError(
            "قائمة العمال فوق السقف: %s (الأقصى %s)"
            % (total_bots, ROSTER_MAX_BOTS))
    return int(total_bots)


def roster_size_ok(total_bots):
    """هل عدد العمال ضمن السقف (≤40)؟"""
    return int(total_bots) <= ROSTER_MAX_BOTS


def others_count_ok(others_count):
    """هل عدد غير الرئيس يبلغ الحد الأدنى (≥8)؟"""
    return int(others_count) >= OTHERS_MIN_BOTS


def route_group_message(target, chief="chief"):
    """وجّه طلبًا جماعيًا: `@everyone` يذهب للمنسّق وحده.

    أي هدف آخر يرجع كما هو — بلا مروحة جماعية تُغرق العمال.
    """
    if target in ("@everyone", "everyone"):
        return chief
    return target


# --- المقاطعة (بند 19): مهمة + شجرتها ---

def _descendant_ids(records, id_key, parent_key, root_id):
    """كل الأحفاد (مباشرون وغير مباشرين) لجذر عبر parent_id."""
    children = {}
    for record in records:
        parent = record.get(parent_key)
        if parent:
            children.setdefault(parent, []).append(record.get(id_key))
    found = []
    stack = list(children.get(root_id, []))
    while stack:
        current = stack.pop()
        found.append(current)
        stack.extend(children.get(current, []))
    return found


def interrupt_delivery(runs_dir, delivery_id):
    """قاطع تسليمًا وشجرته المفوَّضة: كل غير منتهٍ → cancelled.

    التسليمات المنتهية أصلًا (completed/failed/cancelled) لا
    تُمسّ. يرجع قائمة السجلات التي تغيّرت (الجذر أولًا).
    """
    with _REGISTRY_THREAD_LOCK:
        path = _delivery_path(runs_dir)
        lock_f = _locked_file(path)
        try:
            deliveries = _read_deliveries_locked(path)
            by_id = {d.get("id"): d for d in deliveries}
            if delivery_id not in by_id:
                return []
            targets = [delivery_id] + _descendant_ids(
                deliveries, "id", "parent_id", delivery_id)
            changed = []
            for target_id in targets:
                record = by_id.get(target_id)
                if record is None:
                    continue
                if record.get("state") in DELIVERY_TERMINAL_STATES:
                    continue
                record["state"] = "cancelled"
                record["updated_at"] = now_cairo_iso()
                changed.append(dict(record))
            if changed:
                _write_deliveries_locked(path, deliveries)
            return changed
        finally:
            fcntl.flock(lock_f, fcntl.LOCK_UN)
            lock_f.close()


def interrupt_job(runs_dir, job_id):
    """قاطع مهمة تشغيل وشجرتها: كل غير منتهية → cancelled.

    المهمة المنتهية (done/failed/skipped/reused/cancelled) لا
    تُمسّ. الانتهاء يختم finished_at. يرجع قائمة السجلات
    التي تغيّرت (الجذر أولًا).
    """
    _TERMINAL = ("done", "failed", "skipped", "reused", "cancelled")
    with _REGISTRY_THREAD_LOCK:
        path, lock_f = _locked(runs_dir)
        try:
            jobs = _read_all_locked(path)
            by_id = {j.get("job_id"): j for j in jobs}
            if job_id not in by_id:
                return []
            targets = [job_id] + _descendant_ids(
                jobs, "job_id", "parent_id", job_id)
            changed = []
            for target_id in targets:
                record = by_id.get(target_id)
                if record is None:
                    continue
                if record.get("status") in _TERMINAL:
                    continue
                if (record.get("status") == "running"
                        and not record.get("finished_at")):
                    record["finished_at"] = now_cairo_iso()
                record["status"] = "cancelled"
                changed.append(dict(record))
            if changed:
                _write_all_locked(path, jobs)
            return changed
        finally:
            fcntl.flock(lock_f, fcntl.LOCK_UN)
            lock_f.close()


# --- إيقاف العمال (بند 28): pause قابل للاستئناف، stop نهائي ---

def _workers_path(runs_dir):
    """مسار ملف حالات العمال (runs/workers.json)."""
    base = os.path.abspath(os.path.expanduser(runs_dir))
    return os.path.join(base, WORKERS_FILENAME)


def _read_workers_locked(path):
    """اقرأ حالات العمال (يُستدعى والقفل ممسوك)."""
    if not os.path.isfile(path):
        return {}
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except (ValueError, OSError):
        return {}
    return data if isinstance(data, dict) else {}


def _write_workers_locked(path, workers):
    """اكتب حالات العمال ذريًا (يُستدعى والقفل ممسوك)."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path),
                               prefix=".workers-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(workers, fh, ensure_ascii=False, allow_nan=False)
            fh.write("\n")
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def set_worker_state(runs_dir, worker, state):
    """اضبط حالة عامل؛ ارجع {"worker"، "state"}.

    paused: مجمّد قابل للاستئناف؛ stopped: منتهٍ نهائيًا —
    أي انتقال من stopped مرفوض (لا استئناف بعد stop).
    """
    if state not in WORKER_STATES:
        raise JobRegistryError(
            "حالة العامل غير صالحة: %s (المسموح: %s)"
            % (state, "/".join(WORKER_STATES)))
    with _REGISTRY_THREAD_LOCK:
        path = _workers_path(runs_dir)
        lock_f = _locked_file(path)
        try:
            workers = _read_workers_locked(path)
            current = workers.get(worker, "active")
            if current == "stopped" and state != "stopped":
                raise JobRegistryError(
                    "العامل %s موقوف نهائيًا (stop) — لا يُستأنف"
                    % worker)
            workers[worker] = state
            _write_workers_locked(path, workers)
            return {"worker": worker, "state": state}
        finally:
            fcntl.flock(lock_f, fcntl.LOCK_UN)
            lock_f.close()


def pause_worker(runs_dir, worker):
    """جمّد عاملًا (قابل للاستئناف بـresume_worker)."""
    return set_worker_state(runs_dir, worker, "paused")


def resume_worker(runs_dir, worker):
    """استأنف عاملًا مجمّدًا (pause فقط — لا استئناف بعد stop)."""
    return set_worker_state(runs_dir, worker, "active")


def stop_worker(runs_dir, worker):
    """أنهِ عاملًا نهائيًا (stop — لا يُستأنف بعده)."""
    return set_worker_state(runs_dir, worker, "stopped")


def get_worker_state(runs_dir, worker):
    """حالة عامل؛ "active" إن لم يُسجَّل له شيء بعد."""
    path = _workers_path(runs_dir)
    workers = _read_workers_locked(path)
    state = workers.get(worker, "active")
    return state if state in WORKER_STATES else "active"


def list_workers(runs_dir):
    """كل حالات العمال المسجلة {worker: state}."""
    return _read_workers_locked(_workers_path(runs_dir))


def format_jobs(jobs):
    """نص عربي لقائمة مهام (لعرض `jobs list` مستقبلًا)."""
    if not jobs:
        return "لا مهام مسجلة بعد — شغّل دفعة أو إنتاجًا أولًا"
    _status_ar = {"done": "ناجح", "failed": "فاشل", "running": "جارٍ",
                  "crashed": "تعطّل", "pending": "معلّق", "queued": "في الطابور"}
    lines = []
    for job in jobs:
        started = str(job.get("started_at") or "؟")[:16].replace("T", " ")
        line = "%s — %s «%s» — %s" % (
            started, job.get("kind") or "؟",
            job.get("title") or job.get("story") or "؟",
            _status_ar.get(str(job.get("status") or ""), job.get("status") or "؟"))
        if job.get("job_id"):
            # المعرّف في السطر نفسه — بدونه لا يعمل `jobs show`.
            line += " — %s" % job["job_id"]
        if job.get("reused"):
            line += " (أُعيد استخدامه)"
        if job.get("stale"):
            line += " ⚠ عالقة"
        if job.get("synthesized"):
            line += " (من سجل التشغيلات)"
        outputs = job.get("outputs") or []
        if outputs:
            line += " — %s" % outputs[0]
        if job.get("stale") and job.get("stale_note"):
            line += " (%s)" % job["stale_note"]
        elif job.get("error"):
            line += " (%s)" % str(job["error"])[:120]
        lines.append(line)
    return "\n".join(lines)


# ============================================================
# سجل توليد موحَّد في SQLite + نموذج job_id والاستطلاع
# (جولة أنماط flow-agent §6.2/§9.5.4 + google-flow-mcp §6.3/§9.3)
#
# قرار المنسق: يُبنى فوق القائم لا مخزن جديد منافس — مخزن
# SQLite واحد (`runs/flow.db`) بجداول `generations`/`media`/
# `accounts`، وسجل المهام JSONL أعلاه (`jobs.jsonl`) وسجل
# التشغيل (`lib/run_record.py`) ودفتر التكلفة
# (`lib/cost_ledger.py`) باقية كما هي؛ و`record_generation`
# هنا هو نقطة الكتابة الواحدة التي تعكس إليها المحوّلات
# (cost_ledger.record_generation_cost وrun_record).
#
# حالات التوليد صريحة: queued / running / succeeded / failed /
# empty (فارغ — بلا مخرجات) — غير حالات سجل المهام القديم
# (running/done/...) فلا تُخلط بهما.
#
# لا يوجد هنا أي اتصال بـFlow ولا أتمتة متصفح ولا كوكيز:
# `start_job` يسجّل الطلب ويعيد معرّفًا فورًا، و`check_job`
# يستطلع الحالة المحفوظة (أو قارئ حالة يحقنه المستدعي —
# عامل آخر يربط القارئ الحي بأوامر CLI)، و`show_latest`
# يعيد أحدث مخرج محفوظ. التوليد الفعلي يدوي في Flow اليوم.
# ============================================================

FLOW_DB_FILENAME = "flow.db"

GENERATION_KINDS = ("image", "video")
GENERATION_STATUSES = ("queued", "running", "succeeded", "failed",
                       "empty")
GENERATION_TERMINAL_STATUSES = ("succeeded", "failed", "empty")

# مهلة الاستطلاع لكل استدعاء (45 ثانية — كما في الأداة
# المرجعية) والمهلة القصوى للانتظار حسب النوع.
POLL_WAIT_SECONDS = 45
GENERATION_MAX_WAIT_SECONDS = {"video": 600, "image": 240}
# إعادة تحميل الحالة عند فقدان النتيجة قبل إعلان الفشل.
RELOAD_ATTEMPTS = 2

# أسماء بديلة لأنواع التوليد تُطبَّع إلى image/video.
_GENERATION_KIND_ALIASES = {
    "image": "image",
    "generate_frame": "image",
    "frame": "image",
    "video": "video",
    "text_to_video": "video",
    "frames_to_video": "video",
    "reference_to_video": "video",
}

_GENERATION_COLUMNS = (
    "job_id", "prompt", "kind", "aspect", "duration_seconds",
    "status", "elapsed_seconds", "credits_spent",
    "credits_certain", "credits_before", "credits_after",
    "credits_used", "credits_cost", "file_path", "model",
    "quality", "count", "start_frame", "max_budget_credits",
    "payload_json", "error", "reload_attempts", "created_at",
    "updated_at",
)

# حقول يقبلها update_generation (بما فيها created_at — لضبط
# المهلة في الاختبار وتسجيل وقت بدء فعلي من قارئ خارجي).
_UPDATEABLE_GENERATION_FIELDS = set(_GENERATION_COLUMNS) - {"job_id"}


def flow_db_path(runs_dir):
    """مسار مخزن التوليد الموحّد (runs/flow.db)."""
    base = os.path.abspath(os.path.expanduser(runs_dir))
    return os.path.join(base, FLOW_DB_FILENAME)


def _default_runs_dir():
    """مجلد runs الافتراضي (جذر الاستوديو/runs)."""
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(root, "runs")


def _flow_db_connect(runs_dir):
    """اتصال SQLite بالمخزن (يُنشئ المجلد والجداول إن غابا)."""
    path = flow_db_path(runs_dir)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass
    return conn


def ensure_flow_db(runs_dir):
    """أنشئ جداول المخزن الموحّد إن غابت (وهجّر أعمدة ناقصة).

    جداول: generations (سجل كل طلب توليد) وmedia (مخرجات
    قابلة لإعادة الاستخدام بإطار/معرّف) وaccounts (رصيد
    الحساب الواحد — بلا تجميع حسابات). يرجع مسار قاعدة
    البيانات.
    """
    path = flow_db_path(runs_dir)
    with _REGISTRY_THREAD_LOCK:
        conn = _flow_db_connect(runs_dir)
        try:
            conn.execute(
                "CREATE TABLE IF NOT EXISTS generations ("
                "job_id TEXT PRIMARY KEY, prompt TEXT, kind TEXT, "
                "aspect TEXT, duration_seconds REAL, status TEXT, "
                "elapsed_seconds REAL, credits_spent INTEGER, "
                "credits_certain INTEGER, credits_before INTEGER, "
                "credits_after INTEGER, credits_used INTEGER, "
                "credits_cost INTEGER, file_path TEXT, model TEXT, "
                "quality TEXT, count INTEGER, start_frame TEXT, "
                "max_budget_credits INTEGER, payload_json TEXT, "
                "error TEXT, reload_attempts INTEGER DEFAULT 0, "
                "created_at TEXT, updated_at TEXT)")
            conn.execute(
                "CREATE TABLE IF NOT EXISTS media ("
                "media_id TEXT PRIMARY KEY, job_id TEXT, "
                "file_path TEXT, kind TEXT, created_at TEXT)")
            conn.execute(
                "CREATE TABLE IF NOT EXISTS accounts ("
                "account_id TEXT PRIMARY KEY, label TEXT, "
                "balance_units INTEGER, updated_at TEXT)")
            # هجرة أعمدة أضيفت بعد إنشاء قاعدة قديمة.
            existing = {row[1] for row in conn.execute(
                "PRAGMA table_info(generations)")}
            for column, definition in (
                    ("payload_json", "TEXT"),
                    ("reload_attempts", "INTEGER DEFAULT 0"),
                    ("credits_before", "INTEGER"),
                    ("credits_after", "INTEGER"),
                    ("credits_used", "INTEGER"),
                    ("credits_cost", "INTEGER"),
                    ("credits_certain", "INTEGER")):
                if column not in existing:
                    conn.execute("ALTER TABLE generations ADD COLUMN "
                                 "%s %s" % (column, definition))
            conn.commit()
        finally:
            conn.close()
    return path


def _generation_row_to_dict(row):
    """صف SQLite ← قاموس (مع حقل payload مفكوكًا إن وُجد)."""
    if row is None:
        return None
    record = dict(row)
    payload = record.get("payload_json")
    if payload:
        try:
            record["payload"] = json.loads(payload)
        except ValueError:
            record["payload"] = None
    record["credits_certain"] = bool(record.get("credits_certain"))
    return record


def _now_iso():
    return now_cairo_iso()


def normalize_generation_kind(kind):
    """طبّع نوع توليد إلى image/video؛ ValueError عند مجهول."""
    key = str(kind or "").strip().lower()
    if key in _GENERATION_KIND_ALIASES:
        return _GENERATION_KIND_ALIASES[key]
    raise JobRegistryError(
        "نوع التوليد غير صالح: %s (المسموح: %s)"
        % (kind, "/".join(sorted(
            set(_GENERATION_KIND_ALIASES.values())))))


_CREDIT_AMOUNT_FIELDS = ("credits_spent", "credits_before",
                         "credits_after", "credits_used",
                         "credits_cost")


def _validate_credit_amounts(values):
    """مبالغ كريدت سجل التوليد: ≥ 0 منتهية غير bool.

    قيد سالب في مخزن التوليد الموحّد كان يُكتب كما هو
    فيمحو إنفاقًا من أي جمع لاحق ويعيد فتح السقوف —
    يُرفض عند الكتابة (record/update) قبل أي حفظ.
    """
    for field in _CREDIT_AMOUNT_FIELDS:
        value = values.get(field)
        if value is None:
            continue
        if isinstance(value, bool) \
                or type(value) not in (int, float) \
                or not math.isfinite(value) or value < 0:
            raise JobRegistryError(
                "%s يجب أن يكون رقمًا منتهيًا ≥ 0: %r "
                "(bool/NaN/Inf/سالب مرفوض صراحةً)"
                % (field, value))


def record_generation(runs_dir, job_id, prompt=None, kind="video",
                      aspect="9:16", duration_seconds=None,
                      status="queued", elapsed_seconds=None,
                      credits_spent=None, credits_certain=True,
                      credits_before=None, credits_after=None,
                      credits_used=None, credits_cost=None,
                      file_path=None, model=None, quality=None,
                      count=None, start_frame=None,
                      max_budget_credits=None, payload=None,
                      error=None):
    """سجّل/حدّث طلب توليد في المخزن الموحّد (upsert).

    نقطة الكتابة الواحدة التي تعكس إليها محوّلات
    cost_ledger وrun_record. job_id إلزامي؛ والحالة إحدى
    الحالات الخمس الصريحة؛ والنوع image/video. يرجع السجل
    كاملًا بعد الكتابة. يرفع JobRegistryError عند نوع/حالة
    غير صالحة.
    """
    if not (job_id or "").strip():
        raise JobRegistryError("معرّف المهمة مطلوب")
    kind = normalize_generation_kind(kind)
    if status not in GENERATION_STATUSES:
        raise JobRegistryError(
            "حالة التوليد غير صالحة: %s (المسموح: %s)"
            % (status, "/".join(GENERATION_STATUSES)))
    _validate_credit_amounts({
        "credits_spent": credits_spent,
        "credits_before": credits_before,
        "credits_after": credits_after,
        "credits_used": credits_used,
        "credits_cost": credits_cost})
    ensure_flow_db(runs_dir)
    now = _now_iso()
    values = {
        "job_id": job_id,
        "prompt": prompt,
        "kind": kind,
        "aspect": aspect,
        "duration_seconds": duration_seconds,
        "status": status,
        "elapsed_seconds": elapsed_seconds,
        "credits_spent": credits_spent,
        "credits_certain": 1 if credits_certain else 0,
        "credits_before": credits_before,
        "credits_after": credits_after,
        "credits_used": credits_used,
        "credits_cost": credits_cost,
        "file_path": file_path,
        "model": model,
        "quality": quality,
        "count": count,
        "start_frame": start_frame,
        "max_budget_credits": max_budget_credits,
        "payload_json": (json.dumps(payload, ensure_ascii=False,
                                    default=str, allow_nan=False)
                         if payload is not None else None),
        "error": (str(error)[:2000] if error is not None else None),
        "reload_attempts": 0,
        "created_at": now,
        "updated_at": now,
    }
    with _REGISTRY_THREAD_LOCK:
        conn = _flow_db_connect(runs_dir)
        try:
            existing = conn.execute(
                "SELECT * FROM generations WHERE job_id = ?",
                (job_id,)).fetchone()
            if existing is None:
                columns = ", ".join(_GENERATION_COLUMNS)
                placeholders = ", ".join("?" * len(_GENERATION_COLUMNS))
                conn.execute(
                    "INSERT INTO generations (%s) VALUES (%s)"
                    % (columns, placeholders),
                    [values[c] for c in _GENERATION_COLUMNS])
            else:
                current = dict(existing)
                for key, value in values.items():
                    if key in ("job_id", "created_at"):
                        continue
                    # لا تراجع عن حالة نهائية: عكس لاحق (مثلًا من
                    # دفتر التكلفة بعد الاكتمال) لا يُرجع مهمة
                    # succeeded/failed/empty إلى queued/running.
                    if (key == "status"
                            and current.get("status") in
                            GENERATION_TERMINAL_STATUSES
                            and value not in
                            GENERATION_TERMINAL_STATUSES):
                        continue
                    # None تعني «لا تغيير» عند التحديث — ما عدا
                    # الحقول الصريحة القابلة للمسح (error/file_path
                    # تُمسح بـ"" لا بـNone).
                    if value is not None:
                        current[key] = value
                current["updated_at"] = now
                assignments = ", ".join(
                    "%s = ?" % c for c in _GENERATION_COLUMNS
                    if c != "job_id")
                conn.execute(
                    "UPDATE generations SET %s WHERE job_id = ?"
                    % assignments,
                    [current[c] for c in _GENERATION_COLUMNS
                     if c != "job_id"] + [job_id])
            conn.commit()
            row = conn.execute(
                "SELECT * FROM generations WHERE job_id = ?",
                (job_id,)).fetchone()
            return _generation_row_to_dict(row)
        finally:
            conn.close()


def get_generation(runs_dir, job_id):
    """اجلب طلب توليد بالمعرّف؛ None إن غاب."""
    ensure_flow_db(runs_dir)
    conn = _flow_db_connect(runs_dir)
    try:
        row = conn.execute(
            "SELECT * FROM generations WHERE job_id = ?",
            (job_id,)).fetchone()
        return _generation_row_to_dict(row)
    finally:
        conn.close()


def update_generation(runs_dir, job_id, **fields):
    """حدّث حقول طلب توليد؛ ارجع سجله أو None إن غاب.

    الحقول من _UPDATEABLE_GENERATION_FIELDS فقط — حقل مجهول
    يرفع JobRegistryError. الانتقال إلى حالة نهائية يختم
    updated_at؛ وelapsed_seconds تُحسب من created_at إن
    غابت عند الانتقال النهائي.
    """
    unknown = set(fields) - _UPDATEABLE_GENERATION_FIELDS
    if unknown:
        raise JobRegistryError(
            "حقول توليد غير صالحة: %s" % ", ".join(sorted(unknown)))
    if "status" in fields and fields["status"] not in GENERATION_STATUSES:
        from lib import state_unify as _su
        raise JobRegistryError(
            "حالة التوليد غير صالحة: %s (المسموح: %s)"
            % (fields["status"],
               "، ".join("%s (%s)" % (_su.status_label(s), s)
                          for s in GENERATION_STATUSES)))
    if "kind" in fields:
        fields["kind"] = normalize_generation_kind(fields["kind"])
    _validate_credit_amounts(fields)
    ensure_flow_db(runs_dir)
    with _REGISTRY_THREAD_LOCK:
        conn = _flow_db_connect(runs_dir)
        try:
            row = conn.execute(
                "SELECT * FROM generations WHERE job_id = ?",
                (job_id,)).fetchone()
            if row is None:
                return None
            current = dict(row)
            for key, value in fields.items():
                if key == "payload":
                    current["payload_json"] = json.dumps(
                        value, ensure_ascii=False, default=str, allow_nan=False)
                elif key == "credits_certain":
                    current[key] = 1 if value else 0
                else:
                    current[key] = value
            current["updated_at"] = _now_iso()
            if (current.get("status") in GENERATION_TERMINAL_STATUSES
                    and current.get("elapsed_seconds") is None):
                current["elapsed_seconds"] = _elapsed_since(
                    current.get("created_at"))
            assignments = ", ".join(
                "%s = ?" % c for c in _GENERATION_COLUMNS
                if c != "job_id")
            conn.execute(
                "UPDATE generations SET %s WHERE job_id = ?"
                % assignments,
                [current[c] for c in _GENERATION_COLUMNS
                 if c != "job_id"] + [job_id])
            conn.commit()
            row = conn.execute(
                "SELECT * FROM generations WHERE job_id = ?",
                (job_id,)).fetchone()
            return _generation_row_to_dict(row)
        finally:
            conn.close()


def _elapsed_since(created_at, now=None):
    """ثوانٍ منقضية منذ created_at (ISO) — أو None إن تعذّر."""
    if not created_at:
        return None
    try:
        start = datetime.fromisoformat(str(created_at))
        moment = now or datetime.now(tz=CAIRO)
        if start.tzinfo is None:
            start = start.replace(tzinfo=CAIRO)
        return round((moment - start).total_seconds(), 1)
    except ValueError:
        return None


def list_generations(runs_dir, status=None, kind=None, limit=None):
    """قائمة طلبات التوليد (الأحدث أولًا).

    status: فلترة بالحالة الخمس؛ kind: فلترة بالنوع
    (image/video)؛ limit: أقصى عدد.
    """
    if status is not None and status not in GENERATION_STATUSES:
        raise JobRegistryError(
            "حالة التوليد غير صالحة: %s (المسموح: %s)"
            % (status, "/".join(GENERATION_STATUSES)))
    if kind is not None:
        kind = normalize_generation_kind(kind)
    ensure_flow_db(runs_dir)
    conn = _flow_db_connect(runs_dir)
    try:
        query = "SELECT * FROM generations"
        clauses = []
        params = []
        if status is not None:
            clauses.append("status = ?")
            params.append(status)
        if kind is not None:
            clauses.append("kind = ?")
            params.append(kind)
        if clauses:
            query += " WHERE " + " AND ".join(clauses)
        query += " ORDER BY created_at DESC, rowid DESC"
        if limit is not None:
            query += " LIMIT ?"
            params.append(int(limit))
        rows = conn.execute(query, params).fetchall()
        return [_generation_row_to_dict(r) for r in rows]
    finally:
        conn.close()


def record_media(runs_dir, media_id, job_id, file_path, kind=None):
    """سجّل مخرجًا (وسائط) قابلًا لإعادة الاستخدام.

    media_id: معرّف الوسائط (أو مسار الإطار الأول)؛ job_id:
    المهمة التي أنتجته؛ file_path: مسار الملف المحفوظ
    بالحجم الكامل. يرجع السجل.
    """
    if not (media_id or "").strip():
        raise JobRegistryError("معرّف الوسائط مطلوب")
    ensure_flow_db(runs_dir)
    with _REGISTRY_THREAD_LOCK:
        conn = _flow_db_connect(runs_dir)
        try:
            conn.execute(
                "INSERT OR REPLACE INTO media "
                "(media_id, job_id, file_path, kind, created_at) "
                "VALUES (?, ?, ?, ?, ?)",
                (media_id, job_id, file_path, kind, _now_iso()))
            conn.commit()
            row = conn.execute(
                "SELECT * FROM media WHERE media_id = ?",
                (media_id,)).fetchone()
            return dict(row) if row is not None else None
        finally:
            conn.close()


def get_media(runs_dir, media_id):
    """اجلب وسيطًا بالمعرّف؛ None إن غاب."""
    ensure_flow_db(runs_dir)
    conn = _flow_db_connect(runs_dir)
    try:
        row = conn.execute(
            "SELECT * FROM media WHERE media_id = ?",
            (media_id,)).fetchone()
        return dict(row) if row is not None else None
    finally:
        conn.close()


def record_account(runs_dir, account_id, label=None,
                   balance_units=None):
    """سجّل/حدّث حسابًا واحدًا في جدول accounts.

    حساب واحد فقط للاستوديو — بلا تجميع حسابات (مرفوض في
    §7 من تقريري المسح). يرجع السجل.
    """
    if not (account_id or "").strip():
        raise JobRegistryError("معرّف الحساب مطلوب")
    ensure_flow_db(runs_dir)
    with _REGISTRY_THREAD_LOCK:
        conn = _flow_db_connect(runs_dir)
        try:
            conn.execute(
                "INSERT INTO accounts "
                "(account_id, label, balance_units, updated_at) "
                "VALUES (?, ?, ?, ?) "
                "ON CONFLICT(account_id) DO UPDATE SET "
                "label = excluded.label, "
                "balance_units = excluded.balance_units, "
                "updated_at = excluded.updated_at",
                (account_id, label, balance_units, _now_iso()))
            conn.commit()
            row = conn.execute(
                "SELECT * FROM accounts WHERE account_id = ?",
                (account_id,)).fetchone()
            return dict(row) if row is not None else None
        finally:
            conn.close()


def start_job(kind, payload, runs_dir=None, job_id=None):
    """ابدأ طلب توليد: سجّله بحالة queued وارجع معرّفه فورًا.

    kind: "image" أو "video" (أو اسم بديل: text_to_video /
    frames_to_video / generate_frame). payload: قاموس فيه
    prompt (إلزامي غير فارغ) وaspect وduration_seconds و
    quality وcount وstart_frame وmax_budget_credits وmodel
    وfile_path. runs_dir: مجلد runs (الافتراضي جذر
    الاستوديو/runs). job_id: معرّف صريح اختياري (للاستئناف
    الآمن — إعادة التشغيل بنفس المعرّف لا تعيد الصرف).
    يرفع JobRegistryError عند نوع/برومبت غير صالح.
    """
    runs_dir = runs_dir or _default_runs_dir()
    kind = normalize_generation_kind(kind)
    if not isinstance(payload, dict):
        raise JobRegistryError("حمولة الطلب يجب أن تكون قاموسًا")
    prompt = payload.get("prompt")
    if not isinstance(prompt, str) or not prompt.strip():
        raise JobRegistryError("برومبت التوليد مطلوب (غير فارغ)")
    duration = payload.get("duration_seconds")
    if kind == "video":
        if duration is None:
            duration = 8
        try:
            duration = float(duration)
        except (TypeError, ValueError):
            raise JobRegistryError("مدة الكليب غير صالحة: %s"
                                   % (duration,))
        if duration not in (4, 6, 8, 10):
            raise JobRegistryError(
                "مدة الكليب غير مدعومة: %s (المدعوم: 4/6/8/10 "
                "ثوانٍ)" % (duration,))
    elif duration is not None:
        raise JobRegistryError("الصور بلا مدة (duration_seconds "
                               "للـفيديو فقط)")
    job_id = job_id or _new_job_id()
    existing = get_generation(runs_dir, job_id)
    if existing is not None:
        # استئناف آمن: معرّف موجود لمهمة مكتملة يُعاد كما هو
        # بلا تسجيل مكرر وبلا صرف جديد.
        if existing.get("status") in GENERATION_TERMINAL_STATUSES:
            return job_id
        raise JobRegistryError("معرّف مهمة مكرر قيد التنفيذ: %s"
                               % job_id)
    record_generation(
        runs_dir, job_id, prompt=prompt.strip(), kind=kind,
        aspect=payload.get("aspect", "9:16"),
        duration_seconds=duration,
        status="queued",
        file_path=payload.get("file_path"),
        model=payload.get("model"),
        quality=payload.get("quality", "720p"),
        count=payload.get("count", 1),
        start_frame=payload.get("start_frame"),
        max_budget_credits=payload.get("max_budget_credits"),
        payload=dict(payload))
    return job_id


def _apply_reader_result(runs_dir, job_id, result):
    """طبّق نتيجة قارئ حالة على السجل؛ ارجع السجل أو None."""
    if not isinstance(result, dict):
        return None
    fields = {}
    if result.get("status") in GENERATION_STATUSES:
        fields["status"] = result["status"]
    for key in ("file_path", "error", "elapsed_seconds",
                "credits_spent", "credits_used", "credits_cost",
                "credits_before", "credits_after"):
        if result.get(key) is not None:
            fields[key] = result[key]
    if "credits_certain" in result:
        fields["credits_certain"] = bool(result["credits_certain"])
    if not fields:
        return get_generation(runs_dir, job_id)
    return update_generation(runs_dir, job_id, **fields)


def check_job(job_id, wait_seconds=45, runs_dir=None,
              status_reader=None, sleep_fn=None, poll_interval=1.0):
    """افحص مهمة توليد: انتظر حتى 45 ثانية ثم ارجع حالتها.

    job_id: المعرّف من start_job. wait_seconds: أقصى انتظار
    لهذا الاستدعاء (0–45؛ يُعاد الاستدعاء حتى الاكتمال —
    المهلة القصوى 10 دقائق للفيديو و4 دقائق للصور من بدء
    المهمة). status_reader: دالة اختيارية
    `reader(job_id) -> dict | None` يزوّدها عامل آخر (القارئ
    الحي) — تُستدعى كل جولة استطلاع؛ وإن فُقدت النتيجة
    (None) يُعاد تحميل الحالة محاولتين قبل إعلان الفشل.
    sleep_fn / poll_interval: للحقن في الاختبار.
    يرجع قاموسًا فيه job_id وkind وstatus (إحدى الحالات
    الخمس) وelapsed_seconds وcredits_spent وcredits_certain
    وfile_path وerror وtimed_out وreload_attempts. مهمة
    غائبة بلا قارئ ← status=failed مع خطأ صريح.
    """
    runs_dir = runs_dir or _default_runs_dir()
    if wait_seconds is None:
        wait_seconds = POLL_WAIT_SECONDS
    try:
        wait_seconds = float(wait_seconds)
    except (TypeError, ValueError):
        raise JobRegistryError("مهلة الانتظار غير صالحة: %s"
                               % (wait_seconds,))
    if wait_seconds < 0 or wait_seconds > POLL_WAIT_SECONDS:
        raise JobRegistryError(
            "مهلة الانتظار يجب أن تكون بين 0 و%d ثانية (أُعطيت %s)"
            % (POLL_WAIT_SECONDS, wait_seconds))
    sleep = sleep_fn or time.sleep
    interval = max(float(poll_interval or 1.0), 0.05)
    deadline = time.monotonic() + wait_seconds
    reloads = 0
    while True:
        record = get_generation(runs_dir, job_id)
        if record is None:
            if status_reader is not None and reloads < RELOAD_ATTEMPTS:
                reloads += 1
                result = status_reader(job_id)
                if isinstance(result, dict) and result.get("job_id"):
                    record_generation(
                        runs_dir, result.get("job_id", job_id),
                        prompt=result.get("prompt"),
                        kind=result.get("kind", "video"),
                        status=result.get("status", "queued"))
                    record = get_generation(runs_dir, job_id)
                if record is None:
                    if time.monotonic() >= deadline:
                        break
                    sleep(min(interval, max(0.0, deadline
                                            - time.monotonic())))
                    continue
            return {"job_id": job_id, "kind": None,
                    "status": "failed",
                    "elapsed_seconds": None,
                    "credits_spent": None,
                    "credits_certain": False,
                    "file_path": None,
                    "error": "المهمة غير موجودة: %s" % job_id,
                    "timed_out": False,
                    "reload_attempts": reloads}
        # المهلة القصوى حسب النوع (من بدء المهمة).
        elapsed = _elapsed_since(record.get("created_at"))
        max_wait = GENERATION_MAX_WAIT_SECONDS.get(
            record.get("kind") or "video", 600)
        if (record.get("status") not in GENERATION_TERMINAL_STATUSES
                and elapsed is not None and elapsed > max_wait):
            record = update_generation(
                runs_dir, job_id, status="failed",
                error="انتهت المهلة القصوى للانتظار (%d ثانية) "
                      "للمهمة %s" % (max_wait, record.get("kind")))
        if record.get("status") in GENERATION_TERMINAL_STATUSES:
            return _check_job_dict(record, timed_out=False,
                                   reloads=reloads)
        # ما زالت قيد التنفيذ: اسأل القارئ الحي إن وُجد.
        if status_reader is not None:
            result = status_reader(job_id)
            if result is None:
                reloads += 1
                if reloads >= RELOAD_ATTEMPTS:
                    record = update_generation(
                        runs_dir, job_id, status="failed",
                        error="فُقدت نتيجة المهمة بعد %d محاولتي "
                              "إعادة تحميل" % RELOAD_ATTEMPTS,
                        reload_attempts=reloads)
                    return _check_job_dict(record, timed_out=False,
                                           reloads=reloads)
            else:
                reloads = 0
                updated = _apply_reader_result(runs_dir, job_id,
                                               result)
                if updated is not None:
                    record = updated
                    if record.get("status") in \
                            GENERATION_TERMINAL_STATUSES:
                        return _check_job_dict(record, timed_out=False,
                                               reloads=reloads)
        if time.monotonic() >= deadline:
            return _check_job_dict(record, timed_out=True,
                                   reloads=reloads)
        sleep(min(interval, max(0.0, deadline - time.monotonic())))


def _check_job_dict(record, timed_out, reloads):
    """قاموس نتيجة check_job من سجل مخزن."""
    return {"job_id": record.get("job_id"),
            "kind": record.get("kind"),
            "status": record.get("status"),
            "elapsed_seconds": record.get("elapsed_seconds"),
            "credits_spent": record.get("credits_spent"),
            "credits_certain": bool(record.get("credits_certain")),
            "credits_before": record.get("credits_before"),
            "credits_after": record.get("credits_after"),
            "credits_used": record.get("credits_used"),
            "credits_cost": record.get("credits_cost"),
            "file_path": record.get("file_path"),
            "error": record.get("error"),
            "timed_out": bool(timed_out),
            "reload_attempts": reloads}


def show_latest(kind=None, runs_dir=None, extra_dirs=None):
    """أحدث مخرج محفوظ — أو None إن لم يوجد أي مخرج فعلًا.

    kind: "image" أو "video" أو None (أي نوع). توحيد الحالة
    (بند UX 4): كان يقرأ جدول generations وحده فقال «لا
    مخرجات بعد» رغم مئات الفيديوهات. السلسلة الآن:
    1) أحدث generation ناجحة ملفها موجود فعلًا على القرص؛
    2) أحدث مخرج مهمة في jobs.jsonl/سجل التشغيلات موجود؛
    3) أحدث ملف وسائط على القرص (runs + مجلد videos الشقيق
       + extra_dirs) عبر lib.state_unify.latest_output_file.
    يرجع قاموسًا فيه file_path/kind/status/source.
    """
    runs_dir = runs_dir or _default_runs_dir()
    if kind is not None:
        kind = normalize_generation_kind(kind)
    for record in list_generations(runs_dir, status="succeeded",
                                   kind=kind, limit=20):
        file_path = record.get("file_path")
        if file_path and os.path.isfile(
                os.path.expanduser(str(file_path))):
            record = dict(record)
            record.setdefault("source", "flow.db")
            return record
    # مخرجات المهام (مسجلة + مولَّفة من logs) الأحدث أولًا.
    from lib import state_unify
    exts = state_unify.MEDIA_EXTS.get(kind) if kind else (
        state_unify.VIDEO_EXTS + state_unify.IMAGE_EXTS)
    for job in list_jobs(runs_dir, limit=50):
        for output in job.get("outputs") or []:
            path = os.path.expanduser(str(output))
            if path.lower().endswith(exts) \
                    and os.path.isfile(path):
                one_kind = kind or (
                    "video" if path.lower().endswith(
                        state_unify.VIDEO_EXTS) else "image")
                return {"job_id": job.get("job_id"),
                        "kind": one_kind,
                        "status": "succeeded",
                        "file_path": path,
                        "source": job.get("source") or "jobs",
                        "created_at": job.get("started_at"),
                        "synthesized": bool(
                            job.get("synthesized"))}
    return state_unify.latest_output_file(
        runs_dir, kind=kind, extra_dirs=extra_dirs)
