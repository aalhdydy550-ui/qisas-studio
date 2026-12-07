#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""فحص امتثال كابشن فيسبوك — `studio.py publish` (فحص مسبق).

يطبّق قواعد مهارة facebook_caption_compliance_check ككود:

- تُرفض أي جملة تجعل الجزء التالي مشروطًا بالمتابعة أو التعليق
  (أو بأي تفاعل/مكافأة)، أو تحجب الجزء التالي كعقاب.
- تُسمح الدعوة اللطيفة المرتبطة بوقت معلن فقط («الجزء الثاني
  بكرة 8:30 مساءً — اعمل متابعة عشان يوصلك أول ما ينزل») لأن الجزء
  سينشر في وقته سواء تابع القارئ أم لا.
- يُسمح سطر «عندك قصة حصلتلك؟ ابعتها في رسائل الصفحة…» (طلب
  القصة عبر الرسائل لا التعليقات).
- الإصلاح: استبدال الجملة المحظورة بالدعوة اللطيفة (أو بسطر طلب
  القصة)؛ وإن كانت الجملة المحظورة في الهوك نفسه (أول سطر) فلا
  إصلاح تلقائي — يجب إعادة كتابة الكابشن كاملًا.

فحوصات جولة الأنماط (v0.1.68) — تحذيرات فقط، لا رفض:

- `check_sync_fields`: بعد توليد الصوت، أي `atWord` أو
  `impactWord` أو عنصر قائمة لا يُنطق في المشهد يطبع WARNING
  باسمه واسم المشهد (ai-shorts §6.2).
- `check_caption_chunks`: تقطيع الكابشن بالمعنى — القطعة 1–3
  كلمات، تُكسر عند الترقيم وقبل بدء عبارة، ولا تنتهي أبدًا
  بكلمة وظيفية (حرف جر أو «أنْ/ما») أو بمضاف بلا مضاف إليه
  (نص مشكّل فقط)، والوقت والرقم+وحدته يبقيان معًا
  (story-video §6.7).
