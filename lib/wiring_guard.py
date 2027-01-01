# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""حارس التوصيل وعقد خطوات اليومي — قراءة ملفات فقط، بلا شبكة.

عيبان تكررا فبُني لهما حارس دائم (2026-12-20):

1. وحدات ``lib`` جديدة تُبنى وتُختبر ولا تُوصَّل بأي كود إنتاجي،
   فتتراكم ميتة بصمت (وُثّقت 13 وحدة قديمة بلا مرجع خارج
   اختباراتها). القياس هنا وجد القديم 15 لا 13: الثلاث عشرة بلا
   أي ذكر إنتاجي، زائد ``smoke_report`` التي مدخلها اليدوي الوحيد
   تشغيلها كوحدة (``python -m``) ولا مستورد إنتاجي لها، و
   ``scene_motion`` الموثقة في AGENTS §11 غير موصولة باليومي
   عمدًا — فدخلتا القائمة بسببهما الصريح بدل إخفائهما. ووحدتان
   جديدتان في جولة 20 ديسمبر نفسها بلا مستورد إنتاجي بعد
   (``strict`` و``defect_ratchet``؛ لا أمر CLI جديد وتوصيلهما
   ببوابة ما قبل الدفع أو هجرة المستهلكين إليهما قرار المنسّق)
   فهما في القائمة حتى تُوصَّلا، وحينها يفرض الراتشت حذف
   بنديهما. أما هذا الحارس فموصول من ``lib/daily.py`` (مدقق
   شكل الخطوات وقت التشغيل) فليس في القائمة.
2. خطوات ``steps.*`` في ``lib/daily.py`` تُبنى بشكل لا يقرأه أي
   مستهلك (حادثة SFX: مفاتيح داخلية مختلفة عن المتوقع فإشارة
   صفر دائمًا). هذا الحارس يفحص المفتاح الخارجي: كل مفتاح
   مكتوب إما مذكور بالاسم في ``tests/test_daily*.py`` أو
   مستهلَك بالاسم في كود إنتاجي خارج ``daily.py``، وإما مسمّى في
   قائمة استثناء موثقة بالسبب. ويفحص شكل القيمة الداخلية
   بمخطط ``STEP_SHAPES``: كتابة حرفية بمفتاح داخلي خارج
   المخطط أو ناقصة مطلوبًا مشكلة، ومفتاح مكتوب بلا مخطط أو
   مخطط لمفتاح لم يعد يُكتب مشكلة (راتشت اتجاهين)، ومدقق
   ``validate_steps_shape`` وقت التشغيل يكشف النوع الخاطئ
   والمطلوب المفقود والمجهول في القيم المنتجة فعليًا.

الراتشت في الاتجاهين: ميت جديد خارج القائمة = فشل، ووحدة في
القائمة صارت موصولة (أو حُذفت) = فشل حتى تُحذف من القائمة،
فيضيق الاستثناء ولا يتسع بصمت. وبالمثل لمفاتيح الخطوات.

كيف يُكشف التوصيل (AST فقط، لا بحث نصي):
- ``import lib.X`` / ``from lib import X`` / ``from lib.X import``
  والاستيراد النسبي، والاستيراد المجرد ``import X`` إن كان X وحدة
  في ``lib`` وليس اسمًا في المكتبة القياسية (حتى لا يُحسب
  ``import queue`` القياسي توصيلًا لوحدة ``queue`` عندنا).
- سلسلة ثابتة تساوي تمامًا اسم الوحدة مؤهلًا بحزمة ``lib``
  (نمط التحميل الكسول ``_LazyModule`` في ``studio.py``)، وسلسلة
  ثابتة تساوي تمامًا اسم ملف الوحدة بامتداده (تحميل بالمسار أو
  تنفيذ بعملية فرعية، مثل ``heretic_local`` و``youtube_upload``).
  المطابقة تامة للسلسلة كلها، فذكر الاسم داخل docstring أو نص
  مساعدة لا يُحسب توصيلًا.
