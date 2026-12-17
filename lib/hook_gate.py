#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""بوابة هوك مقاسة قبل النشر (المعضلة محذوفة 2026-12-17).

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

بوابة السكربت قبل الإنتاج (2026-12-17،
``evaluate_opening`` — يدمجها ``lib.script_check`` فحصًا
صلبًا قبل التسجيل/التجميع): الدليل أن احتفاظ فيسبوك انهار
إلى متوسط 7.22% في 16 ديسمبر رغم هوكات نحو ثانيتين، لأن
الخلفية «يُحكى…» بدأت عند 2.485 و4.279 و2.436 ثانية —
فالهوك القصير وحده لا يكفي إن تلته خلفية. القواعد النصية
قبل أي إنفاق: عبارة الهوك الأولى ≤7 كلمات؛ والعبارة/
المقطع/الجملة الثانية ضربة ملموسة (رقم/اسم/مكان أو سؤال
جديد) لا خلفية؛ وحظر أي جملة تمهيد/خلفية/تعريف شخصية
تقع قبل الثانية 10. البدايات تُؤخذ مقاسةً من
``timed_phrases`` إن حملت نصًا، أو مقدّرةً من
``narration_wpm`` إن مرّره المشغّل (تقدير معلن لا قياس
صوتي)، وإلا قاعدة نصية محافظة معلنة: أول 3 جمل افتتاحية
تُعامل كواقعة قبل 10ث وبداياتها «غير مقاسة زمنيًا» — لا
زمن مخترع. حدّا 2ث/5ث المقاسان يبقيان لبوابة ما بعد
التسجيل (``evaluate``)؛ قبل التسجيل لا صوت يُقاس عليه.

