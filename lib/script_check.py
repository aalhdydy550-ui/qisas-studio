#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""بوابة سكريبت نصية قبل الإنتاج — `script-check` (جولة v0.1.58، W4).

من مرحلة «السكريبت» في خطوط توليد الشورتات الكاملة
(MoneyPrinterTurbo/OpenReels): نص مكتمل مُتحقَّق منه قبل أي
إنفاق — الفكرة فقط، بلا نسخ كود إطلاقًا، وتنفيذ جديد من الصفر
بالمكتبة القياسية.

القيمة: الاستوديو يفحص الفيديو الجاهز (`lib/check.py`) ويولّد
الأفكار (`lib/ideas.py`) لكنه لا يفحص نص السكريبت نفسه قبل
الإنفاق؛ فسكريبت ضعيف يُكتشف بعد صرف 6 مقاطع Veo (120 وحدة
من رصيد ~200) + وقت ريندر وسرد. هذه البوابة تمسك الهوك الضعيف
والعبرة الغائبة والسؤال الختامي الغائب وعدد المشاهد الخاطئ
ولغة بوابة المتابعة وذكر الموسيقى ونهايات الأجزاء المحلولة
قبل أي وحدة Veo.

الفحوصات نصية فقط — بلا فيديو وبلا إنفاق وبلا شبكة وبلا LLM
وبلا عشوائية. يعيد استخدام القراءة فقط:
- `lib/dna.py::score_hook` لدرجة الهوك (0–10).
- `lib/ideas.py::valid_hook` لقواعد الهوك (جملة واحدة، لا يبدأ
  برقم أبدًا، ≤140 حرفًا، بلا وسوم ASS) + قاعدة 5–7 مشاهد.
- `lib/caption_check.py::sentence_issue` للغة بوابة المتابعة.

المدخل: سكريبت كامل قاموسًا::

    {"title": ..., "hook": ..., "text": ...,
     "moral": ..., "closing_question": ...,
     "parts": 1,                # عدد صحيح 1–3 أو قائمة أجزاء
     "scenes": [...],           # اختياري: مشاهد معلنة
     "part_endings": [...],     # اختياري: نهاية كل جزء نصًا
     "timed_phrases": [...],    # اختياري: عبارات موقوتة
     "narration_audio": ...,    # اختياري: مسار صوت سرد (wav)
     "narration_wpm": ...,      # اختياري: معدل سرد يمرره المشغّل
     "narration_duration_seconds": ...}  # اختياري: مدة مقاسة

المدة المقدّرة: تُحسب فقط عند توفر صوت سرد أو عبارات موقوتة
أو معدل سرد يمرره المشغّل صراحةً؛ وإلا تبقى «غير مقاسة» — بلا
اختراع أرقام. لا معدل سرد افتراضي مخترع في هذه الوحدة: أي رقم
بلا مصدر يُذكر «غير مقاس».

قاعدة نهايات الأجزاء: عند `parts > 1` يجب أن ينتهي كل جزء
وسيط (كل جزء إلا الأخير) بهوك/سؤال لا بحلّ؛ فالجزء الأخير
وحده هو الذي يحلّ العقدة بالعبرة. نهايات الأجزاء تُؤخذ من
`part_endings` أو من `parts` كقائمة أجزاء أو من مشاهد تحمل
مفتاح `part`؛ وبلا أي منها تكون النهايات «غير مقاسة» فلا
تجتاز البوابة (بوابة لا تمرّر ما لا تستطيع التحقق منه).

رموز الخروج (مثل `seo-check`): 0 سليم، 1 تقرير غير سليم
(بوابة قبل الإنتاج)، 2 مدخل فاسد.

إضافة (جولة v0.1.68 — story-video §6.3/§6.5/§6.6): قائمة فحص
القصة من 10 بنود (`check_story_checklist` — حقول معلنة
اختيارية؛ البند غير المقاس لا يُفشل البوابة)، وعدّاد أسئلة
مفتوحة «سؤال جديد كل 10 ثوانٍ» (`check_question_cadence`)،
وحقل «قواعد/وعود» في السكريبت (`rules` + `numbered_fact` —
كل قاعدة لها مشهد دفع موثّق). كلها مدمجة في `check_script`
كفحوصات إضافية بنفس اتفاقية ok True/False/None.

التوصيل كأمر `script-check` في `studio.py` ليس من هذه الوحدة؛
`cmd_script_check(args)` جاهزة للتوصيل بنمط `cmd_*` المتبع.

