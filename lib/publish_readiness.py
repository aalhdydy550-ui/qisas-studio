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
   فقط، بلا توليد/استنساخ/بديل)؛ وإن أُعطي
   ``recording_path`` معه وجب أن يكون هو المطابق نفسه.
   مسار وحده بلا نص فحصُ وجودٍ لا مطابقة وحاجب. بلا
   مطابقة مثبتة = غير جاهز (فشل مغلق).
2. حزمة كاملة: كل ملف في ``required_files`` موجود غير
   فارغ (أو أسماء نسبية تحت ``pack_dir``). بلا قائمة =
   غير مثبت، لا افتراض اكتمال.
3. كابشنات سليمة: كل كابشن (``caption`` أو ``captions``
   {منصة: نص}) غير فارغ، بلا «اكتب 1 أو 2»/«اكتب واحد
   أو اثنين» وأخواتها (معضلة محذوفة على المنصات الثلاث؛
   تعداد «علّق 1، 2 أسباب» ليس معضلة)، وبلا جمل محظورة
   عند ``caption_check.check_caption``؛ و``first_comment``
   إن أُعطي يُفحص للمعضلة نفسها. مدخل بنوع خاطئ
   (نص كقائمة حروف، كابشنات قائمة) حاجب لا استثناء.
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

5. لا نشر مكرر اليوم (فيسبوك): عنوان/هوك الموعد يُقارَن
   بمنشورات الصفحة اليوم نفسه من قائمة تُحقن/تُمرَّر
   (``todays_posts`` في spec أو وسيطًا؛ لا اتصال حي داخل
   هذه الوحدة أبدًا). الدرس (27 ديسمبر 2026): «الحلاق»
   نُشر مرتين 22:33 بفارق 4 ثوانٍ لأن بطاقتين معلّقتين
   نُفذتا، وانقسمت مشاهداته 263+235. نفس العنوان/الهوك
   منشورًا (أو مجدولًا) اليوم = ``duplicate_blocked``
   يحظر فتح بطاقة/نشر ثانٍ. تعذّرت القائمة (غائبة/مصدرها
   رفع استثناء/صيغتها غير صالحة) = «غير متاح» صراحة
   بعدّاد ``None`` لا صفرًا، ولا يُحظر النشر بها.

أسماء المنصة تُطبَّع (fb/Facebook Page = facebook
وأخواتها) والمجهول حاجب لا ``not_applicable``.
التوقيت نفسه شرط: ``now`` يُحوَّل لقاهرة والدقائق
المتبقية تُحسب بالثواني (أرضية)، وفحص بعد الموعد أو
داخل هامش أقل من ``lead_minutes`` يُسمّى ``late_check``
حتى لو سلمت الشروط؛ واستثناء هامش البطاقة يتبع
``lead_minutes`` نفسه لا 45 ثابتة، ولا جدولة إن بقي
أقل من 10 دقائق فعلية بالثواني.

إصلاح تدقيق 29 ديسمبر 2026 (سبب الجديد): أُزيل قبول أي
ملف غير فارغ كتسجيل مطابق، واختصار تاريخ المنشور دون
منطقته، وحساب الدقائق بلا ثوانٍ/تحويل قاهرة، واستثناء
بطاقة ثابت 45، وقبول قوائم حروف/قوائم كابشن تنفجر،
ومعضلة الأرقام فقط، و``not_applicable`` لأسماء منصة
بديلة — لأن كلها فشل مفتوح أو حكم كاذب؛ الجديد فشل
مغلق صريح كما في البنود أدناه.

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
import math
import os
import re
import unicodedata
from datetime import date, datetime
from zoneinfo import ZoneInfo

from lib import caption_check as caption_check_lib
from lib import omar_voice as omar_voice_lib
from lib import social_publish as social_publish_lib
from lib import youtube_session_probe as youtube_probe_lib

CAIRO = ZoneInfo("Africa/Cairo")

# وقت كافٍ قبل الموعد لإصلاح العائق (إعادة تشغيل/بطاقة/
# تسجيل) لا لاكتشافه عند الموعد — درس 25 ديسمبر 2026.
DEFAULT_LEAD_MINUTES = 45

# درس 27 ديسمبر 2026: نشر فيسبوك 09:00 تم 10:52؛ الرندر
# نفسه 09:00–09:05 فقط، وبطاقتا الموافقة أكلتا الباقي
# (أولى فُتحت 09:05 وانتهت مهلتها 09:42، وثانية فُتحت
# 09:43 ووُوفق عليها 10:52). مساء 26 ديسمبر: بطاقة
# 20:28 ووُوفق 21:16 (48 دقيقة). فبطاقة تُفتح عند
# الموعد = تأخر مضمون حين لا يكون المستخدم حاضرًا.
# الحل البنيوي: الرندر وإنشاء منشور مجدول
# (--scheduled-publish-time) في فحص الجاهزية المبكر،
# فتُفتح البطاقة قبل الموعد بهامش يستوعب انتهاء مهلة
# وإعادة فتح (37+70=107 دقائق مقاسة) وحد الجدولة الأدنى
# (10 دقائق قبل الموعد عند التنفيذ بعد الموافقة).
APPROVAL_CARD_LEAD_MINUTES = 120
SCHEDULE_MIN_AHEAD_MINUTES = 10

_DIGIT_FOLD = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹",
                            "01234567890123456789")
# «اكتب 1 أو 2»/«اكتب واحد أو اثنين» وأخواتها: فعل
# اختيار/كتابة + بديلان مرقمان (رقمًا أو كلمة) بينهما
# حرف اختيار. الفاصلة وحدها تعداد لا معضلة («علّق 1، 2
# أسباب» سليم). سؤال مفتوح بلا خيارات مرقمة هو المعتمد.
_DIACRITICS_RE = re.compile(r"[ً-ٰٟـ]")
_NUM_ONE = r"(?:1|واحد|واحدة)"
_NUM_TWO = r"(?:2|اثنين|اثنان|اثنتين|اتنين)"
_DILEMMA_RE = re.compile(
    r"(اكتبوا|اكتب|اختار|اختر|صوت|علق|كومنت|جاوب|رد)"
    r"[^\n]{0,24}?\b(?:"
    + _NUM_ONE + r"\s*[،,]?\s*(?:أو|او|ولا|أم|/)\s*"
    + _NUM_TWO + r"|"
    + _NUM_TWO + r"\s*[،,]?\s*(?:أو|او|ولا|أم|/)\s*"
    + _NUM_ONE + r")\b")
