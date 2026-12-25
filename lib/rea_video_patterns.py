#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""أنماط تفكيك فيديو مرجعي لقطة بلقطة — 2026-12-25، من الصفر.

من منشور عن rea-video (تفكيك أي فيديو: مصوّر/مولّد/مبني
بالكود، تقرير + VIDEO.md طبقي، خطة إعادة إنتاج). الأنماط
النافعة مبنية هنا بلا تثبيت الأداة ولا نسخ كودها: فصل
المشاهَد عن المستنتَج، ملخص طبقي يوفر التوكنز، خطة إعادة
بأصولنا وحقوقنا، وبرومبت عكسي مسودة موسومة استنتاجًا لا
أصلًا. بلا شبكة وبلا أمر جديد، وفشلها لا يعطّل النشر.
"""

SHOT_KINDS = ("filmed", "ai", "3d", "code", "screen", "unknown")
REMAKE_ROUTES = ("code", "ai", "film", "ours")


def shot_record(start, end, kind, observed, inferred=None,
                confidence=None):
    """لقطة واحدة: مشاهَد منفصل عن مستنتَج، ونوع بثقة."""
    if type(start) not in (int, float) or type(end) not in (int, float):
        return {"ok": False, "reason": "bad_times"}
    if end <= start or start < 0:
        return {"ok": False, "reason": "bad_range"}
    if kind not in SHOT_KINDS:
        return {"ok": False, "reason": "bad_kind"}
    if not observed or not str(observed).strip():
        return {"ok": False, "reason": "observed_required"}
    if kind != "unknown" and confidence is None:
        return {"ok": False, "reason": "confidence_required",
                "detail_ar": "حكم نوع اللقطة بلا ثقة معلنة "
                             "يُقدَّم تخمينًا كحقيقة"}
    if confidence is not None and not 0 <= confidence <= 1:
        return {"ok": False, "reason": "bad_confidence"}
    return {"ok": True, "start": float(start), "end": float(end),
            "duration": round(float(end - start), 3),
            "kind": kind, "observed": str(observed).strip(),
            "inferred": (str(inferred).strip() if inferred else None),
            "confidence": confidence}


def breakdown_audit(shots, duration):
    """تدقيق تفكيك: تغطية بلا فجوات/تداخل، وأول 10 ثوانٍ."""
    if not shots:
        return {"ok": False, "reason": "no_shots"}
    if type(duration) not in (int, float) or duration <= 0:
        return {"ok": False, "reason": "bad_duration"}
    ordered = sorted(shots, key=lambda s: s["start"])
    gaps, overlaps = [], []
    cursor = 0.0
    for s in ordered:
        if s["start"] > cursor + 0.05:
            gaps.append((round(cursor, 2), s["start"]))
        if s["start"] < cursor - 0.05:
            overlaps.append(s["start"])
        cursor = max(cursor, s["end"])
    if cursor < duration - 0.05:
        gaps.append((round(cursor, 2), float(duration)))
    first10 = [s for s in ordered if s["start"] < 10]
    holds = [s for s in first10 if s["duration"] > 3]
    kinds = {}
    for s in ordered:
        kinds[s["kind"]] = kinds.get(s["kind"], 0) + 1
    return {"ok": not gaps and not overlaps,
            "shots": len(ordered), "kinds": kinds,
            "gaps": gaps, "overlaps": overlaps,
            "first10_shots": len(first10),
            "first10_long_holds": len(holds),
            "avg_shot_seconds": round(duration / len(ordered), 2),
            "detail_ar": ("أول 10 ثوانٍ: %d لقطات، إمساكات "
                          "أطول من 3 ثوانٍ: %d"
                          % (len(first10), len(holds)))}


def layered_summary(shots, title, verdict):
    """ملخص طبقي: بطاقة قصيرة ثم خريطة ثم سطر لكل لقطة.

    القارئ (وكيل أو بشر) يقرأ الطبقة التي يحتاجها فقط بدل
    التفكيك الكامل — توفير توكنز بلا فقدان مرجع.
    """
    if not title or not verdict:
        return {"ok": False, "reason": "title_verdict_required"}
    ordered = sorted(shots, key=lambda s: s["start"])
    card = "%s — %s (%d لقطة)" % (title, verdict, len(ordered))
    timeline = ["%.1f-%.1f [%s] %s" % (s["start"], s["end"],
                                        s["kind"], s["observed"])
                for s in ordered]
    return {"ok": True, "card": card,
            "card_chars": len(card),
            "timeline": timeline,
            "full_chars": sum(len(t) for t in timeline),
            "detail_ar": "بطاقة %d حرفًا قبل خط زمني %d حرفًا"
                         % (len(card),
                            sum(len(t) for t in timeline))}


def remake_plan(shots, rights_confirmed, own_assets=True):
    """خطة إعادة بأصولنا: مسار لكل لقطة وحقوق قبل أي تقليد.

    لا إعادة استخدام لقطات/موسيقى/شخصيات/ملامح الغير؛
    البنية والإيقاع فقط، وبمواد نملك حقوقها وصوت عمر.
    """
    if not rights_confirmed:
        return {"ok": False, "reason": "rights_gate",
                "detail_ar": "لا خطة إعادة قبل تأكيد أن "
                             "المواد كلها بأصولنا وحقوقنا"}
    if not own_assets:
        return {"ok": False, "reason": "own_assets_required"}
    plan = []
    for s in sorted(shots, key=lambda x: x["start"]):
        route = {"code": "code", "screen": "code",
                 "ai": "ai", "3d": "ai",
                 "filmed": "ours", "unknown": "ours"}[s["kind"]]
        plan.append({"start": s["start"], "route": route,
                     "observed": s["observed"]})
    routes = {}
    for p in plan:
        routes[p["route"]] = routes.get(p["route"], 0) + 1
    return {"ok": True, "plan": plan, "routes": routes,
            "detail_ar": "إعادة بأصولنا وصوت عمر الأصلي؛ "
                         "بنية وإيقاع فقط لا مواد الغير"}


def reverse_prompt_draft(shot):
    """برومبت عكسي مسودة موسومة استنتاجًا لا برومبتًا أصليًا."""
    if shot.get("kind") not in ("ai", "3d"):
        return {"ok": False, "reason": "not_ai_shot"}
    draft = shot.get("inferred") or shot.get("observed")
    return {"ok": True, "draft": draft,
            "label_ar": "مسودة مستنتجة من المشاهَد، ليست "
                        "البرومبت الأصلي ولا تعيد اللقطة "
                        "بكسلًا ببكسل"}


def star_claim_audit(stars, dated_source):
    """عدد نجوم بلا مصدر مؤرخ ادعاء تسويقي لا حقيقة ثابتة."""
    if type(stars) not in (int, float) or stars < 0:
        return {"ok": False, "reason": "bad_stars"}
    if not dated_source:
        return {"ok": False, "reason": "undated_claim",
                "detail_ar": "«%s نجمة» بلا تاريخ مصدر: "
                             "لم أتحقق" % stars}
    return {"ok": True, "stars": stars, "source": dated_source}


def plan_rea_video_patterns(cfg=None):
    """خطة يومية: تفكيك مرجعي بلا تثبيت ولا تقليد مواد."""
    return {"paid": False, "network": False, "ok": True,
            "detail_ar": "تفكيك فيديو مرجعي: مشاهَد منفصل "
                         "عن مستنتَج، ملخص طبقي، إعادة "
                         "بأصولنا وصوت عمر فقط"}
