#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""تفكيك فيديو لقطة بلقطة — بطاقة طبقات وخطة إعادة صنع، قراءة فقط.

مسح JuneYaooo/rea-video (2026-12-13، Apache-2.0، ~18.8K نجمة):
هندسة عكسية لأي فيديو لقطة بلقطة — مصوَّر أم مولَّد بالذكاء أم
مبني بالكود — بمخرجين: تقرير للقارئ وبطاقة VIDEO.md طبقات للوكيل
(بطاقة صغيرة، نظرة عامة وخريطة، خط زمني بسطر لكل لقطة، ملف لكل
لقطة)، مع فصل صارم بين ما يُرى على الشاشة وما تستنتجه الأدوات،
وأدلة صلبة (وسوم AIGC في البيانات الوصفية، إيقاع الإطارات) تتغلب
على «يبدو كأنه»، وتعارض الأدلة يُعلَّم لمراجعة بصرية، وخطة إعادة
صنع تُجمِّع اللقطات حسب قدرة نموذج الهدف الفعلية.

عندنا أصلًا كشف قطع وإيقاع واقتراح إعادة بناء في lib/dna.py —
الناقص هو بطاقة الطبقات وحكم الإنتاج بالأدلة وتجميع خطة إعادة
الصنع ضمن سقفنا. أُعيد بناء الأنماط من الصفر هنا بلا نسخ كود:
- ``build_card`` بطاقة طبقات: مشاهَد (مدة/أبعاد/قطع/لقطات/كابشن)
  منفصل عن مستنتَج (حكم إنتاج لكل لقطة بثقة وأدلة)، وكل طبقة
  تعلن حجمها التقريبي بالحروف ليقرأ الوكيل ما يحتاجه فقط.
- ``classify_shot`` دليل صلب يغلب الانطباع، وتعارض = «يحتاج
  مراجعة بصرية» لا حسم مخترع؛ بلا دليل الحكم «غير محسوم».
- ``remake_plan`` تجميع لقطات في دفعات توليد ضمن سقف Veo Lite
  المعتمد (5 كليبات/يوم، 10 كريدت/كليب) مع بديل محلي، وبوابة
  حقوق: بنية وإيقاع فقط — لا إعادة استخدام لقطات/موسيقى/شبه
  الغير، وراوٍ رجل ونص أسفل الصورة و50–60 ثانية ثابتة.
