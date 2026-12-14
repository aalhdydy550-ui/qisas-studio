#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""موجّه النماذج — دالة `generate()` واحدة فوق المحركات القائمة.

جولة Ibrahim (v0.1.67) — المرحلة 2 (T2).

الطبقة الوحيدة التي تستدعي النماذج في خط الروايات:
اختيار المزود + الميزانية اليومية + التوقف عند 429 +
المحاسبة لكل مهمة + مخطط الميزانية قبل التنفيذ. هي لا
تفتح أي اتصال شبكة بنفسها إطلاقًا — الإرسال عبر
`Driver.send` من `lib/model_driver.py` فقط، والاختيار
عبر سجل المحركات وتوجيه `lib/omniroute_client.py`
(قراءة فقط).

جدول الميزانيات المعلَن الوحيد — `provider_budgets()`:
هذا هو الموضع الوحيد الذي تُعلَن فيه الحدود اليومية
لخط الروايات؛ ولا جدول مكرر في أي موضع آخر. حدود
`llm_state.DEFAULT_LIMITS` النوافذ المنزلقة (RPM/RPD)
ملك `llm_state` ولا تُنسخ هنا — هذه الوحدة تقرأ
عدادات `llm_state` اليومية وتقارنها بجدولها، وتستدعي
`can_call`/`cooling_down`/`usage_fractions` كحارس
إضافي قبل كل محاولة:

- Gemini ‏flash-preview: ‏20 طلبًا/يوم (إعادة الضبط
  ~10:00 بتوقيت القاهرة).
- gemini-3.5-flash-lite: ~500 طلبًا/يوم (إعادة الضبط
  ~10:00 بتوقيت القاهرة — افتراض موثّق: الخطة لم تحدد
  وقت إعادة ضبط Lite صراحةً، وهو على حساب Gemini نفسه).
- Nemotron عبر OpenRouter: ‏50 طلبًا/يوم (إعادة الضبط
  ~02:00 بتوقيت القاهرة).

معرّف نموذج Lite يؤخذ من ثابت `omniroute_client`
(`GEMINI_LITE_DEFAULT_MODEL` — وهو حاليًا
`gemini-3.1-flash-lite` في الشجرة، بينما تسميه الخطة
`gemini-3.5-flash-lite`)؛ فالميزانية (500/يوم) مربوطة
بمفتاح المزود `gemini-lite` لا بسلسلة معرّف مكتوبة هنا،
فلا ينكسر التوجيه إن تغيّر معرّف Lite في الشجرة.

قاعدة التوجيه (مباشر أولًا): Gemini المباشر أولًا
دائمًا؛ والبديل (Nemotron، ثم Lite) فقط عند فشل حقيقي
موثّق (5xx/عطل مزود أو غياب المحرك حسب فحص الصحة)
مع تسجيل السبب؛ وعدم القفز الاستباقي للبديل لأنه
يستهلك حصته المجانية.

التوفيق الملزم عند 429 (§1.1 من خطة الجولة — لا يُغيَّر):
عند 429 يُسجَّل ويُبرَّد المزود وتتوقف المهمة بخطأ عربي
يذكر وقت إعادة الضبط، **ولا يُجرَّب مزود آخر للمهمة
نفسها**. تبديل المزود عند 429 تحايل على الحدود وهو
محظور بالقاعدة الدائمة. ونفاد ميزانية المزود المباشر
قبل أي محاولة يُعامل مثل 429 تمامًا (توقف بلا تجاوز)؛
أما داخل سلسلة التجاوز بعد 5xx موثّق فيُتخطّى المرشح
النافد وتُجرَّب التالية — لأن التجاوز دُخل أصلًا بفشل
حقيقي موثّق. وعند 5xx/عطل مزود يُجرَّب التالي في
الترتيب المصرَّح مع تسجيل السبب في سجل الاستدعاءات.

التنسيق التكيفي (نمط AlphaCLI 4.2 — جولة أنماط AlphaCLI):
كل موجة تنفيذ تسجّل إحصاءات نتائج لكل مزود في سجل
المكالمات (`outcome_stats()` — آخر 10 محاولات فعلية
لكل مزود، والتخطيات لا تُحسب)، ويعيد `choose()` /
`generate()` ترتيب المرشحين بمعدل النجاح الحديث:
الأعلى نجاحًا أولًا، وبلا أدلة يُعامل كمعدل محايد
(0.5) فيُرقَّى فوق المعروف فشله ويُخفَّض تحت المعروف
نجاحه، والتعادل يُحسم بترتيب التوجيه المصرَّح.
الترتيب ترتيب فقط: لا إعادة محاولة ولا تجاوز 429 —
فعند 429 يتوقف المزود المُحاوَل بلا مزود ثانٍ أيًا كان
موضعه في الترتيب، ونفاد ميزانية المزود المباشر قبل
أي محاولة يوقف المهمة كما كان (بلا تجاوز) حتى لو
أُخّر ترتيبه التكيفي.

حوكمة الميزانيات (نمط 4.12): «صفر يعني غير مضبوط
لا صفر مسموح» — ميزانية يومية 0 (أو بلا قيمة) تعني
بلا حدّ: المتبقي None (غير محدود) و`can_run` صحيح،
فلا حظر صامت. وحارس الإيقاف `should_stop()` يمنع
عند استنفاد ميزانية المزود الحاكم أو تهدئته، وعند
سلسلة فشل (3 محاولات فاشلة متتالية للمهمة نفسها)،
وعند تكرار الإجراء نفسه (3 مرات متتالية — يمرّره
المتصل صراحةً عبر `action`؛ و`generate()` لا يمرره
لأن اسم المهمة يتكرر مشروعًا بين الفصول)، ويرفض
الإجراء الذي لا يغطي مكسبه المتوقع تكلفته — مع رفع
الحد (ضعف التكلفة) قرب نهاية الميزانية (المتبقي ≤
20% من الحد اليومي أو ≤ طلبين). ويُستخدم في
`generate()` (قبل أي محاولة) وفي `plan_budget()`
(حقول `should_stop` / `stop_reason` / `stop_cause`).

ملاحظة عن `failover_driver` في `model_driver`: قاعدته
العامة تعيد None عند 5xx (قاعدة التعامل `retry`)، لكن
عقد هذه الوحدة (§1.1) يصرّح بتجربة التالي بعد 5xx
موثّق — فهذه الوحدة تنفّذ تجاوزها المرتب بنفسها ولا
تستدعي `failover_driver`.

قائمة مواضع خط الروايات الموجّهة — فارغة:
تدقيق T0 (تقرير البوابة §2) أثبت أنه لا توجد وحدة
روايات في الشجرة إطلاقًا (`ls lib/ | grep -i novel`
فارغ؛ خط الروايات يُكتب خارج الشجرة عبر وكيل
Gemini/OpenRouter). فلا موضع استدعاء داخل الشجرة
يُوجَّه — `ROUTED_NOVEL_CALL_SITES` فارغة لهذا السبب،
بلا توجيه صوري. والمواضع الحية داخل الشجرة
(`prompt_expand.py:181` و`inbox_triage.py:45/90/127`)
ليست خط روايات فتُترك كما هي وتُسرد في
`UNROUTED_CALL_SITES` («غير موجّهة بعد»).

وسيط الصحة: مستوى التحكم (الاختيار عبر `health()` /
`driver_health_all()`) منفصل عن مسار البيانات (الإرسال
عبر `Driver.send`)؛ و`health()` لا ترمي أبدًا ولا تفتح
اتصالًا ثقيلًا.

المحاسبة: كل محاولة تُسجَّل عبر
`llm_state.record_attempt` (بمفتاح المزود = معرّف
النموذج، ليتطابق مع حدود `llm_state` وعداداته) + قيد
في سجل استدعاءات الوحدة (`call_log()`) فيه المهمة
والمزود والنموذج وناجح/نوع الخطأ والرموز عند توفرها.
المحركات ترجع نصًا فقط بلا عدّ رموز، فالرموز المقيّدة
تقديرية (طول النص ÷ 4) وموسومة `tokens_estimated`
صراحةً — لا تُعرض على أنها عدّ فعلي من المزوّد.

الحتمية: الاختيار دالة حتمية من (المدخلات + حالة
`llm_state` + صحة المحركات + سجل المكالمات) — بلا عشوائية
وبلا اعتماد على وقت إلا عبر معامل `now` القابل للحقن في الاختبارات.