- الكود الإنتاجي = ``studio.py`` + ``lib/*.py`` الأخرى +
  ``scripts/*.py`` إن وجدت. الاستيراد الذاتي لا يُحسب،
  و``lib/__init__.py`` ليست وحدة مرشحة لكنها مستورد إنتاجي.

حدود صريحة (فحص محافظ، لا ادعاء فوق ما يُكشف):
- أسماء الوحدات المبنية ديناميكيًا (تجميع سلاسل أو f-string)
  لا تُكشف؛ لا يوجد منها في الشجرة الحالية وقت البناء.
- سلسلة ثابتة مطابقة تمامًا قد تكون نظريًا سجل توثيق لا تحميلًا؛
  في الشجرة الحالية كلها تحميل كسول أو بالمسار فعليًا، وقبولها
  يمنع إيجابيات كاذبة (وحدة موصولة تُسمى ميتة).
- تشغيل يدوي كوحدة أو من كرون/سكربت خارج جذر الاستوديو لا
  يُكشف ولا يُعدّ توصيلًا هنا.
- شكل القيمة الداخلية يُفحص بمخطط ``STEP_SHAPES`` ساكنًا على
  الكتابات الحرفية في ``daily.py`` (مفاتيح داخلية وكتابات
  متداخلة ``steps[k][inner]`` وعناصر ``append`` حرفية)،
  ووقت التشغيل بـ``validate_steps_shape`` على القيمة الكاملة
  أيًا كان منتجها. ما لا يُفحص: قيم المنتجين غير الحرفية
  ساكنًا (تغطيها بوابة وقت التشغيل في daily)، وما تحت مستوى
  العناصر المعلن في ``items`` (قوائم/قواميس أعمق نوعها فقط).
  المستهلك العام الذي يمر على كل القيم (``lib/runlog.py``
  يقرأ ``status``/``error`` من أي خطوة) لا يُحسب مستهلكًا
  بالاسم لأنه لا يتحقق من اسم المفتاح ولا شكله.
- كتابة مفتاح خطوة بمفتاح محسوب أو ``update`` بمتغير أو بناء
  قاموس الخطوات كله في مكان آخر لا تُكشف؛ الأشكال المكشوفة هي
  الإسناد بفهرس ثابت (ومتغير وسيط مُسند من فهرس ``steps``)،
  و``setdefault``/``update`` بقاموس حرفي/``__setitem__``،
  وقاموس حرفي ابتدائي تحت مفتاح ``steps``.
"""
import ast
import os
import sys

# الوحدات الميتة المقاسة 2026-12-20: 15 قديمة (13 بلا ذكر +
# smoke_report + scene_motion) + جديدتان في جولة اليوم بانتظار
# توصيل المنسّق (wiring_guard وُصّل من daily فخرج من القائمة).
# حذف أي بند يكون بتوصيل الوحدة فعلًا أو حذفها، لا بتوسيعها.
DEAD_ALLOWLIST = {
    "command_allowlist": "قائمة سماح أوامر (v0.1.63) لم تُوصل ببوابة الموافقة",
    "defect_ratchet": "ماسح راتشت عيوب 20 ديسمبر؛ يعمل عبر "
                      "اختباراته في ALWAYS_TESTS ببوابة الدفع",
    "doc_to_md": "تحويل مستندات إلى Markdown (W6) بلا مستهلك إنتاجي",
    "export_verify": "حارس تحقق تصدير لم يُوصل بمسار الإنتاج أو النشر",
    "grade_presets": "درجات جهد أصول سرد (W5) نموذج إعدادات فقط",
    "hook_motion": "عنوان هوك متحرك تجريبي (W1) لم يُعتمد في الخط اليومي",
    "html_to_md": "منظف HTML إلى Markdown (W6) بلا مستهلك إنتاجي",
    "memory_store": "مخزن ذاكرة بميزانية (v0.1.63) بلا توصيل",
    "motion_phases": "مراحل حركة مشاهد؛ الحركة المحلية غير موصولة باليومي",
    "routine_reports": "تقارير روتينات NOTHING NEW (v0.1.63) بلا مستهلك",
    "scene_motion": "حركة مشاهد zoompan؛ AGENTS §11: مكتبات الحركة "
                    "تبقى غير موصولة باليومي إلا بأمر صريح",
    "skill_review": "مراجعة مهارات متعلمة (v0.1.63) بلا توصيل",
    "smoke_report": "مولد تقرير دخان؛ مدخله اليدوي تشغيله كوحدة فقط "
                    "ولا مستورد إنتاجي (الفرق عن 13 الموثقة)",
    "test_identity": "مولد هويات اختبار مزروعة؛ أداة اختبارات بطبيعتها",
    "tool_loop": "انضباط حلقة أدوات للمنسق؛ بلا مستهلك إنتاجي",
}

_PLAN_ONLY = ("خطة/تقرير يُحفظ في نتيجة daily ويُطبع ملخصه؛ "
              "لا مستهلك بالاسم خارج daily، والمستهلك العام "
              "runlog يقرأ status/error فقط")
_RECORD_ONLY = ("سجل نتيجة/حالة في نتيجة daily للقراءة البشرية "
                "وrunlog العام؛ لا مستهلك بالاسم خارج daily")

# مفاتيح steps مكتوبة في daily بلا ذكر في tests/test_daily*.py
# ولا مستهلك إنتاجي بالاسم — كل واحد بسبب. مفتاح جديد بلا ذكر
# ولا بند هنا = فشل، وبند صار مذكورًا أو لم يعد يُكتب = فشل.
# أُغلق omar_stock في 2026-12-24: lib/runlog.py صار يقرأ ملفات
# نتيجة daily المحفوظة ويستهلكه بالاسم (إنذار المخزون في logs).
STEPS_EXCEPTIONS = {
    "alphacode_audit": _PLAN_ONLY,
    "botark_patterns": _PLAN_ONLY,
    "cinematic_animation": _PLAN_ONLY,
    "daily_health": _PLAN_ONLY,
    "dilemma_announcement": "سجل استهلاك إعلان معضلة قديم؛ " + _RECORD_ONLY,
    "flow_plan": _PLAN_ONLY,
    "format_decisions": _RECORD_ONLY,
    "fouda_plan": _PLAN_ONLY,
    "free_motion": _PLAN_ONLY,
    "freefall_patterns": _PLAN_ONLY,
    "gemini_bridge": _PLAN_ONLY,
    "google_vids": _PLAN_ONLY,
    "hermes_patterns": _PLAN_ONLY,
    "higgsfield_patterns": _PLAN_ONLY,
    "paid_gate": "بوابة مبلغ؛ مذكورة في اختبار خارج test_daily* "
                 "فقط، و" + _RECORD_ONLY,
    "probe_error": "نص خطأ فحص مسجل؛ " + _RECORD_ONLY,
    "muse_glimmer_patterns": _PLAN_ONLY,
    "rustxng_patterns": _PLAN_ONLY,
    "scene_motion": _PLAN_ONLY,
    "scene_plan": "خطة مشاهد وإنفاق؛ مذكورة في اختبار خارج "
                  "test_daily* فقط، و" + _RECORD_ONLY,
    "senses_patterns": _PLAN_ONLY,
    "motion_direction": _PLAN_ONLY,
    "moneyprinter_patterns": _PLAN_ONLY,
    "chartavia_patterns": _PLAN_ONLY,
    "reelzatk_patterns": _PLAN_ONLY,
    "model_gateway_patterns": _PLAN_ONLY,
    "context_compress_patterns": _PLAN_ONLY,
    "ultron_patterns": _PLAN_ONLY,
    "tts_direction_patterns": _PLAN_ONLY,
    "link_relay_patterns": _PLAN_ONLY,
    "phone_model_patterns": _PLAN_ONLY,
    "cue_agent_patterns": _PLAN_ONLY,
    "vivix_patterns": _PLAN_ONLY,
    "adk_agent_patterns": _PLAN_ONLY,
    "blood_patterns": _PLAN_ONLY,
    "ui_design_patterns": _PLAN_ONLY,
    "rea_video_patterns": _PLAN_ONLY,
    "opus_video_patterns": _PLAN_ONLY,
    "google_guide_patterns": _PLAN_ONLY,
    "ai_series_patterns": _PLAN_ONLY,
    "yt_opportunity_patterns": _PLAN_ONLY,
    "pcp_link_patterns": _PLAN_ONLY,
    "earn_app_patterns": _PLAN_ONLY,
    "video_studio13_patterns": _PLAN_ONLY,
    "mcp_studio_patterns": _PLAN_ONLY,
    "channel_decline_patterns": _PLAN_ONLY,
    "open_model_patterns": _PLAN_ONLY,
    "claude_reel_patterns": _PLAN_ONLY,
    "agent_skills_wave_patterns": _PLAN_ONLY,
    "dialect_video_platform_patterns": _PLAN_ONLY,
    "video_way_patterns": _PLAN_ONLY,
    "auto_select": _PLAN_ONLY,
    "sfx_kit": "خطة مؤثرات؛ حادثة الشكل الداخلي موثقة في رأس "
               "الوحدة، و" + _PLAN_ONLY,
    "similarity": _RECORD_ONLY,
    "tiktok_variant": _RECORD_ONLY,
    "timing_file_missing": "نص غياب ملف توقيت مسجل؛ " + _RECORD_ONLY,
    "token_claim_guard": _PLAN_ONLY,
    "video_projects_bridge": _PLAN_ONLY,
    "ypp_funnel": _PLAN_ONLY,
    "veo_spend": "سجل إنفاق Veo؛ مذكور في اختبار خارج "
                 "test_daily* فقط، و" + _RECORD_ONLY,
    "visual_qc": _RECORD_ONLY,
    "zaka_patterns": _PLAN_ONLY,
    "videofix_patterns": _PLAN_ONLY,
    "local_ai_patterns": _PLAN_ONLY,
}

# مخطط شكل قيم steps الداخلية (2026-12-20، الخطوة التالية بعد
# حادثة SFX): لكل مفتاح مكتوب في daily نوع القيمة ومفاتيحها
# الداخلية المسموحة والمطلوبة وأنواعها. المطلوب = تقاطع كل
# متغيرات المنتج الفعلية (نجاح/غير مقاس/حرفي خطأ في daily)،
# والمسموح = اتحادها — مبني على فحص كل منتج (daily والوحدات
# المنتجة) لا تخمين. أنواع القيم: str/bool/int/number/list
# (تقبل tuple كقائمة JSON)/dict/none، أو tuple منها للبدائل.
# items: مخطط عناصر قائمة (للقيمة نفسها إن كانت list، أو
# لحقل قائمة بالاسم داخل dict) — حادثة SFX كانت عنصر حدث
# بمفتاح kind بدل event فتُفحص عناصر cues/skipped أيضًا.
def _dict_shape(required, optional=None, items=None):
    shape = {"type": "dict", "required": dict(required),
             "optional": dict(optional or {})}
    if items:
        shape["items"] = items
    return shape


def _item_shape(required, optional=None):
    return {"required": dict(required),
            "optional": dict(optional or {})}


# حرفي خطأ خطة مشترك في daily: {paid, network, reason,
# detail_ar} — detail_ar مطلوب في كل خطة، والباقي اختياري.
_PLAN_ERROR = {"paid": "bool", "network": "bool",
               "reason": "str"}
_PLAN_REQ = {"detail_ar": "str"}

STEP_SHAPES = {
    "alphacode_audit": _dict_shape(_PLAN_REQ, {
        **_PLAN_ERROR, "worklist": "list",
        "parallel_batches": "list", "coverage_matrix": "dict",
        "report_gaps": "list", "defensive_only": "bool",
        "rejected": "list"}),
    "botark_patterns": _dict_shape(
        {"paid": "bool", "network": "bool", **_PLAN_REQ}, {
            **_PLAN_ERROR, "checked": "str",
            "source": "str", "room": "dict",
            "accounts_connected": "int",
            "fallback": "str", "rejected": "list"}),
    "check": _dict_shape(
        {"passed": "bool", "checks": ("list", "none")},
        {"error": "str"}),
    "cinematic_animation": _dict_shape(
        {"paid": "bool", "network": "bool", **_PLAN_REQ}, {
            **_PLAN_ERROR, "checked": "str",
            "mode": "str", "slot": "str", "title": "str",
            "shot_list": "dict", "continuity": "dict",
            "allocation": "dict", "assembly": "dict",
            "qc": "dict", "sentence_film": "dict",
            "prompt_pack": "list",
            "fallback": ("str", "bool"),
            "blocks_publishing": "bool",
            "rejected": "list"}),
    "daily_health": _dict_shape(
        {"paid": "bool", "network": "bool", **_PLAN_REQ}, {
            "checked": "str", "policy": "dict",
            "fresh_count": "int", "today_count": "int",
            "deferred_count": "int", "blocked_count": "int",
            "duplicates": "int", "already_known": "int",
            "plans": "list", "rejected": "list",
            "reason": "str"}),
    "dilemma_announcement": _dict_shape(
        {"line": "str", "status": "str"},
        {"path": "str", "error": "str"}),
    "dilemma_check": _dict_shape(
        {"absent": "bool", "surfaces": "list"}),
    "first_comment": _dict_shape(
        {"text": "str", "note": "str"}),
    "flow_plan": _dict_shape(
        {"measured": "bool", "ok": ("bool", "none"),
         **_PLAN_REQ}, {
            "prompts": "int", "scene_builder": "dict",
            "flow_credit_estimate": "dict",
            "confirm_gate": "dict", "local_credits": "int",
            "safe_external_ops": "dict", "cookies_used": "bool",
            "external_run": "bool", "warnings": "list",
            "error": "str"}),
    "format_decisions": _dict_shape(
        {"output": "str"}, {
            "input": "str", "end_card": "none",
            "generated_music": ("dict", "none"),
            "warnings": "list", "reused": "bool"}),
    "fouda_plan": _dict_shape(
        {"measured": "bool", "ok": ("bool", "none"),
         **_PLAN_REQ}, {
            "errors": "list", "warnings": "list",
            "beat_map": "dict", "fx": "dict",
            "audio_chain": "dict", "export": "dict",
            "duration": "number"}),
    "free_motion": _dict_shape(
        {"mode": "str", "fallback": "bool", "paid": "bool",
         **_PLAN_REQ},
        {"capacity": "dict", "route": "dict",
         "reason": "str"}),
    "freefall_patterns": _dict_shape(
        {"paid": "bool", "network": "bool", **_PLAN_REQ}, {
            **_PLAN_ERROR, "device_control": "bool",
            "mode": "str", "plan_target": "str",
            "model": "dict", "stream": "dict",
            "manifest": "dict", "sensitive_detected": "bool",
            "input_complete": "bool", "rejected": "list"}),
    "gemini_bridge": _dict_shape(
        {"paid": "bool", "network": "bool", **_PLAN_REQ}, {
            **_PLAN_ERROR, "checked": "str",
            "connector": "str", "capabilities": "dict",
            "rejected": "list"}),
    "google_vids": _dict_shape(
        {"paid": "bool", "network": "bool", **_PLAN_REQ}, {
            **_PLAN_ERROR, "primary": "str",
            "vids_role": "str", "export_confirmed": "bool",
            "router": "dict", "quota": "dict",
            "export_gate": "dict", "retry": ("dict", "none"),
            "provenance": "dict", "rejected": "list"}),
    "growth_patterns": _dict_shape(
        {"dilemma_absent": "bool"}, {
            "pronounce": "dict", "funnel_tag": "str",
            "retention_record": "dict", "question_bank": "dict",
            "viral_alert": "dict",
            "video_improvement_audit": "dict",
            "error": "str"}),
    "hermes_patterns": _dict_shape(
        {"paid": "bool", "network": "bool", **_PLAN_REQ}, {
            **_PLAN_ERROR, "checked": "str",
            "learning_loop": "dict", "memory_budget": "dict",
            "curator": "dict", "backend": "dict",
            "rejected": "list"}),
    "higgsfield_patterns": _dict_shape(
        {"paid": "bool", "network": "bool", **_PLAN_REQ}, {
            **_PLAN_ERROR, "checked": "str",
            "source": "str", "shot_plan": "dict",
            "consistency_axes": "dict", "router": "dict",
            "amount_gate": "dict", "marketing": "dict",
            "pipeline": "dict", "adapted_map": "dict",
            "post_chain": "dict", "agent_connector": "dict",
            "fallback": "str",
            "rejected": "list"}),
    "hook_gate": _dict_shape(
        {"passed": "bool", "measured": "bool",
         "formula": "str", "failures": "list",
         "line": "str"}, {
            "hook_text": "str", "hook_words": "int",
            "hook_end_s": "number",
            "second_beat_start_s": ("number", "none"),
            "second_beat_text": ("str", "none"),
            "first_preamble_start_s": ("number", "none"),
            "timing_file": "str"}),
    "paid_gate": _dict_shape(
        {"approved": "bool", "reason": "str"}, {
            "service": "str", "amount": "number",
            "currency": "str", "daily_cap": "number",
            "spent_today": "number",
            "approved_amount": "number"}),
    "post_state_warnings": {
        "type": "list",
        "items": _item_shape({"target": "str",
                              "error": "str"})},
    "probe_error": {"type": "str"},
    "muse_glimmer_patterns": _dict_shape(
        {"paid": "bool", "network": "bool", **_PLAN_REQ}, {
            **_PLAN_ERROR, "checked": "str",
            "source": "str", "studio_vm": "dict",
            "kaggle_t4": "dict", "lawful_gate": "dict",
            "arabic_gate": "dict", "edition": "dict",
            "fallback": "str", "license_rule": "str",
            "rejected": "list"}),
    "rustxng_patterns": _dict_shape(
        {"paid": "bool", "network": "bool", **_PLAN_REQ}, {
            **_PLAN_ERROR, "checked": "str",
            "source_site": "str", "search": "dict",
            "research": "dict", "security": "dict",
            "readiness_rule": "dict", "fallback": "str",
            "license_rule": "str", "rejected": "list"}),
    "produce": _dict_shape(
        {"status": "str"},
        {"reason": "str", "video": "str"}),
    "publish": _dict_shape(
        {"status": "str"}, {"reused": "bool"}),
    "scene_motion": _dict_shape(
        {"mode": "str", "fallback": "bool",
         "reason": ("str", "none"), **_PLAN_REQ}, {
            "model": "str", "clip_seconds": "number",
            "cost_credits": "number",
            "daily_free_credits": "number",
            "spent_today": "number",
            "remaining_today": "number",
            "max_clips_per_day": "int", "paid": "bool",
            "clip_path": "str"}),
    "scene_plan": _dict_shape(
        {"path": "str", "total_units": "number"}, {
            "approved": "bool", "spent_units": "number",
            "new_balance": ("number", "none"),
            "reused": "bool"}),
    "omar_stock": _dict_shape(
        {"paid": "bool", "network": "bool",
         "level": "str", **_PLAN_REQ}, {
            "ready_count": "int", "days_cover": "number",
            "next_missing": ("str", "none")}),
    "self_improvement": _dict_shape(
        {"paid": "bool", "network": "bool", **_PLAN_REQ}, {
            **_PLAN_ERROR, "checked": "str",
            "policy": "dict", "focus": "dict",
            "stages_ar": "list", "candidate_count": "int",
            "adopted_count": "int", "draft_count": "int",
            "rejected_count": "int", "duplicates": "int",
            "already_known": "int", "adopted": "list",
            "drafts": "list", "rejected_buffer": "list",
            "rejected": "list", "publish_timing": "dict"}),
    "sfx_kit": _dict_shape(_PLAN_REQ, {
        **_PLAN_ERROR, "status": "str",
        "blocks_publishing": "bool", "cues": "list",
        "skipped": "list", "input_files": "list",
        "filtergraph": "str", "fps": "number",
        "narrator_db": "number", "monetized": "bool",
        "note_ar": "str"}, items={
            # عنصر cue من sfx_kit.plan_cue + event/path/
            # input_index في plan_sfx_mix.
            "cues": _item_shape({
                "entry_id": "str", "category": "str",
                "file_name": "str", "event": "str",
                "event_time_s": "number", "start_s": "number",
                "start_frame": "int",
                "sync_frame_in_file": "int",
                "sync_at_s": "number", "fps": "number",
                "duration_s": "number", "gain_db": "number",
                "effective_rms_db": "number",
                "intensity": "str", "during_speech": "bool",
                "clipped": "bool",
                "attribution_required": "bool",
                "path": "str", "input_index": "int"}),
            "skipped": _item_shape({
                "event": "str", "time_s": "number",
                "reason_ar": "str"})}),
    "similarity": _dict_shape(
        {"ok": ("bool", "none"), "level": "str",
         "detail": "str"}, {
            "score": ("number", "none"),
            "best": ("dict", "none"), "top": "list",
            "corpus_size": "int", "scope": "str"}),
    "thumbnail": _dict_shape(
        {"path": "str", "hook": "str",
         "hook_source": ("str", "none")}),
    "tiktok_variant": _dict_shape(
        {"output": ("str", "none")}, {
            "end_card": "none", "opening_overlay": "str",
            "warnings": "list", "error": "str"}),
    "timing_error": _dict_shape(
        {"path": "str", "error": "str"}),
    "timing_file_missing": {"type": "str"},
    "token_claim_guard": _dict_shape(
        {"paid": "bool", "network": "bool", **_PLAN_REQ}, {
            **_PLAN_ERROR, "checked": "str",
            "patterns": "list", "rejected": "list"}),
    "video_projects_bridge": _dict_shape(
        {"paid": "bool", "network": "bool", **_PLAN_REQ}, {
            **_PLAN_ERROR, "checked": "str",
            "total_projects": "int", "by_route": "dict",
            "categories": "list", "coverage_ok": "bool",
            "problems": "list", "daily_needs": "dict"}),
    "senses_patterns": _dict_shape(
        {"paid": "bool", "network": "bool", **_PLAN_REQ}, {
            **_PLAN_ERROR, "inventory": "list"}),
    "auto_select": _dict_shape(
        {"paid": "bool", "network": "bool", **_PLAN_REQ}, {
            **_PLAN_ERROR, "selected": "list",
            "excluded": "list", "verdict_ar": "str",
            "stages": "list"}),
    "motion_direction": _dict_shape(
        {"paid": "bool", "network": "bool", **_PLAN_REQ}, {
            **_PLAN_ERROR, "gates": "list"}),
    "moneyprinter_patterns": _dict_shape(
        {"paid": "bool", "network": "bool", **_PLAN_REQ}, {
            **_PLAN_ERROR, "gates": "list"}),
    "chartavia_patterns": _dict_shape(
        {"paid": "bool", "network": "bool", **_PLAN_REQ}, {
            **_PLAN_ERROR, "checked": "str", "rejected": "list",
            "gates": "list", "voice_rule_ar": "str"}),
    "reelzatk_patterns": _dict_shape(
        {"paid": "bool", "network": "bool", **_PLAN_REQ}, {
            **_PLAN_ERROR, "checked": "str", "rejected": "list",
            "gates": "list", "voice_rule_ar": "str",
            "example_measured_ratio": "number"}),
    "model_gateway_patterns": _dict_shape(
        {"paid": "bool", "network": "bool", **_PLAN_REQ}, {
            **_PLAN_ERROR, "checked": "str", "rejected": "list",
            "gates": "list", "voice_rule_ar": "str"}),
    "context_compress_patterns": _dict_shape(
        {"paid": "bool", "network": "bool", **_PLAN_REQ}, {
            **_PLAN_ERROR, "checked": "str", "rejected": "list",
            "gates": "list", "voice_rule_ar": "str"}),
    "ultron_patterns": _dict_shape(
        {"paid": "bool", "network": "bool", **_PLAN_REQ}, {
            **_PLAN_ERROR, "checked": "str", "rejected": "list",
            "gates": "list", "voice_rule_ar": "str"}),
    "tts_direction_patterns": _dict_shape(
        {"paid": "bool", "network": "bool", **_PLAN_REQ}, {
            **_PLAN_ERROR, "checked": "str", "rejected": "list",
            "gates": "list", "voice_rule_ar": "str"}),
    "link_relay_patterns": _dict_shape(
        {"paid": "bool", "network": "bool", **_PLAN_REQ}, {
            **_PLAN_ERROR, "checked": "str", "rejected": "list",
            "gates": "list", "approval_rule_ar": "str"}),
    "phone_model_patterns": _dict_shape(
        {"paid": "bool", "network": "bool", **_PLAN_REQ}, {
            **_PLAN_ERROR, "checked": "str", "rejected": "list",
            "gates": "list", "download_rule_ar": "str"}),
    "cue_agent_patterns": _dict_shape(
        {"paid": "bool", "network": "bool", **_PLAN_REQ}, {
            **_PLAN_ERROR, "checked": "str", "rejected": "list",
            "gates": "list", "identity_rule_ar": "str"}),
    "vivix_patterns": _dict_shape(
        {"paid": "bool", "network": "bool", **_PLAN_REQ}, {
            **_PLAN_ERROR, "checked": "str", "rejected": "list",
            "gates": "list", "audio_rule_ar": "str"}),
    "adk_agent_patterns": _dict_shape(
        {"paid": "bool", "network": "bool", **_PLAN_REQ}, {
            **_PLAN_ERROR, "gates": "list"}),
    "blood_patterns": _dict_shape(
        {"paid": "bool", "network": "bool", **_PLAN_REQ}, {
            **_PLAN_ERROR, "gates": "list"}),
    "ui_design_patterns": _dict_shape(
        {"paid": "bool", "network": "bool", **_PLAN_REQ}, {
            **_PLAN_ERROR, "checked": "str", "rejected": "list",
            "gates": "list", "rtl_rule_ar": "str"}),
    "rea_video_patterns": _dict_shape(
        {"paid": "bool", "network": "bool", **_PLAN_REQ}, {
            **_PLAN_ERROR, "gates": "list"}),
    "opus_video_patterns": _dict_shape(
        {"paid": "bool", "network": "bool", **_PLAN_REQ}, {
            **_PLAN_ERROR, "gates": "list"}),
    "google_guide_patterns": _dict_shape(
        {"paid": "bool", "network": "bool", **_PLAN_REQ}, {
            **_PLAN_ERROR, "gates": "list"}),
    "ai_series_patterns": _dict_shape(
        {"paid": "bool", "network": "bool", **_PLAN_REQ}, {
            **_PLAN_ERROR, "gates": "list"}),
    "yt_opportunity_patterns": _dict_shape(
        {"paid": "bool", "network": "bool", **_PLAN_REQ}, {
            **_PLAN_ERROR, "gates": "list"}),
    "pcp_link_patterns": _dict_shape(
        {"paid": "bool", "network": "bool", **_PLAN_REQ}, {
            **_PLAN_ERROR, "gates": "list"}),
    "earn_app_patterns": _dict_shape(
        {"paid": "bool", "network": "bool", **_PLAN_REQ}, {
            **_PLAN_ERROR, "ok": "bool", "gates": "list"}),
    "video_studio13_patterns": _dict_shape(
        {"paid": "bool", "network": "bool", **_PLAN_REQ}, {
            **_PLAN_ERROR, "ok": "bool", "gates": "list"}),
    "mcp_studio_patterns": _dict_shape(
        {"paid": "bool", "network": "bool", **_PLAN_REQ}, {
            **_PLAN_ERROR, "ok": "bool", "gates": "list"}),
    "channel_decline_patterns": _dict_shape(
        {"paid": "bool", "network": "bool", **_PLAN_REQ}, {
            **_PLAN_ERROR, "ok": "bool", "gates": "list"}),
    "open_model_patterns": _dict_shape(
        {"paid": "bool", "network": "bool", **_PLAN_REQ}, {
            **_PLAN_ERROR, "ok": "bool", "gates": "list"}),
    "claude_reel_patterns": _dict_shape(
        {"paid": "bool", "network": "bool", **_PLAN_REQ}, {
            **_PLAN_ERROR, "ok": "bool", "gates": "list"}),
    "agent_skills_wave_patterns": _dict_shape(
        {"paid": "bool", "network": "bool", **_PLAN_REQ}, {
            **_PLAN_ERROR, "ok": "bool", "gates": "list"}),
    "dialect_video_platform_patterns": _dict_shape(
        {"paid": "bool", "network": "bool", **_PLAN_REQ}, {
            **_PLAN_ERROR, "ok": "bool", "gates": "list"}),
    "video_way_patterns": _dict_shape(
        {"paid": "bool", "network": "bool", **_PLAN_REQ}, {
            **_PLAN_ERROR, "ok": "bool", "gates": "list"}),
    "ypp_funnel": _dict_shape(
        {"paid": "bool", "network": "bool", **_PLAN_REQ}, {
            **_PLAN_ERROR, "progress": "dict",
            "funnel": "dict", "rejected": "list"}),
    "veo_spend": _dict_shape(
        {"spent_units": "number",
         "new_balance": ("number", "none")},
        {"reused": "bool"}),
    "visual_qc": _dict_shape(
        {"measured": "bool", "ok": ("bool", "none"),
         "qc": "dict", **_PLAN_REQ}, {
            "errors": "list", "warnings": "list",
            "scenes": "int", "duration": "number",
            "scene_spec": "dict", "interrupts": "dict",
            "lower_thirds": "list", "readcheck": "dict"}),
    "zaka_patterns": _dict_shape(
        {"paid": "bool", "network": "bool", **_PLAN_REQ}, {
            **_PLAN_ERROR, "source": "str",
            "checked": "str", "patterns": "list",
            "rejected": "list", "style_measured": "bool",
            "gates": "list"}),
    "videofix_patterns": _dict_shape(
        {"paid": "bool", "network": "bool", **_PLAN_REQ}, {
            **_PLAN_ERROR, "patterns": "list",
            "rejected": "list", "gates": "list"}),
    "local_ai_patterns": _dict_shape(
        {"paid": "bool", "network": "bool", **_PLAN_REQ}, {
            **_PLAN_ERROR, "patterns": "list",
            "rejected": "list", "gates": "list"}),
}

_STDLIB = getattr(sys, "stdlib_module_names", frozenset())
_PARSE_CACHE = {}


def _parse(path):
    """AST لملف، مع تخزين مؤقت بمفتاح (مسار، mtime، حجم)."""
    st = os.stat(path)
    key = (os.path.abspath(path), st.st_mtime_ns, st.st_size)
    if key not in _PARSE_CACHE:
        with open(path, encoding="utf-8", errors="replace") as fh:
            _PARSE_CACHE[key] = ast.parse(fh.read(), filename=path)
    return _PARSE_CACHE[key]


def _py_files(directory):
    if not os.path.isdir(directory):
        return []
    return [os.path.join(directory, name)
            for name in sorted(os.listdir(directory))
            if name.endswith(".py")]


def _production_files(root):
    files = []
    studio = os.path.join(root, "studio.py")
    if os.path.isfile(studio):
        files.append(studio)
    files.extend(_py_files(os.path.join(root, "lib")))
    files.extend(_py_files(os.path.join(root, "scripts")))
    return files


def _rel(root, path):
    return os.path.relpath(path, root)


def _imported_lib_modules(tree, lib_modules):
    """أسماء وحدات lib التي يشير إليها ملف واحد، من AST فقط."""
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                parts = alias.name.split(".")
                if parts[0] == "lib" and len(parts) > 1:
                    if parts[1] in lib_modules:
                        found.add(parts[1])
                elif parts[0] in lib_modules and parts[0] not in _STDLIB:
                    found.add(parts[0])
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            parts = module.split(".") if module else []
            if node.level > 0:
                if parts:
                    if parts[0] in lib_modules:
                        found.add(parts[0])
                else:
                    for alias in node.names:
                        if alias.name in lib_modules:
                            found.add(alias.name)
            elif parts and parts[0] == "lib":
                if len(parts) > 1:
                    if parts[1] in lib_modules:
                        found.add(parts[1])
                else:
                    for alias in node.names:
                        if alias.name in lib_modules:
                            found.add(alias.name)
            elif parts and parts[0] in lib_modules \
                    and parts[0] not in _STDLIB:
                found.add(parts[0])
        elif isinstance(node, ast.Constant) \
                and isinstance(node.value, str):
            value = node.value
            if value.startswith("lib."):
                parts = value.split(".")
                if len(parts) >= 2 and parts[1] in lib_modules \
                        and all(part.isidentifier()
                                for part in parts[1:]):
                    found.add(parts[1])
            elif value.endswith(".py") and "/" not in value:
                name = value[:-3]
                if name in lib_modules:
                    found.add(name)
    return found


def wiring_report(root, allowlist=None):
    """تقرير توصيل وحدات lib في جذر استوديو.

    يرجع قاموسًا: modules وwired (اسم ← ملفات إنتاجية موصِّلة)
    وunwired وnew_dead (ميت خارج القائمة) وallowlist_now_wired
    وallowlist_missing (بند لوحدة محذوفة) وparse_errors وok
    وproblems (أسماء المخالفين بالعربية).
    """
    root = os.fspath(root)
    if allowlist is None:
        allowlist = DEAD_ALLOWLIST
    lib_dir = os.path.join(root, "lib")
    modules = sorted(
        os.path.splitext(os.path.basename(p))[0]
        for p in _py_files(lib_dir)
        if os.path.basename(p) != "__init__.py")
    module_set = set(modules)
    wired = {name: [] for name in modules}
    parse_errors = []
    for path in _production_files(root):
        try:
            tree = _parse(path)
        except (OSError, SyntaxError) as exc:
            parse_errors.append("%s: %s" % (_rel(root, path), exc))
            continue
        for name in _imported_lib_modules(tree, module_set):
            if os.path.abspath(path) == os.path.abspath(
                    os.path.join(lib_dir, name + ".py")):
                continue  # استيراد ذاتي لا يُحسب توصيلًا
            wired[name].append(_rel(root, path))
    unwired = [name for name in modules if not wired[name]]
    new_dead = [name for name in unwired if name not in allowlist]
    now_wired = sorted(name for name in allowlist
                       if name in module_set and wired[name])
    missing = sorted(name for name in allowlist
                     if name not in module_set)
    problems = []
    if new_dead:
        problems.append("وحدات lib ميتة جديدة بلا توصيل ولا بند "
                        "موثق: " + ", ".join(new_dead))
    if now_wired:
        problems.append("وحدات في قائمة الميتة صارت موصولة — "
                        "احذفها من القائمة: " + ", ".join(now_wired))
    if missing:
        problems.append("بنود قائمة ميتة لوحدات محذوفة — احذفها "
                        "من القائمة: " + ", ".join(missing))
    if parse_errors:
        problems.append("ملفات إنتاجية لم تُقرأ: "
                        + "; ".join(parse_errors))
    return {
        "modules": modules,
        "wired": {name: sorted(files)
                  for name, files in wired.items() if files},
        "unwired": unwired,
        "new_dead": new_dead,
        "allowlist_now_wired": now_wired,
        "allowlist_missing": missing,
        "parse_errors": parse_errors,
        "ok": not problems,
        "problems": problems,
    }


def unwired_modules(root):
    """وحدات lib التي لا يستوردها أي كود إنتاجي، مرتبة."""
    return wiring_report(root)["unwired"]


def _is_steps_expr(node, aliases):
    """هل العقدة تعبير عن قاموس الخطوات نفسه؟"""
    if isinstance(node, ast.Subscript) \
            and isinstance(node.slice, ast.Constant) \
            and node.slice.value == "steps":
        return True
    if isinstance(node, ast.Name) and node.id in aliases:
        return True
    if isinstance(node, ast.Call) \
            and isinstance(node.func, ast.Attribute) \
            and node.func.attr == "get" and node.args \
            and isinstance(node.args[0], ast.Constant) \
            and node.args[0].value == "steps":
        return True
    return False


def _steps_aliases(tree):
    """أسماء متغيرات مُسندة من قاموس الخطوات في ملف واحد."""
    aliases = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and len(node.targets) == 1 \
                and isinstance(node.targets[0], ast.Name):
            value = node.value
            if isinstance(value, ast.BoolOp):
                value = value.values[0]
            if _is_steps_expr(value, aliases):
                aliases.add(node.targets[0].id)
    return aliases


def _dict_literal_keys(node):
    if not isinstance(node, ast.Dict):
        return []
    return [key.value for key in node.keys
            if isinstance(key, ast.Constant)
            and isinstance(key.value, str)]


def _literal_kind(node):
    """نوع قيمة حرفية AST أو None إن لم تكن حرفية بسيطة."""
    if isinstance(node, ast.Dict):
        return "dict"
    if isinstance(node, (ast.List, ast.Tuple)):
        return "list"
    if isinstance(node, ast.Constant):
        value = node.value
        if isinstance(value, bool):
            return "bool"
        if isinstance(value, str):
            return "str"
        if value is None:
            return "none"
        if type(value) in (int, float):
            return "number"
    return None


def _literal_entry(node):
    """(نوع حرفي، مفاتيح قاموس حرفي، كامل؟) لقيمة مكتوبة.

    كامل = كل مفاتيح القاموس سلاسل ثابتة (لا ** ولا مفتاح
    محسوب) فيجوز الحكم على المطلوب المفقود؛ الناقص تُفحص
    مفاتيحه المعروفة فقط.
    """
    kind = _literal_kind(node)
    if kind != "dict":
        return kind, (), True
    keys = _dict_literal_keys(node)
    return kind, tuple(keys), len(keys) == len(node.keys)


def _written_steps(tree):
    """كتابات steps في daily لعقد المفتاح والشكل معًا.

    يرجع (written {مفتاح: [أسطر]}, inner {مفتاح: [داخلي]},
    literals [(مفتاح, سطر, نوع, مفاتيح, كامل)],
    nested [(مفتاح, داخلي, سطر)] لكتابات steps[k][inner]=،
    item_literals [(مفتاح, حقل أو None, سطر, مفاتيح, كامل)]
    لعناصر append حرفية على قيمة الخطوة أو حقل قائمة فيها).
    """
    aliases = _steps_aliases(tree)
    written = {}
    inner = {}
    literals = []
    nested = []
    item_literals = []

    def record(key, lineno, value=None):
        written.setdefault(key, []).append(lineno)
        for inner_key in _dict_literal_keys(value):
            inner.setdefault(key, set()).add(inner_key)
        if value is not None:
            kind, keys, complete = _literal_entry(value)
            if kind is not None:
                literals.append((key, lineno, kind, keys,
                                 complete))

    def record_nested(key, inner_key, lineno):
        written.setdefault(key, []).append(lineno)
        inner.setdefault(key, set()).add(inner_key)
        nested.append((key, inner_key, lineno))

    def chain_of(target):
        chain = []
        current = target
        while isinstance(current, ast.Subscript):
            if isinstance(current.slice, ast.Constant) \
                    and isinstance(current.slice.value, str):
                chain.append(current.slice.value)
            else:
                chain.append(None)
            current = current.value
        chain.reverse()
        return chain, current

    def steps_key_of(expr):
        """(مفتاح خطوة، حقل أو None) لتعبير قيمة خطوة/حقلها."""
        if isinstance(expr, ast.Call) \
                and isinstance(expr.func, ast.Attribute) \
                and expr.func.attr == "setdefault" \
                and _is_steps_expr(expr.func.value, aliases) \
                and expr.args \
                and isinstance(expr.args[0], ast.Constant) \
                and isinstance(expr.args[0].value, str):
            return expr.args[0].value, None
        chain, current = chain_of(expr)
        if "steps" in chain:
            index = chain.index("steps")
            rest = chain[index + 1:]
            if rest and rest[0]:
                return rest[0], (rest[1] if len(rest) > 1
                                 else None)
        elif isinstance(current, ast.Name) \
                and current.id in aliases and chain and chain[0]:
            return chain[0], (chain[1] if len(chain) > 1
                              else None)
        return None, None

    for node in ast.walk(tree):
        if isinstance(node, (ast.Assign, ast.AugAssign,
                             ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) \
                else [node.target]
            value = getattr(node, "value", None)
            for target in targets:
                chain, current = chain_of(target)
                if "steps" in chain:
                    index = chain.index("steps")
                    rest = chain[index + 1:]
                elif isinstance(current, ast.Name) \
                        and current.id in aliases:
                    rest = chain
                else:
                    continue
                if not rest or not rest[0]:
                    continue
                if len(rest) == 1:
                    record(rest[0], node.lineno, value)
                elif rest[1]:
                    record_nested(rest[0], rest[1], node.lineno)
        elif isinstance(node, ast.Call) \
                and isinstance(node.func, ast.Attribute):
            func = node.func
            if _is_steps_expr(func.value, aliases):
                if func.attr == "setdefault" and node.args \
                        and isinstance(node.args[0], ast.Constant) \
                        and isinstance(node.args[0].value, str):
                    record(node.args[0].value, node.lineno,
                           node.args[1] if len(node.args) > 1
                           else None)
                elif func.attr == "update" and node.args \
                        and isinstance(node.args[0], ast.Dict):
                    for key, value in zip(node.args[0].keys,
                                          node.args[0].values):
                        if isinstance(key, ast.Constant) \
                                and isinstance(key.value, str):
                            record(key.value, node.lineno, value)
                elif func.attr == "__setitem__" \
                        and len(node.args) > 1 \
                        and isinstance(node.args[0], ast.Constant) \
                        and isinstance(node.args[0].value, str):
                    record(node.args[0].value, node.lineno,
                           node.args[1])
            elif func.attr == "append" and node.args \
                    and isinstance(node.args[0], ast.Dict):
                key, field = steps_key_of(func.value)
                if key:
                    _, keys, complete = _literal_entry(
                        node.args[0])
                    item_literals.append(
                        (key, field, node.lineno, keys, complete))
                    for inner_key in keys:
                        inner.setdefault(key, set()).add(inner_key)
        elif isinstance(node, ast.Dict):
            for key, value in zip(node.keys, node.values):
                if isinstance(key, ast.Constant) \
                        and key.value == "steps" \
                        and isinstance(value, ast.Dict):
                    for step_key, step_value in zip(
                            value.keys, value.values):
                        if isinstance(step_key, ast.Constant) \
                                and isinstance(step_key.value,
                                               str):
                            record(step_key.value, node.lineno,
                                   step_value)
    return (written,
            {key: sorted(values)
             for key, values in sorted(inner.items())},
            literals, nested, item_literals)


def _consumed_steps(tree):
    """مفاتيح steps المذكورة بالاسم في ملف مستهلك واحد."""
    aliases = _steps_aliases(tree)
    keys = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Subscript) \
                and _is_steps_expr(node.value, aliases) \
                and isinstance(node.slice, ast.Constant) \
                and isinstance(node.slice.value, str):
            keys.add(node.slice.value)
        elif isinstance(node, ast.Compare) \
                and isinstance(node.left, ast.Constant) \
                and isinstance(node.left.value, str):
            for op, comparator in zip(node.ops, node.comparators):
                if isinstance(op, (ast.In, ast.NotIn)) \
                        and _is_steps_expr(comparator, aliases):
                    keys.add(node.left.value)
        elif isinstance(node, ast.Call):
            func = node.func
            if isinstance(func, ast.Attribute) \
                    and func.attr in ("get", "setdefault") \
                    and _is_steps_expr(func.value, aliases) \
                    and node.args \
                    and isinstance(node.args[0], ast.Constant) \
                    and isinstance(node.args[0].value, str):
                keys.add(node.args[0].value)
            elif isinstance(func, ast.Attribute) \
                    and func.attr in ("assertIn", "assertNotIn") \
                    and len(node.args) >= 2 \
                    and isinstance(node.args[0], ast.Constant) \
                    and isinstance(node.args[0].value, str) \
                    and _is_steps_expr(node.args[1], aliases):
                keys.add(node.args[0].value)
    return keys


def _allowed_keys(shape):
    allowed = dict(shape.get("optional") or {})
    allowed.update(shape.get("required") or {})
    return allowed


def _type_name(value):
    if value is None:
        return "none"
    if isinstance(value, bool):
        return "bool"
    if isinstance(value, int):
        return "int"
    if type(value) is float:
        return "number"
    if isinstance(value, str):
        return "str"
    if isinstance(value, dict):
        return "dict"
    if isinstance(value, (list, tuple)):
        return "list"
    return type(value).__name__


def _type_ok(value, spec):
    """هل قيمة تطابق نوع مخطط؟ bool لا يُحسب int/number أبدًا."""
    specs = spec if isinstance(spec, tuple) else (spec,)
    for name in specs:
        if name == "any":
            return True
        if name == "none" and value is None:
            return True
        if name == "bool" and isinstance(value, bool):
            return True
        if name == "int" and isinstance(value, int) \
                and not isinstance(value, bool):
            return True
        if name == "number" \
                and type(value) in (int, float):
            return True
        if name == "str" and isinstance(value, str):
            return True
        if name == "dict" and isinstance(value, dict):
            return True
        if name == "list" and isinstance(value, (list, tuple)):
            return True
    return False


def _spec_text(spec):
    return "/".join(spec) if isinstance(spec, tuple) else spec


def _check_item_dict(path, value, item_shape, violations):
    allowed = _allowed_keys(item_shape)
    for inner_key in sorted(set(value) - set(allowed),
                            key=str):
        violations.append(
            "%s: مفتاح داخلي مجهول %r" % (path, inner_key))
    for inner_key in sorted(set(item_shape.get("required")
                                or {}) - set(value)):
        violations.append(
            "%s: مطلوب مفقود %r" % (path, inner_key))
    for inner_key in sorted(set(value) & set(allowed)):
        if not _type_ok(value[inner_key], allowed[inner_key]):
            violations.append(
                "%s.%s: نوع %s متوقع، وجد %s"
                % (path, inner_key,
                   _spec_text(allowed[inner_key]),
                   _type_name(value[inner_key])))


def _check_items(path, values, item_shape, violations):
    for index, item in enumerate(values):
        item_path = "%s[%d]" % (path, index)
        if not isinstance(item, dict):
            violations.append(
                "%s: نوع dict متوقع لعنصر القائمة، وجد %s"
                % (item_path, _type_name(item)))
            continue
        _check_item_dict(item_path, item, item_shape,
                         violations)


def validate_steps_shape(steps, shapes=None):
    """انتهاكات شكل قيم steps وقت التشغيل: قائمة نصوص عربية.

    يكشف مفتاح خطوة مجهولًا، ونوع قيمة خاطئًا، ومفتاحًا
    داخليًا مجهولًا أو مطلوبًا مفقودًا أو نوعه خاطئًا، وعناصر
    قوائم ``items`` بالمثل (حادثة SFX: عنصر حدث بـkind بدل
    event). قائمة فارغة = الشكل سليم. لا يرفع على مدخل
    مشوّه — الانتهاك نفسه هو التقرير.
    """
    if shapes is None:
        shapes = STEP_SHAPES
    if not isinstance(steps, dict):
        return ["steps: نوع dict متوقع، وجد %s"
                % _type_name(steps)]
    violations = []
    for key in sorted(steps, key=str):
        path = "steps.%s" % key
        shape = shapes.get(key)
        if shape is None:
            violations.append("%s: مفتاح خطوة بلا مخطط" % path)
            continue
        value = steps[key]
        if not _type_ok(value, shape["type"]):
            violations.append(
                "%s: نوع %s متوقع، وجد %s"
                % (path, shape["type"], _type_name(value)))
            continue
        if shape["type"] == "dict":
            _check_item_dict(path, value, shape, violations)
            for field, item_shape in sorted(
                    (shape.get("items") or {}).items()):
                field_value = value.get(field)
                if isinstance(field_value, (list, tuple)):
                    _check_items("%s.%s" % (path, field),
                                 field_value, item_shape,
                                 violations)
        elif shape["type"] == "list" and shape.get("items"):
            _check_items(path, value, shape["items"],
                         violations)
    return violations


def _static_shape_violations(written, literals, nested,
                             item_literals, shapes):
    """بوابة الشكل الساكنة على كتابات daily الحرفية.

    مفتاح مكتوب بلا مخطط ومخطط لمفتاح لم يعد يُكتب (راتشت
    اتجاهين)، وكتابة حرفية بنوع قيمة مخالف أو مفتاح داخلي
    خارج المخطط أو ناقصة مطلوبًا، وكتابة متداخلة بمفتاح
    مجهول، وعنصر append حرفي خارج مخطط عناصره.
    """
    violations = []
    without_shape = sorted(key for key in written
                           if key not in shapes)
    not_written = sorted(key for key in shapes
                         if key not in written)
    if without_shape:
        violations.append(
            "مفاتيح steps مكتوبة بلا مخطط شكل في STEP_SHAPES: "
            + ", ".join(without_shape))
    if not_written:
        violations.append(
            "مخططات STEP_SHAPES لمفاتيح لم تعد تُكتب — احذفها: "
            + ", ".join(not_written))
    for key, lineno, kind, keys, complete in literals:
        shape = shapes.get(key)
        if shape is None:
            continue
        where = "steps.%s (daily.py:%d)" % (key, lineno)
        if kind != shape["type"]:
            violations.append(
                "%s: كتابة حرفية بنوع %s والمخطط %s"
                % (where, kind, shape["type"]))
            continue
        if kind != "dict":
            continue
        allowed = _allowed_keys(shape)
        for inner_key in sorted(set(keys) - set(allowed)):
            violations.append(
                "%s: مفتاح داخلي خارج المخطط %r"
                % (where, inner_key))
        if complete:
            for inner_key in sorted(
                    set(shape.get("required") or {})
                    - set(keys)):
                violations.append(
                    "%s: كتابة حرفية ناقصة مطلوبًا %r"
                    % (where, inner_key))
    for key, inner_key, lineno in nested:
        shape = shapes.get(key)
        if shape is None:
            continue
        where = "steps.%s (daily.py:%d)" % (key, lineno)
        if shape["type"] != "dict" \
                or inner_key not in _allowed_keys(shape):
            violations.append(
                "%s: كتابة متداخلة بمفتاح داخلي خارج المخطط %r"
                % (where, inner_key))
    for key, field, lineno, keys, complete in item_literals:
        shape = shapes.get(key)
        if shape is None:
            continue
        items = shape.get("items") or {}
        item_shape = items if field is None \
            and "required" in items else items.get(field)
        where = "steps.%s%s (daily.py:%d)" % (
            key, "." + field if field else "", lineno)
        if not item_shape:
            violations.append(
                "%s: عنصر append حرفي بلا مخطط عناصر" % where)
            continue
        allowed = _allowed_keys(item_shape)
        for inner_key in sorted(set(keys) - set(allowed)):
            violations.append(
                "%s: مفتاح عنصر خارج المخطط %r"
                % (where, inner_key))
        if complete:
            for inner_key in sorted(
                    set(item_shape.get("required") or {})
                    - set(keys)):
                violations.append(
                    "%s: عنصر حرفي ناقص مطلوبًا %r"
                    % (where, inner_key))
    return violations, without_shape, not_written


def steps_contract(root, exceptions=None, shapes=None):
    """عقد مفاتيح steps وشكل قيمها بين daily ومستهلكيها.

    المستهلك = ذكر بالاسم في tests/test_daily*.py أو كود إنتاجي
    خارج daily.py نفسه. يرجع written وconsumed وunconsumed
    وnew_unconsumed (بلا ذكر ولا استثناء) وexception_now_consumed
    وexception_not_written وinner_keys_literal وshape_violations
    (بوابة الشكل الساكنة على الكتابات الحرفية) و
    steps_without_shape وshapes_not_written وok وproblems.
    """
    root = os.fspath(root)
    if exceptions is None:
        exceptions = STEPS_EXCEPTIONS
    if shapes is None:
        shapes = STEP_SHAPES
    daily_path = os.path.join(root, "lib", "daily.py")
    written, inner = {}, {}
    literals, nested, item_literals = [], [], []
    parse_errors = []
    if os.path.isfile(daily_path):
        try:
            (written, inner, literals, nested,
             item_literals) = _written_steps(_parse(daily_path))
        except (OSError, SyntaxError) as exc:
            parse_errors.append("lib/daily.py: %s" % exc)
    else:
        parse_errors.append("lib/daily.py: غير موجود")
    consumer_files = []
    tests_dir = os.path.join(root, "tests")
    if os.path.isdir(tests_dir):
        consumer_files.extend(
            os.path.join(tests_dir, name)
            for name in sorted(os.listdir(tests_dir))
            if name.startswith("test_daily") and name.endswith(".py"))
    consumer_files.extend(
        path for path in _production_files(root)
        if os.path.abspath(path) != os.path.abspath(daily_path))
    consumed = {}
    for path in consumer_files:
        try:
            keys = _consumed_steps(_parse(path))
        except (OSError, SyntaxError) as exc:
            parse_errors.append("%s: %s" % (_rel(root, path), exc))
            continue
        for key in keys:
            if key in written:
                consumed.setdefault(key, []).append(_rel(root, path))
    unconsumed = sorted(key for key in written if key not in consumed)
    new_unconsumed = [key for key in unconsumed
                      if key not in exceptions]
    now_consumed = sorted(key for key in exceptions
                          if key in consumed)
    not_written = sorted(key for key in exceptions
                         if key not in written)
    problems = []
    if new_unconsumed:
        problems.append("مفاتيح steps مكتوبة بلا مستهلك بالاسم ولا "
                        "استثناء موثق: " + ", ".join(new_unconsumed))
    if now_consumed:
        problems.append("مفاتيح في استثناءات steps صارت مستهلكة — "
                        "احذفها من الاستثناءات: "
                        + ", ".join(now_consumed))
    if not_written:
        problems.append("استثناءات steps لمفاتيح لم تعد تُكتب — "
                        "احذفها: " + ", ".join(not_written))
    (shape_violations, without_shape,
     shapes_not_written) = _static_shape_violations(
         written, literals, nested, item_literals, shapes)
    problems.extend(shape_violations)
    if parse_errors:
        problems.append("ملفات لم تُقرأ: " + "; ".join(parse_errors))
    return {
        "written": {key: sorted(lines)
                    for key, lines in sorted(written.items())},
        "consumed": {key: sorted(files)
                     for key, files in sorted(consumed.items())},
        "unconsumed": unconsumed,
        "new_unconsumed": new_unconsumed,
        "exception_now_consumed": now_consumed,
        "exception_not_written": not_written,
        "inner_keys_literal": inner,
        "shape_violations": shape_violations,
        "steps_without_shape": without_shape,
        "shapes_not_written": shapes_not_written,
        "parse_errors": parse_errors,
        "ok": not problems,
        "problems": problems,
    }


def check_all(root):
    """الحارسان معًا: {ok, problems, wiring, steps}."""
    wiring = wiring_report(root)
    steps = steps_contract(root)
    problems = wiring["problems"] + steps["problems"]
    return {"ok": not problems, "problems": problems,
            "wiring": wiring, "steps": steps}
