#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""لوحة أرقام موحدة + تحليل يوتيوب قبل الرفع (تحسينات 2026-12-13 «كلها»).

جزءان:

1. **تحليل ما قبل الرفع** (`pre_upload_summary`): يقرأ قناة
   يوتيوب الرسمية (قناة المستخدم من إعداد ``metrics``) عبر
   `lib.yt_official` — أحدث فيديو، معدل مشاهدات/يوم،
   والشواذ بمضاعف وسيط القناة — ويسجّل ملخصًا يقارنه
   خط النشر قبل الرفع. لا يرفع أبدًا: أي فشل (لا مفتاح،
   حصة، شبكة) يرجع ``available: False`` بسبب عربي، فلا
   يوقف النشر. دفتر حصة JSONL خارج المستودع يسجّل كل
   استهلاك، وسقف يومي محافظ للاستوديو (الافتراضي 1000
   وحدة من 10,000 رسمية؛ بحث=100، قناة=3) — تجاوزه
   يتخطى القراءة ويسجّل التخطي بدل حرق الحصة.

2. **لوحة موحدة** (`build_board`): يوتيوب حيًا كما فوق +
   فيسبوك قراءة فقط عبر `facebook-cli pages
   account-insights` إن توفرت الأداة + تيك توك من أحدث
   سجل تحليل يومي في مجلد يضبطه المستخدم
   (``metrics.tiktok_daily_dir``)
   (أرقام موثقة بتاريخها، لا قراءة حية). ما لا يمكن
   قراءته يُذكر «غير متاح» بسببه — لا أرقام مخترعة أبدًا.

3. **لقطة يومية ثابتة** (`record_snapshot`): أول عرض للوحة
   في اليوم (``show``/``alert`` — مسار الموجز/اللوحة اليومي
   القائم، بلا كرون جديد) يثبّت لقطة بتاريخها في سجل JSONL
   خارج المستودع، ولا تُستبدل في اليوم نفسه مهما تكرر
   العرض؛ هكذا توجد دائمًا لقطة قبل ~7 أيام فيعمل تنبيه
   التراجع الأسبوعي فعليًا. اللقطة تحمل أرقام المنصات
   الثلاث ومصدر كل رقم، وغياب أي رقم يُسجَّل «غير متاح»
   بسببه في حقل ``unavailable``.

مسار يوتيوب الأساسي مؤقتًا هو مفتاح YouTube Data API
الرسمي (محفوظ مقفولًا خارج المستودع) حتى عودة رصيد vidIQ
في 2026-12-28 — التفاصيل في ``docs/metrics-snapshot-ar.md``.