جولة FCC (v0.1.67) — أنماط مسح free-claude-code §6.13، من الصفر:
- قائمة رجوع مرتبة `FALLBACK_CHAIN` بمدخلات {provider,
  effort, key_ref} — ‏effort‏ مسجَّل لا مفروض (Lite ‏low‏
  لأنه يكتب مسودات قصيرة؛ Gemini/Nemotron ‏standard‏)؛ و‏key_ref‏
  «provider:1» تدقيق فقط (مفتاح واحد لكل مزود — بلا مفتاح
  ثانٍ وبلا تدوير)؛ و‏ROUTE_ORDER‏ يُشتق منها (توافق رجعي).
- تصنيف أعطال قانوني عام `classify_failure()` — نوع الخطأ
  وإجراؤه (إيقاف/تجاوز) ورسالته العربية؛ و‏generate()‎‏
  يستخدمه بدل فحص العضوية المباشر في رموز التوقف.
- سياسة قبول `admit()` + سجل سعة `admission_ledger()` —
  تُربط في `generate_for_tier()` فقط، و‏generate()‎‏ القديم
  بلا مساس.
- `usage_summary()` يضيف `tokens_estimated_today` لكل مزود
  من `llm_state.provider_status(...)[tpd_tokens]` — تقديري
  وموسوم كذلك صراحةً.
- استئناف البث المقطوع `continue_text()` عبر `generate()`
  مع قيد `continuation=True` وسبب «استئناف بعد انقطاع».
- تجاوزات نموذج لكل طبقة `WRITING_TIERS` + ‏`generate_for_tier()`‏.
قاعدة الإيقاف الملزم عند 429 لكل مزود لا تُضعف بأي شكل:
لا تجاوز لمزود آخر عند 429، ولا تبديل مفاتيح للالتفاف.

