#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""بحث يوتيوب نظيف — أنماط منشور «Free YouTube API» (2026-12-13).

المنشور يعرض Monid: سوق بيانات مدفوع يجمع من صفحات يوتيوب
نفسها، يحتاج حسابًا ومفتاحًا، ويحتفظ بالطلبات ونتائجها.
الأداة مرفوضة (جمع طرف ثالث + حساب/مفتاح + احتفاظ بالبيانات).
الأنماط النظيفة المعاد بناؤها من الصفر، على بيانات يملكها
المستخدم أو يجمعها بمسارات رسمية/عامة مشروعة، بلا شبكة:

- **تعدين أسئلة الجمهور**: تعليقات داخلة -> أسئلة متكررة
  مجمّعة بالتطبيع العربي، مرتبة بالتكرار والإعجاب، كأفكار
  فيديو تالٍ. لا جلب ولا حساب.
- **هضم نص بالتوقيت**: مقاطع SRT/VTT/JSON يملكها المستخدم
  -> فصول زمنية وملخص استخلاصي حتمي (جمل مفتاحية بتكرار
  الكلمات) ولحظات ذروة. لا تنزيل نصوص فيديوهات الغير.
- **دفتر حصص**: حساب طلبات مقابل حد ساعة/يوم وإعادة ضبط
  UTC — لأي واجهة مجانية محدودة، قبل أن يفاجئك الحد.
- **خط تحليل عند التعريف**: `analysis_plan` لا يقبل إلا
  بيانات رسمية معرَّفة (بوابة `yt_official`) ويخرج خطوات
  هوك/عنوان/احتفاظ/تقليد مشروع بلا شبكة؛ غير المعرَّف
  يُرفض مغلقًا ولا يُستنتج منه شيء.
