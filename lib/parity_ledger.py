#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""سجل تكافؤ/تغطية محسوب من دفتر — أنماط مسح vsrustium/rscode.

المشروع الممسوح (2026-12-13): إعادة بناء VS Code أصلية بـRust
(Apache-2.0) — لا يُعتمد محررًا هنا ولا يُنسخ منه كود. الأنماط
القابلة للتكييف: (1) دفتر أجزاء يُحسب منه الإنجاز لا يُروى نثرًا:
كل جزء حالة واحدة (مطابق/مكيَّف/مفتوح بفجوات/مستبعد عمدًا)
والمطابق/المكيَّف بلا فحص مسمّى لا يُحسب منجزًا؛ المستبعد عمدًا
خارج مقام التغطية ويُعلن بقراره. (2) قياس أداء بوسيط عينات
خام معلنة وطريقة مكتوبة — رقم واحد بلا عينات لا يُقبل حكمًا.
قراءة فقط: لا شبكة ولا تنفيذ ولا كتابة.
"""
import json
import statistics

STATUSES = ("matched", "adapted", "open", "left_out")
DONE = ("matched", "adapted")

CARD = {
    "project": "rokartur/vsrustium (RSCode)",
    "what": "إعادة بناء VS Code 1.150 تطبيقًا أصليًا بـRust/GPUI، "
            "وامتداداته تعمل في مضيف امتدادات VS Code نفسه",
    "license": "Apache-2.0 (النقل) مع إشعار MIT الأصلي محفوظًا",
    "stars_at_survey": 4178,
    "verdict": "لا اعتماد محررًا ولا نسخ كود — أنماط دفتر التغطية "
               "والقياس بالوسيط فقط",
    "patterns": ["دفتر أجزاء بحالات منفصلة ومقام تغطية معلن",
                 "منجز بلا فحص مسمّى لا يُحسب",
                 "مستبعد عمدًا بقرار مكتوب خارج المقام",
                 "وسيط عينات خام + طريقة قياس معلنة"],
}


def card():
    return dict(CARD)


def check_ledger(parts):
    """احسب التغطية من دفتر أجزاء [{name, area?, status, check?, reason?}].

    matched/adapted بلا check مسمّى يُنزَّل إلى open ويُعلَّم؛
    left_out بلا reason خطأ مسمّى. التغطية = منجز/(الكل-المستبعد).
    """
    if not isinstance(parts, list) or not parts:
        raise ValueError("الدفتر قائمة أجزاء غير فارغة: [{name, status, ...}]")
    rows, demoted = [], []
    counts = {s: 0 for s in STATUSES}
    areas = {}
    for i, part in enumerate(parts):
        if not isinstance(part, dict):
            raise ValueError("الجزء %d ليس كائنًا" % (i + 1))
        name = str(part.get("name") or "").strip()
        status = str(part.get("status") or "").strip()
        if not name:
            raise ValueError("الجزء %d بلا اسم" % (i + 1))
        if status not in STATUSES:
            raise ValueError("حالة «%s» للجزء «%s» غير معروفة — المسموح: %s"
                             % (status, name, "/".join(STATUSES)))
        if status in DONE and not str(part.get("check") or "").strip():
            demoted.append(name)
            status = "open"
        if status == "left_out" and not str(part.get("reason") or "").strip():
            raise ValueError("«%s» مستبعد عمدًا بلا قرار مكتوب (reason)" % name)
        counts[status] += 1
        area = str(part.get("area") or "عام")
        a = areas.setdefault(area, {s: 0 for s in STATUSES})
        a[status] += 1
        rows.append({"name": name, "area": area, "status": status})
    denom = len(parts) - counts["left_out"]
    done = counts["matched"] + counts["adapted"]
    return {
        "total": len(parts), "counts": counts, "areas": areas,
        "done": done, "denominator": denom,
        "coverage_pct": round(100.0 * done / denom, 1) if denom else None,
        "demoted_no_check": demoted, "rows": rows,
        "note": "التغطية محسوبة من الدفتر؛ المستبعد عمدًا خارج المقام "
                "ومعلن، والمنجز بلا فحص مسمّى نُزّل إلى مفتوح.",
    }


def check_file(path):
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except OSError as exc:
        raise ValueError("تعذر قراءة الدفتر: %s" % exc.filename)
    except json.JSONDecodeError as exc:
        raise ValueError("الدفتر ليس JSON صالحًا (سطر %d)" % exc.lineno)
    parts = data.get("parts") if isinstance(data, dict) else data
    return check_ledger(parts)


def bench(samples, unit="ثانية", method=""):
    """حكم قياس بوسيط عينات خام — عينة واحدة لا تصنع حكمًا."""
    try:
        vals = [float(s) for s in samples]
    except (TypeError, ValueError):
        raise ValueError("العينات أرقام مفصولة بفواصل")
    if len(vals) < 3:
        raise ValueError("ثلاث عينات على الأقل — رقم واحد لا يُقبل حكمًا")
    if any(v < 0 for v in vals):
        raise ValueError("عينة سالبة لا معنى لها")
    return {
        "samples": vals, "n": len(vals), "unit": unit,
        "median": statistics.median(vals),
        "min": min(vals), "max": max(vals),
        "method": method or "غير معلنة — أعلن الطريقة قبل مقارنة أي رقم",
        "note": "الوسيط هو الحكم؛ العينات الخام والطريقة معلنة معه دائمًا.",
    }
