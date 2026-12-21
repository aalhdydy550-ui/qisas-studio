#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""رادار الترندات والأفكار اليومي — جولة Ibrahim (v0.1.67) — T5.

جلب يومي واحد لفيديوهات يوتيوب الجديدة + تقييم بالمقيّم
القائم + إزالة تكرار + قائمة 10 مرشحين؛ ووضع الأفكار
(``--ideas`` في أمر ``trend-radar`` الذي يربطه T9) هو نفس
القائمة مصفّاة لفيديوهات القصص لخط Top Shorts — **جالب
واحد لا جالبان**. بلا كتابة قصة آلية وبلا نشر.

الجلب عبر وصول يوتيوب القائم فقط: ``youtube-mcp-server``
عبر ``~/workspace/custom-connectors/custom.youtube-mcp/bin/
client.py`` — أداة ``youtube_search`` (تحققت منها بوابة T0
حيًا في ``~/workspace/studio-work/ibrahim-round/
gate-report.md`` §3). بلا عميل شبكة جديد وبلا مفاتيح جديدة
أبدًا — العميل القائم يقرأ توكن OAuth المحلي بنفسه.

تكلفة البحث (YouTube Data API v3 — موثّقة هنا وفي
``quota_info()``):
- بحث واحد (``youtube_search``) لكل تشغيل = **100 وحدة**.
- الحصة اليومية الافتراضية = **10,000 وحدة** — أي أن تشغيلًا
  واحدًا يستهلك 1% منها، ويكفي الرادار اليومي وحده 100
  تشغيل في اليوم (عمليًا تشغيل واحد يوميًا).
- لا استدعاءات أخرى للحصة في هذه الوحدة إطلاقًا.

قواعد الوحدة:
- نافذة 48 ساعة (``published_after`` = الآن − 48 ساعة)
  + كلمات مفتاحية عربية ثابتة (``SEARCH_KEYWORDS``) في
  استدعاء بحث واحد — لا بحث لكل كلمة.
- الجالب قابل للحقن (``fetcher``) والمحاكاة حتى تعمل
  الاختبارات بلا شبكة؛ والجالب الافتراضي يستدعي عميل MCP
  القائم كعملية فرعية فقط.
- التقييم عبر ``trend_scout.scout_trends()`` (قراءة فقط —
  المقيّم والأمر ``trend-scout`` موجودان منذ v0.1.58؛
  لا يُلمسا).
- إزالة التكرار على مستويين: داخل نتائج البحث نفسها،
  وضد قائمة مشاهدات JSON اختيارية (``runs/
  trend-radar-seen.json`` افتراضيًا) — والتشغيل الثاني على
  نفس البيانات يجد صفرًا جديدًا.
- وضع الأفكار يصفّي المرشحين لعناوين القصص فقط (كلمات
  قصة/حكاية/عبرة...) ويستبعد الرعب — بلا جلب إضافي.
- كل رسالة خطأ جديدة عربية.

أنماط AlphaCLI 4.7 و4.8 (من مسح AlphaCLI §4.7 و§4.8 —
تنفيذ من الصفر، بلا نسخ كود):
- 4.7 أولوية صريحة: ``priority_score`` = (الأثر × قابلية
  الوصول × كفاية الحالة × عائد الدليل) ÷ (التكلفة + دين
  الإعداد) × مضاعف الفئة الحرجة. التعيين إلى حقول الفكرة
  الموجودة موثّق في docstring الدالة: الأثر من ``score``
  (أو المشاهدات عند غيابها)، والوصول من ``multiplier``،
  وكفاية الحالة من اكتمال الحقول، وعائد الدليل من
  ``save_rate``/``share_rate``، والتكلفة من ``cost``
  الصريح أو ``duration``، ودين الإعداد من ``setup_debt``
  أو غياب المصدر. المضاعف ×1.5 للنمط الديني/الأخلاقي
  (جوهر خط القصص — نظير «الفئات الحرجة» في النمط) و×0.3
  للرعب (فئة معروفة-التعليق/مستبعدة)؛ والصيغة حتمية
  وآمنة ضد NaN.
- 4.7 أوراكل النجاح: ``has_success_oracle`` — فكرة بلا
  معيار نجاح قابل للفحص (بلا عنوان، أو بلا زاوية وبلا
  جمهور، وبلا درجة/سبب مقاسين) تُرفض ولا تُجدول
  (``filter_schedulable``)؛ والمرشحون من المقيّم يحملون
  أوراكلهم في ``score`` + ``reason`` المقاسين.
- 4.7 إيقاف الفرضيات: ``park``/``unpark`` بحالة
  ``parked`` + ``park_reason`` + ``reopen_condition``،
  والموقوفة مستبعدة من ترتيب الإلحاح (``rank_ideas``)؛
  والقتل لا يكون إلا بالدحض (``refute`` بدليل نصي) —
  لا قتل صامت ولا حذف.
- 4.8 خطر التكرار: ``duplicate_risk`` يقيّم الفكرة ضد
  المعروف (رموز العنوان + النمط/الفئة + القناة) **قبل**
  بذل جهد الإثبات ويرجع مضاعف أولوية 0..1 (1.0 بلا
  خطر، 0.0 تكرار تام)؛ و``rank_ideas`` يرتّب بالأولوية
  الفعالة = الأولوية × المضاعف.
- 4.8 فجوة التغطية: ``assess_coverage`` — فكرة/فيديو
  فُحص بطريقة واحدة فقط (المقيّم الآلي وحده في
  ``run_radar``) تُسجَّل بحقل ``coverage_gap=True`` لا
  كفحص مكتمل؛ والفحص المكتمل يتطلب طريقتين على الأقل
  (مثلًا آلي + بصري/بشري).
- خارج النطاق هنا (مرجع تصميم بلا كود): مخطط الجهد
  بهستيريا (كتل مقابل كتل-وتعبئة) — لا نموذج كتل جهد
  في الرادار؛ وتغيير البُعد بسلبيتين متراكمتين — لا
  بُعد/إشارة سلبية مُمثَّلة في مدخل الرادار.
