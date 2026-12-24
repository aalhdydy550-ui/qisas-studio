#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""متعقّب القرارات المعلّقة — جولة Ibrahim (v0.1.67)، المرحلة 7.

قائمة واحدة للقرارات التي يملكها المستخدم وحده (كلمة سر،
مفتاح، نموذج) في ملف JSON واحد
(`runs/pending-decisions.json`) + أوامر إضافة/سرد/حلّ +
تذكير واحد مؤقت لكل بند عبر ``notify.notify_once`` عند
حلول موعده. **المتعقّب يبدأ فارغًا** — لا بيانات مخترعة؛
والبنود المعلّقة المعروفة يبذرها الوكيل الرئيسي بالأمر
بعد الجولة، لا هذه الوحدة.

التنبيهات عبر قناة السجل فقط (``notify``)؛ ولا إرسال
خارجي في هذه الوحدة إطلاقًا. الأمر (`ops pending`)
يُربط في T9 — هذه الوحدة دوال فقط، بلا ربط CLI.

مخطط ملف المتعقّب:
  {
    "schema_version": 1,
    "items": [
      {"id": "dec-001", "title": str, "detail": str|null,
       "due": "YYYY-MM-DD"|ISO|null, "created_at": ISO,
       "status": "pending"|"resolved",
       "resolved_at": ISO|null},
    ],
  }
"""
import contextlib
import fcntl
import json
import os
import tempfile
import threading
from datetime import datetime
from zoneinfo import ZoneInfo

from lib import notify as notify_lib

__all__ = [
    "PendingTrackerError",
    "TRACKER_FILENAME",
    "SCHEMA_VERSION",
    "default_runs_dir",
    "tracker_path",
    "load_tracker",
    "list_decisions",
    "list_pending",
    "add_decision",
    "resolve_decision",
    "remind_due",
    "format_decision",
    "format_list",
]

CAIRO = ZoneInfo("Africa/Cairo")

TRACKER_FILENAME = "pending-decisions.json"
SCHEMA_VERSION = 1

# قفل خيوط داخل العملية (يكمل قفل الملف بين العمليات).
_TRACKER_THREAD_LOCK = threading.Lock()


class PendingTrackerError(Exception):
    """خطأ في متعقّب القرارات (رسالته عربية)."""


def default_runs_dir():
    """مجلد runs الافتراضي: runs/ بجانب مجلد lib هذا."""
    return os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "runs")


def tracker_path(runs_dir=None):
    """مسار ملف المتعقّب (runs/pending-decisions.json)."""
    base = os.path.abspath(os.path.expanduser(
        runs_dir or default_runs_dir()))
    return os.path.join(base, TRACKER_FILENAME)


def now_cairo_iso(now=None):
    """الآن بتوقيت القاهرة بصيغة ISO."""
    if now is None:
        return datetime.now(tz=CAIRO).isoformat(timespec="seconds")
    if isinstance(now, datetime):
        moment = now
        if moment.tzinfo is None:
            moment = moment.replace(tzinfo=CAIRO)
        return moment.astimezone(CAIRO).isoformat(timespec="seconds")
    return str(now)


def _coerce_now(now):
    """وحّد now (datetime/نص ISO/بلا قيمة) إلى datetime القاهرة."""
    if now is None:
        return datetime.now(tz=CAIRO)
    if isinstance(now, datetime):
        moment = now
        if moment.tzinfo is None:
            moment = moment.replace(tzinfo=CAIRO)
        return moment.astimezone(CAIRO)
    if isinstance(now, str) and now.strip():
        try:
            moment = datetime.fromisoformat(now.strip())
        except ValueError:
            raise PendingTrackerError(
                "وقت غير صالح: %s" % now)
        if moment.tzinfo is None:
            moment = moment.replace(tzinfo=CAIRO)
        return moment.astimezone(CAIRO)
    raise PendingTrackerError("وقت غير صالح: %r" % (now,))


def _parse_due(value):
    """نص موعد (تاريخ أو ISO) ← datetime القاهرة، أو None."""
    if value is None:
        return None
    if isinstance(value, datetime):
        moment = value
    elif isinstance(value, str) and value.strip():
        text = value.strip()
        try:
            moment = datetime.fromisoformat(text)
        except ValueError:
            return None
    else:
        return None
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=CAIRO)
    return moment.astimezone(CAIRO)


def _empty_tracker():
    return {"schema_version": SCHEMA_VERSION, "items": []}


def _read_locked(path):
    """اقرأ ملف المتعقّب (يُستدعى والقفل ممسوك).

    ملف غائب أو JSON تالف ← متعقّب فارغ (لا يُسقط
    العملية الحالية)؛ والمتعقّب يبدأ فارغًا أصلًا.
    """
    if not os.path.isfile(path):
        return _empty_tracker()
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return _empty_tracker()
    if not isinstance(data, dict) \
            or not isinstance(data.get("items"), list):
        return _empty_tracker()
    items = [dict(item) for item in data["items"]
             if isinstance(item, dict) and item.get("id")]
    return {"schema_version": SCHEMA_VERSION, "items": items}


def _write_locked(path, tracker):
    """اكتب المتعقّب ذريًا بصلاحية 0600 (والقفل ممسوك)."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path),
                               prefix=".pending-",
                               suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(tracker, fh, ensure_ascii=False, indent=2, allow_nan=False)
            fh.write("\n")
        # mkstemp ينشئ الملف 0600 من لحظته؛ قفل لاحق صامت
        # الفشل كان زائدًا ومضللًا (راتشت 2026-12-24).
        os.replace(tmp, path)
    except BaseException:
        # تنظيف أفضل-جهد: فشل الحذف لا يحجب الخطأ الأصلي.
        with contextlib.suppress(OSError):
            os.unlink(tmp)
        raise


