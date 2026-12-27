#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""فحص جاهزية قبل كل موعد نشر — يكشف التعثر قبل الموعد لا عنده.

الدرس (25 ديسمبر 2026): نُشر «حاتم» 16:18 بدل 15:00
(إعادة تشغيل خدمة) و«رجع مراته» 20:51 بدل 20:30 (انتظار
بطاقة)، وكل موعد اكتشف عائقه عند وقته فصار التأخر قدرًا
لا إنذارًا. ``publish_lateness`` في ``lib/self_improvement``
يقيس التأخر بعد وقوعه؛ هذه الوحدة تفحص قبله بوقت كافٍ
(افتراضيًا 45 دقيقة) أربعة شروط، وكل شرط بحكم صريح:

1. تسجيل عمر مطابق موجود: ``script_text`` المجمّد يُطابَق
   بتسجيله الأصلي عبر ``omar_voice.find_original`` (الأصلي
   فقط، بلا توليد/استنساخ/بديل)، أو مسار تسجيل صريح موجود
   غير فارغ. بلا أيهما = غير جاهز (فشل مغلق).
2. حزمة كاملة: كل ملف في ``required_files`` موجود غير
   فارغ (أو أسماء نسبية تحت ``pack_dir``). بلا قائمة =
   غير مثبت، لا افتراض اكتمال.
3. كابشنات سليمة: كل كابشن (``caption`` أو ``captions``
   {منصة: نص}) غير فارغ، بلا «اكتب 1 أو 2» وأخواتها
   (معضلة محذوفة على المنصات الثلاث)، وبلا جمل محظورة
   عند ``caption_check.check_caption``.
4. جلسة نشر متاحة: مجسّ محقون ``session_probe(platform)``
   يرجع True/قاموسًا فيه ok، أو الافتراضي حسب المنصة
   ومسار النشر الفعلي ``publish_route`` (فيسبوك:
   ``facebook_token_preflight`` قراءة فقط؛ تيك توك
   افتراضيًا مسار ``browser`` — الرفع الفعلي من متصفح
   صاحب الحساب بحزمة جاهزة، فلا توكن Content Posting
   API مطلوب ولا يحجب غيابُه الجاهزية: الفحص استشاري
   يسمّي أن جلسة المتصفح تُثبت لحظة الرفع لا هنا،
   و``ready`` تعني اكتمال ما قبل الرفع لا إثبات جلسة؛
   مسار ``api`` الصريح وحده يجعل حداثة توكن
   تيك توك/إنستغرام حاجبًا؛ يوتيوب: مجسّ
   ``lib.youtube_session_probe.as_session_probe`` بمصدر
   حقن اختياري ``youtube_session_source`` — انظر
   ``_youtube_session_probe`` لما فُحص ولماذا لا مصدر
   حيًا يثبت الجلسة الآن، فبلا مصدر محقون الحكم «غير
   متاح» صراحة بالسبب، بلا رفع استثناء وبلا افتراض
   نجاح). مجسّ يرفع استثناء = غير متاحة بالسبب.

التوقيت نفسه شرط: فحص بعد الموعد أو داخل هامش أقل من
``lead_minutes`` يُسمّى ``late_check`` حتى لو سلمت
الشروط — جاهزية تُكتشف عند الموعد لا تمنع تأخرًا.

