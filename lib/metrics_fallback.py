#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""بدائل قياس مشروعة عند نقص المصادر — بحدود كل بديل صراحة.

السياق (26 ديسمبر 2026): رصيد vidIQ صفر حتى 28 ديسمبر
09:04، وكابتشا تيك توك تمنع قراءة الفيديوهات أحيانًا،
فالقياس اليومي لا يتوقف ولا يُخترع: ثلاثة بدائل مشروعة
بلا أي تجاوز، وكل ناقص «غير متاح» بسببه — لا صفر ولا
رقم مخترع ولا تقدير متنكر في صورة قياس:

1. يوتيوب — YouTube Data API v3 الرسمي بالمفتاح المحفوظ
   (``lib.yt_official``: بيئة أو ملف مقفول 600 خارج
   المستودع، لا يُطبع أبدًا) ضمن سقف حصة صريح: قراءة
   قناة بأحدث فيديوهاتها 3 وحدات (channels+playlistItems+
   videos، كلٌّ بوحدة؛ البحث 100 وحدة ولا يُستخدم هنا).
   حدوده: عدّادات عامة فقط (مشتركون/مشاهدات/إعجاب/
   تعليقات)؛ الاحتفاظ ومصادر الزيارات وVPH الحقيقي
   بيانات Analytics تحتاج OAuth مالك القناة وتتأخر
   ~3 أيام — بالمفتاح وحده «غير متاح» صراحة، ولا VPH
   مستنتج من قسمة مشاهدات على عمر.
2. تيك توك — قراءة الملف العام بلا دخول حيث تسمح
   المنصة: طلب واحد لصفحة ``tiktok.com/@handle``
   العامة وتحليل إحصاءاتها المضمّنة (متابعون/إعجاب/
   فيديوهات). نجحت صباح 26 ديسمبر 2026 (24 متابعًا/
   116 إعجابًا/حفظ واحد). **الحفظ مصدره الوحيد**
   ``lib.tiktok_saves_source.read_tiktok_saves``
   (موصول هنا 26 ديسمبر 2026، جولة «كلها» بند 1):
   أرقام حساب صاحب القناة المحقونة أولًا حيث تسمح
   المنصة، وإلا ``collectCount`` من الطلب العام نفسه
   (طلب واحد مشترك، لا طلب ثانٍ ولا مصدران متنافسان
   للرقم نفسه — لا يُقرأ الحفظ من إحصاءات هذا الملف
   مباشرة بعد الآن). حدودها: كابتشا أو حظر أو غياب
   الإحصاءات/حقل الحفظ = «غير متاح» بالسبب فورًا —
   لا تجاوز كابتشا، لا كوكيز/جلسة، لا إعادة طرق، لا
   صفر مخترع، لا أرقام فيديو منفرد تُستنتج من الملف.
   إن أعطى قارئ الحساب الحفظ وحجبت الكابتشا الملف
   العام: قسم جزئي متاح بالحفظ وحده وباقي الحقول
   «غير متاح» بأسبابها، لا إخفاء للرقم المقاس.
3. فيسبوك — ``facebook-cli pages account-insights``
   قراءة فقط للصفحة (متابعون/مشاهدات/مشاهدون فريدون/
   تفاعل/متابعون جدد). حدوده: ما يرجعه facebook-cli
   فقط؛ قيمة مختصرة (1.2K) أو غائبة = «غير متاح» لا
   تحويل تخميني، وفشل الأداة/التوكن يُسمّى بسببه.

