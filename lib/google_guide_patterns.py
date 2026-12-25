#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""أنماط دليل برومبتات رسمي — 2026-12-25، من الصفر.

منشور 24 ديسمبر 2026 عن «70 سرًا وبرومبتًا رسميًا من
Google» خلاصة 2026 في صفحة واحدة. التحقق: الدليل
حقيقي — مدونة Google AI نشرت 21 ديسمبر 2026 «70 من
أفيد نصائحنا وبرومبتاتنا في 2026» عبر Gemini وAI Mode
وAsk Maps وChrome وWorkspace. أمثلة المنشور مطابقة
للدليل: ملاحظات خام إلى سيرة ATS، ترجمة Meet عبر 63
لغة، ملء حتى 3,000 خلية Sheets بمصادر، Notebooks في
Gemini، تحويل برومبتات لSkills في Chrome، Auto Browse،
اسكتش يد إلى تطبيق Canvas، Gemma 4 مفتوح أوفلاين
(Apache-2.0، أبريل 2026)، Nano Banana 3 (8 ديسمبر
2026) بعلامة SynthID وC2PA، وكشف مولّد عبر SynthID
Detector. أرقام المنشور التسويقية (4 ملايين مشاهدة
و46 ألف حفظ في ساعات) بلا مصدر مؤرخ: لم أتحقق.
«الكتالوج السري» وصف منشور لا وصف Google، و«يختصر
نص شغلك» ادعاء بلا قياس.

