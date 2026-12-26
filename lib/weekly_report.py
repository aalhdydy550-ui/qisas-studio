#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""تقرير أسبوعي واحد — أرقام وأداء واقتراحات ونسخ احتياطي.

يجمع في رسالة عربية واحدة: لوحة الأرقام الموحدة (يوتيوب/
فيسبوك/تيك توك) مع تنبيه التراجع الأسبوعي، وذاكرة الأداء
واقتراحات الهوك/المدة والمواعيد، وحالة أحدث لقطة نسخ
احتياطي أسبوعية (وجودها وحجمها وعمرها وبصمتها). كل قسم
مستقل الفشل: غياب مصدر يُسمّى بسببه ولا تُخترع أرقام.
قراءة فقط — لا نشر ولا تغيير مواعيد ولا حذف.
"""
import glob
import hashlib
import os
from datetime import datetime, timezone

from lib import metrics_board, perf_memory

DEFAULT_BACKUP_DIR = os.path.expanduser("~/workspace/backups")
BACKUP_PREFIX = "studio-weekly-"


def backup_status(backup_dir=None, now=None):
    """حالة أحدث لقطة أسبوعية: وجود/حجم/عمر/بصمة مطابقة."""
    backup_dir = backup_dir or DEFAULT_BACKUP_DIR
    now = now or datetime.now(timezone.utc)
    snaps = sorted(glob.glob(os.path.join(
        backup_dir, BACKUP_PREFIX + "*.tar.gz")))
    if not snaps:
        return {"available": False,
                "reason": "لا لقطة أسبوعية في %s" % backup_dir}
    latest = snaps[-1]
    size = os.path.getsize(latest)
    mtime = datetime.fromtimestamp(
        os.path.getmtime(latest), tz=timezone.utc)
    age_days = (now - mtime).total_seconds() / 86400.0
    sha_ok = None
    sha_file = latest + ".sha256"
    if os.path.exists(sha_file):
        digest = hashlib.sha256()
        with open(latest, "rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                digest.update(chunk)
        with open(sha_file, encoding="utf-8") as fh:
            expected = fh.read().split()[0].strip().lower()
        sha_ok = digest.hexdigest() == expected
    return {"available": True, "path": latest, "count": len(snaps),
            "size_bytes": size, "age_days": round(age_days, 1),
            "sha256_ok": sha_ok,
            "stale": age_days > 8}


def format_backup_status(status):
    if not status.get("available"):
        return "النسخ الاحتياطي: ⚠ %s" % status.get("reason", "غير متاح")
    lines = ["النسخ الاحتياطي الأسبوعي: %d لقطة، أحدثها %s "
             "(%.1f MB، عمرها %.1f يوم)"
             % (status["count"], os.path.basename(status["path"]),
                status["size_bytes"] / 1e6, status["age_days"])]
    if status["sha256_ok"] is True:
        lines.append("بصمة SHA-256: مطابقة ✓")
    elif status["sha256_ok"] is False:
        lines.append("⚠ بصمة SHA-256: غير مطابقة — اللقطة تالفة")
    else:
        lines.append("بصمة SHA-256: لا ملف بصمة بجانب اللقطة")
    if status["stale"]:
        lines.append("⚠ أحدث لقطة أقدم من 8 أيام — تحقق من كرون "
                     "النسخ الأسبوعي")
    return "\n".join(lines)


def format_perf(records):
    sug = perf_memory.suggest(records)
    sch = perf_memory.schedule(records)
    lines = ["ذاكرة الأداء: عينة %d فيديو" % sug["sample"]]
    if sug.get("warning"):
        lines.append("⚠ " + sug["warning"])
    if sug.get("confidence_note"):
        lines.append(sug["confidence_note"])
    for item in sug["suggestions"]:
        lines.append("- " + item)
    if sug.get("note"):
        lines.append(sug["note"])
    if sch.get("confidence_note"):
        lines.append(sch["confidence_note"])
    if sch["suggested_hours"]:
        for cand in sch["suggested_hours"]:
            lines.append("- موعد مرشح: الساعة %d (عينة %d، "
                         "وسيط %.1f، %s) — اقتراح فقط لا حكم"
                         % (cand["hour"], cand["n"], cand["median"],
                            cand.get("confidence_label_ar")
                            or "ثقة غير مقاسة"))
    elif sch.get("note"):
        lines.append(sch["note"])
    return "\n".join(lines)


def build_weekly_report(board=None, records=None, backup_dir=None,
                        now=None, record_history=True):
    """رسالة التقرير الأسبوعي كاملة (نص عربي واحد)."""
    now = now or datetime.now(timezone.utc)
    parts = ["📊 التقرير الأسبوعي (%s)"
             % metrics_board.cairo_day(now), ""]
    if board is None:
        try:
            # fallback=True: بديل تيك توك العام عند نقص
            # السجل/الحفظ (مصدر الحفظ الوحيد) — ناقصه
            # «غير متاح» بسببه لا صفر.
            board = metrics_board.build_board(
                record_history=record_history, now=now,
                fallback=True)
        except Exception as exc:  # قسم مستقل الفشل
            board = None
            parts.append("لوحة الأرقام: غير متاحة (%s)" % exc)
    if board is not None:
        parts.append(metrics_board.format_board(board))
    parts.append("")
    if records is None:
        try:
            loaded = perf_memory.load_records()
            records = loaded["records"]
            if loaded.get("bad_lines"):
                parts.append("ذاكرة الأداء: %d سطرًا فاسدًا في "
                             "السجل تُخطّي" % loaded["bad_lines"])
        except Exception as exc:
            records = []
            parts.append("ذاكرة الأداء: غير متاحة (%s)" % exc)
    if records is not None:
        parts.append(format_perf(records))
    parts.append("")
    parts.append(format_backup_status(
        backup_status(backup_dir, now=now)))
    return "\n".join(parts)
