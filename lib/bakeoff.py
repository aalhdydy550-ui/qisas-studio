#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""فحص bakeoff الذاتي — جولة Ibrahim (v0.1.67، T8).

يقيس ما إذا كانت طبقة تحقق تستحق الحصة: نفس المهمة تُنفَّذ
بمرتين — مرة بطبقة التحقق ومرة بدونها — ويحكم بين الناتجين
حكم أعمى (المزود الآخر عبر `generate()` من
`lib/model_router.py`، قراءة فقط).

بروتوكول العينة الصغير المعلَن (ثابت — لا يُغيَّر صامتًا):

- العينة: قائمة أزواج (ناتج بطبقة التحقق، ناتج بدونها)؛
  كل زوج يُحكَّم مرة واحدة، وترتيب العرض (أ/ب) يُقلب
  حتميًا ببصمة المهمة ورقم الزوج — فالحكم لا يعرف أي
  ناتج بطبقة التحقق (حكم أعمى).
- الحكم لكل زوج: فوز لطرف، أو تعادل. التعادل والحكم غير
  الواضح يُحسبان تعادلًا — لا فوز مزيَّف.
- قاعدة القرار: يُعلَن فائز فقط إن بلغ اختبار الإشارة
  الثنائي الدقيق (two-sided sign test على الأزواج
  المحسومة) p<0.05؛ وإلا فالقرار «لا دلالة إحصائية»
  ويُصرَّح بذلك صراحةً في النتيجة.
- صدق إحصائي: أصغر عينة تبلغ p<0.05 في هذا الاختبار هي
  6 أزواج محسومة كلها لطرف واحد (p=0.03125)؛ فأي عينة
  أصغر من ذلك — ومنها عينة الزوج الواحد الافتراضية —
  **لا تبلغ الدلالة أبدًا**، وتقول النتيجة ذلك صراحةً
  بلا دلالة مزيّفة. النتيجة عندها وصفية فقط (عدد الانتصارات).