حذف صيغة «اكتب 1 أو 2» نهائيًا (2026-12-17، كل المنصات):
الدليل المقاس 08:39 — فيسبوك 6 فيديوهات معضلة 15–16 ديسمبر،
1601 مشاهدة، تعليقا جمهور («تم»، «تم تم تم»)، إجابات 1/2 صفر؛
يوتيوب أحدث 10 فيديوهات، 1445 مشاهدة، تعليق جمهور واحد نقدي،
إجابات صفر؛ وتيك توك حُذفت منه في اليوم نفسه أصلًا. فلا تراكب
افتتاح ولا بطاقة نهاية ولا سطر كابشن ولا أول تعليق بالصيغة —
الكابشن يبدأ بالعنوان/العبرة وأول تعليق بالعبرة. أدوات القياس
التاريخية (lib.dilemma_votes/perf_memory) تبقى لقياس الماضي فقط
ولا تُنتج الصيغة. ثوابت الصيغة الباقية: راوٍ رجل، نص أسفل
الصورة فقط، شورت 50–60 ثانية.
"""
import json
import os
import re

HOOK_MAX_WORDS = 7
HOOK_END_MAX_S = 2.0
SECOND_BEAT_MAX_START_S = 5.0
NO_PREAMBLE_BEFORE_S = 10.0
HOOK_FORMULA = "hook-gate-v1-2026-12-16"
# حذف نهائي 2026-12-17 من كل المنصات (الدليل في الترويسة).
DILEMMA_FORMULA = "none-2026-12-17"
DILEMMA_FORMULA_SINCE = "2026-12-17"
TIKTOK_DILEMMA_FORMULA = DILEMMA_FORMULA

OPENING_OVERLAY = ""
END_LINE = ""
DEFAULT_OPTION_1 = "زيّه"
DEFAULT_OPTION_2 = "غيره"
_OPTION_MAX_WORDS = 3

_OLD_DILEMMA_RE = re.compile(
    r"1\s*=\s*(.+?)[،,]\s*2\s*=\s*(.+?)\s*\??\s*(?:👇)?\s*$")

# ─── كشف الخلفية/الضربة: معاجم معلنة محافظة (2026-12-17) ───
# لا NER ولا تخمين واسع: أنماط افتتاحية ومسندات عادة/صفة
# دائمة/مهنة معلنة فقط، فلا تُرفض أفعال حدثية عادية مثل
# «كانت نورة تجري» أو «كان الباب يخبط». المطابقة على نص
# مُطبَّع (بلا تشكيل، أ/إ/آ←ا، ة←ه) وكلمات كاملة، فلا
# يطابق «نص» داخل «نصيحة» ولا «عشر» داخل «معشر».
_DIACRITICS_RE = re.compile(r"[\u064b-\u065f\u0670\u0640]")
_TOKEN_RE = re.compile(r"[0-9٠-٩]+|[\u0621-\u064a]+")
_DIGIT_RE = re.compile(r"[0-9٠-٩]")


def _normalize(text):
    body = _DIACRITICS_RE.sub("", str(text or ""))
    for src, dst in (("أ", "ا"), ("إ", "ا"), ("آ", "ا"),
                     ("ة", "ه"), ("ئ", "ي"), ("ؤ", "و")):
        body = body.replace(src, dst)
    return body


def _tokens(text):
    return _TOKEN_RE.findall(_normalize(text))


def _norm_set(words):
    return frozenset(_normalize(w) for w in words)


# أفعال عادة/سكن/عمل/صفة نفسية دائمة — مسند تعريف خلفي بعد
# «كان/كانت». أفعال الحدث (يجري/يخبط/يفتح/يصرخ) ليست هنا.
_HABITUAL_VERBS = _norm_set((
    "يعيش", "تعيش", "يسكن", "تسكن", "يعمل", "تعمل", "يشتغل",
    "تشتغل", "يحب", "تحب", "يكره", "تكره", "يخاف", "تخاف",
    "يعرف", "تعرف", "يملك", "تملك", "يربي", "تربي", "يزرع",
    "تزرع", "يتاجر", "تتاجر", "يتفقد", "تتفقد", "يرعى",
    "ترعى", "يبيع", "تبيع"))
_HABITUAL_VERBS = _HABITUAL_VERBS | frozenset(
    "ب" + v for v in _HABITUAL_VERBS)
# صفات دائمة/مهن/أسماء تعريف — مسند «كان فلان …» الخلفي.
# الصفات العابرة (تعبان/خايف/حزين) مستبعدة عمدًا.
_STATE_WORDS = _norm_set((
    "فقير", "غني", "ثري", "طيب", "معروف", "مشهور", "وحيد",
    "يتيم", "أرملة", "مريض", "أعمى", "أصم", "أبكم", "عاجز",
    "بخيل", "كريم", "شجاع", "جبان", "ذكي", "جميل", "وسيم",
    "قوي", "ضعيف", "كبير", "صغير"))
_OCCUPATION_WORDS = _norm_set((
    "حارس", "فلاح", "تاجر", "معلم", "طبيب", "صياد", "خباز",
    "نجار", "حداد", "راعي", "إمام", "مؤذن", "بائع", "سائق",
    "عامل", "موظف", "جندي", "شرطي", "قاضي", "شيخ", "عالم",
    "خطيب", "مزارع", "بحار", "كهربائي", "سباك", "حلاق"))
_DEFINITION_NOUNS = _norm_set((
    "رجل", "امرأة", "فتاة", "شاب", "شيخ", "طفل", "عجوز",
    "أرملة", "يتيم", "بنت", "ولد", "ست", "سيدة", "آنسة"))
_BACKGROUND_PREDICATES = (_HABITUAL_VERBS | _STATE_WORDS
                          | _OCCUPATION_WORDS | _DEFINITION_NOUNS)
# افتتاحيات تمهيد صريحة (عبارات كلمات مُطبَّعة).
_PREAMBLE_STARTERS = tuple(
    tuple(_tokens(p)) for p in (
        "يُحكى", "يحكي", "يُروى", "يروي", "يُقال إن",
        "كان يا ما كان", "في قديم الزمان", "في زمن بعيد",
        "منذ زمن", "في يوم من الأيام", "عاش في", "عاشت في",
        "كان هناك", "كانت هناك", "قصة اليوم", "حكاية اليوم",
        "ذات يوم كان", "ذات يوم كانت"))
_CLAUSE_MARKERS = _norm_set((
    "ما", "لما", "بعد", "عندما", "حين", "لو", "إذا", "مش",
    "لم", "مو"))
_NUMBER_WORDS = _norm_set((
    "واحد", "واحدة", "اتنين", "اثنين", "اثنان", "تلاتة",
    "ثلاثة", "تلات", "ثلاث", "أربعة", "أربع", "خمسة", "خمس",
    "ستة", "ست", "سبعة", "سبع", "تمانية", "ثمانية", "تمان",
    "ثمان", "تسعة", "تسع", "عشرة", "عشر", "حداشر", "اتناشر",
    "اثناشر", "عشرين", "تلاتين", "ثلاثين", "أربعين", "خمسين",
    "ستين", "سبعين", "تمانين", "ثمانين", "تسعين", "مية",
    "مائة", "ألف", "مليون", "مليار", "نص", "نصف", "ربع",
    "تلت", "ثلث", "أول", "ثاني", "ثالث", "رابع", "خامس",
    "سادس", "سابع", "ثامن", "تاسع", "عاشر"))
# أسماء شائعة في قصص الصفحة — اسم ملموس في الضربة الثانية.
# «على» ليست «علي»: لا تطبيع ى←ي عمدًا حتى لا تلتبسا.
_NAME_WORDS = _norm_set((
    "محمد", "أحمد", "عمر", "علي", "حسن", "حسين", "إبراهيم",
    "يوسف", "موسى", "عيسى", "خالد", "سالم", "سعيد", "محمود",
    "مصطفى", "عبدالله", "طارق", "كريم", "سامي", "هاني",
    "وليد", "عمرو", "بلال", "حمزة", "أنس", "زيد", "نورة",
    "فاطمة", "مريم", "خديجة", "عائشة", "هناء", "سارة", "هبة",
    "منى", "رنا", "ليلى", "هند", "زينب", "أمينة", "حليمة",
    "آمنة", "سلمى", "ريم", "دينا", "إيمان", "أسماء", "حنان"))
# أماكن ملموسة (مدن/بلدان/مواقع قصة محددة).
_PLACE_WORDS = _norm_set((
    "مكة", "المدينة", "القاهرة", "الإسكندرية", "بغداد",
    "دمشق", "القدس", "غزة", "الرياض", "جدة", "الكويت",
    "الدوحة", "عمان", "بيروت", "الخرطوم", "دارفور", "مصر",
    "الشام", "العراق", "سوريا", "اليمن", "السودان", "ليبيا",
    "تونس", "الجزائر", "المغرب", "فلسطين", "الأردن", "لبنان",
    "السعودية", "الكعبة", "المسجد", "المستشفى", "المحكمة",
    "السجن", "المقبرة", "السوق", "المدرسة", "الجامعة",
    "المحطة", "المطار", "الصحراء", "الصحرا", "البحر",
    "النهر", "البئر", "البير", "الكهف", "الغار", "القصر",
    "الميناء", "الجسر", "الحدود"))
_QUESTION_ANYWHERE = _norm_set((
    "ليه", "لماذا", "مين", "إزاي", "فين", "هل"))
_QUESTION_STARTERS = _QUESTION_ANYWHERE | _norm_set((
    "من", "إيه", "ايه", "ماذا", "كيف", "متى", "أين", "كم",
    "ما"))
_TIME_WORDS = _norm_set(("منتصف", "الفجر", "فجرًا"))


class HookGateError(ValueError):
    """مدخل بوابة هوك غير صالح (رسالته عربية)."""


def word_count(text):
    """عدد كلمات نص منطوق (رموز بلا حروف/أرقام لا تُحسب)."""
    return len([t for t in str(text or "").split()
                if re.search(r"[\w\u0600-\u06FF]", t)])


def _predicate_hit(token):
    """مسند خلفي؟ يجرّب صيغ التنوين/التأنيث (فقيرًا/طيبة)."""
    variants = {token}
    if token.endswith("ا") and len(token) > 2:
        variants.add(token[:-1])
    if token.endswith("ه") and len(token) > 2:
        variants.add(token[:-1])
    if token.endswith("ها") and len(token) > 3:
        variants.add(token[:-2])
    return bool(variants & _BACKGROUND_PREDICATES)


def _from_people(tokens, index):
    """«من أهل/سكان …» عند index — تعريف انتماء خلفي."""
    return (index + 1 < len(tokens) and tokens[index] == "من"
            and tokens[index + 1] in ("اهل", "سكان", "عائله",
                                      "عيله"))


def is_preamble(text):
    """جملة تمهيد/خلفية/تعريف شخصية؟ أنماط معلنة فقط.

    يغطي «يُحكى إن نورة كانت تعيش…» و«كان سالم يعمل حارسًا»
    و«نورة كانت تعيش…» والتعريف المبكر («اسمه…»، «عمرها
    عشرين سنة»، «نورة فتاة في العشرين»)، ولا يرفض أفعالًا
    حدثية عادية («كانت نورة تجري»، «كان الباب يخبط») لأن
    المسند يجب أن يكون عادة/صفة دائمة/مهنة معلنة.
    """
    tokens = _tokens(text)
    if not tokens:
        return False
    for starter in _PREAMBLE_STARTERS:
        if tuple(tokens[:len(starter)]) == starter:
            return True
    if tokens[0] in ("اسمه", "اسمها", "عمره", "عمرها"):
        return True
    if tokens[0] in ("عنده", "عندها") and len(tokens) > 1 \
            and (_DIGIT_RE.search(tokens[1])
                 or tokens[1] in _NUMBER_WORDS):
        return True
    # «نورة فتاة في العشرين…» تعريف بالبدل.
    if len(tokens) > 2 and tokens[1] in _DEFINITION_NOUNS \
            and tokens[2] in ("في", "من", "عمره", "عمرها"):
        return True
    # «في قرية بعيدة عاشت نورة…» افتتاح مكان/سكن.
    if tokens[0] == "في" and len(tokens) > 3 and any(
            t in ("عاش", "عاشت", "كان", "كانت", "يسكن", "تسكن",
                  "يعيش", "تعيش") for t in tokens[1:5]) and (
            tokens[1] in _PLACE_WORDS
            or (len(tokens) > 2 and tokens[2] in (
                "صغيره", "بعيده", "قديمه", "هادئه", "هاديه"))):
        return True
    # سكن/عادة في الحاضر بلا «كان»: «نورة تعيش في قرية…»،
    # «سالم يعمل حارسًا منذ سنين / كل يوم».
    if len(tokens) > 2 and tokens[1] in (
            "يعيش", "تعيش", "يسكن", "تسكن") \
            and tokens[2] == "في":
        return True
    if len(tokens) > 1 and tokens[1] in _HABITUAL_VERBS and (
            "منذ" in tokens or "دائما" in tokens
            or "عاده" in tokens
            or any(tokens[i] == "كل" and tokens[i + 1] in (
                "يوم", "ليله", "صباح", "مساء")
                for i in range(len(tokens) - 1))):
        return True
    # «كان/كانت» في أول 4 كلمات: مسندها عادة/صفة/مهنة.
    for i, token in enumerate(tokens[:4]):
        if token not in ("كان", "كانت"):
            continue
        if i > 0 and tokens[i - 1] in _CLAUSE_MARKERS:
            continue
        if i == 0:
            # كان + فاعل + مسند («كان سالم يعمل…»)؛ «كان الباب
            # يخبط» حدث لأن «يخبط» ليست مسندًا معلنًا.
            if len(tokens) > 2 and (_predicate_hit(tokens[2])
                                    or _from_people(tokens, 2)):
                return True
        else:
            # فاعل + كان + مسند («عمر بن الخطاب كان بيتفقد…»)؛
            # جملة شرط/ظرف قبلها («لما وصل كان يعرف…») ليست
            # تعريفًا فتُستبعد بعلامات الجملة.
            if any(t in _CLAUSE_MARKERS for t in tokens[:i]):
                continue
            if i + 1 < len(tokens) and (
                    _predicate_hit(tokens[i + 1])
                    or _from_people(tokens, i + 1)):
                return True
    return False


def _lexicon_hit(tokens, lexicon):
    """كلمة من معجم، مع تجريد سوابق و/ف/ال/ب/ل الملتصقة."""
    for token in tokens:
        variants = {token}
        for prefix in ("وال", "فال", "بال", "لل", "ال",
                       "و", "ف", "ب", "ل"):
            if token.startswith(prefix) \
                    and len(token) > len(prefix) + 1:
                variants.add(token[len(prefix):])
        if variants & lexicon:
            return True
    return False


def is_second_beat(text):
    """ضربة ثانية ملموسة: رقم/عدد أو اسم أو مكان أو سؤال
    جديد — ولا تكون تمهيدًا/خلفية أبدًا."""
    body = str(text or "").strip()
    if not body or is_preamble(body):
        return False
    if "؟" in body or "?" in body:
        return True
    tokens = _tokens(body)
    if not tokens:
        return False
    first = tokens[0][1:] if tokens[0][:1] in ("و", "ف") \
        and len(tokens[0]) > 2 else tokens[0]
    if first in _QUESTION_STARTERS:
        return True
    if any(t in _QUESTION_ANYWHERE for t in tokens):
        return True
    if any(_DIGIT_RE.search(t) for t in tokens):
        return True
    return bool(_lexicon_hit(tokens, _NUMBER_WORDS)
                or _lexicon_hit(tokens, _NAME_WORDS)
                or _lexicon_hit(tokens, _PLACE_WORDS)
                or _lexicon_hit(tokens, _TIME_WORDS))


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


def split_clauses(text):
    """عبارات الهوك على علامات نهاية الجملة فقط (؟ ! . …) —
    الفاصلة/الشرطة لا تقطع الهوك، فلا يمرّ هوك طويل بتقطيعه."""
    body = str(text or "").strip()
    if not body:
        return []
    parts = re.split(r"(?<=[؟?!.…])\s+", body)
    return [p.strip() for p in parts if p.strip()]


def _start_label(start_s, timing):
    if start_s is None:
        return "بدايتها غير مقاسة زمنيًا"
    if timing == "measured":
        return "تبدأ %.3fث (مقاس من timed_phrases)" % start_s
    if timing == "estimated_wpm":
        return ("تبدأ ~%.2fث (مقدّر من narration_wpm — "
                "تقدير لا قياس صوتي)" % start_s)
    return "تبدأ %.3fث" % start_s


def evaluate_opening(hook, sentences, timed_segments=None,
                     narration_wpm=None):
    """بوابة السكربت قبل الإنتاج على الافتتاح (قبل التسجيل).

    ``hook`` حقل الهوك، ``sentences`` جمل النص مرتبة،
    ``timed_segments`` مقاطع ``{text, start, end}`` إن توفرت
    عبارات موقوتة بنص، ``narration_wpm`` معدل سرد يمرره
    المشغّل إن توفر. قواعد صلبة: عبارة الهوك الأولى ≤7
    كلمات؛ العبارة/المقطع/الجملة الثانية ضربة ملموسة
    (رقم/اسم/مكان أو سؤال جديد)؛ لا تمهيد/خلفية/تعريف قبل
    الثانية 10 — مقاسًا من المقاطع، أو مقدّرًا من المعدل،
    أو بقاعدة أول 3 جمل المحافظة المعلنة غير المقاسة زمنيًا.
    يرجع تقريرًا فيه passed وfailures مصنفة والأزمنة/الجمل.
    """
    sentences = [str(s).strip() for s in (sentences or [])
                 if str(s or "").strip()]
    clauses = split_clauses(hook)
    hook_clause = clauses[0] if clauses else ""
    hook_words = word_count(hook_clause)
    failures = []

    def fail(kind, message, text=None, start_s=None,
             timing=None, source=None):
        failures.append({
            "kind": kind, "message": message, "text": text,
            "start_s": (round(start_s, 3)
                        if start_s is not None else None),
            "timing": timing, "source": source})

    if hook_words > HOOK_MAX_WORDS:
        fail("hook_words",
             "عبارة الهوك الأولى %d كلمات (>%d): «%s» — قصّرها "
             "قبل التسجيل" % (hook_words, HOOK_MAX_WORDS,
                              hook_clause[:60]),
             text=hook_clause, source="hook")
    # عبارة الهوك الثانية إن وُجدت جزء من الافتتاح المنطوق:
    # ضربة ملموسة لا خلفية.
    hook_second = clauses[1] if len(clauses) > 1 else None
    if hook_second:
        if is_preamble(hook_second):
            fail("preamble",
                 "خلفية/تمهيد في العبارة الثانية من الهوك: «%s»"
                 % hook_second[:60],
                 text=hook_second, source="hook")
        if not is_second_beat(hook_second):
            fail("second_beat",
                 "العبارة الثانية من الهوك ليست ضربة ملموسة "
                 "(رقم/اسم/مكان أو سؤال جديد): «%s»"
                 % hook_second[:60],
                 text=hook_second, source="hook")
    if hook_clause and is_preamble(hook_clause):
        fail("preamble",
             "الهوك نفسه تمهيد/خلفية: «%s»" % hook_clause[:60],
             text=hook_clause, source="hook")

    segments = []
    for seg in (timed_segments or []):
        if isinstance(seg, dict) and str(
                seg.get("text") or "").strip():
            try:
                start = float(seg.get("start"))
            except (TypeError, ValueError):
                continue
            segments.append({"text": str(seg["text"]).strip(),
                             "start": start})
    segments.sort(key=lambda s: s["start"])
    wpm = None
    if isinstance(narration_wpm, (int, float)) \
            and not isinstance(narration_wpm, bool) \
            and narration_wpm > 0:
        wpm = float(narration_wpm)

    opening_units = []
    second = None
    first_preamble = None
    if segments:
        mode = "measured"
        window = ("نافذة ما قبل %.0fث مقاسة من timed_phrases"
                  % NO_PREAMBLE_BEFORE_S)
        seg_words = word_count(segments[0]["text"])
        if seg_words > HOOK_MAX_WORDS:
            fail("hook_words",
                 "المقطع الأول %d كلمات (>%d): «%s»"
                 % (seg_words, HOOK_MAX_WORDS,
                    segments[0]["text"][:60]),
                 text=segments[0]["text"],
                 start_s=segments[0]["start"],
                 timing="measured", source="timed_phrases")
        units = [(i, s["text"], s["start"], "measured",
                  "timed_phrases")
                 for i, s in enumerate(segments)]
    elif wpm is not None:
        mode = "estimated_wpm"
        window = ("بدايات الجمل مقدّرة من narration_wpm=%.0f "
                  "(تقدير لا قياس صوتي)؛ نافذة ما قبل %.0fث "
                  "بالتقدير" % (wpm, NO_PREAMBLE_BEFORE_S))
        units = []
        elapsed_words = 0
        for i, sentence in enumerate(sentences):
            units.append((i, sentence,
                          elapsed_words / wpm * 60.0,
                          "estimated_wpm", "text"))
            elapsed_words += word_count(sentence)
    else:
        mode = "unmeasured_first3"
        window = ("غير مقاسة زمنيًا — قاعدة محافظة: أول 3 جمل "
                  "افتتاحية تُعامل كواقعة قبل %.0fث، وبداياتها "
                  "لا تُدّعى أزمنة" % NO_PREAMBLE_BEFORE_S)
        units = [(i, s, None, "unmeasured", "text")
                 for i, s in enumerate(sentences)]

    for index, text, start_s, timing, source in units:
        in_window = (index < 3 if start_s is None
                     else start_s < NO_PREAMBLE_BEFORE_S)
        if in_window or index < 2:
            opening_units.append({
                "index": index, "text": text,
                "start_s": (round(start_s, 3)
                            if start_s is not None else None),
                "timing": timing, "source": source,
                "in_window": bool(in_window),
                "is_preamble": is_preamble(text),
                "is_second_beat": is_second_beat(text)})
        if in_window and is_preamble(text) \
                and first_preamble is None:
            first_preamble = {
                "index": index, "text": text,
                "start_s": (round(start_s, 3)
                            if start_s is not None else None),
                "timing": timing, "source": source}
            fail("preamble",
                 "جملة تمهيد/خلفية/تعريف %s قبل الثانية %.0f: "
                 "«%s»" % (_start_label(start_s, timing),
                           NO_PREAMBLE_BEFORE_S, text[:60]),
                 text=text, start_s=start_s, timing=timing,
                 source=source)

    if len(units) >= 2:
        index, text, start_s, timing, source = units[1]
        second = {
            "index": index, "text": text,
            "start_s": (round(start_s, 3)
                        if start_s is not None else None),
            "timing": timing, "source": source,
            "ok": is_second_beat(text)}
        if not second["ok"]:
            label = ("المقطع الثاني" if source == "timed_phrases"
                     else "الجملة الثانية")
            fail("second_beat",
                 "%s %s ليست ضربة ملموسة (رقم/اسم/مكان أو "
                 "سؤال جديد)%s: «%s»"
                 % (label, _start_label(start_s, timing),
                    " — خلفية/تمهيد" if is_preamble(text) else "",
                    text[:60]),
                 text=text, start_s=start_s, timing=timing,
                 source=source)
    elif not hook_second:
        fail("second_beat",
             "لا مقطع/جملة ثانية — الافتتاح بلا ضربة ثانية "
             "ملموسة (رقم/اسم/مكان أو سؤال جديد)")

    if first_preamble is None:
        for f in failures:
            if f["kind"] == "preamble":
                first_preamble = {
                    "index": None, "text": f["text"],
                    "start_s": f["start_s"],
                    "timing": f["timing"], "source": f["source"]}
                break
    return {
        "passed": not failures,
        "mode": mode,
        "window": window,
        "hook_clause": hook_clause,
        "hook_words": hook_words,
        "hook_max_words": HOOK_MAX_WORDS,
        "second_beat": second,
        "second_beat_text": second["text"] if second else None,
        "second_beat_start_s": (second["start_s"]
                                if second else None),
        "first_preamble": first_preamble,
        "first_preamble_text": (first_preamble["text"]
                                if first_preamble else None),
        "first_preamble_start_s": (first_preamble["start_s"]
                                   if first_preamble else None),
        "opening_units": opening_units,
        "failures": failures,
        "failure_messages": [f["message"] for f in failures],
    }


def format_opening_report(report):
    """سطر تقرير بوابة السكربت بالأزمنة/الجمل وحالة القياس."""
    if not report:
        return "بوابة السكربت قبل الإنتاج: لا تقرير"
    second = report.get("second_beat")
    if second:
        beat = "الثانية «%s» %s" % (
            second["text"][:50],
            _start_label(second["start_s"], second["timing"]))
    else:
        beat = "لا جملة/مقطع ثانٍ"
    preamble = report.get("first_preamble")
    if preamble:
        pre = "أول تمهيد «%s» %s" % (
            (preamble["text"] or "")[:50],
            _start_label(preamble["start_s"],
                         preamble["timing"]))
    else:
        pre = "لا تمهيد/خلفية في نافذة ما قبل 10ث"
    line = ("هوك %d كلمة «%s» / %s / %s / %s / %s"
            % (report.get("hook_words", 0),
               (report.get("hook_clause") or "")[:50],
               beat, pre, report.get("window") or "",
               "اجتازت البوابة" if report.get("passed")
               else "لم تجتز البوابة — لا تسجيل/تجميع قبل "
                    "الإصلاح"))
    if report.get("failure_messages"):
        line += " — " + "؛ ".join(report["failure_messages"])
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


# ─── المعضلة: محذوفة نهائيًا 2026-12-17 ───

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
    """محذوفة نهائيًا 2026-12-17 — ترجع فارغًا دائمًا مهما كان
    السؤال/الخياران، فلا سطح إنتاج يعيد إحياء الصيغة. تبقى
    الدالة لتوافق المستدعين القدامى فقط."""
    return ""


def dilemma_surfaces(question="", option_1=None, option_2=None,
                     platform="facebook"):
    """كل أسطح المعضلة فارغة لكل المنصات (فيسبوك/يوتيوب/تيك
    توك) بقرار الحذف النهائي 2026-12-17 — لا تراكب افتتاح،
    لا بطاقة نهاية، لا سطر كابشن، لا أول تعليق بالصيغة."""
    return {
        "formula": DILEMMA_FORMULA,
        "since": DILEMMA_FORMULA_SINCE,
        "opening_overlay_first_2s": "",
        "opening_overlay_zone": "below-picture",
        "end_card_last_2s": "",
        "caption_first_line": "",
        "first_comment_first_line": "",
    }
