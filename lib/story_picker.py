#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""ترشيح أفكار قصص وتسجيلها بخمسة معايير — جولة v0.1.68
(story-video §6.2، مكيّفة للقصص العربية).

كل فكرة تُسمّي البطل (يريد/يخاف/عيب)، ومكانًا مألوفًا برقم،
وما الذي سيحدث خطأ، والالتواء الخفي؛ وتُسجَّل من 1–5 على
خمسة معايير: معضلة أخلاقية، عبرة، مكان مألوف، شخصية
يُتعاطف معها، التفاتة. النتيجة تُحفظ في ملف
(`save_ranking`) ليستخدمها اختيار القصة اليومية بدل الحدس.

المدخل: قائمة قواميس، كل فكرة::

    {"title": ..., "hero": ..., "place": ...,
     "what_goes_wrong": ..., "twist": ...,
     "scores": {"معضلة أخلاقية": 1–5, "عبرة": 1–5,
                "مكان مألوف": 1–5, "شخصية يُتعاطف معها": 1–5,
                "التفاتة": 1–5}}

وتُقبل الدرجات أيضًا مفاتيح مسطحة بنفس أسماء المعايير بدل
قاموس `scores`. الربط بأمر CLI ليس من هذه الوحدة (عامل آخر).

حتمي بلا شبكة وبلا عشوائية: نفس المدخلات ← نفس الترتيب
(الأعلى مجموعًا أولًا، ثم العنوان أبجديًا عند التعادل).
"""
import json
import os

# المعايير الخمسة المكيّفة للقصص العربية (story-video §6.2).
CRITERIA = ("معضلة أخلاقية", "عبرة", "مكان مألوف",
            "شخصية يُتعاطف معها", "التفاتة")
MIN_SCORE = 1
MAX_SCORE = 5
MAX_TOTAL = MAX_SCORE * len(CRITERIA)
# حقول وصفية تُمرَّر كما هي في النتيجة إن وُجدت.
_PASSTHROUGH_FIELDS = ("hero", "place", "what_goes_wrong",
                       "twist")


class StoryPickerError(Exception):
    """خطأ في ترشيح أفكار القصص (رسالته عربية)."""


def _idea_scores(idea, title):
    """درجات الفكرة الخمس: من `scores` أو من مفاتيح مسطحة.

    يرفع StoryPickerError عند معيار غائب أو درجة خارج 1–5
    أو ليست عددًا صحيحًا.
    """
    scores = idea.get("scores")
    if scores is None:
        scores = {key: idea.get(key) for key in CRITERIA}
    if not isinstance(scores, dict):
        raise StoryPickerError(
            "فكرة «%s»: الدرجات يجب أن تكون قاموسًا" % title)
    out = {}
    for criterion in CRITERIA:
        value = scores.get(criterion)
        if value is None:
            raise StoryPickerError(
                "فكرة «%s»: معيار «%s» غائب — سجّل كل فكرة على "
                "المعايير الخمسة" % (title, criterion))
        if isinstance(value, bool) or not isinstance(value, int):
            raise StoryPickerError(
                "فكرة «%s»: درجة «%s» يجب أن تكون عددًا صحيحًا "
                "1–5 (وصل: %r)" % (title, criterion, value))
        if value < MIN_SCORE or value > MAX_SCORE:
            raise StoryPickerError(
                "فكرة «%s»: درجة «%s» خارج 1–5 (وصل: %d)"
                % (title, criterion, value))
        out[criterion] = value
    return out


def rank_story_ideas(ideas):
    """رتّب أفكار قصص من 1–5 على خمسة معايير.

    يرجع قائمة مرتبة، كل عنصر {"rank"، "title"، "scores" (الخمسة)،
    "total" (من 25)، "max"، "reason"، + الحقول الوصفية
    (hero/place/what_goes_wrong/twist) إن وُجدت}. قائمة فارغة
    ترجع قائمة فارغة (لا خطأ). فكرة بلا عنوان أو بدرجات ناقصة
    ترفع StoryPickerError.
    """
    ranked = []
    for idea in ideas or []:
        if not isinstance(idea, dict):
            raise StoryPickerError(
                "كل فكرة يجب أن تكون قاموسًا: %r" % (idea,))
        title = (idea.get("title") or "").strip()
        if not title:
            raise StoryPickerError(
                "فكرة بلا عنوان — كل فكرة تحتاج عنوانًا")
        scores = _idea_scores(idea, title)
        total = sum(scores.values())
        weakest = min(scores, key=lambda k: scores[k])
        strongest = max(scores, key=lambda k: scores[k])
        entry = {"title": title, "scores": scores, "total": total,
                 "max": MAX_TOTAL,
                 "reason": "الأقوى: %s (%d/5)؛ والأضعف: %s (%d/5)"
                           % (strongest, scores[strongest],
                              weakest, scores[weakest])}
        for field in _PASSTHROUGH_FIELDS:
            value = idea.get(field)
            if isinstance(value, str) and value.strip():
                entry[field] = value.strip()
        ranked.append(entry)
    ranked.sort(key=lambda e: (-e["total"], e["title"]))
    for i, entry in enumerate(ranked, 1):
        entry["rank"] = i
        ordered = {"rank": entry["rank"], "title": entry["title"]}
        for field in _PASSTHROUGH_FIELDS:
            if field in entry:
                ordered[field] = entry[field]
        ordered["scores"] = entry["scores"]
        ordered["total"] = entry["total"]
        ordered["max"] = entry["max"]
        ordered["reason"] = entry["reason"]
        ranked[i - 1] = ordered
    return ranked


def save_ranking(ranked, path):
    """احفظ نتيجة الترشيح في ملف JSON؛ ارجع المسار."""
    path = os.path.abspath(os.path.expanduser(path))
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump({"ideas": ranked, "count": len(ranked),
                   "max_total": MAX_TOTAL},
                  fh, ensure_ascii=False, indent=2, allow_nan=False)
    return path


def load_ranking(path):
    """اقرأ نتيجة ترشيح محفوظة؛ ارجع القاموس."""
    if not os.path.isfile(path):
        raise StoryPickerError(
            "ملف الترشيح غير موجود: %s" % path)
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except ValueError as e:
        raise StoryPickerError(
            "ملف الترشيح ليس JSON صالحًا: %s (%s)" % (path, e))


def format_ranking(ranked):
    """نص عربي لجدول الترشيح المرتب."""
    lines = ["== ترشيح أفكار القصص =="]
    if not ranked:
        lines.append("لا أفكار للترشيح.")
        return "\n".join(lines) + "\n"
    lines.append("عدد الأفكار: %d (كل فكرة من %d)"
                 % (len(ranked), MAX_TOTAL))
    for entry in ranked:
        scores = "، ".join("%s %d" % (key, entry["scores"][key])
                           for key in CRITERIA)
        lines.append("%d) %s — %d/%d (%s) — %s"
                     % (entry["rank"], entry["title"],
                        entry["total"], entry["max"], scores,
                        entry["reason"]))
    return "\n".join(lines) + "\n"


__all__ = [
    "CRITERIA",
    "MAX_SCORE",
    "MAX_TOTAL",
    "MIN_SCORE",
    "StoryPickerError",
    "format_ranking",
    "load_ranking",
    "rank_story_ideas",
    "save_ranking",
]
