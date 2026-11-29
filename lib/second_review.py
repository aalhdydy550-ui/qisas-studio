#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""مراجعة فصل بنموذج ثانٍ في جولة واحدة — جولة Ibrahim (v0.1.67، T8).

فوق `generate()` من `lib/model_router.py` (قراءة فقط — بلا تعديل
فيها). القواعد الثابتة من عقد T8:

- جولة واحدة فقط: استدعاء توليد واحد للمراجع، بلا جولات إصلاح
  ولا إعادة محاولة داخل هذه الوحدة.
- المراجع هو **المزود الآخر**: المكتوب بـGemini يراجعه Ernie
  والعكس (والمكتوب بـLite يراجعه Ernie). تمرير مراجع يساوي
  الكاتب خطأ عربي — المراجعة الذاتية ليست مراجعة.
- الحكم واحد من ثلاثة فقط: `اقبل` / `ارفض بدليل` / `أجّل` —
  والدليل مربوط دائمًا عند الرفض؛ فإن جاء رفض بلا دليل
  يُخفَّض الحكم إلى `أجّل` مع التنبيه على ذلك، فلا يخرج رفض
  بلا دليل من هذه الوحدة أبدًا.
- الاستهلاك من ميزانية المزودين معًا: الكتابة استهلكت ميزانية
  الكاتب أصلًا، والمراجعة تستهلك ميزانية المراجع عبر
  `generate()` — بلا تجاوز للميزانيات (تفحص الحصة المتبقية
  للمراجع قبل الاستدعاء، وعند 429 تتوقف بلا مزود ثانٍ كما في
  عقد T2، لأن `generate()` نفسها هي من يوقف).
- تعمل فقط باستدعاء صريح، أبدًا في كرونات (تستهلك حصة).

