# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""فيديو متحرك زي الأفلام داخل خط الإنتاج اليومي (2026-12-21).

بأمر المستخدم «مش ممكن تعمل فيديو متحرك زي الافلام» ثم
«ادخلها في خط الانتاج اليومي»: القصة اليومية لا تُعامل
كمجموعة صور، بل كفيلم قصير له سيناريو لقطات (shot list)
مربوط بعبارات السرد المقاسة، وحركة شخصيات حقيقية مولّدة،
واتساق شخصية/مكان/غرض، وقطع سينمائي، وصوت ومؤثرات تحت
الراوي، وفحص جودة قبل النشر.

السعة الصادقة: Google Flow/Veo Lite يعطي 50 كريدت/يوم =
5 مقاطع 8 ثوانٍ لخط الربح. لذلك الفيلم الرئيسي المسائي
20:30 له أولوية المقاطع الخمسة كلها، وتُبنى لقطاته بحيث
تغطي الحركة المولّدة 60% على الأقل من زمنه؛ بقية اللقطات
صور ثابتة بنفس الاتساق عند نفاد/فشل التوليد، فلا يتوقف
النشر. الصباحي وTop Shorts لهما خطة لقطات سينمائية أيضًا،
لكن مقاطع Flow تُحجز للمسائي ولا تُستهلك قبله؛ إن توفرت
مقاطع مشروعة أخرى (Vids احتياطي شهري، Wan محلي عند GPU)
تُركَّب بنفس البيان. Seedance مسودة فقط لشروطه غير
التجارية وعلامته المرئية، ولا يدخل خط الربح.