"""
import re
from collections import Counter
from datetime import datetime, timedelta, timezone

_DIACRITICS = re.compile(r"[ً-ٰٟ]")
_QUESTION_START = ("كيف", "ليه", "لماذا", "ايه", "إيه", "ما", "ماذا",
                   "هل", "امتى", "إمتى", "فين", "أين", "مين", "من",
                   "كم", "أي", "اي", "لو", "عايز", "عاوز", "ممكن")
_STOP = set("في من إلى الى على عن أن ان ما لا لم لن هو هي كان "
            "مع بعد قبل عند لدى بين غير كل أي اي هذا هذه ذلك "
            "the a an and or of to in is it for on with as at by".split())


def normalize_ar(text):
    text = _DIACRITICS.sub("", str(text or ""))
    text = (text.replace("إ", "ا").replace("أ", "ا").replace("آ", "ا")
            .replace("ة", "ه").replace("ى", "ي").replace("ؤ", "و")
            .replace("ئ", "ي"))
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s؟?]", " ", text)).strip().lower()


def _is_question(text):
    t = str(text or "").strip()
    if "؟" in t or "?" in t:
        return True
    first = normalize_ar(t).split(" ")[0] if t else ""
    return first in {normalize_ar(w) for w in _QUESTION_START}


def mine_questions(comments, top_n=10, min_count=1):
    """comments: [{text, likes}] أو نصوص. يرجع أسئلة مجمّعة."""
    groups = {}
    total = 0
    for c in comments or []:
        if isinstance(c, dict):
            text, likes = c.get("text", ""), int(c.get("likes") or 0)
        else:
            text, likes = str(c), 0
        if not _is_question(text):
            continue
        total += 1
        key = normalize_ar(text).rstrip("؟?").strip()
        if not key:
            continue
        g = groups.setdefault(key, {"question": text.strip(),
                                    "count": 0, "likes": 0})
        g["count"] += 1
        g["likes"] += likes
        if len(text.strip()) > len(g["question"]):
            g["question"] = text.strip()
    ranked = sorted((g for g in groups.values()
                     if g["count"] >= min_count),
                    key=lambda g: (-g["count"], -g["likes"],
                                   g["question"]))
    return {"questions_found": total, "unique": len(groups),
            "top": ranked[:top_n]}


_TS = re.compile(r"(?:(\d+):)?(\d{1,2}):(\d{2})[.,](\d{3})")


def _ts_seconds(m):
    h, mi, s, ms = m.groups()
    return int(h or 0) * 3600 + int(mi) * 60 + int(s) + int(ms) / 1000


def parse_transcript(text):
    """SRT/VTT/نص بسيط -> [{start, end, text}]."""
    segments, cur = [], None
    for line in str(text or "").splitlines():
        line = line.strip()
        if "-->" in line:
            times = _TS.findall(line)
            if len(times) >= 2:
                cur = {"start": _ts_seconds(_TS.search(line)),
                       "end": _ts_seconds(list(_TS.finditer(line))[1]),
                       "text": ""}
                segments.append(cur)
            continue
        if not line or line.isdigit() or line.upper().startswith("WEBVTT"):
            continue
        line = re.sub(r"<[^>]+>", "", line)
        if cur is None:
            cur = {"start": 0.0, "end": 0.0, "text": ""}
            segments.append(cur)
        cur["text"] = (cur["text"] + " " + line).strip()
    return [s for s in segments if s["text"]]


def digest_transcript(segments, chapter_seconds=120, top_sentences=5):
    """فصول زمنية + جمل مفتاحية استخلاصية حتمية."""
    segs = [s for s in (segments or []) if s.get("text")]
    if not segs:
        return {"segments": 0, "duration": 0, "chapters": [],
                "key_sentences": []}
    duration = max(float(s.get("end") or s.get("start") or 0)
                   for s in segs)
    chapters = []
    for s in segs:
        idx = int(float(s.get("start") or 0) // chapter_seconds)
        while len(chapters) <= idx:
            chapters.append({"start": len(chapters) * chapter_seconds,
                             "text": ""})
        chapters[idx]["text"] = (chapters[idx]["text"] + " "
                                 + s["text"]).strip()
    chapters = [{"start": c["start"],
                 "preview": c["text"][:120]} for c in chapters
                if c["text"]]
    words = Counter(w for s in segs
                    for w in normalize_ar(s["text"]).split()
                    if w not in _STOP and len(w) > 2)
    scored = []
    for s in segs:
        ws = [w for w in normalize_ar(s["text"]).split()
              if w not in _STOP and len(w) > 2]
        score = sum(words[w] for w in set(ws)) / max(len(ws), 1)
        scored.append((score, float(s.get("start") or 0), s["text"]))
    scored.sort(key=lambda x: (-x[0], x[1]))
    key = [{"start": st, "text": t}
           for _, st, t in sorted(scored[:top_sentences],
                                  key=lambda x: x[1])]
    return {"segments": len(segs), "duration": duration,
            "chapters": chapters, "key_sentences": key,
            "top_words": [w for w, _ in words.most_common(10)]}


def quota_status(events, now=None, per_hour=50, per_day=200):
    """events: طوابع ISO لطلبات سابقة. حد ساعة/يوم UTC."""
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    stamps = []
    for e in events or []:
        try:
            t = datetime.fromisoformat(str(e).replace("Z", "+00:00"))
        except ValueError:
            continue
        if t.tzinfo is None:
            t = t.replace(tzinfo=timezone.utc)
        stamps.append(t)
    hour = sum(1 for t in stamps if now - timedelta(hours=1) < t <= now)
    day = sum(1 for t in stamps
              if t.date() == now.date() and t <= now)
    reset = (now + timedelta(days=1)).replace(
        hour=0, minute=0, second=0, microsecond=0)
    return {"used_hour": hour, "limit_hour": per_hour,
            "left_hour": max(per_hour - hour, 0),
            "used_day": day, "limit_day": per_day,
            "left_day": max(per_day - day, 0),
            "allowed": hour < per_hour and day < per_day,
            "resets_at_utc": reset.isoformat()}


def analysis_plan(metadata):
    """خط تحليل جاهز عند التعريف الرسمي فقط — بلا شبكة.

    المدخل بيانات معرَّفة رسميًا (عنوان، قناة، مدة، ومشاهدات
    إن توفرت) كما ترجع من `yt_official.YtOfficial.video`.
    أي نقص تعريف يفشل مغلقًا بـUnidentifiedVideoError بسبب
    مسمّى، فلا خطوات ولا استنتاج عن فيديو مجهول. الخطة
    خطوات فحص معتادة (هوك/عنوان/احتفاظ/تقليد مشروع) تُنفَّذ
    بمشاهدة مشروعة وبيانات رسمية — لا تنزيل ولا تجاوز،
    ولا ادعاء عن محتوى لم يُشاهد.
    """
    from lib import yt_official as _yo
    video = _yo.require_identified_video(
        metadata, require_duration=True)
    duration = video["duration"]
    views = video["views"]
    steps = [
        {"key": "hook", "title_ar": "الهوك",
         "action_ar": "شاهد أول 5 ثوانٍ مشاهدة مشروعة وسجّل "
                      "الجملة/الصورة الأولى حرفيًا، وقارنها بوعد "
                      "العنوان: فعل ونتيجة وخطر/موعد أم جملة عامة؟"},
        {"key": "title", "title_ar": "العنوان",
         "action_ar": "حلّل «%s» (%d حرفًا): كلمة بحث واحدة "
                      "واضحة؟ فضول بلا كذب؟ أول 40 حرفًا تحمل "
                      "التوتر لا التصنيف؟"
                      % (video["title"], len(video["title"]))},
        {"key": "retention", "title_ar": "الاحتفاظ",
         "action_ar": "المدة %s ثانية%s: حدّد نقاط التسرب "
                      "المحتملة (خلفية قبل الثانية 10، تكرار، "
                      "عبرة مبكرة) وقارنها بأرقام احتفاظنا "
                      "المقاسة لا بانطباع."
                      % (("%g" % duration),
                         (" والمشاهدات %d" % views)
                         if views is not None
                         else " والمشاهدات غير متوفرة رسميًا "
                              "فلا تُقدَّر")},
        {"key": "lawful_imitation", "title_ar": "التقليد المشروع",
         "action_ar": "خذ النمط فقط (بنية هوك/إيقاع/سؤال مفتوح) "
                      "وأعد بناءه من الصفر بقصة ونص وصوت "
                      "ومشاهد خاصة بنا — لا نسخ نص/صورة/صوت "
                      "ولا تنزيل من الفيديو."},
    ]
    return {
        "identified": True,
        "network": False,
        "video_id": video["video_id"],
        "title": video["title"],
        "channel": video["channel"],
        "duration": duration,
        "views": views,
        "share_url": video["url"],
        "steps": steps,
        "conclusions": [],
        "note_ar": "خطة فحص فقط: لا استنتاج عن المحتوى قبل "
                   "المشاهدة المشروعة والقياس.",
    }


def format_analysis_plan(plan):
    lines = ["تحليل معرَّف: %s | %s | %s"
             % (plan["title"], plan["channel"], plan["share_url"])]
    for step in plan["steps"]:
        lines.append("- %s: %s"
                     % (step["title_ar"], step["action_ar"]))
    lines.append(plan["note_ar"])
    return "\n".join(lines)


def format_questions(result):
    lines = ["أسئلة الجمهور: %d سؤالًا، %d فريدًا"
             % (result["questions_found"], result["unique"])]
    for g in result["top"]:
        lines.append("- (×%d، %d إعجاب) %s"
                     % (g["count"], g["likes"], g["question"]))
    return "\n".join(lines)


def format_digest(result):
    lines = ["النص: %d مقطعًا، %.0f ثانية"
             % (result["segments"], result["duration"])]
    for c in result["chapters"]:
        lines.append("- %02d:%02d %s" % (c["start"] // 60,
                                         c["start"] % 60,
                                         c["preview"]))
    lines.append("جمل مفتاحية:")
    for k in result["key_sentences"]:
        lines.append("  [%02d:%02d] %s" % (k["start"] // 60,
                                            k["start"] % 60,
                                            k["text"]))
    return "\n".join(lines)
