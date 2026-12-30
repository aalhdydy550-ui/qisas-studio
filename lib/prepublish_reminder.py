#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""تذكير ما قبل الموعد — جولة Ibrahim (v0.1.67)، المرحلة 7.

قبل كل موعد (مدخل: الموعد) يطبع قائمة فحص المشاهد
(هوك، وضوح، كابشن، أول تعليق — من قائمة الفحص
`~/workspace/studio-work/facebook/pre-publish-checklist.md`)
+ حالة الأصول من فحص الحارس ``check`` (قراءة فقط —
استدعاء ``publish_guard.check`` فقط) وينبّه عبر
``notify.notify_once``. بلا نشر.

قائمة الفحص الكاملة (10 معايير من ملف القائمة — نص
الأسئلة كما فيها):
  1 الهوك، 2 الوضوح، 3 القراءة، 4 الصوت، 5 الكابشن،
  6 أول تعليق، 7 المصغّرة/الصورة، 8 الدعوة،
  9 التوقيت والطول، 10 السلامة.

التنبيه واحد مؤقت لكل موعد في اليوم (مفتاح
``prepublish-reminder:<routine>:<time>:<YYYY-MM-DD>``
أو بلا روتين ``...:<time>:<YYYY-MM-DD>``) عبر قناة
السجل فقط؛ ولا إرسال خارجي في هذه الوحدة إطلاقًا.
الأمر (`ops remind`) يُربط في T9 — هذه الوحدة دوال
فقط، بلا ربط CLI.

