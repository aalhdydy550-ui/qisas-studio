#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""بوابة هوك مقاسة قبل النشر + صيغة معضلة قصيرة (2026-12-16).

الدليل (تحسين يومي 2026-12-16): هوكات 15 ديسمبر الثلاثة
انتهت عند 3.641 و4.878 و3.199 ثانية وتلتها خلفية مباشرة،
فانهار فيديوان تحت 8% وبقي الأقصر هوكًا وحده فوق 15%.
القاعدة النصية كانت موجودة في قائمة ما قبل النشر بلا كود
يقيسها — هذه الوحدة هي القياس:

- الهوك المنطوق (أول مقطع في timing.json): ≤7 كلمات
  وينتهي ≤2.0 ثانية.
- الضربة الثانية: مقطع يبدأ ≤5.0 ثوانٍ وهو تفصيلة برقم
  أو سؤال جديد — لا خلفية/تمهيد.
- لا جملة تمهيد/خلفية («يُحكى…»/«كان يا ما كان»/تعريف
  بالشخصية بصيغة «فلان كان…») تبدأ قبل الثانية 10.

غياب timing.json = «غير مقاس» صراحةً لا نجاح صامت؛
والخط اليومي (lib.daily) يحجب النشر عند فشل مقاس،
ويحجب عند غياب القياس إن ضُبط
``hook_gate.require_timing: true`` في الإعداد.

صيغة المعضلة القصيرة v2 (من 2026-12-16): خط الأساس صفر
إجابات جمهور على فيديوهات 15 ديسمبر الثلاثة (754 مشاهدة،
التعليقان الوحيدان من الصفحة نفسها). الصيغة القديمة
«اكتب 1 أو 2: 1 = كنت هتعمل زيه، 2 = كنت هتختار طريق
تاني؟» طويلة وخياراها مجردان. الجديدة أقصر وأوضح:

- أول ثانيتين (نص أسفل الصورة فقط، مع الهوك لا بديلًا
  عنه): «1 ولا 2؟ 👇» — تهيئة بلا كلمات منطوقة إضافية
  فلا تكسر بوابة الهوك.
- آخر الفيديو (بطاقة النهاية القائمة): «إنت 1 ولا 2؟
  اكتب رقمك 👇» مع الخيارين القصيرين إن عُرفا.
- أول سطر الكابشن وأول تعليق حرفيًا:
  «اكتب 1 أو 2 👇 1: <خيار قصير> — 2: <خيار قصير>»
  وبلا خيارين مخصصين: «اكتب 1 أو 2 👇 1: زيّه — 2: غيره».

