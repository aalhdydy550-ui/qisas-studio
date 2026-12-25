#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""أنماط كتالوج فيديو كود وبرومبتات — 2026-12-25، من الصفر.

رابط repodir لمستودع KinGao294/awesome-opus5-6-videos:
قائمة منتقاة متنامية «فيديوهات فايرال صُنعت بـClaude
Opus 5.6 والبرومبتات خلفها» (README بأقسام Top cases
وMore cases وHourly additions، ومجلدات assets/videos
وdata وprompts).

التحقق (المستودع الأصلي على GitHub قُرئ 25 ديسمبر
2026): حقيقي MIT، أُنشئ 22 ديسمبر 2026، 188 نجمة
و19 fork و20 التزامًا وقت القراءة، بلا إصدارات. هو
كتالوج تجميع لا أداة: لا كود تشغيل يُثبَّت، وقيمته
في النسب (رابط منشور الصانع) والبرومبت حين يشاركه.
النموذج لا يولّد فيديو كنموذج نص-لفيديو؛ يكتب كودًا
يبني مشهدًا ثلاثي الأبعاد/حركة ويرندر إطاراته، فالمسار
«فيديو بالكود» لا توليد مباشر. «فايرال» وصف جامع
القائمة لا قياس: أرقام مشاهدات كل حالة بمصدرها
المؤرخ وإلا «لم أتحقق»، وترخيص MIT على بيانات
الكتالوج لا ينقل حقوق وسائط الصناع ومنشوراتهم.
صفحة repodir نفسها لم تُستخرج نصًا في هذه الجولة
فوصفها من المستودع الأصلي.