إصلاح تدقيق 29 ديسمبر 2026 (سبب الجديد): أُزيل مفتاح
إزالة بالروتين وحده كان يكتم موعدًا ثانيًا بنفس
الروتين، وتذكيرٌ بعد الفوات بلا علامة، وعدُّ ``None``
من دالة التنبيه «أُرسل»؛ الجديد مفتاح بالروتين والوقت
معًا، وحقلا ``late``/``minutes_late`` بعلامة في النص
والرسالة، و``notified`` لا يصدق إلا بـ``True`` صريحة.
"""
import math
import os
from datetime import datetime
from zoneinfo import ZoneInfo

from lib import notify as notify_lib
from lib import publish_guard as publish_guard_lib
from lib import publish_readiness as publish_readiness_lib

__all__ = [
    "PrepublishReminderError",
    "CHECKLIST_ITEMS",
    "default_runs_dir",
    "checklist_items",
    "checklist_text",
    "normalize_slot",
    "remind",
    "readiness_for_slot",
    "format_reminder",
]

CAIRO = ZoneInfo("Africa/Cairo")

# قائمة فحص المشاهد — نص الأسئلة من ملف قائمة الفحص
# (pre-publish-checklist.md)، بلا اختصار يغيّر معناها.
CHECKLIST_ITEMS = (
    {"id": "hook",
     "title": "الهوك",
     "question": "هل أول 3 ثوانٍ (أو أول سطرين) تصدم أو "
                 "تثير فضولًا؟ بلا مقدمات."},
    {"id": "clarity",
     "title": "الوضوح",
     "question": "هل المشاهد يفهم الموضوع في 5 ثوانٍ؟ "
                 "بلا غموض."},
    {"id": "readability",
     "title": "القراءة",
     "question": "هل الكتابة على الشاشة مقروءة ومتزامنة، "
                 "وتحت الصورة فقط، وبلا أخطاء لغوية أو "
                 "تشكيل؟"},
    {"id": "audio",
     "title": "الصوت",
     "question": "هل الراوي واضح وبسرعة مناسبة؟ بلا صمت "
                 "طويل في المنتصف."},
    {"id": "caption",
     "title": "الكابشن",
     "question": "هل يبدأ بالهوك، ويشرح الفرضية، وينتهي "
                 "بدعوة واضحة + هاشتاجات؟"},
    {"id": "first_comment",
     "title": "أول تعليق",
     "question": "هل يبدأ بالعبرة/العنوان ويدعو للرد بسؤال "
                 "مفتوح بلا خيارات مرقمة (محذوفة 2026-12-17)؟"},
    {"id": "thumbnail",
     "title": "المصغّرة/الصورة",
     "question": "هل النص العربي سليم ومقروء، والشخصيات "
                 "والمشاهد متسقة، وبلا نص مخبوز بالخطأ؟"},
    {"id": "call_to_action",
     "title": "الدعوة",
     "question": "هل المطلوب من المشاهد واضح (تابع/اقرأ/"
                 "شارك/احفظ) وغير مزعج؟"},
    {"id": "timing",
     "title": "التوقيت والطول",
     "question": "هل الطول ضمن الصيغة (شورت 50–60 ث) "
                 "والموعد هو موعد النشر المعتاد؟"},
    {"id": "safety",
     "title": "السلامة",
     "question": "لا محتوى منقول بلا حقوق، لا وعود كاذبة، "
                 "لا بوابات متابعة."},
)


class PrepublishReminderError(Exception):
    """خطأ في تذكير ما قبل الموعد (رسالته عربية)."""


def default_runs_dir():
    """مجلد runs الافتراضي: runs/ بجانب مجلد lib هذا."""
    return os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "runs")


def checklist_items():
    """قائمة فحص المشاهد كاملة (نسخة — 10 معايير)."""
    return [dict(item) for item in CHECKLIST_ITEMS]


def checklist_text():
    """قائمة فحص المشاهد نصًا عربيًا مرقّمًا."""
    lines = ["قائمة فحص المشاهد قبل النشر:"]
    for number, item in enumerate(CHECKLIST_ITEMS, start=1):
        lines.append("%d. %s — %s"
                     % (number, item["title"], item["question"]))
    return "\n".join(lines)


def _coerce_now(now):
    """وحّد now (datetime/نص ISO/بلا قيمة) إلى datetime القاهرة."""
    if now is None:
        return datetime.now(tz=CAIRO)
    if isinstance(now, datetime):
        moment = now
        if moment.tzinfo is None:
            moment = moment.replace(tzinfo=CAIRO)
        return moment.astimezone(CAIRO)
    if isinstance(now, str) and now.strip():
        try:
            moment = datetime.fromisoformat(now.strip())
        except ValueError:
            raise PrepublishReminderError(
                "وقت غير صالح: %s" % now)
        if moment.tzinfo is None:
            moment = moment.replace(tzinfo=CAIRO)
        return moment.astimezone(CAIRO)
    raise PrepublishReminderError("وقت غير صالح: %r" % (now,))


def _parse_time(value):
    """نص HH:MM ← (ساعة، دقيقة)، أو None لصيغة خاطئة."""
    if not isinstance(value, str):
        return None
    parts = value.strip().split(":")
    if len(parts) != 2:
        return None
    try:
        hour, minute = int(parts[0]), int(parts[1])
    except ValueError:
        return None
    if not (0 <= hour <= 23 and 0 <= minute <= 59):
        return None
    return hour, minute


def normalize_slot(slot):
    """وحّد الموعد إلى {time, routine, label}.

    slot: نص "HH:MM" أو قاموس {time, routine, label}.
    صيغة وقت خاطئة ترفع خطأ عربيًا بدل تذكير مشوّه.
    """
    if isinstance(slot, str):
        time_text = slot.strip()
        routine = None
        label = time_text
    elif isinstance(slot, dict):
        time_text = str(slot.get("time") or "").strip()
        routine = slot.get("routine")
        label = str(slot.get("label") or routine or time_text)
    else:
        raise PrepublishReminderError(
            "موعد غير صالح: %r (مرّر HH:MM أو قاموسًا فيه time)"
            % (slot,))
    parsed = _parse_time(time_text)
    if parsed is None:
        raise PrepublishReminderError(
            "صيغة موعد غير صالحة: %s (الصيغة HH:MM)" % time_text)
    if routine is not None and not isinstance(routine, str):
        raise PrepublishReminderError(
            "روتين غير صالح: %r (نص أو بلا قيمة)" % (routine,))
    # وقت قانوني HH:MM: ‏9:00 و09:00 موعد واحد بمفتاح
    # إزالة واحد، لا تذكيران لموعد واحد.
    canonical_time = "%02d:%02d" % parsed
    if label == time_text:
        label = canonical_time
    return {"time": canonical_time,
            "routine": routine.strip() if routine else None,
            "label": label}


def _check_asset(asset, check_fn):
    """افحص الأصل بالحارس (قراءة فقط)؛ ارجع حالة الفحص.

    asset بلا قيمة ← لم يُفحص (بلا أصل محدد). فحص ناجح
    ← {"checked": True, "ok": True, ...}؛ ورفض الحارس
    ← {"checked": True, "ok": False, "error": <عربي>}.
    """
    if asset is None:
        return {"checked": False,
                "reason": "بلا أصل محدد — افحص الأصل يدويًا "
                          "قبل النشر"}
    try:
        result = check_fn(asset)
    except publish_guard_lib.PublishGuardError as exc:
        return {"checked": True, "ok": False,
                "error": str(exc)}
    except Exception as exc:  # noqa: BLE001 — فشل الفحص
        # نفسه يُبلَّغ لا يُرمى: بلا فحص سليم لا نشر آمن.
        return {"checked": True, "ok": False,
                "error": "تعذّر فحص الأصل: %s" % exc}
    if isinstance(result, dict):
        return {"checked": True, "ok": bool(result.get("ok")),
                "platform": result.get("platform"),
                "checks": list(result.get("checks") or [])}
    return {"checked": True, "ok": False,
            "error": "فحص الحارس أرجع نتيجة غير متوقعة"}


def remind(slot, asset=None, runs_dir=None, now=None,
           notify_fn=None, check_fn=None, preflights=None):
    """ذكّر قبل موعد: قائمة فحص + حالة أصول + تنبيه واحد.

    slot: موعد (نص HH:MM أو قاموس — انظر normalize_slot).
    asset: أصل يُفحص بالحارس (قاموس) أو None بلا فحص.
    check_fn: تجاوز قابل للحقن check_fn(asset) — افتراضيًا
    ``publish_guard.check`` مع preflights المحقونة.
    notify_fn: تجاوز قابل للحقن
    notify_fn(key, message, channel, runs_dir).

    ترجع {"slot", "due", "late", "minutes_late",
    "checklist", "asset_status", "notified", "text"} —
    وnotified=False في التشغيل الثاني على الموعد نفسه
    في اليوم (تذكير واحد مؤقت لكل روتين+وقت)، ولا
    تصدق إلا إن رجعت دالة التنبيه True صريحة (None
    ليست إرسالًا). تذكير عند الموعد أو بعده late=True
    بعلامة تأخر في النص والرسالة، لا تذكير «قبل» كاذب.
    """
    base = os.path.abspath(os.path.expanduser(
        runs_dir or default_runs_dir()))
    moment = _coerce_now(now)
    normalized = normalize_slot(slot)
    hour, minute = _parse_time(normalized["time"])
    due = moment.replace(hour=hour, minute=minute, second=0,
                         microsecond=0)
    check = check_fn or (lambda asset_value:
                         publish_guard_lib.check(
                             asset_value, preflights=preflights))
    asset_status = _check_asset(asset, check)
    late = moment >= due
    minutes_late = math.floor(
        (moment - due).total_seconds() / 60) if late else 0
    result = {"slot": normalized,
              "due": due.isoformat(timespec="seconds"),
              "late": late,
              "minutes_late": minutes_late,
              "checklist": checklist_items(),
              "asset_status": asset_status,
              "notified": False}
    result["text"] = format_reminder(result)
    # الروتين والوقت معًا: موعدان بنفس الروتين (صباحي
    # ومسائي) تذكيران، لا يكتم الأولُ الثاني.
    key_part = ("%s:%s" % (normalized["routine"],
                           normalized["time"])
                if normalized["routine"]
                else normalized["time"])
    notify_key = "prepublish-reminder:%s:%s" % (
        key_part, due.date().isoformat())
    send = notify_fn or (lambda key, message, channel, runs_dir:
                         notify_lib.notify_once(
                             key, message, channel=channel,
                             runs_dir=runs_dir))
    if late:
        message = ("تذكير متأخر: فات موعد النشر %s (%s) "
                   "منذ %d دقيقة — راجع قائمة فحص المشاهد "
                   "الآن وسجّل سبب التأخر."
                   % (normalized["label"], normalized["time"],
                      minutes_late))
    else:
        message = ("تذكير قبل موعد النشر %s (%s): راجع "
                   "قائمة فحص المشاهد قبل النشر."
                   % (normalized["label"], normalized["time"]))
    if asset_status.get("checked") \
            and not asset_status.get("ok"):
        message += " تنبيه: فحص الأصل رفض: %s" \
            % asset_status.get("error")
    sent = send(notify_key, message, "log", base)
    # True الصريحة وحدها إرسال مثبت: None/قيمة غامضة
    # ليست «أُرسل» (فشل مغلق في التسمية).
    result["notified"] = sent is True
    result["notify_unproven"] = sent is not True \
        and sent is not False
    result["notify_key"] = notify_key
    return result


def format_reminder(result):
    """نسّق نتيجة التذكير نصًا عربيًا كاملًا للطباعة."""
    result = result or {}
    slot = result.get("slot") or {}
    lines = ["تذكير قبل موعد النشر: %s (%s)"
             % (slot.get("label") or "بلا اسم",
                slot.get("time") or "بلا وقت")]
    if result.get("due"):
        lines.append("الموعد: %s" % result["due"])
    if result.get("late"):
        lines.append(
            "تنبيه تأخر: هذا التذكير بعد الموعد بـ%d دقيقة "
            "— ليس تذكيرًا قبل النشر"
            % int(result.get("minutes_late") or 0))
    lines.append("")
    lines.append(checklist_text())
    lines.append("")
    asset_status = result.get("asset_status") or {}
    if not asset_status.get("checked"):
        lines.append("حالة الأصول: %s"
                     % (asset_status.get("reason")
                        or "لم تُفحص"))
    elif asset_status.get("ok"):
        checks = asset_status.get("checks") or []
        lines.append("حالة الأصول: سليمة — فحص الحارس ناجح "
                     "(%s)" % ("، ".join(checks) if checks
                               else "بلا تفاصيل"))
    else:
        lines.append("حالة الأصول: مرفوضة — %s"
                     % (asset_status.get("error")
                        or "فحص الحارس رفض الأصل"))
    return "\n".join(lines)


def readiness_for_slot(slot, spec, now=None, log_path=None,
                       youtube_session_source=None,
                       **readiness_kwargs):
    """فحص جاهزية قبل الموعد بوقت كافٍ — بلا نشر فعلي.

    المستهلك الإنتاجي لـ``publish_readiness.check_readiness``
    (درس تأخر 25 ديسمبر 2026: العائق يُكتشف قبل الموعد لا
    عنده): يدمج اسم الموعد/وقته من ``normalize_slot`` في
    spec إن غابا، ويسجّل أي تعثر سطر JSONL بصيغة
    ``publish_lateness`` إن أُعطي ``log_path``. لموعد
    يوتيوب يُمرَّر ``youtube_session_source`` (مصدر دليل
    browser_check لحظي قبل الموعد، اختياري) إلى
    ``check_readiness`` فيصل مجسّ الجلسة عبر
    ``as_session_probe``؛ بلاه الحكم «غير متاح» صراحة
    بالسبب — لا مفتاح API ولا توكن قديم يثبتان الجلسة
    (التفصيل في ``publish_readiness._youtube_session_probe``).
    لموعد فيسبوك يُمرَّر ``todays_posts`` عبر
    readiness_kwargs (قائمة منشورات الصفحة اليوم مقروءة
    حيًا عند المستدعي، أو في spec مع title/hook) فيحظر
    حارس المكرر فتح بطاقة/نشر ثانٍ بـduplicate_blocked
    (درس «الحلاق» 27 ديسمبر 2026 نُشر مرتين 22:33)؛
    تعذّرت القائمة فالحكم «غير متاح» لا صفرًا ولا حظر.
    جدولة الاستدعاء قبل كل موعد (كرون/يومي) توصيل
    المنسّق — لا أمر CLI جديد هنا.
    """
    normalized = normalize_slot(slot)
    merged = dict(spec or {})
    merged.setdefault("slot", normalized["label"])
    merged.setdefault("planned", normalized["time"])
    result = publish_readiness_lib.check_readiness(
        merged, now=now,
        youtube_session_source=youtube_session_source,
        **readiness_kwargs)
    if log_path:
        publish_readiness_lib.log_readiness(result, log_path)
    return result
