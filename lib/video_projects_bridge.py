# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""جسر مشاريع صناعة الفيديو — كل مشروع مشروع، أنماط من الصفر.

أمر المستخدم 2026-12-20: «اربط الاستوديو بكل مشاريع
صناعة الفيديوهات بدون استثناء» ثم «ليستفيد منها
الاستوديو». «كل» هنا سجل شامل بفئات صناعة الفيديو
كلها (توليد حركة، مونتاج، برمجي، كابشن، صوت، أفاتار،
تحسين، قصّ شورتات، أنيميشن، نشر) وكل مشروع معروف فيها
له بند: مسار مشروع واحد ومستهلك فعلي في الاستوديو
ونمط مأخوذ — لا بند بلا مستهلك، ولا مسار كوكيز/جلسات،
ولا مدفوع بلا موافقة مبلغ، ولا أوزان غير تجارية لخط
الربح، ولا علامة مرئية في خط الربح.

المسارات: ``local_engine`` محرك محلي يعمل فعلًا،
``pattern_only`` نمط مبني من الصفر بلا تنزيل/تشغيل،
``official_his_account`` واجهة رسمية بحسابه هو،
``draft_only`` مسودة/تجربة فقط، ``paid_approval``
مدفوع بموافقة مبلغ صريحة، ``closed`` مغلق عالميًا،
``rejected`` مرفوض بالاسم لسبب مسجل.