_DILEMMA_BARE_RE = re.compile(
    r"\b1\s*(أو|او|ولا)\s*2\b|\b2\s*(أو|او|ولا)\s*1\b")


class PublishReadinessError(Exception):
    """خطأ فحص جاهزية (رسالته عربية)."""


_PLATFORM_ALIASES = {
    "facebook": "facebook", "fb": "facebook",
    "facebook page": "facebook", "fb page": "facebook",
    "فيسبوك": "facebook", "فيس بوك": "facebook",
    "youtube": "youtube", "yt": "youtube",
    "youtube shorts": "youtube", "يوتيوب": "youtube",
    "tiktok": "tiktok", "tik tok": "tiktok",
    "تيك توك": "tiktok",
    "instagram": "instagram", "ig": "instagram",
    "insta": "instagram", "انستغرام": "instagram",
    "إنستغرام": "instagram",
}


def normalize_platform(value):
    """اسم منصة بديل ← الاسم القانوني، أو None للمجهول.

    fb/Facebook Page فيسبوكٌ كامل الحواجز لا منصة أخرى
    تفلت بـnot_applicable؛ والمجهول None فيُرفض حاجبًا."""
    if not isinstance(value, str):
        return None
    key = " ".join(value.strip().lower()
                   .replace("-", " ").replace("_", " ").split())
    return _PLATFORM_ALIASES.get(key)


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
    """now بتوقيت القاهرة دائمًا: الواعي بمنطقته يُحوَّل
    إليها، والساذج يُقرأ قاهرةً كما كان."""
    if now is None:
        return datetime.now(CAIRO)
    if isinstance(now, datetime):
        moment = now if now.tzinfo \
            else now.replace(tzinfo=CAIRO)
        return moment.astimezone(CAIRO)
    raise PublishReadinessError(
        "now يجب أن يكون datetime أو None: %r" % (now,))


def _minutes_until(planned_minutes, moment):
    """دقائق كاملة متبقية لموعد اليوم قاهرةً، بالثواني.

    الأرضية فشل مغلق: 9 دقائق و59 ثانية = 9 لا 10، فلا
    تُجدول بطاقة دون حد 10 دقائق ولا يُقرأ هامش ناقص
    كاملًا؛ و30 ثانية بعد الموعد = ‎-1 لا صفر."""
    slot_at = moment.replace(
        hour=planned_minutes // 60,
        minute=planned_minutes % 60, second=0, microsecond=0)
    return math.floor((slot_at - moment).total_seconds() / 60)


def _fmt_minutes(value):
    if type(value) is float and not value.is_integer():
        return "%.1f" % value
    return "%d" % value


def _check_omar(spec, omar_fn):
    """مطابقة عمر مثبتة أو حاجب — الوجود وحده لا يكفي.

    بنص مجمّد: find_original وحده الحكم، وrecording_path
    إن أُعطي وجب أن يكون هو المطابق نفسه موجودًا غير
    فارغ (أي ملف آخر حاجب mismatch). بمسار وحده: الفحص
    يُسمّى وجودًا لا مطابقة وهو حاجب، فلا يُقرأ ملف
    موجود كإثبات أن صوت عمر يطابق نص الموعد."""
    script_raw = spec.get("script_text")
    if script_raw is not None \
            and not isinstance(script_raw, str):
        return _check(
            "omar_recording", False,
            "script_text ليس نصًا (%s) — مطابقة عمر غير "
            "مثبتة (فشل مغلق)" % type(script_raw).__name__,
            "omar_script_invalid")
    script = (script_raw or "").strip()
    recording = spec.get("recording_path")
    path = None
    if recording not in (None, ""):
        if not isinstance(recording, (str, os.PathLike)):
            return _check(
                "omar_recording", False,
                "recording_path ليس مسارًا (%s) — فحص وجود "
                "لا مطابقة، وحاجب" % type(recording).__name__,
                "omar_recording_invalid")
        path = os.path.expanduser(str(recording))
    exists = False
    if path:
        try:
            exists = os.path.isfile(path) \
                and os.path.getsize(path) > 0
        except OSError:
            exists = False
    if script:
        fn = omar_fn or omar_voice_lib.find_original
        try:
            found = fn(script)
        except Exception as exc:  # غموض/حزمة ناقصة = سبب صريح
            return _check(
                "omar_recording", False,
                "تعذر إثبات تسجيل عمر مطابق: %s" % exc,
                "omar_recording_unproven")
        if not found:
            return _check(
                "omar_recording", False,
                "لا تسجيل أصلي لعمر مطابق للنص المجمّد%s — "
                "يلزم تسجيله قبل الموعد، بلا توليد أو بديل"
                % (" (المسار المعطى موجود لكنه فحص وجود "
                   "لا مطابقة)" if exists else ""),
                "omar_recording_missing")
        if path:
            if not exists:
                return _check(
                    "omar_recording", False,
                    "مسار تسجيل عمر غائب أو فارغ: %s" % path,
                    "omar_recording_missing")
            if os.path.realpath(str(found)) \
                    != os.path.realpath(path):
                return _check(
                    "omar_recording", False,
                    "recording_path ‏%s ليس التسجيل الأصلي "
                    "المطابق للنص (%s) — أي ملف غير فارغ لا "
                    "يكفي (حاجب)"
                    % (os.path.basename(path),
                       os.path.basename(str(found))),
                    "omar_recording_mismatch")
            return _check(
                "omar_recording", True,
                "تسجيل عمر الأصلي المطابق موجود: %s"
                % os.path.basename(path))
        return _check(
            "omar_recording", True,
            "تسجيل عمر الأصلي المطابق موجود: %s"
            % os.path.basename(str(found)))
    if path:
        if exists:
            return _check(
                "omar_recording", False,
                "فحص وجود لا مطابقة: %s موجود غير فارغ، "
                "لكن بلا script_text لا إثبات أنه تسجيل "
                "عمر المطابق لنص الموعد (حاجب)"
                % os.path.basename(path),
                "omar_recording_unmatched")
        return _check(
            "omar_recording", False,
            "فحص وجود لا مطابقة: مسار تسجيل عمر غائب أو "
            "فارغ: %s (حاجب)" % path,
            "omar_recording_missing")
    return _check(
        "omar_recording", False,
        "لا نص مجمّد ولا مسار تسجيل — مطابقة عمر غير "
        "مثبتة (فشل مغلق، لا بديل صوت)",
        "omar_script_missing")


