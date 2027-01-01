#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""النشر — `studio.py publish`: فيديو واحد إلى صفحة فيسبوك ويوتيوب.

- فيسبوك: عبر facebook-cli المتصل أصلًا (`pages posts create`
  بملف MP4 واحد = Reel). يُتحقق من `state: published` في الإيصال؛
  والنشر الحقيقي يطلق بطاقة موافقة عادية (متوقعة، لا تُتجاوز).
- يوتيوب: عبر YouTube Data API v3 من بيئة .venv-youtube
  (lib/youtube_upload.py). يحتاج إعداد OAuth لمرة واحدة (انظر
  YOUTUBE_SETUP في README)؛ وبدون بيانات اعتماد لا يُرفع شيء —
  تُكتب حزمة رفع يدوي (metadata.json + description.txt +
  title.txt + steps.txt) بدل ادعاء رفع لم يحدث.
- `--dry-run` يطبع الحمولة الدقيقة لكل منصة دون نشر أي شيء.
- حدود المنصات تُفرض قبل أي استدعاء (كابشن فيسبوك 1024 حرفًا،
  عنوان يوتيوب 100 حرف، وصف يوتيوب 5000 حرف).
"""
import json
import os
import re
import shutil
import subprocess
import time

from lib import caption_templates as caption_templates_lib
from lib import errors as errors_lib
from lib.supertonic_voice import DISCLOSURE_LINE
from datetime import datetime
from zoneinfo import ZoneInfo

CAIRO_TZ = ZoneInfo("Africa/Cairo")
CAIRO_TZ_NAME = "Africa/Cairo"
SCHEDULE_FORMAT = "%Y-%m-%d %H:%M"

STUDIO_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

HASHTAGS = ["#قصص_وعبر", "#قصص_واقعية", "#قصص_مؤثرة", "#حكايات"]
PAGE_URL = "https://www.facebook.com/1048148471706586"
FB_CAPTION_LIMIT = 1024
YT_TITLE_LIMIT = 100
YT_DESC_LIMIT = 5000
YT_TAGS_LIMIT = 500
YT_CATEGORY_ENTERTAINMENT = "24"

FACEBOOK_BIN_CANDIDATES = ("facebook-cli",
                           "/opt/hatch/bin/facebook-cli")


class PublishError(Exception):
    """خطأ في بناء النشر أو تنفيذه (رسالته عربية)."""


def parse_schedule(value, now=None):
    """حوّل موعد جدولة إلى Unix (ثوانٍ).

    يقبل نصًا بصيغة "YYYY-MM-DD HH:MM" بتوقيت Africa/Cairo
    (الجولة 6: `studio.py publish --schedule "2026-11-23 19:00"`)،
    أو عددًا/نصًا رقميًا Unix جاهزًا (توافق مع --schedule القديم).
    يرفع PublishError عند صيغة خاطئة أو موعد في الماضي.
    """
    if value is None:
        raise PublishError("موعد الجدولة مفقود")
    if type(value) in (int, float):
        epoch = int(value)
    elif isinstance(value, str) and value.strip().lstrip("-").isdigit():
        epoch = int(value.strip())
    elif isinstance(value, str):
        text = value.strip()
        try:
            naive = datetime.strptime(text, SCHEDULE_FORMAT)
        except ValueError:
            raise PublishError(
                "صيغة موعد الجدولة خاطئة: «%s» — الصيغة المطلوبة "
                "YYYY-MM-DD HH:MM بتوقيت %s (مثال: 2026-11-23 19:00)"
                % (text, CAIRO_TZ_NAME))
        epoch = int(naive.replace(tzinfo=CAIRO_TZ).timestamp())
    else:
        raise PublishError("موعد الجدولة غير صالح: %r" % (value,))
    ref = int(time.time()) if now is None else int(now)
    if epoch <= ref:
        raise PublishError(
            "موعد الجدولة في الماضي (%s بتوقيت %s) — يجب أن يكون "
            "في المستقبل" % (format_schedule(epoch), CAIRO_TZ_NAME))
    return epoch


def format_schedule(epoch):
    """صِغ Unix كوقت قاهرة مقروء: "YYYY-MM-DD HH:MM Africa/Cairo"."""
    dt = datetime.fromtimestamp(int(epoch), tz=CAIRO_TZ)
    return "%s %s" % (dt.strftime(SCHEDULE_FORMAT), CAIRO_TZ_NAME)


def schedule_publish_at(epoch):
    """صِغ Unix كـ publishAt يوتيوب (RFC 3339 UTC بلا أجزاء ثانية)."""
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(int(epoch)))


def find_facebook_bin():
    for cand in FACEBOOK_BIN_CANDIDATES:
        path = shutil.which(cand) or (cand if os.path.isfile(cand) else None)
        if path:
            return path
    return None


def build_caption(title, caption, part_tag=None, ai_voice=False,
                  dilemma=None):
    """ابنِ كابشن فيسبوك: عنوان + نص + حزمة الهاشتاجات الثابتة.

    يفوّض القالب الفيسبوكي في lib.caption_templates داخليًا —
    نفس المخرجات بايتًا بايتًا (جولة Hermes v0.1.66).
    يرفع PublishError إن تجاوز 1024 حرفًا (حد المنصة).
    ai_voice=True يلحق سطر الإفصاح «صوت مولّد بالذكاء الاصطناعي»
    (إلزامي لترخيص Supertonic، المادة A(e)) قبل الهاشتاجات —
    لفيديوهات Supertonic فقط، لا لصوت Piper أبدًا.
    """
    try:
        return caption_templates_lib.render_platform_caption(
            "facebook", title, caption, part_tag=part_tag,
            ai_voice=ai_voice, dilemma=dilemma)
    except caption_templates_lib.CaptionTemplateError as e:
        raise PublishError(str(e))


def build_youtube_description(title, caption, moral="", ai_voice=False,
                              dilemma=None):
    """ابنِ وصف يوتيوب: هوك + ملخص + عبرة + اشتراك + روابط + هاشتاجات.

    ai_voice=True يلحق سطر الإفصاح «صوت مولّد بالذكاء الاصطناعي»
    (إلزامي لترخيص Supertonic، المادة A(e)) قبل الهاشتاجات —
    لفيديوهات Supertonic فقط، لا لصوت Piper أبدًا.
    """
    # dilemma مهمل عمدًا: الصيغة محذوفة نهائيًا 2026-12-17،
    # والوصف يبدأ بالعنوان/العبرة؛ وأي سطر صيغة في المدخلات
    # يُحذف فلا يصل لوصف جديد.
    _strip = caption_templates_lib.strip_dilemma_formula
    lines = []
    if _strip(title):
        lines.append(_strip(title))
    if _strip(caption):
        lines.append(_strip(caption))
    if _strip(moral):
        lines.append("العبرة: %s" % _strip(moral))
    lines.append("اشترك في القناة عشان قصة جديدة توصلك كل يوم.")
    lines.append("صفحة فيسبوك: %s" % PAGE_URL)
    if ai_voice:
        lines.append(DISCLOSURE_LINE)
    lines.append(" ".join(HASHTAGS))
    text = "\n".join(lines)
    if len(text) > YT_DESC_LIMIT:
        raise PublishError(
            "الوصف أطول من حد يوتيوب (5000 حرف): %d حرفًا"
            % len(text))
    return text


# تدقيق عنوان يوتيوب (تحليل 1 يناير 2027، أحدث 50 فيديو
# رسميًا، 35 شورتًا عمرها ≥3 أيام): العناوين ذات ثمن/زمن
# ملموس وسيطها 11.35 مشاهدة/يوم مقابل 5.30 بلا ملموس،
# وذات ضربتين (.../نتيجة) 7.41 مقابل 5.18، والقصيرة ≤6
# كلمات 5.01 مقابل 7.41. ارتباط لا سببية (احتفاظ/مصادر
# زيارات غير متاحة بلا OAuth) فالتدقيق تحذير لا حجب،
# وعنوان يوتيوب منفصل عن الهوك المنطوق ≤7 كلمات ببوابة
# الاسمين — لا يُقصّ العنوان لطول الهوك ولا يُطال الهوك
# لطول العنوان.
_YT_CONCRETE_RE = re.compile(
    r"\d|[٠-٩]|عشرين|تلات|ثلاث|أربع|خمس|سبع|عشر|سنين|سنة|"
    r"مليون|ألف|دنانير|درهم|الفجر|ساعة|ساعات|ليلة|يوم|"
    r"شهو|شهر|أسبوع|دقيقة")
_YT_SECOND_BEAT_RE = re.compile(
    r"\.\.\.|…|\.\.|فـ|فق|فأ|ولما|قبل ما|بعد ما|وهو|وهي|"
    r"إلا|لكن|فجأة")


def youtube_title_audit(title):
    """قائمة عيوب عنوان يوتيوب بدليل القناة نفسه (تحذير)."""
    hook = str(title or "").split("|")[0].strip()
    issues = []
    if not _YT_CONCRETE_RE.search(hook):
        issues.append(
            "بلا ثمن/زمن/عدد ملموس في العنوان (وسيط القناة "
            "به 11.35 مقابل 5.30 مشاهدة/يوم)")
    if not _YT_SECOND_BEAT_RE.search(hook):
        issues.append(
            "بلا ضربة ثانية/نتيجة ملمّحة بعد الإعداد "
            "(وسيط ذوات الضربتين 7.41 مقابل 5.18)")
    if len(hook.split()) <= 6:
        issues.append(
            "عنوان قصير ≤6 كلمات (وسيطه 5.01 مقابل 7.41) — "
            "أعد صياغته ضربتين بلا إطالة الهوك المنطوق")
    return issues


def build_youtube_title(title):
    title = (title or "").strip()
    if not title:
        raise PublishError("عنوان يوتيوب فارغ")
    if len(title) > YT_TITLE_LIMIT:
        raise PublishError(
            "عنوان يوتيوب أطول من 100 حرف: %d حرفًا" % len(title))
    return title


def facebook_argv(page_id, video, caption, schedule=None,
                  facebook_bin=None):
    """أمر facebook-cli الدقيق لنشر Reel (أو جدولته)."""
    fb = facebook_bin or find_facebook_bin()
    if not fb:
        raise PublishError("facebook-cli غير متاح في PATH")
    if not page_id:
        raise PublishError("معرّف الصفحة مفقود — مرّر --page-id أو "
                           "اضبط publish.page_id في config.yaml")
    if not os.path.isfile(video):
        raise PublishError("ملف الفيديو غير موجود: %s" % video)
    argv = [fb, "pages", "posts", "create",
            "--page-id", str(page_id),
            "--text", caption,
            "--privacy", "PUBLIC",
            "--file", os.path.abspath(video),
            "--media-caption", "1=%s" % caption]
    if schedule:
        argv += ["--scheduled-publish-time", str(int(schedule))]
    return argv


def _run(cmd, what, timeout=600):
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, errors="replace",
                              timeout=timeout)
    except FileNotFoundError:
        raise PublishError("%s: الأمر غير موجود: %s" % (what, cmd[0]))
    except subprocess.TimeoutExpired:
        raise PublishError("%s: انتهت المهلة (%d ثانية)"
                           % (what, timeout))
    return proc


def post_facebook(page_id, video, caption, schedule=None):
    """انشر Reel على الصفحة فعلًا. يتحقق من state في الإيصال.

    يرجع {"post_id": ..., "state": ..., "scheduled_post_id": ...}.
    يرفع PublishError عند أي فشل أو حالة غير منشورة/مجدولة.
    """
    # فحص مبكر لتوكن فيسبوك (جولة الأنماط W1): تحذير فقط —
    # الفشل هنا لا يمنع محاولة النشر نفسها، فيُبلَّغ عنها
    # بخطئها الخاص إن حدثت.
    try:
        from lib import social_publish as _social_publish
        _social_publish.facebook_token_preflight()
    except Exception as _pre_e:
        print("تحذير: فحص توكن فيسبوك المبكر فشل (%s)" % _pre_e)
    argv = facebook_argv(page_id, video, caption, schedule)
    proc = _run(argv, "النشر على فيسبوك")
    out = (proc.stdout or "").strip()
    if proc.returncode != 0:
        raw = (proc.stderr or out)[-500:]
        msg = ("فشل النشر على فيسبوك (رمز الخروج %d): %s"
               % (proc.returncode, raw))
        if raw.strip():
            # الخطأ الخام من facebook-cli إنجليزي غالبًا — ألحق
            # ترجمته العربية (lib.errors) دون حذف الأصل.
            msg += "\n" + errors_lib.explain_error_text(raw, "facebook")
        raise PublishError(msg)
    try:
        data = json.loads(out)
    except ValueError:
        raise PublishError("إيصال فيسبوك ليس JSON صالحًا: %s" % out[:300])
    state = data.get("state")
    post_id = (data.get("scheduled_post_id") or data.get("post_id")
               or data.get("id"))
    if schedule:
        if state != "scheduled" or not post_id:
            raise PublishError("الجدولة لم تُؤكد (state=%s): %s"
                               % (state, out[:300]))
        return {"post_id": post_id, "state": "scheduled",
                "scheduled_post_id": post_id}
    if state != "published" or not post_id:
        raise PublishError("النشر لم يُؤكد (state=%s): %s"
                           % (state, out[:300]))
    return {"post_id": post_id, "state": "published"}


def youtube_request_body(title, description, tags, privacy="public",
                         schedule=None, category_id=None):
    """جسم طلب YouTube videos.insert (كما يُرسل للـAPI).

    ملاحظة API: `publishAt` لا يقبله يوتيوب إلا مع
    `privacyStatus=private` — الفيديو المجدول يُنشأ خاصًا
    ويُنشر تلقائيًا عند موعد publishAt. أي privacy تُمرَّر
    مع جدولة تُستبدل بـ private هنا وفي youtube_upload.py.
    """
    tags = [t.strip() for t in (tags or []) if t and t.strip()]
    tags_text = ",".join(tags)
    if len(tags_text) > YT_TAGS_LIMIT:
        raise PublishError("وسوم يوتيوب أطول من 500 حرف: %d"
                           % len(tags_text))
    status = {"privacyStatus": privacy or "public"}
    if schedule:
        status["privacyStatus"] = "private"
        status["publishAt"] = schedule_publish_at(schedule)
    return {
        "snippet": {
            "title": build_youtube_title(title),
            "description": description,
            "tags": tags,
            "categoryId": category_id or YT_CATEGORY_ENTERTAINMENT,
        },
        "status": status,
    }


def youtube_payload(title, description, tags, privacy="public",
                    schedule=None, category_id=None, thumbnail=None):
    """حمولة يوتيوب الكاملة للطباعة في --dry-run (بلا رفع).

    مفتاح "schedule" (عند الجدولة فقط) بيانات عرض لا تُرسل
    للـAPI: وقت القاهرة + المنطقة الزمنية + publishAt + Unix.
    """
    payload = {
        "method": "youtube.videos.insert",
        "part": "snippet,status",
        "body": youtube_request_body(title, description, tags, privacy,
                                     schedule, category_id),
        "thumbnail": thumbnail or None,
        "upload": "resumable",
    }
    if schedule:
        payload["schedule"] = {
            "cairo": format_schedule(schedule),
            "timezone": CAIRO_TZ_NAME,
            "publishAt": schedule_publish_at(schedule),
            "unix": int(schedule),
        }
    return payload


def write_youtube_bundle(bundle_dir, video, title, description, tags,
                         privacy="public", schedule=None,
                         category_id=None, thumbnail=None):
    """اكتب حزمة رفع يدوي ليوتيوب (بلا بيانات اعتماد).

    لا ينسخ الفيديو (موجود أصلًا في مساره) — الحزمة بيانات وخطوات.
    يرجع مسار الحزمة.
    """
    os.makedirs(bundle_dir, exist_ok=True)
    body = youtube_request_body(title, description, tags, privacy,
                                schedule, category_id)
    with open(os.path.join(bundle_dir, "metadata.json"), "w",
              encoding="utf-8") as f:
        json.dump({"video": os.path.abspath(video), "body": body,
                   "thumbnail": (os.path.abspath(thumbnail)
                                 if thumbnail else None)},
                  f, ensure_ascii=False, indent=2, allow_nan=False)
    with open(os.path.join(bundle_dir, "title.txt"), "w",
              encoding="utf-8") as f:
        f.write(body["snippet"]["title"] + "\n")
    with open(os.path.join(bundle_dir, "description.txt"), "w",
              encoding="utf-8") as f:
        f.write(body["snippet"]["description"] + "\n")
    if thumbnail and os.path.isfile(thumbnail):
        import shutil as _shutil
        _shutil.copyfile(
            thumbnail,
            os.path.join(bundle_dir, "thumbnail"
                         + os.path.splitext(thumbnail)[1]))
    steps = (
        "رفع يدوي على يوتيوب (YouTube Studio):\n"
        "1) افتح https://studio.youtube.com وسجّل الدخول بحساب القناة.\n"
        "2) زر «إنشاء» ← «تحميل فيديو» واختر الملف في metadata.json\n"
        "   (حقل video).\n"
        "3) الصق العنوان من title.txt والوصف من description.txt.\n"
        "4) ارفع الصورة المصغرة من thumbnail.* إن وُجدت (زر «تحميل ملف»).\n"
        "5) الرؤية: %s — ثم «نشر».\n"
        "%s"
        "للرفع التلقائي لاحقًا: أكمل إعداد OAuth لمرة واحدة (انظر\n"
        "قسم YouTube في README) ثم أعد الأمر نفسه بلا --dry-run.\n"
        % (("private (مجدول — يُنشر تلقائيًا %s)"
            % format_schedule(schedule)) if schedule
           else (privacy or "public"),
           ("موعد النشر المجدول: %s (publishAt ‏%s).\n"
            % (format_schedule(schedule),
               schedule_publish_at(schedule))) if schedule else ""))
    with open(os.path.join(bundle_dir, "steps.txt"), "w",
              encoding="utf-8") as f:
        f.write(steps)
    return bundle_dir


# ------------------------------------------------ حزمة الفيديو
# (جولة أنماط v0.1.68): تصدير SRT مع كل ريندر (ai-shorts §6.13)
# + نسخة هاتف تحت 10 ميجابايت + نسخة رئيسية + غلاف + post.md
# (story-video §6.14) — مع كل فيديو، بلا خطوة يدوية إضافية.
PHONE_MAX_BYTES = 10 * 1024 * 1024
PHONE_MAX_MB = 10
# CRF تصاعدي: يبدأ بجودة عالية ويرفع الضغط حتى تدخل النسخة
# تحت 10 ميجابايت؛ وإن لم تدخل بأي قيمة يُرفض صراحةً.
PHONE_CRFS = (23, 26, 28, 30, 32, 35)
MASTER_CRF = 18


def _default_captions_path(video):
    """مسار captions.json المرافق للفيديو (المتعارف عليه في
    خط الإنتاج): <stem>.captions.json ثم captions.json بجانبه."""
    stem = os.path.splitext(os.path.abspath(video))[0]
    for cand in (stem + ".captions.json",
                 os.path.join(os.path.dirname(stem), "captions.json")):
        if os.path.isfile(cand):
            return cand
    return stem + ".captions.json"


def export_srt(video, captions_json_path=None, srt_path=None,
               write_srt_fn=None):
    """صدّر SRT بجانب MP4 — يُستدعى مع كل ريندر/نشر.

    يفوّض `write_srt(captions_json_path, srt_path)` من
    lib.caption_timing (ملف عامل آخر — الواجهة المطلوبة منه:
    الدالة بالاسم والتوقيع نفسيهما). write_srt_fn قابلة
    للحقن في الاختبارات. يرجع مسار ملف SRT. يرفع
    PublishError إن غاب ملف الكابشن أو غابت الدالة (واجهة
    مطلوبة لم تُسلَّم بعد — لا SRT صامت بلا كابشن).
    """
    captions = (captions_json_path or _default_captions_path(video))
    if not os.path.isfile(captions):
        raise PublishError(
            "ملف الكابشن غير موجود — لا يمكن تصدير SRT: %s"
            % captions)
    srt = srt_path or (os.path.splitext(os.path.abspath(video))[0]
                       + ".srt")
    fn = write_srt_fn
    if fn is None:
        try:
            from lib import caption_timing as caption_timing_lib
            fn = caption_timing_lib.write_srt
        except (ImportError, AttributeError) as e:
            raise PublishError(
                "واجهة مطلوبة: lib.caption_timing.write_srt غير "
                "موجودة بعد — يعرّفها عامل lib/caption_timing.py "
                "(التوقيع: write_srt(captions_json_path, srt_path))؛ "
                "فلم يُصدَّر SRT (%s)" % e)
    fn(captions, srt)
    if not os.path.isfile(srt):
        raise PublishError(
            "تصدير SRT لم ينتج ملفًا: %s" % srt)
    return srt


def _encode_with_ffmpeg(src, dst, crf):
    """رمّب نسخة بـffmpeg (libx264 + CRF) — يرجع حجم الملف."""
    import shutil as _shutil
    if not _shutil.which("ffmpeg"):
        raise PublishError("ffmpeg غير متاح — لا يمكن ترميب نسخة "
                           "من الفيديو")
    cmd = ["ffmpeg", "-y", "-v", "error", "-i",
           os.path.abspath(src), "-c:v", "libx264", "-crf", str(crf),
           "-preset", "veryfast", "-c:a", "copy",
           os.path.abspath(dst)]
    proc = _run(cmd, "ترميب نسخة فيديو", timeout=1200)
    if proc.returncode != 0:
        raise PublishError(
            "فشل ترميب نسخة الفيديو (CRF %d): %s"
            % (crf, (proc.stderr or proc.stdout or "")[-300:]))
    if not os.path.isfile(dst):
        raise PublishError("الترميب لم ينتج ملفًا: %s" % dst)
    return os.path.getsize(dst)


def _encode_size(encode_fn, crf, src, dst):
    """شغّل دالة ترميب محقونة أو الافتراضية — يرجع الحجم."""
    if encode_fn is not None:
        size = encode_fn(crf, src, dst)
        if size is not None:
            return int(size)
        if not os.path.isfile(dst):
            raise PublishError("الترميب لم ينتج ملفًا: %s" % dst)
        return os.path.getsize(dst)
    return _encode_with_ffmpeg(src, dst, crf)


def build_phone_version(video, out_path=None, encode_fn=None,
                        crfs=PHONE_CRFS, max_bytes=PHONE_MAX_BYTES):
    """نسخة الهاتف: CRF تصاعدي حتى تدخل تحت 10 ميجابايت.

    يرجع {"path", "crf", "size_bytes"}. يرفع PublishError إن
    لم تدخل بأي CRF (يسمّي آخر حجم مقاس) — بلا نسخة فوق الحد
    صامتة. encode_fn(crf, src, dst) -> حجم أو None — للحقن
    في الاختبارات بلا ffmpeg حقيقي.
    """
    if not os.path.isfile(video):
        raise PublishError("ملف الفيديو غير موجود: %s" % video)
    stem = os.path.splitext(os.path.abspath(video))[0]
    out = out_path or (stem + "-phone.mp4")
    last_size = None
    for crf in crfs:
        size = _encode_size(encode_fn, crf, video, out)
        last_size = size
        if size < max_bytes:
            return {"path": out, "crf": int(crf),
                    "size_bytes": int(size)}
    raise PublishError(
        "نسخة الهاتف لم تدخل تحت %d ميجابايت بأي CRF (آخر حجم "
        "مقاس: %d بايت عند CRF %d) — الفيديو الأصلي كبير جدًا؛ "
        "قصّره قبل إعادة المحاولة"
        % (PHONE_MAX_MB, last_size, crfs[-1]))


def build_master_version(video, out_path=None, encode_fn=None,
                         crf=MASTER_CRF):
    """النسخة الرئيسية عالية الجودة (CRF 18 افتراضيًا).

    يرجع {"path", "crf", "size_bytes"}."""
    if not os.path.isfile(video):
        raise PublishError("ملف الفيديو غير موجود: %s" % video)
    stem = os.path.splitext(os.path.abspath(video))[0]
    out = out_path or (stem + "-master.mp4")
    size = _encode_size(encode_fn, crf, video, out)
    return {"path": out, "crf": int(crf), "size_bytes": int(size)}


def _extract_first_frame(video, out_path):
    """استخرج الإطار الأول بـffmpeg — يرجع المسار."""
    import shutil as _shutil
    if not _shutil.which("ffmpeg"):
        raise PublishError("ffmpeg غير متاح — لا يمكن استخراج "
                           "غلاف الفيديو")
    cmd = ["ffmpeg", "-y", "-v", "error", "-ss", "0", "-i",
           os.path.abspath(video), "-frames:v", "1",
           os.path.abspath(out_path)]
    proc = _run(cmd, "استخراج غلاف الفيديو", timeout=300)
    if proc.returncode != 0 or not os.path.isfile(out_path):
        raise PublishError(
            "فشل استخراج غلاف الفيديو: %s"
            % ((proc.stderr or proc.stdout or "")[-300:]
               or "بلا تفاصيل"))
    return out_path


def extract_cover(video, out_path=None, frame_fn=None):
    """غلاف الفيديو من الإطار الأول — يرجع مسار الغلاف.

    frame_fn(video, out_path) -> مسار — للحقن في الاختبارات.
    """
    if not os.path.isfile(video):
        raise PublishError("ملف الفيديو غير موجود: %s" % video)
    stem = os.path.splitext(os.path.abspath(video))[0]
    out = out_path or (stem + "-cover.jpg")
    if frame_fn is not None:
        result = frame_fn(video, out)
        path = result or out
        if not os.path.isfile(path):
            raise PublishError("استخراج الغلاف لم ينتج ملفًا: %s"
                               % path)
        return path
    return _extract_first_frame(video, out)


def build_video_package(video, title, caption, moral="",
                        out_dir=None, captions_json_path=None,
                        encode_fn=None, frame_fn=None,
                        write_srt_fn=None, include_srt=True,
                        first_comment=None):
    """ابنِ حزمة الفيديو الكاملة مع كل ريندر/نشر:

    - ملف .srt بجانب الـmp4 (عبر export_srt — واجهة
      lib.caption_timing.write_srt)؛
    - نسخة هاتف تحت 10 ميجابايت (CRF تصاعدي)؛
    - نسخة رئيسية عالية الجودة (CRF 18)؛
    - غلاف من الإطار الأول؛
    - ملف post.md (نص منشور جاهز — محتواه من
      lib.social_publish.build_post_md).
    يرجع قاموسًا بكل المسارات (srt/phone/master/cover/
    post_md). أي خطوة تفشل ترفع PublishError قبل إرجاع
    حزمة ناقصة. include_srt=False يتخطى SRT (لفيديو بلا
    كابشن مقاس — يُستخدم صراحةً فقط).
    """
    if not os.path.isfile(video):
        raise PublishError("ملف الفيديو غير موجود: %s" % video)
    stem = os.path.splitext(os.path.abspath(video))[0]
    base = stem
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
        base = os.path.join(os.path.abspath(out_dir),
                            os.path.basename(stem))
    package = {"video": os.path.abspath(video)}
    if include_srt:
        package["srt"] = export_srt(
            video, captions_json_path=captions_json_path,
            srt_path=base + ".srt", write_srt_fn=write_srt_fn)
    phone = build_phone_version(video, out_path=base + "-phone.mp4",
                                encode_fn=encode_fn)
    package["phone"] = phone
    master = build_master_version(video, out_path=base + "-master.mp4",
                                  encode_fn=encode_fn)
    package["master"] = master
    package["cover"] = extract_cover(
        video, out_path=base + "-cover.jpg", frame_fn=frame_fn)
    from lib import social_publish as social_publish_lib
    post_text = social_publish_lib.build_post_md(
        title, caption, moral=moral,
        video_name=os.path.basename(video),
        first_comment=first_comment)
    post_path = base + "-post.md"
    with open(post_path, "w", encoding="utf-8") as f:
        f.write(post_text)
    package["post_md"] = post_path
    return package


def youtube_venv_python(studio_dir=None):
    """مفسّر بيئة YouTube (.venv-youtube) إن وُجد، وإلا None."""
    path = os.path.join(studio_dir or STUDIO_DIR, ".venv-youtube",
                        "bin", "python")
    return path if os.path.isfile(path) else None


def youtube_preflight(token, title, description, tags, video_size,
                      studio_dir=None, runner=None):
    """فحص ما قبل النشر على يوتيوب (الجولة 8 — بلا إرسال أي بايت
    من الفيديو وبلا نشر).

    ينفذ lib/youtube_upload.py preflight بمفسّر .venv-youtube:
    صلاحية التوكن أولًا، ثم إنشاء جلسة رفع قابلة للاستئناف.
    يرجع {"ok": True, "report": ...} عند النجاح. يرفع
    PublishError برسالة عربية عند فشل التوكن أو فشل SSL
    (بروكسي الـVM — رسالة الرفع اليدوي الجاهزة). runner:
    دالة قابلة للحقن runner(argv) -> (returncode, stdout,
    stderr) — للاختبار بلا عملية فرعية.
    """
    venv_python = youtube_venv_python(studio_dir)
    if not venv_python:
        raise PublishError("بيئة YouTube غير موجودة (.venv-youtube) — "
                           "شغّل setup.sh أولًا")
    token = os.path.expanduser(token) if token else None
    if not token or not os.path.isfile(token):
        raise PublishError("لا يوجد توكن يوتيوب (%s) — أكمل إعداد "
                           "OAuth لمرة واحدة (studio.py youtube-auth)؛ "
                           "ولم تُجرَ أي محاولة شبكة"
                           % (token or "youtube-token.json"))
    # «-I» (معزول) إلزامي: بدونه يضيف بايثون مجلد lib/ إلى
    # sys.path فيظلّل lib/queue.py وحدة stdlib ‏queue فينكسر
    # urllib3 (AttributeError: module 'queue' has no attribute
    # 'LifoQueue') قبل أي شبكة — وهو نفس الخلل الكامن في مسار
    # الرفع الحقيقي upload_youtube. -I يبقي site-packages
    # البيئة ويستبعد مجلد السكربت.
    uploader = os.path.join(studio_dir or STUDIO_DIR, "lib",
                            "youtube_upload.py")
    cmd = [venv_python, "-I", uploader, "preflight",
           "--token", token,
           "--title", build_youtube_title(title),
           "--description", description or "",
           "--tags", ",".join(tags or []),
           "--video-size", str(int(video_size))]
    if runner is None:
        proc = _run(cmd, "فحص ما قبل النشر على يوتيوب", timeout=120)
        returncode, out, err = (proc.returncode, proc.stdout or "",
                                proc.stderr or "")
    else:
        returncode, out, err = runner(cmd)
    report = (out or "").strip()
    if returncode != 0:
        raw = (err or out or "").strip()
        if "WRONG_VERSION_NUMBER" in raw or "الرفع اليدوي" in raw \
                or "YouTube Studio" in raw:
            # رسالة الرافع نفسه عربية جاهزة (فشل SSL) — تُمرَّر
            # كما هي بلا تغليف إضافي.
            raise PublishError(raw)
        raise PublishError(
            "فشل فحص ما قبل النشر على يوتيوب (رمز الخروج %d): %s"
            % (returncode, raw[-800:] if raw else "بلا تفاصيل"))
    return {"ok": True, "report": report}


def upload_youtube(video, title, description, tags, privacy="public",
                   schedule=None, category_id=None, thumbnail=None,
                   client_secrets=None, token=None, studio_dir=None,
                   timeout=1800):
    """ارفع إلى يوتيوب عبر API (يحتاج token.json صالحًا).

    ينفذ lib/youtube_upload.py بمفسّر .venv-youtube. يرجع
    {"video_id": ..., "url": ...}. يرفع PublishError عند غياب
    بيانات الاعتماد أو فشل الرفع.
    """
    venv_python = youtube_venv_python(studio_dir)
    if not venv_python:
        raise PublishError("بيئة YouTube غير موجودة (.venv-youtube) — "
                           "شغّل setup.sh أولًا")
    token = os.path.expanduser(token) if token else None
    if not token or not os.path.isfile(token):
        raise PublishError("لا يوجد توكن يوتيوب صالح (%s) — أكمل إعداد "
                           "OAuth لمرة واحدة (studio.py youtube-auth)"
                           % (token or "youtube-token.json"))
    uploader = os.path.join(studio_dir or STUDIO_DIR, "lib",
                            "youtube_upload.py")
    cmd = [venv_python, "-I", uploader, "upload",
           "--video", os.path.abspath(video),
           "--title", build_youtube_title(title),
           "--description", description,
           "--tags", ",".join(tags or []),
           "--privacy", privacy or "public",
           "--token", token]
    if schedule:
        cmd += ["--publish-at", schedule_publish_at(schedule)]
    if category_id:
        cmd += ["--category-id", category_id]
    if thumbnail:
        cmd += ["--thumbnail", os.path.abspath(thumbnail)]
    proc = _run(cmd, "الرفع على يوتيوب", timeout=timeout)
    out = (proc.stdout or "").strip()
    if proc.returncode != 0:
        raw = (proc.stderr or out)[-500:]
        msg = ("فشل الرفع على يوتيوب (رمز الخروج %d): %s"
               % (proc.returncode, raw))
        if raw.strip():
            # الخطأ الخام من رافع يوتيوب إنجليزي غالبًا — ألحق
            # ترجمته العربية (lib.errors) دون حذف الأصل.
            msg += "\n" + errors_lib.explain_error_text(raw, "youtube")
        raise PublishError(msg)
    try:
        data = json.loads(out)
    except ValueError:
        raise PublishError("مخرجات رافع يوتيوب ليست JSON صالحًا: %s"
                           % out[:300])
    if not data.get("video_id"):
        raise PublishError("الرفع لم يرجع معرّف فيديو: %s" % out[:300])
    return data
