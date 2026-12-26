#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""أنماط استوديو فيديو من 13 مشروعًا — 2026-12-26، من الصفر.

منشور Aibdarija ‏26 ديسمبر 2026 «13 مشروع GitHub لبناء
استوديو فيديو AI» ورابطه في تعليق المؤلف لمقال Swiqa AI.
القائمة: rea-video وawesome-opus5-5-videos وlemo-opuscar
وeffectcraft وpixelfx وComfyUI وRemotion وRemotion Skills
وHyperFrames وThree.js وGSAP وBlender MCP وFFmpeg.
ادعاءات المقال: 99 ستايلًا و244 مؤثرًا و703 برومبتات.

التحقق من المصادر الأصلية 26 ديسمبر 2026: المشاريع
الثلاثة عشر موجودة، لكن «مجاني على GitHub» تخفي فروقًا:
99 ستايل lemo-opuscar (كود MIT وبرومبتات CC BY-NC بإذن
أفلام تجارية ووقت وكيل 30–60د/فيلم وTTS)، و244 مؤثر
pixelfx لألعاب متصفح لا استوديو (MIT)، وeffectcraft ‏308
مؤثرات alpha ‏(MIT/Apache، عربي/RTL تجهيز لا اكتمال)،
وRemotion ترخيص خاص مجاني تجاريًا للأفراد وفرق ≤3 وبعده
مدفوع بالمقعد/الرندر، ومهاراته بلا ترخيص ظاهر «لم أتحقق»،
وHyperFrames ‏Apache-2.0 محلي بلا علامة وخدمات HeyGen
اختيارية مدفوعة وtelemetry قابل للإيقاف، وBlender MCP
‏GPL-3.0 من v2.4.0 وتنفيذ Python حر داخل Blender،
وComfyUI ‏GPL-3.0 وأوزان/عقد بتراخيص مستقلة، وThree.js
‏MIT، وGSAP مجاني بترخيص خاص يمنع أداة أنيميشن منافسة،
وFFmpeg ‏LGPL/GPL بحسب البناء. rea-video وopus سبق
مسحهما (بندا 82 و84). رقم 703 برومبتات بلا نسبة لمشروع
مسمى في المقال: «لم أتحقق».

