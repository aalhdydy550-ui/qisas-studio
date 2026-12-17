#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""صوت الراوي عمر محسن — التسجيل الأصلي فقط.

قرار المستخدم 2026-12-17 «خد الاصلي بس»: لا توليد ولا
استنساخ ولا تعديل طبقة/إيقاع/مستوى. يُستخدم ملف التسجيل
الأصلي نفسه حرفيًا، وفقط عندما يطابق النص المطلوب نصَّ ذلك
التسجيل. أي نص جديد بلا تسجيل أصلي مطابق يُرفض صراحة حتى
يصل تسجيل عمر نفسه لذلك النص — لا بديل مستنسخ صامت.

حزمة الصوت خارج المستودع (تسجيلات لا تُدفع أبدًا):
``~/workspace/studio-work/voice-clone/collab-omar/`` وفيها
``consent.txt`` (أول سطر ``consented``) ومجلد ``recordings/``
بأزواج ``<الاسم>.wav`` + ``<الاسم>.txt`` (نص التسجيل
الحرفي). التسجيل الوحيد المتاح عند كتابة هذا (2026-12-17)
هو قصة «عم صابر والدكان» ‏40.8 ثانية؛ لذلك لا يمكن سرد
قصة جديدة بصوت عمر حتى يصل تسجيل أصلي لها.
"""
import os
import re
import shutil
import tempfile
import unicodedata

PACK_DIR = os.path.expanduser(
    "~/workspace/studio-work/voice-clone/collab-omar")
RECORDINGS_DIRNAME = "recordings"
ORIGINAL_ONLY = True
# اعتماد المستخدم 2026-12-17 «اعتمد الصوت ده في الفيديوهات»:
# عمر هو الراوي المعتمد أولًا في كل فيديو، ضمن حد الأصلي بس —
# يُستخدم فقط بتسجيل أصلي مطابق للنص، وبلا تسجيل مطابق لا
# استنساخ: يرجع الخط إلى Piper صراحة حتى لا يتوقف النشر،
# ويُسجَّل أن السكربت يحتاج تسجيل عمر الأصلي.
ADOPTED_IN_VIDEOS = True
SCRIPT_REQUIREMENT = (
    "كل سكربت جديد يحتاج تسجيل عمر محسن الأصلي للنص النهائي "
    "حرفيًا كما سيُنطق (الهوك + الجسم + العبرة، والسؤال الختامي "
    "إن وُجد في النص نفسه)، ملف WAV واحد بصوته كما هو بلا "
    "موسيقى وبلا تعديل، مع ملف .txt بنفس الاسم فيه النص "
    "الحرفي، يوضعان في مجلد التعاون ثم recordings/ في حزمة "
    "الصوت. أي تغيير في النص بعد التسجيل يحتاج إعادة تسجيل؛ "
    "وبلا تسجيل مطابق يُستخدم Piper مؤقتًا ولا يُستنسخ الصوت.")


class OmarVoiceError(Exception):
    """خطأ في صوت عمر محسن (رسالته عربية)."""


def _normalize(text):
    """تطبيع للمطابقة فقط: تشكيل/ترقيم/مسافات لا تغيّر الكلمات."""
    text = unicodedata.normalize("NFKC", str(text or ""))
    text = re.sub(r"[\u064b-\u065f\u0670\u0640]", "", text)
    text = re.sub(r"[^\w\s]", " ", text, flags=re.UNICODE)
    return " ".join(text.split()).casefold()


def recordings(pack_dir=PACK_DIR):
    """قائمة (مسار التسجيل الأصلي، نصه) من مجلد recordings/."""
    folder = os.path.join(pack_dir, RECORDINGS_DIRNAME)
    found = []
    if not os.path.isdir(folder):
        return found
    for name in sorted(os.listdir(folder)):
        if not name.lower().endswith(".wav"):
            continue
        wav = os.path.join(folder, name)
        txt = os.path.splitext(wav)[0] + ".txt"
        if os.path.isfile(txt):
            with open(txt, encoding="utf-8") as fh:
                found.append((wav, fh.read().strip()))
    return found


def check_pack(pack_dir=PACK_DIR):
    """تحقق من الموافقة ووجود تسجيل أصلي واحد على الأقل بنصه."""
    consent = os.path.join(pack_dir, "consent.txt")
    if not os.path.isfile(consent):
        raise OmarVoiceError(
            "حزمة صوت عمر محسن ناقصة: consent.txt غير موجود في %s"
            % pack_dir)
    with open(consent, encoding="utf-8") as fh:
        first = fh.readline().strip()
    if first != "consented":
        raise OmarVoiceError(
            "موافقة صوت عمر محسن غير موثقة (consent.txt أول سطر "
            "يجب أن يكون consented) — لا استخدام بلا موافقة")
    if not recordings(pack_dir):
        raise OmarVoiceError(
            "لا يوجد تسجيل أصلي لعمر محسن بنصه في %s/%s — "
            "الأصلي فقط، بلا توليد أو استنساخ"
            % (pack_dir, RECORDINGS_DIRNAME))
    return True


def find_original(text, pack_dir=PACK_DIR):
    """مسار التسجيل الأصلي المطابق للنص، أو None."""
    wanted = _normalize(text)
    if not wanted:
        return None
    for wav, transcript in recordings(pack_dir):
        if _normalize(transcript) == wanted:
            return wav
    return None


def synthesize(text, out_path=None, timeout=None, pack_dir=PACK_DIR):
    """انسخ التسجيل الأصلي المطابق كما هو إلى out_path.

    الاسم باقٍ لتوافق المستدعين، لكن لا توليد هنا إطلاقًا:
    نسخ بايتات الملف الأصلي نفسه، بلا إعادة ترميز أو توحيد
    مستوى أو تغيير طبقة/إيقاع. نص بلا تسجيل مطابق = رفض.
    """
    if not text or not str(text).strip():
        raise OmarVoiceError("نص السرد فارغ")
    check_pack(pack_dir)
    source = find_original(text, pack_dir)
    if source is None:
        raise OmarVoiceError(
            "لا يوجد تسجيل أصلي لعمر محسن لهذا النص — "
            "الأصلي فقط بلا توليد أو استنساخ؛ يلزم تسجيل "
            "عمر نفسه للنص قبل استخدامه راويًا له")
    out_path = out_path or tempfile.mktemp(
        prefix="omar-original-", suffix=".wav")
    out_path = os.path.abspath(os.path.expanduser(out_path))
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    if os.path.abspath(source) != out_path:
        shutil.copyfile(source, out_path)
    return out_path


def resolve_adopted(text, pack_dir=PACK_DIR):
    """حسم الصوت المعتمد لنص: عمر إن وُجد تسجيله الأصلي
    المطابق، وإلا Piper مع سبب صريح ومتطلب التسجيل — لا
    استنساخ ولا صمت عن البديل."""
    try:
        check_pack(pack_dir)
        original = find_original(text, pack_dir)
    except OmarVoiceError as e:
        return {"voice": "piper", "original": None,
                "fallback_reason": str(e),
                "recording_requirement": SCRIPT_REQUIREMENT}
    if original:
        return {"voice": "omar", "original": original,
                "fallback_reason": None,
                "recording_requirement": None}
    return {"voice": "piper", "original": None,
            "fallback_reason": (
                "لا يوجد تسجيل أصلي لعمر محسن لهذا النص بعد"),
            "recording_requirement": SCRIPT_REQUIREMENT}
