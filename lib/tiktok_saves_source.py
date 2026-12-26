#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""مصدر قياس حفظ (saves) تيك توك ثابت — بلا تجاوز كابتشا.

البند 7 من جولة تحسينات 26 ديسمبر 2026. قياس الحفظ
معلّق لأن كابتشا تيك توك منعت قراءة الفيديوهات أحيانًا،
ومحفز الحفظ في الكابشن يحتاج رقمًا ثابت المصدر يُقاس
عليه. أفضل مصدر مشروع، بترتيب الأفضلية:

1. أرقام حساب صاحب القناة حيث تسمح المنصة
   (``account_reader`` محقون: قراءة تحليلات/استوديو
   رسمية بجلسته هو) — الوحيد الذي يعطي حفظ فيديو
   منفرد بدقة. الوحدة لا تسجّل دخولًا ولا تحمل كوكيز؛
   القارئ المحقون مسؤولية مستدعيه المشروعة.
2. القراءة العامة للملف بلا دخول حيث تسمح المنصة:
   طلب واحد لصفحة ``tiktok.com/@handle`` العامة وتحليل
   ``collectCount`` من إحصاءات الملف المضمّنة نفسها
   (كما نجح صباح 26 ديسمبر 2026 في metrics_fallback).

حدود صريحة (لا تُخفى عند الاستعمال):

- حفظ الملف العام رقم إجمالي كما تعرضه المنصة في
  إحصاءات الملف، لا حفظ فيديو منفرد — لا يُنسب لفيديو
  ولا يُطرح منه رقم قديم لاستنتاج حفظ جديد إلا بسجل
  قياسات مؤرخة من المصدر نفسه.
- كابتشا/حظر (401/403/429 أو علامات تحقق) = «غير
  متاح» بالسبب فورًا: طلب واحد، لا تجاوز كابتشا، لا
  كوكيز/جلسة، لا إعادة طرق.
- غياب حقل الحفظ أو قيمة مختصرة (1.2K) أو غير عددية
  = «غير متاح» — لا صفر ولا رقم مخترع ولا تحويل تخميني.
- صفر مقروء صراحة من المصدر قيمة حقيقية تُعرض كما هي؛
  الفرق بينه وبين الغياب هو جوهر هذا المصدر.

