#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""أنماط منصة فيديو باللهجة — 2026-12-27، من الصفر.

منشور الصادق حمد 26 ديسمبر 2026 13:16 القاهرة في مجموعة
فيسبوك: «منصة سودانية بتحوّل كلامك لفيديو قصير جاهز» —
تكتب الفكرة فتكتب المشاهد، صور ومقاطع متحركة لكل مشهد،
صوت سوداني، موسيقى، قوالب bold/story/cards، عمودي
1080x1920، سجل فيديوهات بحالة وتحميل، من المتصفح،
«مجانية»، وتسجيل بإيميل أو جوجل. لا اسم منصة ولا رابط
في المنشور، و91 تعليقًا قُرئت من 95 أغلبها «الرابط»
بلا رد رابط ظاهر، وبحث الويب بالعربي والإنجليزي لم يجد
المنصة المقصودة (النتائج أصوات سودانية أخرى مدفوعة
جزئيًا) — فهويتها وحدود مجانيتها وعلامتها وحقوقها
التجارية كلها «لم أتحقق».

الحد الفاصل: لا تسجيل/دخول باسمه، لا تعليق طُعم لطلب
الرابط، لا صوت لهجة مولّد بديل عن عمر الأصلي المطابق،
لا موسيقى فوق الراوي، نص أسفل الصورة فقط. المفيد من
الصفر: بوابة ادعاء منصة بلا اسم/رابط، خطة فكرة-إلى-
مشاهد بمصدر كل مشهد، قوالب بمناطق أمان، سجل رندر
بحالات، ومسار متصفح بلا تثبيت بحدود بيانات معلنة.
"""

_TEMPLATES = {
    "bold": {"caption_scale": 1.15, "safe_bottom_px": 260},
    "story": {"caption_scale": 1.0, "safe_bottom_px": 240},
    "cards": {"caption_scale": 0.95, "safe_bottom_px": 280},
}
_STATES = ("queued", "rendering", "ready", "failed")
_NEXT = {"queued": "rendering", "rendering": "ready",
         "failed": "queued"}


def platform_claim_gate(name, url, free_limits, watermark,
                        commercial_rights, music_can_disable):
    """ادعاء منصة: اسم ورابط وحدود وحقوق أو «لم أتحقق»."""
    missing = []
    if not name:
        missing.append("name")
    if not url:
        missing.append("url")
    if not free_limits:
        missing.append("free_limits")
    if watermark is None:
        missing.append("watermark")
    if not commercial_rights:
        missing.append("commercial_rights")
    if music_can_disable is None:
        missing.append("music_can_disable")
    return {"ok": not missing, "missing": missing,
            "reason": "verified" if not missing else "unverified",
            "detail_ar": ("منصة موثقة الاسم والرابط والحدود "
                          "والحقوق" if not missing else
                          "منصة «لم أتحقق»: ناقص %s، لا تسجيل "
                          "ولا تعليق طُعم" % "، ".join(missing))}


def idea_to_scenes_plan(phrases, hook_ok, image_sources):
    """فكرة إلى مشاهد: عبارة لكل مشهد ومصدر صورة لكلٍّ."""
    ph = [str(p).strip() for p in (phrases or []) if str(p).strip()]
    src = list(image_sources or [])
    if not ph:
        return {"ok": False, "reason": "no_phrases"}
    if not hook_ok:
        return {"ok": False, "reason": "hook_gate_failed"}
    if len(src) != len(ph) or any(
            s not in ("generated", "own_upload", "licensed")
            for s in src):
        return {"ok": False, "reason": "scene_source_missing"}
    return {"ok": True,
            "scenes": [{"phrase": p, "image_source": s,
                        "caption_below_picture": True}
                       for p, s in zip(ph, src)],
            "detail_ar": "%d مشهدًا عبارة-عبارة بمصدر صورة "
                         "مسجل وكابشن أسفل الصورة" % len(ph)}


def template_route(template, width, height, caption_pos):
    """قالب عمودي بمنطقة أمان وكابشن أسفل الصورة فقط."""
    if template not in _TEMPLATES:
        return {"ok": False, "reason": "unknown_template"}
    if caption_pos != "below_picture":
        return {"ok": False, "reason": "caption_not_below"}
    if not width or not height or height <= width:
        return {"ok": False, "reason": "not_vertical"}
    t = _TEMPLATES[template]
    scale = height / 1920.0
    return {"ok": True, "template": template,
            "caption_scale": t["caption_scale"],
            "safe_bottom_px": round(t["safe_bottom_px"] * scale),
            "detail_ar": "قالب %s عمودي %dx%d بمنطقة أمان "
                         "سفلية وكابشن أسفل الصورة"
                         % (template, width, height)}


def dialect_voice_gate(voice_source, music_db, music_off):
    """صوت اللهجة المولّد لا بديل عن عمر؛ موسيقى تحت الراوي."""
    if voice_source != "omar_original":
        return {"ok": False, "reason": "voice_not_omar"}
    if not music_off and (music_db is None or music_db > -20):
        return {"ok": False, "reason": "music_too_loud"}
    return {"ok": True,
            "detail_ar": "صوت عمر الأصلي وحده والموسيقى "
                         + ("مطفأة" if music_off
                            else "تحت الراوي %sdB" % music_db)}


def render_library_plan(entries):
    """سجل فيديوهات: صفحة وحالة وتحميل لكل فيديو، بلا كتابة فوق."""
    out = []
    for e in entries or []:
        state = e.get("state")
        if state not in _STATES or not e.get("id"):
            return {"ok": False, "reason": "bad_entry"}
        out.append({"id": e["id"], "state": state,
                    "next_state": _NEXT.get(state),
                    "downloadable": state == "ready",
                    "overwrite_original": False})
    return {"ok": bool(out), "entries": out,
            "detail_ar": "سجل رندر %d فيديو بحالات وتحميل "
                         "الجاهز فقط وبلا كتابة فوق الأصل"
                         % len(out)}


def browser_only_gate(install_needed, account_owner,
                      data_leaves_device_disclosed):
    """من المتصفح بلا تثبيت: حساب بيده وبيانات معلنة."""
    if install_needed:
        return {"ok": False, "reason": "install_needed"}
    if account_owner != "user_own_step":
        return {"ok": False, "reason": "account_not_users_step"}
    if not data_leaves_device_disclosed:
        return {"ok": False, "reason": "data_flow_undisclosed"}
    return {"ok": True,
            "detail_ar": "مسار متصفح بلا تثبيت، التسجيل خطوة "
                         "المستخدم، وخروج النص/الصور لخادم "
                         "المنصة معلن قبل أي رفع"}


def plan_dialect_video_platform_patterns(cfg=None):
    gates = [
        platform_claim_gate(None, None, None, None, None, None),
        idea_to_scenes_plan(["هبة رفضت التوقيع", "خسرت وظيفتها"],
                            True, ["generated", "own_upload"]),
        template_route("cards", 720, 1280, "below_picture"),
        dialect_voice_gate("omar_original", -26, False),
        render_library_plan([{"id": "v1", "state": "ready"},
                             {"id": "v2", "state": "rendering"}]),
        browser_only_gate(False, "user_own_step", True),
    ]
    return {"paid": False, "network": False,
            # الأولى ادعاء المنشور نفسه «لم أتحقق» عمدًا:
            # رفضها هو النتيجة الصحيحة لا فشل الخطة.
            "ok": all(g["ok"] for g in gates[1:]),
            "gates": gates,
            "detail_ar": "منصة فيديو باللهجة: ادعاء بلا اسم/"
                         "رابط «لم أتحقق» ومشاهد عبارة-عبارة "
                         "وقوالب بمناطق أمان وصوت عمر وحده "
                         "وسجل رندر بحالات"}
