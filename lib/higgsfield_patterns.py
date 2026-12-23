# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""أنماط Higgsfield القابلة للتعديل من الصفر (2026-12-21).

المصدر الذي سمّاه المستخدم: higgsfield.ai (رابطه حمل
باراميتر إحالة تسجيل — لم يُستخدم ولم يُسجَّل حساب).
قُرئت مصادر علنية فقط في 2026-12-21: صفحة المساعدة
الرسمية «What is Higgsfield» ومدونة المنصة ومراجعات
مؤرخة نوفمبر–ديسمبر 2026. لا كود منسوخ ولا أداة
مثبتة ولا كوكيز ولا حساب.

الحكم على الأداة نفسها بالأرقام المعلنة وقت القراءة:
أرخص خطة مدفوعة Starter ‏19$/شهر (270 كريدت)، Plus
‏59$ (1,200)، Ultra ‏129$ (3,000)، والكريدت الشهري
ينتهي بعد 30 يومًا حتى في الخطط السنوية، والمجاني
بلا كريدت فعلي وبعلامة مائية وغير تجاري — فالأداة
مرفوضة لخط الربح: المجاني لا يصلح ربحيًا، والمدفوع
يحتاج موافقة صريحة على المبلغ والخدمة، وخطنا الحالي
(Flow/Veo Lite أساسي، Vids احتياطي نظيف، Seedance
مسودة فقط) يغطي الحركة المولّدة مشروعًا بلا مبلغ.
الأنماط المفيدة وحدها أُعيد بناؤها هنا محليًا:

1. مكتبة حركات كاميرا كوسوم برومبت للمحرك المولّد
   (لا تحريك محلي: zoom-pan/بارالاكس ممنوع عندنا) —
   كل حركة باسم ووسم إنجليزي جاهز للصق ونبضة قصة
   تناسبها وشدة وخطر معروف، وتكديس محدود بتوافق.
2. مخرج لقطة لكل نبضة: هوك/تصعيد/كشف/عبرة تربط
   الحركة والتأطير والعدسة كلماتِ برومبت وانفعالًا،
   بلا مساس ببريست match المعتمد ولا كابشن 85.16%.
3. اتساق بستة محاور (شخصية/مكان/غرض/أسلوب/صوت/
   علامة): أصل مصدر مجمّد لكل محور وسجل معرّفات،
   ولا يُبنى مرجع من مخرج مولّد سابق (الانحراف
   يتراكم)، وهوية واحدة لشخص واحد، وموافقة كتابية
   قبل أي هوية لشخص حقيقي — شخصياتنا خيالية بورقة
   مرجع لا تدريب وجه.
4. موجّه محركات لكل لقطة وحساب كريدت صادق: كريدت
   لكل مقطع ومحاولات إعادة متوقعة وانتهاء شهري،
   وبوابة مبلغ fail-closed، ومعاينة منخفضة الدقة
   قبل العالية لأن التوليد المكتمل يُحسب ولو أخطأ.
5. استوديو تسويق مكيف لكتبنا/منتجنا: حقول منتج
   خاص بنا فقط، بنية إعلان هوك/عرض/دليل/دعوة،
   مصفوفة صيغ (عمودي/أفقي/مربع) ومتغيرات، وإفصاح
   إعلان/AI صريح — لا شهادة عميل مزيّفة أبدًا.
6. نقل حركة ومزامنة شفاه ببوابة حقوق: من مقطعنا
   أو مرخّص لنا فقط وبصوتنا/موافقة صريحة فقط.
7. خط أنابيب عقدي قابل لإعادة الاستخدام ودفعات
   متغيرات بسقف، وبيان حتمي بلا أسرار.
