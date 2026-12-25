#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""أنماط ضغط السياق — منشور RTK/Headroom ‏2026-12-25، من الصفر.

المنشور (مجموعة فيسبوك، 24 ديسمبر 2026): أداتا GitHub
مفتوحتا المصدر لتوفير توكن Muse — RTK تفلتر مخرجات
الأوامر قبل النموذج، وHeadroom تضغط JSON/السجلات/الملفات
محليًا — بادعاء «توفير لحد 95% من الرصيد» ومجموع نجوم
173,500.

التحقق 25 ديسمبر 2026: الأداتان حقيقيتان. RTK (Rust Token
Killer) وكيل CLI يفلتر مخرجات الشل باستراتيجيات تجميع/
اقتطاع/إزالة تكرار وادعاؤه 60–90% على مخرجات الأوامر،
وقياس مستقل (نوفمبر 2026) وجدها ممتازة على مشغّلات
الاختبار وgit status وفقدانية بهدوء على git log/grep/find،
وأن التوفير يتخفف: مخرجات الشل شريحة من إدخال الجلسة
فخفض 70% على شريحة 20% = ‏14% من الإدخال. Headroom
(Apache-2.0، محلي) ادعاؤه الرسمي 60–95% على JSON و21–57%
في أربعة سيناريوهات وكلاء وقليل على النثر، مع إبقاء
الأخطاء والقيم الشاذة وأول/آخر العناصر واسترجاع الأصل.
أعداد النجوم الدقيقة في المنشور «لم أتحقق» منها، و«95% من
الرصيد» مضللة كما هي: النسبة على شريحة لا على الإجمالي.

عندنا أصلًا ``lib/output_compress.py`` (نمط RTK من جولة
سابقة: قائمة سماح وضمانة إعادة تشغيل خام) فلا يُكرَّر.
الفجوات المبنية هنا من الصفر، بلا شبكة ولا تثبيت:
- ``route_payload``: توجيه حسب النوع — مخرجات أمر لضاغطنا،
  مصفوفة JSON للضغط الإحصائي، نثر/رسالة مستخدم/بادئة
  مجمّدة لا تُضغط أبدًا، ومضغوط سابقًا لا يُضغط ثانية.
- ``compress_json_array``: مخطط مفاتيح وعدّ وإبقاء أول/
  آخر وأخطاء وشواذ رقمية وعينة، مع عدّ المحذوف صراحة؛
  إن لم يصغر الناتج يُرجع الأصل (تحقق واعٍ بالحجم).
- ``dedupe_log_lines``: طيّ الأسطر المكررة بعدّها وإبقاء
  أسطر الخطأ كما هي.
- ``gain_report``: مكسب الشريحة ومكسب الإجمالي بعد
  التخفيف معًا — لا رقم واحد مضلّل.
- ``saving_claim_audit``: ادعاء نسبة يُحكم عليه بحصة
  الشريحة من الإدخال؛ ادعاؤها على الرصيد كله تضليل.