def _check_pack(spec):
    required = spec.get("required_files")
    if required is None or required == [] \
            or required == () or required == set():
        return _check(
            "pack_complete", False,
            "لا قائمة ملفات مطلوبة — اكتمال الحزمة غير "
            "مثبت (لا افتراض)",
            "pack_spec_missing")
    if isinstance(required, (str, bytes, dict)) or not \
            isinstance(required, (list, tuple, set, frozenset)):
        # نص "ab" قائمة حروف في بايثون: يُرفض حاجبًا لا
        # يُفحص حرفًا حرفًا فيمرّ أو يضلّل السبب.
        return _check(
            "pack_complete", False,
            "required_files ليس قائمة ملفات (%s) — اكتمال "
            "الحزمة غير مثبت (فشل مغلق)"
            % type(required).__name__,
            "pack_spec_invalid")
    items = list(required)
    pack_dir = spec.get("pack_dir")
    if pack_dir is not None and not isinstance(
            pack_dir, (str, os.PathLike)):
        return _check(
            "pack_complete", False,
            "pack_dir ليس مسارًا (%s) — اكتمال الحزمة غير "
            "مثبت (فشل مغلق)" % type(pack_dir).__name__,
            "pack_spec_invalid")
    missing = []
    for item in items:
        if not isinstance(item, (str, os.PathLike)) \
                or not str(item).strip():
            return _check(
                "pack_complete", False,
                "عنصر required_files ليس مسارًا: %r — "
                "اكتمال الحزمة غير مثبت (فشل مغلق)" % (item,),
                "pack_spec_invalid")
        path = os.path.expanduser(str(item))
        if not os.path.isabs(path) and pack_dir:
            path = os.path.join(
                os.path.expanduser(str(pack_dir)), path)
        try:
            present = os.path.isfile(path) \
                and os.path.getsize(path) > 0
        except OSError:
            present = False
        if not present:
            missing.append(str(item))
    if missing:
        return _check(
            "pack_complete", False,
            "حزمة ناقصة، غائب/فارغ: %s" % "، ".join(missing),
            "pack_incomplete")
    return _check(
        "pack_complete", True,
        "الحزمة كاملة: %d ملفًا موجودًا غير فارغ" % len(items))


def caption_dilemma(text):
    """«اكتب 1 أو 2» وأخواتها في نص، أو None إن سليم."""
    folded = _DIACRITICS_RE.sub(
        "", str(text or "").translate(_DIGIT_FOLD))
    match = _DILEMMA_RE.search(folded) \
        or _DILEMMA_BARE_RE.search(folded)
    return match.group(0) if match else None


# --- حارس منع النشر المكرر اليوم (فيسبوك) -----------------
# درس 27 ديسمبر 2026: «الحلاق» نُشر مرتين 22:33 بفارق
# 4 ثوانٍ لأن بطاقتين معلّقتين نُفذتا، وانقسمت مشاهداته
# 263+235. القائمة تُحقن/تُمرَّر من المستدعي الذي يقرأ
# الصفحة حيًا؛ هذه الوحدة لا تتصل بأي شبكة أبدًا.
DUPLICATE_BLOCKED = "duplicate_blocked"
_DUPLICATE_SKIP_STATUSES = frozenset(
    ("deleted", "removed", "draft", "failed", "error"))
_TITLE_FOLD = str.maketrans({
    "أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا",
    "ى": "ي", "ئ": "ي", "ؤ": "و", "ة": "ه",
})
_URL_RE = re.compile(r"https?://\S+|www\.\S+")
_HASHTAG_RE = re.compile(r"#\S+")
_NON_WORD_RE = re.compile(r"[^\w\s]+", re.UNICODE)


def normalize_publish_title(text):
    """طبّع عنوانًا/هوكًا للمقارنة: تشكيل وترقيم وهاشتاجات
    وروابط خارجة، وهمزات/تاء مربوطة/ألف مقصورة مطوية،
    وأرقام عربية مطوية — فلا يفلت مكرر بزخرفة سطحية."""
    folded = unicodedata.normalize("NFKC", str(text or ""))
    folded = _URL_RE.sub(" ", folded)
    folded = _HASHTAG_RE.sub(" ", folded)
    folded = folded.translate(_DIGIT_FOLD)
    folded = _DIACRITICS_RE.sub("", folded)
    folded = folded.translate(_TITLE_FOLD)
    folded = _NON_WORD_RE.sub(" ", folded.replace("_", " "))
    return " ".join(folded.lower().split())


def _first_line(text):
    for line in str(text or "").splitlines():
        if line.strip():
            return line.strip()
    return ""


