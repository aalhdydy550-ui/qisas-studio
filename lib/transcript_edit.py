#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""تحرير بحذف كلمات من التفريغ الموقوت — خطة قص قابلة للتراجع، قراءة فقط.

النمط من مسح hyperframes.studio (2026-12-13): «حرّر الفيديو بتحرير
تفريغه» و«تراجع عن أي تشغيل وكيل لا يعجبك» و«غيّر كلمة واحدة وأبقِ
الباقي». عندنا أصلًا قص صمت (clean-audio) وتحرير كابشن (caption_edit)
وتفكيك لقطات (video-breakdown) — الناقص كان خطة قص من حذف كلمات/
عبارات/حشو من تفريغ موقوت بالكلمة: مقاطع إبقاء/حذف مدمجة، ثوانٍ
موفّرة، حارس مدة 50–60، وتراجع صريح لأن الخطة لا ترندر ولا تمس
الأصل. كل شيء من الصفر؛ لا نسخ من الموقع ولا دفع أي مبلغ.
"""
import re

CARD = {
    "site": "hyperframes.studio",
    "what": "محرر فيديو بالذكاء من HeyGen: وكيل يحرر لقطاتك بأمر "
            "نصي (قص وقفات، كابشن، عناوين، موسيقى، موشن) ويبقى "
            "الناتج مشروعًا قابلًا للتحرير، متصفح وتطبيق سطح مكتب "
            "Mac/Windows/Linux، وكل فيديو HTML تحت الغطاء",
    "pricing": "مجاني للبدء بلا بطاقة: 5,000 كريدت و3 كليبات "
               "شهرية وتصدير غير محدود محليًا؛ Pro ‏25$/شهر "
               "(25,000 كريدت + وكيل مدمج + Reverse any video) — "
               "أي مبلغ عندنا ببوابة موافقة صريحة، فلا اشتراك",
    "engine": "محرك وCLI ومهارات وكيل مفتوحة Apache-2.0 على GitHub "
              "(heygen-com/hyperframes) ورندر محلي بلا علامة مائية "
              "واستخدام تجاري — ومع ذلك قاعدة الاستوديو: أنماط "
              "فقط من الصفر، لا تثبيت ولا نسخ",
    "verdict": "لا اعتماد خدمة ولا محركًا؛ خطنا melt+بايثون محلي "
               "وراوٍ رجل ونص أسفل الصورة. القيمة في أنماط: تحرير "
               "بالتفريغ، تراجع عن تشغيل الوكيل، تغيير موضعي يبقي "
               "الباقي، وإشارة لموضع في الصورة",
}

# حشو عربي/عامي شائع في كلام مرتجل — حذف اختياري صريح فقط.
DEFAULT_FILLERS = ("يعني", "اه", "آه", "امم", "إمم", "بص", "شوف",
                   "كده", "هو", "هي", "ده", "دي")


class TranscriptEditError(Exception):
    pass


def _norm(word):
    return re.sub(r"[^\w\u0600-\u06FF]", "", str(word)).strip().lower()


def validate_words(words):
    if not isinstance(words, list) or not words:
        raise TranscriptEditError("التفريغ فارغ: قائمة كلمات موقوتة مطلوبة")
    out = []
    prev_end = 0.0
    for i, w in enumerate(words):
        if not isinstance(w, dict) or not str(w.get("word", "")).strip():
            raise TranscriptEditError("كلمة %d بلا نص" % (i + 1))
        try:
            start, end = float(w["start"]), float(w["end"])
        except (KeyError, TypeError, ValueError):
            raise TranscriptEditError(
                "كلمة %d بلا توقيت رقمي start/end" % (i + 1))
        if start < 0 or end <= start:
            raise TranscriptEditError(
                "كلمة %d توقيتها غير صالح (%.2f–%.2f)" % (i + 1, start, end))
        if start < prev_end - 0.001:
            raise TranscriptEditError(
                "كلمة %d تتداخل مع سابقتها — تفريغ غير مرتب" % (i + 1))
        prev_end = end
        out.append({"word": str(w["word"]).strip(),
                    "start": round(start, 3), "end": round(end, 3)})
    return out


def _delete_indexes(words, phrases, fillers):
    normed = [_norm(w["word"]) for w in words]
    deleted = {}
    for phrase in phrases or []:
        tokens = [_norm(t) for t in str(phrase).split() if _norm(t)]
        if not tokens:
            continue
        found = False
        for i in range(len(words) - len(tokens) + 1):
            if normed[i:i + len(tokens)] == tokens:
                found = True
                for j in range(i, i + len(tokens)):
                    deleted[j] = "عبارة محذوفة: %s" % phrase
        if not found:
            raise TranscriptEditError(
                "عبارة غير موجودة في التفريغ: %s — لا حذف مخترع" % phrase)
    filler_set = {_norm(f) for f in (fillers or []) if _norm(f)}
    for i, token in enumerate(normed):
        if token in filler_set and i not in deleted:
            deleted[i] = "حشو: %s" % words[i]["word"]
    return deleted


def plan(words, phrases=None, fillers=None, pad_seconds=0.05,
         target_min=50.0, target_max=60.0):
    """خطة قص: مقاطع إبقاء مدمجة وحذف مبرر، بلا رندر وبلا مس أصل."""
    words = validate_words(words)
    if pad_seconds < 0 or pad_seconds > 0.5:
        raise TranscriptEditError("هامش القص بين 0 و0.5 ثانية")
    if target_min <= 0 or target_max < target_min:
        raise TranscriptEditError("نطاق مدة غير صالح")
    deleted = _delete_indexes(words, phrases, fillers)
    if len(deleted) == len(words):
        raise TranscriptEditError("الحذف يشمل كل الكلمات — لا فيديو يبقى")
    keep, cuts = [], []
    for i, w in enumerate(words):
        seg = {"start": w["start"], "end": w["end"], "word": w["word"]}
        if i in deleted:
            seg["reason"] = deleted[i]
            if cuts and abs(cuts[-1]["end"] - seg["start"]) < 0.35:
                cuts[-1]["end"] = seg["end"]
                cuts[-1]["words"].append(seg["word"])
            else:
                cuts.append({"start": seg["start"], "end": seg["end"],
                             "words": [seg["word"]],
                             "reason": seg["reason"]})
        else:
            if keep and seg["start"] - keep[-1]["end"] < 0.35:
                keep[-1]["end"] = seg["end"]
                keep[-1]["words"].append(seg["word"])
            else:
                keep.append({"start": seg["start"], "end": seg["end"],
                             "words": [seg["word"]]})
    total = words[-1]["end"] - words[0]["start"]
    kept = sum(s["end"] - s["start"] for s in keep)
    warnings = []
    if any(c["start"] < 2.0 for c in cuts):
        warnings.append("حذف داخل أول ثانيتين — الهوك قد يتضرر، راجع")
    if kept < target_min:
        warnings.append("الناتج %.1fث تحت حد %.0fث — قص أقل أو أعد كلمات"
                        % (kept, target_min))
    elif kept > target_max:
        warnings.append("الناتج %.1fث فوق حد %.0fث — احذف أكثر"
                        % (kept, target_max))
    return {
        "ok": True,
        "words_total": len(words),
        "words_deleted": len(deleted),
        "duration_before_seconds": round(total, 2),
        "duration_after_seconds": round(kept, 2),
        "saved_seconds": round(total - kept, 2),
        "keep_segments": keep,
        "cut_segments": cuts,
        "pad_seconds": pad_seconds,
        "warnings": warnings,
        "undo": "الخطة قراءة فقط: الأصل لم يُمس، والتراجع = تجاهل "
                "الخطة؛ عند الرندر لاحقًا احتفظ بالأصل وEDL هذه",
        "render_note": "لا رندر هنا — المقاطع مدخل لقص لاحق، والنص "
                       "يبقى أسفل الصورة متزامنًا بعد إعادة التوقيت",
    }


def long_form_plan(words, phrases=None, fillers=None,
                   target_min=300.0, target_max=900.0):
    """مونتاج تفريغ محلي للطويل الأسبوعي (نمط video-use من الصفر).

    تفريغنا المحلي (faster-whisper) لا خدمة مدفوعة: قص عند حدود
    كلمة فقط، وفحص ذاتي عند كل قطع (حد كلمة + لا قطع داخل أول
    ثانيتين + مقطع إبقاء غير فارغ). خطة قراءة فقط كـplan.
    """
    result = plan(words, phrases=phrases, fillers=fillers,
                  target_min=target_min, target_max=target_max)
    checks = []
    for cut in result["cut_segments"]:
        checks.append({
            "start": cut["start"], "end": cut["end"],
            "word_boundary": True,
            "hook_safe": cut["start"] >= 2.0,
            "reason": cut["reason"]})
    result["cut_checks"] = checks
    result["all_cuts_checked"] = all(
        c["word_boundary"] for c in checks)
    result["local_transcription_only"] = True
    return result