"""
import re
import sys

from lib.caption_timing import normalize_word

# كلمات وظيفية عربية (بصيغتها المطبّعة: أ/إ/آ→ا، ة→ه) لا تنتهي
# بها قطعة كابشن أبدًا — نمط story-video §6.7. تشمل حروف الجر
# (في/من/على/إلى/عن/مع/بين/حتى/منذ/لدى) وأدوات الربط والنفي
# والاستفهام (أنْ/إنْ/ما/لا/لم/لن/قد/هل/بل/أو/ثم/كل/غير/
# سوى/إلا/إذا/لو/كي). القائمة مطبّعة لتطابق مخرجات
# normalize_word (التشكيل مجرّد أصلًا).
_CHUNK_FUNCTION_WORDS = frozenset([
    "في", "من", "علي", "الي", "عن", "مع", "او", "ثم", "ان",
    "لا", "ما", "كل", "هل", "بل", "قد", "لم", "لن", "بين",
    "حتي", "منذ", "لدي", "غير", "سوي", "الا", "اذا", "لو",
    "كي",
])

# علامات ترقيم تُكسر عندها القطعة (وما بعدها عبارة جديدة).
_CHUNK_BREAK_PUNCT = "،؛؟.!…"
# كلمة وظيفية في نهاية قطعة، أو قطعة بطول خارج 1–3، أو
# كسر عند ترقيم، أو وقت/رقم+وحدة منقسمان — كلها تحذيرات
# (لا رفض): التوقيت المقاس مرجع، والتقطيع قاعدة جودة.
_CHUNK_MAX_WORDS = 3

# وحدات شائعة بعد الرقم (للتحقق أن الرقم ووحدته في قطعة
# واحدة): أي كلمة بعد رقم مباشرة تُعامل وحدةً له — القاعدة
# لا تحتاج قائمة وحدات، بل أن الرقم لا ينفصل عما يليه.
_CLOCK_RE = re.compile(r"^\d{1,2}:\d{2}$")
_NUMBER_RE = re.compile(r"^[0-9٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹]+$")
_PERIOD_WORDS = frozenset(["م", "ص", "مساءً", "صباحًا", "مساء",
                           "صباح", "PM", "AM"])


def _warn_sync(field, value, scene):
    """اطبع تحذير حقل مزامنة يتيم (WARNING باسمه واسم المشهد)."""
    print("WARNING: حقل المزامنة «%s» («%s») لا يُنطق في المشهد "
          "«%s» — التراكب المرتبط به لن يظهر أبدًا."
          % (field, value, scene or "؟"), file=sys.stderr)


def _norm_words(text):
    """كلمات نص مطبّعة للمطابقة (تجريد تشكيل وتوحيد أشكال)."""
    return [normalize_word(w) for w in (text or "").split()]


def _spoken_contains(spoken_norm, value_norm):
    """هل تُنطق قيمة (كلمة أو عبارة) ضمن الكلمات المنطوقة
    المطبّعة — كلمة مفردة بالعضوية، وعبارة بتتابع متصل؟"""
    if not value_norm or any(not w for w in value_norm):
        return False
    if len(value_norm) == 1:
        return value_norm[0] in spoken_norm
    n = len(value_norm)
    return any(spoken_norm[i:i + n] == value_norm
               for i in range(len(spoken_norm) - n + 1))


def check_sync_fields(spoken_words, sync_fields, scene=""):
    """تحقق دلالي لحقول المزامنة بعد توليد الصوت (ai-shorts §6.2).

    spoken_words: كلمات منطوقة في المشهد فعلًا (قيم "word" من
    captions.json / توقيتات الكلمات المقاسة — عربية مشكّلة
    أو بلا تشكيل، المطابقة مجرّدة من التشكيل).
    sync_fields: قاموس {"atWord": "...", "impactWord": "...",
    "list": [...]} أو قائمة [{"field", "name", "value"}].
    scene: اسم المشهد للتحذير.

    كل حقل لا يُنطق يطبع WARNING باسمه واسم المشهد ويرجع في
    قائمة تحذيرات [{"field", "name", "value", "scene",
    "detail"}]؛ والقائمة الفارغة تعني كل الحقول منطوقة.
    """
    if isinstance(sync_fields, dict):
        fields = []
        for key in ("atWord", "impactWord"):
            if sync_fields.get(key):
                fields.append({"field": key,
                               "name": key,
                               "value": sync_fields[key]})
        for item in sync_fields.get("list") or []:
            fields.append({"field": "list",
                           "name": "list",
                           "value": item})
    else:
        fields = list(sync_fields or [])
    spoken_norm = [normalize_word(w) for w in (spoken_words or [])]
    warnings = []
    for f in fields:
        field = f.get("field", "")
        value = f.get("value", "")
        name = f.get("name") or field
        if not _spoken_contains(spoken_norm, _norm_words(value)):
            _warn_sync(field, value, scene)
            warnings.append({
                "field": field, "name": name, "value": value,
                "scene": scene,
                "detail": ("حقل المزامنة «%s» («%s») لا يُنطق في "
                           "المشهد «%s»" % (field, value, scene)),
            })
    return warnings


def _chunk_words(chunk):
    """كلمات قطعة (نص أو قائمة كلمات)."""
    if isinstance(chunk, str):
        return chunk.split()
    return list(chunk or [])


def _strip_chunk_punct(word):
    return (word or "").strip(_CHUNK_BREAK_PUNCT).strip()


def _ends_with_mudaf(words, next_word):
    """هل تنتهي القطعة بمضاف بلا مضاف إليه؟ (نص مشكّل فقط):
    آخر كلمة بضمة/تنوين ضم (ُ/ٌ) والتالية بكسر/تنوين كسر
    (ِ/ٍ) — «بيتُ الرجلِ» منقسمة. بلا تشكيل لا يُكشف المضاف
    فيُترك بلا تحذير (موثّق في تقرير الجولة)."""
    if not words or not next_word:
        return False
    last = words[-1]
    return (last.endswith("ُ") or last.endswith("ٌ")) and (
        next_word.endswith("ِ") or next_word.endswith("ٍ"))


def check_caption_chunks(chunks):
    """فحص تقطيع الكابشن بالمعنى (story-video §6.7) — تحذيرات
    فقط، لا رفض.

    chunks: قائمة قطع، كل قطعة نص أو قائمة كلمات بالترتيب.

    القواعد: القطعة 1–3 كلمات؛ تُكسر عند الترقيم وقبل بدء
    عبارة؛ لا تنتهي أبدًا بكلمة وظيفية (حرف جر أو «أنْ/ما»
    أو نحوهما) ولا بمضاف بلا مضاف إليه (نص مشكّل فقط)؛
    والوقت («11:58 م») والرقم ووحدته يبقيان معًا في قطعة
    واحدة. يرجع قائمة تحذيرات [{"chunk", "rule", "detail"}].
    """
    chunk_words = [_chunk_words(c) for c in (chunks or [])]
    warnings = []
    for ci, words in enumerate(chunk_words):
        label = " ".join(words)
        if not words:
            warnings.append({"chunk": label, "rule": "empty_chunk",
                             "detail": "قطعة فارغة (بلا كلمات)"})
            continue
        if len(words) > _CHUNK_MAX_WORDS:
            warnings.append({
                "chunk": label, "rule": "chunk_too_long",
                "detail": "القطعة %d كلمات (الحد 1–3) — قسّمها "
                          "عند الترقيم أو قبل بدء عبارة"
                          % len(words)})
        # ترقيم داخل القطعة (لا في نهايتها) = كان يجب الكسر عنده.
        joined = " ".join(words)
        inner = joined.rstrip(_CHUNK_BREAK_PUNCT)
        if any(p in inner for p in _CHUNK_BREAK_PUNCT):
            warnings.append({
                "chunk": label, "rule": "break_at_punct",
                "detail": "القطعة تحوي ترقيمًا في وسطها — اكسرها "
                          "عند الترقيم"})
        last = _strip_chunk_punct(words[-1])
        if normalize_word(last) in _CHUNK_FUNCTION_WORDS:
            warnings.append({
                "chunk": label, "rule": "ends_with_function_word",
                "detail": "القطعة تنتهي بالكلمة الوظيفية «%s» — "
                          "انقلها إلى القطعة التالية مع ما بعدها"
                          % last})
        next_word = None
        if ci + 1 < len(chunk_words) and chunk_words[ci + 1]:
            next_word = chunk_words[ci + 1][0]
        if _ends_with_mudaf(words, next_word):
            warnings.append({
                "chunk": label, "rule": "ends_with_mudaf",
                "detail": "القطعة تنتهي بمضاف («%s») بلا مضاف "
                          "إليه — انقل المضاف إليه إلى القطعة "
                          "نفسها" % words[-1]})
        # وقت أو رقم+وحدة منقسمان عبر حدود القطع.
        if next_word is not None:
            first = _strip_chunk_punct(words[-1])
            nxt = _strip_chunk_punct(next_word)
            if _CLOCK_RE.match(first) and nxt in _PERIOD_WORDS:
                warnings.append({
                    "chunk": label, "rule": "time_split",
                    "detail": "الوقت «%s %s» منقسم على قطعتين — "
                              "أبقِ الوقت وفترته معًا"
                              % (first, nxt)})
            elif _NUMBER_RE.match(first):
                warnings.append({
                    "chunk": label, "rule": "number_unit_split",
                    "detail": "الرقم «%s» منفصل عن وحدته «%s» — "
                              "أبقِ الرقم ووحدته في قطعة واحدة"
                              % (first, nxt)})
    return warnings
# كل مشكلة تحمل معرّفًا ثابتًا وخطورة ورسالة إصلاح.
# الفئة ← (المعرّف، الخطورة)؛ ورسالة الإصلاح تعتمد على
# موضع الجملة: في الهوك (أول سطر) لا إصلاح تلقائي — إعادة
# كتابة كاملة؛ وخارجه يُستبدل بالبديل المعتمد.
_CAPTION_ISSUE_META = {
    "next_part": ("CAP-NEXT-001", "high"),
    "story": ("CAP-STORY-001", "high"),
}

_FIX_IN_HOOK = ("الجملة المحظورة في الهوك (أول سطر) — أعد كتابة "
                "الكابشن كاملًا؛ لا إصلاح تلقائي للهوك.")
_FIX_NEXT_PART = ("استبدل الجملة بالدعوة اللطيفة المعتمدة: «الجزء "
                  "الثاني بكرة 8:30 مساءً — اعمل متابعة عشان يوصلك "
                  "أول ما ينزل» (أو بوقت الجزء المعلن).")
_FIX_STORY = ("استبدل الجملة بسطر طلب القصة المعتمد: «عندك قصة "
              "حصلتلك؟ ابعتها في رسائل الصفحة وهنحكيها باسمك أو "
              "بدون اسم.»")


def _issue_fix(category, in_hook):
    """رسالة إصلاح مشكلة كابشن حسب فئتها وموضعها."""
    if in_hook:
        return _FIX_IN_HOOK
    if category == "story":
        return _FIX_STORY
    return _FIX_NEXT_PART

APPROVED_STORY_LINE = ("عندك قصة حصلتلك؟ ابعتها في رسائل الصفحة "
                       "وهنحكيها باسمك أو بدون اسم.")
DEFAULT_NEXT_PART_TIME = "بكرة 8:30 مساءً"

_TIME_RE = re.compile(r"بكرة|غدًا|غدا|غداً|مساء|الساعة|الساعه")
_FOLLOW_RE = re.compile(r"متابعة|فولو|follow|تابع|تابعونا|تابعنا")
_PART_RE = re.compile(r"الجزء")
_COMMENT_RE = re.compile(r"التعليقات|تعليق|كومنت|comment")
_COND_RE = re.compile(r"(لو|إذا|اذا)\s+"
                      r"(عايز|عاوز|تبغى|تريد|بدك|حابب|حابة|نفسك|عاوزين)")
_WRITE_COMMENT_RE = re.compile(r"اكتب|علّق|علق|كومنت")
_WITHHOLD_RE = re.compile(r"مش\s+هينزل|لن\s+ينزل|ما\s+هينزل|"
                          r"لن\s+يُنشر|لن\s+ينشر")
_ENGAGE_RE = re.compile(r"لايك|شارك|شير|share")
_REWARD_RE = re.compile(r"تكسب|هدية|جائزة|مقابل|تربح")
_SEND_STORY_RE = re.compile(r"ابعت|أرسل|ارسل|اكتب")


def approved_invite(next_part_time=DEFAULT_NEXT_PART_TIME):
    """الدعوة اللطيفة المعتمدة لجزء تالٍ بوقت معلن."""
    return ("الجزء الثاني %s — اعمل متابعة عشان يوصلك أول ما ينزل"
            % next_part_time)


def split_sentences(text):
    """قسّم نصًا إلى جمل (على الأسطر وعلامات . ! ؟)."""
    out = []
    for line in (text or "").splitlines():
        for piece in re.split(r"(?<=[.!؟])\s*", line):
            piece = piece.strip()
            if piece:
                out.append(piece)
    return out


def sentence_issue(sentence):
    """افحص جملة واحدة. يرجع (الفئة، السبب) أو None إن سليمة.

    الفئة "next_part" لجملة تجعل الجزء التالي مشروطًا، و"story"
    لطلب قصة مشروط بالتعليق.
    """
    s = sentence or ""
    if not s.strip():
        return None
    # الدعوة اللطيفة المسموحة: وقت معلن + متابعة + يوصلك.
    if (_TIME_RE.search(s) and _FOLLOW_RE.search(s)
            and ("يوصلك" in s or "هيوصلك" in s)):
        return None
    # سطر طلب القصة المعتمد (عبر رسائل الصفحة).
    if "رسائل الصفحة" in s:
        return None
    if _COND_RE.search(s) and _PART_RE.search(s):
        return ("next_part",
                "الجزء التالي مشروط بالمتابعة أو التعليق")
    if _FOLLOW_RE.search(s) and "عشان" in s and _PART_RE.search(s):
        return ("next_part",
                "المتابعة مشروطة لاستلام الجزء التالي")
    if (_WRITE_COMMENT_RE.search(s) and _COMMENT_RE.search(s)
            and _PART_RE.search(s)):
        return ("next_part",
                "التعليق مشروط لاستلام الجزء التالي")
    if _FOLLOW_RE.search(s) and _WRITE_COMMENT_RE.search(s):
        return ("next_part",
                "المتابعة والتعليق مشروطان للجزء التالي")
    if _PART_RE.search(s) and _WITHHOLD_RE.search(s):
        return ("next_part", "حجب الجزء التالي كعقاب")
    if (_ENGAGE_RE.search(s) and "عشان" in s
            and (_PART_RE.search(s) or "القصة" in s)):
        return ("next_part",
                "التفاعل مشروط لاستلام الجزء التالي")
    if _FOLLOW_RE.search(s) and _REWARD_RE.search(s):
        return ("next_part", "المتابعة مشروطة بمكافأة")
    if (_SEND_STORY_RE.search(s) and "قصت" in s
            and _COMMENT_RE.search(s)):
        return ("story", "طلب القصة مشروط بالتعليق")
    return None


def find_issues(caption):
    """كل الجمل المحظورة في الكابشن مع سبب كل منها.

    يرجع قائمة {"sentence", "reason", "category", "in_hook",
    "id", "severity", "fix"} — in_hook صحيحة إن كانت الجملة
    في أول سطر غير فارغ (الهوك)؛ و"id" معرّف ثابت للفئة،
    و"severity" خطورتها، و"fix" رسالة إصلاح تقول ما الخطأ
    وكيف يُصلَح (الحقول الأربعة الأولى دون تغيير).
    """
    lines = [ln for ln in (caption or "").splitlines() if ln.strip()]
    hook_line = lines[0] if lines else ""
    issues = []
    for line in (caption or "").splitlines():
        for sentence in split_sentences(line):
            found = sentence_issue(sentence)
            if found:
                category, reason = found
                in_hook = line.strip() == hook_line.strip()
                fid, severity = _CAPTION_ISSUE_META[category]
                issues.append({"sentence": sentence,
                               "reason": reason,
                               "category": category,
                               "in_hook": in_hook,
                               "id": fid,
                               "severity": severity,
                               "fix": _issue_fix(category, in_hook)})
    return issues


def fix_caption(caption, next_part_time=DEFAULT_NEXT_PART_TIME):
    """استبدل الجمل المحظورة بالبدائل المعتمدة.

    يرجع الكابشن المصحح، أو None إن كانت جملة محظورة في الهوك
    نفسه (فيُعاد كتابة الكابشن كاملًا بدل الإصلاح الجزئي).
    """
    lines = (caption or "").splitlines()
    first = next((ln for ln in lines if ln.strip()), "")
    fixed_lines = []
    for line in lines:
        sentences = split_sentences(line)
        if not sentences:
            fixed_lines.append(line)
            continue
        fixed_parts = []
        for sentence in sentences:
            found = sentence_issue(sentence)
            if not found:
                fixed_parts.append(sentence)
                continue
            if line.strip() == first.strip():
                return None
            category, _reason = found
            if category == "story":
                fixed_parts.append(APPROVED_STORY_LINE)
            else:
                fixed_parts.append(
                    approved_invite(next_part_time))
        fixed_lines.append(" ".join(fixed_parts))
    return "\n".join(fixed_lines)


def check_caption(caption, next_part_time=DEFAULT_NEXT_PART_TIME):
    """افحص كابشنًا كاملًا.

    يرجع {"ok", "issues", "fixed"} — fixed هو الكابشن المصحح
    (أو None إن لزم إعادة كتابة كاملة أو لا مشاكل أصلًا).
    """
    issues = find_issues(caption)
    if not issues:
        return {"ok": True, "issues": [], "fixed": None}
    return {"ok": False, "issues": issues,
            "fixed": fix_caption(caption, next_part_time)}