لا تفتح هذه الوحدة أي اتصال شبكة بنفسها — الإرسال عبر
`generate()` فقط. وفي الاختبارات يُحقن توليد وهمي عبر
`generate_fn` (بلا شبكة حقيقية).
"""
import re

from lib import model_router as mr

__all__ = ["OTHER_PROVIDER", "VERDICTS", "SecondReviewError",
           "review_once", "parse_verdict"]

# المراجع هو المزود الآخر — الخريطة الوحيدة هنا.
OTHER_PROVIDER = {
    "gemini": "ernie",
    "ernie": "gemini",
    "gemini-lite": "ernie",
}

VERDICTS = ("اقبل", "ارفض بدليل", "أجّل")

# حروف التشكيل والتطويل تُحذف قبل مطابقة الحكم.
_DIACRITICS = re.compile(r"[\u064b-\u0652\u0640]")


class SecondReviewError(Exception):
    """خطأ المراجعة الثانية — رسالته عربية دائمًا."""


def _normalize(text):
    """طبّع نصًا لمطابقة الحكم (بلا تشكيل وبلا تطويل)."""
    text = _DIACRITICS.sub("", text or "")
    return text.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا")


def _verdict_line(text):
    """سطر الحكم أولًا إن وُجد، وإلا النص كاملًا."""
    for line in (text or "").splitlines():
        if "الحكم" in line:
            return line
    return text or ""


def _extract_evidence(text):
    """استخرج الدليل بعد علامة «الدليل» أو بعد سطر الحكم."""
    if not text:
        return ""
    match = re.search(r"الدليل\s*[:：]?\s*(.+)", text, re.DOTALL)
    if match:
        return match.group(1).strip()
    lines = [line.strip() for line in text.splitlines()
             if line.strip()]
    if len(lines) > 1:
        return "\n".join(lines[1:]).strip()
    return ""


def parse_verdict(reply):
    """حلّل رد المراجع إلى (حكم، دليل).

    الحكم واحد من الثلاثة؛ وعند الرفض بلا دليل يُخفَّض إلى
    `أجّل` مع تنبيه صريح — فلا يخرج رفض بلا دليل أبدًا.
    """
    if not isinstance(reply, str) or not reply.strip():
        return "أجّل", "رد المراجع فارغ — أُجّل الحكم"
    line = _verdict_line(reply)
    norm = _normalize(line)
    if "ارفض" in norm:
        evidence = _extract_evidence(reply)
        if not evidence:
            return ("أجّل",
                    "المراجع رفض بلا دليل — أُجّل الحكم حتى "
                    "يُربط الدليل")
        return "ارفض بدليل", evidence
    if "اجل" in norm:
        return "أجّل", _extract_evidence(reply)
    if "اقبل" in norm:
        return "اقبل", ""
    return "أجّل", "حكم المراجع غير واضح — أُجّل الحكم"


def review_once(text, writer, reviewer=None, generate_fn=None,
                state=None, drivers=None, now=None,
                task="second-review"):
    """راجع فصلًا في جولة واحدة بالمراجع (المزود الآخر).

    text: نص الفصل؛ writer: مزود الكاتب (`gemini`/`ernie`/
    `gemini-lite`)؛ reviewer: مزود المراجع (None = المزود
    الآخر تلقائيًا؛ وتمرير مراجع يساوي الكاتب خطأ).
    generate_fn: دالة توليد محقونة للاختبارات (افتراضيًا
    `model_router.generate`)؛ state/drivers/now: تُمرَّر
    كما هي إلى `generate()`.

    ترجع قاموسًا: {verdict, evidence, writer, reviewer,
    rounds: 1, usage} حيث usage ملخص استخدام اليوم للمزودين
    بعد المراجعة. عند نفاد ميزانية المراجع أو 429 يُرفع
    خطأ عربي بلا تجربة مزود ثانٍ.
    """
    if not isinstance(text, str) or not text.strip():
        raise ValueError("نص الفصل فارغ — المراجعة تحتاج نصًا")
    if writer not in OTHER_PROVIDER:
        raise ValueError("مزود كاتب غير معروف: %s" % writer)
    reviewer = reviewer if reviewer is not None \
        else OTHER_PROVIDER[writer]
    if reviewer not in OTHER_PROVIDER and reviewer not in (
            "gemini", "ernie", "gemini-lite"):
        raise ValueError("مزود مراجع غير معروف: %s" % reviewer)
    if reviewer == writer:
        raise SecondReviewError(
            "المراجع يجب أن يكون المزود الآخر — الكاتب والمراجع "
            "واحد (%s)؛ المراجعة الذاتية ليست مراجعة." % writer)
    generate = generate_fn if generate_fn is not None else mr.generate
    # فحص ميزانية المراجع قبل الاستهلاك — بلا تجاوز.
    budget = mr.plan_budget(task, 1, state=state, now=now)
    entry = budget["providers"].get(reviewer)
    if entry is not None and entry["remaining"] is not None and entry["remaining"] <= 0:
        raise mr.BudgetExhaustedError(
            "نفدت ميزانية المراجع %s اليوم (المتبقي %d من %d "
            "طلبًا) — تُعاد الضبط %s. توقفت المراجعة ولم "
            "يُجرَّب مزود آخر." % (
                reviewer, entry["remaining"],
                entry["daily_limit"], entry["reset_at"]))
    prompt = (
        "راجع الفصل التالي كمراجع مستقل (الكاتب: %s، وأنت "
        "المراجع: %s). أجب في سطر أول: «الحكم: اقبل» أو "
        "«الحكم: ارفض بدليل» أو «الحكم: أجّل». وإن رفضت فاكتب "
        "بعدها سطر «الدليل:» متبوعًا بالدليل الدقيق (اقتباس من "
        "الفصل + موضع الخلل) — الرفض بلا دليل مرفوض. وإن "
        "أجّلت فاذكر سبب التأجيل في سطر واحد.\n\n%s"
        % (writer, reviewer, text))
    reply = generate(prompt, task, provider=reviewer, state=state,
                     drivers=drivers, now=now)
    verdict, evidence = parse_verdict(reply)
    usage = mr.usage_summary(state=state, now=now)
    return {"verdict": verdict,
            "evidence": evidence,
            "writer": writer,
            "reviewer": reviewer,
            "rounds": 1,
            "usage": usage}
