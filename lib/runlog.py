#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""سجل التشغيلات — `studio.py logs` (قراءة فقط من runs/).

يجمع ثلاثة أنواع: مجلدات الإنتاج `<slug>-<ts>/run-log.json`
(حالته من خطواته: أي خطوة فاشلة تعني فشل التشغيل كله، مع أول
خطأ) وملفات `analyze-*.json` (تحليل أداء آخر فيديو) وملفات
`daily-*.json` (نتيجة تنفيذ اليومي المحفوظة من lib/daily —
كانت تُكتب ولا يقرأها أحد فلا تظهر في logs ولا الموجز؛
مستهلكها هنا يعرض حالتها وإنذار مخزون تسجيل عمر
`steps.omar_stock` حين يستحق التنبيه). ملف JSON تالف يُتخطى
ولا يُسقط القائمة كلها. الترتيب الأحدث أولًا، واليوم افتراضيًا.
"""
import datetime
import glob
import json
import os
from zoneinfo import ZoneInfo

CAIRO = ZoneInfo("Africa/Cairo")

_OK_STATUSES = ("ok", "passed", "done", "success")

# حدود القراءة (جولة v0.1.63 — بند 30): 200 رسالة للقراءة،
# 100 نتيجة للبحث؛ وتقطيع المخرجات الطويلة عند 1000 حرف.
READ_LIMIT = 200
SEARCH_LIMIT = 100
CLIP_LIMIT = 1000
RETENTION_DAYS = 180

# حالات سجلات التشغيل run-*.json (جولة v0.1.41 — بند 6):
# crashed هي حالة التشغيل المنقطع (ريستارت VM) القابل للاستئناف.
_RECORD_STATUSES = {"running": "جارٍ", "crashed": "تعطّل",
                    "done": "ناجح", "failed": "فشل",
                    "pending": "معلّق", "queued": "في الطابور",
                    "cancelled": "ملغى", "skipped": "متخطى"}


def _clip_word(text, limit):
    """قصّ عند كلمة كاملة مع «…» — لا كسر كلمة ولا قصّ صامت.

    كان القصّ الساذج ``text[:160]`` يقطع داخل الكلمة بلا علامة
    حذف (موجز 2026-12-26: «...كما سيُنطق (ا»). نص عند الحد أو
    أقصر يرجع كما هو؛ ونص بلا مسافة داخل الحد (رمز واحد طويل)
    يُقصّ عند الحد مع «…» وحدها.
    """
    text = str(text)
    if len(text) <= limit:
        return text
    cut = text[:limit]
    if not text[limit].isspace() and not cut[-1].isspace() \
            and " " in cut:
        cut = cut.rsplit(" ", 1)[0]
    return cut.rstrip() + "…"


def _unknown_status(raw):
    """حالة مجهولة للعرض: عربية مع الخام تشخيصًا — لا خام وحده."""
    return "غير معروفة (%s)" % raw if raw else "؟"


def _parse_run_record(path):
    """سجل تشغيل run-*.json: حالته + آخر نقطة تفتيش إن تعطّل."""
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    if not isinstance(d, dict):
        return None
    status = _RECORD_STATUSES.get(
        d.get("status"), _unknown_status(d.get("status")))
    settings = d.get("settings") or {}
    title = (settings.get("story") or d.get("command")
             or d.get("run_id") or "؟")
    detail = ""
    checkpoint = d.get("checkpoint") or {}
    if d.get("status") == "crashed" and checkpoint.get("step"):
        detail = ("آخر نقطة: %s — استأنف بـ run --resume %s"
                  % (checkpoint["step"], d.get("run_id") or "؟"))
    elif d.get("error"):
        detail = _clip_word(d.get("error"), 120)
    started = d.get("started_at") or ""
    outputs = d.get("outputs") or []
    if isinstance(outputs, str):
        outputs = [outputs]
    return {"date": (started[:16].replace("T", " ") if started else "؟"),
            "date_key": started[:10] if started else "",
            "kind": "تشغيل",
            "title": title,
            "status": status, "detail": detail,
            "run_id": d.get("run_id") or "",
            "started_at": started,
            "raw_status": d.get("status") or "",
            "outputs": [str(o) for o in outputs if o],
            "pid": d.get("pid"), "boot_id": d.get("boot_id")}


def _status_from_steps(steps):
    if not isinstance(steps, dict) or not steps:
        return None
    for s in steps.values():
        if isinstance(s, dict) and s.get("status") not in _OK_STATUSES:
            return "فشل"
    return "ناجح"


def _first_error(steps):
    for name, s in (steps or {}).items():
        if isinstance(s, dict) and s.get("status") not in _OK_STATUSES:
            err = (s.get("error") or "").strip().splitlines()
            return name, (_clip_word(err[0], 120) if err else "")
    return None, None


def _parse_run_log(path):
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    if not isinstance(d, dict):
        return None
    started = d.get("started") or ""
    status = d.get("status")
    if isinstance(status, str):
        status = {"ok": "ناجح", "done": "ناجح",
                  "passed": "ناجح", "success": "ناجح",
                  "failed": "فشل", "error": "فشل",
                  "running": "جارٍ",
                  "pending": "معلّق", "queued": "في الطابور",
                  "cancelled": "ملغى", "skipped": "متخطى",
                  "crashed": "تعطّل"}.get(
                      status.lower(), _unknown_status(status))
    else:
        status = None
    if status is None:
        status = _status_from_steps(d.get("steps")) or "؟"
    step, err = _first_error(d.get("steps"))
    detail = ""
    if status == "فشل":
        if step:
            detail = "خطوة %s: %s" % (step, err)
        elif d.get("error"):
            detail = _clip_word(d.get("error"), 120)
    elif d.get("cost_usd") is not None:
        detail = "تكلفة $%s" % d.get("cost_usd")
    run_dir = os.path.dirname(path)
    outputs = sorted(
        os.path.join(run_dir, name) for name in
        (os.listdir(run_dir) if os.path.isdir(run_dir) else [])
        if name.lower().endswith((".mp4", ".mov", ".mkv",
                                  ".webm")))
    return {"date": (started[:16].replace("T", " ") if started else "؟"),
            "date_key": started[:10] if started else "",
            "kind": "إنتاج",
            "title": d.get("story") or d.get("run") or "؟",
            "status": status, "detail": detail,
            "run_id": d.get("run") or "",
            "started_at": started, "outputs": outputs}


def _parse_analyze(path):
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    if not isinstance(d, dict):
        return None
    date = d.get("date") or ""
    fb = d.get("facebook") or {}
    yt = d.get("youtube") or {}
    parts = []
    if isinstance(fb, dict) and fb.get("views") is not None:
        parts.append("فيسبوك %s مشاهدة" % fb["views"])
    if isinstance(yt, dict) and yt.get("views") is not None:
        parts.append("يوتيوب %s مشاهدة" % yt["views"])
    caption = _clip_word(fb.get("caption") or "", 40) if isinstance(fb, dict) else ""
    return {"date": date[:16] if date else "؟",
            "date_key": date[:10] if date else "",
            "kind": "تحليل",
            "title": caption or "آخر فيديو",
            "status": "ناجح" if (fb or yt) else "؟",
            "detail": " / ".join(parts)}


def _parse_daily_result(path):
    """نتيجة daily محفوظة `daily-*.json`: حالة + إنذار مخزون عمر.

    الحالة من `exit_code` المحفوظ (أو `error` في سجل الاستثناء
    الذي لا خطوات فيه) لا من خطوات الخطة — خطط steps قاموسات
    بلا status فاشتقاق الحالة منها يسمّي كل يوم فشلًا.
    `steps.omar_stock` مستهلَك بالاسم هنا: تفصيله يظهر حين
    مستواه warn/critical/unknown (ok/notice لا ضجيج)، وحقله
    المنظم يبقى في المدخل لمستهلك لاحق كالموجز اليومي."""
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    if not isinstance(d, dict):
        return None
    date = d.get("date") or ""
    story = d.get("story") if isinstance(d.get("story"), dict) else {}
    title = story.get("title") or (
        "قصة %s" % story["number"] if story.get("number") is not None
        else "يومي")
    if d.get("error"):
        status = "فشل"
    elif d.get("exit_code") == 0:
        status = "ناجح"
    elif isinstance(d.get("exit_code"), int) \
            and not isinstance(d.get("exit_code"), bool):
        status = "فشل"
    else:
        status = "؟"
    steps = d.get("steps") or {}
    if not isinstance(steps, dict):
        steps = {}
    omar_stock = steps.get("omar_stock")
    if not isinstance(omar_stock, dict):
        omar_stock = {}
    parts = []
    if d.get("slot"):
        parts.append("موعد %s" % d["slot"])
    if d.get("error"):
        parts.append(_clip_word(d["error"], 120))
    if omar_stock.get("level") in ("warn", "critical", "unknown") \
            and omar_stock.get("detail_ar"):
        parts.append(_clip_word(omar_stock["detail_ar"], 160))
    return {"date": date[:16], "date_key": date[:10],
            "kind": "يومي", "title": title, "status": status,
            "detail": " — ".join(parts), "run_id": "",
            "started_at": date, "outputs": [],
            "omar_stock": omar_stock}


def clip_text(text, limit=CLIP_LIMIT):
    """قصّ نصًا عند الحد؛ ارجع (النص، هل قُصّ؟)."""
    text = str(text)
    if len(text) <= limit:
        return text, False
    return text[:limit], True


def _mark_stale(entries, now=None):
    """علّم «جارٍ» العالقة في مداخل logs (بند UX 4).

    مهلة واحدة مصدرها lib.state_unify.STALE_RUNNING_SECONDS؛
    التعليم في العرض فقط (status يبقى «جارٍ» وstale=True
    والتفصيل يشرح) — لا كتابة فوق أي سجل عند القراءة.
    """
    from lib import state_unify
    for entry in entries:
        started = entry.get("started_at") or entry.get("date")
        if state_unify.is_stale_running(
                entry.get("status"), started, now=now):
            entry["stale"] = True
            note = state_unify.stale_note(started, now=now)
            entry["detail"] = (note if not entry.get("detail")
                               else "%s — %s"
                               % (entry["detail"], note))
        else:
            entry.setdefault("stale", False)
    return entries


_JOB_STATUS_AR = {"running": "جارٍ", "done": "ناجح",
                  "failed": "فشل", "skipped": "متخطى",
                  "reused": "ناجح", "cancelled": "ملغى",
                  "pending": "معلّق", "queued": "في الطابور"}


def _job_entries(runs_dir, existing, now=None):
    """مداخل logs من jobs.jsonl غير الممثلة أصلًا في existing.

    توحيد مصادر الحالة (بند UX 4): مهمة سُجّلت في jobs.jsonl
    بلا run-log/run-record (batch/schedule) يجب أن تظهر في
    logs كما تظهر تشغيلات logs في jobs. إزالة التكرار:
    job_id يطابق run_id، أو مخرج يحمل run_id، أو نفس الدقيقة
    ونفس العنوان/القصة.
    """
    from lib import job_registry
    try:
        jobs = job_registry.list_jobs(
            runs_dir, include_synthesized=False, now=now)
    except Exception:
        return []
    run_ids = {e.get("run_id") for e in existing if e.get("run_id")}
    minute_title = {(e.get("date") or "")[:16] + "|" +
                    str(e.get("title") or "") for e in existing}
    entries = []
    for job in jobs:
        outputs = [str(o) for o in (job.get("outputs") or []) if o]
        if job.get("job_id") in run_ids:
            continue
        if any(rid and rid in out for rid in run_ids
               for out in outputs):
            continue
        started = str(job.get("started_at") or "")
        title = job.get("title") or job.get("story") or "؟"
        if started[:16].replace("T", " ") + "|" + str(title) \
                in minute_title:
            continue
        detail = ""
        if job.get("stale"):
            detail = job.get("stale_note") or "عالقة"
        elif job.get("error"):
            detail = _clip_word(job["error"], 120)
        elif outputs:
            detail = outputs[0]
        entries.append({
            "date": started[:16].replace("T", " ") if started
                    else "؟",
            "date_key": started[:10] if started else "",
            "kind": "مهمة",
            "title": title,
            "status": _JOB_STATUS_AR.get(
                job.get("status"),
                _unknown_status(job.get("status"))),
            "detail": detail,
            "run_id": job.get("job_id") or "",
            "started_at": started,
            "outputs": outputs,
            "stale": bool(job.get("stale")),
            "source": "jobs",
        })
    return entries


def _dedupe_entries(entries):
    """تشغيل واحد = مدخل واحد (بند UX 4).

    نفس التشغيل يكتب run-record وrun-log بنفس run_id (وبوقتين
    بصيغتين: سجل بتوقيت القاهرة وrun-log بلا منطقة) فكان
    يظهر مرتين في logs وjobs. يُبقى سجل التشغيل (فيه
    المخرجات والحالة الختامية) وتُدمج مخرجات الآخر فيه.
    """
    rank = {"تشغيل": 0, "إنتاج": 1, "مهمة": 2, "تحليل": 3}
    by_id = {}
    kept = []
    for entry in entries:
        run_id = entry.get("run_id") or ""
        if not run_id or run_id not in by_id:
            if run_id:
                by_id[run_id] = entry
            kept.append(entry)
            continue
        first = by_id[run_id]
        winner, loser = (entry, first) if rank.get(
            entry.get("kind"), 9) < rank.get(
            first.get("kind"), 9) else (first, entry)
        for output in loser.get("outputs") or []:
            if output not in (winner.get("outputs") or []):
                winner.setdefault("outputs", []).append(output)
        if winner is entry:
            kept[kept.index(first)] = entry
            by_id[run_id] = entry
    return kept


def collect_runs(runs_dir, today_only=False, limit=20, today=None,
                 include_jobs=True, now=None):
    """اجمع التشغيلات (الأحدث أولًا). today_only يقصرها على اليوم.

    الحد يُقصّ عند 200 (بند 30) — فلا تُقرأ قائمة بلا سقف.
    «اليوم» بتوقيت القاهرة لا توقيت الجهاز (الـVM على UTC،
    فبين منتصف الليل و02:00 قاهرة كان logs يعرض أمس على أنه
    اليوم). include_jobs يدمج مهام jobs.jsonl غير الممثلة
    (توحيد الحالة — بند UX 4)؛ و«جارٍ» العالقة تُعلَّم.
    """
    if limit is not None and limit > READ_LIMIT:
        limit = READ_LIMIT
    entries = []
    for path in glob.glob(os.path.join(runs_dir, "*", "run-log.json")):
        try:
            e = _parse_run_log(path)
        except (ValueError, OSError):
            continue
        if e:
            entries.append(e)
    for path in glob.glob(os.path.join(runs_dir, "run-*.json")):
        try:
            e = _parse_run_record(path)
        except (ValueError, OSError):
            continue
        if e:
            entries.append(e)
    for path in glob.glob(os.path.join(runs_dir, "analyze-*.json")):
        try:
            e = _parse_analyze(path)
        except (ValueError, OSError):
            continue
        if e:
            entries.append(e)
    for path in glob.glob(os.path.join(runs_dir, "daily-*.json")):
        try:
            e = _parse_daily_result(path)
        except (ValueError, OSError):
            continue
        if e:
            entries.append(e)
    if include_jobs:
        entries.extend(_job_entries(runs_dir, entries, now=now))
    entries = _dedupe_entries(entries)
    _mark_stale(entries, now=now)
    entries.sort(key=lambda e: e["date"], reverse=True)
    if today_only:
        day = (today or datetime.datetime.now(tz=CAIRO).date()
               ).isoformat()
        entries = [e for e in entries if e["date_key"] == day]
    return entries[:limit] if limit else entries


def search_runs(runs_dir, query, limit=SEARCH_LIMIT):
    """ابحث في التشغيلات: أول `limit` مطابقة (افتراضي 100).

    المطابقة جزئية بلا حساسية لحالة الأحرف على العنوان
    والتفاصيل والحالة والنوع. التفاصيل الطويلة تُقصّ عند
    1000 حرف مع مفتاح "clipped": true.
    """
    if limit is None:
        limit = SEARCH_LIMIT
    if not isinstance(limit, int) or isinstance(limit, bool) \
            or limit < 1:
        raise ValueError("حد البحث غير صالح: %r" % (limit,))
    limit = min(limit, SEARCH_LIMIT)
    needle = str(query or "").casefold()
    if not needle:
        raise ValueError("عبارة البحث فارغة")
    matches = []
    for entry in collect_runs(runs_dir, limit=READ_LIMIT):
        haystack = " ".join([
            str(entry.get("title") or ""),
            str(entry.get("detail") or ""),
            str(entry.get("status") or ""),
            str(entry.get("kind") or ""),
        ]).casefold()
        if needle in haystack:
            detail, clipped = clip_text(str(entry.get("detail") or ""))
            found = dict(entry)
            found["detail"] = detail
            found["clipped"] = clipped
            matches.append(found)
            if len(matches) >= limit:
                break
    return matches


def prune_old_logs(runs_dir, days=RETENTION_DAYS, now=None):
    """احذف سجلات القرار/الموافقة الأقدم من `days` يومًا (180).

    تفويض إلى lib.run_log.prune_decision_logs (التنفيذ الواحد
    — يغطي runs/decider-log/*.ndjson وruns/approval-
    decisions.jsonl). يرجع قاموسه نفسه.
    """
    from lib.run_log import prune_decision_logs
    return prune_decision_logs(runs_dir, days=days, now=now)


def format_runs(entries):
    """نص عربي لقائمة التشغيلات."""
    if not entries:
        return ("لا تشغيلات مسجلة في runs/ لهذا اليوم — "
                "جرّب `studio.py logs --all` لعرض كل الأيام")
    lines = []
    for e in entries:
        line = "%s — %s «%s» — %s" % (e["date"], e["kind"],
                                      e["title"], e["status"])
        if e.get("stale"):
            line += " ⚠ عالقة"
        if e["detail"]:
            line += " (%s)" % e["detail"]
        lines.append(line)
    return "\n".join(lines)
