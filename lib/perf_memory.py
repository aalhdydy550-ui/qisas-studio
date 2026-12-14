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

# عتبات الثقة (عيب تجربة 2026-12-14): توصية من عينة بالكاد
# فوق الحد الأدنى كانت تُقرأ حكمًا. دون هذه العتبات تُعلَّم
# التوصية «ثقة منخفضة» صراحةً وتُقدَّم إشارةً للتجربة بحذر
# لا حكمًا — في suggest وschedule معًا.
LOW_CONFIDENCE_SUGGEST_SAMPLE = 20
LOW_CONFIDENCE_SCHEDULE_SAMPLE = 24
LOW_CONFIDENCE_BUCKET = 5

CONFIDENCE_LABELS_AR = {"low": "ثقة منخفضة",
                        "medium": "ثقة متوسطة",
                        "high": "ثقة عالية"}


def confidence_for(sample, bucket_n, low_sample):
    """درجة ثقة توصية من حجم العينة الكلية وشريحة الفائز.

    low: عينة كلية < low_sample أو شريحة <5؛ high: عينة
    ≥2× low_sample وشريحة ≥10؛ وما بينهما medium.
    """
    if sample < low_sample or bucket_n < LOW_CONFIDENCE_BUCKET:
        return "low"
    if sample >= 2 * low_sample and bucket_n >= 10:
        return "high"
    return "medium"


def _confidence_note(confidence, sample):
    if confidence != "low":
        return ""
    return ("⚠ ثقة منخفضة: عينة %s صغيرة — إشارة للتجربة "
            "بحذر، لا حكم يُعتمد" % records_label(sample))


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


def records_label(n):
    """«N سجل» بصيغة عربية سليمة: 1 سجل واحد، 2 سجلان،
    3–10 سجلات، 11+ سجلًا."""
    if n == 1:
        return "سجل واحد"
    if n == 2:
        return "سجلان"
    if 3 <= n <= 10:
        return "%d سجلات" % n
    return "%d سجلًا" % n


def _unit(records):
    """وحدة مقارنة الوسيط: مشاهدة/يوم إن قيس العمر لكل
    السجلات، وإلا مشاهدات خام — تُسمّى دائمًا (UX 2026-12-14:
    رقم بلا وحدة لا يُقرأ)."""
    if records and all(_rate(r)[1] for r in records):
        return "مشاهدة/يوم"
    return "مشاهدة (خام، غير مُطبَّعة بالعمر)"


def suggest(records):
    """اقتراحات هوك/مدة من بيانات السجل — أو لا اقتراح.

    كل توصية تحمل وحدتها (مشاهدة/يوم أو مشاهدة خام) وحجم
    عينة كل شريحة والعينة الكلية — رقم بلا وحدة أو عينة
    لا يصلح قرارًا.
    """
    n = len(records)
    base = {"sample": n, "suggestions": [], "unit": _unit(records),
            "confidence": None, "confidence_label_ar": ""}
    if n < MIN_SUGGEST_SAMPLE:
        base["note"] = ("عينة %s أقل من %d — لا اقتراح بلا "
                        "بيانات كافية (وحدة المقارنة عند توفرها: %s)"
                        % (records_label(n), MIN_SUGGEST_SAMPLE,
                           base["unit"]))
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
            conf = confidence_for(
                n, min(best[1]["n"], worst[1]["n"]),
                LOW_CONFIDENCE_SUGGEST_SAMPLE)
            # أضعف ثقة بين التوصيات هي ثقة التقرير كله.
            order = {"low": 0, "medium": 1, "high": 2}
            if (base["confidence"] is None
                    or order[conf] < order[base["confidence"]]):
                base["confidence"] = conf
                base["confidence_label_ar"] = \
                    CONFIDENCE_LABELS_AR[conf]
            prefix = ("⚠ ثقة منخفضة (عينة صغيرة) — إشارة لا "
                      "حكم: " if conf == "low" else "")
            tail = ("جرّب بحذر ولا تعتمده حكمًا حتى تكبر العينة"
                    if conf == "low" else "جرّب الأفضل")
            base["suggestions"].append(
                "%s%s: «%s» وسيطه %.1f %s (عينة %s) مقابل "
                "«%s» %.1f %s (عينة %s) — من عينة كلية "
                "%s، فارق ≥30%%، %s"
                % (prefix, label, best[0], best[1]["median"],
                   base["unit"],
                   records_label(best[1]["n"]), worst[0],
                   worst[1]["median"], base["unit"],
                   records_label(worst[1]["n"]), records_label(n),
                   tail))
    if base["suggestions"]:
        note = _confidence_note(base["confidence"], n)
        if note:
            base["confidence_note"] = note
    if not base["suggestions"]:
        base["note"] = ("لا فارق ≥30%% بين شرائح بعينة كافية "
                        "(عينة كلية %s، الوحدة: %s) "
                        "— الصيغة الحالية تبقى"
                        % (records_label(n), base["unit"]))
    return base


