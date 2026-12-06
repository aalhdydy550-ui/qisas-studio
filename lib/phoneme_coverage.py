#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""تحليل تغطية الفونيمات لنص تسجيل عربي — النمط 8 من مسح Mimvox.

المسح (``~/workspace/studio-work/mimvox-survey/REPORT-AR.md`` §الأنماط
بند 8): نص التسجيل يُحلَّل — أي أصوات اللغة يغطيها وأيها مفقود —
مع حكم (قصير جدًا / صفر-لقطة / قابل للتدريب / ممتاز)، لاختيار
نصوص تسجيل الراوي والتحقق منها قبل التسجيل.

بايثون خالص (المكتبة القياسية فقط، بلا اعتماديات جديدة)، من
الصفر — لا كود منقول من Mimvox ولا من أي مستودع ممسوح.

المخزون (الفصحى الحديثة، 34 فونيمًا):
- 28 صامتًا، منها الهمزة /ʔ/ (ء أ إ آ ؤ ئ) — الحروف: ب ت ث ج ح خ
  د ذ ر ز س ش ص ض ط ظ ع غ ف ق ك ل م ن هـ و ي + الهمزة.
- 6 حركات: 3 قصيرة (a َ / i ِ / u ُ) + 3 طويلة (aa / ii / uu).
  التنوين (ً ٍ ٌ) يُحسب حركة قصيرة + /n/.

التطبيع أولًا عبر ``lib.arabic_text.normalize_for_render`` (NFKC:
تحويل Presentation Forms إلى نص منطقي) ثم الفحص.

قواعد رسم الحروف إلى أصوات (موثّقة لأن العربية بلا تشكيل غامضة):
- الصوامت شبه حتمية من الحرف: رسم الحرف إلى صوته 1:1 في الفصحى
  (ب→/b/، ث→/θ/ …) — فتغطية الصوامت **مقاسة** لا مقدَّرة.
- الهمزة: ء أ إ ؤ ئ → /ʔ/؛ وآ → /ʔ/ + /aa/؛ وألف المدّة ٓ
  فوق ا → /ʔ/ + /aa/؛ والألف المجرّدة في أول الكلمة (همزة وصل
  مثل «ابن») تُحسب /ʔ/ (نطقها في بداية الكلام)؛ و«ال» التعريف
  ألفها صامتة؛ و«الله/اللهم» استثناء (ألفها همزة).
- الألف الطويلة: ا بعد حرف → /aa/، إلا: ألف «ال»، وألف آخر
  الكلمة بعد واو (ألف الفارقة في «قالوا»)، وألف التنوين بعد
  حرف منوّن بالفتح (كتابًا)، وألف الكلمات «هذا/هذه/هذان/هاتان/
  هؤلاء/ذلك/تلك/أولئك/مائة» (صامتة نطقًا). والألف المقصورة
  ى → /aa/ دائمًا.
- الواو/الياء صوتان أو حركتان طويلتان: مع التشكيل يُحسم بالحركة
  السابقة (ضمّة قبل واو → /uu/، كسرة قبل ياء → /ii/)؛ وبلا
  تشكيل: واو/ياء آخر الكلمة بعد صامت → /uu/ /ii/ (يدعو، في)،
  إلا «هو» (واوها /w/) و«أي» (ياؤها /j/)؛ وواو/ياء وسط الكلمة
  بلا تشكيل تُحسب صامتًا (/w/ /j/) وتُسجَّل الكلمة في
  ``ambiguous_long_vowels`` — فتغطية /uu/ و/ii/ حينها **حدّ
  أدنى** لا قياس كامل.
- الحركات القصيرة لا تُقاس إلا من التشكيل نفسه (َ ِ ُ)؛ ونص بلا
  تشكيل إطلاقًا تُبلَّغ حركاته القصيرة «غير مقاسة» لا «مفقودة».
- الشدّة تضاعف الصامت نطقًا ولا تضيف فونيمًا جديدًا؛ والسكون
  بلا حركة؛ والألف الخنجرية ٰ → /aa/.

