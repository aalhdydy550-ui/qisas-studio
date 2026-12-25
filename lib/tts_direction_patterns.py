#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""أنماط ريل صوت Gemini بالعامية — 2026-12-25، من الصفر.

الريل (24 ديسمبر 2026، صفحة «كل يوم معلومه جديده»)
يروّج Google AI Studio Generate Speech صوتًا بشريًا
«مجاني تمام بدون اي ليمت» بثلاث حيل: خانة توجيه
الأسلوب (شخصية المتكلم والعامية القاهرية والوقفات)،
تشكيل خفيف على الكلمات الملتبسة وكتابة المصطلحات
الأجنبية بحروف عربية، واختيار صوت قوي ورفع السرعة
إلى 1.05، والبرومت والرابط «في أول تعليق» مع طلب
حفظ ومتابعة. التعليقات المقروءة أغلبها طلبات
«الرابط» ورابط الأداة نشره معلّق لاحقًا؛ البرومت
الموعود لم يظهر في التعليقات المقروءة.

التحقق 25 ديسمبر 2026: الأداة حقيقية
(aistudio.google.com/generate-speech)، العربية
المصرية ar-EG ضمن اللغات المدعومة، توجيه الأسلوب
حقل منفصل عن نص الكلام، والأصوات الجاهزة منها
Charon وPuck وEnceladus. لكن «بلا أي حد» غير
صحيحة: المجاني داخل حدود حساب/مشروع يومية، وعلى
المستوى المجاني قد تُستخدم النصوص المرسلة لتحسين
المنتج ويراجعها بشر، والمخرجات تحمل علامة SynthID
غير المسموعة فهي صوت ذكاء اصطناعي قابل للتعرف.
رفع سرعة 1.05 كتحكم مستقل «لم أتحقق» منه.

