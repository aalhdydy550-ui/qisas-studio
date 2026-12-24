# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""أنماط «حواس» محلية — من الصفر (2026-12-24).

المصدر: منشور مجموعة فيسبوك 23 ديسمبر 2026 «6 مشاريع
مفتوحة المصدر تركب لـ Muse عينين وودان وبُق» (YOLO،
PaddleOCR، Whisper، Silero VAD، CosyVoice، Piper)؛ قُرئ
المنشور وتعليقاته، وتُحقق من التراخيص من صفحات المشاريع
الرسمية ومقارنات مستقلة بتاريخ 18 ديسمبر 2026:
YOLO من Ultralytics برخصة AGPL-3.0 (التجاري المغلق يحتاج
رخصة Enterprise مدفوعة)، وCosyVoice ‏Apache-2.0 مع ملاحظة
«أغراض أكاديمية» غامضة عند بعض المصادر، وPiper محركه
GPL-3.0 وكل صوت برخصته، وWhisper وPaddleOCR وSilero VAD
برخص متساهلة. أرقام النجوم في المنشور تسويقية لم تُعتمد.

ما عندنا أصلًا: faster-whisper (سمع/تفريغ) وPiper (بُق
احتياطي لا بديل عن عمر). الناقص المفيد لخطنا: قراءة نص
داخل صورة (OCR) لفحص إطار الافتتاح والمصغرة ولوحات
المانجا، وكشف مقاطع الكلام (VAD) لحدود عبارات الكابشن
وقياس استقبال التسجيل، وكشف أجسام/وجوه لفحص بند 36.

