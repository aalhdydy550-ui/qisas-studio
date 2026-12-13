#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""تحرير الكابشنات في مكانها — مفتّش كابشنات للاستوديو.

النمط مأخوذ من مسح Concat 0.2.14 (2026-12-13،
docs/concat-survey-2026-12-13-ar.md): مفتّش كابشنات يصحّح
ويبحث ويستبدل ويعيد التوقيت ويقسّم ويدمج في مكانها، واستيراد
SRT مباشرة، ووضع «كلمات على الشاشة» (كلمة واحدة كل مرة).
التنفيذ هنا من الصفر على صيغة عبارات الاستوديو نفسها
([{text, start, end}] بالثواني، كما في بيان التجميع)، فلا
يحتاج ترقية Concat ولا يعيد توليد الصوت أو التوقيتات المقاسة
عند إصلاح كلمة واحدة.

كل الدوال نقية: لا تعدّل مدخلاتها، وترجع نسخًا جديدة، وترفع
CaptionEditError عربية عند أي عملية تكسر ثوابت الكابشن
(ترتيب، لا تداخل، مدة موجبة، ولا قطعة تنتهي بحرف جر أو
أداة — قاعدة الاستوديو نفسها في lib/caption_check.py).
"""
import re

from lib.caption_timing import normalize_word

__all__ = [
    "CaptionEditError", "validate_phrases", "find_replace",
    "retime", "split_phrase", "merge_phrases", "explode_words",
    "parse_srt", "phrases_to_srt",
]


class CaptionEditError(Exception):
    """خطأ تحرير كابشن (رسالته عربية جاهزة للعرض)."""


# أدوات لا تنتهي بها قطعة كابشن أبدًا (المعنى يتدلّى لما بعدها).
_FUNCTION_WORDS = frozenset(normalize_word(w) for w in (
    "من", "إلى", "في", "على", "عن", "أن", "إن", "ما", "لا",
    "لم", "لن", "هو", "هي", "كان", "مع", "بعد", "قبل", "عند",
    "لدى", "بين", "غير", "كل", "أي", "ذو", "ذات",
))

MIN_PHRASE_SECONDS = 0.4
MAX_MERGE_GAP_SECONDS = 3.0


def _copy(phrases):
    return [dict(p) for p in (phrases or [])]


def validate_phrases(phrases):
    """افحص ثوابت قائمة عبارات؛ يرفع CaptionEditError عند كسرها.

    الثوابت: نص غير فارغ، end > start >= 0، مرتبة بلا تداخل.
    يرجع القائمة نفسها (للاستخدام المتسلسل) عند السلامة.
    """
    prev_end = None
    for i, p in enumerate(phrases or []):
        text = (p.get("text") or "").strip()
        start, end = p.get("start"), p.get("end")
        if not text:
            raise CaptionEditError("العبارة %d بلا نص" % (i + 1))
        if start is None or end is None:
            raise CaptionEditError(
                "العبارة %d بلا توقيت (start/end)" % (i + 1))
        if start < 0 or end <= start:
            raise CaptionEditError(
                "العبارة %d توقيتها غير صالح: %.3f–%.3f"
                % (i + 1, start, end))
        if prev_end is not None and start < prev_end:
            raise CaptionEditError(
                "العبارة %d تتداخل مع سابقتها (تبدأ %.3f قبل "
                "انتهائها %.3f)" % (i + 1, start, prev_end))
        prev_end = end
    return phrases


def find_replace(phrases, old, new, count=None):
    """ابحث واستبدل في نصوص العبارات؛ يرجع (عبارات جديدة، عدد).

    count=None يستبدل الكل؛ وعدد موجب يوقف بعد ذلك العدد من
    الاستبدالات عبر القائمة كلها. لا يمس التوقيتات.
    """
    if not (old or ""):
        raise CaptionEditError("البحث يحتاج نصًا غير فارغ")
    if count is not None and count <= 0:
        raise CaptionEditError("عدد الاستبدالات يجب أن يكون موجبًا")
    out, done = [], 0
    for p in _copy(phrases):
        if count is None or done < count:
            if count is None:
                n = p["text"].count(old)
                p["text"] = p["text"].replace(old, new)
            else:
                n = min(p["text"].count(old), count - done)
                p["text"] = p["text"].replace(old, new, n)
            done += n
        out.append(p)
    return validate_phrases(out), done


def retime(phrases, shift=0.0, scale=1.0, anchor=0.0):
    """أعد توقيت العبارات: إزاحة و/أو تمديد حول نقطة ارتكاز.

    new = anchor + (t - anchor) * scale + shift — لإصلاح
    انحراف ثابت (shift) أو انحراف يتراكم (scale) دون إعادة
    قياس الصوت. يرفض بداية سالبة أو مقياسًا غير موجب.
    """
    if scale <= 0:
        raise CaptionEditError("مقياس إعادة التوقيت يجب أن يكون موجبًا")
    out = []
    for p in _copy(phrases):
        p["start"] = anchor + (p["start"] - anchor) * scale + shift
        p["end"] = anchor + (p["end"] - anchor) * scale + shift
        out.append(p)
    return validate_phrases(out)


def _ends_with_function_word(text):
    words = text.split()
    return bool(words) and normalize_word(words[-1]) in _FUNCTION_WORDS


def split_phrase(phrases, index, at_word=None):
    """اقسم عبارة عند كلمة (at_word = عدد كلمات الجزء الأول).

    زمن القسم يتناسب مع طول الجزء الأول بالحروف من مدة
    العبارة. يرفض قسمًا يترك جزءًا فارغًا أو أقصر من
    MIN_PHRASE_SECONDS أو ينتهي بأداة (حرف جر/نفي/ضمير).
    """
    phrases = _copy(phrases)
    if not 0 <= index < len(phrases):
        raise CaptionEditError(
            "رقم العبارة %d خارج القائمة (%d عبارة)"
            % (index + 1, len(phrases)))
    p = phrases[index]
    words = p["text"].split()
    if at_word is None:
        at_word = len(words) // 2
    if not 1 <= at_word < len(words):
        raise CaptionEditError(
            "العبارة %d فيها %d كلمة — القسم عند كلمة %d غير ممكن"
            % (index + 1, len(words), at_word))
    first = " ".join(words[:at_word])
    second = " ".join(words[at_word:])
    if _ends_with_function_word(first):
        raise CaptionEditError(
            "القسم مرفوض: الجزء الأول ينتهي بأداة «%s» والمعنى "
            "يتدلّى لما بعدها" % words[at_word - 1])
    span = p["end"] - p["start"]
    cut = p["start"] + span * len(first) / float(len(p["text"]))
    if (cut - p["start"] < MIN_PHRASE_SECONDS
            or p["end"] - cut < MIN_PHRASE_SECONDS):
        raise CaptionEditError(
            "القسم مرفوض: أحد الجزأين أقصر من %.1f ثانية"
            % MIN_PHRASE_SECONDS)
    phrases[index:index + 1] = [
        dict(p, text=first, end=cut),
        dict(p, text=second, start=cut),
    ]
    return validate_phrases(phrases)


def merge_phrases(phrases, index):
    """ادمج العبارة index مع تاليتها في عبارة واحدة.

    يرفض الدمج عبر صمت أطول من MAX_MERGE_GAP_SECONDS — النص
    المدمج سيظهر أثناء صمت لا يُنطق فيه.
    """
    phrases = _copy(phrases)
    if not 0 <= index < len(phrases) - 1:
        raise CaptionEditError(
            "لا عبارة تالية لدمج العبارة %d معها" % (index + 1))
    a, b = phrases[index], phrases[index + 1]
    gap = b["start"] - a["end"]
    if gap > MAX_MERGE_GAP_SECONDS:
        raise CaptionEditError(
            "الدمج مرفوض: صمت %.1f ثانية بين العبارتين %d و%d"
            % (gap, index + 1, index + 2))
    phrases[index:index + 2] = [
        dict(a, text=a["text"].strip() + " " + b["text"].strip(),
             end=b["end"])]
    return validate_phrases(phrases)


def explode_words(phrases, min_word_seconds=0.18):
    """«كلمة على الشاشة كل مرة»: عبارة لكل كلمة بتوقيت متناسب.

    نمط Concat 0.2.14 (words on screen) منفَّذًا على عبارات
    الاستوديو: يصلح لخط Concat الحالي (captions_add يقبل
    عبارات قصيرة) دون انتظار ترقية. كلمة أقصر من
    min_word_seconds تُدمج مع تاليتها حتى لا تومض.
    """
    out = []
    for p in phrases or []:
        words = p["text"].split()
        if not words:
            continue
        span = p["end"] - p["start"]
        total = float(sum(len(w) for w in words)) or 1.0
        t, buf, buf_start = p["start"], [], None
        for i, w in enumerate(words):
            dur = span * len(w) / total
            if buf_start is None:
                buf_start = t
            buf.append(w)
            last = i == len(words) - 1
            if last or (t + dur - buf_start) >= min_word_seconds:
                out.append({"text": " ".join(buf),
                            "start": buf_start,
                            "end": p["end"] if last else t + dur})
                buf, buf_start = [], None
            t += dur
    return validate_phrases(out)


_SRT_TIME = re.compile(
    r"(\d+):(\d{2}):(\d{2})[,.](\d{1,3})\s*-->\s*"
    r"(\d+):(\d{2}):(\d{2})[,.](\d{1,3})")
_TAG = re.compile(r"<[^>]+>")


def _srt_seconds(h, m, s, ms):
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms.ljust(3, "0")) / 1000.0


def parse_srt(text):
    """استورد SRT إلى عبارات الاستوديو (نمط استيراد 0.2.14).

    يتحمل BOM وCRLF وأسطر نص متعددة (تُضم بمسافة) ووسوم
    تنسيق HTML (تُحذف). كتلة بلا سطر توقيت صالح ترفع خطأ
    يسمّي رقمها بدل تخطيها بصمت.
    """
    text = (text or "").lstrip("﻿").replace("\r\n", "\n")
    phrases = []
    for n, block in enumerate(re.split(r"\n\s*\n", text.strip()), 1):
        lines = [ln.strip() for ln in block.split("\n") if ln.strip()]
        if not lines:
            continue
        if lines[0].isdigit():
            lines = lines[1:]
        if not lines:
            raise CaptionEditError("كتلة SRT رقم %d فارغة" % n)
        m = _SRT_TIME.search(lines[0])
        if not m:
            raise CaptionEditError(
                "كتلة SRT رقم %d بلا سطر توقيت صالح: %s"
                % (n, lines[0][:60]))
        body = _TAG.sub("", " ".join(lines[1:])).strip()
        if not body:
            raise CaptionEditError("كتلة SRT رقم %d بلا نص" % n)
        phrases.append({
            "text": body,
            "start": _srt_seconds(*m.groups()[:4]),
            "end": _srt_seconds(*m.groups()[4:]),
        })
    if not phrases:
        raise CaptionEditError("ملف SRT بلا أي كابشن")
    return validate_phrases(phrases)


def _srt_stamp(seconds):
    ms = int(round(seconds * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return "%02d:%02d:%02d,%03d" % (h, m, s, ms)


def phrases_to_srt(phrases):
    """عبارات الاستوديو إلى نص SRT (عكس parse_srt)."""
    validate_phrases(phrases)
    blocks = []
    for i, p in enumerate(phrases, 1):
        blocks.append("%d\n%s --> %s\n%s" % (
            i, _srt_stamp(p["start"]), _srt_stamp(p["end"]),
            p["text"].strip()))
    return "\n\n".join(blocks) + "\n"