الحد الفاصل عندنا: لا نسخ برومبتات/وسائط الغير ولا
إعادة رفعها، ولا حساب/مفتاح مدفوع بلا موافقة مبلغ،
والمشاهد الداعمة بالكود أسفل الصورة فقط (بند 56)
وصوت عمر الأصلي وحده. المفيد المشروع: سجل كتالوج
بنسب وحقوق منفصلة، موجز فيديو كود بحقائق مقفلة
ولقطات موقوتة وإطار أول صورة مصغرة، صورة ثابتة لكل
لقطة تُعتمد قبل الرندر الكامل، وحلقة أضعف ثلاث نقاط
تُصلح قبل النشر.
"""

PROMPT_KINDS = ("verbatim", "reconstructed", "none")


def catalog_entry(creator, source_url, prompt_kind="none",
                  model_claim=None, views=None,
                  views_date=None):
    """سجل حالة كتالوج: نسب كامل أو لا سجل.

    البرومبت الحرفي من الصانع غير المعاد بناؤه من
    المشاهدة؛ الخلط بينهما تقديم استنتاج كأصل.
    """
    if not creator or not str(creator).strip():
        return {"ok": False, "reason": "creator_required"}
    if not source_url or not str(source_url).startswith(
            ("http://", "https://")):
        return {"ok": False, "reason": "source_required",
                "detail_ar": "حالة بلا رابط منشور الصانع "
                             "الأصلي نسب ناقص"}
    if prompt_kind not in PROMPT_KINDS:
        return {"ok": False, "reason": "bad_prompt_kind"}
    if views is not None and not views_date:
        return {"ok": False, "reason": "undated_views",
                "detail_ar": "رقم مشاهدات بلا تاريخ مصدر: "
                             "لم أتحقق"}
    return {"ok": True, "creator": str(creator).strip(),
            "source_url": str(source_url),
            "prompt_kind": prompt_kind,
            "prompt_label_ar": {
                "verbatim": "برومبت الصانع حرفيًا",
                "reconstructed": "برومبت معاد بناؤه — "
                                 "استنتاج لا أصل",
                "none": "لا برومبت منشور"}[prompt_kind],
            "model_claim": model_claim,
            "views": views, "views_date": views_date}


def viral_claim_audit(views, dated_source, threshold=100000):
    """«فايرال» برقم مؤرخ وعتبة معلنة أو لا تُقال."""
    if views is None or not dated_source:
        return {"ok": False, "reason": "undated_claim",
                "detail_ar": "«فايرال» بلا رقم مشاهدات "
                             "مؤرخ المصدر: لم أتحقق"}
    return {"ok": True, "views": views,
            "viral": views >= threshold,
            "threshold": threshold, "source": dated_source}


def rights_scope(license_name, media_rights_confirmed=False):
    """ترخيص الكتالوج لا ينقل حقوق الوسائط.

    MIT على بيانات التجميع والبرومبتات المنشورة بإذن
    أصحابها شيء، وحق إعادة استخدام فيديو الصانع شيء
    آخر يحتاج تأكيدًا مستقلًا.
    """
    if not license_name:
        return {"ok": False, "reason": "license_unknown",
                "detail_ar": "لا ترخيص معلن: دراسة فقط "
                             "بلا أي إعادة استخدام"}
    return {"ok": True, "license": license_name,
            "metadata_reuse": True,
            "media_reuse": bool(media_rights_confirmed),
            "detail_ar": ("بيانات الكتالوج بترخيصها، "
                          "والوسائط لأصحابها ما لم "
                          "تتأكد حقوقها مستقلًا")}


def code_video_brief(facts, shots, duration, aspect="9:16"):
    """موجز فيديو بالكود: حقائق مقفلة ولقطات موقوتة.

    الحقائق (نص/أرقام/ألوان/شعار) لا تُخترع ولا تُعاد
    صياغتها، واللقطات تغطي المدة بلا فجوة، والإطار
    الأول يعمل صورة مصغرة مقروءة على الهاتف.
    """
    if not facts:
        return {"ok": False, "reason": "facts_required",
                "detail_ar": "موجز بلا حقائق مقفلة يترك "
                             "النموذج يخترع النص والأرقام"}
    if type(duration) not in (int, float) or duration <= 0:
        return {"ok": False, "reason": "bad_duration"}
    if not shots:
        return {"ok": False, "reason": "no_shots"}
    ordered = sorted(shots, key=lambda s: s[0])
    cursor = 0.0
    for start, end, desc in ordered:
        if end <= start or not str(desc).strip():
            return {"ok": False, "reason": "bad_shot"}
        if start > cursor + 0.05 or start < cursor - 0.05:
            return {"ok": False, "reason": "shot_gap",
                    "detail_ar": "فجوة/تداخل عند %.1fث"
                                 % start}
        cursor = end
    if cursor < duration - 0.05:
        return {"ok": False, "reason": "short_coverage"}
    return {"ok": True, "facts": list(facts),
            "shots": [{"start": s, "end": e, "desc": d}
                      for s, e, d in ordered],
            "duration": float(duration), "aspect": aspect,
            "first_frame_rule_ar": "الإطار الأول مضاء "
            "ومتحرك ومقروء على الهاتف كصورة مصغرة",
            "detail_ar": "%d لقطات موقوتة تغطي %.0fث "
                         "و%d حقائق مقفلة"
                         % (len(ordered), duration,
                            len(facts))}


def still_gate(shots, approved_stills):
    """صورة ثابتة معتمدة لكل لقطة قبل الرندر الكامل.

    الرندر الكامل أغلى خطوة؛ اعتماد الثابت أولًا يوقف
    خطأ التكوين/النص قبل دفع ثمنه كاملًا.
    """
    total = len(shots)
    approved = len(set(approved_stills))
    if approved < total:
        return {"ok": False, "reason": "stills_pending",
                "approved": approved, "total": total,
                "detail_ar": "لا رندر كامل قبل اعتماد "
                             "صورة ثابتة لكل لقطة "
                             "(%d/%d)" % (approved, total)}
    return {"ok": True, "approved": approved,
            "total": total}


def weakest_fix_loop(issues):
    """أضعف ثلاث نقاط تُسمّى وتُصلح قبل النشر.

    قائمة أطول من ثلاث تُرتب بالأثر ويُعمل على رأسها؛
    «حسّن الجودة» بلا نقاط مسماة لا تُقاس.
    """
    named = [str(i).strip() for i in issues
             if str(i).strip()]
    if not named:
        return {"ok": False, "reason": "no_issues_named",
                "detail_ar": "سمِّ أضعف النقاط صراحة "
                             "بدل «حسّن الجودة»"}
    return {"ok": True, "fix_first": named[:3],
            "deferred": named[3:],
            "detail_ar": "تُصلح أضعف %d أولًا ثم يعاد "
                         "الفحص" % min(3, len(named))}


def hourly_dedupe(entries):
    """إضافات دورية بلا تكرار: مفتاحها رابط المصدر.

    الكتالوج المتنامي بالساعة يكرر الحالة نفسها بروابط
    مختلفة الشكل؛ التطبيع البسيط يمنع تضخمًا وهميًا.
    """
    seen, kept, dropped = set(), [], 0
    for e in entries:
        key = str(e.get("source_url", "")).strip(
        ).lower().rstrip("/")
        if not key or key in seen:
            dropped += 1
            continue
        seen.add(key)
        kept.append(e)
    return {"ok": True, "kept": kept,
            "kept_count": len(kept), "dropped": dropped}


def plan_opus_video_patterns(cfg=None):
    """خطة يومية: كتالوج بنسب وموجز كود بحقائق مقفلة."""
    return {"paid": False, "network": False, "ok": True,
            "detail_ar": "كتالوج فيديو كود: نسب وحقوق "
                         "منفصلة، حقائق مقفلة ولقطات "
                         "موقوتة، ثابت معتمد قبل الرندر، "
                         "وصوت عمر الأصلي وحده"}
