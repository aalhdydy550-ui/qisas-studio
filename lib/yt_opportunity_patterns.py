#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""أنماط فرصة كلمة يوتيوب شفافة — 2026-12-26، من الصفر.

منشور 25 ديسمبر 2026 عن إضافة «YT Search Vulnerability
Analyzer»: الإضافة موجودة كبطاقة في Chrome Web Store
بتقييم ظاهر 5.0 ووصف «بيانات فورية»، لكن صفحتها
المباشرة غير مفهرسة فعدد المستخدمين والمراجعات
والصلاحيات والنسخة لم أتحقق منها، ولا معادلة معلنة
لدرجة «الثغرة». يوتيوب لا ينشر حجم بحث الكلمات في
API رسمي؛ أي حجم بحث خارجي تقدير/نموذج لا حقيقة.

الحد الفاصل: لا تثبيت إضافة، لا كشط يوتيوب، لا رقم
بلا مصدر، لا تعليق طُعم. المفيد: درجة فرصة قابلة
لإعادة الحساب بمدخلات مسمّاة ومصدر كل مدخل من
API رسمي أو أرقام قناتنا، فصل الطلب عن المنافسة عن
ملاءمة القناة، عيّنة دنيا، وناقص = «غير متاح» لا صفر.
"""
import math
import statistics

MIN_SAMPLE = 5
ALLOWED_SOURCES = ("youtube_data_api", "own_analytics",
                   "manual_official_ui")
NICHE_TERMS = ("قصة", "قصص", "حكاية", "عبرة", "رواية",
               "تراث", "دينية", "تاريخية", "واقعية")


def _num(v):
    return type(v) in (int, float) and not isinstance(v, bool)


def input_audit(keyword, sample, own_subs, own_median_views):
    """كل رقم بمصدر مشروع وعيّنة كافية أو لا درجة."""
    if not keyword or not str(keyword).strip():
        return {"ok": False, "reason": "keyword_required"}
    if not sample or len(sample) < MIN_SAMPLE:
        return {"ok": False, "reason": "sample_too_small",
                "sample": len(sample or []),
                "min_sample": MIN_SAMPLE,
                "detail_ar": "عيّنة أقل من %d: لا حكم" % MIN_SAMPLE}
    for i, row in enumerate(sample):
        if row.get("source") not in ALLOWED_SOURCES:
            return {"ok": False, "reason": "unsourced_input",
                    "row": i,
                    "detail_ar": "رقم بلا مصدر مشروع مرفوض"}
        for f in ("views", "age_days", "channel_subs"):
            if row.get(f) is not None and not _num(row[f]):
                return {"ok": False, "reason": "bad_number",
                        "row": i, "field": f}
    if not _num(own_subs) or own_subs <= 0:
        return {"ok": False, "reason": "own_subs_unavailable",
                "detail_ar": "مشتركو قناتنا غير متاح لا صفر"}
    if not _num(own_median_views) or own_median_views <= 0:
        return {"ok": False, "reason": "own_median_unavailable",
                "detail_ar": "وسيط مشاهداتنا غير متاح لا صفر"}
    return {"ok": True, "sample": len(sample),
            "sources": sorted({r["source"] for r in sample})}


def _median_present(sample, field):
    vals = [r[field] for r in sample if _num(r.get(field))]
    if len(vals) < MIN_SAMPLE:
        return None
    return statistics.median(vals)


def demand_component(sample, own_median_views):
    """طلب مقاس بوسيط مشاهدات المتصدرين مقابل وسيطنا.

    لا حجم بحث: يوتيوب لا ينشره. الدرجة 0-100 لوغاريتمية:
    وسيط مساوٍ لوسيطنا = 50، عشرة أضعاف = 100، عُشر = 0.
    """
    med = _median_present(sample, "views")
    if med is None or not _num(own_median_views) \
            or own_median_views <= 0:
        return {"available": False, "label_ar": "غير متاح"}
    ratio = max(med, 1) / own_median_views
    score = max(0.0, min(100.0, 50 + 50 * math.log10(ratio)))
    return {"available": True, "score": round(score, 1),
            "median_top_views": med,
            "own_median_views": own_median_views,
            "formula_ar": "50+50*log10(وسيط المتصدرين/وسيطنا)"}


def competition_component(keyword, sample, own_subs):
    """منافسة: تطابق عناوين وحجم قنوات وعمر المتصدرين.

    أخف منافسة = درجة أعلى. كل مكوّن فرعي معلن؛ غياب
    مكوّن يجعله غير متاح ويُعاد توزيع الوزن بصراحة.
    """
    kw = str(keyword).strip()
    titles = [str(r.get("title") or "") for r in sample]
    parts = {}
    if titles and all(titles):
        exact = sum(1 for t in titles if kw in t) / len(titles)
        parts["title_match"] = {
            "score": round(100 * (1 - exact), 1),
            "exact_share": round(exact, 3)}
    med_subs = _median_present(sample, "channel_subs")
    if med_subs is not None and _num(own_subs) and own_subs > 0:
        ratio = max(med_subs, 1) / own_subs
        parts["channel_size"] = {
            "score": round(max(0.0, min(
                100.0, 50 - 25 * math.log10(ratio))), 1),
            "median_channel_subs": med_subs,
            "own_subs": own_subs}
    med_age = _median_present(sample, "age_days")
    if med_age is not None:
        # متصدرون قدامى = باب مفتوح لمحتوى جديد
        parts["incumbent_age"] = {
            "score": round(max(0.0, min(
                100.0, med_age / 7.3)), 1),
            "median_age_days": med_age}
    if not parts:
        return {"available": False, "label_ar": "غير متاح",
                "parts": {}}
    score = sum(p["score"] for p in parts.values()) / len(parts)
    return {"available": True, "score": round(score, 1),
            "parts": parts,
            "formula_ar": "متوسط مكوّنات معلنة متاحة فقط"}


def channel_fit(keyword, niche_terms=NICHE_TERMS):
    """ملاءمة نيتش القصص: كلمة خارجه تحذير لا درجة صفر."""
    kw = str(keyword or "")
    hits = [t for t in niche_terms if t in kw]
    if hits:
        return {"available": True, "score": 100.0,
                "matched": hits, "warning_ar": None}
    return {"available": True, "score": 0.0, "matched": [],
            "warning_ar": "كلمة خارج نيتش القصص الظاهر؛ "
                          "تحقق أنها تصف قصة/عبرة فعلًا"}


def opportunity(keyword, sample, own_subs, own_median_views,
                niche_terms=NICHE_TERMS):
    """درجة فرصة مفصولة: طلب 40% ومنافسة 40% وملاءمة 20%.

    مكوّن غير متاح لا يُحسب صفرًا: تُعلن الدرجة جزئية
    بأوزانها الفعلية أو تُرفض إن غاب الطلب والمنافسة معًا.
    """
    audit = input_audit(keyword, sample, own_subs,
                        own_median_views)
    if not audit["ok"]:
        return audit
    demand = demand_component(sample, own_median_views)
    comp = competition_component(keyword, sample, own_subs)
    fit = channel_fit(keyword, niche_terms)
    weighted = []
    if demand["available"]:
        weighted.append(("demand", demand["score"], 0.4))
    if comp["available"]:
        weighted.append(("competition", comp["score"], 0.4))
    if not weighted:
        return {"ok": False, "reason": "no_measurable_component",
                "detail_ar": "طلب ومنافسة غير متاحين: لا درجة"}
    weighted.append(("channel_fit", fit["score"], 0.2))
    total_w = sum(w for _, _, w in weighted)
    score = sum(s * w for _, s, w in weighted) / total_w
    partial = total_w < 1.0
    verdict = ("فرصة قوية" if score >= 70 else
               "فرصة معقولة" if score >= 50 else
               "منافسة صعبة أو طلب ضعيف")
    return {"ok": True, "keyword": str(keyword).strip(),
            "score": round(score, 1), "partial": partial,
            "weights_used": {n: w for n, _, w in weighted},
            "demand": demand, "competition": comp, "fit": fit,
            "verdict_ar": verdict,
            "note_ar": "لا حجم بحث هنا؛ الطلب وسيط مشاهدات "
                       "متصدرين بمصدره"}


def e7_hook_link(keyword, hook, caption, title, description,
                 actor_named, shock_verb, stakes_named):
    """ربط E7 وبند 38: كلمة واحدة أربع طبقات وهوك مكتمل."""
    kw = str(keyword or "").strip()
    layers = {"hook": hook, "caption": caption,
              "title": title, "description": description}
    present = [k for k, v in layers.items()
               if kw and kw in str(v or "")]
    missing = [k for k in layers if k not in present]
    hook_ok = bool(actor_named and shock_verb and stakes_named)
    return {"ok": not missing and hook_ok,
            "present_in": present, "missing_from": missing,
            "hook_gate_ok": hook_ok,
            "detail_ar": None if not missing and hook_ok else
            "كلمة ناقصة طبقة أو هوك بلا فاعل/فعل/رهان"}


def extension_claim_audit(rating, review_count, users,
                          formula_published, data_source_named):
    """تقييم بلا عدد مراجعات ومعادلة غائبة = ادعاء لا دليل."""
    issues = []
    if _num(rating) and not _num(review_count):
        issues.append("rating_without_review_count")
    if not _num(users):
        issues.append("users_unverified")
    if not formula_published:
        issues.append("opaque_score")
    if not data_source_named:
        issues.append("data_source_unnamed")
    return {"ok": not issues, "issues": issues,
            "verdict_ar": "قابل للاعتماد" if not issues else
            "ادعاء تسويقي لم أتحقق منه؛ لا تثبيت ولا اعتماد"}


def plan_yt_opportunity_patterns(cfg=None):
    """خطة يومية: فرصة كلمة شفافة قبل تجميد القصة."""
    return {"paid": False, "network": False, "ok": True,
            "detail_ar": "درجة فرصة كلمة بمدخلات مسمّاة "
                         "ومصدرها، طلب ومنافسة وملاءمة "
                         "مفصولة، ناقص غير متاح لا صفر، "
                         "وربط E7 وبند 38 قبل التجميد"}
