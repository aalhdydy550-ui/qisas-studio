#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""مراقبة ترند/منافسين للقصص — تكييف نمط مراقبة قنوات Y2A-Auto.

عندهم: مراقبة قنوات/كلمات لاكتشاف فيديوهات جديدة وإعادة
نشرها. عندنا (جولة التكييف الشامل 2026-12-12) الهدف معكوس:
اكتشاف قصص رائجة جديدة عند المنافسين لاستلهام قصص أصلية،
بلا تنزيل وبلا إعادة نشر وبلا كوكيز — مدخلها قائمة فيديوهات
عامة بصيغة trend-scout نفسها (بحث/بيانات عامة يجمعها
المنسّق)، ومخرجها مرشحون جدد بعد:

- **فلتر كلمات مقتبسة**: عبارات بين علامتي تنصيص تُطابَق
  حرفيًا، وكلمات مفردة تُطابَق كلماتٍ؛ وضع any (أي كلمة)
  أو all (كلها) — فلتر العنوان عندهم معاد بناؤه لخطنا.
- **قائمة مراقبة قنوات**: قنوات منافسة مسماة تُرفع أولويتها
  لا تُستبعد غيرها (الاكتشاف لا الحصر).
- **إزالة تكرار مقابل طابورنا**: عنوان يطابق قصة في الطابور
  (تطبيع عربي: تشكيل/همزات/تاء مربوطة) يُستبعد معلنًا بسبب
  «موجود في الطابور» — لا اقتراح لقصة عندنا أصلًا.
- **ترتيب بالأداء**: مشاهدات/ساعة إن توفرت العمر، وإلا
  المشاهدات الخام؛ بلا اختراع أرقام غائبة.

وحدة نقية: قوائم داخلة، تقرير خارج؛ بلا شبكة.
"""
import re

_QUOTED = re.compile(r'"([^"]+)"|«([^»]+)»')
_DIACRITICS = re.compile(r"[ً-ٰٟ]")
_NON_WORD = re.compile(r"[^\w؀-ۿ]+", re.UNICODE)


def normalize_arabic(text):
    """تطبيع عربي للمطابقة: تشكيل يُحذف، همزات/تاء/ألف مقصورة تُوحَّد."""
    text = _DIACRITICS.sub("", str(text or ""))
    text = (text.replace("إ", "ا").replace("أ", "ا")
            .replace("آ", "ا").replace("ة", "ه")
            .replace("ى", "ي").replace("ؤ", "و")
            .replace("ئ", "ي"))
    text = _NON_WORD.sub(" ", text.lower())
    return re.sub(r"\s+", " ", text).strip()


def parse_keyword_filter(text):
    """حلّل نص فلتر: عبارات مقتبسة حرفية + كلمات مفردة.

    يرجع {"phrases": [...], "words": [...]} مطبّعة عربيًا.
    """
    phrases, rest = [], str(text or "")
    for match in _QUOTED.finditer(rest):
        phrase = normalize_arabic(match.group(1) or match.group(2))
        if phrase:
            phrases.append(phrase)
    rest = _QUOTED.sub(" ", rest)
    words = [normalize_arabic(w) for w in re.split(r"[,،\s]+", rest)]
    return {"phrases": phrases,
            "words": [w for w in words if w]}


def title_matches(title, keyword_filter, mode="any"):
    """هل يطابق العنوان الفلتر؟ any=أي عنصر، all=كل العناصر."""
    if mode not in ("any", "all"):
        raise ValueError("وضع الفلتر any أو all (وصل: %s)" % mode)
    elements = (list(keyword_filter.get("phrases") or [])
                + list(keyword_filter.get("words") or []))
    if not elements:
        return True
    normalized = normalize_arabic(title)
    padded = " %s " % normalized
    hits = [(" %s " % element) in padded or element in normalized
            for element in elements]
    return all(hits) if mode == "all" else any(hits)


def queue_titles(queue_text):
    """عناوين قصص من نص ملف الطابور (أسطر مرقمة/عناوين)."""
    titles = []
    for line in (queue_text or "").splitlines():
        line = line.strip()
        match = re.match(r"^(?:#+\s*)?(?:\d+\s*[.)\-–]\s*)?(.+)$",
                         line)
        if not match:
            continue
        title = match.group(1).strip(" -*#")
        # أسطر الطابور الوصفية الطويلة ليست عناوين قصص.
        if title and len(title) <= 120:
            titles.append(title)
    return titles


def _score(video):
    views = video.get("views")
    if not isinstance(views, (int, float)) or views < 0:
        return 0.0
    age_hours = video.get("age_hours")
    if isinstance(age_hours, (int, float)) and age_hours > 0:
        return views / age_hours
    return float(views)


def watch_trends(videos, queue_text="", keywords="", mode="any",
                 watch_channels=None, top_n=10):
    """رشّح قصصًا رائجة جديدة ليست في طابورنا.

    videos: [{title, channel?, views?, age_hours?, url?}].
    يرجع {"candidates": [...], "excluded": [{title, reason}],
    "total": N} — الاستبعاد معلن بسبب لا صامت.
    """
    keyword_filter = parse_keyword_filter(keywords)
    known = {normalize_arabic(t) for t in queue_titles(queue_text)}
    watch = {normalize_arabic(c) for c in (watch_channels or [])}
    candidates, excluded = [], []
    for video in videos or []:
        title = str((video or {}).get("title") or "").strip()
        if not title:
            excluded.append({"title": title, "reason": "بلا عنوان"})
            continue
        if normalize_arabic(title) in known:
            excluded.append({"title": title,
                             "reason": "موجود في الطابور"})
            continue
        if not title_matches(title, keyword_filter, mode):
            excluded.append({"title": title,
                             "reason": "لا يطابق فلتر الكلمات"})
            continue
        channel = str(video.get("channel") or "")
        candidates.append({
            "title": title, "channel": channel,
            "url": video.get("url") or "",
            "views": video.get("views"),
            "score": round(_score(video), 2),
            "watched_channel": normalize_arabic(channel) in watch,
        })
    candidates.sort(
        key=lambda c: (c["watched_channel"], c["score"]),
        reverse=True)
    return {"candidates": candidates[:top_n],
            "excluded": excluded,
            "total": len(videos or [])}


def format_report(result):
    """تقرير عربي لمرشحي مراقبة الترند."""
    lines = ["مراقبة الترند — %d مرشحًا جديدًا من %d فيديو "
             "(استُبعد %d):"
             % (len(result["candidates"]), result["total"],
                len(result["excluded"]))]
    for i, cand in enumerate(result["candidates"], 1):
        mark = " ★قناة مراقبة" if cand["watched_channel"] else ""
        lines.append("%d) %s — %s (نقاط %.0f)%s"
                     % (i, cand["title"],
                        cand["channel"] or "قناة غير مسماة",
                        cand["score"], mark))
        if cand["url"]:
            lines.append("   %s" % cand["url"])
    lines.append("المرشحون لاستلهام قصص أصلية فقط — بلا تنزيل "
                 "وبلا إعادة نشر.")
    return "\n".join(lines)