"""
import json
import math
import os
import re
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone

from lib import trend_scout

__all__ = [
    "TrendRadarError",
    "SEARCH_KEYWORDS",
    "SEARCH_QUOTA_UNITS",
    "DAILY_QUOTA_UNITS",
    "WINDOW_HOURS",
    "TOP_CANDIDATES",
    "CLIENT_PATH",
    "DEFAULT_SEEN_PATH",
    "STATUS_PARKED",
    "STATUS_REFUTED",
    "CRITICAL_MULTIPLIER",
    "KNOWN_HOLDING_MULTIPLIER",
    "quota_info",
    "build_search_query",
    "window_start",
    "normalize_search_item",
    "default_fetcher",
    "deduplicate_videos",
    "load_seen",
    "save_seen",
    "filter_new",
    "is_story_video",
    "filter_story_ideas",
    "priority_score",
    "has_success_oracle",
    "filter_schedulable",
    "park",
    "unpark",
    "refute",
    "is_parked",
    "is_refuted",
    "duplicate_risk",
    "assess_coverage",
    "coverage_gap",
    "rank_ideas",
    "run_radar",
    "format_report",
    "to_json",
]

# ─── ثوابت التكلفة والنافذة والبحث ───

# بحث YouTube Data API = 100 وحدة من حصة 10,000 وحدة/يوم
# (موصّل youtube-mcp: «Most read operations cost 1 unit,
# search costs 100»). بحث واحد لكل تشغيل — لا غير.
SEARCH_QUOTA_UNITS = 100
DAILY_QUOTA_UNITS = 10000
SEARCHES_PER_RUN = 1

# نافذة الجلب: آخر 48 ساعة.
WINDOW_HOURS = 48

# عدد المرشحين في القائمة اليومية.
TOP_CANDIDATES = 10

# كلمات مفتاحية عربية ثابتة — تُدمج في استدعاء بحث واحد
# (عامل OR في بحث يوتيوب) لا بحث لكل كلمة.
SEARCH_KEYWORDS = ("قصة وعبرة", "قصص واقعية", "حكاية", "قصة")

# عميل يوتيوب القائم (قراءة فقط — أداة youtube_search
# ضمن ALLOWED_TOOLS فيه).
CLIENT_PATH = os.path.expanduser(
    "~/workspace/custom-connectors/custom.youtube-mcp/bin/client.py")

# قائمة المشاهدات الافتراضية: runs/ بجانب مجلد lib هذا.
DEFAULT_SEEN_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "runs", "trend-radar-seen.json")

# مهلة استدعاء عميل MCP (بدء الخادم + استدعاء API).
_FETCH_TIMEOUT_SECONDS = 180

# كلمات عنوان القصة لوضع الأفكار (بعد تطبيع عربي بسيط).
_STORY_WORDS = ("قصه", "قصص", "حكايه", "حكايات", "روايه",
                "عبره", "عبر", "حدث", "حصل")

# ─── أنماط AlphaCLI 4.7 و4.8: الأولوية والإيقاف والتكرار ───

# حالات الفرضية الإضافية (بجانب «مرشح»/«مستبعد» من المقيّم).
STATUS_PARKED = "parked"
STATUS_REFUTED = "refuted"

# مضاعفا الفئة في صيغة الأولوية (4.7): ×1.5 للفئات الحرجة
# و×0.3 للفئات معروفة-التعليق — كما في النمط حرفيًا.
CRITICAL_MULTIPLIER = 1.5
KNOWN_HOLDING_MULTIPLIER = 0.3

# مرجعا تطبيع عائد الدليل (أعلى نسبتين مقاستين في تحليل
# ترند 2026-11-26 — نفس مرجعي المقيّم).
_SAVE_RATE_REF = 0.209
_SHARE_RATE_REF = 0.37

# كلمات تُستبعد من رموز العنوان عند قياس التكرار: كلمات
# جنس عامة («قصة/حكاية») وروابط — تشابهها لا يعني تكرارًا.
_TITLE_STOPWORDS = frozenset((
    "قصه", "قصص", "حكايه", "حكايات", "روايه", "عبره", "عبر",
    "في", "من", "عن", "الي", "الى", "على", "مع", "ان", "ما",
    "لا", "لم", "لن", "هو", "هي", "هذا", "هذه", "الذي",
    "التي", "الذين", "كان", "كانت", "ثم", "بعد", "قبل",
    "عند", "بين", "غير", "كل", "اي",
))


class TrendRadarError(Exception):
    """خطأ رادار (جلب/تقييم) — رسالته عربية دائمًا."""


def quota_info():
    """تكلفة التشغيل بالوحدات — بحث واحد = 100 وحدة.

    ترجع قاموسًا: وحدات البحث، عدد عمليات البحث في التشغيل،
    الحصة اليومية، ونسبة التشغيل الواحد منها.
    """
    units = SEARCH_QUOTA_UNITS * SEARCHES_PER_RUN
    return {
        "search_units": SEARCH_QUOTA_UNITS,
        "searches_per_run": SEARCHES_PER_RUN,
        "units_per_run": units,
        "daily_quota_units": DAILY_QUOTA_UNITS,
        "run_share_percent": round(units / DAILY_QUOTA_UNITS * 100, 2),
    }


def build_search_query(keywords=None):
    """ابنِ استعلام البحث الواحد من الكلمات الثابتة.

    الكلمات تُدمج بعامل OR (``|``) في استدعاء بحث واحد —
    لا بحث لكل كلمة، فالتكلفة تبقى 100 وحدة مهما بلغ عددها.
    """
    words = tuple(keywords) if keywords is not None else SEARCH_KEYWORDS
    words = [word.strip() for word in words
             if isinstance(word, str) and word.strip()]
    if not words:
        raise ValueError(
            "كلمات البحث فارغة — أعطِ كلمة مفتاحية عربية واحدة على الأقل.")
    return " | ".join(words)


def window_start(now=None):
    """بداية نافذة 48 ساعة (UTC) لوسيط ``published_after``."""
    moment = now or datetime.now(timezone.utc)
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment - timedelta(hours=WINDOW_HOURS)


def _iso_z(moment):
    """نسّق لحظة UTC بصيغة ISO 8601 بلا أجزاء ثانية (``...Z``)."""
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _text_of(value):
    """نص مُنظَّف أو ``""`` لغير النص."""
    return value.strip() if isinstance(value, str) else ""


def _number_of(value):
    """عدد غير سالب أو None — يقبل الأرقام والنصوص الرقمية."""
    if value is None or isinstance(value, bool):
        return None
    if type(value) in (int, float):
        return value if value >= 0 else None
    if isinstance(value, str):
        text = value.strip().replace(",", "")
        if not text:
            return None
        try:
            number = float(text)
        except ValueError:
            return None
        return int(number) if number.is_integer() else number
    return None


def _pick(item, *names):
    """أول قيمة غير فارغة من أسماء حقول بديلة."""
    for name in names:
        value = item.get(name)
        if value is not None and value != "":
            return value
    return None


def _flatten_snippet(item):
    """ادمج حقول ``snippet``/``statistics`` في مستوى واحد."""
    flat = dict(item)
    for section in ("snippet", "statistics", "id"):
        nested = item.get(section)
        if isinstance(nested, dict):
            for key, value in nested.items():
                flat.setdefault(key, value)
    return flat


def normalize_search_item(item):
    """طبيّع عنصر نتيجة بحث يوتيوب إلى شكل فيديو المقيّم.

    يقبل أشكال MCP المختلفة (حقول مسطحة أو ``snippet``/
    ``statistics`` أو ``id.videoId``)؛ ويعيد قاموسًا
    {platform, channel, title, views?, likes?, comments?,
    url, video_id, published_at} — والرابط مبني من معرّف
    الفيديو عند غيابه. يرفع ``ValueError`` عربيًا إن غاب
    العنوان أو القناة أو المعرّف/الرابط.
    """
    if not isinstance(item, dict):
        raise ValueError(
            "عنصر نتيجة البحث يجب أن يكون قاموسًا فيه عنوان وقناة.")
    flat = _flatten_snippet(item)
    title = _text_of(_pick(flat, "title"))
    channel = _text_of(_pick(flat, "channelTitle", "channel",
                             "channel_title"))
    video_id = _text_of(_pick(flat, "videoId", "video_id"))
    if not video_id and isinstance(item.get("id"), str):
        video_id = item["id"].strip()
    url = _text_of(_pick(flat, "url"))
    if not url and video_id:
        url = "https://www.youtube.com/watch?v=" + video_id
    if not title:
        raise ValueError("نتيجة بحث بلا عنوان — لا يمكن تقييمها.")
    if not channel:
        raise ValueError(
            f"فيديو «{title}» بلا قناة — كل فيديو يحتاج channel.")
    if not video_id and not url:
        raise ValueError(
            f"فيديو «{title}» بلا معرّف ولا رابط — لا يمكن تمييزه.")
    published = _text_of(_pick(flat, "publishedAt", "published_at",
                               "published"))
    return {
        "platform": "youtube",
        "channel": channel,
        "title": title,
        "views": _number_of(_pick(flat, "viewCount", "views")),
        "likes": _number_of(_pick(flat, "likeCount", "likes")),
        "comments": _number_of(_pick(flat, "commentCount", "comments")),
        "saves": None,
        "shares": None,
        "url": url,
        "video_id": video_id,
        "published_at": published or None,
        "duration": None,
    }


def _extract_items(payload):
    """استخرج قائمة عناصر من مخرجات أداة ``youtube_search``.

    يقبل: قائمة مباشرة، أو قاموسًا فيه ``videos``/``items``/
    ``results``، أو نص JSON لأي منهما.
    """
    if isinstance(payload, str):
        try:
            payload = json.loads(payload)
        except ValueError:
            raise TrendRadarError(
                "مخرجات البحث ليست JSON صالحًا — تعذّرت قراءة نتائج يوتيوب.")
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict):
        for key in ("videos", "items", "results"):
            value = payload.get(key)
            if isinstance(value, list):
                return value
        raise TrendRadarError(
            "مخرجات البحث بلا قائمة فيديوهات — لم يعثر البحث على نتائج.")
    raise TrendRadarError(
        "مخرجات البحث بصيغة غير متوقعة — لم يعثر البحث على نتائج.")


def _call_client(arguments, runner=None):
    """استدعِ عميل MCP القائم بأداة ``youtube_search``.

    ``runner`` قابل للحقن (اختبارات)؛ والافتراضي
    ``subprocess.run`` بمهلة 180ث. يكتب الوسائط في ملف
    مؤقت ويحذفه بعد الاستدعاء.
    """
    run = runner or (lambda cmd, **kw: subprocess.run(
        cmd, capture_output=True, text=True, errors="replace",
        timeout=_FETCH_TIMEOUT_SECONDS, **kw))
    args_path = None
    try:
        with tempfile.NamedTemporaryFile(
                mode="w", suffix=".json", delete=False,
                encoding="utf-8") as handle:
            json.dump(arguments, handle, ensure_ascii=False, allow_nan=False)
            args_path = handle.name
        proc = run([CLIENT_PATH, "call-tool", "--name",
                    "youtube_search", "--arguments-file", args_path])
    finally:
        if args_path:
            try:
                os.unlink(args_path)
            except OSError:
                pass
    if proc.returncode != 0:
        raise TrendRadarError(
            "فشل استدعاء بحث يوتيوب (رمز الخروج %d): %s"
            % (proc.returncode,
               (proc.stderr or proc.stdout or "")[-300:]))
    try:
        envelope = json.loads(proc.stdout or "")
    except ValueError:
        raise TrendRadarError(
            "مخرجات عميل يوتيوب ليست JSON صالحًا — تعذّرت قراءة نتائج البحث.")
    if not isinstance(envelope, dict) or "content" not in envelope:
        raise TrendRadarError(
            "مخرجات عميل يوتيوب بلا محتوى — تعذّرت قراءة نتائج البحث.")
    if envelope.get("isError"):
        texts = [block.get("text", "") for block in envelope["content"]
                 if isinstance(block, dict)]
        raise TrendRadarError(
            "بحث يوتيوب أعاد خطأً: %s" % (" ".join(texts) or "بلا تفاصيل")[:300])
    texts = [block.get("text", "") for block in envelope["content"]
             if isinstance(block, dict) and block.get("text")]
    if not texts:
        raise TrendRadarError(
            "بحث يوتيوب أعاد محتوى فارغًا — لا نتائج.")
    return _extract_items(texts[0])


def default_fetcher(query, published_after, max_results=50, runner=None):
    """الجالب الافتراضي: بحث واحد عبر عميل MCP القائم.

    ``query`` استعلام البحث الواحد، و``published_after``
    بداية نافذة 48 ساعة بصيغة ISO 8601، و``max_results``
    حتى 50. يرجع قائمة فيديوهات منظّفة بصيغة المقيّم.
    يرفع ``TrendRadarError`` عربيًا عند أي فشل.
    """
    if not isinstance(query, str) or not query.strip():
        raise ValueError("استعلام البحث فارغ — أعطِ كلمة مفتاحية عربية.")
    if not isinstance(max_results, int) or isinstance(max_results, bool) \
            or max_results < 1 or max_results > 50:
        raise ValueError(
            "عدد نتائج البحث يجب أن يكون بين 1 و50 — وصل %r." % (max_results,))
    arguments = {
        "query": query.strip(),
        "search_type": "video",
        "max_results": max_results,
        "order": "viewCount",
        "published_after": published_after,
    }
    items = _call_client(arguments, runner=runner)
    videos = []
    for item in items:
        try:
            videos.append(normalize_search_item(item))
        except ValueError:
            continue
    return videos


def _video_key(video):
    """مفتاح إزالة التكرار: معرّف الفيديو، ثم الرابط، ثم القناة+العنوان."""
    video_id = _text_of(video.get("video_id"))
    if video_id:
        return "id:" + video_id
    url = _text_of(video.get("url"))
    if url:
        return "url:" + url
    return "title:%s|%s" % (_text_of(video.get("channel")).lower(),
                            _text_of(video.get("title")).lower())


def deduplicate_videos(videos):
    """أزل تكرار قائمة فيديوهات — احتفظ بالأعلى مشاهدةً لكل مفتاح.

    ترجع (قائمة بلا تكرار، عدد المكررات المزالة). المدخل
    الفاسد (غير قائمة) → ``ValueError`` عربي.
    """
    if not isinstance(videos, (list, tuple)):
        raise ValueError("قائمة الفيديوهات يجب أن تكون قائمة.")
    best = {}
    removed = 0
    for video in videos:
        if not isinstance(video, dict):
            raise ValueError(
                "كل فيديو يجب أن يكون قاموسًا فيه channel وtitle.")
        key = _video_key(video)
        if key in best:
            removed += 1
            views = video.get("views")
            current = best[key].get("views")
            if views is not None and (current is None or views > current):
                best[key] = video
        else:
            best[key] = video
    return list(best.values()), removed


def load_seen(path=None):
    """اقرأ قائمة المشاهدات JSON — مجموعة مفاتيح أو فارغة إن غاب الملف."""
    seen_path = path or DEFAULT_SEEN_PATH
    try:
        with open(seen_path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
    except FileNotFoundError:
        return set()
    except (ValueError, OSError):
        raise TrendRadarError(
            "ملف المشاهدات تالف أو غير مقروء — أصلحه أو احذفه: %s" % seen_path)
    if not isinstance(data, list):
        raise TrendRadarError(
            "ملف المشاهدات يجب أن يكون قائمة مفاتيح — أصلحه أو احذفه: %s"
            % seen_path)
    return {str(key) for key in data}


def save_seen(seen, path=None):
    """احفظ قائمة المشاهدات JSON (مفاتيح مرتبة — حتمية)."""
    seen_path = path or DEFAULT_SEEN_PATH
    directory = os.path.dirname(seen_path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    with open(seen_path, "w", encoding="utf-8") as handle:
        json.dump(sorted(seen), handle, ensure_ascii=False, indent=2, allow_nan=False)
        handle.write("\n")


def filter_new(videos, seen):
    """صفِّ فيديوهات سبق عرضها (قائمة المشاهدات) — ترجع (جديدة، معروفة)."""
    if not isinstance(videos, (list, tuple)):
        raise ValueError("قائمة الفيديوهات يجب أن تكون قائمة.")
    seen = set(seen or [])
    fresh, known = [], 0
    for video in videos:
        if _video_key(video) in seen:
            known += 1
        else:
            fresh.append(video)
    return fresh, known


def _normalize_title(title):
    """تطبيع عربي خفيف للمطابقة (ة↔ه، أ/إ/آ↔ا، ى↔ي) + إزالة التشكيل."""
    text = title or ""
    for mark in ("ً", "ٌ", "ٍ", "َ", "ُ", "ِ", "ّ", "ْ", "ٰ"):
        text = text.replace(mark, "")
    return text.translate(str.maketrans(
        {"أ": "ا", "إ": "ا", "آ": "ا", "ة": "ه", "ى": "ي"})).lower()


def is_story_video(title):
    """هل عنوان الفيديو قصة (لوضع الأفكار)؟ — كلمات قصة/حكاية/عبرة...

    الرعب مستبعد صراحةً (خارج الخط بانتظار قرار المستخدم)
    ولو حمل كلمة قصة — يطابقه ``trend_scout`` نمطًا مستبعدًا.
    """
    if not isinstance(title, str) or not title.strip():
        return False
    text = _normalize_title(title)
    if trend_scout.classify_hook_pattern(title) == trend_scout.PATTERN_HORROR:
        return False
    return any(word in text for word in _STORY_WORDS)


def filter_story_ideas(candidates):
    """صفِّ المرشحين لفيديوهات القصص فقط (وضع الأفكار).

    يحتفظ بالمرشحين (الحالة «مرشح») الذين عنوانهم قصة؛
    ويستبعد الرعب والمستبعدين — بلا جلب إضافي.
    """
    if not isinstance(candidates, (list, tuple)):
        raise ValueError("قائمة المرشحين يجب أن تكون قائمة.")
    return [entry for entry in candidates
            if entry.get("status") == trend_scout.STATUS_CANDIDATE
            and is_story_video(entry.get("title", ""))]


# ─── 4.7: صيغة الأولوية ───

def _safe_factor(value):
    """عدد منتهٍ غير سالب أو None — حارس NaN/‏inf في الصيغة."""
    number = _number_of(value)
    if number is None:
        return None
    try:
        number = float(number)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(number) or number < 0:
        return None
    return number


def _critical_multiplier(idea):
    """مضاعف الفئة في صيغة الأولوية (4.7).

    ×1.5 للفئات الحرجة و×0.3 للفئات معروفة-التعليق؛
    التعيين هنا: النمط الديني/الأخلاقي حرج لأنه جوهر خط
    «قصص وعبر» (أو حقل ``critical`` الصريح)، والرعب
    معروفة-التعليق لأنه مستبعد أصلًا (أو حقل
    ``known_holding`` الصريح)؛ وغيرهما ×1.0.
    """
    if idea.get("critical") is True:
        return CRITICAL_MULTIPLIER
    if idea.get("known_holding") is True:
        return KNOWN_HOLDING_MULTIPLIER
    pattern = _text_of(idea.get("pattern"))
    if pattern == trend_scout.PATTERN_RELIGIOUS:
        return CRITICAL_MULTIPLIER
    if pattern == trend_scout.PATTERN_HORROR:
        return KNOWN_HOLDING_MULTIPLIER
    return 1.0


def priority_score(idea):
    """أولوية الفكرة (4.7) — حتمية وقابلة للحساب وآمنة ضد NaN.

    الصيغة: (الأثر × قابلية الوصول × كفاية الحالة × عائد
    الدليل) ÷ (التكلفة + دين الإعداد) × مضاعف الفئة.

    تعيين كل عامل إلى حقول الفكرة الموجودة:
    - الأثر: ``score``/100 إن كان موجبًا؛ وإلا المشاهدات
      بمقياس لوغاريتمي ``log10(views+1)/6`` (مقيّد 0..1)؛
      وبلا أي منهما صفر.
    - قابلية الوصول: ``multiplier`` مقيّدًا على ×2
      (``multiplier/2``)؛ وبلا حد (inf) = 1.0؛ وبلا
      مضاعف مقاس = 0.5 محايد لا صفر.
    - كفاية الحالة: نسبة الحقول الحاضرة من ستة
      (``views`` و``likes`` و``comments`` و``duration``
      و``published_at`` ومعرّف/رابط المصدر).
    - عائد الدليل: متوسط النسبتين المقيّستين
      (``save_rate``/0.209 و``share_rate``/0.37، كل
      مقيّد 0..1)؛ وبلا أي نسبة مقاسة = 0.3 أساسًا لا صفرًا.
    - التكلفة: ``cost`` الصريح (1 + القيمة) إن وُجد؛
      وإلا ``1 + duration/60``؛ وبلا مدة = 1.0.
    - دين الإعداد: ``setup_debt`` الصريح إن وُجد؛ وإلا
      0.5 إن غاب معرّف/رابط المصدر و0.0 إن حضر.
    - مضاعف الفئة: انظر ``_critical_multiplier``.

    ترجع عددًا 0..1.5 (مقربًا 4 خانات)؛ ومدخل غير قاموس
    → ``ValueError`` عربي.
    """
    if not isinstance(idea, dict):
        raise ValueError("الفكرة يجب أن تكون قاموسًا فيه عنوان.")
    score = _safe_factor(idea.get("score"))
    views = _safe_factor(idea.get("views"))
    if score is not None and score > 0:
        impact = min(score / 100.0, 1.0)
    elif views is not None:
        impact = min(max(math.log10(views + 1.0) / 6.0, 0.0), 1.0)
    else:
        impact = 0.0
    multiplier = idea.get("multiplier")
    if multiplier is not None and not isinstance(multiplier, bool) \
            and type(multiplier) in (int, float) \
            and multiplier == float("inf"):
        reachability = 1.0
    else:
        multiplier = _safe_factor(multiplier)
        reachability = 0.5 if multiplier is None \
            else min(multiplier / 2.0, 1.0)
    state_fields = ("views", "likes", "comments", "duration",
                    "published_at")
    present = sum(1 for field in state_fields
                  if idea.get(field) not in (None, ""))
    if _text_of(idea.get("video_id")) or _text_of(idea.get("url")):
        present += 1
    state = present / 6.0
    parts = []
    save_rate = _safe_factor(idea.get("save_rate"))
    if save_rate is not None:
        parts.append(min(save_rate / _SAVE_RATE_REF, 1.0))
    share_rate = _safe_factor(idea.get("share_rate"))
    if share_rate is not None:
        parts.append(min(share_rate / _SHARE_RATE_REF, 1.0))
    evidence = sum(parts) / len(parts) if parts else 0.3
    cost_value = _safe_factor(idea.get("cost"))
    if cost_value is not None:
        cost = 1.0 + cost_value
    else:
        duration = _safe_factor(idea.get("duration"))
        cost = 1.0 + (duration / 60.0 if duration is not None else 0.0)
    setup_value = _safe_factor(idea.get("setup_debt"))
    if setup_value is not None:
        setup = setup_value
    elif _text_of(idea.get("video_id")) or _text_of(idea.get("url")):
        setup = 0.0
    else:
        setup = 0.5
    value = ((impact * reachability * state * evidence)
             / (cost + setup)) * _critical_multiplier(idea)
    if not math.isfinite(value):
        return 0.0
    return round(max(value, 0.0), 4)


# ─── 4.7: أوراكل النجاح ───

def has_success_oracle(idea):
    """هل للفكرة معيار نجاح قابل للفحص (4.7)؟

    الأوراكل موجود إن تحقق أحدها:
    - حقل صريح غير فارغ: ``success_oracle`` أو ``oracle``
      أو ``success_criterion`` (معيار مكتوب)؛ أو
    - عنوان + زاوية (``moral_angle``/``angle``/``hook``)
      + جمهور (``audience``/``channel``)؛ أو
    - عنوان + درجة مقاسة وسببها (``score`` + ``reason``)
      — وهذا أوراكل مرشحي الرادار: الدرجة المقاسة نفسها
      معيار نجاح قابل للفحص.

    فكرة بلا عنوان، أو بلا زاوية وبلا جمهور وبلا درجة
    مقاسة، بلا أوراكل — تُرفض ولا تُجدول.
    """
    if not isinstance(idea, dict):
        return False
    explicit = _text_of(idea.get("success_oracle")
                        or idea.get("oracle")
                        or idea.get("success_criterion"))
    if explicit:
        return True
    if not _text_of(idea.get("title")):
        return False
    angle = _text_of(idea.get("moral_angle")
                     or idea.get("angle") or idea.get("hook"))
    audience = _text_of(idea.get("audience") or idea.get("channel"))
    if angle and audience:
        return True
    score = _safe_factor(idea.get("score"))
    if score is not None and _text_of(idea.get("reason")):
        return True
    return False


def filter_schedulable(ideas):
    """قسّم الأفكار إلى قابلة للجدولة ومرفوضة بلا أوراكل.

    ترجع (قابلة للجدولة، مرفوضة): المرفوضة هي ما أعاد
    ``has_success_oracle`` عليها False — تُرفض ولا
    تُجدول، لا تُحذف صامتة (ترجع في القائمة الثانية
    ليراها المشغّل). مدخل غير قائمة → ``ValueError``.
    """
    if not isinstance(ideas, (list, tuple)):
        raise ValueError("قائمة الأفكار يجب أن تكون قائمة.")
    schedulable, rejected = [], []
    for idea in ideas:
        (schedulable if has_success_oracle(idea) else rejected
         ).append(idea)
    return schedulable, rejected


# ─── 4.7: إيقاف الفرضيات والقتل بالدحض فقط ───

def is_parked(idea):
    """هل الفكرة موقوفة (الحالة ``parked``)؟"""
    return isinstance(idea, dict) and idea.get("status") == STATUS_PARKED


def is_refuted(idea):
    """هل الفكرة مقتولة بالدحض (الحالة ``refuted``)؟"""
    return isinstance(idea, dict) and idea.get("status") == STATUS_REFUTED


def park(idea, reason, reopen_condition):
    """أوقف فرضية (4.7) — نسخة جديدة، لا تعديل في مكانها.

    الحالة ``parked`` مع ``park_reason`` و
    ``reopen_condition``؛ والحالة السابقة تُحفظ في
    ``previous_status`` لتعيدها ``unpark``. سبب أو شرط
    إعادة فتح فارغ → ``ValueError`` عربي (إيقاف بلا شرط
    إعادة فتح هو «معلّق» الغامض الذي يمنعه النمط).
    """
    if not isinstance(idea, dict):
        raise ValueError("الفكرة يجب أن تكون قاموسًا فيه عنوان.")
    if not _text_of(reason):
        raise ValueError(
            "إيقاف بلا سبب — أعطِ سبب إيقاف نصيًا غير فارغ.")
    if not _text_of(reopen_condition):
        raise ValueError(
            "إيقاف بلا شرط إعادة فتح — أعطِ شرطًا نصيًا غير فارغ.")
    parked = dict(idea)
    parked["previous_status"] = idea.get("status")
    parked["status"] = STATUS_PARKED
    parked["park_reason"] = reason.strip()
    parked["reopen_condition"] = reopen_condition.strip()
    return parked


def unpark(idea):
    """أعد فتح فرضية موقوفة — تعيد حالتها السابقة.

    غير الموقوفة ترجع نسخة منها كما هي (بلا خطأ)؛
    والموقوفة بلا حالة سابقة محفوظة تعود «مرشح»؛ وحقول
    الإيقاف (``park_reason``/``reopen_condition``/
    ``previous_status``) تُزال عند إعادة الفتح.
    """
    if not isinstance(idea, dict):
        raise ValueError("الفكرة يجب أن تكون قاموسًا فيه عنوان.")
    if not is_parked(idea):
        return dict(idea)
    restored = dict(idea)
    restored["status"] = (idea.get("previous_status")
                          or trend_scout.STATUS_CANDIDATE)
    for field in ("previous_status", "park_reason",
                  "reopen_condition"):
        restored.pop(field, None)
    return restored


def refute(idea, evidence):
    """اقتل فرضية بالدحض — الطريقة الوحيدة للقتل (4.7).

    ترجع نسخة بالحالة ``refuted`` وحقل ``refutation``
    (الدليل النصي). دحض بلا دليل → ``ValueError`` عربي؛
    ولا قتل صامت: لا حذف ولا حالة «مستبعد» بلا دليل.
    """
    if not isinstance(idea, dict):
        raise ValueError("الفكرة يجب أن تكون قاموسًا فيه عنوان.")
    if not _text_of(evidence):
        raise ValueError(
            "الدحض يحتاج دليلًا — أعطِ دليل دحض نصيًا غير فارغ.")
    killed = dict(idea)
    killed["status"] = STATUS_REFUTED
    killed["refutation"] = evidence.strip()
    return killed


# ─── 4.8: خطر التكرار قبل بذل الجهد ───

def _title_tokens(title):
    """رموز عنوان مهيأة للمقارنة (تطبيع عربي + بلا كلمات جنس)."""
    text = _normalize_title(title or "")
    tokens = set()
    for token in re.split(r"[^\w]+", text, flags=re.UNICODE):
        token = token.strip()
        if not token:
            continue
        if len(token) >= 2 or token.isdigit():
            if token not in _TITLE_STOPWORDS:
                tokens.add(token)
    return tokens


def _duplicate_similarity(idea, known_entry):
    """تشابه 0..1 مع مدخل معروف: جاكارد الرموز + الشكل/الفئة.

    جاكارد رموز العنوان، +0.10 إن تطابق النمط
    (``pattern``) و+0.10 إن تطابقت القناة — مقيّدًا
    على 1.0. تشابه بلا رموز مشتركة في العنوانين = 0.
    """
    mine = _title_tokens(idea.get("title", ""))
    other = _title_tokens(known_entry.get("title", ""))
    if not mine or not other:
        return 0.0
    similarity = len(mine & other) / len(mine | other)
    if similarity <= 0.0:
        return 0.0
    if _text_of(idea.get("pattern")) \
            and idea.get("pattern") == known_entry.get("pattern"):
        similarity += 0.10
    if _text_of(idea.get("channel")) \
            and idea.get("channel") == known_entry.get("channel"):
        similarity += 0.10
    return min(similarity, 1.0)


def duplicate_risk(idea, known=None):
    """مضاعف أولوية خطر التكرار (4.8) — يُقاس قبل الجهد.

    يقارن الفكرة بالمعروف (``known``: قواميس فيها
    ``title``/``pattern``/``channel``، أو عناوين نصية)
    برموز العنوان والشكل/الفئة، ويرجع مضاعف أولوية
    0..1: **1.0 بلا خطر، 0.0 تكرار تام** — يُضرب في
    الأولوية في ``rank_ideas``. بلا معروف، أو فكرة بلا
    عنوان، يرجع 1.0 (الخطر لا يُقاس فيُترك للأوراكل)؛
    والفكرة نفسها (نفس ``video_id``) لا تُحسب ضد نفسها.
    مدخل غير قاموس → ``ValueError`` عربي.
    """
    if not isinstance(idea, dict):
        raise ValueError("الفكرة يجب أن تكون قاموسًا فيه عنوان.")
    if not known:
        return 1.0
    if not _text_of(idea.get("title")):
        return 1.0
    worst = 0.0
    for entry in known:
        if isinstance(entry, str):
            other = {"title": entry}
        elif isinstance(entry, dict):
            other = entry
        else:
            continue
        if other is idea:
            continue
        own_id = _text_of(idea.get("video_id"))
        if own_id and own_id == _text_of(other.get("video_id")):
            continue
        worst = max(worst, _duplicate_similarity(idea, other))
    return round(max(0.0, min(1.0, 1.0 - worst)), 4)


# ─── 4.8: فجوة التغطية ───

def assess_coverage(idea):
    """قيّم تغطية فحص فكرة/فيديو (4.8) — فجوة لا تغطية.

    طرق الفحص تُقرأ من ``coverage_methods``/
    ``check_methods``/``checks``/``verified_by`` إن وُجدت؛
    وإلا تُستنتج: درجة وسبب مقاسان = طريقة ``scout``
    (آلي)، و``visual_verified`` = ``visual``،
    و``human_verified`` = ``human``. طريقة واحدة فقط
    (أو بلا طرق) → ``coverage_gap=True`` مع سبب عربي؛
    وطريقتان على الأقل → فحص مكتمل (``coverage_gap=False``).
    ترجع قاموسًا {methods, coverage_gap,
    coverage_gap_reason}.
    """
    if not isinstance(idea, dict):
        raise ValueError("الفكرة يجب أن تكون قاموسًا فيه عنوان.")
    methods = []
    for field in ("coverage_methods", "check_methods", "checks",
                  "verified_by"):
        value = idea.get(field)
        if isinstance(value, (list, tuple)):
            for method in value:
                if isinstance(method, str) and method.strip() \
                        and method.strip() not in methods:
                    methods.append(method.strip())
    if not methods:
        if _safe_factor(idea.get("score")) is not None \
                or _text_of(idea.get("reason")):
            methods.append("scout")
        if idea.get("visual_verified"):
            methods.append("visual")
        if idea.get("human_verified"):
            methods.append("human")
    gap = len(methods) < 2
    if not gap:
        reason = None
    elif methods:
        reason = ("فحص بطريقة واحدة فقط (%s) — يُسجَّل كفجوة "
                  "تغطية لا كفحص مكتمل؛ يلزم تحقق ثانٍ "
                  "(بصري/بشري)." % ", ".join(methods))
    else:
        reason = ("بلا أي طريقة فحص مسجَّلة — فجوة تغطية، "
                  "لا فحص مكتمل.")
    return {"methods": methods, "coverage_gap": gap,
            "coverage_gap_reason": reason}


def coverage_gap(idea):
    """هل فحص الفكرة فجوة تغطية (طريقة واحدة فقط)؟ (4.8)"""
    return assess_coverage(idea)["coverage_gap"]


# ─── ترتيب الإلحاح: أولوية فعالة بلا موقوف ولا مرفوض ───

def rank_ideas(ideas, known=None):
    """رتّب الأفكار بالأولوية الفعالة (4.7 + 4.8).

    الأولوية الفعالة = ``priority_score`` ×
    ``duplicate_risk`` (مضاعف التكرار قبل الجهد)؛
    والمستبعدة من الترتيب: بلا أوراكل نجاح، والموقوفة
    (``parked``)، والمقتولة بالدحض (``refuted``)،
    والمستبعدة من المقيّم. الترتيب تنازلي بالأولوية
    الفعالة، والتعادل يحفظ الترتيب الأصلي (فرز مستقر
    حتمي). كل فكرة مرتَّبة ترجع نسخة بحقول ``priority``
    و``duplicate_multiplier`` و``effective_priority``
    و``coverage_gap`` (+ ``coverage_methods`` و
    ``coverage_gap_reason``). ``known``: مجموعة المقارنة
    للتكرار — افتراضيًا بقية الأفكار المرشحة نفسها.
    مدخل غير قائمة → ``ValueError`` عربي.
    """
    if not isinstance(ideas, (list, tuple)):
        raise ValueError("قائمة الأفكار يجب أن تكون قائمة.")
    schedulable, _rejected = filter_schedulable(ideas)
    ranked = []
    for index, idea in enumerate(schedulable):
        if is_parked(idea) or is_refuted(idea):
            continue
        if idea.get("status") == trend_scout.STATUS_EXCLUDED:
            continue
        if known is None:
            others = [other for j, other in enumerate(schedulable)
                      if j != index]
        else:
            others = [entry for entry in known if entry is not idea]
        multiplier = duplicate_risk(idea, others)
        priority = priority_score(idea)
        coverage = assess_coverage(idea)
        entry = dict(idea)
        entry["priority"] = priority
        entry["duplicate_multiplier"] = multiplier
        entry["effective_priority"] = round(priority * multiplier, 4)
        entry["coverage_gap"] = coverage["coverage_gap"]
        entry["coverage_methods"] = coverage["methods"]
        entry["coverage_gap_reason"] = coverage["coverage_gap_reason"]
        ranked.append((index, entry))
    ranked.sort(key=lambda pair: (-pair[1]["effective_priority"],
                                  pair[0]))
    return [entry for _index, entry in ranked]


def run_radar(fetcher=None, now=None, keywords=None, top_n=TOP_CANDIDATES,
              seen_path=None, max_results=50):
    """شغّل الرادار اليومي: بحث واحد + تقييم + إزالة تكرار + 10 مرشحين.

    ``fetcher``: دالة ``(query, published_after, max_results)``
    ترجع قائمة فيديوهات بصيغة المقيّم — الافتراضي
    ``default_fetcher`` (عميل MCP القائم)؛ وتُحقن دالة
    وهمية في الاختبارات فلا شبكة. ``seen_path``: ملف
    المشاهدات (None = الافتراضي؛ و``False`` = بلا قائمة
    مشاهدات). ``top_n``: عدد المرشحين.

    ترجع قاموسًا: المرشحون (بالمشاهدات والتاريخ) +
    أفكار القصص + إحصاءات الجلب والتكرار + تكلفة الحصة +
    نتيجة المقيّم الكاملة. كل مرشح يحمل ``priority``
    (صيغة 4.7) و``duplicate_multiplier`` (4.8 ضد بقية
    مرشحي التشغيل) و``coverage_gap`` (4.8: المقيّم الآلي
    وحده = فجوة تغطية) و``has_oracle``؛ والأفكار مرتبة
    بالأولوية الفعالة عبر ``rank_ideas`` (بلا موقوف ولا
    بلا أوراكل) مع عدد المرفوضين بلا أوراكل في
    ``rejected_without_oracle``. ترتيب المرشحين نفسه
    ترتيب المقيّم بالدرجة (بلا تغيير) — الأولوية حقل
    مضاف لا إعادة ترتيب للمرشحين. بحث بلا نتائج جديدة →
    ``ValueError`` عربي.
    """
    if isinstance(top_n, bool) or not isinstance(top_n, int) or top_n < 1:
        raise ValueError("عدد المرشحين يجب أن يكون عددًا صحيحًا موجبًا.")
    query = build_search_query(keywords)
    published_after = _iso_z(window_start(now))
    fetch = fetcher or default_fetcher
    fetched = fetch(query, published_after, max_results)
    if not isinstance(fetched, (list, tuple)):
        raise TrendRadarError(
            "الجالب أعاد صيغة غير متوقعة — كان يفترض قائمة فيديوهات.")
    unique, duplicates = deduplicate_videos(list(fetched))
    seen = None
    known = 0
    if seen_path is not False:
        seen = load_seen(seen_path)
        unique, known = filter_new(unique, seen)
    if not unique:
        raise ValueError(
            "لم يعثر بحث اليوم على فيديوهات جديدة — لا مرشحين لهذا التشغيل.")
    result = trend_scout.scout_trends(unique, top_n=top_n)
    by_url = {}
    for video in unique:
        by_url.setdefault(_text_of(video.get("url")), video)
        by_url.setdefault(_text_of(video.get("title")), video)
    candidates = []
    for entry in result["candidates"][:top_n]:
        source = (by_url.get(entry["url"])
                  or by_url.get(entry["title"]) or {})
        candidates.append({
            **entry,
            "video_id": source.get("video_id"),
            "published_at": source.get("published_at"),
        })
    # 4.7/4.8: أولوية + مضاعف تكرار + فجوة تغطية لكل مرشح —
    # حقل مضاف بجانب score، وترتيب المقيّم نفسه لا يتغير.
    for index, entry in enumerate(candidates):
        others = [other for j, other in enumerate(candidates)
                  if j != index]
        coverage = assess_coverage(entry)
        entry["priority"] = priority_score(entry)
        entry["duplicate_multiplier"] = duplicate_risk(entry, others)
        entry["coverage_gap"] = coverage["coverage_gap"]
        entry["coverage_methods"] = coverage["methods"]
        entry["coverage_gap_reason"] = coverage["coverage_gap_reason"]
        entry["has_oracle"] = has_success_oracle(entry)
    story_ideas = filter_story_ideas(candidates)
    schedulable, rejected = filter_schedulable(story_ideas)
    ideas = rank_ideas(schedulable)
    if seen is not None:
        for video in unique:
            seen.add(_video_key(video))
        save_seen(seen, seen_path)
    return {
        "candidates": candidates,
        "ideas": ideas,
        "rejected_without_oracle": len(rejected),
        "total": len(candidates),
        "ideas_total": len(ideas),
        "fetched": len(fetched),
        "duplicates_removed": duplicates,
        "already_seen": known,
        "new_count": len(unique),
        "window_hours": WINDOW_HOURS,
        "published_after": published_after,
        "keywords": list(keywords) if keywords is not None
                    else list(SEARCH_KEYWORDS),
        "query": query,
        "quota": quota_info(),
        "scout": result,
    }


def to_json(result):
    """سلسل نتيجة ``run_radar`` إلى JSON عربي (بلا ASCII هارب)."""
    if not isinstance(result, dict):
        raise ValueError("نتيجة الرادار يجب أن تكون قاموسًا من run_radar.")
    return json.dumps(result, ensure_ascii=False, indent=2,
                      default=str, allow_nan=False) + "\n"


def format_report(result):
    """نسّق نتيجة ``run_radar`` تقريرًا عربيًا.

    يحوي دائمًا: قائمة المرشحين بالمشاهدات والتاريخ، وأفكار
    القصص، وتكلفة البحث بالوحدات، وتنبيهًا أن الأفكار اقتراحات
    لا كتابة قصة ولا نشر.
    """
    if not isinstance(result, dict):
        raise ValueError("نتيجة الرادار يجب أن تكون قاموسًا من run_radar.")
    for key in ("candidates", "ideas", "quota", "fetched"):
        if key not in result:
            raise ValueError(f"نتيجة الرادار ناقصة — ينقصها «{key}».")
    quota = result["quota"]
    lines = ["رادار ترندات يوتيوب اليومي — مرشحون لطابور القصص",
             "=============================================",
             f"البحث: «{result.get('query', '')}» — نافذة "
             f"{result.get('window_hours', WINDOW_HOURS)} ساعة "
             f"(من {result.get('published_after', '')})",
             f"تكلفة البحث: {quota['units_per_run']} وحدة "
             f"({quota['searches_per_run']} بحث × "
             f"{quota['search_units']} وحدة) من حصة "
             f"{quota['daily_quota_units']:,} وحدة/يوم "
             f"({quota['run_share_percent']}% من الحصة اليومية)",
             f"جُلب {result['fetched']} فيديوًا — أُزيل "
             f"{result.get('duplicates_removed', 0)} مكررًا و"
             f"{result.get('already_seen', 0)} سبق عرضه.",
             ""]
    candidates = result["candidates"]
    if not candidates:
        lines.append("لا مرشحين — القائمة فارغة.")
    for i, entry in enumerate(candidates, 1):
        views = entry.get("views")
        views_text = f"{views:,}" if type(views) in (int, float) \
            else "غير مقاس"
        published = entry.get("published_at") or "غير معروف"
        lines.append(f"{i}. «{entry['title']}» — {entry['channel']}")
        lines.append(f"   المشاهدات: {views_text} | التاريخ: {published} | "
                     f"النمط: {entry['pattern']} | الحالة: {entry['status']} | "
                     f"الدرجة: {entry['score']:.1f}/100")
        if entry.get("priority") is not None:
            lines.append(
                f"   الأولوية: {entry['priority']:.3f} "
                f"(× تكرار {entry.get('duplicate_multiplier', 1.0):.2f})")
        if entry.get("coverage_gap"):
            lines.append("   فجوة تغطية: فحص آلي فقط — بلا تحقق ثانٍ.")
        lines.append(f"   {entry['reason']}")
        if entry.get("url"):
            lines.append(f"   المصدر: {entry['url']}")
    lines.append("")
    lines.append(f"أفكار قصص لخط Top Shorts ({len(result['ideas'])}):")
    if not result["ideas"]:
        lines.append("لا أفكار قصص في هذه القائمة.")
    for i, entry in enumerate(result["ideas"], 1):
        line = f"{i}. «{entry['title']}» — {entry['score']:.1f}/100"
        if entry.get("effective_priority") is not None:
            line += (f" | أولوية فعالة: "
                     f"{entry['effective_priority']:.3f}")
        lines.append(line)
    lines.append("")
    lines.append("تنبيه: الأفكار اقتراحات فقط — بلا كتابة قصة آلية وبلا نشر.")
    lines.append(trend_scout.DISCLAIMER)
    return "\n".join(lines)


if __name__ == "__main__":
    print("رادار ترندات يوتيوب — شغّله عبر أمر trend-radar (يربطه T9).",
          file=sys.stderr)
    print("تكلفة التشغيل الواحد: %d وحدة (بحث واحد × %d) من حصة %d وحدة/يوم."
          % (quota_info()["units_per_run"], SEARCH_QUOTA_UNITS,
             DAILY_QUOTA_UNITS), file=sys.stderr)
    sys.exit(2)