def _duplicate_candidates(spec):
    """(نوع، خام، مطبّع) من عنوان/هوك الموعد؛ والكابشن
    أول سطر احتياطيًا فقط إن غاب العنوان والهوك معًا."""
    candidates = []
    for kind in ("title", "hook", "hook_text"):
        raw = str(spec.get(kind) or "").strip()
        if raw:
            candidates.append(
                (kind, raw, normalize_publish_title(raw)))
    if not candidates:
        caption = spec.get("caption")
        if isinstance(caption, dict):
            caption = caption.get("facebook") \
                or next(iter(caption.values()), "")
        raw = _first_line(caption)
        if raw:
            candidates.append(
                ("caption_first_line", raw,
                 normalize_publish_title(raw)))
    return [c for c in candidates if c[2]]


def _post_entry_fields(entry):
    """حقول منشور واحد من قائمة اليوم، أو None إن غير صالح.
    يقبل نصًا (كابشن/عنوان) أو قاموسًا بمفاتيح شائعة من
    قراءات الصفحة (title/hook/caption/message/text +
    id + تاريخ نشر + status)."""
    if isinstance(entry, str):
        if not entry.strip():
            return None
        return {"id": None, "title": "", "hook": "",
                "text": entry, "published_at": None,
                "status": ""}
    if not isinstance(entry, dict):
        return None
    text = ""
    for key in ("caption", "message", "text", "description"):
        if str(entry.get(key) or "").strip():
            text = str(entry[key])
            break
    published = None
    for key in ("published_at", "created_at", "created_time",
                "published_date", "date", "time", "timestamp"):
        if entry.get(key) not in (None, ""):
            published = entry[key]
            break
    return {
        "id": entry.get("id") or entry.get("post_id"),
        "title": str(entry.get("title") or ""),
        "hook": str(entry.get("hook")
                    or entry.get("hook_text") or ""),
        "text": text,
        "published_at": published,
        "status": str(entry.get("status") or "").strip().lower(),
    }


def _entry_day(value):
    """يوم منشور بتوقيت القاهرة، أو None إن لا تاريخ صالح.
    بلا تاريخ يُعامل المنشور كمن منشورات اليوم (المستدعي
    مرّر قائمة اليوم) فلا يفلت مكرر لغياب حقل."""
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        moment = value if value.tzinfo \
            else value.replace(tzinfo=CAIRO)
        return moment.astimezone(CAIRO).date()
    if isinstance(value, date):
        return value
    if type(value) in (int, float):
        try:
            return datetime.fromtimestamp(
                float(value), tz=CAIRO).date()
        except (OverflowError, OSError, ValueError):
            return None
    text = str(value).strip()
    # الاختصار للتاريخ المجرد فقط: وقت بإزاحة يُحوَّل
    # لقاهرة أولًا فقد يقع في يوم آخر (01:30+05:00 أمسِ
    # قاهرةً) — أخذ جزء التاريخ وحده كان يفلت/يحظر خطأً.
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        try:
            return date.fromisoformat(text)
        except ValueError:
            return None
    iso = text[:-1] + "+00:00" if text[-1:] in ("Z", "z") \
        else text
    iso = re.sub(r"([+-]\d{2})(\d{2})$", r"\1:\2", iso)
    iso = re.sub(r"([+-]\d{2})$", r"\1:00", iso)
    try:
        moment = datetime.fromisoformat(iso)
    except ValueError:
        return None
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=CAIRO)
    return moment.astimezone(CAIRO).date()


def _resolve_todays_posts(spec, todays_posts):
    """(قائمة أو None، سبب تعذر أو None). المصدر المحقون:
    وسيط صريح، وإلا ``todays_posts``/``published_today``
    في spec؛ ودالة محقونة تُستدعى بلا وسائط (المستدعي
    يقرأ الصفحة حيًا خارج الوحدة). التعذر «غير متاح»
    لا قائمة فارغة — الفراغ الحقيقي وحده عدّاده صفر."""
    source = todays_posts
    if source is None:
        for key in ("todays_posts", "published_today",
                    "today_posts"):
            if spec.get(key) is not None:
                source = spec[key]
                break
    if source is None:
        return None, "لم تُمرَّر قائمة منشورات الصفحة اليوم"
    if callable(source):
        try:
            source = source()
        except Exception as exc:
            return None, "تعذر جلب قائمة اليوم: %s" % exc
    if source is None:
        return None, "مصدر قائمة اليوم رجع بلا قائمة"
    if isinstance(source, dict):
        if _post_entry_fields(source) is not None and (
                source.get("title") or source.get("caption")
                or source.get("message") or source.get("text")):
            return [source], None
        return None, "قائمة اليوم قاموس بلا حقول منشور معروفة"
    if isinstance(source, (str, bytes)):
        return None, "قائمة اليوم نص لا قائمة منشورات"
    try:
        return list(source), None
    except TypeError:
        return None, "قائمة اليوم غير قابلة للعدّ: %r" % (
            type(source).__name__,)


def _phrase_contained(needle, haystack):
    """احتواء عبارة كاملة بحدود كلمات، للعبارات متعددة
    الكلمات فقط — كلمة عامة واحدة («الحلاق») داخل كابشن
    قصة أخرى لا تحظر؛ مساواتها لعنوان منشور تحظر."""
    if not needle or not haystack or needle == haystack:
        return False
    if len(needle.split()) < 3 and len(needle) < 15:
        return False
    return (" %s " % needle) in (" %s " % haystack)


