#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""عدّة إعادة البناء الأصلية — أنماط RSCode من الصفر.

المصدر (2026-12-17): منشور مجموعة فيسبوك عن RSCode
(rokartur/rscode، Apache-2.0): إعادة بناء VS Code بلغة Rust
على GPUI بلا Electron وبلا تتبع وبلا خدمات Microsoft، مع
تشغيل إضافات VS Code الأصلية بلا تعديل في مضيف إضافات
منفصل. ادعاءات المنشور (ذاكرة أقل 82.7%، 18.7 مليار رمز،
10,434 دولارًا، 19 يومًا) أرقام صاحب المشروع؛ وفحص مستقل
على لينكس وجد ذروة RSS أقل 46% فقط وبدءًا أبطأ باردًا —
فالقياس الصادق بشروطه هو الدرس، لا الرقم التسويقي.
تعليقات المنشور: شكوى بطء وأخطاء ومشاكل سوق إضافات وغياب
نسخة ويندوز، وتسويق محرر بديل في التعليقات رُفض.
فُحص ساكنًا فقط — لم يُستنسخ ولم يُشغَّل ولم تُدخل كوكيز.

البديل أنماط عامة معاد بناؤها من الصفر:
- ``benchmark``: مقارنة أداء صادقة — وسيط تشغيلات، كاش
  دافئ/بارد معلن، نفس الإضافات، نفس حجم النافذة، وذاكرة
  بثلاثة مقاييس (RSS/footprint/PSS) لا رقم واحد مختار.
- ``parity_ledger``: سجل تطابق أجزاء المنفذ مع الأصل
  جزءًا جزءًا ونسبة إنجاز صريحة بدل «مطابق بالكامل».
- ``port_plan``: خطة نقل بلا تفريع — الأصل نسخة نظيفة
  تُقرأ ولا تُعدَّل، ومضيف الإضافات معزول عن الواجهة.
- ``telemetry_audit``: تدقيق تتبع وخدمات خارجية قبل اعتماد.
- ``cost_ledger``: تكلفة بناء بالوكلاء (جلسات/رموز/دولار
  بأسعار قائمة معلنة) حتى لا يُباع الرقم كحقيقة محاسبية.
- ``adoption_gate``: بوابة اعتماد محرر بديل ترفض البناء
  غير الموقّع والمعاينة وسوق الإضافات المكسور بلا تجربة.
