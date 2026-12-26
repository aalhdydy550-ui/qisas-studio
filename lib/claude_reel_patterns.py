#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""أنماط مونتاج ريلز بوكيل كود — 2026-12-26، من الصفر.

منشور Muhammed Aladawy ‏25 ديسمبر 2026 19:50 القاهرة:
فيديو يوتيوب «How to Edit Premium Instagram Reels Using
ONLY Claude! (Full Breakdown)» ورابطه في أول تعليق
(7g9Qm1e00zU، نُشر 5 نوفمبر 2026 بحسب فهرس بحث، وOCR
المنشور يظهر 119K مشاهدة و18:22). تعليق 26 ديسمبر يقول
إن المهارة في دورة صاحب الفيديو المدفوعة بـ299$ — رقم
تعليق لا مصدر رسمي، فهو «لم أتحقق» ولا يُدفع بلا موافقة
مبلغ وخدمة. ملخصات الفيديو المفهرسة (howtos.video
وmoderncreator.app، قراءة 26 ديسمبر): Claude Code +
Remotion، مجلد مراجع ~14 فيديو و120 لقطة شاشة في Figma
وتفكيك مكتوب، حزمة مهارة بثلاثة أجزاء (كتاب قواعد
بمقاسات/مسافات/easing، كتاب مظهر، مكتبة ~200 أنيميشن
بأوراق keyframe)، مفاتيح (كابشنات، قوائم، UI pops،
هوكات، مشاهد كاملة)، تخطيط مشهد بمشهد من منظور المشاهد
~15 دقيقة، 4 خيارات تصميم لكل مشهد، مسودة أولى ~40
دقيقة ومراجعة ~10 دقائق، والمجموع ~ساعة ونصف. هوك قوي
بثلاثة أجزاء (متكلم مرئي، نص يبرز سبب المشاهدة، مرئي
داعم) وكابشن بخطين. Claude Code نفسه يحتاج خطة مدفوعة
(Pro/Max) بحسب أدلة الاستخدام المفهرسة.

