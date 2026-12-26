#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""مجسّ قراءة فقط لحالة جلسة يوتيوب — مثبتة بدليل أو غير متاح.

البند 6 من جولة تحسينات 26 ديسمبر 2026. الفجوة كانت:
في ``lib/publish_readiness.py`` لا مجسّ افتراضيًا آمنًا
ليوتيوب (``_default_session_probe`` كان يرفع صراحة)،
فكل موعد يوتيوب يُسمّى «غير مثبتة» حتى لو كانت الجلسة
حية فعلًا. هذه الوحدة تسد الفجوة بلا أي تجاوز،
ووُصّلت بالجاهزية في جولة «كلها» بند 1 (26 ديسمبر):

- لا تسجيل دخول باسم صاحب الحساب، لا كوكيز جلسة، لا
  توكنات، لا تجاوز تحقق/كابتشا/تحقق بخطوتين — إطلاقًا.
  الوحدة نفسها لا تتصل بالشبكة ولا تفتح متصفحًا.
- مصدر الفحص قابل للحقن: ``source`` دالة ترجع قاموس دليل
  من فحص مشروع قام به غيرها — فحص متصفح حي في جلسة
  صاحب الحساب نفسه (``browser_check``) أو واجهة رسمية
  بصلاحية مالك القناة (``official_api``). أي مصدر آخر
  (كوكيز مُصدَّرة، جلسة محفوظة، أداة طرف ثالث) مرفوض
  بالاسم ولو ادعى النجاح.
- «مثبتة» لا تُقال إلا بدليل مكتمل: مصدر موثوق +
  ``authenticated is True`` صراحة + هوية قناة
  (``channel_id`` أو ``handle``) + نص دليل غير فارغ +
  لا تحقق معلّق. ``True`` وحده بلا دليل = غير متاح.
- الافتراضي عند غياب مصدر موثوق = «غير متاح» صراحة مع
  السبب — لا افتراض نجاح أبدًا (فشل مغلق).
- دليل يحمل مفاتيح أسرار (كوكيز/كلمة سر/توكن) يُرفض
  كله ولا تُنسخ قيمه في النتيجة أو السجل.

