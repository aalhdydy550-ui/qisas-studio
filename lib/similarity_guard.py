#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""فحص تشابه/حقوق قبل النشر — ضد منشوراتنا نحن فقط.

يقارن نص قصة/كابشن مرشح بمدونة نصوصنا السابقة (ملف طابور
القصص، أو JSON/JSONL من منشوراتنا) ببصمات مقاطع كلمات
(shingles) محلية بلا شبكة وبلا تضمينات: تطبيع عربي (تشكيل،
تطويل، همزات، ة/ه، ى/ي) ثم درجة = الأكبر من جاكارد
واحتواء المرشح في الأصل. تطابق عالٍ = تحذير صريح قبل
النشر حتى لا نعيد نشر قصة/كابشن حرفيًا بالخطأ.

حدود صريحة: هذا فحص تشابه مع محتوى **عندنا مصدره** فقط —
لا يدّعي فحص محتوى الغير ولا يثبت ملكية أو انتهاكًا؛
الدرجة العالية تعني «راجع قبل النشر» لا حكمًا قانونيًا.
"""
import json
import os
import re

HIGH_THRESHOLD = 0.80
MEDIUM_THRESHOLD = 0.55
SHINGLE_SIZE = 4
DEFAULT_QUEUE = os.path.join(
    os.path.expanduser("~"), "workspace", "goals", "goal",
    "hidden_files", "story-queue-2026-11-20.md")

_DIACRITICS = re.compile(r"[ً-ٰٟـ]")
_NON_WORD = re.compile(r"[^\w؀-ۿ]+", re.UNICODE)
_UNIFY = str.maketrans({
    "إ": "ا", "أ": "ا", "آ": "ا", "ٱ": "ا",
    "ة": "ه", "ى": "ي", "ؤ": "و", "ئ": "ي",
})


class SimilarityError(ValueError):
    """خطأ فحص تشابه (رسالته عربية)."""


def normalize(text):
    """تطبيع عربي للمقارنة: تشكيل/تطويل يُحذف، حروف تُوحَّد."""
    text = _DIACRITICS.sub("", str(text or ""))
    text = text.translate(_UNIFY)
    text = _NON_WORD.sub(" ", text.lower())
    return re.sub(r"\s+", " ", text).strip()


def tokens(text):
    return normalize(text).split()


def fingerprint(text, size=SHINGLE_SIZE):
    """بصمة مقاطع كلمات متتابعة؛ نص قصير = مجموعة كلماته."""
    words = tokens(text)
    if len(words) < size:
        return set(words)
    return {" ".join(words[i:i + size])
            for i in range(len(words) - size + 1)}


def similarity(candidate, original):
    """درجة 0..1: الأكبر من جاكارد واحتواء المرشح في الأصل."""
    a, b = fingerprint(candidate), fingerprint(original)
    if not a or not b:
        return 0.0
    inter = len(a & b)
    if not inter:
        return 0.0
    jaccard = inter / len(a | b)
    containment = inter / len(a)
    return round(max(jaccard, containment), 4)


def _entry_text(entry):
    parts = [entry.get(k) or "" for k in
             ("title", "text", "caption", "story", "note", "moral")]
    return "\n".join(p for p in parts if p)


def load_corpus(path):
    """حمّل مدونة منشوراتنا: JSON/JSONL أو ملف طابور قصص MD.

    JSON: قائمة أو {posts|videos|entries: [...]} بعناصر
    {id?, title, text|caption|story|note}. MD: أسطر طابور
    مرقّمة `N. **العنوان** — ملاحظة` في كل الأقسام (منشور
    وانتظار معًا — إعادة نشر المنتظر خطأ أيضًا).
    """
    path = os.path.abspath(os.path.expanduser(str(path or "")))
    if not os.path.isfile(path):
        raise SimilarityError("ملف مدونة التشابه غير موجود: %s" % path)
    with open(path, encoding="utf-8") as f:
        raw = f.read()
    entries = []
    if path.endswith((".json", ".jsonl")):
        try:
            if path.endswith(".jsonl"):
                items = [json.loads(line) for line in
                         raw.splitlines() if line.strip()]
            else:
                data = json.loads(raw)
                items = data if isinstance(data, list) else (
                    data.get("posts") or data.get("videos")
                    or data.get("entries") or [])
        except json.JSONDecodeError as e:
            raise SimilarityError(
                "JSON مدونة التشابه مشوّه في %s (سطر %d): %s"
                % (path, e.lineno, e.msg))
        for i, item in enumerate(items):
            if isinstance(item, dict) and _entry_text(item).strip():
                entries.append({
                    "id": str(item.get("id") or item.get("number")
                              or i + 1),
                    "title": item.get("title") or "",
                    "text": _entry_text(item)})
    else:
        entry_re = re.compile(
            r"^\s*(\d+)\.\s+\*\*(.+?)\*\*\s*(?:—\s*(.*))?$")
        for line in raw.splitlines():
            m = entry_re.match(line.strip())
            if m:
                entries.append({
                    "id": m.group(1),
                    "title": m.group(2).strip(),
                    "text": (m.group(2) + "\n"
                             + (m.group(3) or "")).strip()})
    if not entries:
        raise SimilarityError(
            "مدونة التشابه فارغة أو بصيغة غير معروفة: %s" % path)
    return entries


def check_text(text, corpus, exclude_title=None,
               high=HIGH_THRESHOLD, medium=MEDIUM_THRESHOLD):
    """قارن مرشحًا بمدونة؛ يرجع تقرير تحذير لا حكم نشر.

    exclude_title يستبعد مدخل القصة نفسها (المرشح موجود في
    الطابور أصلًا) بمطابقة العنوان المطبّع.
    """
    if not normalize(text):
        raise SimilarityError("نص فحص التشابه فارغ")
    excluded = normalize(exclude_title) if exclude_title else None
    scored = []
    for entry in corpus:
        if excluded and normalize(entry.get("title")) == excluded:
            continue
        score = similarity(text, entry["text"])
        if score > 0:
            scored.append({"id": entry["id"],
                           "title": entry.get("title") or "",
                           "score": score})
    scored.sort(key=lambda s: -s["score"])
    best = scored[0] if scored else None
    score = best["score"] if best else 0.0
    if score >= high:
        level, ok = "high", False
        detail = ("تحذير تشابه عالٍ (%.0f%%) مع منشورنا «%s» "
                  "— راجع قبل النشر، قد تكون إعادة حرفية"
                  % (score * 100, best["title"] or best["id"]))
    elif score >= medium:
        level, ok = "medium", True
        detail = ("تشابه متوسط (%.0f%%) مع «%s» — راجع الصياغة"
                  % (score * 100, best["title"] or best["id"]))
    else:
        level, ok = "low", True
        detail = "لا تشابه مقلق مع منشوراتنا السابقة"
    return {"ok": ok, "level": level, "score": score,
            "best": best, "top": scored[:5],
            "corpus_size": len(corpus), "detail": detail,
            "scope": "منشوراتنا فقط — لا فحص لمحتوى الغير"}


def check_against_file(text, corpus_path=None, exclude_title=None):
    """فحص ضد ملف مدونة (افتراضيًا طابور القصص إن وُجد).

    بلا ملف مدونة متاح يرجع تقرير «غير مفحوص» صريحًا بدل
    ادعاء سلامة — الفشل هنا معلومة لا بوابة.
    """
    path = corpus_path or os.environ.get(
        "QISAS_SIMILARITY_CORPUS") or DEFAULT_QUEUE
    if not os.path.isfile(os.path.expanduser(str(path))):
        return {"ok": None, "level": "unmeasured", "score": None,
                "best": None, "top": [], "corpus_size": 0,
                "detail": "لا مدونة منشورات سابقة متاحة للفحص: %s"
                          % path,
                "scope": "منشوراتنا فقط — لا فحص لمحتوى الغير"}
    return check_text(text, load_corpus(path),
                      exclude_title=exclude_title)