القياس: إجابات الجمهور (lib.dilemma_votes، بلا تعليقات
الصفحة) لكل 1000 مشاهدة عند قياس ~24 ساعة، مقارنة
بخط الأساس صفر — التفاصيل في
studio-work/daily-improvement/dilemma-baseline-2026-12-16.md.
ثوابت الصيغة لا تُمس: راوٍ رجل، نص أسفل الصورة فقط،
شورت 50–60 ثانية، المعضلة أول سطر كابشن + أول تعليق.
"""
import json
import os
import re

HOOK_MAX_WORDS = 7
HOOK_END_MAX_S = 2.0
SECOND_BEAT_MAX_START_S = 5.0
NO_PREAMBLE_BEFORE_S = 10.0
HOOK_FORMULA = "hook-gate-v1-2026-12-16"
DILEMMA_FORMULA = "dilemma-short-v2-2026-12-16"
DILEMMA_FORMULA_SINCE = "2026-12-16"

OPENING_OVERLAY = "1 ولا 2؟ 👇"
END_LINE = "إنت 1 ولا 2؟ اكتب رقمك 👇"
DEFAULT_OPTION_1 = "زيّه"
DEFAULT_OPTION_2 = "غيره"
_OPTION_MAX_WORDS = 3

_PREAMBLE_RE = re.compile(
    r"^\s*(?:يُحكى|يحكى|يُروى|يروى|كان يا ما كان|في قديم الزمان|"
    r"منذ زمن(?: بعيد)?|في يوم من الأيام|عاش في|كان هناك|"
    r"يُقال إن|يقال إن|قصة اليوم|حكاية اليوم)")
# تعريف خلفي: «فلان (بن فلان) كان يفعل…» في مقطع مبكر.
_BACKGROUND_RE = re.compile(
    r"^\s*\S+(?:\s+بن\s+\S+)?\s+كان\s+\S+")
_NUMBER_WORD_RE = re.compile(
    r"(?:\b\d+\b|[٠-٩]+|واحد|اتنين|اثنين|تلاتة|ثلاثة|أربعة|اربعة|"
    r"خمسة|ستة|سبعة|تمانية|ثمانية|تسعة|عشرة|عشرين|تلاتين|ثلاثين|"
    r"أربعين|خمسين|ستين|سبعين|تمانين|ثمانين|تسعين|مية|مائة|ألف|الف|"
    r"مليون|نص|نصف|ربع)")
_OLD_DILEMMA_RE = re.compile(
    r"1\s*=\s*(.+?)[،,]\s*2\s*=\s*(.+?)\s*\??\s*(?:👇)?\s*$")


class HookGateError(ValueError):
    """مدخل بوابة هوك غير صالح (رسالته عربية)."""


def word_count(text):
    """عدد كلمات نص منطوق (رموز بلا حروف/أرقام لا تُحسب)."""
    return len([t for t in str(text or "").split()
                if re.search(r"[\w\u0600-\u06FF]", t)])


def is_preamble(text):
    """جملة تمهيد/خلفية؟ أنماط معلنة فقط — لا تخمين واسع."""
    body = str(text or "").strip()
    return bool(_PREAMBLE_RE.search(body)
                or _BACKGROUND_RE.search(body))


def is_second_beat(text):
    """ضربة ثانية: تفصيلة برقم/عدد أو سؤال جديد، لا تمهيد."""
    body = str(text or "").strip()
    if not body or is_preamble(body):
        return False
    return bool(_NUMBER_WORD_RE.search(body)
                or "؟" in body or "?" in body)


def _segment(raw, index):
    if not isinstance(raw, dict):
        raise HookGateError("مقطع توقيت %d ليس قاموسًا" % index)
    text = str(raw.get("text") or "").strip()
    start = raw.get("start", raw.get("start_s"))
    end = raw.get("end", raw.get("end_s"))
    try:
        start, end = float(start), float(end)
    except (TypeError, ValueError):
        raise HookGateError(
            "مقطع توقيت %d بلا start/end رقميين" % index)
    if end < start:
        raise HookGateError("مقطع توقيت %d ينتهي قبل بدئه" % index)
    return {"key": raw.get("key") or "s%02d" % (index + 1),
            "text": text, "start": start, "end": end}


def normalize_segments(raw):
    """مقاطع timing.json (قائمة أو {segments:[...]}) مُطبَّعة
    مرتبة بالبدء. فارغة/تالفة = HookGateError لا نجاح صامت."""
    if isinstance(raw, dict):
        raw = raw.get("segments") or raw.get("timing")
    if not isinstance(raw, list) or not raw:
        raise HookGateError("لا مقاطع توقيت — البوابة غير مقاسة")
    segments = [_segment(r, i) for i, r in enumerate(raw)]
    return sorted(segments, key=lambda s: s["start"])


def evaluate(segments):
    """قياس بوابة الهوك على مقاطع مُطبَّعة — يرجع تقريرًا
    فيه passed وأزمنة مقاسة وأسباب فشل عربية محددة."""
    segs = normalize_segments(segments)
    hook = segs[0]
    hook_words = word_count(hook["text"])
    failures = []
    if hook_words > HOOK_MAX_WORDS:
        failures.append(
            "الهوك %d كلمات (>%d): قصّره قبل النشر"
            % (hook_words, HOOK_MAX_WORDS))
    if hook["end"] > HOOK_END_MAX_S:
        failures.append(
            "الهوك ينتهي %.2fث (>%.1fث): أعد كتابة/تسجيل "
            "مقطع الافتتاح وحده" % (hook["end"], HOOK_END_MAX_S))
    beat = None
    for seg in segs[1:]:
        if is_second_beat(seg["text"]):
            beat = seg
            break
    if beat is None:
        failures.append(
            "لا ضربة ثانية (تفصيلة برقم أو سؤال جديد) في "
            "المقاطع — المقطع الثاني خلفية/تمهيد")
    elif beat["start"] > SECOND_BEAT_MAX_START_S:
        failures.append(
            "الضربة الثانية تبدأ %.2fث (>%.1fث)"
            % (beat["start"], SECOND_BEAT_MAX_START_S))
    preamble = None
    for seg in segs:
        if seg["start"] < NO_PREAMBLE_BEFORE_S \
                and is_preamble(seg["text"]):
            preamble = seg
            break
    if preamble is not None:
        failures.append(
            "جملة تمهيد/خلفية تبدأ %.2fث قبل الثانية %.0f: «%s»"
            % (preamble["start"], NO_PREAMBLE_BEFORE_S,
               preamble["text"][:60]))
    return {
        "passed": not failures,
        "measured": True,
        "formula": HOOK_FORMULA,
        "hook_text": hook["text"],
        "hook_words": hook_words,
        "hook_end_s": round(hook["end"], 3),
        "second_beat_start_s": (round(beat["start"], 3)
                                if beat else None),
        "second_beat_text": beat["text"] if beat else None,
        "first_preamble_start_s": (round(preamble["start"], 3)
                                   if preamble else None),
        "failures": failures,
    }


def format_report(report):
    """سطر تقرير النشر بالأزمنة المقاسة (صيغة ملف التحسين)."""
    if not report or not report.get("measured"):
        return "بوابة الهوك: غير مقاسة (لا timing.json) — لا نجاح مُدّعى"
    beat = report.get("second_beat_start_s")
    pre = report.get("first_preamble_start_s")
    line = ("هوك: %d كلمة ينتهي %.2fث / الضربة الثانية تبدأ %s / "
            "أول جملة تمهيد %s / %s"
            % (report["hook_words"], report["hook_end_s"],
               ("%.2fث" % beat) if beat is not None else "لا توجد",
               ("%.2fث" % pre) if pre is not None else "لا شيء قبل 10ث",
               "اجتازت البوابة" if report["passed"] else "لم تجتز البوابة"))
    if report.get("failures"):
        line += " — " + "؛ ".join(report["failures"])
    return line


def find_timing_file(video_path, project=None, explicit=None):
    """ابحث عن timing.json بجوار الفيديو أو في مجلد المشروع."""
    candidates = []
    if explicit:
        candidates.append(os.path.expanduser(str(explicit)))
    if video_path:
        folder = os.path.dirname(os.path.abspath(
            os.path.expanduser(str(video_path))))
        stem = os.path.splitext(os.path.basename(str(video_path)))[0]
        candidates += [os.path.join(folder, "timing.json"),
                       os.path.join(folder, stem + "-timing.json"),
                       os.path.join(folder, stem + ".timing.json")]
    if project:
        candidates.append(os.path.join(
            os.path.expanduser(str(project)), "timing.json"))
    for path in candidates:
        if path and os.path.isfile(path):
            return path
    return None


def evaluate_file(path):
    """قياس من ملف timing.json — غائب/تالف = تقرير غير مقاس
    بسبب صريح، لا استثناء يكسر خط الإنتاج."""
    if not path or not os.path.isfile(path):
        return {"passed": False, "measured": False,
                "formula": HOOK_FORMULA,
                "failures": ["لا ملف timing.json — بوابة الهوك "
                             "غير مقاسة"]}
    try:
        with open(path, encoding="utf-8") as fh:
            report = evaluate(json.load(fh))
    except (OSError, ValueError) as e:
        return {"passed": False, "measured": False,
                "formula": HOOK_FORMULA, "timing_file": path,
                "failures": ["timing.json غير قابل للقياس: %s" % e]}
    report["timing_file"] = path
    return report


# ─── صيغة المعضلة القصيرة v2 ───

def _short_option(text, default):
    words = str(text or "").strip().strip("؟?👇").split()
    if not words:
        return default
    return " ".join(words[:_OPTION_MAX_WORDS])


def parse_options(question):
    """خيارا معضلة من صيغة قديمة «1 = …، 2 = …» إن وُجدا،
    مقصوصين لثلاث كلمات كحد أقصى لكل خيار — وإلا الافتراضيان."""
    m = _OLD_DILEMMA_RE.search(str(question or ""))
    if not m:
        return DEFAULT_OPTION_1, DEFAULT_OPTION_2
    return (_short_option(m.group(1), DEFAULT_OPTION_1),
            _short_option(m.group(2), DEFAULT_OPTION_2))


def dilemma_line(question="", option_1=None, option_2=None):
    """سطر المعضلة القصير v2 — أول سطر الكابشن وأول تعليق
    حرفيًا. خيارا «1 = …، 2 = …» يُقصّان لثلاث كلمات؛ سؤال
    قصصي حر يُقصّ لست كلمات ويُلحق بالخيارين الافتراضيين
    القصيرين فلا تضيع خصوصية القصة ولا يطول السطر."""
    if option_1 is None and option_2 is None:
        if _OLD_DILEMMA_RE.search(str(question or "")):
            option_1, option_2 = parse_options(question)
        else:
            free = " ".join(str(question or "").strip()
                            .strip("👇").split()[:6]).strip()
            if free and not free.startswith("اكتب 1"):
                return ("اكتب 1 أو 2 👇 %s 1: %s — 2: %s"
                        % (free, DEFAULT_OPTION_1,
                           DEFAULT_OPTION_2))
            option_1, option_2 = (DEFAULT_OPTION_1,
                                  DEFAULT_OPTION_2)
    return ("اكتب 1 أو 2 👇 1: %s — 2: %s"
            % (_short_option(option_1, DEFAULT_OPTION_1),
               _short_option(option_2, DEFAULT_OPTION_2)))


def dilemma_surfaces(question="", option_1=None, option_2=None):
    """المعضلة على أسطحها الأربعة بصيغة v2 — النص أسفل
    الصورة فقط، وتراكب الافتتاح بلا كلمات منطوقة إضافية."""
    line = dilemma_line(question, option_1, option_2)
    return {
        "formula": DILEMMA_FORMULA,
        "since": DILEMMA_FORMULA_SINCE,
        "opening_overlay_first_2s": OPENING_OVERLAY,
        "opening_overlay_zone": "below-picture",
        "end_card_last_2s": END_LINE,
        "caption_first_line": line,
        "first_comment_first_line": line,
    }
