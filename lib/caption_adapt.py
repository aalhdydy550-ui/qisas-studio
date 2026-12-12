#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""معالجة كابشن لاحقة وترجمته — تكييف أنماط Y2A-Auto.

عندهم: معالجة ترجمة لاحقة (تقسيم سطر طويل، تطبيع ترقيم،
فلترة حشو، دمج فجوات) وترجمة ترجمات بالذكاء مع فحص جودة.

تكييفنا (جولة التكييف الشامل 2026-12-12) يحترم ثابت خطنا:
الكابشن عبارات مقاسة من الصوت عبارة بعبارة — فلا حذف كلمات
منطوقة (حشو ASR عندنا كلام راوٍ حقيقي) ولا إعادة توقيت.
المسموح بنيوي/عرضي فقط:

- **تطبيع ترقيم**: مسافات قبل علامات الترقيم العربية تُزال،
  وتكرار العلامات يُختصر، و«...» تصير «…» في العرض.
- **تقسيم سطر طويل للعرض**: سطر فوق حد حروف يُكسر عند حد
  عبارة طبيعي بـ``\\N`` دون تغيير التوقيت أو الكلمات.
- **دمج عبارات صفرية المدة** في جارتها التالية نصًا (لا
  توقيت جديد يُخترع: تبقى بداية التالية ونهايتها).
- **ترجمة كابشننا** (عربي ← إنجليزي لترجمات يوتيوب) عبر
  chat_fn محقون، بالتوقيتات نفسها حرفيًا، وعدد عبارات ثابت:
  ردّ بعدد مختلف يُرفض كاملًا (لا إزاحة صامتة للتزامن).

وحدة نقية: عبارات داخلة، عبارات/تقرير خارج؛ بلا شبكة.
"""
import re

_PUNCT_SPACE = re.compile(r"\s+([،؛؟!.:])")
_PUNCT_REPEAT = re.compile(r"([،؛؟!])\1+")
_ELLIPSIS = re.compile(r"\.{3,}")


def normalize_punctuation(text):
    """تطبيع ترقيم عرضي: لا كلمة تُحذف ولا تُضاف."""
    text = _ELLIPSIS.sub("…", str(text or ""))
    text = _PUNCT_SPACE.sub(r"\1", text)
    text = _PUNCT_REPEAT.sub(r"\1", text)
    return re.sub(r"\s+", " ", text).strip()


def split_long_line(text, max_chars=42):
    """اكسر سطرًا طويلًا عند أقرب حد عبارة لمنتصفه بـ\\N.

    الكلمات والتوقيت كما هي؛ الكسر عرضي فقط. سطر ضمن الحد
    يرجع كما هو.
    """
    text = str(text or "").strip()
    if len(text) <= max_chars or "\\N" in text:
        return text
    words = text.split()
    if len(words) < 2:
        return text
    best, best_gap = None, None
    running = 0
    for i, word in enumerate(words[:-1]):
        running += len(word) + 1
        gap = abs(len(text) - 2 * running)
        # تفضيل الكسر بعد علامة ترقيم عند تساوي القرب تقريبًا.
        bonus = -4 if word.endswith(("،", "؛", ".")) else 0
        if best_gap is None or gap + bonus < best_gap:
            best, best_gap = i + 1, gap + bonus
    return " ".join(words[:best]) + "\\N" + " ".join(words[best:])


def postprocess_cues(cues, max_chars=42):
    """عالج عبارات بنيويًا؛ أعد (عبارات جديدة، تقرير تغييرات).

    صفرية المدة تُدمج نصًا في التالية (أو السابقة إن كانت
    الأخيرة)؛ الترقيم يُطبَّع؛ الطويل يُكسر عرضيًا. توقيتات
    العبارات الباقية لا تتغير أبدًا.
    """
    changes = {"punctuation": 0, "split": 0, "merged_zero": 0}
    cleaned = []
    for cue in cues or []:
        text = normalize_punctuation(cue.get("text", ""))
        if text != str(cue.get("text", "")).strip():
            changes["punctuation"] += 1
        cleaned.append({"start": cue["start"], "end": cue["end"],
                        "text": text})
    merged = []
    pending_zero = []
    for cue in cleaned:
        if cue["end"] - cue["start"] <= 0 and cue["text"]:
            pending_zero.append(cue["text"])
            changes["merged_zero"] += 1
            continue
        if pending_zero:
            cue = dict(cue)
            cue["text"] = " ".join(pending_zero + [cue["text"]])
            pending_zero = []
        merged.append(cue)
    if pending_zero and merged:
        merged[-1] = dict(merged[-1])
        merged[-1]["text"] = " ".join(
            [merged[-1]["text"]] + pending_zero)
    result = []
    for cue in merged:
        split = split_long_line(cue["text"], max_chars=max_chars)
        if split != cue["text"]:
            changes["split"] += 1
        result.append({"start": cue["start"], "end": cue["end"],
                       "text": split})
    return result, changes


def format_srt(cues):
    """عبارات ← نص SRT (توقيتات كما هي)."""
    def stamp(seconds):
        ms = int(round(float(seconds) * 1000))
        h, rem = divmod(ms, 3600000)
        m, rem = divmod(rem, 60000)
        s, ms = divmod(rem, 1000)
        return "%02d:%02d:%02d,%03d" % (h, m, s, ms)

    blocks = []
    for i, cue in enumerate(cues or [], 1):
        text = str(cue["text"]).replace("\\N", "\n")
        blocks.append("%d\n%s --> %s\n%s"
                      % (i, stamp(cue["start"]), stamp(cue["end"]),
                         text))
    return "\n\n".join(blocks) + ("\n" if blocks else "")


TRANSLATE_PROMPT = (
    "ترجم عبارات الكابشن العربية التالية إلى {lang} لترجمات "
    "يوتيوب. أعد كل عبارة في سطر مستقل بنفس الترتيب والعدد "
    "({count} سطرًا بالضبط)، بلا ترقيم وبلا شرح:\n{lines}")


def translate_cues(cues, chat_fn, target_lang="English"):
    """ترجم نصوص العبارات مع تثبيت التوقيت والعدد.

    chat_fn(prompt) -> نص؛ رد بعدد أسطر مختلف عن عدد
    العبارات ← ValueError (لا إزاحة تزامن صامتة).
    """
    cues = list(cues or [])
    if not cues:
        return []
    lines = "\n".join(str(c["text"]).replace("\\N", " ")
                      for c in cues)
    reply = chat_fn(TRANSLATE_PROMPT.format(
        lang=target_lang, count=len(cues), lines=lines))
    translated = [line.strip() for line in
                  str(reply or "").splitlines() if line.strip()]
    if len(translated) != len(cues):
        raise ValueError(
            "ترجمة الكابشن رجعت %d سطرًا بدل %d — رُفضت حتى "
            "لا ينزاح التزامن" % (len(translated), len(cues)))
    return [{"start": cue["start"], "end": cue["end"],
             "text": text}
            for cue, text in zip(cues, translated)]