المرفوض بالاسم في REJECTED.
"""
import json

from lib import strict as _strict

CHECKED = "2026-12-21"
SOURCE = "higgsfield.ai (public pages, referral link unused)"

# خطط معلنة وقت القراءة (USD قبل الضريبة) — مدخلات
# تخطيط موثقة بتاريخها لا قياس محلي ولا عرض شراء.
PLANS = {
    "free": {"usd_month": 0, "credits_month": 0,
             "watermark": True, "commercial": False},
    "starter": {"usd_month": 19, "credits_month": 270,
                "watermark": False, "commercial": True},
    "plus": {"usd_month": 59, "credits_month": 1200,
             "watermark": False, "commercial": True},
    "ultra": {"usd_month": 129, "credits_month": 3000,
              "watermark": False, "commercial": True},
}
CREDITS_EXPIRE_DAYS = 30

# مكتبة حركات الكاميرا كوسوم برومبت للمحرك المولّد.
# intensity 1..3؛ beats نبضات القصة المناسبة؛ risk خطر
# معروف يُفحص في الناتج قبل القبول.
CAMERA_MOVES = {
    "locked_static": {
        "tag": "locked-off static shot, no camera movement",
        "beats": ("hook", "moral"), "intensity": 1,
        "risk_ar": "جمود إن طال؛ وجه قريب وانفعال يعوّضان"},
    "slow_push_in": {
        "tag": "slow dolly push-in toward the face",
        "beats": ("hook", "escalation", "reveal"),
        "intensity": 1,
        "risk_ar": "تشوّه وجه عند القرب الزائد"},
    "crash_zoom": {
        "tag": "fast crash zoom into the subject's face",
        "beats": ("hook", "reveal"), "intensity": 3,
        "risk_ar": "اهتزاز/تشوّه؛ للصدمة فقط لا للعبرة"},
    "pull_back_reveal": {
        "tag": "slow dolly pull-back revealing the wider scene",
        "beats": ("reveal", "moral"), "intensity": 1,
        "risk_ar": "كشف عناصر لم تكن في الإطار الأول"},
    "arc_orbit": {
        "tag": "slow arc orbit around the subject, 45 degrees",
        "beats": ("escalation", "reveal"), "intensity": 2,
        "risk_ar": "انحراف هوية الوجه مع زاوية جانبية"},
    "crane_up": {
        "tag": "crane up rising above the scene",
        "beats": ("moral", "reveal"), "intensity": 2,
        "risk_ar": "فقدان تفاصيل الوجه من بعيد"},
    "handheld_doc": {
        "tag": "subtle handheld documentary shake",
        "beats": ("escalation",), "intensity": 2,
        "risk_ar": "اهتزاز يشتت الكابشن إن اشتد"},
    "rack_focus": {
        "tag": "rack focus from foreground object to the face",
        "beats": ("hook", "reveal"), "intensity": 1,
        "risk_ar": "ضبابية وجه في أول الإطار تضعف الهوك"},
    "dutch_tilt": {
        "tag": "slight dutch angle tilt, uneasy framing",
        "beats": ("escalation",), "intensity": 2,
        "risk_ar": "ميل مبالغ يقرأ كخطأ لا توتر"},
    "fpv_flythrough": {
        "tag": "FPV drone flythrough toward the subject",
        "beats": ("hook", "escalation"), "intensity": 3,
        "risk_ar": "سرعة تبتلع قراءة المشهد في 6 ثوانٍ"},
    "bullet_time": {
        "tag": "bullet-time orbit, subject frozen mid-action",
        "beats": ("reveal",), "intensity": 3,
        "risk_ar": "أطراف/وجوه مشوّهة؛ تجربة لا خط يومي"},
    "snorricam": {
        "tag": "snorricam rig, face fixed while background moves",
        "beats": ("escalation",), "intensity": 3,
        "risk_ar": "غريب على قصص تراثية؛ نادرًا ما يناسب"},
}
# تكديس: حركتان كحد أقصى في مقطع 6 ثوانٍ، وأزواج متنافرة.
INCOMPATIBLE = {
    frozenset(("locked_static", "crash_zoom")),
    frozenset(("locked_static", "slow_push_in")),
    frozenset(("locked_static", "arc_orbit")),
    frozenset(("crash_zoom", "pull_back_reveal")),
    frozenset(("bullet_time", "handheld_doc")),
    frozenset(("fpv_flythrough", "rack_focus")),
}
MAX_STACK = 2
BEATS = ("hook", "escalation", "reveal", "moral")
# مخرج النبضة الافتراضي: حركة + تأطير + عدسة كلمات.
BEAT_DIRECTOR = {
    "hook": {"move": "slow_push_in",
             "framing": "close-up face, stakes object large "
                        "in foreground",
             "lens": "35mm lens look, shallow depth of field",
             "emotion": "shock, eyes visible, looking at "
                        "the other party or camera"},
    "escalation": {"move": "handheld_doc",
                   "framing": "medium two-shot, both parties "
                              "in frame",
                   "lens": "35mm lens look, natural light",
                   "emotion": "confrontation rising"},
    "reveal": {"move": "crash_zoom",
               "framing": "close-up on the revealed object, "
                          "then the face",
               "lens": "50mm lens look, crisp detail",
               "emotion": "realisation, breath held"},
    "moral": {"move": "pull_back_reveal",
              "framing": "wider shot, subject small in the "
                         "place that judged him",
              "lens": "35mm lens look, calm grade",
              "emotion": "quiet acceptance"},
}

# محاور الاتساق الستة وآلية قفل كل محور عندنا.
CONSISTENCY_AXES = {
    "character": "ورقة مرجع شخصية خيالية: وجه أمامي/جانبي/"
                 "ثلاثة أرباع وتعبيرات، معرّف ثابت في السجل",
    "location": "لوحة مكان مجمّدة واحدة لكل موقع، زاوية "
                "ثلاثة أرباع، تُعاد كما هي كل مشهد",
    "prop": "ورقة غرض بأربع زوايا للعنصر الرهاني "
            "(رسالة/مفتاح/صندوق) لا يُعاد اختراعه",
    "style": "بريست match المعتمد + وصف أسلوب واحد ثابت "
             "في كل برومبت، لا تدرّج جديد لكل لقطة",
    "voice": "Piper ar_JO-kareem-medium اليومي؛ لا صوت "
             "جديد بلا قرار صريح",
    "brand": "شعار الصفحة وكابشن 85.16% أسفل الصورة "
             "فقط، في كل فيديو بلا استثناء",
}

REJECTED = (
    "referral_link_use",
    "registering_account_in_user_name",
    "free_tier_watermark_for_monetized_line",
    "paid_plan_without_amount_approval",
    "fake_ugc_testimonial",
    "real_person_identity_without_written_consent",
    "motion_copy_from_others_content",
    "lipsync_of_unconsented_person",
    "credit_harvesting_multi_account",
    "watermark_removal",
    "cookies_or_session_tools",
    "local_zoom_pan_parallax_substitute",
)


def camera_move(name):
    """حركة واحدة من المكتبة؛ المجهول مرفوض fail-closed."""
    key = _strict.require_choice(
        name, list(CAMERA_MOVES), "camera_move")
    move = dict(CAMERA_MOVES[key])
    move["name"] = key
    move["beats"] = list(move["beats"])
    return move


def stack_moves(names):
    """تكديس حركات: حد أقصى حركتان وبلا أزواج متنافرة."""
    if not isinstance(names, (list, tuple)) or not names:
        raise ValueError("stack_moves: قائمة حركات غير فارغة")
    chosen = [camera_move(n)["name"] for n in names]
    if len(set(chosen)) != len(chosen):
        raise ValueError("stack_moves: حركة مكررة")
    if len(chosen) > MAX_STACK:
        raise ValueError(
            "stack_moves: حد أقصى %d حركات في مقطع قصير"
            % MAX_STACK)
    if len(chosen) == 2 and frozenset(chosen) in INCOMPATIBLE:
        raise ValueError(
            "stack_moves: حركتان متنافرتان %s" % chosen)
    intensity = sum(CAMERA_MOVES[n]["intensity"]
                    for n in chosen)
    return {
        "moves": chosen,
        "tags": [CAMERA_MOVES[n]["tag"] for n in chosen],
        "prompt_fragment": ", ".join(
            CAMERA_MOVES[n]["tag"] for n in chosen),
        "total_intensity": intensity,
        "too_intense_for_moral": intensity >= 5,
    }


def direct_beat(beat, scene_ar="", move=None):
    """لقطة نبضة واحدة: حركة وتأطير وعدسة وبرومبت جاهز."""
    key = _strict.require_choice(beat, list(BEATS), "beat")
    spec = dict(BEAT_DIRECTOR[key])
    chosen = camera_move(move)["name"] if move else spec["move"]
    if key not in CAMERA_MOVES[chosen]["beats"]:
        raise ValueError(
            "direct_beat: حركة %s لا تناسب نبضة %s"
            % (chosen, key))
    scene = str(scene_ar or "").strip()
    prompt = "; ".join(part for part in (
        scene, spec["framing"], CAMERA_MOVES[chosen]["tag"],
        spec["lens"], spec["emotion"],
        "vertical 9:16, photorealistic, no text in frame",
    ) if part)
    return {
        "beat": key, "move": chosen,
        "framing": spec["framing"], "lens": spec["lens"],
        "emotion": spec["emotion"],
        "risk_ar": CAMERA_MOVES[chosen]["risk_ar"],
        "prompt_en": prompt,
        "caption_rule": "bottom_only_85_16_percent",
        "grade": "match",
    }


def shot_plan(beats):
    """خطة لقطات قصة: نبضات مرتبة بلا تكرار حركة صدمة."""
    if not isinstance(beats, (list, tuple)) or not beats:
        raise ValueError("shot_plan: قائمة نبضات غير فارغة")
    shots = []
    crash_used = 0
    for item in beats:
        if not isinstance(item, dict):
            raise ValueError("shot_plan: كل نبضة قاموس")
        shot = direct_beat(item.get("beat"),
                           item.get("scene_ar", ""),
                           item.get("move"))
        if shot["move"] == "crash_zoom":
            crash_used += 1
        shots.append(shot)
    return {
        "shots": shots,
        "crash_zoom_count": crash_used,
        "crash_zoom_ok": crash_used <= 1,
        "rule_ar": "صدمة كاميرا واحدة في الفيديو كحد أقصى؛ "
                   "تكرارها يقتل أثرها ويشوّه الوجوه",
    }


def consistency_registry(assets):
    """سجل أصول مجمّدة: معرّف لكل محور، بلا سلسلة مخرجات."""
    if not isinstance(assets, dict):
        raise ValueError("consistency_registry: قاموس أصول")
    registry = {}
    for axis, rule in CONSISTENCY_AXES.items():
        entry = assets.get(axis)
        if entry is None:
            registry[axis] = {"locked": False, "rule_ar": rule,
                              "reason": "asset_missing"}
            continue
        if not isinstance(entry, dict):
            raise ValueError(
                "consistency_registry: أصل %s قاموس" % axis)
        asset_id = str(entry.get("id") or "").strip()
        source = str(entry.get("source") or "").strip()
        if not asset_id:
            raise ValueError(
                "consistency_registry: أصل %s بلا معرّف" % axis)
        if source == "generated_output":
            registry[axis] = {
                "locked": False, "id": asset_id,
                "rule_ar": rule,
                "reason": "chained_generated_reference_drifts"}
            continue
        registry[axis] = {"locked": True, "id": asset_id,
                          "source": source or "frozen_asset",
                          "rule_ar": rule}
    locked = [a for a, v in registry.items() if v["locked"]]
    return {"axes": registry, "locked_axes": locked,
            "all_locked": len(locked) == len(CONSISTENCY_AXES)}


def identity_gate(person_kind, written_consent=None,
                  photos_count=0):
    """هوية شخص: خيالي بورقة مرجع، حقيقي بموافقة كتابية."""
    kind = _strict.require_choice(
        person_kind, ["fictional", "real_person"],
        "person_kind")
    count = _strict.require_int(
        photos_count, "photos_count", min=0, max=10000)
    if kind == "fictional":
        return {"allowed": True, "kind": kind,
                "method": "character_reference_sheet",
                "photos_count": count}
    reasons = []
    if written_consent is not True:
        reasons.append("written_consent_required")
    if count < 20:
        reasons.append("reference_photos_below_20")
    return {"allowed": not reasons, "kind": kind,
            "method": "trained_identity",
            "photos_count": count, "blocked_reasons": reasons,
            "one_person_per_identity": True,
            "exportable": False}


def credit_math(plan, credits_per_clip, clips_needed,
                retry_rate=0.5):
    """حساب كريدت صادق مع إعادة متوقعة وانتهاء شهري."""
    key = _strict.require_choice(plan, list(PLANS), "plan")
    per_clip = _strict.require_number(
        credits_per_clip, "credits_per_clip", min=0.01)
    needed = _strict.require_int(
        clips_needed, "clips_needed", min=1, max=100000)
    retry = _strict.require_number(
        retry_rate, "retry_rate", min=0, max=5)
    spec = PLANS[key]
    attempts = needed * (1.0 + retry)
    credits_needed = attempts * per_clip
    months = 0
    if spec["credits_month"]:
        months = credits_needed / spec["credits_month"]
    return {
        "plan": key,
        "usd_month": spec["usd_month"],
        "credits_month": spec["credits_month"],
        "watermark": spec["watermark"],
        "commercial": spec["commercial"],
        "clips_needed": needed,
        "expected_attempts": round(attempts, 2),
        "credits_needed": round(credits_needed, 2),
        "months_of_plan": round(months, 3) if months else None,
        "credits_expire_days": CREDITS_EXPIRE_DAYS,
        "completed_generation_billed_even_if_miss": True,
        "preview_low_res_first": True,
        "usable_for_monetized_line": bool(
            spec["commercial"] and not spec["watermark"]),
    }


def amount_gate(plan, approved=None, approved_usd=None):
    """بوابة مبلغ: موافقة حرفية على الخدمة والمبلغ معًا."""
    key = _strict.require_choice(plan, list(PLANS), "plan")
    price = PLANS[key]["usd_month"]
    if price == 0:
        return {"allowed": False, "plan": key,
                "reason": "free_tier_watermark_noncommercial"}
    reasons = []
    if approved is not True:
        reasons.append("explicit_approval_required")
    amount = None
    if approved_usd is not None:
        amount = _strict.require_number(
            approved_usd, "approved_usd", min=0)
        if amount < price:
            reasons.append("approved_amount_below_price")
    else:
        reasons.append("approved_amount_required")
    return {"allowed": not reasons, "plan": key,
            "price_usd_month": price,
            "approved_usd": amount,
            "blocked_reasons": reasons,
            "no_saved_card": True}


def engine_router(shot_need):
    """موجّه لقطة لمساراتنا المشروعة القائمة لا أداة جديدة."""
    need = _strict.require_choice(
        shot_need,
        ["hero_motion", "close_up_face", "social_cut",
         "draft_trial", "still_fallback"],
        "shot_need")
    routes = {
        "hero_motion": ("google_flow_veo_lite",
                        "google_vids_backup"),
        "close_up_face": ("google_flow_veo_lite",
                          "still_image"),
        "social_cut": ("google_flow_veo_lite",
                       "google_vids_backup"),
        "draft_trial": ("seedance_draft_only",
                        "still_image"),
        "still_fallback": ("still_image", "still_image"),
    }
    primary, fallback = routes[need]
    return {"need": need, "primary": primary,
            "fallback": fallback,
            "higgsfield_role": "paid_approval_only",
            "publishing_never_blocks_on_motion": True}


def marketing_plan(product, formats=("vertical",),
                   variants=3):
    """إعلان منتجنا/كتابنا: بنية وصيغ وإفصاح، بلا شهادة مزيفة."""
    if not isinstance(product, dict):
        raise ValueError("marketing_plan: قاموس منتج")
    name = str(product.get("name") or "").strip()
    if not name:
        raise ValueError("marketing_plan: اسم منتج مطلوب")
    if product.get("own_product") is not True:
        raise ValueError(
            "marketing_plan: منتجنا الخاص فقط "
            "(own_product=True حرفيًا)")
    allowed_formats = ["vertical", "horizontal", "square"]
    chosen = []
    for fmt in formats:
        chosen.append(_strict.require_choice(
            fmt, allowed_formats, "format"))
    if not chosen:
        raise ValueError("marketing_plan: صيغة واحدة على الأقل")
    count = _strict.require_int(
        variants, "variants", min=1, max=20)
    return {
        "product": name,
        "script_structure": ["hook_2s", "show_product",
                             "one_proof_point", "cta"],
        "formats": chosen,
        "variants": count,
        "total_outputs": len(chosen) * count,
        "disclosure_ar": "إعلان — محتوى مولّد بالذكاء "
                         "الاصطناعي عن منتجنا",
        "fake_testimonial": False,
        "spokesperson": "fictional_character_or_narrator_only",
    }


def rights_gate(kind, own_or_licensed=None,
                consent=None):
    """نقل حركة/مزامنة شفاه: حقوق وموافقة، fail-closed."""
    key = _strict.require_choice(
        kind, ["motion_transfer", "lipsync"], "kind")
    reasons = []
    if own_or_licensed is not True:
        reasons.append("own_or_licensed_source_required")
    if key == "lipsync" and consent is not True:
        reasons.append("voice_face_consent_required")
    return {"kind": key, "allowed": not reasons,
            "blocked_reasons": reasons}


def pipeline_template():
    """خط عقدي قابل لإعادة الاستخدام بسقف دفعات وبيان."""
    return {
        "nodes": ["frozen_assets", "shot_plan",
                  "preview_low_res", "approve_preview",
                  "generate_hd", "caption_bottom",
                  "grade_match", "qc_faces_text",
                  "publish"],
        "batch_cap": 9,
        "preview_before_hd": True,
        "manifest_no_secrets": True,
        "failure_fallback": "still_image",
        "blocks_publishing": False,
    }


# «غير القابل للتعديل» معدَّلًا: كل جزء ملكي مغلق عندهم
# له مقابل محلي مبني من الصفر عندنا، وحدّه الصريح حيث
# يستحيل التطابق فعليًا (أوزان/محرك/جودة تدريب).
ADAPTED_MAP = {
    "soul_id_trained_identity": {
        "adapted": "ورقة مرجع شخصية خيالية + سجل أصول "
                   "مجمّدة بمعرّفات (identity_gate + "
                   "consistency_registry)",
        "limit_ar": "لا تدريب وجه فعلي؛ الاتساق بالمرجع "
                    "والبرومبت الثابت أضعف من نموذج مدرّب"},
    "cinema_studio_engine": {
        "adapted": "مخرج نبضات: حركة/تأطير/عدسة/انفعال "
                   "كوسوم برومبت لمحرك Flow/Vids القائم",
        "limit_ar": "تنفيذ الحركة عند المحرك الخارجي؛ "
                    "نملك لغة الإخراج لا المحرك"},
    "preset_library_250": {
        "adapted": "مكتبة حركات موسومة بنبضة وشدة وخطر "
                   "وتوافق تكديس، تُوسَّع بندًا بندًا "
                   "بقياس لا بنسخ قائمتهم",
        "limit_ar": "12 حركة مؤسسة الآن لا 250؛ الزيادة "
                    "بأثر مقاس على الاحتفاظ فقط"},
    "multi_model_aggregator": {
        "adapted": "موجّه لقطة لمساراتنا المشروعة "
                   "(Flow/Vids/Seedance مسودة/ثابت)",
        "limit_ar": "لا وصول لنماذجهم المجمعة بلا اشتراك "
                    "مدفوع بموافقة مبلغ"},
    "marketing_studio": {
        "adapted": "خطة إعلان منتجنا/كتابنا ببنية وصيغ "
                   "ومتغيرات وإفصاح صريح",
        "limit_ar": "لا توليد إعلان جاهز بضغطة؛ التنفيذ "
                    "بخطنا اليومي نفسه"},
    "supercomputer_agent": {
        "adapted": "خط عقدي بدفعات بسقف ومعاينة قبل "
                   "العالية وبيان حتمي (pipeline_template)",
        "limit_ar": "وكيلنا يخطط وينفذ بموافقاتنا؛ لا "
                    "إنتاج ذاتي بلا بوابات"},
    "canvas_node_board": {
        "adapted": "عقد خط مرتبة قابلة لإعادة الاستخدام "
                   "كقالب نصي موثق في السجل",
        "limit_ar": "لا لوحة بصرية تفاعلية؛ القالب "
                    "النصي يكفي خطًا يوميًا ثابتًا"},
    "genjutsu_motion_transfer": {
        "adapted": "بوابة حقوق نقل حركة من مقطعنا أو "
                   "مرخّص فقط (rights_gate)",
        "limit_ar": "لا محرك نقل حركة محلي؛ التنفيذ "
                    "بمحرك مولّد مشروع إن توفر"},
    "lipsync_studio": {
        "adapted": "بوابة موافقة صوت/وجه + راوٍ Piper "
                   "بلا وجه ناطق أصلًا في خطنا",
        "limit_ar": "لا مزامنة شفاه محلية بجودة إنتاج"},
    "mcp_agent_connection": {
        "adapted": "قاعدة اتصال وكيل: واجهة رسمية فقط "
                   "بحساب المستخدم وموافقته، بلا كوكيز",
        "limit_ar": "لا اتصال فعلي بلا حسابه وموافقته "
                    "على الخدمة والمبلغ"},
    "relight_upscale": {
        "adapted": "سلسلة ما بعد: إعادة إضاءة كوصف "
                   "برومبت + ترقية محلية + بريست match",
        "limit_ar": "الترقية المحلية لا تصنع تفاصيل "
                    "وجه مفقودة أصلًا"},
    "effects_library": {
        "adapted": "مؤثراتنا المحلية الأصلية CC0 "
                   "(sfx_kit) وحركات موسومة بالخطر",
        "limit_ar": "لا مكتبة مؤثراتهم ولا نسخها"},
}


def adapted_equivalent(part):
    """مقابل محلي لجزء ملكي مغلق؛ المجهول مرفوض."""
    key = _strict.require_choice(
        part, list(ADAPTED_MAP), "part")
    entry = dict(ADAPTED_MAP[key])
    entry["part"] = key
    entry["copied"] = False
    return entry


def post_chain():
    """ما بعد التوليد: إضاءة/ترقية/تدرّج/فحص بترتيب ثابت."""
    return {
        "steps": ["relight_prompt_clause",
                  "upscale_local", "grade_match",
                  "caption_bottom_85_16",
                  "qc_faces_hands_text"],
        "grade": "match",
        "caption_rule": "bottom_only_85_16_percent",
        "invented_face_detail": False,
    }


def agent_connector_plan(service_approved=None,
                         amount_approved_usd=None):
    """اتصال وكيل بخدمة خارجية: رسمي وبموافقة ومبلغ فقط."""
    reasons = []
    if service_approved is not True:
        reasons.append("service_approval_required")
    amount = None
    if amount_approved_usd is not None:
        amount = _strict.require_number(
            amount_approved_usd, "amount_approved_usd",
            min=0)
    else:
        reasons.append("amount_approval_required")
    return {
        "allowed": not reasons,
        "official_interface_only": True,
        "cookies": False,
        "account_created_by_agent": False,
        "approved_amount_usd": amount,
        "blocked_reasons": reasons,
    }


def plan_higgsfield_patterns(cfg=None, title=""):
    """خطة يومية: حركات واتساق وموجّه، فشلها لا يعطّل النشر."""
    beats = [
        {"beat": "hook", "scene_ar": str(title or "").strip()},
        {"beat": "escalation"},
        {"beat": "reveal"},
        {"beat": "moral"},
    ]
    return {
        "paid": False,
        "network": False,
        "reason": "higgsfield_patterns_plan",
        "detail_ar": (
            "أنماط Higgsfield: مكتبة حركات كاميرا كوسوم "
            "برومبت ومخرج نبضات واتساق ستة محاور بأصول "
            "مجمّدة؛ الأداة نفسها مدفوعة (Starter 19$) "
            "والمجاني بعلامة وغير تجاري فلا تدخل خط "
            "الربح، والحركة على Flow/Vids القائمين"),
        "checked": CHECKED,
        "source": SOURCE,
        "shot_plan": shot_plan(beats),
        "consistency_axes": dict(CONSISTENCY_AXES),
        "router": engine_router("hero_motion"),
        "amount_gate": amount_gate("starter"),
        "marketing": marketing_plan(
            {"name": "كتابنا/منتجنا", "own_product": True}),
        "pipeline": pipeline_template(),
        "adapted_map": {
            name: adapted_equivalent(name)
            for name in ADAPTED_MAP},
        "post_chain": post_chain(),
        "agent_connector": agent_connector_plan(),
        "fallback": "still_image",
        "rejected": list(REJECTED),
    }


def manifest_json(plan):
    """بيان حتمي بلا أسرار، allow_nan=False دائمًا."""
    return json.dumps(plan, ensure_ascii=False, sort_keys=True,
                      allow_nan=False)


# --- مهارات Higgsfield الست: الجديد فقط (23 ديسمبر 2026) ---
# أنماط من الصفر بلا نسخ نصوص مهاراتهم ولا تثبيت ولا اشتراك؛
# بند قائمة الفحص 42 قائم، وهذه حراس قياس داخل الموجود.

def take_check(problems):
    """فحص لقطة: مشكلة واحدة وإصلاح تعليمات واحد فقط.

    problems: [{problem, fix}]؛ أكثر من واحدة = لا إعادة توليد
    عشوائية، اختر الأعلى أثرًا أولًا وقِس بعدد الإعادات.
    """
    items = [p for p in problems or [] if isinstance(p, dict)
             and p.get("problem") and p.get("fix")]
    if len(items) != 1:
        return {"ok": False, "regenerate": False,
                "detail": "سمِّ مشكلة واحدة وإصلاحًا واحدًا؛ "
                          "المسمى الآن %d" % len(items)}
    return {"ok": True, "regenerate": True,
            "problem": items[0]["problem"],
            "single_fix": items[0]["fix"],
            "measure": "عدد إعادات التوليد لهذه اللقطة"}


def continuity_block(identity, clothing, place):
    """كتلة استمرارية حرفية تُلصق كما هي في كل برومبت Flow."""
    return ("CONTINUITY (verbatim): identity=%s; clothing=%s; "
            "place=%s" % (identity, clothing, place))


def check_continuity(prompts, block):
    """فحص حرفي: الكتلة موجودة بنصها في كل برومبت مشهد."""
    missing = [i for i, p in enumerate(prompts or [])
               if block not in str(p)]
    return {"ok": bool(prompts) and not missing,
            "missing_indexes": missing}


def beat_cap(duration_s, beats):
    """سقف نبضات: نبضة لكل 2.5ث كحد أقصى حتى لا يذوب المشهد."""
    cap = max(1, int(float(duration_s) // 2.5))
    return {"ok": int(beats) <= cap, "cap": cap,
            "beats": int(beats), "duration_s": float(duration_s)}


_PHYSICS_MARKERS = {
    "weight": ("weight", "وزن", "ثقل"),
    "friction": ("friction", "احتكاك"),
    "light_direction": ("light from", "ضوء من", "اتجاه الضوء"),
    "foreground": ("foreground", "مقدمة"),
    "background": ("background", "خلفية"),
}


def prompt_physics(prompt):
    """فيزياء صريحة وتكوين محدد في برومبت المشهد — قياس لا ذوق."""
    text = str(prompt or "").lower()
    missing = [name for name, markers in _PHYSICS_MARKERS.items()
               if not any(m in text for m in markers)]
    return {"ok": not missing, "missing": missing}


def previz_plan(beats):
    """Previz رخيص قبل حرق كليب Flow: ثابت/داعم لكل نبضة، صفر كريدت."""
    scenes = [{"beat": str(b), "kind": "still_or_support",
               "credit_cost": 0} for b in beats or []]
    return {"ok": bool(scenes), "scenes": scenes,
            "approve_rhythm_before_flow_clip": True,
            "credit_cost": 0}


def character_reference_sheet(name, traits):
    """ورقة مرجع شخصية متعددة الزوايا للمانجا والقصص."""
    angles = ["front", "three_quarter", "profile", "back",
              "expression_sheet"]
    return {"name": str(name), "traits": list(traits or []),
            "angles": angles,
            "continuity_block": continuity_block(
                name, "; ".join(str(t) for t in traits or []),
                "same place unless scene changes"),
            "ai_art_disclosed": True}
