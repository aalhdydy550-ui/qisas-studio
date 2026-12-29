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
_DIACRITICS_RE = re.compile(r"[ً-ٰٟـ]")
_URL_RE = re.compile(r"https?://\S+|www\.\S+")
_HASHTAG_RE = re.compile(r"#\S+")
_NON_WORD_RE = re.compile(r"[^\w\s]+", re.UNICODE)
_ISO_DATE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})")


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
    match = _ISO_DATE_RE.match(text)
    if match:
        try:
            return date(*(int(g) for g in match.groups()))
        except ValueError:
            return None
    try:
        moment = datetime.fromisoformat(
            text.replace("Z", "+00:00"))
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
    duplicate_blocked لنفس العنوان/الهوك منشورًا أو
    مجدولًا اليوم (مجدول اليوم يحظر أيضًا: بطاقتان
    معلّقتان هما أصل درس «الحلاق»)، clear لقائمة مقروءة
    بلا تطابق (checked_count عدد منشورات اليوم المفحوصة،
    والفراغ الحقيقي صفر)، unavailable لتعذر القائمة أو
    غياب عنوان/هوك للمقارنة (checked_count ‏None لا صفرًا
    ولا حظر)، not_applicable لغير فيسبوك."""
    spec = dict(spec or {})
    platform = str(spec.get("platform") or "facebook") \
        .strip().lower()
    base = {"blocked": False, "platform": platform,
            "checked_count": None, "matched": None,
            "reason_code": None}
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
        return _check("duplicate_today", False,
                      guard["detail_ar"], DUPLICATE_BLOCKED), guard
    # غير متاح/لا ينطبق/سليم: لا حظر. الاستشاري يسمّي
    # التعذر صراحة فلا يُقرأ «جاهز» كإثبات خلوّ من مكرر.
    return _check(
        "duplicate_today", True, guard["detail_ar"],
        advisory=guard["status"] != "clear"), guard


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
    platform = str(spec.get("platform") or "").strip().lower()
    moment = _coerce_now(now)
    planned_minutes = _minutes_of_day(spec.get("planned"))
    if minutes_until is None and planned_minutes is not None:
        minutes_until = planned_minutes - (
            moment.hour * 60 + moment.minute)
    if platform != "facebook":
        return {"needs_card": False,
                "verdict": "not_applicable",
                "scheduled_publish_time": None,
                "latest_card_open_at": None,
                "minutes_until": minutes_until,
                "detail_ar": "بطاقة موافقة فيسبوك لا تنطبق "
                             "على %s" % (platform or "غير مسماة"),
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
    if minutes_until >= SCHEDULE_MIN_AHEAD_MINUTES:
        verdict = "schedule_now"
        detail = ("أنشئ المنشور المجدول الآن بـ"
                  "--scheduled-publish-time %d (موعد %s) "
                  "فتُفتح بطاقة الموافقة قبل الموعد بـ%d "
                  "دقيقة لا عنده؛ آخر فتح آمن %s بهامش %d "
                  "دقيقة (انتظار مقاس حتى 107)"
                  % (int(slot_at.timestamp()),
                     spec.get("planned"), minutes_until,
                     latest_open_at, APPROVAL_CARD_LEAD_MINUTES))
    else:
        verdict = "publish_now_late_risk"
        detail = ("فات حد الجدولة (بقي %d دقيقة، الحد "
                  "الأدنى %d): النشر الفوري وبطاقته عند "
                  "الموعد خطر تأخر مقاس — سجّل السبب "
                  "ولا تفتح بطاقة ثانية قبل التحقق من عدم "
                  "نشر الأولى"
                  % (minutes_until, SCHEDULE_MIN_AHEAD_MINUTES))
    return {"needs_card": True, "verdict": verdict,
            "scheduled_publish_time": int(slot_at.timestamp()),
            "latest_card_open_at": latest_open_at,
            "minutes_until": minutes_until,
            "detail_ar": detail,
            "duplicate_guard": guard}


def _check_approval_card(spec, minutes_until,
                         duplicate_blocked=False):
    """حاجز هامش البطاقة: فيسبوك بلا مجدول وداخل 120 دقيقة.

    داخل هامش الجاهزية نفسه (<45) يحكم late_check أصلًا
    فلا ازدواج؛ وبين 45 و120 بلا منشور مجدول فالجاهزية
    الظاهرة كاذبة: البطاقة لم تُفتح بعد وانتظارها
    المقاس (حتى 107 دقائق) يأكل الموعد.
    """
    platform = str(spec.get("platform") or "").strip().lower()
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
            or minutes_until < DEFAULT_LEAD_MINUTES:
        return _check(
            "approval_card_lead", True,
            "هامش بطاقة الموافقة كافٍ أو يحكمه late_check",
            advisory=True)
    return _check(
        "approval_card_lead", False,
        "بطاقة موافقة فيسبوك لم تُفتح وبقي %d دقيقة فقط "
        "(الهامش الآمن %d؛ انتظار مقاس 48–107 دقائق "
        "26–27 ديسمبر) — ارندر الآن إن نقصت الحزمة "
        "وأنشئ منشورًا مجدولًا للموعد فورًا فتُفتح "
        "البطاقة الآن لا عند الموعد"
        % (minutes_until, APPROVAL_CARD_LEAD_MINUTES),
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
            duplicate_blocked=duplicate_guard["blocked"]),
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
            "وبقي %d دقيقة" % (slot or planned, planned,
                                minutes_until)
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
