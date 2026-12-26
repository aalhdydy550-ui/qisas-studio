#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""تشخيص انحدار قناة بعد انفجار — 2026-12-26، من الصفر.

مناسبة: منشور مجموعة فيسبوك 26 ديسمبر 2026 (المستشار
ناصر عبد الملاك): قناة فُتحت منتصف نوفمبر، 7.5 مليون
مشاهدة في شهر و2,425 مشتركًا ودخول ربح المستوى الأول،
ثم «نامت» أسبوعين بمشاهدات يومية لا تزيد عن 5,000،
ويسأل ما الحل. تعليقاته الستة المقروءة: تحليل الفيديوهات
عالية الريتش وتكرار مواضيعها، تحليل الاحتفاظ ومتوسط مدة
المشاهدة ونقطة الخروج، شورتات عن موضوع الطويلة تدخل
الناس منها للطويل، وتخمين «يوتيوب يغيّر السياسات» بلا
دليل، ومحتواه فيديوهات قانونية مصوّرة بنفسه.

لا أداة مروَّج لها في المنشور. المفيد المبني من الصفر:
انحدار ما بعد الانفجار يُشخَّص بالأرقام لا بالتخمين —
قمة الانفجار ليست خط الأساس، ومصدر الترافيك الذي سقط
يُسمّى، ونقطة خروج الاحتفاظ تُقاس، ومواضيع الفائزين
تُكرَّر بتنويع، والشورت قمع للطويل برابط مرتبط، وادعاء
السياسة بلا إشعار/مخالفة «لم أتحقق». الناقص «غير متاح»
لا صفر. صوت عمر الأصلي المطابق حرفيًا وحده دائمًا.
"""
import math

DECLINE_TRIGGER_PCT = -30.0
SPIKE_RATIO = 5.0
CLIFF_DROP_PCT = 15.0


def _num(v):
    return type(v) in (int, float) and not isinstance(v, bool) \
        and math.isfinite(v)


def decline_audit(peak_daily_views, current_daily_views,
                  baseline_daily_views=None):
    """القمة ليست أساسًا: الانحدار يُقاس من الأساس لا الانفجار."""
    if not _num(peak_daily_views) or peak_daily_views <= 0 \
            or not _num(current_daily_views) \
            or current_daily_views < 0:
        return {"ok": False, "verdict": "unavailable",
                "detail_ar": "غير متاح: أرقام يومية ناقصة"}
    vs_peak = round(100.0 * (current_daily_views
                             - peak_daily_views)
                    / peak_daily_views, 1)
    out = {"ok": True, "vs_peak_pct": vs_peak,
           "spike_ratio": None, "vs_baseline_pct": None}
    if _num(baseline_daily_views) and baseline_daily_views > 0:
        out["spike_ratio"] = round(
            peak_daily_views / baseline_daily_views, 2)
        out["vs_baseline_pct"] = round(
            100.0 * (current_daily_views - baseline_daily_views)
            / baseline_daily_views, 1)
    if out["spike_ratio"] is not None \
            and out["spike_ratio"] >= SPIKE_RATIO \
            and out["vs_baseline_pct"] > DECLINE_TRIGGER_PCT:
        out["verdict"] = "spike_regression"
        out["detail_ar"] = ("رجوع من انفجار لا انهيار: الحالي "
                            "قرب الأساس والقمة كانت استثناءً")
    elif (out["vs_baseline_pct"] is not None
          and out["vs_baseline_pct"] <= DECLINE_TRIGGER_PCT) \
            or (out["vs_baseline_pct"] is None
                and vs_peak <= DECLINE_TRIGGER_PCT):
        out["verdict"] = "real_decline"
        out["detail_ar"] = ("انحدار حقيقي يستحق تشخيص مصدر "
                            "واحتفاظ، لا انتظارًا")
    else:
        out["verdict"] = "stable"
        out["detail_ar"] = "لا انحدار فوق العتبة"
    return out


def traffic_source_split(before, after):
    """أي مصدر سقط؟ تصفح/مقترح/بحث/شورتس كلٌّ بتشخيصه."""
    if not isinstance(before, dict) or not isinstance(after, dict) \
            or not before:
        return {"ok": False, "detail_ar": "غير متاح: مصادر ناقصة"}
    rows = {}
    for src, b in before.items():
        a = after.get(src)
        if not _num(b) or b < 0 or not _num(a) or a < 0:
            rows[src] = {"change_pct": None,
                         "detail_ar": "غير متاح"}
            continue
        rows[src] = {
            "change_pct": round(100.0 * (a - b) / b, 1)
            if b > 0 else None}
    measured = {s: r["change_pct"] for s, r in rows.items()
                if r["change_pct"] is not None}
    worst = min(measured, key=measured.get) if measured else None
    return {"ok": bool(measured), "sources": rows,
            "worst_source": worst,
            "detail_ar": ("أشد سقوط: %s (%s%%) — الإصلاح يبدأ "
                          "منه لا من الكل"
                          % (worst, measured[worst]))
            if worst else "غير متاح"}


def retention_cliff(curve):
    """أول هاوية احتفاظ: ثانية الخروج الجماعي تُصلح لا تُخمّن."""
    if not isinstance(curve, (list, tuple)) or len(curve) < 2:
        return {"ok": False, "detail_ar": "غير متاح: منحنى ناقص"}
    pts = []
    for p in curve:
        if not isinstance(p, (list, tuple)) or len(p) != 2 \
                or not _num(p[0]) or not _num(p[1]):
            return {"ok": False,
                    "detail_ar": "غير متاح: نقطة منحنى فاسدة"}
        pts.append((float(p[0]), float(p[1])))
    pts.sort()
    worst = None
    for (t0, r0), (t1, r1) in zip(pts, pts[1:]):
        drop = r0 - r1
        if worst is None or drop > worst[2]:
            worst = (t0, t1, drop)
    t0, t1, drop = worst
    return {"ok": True, "cliff_from_s": t0, "cliff_to_s": t1,
            "drop_pct": round(drop, 1),
            "is_cliff": drop >= CLIFF_DROP_PCT,
            "detail_ar": ("خروج جماعي بين ثانية %s و%s "
                          "(−%s نقطة): أصلح تلك العبارة/القطع"
                          % (t0, t1, round(drop, 1)))
            if drop >= CLIFF_DROP_PCT else
            "لا هاوية فوق العتبة؛ الخروج متدرج"}


def winner_replication(videos, top_n=3):
    """مواضيع الفائزين تُكرَّر بتنويع، والخاسر لا يُعاد بعناد."""
    if not isinstance(videos, (list, tuple)) or not videos:
        return {"ok": False, "detail_ar": "غير متاح: لا فيديوهات"}
    rows = []
    for v in videos:
        if not isinstance(v, dict) or not _num(v.get("views")) \
                or not v.get("topic"):
            continue
        rows.append(v)
    if len(rows) < 3:
        return {"ok": False,
                "detail_ar": "غير متاح: عيّنة أقل من 3 مقاسة"}
    rows.sort(key=lambda v: v["views"], reverse=True)
    views = sorted(v["views"] for v in rows)
    median = views[len(views) // 2] if len(views) % 2 else \
        (views[len(views) // 2 - 1] + views[len(views) // 2]) / 2
    winners = [v for v in rows[:top_n]
               if median > 0 and v["views"] >= 2 * median]
    return {"ok": True, "median_views": median,
            "winner_topics": [v["topic"] for v in winners],
            "winner_ratio": [round(v["views"] / median, 2)
                             for v in winners] if median else [],
            "detail_ar": ("كرّر مواضيع الفائزين بتنويع مادي "
                          "(قصة جديدة لا إعادة رفع) ووثّق "
                          "الهوك/الاحتفاظ لكلٍّ")
            if winners else
            "لا فائز فوق ضعف الوسيط: المشكلة توزيع/هوك لا موضوع"}


def shorts_funnel_gate(short_topic, long_topic,
                       related_link_set, same_story=False):
    """شورت عن موضوع الطويلة قمعٌ لها، لا بديل عنها ولا نسخ."""
    issues = []
    if not short_topic or not long_topic:
        issues.append("topic_unnamed")
    elif short_topic.strip() != long_topic.strip():
        issues.append("topic_mismatch")
    if related_link_set is not True:
        issues.append("related_link_missing")
    if same_story:
        issues.append("same_story_repost")
    return {"ok": not issues, "issues": issues,
            "detail_ar": "قمع سليم: شورت بموضوع الطويلة ورابط "
                         "مرتبط وقصة مختلفة"
            if not issues else
            "قمع ناقص: %s" % "، ".join(issues)}


def policy_claim_gate(strike_notice=False, limited_ads=False,
                      reused_content_notice=False,
                      monetization_removed=False):
    """«السياسات تغيّرت» بلا إشعار تخمين، لا تشخيص."""
    evidence = [name for name, flag in (
        ("strike", strike_notice),
        ("limited_ads", limited_ads),
        ("reused_content", reused_content_notice),
        ("monetization_removed", monetization_removed))
        if flag is True]
    if evidence:
        return {"ok": True, "evidence": evidence,
                "detail_ar": "دليل سياسة فعلي: %s — عالجه "
                             "بمساره الرسمي" % "، ".join(evidence)}
    return {"ok": False, "evidence": [],
            "detail_ar": "لم أتحقق: لا إشعار مخالفة/إعلانات "
                         "محدودة/محتوى معاد، فلا يُبنى قرار "
                         "على تخمين سياسة"}


def plan_channel_decline_patterns(cfg=None):
    """خطة خطنا بأرقام 26 ديسمبر المقاسة، بلا شبكة."""
    audit = decline_audit(peak_daily_views=None,
                          current_daily_views=None)
    return {
        "paid": False, "network": False, "ok": True,
        "gates": ["decline_audit", "traffic_source_split",
                  "retention_cliff", "winner_replication",
                  "shorts_funnel_gate", "policy_claim_gate"],
        "detail_ar": (
            "تشخيص انحدار: قمة الانفجار ليست أساسًا، مصدر "
            "السقوط يُسمّى، هاوية الاحتفاظ تُقاس، مواضيع "
            "الفائزين تُكرَّر بتنويع، الشورت قمع للطويلة "
            "برابط مرتبط، وتخمين السياسة بلا إشعار «لم "
            "أتحقق»؛ عندنا فيسبوك −67%% ويوتيوب وسيط 21 "
            "واحتفاظ 8.02%% فالتشخيص هوك/مصدر لا سياسة "
            "(%s)" % audit["detail_ar"]),
    }
