#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""سلسلة مسارات احتياطية وتفاوض قدرات — نمط من مسح Y2A-Auto.

الفكرتان المستخرجتان (إعادة بناء من الصفر):

1. **مسار أول ومسار احتياطي بأسماء مستعارة مُطبَّعة**: إعداد
   مثل ``auto`` يعني «جرّب الأساسي ثم الاحتياطي»، وأي اسم
   مستعار يكتبه المستخدم يدويًا يُطبَّع للاسم القانوني قبل
   الحفظ/التنفيذ فلا تتفرع المنطقيات على تهجئات.
2. **سلّم تخفيض معلمات مع ذاكرة قدرات**: واجهة ترفض معلمة
   اختيارية (صيغة رد، حد رموز، حرارة) لا تُسقط الطلب كله؛
   تُخفَّض المعلمات درجة درجة حتى يقبل، و**لا تُحفظ القدرة
   المتعلمة إلا بعد نجاح الطلب المخفَّض فعلًا** — حفظها عند
   مجرد الرفض يسمّم الذاكرة بافتراض لم يثبت. الذاكرة مفتاحها
   (نقطة النهاية، النموذج) لأن القدرات تختلف باختلافهما.

يناسب خطنا: مسارات رفع (واجهة/متصفح/يدوي) واستدعاءات نماذج
بمعلمات اختيارية. بلا شبكة هنا: التنفيذ دالة محقونة.

``call_with_downgrade`` بلا أمر CLI عمدًا (قرار 2026-12-12
«اعمل الاحسن»): يحتاج دالة إرسال حية محقونة من مسار التوليد
نفسه، وأمر CLI منفصل لا يملك طلبًا حقيقيًا يخفّضه.

الدمج الفعلي (2026-12-14): موصول داخل
``lib/model_router.py::generate()`` — مسار كتابة
القصص/الروايات — ببوابة آمنة قابلة للتعطيل
(``QISAS_NO_PARAM_DOWNGRADE=1``): عند رفض المزود صراحةً
معلمة ``temperature`` تُعاد المحاولة مرة عند المزود
والنموذج نفسيهما بلا المعلمة، مع ذاكرة قدرات
(مزود، نموذج) في العملية. لا يُخفَّض ``max_tokens``
(حارس تكلفة/حصة) ولا ``system`` (دلالة الطلب)، ولا
إعادة عند 429/مصادقة/رصيد — التفاصيل في ترويسة
``model_router`` واختبارات
``tests/test_model_router_downgrade.py``.
"""


def normalize_route(name, aliases, known):
    """طبّع اسم مسار: مستعار → قانوني؛ مجهول → None (لا تخمين)."""
    if name is None:
        return None
    key = str(name).strip().lower()
    if key in known:
        return key
    return aliases.get(key)


def run_route_chain(order, attempt):
    """جرّب المسارات بالترتيب حتى ينجح واحد.

    ``attempt(route)`` ترجع (نجح؟، قيمة/سبب). يرجع
    (المسار الناجح أو None، القيمة، سجل المحاولات) — السجل
    يسمّي كل مسار فشل وسببه فلا يضيع أثر الاحتياطي في تقرير.
    """
    log = []
    for route in order:
        ok, value = attempt(route)
        log.append({"route": route, "ok": bool(ok),
                    "detail": value if not ok else ""})
        if ok:
            return route, value, log
    return None, None, log


class CapabilityCache:
    """ذاكرة قدرات (نقطة، نموذج) → مجموعة معلمات مرفوضة مثبتة."""

    def __init__(self):
        self._rejected = {}

    def rejected(self, endpoint, model):
        return set(self._rejected.get((endpoint, model), ()))

    def learn(self, endpoint, model, params):
        """احفظ معلمات ثبت رفضها — يُستدعى بعد نجاح مخفَّض فقط."""
        key = (endpoint, model)
        self._rejected.setdefault(key, set()).update(params)


def call_with_downgrade(send, base_params, optional_ladder,
                        cache=None, endpoint="", model=""):
    """أرسل مع تخفيض تدريجي للمعلمات الاختيارية عند الرفض.

    ``optional_ladder``: قائمة مجموعات معلمات تُحذف بالترتيب
    (الأقل أهمية أولًا). ``send(params)`` ترجع (نجح؟، قيمة)
    أو ترمي ValueError عند رفض معلمة. المعلمات المعروفة
    مرفوضة من الذاكرة تُحذف من البداية. التعلم لا يحدث إلا
    إذا نجح طلب مخفَّض فعلًا.
    """
    params = dict(base_params)
    dropped = []
    if cache is not None:
        for name in cache.rejected(endpoint, model):
            if name in params:
                del params[name]
                dropped.append(name)
    ladder = [tuple(step) for step in optional_ladder]
    while True:
        try:
            ok, value = send(dict(params))
        except ValueError:
            ok, value = False, None
        if ok:
            if dropped and cache is not None:
                cache.learn(endpoint, model, dropped)
            return value, dropped
        if not ladder:
            raise RuntimeError(
                "فشل الطلب بعد استنفاد سلّم التخفيض: %s" % (dropped,))
        step = ladder.pop(0)
        progressed = False
        for name in step:
            if name in params:
                del params[name]
                dropped.append(name)
                progressed = True
        if not progressed and not ladder:
            raise RuntimeError(
                "فشل الطلب ولا معلمات اختيارية متبقية للتخفيض")