def duplicate_today_guard(spec=None, todays_posts=None,
                          now=None):
    """حارس منع نشر مكرر فيسبوك قبل فتح بطاقة/نشر.

    spec: {platform, title و/أو hook (وإلا أول سطر كابشن)،
    scheduled_post_id/post_id اختياري لاستبعاد المنشور
    نفسه، todays_posts اختياري}. todays_posts وسيطًا
    يغلب spec: قائمة منشورات الصفحة اليوم (نصوص أو
    قواميس title/hook/caption/id/published_at/status)
    أو دالة محقونة ترجعها. لا اتصال حي هنا أبدًا.

    يرجع {status, blocked, platform, checked_count,
    matched, reason_code, detail_ar}:
    أسماء بديلة (fb/Facebook Page) تُطبَّع فيسري الحارس،
    والمجهول unknown_platform محظور. duplicate_blocked
    لنفس العنوان/الهوك منشورًا أو
    مجدولًا اليوم (مجدول اليوم يحظر أيضًا: بطاقتان
    معلّقتان هما أصل درس «الحلاق»)، clear لقائمة مقروءة
    بلا تطابق (checked_count عدد منشورات اليوم المفحوصة،
    والفراغ الحقيقي صفر)، unavailable لتعذر القائمة أو
    غياب عنوان/هوك للمقارنة (checked_count ‏None لا صفرًا
    ولا حظر)، not_applicable لغير فيسبوك."""
    spec = dict(spec or {})
    raw_platform = spec.get("platform")
    platform = "facebook" if raw_platform in (None, "") \
        else normalize_platform(raw_platform)
    base = {"blocked": False,
            "platform": platform or str(raw_platform)
            .strip().lower(),
            "checked_count": None, "matched": None,
            "reason_code": None}
    if platform is None:
        # مجهول لا not_applicable: اسم بديل لم يُطبَّع أو
        # منصة غريبة يُرفض حاجبًا (فشل مغلق) لا يفلت.
        return dict(
            base, status="unknown_platform", blocked=True,
            reason_code="platform_unknown",
            detail_ar="منصة غير معروفة %r — حارس المكرر "
                      "لا يفترض عدم الانطباق؛ صحّح اسم "
                      "المنصة (حاجب)" % (raw_platform,))
    if platform != "facebook":
        return dict(base, status="not_applicable",
                    detail_ar="حارس المكرر لفيسبوك فقط، "
                              "لا ينطبق على %s" % platform)
    candidates = _duplicate_candidates(spec)
    if not candidates:
        return dict(
            base, status="unavailable",
            detail_ar="فحص المكرر غير متاح: لا عنوان ولا "
                      "هوك ولا كابشن للمقارنة — لا حظر "
                      "ولا ادعاء خلوّ")
    posts, unavailable_reason = _resolve_todays_posts(
        spec, todays_posts)
    if posts is None:
        return dict(
            base, status="unavailable",
            detail_ar="فحص المكرر غير متاح: %s — العدّاد "
                      "غير متاح لا صفرًا، ولا يُحظر النشر "
                      "بتعذر القائمة" % unavailable_reason)
    today = _coerce_now(now).astimezone(CAIRO).date()
    own_ids = {str(spec[key]) for key in
               ("scheduled_post_id", "post_id",
                "existing_post_id") if spec.get(key)}
    checked = 0
    for entry in posts:
        fields = _post_entry_fields(entry)
        if fields is None:
            continue
        if fields["status"] in _DUPLICATE_SKIP_STATUSES:
            continue
        if fields["id"] is not None \
                and str(fields["id"]) in own_ids:
            continue
        entry_day = _entry_day(fields["published_at"])
        if entry_day is not None and entry_day != today:
            continue
        checked += 1
        post_texts = []
        for kind, raw in (("title", fields["title"]),
                          ("hook", fields["hook"]),
                          ("caption_first_line",
                           _first_line(fields["text"])),
                          ("caption", fields["text"])):
            normalized = normalize_publish_title(raw)
            if normalized:
                post_texts.append((kind, raw, normalized))
        for cand_kind, cand_raw, cand_norm in candidates:
            for post_kind, post_raw, post_norm in post_texts:
                exact = cand_norm == post_norm
                contained = _phrase_contained(
                    cand_norm, post_norm) or (
                        post_kind in ("title", "hook")
                        and _phrase_contained(
                            post_norm, cand_norm))
                if not (exact or contained):
                    continue
                matched = {
                    "id": fields["id"],
                    "title": fields["title"] or None,
                    "hook": fields["hook"] or None,
                    "published_at": (
                        str(fields["published_at"])
                        if fields["published_at"] is not None
                        else None),
                    "status": fields["status"] or "published",
                    "match_kind": "exact" if exact
                    else "contained",
                    "candidate_kind": cand_kind,
                    "post_field": post_kind,
                }
                return dict(
                    base, status=DUPLICATE_BLOCKED,
                    blocked=True, checked_count=checked,
                    matched=matched,
                    reason_code=DUPLICATE_BLOCKED,
                    detail_ar=(
                        "duplicate_blocked: نفس العنوان/الهوك "
                        "«%s» موجود على الصفحة اليوم%s%s — "
                        "يُحظر فتح بطاقة أو نشر ثانٍ حتى لا "
                        "تنقسم المشاهدات (درس «الحلاق» "
                        "27 ديسمبر 2026: نشران 22:33 بفارق "
                        "4 ثوانٍ، 263+235)"
                        % (cand_raw,
                           " مجدولًا" if fields["status"]
                           == "scheduled" else " منشورًا",
                           " (%s)" % fields["id"]
                           if fields["id"] else "")))
    return dict(
        base, status="clear", checked_count=checked,
        detail_ar="لا مكرر اليوم: قورن العنوان/الهوك بـ%d "
                  "منشورًا من منشورات الصفحة اليوم بلا "
                  "تطابق" % checked)


def _check_duplicate(spec, todays_posts, moment):
    guard = duplicate_today_guard(
        spec, todays_posts=todays_posts, now=moment)
    if guard["blocked"]:
        return _check(
            "duplicate_today", False, guard["detail_ar"],
            guard.get("reason_code") or DUPLICATE_BLOCKED), guard
    # غير متاح/لا ينطبق/سليم: لا حظر. الاستشاري يسمّي
    # التعذر صراحة فلا يُقرأ «جاهز» كإثبات خلوّ من مكرر.
    return _check(
        "duplicate_today", True, guard["detail_ar"],
        advisory=guard["status"] != "clear"), guard


