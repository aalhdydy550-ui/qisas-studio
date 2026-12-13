#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""محاكاة مسارات النشر الحية — اختبار بلا منصات حقيقية.

طبقة محاكاة لاستجابات فيسبوك/يوتيوب/تيك توك تتيح اختبار
سلوك خط النشر أمام كل حالة معروفة من التشغيل الفعلي:

- ``success``: نشر مؤكد بمعرّف ورابط.
- ``rejected``: رفض منصة (سياسة/محتوى) — فشل صريح.
- ``captcha``: تحقق بشري — توقف يحتاج إنسانًا، بلا إعادة.
- ``text_limit``: تجاوز حد نص المنصة — فشل مع الحد الفعلي.
- ``session_expired``: جلسة منتهية — توقف يحتاج تسجيل دخول.
- ``unknown``: نتيجة غير مؤكدة (انقطاع بعد الإرسال) — لا
  ادعاء نجاح ولا إعادة نشر حتى التحقق، منعًا للمزدوج.

قواعد خط النشر المثبتة بالاختبارات:

1. مفتاح عدم تكرار (idempotency) لكل منصة: إعادة التشغيل
   بنفس المفتاح بعد نجاح مؤكد تُتخطى بلا استدعاء ثانٍ.
2. النتيجة غير المؤكدة تُسجَّل ``unconfirmed`` ولا تُحسب
   نجاحًا، وإعادة المحاولة محجوبة حتى تحقق خارجي.
3. الكابتشا والجلسة المنتهية حالتان بشريتان: لا إعادة
   تلقائية ولا حل آلي للكابتشا.
4. فحص حد النص قبل الإرسال: نص فوق حد المنصة يفشل محليًا
   بلا أي استدعاء.
"""
import hashlib

PLATFORMS = ("facebook", "youtube", "tiktok")
# حدود نص عملية من التشغيل الفعلي: facebook-cli يحدّ النص
# بـ1024 حرفًا، عنوان يوتيوب 100، كابشن تيك توك 2200.
TEXT_LIMITS = {"facebook": 1024, "youtube": 100, "tiktok": 2200}
OUTCOMES = ("success", "rejected", "captcha", "text_limit",
            "session_expired", "unknown")

_HUMAN_BLOCK = {
    "captcha": "تحقق بشري (كابتشا) — يحتاج تدخل المستخدم، "
               "لا إعادة تلقائية",
    "session_expired": "جلسة منتهية — يحتاج تسجيل دخول "
                       "المستخدم، لا إعادة تلقائية",
}


class PublishSimError(ValueError):
    """خطأ عربي واضح في مدخلات المحاكاة."""


def idempotency_key(platform, title, video_ref):
    """مفتاح ثابت لنفس المحتوى على نفس المنصة."""
    raw = "%s\n%s\n%s" % (platform, title.strip(), video_ref)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]


class SimulatedPlatform:
    """منصة محاكاة تستهلك سيناريو نتائج بالترتيب."""

    def __init__(self, platform, script):
        if platform not in PLATFORMS:
            raise PublishSimError("منصة غير معروفة: %s" % platform)
        script = list(script or [])
        bad = [s for s in script if s not in OUTCOMES]
        if bad:
            raise PublishSimError("نتائج محاكاة غير معروفة: %s"
                                  % ", ".join(bad))
        self.platform = platform
        self.script = script
        self.calls = 0

    def publish(self, payload):
        self.calls += 1
        outcome = self.script.pop(0) if self.script else "success"
        if outcome == "success":
            pid = "sim-%s-%d" % (self.platform, self.calls)
            return {"outcome": outcome, "post_id": pid,
                    "url": "https://example.invalid/%s/%s"
                           % (self.platform, pid)}
        return {"outcome": outcome}


def run_publish(payload, platforms, store=None):
    """تشغيل نشر محاكى على منصات بمخزن عدم تكرار مشترك.

    ``payload``: {title, text, video_ref}. ``platforms``:
    قاموس اسم←SimulatedPlatform. ``store``: قاموس حالة
    يبقى بين التشغيلات (مفتاح←نتيجة) — إعادة التشغيل
    بنفس المخزن تثبت منع المزدوج. يرجع تقريرًا لكل منصة
    بحالة صريحة؛ النجاح لا يُدّعى إلا بتأكيد المنصة.
    """
    store = {} if store is None else store
    title = str(payload.get("title") or "").strip()
    text = str(payload.get("text") or "")
    video_ref = str(payload.get("video_ref") or "")
    if not title or not video_ref:
        raise PublishSimError("النشر يحتاج عنوانًا ومرجع فيديو")
    results = {}
    for name, platform in platforms.items():
        key = idempotency_key(name, title, video_ref)
        prior = store.get(key)
        if prior and prior["status"] == "published":
            results[name] = {"status": "skipped_duplicate",
                             "post_id": prior["post_id"],
                             "note": "منشور مؤكد سابقًا بنفس "
                                     "المفتاح — بلا استدعاء ثانٍ"}
            continue
        if prior and prior["status"] == "unconfirmed":
            results[name] = {"status": "needs_verify",
                             "note": "نتيجة سابقة غير مؤكدة — "
                                     "تحقق من المنصة قبل أي "
                                     "إعادة نشر"}
            continue
        limit = TEXT_LIMITS[name]
        checked = text if name != "youtube" else title
        if len(checked) > limit:
            results[name] = {"status": "failed",
                             "reason": "text_limit",
                             "note": "النص %d حرفًا فوق حد %s "
                                     "(%d) — قُصّر قبل الإرسال"
                                     % (len(checked), name, limit)}
            continue
        resp = platform.publish(payload)
        outcome = resp["outcome"]
        if outcome == "success":
            store[key] = {"status": "published",
                          "post_id": resp["post_id"]}
            results[name] = {"status": "published",
                             "post_id": resp["post_id"],
                             "url": resp["url"]}
        elif outcome == "unknown":
            store[key] = {"status": "unconfirmed"}
            results[name] = {"status": "unconfirmed",
                             "note": "أُرسل ولم يتأكد — لا يُحسب "
                                     "نجاحًا ولا يُعاد حتى التحقق"}
        elif outcome in _HUMAN_BLOCK:
            results[name] = {"status": "blocked_human",
                             "reason": outcome,
                             "note": _HUMAN_BLOCK[outcome]}
        elif outcome == "text_limit":
            results[name] = {"status": "failed",
                             "reason": outcome,
                             "note": "رفضت المنصة النص لتجاوز "
                                     "حدها (%d حرفًا)" % limit}
        else:  # rejected
            results[name] = {"status": "failed",
                             "reason": outcome,
                             "note": "رفضت المنصة النشر — فشل "
                                     "صريح بلا إعادة تلقائية"}
    published = [n for n, r in results.items()
                 if r["status"] == "published"]
    return {"results": results, "published": published,
            "all_published": len(published) == len(platforms)}