لا أمر CLI جديد (تجميد الأوامر): المستهلك
``analyze.fallback_metrics``، ومدمجة في لوحة الأرقام
(``lib/metrics_board.py`` fallback) ومستهلكاها
(``studio.py`` metrics-board و``lib/weekly_report.py``)
بـ``fallback=True`` منذ 26 ديسمبر 2026.
كل دالة تقبل منفذ حقن (client/fetcher/runner) فتعمل
الاختبارات بلا شبكة وبلا مفتاح حقيقي.
"""
import json
import os
import re
import shutil
import subprocess
import urllib.error
import urllib.request

from lib import tiktok_saves_source as saves_source_lib
from lib import yt_official as yt_official_lib

UNAVAILABLE = "غير متاح"

# تكلفة قراءة قناة يوتيوب بأحدث فيديوهاتها بوحدات الحصة
# الرسمية: channels=1 + playlistItems=1 + videos=1.
YOUTUBE_CHANNEL_QUOTA = 3
# سقف افتراضي متحفظ لنداء واحد — دفتر الحصة اليومي
# مسؤولية المستدعي؛ هنا يُرفض النداء إن لم يكفِ السقف.
DEFAULT_QUOTA_BUDGET = 100

_HANDLE_RE = re.compile(r"^[A-Za-z0-9._]{2,24}$")
_INT_RE = re.compile(r"^\d+$")
_CAPTCHA_MARKERS = ("captcha", "verify to continue",
                    "unusual traffic", "are you a robot")


class MetricsFallbackError(Exception):
    """خطأ بديل قياس (رسالته عربية)."""


def _unavailable(source, reason, **extra):
    result = {"available": False, "source": source,
              "reason": "%s: %s" % (UNAVAILABLE, reason)}
    result.update(extra)
    return result


def youtube_metrics(handle_or_id, client=None,
                    quota_budget=DEFAULT_QUOTA_BUDGET,
                    latest=10):
    """قياس يوتيوب رسمي ضمن سقف حصة — أو غير متاح بسببه.

    client محقون (واجهة YtOfficial.channel) للاختبار؛
    بلا حقن يُبنى من المفتاح المحفوظ. إن لم يكفِ
    quota_budget لتكلفة النداء (3 وحدات) لا يُنادى أصلًا.
    الاحتفاظ/VPH/مصادر الزيارات «غير متاح» دائمًا هنا
    (Analytics بـOAuth مالك، تأخر ~3 أيام) — لا استنتاج.
    """
    ref = str(handle_or_id or "").strip()
    if not ref:
        return _unavailable(
            "youtube", "لا معرّف قناة مُدخل",
            quota_units=0)
    try:
        budget = int(quota_budget)
    except (TypeError, ValueError):
        budget = 0
    if budget < YOUTUBE_CHANNEL_QUOTA:
        return _unavailable(
            "youtube",
            "سقف الحصة المسموح (%d) أقل من تكلفة قراءة "
            "القناة (%d وحدات) — لا نداء"
            % (budget, YOUTUBE_CHANNEL_QUOTA),
            quota_units=0)
    try:
        api = client or yt_official_lib.YtOfficial()
        data = api.channel(ref, latest=latest)
    except Exception as exc:
        return _unavailable(
            "youtube",
            "تعذرت القراءة الرسمية: %s" % exc,
            quota_units=getattr(client, "quota_units", 0)
            if client is not None else 0)
    videos = []
    for video in data.get("latest_videos") or []:
        videos.append({
            "video_id": video.get("video_id"),
            "title": video.get("title"),
            "views": video.get("views"),
            "likes": video.get("likes"),
            "comments": video.get("comments"),
            "published_at": video.get("published_at"),
            "url": video.get("url"),
            # لا VPH بلا مصدر: قسمة المشاهدات على العمر
            # متوسط حسابي لا سرعة مشاهدة مقاسة.
            "vph": None,
            "vph_reason": (
                "%s: VPH يحتاج مصدر Analytics/VPH فعليًا "
                "لا قسمة على العمر" % UNAVAILABLE),
        })
    return {
        "available": True,
        "source": "youtube_data_api",
        "channel_id": data.get("channel_id"),
        "title": data.get("title"),
        "handle": data.get("handle"),
        "subscribers": data.get("subscribers"),
        "total_views": data.get("total_views"),
        "video_count": data.get("video_count"),
        "latest_videos": videos,
        "quota_units": data.get(
            "quota_units", YOUTUBE_CHANNEL_QUOTA),
        "unavailable": {
            "retention": (
                "%s: الاحتفاظ بيانات Analytics تحتاج OAuth "
                "مالك القناة وتتأخر ~3 أيام؛ مفتاح Data "
                "API وحده لا يصلها" % UNAVAILABLE),
            "traffic_sources": (
                "%s: مصادر الزيارات Analytics فقط "
                "(تأخر ~3 أيام)" % UNAVAILABLE),
            "vph": (
                "%s: لا مصدر VPH متاحًا (vidIQ صفر حتى "
                "28 ديسمبر 09:04)" % UNAVAILABLE),
        },
        "limits_ar": (
            "عدّادات عامة رسمية فقط ضمن الحصة؛ بيانات "
            "Analytics (احتفاظ/مصادر) تتأخر ~3 أيام وغير "
            "متاحة بالمفتاح وحده"),
    }


def _default_tiktok_fetcher(url):
    """طلب عام واحد بلا دخول/كوكيز — (حالة، نص)."""
    request = urllib.request.Request(
        url, headers={"User-Agent": "Mozilla/5.0",
                      "Accept-Language": "ar,en"})
    try:
        with urllib.request.urlopen(request, timeout=20) as resp:
            return resp.status, resp.read().decode(
                "utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        return exc.code, ""
    except (urllib.error.URLError, OSError) as exc:
        raise MetricsFallbackError(
            "تعذر طلب صفحة تيك توك العامة: %s"
            % type(exc).__name__)


def _tiktok_stats(html):
    """إحصاءات الملف من JSON المضمّن، أو {} إن غابت.

    تُقرأ من كتلة "stats" الأولى وحدها حتى لا تُلتقط
    أرقام فيديو منفرد (حفظ/إعجاب فيديو) وتُنسب للملف.
    """
    match = re.search(r'"stats"\s*:\s*\{([^{}]*)\}', html or "")
    if not match:
        return {}
    stats = {}
    for field in ("followerCount", "followingCount",
                  "heartCount", "heart", "videoCount",
                  "diggCount"):  # الحفظ لا يُقرأ هنا: مصدره
                  # الوحيد read_tiktok_saves (لا منافس).
        found = re.search(r'"%s"\s*:\s*(\d+)' % field,
                          match.group(1))
        if found:
            stats[field] = int(found.group(1))
    return stats


def tiktok_public_metrics(handle, fetcher=None,
                          account_reader=None):
    """قياس تيك توك من الملف العام بلا دخول — أو غير متاح.

    طلب عام واحد فقط مشترك بين إحصاءات الملف ومصدر
    الحفظ؛ كابتشا/حظر/غياب إحصاءات = «غير متاح» بالسبب
    بلا تجاوز ولا إعادة محاولة. الحفظ من
    ``read_tiktok_saves`` وحده (``account_reader`` محقون
    أولًا حيث تسمح المنصة، وإلا collectCount من الطلب
    نفسه) — كابتشا/غيابه «غير متاح» بلا صفر، وصفره
    المقاس قيمة حقيقية. fetcher محقون:
    fetcher(url) ← (حالة HTTP، نص HTML).
    """
    name = str(handle or "").strip().lstrip("@")
    if not _HANDLE_RE.match(name):
        return _unavailable(
            "tiktok", "اسم حساب غير صالح: %r" % handle)
    url = "https://www.tiktok.com/@%s" % name
    fetch = fetcher or _default_tiktok_fetcher
    cache = {}

    def cached_fetch(request_url):
        # طلب واحد فعلي مهما ناداه مصدر الحفظ وهذه الدالة؛
        # الاستثناء يُكاش أيضًا فلا إعادة طرق بعد فشل.
        if "error" in cache:
            raise cache["error"]
        if "result" not in cache:
            try:
                cache["result"] = fetch(request_url)
            except Exception as exc:
                cache["error"] = exc
                raise
        return cache["result"]

    saves_result = saves_source_lib.read_tiktok_saves(
        name, fetcher=cached_fetch,
        account_reader=account_reader)
    saves = (saves_result.get("saves")
             if saves_result.get("available") else None)
    saves_unavailable = {}
    if saves is None:
        saves_unavailable = {
            "saves": (saves_result.get("unavailable") or {}).get(
                "saves") or saves_result.get("reason")
            or ("%s: الحفظ غير متاح" % UNAVAILABLE)}

    def _partial_or_unavailable(reason):
        # حفظ مقاس من الحساب لا يُخفى لأن الملف العام
        # محجوب: قسم جزئي بالحفظ وحده والباقي غير متاح.
        if saves is None:
            return _unavailable(
                "tiktok", reason, saves=None,
                unavailable=dict(saves_unavailable))
        unavailable = {
            field: "%s: %s" % (UNAVAILABLE, reason)
            for field in ("followers", "likes", "video_count")}
        return {
            "available": True,
            "source": "tiktok_public_profile",
            "handle": "@" + name, "url": url,
            "followers": None, "following": None,
            "likes": None, "video_count": None,
            "saves": saves,
            "saves_source": saves_result.get("source"),
            "unavailable": unavailable,
            "limits_ar": (
                "الحفظ من %s؛ الملف العام غير متاح (%s) "
                "فباقي الحقول غير متاحة بلا صفر مخترع"
                % (saves_result.get("source"), reason)),
        }

    try:
        status, html = cached_fetch(url)
    except Exception as exc:
        return _partial_or_unavailable(str(exc))
    html = html or ""
    lowered = html.lower()
    if status in (401, 403, 429) or any(
            marker in lowered for marker in _CAPTCHA_MARKERS):
        return _partial_or_unavailable(
            "كابتشا/حظر من المنصة (حالة %s) — لا تجاوز "
            "ولا إعادة طرق؛ القياس غير متاح الآن" % status)
    if status != 200:
        return _partial_or_unavailable(
            "صفحة الملف العامة ردت بحالة %s" % status)
    stats = _tiktok_stats(html)
    if "followerCount" not in stats:
        return _partial_or_unavailable(
            "لا إحصاءات ملف مضمّنة في الصفحة العامة — "
            "لا رقم يُستنتج")
    return {
        "available": True,
        "source": "tiktok_public_profile",
        "handle": "@" + name,
        "url": url,
        "followers": stats.get("followerCount"),
        "following": stats.get("followingCount"),
        "likes": stats.get("heartCount", stats.get("heart")),
        "video_count": stats.get("videoCount"),
        "saves": saves,
        "saves_source": saves_result.get("source"),
        "unavailable": dict(saves_unavailable),
        "limits_ar": (
            "ملف عام بلا دخول حيث تسمح المنصة؛ الحفظ من "
            "مصدره الوحيد read_tiktok_saves (%s)؛ كابتشا "
            "= غير متاح بلا تجاوز ولا صفر، ولا أرقام "
            "فيديو منفرد من الملف"
            % saves_result.get("source")),
    }

_FB_METRICS = ("follower_count", "views", "unique_viewers",
               "engagement_including_clicks", "new_followers")


def _fb_int(value):
    """عدد صريح فقط — المختصر (1.2K) غير متاح لا تخمين."""
    if type(value) is int:
        return value
    text = str(value or "").strip().replace(",", "")
    return int(text) if _INT_RE.match(text) else None


def facebook_page_metrics(page_id, facebook_bin=None,
                          runner=None, time_range="LAST_7D"):
    """رؤى صفحة فيسبوك عبر facebook-cli قراءة فقط.

    runner محقون: runner(argv) ← (كود، stdout، stderr).
    كل حقل غائب/مختصر «غير متاح» بسببه في unavailable،
    وفشل الأداة كلها غير متاح بالسبب — لا صفر مخترع.
    """
    if not str(page_id or "").strip():
        return _unavailable("facebook", "لا معرّف صفحة مُدخل")
    binary = facebook_bin or shutil.which("facebook-cli") \
        or "/opt/hatch/bin/facebook-cli"
    if runner is None and not os.path.exists(binary):
        return _unavailable(
            "facebook", "أداة facebook-cli غير موجودة")
    argv = [binary, "pages", "account-insights",
            "--page-id", str(page_id),
            "--metrics", ",".join(_FB_METRICS),
            "--time-range", time_range]

    def _run(args):
        proc = subprocess.run(
            args, capture_output=True, text=True,
            errors="replace", timeout=60)
        return proc.returncode, proc.stdout, proc.stderr

    try:
        code, stdout, stderr = (runner or _run)(argv)
    except Exception as exc:
        return _unavailable(
            "facebook",
            "تعذر تشغيل facebook-cli (%s)" % type(exc).__name__)
    if code != 0:
        return _unavailable(
            "facebook",
            "facebook-cli خرج بـ%d — %s"
            % (code, (stderr or stdout or "").strip()[:200]))
    try:
        payload = json.loads(stdout or "")
    except ValueError:
        return _unavailable(
            "facebook", "مخرجات facebook-cli ليست JSON")
    values = {field: None for field in _FB_METRICS}
    for result in payload.get("results") or []:
        for metric in (result or {}).get("metrics") or []:
            if not isinstance(metric, dict):
                continue
            field = metric.get("field")
            if field in values and values[field] is None:
                values[field] = _fb_int(
                    metric.get("rendered_text")
                    if metric.get("rendered_text") is not None
                    else metric.get("value"))
    unavailable = {
        field: ("%s: لا قيمة صريحة في مخرجات facebook-cli"
                % UNAVAILABLE)
        for field, value in values.items() if value is None}
    if len(unavailable) == len(values):
        return _unavailable(
            "facebook",
            "لا مقاييس صريحة في مخرجات facebook-cli",
            page_id=str(page_id))
    return {
        "available": True,
        "source": "facebook_cli",
        "page_id": str(page_id),
        "time_range": time_range,
        "metrics": values,
        "unavailable": unavailable,
        "limits_ar": (
            "قراءة facebook-cli فقط؛ المختصر/الغائب غير "
            "متاح لا تحويل تخميني"),
    }


def fallback_report(youtube_ref=None, tiktok_handle=None,
                    facebook_page_id=None, **ports):
    """تقرير البدائل الثلاثة — كل قسم بحكمه وحدوده.

    ports منافذ حقن اختيارية: youtube_client,
    tiktok_fetcher, tiktok_account_reader (مصدر حفظ
    الحساب المحقون)، facebook_runner, quota_budget.
    قسم بلا مدخل «غير متاح: غير مضبوط» لا يُحذف صامتًا.
    """
    return {
        "youtube": (
            youtube_metrics(
                youtube_ref,
                client=ports.get("youtube_client"),
                quota_budget=ports.get(
                    "quota_budget", DEFAULT_QUOTA_BUDGET))
            if youtube_ref else _unavailable(
                "youtube", "غير مضبوط: لا معرّف قناة")),
        "tiktok": (
            tiktok_public_metrics(
                tiktok_handle,
                fetcher=ports.get("tiktok_fetcher"),
                account_reader=ports.get(
                    "tiktok_account_reader"))
            if tiktok_handle else _unavailable(
                "tiktok", "غير مضبوط: لا اسم حساب")),
        "facebook": (
            facebook_page_metrics(
                facebook_page_id,
                runner=ports.get("facebook_runner"))
            if facebook_page_id else _unavailable(
                "facebook", "غير مضبوط: لا معرّف صفحة")),
    }


def _fmt(value):
    return UNAVAILABLE if value is None else str(value)


def format_fallback_report(report):
    """أسطر عربية: الرقم أو «غير متاح» بسببه، بلا صفر كاذب."""
    report = report or {}
    lines = []
    yt = report.get("youtube") or {}
    if yt.get("available"):
        lines.append(
            "يوتيوب (Data API رسمي، حصة %s): مشتركون %s، "
            "مشاهدات كلية %s، فيديوهات %s"
            % (_fmt(yt.get("quota_units")),
               _fmt(yt.get("subscribers")),
               _fmt(yt.get("total_views")),
               _fmt(yt.get("video_count"))))
        for field, reason in sorted(
                (yt.get("unavailable") or {}).items()):
            lines.append("- %s: %s" % (field, reason))
    else:
        lines.append("يوتيوب: %s" % yt.get("reason", UNAVAILABLE))
    tt = report.get("tiktok") or {}
    if tt.get("available"):
        lines.append(
            "تيك توك (ملف عام بلا دخول): متابعون %s، "
            "إعجاب %s، حفظ %s، فيديوهات %s"
            % (_fmt(tt.get("followers")), _fmt(tt.get("likes")),
               _fmt(tt.get("saves")),
               _fmt(tt.get("video_count"))))
    else:
        lines.append("تيك توك: %s" % tt.get("reason", UNAVAILABLE))
    fb = report.get("facebook") or {}
    if fb.get("available"):
        metrics = fb.get("metrics") or {}
        lines.append(
            "فيسبوك (facebook-cli): " + "، ".join(
                "%s %s" % (field, _fmt(metrics.get(field)))
                for field in _FB_METRICS))
    else:
        lines.append("فيسبوك: %s" % fb.get("reason", UNAVAILABLE))
    return "\n".join(lines)