"""
import os

PRODUCTION_KINDS = ("مصوَّر", "مولَّد بالذكاء", "مبني بالكود",
                    "أفاتار", "ثلاثي الأبعاد/رسوم", "تسجيل شاشة",
                    "غير محسوم")

# أدلة صلبة: وسم بيانات وصفية أو قياس آلي — تغلب أي انطباع بصري.
HARD_EVIDENCE = {
    "aigc_tag": "مولَّد بالذكاء",
    "own_manifest": "مبني بالكود",
    "screen_capture_ui": "تسجيل شاشة",
    "camera_sensor_noise": "مصوَّر",
}
# انطباعات بصرية: تلميح فقط، لا تحسم وحدها.
SOFT_EVIDENCE = {
    "fake_text": "مولَّد بالذكاء",
    "extra_fingers": "مولَّد بالذكاء",
    "flat_plane_motion": "مبني بالكود",
    "kinetic_type": "مبني بالكود",
    "lip_sync_avatar": "أفاتار",
    "natural_light": "مصوَّر",
    "handheld_shake": "مصوَّر",
}

VEO_LITE_CLIPS_PER_DAY = 5
VEO_LITE_CREDITS_PER_CLIP = 10


class BreakdownError(Exception):
    pass


def classify_shot(evidence):
    """حكم إنتاج لقطة من أدلة معلنة — لا حسم بلا دليل.

    evidence: قائمة مفاتيح من HARD_EVIDENCE/SOFT_EVIDENCE.
    دليل صلب واحد يحسم؛ صلبان متعارضان = مراجعة بصرية؛ انطباعات
    متفقة = ترجيح بثقة منخفضة؛ لا شيء = غير محسوم.
    """
    if not isinstance(evidence, (list, tuple)):
        raise BreakdownError("الأدلة قائمة مفاتيح نصية")
    unknown = [e for e in evidence
               if e not in HARD_EVIDENCE and e not in SOFT_EVIDENCE]
    if unknown:
        raise BreakdownError(
            "دليل غير معروف: %s — المعروف: %s"
            % (", ".join(map(str, unknown)),
               ", ".join(sorted(HARD_EVIDENCE) + sorted(SOFT_EVIDENCE))))
    hard = {HARD_EVIDENCE[e] for e in evidence if e in HARD_EVIDENCE}
    soft = {SOFT_EVIDENCE[e] for e in evidence if e in SOFT_EVIDENCE}
    if len(hard) > 1:
        return {"kind": "غير محسوم", "confidence": "تعارض",
                "needs_visual_review": True,
                "reason": "أدلة صلبة متعارضة: %s — راجع بصريًا"
                          % "، ".join(sorted(hard))}
    if hard:
        kind = next(iter(hard))
        conflict = bool(soft - hard)
        return {"kind": kind,
                "confidence": "عالية" if not conflict else "متوسطة",
                "needs_visual_review": conflict,
                "reason": "دليل صلب يحسم"
                          + (" وانطباع مخالف يُراجَع" if conflict else "")}
    if len(soft) == 1:
        return {"kind": next(iter(soft)), "confidence": "منخفضة",
                "needs_visual_review": True,
                "reason": "انطباع بصري فقط — لا يحسم وحده"}
    if soft:
        return {"kind": "غير محسوم", "confidence": "تعارض",
                "needs_visual_review": True,
                "reason": "انطباعات متعارضة: %s" % "، ".join(sorted(soft))}
    return {"kind": "غير محسوم", "confidence": "لا دليل",
            "needs_visual_review": True,
            "reason": "لا دليل معلن — افحص اليدين والنص والفيزياء"}


def shot_timeline(cuts, duration):
    """خط زمني بسطر لكل لقطة من أزمنة القطع والمدة."""
    if duration is None or duration <= 0:
        raise BreakdownError("مدة الفيديو يجب أن تكون موجبة")
    points = [0.0] + sorted(c for c in (cuts or []) if 0 < c < duration) \
        + [float(duration)]
    shots = []
    for i in range(len(points) - 1):
        shots.append({"n": i + 1, "start": round(points[i], 2),
                      "end": round(points[i + 1], 2),
                      "seconds": round(points[i + 1] - points[i], 2)})
    return shots


def build_card(probe, cuts, evidence_by_shot=None, captions=None,
               source=""):
    """بطاقة طبقات: مشاهَد منفصل عن مستنتَج، وكل طبقة بحجمها."""
    if not isinstance(probe, dict) or not probe.get("duration"):
        raise BreakdownError("بيانات فحص ناقصة: المدة مطلوبة")
    duration = float(probe["duration"])
    shots = shot_timeline(cuts, duration)
    evidence_by_shot = evidence_by_shot or {}
    inferred = []
    for shot in shots:
        ev = evidence_by_shot.get(shot["n"]) or \
            evidence_by_shot.get(str(shot["n"])) or []
        verdict = classify_shot(ev)
        inferred.append(dict(shot, evidence=list(ev), **verdict))
    observed = {
        "duration_seconds": round(duration, 1),
        "width": probe.get("width"), "height": probe.get("height"),
        "has_audio": bool(probe.get("has_audio")),
        "shot_count": len(shots),
        "avg_shot_seconds": round(duration / len(shots), 2),
        "cuts_per_minute": round(len(cuts or []) * 60.0 / duration, 1),
        "captions": captions or {"present": False},
    }
    by_kind = {}
    for row in inferred:
        by_kind[row["kind"]] = by_kind.get(row["kind"], 0) + row["seconds"]
    overview = {
        "production_share_seconds": {k: round(v, 1)
                                     for k, v in sorted(by_kind.items())},
        "needs_visual_review": [r["n"] for r in inferred
                                if r["needs_visual_review"]],
        "note": "المشاهَد قياس آلي؛ المستنتَج حكم أدلة معلنة فقط — "
                "غير المحسوم لا يُقدَّم كحقيقة",
    }
    card = {"source": source, "observed": observed,
            "overview": overview, "timeline": inferred}
    card["layers"] = [
        {"name": "بطاقة", "chars": len(str(observed))},
        {"name": "نظرة عامة", "chars": len(str(overview))},
        {"name": "خط زمني", "chars": len(str(inferred))},
    ]
    return card


def card_from_video(video, evidence_by_shot=None):
    """بطاقة حية من ملف: فحص + كشف قطع قائم في dna."""
    from lib import check as check_lib
    from lib import dna as dna_lib
    video = os.path.abspath(os.path.expanduser(str(video)))
    if not os.path.isfile(video):
        raise BreakdownError("ملف الفيديو غير موجود: %s" % video)
    try:
        probe = check_lib.probe(video)
        cuts = dna_lib.detect_cuts(video)["cuts"]
    except Exception as e:  # أخطاء الفحص/القطع عربية أصلًا
        raise BreakdownError(str(e))
    return build_card(probe, cuts, evidence_by_shot,
                      source=os.path.basename(video))


def remake_plan(shots, target_seconds=55, clips_per_day=None,
                rights_declared=False):
    """خطة إعادة صنع: دفعات ضمن سقف Veo Lite وبوابة حقوق.

    shots: عدد اللقطات أو قائمة لقطات. البنية والإيقاع فقط —
    بلا إعلان حقوق لا خطة تنفيذ، والبديل المحلي دائمًا حاضر.
    """
    n = shots if isinstance(shots, int) else len(shots or [])
    if n <= 0:
        raise BreakdownError("عدد اللقطات يجب أن يكون موجبًا")
    if not (50 <= target_seconds <= 60):
        raise BreakdownError(
            "هدفنا 50–60 ثانية — %s خارج الصيغة المعتمدة" % target_seconds)
    cap = clips_per_day or VEO_LITE_CLIPS_PER_DAY
    if cap <= 0:
        raise BreakdownError("سقف الكليبات اليومي يجب أن يكون موجبًا")
    days = -(-n // cap)
    plan = {
        "shots": n, "target_seconds": target_seconds,
        "avg_shot_seconds": round(target_seconds / n, 2),
        "veo_lite": {"clips_per_day": cap,
                     "credits_per_clip": VEO_LITE_CREDITS_PER_CLIP,
                     "days_needed": days,
                     "total_credits": n * VEO_LITE_CREDITS_PER_CLIP},
        "local_fallback": "مشاهد إجرائية محلية + صور ثابتة بحركة "
                          "عند نفاد الحصة — لا توقف للنشر اليومي",
        "format_rules": ["راوٍ رجل دائمًا",
                         "نص أسفل الصورة فقط متزامن عبارة بعبارة",
                         "الكابشن وأول تعليق يبدآن بالعنوان/العبرة — بلا صيغة "
                         "خيارات مرقمة (محذوفة 2026-12-17)",
                         "شعار الصفحة في كل فيديو"],
        "rights_gate": {
            "declared": bool(rights_declared),
            "rule": "بنية وإيقاع وتقنية فقط — لا إعادة استخدام لقطات "
                    "أو موسيقى أو شخصيات أو شبه الغير، ووسم محتوى "
                    "الذكاء حسب قواعد المنصة"},
    }
    plan["executable"] = bool(rights_declared)
    if not rights_declared:
        plan["blocked_reason"] = ("أعلن أن المواد المعاد صنعها بحقوقك "
                                  "(--rights) قبل التنفيذ")
    return plan