يعمل فقط باستدعاء صريح، أبدًا في كرونات (يستهلك حصة:
استدعاء `generate()` واحد لكل زوج محسوم). لا يفتح أي
اتصال شبكة بنفسه — الحكم عبر `generate()` فقط، وفي
الاختبارات يُحقن توليد وهمي عبر `generate_fn` (بلا شبكة
حقيقية). وعند 429 من الحكم تتوقف المهمة بلا مزود ثانٍ
كما في عقد T2، لأن `generate()` نفسها هي من يوقف.
"""
import hashlib
import math
import re

from lib import model_router as mr

__all__ = ["BakeoffError", "bakeoff", "sign_test_p_value",
           "MIN_SIGNIFICANT_N"]

# أصغر عينة تبلغ p<0.05 في اختبار الإشارة الثنائي: 6 أزواج
# محسومة كلها لطرف واحد (2 × 0.5**6 = 0.03125).
MIN_SIGNIFICANT_N = 6

_SIGNIFICANCE = 0.05


class BakeoffError(Exception):
    """خطأ فحص bakeoff — رسالته عربية دائمًا."""


def sign_test_p_value(wins, decided):
    """قيمة p الدقيقة لاختبار الإشارة الثنائي (two-sided).

    wins: انتصارات الطرف الأفضل؛ decided: عدد الأزواج
    المحسومة (بلا تعادلات). p = 2 × P(X >= wins) حيث
    X ~ Binomial(decided, 0.5)، وتُقصّ عند 1.0.
    """
    if decided <= 0:
        return 1.0
    wins = max(wins, decided - wins)
    tail = sum(math.comb(decided, k)
               for k in range(wins, decided + 1))
    return min(1.0, 2.0 * tail / (2.0 ** decided))


def _normalize_layer(layer, task):
    """طبّع طرفًا إلى قائمة نواتج: نص أو دالة أو قائمة منهما."""
    if isinstance(layer, (list, tuple)):
        items = list(layer)
    else:
        items = [layer]
    outputs = []
    for item in items:
        if callable(item):
            outputs.append(item(task))
        elif isinstance(item, str) and item.strip():
            outputs.append(item)
        else:
            raise ValueError(
                "ناتج طبقة bakeoff فارغ أو بنوع غير مدعوم")
    return outputs


def _blind_order(task, index):
    """اقلب ترتيب العرض حتميًا (بصمة المهمة + رقم الزوج)."""
    digest = hashlib.sha256(
        ("%s|%d" % (task, index)).encode("utf-8")).digest()
    return digest[0] % 2 == 0


def _parse_judgement(reply):
    """حلّل حكمًا أعمى: «أ» أو «ب» أو «تعادل»."""
    if not isinstance(reply, str) or not reply.strip():
        return None
    match = re.search(r"الفائز\s*[:：]?\s*([أب])", reply)
    if match:
        return match.group(1)
    if "تعادل" in reply:
        return "تعادل"
    return None


def bakeoff(task, with_layer, without_layer,
            judge_provider="nemotron", generate_fn=None, state=None,
            drivers=None, now=None):
    """قارن مهمة بطبقة تحقق وبدونها بحكم أعمى.

    task: اسم المهمة؛ with_layer/without_layer: ناتج (نص)
    أو دالة (مهمة ← نص) أو قائمة من أيهما — ويجب أن
    يتساوى طول القائمتين. judge_provider: مزود الحكم
    الأعمى (افتراضيًا Nemotron — المزود الآخر مقابل كاتب
    Gemini الافتراضي). generate_fn/state/drivers/now:
    تُمرَّر كما هي إلى `generate()`.

    ترجع قاموسًا: {task, n, wins_with_layer,
    wins_without_layer, ties, p_value, significant,
    decision, significance_note, blind: True,
    judge_provider, verdicts}. القرار فائز فقط عند
    p<0.05، وإلا «لا دلالة إحصائية» مع تصريح صريح بأن
    العينة أصغر من أن تبلغ الدلالة.
    """
    if not isinstance(task, str) or not task.strip():
        raise ValueError("اسم المهمة مطلوب لفحص bakeoff")
    if judge_provider not in ("gemini", "nemotron", "gemini-lite"):
        raise ValueError("مزود حكم غير معروف: %s" % judge_provider)
    with_outputs = _normalize_layer(with_layer, task)
    without_outputs = _normalize_layer(without_layer, task)
    if len(with_outputs) != len(without_outputs):
        raise ValueError(
            "عينة bakeoff غير متوازنة: %d ناتجًا بطبقة التحقق "
            "مقابل %d بدونها — يجب أن يتساوى العدد."
            % (len(with_outputs), len(without_outputs)))
    generate = generate_fn if generate_fn is not None else mr.generate
    verdicts = []
    wins_with = 0
    wins_without = 0
    ties = 0
    for index, (first, second) in enumerate(
            zip(with_outputs, without_outputs)):
        # ترتيب أعمى: الحكم يرى «أ» و«ب» بلا معرفة أيهما
        # بطبقة التحقق.
        with_first = _blind_order(task, index)
        label_a = first if with_first else second
        label_b = second if with_first else first
        prompt = (
            "احكم بين ناتجين لنفس المهمة (%s) حكمًا أعمى: أيهما "
            "أفضل (أدق وأوضح وأسلم)؟ أجب في سطر: «الفائز: أ» أو "
            "«الفائز: ب» أو «تعادل» — بلا ذكر لطبقة تحقق.\n\n"
            "الناتج أ:\n%s\n\nالناتج ب:\n%s"
            % (task, label_a, label_b))
        reply = generate(prompt, "bakeoff-judge",
                         provider=judge_provider, state=state,
                         drivers=drivers, now=now)
        pick = _parse_judgement(reply)
        if pick is None:
            winner = "تعادل"
            note = "حكم غير واضح — حُسب تعادلًا"
        elif pick == "تعادل":
            winner = "تعادل"
            note = ""
        elif (pick == "أ") == with_first:
            winner = "with_layer"
            note = ""
        else:
            winner = "without_layer"
            note = ""
        if winner == "with_layer":
            wins_with += 1
        elif winner == "without_layer":
            wins_without += 1
        else:
            ties += 1
        verdicts.append({"pair": index,
                         "winner": winner,
                         "judge_reply": reply,
                         "note": note})
    n = len(verdicts)
    decided = wins_with + wins_without
    best = max(wins_with, wins_without)
    p_value = sign_test_p_value(best, decided)
    significant = p_value < _SIGNIFICANCE
    if significant and wins_with > wins_without:
        decision = "مع الطبقة"
    elif significant and wins_without > wins_with:
        decision = "بدون الطبقة"
    else:
        decision = "لا دلالة إحصائية"
    if significant:
        significance_note = (
            "بلغت العينة (n=%d، محسومة %d) الدلالة الإحصائية "
            "(p=%.4g < 0.05) — يُعلَن الفائز حسب قاعدة القرار."
            % (n, decided, p_value))
    else:
        significance_note = (
            "العينة (n=%d، محسومة %d) أصغر من أن تبلغ الدلالة "
            "الإحصائية (p=%.4g، والحد 0.05) — لا يُستنتج تفوق "
            "أي طرف؛ النتيجة وصفية فقط (انتصارات بطبقة التحقق "
            "%d مقابل %d بدونها). أصغر عينة تبلغ الدلالة هي %d "
            "أزواج محسومة كلها لطرف واحد."
            % (n, decided, p_value, wins_with, wins_without,
               MIN_SIGNIFICANT_N))
    return {"task": task,
            "n": n,
            "wins_with_layer": wins_with,
            "wins_without_layer": wins_without,
            "ties": ties,
            "p_value": p_value,
            "significant": significant,
            "decision": decision,
            "significance_note": significance_note,
            "blind": True,
            "judge_provider": judge_provider,
            "verdicts": verdicts}
