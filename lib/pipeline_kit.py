#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""عدّة خط إنتاج الفيديو — أنماط منشور «مصنع فيديوهات Muse» من الصفر.

المصدر (2026-12-16): منشور فيسبوك لصفحة «كل يوم معلومه جديده»
يلخّص خط إنتاج من ست أدوات (نموذج لغة للسكريبت، TTS مجاني،
FFmpeg للمونتاج والترجمة، ملف مهارة يعلّم الوكيل الخط، خدمة
جدولة نشر، وإضافة قياس مشاهدات) ودورة خمس مراحل: سكريبت ←
تعليق صوتي ← مونتاج وترجمة ← جدولة ونشر ← مراجعة أداء.
تعليقات المنشور أغلبها أكواد دعوة وتسويق توكنات — رُفضت،
ولم يُثبَّت أي شيء منها ولم تُستخدم كوكيز أو حسابات.

البديل أنماط عامة معاد بناؤها من الصفر بما يناسب خطنا
(راوٍ Piper، كتابة مقاسة من الصوت أسفل الصورة، مواعيد ثابتة
بالأرقام، فيديو يوتيوب واحد يوميًا):
- ``plan``: خطة خط إنتاج كاملة لموضوع واحد: مراحل خمس
  بأدواتنا المجانية وبدائلها، ومقاسات أفقي/عمودي، وبوابة
  هوك قبل أي إنتاج.
- ``queue``: طابور جدولة نشر محلي (بديل خدمة جدولة خارجية):
  مواعيد ثابتة لكل منصة، عنصر واحد لكل موعد، بلا نشر مزدوج.
- ``review``: مراجعة أداء بعد النشر: مشاهدات/تعليقات مقابل
  خط أساس (إجابات المعضلة قياس تاريخي فقط)، وقرار تطوير واحد.
- ``gate``: بوابة جاهزية قبل النشر: هوك مقاس، مدة، نص أسفل
  الصورة، غياب صيغة المعضلة المحذوفة، وعدم تكرار نفس الموعد.
