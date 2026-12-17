#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""إعادة تدوير المحتوى — مسودات من أفضل فيديوهاتنا بأرقام حقيقية.

يأخذ أفضل فيديوهاتنا بالمشاهدات الفعلية (ملف أرقام JSON
من سجلاتنا، أو قناة يوتيوب الرسمية بمفتاح المستخدم) ويجهّز
لكلٍّ منها مسودة مراجعة واحدة فيها: نص بطاقة/فيديو اقتباس،
ومقال مدونة بهيكل جديد، وسؤال نقاش مفتوح — **مسودات فقط،
لا نشر تلقائي أبدًا**، وبلا نسخ نص القصة/الكابشن المنشور
حرفيًا (العبرة إن وُجدت في السجل تُعاد صياغتها قالبًا،
وغيابها يُعلَّم «يحتاج كتابة» بدل اختراع عبرة).

كل مسودة تحمل مصدرها وأرقامها ودرجة تشابهها مع نص المصدر
(فحص ذاتي عبر lib.similarity_guard) حتى يراجع الإنسان وهو
يعرف أنها مشتقة لا مكررة.
"""
import json
import os
import re

from lib import similarity_guard as _sim

DEFAULT_CHANNEL = ""  # من config: metrics.youtube_channel
DRAFT_HEADER = ("<!-- مسودة إعادة تدوير للمراجعة فقط — لا نشر "
                "تلقائي. راجع وحرّر قبل أي استعمال. -->")


class RecycleError(ValueError):
    """خطأ إعادة تدوير (رسالته عربية)."""


def _views(video):
    value = video.get("views")
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise RecycleError(
            "فيديو بلا مشاهدات رقمية حقيقية: %s — لا ترتيب "
            "بأرقام مخترعة" % (video.get("title") or "?"))
    return value


def load_metrics_file(path):
    """ملف أرقام JSON: قائمة أو {videos: [...]} بعناصر
    {title, views, likes?, comments?, url?, moral?, story?,
    question?} — المشاهدات الرقمية إلزامية لكل عنصر."""
    path = os.path.abspath(os.path.expanduser(str(path or "")))
    if not os.path.isfile(path):
        raise RecycleError("ملف أرقام الفيديوهات غير موجود: %s" % path)
    with open(path, encoding="utf-8") as f:
        raw = f.read()
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        raise RecycleError(
            "JSON أرقام الفيديوهات مشوّه في %s (سطر %d): %s"
            % (path, e.lineno, e.msg))
    videos = data if isinstance(data, list) else (
        data.get("videos") or data.get("posts") or [])
    if not videos:
        raise RecycleError("ملف الأرقام فارغ: %s" % path)
    for video in videos:
        if not isinstance(video, dict) or not video.get("title"):
            raise RecycleError("عنصر أرقام بلا عنوان في %s" % path)
        _views(video)
    return videos


def fetch_youtube_top(channel=None, latest=50,
                      client=None):
    """أحدث فيديوهات قناتنا الرسمية بأرقامها (حصة ~3 وحدات).

    client قابل للحقن للاختبار؛ بلا حقن يُبنى من مفتاح
    المستخدم المحفوظ — غياب المفتاح خطأ عربي صريح. القناة
    من config (metrics.youtube_channel) إن لم تُمرَّر؛
    غيابها خطأ «غير مضبوط» لا قناة مالك مضمّنة.
    """
    if channel is None:
        from lib import metrics_board as _mb
        channel = _mb.resolve_settings()["youtube_channel"]
    if not channel:
        raise RecycleError(
            "غير مضبوط: ضع metrics.youtube_channel في "
            "config.yaml (مثال: @yourchannel) أو مرّر --channel")
    if client is None:
        from lib import yt_official
        client = yt_official.YtOfficial()
    result = client.channel(channel, latest=latest)
    videos = result.get("latest_videos") or []
    if not videos:
        raise RecycleError("لا فيديوهات في قناة %s" % channel)
    return videos


def top_videos(videos, top=5):
    """الأعلى مشاهدات أولًا — بلا إعادة ترتيب بأي رقم آخر."""
    if int(top) < 1:
        raise RecycleError("عدد الأفضل يجب أن يكون 1 فأكثر")
    return sorted(videos, key=lambda v: -_views(v))[:int(top)]


def _slug(title):
    text = re.sub(r"[^\w؀-ۿ]+", "-", str(title or ""),
                  flags=re.UNICODE).strip("-")
    return (text[:60].strip("-") or "video")


def draft_for(video, rank=1):
    """مسودة مراجعة واحدة لفيديو: اقتباس + مدونة + لغز.

    لا تنسخ نص القصة/الكابشن؛ العبرة المسجلة تُقدَّم قالبًا
    للتحرير، وغيابها يُعلَّم صراحة. درجة التشابه مع نص
    المصدر تُحسب وتُرفق دليلًا أنها مشتقة لا مكررة.
    """
    title = str(video.get("title") or "").strip()
    views = int(_views(video))
    moral = str(video.get("moral") or "").strip()
    question = str(video.get("question") or "").strip()
    url = str(video.get("url") or "").strip()
    quote = moral or ("[يحتاج كتابة عبرة من القصة — لا عبرة "
                      "مسجلة في السجل، ولم تُخترع واحدة]")
    # صيغة الخيارات المرقمة محذوفة نهائيًا 2026-12-17: سؤال
    # مسجل بها يُستبدل بسؤال مفتوح لا يُعاد إنتاجه.
    if question and re.search(
            r"اكتب\s*1\b[^؟?\n]{0,60}?(?:أو|او)\s*2\b|1\s*ولا\s*2"
            r"|اكتب\s*رقمك|1\s*=.*2\s*=", question):
        question = ""
    riddle = question or (
        "لو كنت مكان بطل «%s»، كنت هتعمل إيه؟ "
        "[حرّر السؤال من أحداث القصة قبل النشر]" % title)
    lines = [
        DRAFT_HEADER,
        "# مسودة إعادة تدوير #%d — %s" % (rank, title),
        "",
        "- المصدر: %s" % (url or "سجل أرقام محلي"),
        "- المشاهدات الحقيقية: %s" % format(views, ","),
    ]
    if video.get("likes") is not None:
        lines.append("- الإعجاب: %s" % video["likes"])
    if video.get("comments") is not None:
        lines.append("- التعليقات: %s" % video["comments"])
    lines += [
        "",
        "## 1) بطاقة/فيديو اقتباس (مسودة)",
        "",
        quote,
        "",
        "## 2) مقال مدونة (مسودة بهيكل جديد)",
        "",
        "### %s — ماذا تعلّمنا؟" % title,
        "",
        "[افتتاحية جديدة بصياغتك: لماذا لمست هذه القصة "
        "%s مشاهدًا؟ لا تنسخ كابشن الفيديو.]"
        % format(views, ","),
        "",
        "- الموقف في سطرين بصياغة جديدة",
        "- لحظة الانقلاب وما كشفته",
        "- العبرة العملية للقارئ اليوم",
        "- سؤال ختامي يدعو للتعليق",
        "",
        "شاهد القصة كاملة: %s" % (url or "[رابط الفيديو]"),
        "",
        "## 3) سؤال نقاش مفتوح (مسودة)",
        "",
        riddle,
        "",
    ]
    text = "\n".join(lines)
    source_text = "\n".join(
        str(video.get(k) or "") for k in
        ("title", "story", "caption", "moral"))
    score = _sim.similarity(text, source_text)
    return {"rank": rank, "title": title, "views": views,
            "url": url, "slug": _slug(title), "draft": text,
            "similarity_to_source": score,
            "needs_moral": not bool(moral)}


def build_drafts(videos, top=5, out_dir=None):
    """مسودات الأفضل؛ كتابة ملفات فقط عند out_dir صريح.

    الكتابة لا تنشر شيئًا — ملفات Markdown للمراجعة في
    مجلد يختاره المشغّل، واسم فريد لا يكتب فوق مسودة سابقة.
    """
    drafts = [draft_for(v, rank=i + 1)
              for i, v in enumerate(top_videos(videos, top))]
    written = []
    if out_dir:
        out_dir = os.path.abspath(os.path.expanduser(out_dir))
        os.makedirs(out_dir, exist_ok=True)
        for draft in drafts:
            base = "recycle-%02d-%s" % (draft["rank"],
                                        draft["slug"])
            path = os.path.join(out_dir, base + ".md")
            suffix = 2
            while os.path.exists(path):
                path = os.path.join(
                    out_dir, "%s-%d.md" % (base, suffix))
                suffix += 1
            with open(path, "w", encoding="utf-8") as f:
                f.write(draft["draft"])
            draft["path"] = path
            written.append(path)
    return {"count": len(drafts), "drafts": drafts,
            "written": written,
            "note": "مسودات للمراجعة فقط — لا نشر تلقائي"}