الحد الفاصل: لا تثبيت أداة/مهارة وكيل ولا نسخ برومبتات/
مؤثرات/وسائط، ولا حساب/مفتاح باسمه، وصوت عمر الأصلي
المطابق وحده (TTS المدمج في الستايلات مرفوض)، والمشاهد
الداعمة أسفل الصورة فقط (بند 56) وثابت قبل رندر (بند 84).
المفيد من الصفر: تدقيق كتالوج بنسب رقم لمشروعه، بوابة
ترخيص تجاري بفئته، بوابة مهارة وكيل بصلاحياتها، وصفة
مؤثر أصلية حتمية، موجز ستايل بمعاملات لا برومبت منسوخ،
وخط رندر بمراحل ورجوع للثابت.
"""

# فئات ترخيص تُقرأ قبل أي اعتماد أداة في خط ربح.
LICENSE_CLASSES = {
    "mit": "permissive", "apache-2.0": "permissive",
    "bsd": "permissive", "gpl-3.0": "copyleft",
    "gpl-2.0": "copyleft", "lgpl": "copyleft",
    "cc-by-nc-4.0": "noncommercial",
    "remotion": "headcount", "gsap": "no_competing_tool",
    "unknown": "unknown",
}

# نسبة أرقام المقال لمشاريعها كما ثبتت من مصادرها.
CLAIM_OWNERS = {99: "lemo-opuscar", 244: "pixelfx",
                308: "effectcraft"}


def catalog_claim_audit(number, claimed_owner, dated_source):
    """رقم كتالوج بنسبته لمشروعه ومصدر مؤرخ أو «لم أتحقق»."""
    if not dated_source:
        return {"ok": False, "reason": "undated_claim",
                "detail_ar": "رقم بلا مصدر مؤرخ: لم أتحقق"}
    owner = CLAIM_OWNERS.get(number)
    if owner is None:
        return {"ok": False, "reason": "unattributed_number",
                "detail_ar": "رقم %s بلا مشروع مسمى ثبتت "
                             "نسبته إليه: لم أتحقق" % number}
    if claimed_owner != owner:
        return {"ok": False, "reason": "wrong_owner",
                "detail_ar": "%s يخص %s لا %s"
                             % (number, owner, claimed_owner)}
    return {"ok": True, "number": number, "owner": owner}


def license_scope_gate(license_name, commercial=True,
                       team_size=1, distributes_code=False,
                       competing_tool=False,
                       copies_prompts=False):
    """ترخيص أداة بفئته قبل خط ربح: مجهول = فشل مغلق."""
    cls = LICENSE_CLASSES.get(
        str(license_name or "unknown").strip().lower(),
        "unknown")
    if cls == "unknown":
        return {"ok": False, "reason": "license_unverified",
                "detail_ar": "ترخيص غير ظاهر: لم أتحقق، "
                             "لا اعتماد في خط ربح"}
    if cls == "noncommercial" and copies_prompts:
        return {"ok": False, "reason": "nc_prompts_copied",
                "detail_ar": "برومبتات CC BY-NC لا تُنسخ؛ "
                             "موجز أصلي بمعاملاتنا"}
    if cls == "headcount" and commercial and team_size > 3:
        return {"ok": False, "reason": "paid_license_needed",
                "detail_ar": "فريق فوق 3: ترخيص مدفوع "
                             "بموافقة مبلغ وخدمة"}
    if cls == "no_competing_tool" and competing_tool:
        return {"ok": False, "reason": "competing_tool_banned",
                "detail_ar": "ممنوع في أداة أنيميشن منافسة"}
    note = {"permissive": "تجاري مسموح مع إبقاء الإشعار",
            "copyleft": "ربح المخرجات مسموح؛ توزيع كود "
                        "معدل بنفس الترخيص",
            "noncommercial": "صنع أفلامنا بإذن إضافي؛ لا "
                             "نسخ برومبتات ولا إعادة بيع مكتبة",
            "headcount": "مجاني تجاريًا لفرد/فريق ≤3",
            "no_competing_tool": "مجاني تجاريًا بلا أداة "
                                 "أنيميشن منافسة"}[cls]
    return {"ok": True, "class": cls, "note_ar": note,
            "copyleft_on_distribution": bool(
                cls == "copyleft" and distributes_code)}


def agent_skill_gate(executes_code=False, downloads=False,
                     telemetry=False, telemetry_off=False,
                     network_exposed=False, safe_mode=False,
                     needs_account=False, paid_approved=False):
    """مهارة وكيل بصلاحياتها: تنفيذ/تنزيل بمراجعة وحصر."""
    if network_exposed:
        return {"ok": False, "reason": "network_exposed",
                "detail_ar": "قناة تحكم مكشوفة للشبكة بلا "
                             "مصادقة: مرفوضة، localhost فقط"}
    if telemetry and not telemetry_off:
        return {"ok": False, "reason": "telemetry_on",
                "detail_ar": "telemetry افتراضي يُطفأ قبل "
                             "أي تشغيل"}
    if needs_account and not paid_approved:
        return {"ok": False, "reason": "account_or_paid",
                "detail_ar": "حساب/مدفوع بلا موافقة مبلغ "
                             "وخدمة وحساب صاحبها"}
    return {"ok": True,
            "review_required": bool(executes_code or downloads),
            "safe_mode": bool(safe_mode),
            "detail_ar": "تنفيذ كود/تنزيل بمراجعة صلاحيات "
                         "ونسخة عمل وموافقة محفوظة"
                         if executes_code or downloads
                         else "بلا تنفيذ/تنزيل معلن"}


def effect_recipe(name, duration_s, seed, zone="below_picture",
                  top_text=False, voice="omar_original",
                  still_approved=False):
    """وصفة مؤثر أصلية حتمية أسفل الصورة وبصوت عمر وحده."""
    if not name or not str(name).strip():
        return {"ok": False, "reason": "name_required"}
    if not (0 < float(duration_s) <= 10):
        return {"ok": False, "reason": "bad_duration",
                "detail_ar": "مؤثر داعم ≤10 ثوانٍ"}
    if zone != "below_picture" or top_text:
        return {"ok": False, "reason": "zone_violation",
                "detail_ar": "مشهد داعم أسفل الصورة فقط "
                             "ونص أعلى الصورة ممنوع"}
    if voice != "omar_original":
        return {"ok": False, "reason": "voice_substitute",
                "detail_ar": "TTS/صوت مولد بديل عن عمر مرفوض"}
    if not still_approved:
        return {"ok": False, "reason": "still_first",
                "detail_ar": "صورة ثابتة معتمدة قبل الرندر"}
    return {"ok": True, "name": str(name).strip(),
            "duration_s": float(duration_s), "seed": seed,
            "deterministic": True, "zone": zone}


def style_brief(palette, camera, lighting, arabic_rtl=False,
                copied_prompt=False):
    """ستايل سينمائي بمعاملات أصلية لا برومبت كتالوج منسوخ."""
    if copied_prompt:
        return {"ok": False, "reason": "copied_prompt",
                "detail_ar": "برومبت ستايل الغير لا يُنسخ؛ "
                             "معاملات بصياغتنا"}
    missing = [k for k, v in (("palette", palette),
                              ("camera", camera),
                              ("lighting", lighting)) if not v]
    if missing:
        return {"ok": False, "reason": "brief_incomplete",
                "missing": missing}
    return {"ok": True, "palette": palette, "camera": camera,
            "lighting": lighting,
            "rtl_check_required": bool(arabic_rtl),
            "detail_ar": "نص عربي يُفحص RTL بخط عربي قبل "
                         "الرندر" if arabic_rtl else "بلا نص"}


def render_pipeline_plan(stages, fallback_stills=True,
                         cost_units=None):
    """خط رندر بمراحل معلنة ورجوع ثابت فلا يتوقف النشر."""
    required = ("plan", "still", "render", "qa")
    stages = tuple(stages or ())
    missing = [s for s in required if s not in stages]
    if missing:
        return {"ok": False, "reason": "stage_missing",
                "missing": missing,
                "detail_ar": "خطة/ثابت/رندر/فحص كلها قبل "
                             "اعتماد خط"}
    if not fallback_stills:
        return {"ok": False, "reason": "no_fallback",
                "detail_ar": "فشل رندر يعني ثابتًا لا توقف نشر"}
    return {"ok": True, "stages": list(stages),
            "cost_units": cost_units if cost_units is not None
            else "غير متاح",
            "detail_ar": "كلفة بوحداتها أو «غير متاح» لا صفر"}


def plan_video_studio13_patterns(cfg=None):
    """خطة يومية: كتالوج 13 بتراخيصه ووصفة مؤثر أصلية."""
    gates = [
        catalog_claim_audit(99, "lemo-opuscar", "2026-12-26"),
        catalog_claim_audit(244, "pixelfx", "2026-12-26"),
        license_scope_gate("remotion", team_size=1),
        license_scope_gate("unknown"),
        agent_skill_gate(executes_code=True, downloads=True,
                         telemetry=True, telemetry_off=True),
        effect_recipe("نبضة ضوء أسفل الإطار", 2.0, seed=7,
                      still_approved=True),
        style_brief("دافئة ترابية", "ثابتة", "جانبية ناعمة",
                    arabic_rtl=True),
        render_pipeline_plan(
            ("plan", "still", "render", "qa")),
    ]
    return {
        "paid": False, "network": False, "ok": True,
        "gates": gates,
        "detail_ar": "استوديو 13 مشروعًا: رقم بنسبته "
                     "(99 lemo/244 pixelfx/308 effectcraft/"
                     "703 لم أتحقق)، ترخيص بفئته قبل الربح "
                     "(Remotion ≤3 وGPL توزيع وNC بلا نسخ)، "
                     "مهارة وكيل بصلاحيات محصورة، مؤثر "
                     "أصلي أسفل الصورة بصوت عمر وحده، "
                     "وخط رندر برجوع ثابت — بلا تثبيت أداة",
    }
