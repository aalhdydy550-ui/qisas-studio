#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""سجل تكاليف Veo الفعلي — `runs/cost-ledger.jsonl`.

كل سطر JSON: {"date", "video", "clips", "units"} — يُسجَّل يدويًا
بعد كل توليد في Flow عبر `balance --record N --video NAME`
(لأن Flow لا يعرض API للرصيد). الكتابة عبر O_APPEND فالأسطر
لا تتداخل حتى مع تسجيلين متوازيين. الأسطر التالفة تُتخطى
عند القراءة ولا تُسقط السجل كله.
"""
import json
import math
import os
import sys
import time


def _is_bad_number(value):
    """bool أو NaN أو Inf صريحًا (رقمًا أو نصًّا "nan"/"inf")."""
    if isinstance(value, bool):
        return True
    if type(value) in (int, float):
        return not math.isfinite(value)
    if isinstance(value, str):
        try:
            return not math.isfinite(float(value.strip()))
        except ValueError:
            return False
    return False


def _int_value(value, what):
    """عدد صحيح من قيمة منتهية غير bool — خطأ واضح غير ذلك.

    True كان يُسجَّل وحدةً واحدة، وint(Inf) ينفجر
    OverflowError غامضًا خارج except ValueError.
    """
    if _is_bad_number(value):
        raise ValueError(
            "%s غير صالح: %r (bool/NaN/Inf مرفوض صراحةً)"
            % (what, value))
    try:
        return int(value)
    except (TypeError, ValueError, OverflowError):
        raise ValueError("%s يجب أن يكون رقمًا صحيحًا: %r"
                         % (what, value))


def _float_value(value, what):
    """رقم منتهٍ غير bool — خطأ واضح غير ذلك."""
    if _is_bad_number(value):
        raise ValueError(
            "%s غير صالح: %r (bool/NaN/Inf مرفوض صراحةً)"
            % (what, value))
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        raise ValueError("%s يجب أن يكون رقمًا: %r" % (what, value))
    if not math.isfinite(number):
        raise ValueError(
            "%s غير صالح: %r (bool/NaN/Inf مرفوض صراحةً)"
            % (what, value))
    return number


def _raise_bad_constant(name):
    raise ValueError("ثابت JSON غير صالح: %s" % name)


# حقول مبلغ في قيد الدفتر: أي قيمة سالبة/غير صالحة فيها
# تجعل القيد كله تالفًا عند القراءة — قيد سالب مزروع كان
# يمحو إنفاقًا حقيقيًا من المجاميع ويعيد فتح السقوف
# (عيب مؤجل 2026-12-20 بند 2).
_ENTRY_AMOUNT_FIELDS = ("units", "clips", "credits_before",
                        "credits_after", "credits_used",
                        "credits_cost")


def _is_valid_entry_amount(value):
    """مبلغ قيد صالح: عدد صحيح ≥ 0 (int أو float صحيح القيمة).

    bool/NaN/Inf/سالب/كسري/نصي كلها غير صالحة — الكاتب
    (record/record_generation_cost) لا ينتج إلا int ≥ 0
    (أو > 0 للإنفاق نفسه)، فغير ذلك سطر مزروع/تالف.
    """
    if isinstance(value, bool) or type(value) not in (int, float):
        return False
    if not math.isfinite(value) or value < 0:
        return False
    return float(value).is_integer()


def _entry_is_valid(entry):
    """قيد دفتر صالح للحساب؟ units إلزامية صالحة، وباقي
    حقول المبلغ إن وُجدت صالحة غير سالبة، ومدة موجبة."""
    if not _is_valid_entry_amount(entry.get("units")):
        return False
    for field in _ENTRY_AMOUNT_FIELDS[1:]:
        value = entry.get(field)
        if value is not None and not _is_valid_entry_amount(value):
            return False
    duration = entry.get("duration_seconds")
    if duration is not None:
        if isinstance(duration, bool) \
                or type(duration) not in (int, float) \
                or not math.isfinite(duration) or duration <= 0:
            return False
    return True


def ledger_path(studio_root):
    return os.path.join(studio_root, "runs", "cost-ledger.jsonl")


def record(studio_root, units, video, clips=None, when=None):
    """سجّل إنفاقًا فعليًا. يرجع القيد. يرفع ValueError لقيم غير صالحة."""
    if not (video or "").strip():
        raise ValueError("اسم الفيديو مطلوب: --video NAME")
    units = _int_value(units, "عدد الوحدات")
    if units <= 0:
        raise ValueError("عدد الوحدات يجب أن يكون أكبر من صفر")
    if clips is not None:
        clips = _int_value(clips, "عدد المقاطع")
        if clips <= 0:
            raise ValueError("عدد المقاطع يجب أن يكون أكبر من صفر")
    entry = {"date": when or time.strftime("%Y-%m-%d %H:%M"),
             "video": video.strip(),
             "clips": clips,
             "units": units}
    path = ledger_path(studio_root)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    line = (json.dumps(entry, ensure_ascii=False,
                       allow_nan=False) + "\n").encode("utf-8")
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
    try:
        os.write(fd, line)
    finally:
        os.close(fd)
    return entry


def history(studio_root):
    """اقرأ كل القيود (الأقدم أولًا). الأسطر التالفة تُتخطى."""
    path = ledger_path(studio_root)
    entries = []
    if not os.path.isfile(path):
        return entries
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                # حرفيات NaN/Infinity ليست JSON صالحًا — سطر
                # تالف يُتخطى كغيره ولا يسمّم المجاميع.
                entry = json.loads(
                    line, parse_constant=_raise_bad_constant)
            except ValueError:
                continue
            if isinstance(entry, dict) and "units" in entry:
                if not _entry_is_valid(entry):
                    # قيد بمبلغ bool/NaN/Inf/سالب/كسري:
                    # السطر تالف يُتخطى كله — لا يُحسب 1
                    # ولا صفرًا صامتًا، والسالب لا يمحو
                    # إنفاقًا حقيقيًا فيعيد فتح السقوف.
                    continue
                entries.append(entry)
    return entries


def totals(entries):
    """مجاميع السجل: عدد القيود والوحدات والمقاطع.

    وحدات/مقاطع bool/NaN/Inf/سالبة في قيود مُعطاة صراحةً
    خطأ واضح — لا مجموع مسموم، ولا True بوحدة واحدة،
    وقيد سالب لا يمحو إنفاقًا فيعيد فتح السقوف. قيود
    الملف السالبة تُتخطى أصلًا في history() قبل الوصول
    إلى هنا.
    """
    units = 0
    clips = 0
    for index, entry in enumerate(entries):
        for field in ("units", "clips"):
            if entry.get(field) is None:
                continue
            value = entry[field]
            if type(value) is float and math.isfinite(value) \
                    and not value.is_integer():
                raise ValueError(
                    "%s القيد entries[%d].%s كسرية غير صالحة: %r"
                    % ("وحدات" if field == "units" else "مقاطع",
                       index, field, value))
            amount = _int_value(
                value, "%s القيد entries[%d].%s"
                % ("وحدات" if field == "units" else "مقاطع",
                   index, field))
            if amount < 0:
                raise ValueError(
                    "%s القيد entries[%d].%s سالبة مرفوضة: %r "
                    "(قيد سالب يمحو الإنفاق ويعيد فتح السقوف)"
                    % ("وحدات" if field == "units" else "مقاطع",
                       index, field, value))
            if field == "units":
                units += amount
            else:
                clips += amount
    return {"entries": len(entries), "units": units,
            "clips": clips}


def format_history(entries):
    """نص عربي للسجل + المجاميع (bool/NaN/Inf خطأ واضح)."""
    totals(entries)  # تحقق صريح قبل أي تنسيق %d
    if not entries:
        return ("لا قيود إنفاق مسجلة بعد — سجّل أول توليد:\n"
                "  studio.py balance --record 120 "
                "--video 'اسم الفيديو' --clips 6")
    lines = ["سجل تكاليف Veo (%d قيود):" % len(entries)]
    for e in entries:
        clips = (" — %d مقاطع" % e["clips"]) if e.get("clips") else ""
        lines.append("  %s — %s: %d وحدة%s"
                     % (e.get("date") or "؟", e.get("video") or "؟",
                        e.get("units") or 0, clips))
    t = totals(entries)
    lines.append("المجموع: %d وحدة في %d قيود (%d مقطعًا)"
                 % (t["units"], t["entries"], t["clips"]))
    return "\n".join(lines)


# ============================================================
# تقدير التكلفة ودفتر الكريدت قبل/بعد كل توليد
# (جولة أنماط flow-agent §6.1/§9.1 + google-flow-mcp §6.1/§9.1)
#
# - جدول الأسعار مصدره `config/veo-budget.yaml` (يُعدَّل بسطر
#   واحد عند تقاعد نموذج أو تغيّر سعر)؛ والقيم أدناه هي
#   الافتراضي عند غياب الملف.
# - `record_generation_cost` يسجّل `credits_before` و
#   `credits_after` و`credits_used` و`credits_cost` مع كل عملية؛
#   والطلب الذي لم يُرجع قيمة خصم يُعلَّم «غير مؤكد»
#   (`credits_certain=False`) لا صفرًا مضللًا.
# - الدالة `record` القديمة أعلاه بلا مساس — واجهتها وسلوكها
#   كما هما حتى تبقى اختباراتها خضراء.
# ============================================================

# جدول الأسعار الافتراضي (كريدت) — من مركز مساعدة Flow.
DEFAULT_PRICE_TABLE = {
    "veo-3.1-lite": {"per_clip": 10},
    "veo-3.1-fast": {"per_clip": 20, "retires": "2026-12-05"},
    "veo-3.1-quality": {"per_clip": 100, "retires": "2026-12-05"},
    "omni-flash": {"per_second": 3, "per_second_360p": 1},
}

# أسماء مختصرة مقبولة للنموذج (تُطبَّع إلى مفتاح الجدول).
MODEL_ALIASES = {
    "lite": "veo-3.1-lite",
    "veo-lite": "veo-3.1-lite",
    "veo-3.1-lite": "veo-3.1-lite",
    "fast": "veo-3.1-fast",
    "veo-fast": "veo-3.1-fast",
    "veo-3.1-fast": "veo-3.1-fast",
    "quality": "veo-3.1-quality",
    "veo-quality": "veo-3.1-quality",
    "veo-3.1-quality": "veo-3.1-quality",
    "omni": "omni-flash",
    "omni-flash": "omni-flash",
    "omni-flash-1.2": "omni-flash",
}

# سعر Cloud بالدولار لكليب 8 ثوانٍ — بيانات فقط (لا يُستخدم
# تلقائيًا؛ طريق مطورين بمشروع سحابي وفوترة).
CLOUD_USD_PER_CLIP_8S = 3.20
# معامل تحويل تقديري كريدت ← دولار للتقارير (قابل للتعديل
# في veo-budget.yaml عبر `credit_usd_rate`).
DEFAULT_CREDIT_USD_RATE = 0.02

SUPPORTED_QUALITIES = ("360p", "720p")
# مدة الكليب المدعومة (ثوانٍ) — رفض صريح خارجها بلا تحويل.
MAX_CLIP_SECONDS = 10.0


def _studio_root_for_here():
    """جذر الاستوديو (مجلد lib الأب) — لمسار الإعدادات."""
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def default_budget_path(studio_root=None):
    """المسار الافتراضي لملف الميزانية."""
    root = studio_root or _studio_root_for_here()
    return os.path.join(root, "config", "veo-budget.yaml")


def _parse_budget_yaml_text(text):
    """محلّل YAML مصغّر لشكل veo-budget.yaml فقط (احتياطي إن
    غابت PyYAML): مفاتيح سلمية من مستوى واحد + قسم prices
    المتداخل مستوى واحد. يرجع قاموسًا."""
    import re
    data = {}
    prices = {}
    current_model = None
    for raw in text.splitlines():
        line = raw.rstrip()
        if not line.strip() or line.strip().startswith("#"):
            continue
        if not line.startswith((" ", "\t")):
            current_model = None
            m = re.match(r"^([A-Za-z_][A-Za-z0-9_]*):\s*(.*)$",
                         line.strip())
            if not m:
                continue
            key, value = m.group(1), m.group(2).strip()
            if key == "prices":
                data["prices"] = prices
                continue
            data[key] = _budget_scalar(value)
        else:
            stripped = line.strip()
            m = re.match(r"^([A-Za-z0-9_.\-]+):\s*(.*)$", stripped)
            if not m:
                continue
            key, value = m.group(1), m.group(2).strip()
            if current_model is None and value == "":
                current_model = key
                prices[current_model] = {}
            elif current_model is not None:
                prices[current_model][key] = _budget_scalar(value)
    if prices:
        data["prices"] = prices
    return data


def _budget_scalar(value):
    """قيمة سلمية من نص YAML مصغّر: عدد أو نص (باقتباس أو بدونه)."""
    if value == "":
        return ""
    if (len(value) >= 2 and value[0] == value[-1]
            and value[0] in ("\"", "'")):
        return value[1:-1]
    try:
        return int(value)
    except ValueError:
        try:
            return float(value)
        except ValueError:
            return value


def load_budget_config(path=None):
    """حمّل إعدادات الميزانية من veo-budget.yaml.

    بلا مسار: المسار الافتراضي (config/veo-budget.yaml بجانب
    الشجرة). ملف غائب ← القيم الافتراضية كلها. يرجع قاموسًا
    بمفاتيح: daily_cap_credits وper_task_cap_credits و
    warn_ratio وhard_stop_ratio وrenews وprices و
    cloud_usd_per_clip_8s وcredit_usd_rate. قيمة رقمية غير
    صالحة في الملف ترفع ValueError برسالة عربية (فشل صريح
    على إعداد مكسور بدل حساب على رقم وهمي).
    """
    config = {
        "daily_cap_credits": 50,
        "per_task_cap_credits": 20,
        "warn_ratio": 0.8,
        "hard_stop_ratio": 1.0,
        "renews": "2026-12-13",
        "prices": {k: dict(v)
                   for k, v in DEFAULT_PRICE_TABLE.items()},
        "cloud_usd_per_clip_8s": CLOUD_USD_PER_CLIP_8S,
        "credit_usd_rate": DEFAULT_CREDIT_USD_RATE,
    }
    path = path or default_budget_path()
    if not os.path.isfile(path):
        return config
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    try:
        import yaml
        raw = yaml.safe_load(text)
    except ImportError:
        raw = _parse_budget_yaml_text(text)
    if raw is None:
        return config
    if not isinstance(raw, dict):
        raise ValueError("ملف الميزانية غير صالح (يجب أن يكون "
                         "قاموسًا): %s" % path)
    for key in ("daily_cap_credits", "per_task_cap_credits"):
        if raw.get(key) is not None:
            # bool/NaN/Inf (ومنه YAML true/.nan/.inf) مرفوض
            # صراحةً: سقف inf يلغي البوابة، وTrue سقفٌ 1.
            value = _int_value(
                raw[key], "قيمة ملف الميزانية %s" % key)
            if value <= 0:
                raise ValueError("قيمة غير صالحة في ملف الميزانية "
                                 "%s: %s (يجب أن تكون موجبة)"
                                 % (key, value))
            config[key] = value
    for key in ("warn_ratio", "hard_stop_ratio",
                "cloud_usd_per_clip_8s", "credit_usd_rate"):
        if raw.get(key) is not None:
            config[key] = _float_value(
                raw[key], "قيمة ملف الميزانية %s" % key)
    if not 0 < config["warn_ratio"] <= 1.0:
        raise ValueError("قيمة غير صالحة في ملف الميزانية "
                         "warn_ratio: %s (بين 0 و1)"
                         % config["warn_ratio"])
    if raw.get("renews") is not None:
        config["renews"] = str(raw["renews"])
    prices = raw.get("prices")
    if isinstance(prices, dict):
        for model, spec in prices.items():
            key = normalize_model_name(model)
            if not isinstance(spec, dict):
                raise ValueError("سعر غير صالح للنموذج %s في ملف "
                                 "الميزانية" % model)
            merged = dict(config["prices"].get(key, {}))
            for field in ("per_clip", "per_second",
                          "per_second_360p"):
                if spec.get(field) is not None:
                    merged[field] = _int_value(
                        spec[field],
                        "سعر النموذج %s (%s)" % (model, field))
            if spec.get("retires") is not None:
                merged["retires"] = str(spec["retires"])
            config["prices"][key] = merged
    return config


def normalize_model_name(model):
    """طبّع اسم نموذج إلى مفتاح جدول الأسعار.

    يقبل الأسماء الكاملة والمختصرة (lite/fast/quality/omni)
    بلا حساسية لحالة الأحرف والمسافات. اسم مجهول يرفع
    ValueError برسالة عربية.
    """
    if not isinstance(model, str) or not model.strip():
        raise ValueError("اسم النموذج مطلوب")
    key = model.strip().lower().replace(" ", "-").replace("_", "-")
    if key in MODEL_ALIASES:
        return MODEL_ALIASES[key]
    raise ValueError("نموذج غير معروف: %s (المعروف: %s)"
                     % (model, ", ".join(sorted(
                         set(MODEL_ALIASES.values())))))


def estimate_generation_cost(model, duration_seconds, quality="720p",
                             price_table=None):
    """قدّر تكلفة توليد بالكريدت قبل الإرسال.

    model: اسم النموذج (كامل أو مختصر — انظر
    normalize_model_name). duration_seconds: مدة الكليب
    بالثوانٍ (0 < المدة ≤ 10). quality: "720p" أو "360p".
    النماذج per_clip (Lite/Fast/Quality) سعر ثابت للكليب؛
    وOmni بسعر للثانية (3 عند 720p و1 عند 360p) مضروبًا
    في المدة (سقف لأعلى عدد صحيح). يرجع int بالكريدت.
    يرفع ValueError عند نموذج/مدة/جودة غير مدعومة — رفض
    صريح قبل أي صرف، بلا تحويل صامت.
    price_table: جدول أسعار اختياري (للاختبار) — الافتراضي
    من veo-budget.yaml.
    """
    key = normalize_model_name(model)
    duration = _float_value(duration_seconds, "مدة الكليب")
    if duration not in (4, 6, 8, 10):
        raise ValueError("مدة الكليب غير مدعومة: %s ثانية "
                         "(المدعوم: 4/6/8/10 ثوانٍ)"
                         % (duration_seconds,))
    if quality not in SUPPORTED_QUALITIES:
        raise ValueError("جودة غير مدعومة: %s (المدعوم: %s)"
                         % (quality, "/".join(SUPPORTED_QUALITIES)))
    if price_table is None:
        table = load_budget_config()["prices"]
    else:
        table = price_table
    spec = table.get(key)
    if not isinstance(spec, dict):
        raise ValueError("لا يوجد سعر للنموذج %s في جدول الأسعار"
                         % key)
    if "per_clip" in spec:
        return _int_value(spec["per_clip"],
                          "سعر %s (per_clip)" % key)
    if "per_second" in spec:
        rate = spec["per_second"]
        if quality == "360p":
            rate = spec.get("per_second_360p", rate)
        rate = _float_value(rate, "سعر %s للثانية" % key)
        return int(math.ceil(rate * duration))
    raise ValueError("سعر غير صالح للنموذج %s في جدول الأسعار" % key)


def credits_to_usd(credits, usd_per_credit=None):
    """حوّل كريدت إلى دولار تقديري (للعرض في التقارير فقط).

    المعامل الافتراضي 0.02 دولار/كريدت (قابل للتعديل في
    veo-budget.yaml عبر credit_usd_rate) — تقديري لا سعر
    رسمي. يرجع float مقربًا لخانتين.
    """
    credits = _int_value(credits, "عدد الكريدت")
    rate = (DEFAULT_CREDIT_USD_RATE if usd_per_credit is None
            else _float_value(usd_per_credit, "معامل تحويل الكريدت"))
    return round(credits * rate, 2)


def record_generation_cost(studio_root, video, credits_before,
                           credits_after=None, credits_cost=None,
                           job_id=None, model=None,
                           duration_seconds=None, when=None):
    """سجّل تكلفة توليد واحدة قبل/بعد (دفتر أستاذ الكريدت).

    credits_before: الرصيد قبل التوليد (إلزامي، ≥0).
    credits_after: الرصيد بعده (إن عُرف). credits_cost:
    قيمة الخصم التي أعادها المزوّد (إن عُرفت).
    credits_used = before − after عند توفرهما، وإلا
    credits_cost عند توفره؛ وإن غابا معًا فالطلب «غير مؤكد»
    (credits_certain=False وcredits_used=None) — لا صفر
    مضلل. القيد يُلحق بنفس دفتر JSONL (`runs/cost-ledger.jsonl`)
    مع حقل `units` (المستخدم المؤكد أو 0 عند عدم التأكد)
    فيبقى `totals()` يعمل؛ ويُعكَس — best-effort — في مخزن
    SQLite الموحّد (`lib/job_registry`) عند وجود job_id.
    يرجع القيد. يرفع ValueError لقيم غير صالحة.
    """
    if not (video or "").strip():
        raise ValueError("اسم الفيديو مطلوب")
    # bool/NaN/Inf في أي رقم هنا خطأ واضح قبل أي كتابة —
    # duration_seconds كان يُكتب حرفيًا NaN/Infinity في JSONL.
    before = _int_value(credits_before, "الرصيد قبل التوليد")
    if before < 0:
        raise ValueError("الرصيد قبل التوليد لا يكون سالبًا")
    after = None
    if credits_after is not None:
        after = _int_value(credits_after, "الرصيد بعد التوليد")
        if after < 0:
            raise ValueError("الرصيد بعد التوليد لا يكون سالبًا")
    cost = None
    if credits_cost is not None:
        cost = _int_value(credits_cost, "قيمة الخصم")
        if cost <= 0:
            raise ValueError("قيمة الخصم يجب أن تكون أكبر من صفر")
    if duration_seconds is not None:
        duration_seconds = _float_value(duration_seconds,
                                        "مدة الكليب")
        if duration_seconds <= 0:
            raise ValueError("مدة الكليب يجب أن تكون أكبر من صفر")
        if duration_seconds == int(duration_seconds):
            duration_seconds = int(duration_seconds)
    if after is not None:
        used = before - after
        if used < 0:
            raise ValueError("الرصيد بعد التوليد أعلى من قبله "
                             "(%d ← %d) — قراءة غير متسقة"
                             % (before, after))
        certain = True
    elif cost is not None:
        used = cost
        certain = True
    else:
        used = None
        certain = False
    entry = {"date": when or time.strftime("%Y-%m-%d %H:%M"),
             "video": video.strip(),
             "credits_before": before,
             "credits_after": after,
             "credits_used": used,
             "credits_cost": cost,
             "credits_certain": certain,
             "credits_uncertain": not certain,
             # توافق مع totals(): الوحدات المؤكدة فقط.
             "units": used if used is not None else 0,
             "job_id": job_id,
             "model": model,
             "duration_seconds": duration_seconds}
    path = ledger_path(studio_root)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    line = (json.dumps(entry, ensure_ascii=False,
                       allow_nan=False) + "\n").encode("utf-8")
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
    try:
        os.write(fd, line)
    finally:
        os.close(fd)
    # عكس best-effort في مخزن SQLite الموحّد (لا يكسر التسجيل
    # إن تعذّر — الدفتر JSONL هو السجل الأساسي هنا)، لكن فشله
    # لا يُبتلع صامتًا (راتشت 2026-12-24): تحذير stderr يسمّي
    # المهمة حتى يُعرف أن العكس ناقص ولا يُظن مكتملًا.
    if job_id:
        try:
            from lib import job_registry as _jr
            _jr.record_generation(
                os.path.join(studio_root, "runs"), job_id,
                credits_before=before, credits_after=after,
                credits_used=used, credits_cost=cost,
                credits_spent=used,
                credits_certain=certain,
                model=model,
                duration_seconds=duration_seconds)
        except Exception as exc:
            print("⚠️ تعذّر عكس تكلفة التوليد في مخزن المهام "
                  "(job_id=%s): %s — دفتر JSONL هو السجل الأساسي"
                  % (job_id, exc), file=sys.stderr)
    return entry