الحد الفاصل عندنا: لا تعليق/متابعة لطلب رابط، لا أكواد
تعليقات، لا تسجيل/دفع باسمه، ولا صوت مولّد بديل عن
عمر. المفيد المشروع: استقبال دليل رسمي بمصدره وتاريخه
واستخراج ذي الصلة فقط، قالب برومبت بمكوّنات معلنة،
ملء جداول بمصدر لكل خلية، سياق مشروع محصور، مهارة
محفوظة مختبرة بضغطة، أتمتة تصفح ببوابة، وفحص مصدر
وسائط يفرّق بين وجود علامة وغيابها.
"""

RESERVED_ACTIONS = ("publish", "send", "buy", "login",
                    "password", "otp", "delete", "approve")


def guide_intake(source_url, published_date, official):
    """دليل بمصدر رسمي وتاريخ أو لا يُبنى عليه."""
    if not source_url or not str(source_url).startswith(
            ("http://", "https://")):
        return {"ok": False, "reason": "source_required"}
    if not published_date:
        return {"ok": False, "reason": "undated_guide",
                "detail_ar": "دليل بلا تاريخ نشر: لم أتحقق"}
    if not official:
        return {"ok": False, "reason": "not_official",
                "detail_ar": "وصف وسيط لا مصدر رسمي؛ "
                             "يُقرأ ادعاءً لا مرجعًا"}
    return {"ok": True, "source_url": str(source_url),
            "published_date": str(published_date),
            "label_ar": "دليل رسمي مؤرخ"}


def prompt_template(role, raw_input, target, constraints,
                    output_format):
    """قالب برومبت أصلي بمكوّنات معلنة لا نسخ جاهز.

    الدور والمدخل الخام والهدف والقيود وصيغة المخرج:
    غياب مكوّن يجعل الناتج تخمينًا.
    """
    parts = {"role": role, "raw_input": raw_input,
             "target": target, "constraints": constraints,
             "output_format": output_format}
    missing = [k for k, v in parts.items()
               if not v or not str(v).strip()]
    if missing:
        return {"ok": False, "reason": "missing_parts",
                "missing": missing}
    text = ("الدور: %s\nالمدخل الخام: %s\nالهدف: %s\n"
            "القيود: %s\nصيغة المخرج: %s"
            % (role, raw_input, target, constraints,
               output_format))
    return {"ok": True, "template_ar": text,
            "parts": sorted(parts)}


def cited_fill_gate(cells, cited_cells, limit=3000):
    """ملء جدول بمصدر قابل للنقر لكل خلية أو لا اعتماد."""
    if type(cells) not in (int, float) or cells <= 0:
        return {"ok": False, "reason": "bad_cells"}
    if cells > limit:
        return {"ok": False, "reason": "over_limit",
                "detail_ar": "فوق حد الطلب الواحد؛ يُقسَّم"}
    if cited_cells < cells:
        return {"ok": False, "reason": "uncited_cells",
                "uncited": cells - cited_cells,
                "detail_ar": "خلية بلا مصدر ادعاء لا معلومة"}
    return {"ok": True, "cells": cells,
            "cited_cells": cited_cells}


def notebook_context(project, sources, has_secrets=False):
    """سياق مشروع محصور بمصادر مسماة وبلا أسرار."""
    if not project or not str(project).strip():
        return {"ok": False, "reason": "project_required"}
    if not sources:
        return {"ok": False, "reason": "sources_required"}
    if has_secrets:
        return {"ok": False, "reason": "secrets_in_context",
                "detail_ar": "أسرار لا تدخل سياق نموذج"}
    return {"ok": True, "project": str(project).strip(),
            "sources": list(sources),
            "scope_ar": "مشروع واحد بمصادره المسماة فقط"}


def saved_skill_gate(name, prompt, tested, actions=()):
    """برومبت محفوظ بضغطة: مختبر وبلا فعل محفوظ."""
    if not name or not prompt:
        return {"ok": False, "reason": "name_prompt_required"}
    if not tested:
        return {"ok": False, "reason": "untested_skill",
                "detail_ar": "مهارة بضغطة بلا اختبار سابق "
                             "أتمتة عمياء"}
    bad = [a for a in actions if a in RESERVED_ACTIONS]
    if bad:
        return {"ok": False, "reason": "reserved_action",
                "actions": bad,
                "detail_ar": "نشر/إرسال/شراء/دخول/موافقة "
                             "للمستخدم وحده حاضرًا"}
    return {"ok": True, "name": str(name),
            "one_click": True}


def auto_browse_gate(tasks, approval_present=False):
    """أتمتة تصفح: مقارنة وقراءة، وفعل محفوظ بموافقة."""
    if not tasks:
        return {"ok": False, "reason": "tasks_required"}
    bad = [t for t in tasks if t in RESERVED_ACTIONS]
    if bad and not approval_present:
        return {"ok": False, "reason": "approval_required",
                "actions": bad}
    return {"ok": True, "tasks": list(tasks),
            "read_only": not bad}


def provenance_check(synthid_found, c2pa_found):
    """فحص مصدر وسائط: وجود علامة دليل، غيابها لا براءة.

    SynthID/C2PA يثبتان تدخل أداة مشاركة؛ غيابهما قد
    يعني أداة أخرى أو تجريد بيانات، لا صناعة بشرية.
    """
    if synthid_found or c2pa_found:
        return {"ok": True, "verdict": "ai_tool_involved",
                "detail_ar": "علامة موجودة: أداة ذكاء "
                             "اصطناعي مشاركة تدخلت"}
    return {"ok": True, "verdict": "inconclusive",
            "detail_ar": "لا علامة: غير حاسم، لا يعني "
                         "صناعة بشرية"}


def scam_message_gate(sender_known, has_link,
                      verified_official_channel=False):
    """رسالة مشبوهة: تحقق بقناة رسمية مستقلة لا بالرابط."""
    if has_link and not verified_official_channel:
        return {"ok": False, "reason": "verify_first",
                "detail_ar": "لا نقر رابط رسالة؛ التحقق "
                             "من القناة الرسمية المستقلة"}
    if not sender_known and not verified_official_channel:
        return {"ok": False, "reason": "unknown_sender"}
    return {"ok": True, "action_ar": "متابعة بعد تحقق"}


def sketch_spec_gate(functions, data_sources=()):
    """اسكتش إلى تطبيق: وظائف معدودة قبل أي بناء."""
    if not functions:
        return {"ok": False, "reason": "functions_required",
                "detail_ar": "رسم بلا وظائف معدودة موجز ناقص"}
    return {"ok": True, "functions": list(functions),
            "data_sources": list(data_sources),
            "next_ar": "نموذج أولي ثم اختبار وظيفة وظيفة"}


def claim_audit(views, saves, dated_source):
    """أرقام انتشار منشور بمصدر مؤرخ أو لم أتحقق."""
    if not dated_source:
        return {"ok": False, "reason": "undated_claim",
                "detail_ar": "مشاهدات/حفظ بلا مصدر مؤرخ: "
                             "لم أتحقق"}
    return {"ok": True, "views": views, "saves": saves}


def plan_google_guide_patterns(cfg=None):
    """خطة يومية: دليل رسمي مؤرخ وبرومبت بمكوّنات."""
    return {"paid": False, "network": False, "ok": True,
            "detail_ar": "دليل رسمي بمصدره وتاريخه، قالب "
                         "برومبت بمكوّنات معلنة، ملء بمصدر "
                         "لكل خلية، وفحص مصدر وسائط غياب "
                         "علامته غير حاسم"}