النتيجة متوافقة مع عقد ``session_probe`` في
``publish_readiness._check_session``: قاموس فيه ``ok``
و``detail``، مضافًا إليه ``status`` («مثبتة»/«غير متاح»)
و``evidence``/``reason``. التوصيل الفعلي (26 ديسمبر
2026، جولة «كلها» بند 1): ``publish_readiness`` يستورد
هذه الوحدة ويمرّر ``as_session_probe(source)`` وسيطَ
``session_probe`` لمواعيد يوتيوب في
``check_readiness``/``prepublish_reminder.readiness_for_slot``
عبر نقطة حقن اختيارية ``youtube_session_source``،
فيحل محل الرفع الافتراضي السابق. ما فُحص (بند 3): لا
مصدر حي يثبت الجلسة الآن — مفتاح Data API للبيانات
العامة فقط وتمريره ``authenticated`` كذب ممنوع، توكن
OAuth قديم (22 نوفمبر 2026) لا يثبت، سجلات الرفع
تاريخية؛ الصالح الوحيد ``browser_check`` لحظي قبل
الموعد يُحقن مصدرًا، وبلاه «غير متاح» صراحة بالسبب.
"""

UNAVAILABLE = "غير متاح"
PROVEN = "مثبتة"

# مصادر الفحص المشروعة وحدها: فحص متصفح حي في جلسة صاحب
# الحساب نفسه، أو واجهة رسمية بصلاحية مالك القناة.
TRUSTED_SOURCE_KINDS = ("browser_check", "official_api")

# مفاتيح لا يجوز أن يحملها الدليل أصلًا — وجودها يعني أن
# المصدر يعتمد جلسة/سرًّا، فيُرفض ولا تُعرض قيمته.
_SECRET_KEYS = ("cookie", "cookies", "password", "passwd",
                "token", "access_token", "refresh_token",
                "session_id", "authorization")


class YoutubeSessionProbeError(Exception):
    """خطأ مجسّ جلسة يوتيوب (رسالته عربية)."""


def _unavailable(reason):
    return {"ok": False, "status": UNAVAILABLE,
            "detail": "%s: %s" % (UNAVAILABLE, reason),
            "reason": "%s: %s" % (UNAVAILABLE, reason),
            "evidence": None}


def probe_youtube_session(source=None):
    """افحص حالة جلسة يوتيوب من مصدر محقون — قراءة فقط.

    source: دالة بلا وسائط ترجع قاموس دليل
    {kind, authenticated, channel_id|handle, evidence,
    checked_at?, verification_pending?} من فحص متصفح حي
    أو واجهة رسمية. بلا source، أو بدليل ناقص/غير موثوق/
    يحمل سرًّا، النتيجة «غير متاح» بالسبب — لا افتراض
    نجاح ولا إعادة محاولة ولا تجاوز تحقق.
    """
    if source is None:
        return _unavailable(
            "لا مصدر فحص موثوق محقون (فحص متصفح حي أو "
            "واجهة رسمية) — جلسة يوتيوب غير مثبتة، ولا "
            "تسجيل دخول أو كوكيز جلسة بديلًا عن الدليل")
    if not callable(source):
        return _unavailable(
            "مصدر الفحص المحقون ليس دالة قابلة للاستدعاء")
    try:
        result = source()
    except Exception as exc:  # فشل المصدر = سبب صريح
        return _unavailable(
            "تعذر فحص جلسة يوتيوب من المصدر المحقون (%s): %s"
            % (type(exc).__name__, exc))
    if not isinstance(result, dict):
        # True وحده ادعاء بلا دليل — لا يُقبل إثباتًا.
        return _unavailable(
            "مصدر الفحص لم يرجع قاموس دليل — ادعاء بلا "
            "دليل لا يثبت الجلسة")
    leaked = [key for key in _SECRET_KEYS
              if result.get(key)]
    if leaked:
        return _unavailable(
            "دليل الفحص يحمل مفاتيح أسرار (%s) — مصدر "
            "يعتمد كوكيز/جلسة مرفوض، والقيم لا تُنسخ"
            % "، ".join(leaked))
    kind = str(result.get("kind") or "").strip()
    if kind not in TRUSTED_SOURCE_KINDS:
        return _unavailable(
            "مصدر فحص غير موثوق %r — المقبول فقط فحص "
            "متصفح حي (browser_check) أو واجهة رسمية "
            "(official_api)" % (kind or "غير مسمى"))
    if result.get("verification_pending") is True:
        return _unavailable(
            "تحقق معلّق عند يوتيوب (كابتشا/تحقق بخطوتين/"
            "تأكيد هوية) — لا تجاوز؛ خطوة صاحب الحساب")
    if result.get("authenticated") is not True:
        return _unavailable(
            "الدليل لا يثبت تسجيل دخول فعليًا "
            "(authenticated ليست True صراحة)")
    channel = str(result.get("channel_id")
                  or result.get("handle") or "").strip()
    if not channel:
        return _unavailable(
            "الدليل بلا هوية قناة (channel_id/handle) — "
            "جلسة بلا قناة مثبتة لا تكفي للنشر")
    evidence = str(result.get("evidence") or "").strip()
    if not evidence:
        return _unavailable(
            "الدليل بلا نص إثبات — «مثبتة» لا تُقال بلا "
            "دليل مقروء")
    checked_at = str(result.get("checked_at") or "").strip()
    detail = ("جلسة يوتيوب مثبتة بدليل %s لقناة %s: %s"
              % (kind, channel, evidence))
    if checked_at:
        detail += " (فحص %s)" % checked_at
    return {"ok": True, "status": PROVEN, "detail": detail,
            "reason": None, "evidence": evidence,
            "source_kind": kind, "channel": channel,
            "checked_at": checked_at or None}


def as_session_probe(source=None):
    """محوّل بعقد publish_readiness: probe(platform).

    ليوتيوب يفحص بالمصدر المحقون؛ لغيره يرجع «غير متاح»
    صراحة حتى لا يُساء استعماله منصةً أخرى. موصول
    فعليًا (26 ديسمبر 2026): ``publish_readiness``
    يمرّره session_probe= لموعد يوتيوب عبر
    ``youtube_session_source`` في check_readiness و
    readiness_for_slot، بدل رفع _default_session_probe
    السابق ليوتيوب.
    """
    def _probe(platform):
        if str(platform or "").strip().lower() != "youtube":
            return _unavailable(
                "مجسّ جلسة يوتيوب لا يفحص منصة %r"
                % (platform or "غير مسماة"))
        return probe_youtube_session(source)

    return _probe