def _first_comment_items(spec):
    """(قائمة (وسم، نص)، مشاكل نوع) لأول تعليق إن أُعطي.

    first_comment نص أو {منصة: نص}، وfirst_comments
    مثله؛ نوع آخر (قائمة مثلًا) مشكلة حاجبة لا استثناء.
    غيابه ليس مشكلة: مواصفات قائمة بلا أول تعليق."""
    items, problems = [], []
    for key in ("first_comment", "first_comments"):
        if key not in spec or spec.get(key) is None:
            continue
        value = spec[key]
        if isinstance(value, str):
            items.append(("أول تعليق", value))
        elif isinstance(value, dict):
            for platform, text in sorted(
                    value.items(), key=lambda kv: str(kv[0])):
                if not isinstance(platform, str) \
                        or not isinstance(text, str):
                    problems.append(
                        "أول تعليق %r: ليس نصًا" % (platform,))
                else:
                    items.append(
                        ("أول تعليق %s" % platform, text))
        else:
            problems.append(
                "%s ليس نصًا ولا قاموسًا (%s)"
                % (key, type(value).__name__))
    return items, problems


def _check_captions(spec):
    captions = spec.get("captions")
    if captions is None and spec.get("caption") is not None:
        captions = {spec.get("platform") or "default":
                    spec.get("caption")}
    if isinstance(captions, str):
        captions = {"default": captions}
    if captions is not None and not isinstance(captions, dict):
        # قائمة نصوص كانت ترفع ValueError غير ملتقط من
        # dict(captions)؛ الآن حاجب صريح (فشل مغلق).
        return _check(
            "captions", False,
            "captions ليست قاموس {منصة: نص} (%s) — سلامة "
            "الكابشن غير مثبتة (فشل مغلق)"
            % type(captions).__name__,
            "caption_invalid")
    if not captions:
        return _check(
            "captions", False,
            "لا كابشن مُدخل — سلامته غير مثبتة",
            "caption_missing")
    problems = []
    for platform in sorted(captions, key=str):
        text = captions[platform]
        if not isinstance(platform, str) or not platform.strip():
            problems.append("مفتاح كابشن ليس اسم منصة: %r"
                            % (platform,))
            continue
        if not isinstance(text, str):
            problems.append(
                "%s: كابشن ليس نصًا (%s)"
                % (platform, type(text).__name__))
            continue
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
    comment_items, comment_problems = _first_comment_items(spec)
    problems.extend(comment_problems)
    for label, text in comment_items:
        if not text.strip():
            problems.append("%s: فارغ" % label)
            continue
        dilemma = caption_dilemma(text)
        if dilemma:
            problems.append(
                "%s: معضلة مرقمة محذوفة «%s» — سؤال مفتوح "
                "خاص بالقصة بدلها" % (label, dilemma))
    if problems:
        return _check("captions", False, "؛ ".join(problems),
                      "caption_invalid")
    return _check(
        "captions", True,
        "الكابشنات سليمة (%d) بلا معضلة مرقمة%s"
        % (len(captions),
           " وأول تعليق سليم" if comment_items else ""))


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
    raw_platform = spec.get("platform")
    if raw_platform in (None, ""):
        return _check(
            "publish_session", False,
            "لا منصة مسماة — جلسة النشر غير مثبتة",
            "platform_missing")
    platform = normalize_platform(raw_platform)
    if platform is None:
        return _check(
            "publish_session", False,
            "منصة غير معروفة %r — جلسة النشر غير مثبتة "
            "(حاجب، لا افتراض انطباق/عدم انطباق)"
            % (raw_platform,),
            "platform_unknown")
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