الأنماط المبنية هنا من الصفر بلا تثبيت أي مشروع:
(1) جرد حواس وبوابة ترخيص فشل مغلق قبل أي تثبيت مستقبلي؛
(2) VAD طاقة بسيط على عينات PCM يعطي مقاطع كلام ونسبة
سكوت لقياس الاستقبال وحدود العبارات — قياس فقط، لا يمس
تسجيل عمر ولا يقصّ صمته أبدًا؛
(3) بوابة نص OCR: نص مقروء من صورة يُقارن بالممنوع
والمتوقع فشلًا مغلقًا (عربي في لوحة مانجا للرفع، نص أعلى
الصورة، كلمة هوك غائبة من المصغرة)؛
(4) بوابة خصوصية الحواس: الحواس تعمل على ملفات سلّمها
المستخدم أو جلسة صريحة فقط، لا كاميرا/ميكروفون دائم ولا
تسجيل حياة — تعليق الخصوصية في المنشور نفسه كان محقًا.
"""

from __future__ import annotations

import math

# جرد الحواس الست: (الحاسة، الأداة، الرخصة، عندنا؟، الحكم)
SENSES = (
    ("رؤية-أجسام", "YOLO (Ultralytics)", "AGPL-3.0", False,
     "لا تثبيت: AGPL يلزم فتح المشروع كله أو رخصة مدفوعة؛ "
     "عند حاجة مثبتة بديل Apache-2.0 مثل YOLOX/RT-DETR"),
    ("رؤية-نص", "PaddleOCR", "Apache-2.0", False,
     "مرشح عند حاجة مثبتة لفحص نص الصور محليًا بلا حساب"),
    ("سمع-تفريغ", "Whisper", "MIT", True,
     "عندنا faster-whisper أصلًا؛ لا تثبيت جديد"),
    ("سمع-كشف-كلام", "Silero VAD", "MIT", False,
     "نمطه مبني هنا بطاقة بسيطة؛ تثبيته عند حاجة أدق مثبتة"),
    ("بُق-استنساخ", "CosyVoice", "Apache-2.0*", False,
     "لا: استنساخ صوت لا يحل محل عمر أبدًا، وملاحظة "
     "«أكاديمي فقط» غامضة فشل مغلق"),
    ("بُق-نطق", "Piper", "GPL-3.0 + رخصة كل صوت", True,
     "مثبت أصلًا احتياطيًا؛ صوت عمر الأصلي دائمًا"),
)


def sense_inventory() -> list[dict]:
    """جرد الحواس: ما عندنا، وما ناقص، وحكم كل أداة."""
    return [
        {"sense": sense, "tool": tool, "license": lic,
         "present": present, "verdict": verdict}
        for sense, tool, lic, present, verdict in SENSES
    ]


def license_gate(tool: str, *, commercial_closed: bool = True) -> dict:
    """بوابة ترخيص قبل تثبيت أي «حاسة» — فشل مغلق عند الغموض."""
    name = (tool or "").strip().lower()
    if not name:
        return {"passed": False, "reason": "أداة غير مسماة"}
    for _sense, known, lic, _present, _verdict in SENSES:
        if name in known.lower():
            if lic.startswith("AGPL") and commercial_closed:
                return {"passed": False,
                        "reason": f"{known} برخصة {lic}: الاستخدام "
                                  "المغلق/التجاري يحتاج فتح المشروع "
                                  "كله أو رخصة مدفوعة"}
            if lic.endswith("*"):
                return {"passed": False,
                        "reason": f"{known} رخصته {lic} مع ملاحظة "
                                  "غامضة؛ الغموض رفض حتى يتوثق"}
            if lic.startswith("GPL"):
                return {"passed": False,
                        "reason": f"{known} برخصة {lic}: التضمين "
                                  "يجرّ التزامات GPL وكل صوت برخصته"}
            return {"passed": True,
                    "reason": f"{known} برخصة {lic} متساهلة؛ "
                              "التثبيت محليًا بلا حساب بعد فحص ساكن"}
    return {"passed": False,
            "reason": "أداة غير موثقة في الجرد؛ لا تثبيت بلا "
                      "تحقق ترخيص من مصدرها الرسمي"}


def vad_segments(samples, sample_rate: int, *,
                 frame_ms: int = 30, threshold_ratio: float = 0.08,
                 min_speech_ms: int = 120,
                 min_silence_ms: int = 240) -> dict:
    """كشف مقاطع كلام بطاقة إطار — قياس فقط لا يعدّل الصوت.

    samples: عينات PCM أحادية في [-1, 1]. يعيد مقاطع
    (بداية، نهاية) بالثواني ونسبة السكوت. صوت ثابت الطاقة
    كله أو صمت كله يعيد مقطعًا واحدًا أو صفرًا بصراحة.
    """
    if sample_rate <= 0 or frame_ms <= 0:
        return {"passed": False, "reason": "معدل/إطار غير صالح",
                "segments": [], "silence_ratio": None}
    data = [float(s) for s in samples]
    if not data or any(not math.isfinite(s) for s in data):
        return {"passed": False, "reason": "عينات فارغة/غير منتهية",
                "segments": [], "silence_ratio": None}
    frame = max(1, int(sample_rate * frame_ms / 1000))
    energies = []
    for start in range(0, len(data), frame):
        chunk = data[start:start + frame]
        energies.append(math.sqrt(sum(s * s for s in chunk) / len(chunk)))
    peak = max(energies)
    if peak <= 0:
        return {"passed": True, "reason": "صمت كامل",
                "segments": [], "silence_ratio": 1.0}
    threshold = peak * threshold_ratio
    voiced = [e >= threshold for e in energies]
    # دمج فجوات سكوت قصيرة وحذف ومضات كلام أقصر من الحد
    min_sil = max(1, round(min_silence_ms / frame_ms))
    min_sp = max(1, round(min_speech_ms / frame_ms))
    merged = list(voiced)
    run = 0
    for i, v in enumerate(voiced):
        run = 0 if v else run + 1
        if v and 0 < run <= min_sil and i - run > 0:
            for j in range(i - run, i):
                merged[j] = True
    segments = []
    i = 0
    while i < len(merged):
        if merged[i]:
            j = i
            while j < len(merged) and merged[j]:
                j += 1
            if j - i >= min_sp:
                segments.append((round(i * frame / sample_rate, 3),
                                 round(min(j * frame, len(data))
                                       / sample_rate, 3)))
            i = j
        else:
            i += 1
    speech = sum(end - start for start, end in segments)
    total = len(data) / sample_rate
    return {"passed": True, "reason": f"{len(segments)} مقطع كلام",
            "segments": segments,
            "silence_ratio": round(1 - speech / total, 4) if total else None}


def ocr_text_gate(ocr_text: str, *, forbidden=(), required=(),
                  forbid_arabic: bool = False) -> dict:
    """بوابة نص مقروء من صورة — فشل مغلق.

    forbidden: عبارات لا يجوز ظهورها (نص أعلى الصورة، طُعم).
    required: كلمات يجب ظهورها (كلمة الهوك في المصغرة).
    forbid_arabic: لوحات مانجا للرفع بلا عربي.
    OCR فارغ مع required = فشل، لا نجاح صامت.
    """
    text = (ocr_text or "").strip()
    problems = []
    for phrase in forbidden:
        if phrase and phrase in text:
            problems.append(f"نص ممنوع ظاهر: {phrase}")
    for word in required:
        if word and word not in text:
            problems.append(f"كلمة مطلوبة غائبة: {word}")
    if forbid_arabic and any("\u0600" <= ch <= "\u06ff" for ch in text):
        problems.append("حروف عربية في صورة يجب أن تخلو منها")
    return {"passed": not problems,
            "reason": "؛ ".join(problems) if problems else "نص الصورة سليم"}


def senses_privacy_gate(*, source: str, always_on: bool = False,
                        explicit_session: bool = False) -> dict:
    """الحواس على ملفات مسلّمة أو جلسة صريحة فقط — لا مراقبة دائمة."""
    if always_on:
        return {"passed": False,
                "reason": "كاميرا/ميكروفون دائم مرفوض: لا تسجيل حياة"}
    if source == "file":
        return {"passed": True,
                "reason": "ملف سلّمه المستخدم؛ معالجة محلية"}
    if source in ("camera", "microphone") and explicit_session:
        return {"passed": True,
                "reason": "جلسة صريحة مؤقتة بطلب المستخدم"}
    return {"passed": False,
            "reason": "مصدر حاسة غير مصرّح؛ ملف مسلّم أو جلسة صريحة فقط"}


def plan_senses(cfg=None) -> dict:
    """خطة الحواس اليومية: جرد وحكم، بلا شبكة وبلا إنفاق."""
    inventory = sense_inventory()
    present = [s["tool"] for s in inventory if s["present"]]
    missing = [s["tool"] for s in inventory if not s["present"]]
    return {
        "paid": False, "network": False,
        "inventory": inventory,
        "detail_ar": (
            "حواس محلية: عندنا %s؛ الناقص %s بأنماط مبنية "
            "من الصفر (VAD طاقة وبوابة نص OCR وخصوصية) "
            "وبوابة ترخيص قبل أي تثبيت — لا كاميرا/ميكروفون "
            "دائم ولا بديل عن عمر"
            % ("، ".join(present), "، ".join(missing))),
    }