عند أي تعثر يرجع ``lateness_record`` بصيغة مدخل
``publish_lateness`` نفسها حرفيًا
{slot, planned, actual: None, reason} فيُسجَّل السبب
بنيويًا لا في رسالة عابرة، و``log_readiness`` يلحقه
سطر JSONL إن أُعطي مسار سجل. لا نشر فعلي هنا أبدًا،
ولا أمر CLI جديد (تجميد الأوامر قائم): المستهلك
``prepublish_reminder.readiness_for_slot``، وجدولة
الاستدعاء قبل كل موعد (كرون/يومي) توصيل المنسّق.
"""
import json
import os
import re
from datetime import datetime
from zoneinfo import ZoneInfo

from lib import caption_check as caption_check_lib
from lib import omar_voice as omar_voice_lib
from lib import social_publish as social_publish_lib
from lib import youtube_session_probe as youtube_probe_lib

CAIRO = ZoneInfo("Africa/Cairo")

# وقت كافٍ قبل الموعد لإصلاح العائق (إعادة تشغيل/بطاقة/
# تسجيل) لا لاكتشافه عند الموعد — درس 25 ديسمبر 2026.
DEFAULT_LEAD_MINUTES = 45

_DIGIT_FOLD = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹",
                            "01234567890123456789")
# «اكتب 1 أو 2» وأخواتها: فعل اختيار/كتابة + رقم + بديل
# برقم، بأي ترتيب أرقام وفواصل شائعة. سؤال مفتوح بلا
# خيارات مرقمة هو المعتمد؛ هذا النمط وحده المحظور هنا.
_DILEMMA_RE = re.compile(
    r"(اكتب|اكتبوا|اختار|اختر|صوّت|صوت|علّق|علق|كومنت)"
    r"[^\n]{0,24}?\b[12]\b\s*(أو|او|ولا|أم|/|-|،|,)\s*\b[12]\b")
_DILEMMA_BARE_RE = re.compile(
    r"\b1\s*(أو|او|ولا)\s*2\b|\b2\s*(أو|او|ولا)\s*1\b")


class PublishReadinessError(Exception):
    """خطأ فحص جاهزية (رسالته عربية)."""


def _check(name, ok, detail_ar, reason_code=None,
           advisory=False):
    return {"name": name, "ok": bool(ok),
            "detail_ar": detail_ar,
            "reason_code": reason_code if not ok else None,
            "advisory": bool(advisory)}


def _minutes_of_day(value):
    text = str(value or "").strip()
    parts = text.split(":")
    if len(parts) != 2:
        return None
    try:
        hour, minute = int(parts[0]), int(parts[1])
    except ValueError:
        return None
    if not (0 <= hour <= 23 and 0 <= minute <= 59):
        return None
    return hour * 60 + minute


def _coerce_now(now):
    if now is None:
        return datetime.now(CAIRO)
    if isinstance(now, datetime):
        return now if now.tzinfo else now.replace(tzinfo=CAIRO)
    raise PublishReadinessError(
        "now يجب أن يكون datetime أو None: %r" % (now,))


def _check_omar(spec, omar_fn):
    script = str(spec.get("script_text") or "").strip()
    recording = spec.get("recording_path")
    if recording:
        path = os.path.expanduser(str(recording))
        if os.path.isfile(path) and os.path.getsize(path) > 0:
            return _check(
                "omar_recording", True,
                "تسجيل عمر موجود: %s" % os.path.basename(path))
        return _check(
            "omar_recording", False,
            "مسار تسجيل عمر غائب أو فارغ: %s" % path,
            "omar_recording_missing")
    if not script:
        return _check(
            "omar_recording", False,
            "لا نص مجمّد ولا مسار تسجيل — مطابقة عمر غير "
            "مثبتة (فشل مغلق، لا بديل صوت)",
            "omar_script_missing")
    fn = omar_fn or omar_voice_lib.find_original
    try:
        found = fn(script)
    except Exception as exc:  # غموض/حزمة ناقصة = سبب صريح
        return _check(
            "omar_recording", False,
            "تعذر إثبات تسجيل عمر مطابق: %s" % exc,
            "omar_recording_unproven")
    if found:
        return _check(
            "omar_recording", True,
            "تسجيل عمر الأصلي المطابق موجود: %s"
            % os.path.basename(str(found)))
    return _check(
        "omar_recording", False,
        "لا تسجيل أصلي لعمر مطابق للنص المجمّد — يلزم "
        "تسجيله قبل الموعد، بلا توليد أو بديل",
        "omar_recording_missing")


def _check_pack(spec):
    required = spec.get("required_files")
    if not required:
        return _check(
            "pack_complete", False,
            "لا قائمة ملفات مطلوبة — اكتمال الحزمة غير "
            "مثبت (لا افتراض)",
            "pack_spec_missing")
    pack_dir = spec.get("pack_dir")
    missing = []
    for item in required:
        path = os.path.expanduser(str(item))
        if not os.path.isabs(path) and pack_dir:
            path = os.path.join(
                os.path.expanduser(str(pack_dir)), path)
        if not (os.path.isfile(path)
                and os.path.getsize(path) > 0):
            missing.append(str(item))
    if missing:
        return _check(
            "pack_complete", False,
            "حزمة ناقصة، غائب/فارغ: %s" % "، ".join(missing),
            "pack_incomplete")
    return _check(
        "pack_complete", True,
        "الحزمة كاملة: %d ملفًا موجودًا غير فارغ"
        % len(list(required)))


def caption_dilemma(text):
    """«اكتب 1 أو 2» وأخواتها في نص، أو None إن سليم."""
    folded = str(text or "").translate(_DIGIT_FOLD)
    match = _DILEMMA_RE.search(folded) \
        or _DILEMMA_BARE_RE.search(folded)
    return match.group(0) if match else None


def _check_captions(spec):
    captions = spec.get("captions")
    if captions is None and spec.get("caption") is not None:
        captions = {spec.get("platform") or "default":
                    spec.get("caption")}
    if not captions:
        return _check(
            "captions", False,
            "لا كابشن مُدخل — سلامته غير مثبتة",
            "caption_missing")
    if isinstance(captions, str):
        captions = {"default": captions}
    problems = []
    for platform, text in sorted(dict(captions).items()):
        text = str(text or "")
        if not text.strip():
            problems.append("%s: كابشن فارغ" % platform)
            continue
        dilemma = caption_dilemma(text)
        if dilemma:
            problems.append(
                "%s: معضلة مرقمة محذوفة «%s» — سؤال مفتوح "
                "خاص بالقصة بدلها" % (platform, dilemma))
            continue
        result = caption_check_lib.check_caption(text)
        if not result.get("ok"):
            reasons = "؛ ".join(
                str(i.get("reason") or i.get("id") or "")
                for i in result.get("issues") or [])
            problems.append(
                "%s: جمل كابشن محظورة (%s)" % (platform, reasons))
    if problems:
        return _check("captions", False, "؛ ".join(problems),
                      "caption_invalid")
    return _check(
        "captions", True,
        "الكابشنات سليمة (%d) بلا معضلة مرقمة"
        % len(dict(captions)))


def _youtube_session_probe(source=None):
    """مجسّ جلسة يوتيوب بمصدر حقن اختياري — أو «غير متاح».

    ما فُحص (حكم بند 3، 26 ديسمبر 2026): لا مصدر حي
    يثبت جلسة يوتيوب الآن. مفتاح YouTube Data API
    للبيانات العامة فقط (عدّادات قناة/فيديو) ولا يثبت
    تسجيل دخول صاحب القناة، فتمريره ``authenticated``
    كذب ممنوع. توكن OAuth قديم (22 نوفمبر 2026) لا
    يثبت جلسة اليوم، وسجلات الرفع السابقة تاريخية لا
    دليل حاضر. المصدر الصالح الوحيد المتاح تصميمًا:
    ``browser_check`` لحظي قبل الموعد في جلسة صاحب
    الحساب نفسه، يُحقن هنا ``source`` دالةً ترجع قاموس
    دليل المجسّ. بلا مصدر محقون: «غير متاح» صراحة
    بالسبب من ``as_session_probe(None)`` — لا استثناء
    ولا افتراض نجاح ولا كوكيز/تسجيل بالنيابة بديلًا.
    """
    return youtube_probe_lib.as_session_probe(source)


def _default_session_probe(platform, youtube_source=None):
    """مجسّ الجلسة الافتراضي — قراءة فقط، لا نشر أبدًا."""
    if platform == "youtube":
        return _youtube_session_probe(youtube_source)("youtube")
    if platform == "facebook":
        return social_publish_lib.facebook_token_preflight()
    if platform in ("tiktok", "instagram"):
        result = social_publish_lib.check_token_freshness(platform)
        if result.get("stale") is None:
            raise PublishReadinessError(
                result.get("message")
                or "لا توكن محفوظ لـ %s" % platform)
        if result.get("stale"):
            raise PublishReadinessError(
                result.get("message")
                or "توكن %s قديم" % platform)
        return {"ok": True, "detail": result.get("message")}
    raise PublishReadinessError(
        "لا مجسّ جلسة افتراضي آمن لمنصة %s بلا جلسة نشر "
        "فعلية — مرّر session_probe صريحًا؛ الجلسة غير "
        "مثبتة لا «متاحة»" % (platform or "غير مسماة"))


def _check_session(spec, session_probe,
                   youtube_session_source=None):
    platform = str(spec.get("platform") or "").strip().lower()
    if not platform:
        return _check(
            "publish_session", False,
            "لا منصة مسماة — جلسة النشر غير مثبتة",
            "platform_missing")
    route = str(spec.get("publish_route") or "").strip().lower()
    if not route:
        # المسار الفعلي اليوم: تيك توك يُرفع من متصفح
        # صاحب الحساب بحزمة جاهزة (لا توكن API أصلًا)،
        # وباقي المنصات على مسارها الافتراضي القائم.
        route = "browser" if platform == "tiktok" else "api"
    if route not in ("browser", "api"):
        return _check(
            "publish_session", False,
            "مسار نشر غير معروف %r — الجلسة غير مثبتة "
            "(المسموح browser/api)" % route,
            "publish_route_unknown")
    if (session_probe is None and route == "browser"
            and platform in ("tiktok", "instagram")):
        # معنى الفحص الجديد (26 ديسمبر 2026): الجاهزية
        # تقيس ما يلزم فعلًا قبل الرفع — تسجيل وحزمة
        # وكابشن — ولا تحجب بتوكن API غير مطلوب لمسار
        # المتصفح. جلسة المتصفح لا تُدّعى هنا؛ تُثبت
        # لحظة الرفع في جلسة صاحب الحساب، وغيابها عندها
        # تعثر نشر يُسجَّل بسببه الحقيقي لا «توكن غائب».
        note = ""
        try:
            fresh = social_publish_lib.check_token_freshness(
                platform)
            note = " (%s — غير مطلوب لهذا المسار)" \
                % fresh.get("message")
        except Exception:
            note = ""
        return _check(
            "publish_session", True,
            "مسار متصفح %s: لا توكن API مطلوب ولا يحجب "
            "غيابُه؛ جلسة المتصفح تُثبت لحظة الرفع لا هنا، "
            "و«جاهز» تعني اكتمال ما قبل الرفع%s"
            % (platform, note),
            advisory=True)
    if session_probe is not None:
        probe = session_probe
    elif platform == "youtube":
        # نقطة حقن مصدر يوتيوب: as_session_probe(source)
        # وسيط session_probe فعليًا لموعد يوتيوب.
        probe = _youtube_session_probe(youtube_session_source)
    else:
        probe = _default_session_probe
    try:
        result = probe(platform)
    except Exception as exc:
        return _check(
            "publish_session", False,
            "جلسة نشر %s غير متاحة: %s" % (platform, exc),
            "session_unavailable")
    ok = result is True or (
        isinstance(result, dict) and result.get("ok") is True)
    if not ok:
        detail = ""
        if isinstance(result, dict):
            detail = str(result.get("detail")
                         or result.get("message") or "")
        unavailable = isinstance(result, dict) and \
            result.get("status") == youtube_probe_lib.UNAVAILABLE
        return _check(
            "publish_session", False,
            "جلسة نشر %s غير مثبتة%s"
            % (platform, (": " + detail) if detail else ""),
            "session_unavailable" if unavailable
            else "session_unproven")
    detail = ""
    if isinstance(result, dict):
        detail = str(result.get("detail") or "")
    return _check(
        "publish_session", True,
        "جلسة نشر %s متاحة (فحص قراءة فقط، بلا نشر)%s"
        % (platform, (": " + detail) if detail else ""))


def check_readiness(spec, now=None,
                    lead_minutes=DEFAULT_LEAD_MINUTES,
                    omar_fn=None, session_probe=None,
                    youtube_session_source=None):
    """افحص جاهزية موعد واحد قبل وقته بوقت كافٍ.

    spec: {slot, planned "HH:MM", platform, script_text أو
    recording_path, required_files (+pack_dir اختياري),
    caption أو captions {منصة: نص}, publish_route
    اختياري browser/api (تيك توك browser افتراضيًا فلا
    توكن API يحجب، وapi الصريح يجعل التوكن حاجبًا)}.
    now قابل للحقن
    (بتوقيت القاهرة افتراضيًا). omar_fn/session_probe
    منفذا حقن للاختبارات والمجسّات الخاصة؛
    youtube_session_source مصدر دليل يوتيوب اختياري
    (browser_check لحظي قبل الموعد) يُمرَّر عبر
    as_session_probe إن لم يُعطَ session_probe صريح،
    وبلاه يوتيوب «غير متاح» بالسبب لا «متاحة».

    يرجع {ready, status, slot, planned, platform,
    checked_at, minutes_until, lead_minutes, checks,
    blockers, lateness_record, detail_ar}:
    status ‏ready فقط إن سلمت الشروط الأربعة وبقي هامش
    >= lead_minutes؛ not_ready لعائق شرطي؛ late_check
    لفحص داخل الهامش/بعد الموعد؛ unknown لموعد غير صالح.
    lateness_record عند أي تعثر بصيغة publish_lateness
    {slot, planned, actual: None, reason}، وNone عند
    الجاهزية. لا نشر فعلي إطلاقًا.
    """
    spec = dict(spec or {})
    slot = str(spec.get("slot") or "").strip()
    planned = str(spec.get("planned") or "").strip()
    platform = str(spec.get("platform") or "").strip().lower()
    moment = _coerce_now(now)
    try:
        lead = int(lead_minutes)
    except (TypeError, ValueError):
        lead = DEFAULT_LEAD_MINUTES
    lead = max(0, lead)
    planned_minutes = _minutes_of_day(planned)
    minutes_until = None
    if planned_minutes is not None:
        minutes_until = planned_minutes - (
            moment.hour * 60 + moment.minute)
    checks = [
        _check_omar(spec, omar_fn),
        _check_pack(spec),
        _check_captions(spec),
        _check_session(spec, session_probe,
                       youtube_session_source),
    ]
    blockers = [c for c in checks if not c["ok"]]
    if planned_minutes is None:
        status = "unknown"
        reason = ("موعد مخطط غير صالح %r — الجاهزية غير "
                  "مقاسة (فشل مغلق)" % planned)
    elif blockers:
        status = "not_ready"
        reason = "؛ ".join(c["detail_ar"] for c in blockers)
    elif minutes_until < lead:
        status = "late_check"
        reason = ("فحص الجاهزية متأخر: بقي %d دقيقة على "
                  "الموعد والهامش المطلوب %d — العائق لو "
                  "ظهر الآن لا وقت لإصلاحه"
                  % (minutes_until, lead))
    else:
        status = "ready"
        reason = None
    ready = status == "ready"
    return {
        "ready": ready,
        "status": status,
        "slot": slot,
        "planned": planned,
        "platform": platform,
        "checked_at": moment.strftime("%Y-%m-%d %H:%M:%S"),
        "minutes_until": minutes_until,
        "lead_minutes": lead,
        "checks": checks,
        "blockers": blockers,
        "lateness_record": (None if ready else {
            "slot": slot,
            "planned": planned,
            "actual": None,
            "reason": reason[:300],
        }),
        "detail_ar": (
            "جاهز لموعد %s (%s): الشروط الأربعة سليمة "
            "وبقي %d دقيقة" % (slot or planned, planned,
                                minutes_until)
            if ready else
            "غير جاهز لموعد %s (%s): %s"
            % (slot or planned, planned, reason)),
    }


def log_readiness(result, log_path):
    """ألحق تعثرًا سطر JSONL بسجل التأخر؛ الجاهز لا يكتب.

    السطر يحمل lateness_record بصيغة publish_lateness
    نفسها + status/checked_at/blockers (أكواد الأسباب)
    فيُقرأ بنيويًا عند قياس انضباط المواعيد. يرجع المسار
    المكتوب أو None عند الجاهزية/غياب المسار.
    """
    if not log_path or not result \
            or result.get("ready") \
            or not result.get("lateness_record"):
        return None
    record = dict(result["lateness_record"])
    record.update({
        "status": result.get("status"),
        "checked_at": result.get("checked_at"),
        "minutes_until": result.get("minutes_until"),
        "blockers": [c.get("reason_code")
                     for c in result.get("blockers") or []],
    })
    folder = os.path.dirname(os.path.abspath(log_path))
    os.makedirs(folder, exist_ok=True)
    with open(log_path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False,
                            sort_keys=True,
                            allow_nan=False) + "\n")
    return log_path
