#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""أمر الحالة — جولة Ibrahim (v0.1.67)، المرحلة 7.

يلخّص الجدول (من سجل وقائع ``schedule_watch`` — قراءة
فقط) والمخزون (من ملف JSON الذي تولّده لوحة المخزون —
**يقرأ ملف الإخراج لا وحدة اللوحة**) والقرارات المعلّقة
(من ملف المتعقّب) — نصًا/JSON. يُستدعى من الوكيل الرئيسي
عند سؤال المستخدم («الحالة»، «التالي»، «ما الناقص؟»).

قواعد صادقة: لا يُخترع أي رقم أو حالة — ملف لوحة غائب
يعني «اللوحة غير مولّدة بعد» لا أرقامًا مخترعة؛ وسجل
وقائع غائب يعني «بلا سجل»؛ ومتعقّب غائب يعني فارغًا
(المتعقّب يبدأ فارغًا أصلًا).

بلا مستمع وارد وبلا نشر تلقائي وبلا شبكة — قراءة ملفات
فقط. الأمر (`ops status`) يُربط في T9 — هذه الوحدة
دوال فقط، بلا ربط CLI.

ملفات إخراج اللوحة: `runs/stock-dashboard-YYYYMMDD-HHMMSS.json`
بالمخطط المجمّد في docstring ‏`lib/stock_dashboard.py`
(schema_version ‏1)؛ ويُقرأ أحدث ملف صالح منها.
"""
import json
import os
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from lib import pending_tracker as pending_tracker_lib
from lib import publish_guard as publish_guard_lib
from lib import schedule_watch as schedule_watch_lib

__all__ = [
    "OpsStatusError",
    "DASHBOARD_PREFIX",
    "DASHBOARD_SCHEMA_VERSION",
    "default_runs_dir",
    "find_latest_dashboard",
    "load_dashboard",
    "summarize_schedule",
    "next_slot",
    "build_status",
    "format_status",
    "status_to_json",
]

CAIRO = ZoneInfo("Africa/Cairo")

DASHBOARD_PREFIX = "stock-dashboard-"
DASHBOARD_SCHEMA_VERSION = 1

# نص الحالة عند غياب ملف إخراج اللوحة — يُعرض كما هو.
DASHBOARD_NOT_GENERATED = "اللوحة غير مولّدة بعد"


class OpsStatusError(Exception):
    """خطأ في أمر الحالة (رسالته عربية)."""


def default_runs_dir():
    """مجلد runs الافتراضي: runs/ بجانب مجلد lib هذا."""
    return os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "runs")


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
            raise OpsStatusError("وقت غير صالح: %s" % now)
        if moment.tzinfo is None:
            moment = moment.replace(tzinfo=CAIRO)
        return moment.astimezone(CAIRO)
    raise OpsStatusError("وقت غير صالح: %r" % (now,))


def _parse_ts(value):
    """نص ISO ← datetime القاهرة، أو None إن تعذّر."""
    if isinstance(value, datetime):
        moment = value
    elif isinstance(value, str) and value.strip():
        try:
            moment = datetime.fromisoformat(value.strip())
        except ValueError:
            return None
    else:
        return None
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=CAIRO)
    return moment.astimezone(CAIRO)


def find_latest_dashboard(runs_dir=None):
    """مسار أحدث ملف إخراج لوحة صالح (أو None إن غاب).

    الأحدث بالاسم (طابع YYYYMMDD-HHMMSS)؛ وملف تالف أو
    بمخطط غير 1 يُتخطى لما قبله — وبلا ملف صالح يُرجع
    None (لا اختراع أرقام).
    """
    base = os.path.abspath(os.path.expanduser(
        runs_dir or default_runs_dir()))
    if not os.path.isdir(base):
        return None
    candidates = []
    for name in os.listdir(base):
        if name.startswith(DASHBOARD_PREFIX) \
                and name.endswith(".json"):
            candidates.append(os.path.join(base, name))
    for path in sorted(candidates, reverse=True):
        try:
            with open(path, encoding="utf-8") as fh:
                data = json.load(fh)
        except (OSError, ValueError):
            continue
        if isinstance(data, dict) and data.get(
                "schema_version") == DASHBOARD_SCHEMA_VERSION:
            return path
    return None


def load_dashboard(runs_dir=None):
    """اقرأ أحدث لوحة صالحة؛ غائبة ← (None, سبب عربي)."""
    path = find_latest_dashboard(runs_dir)
    if path is None:
        return None, DASHBOARD_NOT_GENERATED
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return None, DASHBOARD_NOT_GENERATED
    if not isinstance(data, dict):
        return None, DASHBOARD_NOT_GENERATED
    return data, None


def summarize_schedule(runs_dir=None):
    """لخّص سجل وقائع الروتينات (قراءة فقط).

    ترجع {"routines": [{routine, latest_state, latest_ts,
    latest_reason, counts}], "total_entries": int,
    "ledger_available": bool} — والروتينات مرتبة بالاسم.
    سجل غائب ← routines فارغة وledger_available=False.
    """
    base = os.path.abspath(os.path.expanduser(
        runs_dir or default_runs_dir()))
    entries = schedule_watch_lib.read_ledger(base)
    by_routine = {}
    for entry in entries:
        routine = entry.get("routine") or "غير معروف"
        group = by_routine.setdefault(routine, [])
        group.append(entry)
    routines = []
    for routine in sorted(by_routine):
        group = by_routine[routine]
        latest = group[-1]
        counts = {}
        for entry in group:
            state = entry.get("state") or "غير معروفة"
            counts[state] = counts.get(state, 0) \
                + int(entry.get("count") or 1)
        routines.append({
            "routine": routine,
            "latest_state": latest.get("state"),
            "latest_ts": latest.get("ts"),
            "latest_reason": latest.get("reason"),
            "counts": counts,
        })
    return {"routines": routines,
            "total_entries": len(entries),
            "ledger_available": bool(entries)}


def _slot_due(slot_time, day):
    """موعد خانة في يوم معيّن بتوقيت القاهرة (أو None)."""
    try:
        hour, minute = (int(part) for part in
                        slot_time.split(":", 1))
        return datetime(day.year, day.month, day.day,
                        hour, minute, tzinfo=CAIRO)
    except (ValueError, TypeError):
        return None


def next_slot(now=None, runs_dir=None):
    """الموعد التالي من مواعيد الحارس الافتراضية.

    أول موعد اليوم لم يفُت بعد؛ وإن فاتت كل مواعيد اليوم
    فأول موعد غدًا. ترجع {time, routine, label, due,
    ledger_state} — وledger_state آخر حالة سجل للروتين
    (أو «بلا سجل» إن غاب).
    """
    moment = _coerce_now(now)
    slots = publish_guard_lib.DEFAULT_SLOTS
    candidates = []
    for day_offset in (0, 1):
        day = (moment + timedelta(days=day_offset)).date()
        for slot in slots:
            due = _slot_due(str(slot.get("time") or ""), day)
            if due is not None and due > moment:
                candidates.append((due, slot))
        if candidates:
            break
    if not candidates:
        return None
    due, slot = sorted(candidates, key=lambda pair: pair[0])[0]
    routine = slot.get("routine")
    ledger_state = "بلا سجل"
    if routine and runs_dir is not None:
        latest = schedule_watch_lib.latest_ledger_entry(
            runs_dir, routine)
        if latest is not None:
            ledger_state = latest.get("state") or "غير معروفة"
    elif routine:
        latest = schedule_watch_lib.latest_ledger_entry(
            default_runs_dir(), routine)
        if latest is not None:
            ledger_state = latest.get("state") or "غير معروفة"
    return {"time": slot.get("time"),
            "routine": routine,
            "label": slot.get("label"),
            "due": due.isoformat(timespec="seconds"),
            "ledger_state": ledger_state}


def _summarize_stocks(dashboard):
    """لخّص مخزونات لوحة مقروءة (بلا إعادة حساب)."""
    stocks = []
    for stock in (dashboard or {}).get("stocks", []) or []:
        if not isinstance(stock, dict):
            continue
        stocks.append({
            "name": stock.get("name"),
            "kind": stock.get("kind"),
            "ready": stock.get("ready"),
            "published": stock.get("published"),
            "remaining": stock.get("remaining"),
            "exhaustion_date": stock.get("exhaustion_date"),
            "coverage_days": stock.get("coverage_days"),
            "alert": bool(stock.get("alert")),
            "alert_message": stock.get("alert_message"),
        })
    return stocks


def build_status(runs_dir=None, now=None):
    """ابنِ ملخص الحالة كاملًا (جدول + مخزون + معلّق).

    runs_dir واحد لكل المصادر (سجل الوقائع، وملفات
    اللوحة، وملف المتعقّب) — وكلها في runs/ عادةً.
    """
    base = os.path.abspath(os.path.expanduser(
        runs_dir or default_runs_dir()))
    moment = _coerce_now(now)
    schedule = summarize_schedule(base)
    upcoming = next_slot(moment, runs_dir=base)
    dashboard, dashboard_reason = load_dashboard(base)
    if dashboard is None:
        stocks = {"available": False,
                  "reason": dashboard_reason}
    else:
        stocks = {"available": True,
                  "generated_at": dashboard.get("generated_at"),
                  "date": dashboard.get("date"),
                  "stocks": _summarize_stocks(dashboard),
                  "alerts": list(dashboard.get("alerts", []) or []),
                  "notes": list(dashboard.get("notes", []) or [])}
    pending_items = pending_tracker_lib.list_pending(base)
    pending = {"count": len(pending_items),
               "items": [{"id": item.get("id"),
                          "title": item.get("title"),
                          "due": item.get("due"),
                          "created_at": item.get("created_at")}
                         for item in pending_items]}
    notes = []
    if not schedule["ledger_available"]:
        notes.append("لا سجل وقائع للروتينات بعد — الجدول بلا "
                     "بيانات.")
    if not stocks["available"]:
        notes.append("لوحة المخزون غير مولّدة بعد — ولّدها بأمر "
                     "اللوحة أولًا لعرض المخزون.")
    if pending["count"] == 0:
        notes.append("لا قرارات معلّقة.")
    return {"generated_at": moment.isoformat(timespec="seconds"),
            "schedule": {"routines": schedule["routines"],
                         "total_entries": schedule[
                             "total_entries"],
                         "next": upcoming},
            "stocks": stocks,
            "pending": pending,
            "notes": notes}


def format_status(status):
    """نسّق ملخص الحالة نصًا عربيًا (لسؤال «الحالة»)."""
    status = status or {}
    lines = ["حالة التشغيل — %s"
             % (status.get("generated_at") or "بلا وقت")]
    schedule = status.get("schedule") or {}
    nxt = schedule.get("next")
    if nxt:
        lines.append("التالي: %s (%s) — موعده %s — آخر وقوع: %s"
                     % (nxt.get("label") or nxt.get("routine"),
                        nxt.get("time"), nxt.get("due"),
                        nxt.get("ledger_state")))
    else:
        lines.append("التالي: غير معروف — بلا مواعيد.")
    routines = schedule.get("routines") or []
    if routines:
        lines.append("الجدول:")
        for routine in routines:
            lines.append("  - %s: آخر وقوع %s (%s)"
                         % (routine.get("routine"),
                            routine.get("latest_state")
                            or "غير معروفة",
                            routine.get("latest_ts")
                            or "بلا وقت"))
    else:
        lines.append("الجدول: بلا سجل وقائع بعد.")
    stocks = status.get("stocks") or {}
    if stocks.get("available"):
        lines.append("المخزون (لقطة %s):"
                     % (stocks.get("date") or "بلا تاريخ"))
        for stock in stocks.get("stocks") or []:
            line = ("  - %s: متبقٍ %s — تغطية %s يومًا"
                    % (stock.get("name"),
                       stock.get("remaining"),
                       stock.get("coverage_days")
                       if stock.get("coverage_days") is not None
                       else "—"))
            if stock.get("exhaustion_date"):
                line += " — ينفد في %s" \
                    % stock["exhaustion_date"]
            if stock.get("alert"):
                line += " — ⚠ %s" % (stock.get("alert_message")
                                     or "تنبيه مخزون منخفض")
            lines.append(line)
        alerts = stocks.get("alerts") or []
        if alerts:
            lines.append("التنبيهات:")
            for alert in alerts:
                lines.append("  - %s"
                             % (alert.get("message")
                                or alert.get("stock")))
    else:
        lines.append("المخزون: %s"
                     % (stocks.get("reason")
                        or DASHBOARD_NOT_GENERATED))
    pending = status.get("pending") or {}
    lines.append("القرارات المعلّقة: %d" % pending.get("count", 0))
    for item in pending.get("items") or []:
        line = "  - %s" % (item.get("title") or "بلا عنوان")
        if item.get("due"):
            line += " — الموعد: %s" % item["due"]
        lines.append(line)
    for note in status.get("notes") or []:
        lines.append("ملاحظة: %s" % note)
    return "\n".join(lines)


def status_to_json(status):
    """حوّل ملخص الحالة إلى نص JSON عربي (لمخرج --json)."""
    return json.dumps(status, ensure_ascii=False, indent=2, allow_nan=False)