قاعدة الصوت عندنا لا تتغير: الراوي عمر محسن
الأصلي المطابق للنص حرفيًا دائمًا، ولا بديل TTS
في الخط اليومي إلا استثناء صريح لمرة واحدة. لذلك
المفيد هنا ليس الصوت المولّد بل انضباط التوجيه:
ورقة توجيه منفصلة عن السكربت المجمّد (تصلح لجلسة
تسجيل عمر نفسها)، مساعدة نطق بالتشكيل الخفيف
والنقحرة لا تمس النص المجمّد ولا الكابشن، اختبار
أصعب الجمل أولًا، تقسيم مقاطع بصوت وأسلوب ثابتين
لأي تجربة مشروعة، وبوابة فشل مغلق تمنع استبدال
عمر وتمنع إرسال سكربت غير منشور لمستوى مجاني
يُستخدم للتدريب والمراجعة البشرية. لا تسجيل في
خدمة باسمه ولا دفع ولا نسخ برومت أحد.
"""

import hashlib
import math

CHECKED = "2026-12-25"

REJECTED = [
    "استبدال تسجيل عمر الأصلي بصوت مولّد في الخط اليومي",
    "تقديم صوت مولّد على أنه تسجيل بشري أو صوت عمر",
    "إرسال سكربت غير منشور لمستوى مجاني يُستخدم للتدريب",
    "ادعاء مجاني بلا أي حد",
    "حفظ/متابعة/تعليق طُعمًا لاستلام برومت",
    "تسجيل أو دخول خدمة باسمه أو دفع مبلغ بلا موافقة",
]

_DIALECTS = ("cairo", "egyptian", "msa")
_PACES = ("slow", "medium", "fast", "slightly_fast")


def _text(value, name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("%s نص مطلوب" % name)
    return value.strip()


def directing_sheet(persona, dialect="cairo", pace="slightly_fast",
                    emotion="", pauses="short"):
    """ورقة توجيه منفصلة عن نص الكلام: شخصية ولهجة
    وإيقاع ووقفات. التوجيه لا يدخل السكربت المجمّد
    أبدًا حتى لا يُقرأ ولا يكسر المطابقة الحرفية."""
    persona = _text(persona, "شخصية المتكلم")
    if dialect not in _DIALECTS:
        raise ValueError("لهجة غير معروفة: %s" % dialect)
    if pace not in _PACES:
        raise ValueError("إيقاع غير معروف: %s" % pace)
    if pauses not in ("short", "medium", "long"):
        raise ValueError("وقفات غير معروفة: %s" % pauses)
    return {"persona": persona, "dialect": dialect,
            "pace": pace, "emotion": str(emotion or "").strip(),
            "pauses": pauses, "separate_from_script": True,
            "rule_ar": ("التوجيه ورقة منفصلة؛ السكربت "
                        "المجمّد يبقى حرفيًا كما هو")}


def pronunciation_aid(script, diacritics=None,
                      transliterations=None):
    """مساعدة نطق للقراءة فقط: تشكيل خفيف على كلمات
    ملتبسة ونقحرة مصطلحات أجنبية بحروف عربية في نسخة
    مساعدة، والنص المجمّد لا يتغير ولا يدخل الكابشن."""
    script = _text(script, "السكربت")
    aid = script
    applied = []
    for word, marked in (diacritics or {}).items():
        word = _text(word, "كلمة ملتبسة")
        marked = _text(marked, "تشكيل")
        if word in aid:
            aid = aid.replace(word, marked)
            applied.append(word)
    for term, arabic in (transliterations or {}).items():
        term = _text(term, "مصطلح أجنبي")
        arabic = _text(arabic, "نقحرة")
        if term in aid:
            aid = aid.replace(term, arabic)
            applied.append(term)
    return {"frozen_script": script,
            "frozen_sha256": hashlib.sha256(
                script.encode("utf-8")).hexdigest(),
            "reading_aid": aid, "applied": applied,
            "aid_for_caption": False,
            "rule_ar": ("المساعدة للقراءة/التسجيل فقط؛ "
                        "الكابشن من السكربت المجمّد حرفيًا")}


def hardest_first(sentences):
    """اختبار أصعب الجمل أولًا قبل أي تجربة صوت:
    الأطول والأكثر أرقامًا وأسماء تُجرَّب قبل الالتزام
    بصوت أو أسلوب، فالفشل يظهر في دقيقة لا في عمل كامل."""
    if not isinstance(sentences, (list, tuple)) or not sentences:
        raise ValueError("جمل مطلوبة")
    scored = []
    for s in sentences:
        s = _text(s, "جملة")
        digits = sum(ch.isdigit() for ch in s)
        scored.append((len(s) + 20 * digits, s))
    scored.sort(key=lambda item: -item[0])
    return {"test_order": [s for _, s in scored],
            "first": scored[0][1]}


def section_plan(total_seconds, voice, style,
                 section_seconds=60):
    """تقسيم أي توليد مشروع مقاطعَ قصيرة بصوت وأسلوب
    ثابتين حرفيًا عبر المقاطع؛ تغيير الصوت أو الأسلوب
    في المنتصف يكسر الاتساق فيُرفض."""
    if type(total_seconds) not in (int, float) \
            or not math.isfinite(total_seconds) \
            or total_seconds <= 0:
        raise ValueError("مدة موجبة مطلوبة")
    voice = _text(voice, "الصوت")
    style = _text(style, "الأسلوب")
    if type(section_seconds) not in (int, float) \
            or section_seconds <= 0 or section_seconds > 120:
        raise ValueError("مقطع بين 1 و120 ثانية")
    count = math.ceil(total_seconds / section_seconds)
    return {"sections": count, "voice": voice,
            "style": style, "fixed_across_sections": True}


def tts_use_gate(purpose, omar_recording=False,
                 explicit_exception=False, publish=False,
                 confidential=False, free_tier=True,
                 presented_as_human=False):
    """بوابة استخدام صوت مولّد، فشل مغلق: نشر يومي
    بلا تسجيل عمر وبلا استثناء صريح لمرة واحدة مرفوض،
    سكربت سري على مستوى مجاني يُستخدم للتدريب مرفوض،
    وتقديم المولّد بشريًا مرفوض دائمًا. المسموح تجربة
    غير منشورة أو استثناء صريح مع إفصاح صوت اصطناعي."""
    purpose = _text(purpose, "الغرض")
    reasons = []
    if presented_as_human:
        reasons.append("صوت مولّد لا يُقدَّم بشريًا أبدًا")
    if publish and not omar_recording \
            and not explicit_exception:
        reasons.append(
            "نشر بلا تسجيل عمر وبلا استثناء صريح لمرة واحدة")
    if confidential and free_tier:
        reasons.append(
            "سكربت غير منشور على مستوى مجاني قد يُستخدم "
            "للتدريب ويراجعه بشر")
    return {"allowed": not reasons, "purpose": purpose,
            "reasons_ar": reasons,
            "disclosure_ar": ("إفصاح صوت اصطناعي واجب عند "
                              "أي نشر باستثناء صريح")}


def free_claim_audit(claim):
    """ادعاء «مجاني بلا حد» يُرفض: المجاني داخل حدود
    حساب يومية، والسعر صفر لا يعني حدًا صفرًا."""
    claim = _text(claim, "الادعاء")
    unlimited = any(w in claim for w in
                    ("بلا حد", "بدون حد", "unlimited",
                     "no limit", "اي ليمت", "أي ليمت"))
    return {"claim": claim, "unlimited_claimed": unlimited,
            "accepted": not unlimited,
            "rule_ar": ("المجاني داخل حدود يومية؛ "
                        "«بلا أي حد» ادعاء مرفوض")}


def plan_tts_direction_patterns(cfg=None):
    """خطة الجولة: بوابات وتوجيه فقط، بلا شبكة ولا
    دفع ولا توليد صوت ولا بديل عن عمر."""
    return {"paid": False, "network": False,
            "checked": CHECKED,
            "detail_ar": ("ورقة توجيه منفصلة عن السكربت "
                          "المجمّد ومساعدة نطق لا تمس "
                          "الكابشن واختبار أصعب الجمل "
                          "أولًا وبوابة تمنع استبدال عمر "
                          "وإرسال سكربت سري لمستوى مجاني؛ "
                          "الصوت عمر الأصلي دائمًا"),
            "rejected": list(REJECTED),
            "gates": ["directing_sheet", "pronunciation_aid",
                      "hardest_first", "section_plan",
                      "tts_use_gate", "free_claim_audit"],
            "voice_rule_ar": ("الراوي عمر محسن الأصلي "
                              "المطابق حرفيًا؛ لا TTS في "
                              "الخط اليومي إلا استثناء "
                              "صريح لمرة واحدة مع إفصاح")}