"""
import json
import math

CHECKED = "2026-12-25"

REJECTED = (
    "تثبيت RTK/Headroom أو أي وكيل/خطاف يعترض أوامرنا",
    "ادعاء توفير نسبة من الرصيد كله بلا حصة شريحة مقاسة",
    "ضغط رسائل المستخدم أو البادئة المجمّدة أو مضغوط سابقًا",
    "ضغط فقداني صامت بلا عدّ محذوف ولا طريق للأصل",
    "أكواد/روابط تعليقات المنشور وحصدها",
)


def reject_banned(method):
    """رفض صريح للطرق المحظورة؛ غيرها مسموح مبدئيًا."""
    m = str(method or "").strip().lower()
    if m in ("install", "hook", "proxy", "double_compress",
             "compress_user", "silent_lossy"):
        return {"allowed": False, "method": m,
                "reason_ar": "طريقة محظورة في هذه الجولة"}
    return {"allowed": True, "method": m, "reason_ar": ""}


def _num(value, name, positive=True):
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError("%s رقم منتهٍ مطلوب" % name)
    if positive and value <= 0:
        raise ValueError("%s يجب أن يكون موجبًا" % name)
    if not positive and value < 0:
        raise ValueError("%s لا يكون سالبًا" % name)
    return float(value)


def route_payload(kind, already_compressed=False):
    """ضاغط واحد لكل حمولة حسب نوعها — لا ضغط مزدوج.

    مخرجات الأمر عند ضاغطنا الحالي، وJSON هنا، والنثر
    قليل المكسب فلا يُخاطر بمعناه، ورسالة المستخدم
    والبادئة المجمّدة (كسر كاش المزوّد) خارج الضغط أبدًا.
    """
    k = str(kind or "").strip().lower()
    if already_compressed:
        return {"route": "keep", "compress": False,
                "reason_ar": "مضغوط سابقًا — الضغط الثاني "
                             "يخاطر بالمعنى بلا مكسب مثبت"}
    routes = {
        "terminal": ("output_compress", True,
                     "ضاغط المخرجات الحالي بقائمة سماحه"),
        "json_array": ("json_crush", True,
                       "ضغط إحصائي يبقي الأخطاء والشواذ"),
        "log": ("dedupe_log", True,
                "طيّ المكرر بعدّ وإبقاء الأخطاء"),
        "prose": ("keep", False,
                  "النثر قليل المكسب رسميًا — لا مخاطرة"),
        "user_message": ("keep", False,
                         "رسالة المستخدم لا تُضغط أبدًا"),
        "frozen_prefix": ("keep", False,
                          "بادئة مجمّدة — تغييرها يكسر الكاش"),
        "code": ("keep", False,
                 "الكود يُقرأ بمدى محدد لا يُضغط فقدانيًا"),
    }
    if k not in routes:
        return {"route": "keep", "compress": False,
                "reason_ar": "نوع غير معروف — الأصل كما هو "
                             "فشلًا مغلقًا"}
    route, compress, reason = routes[k]
    return {"route": route, "compress": compress,
            "reason_ar": reason}


def _is_error_item(item):
    if isinstance(item, dict):
        for key in ("error", "errors", "status", "level",
                    "severity"):
            val = str(item.get(key) or "").lower()
            if val and val not in ("ok", "success", "info",
                                   "200", "0", "none"):
                return True
    return False


def compress_json_array(items, sample=3):
    """ضغط مصفوفة JSON متكررة مع إبقاء الحرج وعدّ المحذوف.

    يبقى: أول عنصر وآخره، كل عنصر خطأ، الشواذ الرقمية
    (خارج 3 انحرافات عن الوسيط في أي مفتاح رقمي مشترك)،
    وعينة ``sample`` من الباقي بترتيبها. الناتج يحمل
    المخطط والعدّ الكلي وعدد المحذوف صراحة فلا فقد صامت،
    وإن لم يصغر عن الأصل يُرجع الأصل كما هو.
    """
    if not isinstance(items, list):
        raise ValueError("مصفوفة مطلوبة")
    n = int(_num(sample, "حجم العينة"))
    total = len(items)
    if total <= n + 2:
        return {"compressed": False, "items": items,
                "total": total, "omitted": 0,
                "reason_ar": "صغيرة أصلًا — لا مكسب"}
    keep_idx = {0, total - 1}
    for i, item in enumerate(items):
        if _is_error_item(item):
            keep_idx.add(i)
    # شواذ رقمية لكل مفتاح عددي مشترك بين أغلب العناصر
    dicts = [it for it in items if isinstance(it, dict)]
    if len(dicts) >= 8:
        keys = set(dicts[0])
        for d in dicts[1:]:
            keys &= set(d)
        for key in keys:
            vals = [(i, float(it[key])) for i, it in
                    enumerate(items)
                    if isinstance(it, dict)
                    and type(it.get(key)) in (int, float)]
            if len(vals) < 8:
                continue
            nums = sorted(v for _, v in vals)
            med = nums[len(nums) // 2]
            devs = sorted(abs(v - med) for _, v in vals)
            mad = devs[len(devs) // 2] or 1.0
            for i, v in vals:
                if abs(v - med) > 6 * mad:
                    keep_idx.add(i)
    kept = [items[i] for i in sorted(keep_idx)]
    rest = [items[i] for i in range(total) if i not in keep_idx]
    step = max(1, len(rest) // max(1, n))
    sampled = rest[::step][:n]
    schema = sorted({k for d in dicts for k in d}) if dicts else []
    result_items = kept + sampled
    omitted = total - len(result_items)
    payload = {"total": total, "omitted": omitted,
               "schema": schema, "items": result_items}
    if len(json.dumps(payload, ensure_ascii=False, allow_nan=False)) >= \
            len(json.dumps(items, ensure_ascii=False, allow_nan=False)):
        return {"compressed": False, "items": items,
                "total": total, "omitted": 0,
                "reason_ar": "الناتج لم يصغر — الأصل كما هو"}
    return {"compressed": True, "items": result_items,
            "total": total, "omitted": omitted,
            "schema": schema,
            "reason_ar": "أُبقي الحرج وعينة، والمحذوف معدود "
                         "والأصل يُسترجع من مصدره"}


def dedupe_log_lines(text):
    """طيّ أسطر السجل المكررة بعدّها؛ أسطر الخطأ لا تُطوى."""
    if not isinstance(text, str):
        raise ValueError("نص سجل مطلوب")
    lines = text.splitlines()
    counts = {}
    order = []
    for line in lines:
        key = line.strip()
        if key not in counts:
            counts[key] = 0
            order.append(key)
        counts[key] += 1
    out = []
    folded = 0
    for key in order:
        c = counts[key]
        low = key.lower()
        is_error = any(w in low for w in
                       ("error", "fatal", "fail", "خطأ", "فشل"))
        if c > 1 and not is_error:
            out.append("%s  (×%d)" % (key, c))
            folded += c - 1
        elif is_error and c > 1:
            out.extend([key] * c)
        else:
            out.append(key)
    return {"text": "\n".join(out), "lines_before": len(lines),
            "lines_after": len(out), "folded": folded}


def gain_report(before_chars, after_chars, total_input_chars):
    """مكسب الشريحة ومكسب الإجمالي بعد التخفيف معًا.

    خفض 70% على مخرجات شل هي 20% من إدخال الجلسة =
    ‏14% من الإدخال لا 70% من الرصيد؛ الرقمان يُعلنان
    معًا دائمًا.
    """
    before = _num(before_chars, "حجم قبل")
    after = _num(after_chars, "حجم بعد", positive=False)
    total = _num(total_input_chars, "إجمالي الإدخال")
    if after > before:
        raise ValueError("بعد أكبر من قبل — ليس ضغطًا")
    if before > total:
        raise ValueError("الشريحة أكبر من الإجمالي")
    saved = before - after
    return {"saved_chars": saved,
            "slice_saving_pct": round(100.0 * saved / before, 2),
            "slice_share_pct": round(100.0 * before / total, 2),
            "total_saving_pct": round(100.0 * saved / total, 2),
            "detail_ar": "المكسب على الشريحة لا على الرصيد "
                         "كله؛ الإجمالي بعد التخفيف هو "
                         "الرقم المعلن"}


def saving_claim_audit(claimed_pct, slice_share_pct,
                       claimed_scope="total"):
    """ادعاء «نوفر X%» يُحكم عليه بحصة الشريحة من الإدخال."""
    claimed = _num(claimed_pct, "النسبة المدعاة")
    share = _num(slice_share_pct, "حصة الشريحة")
    if claimed > 100 or share > 100:
        raise ValueError("نسبة فوق 100")
    max_total = claimed * share / 100.0
    scope = str(claimed_scope or "").strip().lower()
    misleading = scope == "total" and claimed > max_total + 0.5
    return {"claimed_pct": claimed, "slice_share_pct": share,
            "max_total_saving_pct": round(max_total, 2),
            "misleading_as_total": misleading,
            "verdict_ar": ("مضلّل كإجمالي: أقصى مكسب فعلي "
                           "%.2f%% من الإدخال" % max_total)
            if misleading else
            "سليم في نطاقه المعلن"}


def plan_context_compress_patterns(cfg=None):
    """خطة الجولة: المسموح والمرفوض والبوابات الموصولة.

    لا تثبيت RTK/Headroom ولا خطاف/وكيل يعترض أوامرنا؛
    عندنا ضاغط المخرجات أصلًا والمضاف توجيه وJSON ومكسب
    صادق. أي تثبيت مستقبلي بأمر صريح وفحص ساكن وعزل.
    """
    return {"paid": False, "network": False,
            "checked": CHECKED,
            "detail_ar": ("ضغط سياق بلا تثبيت: توجيه حسب "
                          "النوع بلا ضغط مزدوج، JSON يبقي "
                          "الحرج ويعدّ المحذوف، ومكسب "
                          "الشريحة والإجمالي معًا"),
            "rejected": list(REJECTED),
            "gates": ["route_payload", "compress_json_array",
                      "dedupe_log_lines", "gain_report",
                      "saving_claim_audit"],
            "voice_rule_ar": "لا مساس بصوت عمر ولا سكربت "
                             "مجمّد — الضغط لسياق العمل فقط"}
