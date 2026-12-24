# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختيار تلقائي للمهارات والمشروعات + بوابة تقييم قبل النشر
(2026-12-24، أمر المستخدم: «خلي المساعد يختار المهارات
والمشروعات المناسبه للفيديو بنفسه يفكر ويحلل ويقييم الفيديو
قبل النشر»).

من الصفر، بلا أمر جديد، موصول steps.auto_select في الخطة
اليومية. الجرد أسماء حقيقية من ~/workspace/custom-skills/
و~/opt/ ووحدات الاستوديو بتاريخ البناء؛ أداة غير موجودة في
الجرد لا تُختار أبدًا (لا أسماء مخترعة). الحدود الثابتة:
صوت عمر الأصلي المطابق دائمًا ولا بديل، Flow/Veo Lite أساسي
الفيلم وGoogle Vids احتياطي، explainer-video مشاهد داعمة
محلية فقط أسفل الصورة، YOLO مؤشر مساعد معزول في الـhome
لا بديل عن العين ولا كود/أوزان في المستودع، youtube-agent
إرشادي إنجليزي لا يحل محل بواباتنا، Cinetic لا يُشغَّل،
لا جسور كوكيز ولا تسجيل/دخول باسمه ولا مبلغ بلا موافقة.

بوابة التقييم فشل مغلق: كل فحص بلا دليل = فشل مسجل لا نجاح
صامت، والحكم واحد: جاهز / إصلاح محدد / موقوف. الإصلاح
التلقائي يُسمّى فقط حيث يملكه المساعد بلا كسر تجميد سكربت
أو مساس بتسجيل عمر أو موعد نشر.
"""

from __future__ import annotations

# الجرد الحقيقي: (الاسم، النوع، الحد/الملاحظة)
CATALOG = (
    ("hook-kit", "مهارة", "هوك فعل+نتيجة وبوابات 38/41/45/47"),
    ("senses-kit", "مهارة", "حواس محلية: whisper/VAD/OCR/YOLO مساعد"),
    ("explainer-video", "مهارة+مشروع", "مشاهد داعمة محلية فقط أسفل الصورة"),
    ("flow-look", "مهارة", "Flow/Veo Lite أساسي الفيلم المشروع"),
    ("google-vids-patterns", "مهارة", "Google Vids احتياطي الفيلم"),
    ("cinematic-animation", "مهارة", "انضباط لقطات الفيلم المتحرك"),
    ("higgsfield-patterns", "مهارة", "كاميرا/نبضات/استمرارية حرفية"),
    ("motion-direction-patterns", "مهارة", "قرار إخراج حركة واحد بند 67"),
    ("scene-style", "مهارة", "أساليب مشاهد متسقة مع الصوت"),
    ("persona-video-kit", "مهارة", "هوية بصرية وكتلة استمرارية بند 64"),
    ("pipeline-kit", "مهارة", "حزمة منصات من فكرة بند 66"),
    ("moneyprinter-patterns", "مهارة", "موضوع إلى موجز بحدودنا بند 68"),
    ("ypp-funnel-patterns", "مهارة", "قمع YPP وعين المراجع بند 63"),
    ("studio_produce", "مهارة", "إنتاج الاستوديو اليومي"),
    ("studio_thumbnail", "مهارة", "مصغرة رقم+وجه بند 36/58"),
    ("studio_karaoke-ass", "مهارة", "كابشن عبارة عبارة أسفل الصورة"),
    ("studio_whisper-ass", "مهارة", "توقيت كابشن من الصوت الفعلي"),
    ("studio_fx", "مهارة", "مؤثرات متناثرة منخفضة SFX Kit بند 53"),
    ("studio_quote-cards", "مهارة", "بطاقات اقتباس مستقلة"),
    ("video-skills-10", "مهارة", "مهارات فيديو عامة من الصفر"),
    ("gpt-code-video-skills", "مهارة", "مشاهد مرسومة بالكود"),
    ("html-frame", "مهارة", "تكوين فيديو تصريحي seekable"),
    ("take-kit", "مهارة", "اختيار أفضل لقطة/محاولة"),
    ("remake-kit", "مهارة", "إعادة تغليف بعد قياس 48 ساعة"),
    ("antialgorithm", "مهارة", "مضاد الافتراضي في العنوان/الهوك"),
    ("fb-posts-patterns", "مهارة", "أنماط منشورات فيسبوك"),
    ("facebook_caption_compliance_check", "مهارة",
     "فحص كابشن فيسبوك قبل النشر"),
    ("scheduled_publish_approval_timing", "مهارة",
     "توقيت موافقة النشر المجدول"),
    ("trial_video_playback_check", "مهارة", "فحص تشغيل تجريبي"),
    ("yolo", "مشروع", "YOLO11n معزول ~/opt/yolo مؤشر مساعد فقط"),
    ("youtube-agent-skill", "مشروع",
     "إرشادي إنجليزي ~/opt لا يحل محل بواباتنا"),
    ("botark", "مشروع", "غرفة إنتاج بلا حساب ~/opt/botark"),
    ("lightpanda", "مشروع", "قراءة صفحات عامة محلية"),
    ("rustxng", "مشروع", "بحث محلي loopback بلا مفاتيح"),
    ("agent-reach", "مشروع", "وصول بحثي بلا كوكيز حساب"),
    ("opencode", "مشروع", "وكيل برمجة محلي عند حاجة حقيقية"),
)
_CATALOG_NAMES = frozenset(c[0] for c in CATALOG)

# مستبعد دائمًا مع السبب — لا يُختار مهما كان النوع.
ALWAYS_EXCLUDED = (
    ("cinetic", "لا يُشغَّل؛ أنماطه مبنية فقط بند 51"),
    ("voice-clone-tts", "لا استنساخ/بديل عن صوت عمر الأصلي"),
    ("banana3-25d-parallax", "بارالاكس/تحريك محلي ممنوع في الخط"),
    ("muse-glimmer-patterns", "بوابة مقفلة بلا إقرار استخدام مشروع"),
    ("hermes-patterns", "أنماط فقط، لا تشغيل وكيل خارجي على الحساب"),
)

VIDEO_TYPES = ("daily_story", "top_shorts", "weekly_long",
               "riddle_reel", "manga", "novel", "quote")
PLATFORMS = ("facebook", "youtube", "tiktok", "webtoon")


def _pick(selected, excluded, name, reason):
    if name not in _CATALOG_NAMES:
        excluded.append({"name": name,
                         "reason_ar": "غير موجود في الجرد الحقيقي"})
        return
    if name not in [s["name"] for s in selected]:
        selected.append({"name": name, "reason_ar": reason})


def select_tools(features=None) -> dict:
    """اختيار المهارات/المشروعات المناسبة من خصائص الفيديو.

    features: video_type, platform, has_number_or_deadline,
    omar_recording (bool), scenes_available (bool),
    film_clips_available (bool), previous_numbers (bool).
    بلا تسجيل عمر مطابق: الحكم موقوف صوتًا مهما اختير.
    """
    f = dict(features or {})
    vtype = f.get("video_type") or "daily_story"
    platform = f.get("platform") or "facebook"
    if vtype not in VIDEO_TYPES:
        return {"ok": False, "reason": "unknown_video_type",
                "selected": [], "excluded": [],
                "detail_ar": "نوع فيديو مجهول: %s — فشل مغلق" % vtype}
    if platform not in PLATFORMS:
        return {"ok": False, "reason": "unknown_platform",
                "selected": [], "excluded": [],
                "detail_ar": "منصة مجهولة: %s — فشل مغلق" % platform}
    selected, excluded = [], [
        {"name": n, "reason_ar": r} for n, r in ALWAYS_EXCLUDED]
    omar = bool(f.get("omar_recording"))
    film = bool(f.get("film_clips_available"))
    number = bool(f.get("has_number_or_deadline"))

    if vtype in ("daily_story", "top_shorts", "weekly_long"):
        _pick(selected, excluded, "hook-kit",
              "هوك وبوابات خصم/ثمن قبل التجميد")
        _pick(selected, excluded, "persona-video-kit",
              "هوية بصرية وكتلة استمرارية لكل مشهد")
        _pick(selected, excluded, "scene-style",
              "مشاهد متزامنة مع عبارات الصوت")
        _pick(selected, excluded, "studio_produce", "إنتاج الخط اليومي")
        _pick(selected, excluded, "studio_karaoke-ass",
              "كابشن أسفل الصورة عبارة عبارة")
        _pick(selected, excluded, "studio_whisper-ass",
              "توقيت كابشن من صوت عمر الفعلي لا تناسبي")
        _pick(selected, excluded, "senses-kit",
              "قياس استقبال التسجيل وفحص إطار الافتتاح")
        _pick(selected, excluded, "yolo",
              "مؤشر حضور شخص في إطار الافتتاح مساعد للعين")
        _pick(selected, excluded, "studio_fx",
              "مؤثرات متناثرة منخفضة وغيابها لا يعطل")
        _pick(selected, excluded, "pipeline-kit",
              "حزمة منصات واحدة من الفكرة")
        if film:
            _pick(selected, excluded, "flow-look",
                  "فيلم متحرك أساسي مشروع")
            _pick(selected, excluded, "cinematic-animation",
                  "انضباط لقطات الفيلم")
            _pick(selected, excluded, "higgsfield-patterns",
                  "كاميرا واحدة لكل نبضة واستمرارية حرفية")
            excluded.append({"name": "google-vids-patterns",
                             "reason_ar": "احتياطي فقط عند غياب Flow"})
        else:
            _pick(selected, excluded, "google-vids-patterns",
                  "احتياطي فيلم مشروع عند غياب مقاطع Flow")
            excluded.append({"name": "flow-look",
                             "reason_ar": "لا مقاطع متاحة؛ ثابت/احتياطي "
                                          "ولا يتوقف النشر"})
        if number:
            _pick(selected, excluded, "explainer-video",
                  "مشهد داعم واحد أسفل الصورة يعرض الرقم/المهلة")
            _pick(selected, excluded, "motion-direction-patterns",
                  "قرار حركة واحد للمشهد الداعم بند 67")
        else:
            excluded.append({"name": "explainer-video",
                             "reason_ar": "لا رقم/مهلة/مقارنة فلا مشهد "
                                          "داعم بند 56"})
        if vtype == "weekly_long":
            _pick(selected, excluded, "studio_thumbnail",
                  "مصغرة رقم واحد ووجه واحد بند 58")
            _pick(selected, excluded, "ypp-funnel-patterns",
                  "ساعات مشاهدة وعين مراجع قبل التقديم")
            _pick(selected, excluded, "take-kit", "اختيار أفضل محاولة")
        if platform == "youtube":
            _pick(selected, excluded, "youtube-agent-skill",
                  "درجة هوك/عنوان إرشادية فقط بجانب بواباتنا")
            _pick(selected, excluded, "ypp-funnel-patterns",
                  "قمع ربح وعين مراجع")
        if platform == "facebook":
            _pick(selected, excluded, "fb-posts-patterns",
                  "أنماط منشور فيسبوك")
            _pick(selected, excluded,
                  "facebook_caption_compliance_check",
                  "فحص كابشن فيسبوك قبل النشر")
    elif vtype == "riddle_reel":
        _pick(selected, excluded, "hook-kit", "سؤال مفتوح بلا طُعم رقم")
        _pick(selected, excluded, "studio_produce", "إنتاج الريل")
        _pick(selected, excluded, "studio_karaoke-ass",
              "كابشن أسفل الصورة")
        _pick(selected, excluded, "senses-kit", "فحص إطار الافتتاح")
        _pick(selected, excluded, "yolo", "مؤشر حضور مساعد")
        excluded.append({"name": "explainer-video",
                         "reason_ar": "ريل ألغاز لا مشهد داعم إلا برقم"})
    elif vtype == "manga":
        _pick(selected, excluded, "senses-kit",
              "بوابة نص لوحات: لا عربي في نسخة الرفع")
        _pick(selected, excluded, "yolo",
              "مؤشر أشخاص في الغلاف/اللوحات مساعد")
        _pick(selected, excluded, "persona-video-kit",
              "مرجع شخصيات واستمرارية")
        _pick(selected, excluded, "studio_thumbnail",
              "مصغرة مقروءة يدوية لا قص تلقائي")
        excluded.append({"name": "flow-look",
                         "reason_ar": "مانجا لوحات ثابتة لا فيلم"})
    elif vtype == "novel":
        _pick(selected, excluded, "fb-posts-patterns",
              "منشور فصل بصورة عبر Business Suite")
        _pick(selected, excluded, "senses-kit",
              "فحص صورة الفصل ونصها")
        excluded.append({"name": "studio_karaoke-ass",
                         "reason_ar": "فصل نصي لا كابشن فيديو"})
    elif vtype == "quote":
        _pick(selected, excluded, "studio_quote-cards",
              "بطاقة اقتباس مستقلة")
        excluded.append({"name": "hook-kit",
                         "reason_ar": "اقتباس لا يعوّض موعد قصة بند 62"})

    blocked = []
    if vtype in ("daily_story", "top_shorts", "weekly_long",
                 "riddle_reel") and not omar:
        blocked.append("لا تسجيل عمر أصلي مطابق — الإنتاج موقوف "
                       "ولا بديل صوتي أبدًا")
    return {
        "ok": not blocked, "video_type": vtype, "platform": platform,
        "selected": selected, "excluded": excluded,
        "blocked_ar": blocked,
        "voice_rule_ar": "صوت عمر محسن الأصلي المطابق حرفيًا دائمًا",
        "detail_ar": ("اختيار تلقائي %s/%s: %d مختارًا و%d مستبعدًا "
                      "بسبب لكل واحد%s"
                      % (vtype, platform, len(selected), len(excluded),
                         "؛ موقوف: " + "؛ ".join(blocked) if blocked
                         else "")),
    }


# فحوص بوابة ما قبل النشر: (المفتاح، الاسم، الإصلاح التلقائي أو None)
GATE_CHECKS = (
    ("script_hook", "سكربت/هوك: خصم وثمن أول 10 ثوانٍ وبوابة 48",
     None),
    ("opening_frame", "إطار افتتاح: وجه/رهان (YOLO مساعد + عين)",
     "استبدال إطار من مشاهد الحزمة وإعادة قياس"),
    ("caption_sync", "كابشن أسفل الصورة متزامن عبارة عبارة",
     "إعادة توقيت من الصوت الفعلي بـwhisper المحلي"),
    ("save_line_second", "سطر الحفظ ثاني سطر كابشن حرفيًا",
     "نقل سطر الحفظ للسطر الثاني في قالب الكابشن"),
    ("title_first40", "عنوان أول 40 حرفًا توتر بلا كشف نهاية",
     None),
    ("moral_family_72h", "عائلة عبرة مختلفة عن آخر 72 ساعة",
     None),
    ("previous_numbers", "أرقام الفيديو السابق قُرئت وحُسّن عليها",
     "قراءة أرقام السابق من سجل الأداء قبل الرفع"),
    ("reviewer_eye", "عين مراجع YPP: لا قالب بلا بصمة بشرية",
     None),
    ("omar_recording", "تسجيل عمر الأصلي المطابق حرفيًا",
     None),
)


def pre_publish_gate(evidence=None) -> dict:
    """حكم واحد فشل مغلق: جاهز / إصلاح محدد / موقوف.

    evidence: مفتاح الفحص -> True/False أو dict فيه ok وnote_ar
    وtagged (وسم عيّنة غير نظيفة لا يوقف النشر لكنه يُوثَّق).
    غياب الدليل فشل. فشل بلا إصلاح تلقائي آمن = موقوف،
    وفشل كله قابل إصلاح تلقائي = إصلاح محدد.
    """
    ev = dict(evidence or {})
    results, fixes, stops, tags = [], [], [], []
    for key, name, auto_fix in GATE_CHECKS:
        raw = ev.get(key)
        if isinstance(raw, dict):
            ok = bool(raw.get("ok"))
            note = str(raw.get("note_ar") or "")
            tagged = bool(raw.get("tagged"))
        elif raw is None:
            ok, note, tagged = False, "لا دليل مسجل — فشل مغلق", False
        else:
            ok, note, tagged = bool(raw), "", False
        if tagged and not ok:
            tags.append("%s: %s" % (name, note or "موسوم غير نظيف"))
            results.append({"key": key, "name_ar": name,
                            "status": "tagged", "note_ar": note})
            continue
        if ok:
            results.append({"key": key, "name_ar": name,
                            "status": "pass", "note_ar": note})
        elif auto_fix:
            fixes.append("%s — %s" % (name, auto_fix))
            results.append({"key": key, "name_ar": name,
                            "status": "fix", "note_ar": note,
                            "auto_fix_ar": auto_fix})
        else:
            stops.append("%s%s" % (name, (" — " + note) if note else ""))
            results.append({"key": key, "name_ar": name,
                            "status": "stop", "note_ar": note})
    if stops:
        verdict = "موقوف"
    elif fixes:
        verdict = "إصلاح محدد"
    else:
        verdict = "جاهز"
    return {
        "verdict_ar": verdict, "checks": results,
        "fixes_ar": fixes, "stops_ar": stops, "tags_ar": tags,
        "detail_ar": ("بوابة ما قبل النشر: %s (%d ناجح، %d إصلاح، "
                      "%d موقوف، %d وسم عيّنة)"
                      % (verdict,
                         sum(1 for r in results
                             if r["status"] == "pass"),
                         len(fixes), len(stops), len(tags))),
    }


def plan_auto_select(cfg=None, features=None, evidence=None) -> dict:
    """خطة يومية: اختيار افتراضي لفيديو اليوم + حكم بوابة إن وُجد
    دليل؛ بلا شبكة وبلا إنفاق، وفشلها لا يعطّل النشر."""
    sel = select_tools(features or {
        "video_type": "daily_story", "platform": "facebook",
        "omar_recording": True, "film_clips_available": False,
        "has_number_or_deadline": True})
    gate = pre_publish_gate(evidence) if evidence else None
    return {
        "paid": False, "network": False,
        "selected": [s["name"] for s in sel["selected"]],
        "excluded": [e["name"] for e in sel["excluded"]],
        "verdict_ar": gate["verdict_ar"] if gate else "بلا دليل بعد",
        "detail_ar": sel["detail_ar"] + (
            "؛ " + gate["detail_ar"] if gate else
            "؛ بوابة التقييم تنتظر دليل الفيديو قبل كل نشر"),
    }