def approval_card_plan(spec, now=None, minutes_until=None,
                       duplicate_guard=None):
    """خطة بطاقة موافقة فيسبوك: جدولة مبكرة لا نشر عند الموعد.

    يرجع {needs_card, verdict, scheduled_publish_time,
    latest_card_open_at, minutes_until, detail_ar,
    duplicate_guard}: duplicate_blocked إن نفس
    العنوان/الهوك على الصفحة اليوم (قائمة محقونة في
    spec أو حكم ``duplicate_guard`` محسوب سلفًا — لا
    بطاقة أصلًا، درس «الحلاق» 27 ديسمبر 2026)،
    already_scheduled إن وُجد scheduled_post_id (لا بطاقة
    ثانية ولا تكرار)، schedule_now إن بقي >=10 دقائق
    (أنشئ المنشور المجدول الآن فتُفتح البطاقة فورًا لا
    عند الموعد)، publish_now_late_risk إن فات حد الجدولة،
    not_applicable لغير فيسبوك. قائمة يوم غير متاحة لا
    تحجب البطاقة وتُسمّى في duplicate_guard. لا نشر هنا.
    """
    spec = dict(spec or {})
    raw_platform = spec.get("platform")
    platform = normalize_platform(raw_platform)
    moment = _coerce_now(now)
    planned_minutes = _minutes_of_day(spec.get("planned"))
    if planned_minutes is not None:
        # الدقائق الفعلية بالثواني وقاهرةً تحكم دائمًا:
        # قيمة ممرَّرة قديمة/بلا ثوانٍ لا تُجدول دون حد
        # 10 دقائق (9:59 متبقية ليست 10).
        minutes_until = _minutes_until(planned_minutes, moment)
    if platform is None:
        return {"needs_card": False,
                "verdict": "unknown_platform",
                "scheduled_publish_time": None,
                "latest_card_open_at": None,
                "minutes_until": minutes_until,
                "detail_ar": "منصة غير معروفة %r — خطة "
                             "البطاقة مرفوضة حاجبًا لا "
                             "not_applicable" % (raw_platform,),
                "duplicate_guard": duplicate_guard}
    if platform != "facebook":
        return {"needs_card": False,
                "verdict": "not_applicable",
                "scheduled_publish_time": None,
                "latest_card_open_at": None,
                "minutes_until": minutes_until,
                "detail_ar": "بطاقة موافقة فيسبوك لا تنطبق "
                             "على %s" % platform,
                "duplicate_guard": duplicate_guard}
    guard = duplicate_guard if duplicate_guard is not None \
        else duplicate_today_guard(spec, now=moment)
    if guard.get("blocked"):
        return {"needs_card": False,
                "verdict": DUPLICATE_BLOCKED,
                "scheduled_publish_time": None,
                "latest_card_open_at": None,
                "minutes_until": minutes_until,
                "detail_ar": guard["detail_ar"],
                "duplicate_guard": guard}
    if spec.get("scheduled_post_id"):
        return {"needs_card": False,
                "verdict": "already_scheduled",
                "scheduled_publish_time": None,
                "latest_card_open_at": None,
                "minutes_until": minutes_until,
                "detail_ar": "منشور مجدول قائم (%s) — لا "
                             "بطاقة ثانية ولا إنشاء مكرر"
                             % spec.get("scheduled_post_id"),
                "duplicate_guard": guard}
    if planned_minutes is None or minutes_until is None:
        return {"needs_card": True, "verdict": "unknown",
                "scheduled_publish_time": None,
                "latest_card_open_at": None,
                "minutes_until": minutes_until,
                "detail_ar": "موعد غير صالح — خطة البطاقة "
                             "غير مقاسة (فشل مغلق)",
                "duplicate_guard": guard}
    slot_at = moment.replace(
        hour=planned_minutes // 60,
        minute=planned_minutes % 60, second=0, microsecond=0)
    latest_open = planned_minutes - APPROVAL_CARD_LEAD_MINUTES
    latest_open_at = "%02d:%02d" % (
        (latest_open // 60) % 24, latest_open % 60)
    seconds_until = (slot_at - moment).total_seconds()
    if seconds_until >= SCHEDULE_MIN_AHEAD_MINUTES * 60:
        verdict = "schedule_now"
        scheduled_time = int(slot_at.timestamp())
        detail = ("أنشئ المنشور المجدول الآن بـ"
                  "--scheduled-publish-time %d (موعد %s) "
                  "فتُفتح بطاقة الموافقة قبل الموعد بـ%s "
                  "دقيقة لا عنده؛ آخر فتح آمن %s بهامش %d "
                  "دقيقة (انتظار مقاس حتى 107)"
                  % (scheduled_time,
                     spec.get("planned"),
                     _fmt_minutes(minutes_until),
                     latest_open_at, APPROVAL_CARD_LEAD_MINUTES))
    else:
        verdict = "publish_now_late_risk"
        # لا وقت جدولة يُسلَّم دون الحد: تسليمه كان
        # جدولةً فعلية بأقل من 10 دقائق.
        scheduled_time = None
        detail = ("فات حد الجدولة (بقي %s دقيقة بالثواني، "
                  "الحد الأدنى %d): النشر الفوري وبطاقته "
                  "عند الموعد خطر تأخر مقاس — سجّل السبب "
                  "ولا تفتح بطاقة ثانية قبل التحقق من عدم "
                  "نشر الأولى"
                  % (_fmt_minutes(minutes_until),
                     SCHEDULE_MIN_AHEAD_MINUTES))
    return {"needs_card": True, "verdict": verdict,
            "scheduled_publish_time": scheduled_time,
            "latest_card_open_at": latest_open_at,
            "minutes_until": minutes_until,
            "detail_ar": detail,
            "duplicate_guard": guard}


def _check_approval_card(spec, minutes_until,
                         duplicate_blocked=False,
                         lead_minutes=DEFAULT_LEAD_MINUTES):
    """حاجز هامش البطاقة: فيسبوك بلا مجدول وداخل 120 دقيقة.

    داخل هامش الجاهزية المطلوب نفسه (<lead_minutes)
    يحكم late_check أصلًا فلا ازدواج؛ وبين lead_minutes
    و120 بلا منشور مجدول فالجاهزية الظاهرة كاذبة:
    البطاقة لم تُفتح بعد وانتظارها المقاس (حتى 107
    دقائق) يأكل الموعد. الاستثناء يتبع lead_minutes
    الممرَّر لا 45 ثابتة (تدقيق 29 ديسمبر 2026).
    """
    platform = normalize_platform(spec.get("platform"))
    if duplicate_blocked:
        # المكرر محظور أصلًا: لا تعليمات بفتح بطاقة تناقض
        # الحظر؛ سبب التعثر الوحيد duplicate_blocked.
        return _check(
            "approval_card_lead", True,
            "لا بطاقة تُفتح: النشر محظور duplicate_blocked",
            advisory=True)
    if platform != "facebook" or spec.get("scheduled_post_id"):
        return _check(
            "approval_card_lead", True,
            "لا بطاقة فيسبوك معلقة لهذا الموعد",
            advisory=True)
    if minutes_until is None \
            or minutes_until >= APPROVAL_CARD_LEAD_MINUTES \
            or minutes_until < lead_minutes:
        return _check(
            "approval_card_lead", True,
            "هامش بطاقة الموافقة كافٍ أو يحكمه late_check",
            advisory=True)
    return _check(
        "approval_card_lead", False,
        "بطاقة موافقة فيسبوك لم تُفتح وبقي %s دقيقة فقط "
        "(الهامش الآمن %d؛ انتظار مقاس 48–107 دقائق "
        "26–27 ديسمبر) — ارندر الآن إن نقصت الحزمة "
        "وأنشئ منشورًا مجدولًا للموعد فورًا فتُفتح "
        "البطاقة الآن لا عند الموعد"
        % (_fmt_minutes(minutes_until),
           APPROVAL_CARD_LEAD_MINUTES),
        "approval_card_lead_short")


def check_readiness(spec, now=None,
                    lead_minutes=DEFAULT_LEAD_MINUTES,
                    omar_fn=None, session_probe=None,
                    youtube_session_source=None,
                    todays_posts=None):
    """افحص جاهزية موعد واحد قبل وقته بوقت كافٍ.

    spec: {slot, planned "HH:MM", platform, script_text أو
    recording_path, required_files (+pack_dir اختياري),
    caption أو captions {منصة: نص}, publish_route
    اختياري browser/api (تيك توك browser افتراضيًا فلا
    توكن API يحجب، وapi الصريح يجعل التوكن حاجبًا)،
    title/hook وtodays_posts لفيسبوك: عنوان/هوك الموعد
    وقائمة منشورات الصفحة اليوم المحقونة (أو وسيط
    todays_posts يغلبها؛ قائمة أو دالة ترجعها، بلا اتصال
    حي هنا) لحارس منع المكرر}.
    now قابل للحقن
    (بتوقيت القاهرة افتراضيًا). omar_fn/session_probe
    منفذا حقن للاختبارات والمجسّات الخاصة؛
    youtube_session_source مصدر دليل يوتيوب اختياري
    (browser_check لحظي قبل الموعد) يُمرَّر عبر
    as_session_probe إن لم يُعطَ session_probe صريح،
    وبلاه يوتيوب «غير متاح» بالسبب لا «متاحة».

    يرجع {ready, status, slot, planned, platform,
    checked_at, minutes_until, lead_minutes, checks,
    blockers, duplicate_guard, schedule_plan,
    lateness_record, detail_ar}:
    status ‏ready فقط إن سلمت الشروط وبقي هامش
    >= lead_minutes؛ not_ready لعائق شرطي (ومنه
    duplicate_blocked لنفس العنوان/الهوك على الصفحة
    اليوم فيُحظر فتح بطاقة/نشر ثانٍ ويُسجَّل بالسبب)؛
    late_check لفحص داخل الهامش/بعد الموعد؛ unknown
    لموعد غير صالح. قائمة يوم غير متاحة لا تحظر وتُسمّى
    «غير متاح» في duplicate_guard بعدّاد None لا صفرًا.
    lateness_record عند أي تعثر بصيغة publish_lateness
    {slot, planned, actual: None, reason}، وNone عند
    الجاهزية. لا نشر فعلي إطلاقًا.
    """
    spec = dict(spec or {})
    slot = str(spec.get("slot") or "").strip()
    planned = str(spec.get("planned") or "").strip()
    canonical = normalize_platform(spec.get("platform"))
    platform = canonical or str(
        spec.get("platform") or "").strip().lower()
    if canonical:
        # كل الفحوص ترى الاسم القانوني: fb فيسبوكٌ
        # بحارس مكرر وبطاقة وجلسة، لا منصة مجهولة.
        spec["platform"] = canonical
    moment = _coerce_now(now)
    if isinstance(lead_minutes, bool):
        lead = DEFAULT_LEAD_MINUTES
    else:
        try:
            lead = int(lead_minutes)
        except (TypeError, ValueError):
            lead = DEFAULT_LEAD_MINUTES
    lead = max(0, lead)
    planned_minutes = _minutes_of_day(planned)
    minutes_until = None
    if planned_minutes is not None:
        minutes_until = _minutes_until(planned_minutes, moment)
    duplicate_check, duplicate_guard = _check_duplicate(
        spec, todays_posts, moment)
    checks = [
        _check_omar(spec, omar_fn),
        _check_pack(spec),
        _check_captions(spec),
        _check_session(spec, session_probe,
                       youtube_session_source),
        duplicate_check,
        _check_approval_card(
            spec, minutes_until,
            duplicate_blocked=duplicate_guard["blocked"],
            lead_minutes=lead),
    ]
    schedule_plan = approval_card_plan(
        spec, now=moment, minutes_until=minutes_until,
        duplicate_guard=duplicate_guard)
    blockers = [c for c in checks if not c["ok"]]
    if planned_minutes is None:
        status = "unknown"
        reason = ("موعد مخطط غير صالح %r — الجاهزية غير "
                  "مقاسة (فشل مغلق)" % planned)
    elif blockers:
        status = "not_ready"
        # duplicate_blocked أولًا: سبب حظر النشر لا يضيع
        # في اقتطاع reason عند 300 حرف بسجل التأخر.
        ordered = sorted(
            blockers,
            key=lambda c: c["reason_code"] != DUPLICATE_BLOCKED)
        reason = "؛ ".join(c["detail_ar"] for c in ordered)
    elif minutes_until < lead:
        status = "late_check"
        reason = ("فحص الجاهزية متأخر: بقي %s دقيقة على "
                  "الموعد والهامش المطلوب %d — العائق لو "
                  "ظهر الآن لا وقت لإصلاحه"
                  % (_fmt_minutes(minutes_until), lead))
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
        "schedule_plan": schedule_plan,
        "duplicate_guard": duplicate_guard,
        "checks": checks,
        "blockers": blockers,
        "lateness_record": (None if ready else {
            "slot": slot,
            "planned": planned,
            "actual": None,
            "reason": reason[:300],
        }),
        "detail_ar": (
            "جاهز لموعد %s (%s): الشروط سليمة "
            "وبقي %s دقيقة" % (slot or planned, planned,
                                _fmt_minutes(minutes_until))
            if ready else
            "غير جاهز لموعد %s (%s): %s"
            % (slot or planned, planned, reason)),
    }


def log_readiness(result, log_path):
    """ألحق تعثرًا سطر JSONL بسجل التأخر؛ الجاهز لا يكتب.

    السطر يحمل lateness_record بصيغة publish_lateness
    نفسها + status/checked_at/blockers (أكواد الأسباب،
    ومنها duplicate_blocked) + duplicate_guard (حالة
    الحارس وعدّاده والمطابق إن وُجد) فيُقرأ بنيويًا عند
    قياس انضباط المواعيد. يرجع المسار المكتوب أو None
    عند الجاهزية/غياب المسار.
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
        "duplicate_guard": result.get("duplicate_guard"),
    })
    folder = os.path.dirname(os.path.abspath(log_path))
    os.makedirs(folder, exist_ok=True)
    with open(log_path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False,
                            sort_keys=True,
                            allow_nan=False) + "\n")
    return log_path