"""
from __future__ import annotations

STAGES = ("script", "voice", "montage", "schedule", "review")

# أدواتنا الفعلية لكل مرحلة وبديل مجاني — بلا حسابات خارجية جديدة.
TOOL_MATRIX = {
    "script": {"ours": "gemini-3.5-flash-lite", "free_alt": "nemotron (OpenRouter free)"},
    "voice": {"ours": "Piper ar_JO-kareem-medium", "free_alt": "Supertonic M1 / SILMA (صوتنا)"},
    "montage": {"ours": "FFmpeg + melt (MLT)", "free_alt": "html-frame"},
    "schedule": {"ours": "كرونات الاستوديو بمواعيد ثابتة", "free_alt": "طابور queue المحلي"},
    "review": {"ours": "قياس 24 ساعة + سجل تجربة", "free_alt": "قراءة علنية لصفحة الفيديو"},
}

# مواعيدنا الثابتة بالأرقام (Africa/Cairo).
SLOTS = {
    "facebook": ("09:00", "15:00", "20:30"),
    "youtube": ("21:00",),
    "tiktok": ("09:00", "17:00", "22:00"),
}

FORMATS = {
    "vertical": {"size": "720x1280", "duration_s": (50, 60)},
    "horizontal": {"size": "1280x720", "duration_s": (240, 720)},
}


def plan(topic: str, fmt: str = "vertical") -> dict:
    """خطة خط إنتاج لموضوع واحد بمراحل خمس وبوابة هوك."""
    topic = (topic or "").strip()
    if not topic:
        raise ValueError("الموضوع فارغ")
    if fmt not in FORMATS:
        raise ValueError(f"صيغة غير معروفة: {fmt}")
    return {
        "topic": topic,
        "format": fmt,
        "size": FORMATS[fmt]["size"],
        "duration_s": FORMATS[fmt]["duration_s"],
        "stages": [
            {"stage": s, "tool": TOOL_MATRIX[s]["ours"],
             "free_alt": TOOL_MATRIX[s]["free_alt"]}
            for s in STAGES
        ],
        "hook_gate": "هوك ≤7 كلمات ينتهي ≤2ث، ضربة ثانية ≤5ث، لا خلفية قبل 10ث",
        "dilemma": "none-2026-12-17 — محذوفة نهائيًا: لا تراكب "
                   "افتتاح ولا بطاقة نهاية ولا سطر كابشن/أول تعليق",
    }


def queue(items: list[dict]) -> dict:
    """طابور جدولة محلي: عنصر واحد لكل (منصة، موعد) بلا تكرار.

    كل عنصر: {"platform", "slot", "title"}. موعد خارج مواعيد
    المنصة الثابتة أو تكرار نفس الموعد يُرفض صراحة.
    """
    seen: set[tuple[str, str]] = set()
    out = []
    for it in items or []:
        platform = str(it.get("platform", "")).strip()
        slot = str(it.get("slot", "")).strip()
        title = str(it.get("title", "")).strip()
        if platform not in SLOTS:
            raise ValueError(f"منصة غير معروفة: {platform}")
        if slot not in SLOTS[platform]:
            raise ValueError(f"موعد {slot} خارج مواعيد {platform} الثابتة {SLOTS[platform]}")
        if not title:
            raise ValueError("عنوان فارغ في الطابور")
        key = (platform, slot)
        if key in seen:
            raise ValueError(f"نشر مزدوج مرفوض: {platform} {slot}")
        seen.add(key)
        out.append({"platform": platform, "slot": slot, "title": title})
    out.sort(key=lambda x: (x["slot"], x["platform"]))
    return {"queue": out, "count": len(out)}


def review(views: int, answers: int, baseline_views: int) -> dict:
    """مراجعة أداء: مشاهدات مقابل خط أساس (answers قياس
    تاريخي لإجابات المعضلة قبل حذفها 2026-12-17 فقط)."""
    if views < 0 or answers < 0 or baseline_views <= 0:
        raise ValueError("أرقام مراجعة غير صالحة")
    ratio = views / baseline_views
    per_1000 = (answers * 1000 / views) if views else 0.0
    if ratio >= 1.5:
        decision = "كرّر النمط: نفس بنية الهوك والموعد"
    elif ratio >= 0.7:
        decision = "ثبّت الموعد وغيّر الهوك فقط"
    else:
        decision = "غيّر الهوك والموضوع، لا تزد الكمية"
    return {
        "views": views,
        "answers": answers,
        "answers_per_1000_views": round(per_1000, 2),
        "vs_baseline": round(ratio, 2),
        "decision": decision,
    }


def gate(hook_words: int, hook_end_s: float, duration_s: float,
         text_below_picture: bool, dilemma_absent: bool = True,
         fmt: str = "vertical") -> dict:
    """بوابة جاهزية قبل النشر — كل شرط صريح بنتيجته.
    dilemma_absent: صيغة المعضلة محذوفة نهائيًا 2026-12-17
    فحضورها يُسقط البوابة."""
    if fmt not in FORMATS:
        raise ValueError(f"صيغة غير معروفة: {fmt}")
    lo, hi = FORMATS[fmt]["duration_s"]
    checks = {
        "hook_words_le_7": 0 < hook_words <= 7,
        "hook_ends_le_2s": 0 < hook_end_s <= 2.0,
        "duration_in_range": lo <= duration_s <= hi,
        "text_below_picture_only": bool(text_below_picture),
        "dilemma_absent": bool(dilemma_absent),
    }
    return {"pass": all(checks.values()), "checks": checks}


import json as _json


def _load_items(path):
    with open(path, encoding="utf-8") as fh:
        data = _json.load(fh)
    if isinstance(data, dict):
        data = data.get("items") or data.get("queue") or []
    if not isinstance(data, list):
        raise ValueError("الملف يجب أن يحمل قائمة JSON")
    return data


def dispatch(args):
    action = args.action
    if action == "plan":
        return plan(args.topic, fmt=args.format)
    if action == "queue":
        return queue(_load_items(args.file))
    if action == "review":
        return review(args.views, args.answers, args.baseline)
    if action == "gate":
        return gate(args.hook_words, args.hook_end, args.duration,
                    args.text_below, not args.dilemma,
                    fmt=args.format)
    raise ValueError("إجراء غير معروف: %s" % action)


def _human(result):
    if "stages" in result:
        return ("خطة «%s» %s: %s — %s"
                % (result["topic"], result["size"],
                   " ← ".join(s["stage"] for s in result["stages"]),
                   result["hook_gate"]))
    if "queue" in result:
        return "طابور جدولة: %d عنصرًا بلا نشر مزدوج" % result["count"]
    if "decision" in result:
        return ("مشاهدات %d (×%.2f خط الأساس)، إجابات %.2f/1000 — %s"
                % (result["views"], result["vs_baseline"],
                   result["answers_per_1000_views"], result["decision"]))
    if "checks" in result:
        failed = [k for k, v in result["checks"].items() if not v]
        return ("بوابة الجاهزية: ناجحة" if result["pass"]
                else "بوابة الجاهزية: فاشلة — " + "، ".join(failed))
    return _json.dumps(result, ensure_ascii=False, allow_nan=False)


def register(subparsers):
    p = subparsers.add_parser(
        "pipeline-kit",
        help="عدّة خط إنتاج فيديو أصلية (أنماط منشور مصنع "
             "فيديوهات من الصفر بلا خدمة جدولة خارجية ولا "
             "حسابات): plan خطة مراحل خمس بأدواتنا، queue "
             "طابور جدولة محلي بمواعيد ثابتة بلا نشر مزدوج، "
             "review مراجعة أداء مقابل خط أساس، gate بوابة "
             "جاهزية قبل النشر")
    p.add_argument("action", choices=["plan", "queue", "review", "gate"])
    p.add_argument("--topic", default="", help="موضوع الفيديو (plan)")
    p.add_argument("--format", default="vertical",
                   choices=["vertical", "horizontal"],
                   help="صيغة الفيديو (plan/gate)")
    p.add_argument("--file", default="",
                   help="ملف JSON عناصر الطابور (queue)")
    p.add_argument("--views", type=int, default=0, help="مشاهدات (review)")
    p.add_argument("--answers", type=int, default=0,
                   help="إجابات معضلة تاريخية قبل الحذف (review)")
    p.add_argument("--baseline", type=int, default=1,
                   help="مشاهدات خط الأساس (review)")
    p.add_argument("--hook-words", type=int, default=0,
                   help="كلمات الهوك (gate)")
    p.add_argument("--hook-end", type=float, default=0.0,
                   help="نهاية الهوك بالثواني (gate)")
    p.add_argument("--duration", type=float, default=0.0,
                   help="مدة الفيديو بالثواني (gate)")
    p.add_argument("--text-below", action="store_true",
                   help="النص أسفل الصورة فقط (gate)")
    p.add_argument("--dilemma", action="store_true",
                   help="صيغة معضلة حاضرة — تُسقط البوابة "
                        "(محذوفة نهائيًا 2026-12-17) (gate)")
    return p


# أنماط MoonReel (24 ديسمبر 2026) من الصفر: حزمة واحدة من فكرة،
# وبصمة أسلوب مقاسة، وبوابة ترفض جسور كوكيز الجلسة غير الرسمية.

def session_bridge_gate(uses_session_cookies: bool,
                        official_api: bool) -> dict:
    """أي جسر يأتمت موقعًا بكوكيز جلسة حساب مرفوض فشلًا مغلقًا.

    البديل المشروع: API رسمي أو استخدام الموقع يدويًا بحساب
    المستخدم نفسه، لا حساب فرعي للالتفاف ولا تدوير حسابات.
    """
    ok = official_api and not uses_session_cookies
    return {"pass": ok,
            "reason": ("API رسمي بلا كوكيز جلسة" if ok else
                       "جسر غير رسمي بكوكيز جلسة: خطر حساب ومخالفة شروط")}


def package_manifest(idea: str, omar_recording_ready: bool) -> dict:
    """حزمة منصات من فكرة واحدة، صوت عمر أولًا ومراجعة قبل الإنتاج."""
    idea = (idea or "").strip()
    if not idea:
        raise ValueError("الفكرة فارغة")
    return {
        "idea": idea,
        "voice_first": "عمر محسن الأصلي المطابق حرفيًا",
        "ready": bool(omar_recording_ready),
        "review_before_production": True,
        "outputs": [
            {"format": "vertical 9:16", "platforms": ["facebook", "youtube-shorts", "tiktok"]},
            {"format": "horizontal 16:9", "platforms": ["youtube-long"]},
        ],
        "subtitles": "أسفل الصورة فقط متزامنة مع الصوت الفعلي",
    }


def style_dna_profile(cuts_per_minute: float, avg_shot_s: float,
                      hook_words: int) -> dict:
    """بصمة أسلوب مقاسة بأرقام إيقاع فقط، لا نسخ محتوى مرجعي."""
    if cuts_per_minute <= 0 or avg_shot_s <= 0 or hook_words <= 0:
        raise ValueError("قياسات الأسلوب يجب أن تكون موجبة")
    return {"cuts_per_minute": cuts_per_minute,
            "avg_shot_s": avg_shot_s, "hook_words": hook_words,
            "copy_content": False}


__all__ = ["STAGES", "TOOL_MATRIX", "SLOTS", "FORMATS", "plan",
           "queue", "review", "gate", "dispatch", "register",
           "session_bridge_gate", "package_manifest", "style_dna_profile"]