الحد الفاصل: لا شراء دورة/مهارة ولا نسخها، لا حساب/خطة
باسمه، لا إعادة استخدام مراجع الغير وسيطًا، وصوت عمر
الأصلي المطابق حرفيًا وحده، ونص أسفل الصورة فقط.
المفيد من الصفر: مجموعة مراجع للدراسة لا للنشر، تفكيك
مكتوب بمفاتيح، حزمة مهارة ثلاثية من أصولنا، تخطيط
مشهد-عبارة قبل البناء، خيارات تصميم معدودة، وميزانية
مراجعة بزمن مقاس.
"""

# مفاتيح التفكيك كما في ملخص الفيديو، بصياغتنا.
BREAKDOWN_KEYS = ("captions", "listicles", "ui_pops",
                  "hooks", "full_screen")


def claim_gate(free_video=True, skill_price_usd=None,
               skill_price_source=None,
               agent_plan_paid=True):
    """«مجاني» مفصول: فيديو مجاني لا يعني مهارة مجانية."""
    if skill_price_usd is not None and not skill_price_source:
        return {"ok": False, "reason": "price_unverified",
                "detail_ar": "سعر مهارة %s$ بلا مصدر رسمي: "
                             "لم أتحقق" % skill_price_usd}
    return {"ok": True, "free_video": bool(free_video),
            "agent_plan_paid": bool(agent_plan_paid),
            "detail_ar": "الفيديو مجاني والوكيل بخطة مدفوعة "
                         "والمهارة بسعرها الرسمي وحده"}


def reference_set_gate(n_videos, n_screenshots,
                       study_only=True, reuse_media=False):
    """مراجع للدراسة بأعداد كافية، ولا وسيط منها يُنشر."""
    if reuse_media:
        return {"ok": False, "reason": "media_reuse",
                "detail_ar": "مرجع الغير للدراسة لا للنشر"}
    if not study_only:
        return {"ok": False, "reason": "not_study_only",
                "detail_ar": "مجموعة مراجع بلا حد دراسة مرفوضة"}
    if n_videos < 10 or n_screenshots < 50:
        return {"ok": False, "reason": "thin_reference_set",
                "detail_ar": "مراجع قليلة (%s فيديو/%s لقطة): "
                             "أسلوب بصفات لا بأمثلة"
                             % (n_videos, n_screenshots)}
    return {"ok": True, "n_videos": n_videos,
            "n_screenshots": n_screenshots}


def style_breakdown(keys):
    """تفكيك مكتوب بمفاتيح كاملة قبل أي بناء."""
    missing = [k for k in BREAKDOWN_KEYS if k not in keys]
    if missing:
        return {"ok": False, "reason": "keys_missing",
                "missing": missing,
                "detail_ar": "تفكيك ناقص مفاتيح: %s"
                             % "، ".join(missing)}
    return {"ok": True, "keys": list(BREAKDOWN_KEYS)}


def skill_pack_gate(rule_book, look_book, animation_library,
                    own_assets=True):
    """حزمة مهارة ثلاثية من أصولنا: قواعد ومظهر ومكتبة."""
    if not own_assets:
        return {"ok": False, "reason": "copied_pack",
                "detail_ar": "حزمة مهارة منسوخة مرفوضة"}
    missing = [name for name, part in
               (("rule_book", rule_book),
                ("look_book", look_book),
                ("animation_library", animation_library))
               if not part]
    if missing:
        return {"ok": False, "reason": "pack_incomplete",
                "missing": missing,
                "detail_ar": "حزمة ناقصة: %s"
                             % "، ".join(missing)}
    return {"ok": True,
            "detail_ar": "قواعد بمقاسات ومظهر بأصولنا "
                         "ومكتبة أنيميشن أصلية"}


def scene_plan_gate(n_lines, options_per_scene,
                    viewer_minutes, plan_before_build=True):
    """تخطيط عبارة-عبارة من منظور المشاهد قبل البناء."""
    if not plan_before_build:
        return {"ok": False, "reason": "build_before_plan",
                "detail_ar": "بناء قبل خطة مشهد مرفوض"}
    if n_lines <= 0:
        return {"ok": False, "reason": "no_lines",
                "detail_ar": "خطة بلا عبارات سكربت"}
    if options_per_scene < 2:
        return {"ok": False, "reason": "single_option",
                "detail_ar": "خيار تصميم واحد لكل مشهد: "
                             "لا مقارنة"}
    if viewer_minutes < 5:
        return {"ok": False, "reason": "thin_viewer_plan",
                "detail_ar": "تخطيط منظور مشاهد %s دقائق "
                             "أقل من أن يحسم" % viewer_minutes}
    return {"ok": True, "n_lines": n_lines,
            "options_per_scene": options_per_scene}


def hook_triple(actor_visible, text_reason, visual_support,
                text_below_picture=True):
    """هوك ثلاثي بحدودنا: فاعل مرئي ونص أسفل ومرئي داعم."""
    if not text_below_picture:
        return {"ok": False, "reason": "text_above_picture",
                "detail_ar": "نص أعلى الصورة ممنوع دائمًا"}
    missing = [name for name, part in
               (("actor_visible", actor_visible),
                ("text_reason", text_reason),
                ("visual_support", visual_support))
               if not part]
    if missing:
        return {"ok": False, "reason": "hook_incomplete",
                "missing": missing,
                "detail_ar": "هوك ناقص: %s" % "، ".join(missing)}
    return {"ok": True,
            "detail_ar": "فاعل مرئي ونص سبب أسفل الصورة "
                         "ومرئي داعم في أول ثوانٍ"}


def caption_style_gate(frozen_text=True, omar_original=True,
                       below_picture=True, phrase_sync=True):
    """كابشن من المجمد حرفيًا بصوت عمر أسفل الصورة متزامنًا."""
    if not omar_original:
        return {"ok": False, "reason": "voice_substitute",
                "detail_ar": "صوت عمر الأصلي المطابق وحده"}
    if not frozen_text:
        return {"ok": False, "reason": "unfrozen_caption",
                "detail_ar": "نص كابشن من السكربت المجمد حرفيًا"}
    if not below_picture:
        return {"ok": False, "reason": "text_above_picture",
                "detail_ar": "نص أسفل الصورة فقط"}
    if not phrase_sync:
        return {"ok": False, "reason": "caption_desync",
                "detail_ar": "كابشن عبارة عبارة مع الصوت"}
    return {"ok": True}


def revision_budget(draft_minutes, revision_minutes,
                    rounds, measured=True):
    """زمن مسودة ومراجعة مقاس لا ادعاء سرعة."""
    if not measured:
        return {"ok": False, "reason": "unmeasured_time",
                "detail_ar": "زمن مونتاج بلا قياس: لم أتحقق"}
    if rounds < 1:
        return {"ok": False, "reason": "no_review_round",
                "detail_ar": "مسودة أولى بلا جولة مراجعة"}
    total = draft_minutes + revision_minutes * rounds
    return {"ok": True, "total_minutes": total,
            "detail_ar": "مسودة %sد ومراجعة %sد×%s = %sد"
                         % (draft_minutes, revision_minutes,
                            rounds, total)}


def plan_claude_reel_patterns(cfg=None):
    """خطة يومية: مراجع دراسة وحزمة أصلية وخطة مشهد."""
    gates = [
        claim_gate(skill_price_usd=299,
                   skill_price_source=None),
        reference_set_gate(14, 120),
        style_breakdown(BREAKDOWN_KEYS),
        skill_pack_gate(True, True, True),
        scene_plan_gate(12, 4, 15),
        hook_triple(True, True, True),
        caption_style_gate(),
        revision_budget(40, 10, 2),
    ]
    return {
        "paid": False, "network": False, "ok": True,
        "gates": gates,
        "detail_ar": "مونتاج وكيل: فيديو مجاني ومهارة "
                     "299$ لم أتحقق ووكيل مدفوع، مراجع "
                     "14/120 للدراسة لا النشر، تفكيك "
                     "بمفاتيح وحزمة ثلاثية أصلية، خطة "
                     "مشهد قبل بناء و4 خيارات، هوك ثلاثي "
                     "وكابشن مجمد بصوت عمر أسفل الصورة، "
                     "ومراجعة بزمن مقاس — بلا شراء مهارة",
    }