تخفيض المعلمات (دمج `call_with_downgrade` من
`lib/route_fallback.py` — 2026-12-14): داخل `generate()`
نفسها، عند رفض المزود صراحةً معلمة `temperature`
(نموذج لا يدعمها) تُعاد المحاولة مرة واحدة عند المزود
والنموذج نفسيهما بلا `temperature`، وتُحفظ القدرة
المتعلمة في ذاكرة (مزود، نموذج) فتُحذف من البداية في
الاستدعاءات التالية. حدود الأمان: لا يُخفَّض إلا
`temperature` — ‏`max_tokens` حارس تكلفة/حصة لا يُحذف
تلقائيًا أبدًا، و`system` دلالة الطلب لا تُحذف؛ ولا
يُفعَّل التخفيض إلا برفض معلمة صريح في نص الخطأ، فأخطاء
الحصة (429) والمصادقة والرصيد والانقطاع تمر كما كانت
بلا إعادة محاولة؛ ولا مزود جديد ولا خطوة مدفوعة —
إعادة واحدة عند المزود نفسه. التعطيل الكامل:
`QISAS_NO_PARAM_DOWNGRADE=1`.
"""
import os
import time

from lib import llm_state
from lib import model_driver
from lib import route_fallback

__all__ = [
    "ModelRouterError", "QuotaError", "BudgetExhaustedError",
    "ROUTE_ORDER", "FALLBACK_CHAIN", "WRITING_TIERS", "NEMOTRON_MODEL",
    "ROUTED_NOVEL_CALL_SITES", "UNROUTED_CALL_SITES",
    "provider_budgets", "choose", "generate", "plan_budget",
    "usage_summary", "call_log", "clear_call_log",
    "outcome_stats", "should_stop",
    "classify_failure", "admit", "admission_ledger",
    "continue_text", "generate_for_tier",
    "clear_capability_cache",
]

# ─── قائمة الرجوع المرتبة (جولة FCC — النمط 1) ───
# كل مدخل {provider, effort, key_ref}: ‏effort‏ مسجَّل لا
# مفروض — Lite ‏low‏ (مسودات قصيرة ~800–950 كلمة) وGemini/
# Nemotron ‏standard‏؛ و‏key_ref‏ «provider:1» تدقيق فقط:
# مفتاح واحد لكل مزود (بلا مفتاح ثانٍ وبلا تدوير — والتبديل
# بين مفاتيح للالتفاف محظور كالتبديل بين مزودات عند 429).
FALLBACK_CHAIN = (
    {"provider": "gemini", "effort": "standard", "key_ref": "gemini:1"},
    {"provider": "nemotron", "effort": "standard", "key_ref": "nemotron:1"},
    {"provider": "gemini-lite", "effort": "low",
     "key_ref": "gemini-lite:1"},
)

# ─── ترتيب التوجيه المصرَّح (مباشر أولًا) — يُشتق من
# قائمة الرجوع (توافق رجعي)؛ فلا ترتيب مكتوب مرتين.
ROUTE_ORDER = tuple(entry["provider"] for entry in FALLBACK_CHAIN)

# ─── تجاوزات نموذج لكل طبقة كتابة (جولة FCC — النمط 7) ───
# draft/extend مسودات قصيرة على Lite؛ وreview مراجعة على Gemini.
WRITING_TIERS = {
    "draft": "gemini-lite",
    "extend": "gemini-lite",
    "review": "gemini",
}

# معرّف نموذج Nemotron المجاني عبر OpenRouter — بديل
# ernie الذي مات مجانيًا (صار مدفوعًا فقط) واستُبدل
# 2026-12-14 بعد تحقق حي: قصة عربية 7/10 في الاختبار
# الموحد وهوك عربي سليم في ~7 ثوانٍ، بتكلفة صفر.
NEMOTRON_MODEL = "nvidia/nemotron-3-ultra-550b-a55b:free"

# ─── مواضع الاستدعاء (تدقيق T0 §2) ───
# قائمة مواضع خط الروايات الموجّهة — فارغة: خط الروايات
# خارج الشجرة إطلاقًا (لا وحدة روايات في lib/).
ROUTED_NOVEL_CALL_SITES = ()

# مواضع حية داخل الشجرة ليست خط روايات — تُترك بلا توجيه.
UNROUTED_CALL_SITES = (
    "lib/prompt_expand.py:181",
    "lib/inbox_triage.py:45",
    "lib/inbox_triage.py:90",
    "lib/inbox_triage.py:127",
)

# رموز أخطاء المزوّد التي توقف المهمة فورًا عند 429/نفاد
# حصة (بلا تجربة مزود آخر للمهمة نفسها).
_QUOTA_CODES = ("quota_or_region_restriction",
                "turn_usage_limit_refused")
# رموز أخطاء الإعداد التي توقف المهمة فورًا (بلا تجاوز).
_STOP_CODES = ("invalid_credentials", "inactive_subscription",
               "insufficient_funds")
# رموز الفشل الحقيقي المصرَّح بتجاوزه إلى التالي في الترتيب.
_FAILOVER_CODES = ("upstream_outage", "missing_cli",
                   "model_catalog_outage", "turn_not_started",
                   "unknown")

# ترجمة رمز خطأ المزوّد إلى نوع خطأ llm_state للتسجيل.
_CODE_TO_KIND = {
    "quota_or_region_restriction": "quota",
    "turn_usage_limit_refused": "quota",
    "invalid_credentials": "auth",
    "inactive_subscription": "auth",
    "insufficient_funds": "auth",
    "upstream_outage": "server",
    "turn_not_started": "server",
    "missing_cli": "not_found",
    "model_catalog_outage": "not_found",
    "unknown_driver": "not_found",
    "unknown": "unknown",
}

# أسماء محركات سجل model_driver لكل مزود في الترتيب.
_DRIVER_NAMES = {
    "gemini": "gemini",
    "nemotron": "openrouter-free",
    "gemini-lite": "gemini-flash-lite",
}

_BUDGETS_CACHE = None

# ─── ثوابت التنسيق التكيفي وحارس الإيقاف (نمطا 4.2 و4.12) ───
# نافذة معدل النجاح الحديث: محاولات فعلية لكل مزود.
_RECENT_WINDOW = 10
# معدل محايد لمزود بلا أدلة حديثة: فوق المعروف فشله،
# تحت المعروف نجاحه.
_NEUTRAL_RATE = 0.5
# سلسلة الفشل وتكرار الإجراء اللذان يوقفان المهمة.
_MAX_FAILURE_STREAK = 3
_MAX_REPEATED_ACTION = 3
# قرب نهاية الميزانية: المتبقي ≤ 20% من الحد أو ≤ طلبين.
_NEAR_LIMIT_FRACTION = 0.2
_NEAR_LIMIT_MIN_REMAINING = 2
# مضاعف حد المكسب/التكلفة قرب نهاية الميزانية.
_NEAR_LIMIT_GAIN_MULTIPLIER = 2.0


class ModelRouterError(Exception):
    """خطأ موجّه النماذج — رسالته عربية دائمًا."""


class QuotaError(ModelRouterError):
    """نفدت حصة مزود (429) — توقفت المهمة بلا مزود آخر."""


class BudgetExhaustedError(ModelRouterError):
    """نفدت ميزانية مزود قبل التنفيذ — بلا تجاوز استباقي."""


def provider_budgets():
    """جدول الميزانيات المعلَن الوحيد لخط الروايات.

    يرجع نسخة من {مفتاح المزود: {model, driver, daily_calls,
    reset_at}}؛ ومعرّفا نموذجي Gemini/Lite يؤخذان من ثوابت
    `omniroute_client` (قراءة فقط) لا من سلسلتين مكتوبتين
    هنا. يُبنى مرة واحدة ويُخزَّن — بلا شبكة وبلا كتابة.
    """
    global _BUDGETS_CACHE
    if _BUDGETS_CACHE is not None:
        return {key: dict(entry)
                for key, entry in _BUDGETS_CACHE.items()}
    from lib import omniroute_client
    _BUDGETS_CACHE = {
        "gemini": {
            "model": omniroute_client.GEMINI_DEFAULT_MODEL,
            "driver": "gemini",
            "daily_calls": 20,
            "reset_at": "~10:00 بتوقيت القاهرة",
        },
        "nemotron": {
            "model": NEMOTRON_MODEL,
            "driver": "openrouter-free",
            "daily_calls": 50,
            "reset_at": "~02:00 بتوقيت القاهرة",
        },
        "gemini-lite": {
            "model": omniroute_client.GEMINI_LITE_DEFAULT_MODEL,
            "driver": "gemini-flash-lite",
            "daily_calls": 500,
            "reset_at": "~10:00 بتوقيت القاهرة",
        },
    }
    return {key: dict(entry)
            for key, entry in _BUDGETS_CACHE.items()}


# ─── سجل الاستدعاءات (محاسبة كل مهمة) ───
_CALL_LOG = []


def call_log():
    """نسخة من سجل استدعاءات الوحدة (قيد لكل محاولة)."""
    return [dict(entry) for entry in _CALL_LOG]


def clear_call_log():
    """أفرغ سجل الاستدعاءات (للاختبارات)."""
    del _CALL_LOG[:]


# ─── تخفيض المعلمات عند رفضها (call_with_downgrade) ───
# ذاكرة قدرات العملية: (مزود، نموذج) ← معلمات ثبت رفضها
# ونجح الطلب بعد حذفها. في الذاكرة فقط — لا تُكتب على
# القرص، فإعادة التشغيل تعيد التعلم من رفض صريح جديد.
_CAPABILITY_CACHE = route_fallback.CapabilityCache()

# علامات رفض معلمة صريح — لا يكفي ذكر temperature وحده.
_PARAM_REJECTION_MARKERS = (
    "unsupported", "not supported", "does not support",
    "unknown parameter", "invalid parameter",
    "unrecognized", "unexpected keyword",
    "unexpected parameter", "غير مدعوم", "لا يدعم",
    "معلمة غير",
)


def clear_capability_cache():
    """أفرغ ذاكرة قدرات تخفيض المعلمات (للاختبارات)."""
    global _CAPABILITY_CACHE
    _CAPABILITY_CACHE = route_fallback.CapabilityCache()


def _is_param_rejection(exc):
    """هل الخطأ رفض صريح لمعلمة `temperature`؟

    يشترط ذكر المعلمة وعلامة رفض في نص الخطأ معًا، ويستبعد
    أخطاء الحصة/المصادقة/الرصيد/الاشتراك مهما ذكرت — فلا
    إعادة محاولة عند 429 أو خطأ إعداد أبدًا.
    """
    if _classify(exc) in _QUOTA_CODES + _STOP_CODES:
        return False
    text = "%s %s" % (exc, getattr(exc, "detail", "") or "")
    low = text.lower()
    if "temperature" not in low:
        return False
    return any(marker in low
               for marker in _PARAM_REJECTION_MARKERS)


class _OriginalSendError(Exception):
    """غلاف يحمل خطأ الإرسال الأصلي عبر `call_with_downgrade`.

    الدالة تعامل `ValueError` من دالة الإرسال كإشارة رفض
    معلمة؛ فأي خطأ آخر — حتى لو كان `ValueError` من
    المحرك نفسه — يُغلَّف هنا كي لا يُقنَّع كرفض معلمة
    ولا تُبتلع رسالته، ثم يُفك الغلاف في الخارج ويُرفع
    الأصلي كما هو لمنطق التصنيف/التجاوز القائم.
    """

    def __init__(self, original):
        super().__init__(str(original))
        self.original = original


def _send_with_downgrade(driver, prompt, provider_key, model_id,
                         system, max_tokens, temperature, timeout):
    """أرسل عبر المحرك مع تخفيض `temperature` عند رفضها.

    يرجع (نص الرد، قائمة المعلمات المحذوفة). الحذف يعني
    تمرير `temperature=None` للمحرك — وطبقة المحركات
    (`lib/omniroute_client.py`) تحذف المعلمة من الطلب
    فعليًا عند None بدل إعادة الافتراضي. بلا temperature
    أصلًا أو مع `QISAS_NO_PARAM_DOWNGRADE=1` إرسال مباشر
    واحد كما كان قبل الدمج.
    """
    if (temperature is None
            or os.environ.get("QISAS_NO_PARAM_DOWNGRADE") == "1"):
        return driver.send(
            prompt, model=model_id, system=system,
            max_tokens=max_tokens, temperature=temperature,
            timeout=timeout), []

    def send(params):
        try:
            text = driver.send(
                prompt, model=model_id, system=system,
                max_tokens=max_tokens,
                temperature=params.get("temperature"),
                timeout=timeout)
        except Exception as exc:  # noqa: BLE001 — يُفرَّق أدناه
            if "temperature" in params and _is_param_rejection(exc):
                # إشارة رفض المعلمة التي يفهمها سلّم التخفيض.
                raise ValueError(
                    "رفض المزود معلمة temperature: %s" % exc)
            raise _OriginalSendError(exc)
        return True, text

    try:
        return route_fallback.call_with_downgrade(
            send, {"temperature": temperature},
            [("temperature",)], cache=_CAPABILITY_CACHE,
            endpoint=provider_key, model=model_id)
    except _OriginalSendError as wrapped:
        raise wrapped.original


def _estimate_tokens(prompt, text):
    """تقدير رموز (طول النص ÷ 4) — موسوم تقديريًا عند القيد."""
    total = len(prompt or "") + len(text or "")
    return max(1, total // 4)


def _chain_entry(provider_key):
    """مدخل قائمة الرجوع لمزود (نسخة) — {provider, effort,
    key_ref}؛ ومدخل افتراضي لمزود خارج القائمة."""
    for entry in FALLBACK_CHAIN:
        if entry["provider"] == provider_key:
            return dict(entry)
    return {"provider": provider_key, "effort": "standard",
            "key_ref": "%s:1" % provider_key}


def _log_attempt(task, provider_key, model, ok, error_code=None,
                 tokens=None, tokens_estimated=False, reason=None,
                 kind="attempt", effort=None, key_ref=None,
                 continuation=False):
    """قيّد محاولة في سجل الوحدة (المهمة، المزود، النموذج،
    ناجح/نوع الخطأ، الرموز عند توفرها، سبب التجاوز).

    kind: ‏"attempt" لمحاولة إرسال فعلية، و"skip" لمرشح
    تُخطّي قبل الإرسال (صحة/ميزانية/حصة) — فلا تُحسب
    التخطيات محاولات في المحاسبة. وحقل `action`
    (‏"المهمة:المزود") هوية الإجراء لحارس الإيقاف
    (`should_stop(action=...)` — تكرار الإجراء نفسه).
    وكل قيد يحمل `effort` و`key_ref` من قائمة الرجوع
    (جولة FCC — النمط 1/تدقيق 10)، و`continuation`
    (‏True‏ عند استئناف بث مقطوع عبر `continue_text()`).
    """
    chain = _chain_entry(provider_key)
    _CALL_LOG.append({
        "kind": kind,
        "action": "%s:%s" % (task, provider_key),
        "task": task,
        "provider": provider_key,
        "model": model,
        "ok": bool(ok),
        "error_code": error_code,
        "tokens": tokens,
        "tokens_estimated": bool(tokens_estimated),
        "reason": reason,
        "effort": effort if effort is not None else chain["effort"],
        "key_ref": key_ref if key_ref is not None
                   else chain["key_ref"],
        "continuation": bool(continuation),
    })


def _record(state, model_id, ok, error_code=None, tokens=0,
            now=None):
    """سجّل محاولة في `llm_state` (بلا كسر عند عطل التسجيل)."""
    try:
        llm_state.record_attempt(
            state, model_id, ok,
            _CODE_TO_KIND.get(error_code or "unknown", "unknown")
            if not ok else None,
            now=now, model=model_id, tokens=tokens)
    except Exception:  # noqa: BLE001 — التسجيل لا يكسر التوليد
        pass


def _calls_today(state, model_id, now=None):
    """مكالمات النموذج اليوم من عدادات `llm_state` اليومية."""
    daily = (state.get("daily") or {})
    calls = daily.get("calls") or {}
    try:
        return int(calls.get(model_id, 0))
    except (TypeError, ValueError):
        return 0


def _remaining(state, provider_key, now=None, model_id=None):
    """الحصة المتبقية اليوم لمزود من جدول الميزانيات.

    يرجع (المتبقي، المستخدَم)؛ و«صفر يعني غير مضبوط
    لا صفر مسموح» (نمط 4.12): ميزانية يومية 0 (أو بلا
    قيمة) تعني بلا حدّ — فيرجع المتبقي None (غير
    محدود) بدل 0 الذي كان يحظر صامتًا.
    """
    entry = provider_budgets()[provider_key]
    model_id = model_id or entry["model"]
    used = _calls_today(state, model_id, now=now)
    daily = entry.get("daily_calls")
    if daily is None or daily <= 0:
        return None, used
    return daily - used, used


def _remaining_text(remaining):
    """نص المتبقي للرسائل: عدد، أو «غير محدودة» بلا حدّ."""
    if remaining is None:
        return "غير محدودة"
    return str(max(0, remaining))


def outcome_stats(provider=None, window=_RECENT_WINDOW):
    """إحصاءات نتائج حديثة لكل مزود من سجل المكالمات (نمط 4.2).

    آخر `window` محاولة فعلية (kind == ‏"attempt" —
    التخطيات لا تُحسب) لكل مزود: {attempts, successes,
    failures, success_rate}؛ وsuccess_rate ‏None بلا
    أدلة حديثة (مزود لم يُحاوَل بعد في النافذة).
    بلا شبكة وبلا كتابة — قراءة من سجل الوحدة فقط.
    """
    if provider is not None and provider not in provider_budgets():
        raise ValueError("مزود غير معروف: %s" % provider)
    keys = (provider,) if provider is not None else ROUTE_ORDER
    counts = {key: {"attempts": 0, "successes": 0, "failures": 0}
              for key in keys}
    for entry in reversed(_CALL_LOG):
        if entry.get("kind") != "attempt":
            continue
        key = entry.get("provider")
        if key not in counts:
            continue
        bucket = counts[key]
        if bucket["attempts"] >= window:
            continue
        bucket["attempts"] += 1
        if entry.get("ok"):
            bucket["successes"] += 1
        else:
            bucket["failures"] += 1
    result = {}
    for key in keys:
        bucket = counts[key]
        attempts = bucket["attempts"]
        result[key] = {
            "attempts": attempts,
            "successes": bucket["successes"],
            "failures": bucket["failures"],
            "success_rate": (bucket["successes"] / attempts
                             if attempts else None),
        }
    return result


def _adaptive_order():
    """ترتيب المرشحين بعد إعادة التخطيط بمعدل النجاح الحديث.

    الأعلى نجاحًا حديثًا أولًا؛ وبلا أدلة (معدل None)
    يُعامل كمعدل محايد (0.5) — فيُرقَّى فوق المعروف
    فشله ويُخفَّض تحت المعروف نجاحه؛ والتعادل يُحسم
    بترتيب التوجيه المصرَّح. ترتيب فقط — لا يغيّر قواعد
    التوقف (429 ونفاد ميزانية المباشر).
    """
    stats = outcome_stats()
    def sort_key(provider_key):
        rate = stats[provider_key]["success_rate"]
        effective = _NEUTRAL_RATE if rate is None else rate
        return (-effective, ROUTE_ORDER.index(provider_key))
    return tuple(sorted(ROUTE_ORDER, key=sort_key))


def should_stop(task=None, state=None, now=None, action=None,
                provider=None, expected_gain=None, cost=None):
    """حارس إيقاف (نمط 4.12) — يرجع (توقف؟، السبب، نوع السبب).

    نوع السبب واحد من: "budget" (نفاد ميزانية المزود
    الحاكم أو تهدئته)، "streak" (سلسلة فشل)، "repeated"
    (تكرار الإجراء نفسه)، "gain" (المكسب المتوقع لا
    يغطي التكلفة)؛ و(‏False, None, None) عند الاستمرار.

    provider: المزود الحاكم الذي تُقاس ميزانيته (None =
    المباشر). task: المهمة التي تُقاس سلسلة فشلها (None
    = كل المهام). action: هوية الإجراء بصيغة
    «المهمة:المزود» — يُمرَّر فقط حين يعرّف المتصل
    الإجراء بدقة؛ فبلا action يُتخطّى شق التكرار.
    expected_gain/cost: بوحدة واحدة يحددها المتصل —
    بلا أحدهما يُتخطّى شق المكسب/التكلفة، وبلا تكلفة
    (0 أو None) لا حاجز. قرب نهاية ميزانية الحاكم
    (المتبقي ≤ 20% من الحد اليومي أو ≤ طلبين) يُرفع
    الحد إلى ضعف التكلفة.
    """
    state = state if state is not None else llm_state.load_state()
    now = now if now is not None else time.time()
    budgets = provider_budgets()
    governing = provider or ROUTE_ORDER[0]
    if governing not in budgets:
        raise ValueError("مزود غير معروف: %s" % governing)
    entry = budgets[governing]
    model_id = entry["model"]
    # 1) الميزانية: نفاد ميزانية الحاكم أو تهدئته.
    remaining, _used = _remaining(state, governing, now=now)
    if remaining is not None and remaining <= 0:
        return True, _budget_message(governing, entry, remaining), \
            "budget"
    cooling, retry = llm_state.cooling_down(state, model_id, now=now)
    if cooling:
        return True, ("المزود %s في تهدئة حصة بعد خطأ 429 — أعد "
                      "المحاولة بعد %d ثانية (إعادة الضبط %s)؛ ولم "
                      "يُجرَّب مزود آخر."
                      % (governing, retry, entry["reset_at"])), \
            "budget"
    # 2) سلسلة فشل: آخر 3 محاولات فعلية للمهمة فاشلة.
    attempts = [e for e in _CALL_LOG
                if e.get("kind") == "attempt"
                and (task is None or e.get("task") == task)]
    tail = attempts[-_MAX_FAILURE_STREAK:]
    if len(tail) >= _MAX_FAILURE_STREAK and all(
            not e.get("ok") for e in tail):
        return True, ("سلسلة فشل: آخر %d محاولات فاشلة متتالية%s "
                      "— أوقف التوليد قبل إعادة المحاولة."
                      % (_MAX_FAILURE_STREAK,
                         (" للمهمة «%s»" % task)
                         if task is not None else "")), "streak"
    # 3) تكرار الإجراء نفسه (بهوية يمررها المتصل صراحةً).
    if action is not None:
        recent = [e for e in _CALL_LOG
                  if e.get("kind") == "attempt"][-_MAX_REPEATED_ACTION:]
        if (len(recent) >= _MAX_REPEATED_ACTION and all(
                e.get("action") == action for e in recent)):
            return True, ("تكرار الإجراء: الإجراء %s نُفّذ %d مرات "
                          "متتالية — أوقف قبل التكرار مجددًا."
                          % (action, _MAX_REPEATED_ACTION)), \
                "repeated"
    # 4) المكسب المتوقع لا يغطي التكلفة — والحد مرفوع قرب
    # نهاية الميزانية.
    if (expected_gain is not None and cost is not None
            and cost > 0):
        limit = entry.get("daily_calls") or 0
        near_limit = (remaining is not None and limit > 0
                      and remaining <= max(
                          _NEAR_LIMIT_MIN_REMAINING,
                          int(_NEAR_LIMIT_FRACTION * limit)))
        bar = cost * (_NEAR_LIMIT_GAIN_MULTIPLIER
                      if near_limit else 1.0)
        if expected_gain < bar:
            near_text = (" والحد مرفوع قرب نهاية الميزانية "
                         "(المتبقي %s)" % _remaining_text(remaining)
                         if near_limit else "")
            return True, ("المكسب المتوقع (%s) لا يغطي التكلفة "
                          "(%s)%s — أوقف الإجراء."
                          % (expected_gain, cost, near_text)), "gain"
    return False, None, None


def _direct_refusal(state, drivers, now=None, provider=None):
    """استثناء رفض المزود الحاكم النافد/المهدَّأ، أو None.

    نفاد ميزانية الحاكم أو تهدئته قبل أي محاولة = توقف
    بلا تجاوز (كـ429)؛ أما غيابه صحيًا ففشل موثّق لا
    يرفض — فيرجع None ويُترك التجاوز للترتيب.
    """
    governing = provider or ROUTE_ORDER[0]
    entry = provider_budgets()[governing]
    ok, _reason, info = _check_candidate(governing, state, drivers,
                                         now=now)
    if ok:
        return None
    remaining, _used = _remaining(state, governing, now=now)
    if ((remaining is not None and remaining <= 0)
            or info.get("quota_reason") is not None):
        return _refuse_first(governing, entry, remaining, info)
    return None


def _resolve_drivers(drivers):
    """محركات الاختيار: محقونة في الاختبارات، أو سجل
    `model_driver` في التشغيل الحقيقي."""
    if isinstance(drivers, dict):
        return drivers
    return None


def _get_driver(provider_key, drivers):
    """محرك مزود: من القاموس المحقون أو من سجل المحركات."""
    name = _DRIVER_NAMES[provider_key]
    injected = _resolve_drivers(drivers)
    if injected is not None:
        driver = injected.get(name)
        if driver is not None:
            return driver
        return model_driver.UnknownDriver()
    return model_driver.get_driver(name)


def _check_candidate(provider_key, state, drivers, now=None,
                     model_override=None):
    """افحص مرشحًا قبل المحاولة: صحة + ميزانية + حصة.

    يرجع (محاولة_مسموحة؟، السبب، قاموس معلومات المرشح).
    السبب عربي مختصر أو None عند السماح. فحص الصحة يأتي
    أولًا (مستوى التحكم) ثم الميزانية ثم `can_call`.
    """
    entry = provider_budgets()[provider_key]
    model_id = model_override or entry["model"]
    driver = _get_driver(provider_key, drivers)
    info = {"provider": provider_key, "model": model_id,
            "driver": _DRIVER_NAMES[provider_key]}
    try:
        health = driver.health()
    except Exception as exc:  # noqa: BLE001 — الصحة لا ترمي أبدًا
        health = {"available": False, "reason": "unknown",
                  "detail": str(exc)[:200]}
    if not isinstance(health, dict) or not health.get("available"):
        reason = (health or {}).get("reason") or "unknown"
        detail = (health or {}).get("detail") or ""
        info["health"] = health
        return False, "المحرك غير متاح حسب فحص الصحة (%s%s)" % (
            reason, (": " + detail) if detail else ""), info
    remaining, used = _remaining(state, provider_key, now=now,
                                 model_id=model_id)
    info["remaining"] = remaining
    info["used_today"] = used
    if remaining is not None and remaining <= 0:
        return False, "نفدت ميزانية اليوم (%d من %d طلبًا)" % (
            used, entry["daily_calls"]), info
    allowed, quota_reason, retry = llm_state.can_call(
        state, model_id, model=model_id, now=now)
    info["quota_reason"] = quota_reason
    info["quota_retry_after"] = retry
    if not allowed:
        if quota_reason == "cooldown":
            return False, "المزود في تهدئة حصة — أعد المحاولة بعد %d ثانية" % retry, info
        return False, "تجاوز حد الحصة (%s) — أعد المحاولة بعد %d ثانية" % (
            quota_reason, retry), info
    cooling, _ = llm_state.cooling_down(state, model_id, now=now)
    info["cooling_down"] = cooling
    return True, None, info


def _refuse_first(provider_key, entry, remaining, info):
    """استثناء رفض المباشر قبل أي محاولة (بلا تجاوز).

    نفاد الميزانية اليومية أو حد اليوم (rpd) أو التهدئة
    ← `BudgetExhaustedError` يذكر وقت إعادة الضبط؛ وحد
    المعدل الدقيقي (rpm/tpm/tpd) ← `ModelRouterError`
    يذكر ثواني إعادة المحاولة لا وقت إعادة ضبط اليوم.
    """
    reason = info.get("quota_reason")
    if reason == "cooldown":
        retry = info.get("quota_retry_after") or 0
        return BudgetExhaustedError(
            "المزود %s في تهدئة حصة بعد خطأ 429 — أعد المحاولة "
            "بعد %d ثانية (إعادة الضبط %s)؛ ولم يُجرَّب مزود "
            "آخر." % (provider_key, retry, entry["reset_at"]))
    if (remaining is not None and remaining <= 0) or reason == "rpd":
        return BudgetExhaustedError(
            "%s — وقت إعادة الضبط %s." % (
                _budget_message(provider_key, entry, remaining),
                entry["reset_at"]))
    retry = info.get("quota_retry_after") or 0
    return ModelRouterError(
        "تجاوز المزود %s حد المعدل (%s) — أعد المحاولة بعد %d "
        "ثانية." % (provider_key, reason, retry))


def _quota_message(provider_key, entry, remaining):
    """رسالة 429 مُبلَّغ من المزود — عربية تذكر وقت إعادة الضبط
    وأن المهمة توقفت بلا مزود آخر."""
    return ("أبلغ المزود %s بنفاد الحصة (429) — المتبقي حسب عدّاد "
            "الاستوديو %s من %d طلبًا — تُعاد الضبط %s. توقفت "
            "المهمة ولم يُجرَّب مزود آخر."
            % (provider_key, _remaining_text(remaining),
               entry["daily_calls"], entry["reset_at"]))


def _budget_message(provider_key, entry, remaining):
    """رسالة نفاد ميزانية العدّاد المحلي قبل التنفيذ."""
    return ("نفدت ميزانية المزود %s اليوم (المتبقي %s من %d طلبًا) "
            "— تُعاد الضبط %s. توقفت المهمة ولم يُجرَّب مزود "
            "آخر." % (provider_key, _remaining_text(remaining),
                      entry["daily_calls"], entry["reset_at"]))


def choose(task, state=None, drivers=None, now=None):
    """اختر مزود المحاولة الأولى — حتمي على نفس المدخلات والحالة.

    الترتيب تكيفي (نمط 4.2): المرشحون بترتيب معدل النجاح
    الحديث (`_adaptive_order()`) لا بالترتيب الثابت وحده؛
    وبلا أدلة يبقى الترتيب المصرَّح (مباشر أولًا). وإن
    نفدت ميزانية المباشر أو كان في تهدئة يُرفع
    `BudgetExhaustedError` بلا تجاوز استباقي — حتى لو
    أُخّر ترتيبه التكيفي. وإن كان المباشر غير متاح صحيًا
    يُختار التالي المتاح (فشل موثّق). يرجع قاموس
    {provider, model, driver, reason} حيث reason سبب
    التجاوز (None عند الاختيار المباشر).
    """
    if not isinstance(task, str) or not task.strip():
        raise ValueError("اسم المهمة مطلوب للمحاسبة")
    state = state if state is not None else llm_state.load_state()
    now = now if now is not None else time.time()
    # نفاد ميزانية المباشر/تهدئته قبل أي محاولة = توقف
    # بلا تجاوز — يُفحص قبل الترتيب التكيفي نفسه.
    refusal = _direct_refusal(state, drivers, now=now)
    if refusal is not None:
        raise refusal
    for key in _adaptive_order():
        ok, reason, info = _check_candidate(key, state, drivers,
                                            now=now)
        if ok:
            info["reason"] = None
            return info
        # مرشح غير مباشر غير متاح (صحة/ميزانية/حصة) —
        # يُتخطّى إلى التالي في الترتيب التكيفي.
        continue
    raise ModelRouterError(
        "تعذّر اختيار مزود: كل المزودين غير متاحين حسب فحص "
        "الصحة أو نافدي الميزانية — راجع مخطط الميزانية قبل "
        "التنفيذ.")


def generate(prompt, task, provider=None, model=None, system=None,
             max_tokens=200, temperature=0.7, timeout=120,
             state=None, drivers=None, now=None,
             expected_gain=None, cost=None, continuation=False):
    """ولّد نصًا عبر دالة واحدة فوق المحركات القائمة.

    prompt: نص الطلب؛ task: اسم المهمة للمحاسبة (مطلوب)؛
    provider: مزود مفروض من الترتيب (None = الترتيب
    التكيفي)؛ model: نموذج مفروض (None = نموذج المزود
    الافتراضي)؛ system/max_tokens/temperature/timeout:
    تُمرَّر كما هي إلى `Driver.send`. state: حالة
    `llm_state` (None = تُحمَّل من الملف وتُحفظ بعد
    المحاولات)؛ drivers: قاموس محركات محقون للاختبارات
    (بلا شبكة)؛ now: طابع زمني للحتمية في الاختبارات؛
    expected_gain/cost: لحارس الإيقاف — يُرفض الإجراء
    الذي لا يغطي مكسبه المتوقع تكلفته (بلا أحدهما لا
    فحص مكسب)؛ continuation: ‏True‏ عند استئناف بث مقطوع
    (يمررها `continue_text()` فقط) — فيُوسم كل قيد في
    سجل هذه المكالمة `continuation=True` وسبب النجاح
    «استئناف بعد انقطاع».

    قبل أي محاولة يُستشار حارس الإيقاف `should_stop()`:
    نفاد ميزانية الحاكم/تهدئته ← `BudgetExhaustedError`،
    وسلسلة فشل أو مكسب دون التكلفة ← `ModelRouterError`.
    ترتيب المحاولات تكيفي بمعدل النجاح الحديث (نمط 4.2).
    ترجع نص الرد. عند 429 تتوقف بخطأ عربي يذكر وقت إعادة
    الضبط بلا مزود ثانٍ؛ وعند 5xx/عطل مزود موثّق يُجرَّب
    التالي في الترتيب المصرَّح مع تسجيل السبب. وعند رفض
    المزود صراحةً معلمة `temperature` تُعاد المحاولة مرة
    عند المزود نفسه بلا المعلمة (`call_with_downgrade` —
    انظر ترويسة الوحدة؛ التعطيل بـ
    `QISAS_NO_PARAM_DOWNGRADE=1`).
    """
    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("البرومبت فارغ — التوليد يحتاج نص طلب")
    if not isinstance(task, str) or not task.strip():
        raise ValueError("اسم المهمة مطلوب للمحاسبة")
    if provider is not None and provider not in provider_budgets():
        raise ValueError("مزود غير معروف: %s" % provider)
    own_state = state is None
    state = state if state is not None else llm_state.load_state()
    now = now if now is not None else time.time()
    budgets = provider_budgets()
    # حارس الإيقاف قبل أي محاولة — بلا كسر قاعدة 429:
    # سبب "budget" يُترجم إلى رفض الحاكم المعتاد (يذكر
    # وقت إعادة الضبط)، وغيره خطأ موجّه عربي.
    stop, stop_reason, stop_cause = should_stop(
        task=task, state=state, now=now, provider=provider,
        expected_gain=expected_gain, cost=cost)
    if stop:
        if stop_cause == "budget":
            refusal = _direct_refusal(state, drivers, now=now,
                                      provider=provider)
            if refusal is not None:
                raise refusal
            raise BudgetExhaustedError(stop_reason)
        raise ModelRouterError(stop_reason)
    governing = provider or ROUTE_ORDER[0]
    order = (provider,) if provider is not None else _adaptive_order()
    entered_failover = False
    last_error = None
    try:
        for position, key in enumerate(order):
            entry = budgets[key]
            model_id = model or entry["model"]
            ok, reason, info = _check_candidate(
                key, state, drivers, now=now,
                model_override=model)
            if not ok:
                remaining, _used = _remaining(
                    state, key, now=now, model_id=model_id)
                # نفاد الميزانية/الحصة على الحاكم قبل أي محاولة
                # = توقف بلا تجاوز (كـ429) — ما لم نكن داخل
                # سلسلة تجاوز بعد فشل موثّق.
                if (not entered_failover and key == governing
                        and ((remaining is not None
                              and remaining <= 0)
                             or info.get("quota_reason") is not None)):
                    raise _refuse_first(key, entry, remaining, info)
                # مرشح غير متاح (صحة/ميزانية/حصة) داخل سلسلة
                # التجاوز — يُتخطّى مع تسجيل السبب.
                _log_attempt(task, key, model_id, False,
                             error_code=None, tokens=0,
                             reason=reason, kind="skip",
                             continuation=continuation)
                entered_failover = True
                last_error = ModelRouterError(
                    "المزود %s غير متاح: %s" % (key, reason))
                continue
            driver = _get_driver(key, drivers)
            dropped_params = []
            try:
                # تخفيض معلمات عند رفض صريح (temperature فقط)
                # — عند المزود نفسه، وبلا مساس بقواعد 429/الإيقاف
                # أدناه: الأخطاء غير رفض المعلمة تصل كما كانت.
                text, dropped_params = _send_with_downgrade(
                    driver, prompt, key, model_id, system,
                    max_tokens, temperature, timeout)
            except Exception as exc:  # noqa: BLE001 — يُصنَّف ويُسجَّل
                code = _classify(exc)
                _record(state, model_id, False,
                        error_code=code, tokens=0, now=now)
                _log_attempt(task, key, model_id, False,
                             error_code=code, tokens=0,
                             reason="فشل الإرسال (%s)" % code,
                             continuation=continuation)
                # التصنيف القانوني (جولة FCC — النمط 2): الإيقاف
                # (حصة/مصادقة) يوقف المهمة بلا مزود آخر — بلا
                # تغيير سلوك عن فحص العضوية المباشر السابق.
                classified = classify_failure(exc)
                if classified["kind"] == "quota":
                    remaining, _used = _remaining(
                        state, key, now=now)
                    raise QuotaError(
                        "%s — وقت إعادة الضبط %s."
                        % (_quota_message(key, entry, remaining),
                           entry["reset_at"]))
                if classified["action"] == "stop":
                    raise ModelRouterError(classified["message"])
                if provider is not None:
                    raise ModelRouterError(
                        "فشل المزود المفروض %s (%s) — بلا تجاوز "
                        "لمزود آخر." % (key, code))
                if position >= len(order) - 1:
                    raise ModelRouterError(
                        "فشل كل المزودين: آخر خطأ من %s (%s) — "
                        "أعد المحاولة لاحقًا." % (key, code))
                entered_failover = True
                last_error = ModelRouterError(
                    "فشل %s (%s) — التجاوز إلى التالي موثّق"
                    % (key, code))
                continue
            if not isinstance(text, str) or not text.strip():
                _record(state, model_id, False,
                        error_code="unknown", tokens=0, now=now)
                _log_attempt(task, key, model_id, False,
                             error_code="unknown", tokens=0,
                             reason="رد فارغ من المزود",
                             continuation=continuation)
                if provider is not None:
                    raise ModelRouterError(
                        "رد فارغ من المزود %s — بلا تجاوز لمزود آخر."
                        % key)
                if position >= len(order) - 1:
                    raise ModelRouterError(
                        "فشل كل المزودين: رد فارغ من %s — أعد "
                        "المحاولة لاحقًا." % key)
                entered_failover = True
                last_error = ModelRouterError(
                    "رد فارغ من %s — التجاوز إلى التالي موثّق" % key)
                continue
            tokens = _estimate_tokens(prompt, text)
            _record(state, model_id, True, tokens=tokens, now=now)
            success_reason = ("استئناف بعد انقطاع" if continuation
                              else ("تجاوز موثّق بعد فشل سابق"
                                    if entered_failover else None))
            if dropped_params:
                downgrade_note = (
                    "تخفيض معلمات موثّق (حُذفت: %s)"
                    % ", ".join(dropped_params))
                success_reason = (
                    "%s؛ %s" % (success_reason, downgrade_note)
                    if success_reason else downgrade_note)
            _log_attempt(task, key, model_id, True, tokens=tokens,
                         tokens_estimated=True,
                         reason=success_reason,
                         continuation=continuation)
            return text
        if last_error is not None:
            raise last_error
        raise ModelRouterError(
            "تعذّر التوليد: لا مزود متاح — راجع مخطط الميزانية "
            "قبل التنفيذ.")
    finally:
        if own_state:
            try:
                llm_state.save_state(state)
            except Exception:  # noqa: BLE001 — الحفظ لا يكسر الرد
                pass


def _classify(exc):
    """صنّف خطأ إرسال إلى رمز `ProviderError` مكتوب."""
    if isinstance(exc, model_driver.ProviderError):
        return exc.code
    status = getattr(exc, "status_code", None)
    return model_driver.classify_provider_error(str(exc),
                                                status=status)


def classify_failure(code_or_exc):
    """صنّف عطل مزود تصنيفًا قانونيًا عامًا (جولة FCC — النمط 2).

    يقبل رمز خطأ (`"upstream_outage"`) أو استثناءً
    (`ProviderError` أو غيره — يُصنَّف عبر `_classify`)،
    ويرجع {code, kind, action, message}:
    - kind من `_CODE_TO_KIND` (quota/auth/server/not_found/
      unknown — ورمز خارج الجدول ← "unknown").
    - action: ‏quota/auth → ‏"stop" (توقف بلا مزود آخر —
      قاعدة الإيقاف الملزم عند 429)، وserver/not_found/
      unknown → ‏"failover" (يُجرَّب التالي في الترتيب).
    - message عربية تشرح الإجراء؛ ورسالة الإيقاف للمصادقة
      هي رسالة التوليد نفسها («توقف التوليد: …») بلا تغيير.
    بلا شبكة وبلا كتابة — قراءة من جداول الوحدة فقط.
    """
    if isinstance(code_or_exc, BaseException):
        code = _classify(code_or_exc)
    elif code_or_exc is None:
        code = "unknown"
    else:
        code = str(code_or_exc)
    kind = _CODE_TO_KIND.get(code, "unknown")
    action = "stop" if kind in ("quota", "auth") else "failover"
    detail = model_driver.ERROR_MESSAGES_AR.get(code, "")
    if kind == "quota":
        message = ("نفدت حصة المزود (429) — توقفت المهمة ولم "
                   "يُجرَّب مزود آخر.")
    elif kind == "auth":
        message = ("توقف التوليد: %s — يحتاج تدخلًا بشريًا "
                   "ولا يُجرَّب مزود آخر." % (detail or code))
    elif kind == "server":
        message = ("فشل المزود (%s) — يُجرَّب المزود التالي في "
                   "الترتيب." % (detail or code))
    elif kind == "not_found":
        message = ("المزود أو النموذج غير موجود (%s) — يُجرَّب "
                   "المزود التالي في الترتيب." % (detail or code))
    else:
        message = ("خطأ غير معروف من المزود (%s) — يُجرَّب "
                   "المزود التالي في الترتيب." % (detail or code))
    return {"code": code, "kind": kind, "action": action,
            "message": message}


# ─── سياسة قبول + سجل سعة (جولة FCC — النمط 3) ───

def _admit(tier, provider, state, now):
    """القبول الداخلي — يرجع (مسموح؟، السبب، نوع السبب).

    نوع السبب واحد من: "tier" (طبقة/مزود غير مطابق)،
    "budget" (نفاد ميزانية أو تهدئة/حصة)؛ و(None) عند
    السماح. والفحص: قائمة سماح الطبقة (`WRITING_TIERS`)
    + متبقي الميزانية + التهدئة + `can_call`.
    """
    budgets = provider_budgets()
    if tier not in WRITING_TIERS:
        return False, ("طبقة كتابة غير معروفة: %s — الطبقات "
                       "المتاحة: %s."
                       % (tier, ", ".join(sorted(WRITING_TIERS)))), \
            "tier"
    if provider not in budgets:
        return False, "مزود غير معروف: %s" % provider, "tier"
    wanted = WRITING_TIERS[tier]
    if provider != wanted:
        return False, ("المزود %s لا يطابق طبقة الكتابة «%s» "
                       "(المزود المطلوب %s)."
                       % (provider, tier, wanted)), "tier"
    entry = budgets[provider]
    remaining, _used = _remaining(state, provider, now=now)
    if remaining is not None and remaining <= 0:
        return False, _budget_message(provider, entry, remaining), \
            "budget"
    model_id = entry["model"]
    cooling, retry = llm_state.cooling_down(state, model_id, now=now)
    if cooling:
        return False, ("المزود %s في تهدئة حصة بعد خطأ 429 — أعد "
                       "المحاولة بعد %d ثانية (إعادة الضبط %s)؛ ولم "
                       "يُجرَّب مزود آخر."
                       % (provider, retry, entry["reset_at"])), \
            "budget"
    allowed, quota_reason, retry = llm_state.can_call(
        state, model_id, model=model_id, now=now)
    if not allowed:
        if quota_reason == "cooldown":
            return False, ("المزود %s في تهدئة حصة — أعد المحاولة "
                           "بعد %d ثانية."
                           % (provider, retry)), "budget"
        return False, ("تجاوز المزود %s حد الحصة (%s) — أعد "
                       "المحاولة بعد %d ثانية."
                       % (provider, quota_reason, retry)), "budget"
    return True, None, None


def admit(tier, provider, state=None, now=None):
    """سياسة قبول (جولة FCC — النمط 3) — (مسموح؟، السبب).

    tier: طبقة كتابة من `WRITING_TIERS`؛ وprovider: المزود
    المرشح؛ وstate: حالة `llm_state` (None = تُحمَّل)؛ وnow:
    طابع زمني للحتمية. السبب عربي أو None عند السماح.
    تُربط في `generate_for_tier()` فقط — و`generate()`
    القديم بلا مساس.
    """
    state = state if state is not None else llm_state.load_state()
    now = now if now is not None else time.time()
    allowed, reason, _cause = _admit(tier, provider, state, now)
    return allowed, reason


def admission_ledger():
    """سجل سعة من سجل المكالمات (جولة FCC — النمط 3).

    المحاولات الفعلية (kind == ‏"attempt") = مقبول؛
    والتخطيات (kind == ‏"skip") = مرفوض مع السبب.
    يرجع {accepted, rejected, rejected_reasons,
    by_provider: {مفتاح: {accepted, rejected}}} — قراءة
    فقط، بلا تنفيذ وبلا شبكة.
    """
    ledger = {"accepted": 0, "rejected": 0, "rejected_reasons": [],
              "by_provider": {key: {"accepted": 0, "rejected": 0}
                              for key in ROUTE_ORDER}}
    for entry in _CALL_LOG:
        key = entry.get("provider")
        if key not in ledger["by_provider"]:
            ledger["by_provider"][key] = {"accepted": 0,
                                          "rejected": 0}
        if entry.get("kind") == "attempt":
            ledger["accepted"] += 1
            ledger["by_provider"][key]["accepted"] += 1
        elif entry.get("kind") == "skip":
            ledger["rejected"] += 1
            ledger["by_provider"][key]["rejected"] += 1
            reason = entry.get("reason")
            if reason:
                ledger["rejected_reasons"].append(reason)
    return ledger


def generate_for_tier(prompt, tier, task, model=None, system=None,
                      max_tokens=200, temperature=0.7, timeout=120,
                      state=None, drivers=None, now=None,
                      expected_gain=None, cost=None):
    """ولّد نصًا لمزود طبقة كتابة (جولة FCC — النمط 7).

    يفحص `admit()` أولًا (طبقة + ميزانية + تهدئة) ثم
    يفرض مزود الطبقة عبر `generate(provider=...)`.
    طبقة مجهولة → ‏ValueError‏؛ ورفض القبول → ‏
    `BudgetExhaustedError` عند نفاد الميزانية/التهدئة،
    وإلا `ModelRouterError` — وبلا أي محاولة عند الرفض.
    """
    if tier not in WRITING_TIERS:
        raise ValueError(
            "طبقة كتابة غير معروفة: %s — الطبقات المتاحة: %s."
            % (tier, ", ".join(sorted(WRITING_TIERS))))
    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("البرومبت فارغ — التوليد يحتاج نص طلب")
    if not isinstance(task, str) or not task.strip():
        raise ValueError("اسم المهمة مطلوب للمحاسبة")
    own_state = state is None
    state = state if state is not None else llm_state.load_state()
    now = now if now is not None else time.time()
    provider = WRITING_TIERS[tier]
    allowed, reason, cause = _admit(tier, provider, state, now)
    if not allowed:
        if cause == "budget":
            raise BudgetExhaustedError(reason)
        raise ModelRouterError(reason)
    try:
        return generate(prompt, task, provider=provider, model=model,
                        system=system, max_tokens=max_tokens,
                        temperature=temperature, timeout=timeout,
                        state=state, drivers=drivers, now=now,
                        expected_gain=expected_gain, cost=cost)
    finally:
        if own_state:
            try:
                llm_state.save_state(state)
            except Exception:  # noqa: BLE001 — الحفظ لا يكسر الرد
                pass


def continue_text(prompt, partial_text, task, provider=None,
                  model=None, system=None, max_tokens=200,
                  temperature=0.7, timeout=120, state=None,
                  drivers=None, now=None, expected_gain=None,
                  cost=None):
    """استأنف بثًا مقطوعًا (جولة FCC — النمط 5).

    يبني برومبت استئناف (الطلب الأصلي + الجزء المتوقف +
    تعليمة «أكمل من حيث توقفت دون تكرار») ويمرره عبر
    `generate()`؛ فقيد السجل يحمل `continuation=True`
    وسبب «استئناف بعد انقطاع». ‏partial‏ فارغ → ‏
    ValueError‏. بلا شبكة جديدة — الإرسال عبر
    `Driver.send` في `generate()` فقط.
    """
    if not isinstance(partial_text, str) or not partial_text.strip():
        raise ValueError(
            "لا نص متوقف لاستئنافه — الاستئناف يحتاج الجزء "
            "المكتوب قبل الانقطاع")
    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("البرومبت فارغ — التوليد يحتاج نص طلب")
    if not isinstance(task, str) or not task.strip():
        raise ValueError("اسم المهمة مطلوب للمحاسبة")
    if provider is not None and provider not in provider_budgets():
        raise ValueError("مزود غير معروف: %s" % provider)
    continuation_prompt = (
        "%s\n\nالنص المكتوب حتى توقف البث:\n%s\n\n"
        "أكمل من حيث توقفت دون تكرار ما سبق — واصل النص نفسه "
        "بنفس الأسلوب." % (prompt, partial_text.strip()))
    return generate(continuation_prompt, task, provider=provider,
                    model=model, system=system,
                    max_tokens=max_tokens, temperature=temperature,
                    timeout=timeout, state=state, drivers=drivers,
                    now=now, expected_gain=expected_gain, cost=cost,
                    continuation=True)


def plan_budget(task, estimated_calls=1, state=None, now=None,
                expected_gain=None, cost=None):
    """مخطط الميزانية قبل التنفيذ — بلا تنفيذ بلا خطة.

    يرجع الحصة المتبقية لكل مزود: {task, estimated_calls,
    direct_provider, direct_can_run, providers: {مفتاح:
    {model, daily_limit, used_today, remaining, reset_at,
    can_run, cooling_down, usage_fraction, effort, key_ref}},
    should_stop, stop_reason, stop_cause}. `can_run` تعني أن المتبقي
    يكفي `estimated_calls`؛ وميزانية 0 = غير مضبوطة
    (remaining ‏None وdaily_limit ‏None وcan_run صحيح).
    وحقول should_stop من حارس الإيقاف (نمط 4.12) لنفس
    المهمة. و`effort`/`key_ref` من قائمة الرجوع (جولة FCC —
    النمط 1). لا يستدعي أي مزود ولا يسجّل أي محاولة.
    """
    if not isinstance(task, str) or not task.strip():
        raise ValueError("اسم المهمة مطلوب للمحاسبة")
    try:
        estimated_calls = int(estimated_calls)
    except (TypeError, ValueError):
        raise ValueError("عدد المكالمات المقدر يجب أن يكون عددًا")
    if estimated_calls < 1:
        raise ValueError("عدد المكالمات المقدر يجب أن يكون 1 على الأقل")
    state = state if state is not None else llm_state.load_state()
    now = now if now is not None else time.time()
    budgets = provider_budgets()
    stop, stop_reason, stop_cause = should_stop(
        task=task, state=state, now=now,
        expected_gain=expected_gain, cost=cost)
    providers = {}
    for key in ROUTE_ORDER:
        entry = budgets[key]
        chain = _chain_entry(key)
        model_id = entry["model"]
        remaining, used = _remaining(state, key, now=now)
        cooling, _ = llm_state.cooling_down(state, model_id,
                                            now=now)
        fractions = llm_state.usage_fractions(
            state, model_id, model=model_id, now=now)
        limit = entry["daily_calls"]
        providers[key] = {
            "model": model_id,
            "daily_limit": limit if limit else None,
            "used_today": used,
            "remaining": remaining,
            "reset_at": entry["reset_at"],
            "can_run": (remaining is None
                        or remaining >= estimated_calls),
            "cooling_down": cooling,
            "usage_fraction": max(fractions.values())
                             if fractions else 0.0,
            # قائمة الرجوع (جولة FCC — النمط 1): جهد مسجَّل
            # ومرجع مفتاح تدقيقي لكل مزود.
            "effort": chain["effort"],
            "key_ref": chain["key_ref"],
        }
    direct = providers[ROUTE_ORDER[0]]
    return {"task": task,
            "estimated_calls": estimated_calls,
            "direct_provider": ROUTE_ORDER[0],
            "direct_can_run": direct["can_run"]
                             and not direct["cooling_down"],
            "providers": providers,
            "should_stop": stop,
            "stop_reason": stop_reason,
            "stop_cause": stop_cause}


def usage_summary(state=None, now=None):
    """ملخص استخدام اليوم لكل مزود (لأمر `model-router usage`).

    {مفتاح: {model, calls_today, successes_today,
    failures_today, remaining, daily_limit, reset_at,
    cooling_down, usage_fraction, tokens_estimated_today,
    tokens_estimated}} — قراءة فقط، بلا تنفيذ.
    وميزانية 0 = غير مضبوطة (remaining ‏None وdaily_limit
    ‏None). و`tokens_estimated_today` تقديري صراحةً:
    مجموع الرموز المقدَّرة (طول النص ÷ 4) من
    `llm_state.provider_status(...)[tpd_tokens]` — لا عدّ
    فعلي من المزوّد، فالعلامة `tokens_estimated` ‏True‏
    دائمًا معه.
    """
    state = state if state is not None else llm_state.load_state()
    now = now if now is not None else time.time()
    budgets = provider_budgets()
    daily = (state.get("daily") or {})
    calls = daily.get("calls") or {}
    successes = daily.get("successes") or {}
    failures = daily.get("failures") or {}
    summary = {}
    for key in ROUTE_ORDER:
        entry = budgets[key]
        model_id = entry["model"]
        remaining, used = _remaining(state, key, now=now)
        cooling, _ = llm_state.cooling_down(state, model_id,
                                            now=now)
        fractions = llm_state.usage_fractions(
            state, model_id, model=model_id, now=now)
        limit = entry["daily_calls"]
        try:
            status = llm_state.provider_status(
                state, model_id, model=model_id, now=now)
            tokens_today = int(status.get("tpd_tokens") or 0)
        except Exception:  # noqa: BLE001 — الملخص لا يكسر
            tokens_today = 0
        summary[key] = {
            "model": model_id,
            "calls_today": int(calls.get(model_id, 0)),
            "successes_today": int(successes.get(model_id, 0)),
            "failures_today": int(failures.get(model_id, 0)),
            "used_today": used,
            "remaining": remaining,
            "daily_limit": limit if limit else None,
            "reset_at": entry["reset_at"],
            "cooling_down": cooling,
            "usage_fraction": max(fractions.values())
                             if fractions else 0.0,
            "tokens_estimated_today": tokens_today,
            "tokens_estimated": True,
        }
    return summary