def format_suggest(report):
    """نص عربي لتقرير suggest: سطر عينة/وحدة أولًا ثم التوصيات."""
    lines = ["ذاكرة الأداء: عينة %s، وحدة المقارنة %s"
             % (records_label(report.get("sample", 0)),
                report.get("unit", "?"))]
    if report.get("warning"):
        lines.append("تحذير: %s" % report["warning"])
    if report.get("confidence_note"):
        lines.append(report["confidence_note"])
    lines.extend(report.get("suggestions") or [])
    if report.get("note"):
        lines.append(report["note"])
    return "\n".join(lines)


def schedule(records, current_slots=CURRENT_SLOTS):
    """اقتراح مواعيد من شرائح الساعة — الحالية تبقى افتراضيًا."""
    n = len(records)
    out = {"sample": n, "current_slots": list(current_slots),
           "keep_current": True, "suggested_hours": [],
           "unit": _unit(records),
           "confidence": None, "confidence_label_ar": ""}
    if n < MIN_SCHEDULE_SAMPLE:
        out["note"] = ("عينة %s أقل من %d — المواعيد الحالية "
                       "تبقى بلا تغيير (وحدة المقارنة عند توفرها: %s)"
                       % (records_label(n), MIN_SCHEDULE_SAMPLE,
                          out["unit"]))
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
            conf = confidence_for(
                n, stats["n"], LOW_CONFIDENCE_SCHEDULE_SAMPLE)
            out["suggested_hours"].append(
                {"hour": hour, "n": stats["n"],
                 "median": stats["median"], "confidence": conf,
                 "confidence_label_ar": CONFIDENCE_LABELS_AR[conf]})
    if out["suggested_hours"]:
        out["keep_current"] = False
        order = {"low": 0, "medium": 1, "high": 2}
        weakest = min(out["suggested_hours"],
                      key=lambda c: order[c["confidence"]])
        out["confidence"] = weakest["confidence"]
        out["confidence_label_ar"] = weakest["confidence_label_ar"]
        note = _confidence_note(out["confidence"], n)
        if note:
            out["confidence_note"] = note
        out["note"] = ("ساعات مرشحة بفارق ≥40%% عن الوسيط العام "
                       "%.1f %s (عينة كلية %s، %s) — اقتراح فقط "
                       "لا حكم، تغيير الكرونات قرار منفصل"
                       % (out["overall_median"], out["unit"],
                          records_label(n),
                          out["confidence_label_ar"]))
    else:
        out["note"] = ("لا ساعة بعينة كافية تتفوق ≥40%% على "
                       "الوسيط العام %.1f %s (عينة كلية %s) "
                       "— المواعيد الحالية تبقى"
                       % (out["overall_median"], out["unit"],
                          records_label(n)))
    return out