النتيجة بشكل ``metrics_fallback`` نفسه:
{available, source, saves, reason|unavailable, limits_ar}
فتندمج في لوحة الأرقام بلا ترجمة. التوصيل الفعلي
(26 ديسمبر 2026، جولة «كلها» بند 1):
``metrics_fallback.tiktok_public_metrics`` (ومنها
``fallback_report`` بمنفذ ``tiktok_account_reader``)
تستدعي ``read_tiktok_saves`` مصدرَ حفظ وحيدًا — حُذف
قراءة ``collectCount`` المباشرة من إحصاءات الملف في
metrics_fallback فلا مصدران متنافسان، والطلب العام
واحد مشترك بين الإحصاءات والحفظ (fetcher مكاش)،
وكابتشا/غياب = «غير متاح» بلا صفر في قسم تيك توك
ولوحة الأرقام.
"""
import re
import urllib.error
import urllib.request

UNAVAILABLE = "غير متاح"

_HANDLE_RE = re.compile(r"^[A-Za-z0-9._]{2,24}$")
_INT_RE = re.compile(r"^\d+$")
_CAPTCHA_MARKERS = ("captcha", "verify to continue",
                    "unusual traffic", "are you a robot")

_LIMITS_AR = (
    "حفظ الملف العام إجمالي كما تعرضه المنصة لا حفظ "
    "فيديو منفرد؛ حفظ الفيديو الدقيق من أرقام الحساب "
    "حيث تسمح المنصة فقط؛ كابتشا/غياب = غير متاح بلا "
    "تجاوز ولا صفر مخترع")


class TiktokSavesSourceError(Exception):
    """خطأ مصدر حفظ تيك توك (رسالته عربية)."""


def _unavailable(reason, **extra):
    result = {"available": False, "source": "tiktok_saves",
              "saves": None,
              "reason": "%s: %s" % (UNAVAILABLE, reason),
              "unavailable": {
                  "saves": "%s: %s" % (UNAVAILABLE, reason)},
              "limits_ar": _LIMITS_AR}
    result.update(extra)
    return result


def _saves_value(value):
    """عدد حفظ صريح فقط — المختصر/المنطقي غير متاح."""
    if type(value) is int:
        return value if value >= 0 else None
    text = str(value or "").strip().replace(",", "")
    return int(text) if _INT_RE.match(text) else None


def _from_account_reader(reader, handle):
    """أرقام الحساب المحقونة — أو None للرجوع للعام.

    القارئ يرجع قاموسًا فيه saves/collectCount (واختياريًا
    captcha: True). استثناء أو كابتشا = «غير متاح» نهائي
    بلا رجوع صامت لمصدر أضعف يُخفي الحظر؛ قاموس بلا حقل
    حفظ = غير متاح أيضًا (لا صفر). الرجوع للعام فقط إن
    رجع القارئ None صراحة (لا بيانات حساب متاحة أصلًا).
    """
    try:
        data = reader(handle)
    except Exception as exc:
        return _unavailable(
            "تعذرت قراءة أرقام حساب تيك توك (%s): %s"
            % (type(exc).__name__, exc),
            source="tiktok_account")
    if data is None:
        return None
    if not isinstance(data, dict):
        return _unavailable(
            "قارئ أرقام الحساب لم يرجع قاموسًا",
            source="tiktok_account")
    if data.get("captcha") is True:
        return _unavailable(
            "كابتشا/تحقق عند قراءة أرقام الحساب — لا "
            "تجاوز؛ القياس غير متاح الآن",
            source="tiktok_account")
    raw = data.get("saves", data.get("collectCount"))
    saves = _saves_value(raw)
    if saves is None:
        return _unavailable(
            "حقل الحفظ غائب أو غير صريح في أرقام الحساب "
            "— لا صفر يُخترع",
            source="tiktok_account")
    return {"available": True, "source": "tiktok_account",
            "handle": "@" + handle, "saves": saves,
            "unavailable": {}, "limits_ar": _LIMITS_AR}


def _default_fetcher(url):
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
        raise TiktokSavesSourceError(
            "تعذر طلب صفحة تيك توك العامة: %s"
            % type(exc).__name__)


def _profile_collect_count(html):
    """collectCount من كتلة stats الملف وحدها، أو None.

    القصر على كتلة الإحصاءات الأولى يمنع التقاط حفظ
    فيديو منفرد من جسم الصفحة ونسبته للملف كله.
    """
    match = re.search(r'"stats"\s*:\s*\{([^{}]*)\}', html or "")
    if not match:
        return None
    found = re.search(r'"collectCount"\s*:\s*(\d+)',
                      match.group(1))
    return int(found.group(1)) if found else None


def read_tiktok_saves(handle, fetcher=None,
                      account_reader=None):
    """اقرأ حفظ تيك توك من أفضل مصدر مشروع — أو غير متاح.

    account_reader محقون أولًا إن أُعطي (أرقام حسابه حيث
    تسمح المنصة)، وإلا قراءة الملف العام بطلب واحد
    (fetcher محقون للاختبار: fetcher(url) ← (حالة، HTML)).
    كابتشا/حظر/غياب الحقل = «غير متاح» بالسبب، بلا
    تجاوز وبلا إعادة محاولة وبلا صفر مخترع.
    """
    name = str(handle or "").strip().lstrip("@")
    if not _HANDLE_RE.match(name):
        return _unavailable("اسم حساب غير صالح: %r" % handle)
    if account_reader is not None:
        result = _from_account_reader(account_reader, name)
        if result is not None:
            return result
    url = "https://www.tiktok.com/@%s" % name
    fetch = fetcher or _default_fetcher
    try:
        status, html = fetch(url)
    except Exception as exc:
        return _unavailable(str(exc),
                            source="tiktok_public_profile")
    html = html or ""
    lowered = html.lower()
    if status in (401, 403, 429) or any(
            marker in lowered for marker in _CAPTCHA_MARKERS):
        return _unavailable(
            "كابتشا/حظر من المنصة (حالة %s) — لا تجاوز "
            "ولا إعادة طرق؛ قياس الحفظ غير متاح الآن"
            % status,
            source="tiktok_public_profile")
    if status != 200:
        return _unavailable(
            "صفحة الملف العامة ردت بحالة %s" % status,
            source="tiktok_public_profile")
    saves = _profile_collect_count(html)
    if saves is None:
        return _unavailable(
            "حقل الحفظ (collectCount) غائب من إحصاءات "
            "الملف العامة — لا صفر يُخترع",
            source="tiktok_public_profile")
    return {"available": True,
            "source": "tiktok_public_profile",
            "handle": "@" + name, "url": url,
            "saves": saves, "unavailable": {},
            "limits_ar": _LIMITS_AR}