لا تحريك محلي zoom-pan/بارالاكس بديلًا عن حركة الشخصيات،
ولا كوكيز/جلسات، ولا حسابات متعددة لحصد الكريدت، ولا
تغيير منطقة، ولا إزالة علامة، ولا مدفوع بلا موافقة مبلغ.
هذه الوحدة تخطط وتجهّز البرومبتات وبيان التجميع وتفحص
المقاطع المستلمة؛ التوليد نفسه بحساب المستخدم في الواجهة
الرسمية أو بمحرك محلي مشروع عند توفره.
"""
import json

from lib import free_motion as _free_motion
from lib import strict as _strict

CHECKED = "2026-12-21"
TARGET_SECONDS = 56.0
MIN_FILM_COVERAGE = 0.60
FLOW_DAILY_CLIPS = 5
FLOW_CLIP_SECONDS = 8.0
CAPTION_BASELINE_PCT = 85.16
GRADE = "match"
# البرومبت السلبي الثابت نفسه في كل برومبت حركة (حرفيًا).
NEGATIVE_PROMPT = _free_motion.NEGATIVE_PROMPT
# حكم جودة بالإطارات: عدد مفحوص أدنى وعتبة قبول معلنة.
FRAME_QC_MIN_FRAMES = 5
FRAME_QC_ACCEPT_THRESHOLD = 0.80

BEATS = ("hook", "second_beat", "escalation", "reveal", "moral")

SHOT_GRAMMAR = {
    "hook": {
        "framing": "close-up on the hero's face with the stakes "
                   "object large in the foreground",
        "camera": "slow dolly push-in toward the face",
        "action": "the shocking action happens in the first "
                  "two seconds, eyes visible and reacting",
        "transition_in": "hard_cut_open",
        "sfx": "hook_hit",
    },
    "second_beat": {
        "framing": "medium two-shot, both parties in frame",
        "camera": "subtle handheld documentary movement",
        "action": "the other party answers or the price is "
                  "named; a new fact escalates the stakes",
        "transition_in": "match_cut",
        "sfx": "room_tone",
    },
    "escalation": {
        "framing": "medium shot with the place pressing around "
                   "the hero",
        "camera": "slow arc orbit, 45 degrees",
        "action": "the hero acts and the obstacle answers; "
                  "hands, face and prop all move naturally",
        "transition_in": "action_cut",
        "sfx": "scene_transition",
    },
    "reveal": {
        "framing": "close-up on the revealed object, then the "
                   "hero's face in the same shot",
        "camera": "one fast crash zoom into the face",
        "action": "the truth lands; breath held, then the "
                  "decision changes",
        "transition_in": "impact_cut",
        "sfx": "impact",
    },
    "moral": {
        "framing": "wider shot, hero small inside the place "
                   "that judged him",
        "camera": "slow dolly pull-back revealing the wider "
                  "scene",
        "action": "quiet acceptance; the final gesture "
                  "completes the story",
        "transition_in": "soft_cut",
        "sfx": "music_resolve",
    },
}

REJECTED = (
    "local_zoom_pan_parallax_as_character_motion",
    "cookie_or_session_tools",
    "multi_account_credit_harvesting",
    "region_evasion_vpn",
    "watermark_removal",
    "seedance_free_for_monetized_line",
    "paid_generation_without_amount_approval",
    "generated_output_as_next_reference",
    "text_at_top_of_frame",
    "voice_clone_or_generated_omar",
)


def _number(value, name, minimum=None):
    return _strict.require_number(value, name, min=minimum)


def _clean_text(value, limit=240):
    text = " ".join(str(value or "").split()).strip()
    if len(text) > limit:
        text = text[:limit].rstrip() + "…"
    return text


def _beat_for(index, count):
    if count <= 1:
        return "hook"
    if index == 0:
        return "hook"
    if index == count - 1:
        return "moral"
    if index == count - 2 and count >= 4:
        return "reveal"
    if index == 1:
        return "second_beat"
    return "escalation"


def _prompt(title, beat, moment):
    grammar = SHOT_GRAMMAR[beat]
    moment = _clean_text(moment) or _clean_text(title)
    return _free_motion.with_negative_prompt(
        "Vertical 9:16 cinematic film shot, photorealistic. "
        "Story moment: %s. %s; %s; %s. Same fictional "
        "characters, faces, costumes, place and props as the "
        "frozen reference sheet in every shot; natural human "
        "motion and facial acting, realistic hands, shallow "
        "depth of field, warm cinematic light, lower third "
        "kept visually calm for captions."
        % (moment, grammar["framing"], grammar["camera"],
           grammar["action"]))


def _shot(index, count, start, end, texts, title):
    beat = _beat_for(index, count)
    grammar = SHOT_GRAMMAR[beat]
    moment = " ".join(texts).strip()
    return {
        "shot_id": "C%02d" % (index + 1),
        "beat": beat,
        "start_s": round(float(start), 3),
        "end_s": round(float(end), 3),
        "duration_s": round(float(end) - float(start), 3),
        "spoken_text": moment,
        "framing": grammar["framing"],
        "camera": grammar["camera"],
        "action": grammar["action"],
        "transition_in": grammar["transition_in"],
        "sfx": grammar["sfx"],
        "prompt_en": _prompt(title, beat, moment),
        "negative_prompt": NEGATIVE_PROMPT,
        "start_frame": "cinematic/C%02d_start.png" % (index + 1),
        "end_frame": "cinematic/C%02d_end.png" % (index + 1),
        "reference_limits": {
            k: dict(v)
            for k, v in _free_motion.REFERENCE_LIMITS.items()},
        "required_clip": "cinematic/C%02d.mp4" % (index + 1),
        "fallback": "still_same_continuity",
        "caption_rule": "bottom_only_85_16_percent",
        "grade": GRADE,
    }


def _normalize_segments(segments):
    if not isinstance(segments, (list, tuple)):
        raise ValueError("segments: قائمة عبارات مقاسة")
    normalized = []
    previous_end = None
    for item in segments:
        if not isinstance(item, dict):
            raise ValueError("segments: كل عبارة قاموس")
        start = _number(item.get("start"), "segment.start",
                        minimum=0)
        end = _number(item.get("end"), "segment.end",
                      minimum=0)
        if end <= start:
            raise ValueError("segments: نهاية العبارة بعد بدايتها")
        if previous_end is not None and start < previous_end - 0.05:
            raise ValueError("segments: عبارات متداخلة أو غير مرتبة")
        normalized.append({
            "start": start, "end": end,
            "text": _clean_text(item.get("text"), limit=400),
        })
        previous_end = end
    return normalized


def _group_segments(segments):
    groups = []
    current = []
    for segment in segments:
        if current:
            start = current[0]["start"]
            duration = segment["end"] - start
            current_duration = current[-1]["end"] - start
            if current_duration >= 6.5 or duration > 8.5:
                groups.append(current)
                current = []
        current.append(segment)
    if current:
        if (groups and current[-1]["end"] - current[0]["start"] < 3.0
                and current[-1]["end"] - groups[-1][0]["start"] <= 11.0):
            groups[-1].extend(current)
        else:
            groups.append(current)
    return groups


def _scene_prompts(scene_plan):
    prompts = []
    if isinstance(scene_plan, dict):
        for scene in scene_plan.get("scenes") or []:
            if isinstance(scene, dict):
                text = _clean_text(scene.get("prompt"), limit=400)
                if text:
                    prompts.append(text)
            elif isinstance(scene, str) and scene.strip():
                prompts.append(_clean_text(scene, limit=400))
    return prompts


def verify_shot_list_deterministic(shot_list):
    """تحقق حتمي من تخمين خطة لقطات قبل اعتماده.

    لا ذوق هنا: ترتيب وتداخل، هوك أول وعبرة أخيرة، صدمة
    كاميرا واحدة، برومبت سلبي ثابت حرفيًا في كل لقطة،
    إطار بداية ونهاية، كابشن أسفل فقط، ورجوع ثابت. أي
    كسر = رفض التخمين كله لا اعتماد جزئي.
    """
    problems = []
    shots = shot_list.get("shots") \
        if isinstance(shot_list, dict) else None
    if not isinstance(shots, list) or not shots:
        return {"ok": False, "problems": ["خطة بلا لقطات"]}
    if len(shots) > 12:
        problems.append("لقطات أكثر من 12: %d" % len(shots))
    previous_end = None
    crash = 0
    for index, shot in enumerate(shots):
        if not isinstance(shot, dict):
            problems.append("لقطة %d ليست قاموسًا" % index)
            continue
        start, end = shot.get("start_s"), shot.get("end_s")
        if type(start) not in (int, float) \
                or type(end) not in (int, float) or end <= start:
            problems.append("لقطة %d بلا زمن صالح" % index)
        elif previous_end is not None and start < previous_end - 0.05:
            problems.append("لقطة %d متداخلة مع سابقتها" % index)
        if type(end) in (int, float):
            previous_end = end
        if not _free_motion.negative_prompt_present(
                shot.get("prompt_en")):
            problems.append(
                "لقطة %d بلا البرومبت السلبي الثابت حرفيًا"
                % index)
        if not shot.get("start_frame") or not shot.get("end_frame"):
            problems.append("لقطة %d بلا إطار بداية/نهاية" % index)
        if shot.get("caption_rule") != "bottom_only_85_16_percent":
            problems.append("لقطة %d كابشنها ليس أسفل فقط" % index)
        if shot.get("fallback") != "still_same_continuity":
            problems.append("لقطة %d بلا رجوع ثابت" % index)
        if "crash zoom" in str(shot.get("camera") or ""):
            crash += 1
    if shots and isinstance(shots[0], dict) \
            and shots[0].get("beat") != "hook":
        problems.append("أول لقطة ليست هوك")
    if len(shots) > 1 and isinstance(shots[-1], dict) \
            and shots[-1].get("beat") != "moral":
        problems.append("آخر لقطة ليست عبرة")
    if crash > 1:
        problems.append("صدمة كاميرا أكثر من واحدة: %d" % crash)
    return {"ok": not problems, "problems": problems,
            "shots_checked": len(shots)}


def speculative_verify(candidates, verifier=None, max_workers=4):
    """تخمين رخيص ثم تحقق حتمي بالتوازي قبل الاعتماد.

    المرشحات تُخمَّن رخيصًا (تجميعات/مسودات) وتُتحقق كلها
    بالتوازي، لكن الاختيار حتمي بترتيب المرشح لا بسرعة
    الانتهاء: أول ناجح بالترتيب يُعتمد، وفشل التحقق يرفض
    التخمين. لا ناجح = لا اعتماد (رفض مغلق).
    """
    from concurrent.futures import ThreadPoolExecutor
    items = list(candidates or [])
    if not items:
        return {"accepted": None, "accepted_index": None,
                "verdicts": [], "detail_ar": "لا مرشحات للتحقق"}
    check = verifier or verify_shot_list_deterministic
    workers = max(1, min(int(max_workers), len(items)))
    with ThreadPoolExecutor(max_workers=workers) as pool:
        verdicts = list(pool.map(check, items))
    accepted_index = None
    for index, verdict in enumerate(verdicts):
        if isinstance(verdict, dict) and verdict.get("ok") is True:
            accepted_index = index
            break
    return {
        "accepted": (items[accepted_index]
                     if accepted_index is not None else None),
        "accepted_index": accepted_index,
        "verdicts": verdicts,
        "candidates_tried": len(items),
        "rejected": sum(1 for v in verdicts
                        if not (isinstance(v, dict)
                                and v.get("ok") is True)),
        "detail_ar": ("اعتُمد أول تخمين ناجح بالترتيب بعد تحقق "
                      "حتمي متوازٍ" if accepted_index is not None
                      else "رُفضت كل التخمينات — فشل التحقق "
                           "الحتمي فلا اعتماد"),
    }


def _shot_list_dict(shots, source, target):
    total = shots[-1]["end_s"] - shots[0]["start_s"] if shots else 0
    return {
        "source": source,
        "shot_count": len(shots),
        "total_seconds": round(total, 3),
        "target_seconds": target,
        "shots": shots,
        "crash_zoom_count": sum(
            1 for shot in shots
            if "crash zoom" in shot["camera"]),
    }


def build_shot_list(segments=None, scene_plan=None, title="",
                    target_seconds=TARGET_SECONDS):
    """سيناريو لقطات فيلم قصير من عبارات مقاسة أو مشاهد خطة.

    العبارات المقاسة هي المصدر الأقوى: تُجمَّع على حدود
    العبارة نفسها في لقطات 6.5–8.5 ثانية تقريبًا، فتتحرك
    الشخصية مع الحدث المنطوق لا مع صورة عامة. قبل التسجيل
    تُستخدم موجّهات المشاهد في لقطات رئيسية بعدد مقاطع
    Flow اليومية، ثم يعاد بناؤها من التوقيت المقاس.
    """
    target = _number(target_seconds, "target_seconds", minimum=10)
    title = _clean_text(title, limit=160)
    normalized = _normalize_segments(segments) if segments else []
    candidates = []
    if normalized:
        # تخمينان رخيصان: التجميع الأساسي، وتجميع أزواج بديل.
        for groups in (_group_segments(normalized),
                       [normalized[i:i + 2]
                        for i in range(0, len(normalized), 2)]):
            shots = [_shot(
                index, len(groups), group[0]["start"],
                group[-1]["end"],
                [item["text"] for item in group], title)
                for index, group in enumerate(groups)]
            candidates.append(_shot_list_dict(
                shots, "measured_segments", target))
    else:
        source = "scene_plan_prompts"
        prompts = _scene_prompts(scene_plan)
        if not prompts:
            prompts = [title or "قصة اليوم"]
            source = "title_only_needs_scene_prompts"
        count = min(len(prompts), FLOW_DAILY_CLIPS)
        prompts = prompts[:count]
        each = target / count
        shots = [_shot(index, count, index * each,
                       (index + 1) * each, [prompt], title)
                 for index, prompt in enumerate(prompts)]
        candidates.append(_shot_list_dict(shots, source, target))
    # لا اعتماد قبل التحقق الحتمي؛ فشل كل التخمينات رفض صريح.
    outcome = speculative_verify(candidates)
    if outcome["accepted"] is None:
        raise ValueError(
            "خطة اللقطات رُفضت بالتحقق الحتمي: %s"
            % "; ".join(
                problem
                for verdict in outcome["verdicts"]
                for problem in verdict.get("problems") or []))
    accepted = outcome["accepted"]
    accepted["speculative"] = {
        "candidates_tried": outcome["candidates_tried"],
        "accepted_index": outcome["accepted_index"],
        "rejected": outcome["rejected"],
        "verification": "deterministic_parallel",
    }
    return accepted


def continuity_bible(cfg=None, title=""):
    """ثبات الفيلم: مرجع مجمّد واحد لا مخرج مولّد سابق."""
    cfg = cfg if isinstance(cfg, dict) else {}
    narration = cfg.get("narration")
    voice = (narration.get("voice")
             if isinstance(narration, dict) else None)
    if voice == "omar":
        voice_rule = ("omar_original_recording_only_no_clone_"
                      "no_generated_no_edit")
    elif voice == "piper":
        voice_rule = "piper_ar_JO_kareem_medium"
    else:
        voice_rule = "configured_narrator_only"
    return {
        "title": _clean_text(title, limit=160),
        "character": "one frozen fictional character sheet; "
                     "same face, age, hair and costume",
        "location": "one frozen location plate per place; "
                    "same architecture and light direction",
        "prop": "one frozen prop sheet for the stakes object",
        "style": "match grade, warm cinematic light, 720x1280",
        "voice": voice_rule,
        "brand": "page logo; captions bottom only at 85.16%",
        "reference_rule": "frozen_asset_only_never_generated_output",
        "negative_prompt": NEGATIVE_PROMPT,
        "reference_limits": {
            k: dict(v)
            for k, v in _free_motion.REFERENCE_LIMITS.items()},
        "required_before_generation": [
            "character_sheet", "location_plate", "prop_sheet"],
    }


def allocation(slot="evening", clips_available=None):
    """توزيع سعة الحركة الصادق على مواعيد اليوم.

    خمسة مقاطع Flow فقط في اليوم كله؛ الفيلم المسائي
    الرئيسي 20:30 يأخذها كلها. الصباحي وTop Shorts لا
    يستهلكانها قبله، ويعملان بخطة اللقطات نفسها مع صور
    ثابتة أو مقاطع مشروعة أخرى إن توفرت فعلًا.
    """
    slot = _strict.require_choice(
        slot, ["morning", "top_shorts", "evening"], "slot")
    if clips_available is None:
        clips_available = FLOW_DAILY_CLIPS
    available = _strict.require_int(
        clips_available, "clips_available", min=0,
        max=FLOW_DAILY_CLIPS)
    budget = available if slot == "evening" else 0
    return {
        "slot": slot,
        "flow_daily_clips": FLOW_DAILY_CLIPS,
        "flow_clip_seconds": FLOW_CLIP_SECONDS,
        "generated_clip_budget": budget,
        "reserve_for_evening": slot != "evening",
        "primary_engine": "google_flow_veo_lite",
        "backup_engine": "google_vids_monthly_clean_backup",
        "local_engine": "wan_or_cogvideox_when_gpu_available",
        "seedance_role": "draft_only_not_monetized_line",
        "fallback": "still_same_continuity",
        "paid": False,
        "detail_ar": (
            "الفيلم المسائي الرئيسي له مقاطع Flow الخمسة"
            if slot == "evening" else
            "مقاطع Flow محجوزة للفيلم المسائي الرئيسي؛ "
            "هذا الموعد بخطة لقطات سينمائية ورجوع ثابت "
            "أو مقاطع مشروعة متوفرة فعلًا"),
    }


def _priority_order(shots):
    rank = {"hook": 0, "reveal": 1, "moral": 2,
            "second_beat": 3, "escalation": 4}
    return sorted(
        range(len(shots)),
        key=lambda i: (rank.get(shots[i]["beat"], 9), i))


def assembly_manifest(shot_list, clip_paths=None, slot="evening",
                      clips_available=None):
    """بيان تجميع: أي لقطة متحركة فعلًا وأيها رجوع ثابت.

    clip_paths قائمة مسارات تُسند لأولوية الهوك/الكشف/
    العبرة، أو قاموس shot_id -> path. كل مقطع يُفحص
    ffprobe قبل قبوله؛ الغائب أو الفاسد لا يوقف النشر
    ويُسجَّل رجوعًا ثابتًا صريحًا.
    """
    if not isinstance(shot_list, dict) \
            or not isinstance(shot_list.get("shots"), list) \
            or not shot_list["shots"]:
        raise ValueError("shot_list: خطة لقطات غير فارغة")
    shots = [dict(shot) for shot in shot_list["shots"]]
    alloc = allocation(slot, clips_available)
    supplied = {}
    if isinstance(clip_paths, dict):
        supplied = {str(k): v for k, v in clip_paths.items() if v}
    elif isinstance(clip_paths, (list, tuple)):
        paths = [path for path in clip_paths if path]
        for index, path in zip(_priority_order(shots), paths):
            supplied[shots[index]["shot_id"]] = path
    elif clip_paths:
        supplied[shots[0]["shot_id"]] = clip_paths

    animated_seconds = 0.0
    generated = []
    missing = []
    for shot in shots:
        path = supplied.get(shot["shot_id"])
        check = (_free_motion.check_clip(path, min_seconds=3.0)
                 if path else {"ok": False, "reason": "missing_file"})
        if check.get("ok"):
            clip_seconds = float(check.get("duration") or 0)
            speed = clip_seconds / shot["duration_s"]
            shot["source"] = "generated_motion"
            shot["clip_path"] = str(path)
            shot["clip_seconds"] = round(clip_seconds, 3)
            shot["playback_speed"] = round(
                min(max(speed, 0.70), 1.0), 3)
            shot["trim_seconds"] = round(
                max(0.0, clip_seconds - shot["duration_s"]), 3)
            animated_seconds += shot["duration_s"]
            generated.append(shot["shot_id"])
        else:
            shot["source"] = "still_fallback"
            shot["clip_path"] = None
            shot["clip_seconds"] = 0
            shot["playback_speed"] = 1.0
            shot["trim_seconds"] = 0
            shot["fallback_reason"] = check.get("reason") or \
                "clip_not_supplied"
            missing.append(shot["shot_id"])
    total = float(shot_list.get("total_seconds") or
                  sum(shot["duration_s"] for shot in shots))
    coverage = animated_seconds / total if total else 0.0
    by_id = {shot["shot_id"]: shot for shot in shots}
    hook_ok = bool(shots and shots[0]["source"] == "generated_motion")
    reveal = next((shot for shot in shots
                   if shot["beat"] == "reveal"), None)
    reveal_ok = reveal is None or \
        reveal["source"] == "generated_motion"
    return {
        "allocation": alloc,
        "shots": shots,
        "generated_shots": generated,
        "missing_shots": missing,
        "animated_seconds": round(animated_seconds, 3),
        "total_seconds": round(total, 3),
        "animated_coverage": round(coverage, 4),
        "film_like_ready": bool(
            coverage >= MIN_FILM_COVERAGE and hook_ok and reveal_ok),
        "minimum_coverage": MIN_FILM_COVERAGE,
        "hook_animated": hook_ok,
        "reveal_animated": reveal_ok,
        "blocks_publishing": False,
        "detail_ar": (
            "فيلم متحرك جاهز: تغطية حركة %.0f%% من الزمن"
            % (coverage * 100) if coverage >= MIN_FILM_COVERAGE
            else "حركة جزئية %.0f%%؛ الباقي صور ثابتة بنفس "
                 "الاتساق والنشر لا يتوقف" % (coverage * 100)),
    }


def frame_quality_gate(frame_scores=None,
                       threshold=FRAME_QC_ACCEPT_THRESHOLD,
                       min_frames=FRAME_QC_MIN_FRAMES):
    """حكم جودة بفحص إطارات لا برقم دقة وحده.

    720 كافية لشورت عمودي عند مصدر نظيف؛ الحكم بعدد
    إطارات مفحوصة فعليًا ونسبة الناجح منها عند عتبة قبول
    معلنة. درجات ناقصة/غير صالحة أو إطارات أقل من الأدنى
    رفض مغلق — لا قبول بلا فحص.
    """
    if type(threshold) not in (int, float) \
            or isinstance(threshold, bool) \
            or not 0 < threshold <= 1:
        raise ValueError("threshold: عتبة قبول بين 0 و1")
    if type(min_frames) is not int or min_frames < 1:
        raise ValueError("min_frames: عدد صحيح موجب")
    scores = list(frame_scores or [])
    valid = [s for s in scores
             if type(s) in (int, float)
             and not isinstance(s, bool) and 0 <= s <= 1]
    examined = len(valid)
    passed = sum(1 for s in valid if s >= threshold)
    ratio = passed / examined if examined else 0.0
    ok = examined >= min_frames and len(valid) == len(scores) \
        and ratio >= threshold
    return {"ok": bool(ok), "frames_examined": examined,
            "frames_passed": passed,
            "pass_ratio": round(ratio, 4),
            "acceptance_threshold": threshold,
            "min_frames": min_frames,
            "detail_ar": ("جودة مقبولة بفحص %d إطارًا (%.0f%% "
                          "عند عتبة %.0f%%)"
                          % (examined, ratio * 100,
                             threshold * 100) if ok else
                          "جودة غير مقبولة: فُحص %d إطارًا "
                          "(الأدنى %d) ونسبة الناجح %.0f%% "
                          "عند عتبة %.0f%%"
                          % (examined, min_frames, ratio * 100,
                             threshold * 100))}


def qc_gate(probe=None, manifest=None, frame_scores=None):
    """فحص الفيلم النهائي قبل النشر؛ غياب القياس صريح."""
    if not isinstance(probe, dict) or not probe:
        return {
            "measured": False, "ok": None,
            "checks": [],
            "detail_ar": "فحص الفيلم غير مقاس بعد — يلزم "
                         "ffprobe للملف النهائي",
        }
    duration = probe.get("duration")
    width = probe.get("width")
    height = probe.get("height")
    sample_rate = probe.get("sample_rate")
    channels = probe.get("channels")
    checks = []

    def add(name, ok, detail):
        checks.append({"name": name, "ok": bool(ok),
                       "detail_ar": detail})

    try:
        duration_value = _number(duration, "duration", minimum=0)
    except (TypeError, ValueError):
        duration_value = None
    add("duration_50_60",
        duration_value is not None and 50 <= duration_value <= 60,
        "المدة 50–60 ثانية")
    add("vertical_720x1280", width == 720 and height == 1280,
        "عمودي 720×1280")
    add("audio_48k_stereo",
        sample_rate == 48000 and channels == 2,
        "صوت AAC ‏48kHz ستيريو ليعمل على الهاتف وواتساب")
    if isinstance(manifest, dict):
        add("animated_coverage",
            float(manifest.get("animated_coverage") or 0)
            >= MIN_FILM_COVERAGE,
            "تغطية الحركة 60% على الأقل")
        add("hook_and_reveal_animated",
            manifest.get("hook_animated") is True
            and manifest.get("reveal_animated") is True,
            "الهوك والكشف متحركان فعلًا")
    if frame_scores is not None:
        frames = frame_quality_gate(frame_scores)
        add("frame_quality", frames["ok"], frames["detail_ar"])
    ok = all(check["ok"] for check in checks)
    return {
        "measured": True,
        "ok": ok,
        "checks": checks,
        "caption_baseline_pct": CAPTION_BASELINE_PCT,
        "grade": GRADE,
        "detail_ar": ("فحص الفيلم ناجح" if ok else
                      "فحص الفيلم يحتاج إصلاحًا قبل وصفه "
                      "بفيلم متحرك كامل"),
    }


# سبب الجديد (2026-12-30، مقال ملهمون «جملة واحدة إلى فيلم
# كرتوني»): المقال عام وأدواته (ChatGPT/Gemini/Flow/Veo/
# Canva/CapCut) عندنا أصلًا بمساراتها المشروعة، فلا وحدة
# مكررة؛ الجديد بوابات الجملة-إلى-فيلم: تجربة قصيرة قبل
# الكامل، مشاهد مستقلة لا أمر طويل واحد، المخرج الأول لا
# يُنشر بلا مراجعة أيدٍ/وجوه/شفاه/اتساق، وحقوق تجارية
# وعلامة مائية معلنة قبل أي خط ربح. لا قديم أُزيل لأن
# بوابات الفيلم أعلاه حاكمة.


def sentence_to_film_gate(sentence="", scenes=None,
                          trial_seconds=None):
    """جملة واحدة تُوسَّع مشاهد مستقلة وتجربة قصيرة أولًا."""
    text = _clean_text(sentence, limit=400)
    rows = scenes if isinstance(scenes, list) else []
    complete = [r for r in rows if isinstance(r, dict)
                and _clean_text(r.get("place"))
                and _clean_text(r.get("characters"))
                and _clean_text(r.get("action"))]
    trial_ok = type(trial_seconds) in (int, float) \
        and not isinstance(trial_seconds, bool) \
        and 15 <= trial_seconds <= 30
    ok = bool(text) and len(rows) >= 3 \
        and len(complete) == len(rows) and trial_ok
    return {"ok": bool(ok), "scene_count": len(rows),
            "complete_scenes": len(complete),
            "trial_seconds": trial_seconds if trial_ok else None,
            "detail_ar": ("جملة موسعة إلى %d مشاهد مستقلة "
                          "وتجربة %.0f ثانية قبل الكامل"
                          % (len(rows), trial_seconds) if ok else
                          "يلزم جملة و3 مشاهد مستقلة على الأقل "
                          "(مكان/شخصيات/حركة لكل مشهد) وتجربة "
                          "15–30 ثانية قبل الفيلم الكامل؛ أمر "
                          "طويل واحد لكل التفاصيل مرفوض")}


def first_output_gate(attempt=1, reviewed=None):
    """المخرج الأول لا يُنشر؛ مراجعة أيدٍ/وجوه/شفاه/اتساق."""
    checks = reviewed if isinstance(reviewed, dict) else {}
    names = ("hands", "faces", "lip_sync", "continuity")
    passed = [n for n in names if checks.get(n) is True]
    attempt_ok = type(attempt) is int and attempt >= 1
    ok = attempt_ok and len(passed) == len(names)
    return {"ok": bool(ok), "attempt": attempt if attempt_ok
            else None, "reviewed": passed,
            "detail_ar": ("مخرج مراجع كاملًا: أيدٍ ووجوه "
                          "وشفاه واتساق" if ok else
                          "المخرج الأول لا يُنشر بلا مراجعة "
                          "الأيدي والوجوه ومطابقة الشفاه "
                          "واتساق الشخصيات بين المشاهد")}


def film_rights_gate(tool="", free_limits_known=None,
                     visible_watermark=None,
                     commercial_rights=None,
                     voice="omar_original"):
    """حقوق أي أداة فيلم قبل خط الربح؛ المجهول «لم أتحقق»."""
    known = free_limits_known is True
    clean = visible_watermark is False
    commercial = commercial_rights is True
    voice_ok = voice == "omar_original"
    ok = bool(_clean_text(tool)) and known and clean \
        and commercial and voice_ok
    return {"ok": bool(ok), "tool": _clean_text(tool),
            "unverified": not (known and commercial),
            "detail_ar": ("أداة بحدود مجانية وحقوق تجارية "
                          "موثقة وبلا علامة مرئية وصوت عمر "
                          "الأصلي" if ok else
                          "حدود مجانية أو حقوق تجارية غير "
                          "موثقة «لم أتحقق» أو علامة مرئية أو "
                          "صوت مولّد بديل عن عمر — لا يدخل "
                          "خط الربح؛ كريدت مجاني مشروع فقط "
                          "وبلا علامة مخفية الإزالة")}


def plan_cinematic_animation(cfg=None, title="", slot="evening",
                             segments=None, scene_plan=None,
                             duration=None, clip_paths=None,
                             clips_available=None):
    """خطة اليوم الكاملة للفيلم المتحرك داخل daily."""
    cfg = cfg if isinstance(cfg, dict) else {}
    motion = cfg.get("motion")
    motion = motion if isinstance(motion, dict) else {}
    enabled = motion.get("cinematic_enabled", True)
    if enabled is False or motion.get("enabled", True) is False:
        return {
            "paid": False, "network": False,
            "mode": "still", "fallback": True,
            "reason": "cinematic_animation_disabled",
            "detail_ar": "صور ثابتة — الفيلم المتحرك معطّل "
                         "في الإعدادات",
            "rejected": list(REJECTED),
        }
    target = TARGET_SECONDS
    if duration is not None:
        measured = _number(duration, "duration", minimum=1)
        target = min(max(measured, 10.0), 60.0)
    shot_list = build_shot_list(
        segments=segments, scene_plan=scene_plan, title=title,
        target_seconds=target)
    manifest = assembly_manifest(
        shot_list, clip_paths=clip_paths, slot=slot,
        clips_available=clips_available)
    alloc = manifest["allocation"]
    return {
        "paid": False,
        "network": False,
        "checked": CHECKED,
        "mode": "cinematic_animation",
        "slot": alloc["slot"],
        "title": _clean_text(title, limit=160),
        "shot_list": shot_list,
        "continuity": continuity_bible(cfg, title),
        "allocation": alloc,
        "assembly": manifest,
        "qc": qc_gate(manifest=manifest),
        "sentence_film": {
            "trial_first": "15-30s_before_full",
            "scenes_independent": True,
            "first_output_never_published_unreviewed": True,
            "rights_before_monetized_line": True,
            "voice": "omar_original_only",
        },
        "prompt_pack": [
            {"shot_id": shot["shot_id"], "beat": shot["beat"],
             "prompt_en": shot["prompt_en"],
             "negative_prompt": shot["negative_prompt"],
             "start_frame": shot["start_frame"],
             "end_frame": shot["end_frame"],
             "reference_limits": shot["reference_limits"],
             "required_clip": shot["required_clip"]}
            for shot in shot_list["shots"]],
        "fallback": "still_same_continuity",
        "blocks_publishing": False,
        "detail_ar": (
            "فيلم متحرك داخل الخط اليومي: %d لقطة، "
            "ميزانية توليد %d مقاطع لهذا الموعد، %s"
            % (shot_list["shot_count"],
               alloc["generated_clip_budget"],
               manifest["detail_ar"])),
        "rejected": list(REJECTED),
    }


def manifest_json(plan):
    """بيان حتمي بلا أسرار لحفظ خطة الفيلم مع نتيجة اليوم."""
    payload = {"kind": "cinematic_animation_plan", "plan": plan}
    return json.dumps(payload, ensure_ascii=False, indent=2,
                      sort_keys=True, allow_nan=False)