"""
from __future__ import annotations

import math
import statistics

MEMORY_METRICS = ("rss", "footprint", "pss")


def _num(value, name, *, positive=False):
    """رقم منتهٍ صالح؛ NaN كان يمرّ صامتًا في الوسيط والنسب."""
    if isinstance(value, bool) \
            or not isinstance(value, (int, float)) \
            or not math.isfinite(value) \
            or value < 0 or (positive and value == 0):
        raise ValueError("رقم غير صالح لـ%s: %r" % (name, value))
    return float(value)


def benchmark(runs, *, warm_cache=True, same_extensions=True,
              same_window=True, ai_features_off=True):
    """مقارنة تشغيلات: وسيط لكل مقياس وتحذيرات شروط غير متكافئة.

    runs: قائمة قواميس {name, ready_s, rss_mib, footprint_mib,
    pss_mib} — تشغيلة لكل قاموس، والوسيط يُحسب لكل اسم.
    """
    if not runs:
        raise ValueError("لا تشغيلات للمقارنة")
    warnings = []
    if not warm_cache:
        warnings.append("كاش بارد: أرقام البدء لا تُقارن بتشغيل دافئ")
    if not same_extensions:
        warnings.append("إضافات مختلفة: فرق الذاكرة قد يكون منها لا المحرر")
    if not same_window:
        warnings.append("حجم نافذة مختلف: ذاكرة الرسم غير متكافئة")
    if not ai_features_off:
        warnings.append("ميزات ذكاء مفعّلة في طرف واحد: مقارنة غير عادلة")
    by_name = {}
    for r in runs:
        by_name.setdefault(r["name"], []).append(r)
    summary = {}
    for name, rows in by_name.items():
        entry = {"runs": len(rows)}
        for key in ("ready_s", "rss_mib", "footprint_mib", "pss_mib"):
            vals = [_num(r[key], key) for r in rows
                    if r.get(key) is not None]
            entry[key] = round(statistics.median(vals), 2) if vals else None
        summary[name] = entry
    return {"summary": summary, "warnings": warnings,
            "warm_cache": warm_cache}


def memory_saving_pct(baseline_mib, candidate_mib):
    """نسبة توفير ذاكرة صريحة بمقياس واحد معلن، لا رقمًا مختارًا."""
    baseline_mib = _num(baseline_mib, "baseline_mib",
                        positive=True)
    candidate_mib = _num(candidate_mib, "candidate_mib")
    return round((1 - candidate_mib / baseline_mib) * 100, 1)


def parity_ledger(parts):
    """سجل تطابق: parts قائمة (name, done) — نسبة ونواقص صريحة."""
    if not parts:
        raise ValueError("لا أجزاء في السجل")
    done = [n for n, ok in parts if ok]
    missing = [n for n, ok in parts if not ok]
    return {"total": len(parts), "done": len(done),
            "pct": round(len(done) / len(parts) * 100, 1),
            "missing": missing}


def port_plan(upstream, target_stack, *, extension_host="isolated"):
    """خطة نقل بلا تفريع: الأصل يُقرأ نظيفًا ولا يُعدَّل أبدًا."""
    if extension_host not in ("isolated", "in-process"):
        raise ValueError("مضيف الإضافات: isolated أو in-process")
    return {
        "upstream": upstream,
        "target_stack": target_stack,
        "rules": [
            "الأصل نسخة إصدار نظيفة تُقرأ وقت البناء ولا تُحرَّر",
            "النقل في مستودع مستقل حتى يبقى التحديث للأصل ممكنًا",
            "الإضافات الأصلية تعمل بلا تعديل أو لا تُدّعى التوافقية",
            "لا تتبع ولا خدمات بائع في البناء الأصلي",
        ],
        "extension_host": extension_host,
        "extension_host_note": (
            "معزول: عطل إضافة لا يُسقط الواجهة"
            if extension_host == "isolated"
            else "داخلي: أسرع لكن عطل إضافة قد يُسقط الكل"),
    }


def telemetry_audit(*, telemetry=False, vendor_services=False,
                    auto_update=False, crash_reports=False):
    """تدقيق خصوصية قبل اعتماد أداة: كل بند مفعّل يُذكر صراحة."""
    findings = []
    if telemetry:
        findings.append("تتبع استخدام مفعّل")
    if vendor_services:
        findings.append("خدمات بائع خارجية متصلة")
    if auto_update:
        findings.append("تحديث تلقائي بلا موافقة لكل إصدار")
    if crash_reports:
        findings.append("تقارير أعطال تُرسل خارجيًا")
    return findings


def cost_ledger(sessions, tokens_billion, usd_list_price):
    """تكلفة بناء بالوكلاء بأسعار قائمة معلنة لا فاتورة فعلية."""
    _num(sessions, "sessions", positive=True)
    _num(tokens_billion, "tokens_billion")
    _num(usd_list_price, "usd_list_price")
    return {
        "sessions": sessions,
        "tokens_billion": tokens_billion,
        "usd_list_price": usd_list_price,
        "usd_per_session": round(usd_list_price / sessions, 2),
        "note": "تقدير بأسعار قائمة معلنة، ليس مبلغًا مدفوعًا مؤكدًا",
    }


def adoption_gate(*, signed=True, preview=False,
                  marketplace_ok=True, tried_locally=False,
                  license_clear=True):
    """بوابة اعتماد محرر بديل: أسباب رفض صريحة أو قائمة فارغة."""
    reasons = []
    if not license_clear:
        reasons.append("ترخيص غير واضح")
    if not signed:
        reasons.append("بناء غير موقّع: تحذير نظام عند أول تشغيل")
    if preview:
        reasons.append("بناء معاينة: لا اعتماد إنتاجيًا قبل إصدار مستقر")
    if not marketplace_ok:
        reasons.append("سوق إضافات به مشاكل معروفة")
    if not tried_locally:
        reasons.append("لم يُجرَّب محليًا على مشروعنا قبل الاعتماد")
    return reasons


import json as _json


def dispatch(args):
    if args.action == "saving":
        return {"saving_pct": memory_saving_pct(args.baseline,
                                                args.candidate)}
    if args.action == "telemetry":
        return telemetry_audit(telemetry=args.telemetry,
                               vendor_services=args.vendor)
    if args.action == "gate":
        return {"reasons": adoption_gate(
            signed=not args.unsigned, preview=args.preview,
            marketplace_ok=not args.marketplace_broken,
            tried_locally=args.tried,
            license_clear=not args.license_unclear)}
    if args.action == "cost":
        return cost_ledger(args.sessions, args.tokens,
                           args.price)
    raise ValueError("إجراء غير معروف: %s" % args.action)


def _human(result):
    if "saving_pct" in result:
        return "توفير الذاكرة: %.1f%%" % result["saving_pct"]
    if "reasons" in result:
        return ("بوابة الاعتماد: " + ("مقبول" if not result["reasons"]
                else "؛ ".join(result["reasons"])))
    return _json.dumps(result, ensure_ascii=False)


def register(subparsers):
    p = subparsers.add_parser(
        "rscode-kit",
        help="عدّة إعادة البناء والقياس الصادق أصلية "
             "(أنماط RSCode من الصفر): saving نسبة توفير "
             "ذاكرة، telemetry تدقيق تتبع، gate بوابة "
             "اعتماد محرر بديل، cost سجل تكلفة وكلاء "
             "بأسعار معلنة")
    p.add_argument("action",
                   choices=["saving", "telemetry", "gate", "cost"])
    p.add_argument("--baseline", type=float, default=0.0)
    p.add_argument("--candidate", type=float, default=0.0)
    p.add_argument("--telemetry", action="store_true")
    p.add_argument("--vendor", action="store_true")
    p.add_argument("--unsigned", action="store_true")
    p.add_argument("--preview", action="store_true")
    p.add_argument("--marketplace-broken", action="store_true")
    p.add_argument("--tried", action="store_true")
    p.add_argument("--license-unclear", action="store_true")
    p.add_argument("--sessions", type=int, default=1)
    p.add_argument("--tokens", type=float, default=0.0)
    p.add_argument("--price", type=float, default=0.0)
    return p