لا شبكة هنا: سجل واختيار وحساب محلي، وفشله لا يعطّل
النشر. الاستفادة اليومية: ``plan_video_projects_bridge``
يختار لكل احتياج في خط اليوم (حركة/مونتاج/كابشن/صوت/
مؤثرات/تحسين) المشروع الأساسي والاحتياطي بمسارهما،
ويؤكد أن لا احتياج بلا بديل مشروع.
"""

CHECKED = "2026-12-20"

ROUTES = ("local_engine", "pattern_only", "official_his_account",
          "draft_only", "paid_approval", "closed", "rejected")

# (الاسم, الفئة, المسار, النمط المأخوذ, مستهلك الاستوديو)
_PROJECTS = (
    # توليد حركة/فيديو AI — سحابي رسمي
    ("Google Flow / Veo Lite", "motion", "official_his_account",
     "50 كريدت/يوم = 5 مقاطع، أساسي خط الربح", "steps.free_motion"),
    ("Google Vids / Omni", "motion", "official_his_account",
     "احتياطي شهري نظيف بلا علامة مرئية", "steps.google_vids"),
    ("Dreamina / Seedance", "motion", "draft_only",
     "أحدّ وأنعم لكن علامة مرئية وشروط غير تجارية",
     "steps.free_motion"),
    ("Runway", "motion", "paid_approval",
     "تحكم كاميرا وحركة فرشاة كنمط برومبت", "steps.free_motion"),
    ("Kling AI", "motion", "paid_approval",
     "استمرارية شخصية عبر مقاطع كنمط", "steps.free_motion"),
    ("Luma Dream Machine", "motion", "paid_approval",
     "إطارات بداية/نهاية كنمط انتقال", "steps.free_motion"),
    ("Pika", "motion", "paid_approval",
     "تعديل منطقة محددة كنمط", "steps.free_motion"),
    ("Hailuo / MiniMax", "motion", "paid_approval",
     "حركة وجه قريبة كنمط إطار افتتاح", "steps.free_motion"),
    ("Sora", "motion", "closed",
     "أُغلق عالميًا 2026؛ لا حساب ينفعه", "steps.free_motion"),
    ("Higgsfield", "motion", "paid_approval",
     "حركات كاميرا واتساق ستة محاور كأنماط من الصفر",
     "steps.higgsfield_patterns"),
    ("Freepik AI Video", "motion", "paid_approval",
     "تجميع نماذج بواجهة واحدة كنمط موجّه", "steps.free_motion"),
    # توليد حركة — مفتوح محلي (أنماط؛ GPU بخطوته)
    ("Wan 2.2", "motion", "pattern_only",
     "Apache-2.0؛ مرشح Kaggle GPU", "steps.free_motion"),
    ("CogVideoX-2B", "motion", "pattern_only",
     "Apache-2.0؛ دفتر Kaggle جاهز", "steps.free_motion"),
    ("Mochi 1", "motion", "pattern_only",
     "Apache-2.0؛ بديل محلي ثالث", "steps.free_motion"),
    ("LTX-Video", "motion", "pattern_only",
     "رخصة مشروطة؛ فحص قبل أي ربح", "steps.free_motion"),
    ("HunyuanVideo 1.5", "motion", "pattern_only",
     "رخصة مشروطة؛ فحص قبل أي ربح", "steps.free_motion"),
    ("FramePack", "motion", "pattern_only",
     "كفاءة ذاكرة؛ أوزان Hunyuan تُفحص", "steps.free_motion"),
    ("SkyReels-V2", "motion", "pattern_only",
     "رخصة مشروطة؛ أنماط مشهد بشري", "steps.free_motion"),
    ("AnimateDiff", "motion", "pattern_only",
     "وحدات حركة قابلة للتبديل كنمط", "steps.free_motion"),
    ("ComfyUI", "motion", "pattern_only",
     "رسم عقد لسير عمل كنمط مانيفست", "steps.free_motion"),
    ("Open-Sora 2.0", "motion", "pattern_only",
     "مقياس مركز بيانات؛ لا يناسب عتادنا", "steps.free_motion"),
    ("Stable Video Diffusion", "motion", "pattern_only",
     "رخصة مشروطة؛ صورة-إلى-فيديو كنمط", "steps.free_motion"),
    # مونتاج ومحركات محلية
    ("FFmpeg", "editing", "local_engine",
     "محرك التجميع والترميز الأساسي", "concat/grade/caption"),
    ("MLT / melt", "editing", "local_engine",
     "تركيب مشاهد وكابشن آمن المنطقة", "concat"),
    ("GStreamer", "editing", "pattern_only",
     "خط أنابيب عناصر كنمط مراحل", "lib/headless_stage.py"),
    ("MoviePy", "editing", "pattern_only",
     "قصّ وتركيب برمجي كنمط واجهة", "lib/trim.py"),
    ("PyAV", "editing", "pattern_only",
     "فك إطارات دقيق كنمط فحص", "lib/check.py"),
    ("OpenTimelineIO", "editing", "pattern_only",
     "تبادل خط زمني كنمط مانيفست مشاهد", "lib/scene_plan.py"),
    ("Kdenlive", "editing", "pattern_only",
     "خط زمني متعدد المسارات كنمط", "lib/scene_plan.py"),
    ("Shotcut", "editing", "pattern_only",
     "فلاتر MLT كقائمة أنماط", "lib/grade_presets.py"),
    ("Olive", "editing", "pattern_only",
     "عقد مؤثرات كنمط", "lib/grade_presets.py"),
    ("OpenShot", "editing", "pattern_only",
     "قوالب عناوين كنمط", "lib/caption_templates.py"),
    ("Pitivi", "editing", "pattern_only",
     "وكيل تحرير خفيف كنمط معاينة", "lib/headless_stage.py"),
    ("Flowblade", "editing", "pattern_only",
     "تحرير سريع بقصّات كنمط", "lib/shorts_cut.py"),
    ("Natron", "editing", "pattern_only",
     "تركيب عقدي كنمط طبقات", "lib/headless_stage.py"),
    ("Blender VSE", "editing", "pattern_only",
     "مونتاج داخل 3D كنمط مشهد", "lib/scene_plan.py"),
    ("LosslessCut", "editing", "pattern_only",
     "قصّ بلا إعادة ترميز كنمط", "lib/trim.py"),
    ("auto-editor", "editing", "pattern_only",
     "حذف صمت تلقائي كنمط إيقاع", "lib/fix_audio.py"),
    ("CapCut", "editing", "official_his_account",
     "قوالب شورتات وكابشن تلقائي كنمط", "lib/caption_templates.py"),
    ("DaVinci Resolve", "editing", "pattern_only",
     "تدرج لوني احترافي كنمط match", "lib/grade_presets.py"),
    ("Premiere Pro", "editing", "paid_approval",
     "نص-إلى-تحرير كنمط", "lib/transcript_edit.py"),
    ("Descript", "editing", "paid_approval",
     "تحرير بالنص كنمط حذف كلمات", "lib/transcript_edit.py"),
    # فيديو برمجي/أنيميشن كود
    ("Remotion", "programmatic", "pattern_only",
     "مكونات فيديو كنمط مشهد قابل لإعادة الاستخدام",
     "lib/html_frame.py"),
    ("Revideo", "programmatic", "pattern_only",
     "مشاهد برمجية كنمط", "lib/html_frame.py"),
    ("Motion Canvas", "programmatic", "pattern_only",
     "أنيميشن شرح كنمط توقيت", "lib/code_animation.py"),
    ("Manim", "programmatic", "pattern_only",
     "أنيميشن رياضي/شرحي كنمط", "lib/code_animation.py"),
    ("Editly", "programmatic", "pattern_only",
     "مواصفة تحرير JSON كنمط", "lib/scene_plan.py"),
    ("ffmpeg.wasm", "programmatic", "pattern_only",
     "تحرير متصفح كنمط معاينة", "lib/headless_stage.py"),
    ("Synfig", "animation", "pattern_only",
     "أنيميشن متجهي كنمط طبقات", "lib/scene_style.py"),
    ("OpenToonz", "animation", "pattern_only",
     "إطارات مرسومة كنمط", "lib/scene_style.py"),
    ("Tahoma2D", "animation", "pattern_only",
     "أنيميشن 2D كنمط", "lib/scene_style.py"),
    ("Rive", "animation", "pattern_only",
     "أنيميشن تفاعلي كنمط حالة", "lib/scene_style.py"),
    ("Lottie", "animation", "pattern_only",
     "أنيميشن خفيف كنمط تراكب", "lib/hook_motion.py"),
    # كابشن وترجمة وتفريغ
    ("faster-whisper", "captions", "local_engine",
     "توقيت عبارات مقاس من الصوت", "lib/whisper_captions.py"),
    ("WhisperX", "captions", "pattern_only",
     "محاذاة كلمة-كلمة كنمط", "lib/caption_timing.py"),
    ("Whisper.cpp", "captions", "pattern_only",
     "تفريغ خفيف CPU كنمط احتياطي", "lib/whisper_captions.py"),
    ("Subtitle Edit", "captions", "pattern_only",
     "إصلاح توقيت كنمط قواعد", "lib/caption_check.py"),
    ("Aegisub", "captions", "pattern_only",
     "تنسيق ASS كنمط منطقة آمنة", "lib/caption_templates.py"),
    ("Capite", "captions", "pattern_only",
     "كابشن كلمة-كلمة كنمط", "lib/capite_captions.py"),
    # صوت وراوٍ
    ("Piper TTS", "voice", "local_engine",
     "الراوي المعتمد ar_JO-kareem-medium", "narration.voice"),
    ("ElevenLabs", "voice", "paid_approval",
     "تصميم صوت؛ بلا حساب/دفع بلا موافقة", "narration.voice"),
    ("SpeechGen", "voice", "pattern_only",
     "أصوات مصرية كقائمة مقارنة", "lib/voice_roster.py"),
    ("Coqui TTS", "voice", "pattern_only",
     "نماذج صوت محلية كنمط", "lib/tts_service.py"),
    ("Kokoro TTS", "voice", "pattern_only",
     "TTS خفيف كنمط احتياطي", "lib/tts_service.py"),
    ("Suno", "music", "paid_approval",
     "أغنية كاملة؛ المجاني بلا تجاري/تنزيل", "music"),
    ("Udio", "music", "draft_only",
     "تنزيل موقوف؛ مسودة فقط", "music"),
    ("ACE-Step", "music", "pattern_only",
     "أغنية محلية GPU كنمط أقسام", "music"),
    ("MusicGen", "music", "rejected",
     "أوزان CC BY-NC؛ مرفوض لخط الربح", "music"),
    ("YuE", "music", "rejected",
     "أوزان غير تجارية؛ مرفوض لخط الربح", "music"),
    # أفاتار ومزامنة شفاه (لا خط يومي: راوٍ رجل بلا وجه)
    ("HeyGen", "avatar", "paid_approval",
     "أفاتار متكلم كنمط؛ لا خط يومي", "lib/avatar_job.py"),
    ("D-ID", "avatar", "paid_approval",
     "صورة ناطقة كنمط", "lib/avatar_job.py"),
    ("Synthesia", "avatar", "paid_approval",
     "أفاتار مؤسسي كنمط", "lib/avatar_job.py"),
    ("Wav2Lip", "avatar", "pattern_only",
     "مزامنة شفاه كنمط فحص انحراف", "lib/avatar_job.py"),
    ("LivePortrait", "avatar", "pattern_only",
     "تحريك وجه كنمط؛ محظور محليًا في الخط", "lib/avatar_job.py"),
    ("SadTalker", "avatar", "pattern_only",
     "رأس ناطق كنمط", "lib/avatar_job.py"),
    ("MuseTalk", "avatar", "pattern_only",
     "مزامنة فورية كنمط", "lib/avatar_job.py"),
    # تحسين صورة/فيديو
    ("Real-ESRGAN", "enhance", "pattern_only",
     "رفع دقة كنمط؛ GPU بخطوته", "lib/check.py"),
    ("RIFE", "enhance", "pattern_only",
     "استيفاء إطارات كنمط نعومة", "lib/scene_motion.py"),
    ("GFPGAN", "enhance", "pattern_only",
     "ترميم وجه كنمط إطار افتتاح", "lib/first_scene.py"),
    ("CodeFormer", "enhance", "pattern_only",
     "ترميم وجه كنمط", "lib/first_scene.py"),
    ("PySceneDetect", "enhance", "pattern_only",
     "كشف حدود مشاهد كنمط", "lib/video_breakdown.py"),
    ("Video2X", "enhance", "pattern_only",
     "رفع دقة/إطارات مجمّع كنمط", "lib/check.py"),
    # قصّ شورتات وأتمتة قصص
    ("MoneyPrinterTurbo", "shorts", "pattern_only",
     "خط شورتات آلي كنمط مراحل", "lib/daily.py"),
    ("ShortGPT", "shorts", "pattern_only",
     "شورتات من نص كنمط", "lib/daily.py"),
    ("ClipsAI", "shorts", "pattern_only",
     "قصّ مقاطع من طويل كنمط", "lib/shorts_cut.py"),
    ("OpusClip", "shorts", "paid_approval",
     "درجة قابلية انتشار كنمط تقييم", "lib/clip_evaluator.py"),
    ("Pictory", "shorts", "paid_approval",
     "نص-إلى-فيديو مخزون كنمط", "lib/visual_plan.py"),
    ("InVideo", "shorts", "paid_approval",
     "قوالب نص-إلى-فيديو كنمط", "lib/visual_plan.py"),
    ("Fliki", "shorts", "paid_approval",
     "صوت+مخزون كنمط", "lib/visual_plan.py"),
    ("VEED", "shorts", "paid_approval",
     "كابشن وقصّ ويب كنمط", "lib/caption_templates.py"),
    ("OpenShorts", "shorts", "pattern_only",
     "شورتات مفتوحة كنمط", "lib/shorts_cut.py"),
    ("Y2A-Auto", "shorts", "pattern_only",
     "نقل منصات كنمط؛ بلا إعادة نشر غيرنا", "lib/recycle.py"),
    # أدوات الصورة الـ24 وبقية مسوحاتنا
    ("video-tools-24", "shorts", "pattern_only",
     "15/24 مغطاة في الاستوديو؛ جسر ثنائي", "video-tools-24/bridge"),
    ("Text Safe Zone", "captions", "local_engine",
     "منطقة كابشن آمنة 85.16% معتمدة", "lib/caption_check.py"),
    ("clipcheck", "enhance", "pattern_only",
     "فحص مقطع قبل النشر كنمط", "lib/check.py"),
    ("Storyboard Approval", "shorts", "pattern_only",
     "اعتماد مشاهد قبل الرندر كنمط", "lib/scene_plan.py"),
    ("Character Continuity CSV", "shorts", "pattern_only",
     "استمرارية شخصية كجدول", "lib/scene_plan.py"),
    ("Static Camera Lock", "motion", "local_engine",
     "قفل كاميرا للثابت؛ لا zoom-pan", "lib/scene_motion.py"),
    ("CocoCut Match Look", "editing", "local_engine",
     "مظهر match الموحد المعتمد", "lib/grade_presets.py"),
    ("SFX Kit (Wyzowl CC0)", "sfx", "pattern_only",
     "مؤثرات محلية CC0 تحت الراوي", "steps.sfx_kit"),
    ("Freefall", "shorts", "pattern_only",
     "موجّه نموذج آمن كنمط", "steps.freefall_patterns"),
    ("AlphaCode", "enhance", "pattern_only",
     "تدقيق دفاعي منظم كنمط", "steps.alphacode_audit"),
    ("Fouda Studio", "shorts", "pattern_only",
     "أنماط استوديو قصص من الصفر", "lib/daily.py"),
    ("HyperFrames", "programmatic", "pattern_only",
     "إطارات HTML كنمط", "lib/html_frame.py"),
    ("stickman-video-director", "animation", "pattern_only",
     "مشاهد عصوية كنمط توقيت", "lib/scene_style.py"),
    # مرفوض بالاسم
    ("cookie-based Flow clients", "motion", "rejected",
     "كوكيز حساب جوجل الواحد؛ مرفوض", "steps.free_motion"),
    ("credit-farming bots", "motion", "rejected",
     "حصد كريدت/حسابات متعددة؛ مرفوض", "steps.token_claim_guard"),
    ("watermark removers", "enhance", "rejected",
     "إزالة علامة/ SynthID؛ مرفوض", "lib/check.py"),
)

# احتياج يومي -> (أساسي, احتياطي) بأسماء من السجل
DAILY_NEEDS = {
    "motion": ("Google Flow / Veo Lite", "Google Vids / Omni"),
    "editing": ("FFmpeg", "MLT / melt"),
    "captions": ("faster-whisper", "Text Safe Zone"),
    "voice": ("Piper TTS", "Kokoro TTS"),
    "sfx": ("SFX Kit (Wyzowl CC0)", "FFmpeg"),
    "look": ("CocoCut Match Look", "DaVinci Resolve"),
    "shorts": ("MoneyPrinterTurbo", "video-tools-24"),
}


def catalog():
    """السجل كقواميس جديدة كل مرة (لا تعديل على الأصل)."""
    return [{"name": n, "category": c, "route": r,
             "pattern_ar": p, "consumer": u}
            for (n, c, r, p, u) in _PROJECTS]


def route_project(name):
    """مسار مشروع بالاسم؛ المجهول fail-closed لا سماح."""
    if not isinstance(name, str) or not name.strip():
        return {"ok": False, "route": "rejected",
                "reason": "empty_name"}
    wanted = name.strip().lower()
    for item in catalog():
        if item["name"].lower() == wanted:
            return {"ok": True, **item}
    return {"ok": False, "route": "rejected",
            "reason": "unknown_project_fail_closed",
            "name": name.strip()}


def audit_coverage():
    """كل بند: مسار معروف ومستهلك ونمط؛ وكل احتياج له بديلان."""
    items = catalog()
    problems = []
    names = [i["name"] for i in items]
    if len(names) != len(set(names)):
        problems.append("duplicate_names")
    for item in items:
        if item["route"] not in ROUTES:
            problems.append("bad_route:" + item["name"])
        if not item["consumer"].strip():
            problems.append("no_consumer:" + item["name"])
        if not item["pattern_ar"].strip():
            problems.append("no_pattern:" + item["name"])
    for need, pair in DAILY_NEEDS.items():
        for name in pair:
            found = route_project(name)
            if not found["ok"] or found["route"] in (
                    "rejected", "closed"):
                problems.append("need_uncovered:%s:%s" % (need, name))
    by_route = {}
    for item in items:
        by_route[item["route"]] = by_route.get(item["route"], 0) + 1
    return {"ok": not problems, "problems": problems,
            "total": len(items), "by_route": by_route,
            "categories": sorted({i["category"] for i in items})}


def plan_video_projects_bridge(cfg=None):
    """خطة الاستفادة اليومية: اختيار لكل احتياج + تدقيق تغطية."""
    audit = audit_coverage()
    needs = {}
    for need, (primary, backup) in DAILY_NEEDS.items():
        needs[need] = {"primary": route_project(primary),
                       "backup": route_project(backup)}
    return {
        "paid": False, "network": False, "checked": CHECKED,
        "total_projects": audit["total"],
        "by_route": audit["by_route"],
        "categories": audit["categories"],
        "coverage_ok": audit["ok"],
        "problems": audit["problems"],
        "daily_needs": needs,
        "detail_ar": (
            "جسر مشاريع الفيديو: %d مشروعًا في %d فئة، "
            "كلها بمسار مشروع ومستهلك في الخط اليومي؛ "
            "الحركة Flow أساسي وVids احتياطي وSeedance "
            "مسودة، والمونتاج FFmpeg/MLT والكابشن "
            "faster-whisper والصوت Piper"
            % (audit["total"], len(audit["categories"]))),
    }
