#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""عميل YouTube Data API v3 الرسمي — جولة Monid الثانية.

المنشور عرض قدرات Monid (بحث ضاربة، بيانات قنوات وأحدث
فيديوهات، بيانات فيديو وأهم تعليقات، نصوص بالتوقيت) عبر
وسيط جمع يحتاج حسابًا ومفتاحًا عنده ويحتفظ بالطلبات.
التكييف النظيف: نفس القدرات العامة عبر واجهة يوتيوب
الرسمية بمفتاح المستخدم نفسه (`YOUTUBE_API_KEY`) — لا
وسيط، لا حساب عند طرف ثالث، لا كوكيز/جلسات، قراءة فقط
لبيانات عامة. النصوص بالتوقيت لفيديوهات الغير مستحيلة
رسميًا (captions.download لمالك الفيديو بـOAuth فقط) —
يبقى هضم النص المملوك في `yt_research`.

وحدات الحصة الرسمية: search=100، والباقي=1 لكل طلب؛
الحد الافتراضي 10,000 وحدة/يوم. كل نتيجة تحمل
`quota_units` المستهلكة فعلًا.
"""
import json
import math
import os
import re
import stat
import urllib.parse
import urllib.request
from datetime import datetime, timezone

API_BASE = "https://www.googleapis.com/youtube/v3"
QUOTA_COST = {"search": 100, "channels": 1, "videos": 1,
              "playlistItems": 1, "commentThreads": 1}
KEY_ENVS = ("YOUTUBE_API_KEY", "YT_API_KEY")
# ملف المفتاح المقفول خارج المستودع — يُقرأ عند غياب البيئة
# حتى تعمل الكرونات بلا حقن يدوي، ولا يُطبع أبدًا.
KEY_FILE = os.path.join(os.path.expanduser("~"), ".config",
                        "qisas-studio", "youtube-api-key")
_DURATION = re.compile(
    r"^P(?:(\d+)D)?T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?$")


class YtOfficialError(ValueError):
    """خطأ عربي واضح — بلا مفتاح ولا رابط طلب أبدًا."""


class UnidentifiedVideoError(YtOfficialError):
    """فيديو غير معرَّف رسميًا — يُرفض تحليله ولا يُستنتج منه.

    `reason` سبب مسمّى ثابت للبرمجة عليه، و`missing` أسماء
    الحقول الناقصة/المرفوضة كما هي، بلا تخمين أي محتوى.
    """

    def __init__(self, missing, reason="unidentified_video"):
        self.reason = reason
        self.missing = tuple(missing)
        super().__init__(
            "فيديو غير معرَّف رسميًا (%s): ينقص/يُرفض %s — "
            "يُرفض التحليل صراحةً ولا يُبنى عليه أي استنتاج "
            "حتى تتوفر بيانات رسمية (عنوان وقناة على الأقل)."
            % (reason, ", ".join(self.missing) or "metadata"))


# معاملات تتبع مشاركة معروفة في كود الاستوديو (نفس مجموعة
# lib.rustxng_patterns) + feature=share الخاصة بروابط يوتيوب.
# لا تُحذف معاملات المحتوى: v/list/t/index وغيرها تبقى.
TRACKING_QUERY_KEYS = frozenset({
    "si", "feature", "fbclid", "gclid", "mc_cid", "mc_eid", "ref",
})
OFFICIAL_SOURCE = "youtube_data_api"
_VIDEO_ID = re.compile(r"^[\w-]{6,}$")
_VIDEO_ID_IN_URL = re.compile(
    r"(?:[?&]v=|youtu\.be/|/shorts/|/live/|/embed/)([\w-]{6,})")


def clean_share_url(url):
    """رابط مشاركة نظيف: حذف معاملات التتبع فقط.

    المعرّف والمسار وباقي المعاملات (v/list/t/index) والجزء
    (#...) تبقى كما هي وبنفس الترتيب؛ رابط بلا تتبع يرجع
    حرفيًا كما هو. رابط غير http/https أو بلا مضيف يُرفض
    مغلقًا بدل مشاركة رابط مشوّه.
    """
    text = str(url or "").strip()
    parts = urllib.parse.urlsplit(text)
    if parts.scheme.lower() not in ("http", "https") \
            or not parts.hostname:
        raise YtOfficialError(
            "رابط مشاركة غير صالح (invalid_share_url): "
            "يلزم رابط http/https كامل.")
    kept, removed = [], False
    for key, value in urllib.parse.parse_qsl(
            parts.query, keep_blank_values=True):
        lowered = key.lower()
        if lowered in TRACKING_QUERY_KEYS \
                or lowered.startswith("utm_"):
            removed = True
            continue
        kept.append((key, value))
    if not removed:
        return text
    return urllib.parse.urlunsplit((
        parts.scheme, parts.netloc, parts.path,
        urllib.parse.urlencode(kept), parts.fragment))


def extract_video_id(ref):
    """معرّف فيديو من رابط/معرّف مجرد، أو None — بلا شبكة."""
    text = str(ref or "").strip()
    if _VIDEO_ID.match(text):
        return text
    match = _VIDEO_ID_IN_URL.search(text)
    return match.group(1) if match else None


def _clean_str(value):
    return value.strip() if isinstance(value, str) else ""


def require_identified_video(metadata, require_duration=False):
    """بوابة تعريف مغلقة عند الفشل — قبل أي تحليل أو استنتاج.

    يقبل فقط بيانات رسمية معرَّفة: `source` رسمي
    (youtube_data_api كما يختمها `_video`) و`video_id`
    و`title` و`channel` غير فارغة، و`duration` موجبة عند
    `require_duration`، و`views` إن حضرت عدد صحيح >= 0.
    رابط/معرّف مجرد أو أي نقص = UnidentifiedVideoError بسبب
    مسمّى وقائمة الناقص — لا عنوان ولا قناة ولا محتوى يُخمَّن.
    يرجع نسخة مطبّعة برابط مشاركة منظّف من التتبع.
    """
    if not isinstance(metadata, dict):
        # رابط أو معرّف وحده لا يعرّف شيئًا مهما بدا سليمًا.
        raise UnidentifiedVideoError(
            ("source", "title", "channel"))
    missing = []
    if metadata.get("source") != OFFICIAL_SOURCE:
        missing.append("source")
    video_id = _clean_str(metadata.get("video_id"))
    if not _VIDEO_ID.match(video_id):
        missing.append("video_id")
    title = _clean_str(metadata.get("title"))
    if not title:
        missing.append("title")
    channel = _clean_str(metadata.get("channel"))
    if not channel:
        missing.append("channel")
    duration = metadata.get("duration")
    duration_ok = type(duration) in (int, float) \
        and math.isfinite(duration) and duration > 0
    if require_duration and not duration_ok:
        missing.append("duration")
    views = metadata.get("views")
    if views is not None and not (type(views) is int and views >= 0):
        missing.append("views")
    url = _clean_str(metadata.get("url"))
    url_id = extract_video_id(url) if url else None
    if url and url_id and video_id and url_id != video_id:
        raise UnidentifiedVideoError(
            ("url",), reason="video_id_mismatch")
    if missing:
        raise UnidentifiedVideoError(missing)
    if not url:
        url = "https://www.youtube.com/watch?v=%s" % video_id
    return {
        "identified": True,
        "source": OFFICIAL_SOURCE,
        "video_id": video_id,
        "title": title,
        "channel": channel,
        "duration": duration if duration_ok else None,
        "views": views,
        "url": clean_share_url(url),
    }


def api_key(environ=None, key_file=None):
    """المفتاح من البيئة أولًا، ثم ملف مقفول خارج المستودع.

    تمرير `environ` صراحةً (اختبارات) يعزل عن الملف الحقيقي
    ما لم يُمرَّر `key_file` أيضًا. ملف بصلاحيات مفتوحة
    للمجموعة/الغير يُرفض — فشل مغلق لا تسرب.
    """
    env = os.environ if environ is None else environ
    for name in KEY_ENVS:
        value = (env.get(name) or "").strip()
        if value:
            return value
    path = key_file
    if path is None and environ is None:
        path = KEY_FILE
    if path and os.path.isfile(path):
        mode = stat.S_IMODE(os.stat(path).st_mode)
        if mode & 0o077:
            raise YtOfficialError(
                "ملف مفتاح YouTube صلاحياته مفتوحة (%o) — "
                "اقفله أولًا: chmod 600 %s" % (mode, path))
        with open(path, encoding="utf-8") as fh:
            value = fh.read().strip()
        if value:
            return value
    raise YtOfficialError(
        "لا مفتاح YouTube Data API — ضع مفتاحك الرسمي في "
        "YOUTUBE_API_KEY أو في الملف المقفول "
        "~/.config/qisas-studio/youtube-api-key (صلاحية 600؛ "
        "Google Cloud Console ← تفعيل YouTube Data API v3 ← "
        "إنشاء API key). لا وسيط ولا حساب عند طرف ثالث.")


def parse_duration(iso):
    m = _DURATION.match(str(iso or ""))
    if not m:
        return None
    d, h, mi, s = (int(x or 0) for x in m.groups())
    return d * 86400 + h * 3600 + mi * 60 + s


def _default_fetcher(url):
    req = urllib.request.Request(
        url, headers={"Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


class YtOfficial:
    """قراءة فقط. `fetcher(url)->dict` قابل للحقن للاختبار."""

    def __init__(self, key=None, fetcher=None, environ=None):
        self._key = key or api_key(environ)
        self._fetch = fetcher or _default_fetcher
        self.quota_units = 0

    def _get(self, endpoint, **params):
        params = {k: v for k, v in params.items() if v not in (None, "")}
        params["key"] = self._key
        url = "%s/%s?%s" % (API_BASE, endpoint,
                            urllib.parse.urlencode(params))
        self.quota_units += QUOTA_COST.get(endpoint, 1)
        try:
            payload = self._fetch(url)
        except Exception as e:  # لا نسرّب الرابط (فيه المفتاح)
            raise YtOfficialError(
                "تعذّر طلب %s الرسمي: %s" % (endpoint, type(e).__name__))
        if isinstance(payload, dict) and payload.get("error"):
            err = payload["error"]
            reasons = [e.get("reason", "") for e in err.get("errors", [])]
            hint = ""
            if "quotaExceeded" in reasons:
                hint = " — حصة اليوم الرسمية انتهت، تعود منتصف الليل بتوقيت المحيط الهادئ."
            elif "keyInvalid" in reasons or "badRequest" in reasons:
                hint = " — تحقق أن المفتاح مفعّل عليه YouTube Data API v3."
            elif "commentsDisabled" in reasons:
                hint = " — التعليقات معطّلة على هذا الفيديو."
            raise YtOfficialError(
                "رفضت واجهة يوتيوب الرسمية طلب %s (%s)%s"
                % (endpoint, err.get("code", "?"), hint))
        return payload or {}

    # --- تحويل لأشكال الاستوديو ---
    @staticmethod
    def _video(item):
        sn = item.get("snippet") or {}
        st = item.get("statistics") or {}
        cd = item.get("contentDetails") or {}
        vid = item.get("id")
        if isinstance(vid, dict):
            vid = vid.get("videoId")
        published = sn.get("publishedAt") or ""
        views = int(st.get("viewCount") or 0)
        age_days = None
        try:
            dt = datetime.fromisoformat(
                published.replace("Z", "+00:00"))
            age_days = max(
                0.04, (datetime.now(timezone.utc) - dt).total_seconds()
                / 86400)
        except ValueError:
            pass
        return {
            "source": OFFICIAL_SOURCE,
            "video_id": vid or "",
            "channel": sn.get("channelTitle") or "",
            "channel_id": sn.get("channelId") or "",
            "title": sn.get("title") or "",
            "views": views,
            "likes": int(st.get("likeCount") or 0),
            "comments": int(st.get("commentCount") or 0),
            "duration": parse_duration(cd.get("duration")),
            "published_at": published,
            "url": ("https://www.youtube.com/watch?v=%s" % vid
                    if vid else ""),
            "views_per_day": (round(views / age_days, 1)
                              if age_days else None),
        }

    def _videos_by_ids(self, ids):
        ids = [i for i in ids if i][:50]
        if not ids:
            return []
        payload = self._get(
            "videos", part="snippet,statistics,contentDetails",
            id=",".join(ids), maxResults=50)
        by_id = {self._video(it)["video_id"]: self._video(it)
                 for it in payload.get("items") or []}
        return [by_id[i] for i in ids if i in by_id]

    # --- القدرات الأربع ---
    def search_videos(self, query, max_results=10, order="viewCount"):
        """بحث بالكلمات + إحصاءات — أساس اصطياد الضاربة."""
        if not str(query or "").strip():
            raise YtOfficialError("البحث يحتاج كلمات مفتاحية.")
        payload = self._get(
            "search", part="snippet", type="video", q=query,
            maxResults=max(1, min(50, int(max_results))), order=order)
        ids = [(it.get("id") or {}).get("videoId")
               for it in payload.get("items") or []]
        videos = self._videos_by_ids(ids)
        videos.sort(key=lambda v: -(v["views_per_day"] or 0))
        return {"query": query, "videos": videos,
                "quota_units": self.quota_units}

    def channel(self, handle_or_id, latest=10):
        """بيانات قناة + أحدث فيديوهاتها بإحصاءاتها."""
        ref = str(handle_or_id or "").strip()
        if not ref:
            raise YtOfficialError("القناة تحتاج @handle أو معرّف قناة.")
        params = {"part": "snippet,statistics,contentDetails"}
        if ref.startswith("@"):
            params["forHandle"] = ref
        elif ref.startswith("UC"):
            params["id"] = ref
        else:
            params["forHandle"] = "@" + ref
        payload = self._get("channels", **params)
        items = payload.get("items") or []
        if not items:
            raise YtOfficialError("لا قناة بهذا المعرّف: %s" % ref)
        item = items[0]
        sn = item.get("snippet") or {}
        st = item.get("statistics") or {}
        uploads = ((item.get("contentDetails") or {})
                   .get("relatedPlaylists") or {}).get("uploads")
        videos = []
        if uploads and latest:
            pl = self._get(
                "playlistItems", part="contentDetails",
                playlistId=uploads,
                maxResults=max(1, min(50, int(latest))))
            ids = [(it.get("contentDetails") or {}).get("videoId")
                   for it in pl.get("items") or []]
            videos = self._videos_by_ids(ids)
        return {
            "channel_id": item.get("id") or "",
            "title": sn.get("title") or "",
            "handle": sn.get("customUrl") or "",
            "subscribers": (None if st.get("hiddenSubscriberCount")
                            else int(st.get("subscriberCount") or 0)),
            "total_views": int(st.get("viewCount") or 0),
            "video_count": int(st.get("videoCount") or 0),
            "published_at": sn.get("publishedAt") or "",
            "url": "https://www.youtube.com/channel/%s"
                   % (item.get("id") or ""),
            "latest_videos": videos,
            "quota_units": self.quota_units,
        }

    def video(self, video_id):
        """بيانات فيديو واحد بدقة — معرَّفة رسميًا أو مرفوضة.

        رد رسمي بلا عنوان/قناة لا يمر كبيانات ناقصة تُحلَّل:
        بوابة التعريف ترفضه بسبب مسمّى (unidentified_video).
        """
        ref = extract_video_id(video_id) \
            or str(video_id or "").strip()
        if not ref:
            raise YtOfficialError("الفيديو يحتاج معرّفًا أو رابطًا.")
        videos = self._videos_by_ids([ref])
        if not videos:
            raise UnidentifiedVideoError(
                ("source", "title", "channel"))
        require_identified_video(videos[0])
        result = dict(videos[0])
        result["quota_units"] = self.quota_units
        return result

    def top_comments(self, video_id, max_results=20):
        """أهم التعليقات — مدخل تعدين أسئلة الجمهور."""
        ref = extract_video_id(video_id) \
            or str(video_id or "").strip()
        if not ref:
            raise YtOfficialError("التعليقات تحتاج معرّف فيديو أو رابطًا.")
        payload = self._get(
            "commentThreads", part="snippet", videoId=ref,
            order="relevance",
            maxResults=max(1, min(100, int(max_results))),
            textFormat="plainText")
        comments = []
        for it in payload.get("items") or []:
            top = ((it.get("snippet") or {})
                   .get("topLevelComment") or {}).get("snippet") or {}
            comments.append({
                "text": top.get("textDisplay") or "",
                "likes": int(top.get("likeCount") or 0),
                "author": top.get("authorDisplayName") or "",
                "published_at": top.get("publishedAt") or "",
            })
        return {"video_id": ref, "comments": comments,
                "quota_units": self.quota_units}


def format_videos(videos, heading=""):
    """أسطر فيديوهات للعرض — معدل الحديث محجوب.

    نفس قاعدة lib.metrics_board (MIN_RATE_AGE_HOURS=24):
    فيديو عمره أقل من 24 ساعة أو مجهول العمر لا يُعرض له
    معدل/يوم مستقرأ مضلل، بل تعليم «حديث»/سبب الحجب.
    """
    from lib import metrics_board as _mb
    lines = [heading] if heading else []
    for v in videos:
        entry = dict(v)
        entry.update(_mb._rate_fields(v))
        lines.append(
            "- %s | %s | %s مشاهدة | %s | %s"
            % (v["title"], v["channel"], v["views"],
               _mb.rate_label(entry), v["url"]))
    return "\n".join(lines) or "لا نتائج."