كل المصادر قابلة للحقن للاختبار (client/runner/مسارات).
"""
import json
import os
import re
import shutil
import statistics
import subprocess
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

CAIRO = ZoneInfo("Africa/Cairo")

# بلا افتراضيات مالك: القيم من config.yaml قسم ``metrics``
# (فارغة في config.example.yaml) — غيابها = «غير مضبوط» صراحة
# بدل عرض أرقام حساب غير المستخدم (تدقيق مستخدم جديد).
DEFAULT_CHANNEL = ""
DEFAULT_FB_PAGE_ID = ""
DEFAULT_TIKTOK_USERNAME = ""


def resolve_settings(cfg=None):
    """إعدادات اللوحة من config (قسم metrics، وبدائل publish).

    cfg قاموس إعداد جاهز أو None فيُقرأ config.yaml بجانب جذر
    الاستوديو (أو STUDIO_CONFIG). ترجع قاموسًا بقيم نصية
    (فارغ = غير مضبوط) — لا قيم مالك مضمّنة أبدًا.
    """
    if cfg is None:
        cfg = {}
        override = os.environ.get("STUDIO_CONFIG", "").strip()
        root = os.path.dirname(os.path.dirname(
            os.path.abspath(__file__)))
        candidates = ([os.path.expanduser(override)] if override
                      else [os.path.join(root, n) for n in
                            ("config.yaml", "config.yml")])
        for path in candidates:
            if not os.path.isfile(path):
                continue
            try:
                import yaml
                with open(path, encoding="utf-8") as fh:
                    cfg = yaml.safe_load(fh) or {}
            except Exception:
                cfg = {}
            break
    metrics = cfg.get("metrics") or {}
    publish = cfg.get("publish") or {}
    def _s(value):
        return str(value).strip() if value not in (None, "") else ""
    return {
        "youtube_channel": _s(metrics.get("youtube_channel")),
        "facebook_page_id": _s(metrics.get("facebook_page_id")
                               or publish.get("page_id")),
        "tiktok_daily_dir": _s(metrics.get("tiktok_daily_dir")),
        "tiktok_username": _s(metrics.get("tiktok_username")
                              or publish.get("tiktok_username")),
    }
# سقف الاستوديو اليومي المحافظ من حصة يوتيوب الرسمية
# (10,000 وحدة/يوم): قراءة قناة=3، بحث=100 — 1000 تكفي
# كل مواعيد اليوم وبحثًا واسعًا بلا اقتراب من الحد الرسمي.
DEFAULT_DAILY_QUOTA_CAP = 1000
CHANNEL_COST = 3  # channels + playlistItems + videos
LEDGER_FILE = os.path.join(os.path.expanduser("~"), ".config",
                           "qisas-studio", "yt-quota-ledger.jsonl")
TIKTOK_DAILY_DIR = ""  # يُضبط في config: metrics.tiktok_daily_dir


class MetricsBoardError(ValueError):
    """خطأ عربي واضح في مدخلات اللوحة."""


# --- دفتر الحصة -------------------------------------------------

def cairo_day(value=None):
    """يوم المقاييس بتاريخ Africa/Cairo دائمًا (عيب مؤجل 5).

    اللحظة نفسها بأي تمثيل — UTC أو offset آخر — تعطي اليوم
    نفسه؛ والساذج (naive) يُفترض توقيت القاهرة الحائطي كما في
    ``perf_memory`` وباقي وحدات اليوم. يقبل datetime أو نص
    ISO أو None (الآن). نص فاسد = ValueError صريح.
    """
    if value is None:
        moment = datetime.now(timezone.utc)
    elif isinstance(value, datetime):
        moment = value
    elif isinstance(value, str) and value.strip():
        moment = datetime.fromisoformat(
            value.strip().replace("Z", "+00:00"))
    else:
        raise ValueError("طابع زمني غير صالح: %r" % (value,))
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=CAIRO)
    return moment.astimezone(CAIRO).strftime("%Y-%m-%d")


def _cairo_date(value=None):
    return datetime.strptime(cairo_day(value), "%Y-%m-%d").date()


# اسم قديم مضلل (كان يوم UTC/تمثيل) — يبقى توافقًا فقط،
# وقيمته الآن يوم القاهرة ككل يوم مقاييس.
_today_utc = cairo_day


def ledger_today(path=None, now=None):
    """وحدات اليوم المسجلة في الدفتر (0 إن لا دفتر)."""
    path = path or LEDGER_FILE
    today = cairo_day(now)
    total = 0
    try:
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    row = json.loads(line)
                except ValueError:
                    continue
                if not isinstance(row, dict):
                    continue
                if row.get("date") == today:
                    units = row.get("units")
                    # قيد سالب/bool/كسري لا يمحو إنفاقًا (عيب مؤجل 2)
                    if isinstance(units, int) \
                            and not isinstance(units, bool) \
                            and units > 0:
                        total += units
    except OSError:
        return 0
    return total


def ledger_record(units, action, path=None, now=None, note=""):
    """سجّل استهلاكًا (أو تخطيًا بوحدات 0) في الدفتر."""
    if isinstance(units, bool) or not isinstance(units, int) \
            or units < 0:
        raise MetricsBoardError(
            "وحدات الدفتر يجب أن تكون عددًا صحيحًا غير سالب: %r"
            % (units,))
    path = path or LEDGER_FILE
    row = {"date": cairo_day(now),
           "ts": (now or datetime.now(timezone.utc)).isoformat(),
           "action": action, "units": units}
    if note:
        row["note"] = note
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False, allow_nan=False) + "\n")
    except OSError:
        pass  # الدفتر توثيق لا حاجب نشر
    return row


def quota_status(cap=DEFAULT_DAILY_QUOTA_CAP, path=None, now=None):
    used = ledger_today(path, now)
    return {"date": cairo_day(now), "used_today": used,
            "studio_cap": int(cap),
            "remaining_under_cap": max(0, int(cap) - used),
            "official_daily_limit": 10000}


# --- تحليل يوتيوب قبل الرفع --------------------------------------

# حد العمر الأدنى لعرض معدل مشاهدات/يوم (عيب تجربة 2026-12-14):
# فيديو عمره دقائق كان يظهر «100.0/يوم» لأن المعدل يُستقرأ من
# أرضية عمر صغيرة — رقم مضلل يُقرأ حكمًا. قبل اكتمال يوم كامل
# المعدل استقراء لا قياس، فيُعلَّم الفيديو «حديث» ويُحجب المعدل
# (views_per_day=None) حتى يستقر.
MIN_RATE_AGE_HOURS = 24.0


def video_age_hours(published_at, now=None):
    """عمر فيديو بالساعات من published_at ISO — أو None إن
    غاب/فسد التاريخ (عمر مجهول لا يُخترع)."""
    text = str(published_at or "").strip()
    if not text:
        return None
    try:
        dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    moment = now or datetime.now(timezone.utc)
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return max(0.0, (moment - dt).total_seconds() / 3600.0)


def _rate_fields(video, now=None):
    """حقول معدل فيديو: views_per_day محجوبًا للحديث/المجهول.

    يرجع {views_per_day, fresh, age_hours, rate_note}: حديث
    (عمره < MIN_RATE_AGE_HOURS) أو عمره مجهول ⇒ المعدل None
    وملاحظة عربية تشرح الحجب — لا رقم مستقرأ مضلل أبدًا.
    """
    age = video_age_hours(video.get("published_at"), now)
    if age is None:
        return {"views_per_day": None, "fresh": False,
                "age_hours": None,
                "rate_note": "عمر الفيديو غير معروف — المعدل/يوم "
                             "لا يُعرض بلا تاريخ نشر"}
    if age < MIN_RATE_AGE_HOURS:
        return {"views_per_day": None, "fresh": True,
                "age_hours": round(age, 1),
                "rate_note": "حديث (عمره %.1f ساعة) — المعدل/يوم "
                             "غير مستقر بعد، يُعرض بعد %d ساعة"
                             % (age, int(MIN_RATE_AGE_HOURS))}
    return {"views_per_day": video.get("views_per_day"),
            "fresh": False, "age_hours": round(age, 1),
            "rate_note": ""}


def rate_label(entry):
    """نص معدل فيديو للعرض: «N/يوم» أو تعليم الحديث/المجهول."""
    if entry.get("views_per_day") is not None:
        return "%s/يوم" % entry["views_per_day"]
    if entry.get("fresh"):
        return "حديث — المعدل/يوم غير مستقر بعد"
    return entry.get("rate_note") or "المعدل/يوم غير متاح"


def summarize_channel(channel, now=None):
    """ملخص قناة من نتيجة yt_official.channel: أحدث فيديو
    ومعدله، وسيط المشاهدات، والشواذ (≥2× الوسيط).

    معدل الفيديو الحديث (<24 ساعة) محجوب ومعلَّم «حديث»
    (انظر MIN_RATE_AGE_HOURS) — في الأحدث والشواذ معًا.
    """
    videos = channel.get("latest_videos") or []
    views = [v.get("views") or 0 for v in videos]
    median = statistics.median(views) if views else None
    outliers = []
    if median:
        for v in videos:
            mult = (v.get("views") or 0) / median
            if mult >= 2:
                entry = {
                    "title": v.get("title") or "",
                    "views": v.get("views") or 0,
                    "multiplier": round(mult, 2),
                    "url": v.get("url") or ""}
                entry.update(_rate_fields(v, now))
                outliers.append(entry)
        outliers.sort(key=lambda o: -o["multiplier"])
    latest = videos[0] if videos else None
    latest_entry = None
    if latest:
        latest_entry = {
            "title": latest.get("title") or "",
            "views": latest.get("views") or 0,
            "published_at": latest.get("published_at") or "",
            "url": latest.get("url") or ""}
        latest_entry.update(_rate_fields(latest, now))
    return {
        "title": channel.get("title") or "",
        "handle": channel.get("handle") or "",
        "subscribers": channel.get("subscribers"),
        "video_count": channel.get("video_count"),
        "total_views": channel.get("total_views"),
        "latest_video": latest_entry,
        "median_views_latest": median,
        "outliers": outliers[:3],
        "quota_units": channel.get("quota_units"),
    }


def pre_upload_summary(channel=None, client=None,
                       ledger_path=None,
                       cap=DEFAULT_DAILY_QUOTA_CAP, latest=10,
                       now=None):
    """تحليل قناة قبل الرفع — لا يرفع أبدًا.

    يفحص دفتر الحصة أولًا: إن كانت قراءة القناة (3 وحدات)
    ستتجاوز سقف الاستوديو اليومي تُتخطى وتُسجَّل. النجاح
    يسجّل المستهلك الفعلي من نتيجة العميل.
    """
    if channel is None:
        channel = resolve_settings()["youtube_channel"]
    if not channel:
        return {"available": False, "source": "youtube",
                "reason": ("غير مضبوط: ضع metrics.youtube_channel "
                           "في config.yaml (مثال: @yourchannel) "
                           "أو مرّر --channel"),
                "quota": quota_status(cap, ledger_path, now)}
    status = quota_status(cap, ledger_path, now)
    if status["used_today"] + CHANNEL_COST > int(cap):
        ledger_record(0, "pre-upload-skip", ledger_path, now,
                      note="سقف الاستوديو اليومي %d" % int(cap))
        return {"available": False, "source": "youtube",
                "reason": ("تخطّي قراءة يوتيوب: مستهلك اليوم %d "
                           "+ %d يتجاوز سقف الاستوديو %d وحدة"
                           % (status["used_today"], CHANNEL_COST,
                              int(cap))),
                "quota": status}
    try:
        if client is None:
            from lib import yt_official
            client = yt_official.YtOfficial()
        result = client.channel(channel, latest=latest)
    except Exception as e:  # لا يوقف النشر أبدًا
        ledger_record(0, "pre-upload-failed", ledger_path, now,
                      note=type(e).__name__)
        return {"available": False, "source": "youtube",
                "reason": "غير متاح: %s" % e, "quota": status}
    _raw_units = result.get("quota_units")
    units = _raw_units if isinstance(_raw_units, int) \
        and not isinstance(_raw_units, bool) and _raw_units >= 0 \
        else CHANNEL_COST
    ledger_record(units, "pre-upload-channel", ledger_path, now)
    summary = summarize_channel(result, now=now)
    summary.update({"available": True, "source": "youtube",
                    "quota": quota_status(cap, ledger_path, now)})
    return summary


def format_pre_upload(summary):
    if not summary.get("available"):
        return "يوتيوب قبل الرفع: %s" % summary.get("reason", "غير متاح")
    lines = ["يوتيوب قبل الرفع: قناة %s — %s مشترك، %s فيديو"
             % (summary.get("title") or summary.get("handle"),
                summary.get("subscribers"), summary.get("video_count"))]
    latest = summary.get("latest_video")
    if latest:
        # الحديث يُعلَّم ولا يُعرض له معدل مستقرأ مضلل.
        lines.append("- أحدث فيديو: %s | %s مشاهدة | %s"
                     % (latest["title"], latest["views"],
                        rate_label(latest)))
    if summary.get("median_views_latest") is not None:
        lines.append("- وسيط مشاهدات الأحدث: %s"
                     % summary["median_views_latest"])
    for o in summary.get("outliers") or []:
        lines.append("- فيديو طفرة (أعلى بكثير من المعتاد) ×%s: "
                         "%s (%s مشاهدة، %s)"
                     % (o["multiplier"], o["title"], o["views"],
                        rate_label(o)))
    q = summary.get("quota") or {}
    lines.append("- حصة اليوم: %s/%s وحدة (سقف الاستوديو)"
                 % (q.get("used_today"), q.get("studio_cap")))
    return "\n".join(lines)


# --- فيسبوك (قراءة فقط عبر facebook-cli) -------------------------

def _default_fb_runner(argv):
    proc = subprocess.run(argv, capture_output=True, text=True, errors="replace",
                          timeout=60)
    return proc.returncode, proc.stdout, proc.stderr


def facebook_section(page_id=None, runner=None,
                     binary=None, time_range="LAST_7D"):
    """رؤى صفحة فيسبوك قراءة فقط — غير متاح بسببه عند أي فشل."""
    if page_id is None:
        page_id = resolve_settings()["facebook_page_id"]
    if not page_id:
        return {"available": False, "source": "facebook",
                "reason": ("غير مضبوط: ضع metrics.facebook_page_id "
                           "(أو publish.page_id) في config.yaml "
                           "أو مرّر --fb-page")}
    binary = binary or shutil.which("facebook-cli") \
        or "/opt/hatch/bin/facebook-cli"
    if runner is None and not os.path.exists(binary):
        return {"available": False, "source": "facebook",
                "reason": "غير متاح: أداة facebook-cli غير موجودة"}
    argv = [binary, "pages", "account-insights",
            "--page-id", str(page_id),
            "--metrics",
            "follower_count,views,unique_viewers,"
            "engagement_including_clicks,new_followers",
            "--time-range", time_range]
    try:
        code, stdout, stderr = (runner or _default_fb_runner)(argv)
    except Exception as e:
        return {"available": False, "source": "facebook",
                "reason": "غير متاح: تعذّر تشغيل facebook-cli (%s)"
                          % type(e).__name__}
    if code != 0:
        return {"available": False, "source": "facebook",
                "reason": "غير متاح: facebook-cli خرج بـ%d — %s"
                          % (code, (stderr or stdout or "").strip()[:200])}
    try:
        payload = json.loads(stdout)
    except ValueError:
        return {"available": False, "source": "facebook",
                "reason": "غير متاح: مخرجات facebook-cli ليست JSON"}
    return {"available": True, "source": "facebook",
            "page_id": str(page_id), "time_range": time_range,
            "insights": payload}


# أسماء حقول رؤى فيسبوك بالعربية (تحسينات UX 2026-12-14):
# الحقل الخام (follower_count…) لا يعني شيئًا للقارئ — يُعرض
# الاسم العربي، والحقل غير المعروف يبقى باسمه الخام صراحةً
# بدل ترجمة مخترعة.
FB_FIELD_LABELS_AR = {
    "follower_count": "عدد المتابعين",
    "followers": "المتابعون",
    "new_followers": "متابعون جدد",
    "views": "المشاهدات",
    "unique_viewers": "مشاهدون فريدون",
    "engagement_including_clicks": "التفاعل شامل النقرات",
    "engagement": "التفاعل",
    "reach": "الوصول",
    "impressions": "مرات الظهور",
    "page_views": "مشاهدات الصفحة",
    "reactions": "التفاعلات",
    "comments": "التعليقات",
    "shares": "المشاركات",
    "clicks": "النقرات",
    "watch_time": "وقت المشاهدة",
    "minutes_viewed": "دقائق المشاهدة",
    "earnings": "الأرباح",
}


def fb_field_label(field):
    """الاسم العربي لحقل رؤى فيسبوك — أو الخام إن لم يُعرف."""
    return FB_FIELD_LABELS_AR.get(str(field or ""), str(field or "?"))


def _fb_lines(section):
    if not section.get("available"):
        return ["فيسبوك: %s" % section.get("reason", "غير متاح")]
    lines = ["فيسبوك (صفحة %s، %s):"
             % (section.get("page_id", "?"),
                section.get("time_range"))]
    insights = section.get("insights") or {}
    shown = 0
    # الشكل الحي: results[].metrics[] بـfield وrendered_text
    # (القيمة الرقمية قد تكون None والنص المعروض هو الرقم).
    for result in insights.get("results") or []:
        for metric in (result or {}).get("metrics") or []:
            if not isinstance(metric, dict) or shown >= 12:
                continue
            value = metric.get("rendered_text")
            if value is None:
                value = metric.get("value")
            if value is None:
                value = "غير متاح (%s)" % metric.get("availability", "?")
            lines.append("- %s: %s"
                         % (fb_field_label(metric.get("field")), value))
            shown += 1
    if not shown:  # شكل آخر: أرقام مباشرة في القاموس
        for key, value in insights.items():
            if type(value) in (int, float) and shown < 12:
                lines.append("- %s: %s" % (fb_field_label(key), value))
                shown += 1
    if not shown:
        lines.append("- غير متاح: لا مقاييس في مخرجات facebook-cli")
    return lines


# --- تيك توك (من سجلات التحليل اليومية) ---------------------------

# العريض اختياري: سجلات حتى 2026-12-23 كتبت «**24**» ومن
# 2026-12-24 «24» بلا عريض فكان الرقم يُقرأ «غير متاح» رغم
# وجوده في السجل (عيب 2026-12-26). النقطتان والرقم مباشرة
# بعدهما شرط، فلا يُلتقط رقم لاحق في سطر «غير متاح اليوم».
_FOLLOWERS = re.compile(r"المتابعون:\s*(?:\*\*)?([\d,]+)(?:\*\*)?")
_LIKES = re.compile(r"تسجيلات الإعجاب:\s*(?:\*\*)?([\d,]+)(?:\*\*)?")


def tiktok_section(directory=None, username=None):
    """أحدث سجل تحليل تيك توك اليومي — أرقام موثقة بتاريخها."""
    if directory is None:
        settings = resolve_settings()
        directory = settings["tiktok_daily_dir"]
        if username is None:
            username = settings["tiktok_username"]
    directory = os.path.expanduser(directory) if directory else ""
    if not directory:
        return {"available": False, "source": "tiktok",
                "reason": ("غير مضبوط: ضع metrics.tiktok_daily_dir "
                           "في config.yaml أو مرّر --tiktok-dir")}
    try:
        names = sorted(n for n in os.listdir(directory)
                       if re.match(r"\d{4}-\d{2}-\d{2}\.md$", n))
    except OSError:
        names = []
    if not names:
        return {"available": False, "source": "tiktok",
                "reason": "غير متاح: لا سجل تحليل يومي في %s" % directory}
    name = names[-1]
    try:
        with open(os.path.join(directory, name),
                  encoding="utf-8") as fh:
            text = fh.read()
    except OSError as e:
        return {"available": False, "source": "tiktok",
                "reason": "غير متاح: تعذّرت قراءة %s (%s)"
                          % (name, type(e).__name__)}
    followers = _FOLLOWERS.search(text)
    likes = _LIKES.search(text)
    section = {"available": True, "source": "tiktok",
               "username": username or "",
               "record_date": name[:-3],
               "followers": (int(followers.group(1).replace(",", ""))
                             if followers else None),
               "likes": (int(likes.group(1).replace(",", ""))
                         if likes else None),
               "note": "من سجل التحليل اليومي، لا قراءة حية"}
    if followers is None or likes is None:
        # سجل موجود بلا رقم قابل للقراءة (كابتشا/صيغة أخرى):
        # السبب يُقال صراحة بدل «غير متاح» المجردة.
        section["reason"] = (
            "الأرقام غير مذكورة بصيغة قابلة للقراءة في سجل %s "
            "(لا «المتابعون: N» ولا «تسجيلات الإعجاب: N»)"
            % name[:-3])
    return section


def _tiktok_lines(section):
    if not section.get("available"):
        return ["تيك توك: %s" % section.get("reason", "غير متاح")]
    who = ("@%s " % section["username"]
           if section.get("username") else "")
    if section.get("followers") is None \
            and section.get("likes") is None:
        return ["تيك توك %s(سجل %s): غير متاح — %s"
                % (who, section.get("record_date"),
                   section.get("reason")
                   or "لا أرقام في السجل")]
    return ["تيك توك %s(سجل %s): %s متابع، %s إعجاب"
            % (who, section.get("record_date"),
               section.get("followers")
               if section.get("followers") is not None
               else "غير متاح (غير مذكور في السجل)",
               section.get("likes")
               if section.get("likes") is not None
               else "غير متاح (غير مذكور في السجل)")]


# --- اللوحة الموحدة ------------------------------------------------

def build_board(channel=None, fb_page_id=None,
                yt_client=None, fb_runner=None, tiktok_dir=None,
                ledger_path=None, cap=DEFAULT_DAILY_QUOTA_CAP,
                now=None, history_path=None, record_history=False,
                decline_threshold=None):
    """لوحة الأرقام الثلاثة — كل قسم مستقل الفشل.

    مع record_history تُقارن اللوحة بلقطة ~7 أيام سابقة من
    السجل (تنبيه تراجع) ثم تُثبَّت لقطة اليوم إن لم تكن
    مثبّتة بعد — بهذا الترتيب حتى لا تقارن اللوحة بنفسها،
    ولقطة اليوم لا تُستبدل في اليوم نفسه (``board["snapshot"]``
    يبيّن هل ثُبّتت الآن أم كانت ثابتة من عرض أبكر اليوم).
    """
    board = {
        "generated_at": (now or datetime.now(timezone.utc)).isoformat(),
        "youtube": pre_upload_summary(
            channel, client=yt_client, ledger_path=ledger_path,
            cap=cap, now=now),
        "facebook": facebook_section(fb_page_id, runner=fb_runner),
        "tiktok": tiktok_section(tiktok_dir),
    }
    if record_history:
        board["decline"] = decline_report(
            board, history=load_history(history_path),
            threshold=decline_threshold, now=now)
        board["snapshot"] = record_snapshot(
            board, path=history_path, now=now)
    return board


def _count_label(n, one, two, few, many):
    """«N اسم» بصيغة عربية: 1/2/3–10/11+."""
    try:
        n = int(n)
    except (TypeError, ValueError):
        return "%s %s" % (n, many)
    if n == 1:
        return "%s واحد" % one
    if n == 2:
        return two
    if 3 <= n <= 10:
        return "%s %s" % (_fmt_num(n), few)
    return "%s %s" % (_fmt_num(n), many)


def verdict_line(board):
    """سطر الحكم الأول للوحة (تحسينات UX 2026-12-14).

    حكم واحد قبل التفاصيل: تنبيه التراجع إن وُجد، وإلا كم
    منصة متاحة وأهم أرقامها (مشاهدات فيسبوك 7 أيام، مشتركو
    يوتيوب، متابعو تيك توك) — من اللوحة نفسها فقط، بلا رقم
    مخترع: الغائب لا يُذكر.
    """
    decline = board.get("decline") or {}
    alerts = decline.get("alerts") or []
    if alerts:
        # الحكم يشير فقط؛ نص التنبيه الكامل مرة واحدة في قسم
        # «تنبيه التراجع الأسبوعي» أسفل اللوحة (لا تكرار).
        return ("الحكم: ⚠ تنبيه تراجع أسبوعي (%d) — التفاصيل "
                "الكاملة في قسم «تنبيه التراجع الأسبوعي» أسفل."
                % len(alerts))
    sections = [board.get(k) or {}
                for k in ("youtube", "facebook", "tiktok")]
    available = sum(1 for s in sections if s.get("available"))
    if not available:
        return ("الحكم: لا أرقام اليوم — المنصات الثلاث بلا "
                "بيانات، والأسباب أسفل.")
    bits = []
    fb_views = extract_views(board).get("facebook_views_7d")
    if fb_views is not None:
        bits.append("مشاهدات فيسبوك (7 أيام) %s" % _fmt_num(fb_views))
    yt = board.get("youtube") or {}
    if yt.get("available") and yt.get("subscribers") is not None:
        bits.append("يوتيوب %s" % _count_label(
            yt["subscribers"], "مشترك", "مشتركان", "مشتركين",
            "مشتركًا"))
    tt = board.get("tiktok") or {}
    if tt.get("available") and tt.get("followers") is not None:
        bits.append("تيك توك %s" % _count_label(
            tt["followers"], "متابع", "متابعان", "متابعين",
            "متابعًا"))
    head = "الحكم: %d من 3 منصات متاحة" % available
    if bits:
        head += " — " + "، ".join(bits)
    if decline.get("has_basis"):
        head += "؛ لا تراجع أسبوعي فوق الحد."
    return head + "."


def format_board(board):
    # سطر الحكم أولًا (UX): القارئ يعرف الخلاصة قبل التفاصيل.
    # تاريخ العنوان يوم قاهرة لا شريحة تمثيل generated_at.
    try:
        board_day = (cairo_day(board["generated_at"])
                     if board.get("generated_at") else "")
    except ValueError:
        board_day = str(board.get("generated_at", ""))[:10]
    lines = [verdict_line(board),
             "لوحة الأرقام الموحدة — %s" % board_day, ""]
    lines.append(format_pre_upload(board.get("youtube") or {}))
    lines.append("")
    lines.extend(_fb_lines(board.get("facebook") or {}))
    lines.append("")
    lines.extend(_tiktok_lines(board.get("tiktok") or {}))
    snap = board.get("snapshot")
    if snap is not None:
        lines.append("")
        if snap.get("recorded"):
            lines.append("لقطة اليوم (%s) ثُبّتت في سجل الأرقام "
                         "— لا تُستبدل اليوم." % snap.get("date"))
        elif str(snap.get("reason") or "").startswith("غير متاح"):
            # فشل كتابة اللقطة: سببه وحده سطرًا واحدًا.
            lines.append("لقطة اليوم (%s): %s"
                         % (snap.get("date"), snap["reason"]))
        else:
            # سطر واحد موحّد (كان المعنى مكررًا: جملة اللوحة +
            # سبب record_snapshot بالمعنى نفسه).
            lines.append("لقطة اليوم (%s) ثابتة من أول عرض "
                         "اليوم (%s) — لم تُستبدل ولا تُستبدل "
                         "في اليوم نفسه."
                         % (snap.get("date"),
                            str(snap.get("ts") or "")[:16]
                            or "؟"))
    if board.get("decline") is not None:
        lines.append("")
        lines.append(format_decline(board["decline"]))
    return "\n".join(lines)


# --- لقطة يومية ثابتة + تنبيه تراجع أسبوعي ---------------------
# (تحسينات 2026-12-13 «كلها» جولة 2، وتثبيت 2026-12-16)
# أول عرض للوحة في اليوم (show/alert — مسار الموجز/اللوحة
# اليومي القائم، بلا كرون جديد) يثبّت لقطة أرقام المنصات
# الثلاث بتاريخها في سجل JSONL خارج المستودع، ولا تُستبدل
# في اليوم نفسه مهما تكرر العرض — فلا يمحو عرض مسائي أرقام
# الصباح ولا يتزحزح أساس المقارنة. وتُقارن أرقام اليوم
# الحية بأقرب لقطة قبل ~7 أيام: مشاهدات فيسبوك (نافذة
# LAST_7D أصلًا) ووسيط مشاهدات أحدث فيديوهات يوتيوب
# (المجموع التراكمي لا يتراجع فلا يصلح مؤشرًا) ومتابعو
# تيك توك. نزول عند الحد أو أعمق (الافتراضي -30%) = تنبيه
# عربي في الموجز. غياب لقطة أساس = «لا أساس للمقارنة» —
# لا أرقام مخترعة أبدًا، وغياب رقم منصة يُسجَّل في اللقطة
# «غير متاح» بسببه (حقل unavailable).

HISTORY_FILE = os.path.join(os.path.expanduser("~"), ".config",
                            "qisas-studio", "metrics-history.jsonl")
DEFAULT_DECLINE_THRESHOLD = -30.0  # بالمئة
# مسار يوتيوب الأساسي مؤقتًا (2026-12-16): رصيد vidIQ صفر
# حتى 2026-12-28، فأرقام يوتيوب من مفتاح YouTube Data API
# الرسمي المحفوظ مقفولًا خارج المستودع (لا سر في المستودع
# أبدًا) عبر lib.yt_official ودفتر الحصة أعلاه. غياب رقم
# يوتيوب يُذكر «غير متاح» بسببه — لا يُستعاض عنه بتقدير
# vidIQ ولا برقم مخترع. التفاصيل: docs/metrics-snapshot-ar.md
YOUTUBE_PRIMARY_NOTE = (
    "يوتيوب: المسار الأساسي المؤقت هو مفتاح YouTube Data "
    "API الرسمي حتى عودة رصيد vidIQ في 2026-12-28؛ غياب "
    "رقم يُذكر «غير متاح» بسببه.")


def _first_number(value):
    if type(value) in (int, float):
        return float(value)
    match = re.search(r"[\d][\d,]*\.?\d*", str(value or ""))
    if not match:
        return None
    try:
        return float(match.group(0).replace(",", ""))
    except ValueError:
        return None


def _fb_metric(board, field):
    """رقم حقل رؤى فيسبوك من لوحة مبنية — أو None إن غاب."""
    fb = board.get("facebook") or {}
    if not fb.get("available"):
        return None
    insights = fb.get("insights") or {}
    for result in insights.get("results") or []:
        for metric in (result or {}).get("metrics") or []:
            if isinstance(metric, dict) \
                    and metric.get("field") == field:
                return _first_number(
                    metric.get("rendered_text")
                    if metric.get("rendered_text") is not None
                    else metric.get("value"))
    direct = insights.get(field)
    return float(direct) if type(direct) in (int, float) else None


def extract_views(board):
    """أرقام اللقطة/المقارنة من لوحة مبنية (None = غير متاح).

    المنصات الثلاث من مصادرها الحالية في اللوحة: فيسبوك
    (مشاهدات 7 أيام + متابعون) ويوتيوب الرسمي (وسيط أحدث
    الفيديوهات + مشتركون + عدد فيديوهات) وتيك توك من سجل
    التحليل اليومي (متابعون + إعجاب + تاريخ السجل).
    """
    yt = board.get("youtube") or {}
    tt = board.get("tiktok") or {}
    yt_median = yt.get("median_views_latest") \
        if yt.get("available") else None
    return {
        "facebook_views_7d": _fb_metric(board, "views"),
        "facebook_followers": _fb_metric(board, "follower_count"),
        "youtube_median_views": (float(yt_median)
                                 if yt_median is not None
                                 else None),
        "youtube_subscribers": (yt.get("subscribers")
                                if yt.get("available") else None),
        "youtube_video_count": (yt.get("video_count")
                                if yt.get("available") else None),
        "tiktok_followers": (tt.get("followers")
                             if tt.get("available") else None),
        "tiktok_likes": (tt.get("likes")
                         if tt.get("available") else None),
        "tiktok_record_date": (tt.get("record_date")
                               if tt.get("available") else None),
    }


# مصدر كل منصة في اللقطة — توثيق من أين جاء الرقم.
SNAPSHOT_SOURCES = {
    "facebook": "facebook-cli account-insights (قراءة فقط)",
    "youtube": "YouTube Data API الرسمي (مفتاح خارج المستودع)",
    "tiktok": "سجل التحليل اليومي المحلي",
}


def snapshot_from_board(board, now=None):
    """لقطة يوم من لوحة مبنية: أرقام + مصادر + «غير متاح» بسببه."""
    snap = {"date": cairo_day(now),
            "ts": (now or datetime.now(timezone.utc)).isoformat()}
    snap.update(extract_views(board))
    snap["sources"] = dict(SNAPSHOT_SOURCES)
    unavailable = {}
    for key in ("facebook", "youtube", "tiktok"):
        section = board.get(key) or {}
        if not section.get("available"):
            unavailable[key] = ("غير متاح: %s"
                                % (section.get("reason")
                                   or "لا بيانات"))
    tt = board.get("tiktok") or {}
    if tt.get("available") and tt.get("followers") is None \
            and tt.get("reason"):
        unavailable["tiktok"] = "غير متاح: %s" % tt["reason"]
    if unavailable:
        snap["unavailable"] = unavailable
    return snap


def load_history(path=None):
    """لقطات السجل مرتبة بالتاريخ (أول لقطة لكل يوم تفوز).

    اللقطة اليومية ثابتة: إن وُجدت لقطات مكررة لليوم نفسه
    (سجل قديم قبل التثبيت) فالأولى هي لقطة اليوم ولا
    تستبدلها اللاحقة.
    """
    path = path or HISTORY_FILE
    by_date = {}
    try:
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    row = json.loads(line)
                except ValueError:
                    continue
                if row.get("date") and row["date"] not in by_date:
                    by_date[row["date"]] = row
    except OSError:
        return []
    return [by_date[d] for d in sorted(by_date)]


def record_snapshot(board, path=None, now=None):
    """ثبّت لقطة اليوم إن لم تكن مثبّتة — ولا تُستبدل اليوم.

    أول عرض في اليوم يكتب اللقطة بتاريخها؛ أي عرض لاحق في
    اليوم نفسه يرجع اللقطة الثابتة كما هي مع
    ``recorded: False`` وسبب عربي، بلا كتابة. فشل الكتابة
    لا يحجب الموجز ويرجع ``recorded: False`` بسببه.
    """
    path = path or HISTORY_FILE
    snap = snapshot_from_board(board, now)
    for row in load_history(path):
        if row.get("date") == snap["date"]:
            existing = dict(row)
            existing["recorded"] = False
            existing["reason"] = ("لقطة %s مثبّتة من أول عرض "
                                  "اليوم (%s) ولا تُستبدل في "
                                  "اليوم نفسه"
                                  % (snap["date"],
                                     str(row.get("ts") or "")[:16]))
            return existing
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(snap, ensure_ascii=False, allow_nan=False) + "\n")
    except OSError as e:
        snap["recorded"] = False
        snap["reason"] = ("غير متاح: تعذّرت كتابة لقطة اليوم "
                          "في السجل (%s)" % type(e).__name__)
        return snap
    snap["recorded"] = True
    return snap


def decline_report(board, history=None, threshold=None, now=None):
    """قارن لوحة اليوم بأقرب لقطة قبل 5–10 أيام (هدفها 7).

    يرجع {threshold, baseline_date, platforms:{...}, alerts:[...],
    has_basis}. بلا أساس: has_basis=False وتنبيهات فارغة.
    """
    threshold = (DEFAULT_DECLINE_THRESHOLD if threshold is None
                 else float(threshold))
    today = _cairo_date(now)
    current = extract_views(board)
    baseline, best_gap = None, None
    for row in history or []:
        try:
            day = datetime.strptime(row["date"], "%Y-%m-%d").date()
        except (KeyError, ValueError):
            continue
        age = (today - day).days
        if 5 <= age <= 10 and (best_gap is None
                               or abs(age - 7) < best_gap):
            baseline, best_gap = row, abs(age - 7)
    labels = {"facebook_views_7d": "مشاهدات فيسبوك (7 أيام)",
              "youtube_median_views": "وسيط مشاهدات أحدث فيديوهات يوتيوب",
              "tiktok_followers": "متابعو تيك توك"}
    platforms, alerts = {}, []
    for key, label in labels.items():
        cur = current.get(key)
        base = baseline.get(key) if baseline else None
        pct = None
        if cur is not None and base:
            pct = round((cur - base) / base * 100.0, 1)
        entry = {"label": label, "current": cur, "baseline": base,
                 "change_pct": pct,
                 "alert": pct is not None and pct <= threshold}
        platforms[key] = entry
        if entry["alert"]:
            alerts.append(
                "تنبيه تراجع: %s نزلت %.1f%% أسبوعيًا "
                "(%s ← %s، أساس %s، الحد %.0f%%)"
                % (label, pct, _fmt_num(base), _fmt_num(cur),
                   baseline["date"], threshold))
    return {"threshold_pct": threshold,
            "baseline_date": baseline["date"] if baseline else None,
            "has_basis": baseline is not None,
            "platforms": platforms, "alerts": alerts}


def _fmt_num(value):
    if value is None:
        return "غير متاح"
    return format(int(value), ",") if float(value).is_integer() \
        else "%.1f" % value


def format_decline(report):
    if not report.get("has_basis"):
        return ("تنبيه التراجع الأسبوعي: لا أساس للمقارنة بعد "
                "(لا لقطة قبل ~7 أيام في السجل) — تُثبَّت لقطة "
                "كل يوم من أول عرض للوحة ولا تُستبدل في اليوم "
                "نفسه، فيعمل التنبيه فور اكتمال أسبوع لقطات.")
    lines = ["تنبيه التراجع الأسبوعي (أساس %s، حد %.0f%%):"
             % (report["baseline_date"], report["threshold_pct"])]
    for entry in report["platforms"].values():
        if entry["change_pct"] is None:
            lines.append("- %s: لا مقارنة (رقم اليوم أو الأساس "
                         "غير متاح)" % entry["label"])
        else:
            lines.append("- %s: %s ← %s (%+.1f%%)"
                         % (entry["label"],
                            _fmt_num(entry["baseline"]),
                            _fmt_num(entry["current"]),
                            entry["change_pct"]))
    lines.extend("⚠ " + a for a in report["alerts"])
    if not report["alerts"]:
        lines.append("- لا تراجع فوق الحد هذا الأسبوع.")
    return "\n".join(lines)
