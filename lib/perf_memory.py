#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""ذاكرة أداء ذاتية + جدولة ذكية بالبيانات.

سجل أداء لكل فيديو (JSONL خارج المستودع افتراضيًا) يُبنى
من مصادرنا الحقيقية فقط: هوك، مدة، موعد نشر، مشاهدات،
احتفاظ إن توفر، ومصدر الرقم وتاريخ قياسه. لا رقم بلا
مصدر، ولا اقتراح بلا عينة كافية:

- ``suggest``: مقارنة وسيط المشاهدات/يوم بين شرائح طول
  الهوك وشرائح المدة؛ اقتراح فقط عند عينة كلية ≥8 وشريحة
  ≥3 وفارق وسيط ≥30%، مع إظهار حجم كل عينة.
- ``schedule``: مقارنة شرائح ساعة النشر؛ اقتراح موعد فقط
  عند عينة ≥12 وساعة مرشحة ≥3 وفارق ≥40% عن الوسيط
  العام. المواعيد الحالية تبقى الافتراضي دائمًا — هذه
  الوحدة تقترح ولا تغيّر أي كرون.

معدل المشاهدات/يوم يُحسب من عمر الفيديو عند القياس إن
توفر ``measured_at``، وإلا تُستعمل المشاهدات الخام مع
تنبيه صريح أن المقارنة غير مُطبَّعة بالعمر.
"""
import json
import os
import statistics
from datetime import datetime

DEFAULT_FILE = os.path.join(os.path.expanduser("~"), ".config",
                            "qisas-studio", "perf-memory.jsonl")
CURRENT_SLOTS = (9, 15, 17, 20, 22)
MIN_SUGGEST_SAMPLE = 8
MIN_SCHEDULE_SAMPLE = 12
MIN_BUCKET = 3


class PerfMemoryError(ValueError):
    """خطأ عربي واضح في سجل الأداء."""


def _parse_dt(value, field):
    try:
        return datetime.fromisoformat(str(value))
    except (TypeError, ValueError):
        raise PerfMemoryError("%s ليس تاريخًا ISO صالحًا: %r"
                              % (field, value))


def validate_record(rec):
    """تحقق سجل أداء واحد وإرجاعه مُطبَّعًا — بلا اختراع."""
    if not isinstance(rec, dict):
        raise PerfMemoryError("سجل الأداء يجب أن يكون قاموسًا")
    out = {}
    for field in ("platform", "title", "hook", "source"):
        value = str(rec.get(field) or "").strip()
        if not value:
            raise PerfMemoryError("سجل الأداء بلا %s" % field)
        out[field] = value
    try:
        out["views"] = int(rec["views"])
    except (KeyError, TypeError, ValueError):
        raise PerfMemoryError("سجل الأداء يحتاج views رقميًا")
    # المدة قد تكون غير متاحة من المصدر (منشورات فيسبوك):
    # None صريحة ولا تُخترع، وشرائح المدة تتخطاها.
    if rec.get("duration_s") is None:
        out["duration_s"] = None
    else:
        try:
            out["duration_s"] = float(rec["duration_s"])
        except (TypeError, ValueError):
            raise PerfMemoryError("duration_s غير رقمي")
        if out["duration_s"] <= 0:
            raise PerfMemoryError("مدة غير صالحة في السجل")
    if out["views"] < 0:
        raise PerfMemoryError("مشاهدات غير صالحة في السجل")
    for field in ("video_id", "url"):
        if rec.get(field):
            out[field] = str(rec[field]).strip()
    published = _parse_dt(rec.get("published_at"), "published_at")
    out["published_at"] = published.isoformat()
    if rec.get("measured_at"):
        measured = _parse_dt(rec["measured_at"], "measured_at")
        if measured < published:
            raise PerfMemoryError("تاريخ القياس قبل النشر")
        out["measured_at"] = measured.isoformat()
    if rec.get("retention_pct") is not None:
        try:
            out["retention_pct"] = float(rec["retention_pct"])
        except (TypeError, ValueError):
            raise PerfMemoryError("retention_pct غير رقمي")
    return out


def append_record(rec, path=None):
    """إلحاق سجل متحقق منه بسجل JSONL (خارج المستودع)."""
    path = path or DEFAULT_FILE
    clean = validate_record(rec)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(clean, ensure_ascii=False) + "\n")
    return clean


def load_records(path=None):
    """قراءة السجل؛ الأسطر الفاسدة تُسمّى ولا تُبتلع صامتًا."""
    path = path or DEFAULT_FILE
    records, bad = [], 0
    try:
        with open(path, encoding="utf-8") as fh:
            lines = fh.readlines()
    except OSError:
        return {"records": [], "bad_lines": 0, "exists": False}
    for line in lines:
        line = line.strip()
        if not line:
            continue
        try:
            records.append(validate_record(json.loads(line)))
        except (ValueError, PerfMemoryError):
            bad += 1
    return {"records": records, "bad_lines": bad, "exists": True}


def _rate(rec):
    """مشاهدات/يوم إن توفر قياس، وإلا المشاهدات الخام."""
    if rec.get("measured_at"):
        age = (_parse_dt(rec["measured_at"], "measured_at")
               - _parse_dt(rec["published_at"],
                           "published_at")).total_seconds()
        days = max(age / 86400.0, 1.0 / 24.0)
        return rec["views"] / days, True
    return float(rec["views"]), False


def _buckets(records, key_fn):
    groups = {}
    for rec in records:
        key = key_fn(rec)
        if key is None:  # قيمة غير متاحة من المصدر — تُتخطى
            continue
        rate, normalized = _rate(rec)
        groups.setdefault(key, []).append(rate)
    return {name: {"n": len(vals),
                   "median": round(statistics.median(vals), 1)}
            for name, vals in sorted(groups.items())}


def _hook_bucket(rec):
    words = len(rec["hook"].split())
    return "هوك ≤6 كلمات" if words <= 6 else (
        "هوك 7-12 كلمة" if words <= 12 else "هوك >12 كلمة")


def _duration_bucket(rec):
    d = rec.get("duration_s")
    if d is None:
        return None
    return "مدة <50ث" if d < 50 else (
        "مدة 50-60ث" if d <= 60 else "مدة >60ث")


def suggest(records):
    """اقتراحات هوك/مدة من بيانات السجل — أو لا اقتراح."""
    n = len(records)
    base = {"sample": n, "suggestions": []}
    if n < MIN_SUGGEST_SAMPLE:
        base["note"] = ("عينة %d أقل من %d — لا اقتراح بلا "
                        "بيانات كافية" % (n, MIN_SUGGEST_SAMPLE))
        return base
    normalized = all(_rate(r)[1] for r in records)
    base["normalized_by_age"] = normalized
    if not normalized:
        base["warning"] = ("بعض السجلات بلا تاريخ قياس — "
                           "المقارنة بالمشاهدات الخام غير "
                           "مُطبَّعة بالعمر")
    for label, fn in (("الهوك", _hook_bucket),
                      ("المدة", _duration_bucket)):
        groups = _buckets(records, fn)
        eligible = {k: v for k, v in groups.items()
                    if v["n"] >= MIN_BUCKET}
        base[label] = groups
        if len(eligible) < 2:
            continue
        best = max(eligible.items(), key=lambda kv: kv[1]["median"])
        worst = min(eligible.items(), key=lambda kv: kv[1]["median"])
        if worst[1]["median"] > 0 and (
                best[1]["median"] >= worst[1]["median"] * 1.30):
            base["suggestions"].append(
                "%s: «%s» وسيطه %.1f (عينة %d) مقابل «%s» "
                "%.1f (عينة %d) — فارق ≥30%%، جرّب الأفضل"
                % (label, best[0], best[1]["median"], best[1]["n"],
                   worst[0], worst[1]["median"], worst[1]["n"]))
    if not base["suggestions"]:
        base["note"] = ("لا فارق ≥30% بين شرائح بعينة كافية "
                        "— الصيغة الحالية تبقى")
    return base


def schedule(records, current_slots=CURRENT_SLOTS):
    """اقتراح مواعيد من شرائح الساعة — الحالية تبقى افتراضيًا."""
    n = len(records)
    out = {"sample": n, "current_slots": list(current_slots),
           "keep_current": True, "suggested_hours": []}
    if n < MIN_SCHEDULE_SAMPLE:
        out["note"] = ("عينة %d أقل من %d — المواعيد الحالية "
                       "تبقى بلا تغيير" % (n, MIN_SCHEDULE_SAMPLE))
        return out
    groups = _buckets(
        records,
        lambda r: _parse_dt(r["published_at"],
                            "published_at").hour)
    out["by_hour"] = {str(k): v for k, v in groups.items()}
    overall = statistics.median([_rate(r)[0] for r in records])
    out["overall_median"] = round(overall, 1)
    for hour, stats in groups.items():
        if (stats["n"] >= MIN_BUCKET and overall > 0
                and stats["median"] >= overall * 1.40
                and hour not in current_slots):
            out["suggested_hours"].append(
                {"hour": hour, "n": stats["n"],
                 "median": stats["median"]})
    if out["suggested_hours"]:
        out["keep_current"] = False
        out["note"] = ("ساعات مرشحة بفارق ≥40% عن الوسيط "
                       "العام — اقتراح فقط، تغيير الكرونات "
                       "قرار منفصل")
    else:
        out["note"] = ("لا ساعة بعينة كافية تتفوق ≥40% — "
                       "المواعيد الحالية تبقى")
    return out