def _locked(runs_dir):
    """سياق قفل ملف حصري يغطي القراءة والتعديل والكتابة."""
    path = tracker_path(runs_dir)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    lock_path = path + ".lock"
    lock_f = open(lock_path, "a+", encoding="utf-8")
    fcntl.flock(lock_f, fcntl.LOCK_EX)
    return path, lock_f


def load_tracker(runs_dir=None):
    """اقرأ ملف المتعقّب كاملًا؛ غائب أو تالف ← فارغ."""
    with _TRACKER_THREAD_LOCK:
        path, lock_f = _locked(runs_dir)
        try:
            return _read_locked(path)
        finally:
            fcntl.flock(lock_f, fcntl.LOCK_UN)
            lock_f.close()


def list_decisions(runs_dir=None, status=None):
    """اسرد البنود (كلها، أو بحالة pending/resolved فقط).

    status خارج الحالتين يرفع خطأ عربيًا بدل سرد مشوّه.
    """
    if status is not None and status not in ("pending", "resolved"):
        raise PendingTrackerError(
            "حالة غير صالحة: %s (المسموح: معلّق pending أو محسوم resolved)"
            % status)
    tracker = load_tracker(runs_dir)
    items = [dict(item) for item in tracker["items"]]
    if status is not None:
        items = [item for item in items
                 if item.get("status") == status]
    return items


def list_pending(runs_dir=None):
    """اسرد البنود المعلّقة فقط (status=pending)."""
    return list_decisions(runs_dir, status="pending")


def _next_id(items):
    """معرّف تسلسلي جديد (dec-NNN) بعد أعلى رقم موجود."""
    highest = 0
    for item in items:
        raw = str(item.get("id") or "")
        if raw.startswith("dec-") and raw[4:].isdigit():
            highest = max(highest, int(raw[4:]))
    return "dec-%03d" % (highest + 1)


def add_decision(title, detail=None, due=None, runs_dir=None,
                 now=None):
    """أضف بندًا معلّقًا جديدًا؛ ارجع البند.

    title: نص غير فارغ (القرار المطلوب). detail: تفصيل
    اختياري. due: موعد التذكير (تاريخ YYYY-MM-DD أو نص
    ISO) أو None بلا موعد — فبلا موعد لا تذكير مؤقت.
    موعد غير قابل للتحليل يرفع خطأ عربيًا.
    """
    title = (title or "").strip() \
        if isinstance(title, str) else ""
    if not title:
        raise PendingTrackerError(
            "عنوان القرار مفقود — مرّر title غير فارغ")
    if due is not None:
        due_text = str(due).strip() if isinstance(due, str) \
            else due
        if _parse_due(due_text) is None:
            raise PendingTrackerError(
                "موعد غير صالح: %s (الصيغة YYYY-MM-DD أو ISO)"
                % (due,))
        due = due_text if isinstance(due_text, str) \
            else _parse_due(due_text).isoformat(timespec="seconds")
    detail = (detail or "").strip() \
        if isinstance(detail, str) else None
    with _TRACKER_THREAD_LOCK:
        path, lock_f = _locked(runs_dir)
        try:
            tracker = _read_locked(path)
            item = {"id": _next_id(tracker["items"]),
                    "title": title,
                    "detail": detail or None,
                    "due": due,
                    "created_at": now_cairo_iso(now),
                    "status": "pending",
                    "resolved_at": None}
            tracker["items"].append(item)
            _write_locked(path, tracker)
            return dict(item)
        finally:
            fcntl.flock(lock_f, fcntl.LOCK_UN)
            lock_f.close()