بوابة السكربت قبل الإنتاج (2026-12-17): `check_script`
يدمج `lib.hook_gate.evaluate_opening` فحصًا صلبًا يفشل
`ok`/`issues` قبل التسجيل/التجميع — عبارة الهوك الأولى
≤7 كلمات، والجملة/المقطع الثاني ضربة ملموسة (رقم/اسم/
مكان أو سؤال جديد) لا خلفية، وحظر أي تمهيد/خلفية/تعريف
شخصية قبل الثانية 10. الدليل: احتفاظ فيسبوك متوسط 7.22%
في 16 ديسمبر والخلفية «يُحكى…» بدأت 2.485 و4.279 و2.436ث
رغم هوكات نحو ثانيتين. البدايات مقاسة من `timed_phrases`
إن حملت نصًا، أو مقدّرة من `narration_wpm` إن مرّره
المشغّل (تقدير معلن)، وإلا قاعدة أول 3 جمل المحافظة
المعلنة «غير مقاسة زمنيًا» بلا زمن مخترع. التقرير الكامل
في `result["script_gate"]` ويظهر في `format_report`.
"""
import argparse
import json
import os
import re
import wave

from lib import caption_check
from lib import dna as dna_lib
from lib import hook_gate
from lib import ideas as ideas_lib

# نطاق مدة الشورت بالثواني (صيغة الاستوديو: 50–60 ثانية).
MIN_DURATION_SECONDS = 50
MAX_DURATION_SECONDS = 60
# عدد المشاهد/النبضات لشورت 50–60ث (قواعد `lib/ideas.py`).
MIN_SCENES = 5
MAX_SCENES = 7
# عتبة الهوك: أقل من 6 «ضعيف — يُستبعد» حسب جدول maquina.
HOOK_MIN_SCORE = 6

# كلمات تنهي الجزء بحلّ (عبرة/ختام) مقابل هوك/سؤال.
_PAYOFF_WORDS = ("العبرة", "الدرس", "تعلم", "فهم", "عرف",
                 "ندم", "تاب", "رجع", "حصد", "في النهاية",
                 "أخيرًا", "وهكذا")
# ذكر موسيقى = مخالفة صيغة (الاستوديو بلا موسيقى — الافتراضي
# القائم؛ تغييره يحتاج دليلًا حسب تفويض 2026-11-26 10:09،
# ولا دليل هنا فيُبقي الفحص على الافتراضي).
_MUSIC_MARKERS = ("موسيق", "موسيقا", "معزوفة", "music",
                  "soundtrack")

_QUESTION_WORDS = dna_lib.QUESTION_WORDS
_SUSPENSE_WORDS = dna_lib.SUSPENSE_WORDS

# معرّفات مشاكل ثابتة (نمط `caption_check`): الفئة ←
# (المعرّف، الخطورة).
_ISSUE_META = {
    "hook_weak": ("SC-HOOK-001", "high"),
    "hook_digit": ("SC-HOOK-002", "high"),
    "hook_rules": ("SC-HOOK-003", "high"),
    "moral": ("SC-MORAL-001", "high"),
    "question": ("SC-QUESTION-001", "high"),
    "scenes": ("SC-SCENES-001", "high"),
    "follow_gate": ("SC-FOLLOW-001", "high"),
    "music": ("SC-MUSIC-001", "high"),
    "parts_ending": ("SC-PARTS-001", "high"),
    "parts_unmeasured": ("SC-PARTS-002", "medium"),
    "duration": ("SC-DURATION-001", "medium"),
    "story_cold_open": ("SC-STORY-001", "medium"),
    "story_dilemma": ("SC-STORY-002", "medium"),
    "story_twist": ("SC-STORY-003", "medium"),
    "story_rules": ("SC-STORY-004", "medium"),
    "story_price": ("SC-STORY-005", "medium"),
    "story_relief": ("SC-STORY-006", "medium"),
    "story_last_line": ("SC-STORY-007", "medium"),
    "story_choice": ("SC-STORY-008", "medium"),
    "story_kid": ("SC-STORY-010", "medium"),
    "question_cadence": ("SC-QUEST-001", "medium"),
    "script_gate_hook": ("SC-GATE-001", "high"),
    "script_gate_beat": ("SC-GATE-002", "high"),
    "script_gate_preamble": ("SC-GATE-003", "high"),
    "fierce_critic": ("SC-CRITIC-001", "high"),
    "showability": ("SC-SHOW-001", "high"),
    "single_premise": ("SC-PREMISE-001", "high"),
    "numbered_escalation": ("SC-ESCALATION-001", "high"),
    "leak_climax": ("SC-LEAK-001", "high"),
    "long_form": ("SC-LONG-001", "high"),
    "thumbnail": ("SC-THUMB-001", "high"),
    "trend_adoption": ("SC-TREND-001", "high"),
}

# إصلاحات بوابة السكربت قبل الإنتاج حسب نوع الفشل.
_GATE_ISSUE_KEYS = {
    "hook_words": "script_gate_hook",
    "second_beat": "script_gate_beat",
    "preamble": "script_gate_preamble",
}
_GATE_FIXES = {
    "hook_words": "قصّر عبارة الهوك الأولى إلى 7 كلمات كحد "
                  "أقصى قبل التسجيل.",
    "second_beat": "اجعل العبارة/الجملة الثانية ضربة ملموسة: "
                   "رقم أو اسم أو مكان محدد أو سؤال جديد — لا "
                   "خلفية ولا حدث عام بلا تفصيلة.",
    "preamble": "احذف التمهيد/الخلفية/تعريف الشخصية من أول "
                "10 ثوانٍ (أو أول 3 جمل عند غياب القياس) "
                "وانقله بعد الضربة الثانية إن لزم.",
}

# --- قائمة فحص القصة من 10 بنود (story-video §6.3، جولة v0.1.68) ---
# البنود تُقاس من حقول معلنة اختيارية في السكريبت (انظر
# check_story_checklist)؛ فالبند بلا حقل معلن «غير مقاس»
# (ok=None) لا يُفشل البوابة — مثل المدة غير المقاسة — والبند
# المعلن الفاشل وحده يُفشلها. البند 9 (بلا حشو) إرشادي دائمًا:
# يُبلَّغ ولا يُفشل أبدًا.
# الحقول الاختيارية: cold_open {moment, clock}، dilemma
# {cost, text}، twist_fraction (0–1) أو twist_at_seconds،
# rules [{rule, payoff_scene}] + numbered_fact، unpaid_price،
# false_relief، last_line، choice {options: [أ، ب]}،
# kid_test {ok, note}.
_TWIST_MIN_FRACTION = 0.30
_TWIST_MAX_FRACTION = 0.70
_CLOCK_WORDS = ("الساعة", "منتصف الليل", "الفجر", "الظهر",
                "العصر", "المغرب", "العشاء", "صباحًا", "مساءً",
                "ليلًا", "فجرًا", "ظهرًا")
_COST_WORDS = ("ماء", "ثقة", "أمان", "مال", "وقت", "حياة",
               "سمعة", "كرامة", "بيت", "أهل")
_DIALOGUE_MARKERS = ("«", "»", "قال", "قالت", "سأل", "سألت",
                     "همس", "صرخ", "ردّ", "ردت", "قال:")
_IMAGE_MARKERS = ("صورة", "مشهد", "يرى", "رأى", "نظر", "وقف",
                  "جلس", "الباب", "النافذة", "أمامه", "خلفه",
                  "ينظر", "يمد", "يسقط")
_AR_DIGITS = "0123456789٠١٢٣٤٥٦٧٨٩"
# كلمات وظيفية عربية لا تنتهي بها قطعة كابشن (المقابل العربي
# لقاعدة story-video §6.7) — تُستخدم هنا لإشارة «الحشو» فقط.
_FILLER_SIGNAL_WORDS = (_QUESTION_WORDS + dna_lib.CONFLICT_WORDS
                        + dna_lib.SUSPENSE_WORDS
                        + dna_lib.TWIST_WORDS
                        + dna_lib.PAYOFF_WORDS)
# فجوة بلا سؤال تُحذَّر (سؤال جديد كل ~10 ثوانٍ — story-video
# §6.6): فجوة تتجاوز نافذتين متتاليتين تعني مقطعًا طويلًا
# بلا سؤال.
QUESTION_GAP_WARN_SECONDS = 20.0
QUESTION_EVERY_SECONDS = 10.0


def _has_clock(text):
    """هل في النص ساعة/وقت محدد (رقم أو كلمة وقت)؟"""
    text = text or ""
    if any(ch in _AR_DIGITS for ch in text):
        return True
    return any(w in text for w in _CLOCK_WORDS)


def _story_item(name, ok, detail):
    return {"name": name, "ok": ok, "detail": detail}


class ScriptCheckError(Exception):
    """مدخل فاسد لبوابة السكريبت (رسالته عربية)."""


def _is_str(value):
    return isinstance(value, str)


def _clean(value):
    return value.strip() if _is_str(value) else ""


def _words(text):
    return (text or "").split()


def _tokens(text):
    return [t for t in re.split(r"[\s،؛:()\"'«»!?؟.\-…/]+",
                                text or "") if t]


def _is_question(text):
    """هل النص سؤال (علامة استفهام أو أداة استفهام)؟"""
    text = text or ""
    if "؟" in text or "?" in text:
        return True
    return any(tok in _QUESTION_WORDS for tok in _tokens(text))


def _has_suspense(text):
    return any(dna_lib._word_in(text, w) for w in _SUSPENSE_WORDS)


def _ending_kind(ending):
    """صنّف نهاية جزء: "hook" (هوك/سؤال) أو "resolution"
    (حلّ/عبرة) أو "plain" (لا هذا ولا ذاك)."""
    ending = (ending or "").strip()
    if not ending:
        return "plain"
    if _is_question(ending) or _has_suspense(ending):
        return "hook"
    if any(w in ending for w in _PAYOFF_WORDS):
        return "resolution"
    return "plain"


def _scene_text(scene):
    """نص مشهد واحد: سلسلة نصية أو قاموس بمفتاح نصي."""
    if _is_str(scene):
        return scene.strip()
    if isinstance(scene, dict):
        for key in ("text", "prompt", "narration"):
            value = scene.get(key)
            if _is_str(value) and value.strip():
                return value.strip()
    return ""


def _count_scenes(script):
    """عدد المشاهد/النبضات + مصدر العد.

    مشاهد معلنة في `scenes` أولًا؛ وإلا جمل نص السكريبت
    (تقسيم `caption_check.split_sentences`) كبديل تقريبي.
    """
    scenes = script.get("scenes")
    if isinstance(scenes, list):
        count = sum(1 for s in scenes if _scene_text(s))
        return count, "مشاهد معلنة"
    sentences = caption_check.split_sentences(script.get("text") or "")
    return len(sentences), "جمل النص"


def _part_endings(script):
    """نهايات الأجزاء نصًا (أو None إن تعذّر اشتقاقها).

    المصادر بالترتيب: `part_endings`، ثم `parts` كقائمة أجزاء،
    ثم مشاهد مجمّعة بمفتاح `part`.
    """
    endings = script.get("part_endings")
    if isinstance(endings, list) and endings:
        return [_clean(e) for e in endings if _is_str(e) and e.strip()]
    parts = script.get("parts")
    if isinstance(parts, list) and parts:
        out = []
        for part in parts:
            if _is_str(part):
                sents = caption_check.split_sentences(part)
                out.append(sents[-1] if sents else part.strip())
            elif isinstance(part, dict):
                ending = part.get("ending")
                if _is_str(ending) and ending.strip():
                    out.append(ending.strip())
                else:
                    text = _clean(part.get("text"))
                    sents = caption_check.split_sentences(text)
                    out.append(sents[-1] if sents else text)
        return [e for e in out if e]
    scenes = script.get("scenes")
    if isinstance(scenes, list) and scenes:
        grouped = {}
        for scene in scenes:
            if not isinstance(scene, dict):
                continue
            part_no = scene.get("part")
            text = _scene_text(scene)
            if isinstance(part_no, int) and not isinstance(part_no, bool) \
                    and text:
                grouped.setdefault(part_no, []).append(text)
        if grouped:
            return [grouped[k][-1] for k in sorted(grouped)]
    return None


def _part_count(script):
    """عدد الأجزاء: من `parts` (عدد أو قائمة) — 1 افتراضيًا."""
    parts = script.get("parts")
    if parts is None:
        return 1
    if isinstance(parts, list):
        return len(parts)
    return parts


def _parse_time(value):
    """حوّل زمنًا إلى ثوانٍ: رقم، أو «MM:SS.cc» / «HH:MM:SS.cc»."""
    if isinstance(value, bool):
        raise ScriptCheckError("زمن غير صالح في العبارات الموقوتة: %r"
                               % (value,))
    if type(value) in (int, float):
        return float(value)
    if _is_str(value):
        text = value.strip()
        try:
            return float(text)
        except ValueError:
            pass
        parts = text.split(":")
        try:
            nums = [float(p) for p in parts]
        except ValueError:
            raise ScriptCheckError(
                "زمن غير صالح في العبارات الموقوتة: %s" % value)
        if len(nums) == 2:
            return nums[0] * 60 + nums[1]
        if len(nums) == 3:
            return nums[0] * 3600 + nums[1] * 60 + nums[2]
    raise ScriptCheckError("زمن غير صالح في العبارات الموقوتة: %r"
                           % (value,))


def _phrases_duration(phrases):
    """المدة من عبارات موقوتة: آخر نهاية − أول بداية.

    كل عبارة قاموس بمفاتيح start/end (أو start_seconds /
    end_seconds أو start_ms / end_ms) أو زوج [بداية، نهاية].
    """
    starts = []
    ends = []
    for phrase in phrases:
        if isinstance(phrase, dict):
            start = None
            end = None
            for s_key, e_key, scale in (
                    ("start", "end", 1.0),
                    ("start_seconds", "end_seconds", 1.0),
                    ("start_ms", "end_ms", 0.001)):
                if s_key in phrase and e_key in phrase:
                    start = _parse_time(phrase[s_key]) * scale
                    end = _parse_time(phrase[e_key]) * scale
                    break
            if start is None or end is None:
                raise ScriptCheckError(
                    "عبارة موقوتة بلا بداية/نهاية: %r" % (phrase,))
        elif isinstance(phrase, (list, tuple)) and len(phrase) == 2:
            start = _parse_time(phrase[0])
            end = _parse_time(phrase[1])
        else:
            raise ScriptCheckError(
                "عبارة موقوتة بصيغة غير معروفة: %r" % (phrase,))
        if end <= start:
            raise ScriptCheckError(
                "عبارة موقوتة نهايتها قبل بدايتها: %r" % (phrase,))
        starts.append(start)
        ends.append(end)
    if not starts:
        return None
    return round(max(ends) - min(starts), 2)


def _wav_duration(path):
    """مدة ملف WAV بالثواني عبر المكتبة القياسية فقط."""
    try:
        with wave.open(path, "rb") as wav:
            frames = wav.getnframes()
            rate = wav.getframerate()
            if rate <= 0:
                return None
            return round(frames / rate, 2)
    except (wave.Error, OSError, EOFError):
        return None


def estimate_duration(script, timed_phrases=None, narration_audio=None,
                      narration_wpm=None,
                      narration_duration_seconds=None):
    """قدّر مدة السرد بالثواني.

    يرجع (المدة أو None، المصدر أو None). المصادر بالترتيب:
    عبارات موقوتة، ثم صوت سرد (ملف wav أو مدة مقاسة يمررها
    المشغّل)، ثم معدل سرد يمرره المشغّل مع عدد كلمات النص.
    بلا أي منها: (None, None) — «غير مقاسة»، بلا اختراع أرقام.
    """
    phrases = timed_phrases if timed_phrases is not None \
        else script.get("timed_phrases")
    if phrases is not None:
        if not isinstance(phrases, list):
            raise ScriptCheckError(
                "العبارات الموقوتة يجب أن تكون قائمة")
        if phrases:
            return _phrases_duration(phrases), "timed_phrases"
    audio = narration_audio if narration_audio is not None \
        else script.get("narration_audio")
    duration = narration_duration_seconds \
        if narration_duration_seconds is not None \
        else script.get("narration_duration_seconds")
    if duration is not None:
        if isinstance(duration, bool) \
                or type(duration) not in (int, float) \
                or duration <= 0:
            raise ScriptCheckError(
                "مدة السرد المقاسة يجب أن تكون رقمًا موجبًا")
        return round(float(duration), 2), "narration_audio"
    if audio is not None:
        if not _is_str(audio):
            raise ScriptCheckError("مسار صوت السرد يجب أن يكون نصًا")
        path = os.path.expanduser(audio)
        if not os.path.isfile(path):
            raise ScriptCheckError(
                "ملف صوت السرد غير موجود: %s" % audio)
        if path.lower().endswith(".wav"):
            measured = _wav_duration(path)
            if measured is not None:
                return measured, "narration_audio"
        return None, None
    wpm = narration_wpm if narration_wpm is not None \
        else script.get("narration_wpm")
    if wpm is not None:
        if isinstance(wpm, bool) or type(wpm) not in (int, float) \
                or wpm <= 0:
            raise ScriptCheckError(
                "معدل السرد يجب أن يكون رقمًا موجبًا (كلمة/دقيقة)")
        words = len(_words(script.get("text") or ""))
        if words == 0:
            return None, None
        return round(words / float(wpm) * 60.0, 2), "narration_wpm"
    return None, None


def validate_script(script):
    """تحقق من سلامة بنية المدخل. يرفع ScriptCheckError إن فاسد.

    الفاسد: ليس قاموسًا؛ أو عنوان/هوك/نص غائب أو ليس نصًا أو
    فارغ؛ أو عبرة/سؤال ختامي ليس نصًا إن وُجد؛ أو `parts` ليس
    عددًا صحيحًا 1–3 ولا قائمة أجزاء؛ أو `scenes` ليس قائمة؛
    أو مشهد ليس نصًا ولا قاموسًا نصيًا. أما العبرة الغائبة
    والسؤال الختامي الغائب فليسا مدخلًا فاسدًا بل فحصان
    فاشلان (يظهران في التقرير برمز خروج 1).
    """
    if not isinstance(script, dict):
        raise ScriptCheckError("المدخل يجب أن يكون قاموس سكريبت")
    for field in ("title", "hook", "text"):
        value = script.get(field)
        if not _is_str(value) or not value.strip():
            raise ScriptCheckError(
                "حقل %s غائب أو فارغ — السكريبت يحتاج عنوانًا "
                "وهوكًا ونصًا" % field)
    for field in ("moral", "closing_question"):
        value = script.get(field)
        if value is not None and not _is_str(value):
            raise ScriptCheckError(
                "حقل %s يجب أن يكون نصًا" % field)
    parts = script.get("parts")
    if parts is not None:
        if isinstance(parts, bool):
            raise ScriptCheckError("عدد الأجزاء يجب أن يكون عددًا "
                                   "صحيحًا 1–3 أو قائمة أجزاء")
        if isinstance(parts, int):
            if parts < 1 or parts > 3:
                raise ScriptCheckError(
                    "عدد الأجزاء يجب أن يكون بين 1 و3 (وصل: %s)"
                    % parts)
        elif isinstance(parts, list):
            if not parts:
                raise ScriptCheckError("قائمة الأجزاء فارغة")
            for part in parts:
                if not _is_str(part) and not isinstance(part, dict):
                    raise ScriptCheckError(
                        "كل جزء يجب أن يكون نصًا أو قاموسًا")
        else:
            raise ScriptCheckError(
                "عدد الأجزاء يجب أن يكون عددًا صحيحًا 1–3 أو "
                "قائمة أجزاء")
    scenes = script.get("scenes")
    if scenes is not None:
        if not isinstance(scenes, list):
            raise ScriptCheckError("المشاهد يجب أن تكون قائمة")
        for scene in scenes:
            if not _is_str(scene) and not isinstance(scene, dict):
                raise ScriptCheckError(
                    "كل مشهد يجب أن يكون نصًا أو قاموسًا")
            if isinstance(scene, dict) and not _scene_text(scene):
                raise ScriptCheckError(
                    "مشهد قاموسي بلا نص (text/prompt/narration)")
    endings = script.get("part_endings")
    if endings is not None and not isinstance(endings, list):
        raise ScriptCheckError("نهايات الأجزاء يجب أن تكون قائمة")
    # حقول قائمة فحص القصة العشر (اختيارية — الأنواع فقط).
    cold = script.get("cold_open")
    if cold is not None:
        if not isinstance(cold, dict):
            raise ScriptCheckError("حقل cold_open يجب أن يكون قاموسًا")
        for field in ("moment", "clock"):
            value = cold.get(field)
            if value is not None and not _is_str(value):
                raise ScriptCheckError(
                    "حقل cold_open.%s يجب أن يكون نصًا" % field)
    dilemma = script.get("dilemma")
    if dilemma is not None:
        if not isinstance(dilemma, dict):
            raise ScriptCheckError("حقل dilemma يجب أن يكون قاموسًا")
        for field in ("cost", "text"):
            value = dilemma.get(field)
            if value is not None and not _is_str(value):
                raise ScriptCheckError(
                    "حقل dilemma.%s يجب أن يكون نصًا" % field)
    fraction = script.get("twist_fraction")
    if fraction is not None:
        if isinstance(fraction, bool) \
                or type(fraction) not in (int, float) \
                or fraction < 0 or fraction > 1:
            raise ScriptCheckError(
                "حقل twist_fraction يجب أن يكون رقمًا بين 0 و1")
    twist_at = script.get("twist_at_seconds")
    if twist_at is not None:
        if isinstance(twist_at, bool) \
                or type(twist_at) not in (int, float) \
                or twist_at < 0:
            raise ScriptCheckError(
                "حقل twist_at_seconds يجب أن يكون رقمًا موجبًا")
    rules = script.get("rules")
    if rules is not None:
        if not isinstance(rules, list):
            raise ScriptCheckError("حقل rules يجب أن يكون قائمة")
        for rule in rules:
            if not isinstance(rule, dict):
                raise ScriptCheckError(
                    "كل قاعدة يجب أن تكون قاموسًا {rule, "
                    "payoff_scene}")
            for field in ("rule", "payoff_scene"):
                value = rule.get(field)
                if value is not None and not _is_str(value):
                    raise ScriptCheckError(
                        "حقل rules.%s يجب أن يكون نصًا" % field)
    fact = script.get("numbered_fact")
    if fact is not None and not _is_str(fact):
        raise ScriptCheckError("حقل numbered_fact يجب أن يكون نصًا")
    for field in ("unpaid_price", "false_relief", "last_line"):
        value = script.get(field)
        if value is not None and not _is_str(value):
            raise ScriptCheckError(
                "حقل %s يجب أن يكون نصًا" % field)
    choice = script.get("choice")
    if choice is not None:
        if not isinstance(choice, dict):
            raise ScriptCheckError("حقل choice يجب أن يكون قاموسًا")
        options = choice.get("options")
        if options is not None:
            if not isinstance(options, list) or any(
                    not _is_str(o) for o in options):
                raise ScriptCheckError(
                    "حقل choice.options يجب أن يكون قائمة نصوص")
    kid = script.get("kid_test")
    if kid is not None:
        if not isinstance(kid, dict):
            raise ScriptCheckError("حقل kid_test يجب أن يكون قاموسًا")
        if kid.get("ok") is not None \
                and not isinstance(kid.get("ok"), bool):
            raise ScriptCheckError("حقل kid_test.ok يجب أن يكون "
                                   "صح/خطأ")
        if kid.get("note") is not None \
                and not _is_str(kid.get("note")):
            raise ScriptCheckError("حقل kid_test.note يجب أن يكون نصًا")


def _check(name, ok, detail):
    return {"name": name, "ok": ok, "detail": detail}


def _issue(category, message, fix):
    fid, severity = _ISSUE_META[category]
    return {"id": fid, "severity": severity, "message": message,
            "fix": fix}


def check_story_checklist(script):
    """قائمة فحص القصة من 10 بنود (story-video §6.3 مترجمة).

    يرجع {"items": [10 × {"name","ok","detail"}], "passed",
    "failed", "unmeasured"} — ok True/False/None (None = غير
    مقاس: البند يحتاج حقلًا معلنًا غائبًا). البنود:
    1 افتتاح بارد لحظة بساعة لا تمهيد — `cold_open`
      {moment, clock} أو ساعة في الهوك نفسه.
    2 معضلة حقيقية (المساعدة تكلّف ماءً أو ثقةً أو أمانًا) —
      `dilemma` {cost, text}.
    3 انقلاب بين 30–70% — `twist_fraction` (0–1) أو
      `twist_at_seconds` مع مدة السكريبت.
    4 القواعد وحقيقة برقم تُدفع كلها على الشاشة — `rules`
      [{rule, payoff_scene}] + `numbered_fact` برقم.
    5 ثمن يبقى مفقودًا — `unpaid_price`.
    6 ارتياح كاذب قبل النهاية — `false_relief`.
    7 السطر الأخير صورة أو حوار — `last_line`.
    8 الخيار يقسّم المشاهدين 50/50 — `choice` {options: [أ، ب]}
      (التقسيم نفسه ادعاء الكاتب يُقاس بعد النشر من التعليقات).
    9 بلا حشو — كل جملة في النص تحمل إشارة (سؤال/صراع/تشويق/
      انقلاب/عبرة/رقم)؛ إرشادي: يُبلَّغ ولا يُفشل أبدًا.
    10 اختبار «طفل 12 سنة» — `kid_test` {ok, note} يعلنه الكاتب.
    """
    hook = _clean(script.get("hook"))
    text = _clean(script.get("text"))
    items = []

    # 1) الافتتاح البارد.
    cold = script.get("cold_open")
    if isinstance(cold, dict) and _clean(cold.get("moment")) \
            and _clean(cold.get("clock")) \
            and _has_clock(cold.get("clock")):
        items.append(_story_item(
            "الافتتاح البارد", True,
            "لحظة «%s» بساعة «%s» — بلا تمهيد"
            % (cold["moment"][:40], cold["clock"][:30])))
    elif _has_clock(hook):
        items.append(_story_item(
            "الافتتاح البارد", True,
            "الهوك نفسه يحمل ساعة محددة — افتتاح بارد"))
    else:
        items.append(_story_item(
            "الافتتاح البارد", None,
            "غير مقاس — أعلن `cold_open` {moment, clock} أو ضع "
            "ساعة محددة في الهوك (مثال: «الساعة 2:14 بعد منتصف "
            "الليل…»)"))

    # 2) المعضلة الحقيقية.
    dilemma = script.get("dilemma")
    if isinstance(dilemma, dict):
        cost = _clean(dilemma.get("cost"))
        if cost:
            known = [w for w in _COST_WORDS if w in cost]
            detail = "المساعدة تكلّف «%s»" % cost
            if known:
                detail += " (ثمن من الثمن الثلاثة: ماء/ثقة/أمان)"
            items.append(_story_item("المعضلة الحقيقية", True,
                                     detail))
        else:
            items.append(_story_item(
                "المعضلة الحقيقية", False,
                "معضلة معلنة بلا ثمن — حدّد ما تكلّفه المساعدة "
                "(ماء أو ثقة أو أمان) في `dilemma.cost`"))
    else:
        items.append(_story_item(
            "المعضلة الحقيقية", None,
            "غير مقاسة — أعلن `dilemma` {cost, text}: ما الذي "
            "تكلّفه المساعدة؟"))

    # 3) الانقلاب بين 30–70%.
    fraction = script.get("twist_fraction")
    if fraction is None and script.get("twist_at_seconds") is not None:
        duration, _src = estimate_duration(script)
        at = script.get("twist_at_seconds")
        if (type(at) in (int, float) and not isinstance(at, bool)
                and duration):
            fraction = at / duration
    if type(fraction) in (int, float) \
            and not isinstance(fraction, bool):
        if _TWIST_MIN_FRACTION <= fraction <= _TWIST_MAX_FRACTION:
            items.append(_story_item(
                "الانقلاب", True,
                "الانقلاب عند %.0f%% من السكريبت — ضمن 30–70%%"
                % (fraction * 100)))
        else:
            items.append(_story_item(
                "الانقلاب", False,
                "الانقلاب عند %.0f%% — خارج 30–70%%؛ انقله إلى "
                "منتصف السكريبت" % (fraction * 100)))
    else:
        items.append(_story_item(
            "الانقلاب", None,
            "غير مقاس — أعلن `twist_fraction` (0–1) أو "
            "`twist_at_seconds` مع مدة مقاسة"))

    # 4) القواعد وحقيقة برقم تُدفع كلها على الشاشة.
    rules = script.get("rules")
    if isinstance(rules, list):
        if not rules:
            items.append(_story_item(
                "القواعد تُدفع", False,
                "قائمة قواعد فارغة — أعلن 3–4 قواعد قصيرة كأوامر"))
        else:
            missing = [r for r in rules
                       if not (isinstance(r, dict)
                               and _clean(r.get("rule"))
                               and _clean(r.get("payoff_scene")))]
            fact = _clean(script.get("numbered_fact"))
            has_number = bool(fact) and any(
                ch in _AR_DIGITS for ch in fact)
            if missing:
                items.append(_story_item(
                    "القواعد تُدفع", False,
                    "%d من %d قواعد بلا مشهد دفع موثّق "
                    "(payoff_scene) — كل قاعدة لها مشهد يدفعها"
                    % (len(missing), len(rules))))
            elif not has_number:
                items.append(_story_item(
                    "القواعد تُدفع", False,
                    "كل القواعد لها مشهد دفع، لكن حقيقة برقم "
                    "غائبة — أعلن `numbered_fact` (مثال: «150 "
                    "لترًا»)"))
            else:
                items.append(_story_item(
                    "القواعد تُدفع", True,
                    "%d قواعد كلها بمشهد دفع + حقيقة برقم «%s»"
                    % (len(rules), fact[:40])))
    else:
        items.append(_story_item(
            "القواعد تُدفع", None,
            "غير مقاسة — أعلن `rules` [{rule, payoff_scene}] "
            "(3–4 قواعد قصيرة كأوامر) + `numbered_fact` برقم"))

    # 5) ثمن يبقى مفقودًا.
    price = script.get("unpaid_price")
    if _is_str(price) and price.strip():
        items.append(_story_item(
            "الثمن الباقي", True,
            "ثمن يبقى مفقودًا: «%s»" % price.strip()[:60]))
    elif price is not None:
        items.append(_story_item(
            "الثمن الباقي", False,
            "`unpaid_price` فارغ — سمِّ ثمنًا يبقى مفقودًا حتى "
            "بعد النهاية"))
    else:
        items.append(_story_item(
            "الثمن الباقي", None,
            "غير مقاس — أعلن `unpaid_price`: ما الذي يبقى "
            "مفقودًا؟"))

    # 6) ارتياح كاذب قبل النهاية.
    relief = script.get("false_relief")
    if _is_str(relief) and relief.strip():
        items.append(_story_item(
            "الارتياح الكاذب", True,
            "ارتياح كاذب قبل النهاية: «%s»" % relief.strip()[:60]))
    elif relief is not None:
        items.append(_story_item(
            "الارتياح الكاذب", False,
            "`false_relief` فارغ — اكتب لحظة ارتياح كاذب قبل "
            "النهاية"))
    else:
        items.append(_story_item(
            "الارتياح الكاذب", None,
            "غير مقاس — أعلن `false_relief`: لحظة يظن فيها "
            "المشاهد أن الخطر انتهى"))

    # 7) السطر الأخير صورة أو حوار.
    last = script.get("last_line")
    if _is_str(last) and last.strip():
        line = last.strip()
        is_dialogue = any(m in line for m in _DIALOGUE_MARKERS) \
            or line.endswith(("؟", "?", "!"))
        is_image = any(m in line for m in _IMAGE_MARKERS)
        if is_dialogue:
            items.append(_story_item(
                "السطر الأخير", True,
                "السطر الأخير حوار: «%s»" % line[:60]))
        elif is_image:
            items.append(_story_item(
                "السطر الأخير", True,
                "السطر الأخير صورة: «%s»" % line[:60]))
        else:
            items.append(_story_item(
                "السطر الأخير", False,
                "السطر الأخير «%s» ليس صورة ولا حوارًا — اختم "
                "بصورة أو حوار" % line[:60]))
    elif last is not None:
        items.append(_story_item(
            "السطر الأخير", False, "`last_line` فارغ"))
    else:
        items.append(_story_item(
            "السطر الأخير", None,
            "غير مقاس — أعلن `last_line`: آخر سطر في السكريبت"))

    # 8) الخيار يقسّم المشاهدين 50/50.
    choice = script.get("choice")
    if isinstance(choice, dict):
        options = choice.get("options")
        if isinstance(options, list) and len(options) == 2 \
                and all(_is_str(o) and o.strip() for o in options):
            items.append(_story_item(
                "الخيار 50/50", True,
                "خيار بخيارين متقابلين: «%s» مقابل «%s» — "
                "التقسيم الفعلي يُقاس بعد النشر من التعليقات"
                % (options[0][:30], options[1][:30])))
        else:
            items.append(_story_item(
                "الخيار 50/50", False,
                "الخيار يحتاج خيارين اثنين بالضبط في "
                "`choice.options`"))
    else:
        items.append(_story_item(
            "الخيار 50/50", None,
            "غير مقاس — أعلن `choice` {options: [أ، ب]}: خياران "
            "متقابلان كلاهما مكلف"))

    # 9) بلا حشو — إرشادي فقط (لا يُفشل أبدًا).
    sentences = caption_check.split_sentences(text)
    weak = []
    for sentence in sentences:
        has_signal = any(w in sentence for w in _FILLER_SIGNAL_WORDS) \
            or any(ch in _AR_DIGITS for ch in sentence)
        if not has_signal:
            weak.append(sentence)
    if not sentences:
        items.append(_story_item("بلا حشو", None,
                                 "غير مقاس — النص بلا جمل"))
    elif not weak:
        items.append(_story_item(
            "بلا حشو", True,
            "كل جملة (%d) ترفع الرهان أو تكشف أو تقرر"
            % len(sentences)))
    else:
        items.append(_story_item(
            "بلا حشو", None,
            "إرشادي — %d جملة بلا إشارة (سؤال/صراع/تشويق/"
            "انقلاب/عبرة/رقم): %s"
            % (len(weak), "؛ ".join("«%s»" % w[:40]
                                    for w in weak[:3]))))

    # 10) اختبار «طفل 12 سنة».
    kid = script.get("kid_test")
    if isinstance(kid, dict):
        if kid.get("ok") is True:
            items.append(_story_item(
                "اختبار طفل 12 سنة", True,
                "كل خيار مفهوم بلا شرح%s"
                % (" — %s" % kid.get("note")
                   if _clean(kid.get("note")) else "")))
        else:
            items.append(_story_item(
                "اختبار طفل 12 سنة", False,
                "خيار غير مفهوم لطفل 12 سنة%s — بسّطه أو اشرحه "
                "داخل القصة لا خارجها"
                % (" — %s" % kid.get("note")
                   if _clean(kid.get("note")) else "")))
    else:
        items.append(_story_item(
            "اختبار طفل 12 سنة", None,
            "غير مقاس — أعلن `kid_test` {ok, note}: هل كل خيار "
            "مفهوم لطفل 12 سنة بلا شرح؟"))

    return {"items": items,
            "passed": sum(1 for i in items if i["ok"] is True),
            "failed": sum(1 for i in items if i["ok"] is False),
            "unmeasured": sum(1 for i in items if i["ok"] is None)}


_STORY_ISSUE_KEYS = (
    "story_cold_open", "story_dilemma", "story_twist",
    "story_rules", "story_price", "story_relief",
    "story_last_line", "story_choice", None, "story_kid")
_STORY_FIXES = (
    "أعلن `cold_open` {moment, clock} بساعة محددة، أو ضع ساعة "
    "في الهوك.",
    "حدّد في `dilemma.cost` ما تكلّفه المساعدة (ماء أو ثقة أو "
    "أمان).",
    "انقل الانقلاب إلى 30–70% من السكريبت (`twist_fraction`).",
    "أعطِ كل قاعدة مشهد دفع في `payoff_scene`، وأضف "
    "`numbered_fact` برقم.",
    "سمِّ في `unpaid_price` ثمنًا يبقى مفقودًا حتى بعد النهاية.",
    "اكتب في `false_relief` لحظة ارتياح كاذب قبل النهاية.",
    "اختم بصورة أو حوار في `last_line`.",
    "قدّم في `choice.options` خيارين متقابلين كلاهما مكلف.",
    None,
    "بسّط الخيار غير المفهوم داخل القصة (`kid_test`).")


def check_question_cadence(script, duration_seconds=None,
                           timed_phrases=None):
    """سؤال جديد كل 10 ثوانٍ (story-video §6.6).

    يعدّ الأسئلة المفتوحة في السكريبت ويحذّر عند مقاطع طويلة
    بلا سؤال. المصدر الزمني: عبارات موقوتة أولًا (زمن كل سؤال
    = بدايته)، وإلا جمل النص موزعة بالتساوي على المدة إن
    عُرفت. بلا مدة ولا عبارات موقوتة: غير مقاس (ok=None).
    يرجع {"ok","question_count","expected_min","questions":
    [{time, text}], "gaps": [{start,end,seconds}], "detail"}.
    «الإجابة بانقلاب أو سؤال أكبر» تُذكر في التفصيل: عدد
    الأسئلة التي يليها انقلاب أو سؤال أكبر خلال جملتين.
    """
    phrases = timed_phrases if timed_phrases is not None \
        else script.get("timed_phrases")
    duration = duration_seconds
    if duration is None:
        try:
            duration, _src = estimate_duration(script)
        except ScriptCheckError:
            duration = None
    events = []  # (time, text)
    phrase_texts = []
    if isinstance(phrases, list) and phrases:
        for phrase in phrases:
            if isinstance(phrase, dict):
                text = _clean(phrase.get("text"))
                try:
                    start = float(phrase.get("start",
                                              phrase.get("start_seconds",
                                                         0)))
                except (TypeError, ValueError):
                    continue
            elif isinstance(phrase, (list, tuple)) \
                    and len(phrase) == 2:
                try:
                    start = float(phrase[0])
                except (TypeError, ValueError):
                    continue
                text = ""
            else:
                continue
            if text:
                phrase_texts.append(text)
                if _is_question(text):
                    events.append((start, text))
    if not phrase_texts:
        # عبارات موقوتة بلا نص (توقيت فقط) أو بلا عبارات:
        # وزّع جمل النص بالتساوي على المدة إن عُرفت.
        if duration is None:
            return {"ok": None, "question_count": 0,
                    "expected_min": None, "questions": [],
                    "gaps": [],
                    "detail": "غير مقاس — بلا مدة ولا عبارات "
                              "موقوتة لتوزيع الأسئلة"}
        sentences = caption_check.split_sentences(
            _clean(script.get("text")))
        for i, sentence in enumerate(sentences):
            if _is_question(sentence):
                events.append(((i + 0.5) / len(sentences) * duration
                               if sentences else 0.0, sentence))
    events.sort(key=lambda e: e[0])
    if duration is None:
        duration = (events[-1][0] + 10.0) if events else 0.0
    expected = max(1, int(duration // QUESTION_EVERY_SECONDS))
    bounds = [0.0] + [t for t, _ in events] + [duration]
    gaps = []
    for start, end in zip(bounds, bounds[1:]):
        if end - start > QUESTION_GAP_WARN_SECONDS:
            gaps.append({"start": round(start, 1),
                         "end": round(end, 1),
                         "seconds": round(end - start, 1)})
    # الإجابة بانقلاب أو سؤال أكبر: سؤال يليه (خلال جملتين)
    # كلمة انقلاب أو سؤال آخر.
    sentences = caption_check.split_sentences(
        _clean(script.get("text")))
    answered = 0
    for i, sentence in enumerate(sentences):
        if not _is_question(sentence):
            continue
        following = " ".join(sentences[i + 1:i + 3])
        if any(w in following for w in dna_lib.TWIST_WORDS) \
                or _is_question(following):
            answered += 1
    count = len(events)
    if gaps:
        detail = "فجوة بلا سؤال: %s — سؤال جديد كل 10 ثوانٍ" % (
            "، ".join("%.1f–%.1fث (%.1fث)" % (g["start"], g["end"],
                                             g["seconds"])
                      for g in gaps))
        ok = False
    elif count < expected:
        detail = ("%d أسئلة فقط لمدة %.0fث (المتوقع ~%d) — سؤال "
                  "جديد كل 10 ثوانٍ؛ و%d منها يُجاب بانقلاب أو "
                  "سؤال أكبر" % (count, duration, expected, answered))
        ok = False
    else:
        detail = ("%d أسئلة على %.0fث (سؤال كل ~%.0fث)؛ و%d منها "
                  "يُجاب بانقلاب أو سؤال أكبر"
                  % (count, duration,
                     duration / count if count else 0, answered))
        ok = True
    return {"ok": ok, "question_count": count,
            "expected_min": expected,
            "questions": [{"time": round(t, 1), "text": x[:60]}
                          for t, x in events],
            "gaps": gaps, "detail": detail}


def _gate_timed_segments(script, timed_phrases):
    """مقاطع موقوتة بنص لبوابة السكربت، أو None إن غاب النص.

    عبارات بلا نص (توقيت فقط) لا تُرسم على الجمل تخمينًا —
    عندها تسقط البوابة لقاعدة النص/المعدل المعلنة. صيغ
    الأزمنة نفس صيغ `_phrases_duration`."""
    phrases = timed_phrases if timed_phrases is not None \
        else script.get("timed_phrases")
    if not isinstance(phrases, list):
        return None
    segments = []
    for phrase in phrases:
        if not isinstance(phrase, dict):
            continue
        text = phrase.get("text")
        if not _is_str(text) or not text.strip():
            continue
        start = end = None
        for s_key, e_key, scale in (
                ("start", "end", 1.0),
                ("start_seconds", "end_seconds", 1.0),
                ("start_ms", "end_ms", 0.001)):
            if s_key in phrase and e_key in phrase:
                try:
                    start = _parse_time(phrase[s_key]) * scale
                    end = _parse_time(phrase[e_key]) * scale
                except ScriptCheckError:
                    start = end = None
                break
        if start is None or end is None:
            continue
        segments.append({"text": text.strip(),
                         "start": start, "end": end})
    return segments or None


def _gate_wpm(script, narration_wpm):
    """معدل سرد صالح لبوابة السكربت أو None — بلا أخطاء جديدة:
    المعدل الفاسد تعالجه `estimate_duration` في مساره القائم."""
    wpm = narration_wpm if narration_wpm is not None \
        else script.get("narration_wpm")
    if isinstance(wpm, bool) \
            or type(wpm) not in (int, float) or wpm <= 0:
        return None
    return float(wpm)


def check_script(script, timed_phrases=None, narration_audio=None,
                 narration_wpm=None, narration_duration_seconds=None):
    """افحص سكريبتًا كاملًا قبل الإنتاج.

    يرجع قاموس التقرير: {ok, title, hook_score, scene_count,
    scene_source, estimated_duration_seconds, duration_source,
    checks, issues}. يرفع ScriptCheckError على مدخل فاسد.
    """
    validate_script(script)
    title = _clean(script.get("title"))
    hook = _clean(script.get("hook"))
    text = _clean(script.get("text"))
    moral = _clean(script.get("moral"))
    question = _clean(script.get("closing_question"))
    checks = []
    issues = []

    # 1) الهوك: درجة dna + قواعد ideas.
    try:
        hook_score = dna_lib.score_hook(hook, story_text=text)
    except dna_lib.DnaError as e:
        raise ScriptCheckError(str(e))
    hook_ok = True
    hook_detail = "الهوك %d/%d (%s)" % (
        hook_score["total"], hook_score["max"], hook_score["verdict"])
    if hook and hook[0] in "0123456789٠١٢٣٤٥٦٧٨٩":
        hook_ok = False
        issues.append(_issue(
            "hook_digit",
            "الهوك يبدأ برقم «%s» — الأرقام كلمات لا أرقام في "
            "بداية السطر" % hook[:30],
            "أعد كتابة الرقم كلمة (مثال: «ثلاثة أخطاء…» بدل "
            "«3 أخطاء…») — انظر lib/dna.py::normalize_hook."))
    elif not ideas_lib.valid_hook(hook):
        hook_ok = False
        issues.append(_issue(
            "hook_rules",
            "الهوك يخالف قواعد الأسلوب (أطول من 140 حرفًا أو فيه "
            "وسوم ASS)",
            "اجعله جملة واحدة صادمة ≤140 حرفًا بلا { } أو \\."))
    if hook_score["total"] < HOOK_MIN_SCORE:
        hook_ok = False
        issues.append(_issue(
            "hook_weak",
            "الهوك ضعيف: %d/%d — أقل من 6 (يُستبعد حسب جدول "
            "maquina)" % (hook_score["total"], hook_score["max"]),
            "أعد صياغة الهوك بسؤال + حقيقة محددة + كلمة صراع "
            "في جملة واحدة."))
    checks.append(_check("الهوك", hook_ok, hook_detail))

    # 2) العبرة حاضرة وصريحة.
    if moral:
        in_text = moral in text
        detail = "العبرة حاضرة: «%s»" % moral
        detail += " — وتظهر في النص" if in_text else \
            " — ولا تظهر حرفيًا في النص؛ تأكد أنها تُقال في " \
            "المشهد الأخير"
        checks.append(_check("العبرة", True, detail))
    else:
        checks.append(_check(
            "العبرة", False, "العبرة غائبة — لا عبرة صريحة في السكريبت"))
        issues.append(_issue(
            "moral",
            "العبرة غائبة — السكريبت بلا عبرة صريحة",
            "أضف عبرة واضحة في جملة (مثال: «الظلم مهما طال ليله، "
            "الحق بيظهر») وقلها في المشهد الأخير."))

    # 3) سؤال ختامي محيّر حاضر.
    if question and _is_question(question):
        checks.append(_check(
            "سؤال الختام", True,
            "سؤال الختام حاضر: «%s»" % question))
    elif question:
        checks.append(_check(
            "سؤال الختام", False,
            "سؤال الختام ليس سؤالًا: «%s» — بلا علامة استفهام "
            "ولا أداة استفهام" % question))
        issues.append(_issue(
            "question",
            "سؤال الختام ليس سؤالًا محيّرًا",
            "اختم بسؤال محيّر بعلامة استفهام (مثال: «لو كنت مكانه، "
            "كنت هتعمل إيه؟»)."))
    else:
        checks.append(_check(
            "سؤال الختام", False,
            "سؤال الختام غائب — لا سؤال يغلق السكريبت"))
        issues.append(_issue(
            "question",
            "سؤال الختام غائب",
            "أضف سؤالًا محيّرًا في الختام (مثال: «لو كنت مكانه، "
            "كنت هتعمل إيه؟»)."))

    # 4) عدد المشاهد/النبضات 5–7.
    scene_count, scene_source = _count_scenes(script)
    if MIN_SCENES <= scene_count <= MAX_SCENES:
        checks.append(_check(
            "عدد المشاهد", True,
            "%d مشاهد (%s) — ضمن 5–7" % (scene_count, scene_source)))
    else:
        checks.append(_check(
            "عدد المشاهد", False,
            "%d مشاهد (%s) — خارج 5–7 لشورت 50–60ث"
            % (scene_count, scene_source)))
        issues.append(_issue(
            "scenes",
            "عدد المشاهد %d خارج 5–7 (%s)"
            % (scene_count, scene_source),
            "قسّم السكريبت إلى 5–7 مشاهد/نبضات (مشهد ≈ 8 ثوانٍ) "
            "أو ادمج الزائد."))

    # 5) لغة بوابة متابعة (عبر كل نص السكريبت).
    full_text = "\n".join(
        part for part in (hook, text, moral, question) if part)
    scenes = script.get("scenes")
    if isinstance(scenes, list):
        full_text += "\n" + "\n".join(
            _scene_text(s) for s in scenes if _scene_text(s))
    gate_sentences = []
    for sentence in caption_check.split_sentences(full_text):
        found = caption_check.sentence_issue(sentence)
        if found:
            gate_sentences.append((sentence, found[1]))
    if gate_sentences:
        detail = "؛ ".join("«%s» (%s)" % (s, r)
                           for s, r in gate_sentences)
        checks.append(_check("بوابة المتابعة", False, detail))
        issues.append(_issue(
            "follow_gate",
            "لغة بوابة متابعة في %d جملة: %s"
            % (len(gate_sentences), detail),
            "احذف الشرط؛ والدعوة اللطيفة الوحيدة المسموحة هي "
            "بوقت معلن («الجزء الثاني بكرة 8:30 مساءً — اعمل متابعة "
            "عشان يوصلك أول ما ينزل») — انظر "
            "lib/caption_check.py::approved_invite."))
    else:
        checks.append(_check(
            "بوابة المتابعة", True, "بلا لغة بوابة متابعة"))

    # 6) لا ذكر موسيقى (الصيغة بلا موسيقى).
    lowered = full_text.lower()
    music_hits = sorted({m for m in _MUSIC_MARKERS if m in lowered})
    if music_hits:
        checks.append(_check(
            "الموسيقى", False,
            "ذُكرت موسيقى في السكريبت: %s"
            % "، ".join(music_hits)))
        issues.append(_issue(
            "music",
            "ذكر موسيقى في السكريبت (%s) — الصيغة بلا موسيقى"
            % "، ".join(music_hits),
            "احذف أي ذكر للموسيقى من السكريبت؛ فالإنتاج بلا "
            "موسيقى إطلاقًا."))
    else:
        checks.append(_check("الموسيقى", True, "بلا ذكر موسيقى"))

    # 7) نهايات الأجزاء (عند parts > 1).
    parts_n = _part_count(script)
    if parts_n <= 1:
        checks.append(_check(
            "نهايات الأجزاء", True, "جزء واحد — لا نهايات وسيطة"))
    else:
        endings = _part_endings(script)
        if endings is None or len(endings) < parts_n:
            checks.append(_check(
                "نهايات الأجزاء", False,
                "نهايات الأجزاء غير مقاسة — زوّد `part_endings` "
                "(نهاية كل جزء) أو `parts` كقائمة أجزاء"))
            issues.append(_issue(
                "parts_unmeasured",
                "نهايات الأجزاء غير مقاسة (%d أجزاء بلا نهايات "
                "معلنة)" % parts_n,
                "مرّر `part_endings` — نهاية نصية لكل جزء — أو "
                "`parts` كقائمة أجزاء بنص كل جزء."))
        else:
            bad = []
            for i, ending in enumerate(endings[:parts_n - 1], 1):
                kind = _ending_kind(ending)
                if kind != "hook":
                    bad.append((i, kind, ending))
            if bad:
                detail = "؛ ".join(
                    "الجزء %d ينتهي بـ%s: «%s»" % (
                        i, "حلّ" if kind == "resolution" else "نهاية "
                        "عادية بلا هوك/سؤال", ending[:60])
                    for i, kind, ending in bad)
                checks.append(_check("نهايات الأجزاء", False, detail))
                issues.append(_issue(
                    "parts_ending",
                    "أجزاء وسيطة تنتهي بحلّ لا بهوك/سؤال: %s" % detail,
                    "اختم كل جزء وسيط بهوك أو سؤال محيّر (مثال: "
                    "«تفتكروا إيه اللي حصل بعدها؟») واترك الحلّ "
                    "للجزء الأخير."))
            else:
                checks.append(_check(
                    "نهايات الأجزاء", True,
                    "كل جزء وسيط ينتهي بهوك/سؤال (%d أجزاء)"
                    % parts_n))

    # 8) المدة المقدّرة (عند توفر مصدر قياس فقط).
    duration, duration_source = estimate_duration(
        script, timed_phrases=timed_phrases,
        narration_audio=narration_audio, narration_wpm=narration_wpm,
        narration_duration_seconds=narration_duration_seconds)
    if duration is None:
        checks.append(_check(
            "المدة المقدّرة", None,
            "غير مقاسة — بلا صوت سرد أو عبارات موقوتة أو معدل "
            "سرد معطى"))
    elif MIN_DURATION_SECONDS <= duration <= MAX_DURATION_SECONDS:
        checks.append(_check(
            "المدة المقدّرة", True,
            "%.1f ثانية (%s) — ضمن 50–60 ثانية"
            % (duration, duration_source)))
    else:
        checks.append(_check(
            "المدة المقدّرة", False,
            "%.1f ثانية (%s) — خارج 50–60 ثانية"
            % (duration, duration_source)))
        issues.append(_issue(
            "duration",
            "المدة المقدّرة %.1f ثانية خارج 50–60 ثانية (%s)"
            % (duration, duration_source),
            "قصّر السكريبت أو طوّله ليقع بين 50 و60 ثانية."))

    # 9) قائمة فحص القصة من 10 بنود (story-video §6.3) —
    # البند غير المقاس لا يُفشل؛ والمعلن الفاشل يُفشل.
    story = check_story_checklist(script)
    for i, item in enumerate(story["items"]):
        checks.append(_check("قصة: " + item["name"], item["ok"],
                             item["detail"]))
        if item["ok"] is False:
            key = _STORY_ISSUE_KEYS[i]
            fix = _STORY_FIXES[i]
            if key is not None:
                issues.append(_issue(
                    key, "قائمة القصة — %s: %s"
                         % (item["name"], item["detail"]), fix))

    # 10) إيقاع الأسئلة: سؤال جديد كل 10 ثوانٍ (story-video §6.6).
    cadence = check_question_cadence(
        script, duration_seconds=duration,
        timed_phrases=timed_phrases)
    checks.append(_check("إيقاع الأسئلة", cadence["ok"],
                         cadence["detail"]))
    if cadence["ok"] is False:
        issues.append(_issue(
            "question_cadence",
            "إيقاع الأسئلة: %s" % cadence["detail"],
            "أضف سؤالًا مفتوحًا جديدًا كل ~10 ثوانٍ، وأجب عنه "
            "بانقلاب أو سؤال أكبر."))

    # 11) بوابة السكربت قبل الإنتاج (2026-12-17) — فحص صلب:
    # هوك ≤7 كلمات، ثانية ضربة ملموسة، لا خلفية قبل 10ث.
    gate = hook_gate.evaluate_opening(
        hook, caption_check.split_sentences(text),
        timed_segments=_gate_timed_segments(script, timed_phrases),
        narration_wpm=_gate_wpm(script, narration_wpm))
    checks.append(_check(
        "بوابة السكربت قبل الإنتاج", gate["passed"],
        hook_gate.format_opening_report(gate)))
    for failure in gate["failures"]:
        issues.append(_issue(
            _GATE_ISSUE_KEYS[failure["kind"]],
            "بوابة السكربت قبل الإنتاج: %s" % failure["message"],
            _GATE_FIXES[failure["kind"]]))

    # 12) بوابة الناقد الشرس (بند 48) + قابلية العرض (بند 49):
    # المعلن الفاشل يُفشل، والغائب غير مقاس مسجل.
    critic = fierce_critic_gate(script)
    checks.append(_check(
        "بوابة الناقد الشرس", critic["ok"],
        "؛ ".join("%s: %s" % (i["name"], i["detail"])
                  for i in critic["items"])))
    if critic["ok"] is False:
        issues.append(_issue(
            "fierce_critic",
            "بوابة الناقد الشرس: «لا» واحدة على الأقل قبل التجميد",
            "أعد كتابة الافتتاح/العنوان/الكابشن أو استبدل القصة؛ "
            "لا تسجيل بصوت عمر قبل اجتياز الأسئلة التسعة."))
    show = showability_gate(script.get("scenes") or [])
    if any(isinstance(sc, dict)
           for sc in script.get("scenes") or []):
        checks.append(_check(
            "قابلية العرض والحقوق", show["ok"],
            "نبضات مرفوضة: %s" % (", ".join(show["rejected"])
                                    or "لا")))
        if not show["ok"]:
            issues.append(_issue(
                "showability",
                "نبضة بلا مشهد مشروع قابل للعرض: %s"
                % ", ".join(show["rejected"]),
                "أعد صياغتها مشهدًا مولّدًا نظيفًا أو ارفض القصة "
                "قبل تجميد السكربت."))
    # 13) أنماط TOI/garak (23 ديسمبر 2026، بندا قائمة 57–58):
    # فرضية مستحيلة واحدة، تصعيد مرقّم بعدّاد بند 56، تسرب
    # قبل ذروة بموعد، طويل أسبوعي ومصغّرة، وفحص تفعيل ربح/
    # محتوى غير أصيل قبل تقليد رائج. المعلن الفاشل يُفشل،
    # والغائب غير مقاس مسجل في النتيجة لا نجاح صامت.
    premise = single_premise_gate(script)
    escalation = numbered_escalation_gate(script)
    leak = leak_climax_gate(script)
    long_form = long_form_gate(script)
    thumb = thumbnail_gate(script.get("thumbnail"))
    trend = trend_adoption_gate(script)
    for label, sub_gate, key, fix in (
            ("فرضية مستحيلة واحدة", premise, "single_premise",
             "فرضية واحدة مفهومة بلا شرحين، وسؤال مفتوح في "
             "العنوان/الهوك لا يكشف النهاية."),
            ("تصعيد رقمي مرقّم", escalation,
             "numbered_escalation",
             "مراحل بعدّاد ظاهر أسفل الصورة (بند 56) يصعد، "
             "وكل مرحلة حدث جديد لا تكرار."),
            ("تسرب قبل الذروة", leak, "leak_climax",
             "لحظة تسرب للحياة العادية قبل ذروة رهان بموعد "
             "نهائي مسمّى."),
            ("طويل أسبوعي بفرضية ممتدة", long_form, "long_form",
             "فرضية واحدة ممتدة بمراحل مرقمة ومصغّرة برقم "
             "واحد ووجه واحد، بصوت عمر الأصلي."),
            ("مصغّرة برقم واحد ووجه واحد", thumb, "thumbnail",
             "رقم صادم واحد بلا شرح ووجه واحد (تقوية بند 36)."),
            ("فحص تفعيل الربح قبل تقليد رائج", trend,
             "trend_adoption",
             "لا تقليد قبل إثبات تفعيل ربح القناة ونجاة النمط "
             "من سياسة المحتوى غير الأصيل؛ المشاهدات ليست دخلًا.")):
        if sub_gate["declared"]:
            checks.append(_check(
                label, sub_gate["ok"],
                "؛ ".join("%s: %s" % (i["name"], i["detail"])
                          for i in sub_gate["items"])))
            if sub_gate["ok"] is False:
                issues.append(_issue(key, label + ": «لا» معلنة",
                                     fix))
    ok = all(c["ok"] is not False for c in checks)
    return {
        "ok": ok,
        "title": title,
        "hook_score": hook_score,
        "scene_count": scene_count,
        "scene_source": scene_source,
        "estimated_duration_seconds": duration,
        "duration_source": duration_source,
        "story_checklist": story,
        "question_cadence": cadence,
        "script_gate": gate,
        "fierce_critic": critic,
        "showability": show,
        "single_premise": premise,
        "numbered_escalation": escalation,
        "leak_climax": leak,
        "long_form": long_form,
        "thumbnail": thumb,
        "trend_adoption": trend,
        "checks": checks,
        "issues": issues,
    }



# --- بوابة الناقد الشرس + أنماط عنقود الخمسة (23 ديسمبر 2026) ---
# أنماط من الصفر من نقد الخط اليومي ومنشور «50 نيتش»: فحص نصي
# حتمي قبل تجميد السكربت وتسجيل عمر، لأن النص بعد التسجيل لا
# يتغير. الحقول المعلنة تُحسم فشلًا مغلقًا؛ الغائبة «غير مقاسة»
# مسجلة لا نجاح صامت، وقائمة الفحص بند 48 تفرض إعلانها.
_ENDING_VERBS = ("أعطاها", "أعطاه", "سامحه", "سامحها", "نجا", "نجت",
                 "انتصر", "مات", "رجع له", "رجعت له", "كافأه",
                 "عفا عنه", "تزوجها", "اغتنى")
_PERSONAL_MARKERS = ("لو كنت", "لو اتعرضت", "لو حصل", "تعمل إيه",
                     "هتعمل", "مكانك", "في حياتك", "حصلك")


# فاعل مجرّد في صدر الهوك (بند 38، 26 ديسمبر 2026): قيمة
# مجردة تفعل بدل شخص/شيء مسمّى — قائمة معلنة محافظة،
# الصدر فقط، فلا تُرفض قيمة ترد لاحقًا في العبارة.
_ABSTRACT_HOOK_ACTORS = (
    "كلمة حق", "الحكمة", "حكمة", "الحق", "العدل", "الظلم",
    "الصدق", "الأمانة", "الوفاء", "الخير", "الشر", "الغرور",
    "الكذب", "الرحمة", "الصبر", "الكرم", "البخل")


_GENERIC_TASTE = ("قصة مؤثرة", "حكاية وعبرة", "قصة جميلة",
                  "عبرة عظيمة", "شاهد للنهاية", "لن تصدق")


def taste_review(script):
    """مراجعة ذوق (نمط Impeccable من الصفر، 23 ديسمبر 2026).

    صيد استسهال بصري/نصي قبل التسليم: عنوان عام بلا فاعل ملموس،
    عبارات افتتاح مكررة، وكابشن عام.
    يرجع {ok, flags}؛ ok=False عند أي علم — داخل بوابة الناقد
    الشرس (بند 48) لا بوابة منفصلة، وبلا أي حكم ذوقي غير مقاس:
    كل علم قاعدة نصية معلنة قابلة للفحص.
    """
    title = _clean(script.get("title"))
    hook = _clean(script.get("hook"))
    phrases = [_clean(x) for x in script.get("phrases") or []
               if _is_str(x)]
    flags = []
    if any(g in title for g in _GENERIC_TASTE):
        flags.append("عنوان عام قالب: %s" % title)
    if len(phrases) != len(set(phrases)):
        flags.append("عبارة افتتاح مكررة حرفيًا")
    lines = script.get("caption_lines") or []
    if any(any(g in _clean(x) for g in _GENERIC_TASTE)
           for x in lines if _is_str(x)):
        flags.append("كابشن عام قالب")
    return {"ok": not flags, "flags": flags}


def fierce_critic_gate(script):
    """بوابة الناقد الشرس: 9 أسئلة فشل مغلق قبل التجميد.

    يقرأ حقولًا معلنة اختيارية: opponent, opponent_threat, price,
    phrases (قائمة عبارات الافتتاح)، save_reason, caption_lines
    أو caption_text, comment_question, moral_family, families_today,
    families_72h, mute_test_ok. يرجع {ok, declared, items[8]}؛
    ok=None إن لم يُعلن شيء، وFalse عند أي «لا» معلنة. السؤال
    التاسع مراجعة ذوق (taste_review) ضد القالب العام.
    """
    title = _clean(script.get("title"))
    hook = _clean(script.get("hook"))
    phrases = script.get("phrases") or []
    phrases = [_clean(x) for x in phrases if _is_str(x)]
    declared = any(script.get(k) for k in (
        "opponent", "price", "save_reason", "moral_family",
        "mute_test_ok", "phrases"))
    items = []

    def _item(name, ok, detail):
        items.append({"name": name, "ok": ok, "detail": detail})

    opp, threat = _clean(script.get("opponent")), _clean(
        script.get("opponent_threat"))
    _item("الخصم", bool(opp and threat) if declared else None,
          "المعارض: %s / تهديده: %s" % (opp or "—", threat or "—"))
    price = _clean(script.get("price"))
    # بند 38 المحدّث (26 ديسمبر 2026): الثمن داخل عبارة الهوك
    # نفسها لا بحلول العبارة الثالثة — خروج المشاهد بمتوسط
    # ~3 ثوانٍ (25 ديسمبر: 8.02%) يعني ثمن العبارة الثالثة لا
    # يُسمع أصلًا («كلمة حق» 5.43%، وهوك «التاجر» مساء
    # 26 ديسمبر ثمنه عبارة 3 فلا يتكرر في تجميد جديد).
    # والفاعل المجرّد في صدر الهوك مرفوض بقائمة معلنة محافظة.
    price_phrase = next((i + 1 for i, ph in enumerate(phrases[:3])
                         if price and price in ph), None)
    hook_phrase = phrases[0] if phrases else hook
    price_in_hook = bool(price and (price in hook_phrase
                                    or price in hook))
    abstract_actor = next(
        (a for a in _ABSTRACT_HOOK_ACTORS
         if hook_phrase.startswith(a)), None)
    _item("هوك بند 38: ثمن داخل العبارة وفاعل ملموس",
          bool(price_in_hook and not abstract_actor)
          if declared else None,
          "الثمن: %s (عبارة %s، داخل الهوك: %s)%s"
          % (price or "—", price_phrase or "—",
             "نعم" if price_in_hook else "لا",
             "؛ فاعل مجرّد: %s" % abstract_actor
             if abstract_actor else ""))
    head = title[:40]
    leaked = [v for v in _ENDING_VERBS if v in head]
    _item("العنوان يخفي النهاية", not leaked if title else None,
          "فعل نتيجة في أول 40 حرفًا: %s" % (", ".join(leaked) or "لا"))
    hook_tokens = set(_tokens(hook))
    esc_ok, esc_detail = None, "لا عبارات معلنة"
    if len(phrases) >= 2:
        esc_ok = True
        for ph in phrases[1:4]:
            new = set(_tokens(ph)) - hook_tokens
            if len(new) < 2 or (_is_question(ph) and
                                len(new) < 4):
                esc_ok = False
        esc_detail = "%d عبارات افتتاح مفحوصة" % len(phrases[:4])
    _item("التصعيد حقيقة جديدة كل عبارة", esc_ok, esc_detail)
    mute = script.get("mute_test_ok")
    _item("اختبار الصمت", mute if isinstance(mute, bool) else None,
          "إطار 0.5ث مفهوم بلا صوت: %s" % mute)
    save = _clean(script.get("save_reason"))
    lines = script.get("caption_lines") or _clean(
        script.get("caption_text")).splitlines()
    line2 = lines[1] if len(lines) > 1 else ""
    _item("سبب الحفظ وسطر ثانٍ",
          bool(save and "احفظ القصة دي" in line2)
          if declared else None,
          "يرجع لها لما %s / سطر2: %s" % (save or "—", line2 or "—"))
    q = _clean(script.get("comment_question")) or _clean(
        script.get("closing_question"))
    _item("سؤال تعليق قرار شخصي",
          bool(q and _is_question(q) and any(
              m in q for m in _PERSONAL_MARKERS)) if q else None,
          "السؤال: %s" % (q or "—"))
    fam = _clean(script.get("moral_family"))
    clash = fam and (fam in (script.get("families_today") or [])
                     or fam in (script.get("families_72h") or []))
    _item("لا تكرار عائلة اليوم/72 ساعة",
          (not clash) if fam else None,
          "العائلة: %s" % (fam or "—"))
    taste = taste_review(script)
    _item("مراجعة ذوق ضد القالب",
          taste["ok"] if declared else None,
          "؛ ".join(taste["flags"]) or "لا قالب عام مكشوف")
    if not declared:
        ok = None
    else:
        ok = all(i["ok"] is not False for i in items)
    return {"ok": ok, "declared": declared, "items": items,
            "taste": taste}


def showability_gate(scenes):
    """كل نبضة لها مشهد مشروع قابل للعرض قبل تجميد السكربت.

    scenes: قائمة {beat, source, rights_ok}. مصادر مشروعة:
    flow/vids/still/generated؛ لقطة واقعية بلا حقوق = رفض.
    """
    allowed = {"flow", "vids", "still", "generated"}
    bad = []
    for sc in scenes or []:
        if not isinstance(sc, dict):
            continue  # مشهد نصي بلا مصدر معلن — غير مقاس
        src = _clean(sc.get("source")).lower()
        if src not in allowed or sc.get("rights_ok") is False:
            bad.append(_clean(sc.get("beat")) or src or "؟")
    declared = [sc for sc in scenes or [] if isinstance(sc, dict)]
    return {"ok": bool(declared) and not bad, "rejected": bad,
            "beats": len(scenes or [])}


def sustainability_check(ideas_count, capacity_videos):
    """لا سلسلة في موعد ثابت قبل 20 فكرة وقدرة 50 فيديو."""
    return {"ok": ideas_count >= 20 and capacity_videos >= 50,
            "ideas": ideas_count, "capacity": capacity_videos}


def cluster_verdict(retentions):
    """حكم عنقود الخمسة بوسيط الاستمرار بعد 48 ساعة لا بفيديو."""
    vals = sorted(float(x) for x in retentions or [])
    if len(vals) < 5:
        return {"ok": None, "median": None, "n": len(vals),
                "detail": "العنقود لم يكتمل خمسة بعد"}
    med = vals[len(vals) // 2] if len(vals) % 2 else (
        vals[len(vals) // 2 - 1] + vals[len(vals) // 2]) / 2
    return {"ok": med >= 9.98, "median": round(med, 2),
            "n": len(vals),
            "detail": "وسيط العنقود مقابل خط 9.98% (21 ديسمبر)"}


_SPAM_MARKERS = ("اشترك", "واتساب", "whatsapp", "رابط", "http",
                 "تبادل", "قناتي")


def mine_comment_questions(comments):
    """تنقيب أسئلة التعليقات الحقيقية إلى مداخل طابور.

    يستبعد السبام/الترويج وتبادل الاشتراكات؛ السؤال وحده مدخل
    والقصة أصلية لا منسوخة من تعليق أحد.
    """
    seen, out = set(), []
    for c in comments or []:
        text = _clean(c)
        low = text.lower()
        if not _is_question(text) or any(
                m in low for m in _SPAM_MARKERS):
            continue
        key = " ".join(_tokens(text))
        if key in seen:
            continue
        seen.add(key)
        out.append({"question": text, "source": "تعليقات",
                    "use": "سؤال بحثي للطويل أو عبارة بحث للشورت"})
    return out


# --- أنماط TOI الستيكمان + garak (23 ديسمبر 2026) ---
# من الصفر داخل الموجود، بلا نسخ قالب ستيكمان الكمي وبلا
# تثبيت garak: كل بوابة هنا كاشف حكم مستقل، ولها مسبار
# مولّد حالة فاشلة مصنوعة (probe_*) يثبت أن الكاشف يمسكها
# قبل اعتمادها — فصل المسبار عن الكاشف. الحقول معلنة
# اختيارية كنمط الناقد الشرس: الغائب غير مقاس (ok=None)
# مسجل، والمعلن الفاشل يُفشل check_script.
_AR_DIGIT_MAP = {c: str(i) for i, c in enumerate("٠١٢٣٤٥٦٧٨٩")}


def _gate_result(declared, items):
    if not declared:
        return {"ok": None, "declared": False, "items": items}
    return {"ok": all(i["ok"] is not False for i in items)
            and any(i["ok"] is True for i in items),
            "declared": True, "items": items}


def _counter_number(value):
    """رقم عدّاد من رقم أو نص «ليلة 30» (عربي/غربي) أو None."""
    if isinstance(value, bool):
        return None
    if type(value) in (int, float):
        return float(value)
    if _is_str(value):
        norm = "".join(_AR_DIGIT_MAP.get(c, c) for c in value)
        found = re.findall(r"\d+(?:\.\d+)?", norm)
        if found:
            return float(found[-1])
    return None


def single_premise_gate(script):
    """فرضية مستحيلة واحدة: مفهومة بلا شرحين، سؤال لا يكشف.

    حقول معلنة: premise (نص) أو premise_parts (قائمة)،
    premise_explanations (قائمة/عدد الشروح اللازمة).
    العنوان/الهوك سؤال مفتوح (؟/ماذا لو/لو) بلا فعل نتيجة
    يكشف النهاية وبلا عبرة في العنوان.
    """
    script = script if isinstance(script, dict) else {}
    premise = _clean(script.get("premise"))
    parts = script.get("premise_parts")
    expl = script.get("premise_explanations")
    declared = bool(premise or parts or expl is not None)
    items = []
    if isinstance(parts, list) and parts:
        items.append(_story_item(
            "فرضية واحدة", len(parts) == 1,
            "%d فرضية معلنة — واحدة فقط" % len(parts)))
    elif premise:
        sentences = caption_check.split_sentences(premise)
        items.append(_story_item(
            "فرضية واحدة",
            len(sentences) <= 1 and len(_words(premise)) <= 18,
            "الفرضية: «%s» (%d كلمة)" % (premise[:60],
                                           len(_words(premise)))))
    else:
        items.append(_story_item(
            "فرضية واحدة", None if not declared else False,
            "أعلن premise واحدة قصيرة"))
    if isinstance(expl, list):
        n_expl = len([e for e in expl if _clean(e)])
    elif type(expl) is int:
        n_expl = expl
    else:
        n_expl = None
    items.append(_story_item(
        "بلا شرحين", (n_expl <= 1) if n_expl is not None
        else (None if not declared else False),
        "شروح لازمة لفهم الفرضية: %s — شرحان = فرضية ضعيفة"
        % (n_expl if n_expl is not None else "غير معلنة")))
    title, hook = _clean(script.get("title")), _clean(
        script.get("hook"))
    head = title + " " + hook
    open_q = _is_question(head) or head.startswith(
        ("ماذا لو", "لو ", "لو كنت"))
    leaked = [v for v in _ENDING_VERBS if v in head]
    moral = _clean(script.get("moral"))
    if moral and moral in title:
        leaked.append("العبرة في العنوان")
    items.append(_story_item(
        "سؤال مفتوح لا يكشف النهاية",
        bool(open_q and not leaked) if head else None,
        "سؤال مفتوح: %s / كشف نهاية: %s"
        % (open_q, "، ".join(leaked) or "لا")))
    return _gate_result(declared, items)


def _stage_rows(stages):
    rows = []
    for st in stages or []:
        if isinstance(st, dict):
            rows.append((_counter_number(
                st.get("counter", st.get("label"))),
                _clean(st.get("event") or st.get("text"))))
        elif isinstance(st, (list, tuple)) and len(st) == 2:
            rows.append((_counter_number(st[0]), _clean(st[1])))
        else:
            rows.append((None, ""))
    return rows


def numbered_escalation_gate(script, min_stages=3):
    """تصعيد رقمي مرقّم بعدّاد بند 56: يصعد، وكل مرحلة حدث جديد.

    حقول: escalation_stages [{counter, event}]، وعدّاد ظاهر
    أسفل الصورة: counter_zone="bottom" أو counter_visible.
    """
    script = script if isinstance(script, dict) else {}
    stages = script.get("escalation_stages") or script.get("stages")
    declared = stages is not None
    rows = _stage_rows(stages if isinstance(stages, list) else [])
    items = [_story_item(
        "مراحل كافية", len(rows) >= min_stages if declared else None,
        "%d مراحل (الحد %d)" % (len(rows), min_stages))]
    nums = [n for n, _e in rows]
    items.append(_story_item(
        "عدّاد يصعد",
        bool(nums) and all(n is not None for n in nums) and all(
            b > a for a, b in zip(nums, nums[1:]))
        if declared else None,
        "العدّاد: %s" % (nums or "—")))
    events = [e for _n, e in rows]
    items.append(_story_item(
        "كل مرحلة حدث جديد",
        bool(events) and all(events)
        and len(set(events)) == len(events)
        if declared else None,
        "%d أحداث، مميزة %d" % (len(events), len(set(events)))))
    zone = _clean(script.get("counter_zone")).lower()
    visible = zone == "bottom" or script.get(
        "counter_visible") is True
    items.append(_story_item(
        "عدّاد ظاهر أسفل الصورة (بند 56)",
        visible if declared else None,
        "منطقة العدّاد: %s — أسفل الصورة فقط، لا ينافس الوجه"
        % (zone or "غير معلنة")))
    return _gate_result(declared, items)


def leak_climax_gate(script):
    """تسرب القدرة للحياة العادية قبل ذروة بموعد نهائي.

    حقول: ordinary_leak {text, fraction}، climax {deadline,
    fraction}. التسرب في المنتصف وقبل الذروة حتمًا.
    """
    script = script if isinstance(script, dict) else {}
    leak = script.get("ordinary_leak")
    climax = script.get("climax")
    declared = leak is not None or climax is not None
    leak = leak if isinstance(leak, dict) else {}
    climax = climax if isinstance(climax, dict) else {}
    items = [_story_item(
        "تسرب لحياة عادية معلن",
        bool(_clean(leak.get("text"))) if declared else None,
        "التسرب: %s" % (_clean(leak.get("text"))[:60] or "—"))]
    lf, cf = leak.get("fraction"), climax.get("fraction")
    lf = float(lf) if type(lf) in (int, float) \
        and not isinstance(lf, bool) else None
    cf = float(cf) if type(cf) in (int, float) \
        and not isinstance(cf, bool) else None
    order_ok = None
    if lf is not None:
        order_ok = 0.25 <= lf <= 0.85 and (cf is None or lf < cf)
    elif declared:
        order_ok = False
    items.append(_story_item(
        "التسرب قبل الذروة",
        order_ok,
        "موضع التسرب %s والذروة %s" % (lf, cf)))
    items.append(_story_item(
        "ذروة بموعد نهائي",
        bool(_clean(climax.get("deadline"))) if declared else None,
        "الموعد النهائي: %s"
        % (_clean(climax.get("deadline")) or "—")))
    return _gate_result(declared, items)


def thumbnail_gate(thumbnail):
    """مصغّرة برقم واحد ووجه واحد (تقوية بند 36).

    thumbnail {text, faces}: رقم صادم واحد في النص بلا شرح
    (≤3 كلمات) ووجه واحد بالضبط.
    """
    declared = thumbnail is not None
    thumb = thumbnail if isinstance(thumbnail, dict) else {}
    text = _clean(thumb.get("text"))
    norm = "".join(_AR_DIGIT_MAP.get(c, c) for c in text)
    numbers = re.findall(r"\d+(?:\.\d+)?", norm)
    faces = thumb.get("faces")
    items = [
        _story_item("رقم واحد بلا شرح",
                    len(numbers) == 1 and len(_words(text)) <= 3
                    if declared else None,
                    "نص المصغّرة: «%s» أرقام: %s"
                    % (text or "—", numbers or "لا")),
        _story_item("وجه واحد",
                    faces == 1 and type(faces) is int
                    if declared else None,
                    "وجوه المصغّرة: %s" % (faces,)),
    ]
    return _gate_result(declared, items)


def long_form_gate(script):
    """طويل أسبوعي: فرضية واحدة ممتدة بمراحل مرقمة ومصغّرة.

    حقول: format="long" أو long_form {premise,
    premise_explanations, escalation_stages, counter_zone,
    thumbnail, narration_voice}. صوت عمر الأصلي دائمًا:
    صوت معلن غير omar = فشل.
    """
    script = script if isinstance(script, dict) else {}
    lf = script.get("long_form")
    declared = isinstance(lf, dict) or _clean(
        script.get("format")).lower() in ("long", "weekly_long")
    base = dict(script)
    if isinstance(lf, dict):
        base.update(lf)
    items = []
    prem = single_premise_gate(base)
    items.append(_story_item(
        "فرضية ممتدة واحدة",
        prem["ok"] if prem["declared"] else (
            False if declared else None),
        "؛ ".join(i["detail"] for i in prem["items"])))
    esc = numbered_escalation_gate(base, min_stages=4)
    items.append(_story_item(
        "مراحل مرقمة للطويل",
        esc["ok"] if esc["declared"] else (
            False if declared else None),
        "؛ ".join(i["detail"] for i in esc["items"])))
    thumb = thumbnail_gate(base.get("thumbnail"))
    items.append(_story_item(
        "مصغّرة رقم واحد ووجه واحد",
        thumb["ok"] if thumb["declared"] else (
            False if declared else None),
        "؛ ".join(i["detail"] for i in thumb["items"])))
    voice = _clean(base.get("narration_voice")).lower()
    items.append(_story_item(
        "صوت عمر الأصلي",
        (voice == "omar") if voice else None,
        "صوت الطويل المعلن: %s" % (voice or "غير معلن")))
    return _gate_result(declared, items)


def trend_adoption_gate(script):
    """فحص تفعيل الربح وسياسة غير الأصيل قبل تقليد أي رائج.

    حقول trend_adoption {monetization_verified,
    monetization_evidence, inauthentic_policy_checked,
    inauthentic_risk, original_adaptation, views}. مشاهدات
    بلا تفعيل مثبت = لا تقليد (فشل مغلق).
    """
    script = script if isinstance(script, dict) else {}
    trend = script.get("trend_adoption")
    if trend is None and "monetization_verified" in script:
        trend = script
    declared = trend is not None
    trend = trend if isinstance(trend, dict) else {}
    items = [
        _story_item(
            "تفعيل ربح مثبت بدليل",
            trend.get("monetization_verified") is True
            and bool(_clean(trend.get("monetization_evidence")))
            if declared else None,
            "مفعّل: %s / دليل: %s / مشاهدات وحدها ليست دخلًا"
            % (trend.get("monetization_verified"),
               _clean(trend.get("monetization_evidence")) or "—")),
        _story_item(
            "ينجو من سياسة المحتوى غير الأصيل",
            trend.get("inauthentic_policy_checked") is True
            and _clean(trend.get("inauthentic_risk")).lower()
            in ("low", "none", "منخفض")
            if declared else None,
            "فحص السياسة: %s / الخطر: %s"
            % (trend.get("inauthentic_policy_checked"),
               trend.get("inauthentic_risk") or "—")),
        _story_item(
            "تكييف أصيل لا نسخ قالب",
            bool(_clean(trend.get("original_adaptation")))
            if declared else None,
            "التكييف: %s"
            % (_clean(trend.get("original_adaptation"))[:60]
               or "—")),
    ]
    return _gate_result(declared, items)


# مسابير مصنوعة: كل مسبار يولّد حالة فاشلة عمدًا، والكاشف
# المستقل يجب أن يمسكها (ok is False) قبل اعتماد البوابة.
def probe_single_premise():
    return {"title": "ماذا لو نجا في النهاية وانتصر؟",
            "hook": "ماذا لو نجا وانتصر؟",
            "premise_parts": ["ينام فيتدرب", "ويقرأ الأفكار"],
            "premise_explanations": ["شرح أول", "شرح ثانٍ"]}


def probe_numbered_escalation():
    return {"counter_zone": "top", "escalation_stages": [
        {"counter": "ليلة 30", "event": "يتدرب"},
        {"counter": "ليلة 30", "event": "يتدرب"},
        {"counter": "ليلة 10", "event": "يتدرب"}]}


def probe_leak_climax():
    return {"ordinary_leak": {"text": "ظهرت القدرة في السوق",
                              "fraction": 0.95},
            "climax": {"fraction": 0.8}}


def probe_long_form():
    return {"format": "long", "title": "ماذا لو فهم كل اللغات؟",
            "hook": "ماذا لو فهم كل اللغات؟",
            "premise": "يفهم كل لغات العالم فجأة",
            "premise_explanations": ["شرح واحد"],
            "counter_zone": "bottom",
            "escalation_stages": [
                {"counter": 1, "event": "يسمع السوق"}],
            "thumbnail": {"text": "100 لغة في يوم واحد شرح",
                          "faces": 3},
            "narration_voice": "piper"}


def probe_thumbnail():
    return {"text": "1000 رطل و300 ميل شرح طويل", "faces": 2}


def probe_trend_adoption():
    return {"trend_adoption": {"views": 28000000,
                               "monetization_verified": False}}


PROBE_DETECTORS = {
    "single_premise": (probe_single_premise, single_premise_gate),
    "numbered_escalation": (probe_numbered_escalation,
                            numbered_escalation_gate),
    "leak_climax": (probe_leak_climax, leak_climax_gate),
    "long_form": (probe_long_form, long_form_gate),
    "thumbnail": (probe_thumbnail, thumbnail_gate),
    "trend_adoption": (probe_trend_adoption, trend_adoption_gate),
}


def run_probe_selftest():
    """كل مسبار مصنع يجب أن يمسكه كاشفه المستقل."""
    results = {}
    for name, (probe, detector) in PROBE_DETECTORS.items():
        verdict = detector(probe())
        results[name] = {"caught": verdict["ok"] is False,
                         "verdict": verdict["ok"]}
    return {"ok": all(r["caught"] for r in results.values()),
            "results": results}


def format_report(result):
    """نص عربي لتقرير فحص السكريبت."""
    lines = ["== فحص السكريبت قبل الإنتاج ==",
             "العنوان: %s" % (result.get("title") or "؟"),
             "النتيجة: %s" % ("سليم — جاهز للإنتاج"
                             if result.get("ok")
                             else "غير سليم — لا تنتج قبل الإصلاح"),
             ""]
    hook = result.get("hook_score") or {}
    if hook:
        lines.append("الهوك: %s/%s (%s)"
                     % (hook.get("total"), hook.get("max"),
                        hook.get("verdict") or "؟"))
    lines.append("عدد المشاهد: %s (%s)"
                 % (result.get("scene_count"),
                    result.get("scene_source") or "؟"))
    duration = result.get("estimated_duration_seconds")
    if duration is None:
        lines.append("المدة المقدّرة: غير مقاسة (بلا صوت سرد أو "
                     "عبارات موقوتة أو معدل سرد معطى)")
    else:
        lines.append("المدة المقدّرة: %.1f ثانية (%s)"
                     % (duration, result.get("duration_source") or "؟"))
    gate = result.get("script_gate")
    if gate:
        lines.append("بوابة السكربت قبل الإنتاج: %s"
                     % hook_gate.format_opening_report(gate))
    lines.append("")
    lines.append("-- الفحوصات --")
    for check in result.get("checks", []):
        mark = "✓" if check["ok"] is True else \
            "✗" if check["ok"] is False else "؟"
        lines.append("  [%s] %s: %s"
                     % (mark, check["name"], check["detail"]))
    story = result.get("story_checklist") or {}
    if story.get("items"):
        lines.append("")
        lines.append("-- قائمة فحص القصة (%d ناجح، %d فاشل، "
                     "%d غير مقاس) --"
                     % (story.get("passed", 0), story.get("failed", 0),
                        story.get("unmeasured", 0)))
        for item in story["items"]:
            mark = "✓" if item["ok"] is True else \
                "✗" if item["ok"] is False else "؟"
            lines.append("  [%s] %s: %s"
                         % (mark, item["name"], item["detail"]))
    issues = result.get("issues") or []
    lines.append("")
    lines.append("-- المشاكل (%d) --" % len(issues))
    if not issues:
        lines.append("  بلا مشاكل — السكريبت جاهز للإنتاج.")
    for issue in issues:
        lines.append("  - [%s] %s" % (issue["id"], issue["message"]))
        lines.append("    الإصلاح: %s" % issue["fix"])
    return "\n".join(lines) + "\n"


def load_script_file(path):
    """اقرأ سكريبت JSON من ملف. يرفع ScriptCheckError إن فاسد."""
    try:
        with open(os.path.expanduser(path), encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        raise ScriptCheckError("ملف السكريبت غير موجود: %s" % path)
    except (OSError, ValueError) as e:
        raise ScriptCheckError(
            "تعذّرت قراءة ملف السكريبت %s: %s" % (path, e))
    if not isinstance(data, dict):
        raise ScriptCheckError(
            "ملف السكريبت يجب أن يحوي قاموسًا واحدًا")
    return data


def to_json(result):
    """JSON خالص للتقرير (بلا أي سطر نصي قبله — درس v0.1.56)."""
    return json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)


def cmd_script_check(args):
    """أمر `script-check` الجاهز للتوصيل في `studio.py`.

    يتوقع `args`: ‏`script` (مسار ملف JSON)، واختياريًا `json`
    (اطبع JSON خالصًا بدل التقرير العربي)، و`timed_phrases`
    و`narration_audio` و`narration_wpm` و`narration_duration`
    (مسارات/قيم تمرَّر لـ `check_script`). يرجع رمز الخروج:
    0 سليم، 1 تقرير غير سليم، 2 مدخل فاسد.
    """
    as_json = bool(getattr(args, "json", False))
    try:
        script = load_script_file(getattr(args, "script", ""))
        timed_phrases = None
        timed_path = getattr(args, "timed_phrases", None)
        if timed_path:
            with open(os.path.expanduser(timed_path),
                      encoding="utf-8") as f:
                timed_phrases = json.load(f)
        result = check_script(
            script,
            timed_phrases=timed_phrases,
            narration_audio=getattr(args, "narration_audio", None),
            narration_wpm=getattr(args, "narration_wpm", None),
            narration_duration_seconds=getattr(
                args, "narration_duration", None))
    except ScriptCheckError as e:
        if as_json:
            print(json.dumps({"ok": False, "error": str(e)},
                             ensure_ascii=False, indent=2, allow_nan=False))
        else:
            print("خطأ في المدخل: %s" % e)
        return 2
    except (OSError, ValueError) as e:
        if as_json:
            print(json.dumps({"ok": False, "error": str(e)},
                             ensure_ascii=False, indent=2, allow_nan=False))
        else:
            print("خطأ في المدخل: %s" % e)
        return 2
    if as_json:
        print(to_json(result))
    else:
        print(format_report(result), end="")
    return 0 if result["ok"] else 1


def main(argv=None):
    """نقطة دخول سطر الأوامر المستقلة (للاختبار والتوصيل)."""
    parser = argparse.ArgumentParser(
        prog="script-check",
        description="بوابة سكريبت نصية قبل الإنتاج "
                    "(0 سليم، 1 غير سليم، 2 مدخل فاسد).")
    parser.add_argument("script", help="ملف سكريبت JSON")
    parser.add_argument("--json", action="store_true",
                        help="اطبع JSON خالصًا بدل التقرير العربي")
    parser.add_argument("--timed-phrases",
                        help="ملف JSON بعبارات موقوتة لتقدير المدة")
    parser.add_argument("--narration-audio",
                        help="ملف صوت سرد (wav) لتقدير المدة")
    parser.add_argument("--narration-wpm", type=float,
                        help="معدل سرد (كلمة/دقيقة) يمرره المشغّل")
    parser.add_argument("--narration-duration", type=float,
                        help="مدة سرد مقاسة بالثواني يمررها المشغّل")
    args = parser.parse_args(argv)
    return cmd_script_check(args)


if __name__ == "__main__":
    raise SystemExit(main())
