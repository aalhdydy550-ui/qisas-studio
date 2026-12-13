#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""أنماط استنساخ الصوت — تجهيز وفحص محلي فقط، بلا توليف وبلا شبكة.

مسح x-half/voice-clone-tts (2026-12-13): حزمة صوت بمقطع مرجعي
قصير 3–10ث + نصه الحرفي، تقطيع النص الطويل عند حدود الجمل،
وكشف صيغة الناتج الفعلية من البايتات لا الامتداد. أُعيد بناؤها
من الصفر هنا مع بوابة موافقة صريحة: لا حزمة صالحة بلا إقرار
«own» أو «consented». التوليف نفسه خارج هذه الوحدة — نموذج أو
خدمة قرار مستقل للمستخدم، ولا يُرفع أي مقطع لأي جهة من هنا.
"""
import os
import re
import struct
import wave

REF_MIN_SECONDS = 3.0
REF_MAX_SECONDS = 10.0
CHUNK_MAX_CHARS = 120
_PLACEHOLDERS = ("placeholder", "todo", "اكتب النص هنا", "النص هنا")


class VoiceCloneError(ValueError):
    """خطأ تجهيز/فحص (رسالته عربية)."""


def _read_text(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read().strip()


def check_pack(pack_dir):
    """فحص حزمة صوت: ref.wav + prompt.txt + consent.txt.

    يرجع قاموس تقرير؛ يرفع VoiceCloneError عند نقص بنيوي
    (ملف غائب، موافقة غائبة/غير صالحة، نص placeholder).
    مشاكل الجودة تحذيرات لا أخطاء.
    """
    if not os.path.isdir(pack_dir):
        raise VoiceCloneError("مجلد الحزمة غير موجود: %s" % pack_dir)
    ref = os.path.join(pack_dir, "ref.wav")
    prompt = os.path.join(pack_dir, "prompt.txt")
    consent = os.path.join(pack_dir, "consent.txt")
    for path, label in ((ref, "المقطع المرجعي ref.wav"),
                        (prompt, "النص الحرفي prompt.txt"),
                        (consent, "إقرار الموافقة consent.txt")):
        if not os.path.isfile(path):
            raise VoiceCloneError("الحزمة ناقصة: %s غير موجود" % label)
    consent_text = _read_text(consent)
    first = consent_text.splitlines()[0].strip().lower() \
        if consent_text else ""
    if first not in ("own", "consented"):
        raise VoiceCloneError(
            "إقرار الموافقة غير صالح: أول سطر يجب أن يكون own "
            "(صوت المستخدم) أو consented (موافقة صاحب الصوت)")
    if first == "consented" and len(consent_text.splitlines()) < 2:
        raise VoiceCloneError(
            "موافقة بلا تفاصيل: أضف اسم صاحب الصوت وتاريخ "
            "الموافقة ونطاقها في أسطر تالية")
    prompt_text = _read_text(prompt)
    if not prompt_text or any(p in prompt_text.lower()
                              for p in _PLACEHOLDERS):
        raise VoiceCloneError(
            "النص الحرفي فارغ أو placeholder — اكتب نص المقطع "
            "حرفًا بحرف")
    warnings = []
    try:
        with wave.open(ref, "rb") as wav:
            frames = wav.getnframes()
            rate = wav.getframerate()
            channels = wav.getnchannels()
            width = wav.getsampwidth()
            raw = wav.readframes(frames)
    except (wave.Error, EOFError, OSError) as e:
        raise VoiceCloneError(
            "المقطع المرجعي ليس WAV صالحًا: %s (%s)" % (ref, e))
    if not rate:
        raise VoiceCloneError("المقطع المرجعي بلا معدل عينة")
    duration = frames / float(rate)
    if duration < REF_MIN_SECONDS or duration > REF_MAX_SECONDS:
        warnings.append(
            "مدة المقطع %.1fث خارج النطاق المثالي 3–10ث" % duration)
    if channels != 1:
        warnings.append("المقطع %d قنوات — الأحادي أنظف للاستنساخ"
                        % channels)
    if rate < 16000:
        warnings.append("معدل العينة %d منخفض — 16000+ أفضل" % rate)
    silence_ratio, clipped_ratio = _level_stats(raw, width)
    if silence_ratio > 0.4:
        warnings.append(
            "الصمت %.0f%% من المقطع — قصّ الفراغات" % (silence_ratio * 100))
    if clipped_ratio > 0.01:
        warnings.append(
            "قصّ صوتي (clipping) في %.1f%% من العينات — أعد التسجيل "
            "بمستوى أخفض" % (clipped_ratio * 100))
    # كثافة النص: كلام عربي طبيعي ~10-16 حرفًا/ثانية مع المسافات.
    density = len(prompt_text) / duration if duration else 0
    if density < 5 or density > 25:
        warnings.append(
            "كثافة النص %.0f حرف/ثانية غير معتادة — تأكد أن "
            "prompt.txt هو نص المقطع نفسه حرفًا بحرف" % density)
    return {"ok": True, "pack": pack_dir, "consent": first,
            "duration_seconds": round(duration, 2),
            "sample_rate": rate, "channels": channels,
            "prompt_chars": len(prompt_text),
            "silence_ratio": round(silence_ratio, 3),
            "clipped_ratio": round(clipped_ratio, 4),
            "warnings": warnings}


def _level_stats(raw, width):
    """نسبتا الصمت والقصّ من عينات PCM (8/16/32 بت)."""
    if width == 2:
        count = len(raw) // 2
        if not count:
            return 1.0, 0.0
        samples = struct.unpack("<%dh" % count, raw[:count * 2])
        peak = 32767
    elif width == 1:
        if not raw:
            return 1.0, 0.0
        samples = [b - 128 for b in raw]
        peak = 127
    elif width == 4:
        count = len(raw) // 4
        if not count:
            return 1.0, 0.0
        samples = struct.unpack("<%di" % count, raw[:count * 4])
        peak = 2147483647
    else:
        return 0.0, 0.0
    silence = sum(1 for s in samples if abs(s) < peak * 0.01)
    clipped = sum(1 for s in samples if abs(s) >= peak * 0.999)
    return silence / len(samples), clipped / len(samples)


_SENTENCE_SPLIT = re.compile(r"(?<=[.!؟?…])\s+|\n+")


def plan_text(text, max_chars=CHUNK_MAX_CHARS):
    """خطة تقطيع نص للتوليف: قطع عند حدود الجمل ≤ max_chars.

    يرجع {chunks, warnings} — تحذير أرقام/لاتيني قد تُقرأ
    بغير المتوقع، وجمل بلا ترقيم ختامي.
    """
    text = (text or "").strip()
    if not text:
        raise VoiceCloneError("النص فارغ — لا شيء لتخطيطه")
    sentences = [s.strip() for s in _SENTENCE_SPLIT.split(text)
                 if s and s.strip()]
    chunks = []
    current = ""
    for sentence in sentences:
        pieces = _hard_split(sentence, max_chars)
        for piece in pieces:
            if current and len(current) + 1 + len(piece) > max_chars:
                chunks.append(current)
                current = piece
            else:
                current = (current + " " + piece).strip()
    if current:
        chunks.append(current)
    warnings = []
    if re.search(r"\d", text):
        warnings.append(
            "النص فيه أرقام — اكتبها كما تُنطق إن كان النطق مهمًا")
    if re.search(r"[A-Za-z]{2,}", text):
        warnings.append(
            "النص فيه كلمات لاتينية — قد تُقرأ بغير المتوقع؛ "
            "عرّبها صوتيًا إن لزم")
    if not re.search(r"[.!؟?…]\s*$", text):
        warnings.append("النص بلا علامة ترقيم ختامية — أضف نقطة")
    return {"chunks": chunks, "chunk_count": len(chunks),
            "total_chars": len(text), "warnings": warnings}


def _hard_split(sentence, max_chars):
    if len(sentence) <= max_chars:
        return [sentence]
    pieces, rest = [], sentence
    while len(rest) > max_chars:
        cut = rest.rfind(" ", 0, max_chars)
        if cut <= 0:
            cut = max_chars
        pieces.append(rest[:cut].strip())
        rest = rest[cut:].strip()
    if rest:
        pieces.append(rest)
    return pieces


def sniff_format(path):
    """كشف صيغة ملف صوت من بصمته لا امتداده.

    يرجع {format, extension_matches, suggested_path}.
    """
    if not os.path.isfile(path):
        raise VoiceCloneError("الملف غير موجود: %s" % path)
    with open(path, "rb") as fh:
        head = fh.read(16)
    fmt = "unknown"
    if head[:4] == b"RIFF" and head[8:12] == b"WAVE":
        fmt = "wav"
    elif head[:3] == b"ID3" or head[:2] in (b"\xff\xfb", b"\xff\xf3",
                                            b"\xff\xf2"):
        fmt = "mp3"
    elif head[:4] == b"OggS":
        fmt = "ogg"
    elif head[:4] == b"fLaC":
        fmt = "flac"
    ext = os.path.splitext(path)[1].lstrip(".").lower()
    matches = (fmt == ext)
    suggested = path if matches or fmt == "unknown" else \
        os.path.splitext(path)[0] + "." + fmt
    return {"file": path, "format": fmt, "extension": ext,
            "extension_matches": matches,
            "suggested_path": suggested}