def resolve_decision(decision_id, runs_dir=None, now=None):
    """حلّ بندًا معلّقًا؛ ارجع البند بعد الحلّ.

    معرّف غائب يرفع خطأ عربيًا؛ وبند محلول أصلًا يرفع
    خطأ عربيًا بدل حلّ مكرر صامت.
    """
    decision_id = str(decision_id or "").strip()
    if not decision_id:
        raise PendingTrackerError(
            "معرّف القرار مفقود — مرّر id غير فارغ")
    with _TRACKER_THREAD_LOCK:
        path, lock_f = _locked(runs_dir)
        try:
            tracker = _read_locked(path)
            for item in tracker["items"]:
                if item.get("id") == decision_id:
                    if item.get("status") == "resolved":
                        raise PendingTrackerError(
                            "القرار %s محلول أصلًا (%s) — لا حلّ "
                            "مكرر" % (decision_id,
                                      item.get("resolved_at")
                                      or "بلا وقت"))
                    item["status"] = "resolved"
                    item["resolved_at"] = now_cairo_iso(now)
                    _write_locked(path, tracker)
                    return dict(item)
            raise PendingTrackerError(
                "قرار معلّق غير موجود: %s" % decision_id)
        finally:
            fcntl.flock(lock_f, fcntl.LOCK_UN)
            lock_f.close()


def remind_due(runs_dir=None, now=None, notify_fn=None):
    """ذكّر بالبنود المعلّقة التي حلّ موعدها — مرة واحدة.

    كل بند معلّق له موعد (due) حلّ (now ≥ due) يُذكَّر به
    عبر ``notify_once`` (مفتاح ``pending-decision:<id>``)
    — فالتشغيل الثاني على البند نفسه لا يعيد التذكير.
    بند بلا موعد أو موعده في المستقبل لا يُذكَّر.

    ترجع {"reminded": [معرّفات أُذكّر بها الآن],
    "due": [معرّفات حلّ موعدها]}. notify_fn: تجاوز قابل
    للحقن notify_fn(key, message, channel, runs_dir).
    """
    base = os.path.abspath(os.path.expanduser(
        runs_dir or default_runs_dir()))
    moment = _coerce_now(now)
    send = notify_fn or (lambda key, message, channel, runs_dir:
                         notify_lib.notify_once(
                             key, message, channel=channel,
                             runs_dir=runs_dir))
    reminded, due_ids = [], []
    for item in list_pending(base):
        due = _parse_due(item.get("due"))
        if due is None or moment < due:
            continue
        due_ids.append(item["id"])
        message = ("قرار معلّق حلّ موعده: %s" % item["title"])
        if item.get("due"):
            message += " (الموعد: %s)" % item["due"]
        if item.get("detail"):
            message += " — %s" % item["detail"]
        sent = send("pending-decision:%s" % item["id"],
                    message, "log", base)
        if sent is not False:
            reminded.append(item["id"])
    return {"reminded": reminded, "due": due_ids}


def format_decision(item):
    """سطّر بندًا واحدًا نصًا عربيًا (لسرد `ops pending`)."""
    item = item or {}
    status = "معلّق" if item.get("status") != "resolved" \
        else "محلول"
    line = "[%s] %s — %s" % (item.get("id") or "؟",
                             item.get("title") or "بلا عنوان",
                             status)
    if item.get("due"):
        line += " — الموعد: %s" % item["due"]
    if item.get("detail"):
        line += "\n    %s" % item["detail"]
    return line


def format_list(items):
    """نسّق قائمة بنود نصًا عربيًا؛ فارغة ← سطر صريح."""
    items = list(items or [])
    if not items:
        return "لا قرارات معلّقة — المتعقّب فارغ."
    return "\n".join(format_decision(item) for item in items)