عتبات الحكم (heuristics خاصة بالاستوديو، موثّقة هنا لا منقولة
من Mimvox — فالمسح لم ينشر عتباته):
- قصير جدًا: أقل من 10 كلمات عربية، أو تغطية صوامت < 50%.
- صفر-لقطة: تغطية صوامت 50%–<80% (يكفي مرجعًا قصيرًا لا تدريبًا).
- قابل للتدريب: تغطية صوامت 80%–<27/28.
- ممتاز: تغطية صوامت ≥ 27/28 **و** الحركات كاملة (مع التشكيل:
  الست كلها؛ وبلا تشكيل: الطويلة الثلاث مقاسة).

ما ليس هنا عمدًا: إدغام لام «ال» قبل الحروف الشمسية غير
ممثَّل (تُحسب اللام كما كُتبت)؛ وأصوات اللهجات (جيم مصرية
/g/، قاف /ʔ/ …) خارج مخزون الفصحى؛ والكلمات الشاذة النطق
(مائة، هذا…) مغطاة بقائمة صغيرة موثّقة أعلاه لا بقاموس كامل.
"""
import argparse
import json
import re
import sys
import unicodedata

from lib.arabic_text import normalize_for_render

__all__ = ["analyze", "INVENTORY", "main"]

# -- المخزون -------------------------------------------------------
# كل فونيم: (الرمز، الاسم العربي، النوع، الحرف/الحروف الدالة).
_CONSONANTS = [
    ("ʔ", "همزة", "ء أ إ آ ؤ ئ"),
    ("b", "باء", "ب"),
    ("t", "تاء", "ت"),
    ("θ", "ثاء", "ث"),
    ("dʒ", "جيم", "ج"),
    ("ħ", "حاء", "ح"),
    ("x", "خاء", "خ"),
    ("d", "دال", "د"),
    ("ð", "ذال", "ذ"),
    ("r", "راء", "ر"),
    ("z", "زاي", "ز"),
    ("s", "سين", "س"),
    ("ʃ", "شين", "ش"),
    ("sˤ", "صاد", "ص"),
    ("dˤ", "ضاد", "ض"),
    ("tˤ", "طاء", "ط"),
    ("ðˤ", "ظاء", "ظ"),
    ("ʕ", "عين", "ع"),
    ("ɣ", "غين", "غ"),
    ("f", "فاء", "ف"),
    ("q", "قاف", "ق"),
    ("k", "كاف", "ك"),
    ("l", "لام", "ل"),
    ("m", "ميم", "م"),
    ("n", "نون", "ن"),
    ("h", "هاء", "ه"),
    ("w", "واو", "و"),
    ("j", "ياء", "ي"),
]
_VOWELS = [
    ("a", "فتحة", "short"),
    ("i", "كسرة", "short"),
    ("u", "ضمّة", "short"),
    ("aa", "ألف مدّ", "long"),
    ("ii", "ياء مدّ", "long"),
    ("uu", "واو مدّ", "long"),
]

#: المخزون الكامل: رمز الفونيم → {"name", "kind", "graphemes"}.
INVENTORY = {}
for _sym, _name, _gr in _CONSONANTS:
    INVENTORY[_sym] = {"name": _name, "kind": "consonant",
                       "graphemes": _gr}
for _sym, _name, _lng in _VOWELS:
    INVENTORY[_sym] = {"name": _name, "kind": "vowel-" + _lng,
                       "graphemes": _gr}

#: حرف → صامت (الواو/الياء افتراضيًا صامتان؛ قواعد المدّ تغلبهما).
_LETTER_CONSONANT = {
    "ء": "ʔ", "أ": "ʔ", "إ": "ʔ", "ؤ": "ʔ", "ئ": "ʔ",
    "ب": "b", "ت": "t", "ث": "θ", "ج": "dʒ", "ح": "ħ",
    "خ": "x", "د": "d", "ذ": "ð", "ر": "r", "ز": "z",
    "س": "s", "ش": "ʃ", "ص": "sˤ", "ض": "dˤ", "ط": "tˤ",
    "ظ": "ðˤ", "ع": "ʕ", "غ": "ɣ", "ف": "f", "ق": "q",
    "ك": "k", "ل": "l", "م": "m", "ن": "n", "ه": "h",
    "و": "w", "ي": "j",
}

# -- التشكيل -------------------------------------------------------
_FATHA = "\u064e"
_KASRA = "\u0650"
_DAMMA = "\u064f"
_TANWIN_FATHA = "\u064b"
_TANWIN_KASRA = "\u064d"
_TANWIN_DAMMA = "\u064c"
_MADDA = "\u0653"
_DAGGER_ALIF = "\u0670"
_TATWEEL = "\u0640"
_DIACRITICS = frozenset(
    "\u064b\u064c\u064d\u064e\u064f\u0650\u0651\u0652"
    "\u0653\u0654\u0655\u0670\u0640")
_FSI = "\u2068"
_PDI = "\u2069"

#: كلمات ألفها صامتة نطقًا (بلا تشكيل) — قائمة صغيرة موثّقة.
_ALIF_SILENT_WORDS = frozenset([
    "هذا", "هذه", "هذان", "هاتان", "هؤلاء",
    "ذلك", "تلك", "أولئك", "مائة",
])
#: كلمات أولها «ال» لكن ألفها همزة لا أداة تعريف.
_ALIF_HAMZA_WORDS = frozenset(["الله", "اللهم"])

#: عتبات الحكم (heuristics الاستوديو — انظر docstring).
MIN_WORDS = 10
ZERO_SHOT_MIN = 0.50
TRAINABLE_MIN = 0.80
EXCELLENT_MIN_CONSONANTS = 27  # من 28

_VERDICTS = {
    "too_short": "قصير جدًا",
    "zero_shot": "صفر-لقطة",
    "trainable": "قابل للتدريب",
    "excellent": "ممتاز",
}

# كلمة عربية: حروف + تشكيل (بعد NFKC تختفي Presentation Forms).
_WORD_RE = re.compile(
    r"[\u0621-\u064a\u066e-\u06d3\u06fa-\u06ff"
    r"\u0750-\u077f\u08a0-\u08ff"
    r"\u064b-\u0652\u0653-\u0655\u0670\u0640]+")


def _parse_word(word):
    """حلّل كلمة إلى [(حرف، {تشكيله})] — التشكيل يلتصق بحرفه."""
    parsed = []
    for ch in word:
        if ch in _DIACRITICS or ch == _TATWEEL:
            if parsed:
                parsed[-1][1].add(ch)
            continue
        parsed.append([ch, set()])
    return [(ch, dia) for ch, dia in parsed]


def _bare(word):
    """كلمة مجرّدة من التشكيل والتطويل للمطابقة مع قوائم الألف."""
    return "".join(ch for ch in word
                   if ch not in _DIACRITICS and ch != _TATWEEL)


def _short_vowel(dia):
    """الحركة القصيرة في تشكيل حرف، أو None (تشمل التنوين)."""
    if _FATHA in dia or _TANWIN_FATHA in dia:
        return "a"
    if _KASRA in dia or _TANWIN_KASRA in dia:
        return "i"
    if _DAMMA in dia or _TANWIN_DAMMA in dia:
        return "u"
    return None


def _scan_word(parsed, bare_word, covered, variants, ambiguous,
               notes):
    """افحص كلمة محلَّلة وأضف فونيماتها إلى ``covered``.

    ``variants``: صور الهمزة المرئية. ``ambiguous``: كلمات فيها
    واو/ياء وسطية بلا تشكيل (مدّها المحتمل غير محسوم).
    """
    n = len(parsed)
    has_diacritics = any(dia for _ch, dia in parsed)
    for i, (ch, dia) in enumerate(parsed):
        prev_ch, prev_dia = parsed[i - 1] if i else (None, set())
        # -- الهمزة ومتغيراتها ----------------------------------
        if ch in ("ء", "أ", "إ", "ؤ", "ئ"):
            covered.add("ʔ")
            variants.add(ch)
            continue
        if ch == "آ":
            covered.add("ʔ")
            covered.add("aa")
            variants.add(ch)
            continue
        # -- الألف ----------------------------------------------
        if ch == "ا":
            if _MADDA in dia:
                covered.add("ʔ")
                covered.add("aa")
                variants.add("آ")
                continue
            if bare_word in _ALIF_SILENT_WORDS:
                continue
            if i == 0:
                if bare_word in _ALIF_HAMZA_WORDS:
                    covered.add("ʔ")
                    variants.add("ا")
                elif n > 1 and parsed[1][0] == "ل":
                    pass  # ألف «ال» صامتة
                else:
                    covered.add("ʔ")  # همزة وصل في أول الكلام
                    variants.add("ا")
                continue
            if i == n - 1 and prev_ch == "و":
                continue  # ألف الفارقة بعد الواو
            if _TANWIN_FATHA in prev_dia:
                continue  # ألف التنوين بعد المنوّن
            covered.add("aa")
            continue
        if ch == _DAGGER_ALIF:
            covered.add("aa")
            continue
        # -- الألف المقصورة --------------------------------------
        if ch == "ى":
            covered.add("aa")
            continue
        # -- الواو ----------------------------------------------
        if ch == "و":
            if _short_vowel(dia) is not None:
                covered.add("w")  # واو بحركتها الخاصة صامت
                continue
            if _short_vowel(prev_dia) == "u":
                covered.add("uu")
                continue
            if i == n - 1:
                if bare_word == "هو" or _short_vowel(prev_dia) == "a":
                    covered.add("w")
                else:
                    covered.add("uu")
                continue
            covered.add("w")
            if not has_diacritics:
                ambiguous.add(bare_word)
            continue
        # -- الياء ----------------------------------------------
        if ch == "ي":
            if _short_vowel(dia) is not None:
                covered.add("j")  # ياء بحركتها الخاصة صامت
                continue
            if _short_vowel(prev_dia) == "i":
                covered.add("ii")
                continue
            if i == n - 1:
                if prev_ch in ("ا", "أ", "إ", "آ"):
                    covered.add("j")  # «أي/رأي»: ياء بعد همزة /j/
                else:
                    covered.add("ii")
                continue
            covered.add("j")
            if not has_diacritics:
                ambiguous.add(bare_word)
            continue
        # -- باقي الحروف: صامت مباشر ----------------------------
        sym = _LETTER_CONSONANT.get(ch)
        if sym is not None:
            covered.add(sym)
    # -- الحركات القصيرة من التشكيل (أي حرف) --------------------
    for ch, dia in parsed:
        v = _short_vowel(dia)
        if v is not None:
            covered.add(v)
        if _TANWIN_FATHA in dia or _TANWIN_KASRA in dia \
                or _TANWIN_DAMMA in dia:
            covered.add("n")


def analyze(text):
    """حلّل نص تسجيل عربيًا وارجع تقرير تغطية الفونيمات.

    يرجع قاموسًا: ``covered`` (فونيمات مرئية)، ``missing``
    (فونيمات غائبة مع اسمها ونوعها)، ``consonants`` و``vowels``
    (أعداد ونسب)، ``hamza`` (هل ظهرت وصورها)، ``verdict``
    (too_short / zero_shot / trainable / excellent) مع
    ``verdict_ar``، و``notes`` (قيود القياس). نص فارغ أو بلا
    حروف عربية يرفع ValueError برسالة عربية.
    """
    if not isinstance(text, str) or not text.strip():
        raise ValueError("نص التسجيل فارغ")
    norm = normalize_for_render(text)
    norm = norm.replace(_FSI, "").replace(_PDI, "")
    words = _WORD_RE.findall(norm)
    if not words:
        raise ValueError("النص بلا حروف عربية")
    diacritized = bool(re.search(r"[\u064b-\u0652\u0670\u0653-\u0655]",
                                 norm))
    covered = set()
    variants = set()
    ambiguous = set()
    notes = []
    for word in words:
        _scan_word(_parse_word(word), _bare(word), covered, variants,
                   ambiguous, notes)
    consonant_syms = [s for s, _n, _g in _CONSONANTS]
    vowel_syms = [s for s, _n, _l in _VOWELS]
    covered_cons = [s for s in consonant_syms if s in covered]
    covered_vow = [s for s in vowel_syms if s in covered]
    missing_cons = [{"phoneme": s, "name": INVENTORY[s]["name"],
                     "kind": "consonant",
                     "graphemes": INVENTORY[s]["graphemes"]}
                    for s in consonant_syms if s not in covered]
    missing_vow = [{"phoneme": s, "name": INVENTORY[s]["name"],
                    "kind": "vowel",
                    "graphemes": INVENTORY[s]["graphemes"]}
                   for s in vowel_syms if s not in covered]
    cons_pct = len(covered_cons) / len(consonant_syms)
    # -- الحكم ----------------------------------------------------
    if len(words) < MIN_WORDS or cons_pct < ZERO_SHOT_MIN:
        verdict = "too_short"
    elif cons_pct < TRAINABLE_MIN:
        verdict = "zero_shot"
    elif len(covered_cons) < EXCELLENT_MIN_CONSONANTS:
        verdict = "trainable"
    else:
        long_ok = all(v in covered for v in ("aa", "ii", "uu"))
        short_ok = (all(v in covered for v in ("a", "i", "u"))
                    if diacritized else True)
        verdict = "excellent" if (long_ok and short_ok) \
            else "trainable"
    # -- ملاحظات القياس -------------------------------------------
    if not diacritized:
        notes.append(
            "النص بلا تشكيل: الحركات القصيرة (a/i/u) غير مقاسة "
            "لا مفقودة، وتغطية /uu/ و/ii/ حدّ أدنى (واو/ياء وسط "
            "الكلمة تُحسب صامتًا).")
    if ambiguous:
        notes.append(
            "كلمات فيها واو/ياء وسطية بلا تشكيل — مدّها المحتمل "
            "غير محسوم: %s" % "، ".join(sorted(ambiguous)[:10]))
    notes.append(
        "إدغام لام «ال» قبل الحروف الشمسية غير ممثَّل (اللام "
        "تُحسب كما كُتبت)؛ وأصوات اللهجات خارج مخزون الفصحى.")
    short_measured = diacritized
    return {
        "text_words": len(words),
        "diacritized": diacritized,
        "covered": sorted(covered),
        "missing": missing_cons + missing_vow,
        "missing_consonants": missing_cons,
        "missing_vowels": missing_vow if short_measured else
            [m for m in missing_vow if m["phoneme"] in ("aa", "ii", "uu")],
        "consonants": {"covered": len(covered_cons), "total": 28,
                       "pct": round(cons_pct, 3)},
        "vowels": {"covered": len(covered_vow), "total": 6,
                   "covered_list": covered_vow,
                   "measured": short_measured,
                   "pct": (round(len(covered_vow) / 6, 3)
                           if short_measured else None)},
        "hamza": {"covered": "ʔ" in covered,
                  "variants_seen": sorted(variants)},
        "ambiguous_long_vowels": sorted(ambiguous),
        "verdict": verdict,
        "verdict_ar": _VERDICTS[verdict],
        "notes": notes,
    }


def main(argv=None):
    """سطر الأوامر: --text TEXT أو --file PATH [--json].

    يطبع الحكم والتغطية؛ و--json يطبع التقرير كاملًا JSON.
    يرجع 0 عند النجاح، و2 عند نص فارغ/بلا عربية.
    """
    ap = argparse.ArgumentParser(
        description="تحليل تغطية الفونيمات لنص تسجيل عربي.")
    group = ap.add_mutually_exclusive_group(required=True)
    group.add_argument("--text", metavar="TEXT",
                       help="نص التسجيل مباشرة")
    group.add_argument("--file", metavar="PATH",
                       help="ملف نص التسجيل (UTF-8)")
    ap.add_argument("--json", action="store_true",
                    help="اطبع التقرير كاملًا JSON")
    args = ap.parse_args(argv)
    if args.file is not None:
        try:
            with open(args.file, encoding="utf-8") as f:
                text = f.read()
        except OSError as exc:
            print("تعذّر قراءة الملف: %s" % exc, file=sys.stderr)
            return 2
    else:
        text = args.text
    try:
        report = analyze(text)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0
    print("الحكم: %s" % report["verdict_ar"])
    print("الكلمات: %d — الصوامت: %d/28 (%.0f%%) — الحركات: %s"
          % (report["text_words"],
             report["consonants"]["covered"],
             report["consonants"]["pct"] * 100,
             ("%d/6" % report["vowels"]["covered"])
             if report["vowels"]["measured"]
             else "غير مقاسة (بلا تشكيل)"))
    if report["missing_consonants"]:
        print("صوامت مفقودة: %s"
              % "، ".join("%s (%s)" % (m["graphemes"], m["phoneme"])
                          for m in report["missing_consonants"]))
    if report["missing_vowels"]:
        print("حركات مفقودة: %s"
              % "، ".join("%s (%s)" % (m["name"], m["phoneme"])
                          for m in report["missing_vowels"]))
    for note in report["notes"]:
        print("ملاحظة: %s" % note)
    return 0


if __name__ == "__main__":
    sys.exit(main())
