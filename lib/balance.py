#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""توقع رصيد Veo — `studio.py balance`.

يقرأ الرصيد المسجَّل في الإعداد (قسم `veo`: الرصيد الحالي
بالوحدات، وتاريخ التجديد، وتكلفة الفيديو اليومي) فيحسب: كم
يوم يكفي + تاريخ النفاد المتوقع + توصية (التحول لـ OpenMontage).

صراحة مهمة: الرصيد مسجَّل في الإعداد وليس حيًا من أي API —
لا يوجد واجهة رسمية لرصيد Flow/Veo؛ فحدّث `veo.balance_units`
في config.yaml يدويًا بعد كل توليد في Flow (أو مرّر
`--balance` في الأمر).

عمر الرقم (الجولة 6): كل تحديث للرصيد يسجَّل معه
`veo.updated_at` بصيغة ISO مع المنطقة الزمنية، ويُعرض عمر
الرقم دائمًا بجانب القيمة. رصيد بلا `updated_at` (إعداد قديم)
يُعامل كـ«غير معروف العمر» لا كخطأ؛ ورصيد أقدم من 24 ساعة
يُعتبر قديمًا ويُحذَّر منه — فقد يكون تغيّر بعد آخر توليد.

لا افتراضي لرقم المالك (ن4 — 2026-12-01): DEFAULT_BALANCE
وDEFAULT_RENEWS هما None — «غير مضبوط» لا رقمًا. رصيد غير
مضبوط لا يُحسب عليه أي توقع: `forecast` يرفع ValueError
برسالة «لم تُسجَّل قراءة رصيد بعد» بدل الحساب على رقم وهمي،
وتاريخ تجديد غير مضبوط يُعرض «غير مضبوط» بلا مقارنة معه.
"""
import contextlib
import datetime
import fcntl
import math
import os
import re

DEFAULT_BALANCE = None
DEFAULT_RENEWS = None
# رسالة الرصيد غير المضبوط (ن4): تُستخدم حيثما يُطلب توقع
# بلا قراءة رصيد مسجَّلة — بدل أي حساب على رقم وهمي.
UNSET_BALANCE_MSG = ("لم تُسجَّل قراءة رصيد بعد — حدّث "
                     "`veo.balance_units` بعد أول توليد في Flow")
# افتراضي التكلفة اليومية على تسعيرة Veo Lite المعتمدة
# (10 وحدات/كليب، حتى 5 كليبات = سقف 50/يوم) — لا تسعيرة
# Fast القديمة 100–140 التي كانت تظهر للمستخدم اليومي.
DEFAULT_COST_MIN = 10
DEFAULT_COST_MAX = 50
# رصيد أقدم من هذا يُعتبر قديمًا (الجولة 6): آخر توليد في Flow
# قد يكون غيّره، فلا يُعتمد عليه بلا تحديث.
VEO_STALE_HOURS = 24
# الجولة 8: رصيد أقدم من 7 أيام (أو مجهول العمر) يُحذَّر منه
# صراحةً في `balance` و`doctor --accounts` — الرقم غير موثوق
# إطلاقًا بعد أسبوع بلا تحديث.
VEO_AGE_WARN_DAYS = 7
VEO_AGE_WARN_HOURS = VEO_AGE_WARN_DAYS * 24
UNKNOWN_AGE_LABEL = "غير معروف العمر"
# سقوف عقلانية تمنع انهيار الحساب (timedelta ينفجر فوق ~2.7 مليون
# سنة): رصيد فوق 100 مليون وحدة أو تكلفة فوق مليون وحدة للفيديو
# ليست قيمًا حقيقية — تُرفض برسالة واضحة بدل تتبع استثناء.
MAX_BALANCE = 100_000_000
MAX_COST = 1_000_000


def _as_int(value, name):
    """حوّل قيمة عددية إلى int صحيح (يقبل int أو float صحيحًا
    أو نصًا رقميًا كما قد يأتي من config.yaml مقتبسًا).
    يرفع ValueError برسالة عربية عند أي قيمة غير عددية."""
    if isinstance(value, bool):
        raise ValueError(
            "%s غير صالح: %r (bool/NaN/Inf مرفوض صراحةً)"
            % (name, value))
    if isinstance(value, int):
        return value
    if type(value) is float and math.isfinite(value) \
            and value.is_integer():
        return int(value)
    if isinstance(value, str):
        text = value.strip()
        if text.lstrip("-").isdigit():
            return int(text)
    raise ValueError(
        "%s غير صالح: %r (bool/NaN/Inf وغير الرقمي مرفوض)"
        % (name, value))


def _finite_float(value, name):
    """رقم منتهٍ غير bool — نسبة تنبيه True كانت تُقرأ 1.0
    وNaN لا يحقق شرط المدى فيمرّ بلا تنبيه أبدًا."""
    if isinstance(value, bool):
        raise ValueError(
            "%s غير صالح: %r (bool/NaN/Inf مرفوض صراحةً)"
            % (name, value))
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        raise ValueError("%s غير صالح: %r" % (name, value))
    if not math.isfinite(number):
        raise ValueError(
            "%s غير صالح: %r (bool/NaN/Inf مرفوض صراحةً)"
            % (name, value))
    return number


def _arabic_count(n, one, two, few, many):
    """صيغة عربية للعدد: 1/2/3–10/11+ (مثال: ساعة/ساعتين/
    ساعات/ساعة)."""
    if n == 1:
        return one
    if n == 2:
        return two
    if 3 <= n <= 10:
        return "%d %s" % (n, few)
    return "%d %s" % (n, many)


def check_cap(expected_units, veo_cfg):
    """افحص إنفاق Veo متوقعًا مقابل السقف والرصيد المسجَّل.

    السقف (`veo.cap_units`): الحد الأقصى لوحدات Veo المسموح
    إنفاقها في عملية توليد واحدة (فيديو واحد). بلا سقف مضبوط:
    يُفحص الرصيد فقط. يرجع (مقبول؟، رسالة عربية).
    يرفع ValueError عند قيمة سقف/رصيد غير صالحة.
    """
    expected = _as_int(expected_units, "الإنفاق المتوقع")
    if expected <= 0:
        raise ValueError("الإنفاق المتوقع يجب أن يكون أكبر من صفر: %s"
                         % expected_units)
    veo_cfg = veo_cfg or {}
    checked_anything = False
    checked_cap = False
    checked_balance = False
    cap = veo_cfg.get("cap_units")
    if cap is not None:
        checked_anything = True
        checked_cap = True
        cap = _as_int(cap, "سقف الإنفاق")
        if cap <= 0:
            raise ValueError("سقف الإنفاق يجب أن يكون أكبر من صفر: %s"
                             % cap)
        if expected > cap:
            return (False,
                    "التوليد المتوقع (%d وحدة) يتجاوز سقف الإنفاق "
                    "(%d وحدة) — ارفع السقف بـ `balance --cap N` أو "
                    "قلّل عدد المقاطع" % (expected, cap))
    balance = veo_cfg.get("balance_units")
    if balance is not None:
        checked_anything = True
        checked_balance = True
        balance = _as_int(balance, "الرصيد")
        if expected > balance:
            return (False,
                    "التوليد المتوقع (%d وحدة) يتجاوز الرصيد المسجَّل "
                    "(%d وحدة) — حدّث الرصيد أو استخدم OpenMontage"
                    % (expected, balance))
    if not checked_anything:
        # الجولة 9: بلا سقف مضبوط ولا رصيد مسجَّل لم يُفحص شيء
        # أصلًا — فالرسالة القديمة «ضمن السقف والرصيد» كانت
        # تدّعي فحصًا لم يحدث. القبول هنا مقصود (المسارات
        # الحقيقية تفرض وجود الرصيد قبل الوصول إلى هنا)، لكن
        # الرسالة صارت صادقة.
        return (True,
                "لا سقف مضبوط ولا رصيد مسجَّل — الإنفاق المتوقع "
                "(%d وحدة) لم يُفحص مقابل شيء؛ سجّل الرصيد بـ "
                "`balance --set N` قبل الاعتماد عليه" % expected)
    # ن4: الرسالة تذكر فقط ما فُحص فعلًا — بلا رصيد مضبوط لا
    # تُدَّعى «ضمن الرصيد»، وبلا سقف لا تُدَّعى «ضمن السقف».
    if checked_cap and checked_balance:
        return (True, "الإنفاق المتوقع (%d وحدة) ضمن السقف والرصيد"
                % expected)
    if checked_cap:
        return (True,
                "الإنفاق المتوقع (%d وحدة) ضمن السقف (%d وحدة) — "
                "الرصيد غير مضبوط فلم يُفحص مقابل الرصيد"
                % (expected, cap))
    return (True, "الإنفاق المتوقع (%d وحدة) ضمن الرصيد المسجَّل "
                  "(%d وحدة)" % (expected, balance))


def ensure_config_file(config_path):
    """أنشئ config.yaml الغائب قبل أول حفظ فيه (ج3 — 2026-12-07).

    المستخدم الجديد بلا config.yaml إطلاقًا (setup.sh لا ينشئه
    — انظر ج4)، فكان `balance --set/--cap` يفشل بـErrno خام.
    ينسخ `config.example.yaml` المجاور إن وُجد (فيبقى الملف
    الجديد إعدادًا كاملًا موثقًا لا هيكلًا فارغًا)، وإلا يكتب
    حدًا أدنى سليمًا. يرجع True إن أنشأ الملف، وFalse إن كان
    موجودًا. يرفع OSError عند تعذّر الكتابة (يمرّرها المتصل
    برسالة عربية).
    """
    import os
    import shutil
    if os.path.isfile(config_path):
        return False
    parent = os.path.dirname(os.path.abspath(config_path))
    example = os.path.join(parent, "config.example.yaml")
    if os.path.isfile(example):
        shutil.copyfile(example, config_path)
        # مسارات النسخة: المثال يفترض ~/workspace/studio؛
        # فاضبطها على مجلد النسخة الفعلي حين يختلف (كما يفعل
        # setup.sh — ج5: بلا هذا كانت النسخة النظيفة تكتب
        # تشغيلاتها في شجرة المالك).
        studio_dir = os.path.dirname(os.path.abspath(config_path))
        if studio_dir != os.path.expanduser("~/workspace/studio"):
            with open(config_path, encoding="utf-8") as f:
                seeded = f.read()
            seeded = seeded.replace("~/workspace/studio", studio_dir)
            with open(config_path, "w", encoding="utf-8") as f:
                f.write(seeded)
    else:
        with open(config_path, "w", encoding="utf-8") as f:
            f.write("# إعدادات studio — أُنشئ تلقائيًا عند أول حفظ "
                    "رصيد (balance --set).\n")
    return True


@contextlib.contextmanager
def _config_lock(config_path):
    """قفل ملف حصري حول قراءة-تعديل-كتابة config.yaml.

    تراكم إنفاق Veo اليومي قراءة-تعديل-كتابة: بلا قفل يفقد
    تشغيلان متوازيان أحدهما فيُفتح السقف اليومي من جديد.
    نمط القفل نفسه في lib/queue.py وlib/job_registry.py.
    """
    lock_path = config_path + ".lock"
    fd = os.open(lock_path, os.O_RDWR | os.O_CREAT, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        fcntl.flock(fd, fcntl.LOCK_UN)
        os.close(fd)


def _write_config_text(config_path, text):
    """كتابة ذرية للإعداد (lib/strict: mkstemp عشوائي بنفس
    المجلد + fsync + os.replace + صلاحية 600) — لا اسم مؤقت
    متوقع قابل للسباق."""
    from lib import strict as _strict
    _strict.atomic_write_text(config_path, text)


def _render_veo_value(key, value):
    """تحقق من قيمة قسم veo وأعد صورتها النصية في YAML."""
    if isinstance(value, bool) or not isinstance(value, (int, str)):
        raise ValueError("قيمة غير صالحة للمفتاح %s: %r" % (key, value))
    if isinstance(value, str):
        if not value.strip() or "\n" in value or "\r" in value:
            raise ValueError("قيمة نصية غير صالحة للمفتاح %s" % key)
        rendered = value.strip()
        if rendered.lower() in ("nan", "+nan", "-nan", ".nan",
                                "inf", "+inf", "-inf", ".inf",
                                "+.inf", "-.inf", "infinity",
                                "+infinity", "-infinity",
                                "true", "false"):
            # نص يُكتب في YAML فيُقرأ لاحقًا NaN/Inf/bool.
            raise ValueError(
                "قيمة غير صالحة للمفتاح %s: %r "
                "(bool/NaN/Inf مرفوض صراحةً)" % (key, value))
        return rendered
    return str(value)


def _apply_veo_values(text, values):
    """طبّق قيمًا على قسم `veo` نصيًا (التعليقات تبقى).

    values: قاموس مرتب مفتاح ← قيمة (تُتحقق بـ
    _render_veo_value). قسم غائب يُنشأ في آخر الملف.
    يرجع النص الجديد — الكتابة نفسها على المستدعي
    (تحت القفل وذريًا).
    """
    for key, value in values.items():
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", key or ""):
            raise ValueError(
                "اسم مفتاح غير صالح في قسم veo: %r" % (key,))
        line = "  %s: %s" % (key, _render_veo_value(key, value))
        m = re.search(r"(?m)^veo:\n((?:  .*\n)*)", text)
        if not m or not m.group(1):
            if m:
                text = text[:m.end()] + line + "\n" + text[m.end():]
            else:
                text = text.rstrip("\n") + "\n\nveo:\n" + line + "\n"
        else:
            section = m.group(1)
            if re.search(r"(?m)^  %s:.*$" % re.escape(key), section):
                section = re.sub(r"(?m)^  %s:.*$" % re.escape(key),
                                 line, section)
            else:
                section = line + "\n" + section
            text = text[:m.start(1)] + section + text[m.end(1):]
    return text


def _veo_section_value(text, key):
    """القيمة الخام لمفتاح في قسم veo من نص الملف، أو None."""
    m = re.search(r"(?m)^veo:\n((?:  .*\n)*)", text)
    if not m or not m.group(1):
        return None
    km = re.search(r"(?m)^  %s:\s*(.+?)\s*$" % re.escape(key),
                   m.group(1))
    if not km:
        return None
    raw = km.group(1).strip()
    if len(raw) >= 2 and raw[0] == raw[-1] and raw[0] in ("\"", "'"):
        raw = raw[1:-1].strip()
    return raw


def _cairo_today(now=None):
    """تاريخ اليوم بتوقيت القاهرة (date) — حدّ السقف اليومي."""
    return datetime.date.fromisoformat(now_iso_cairo(now)[:10])


def _spent_base(spent_raw, date_raw, today):
    """أساس تراكم اليوم من قيم مخزنة خام.

    spent غائب ← 0. spent موجود غير صالح (bool/NaN/Inf/سالب/
    غير رقمي) ← ValueError: لا يُصفَّر صامتًا فيُفتح السقف،
    ولا يُكتب فوقه — البوابة ترفض القيمة نفسها عند القراءة
    فيبقى الحجب قائمًا حتى يُصلح الإعداد يدويًا.
    تاريخ أقدم من اليوم ← 0 (يوم جديد). تاريخ غائب/تالف/
    مستقبلي ← يُحتسب الإنفاق كله لليوم (fail-closed).
    """
    if spent_raw is None:
        return 0
    spent = _as_int(spent_raw, "إنفاق Veo اليوم "
                    "(veo.spent_today_units)")
    if spent < 0:
        raise ValueError(
            "إنفاق Veo اليوم سالب في الإعداد "
            "(veo.spent_today_units: %s) — مرفوض صراحةً" % spent)
    if date_raw is not None:
        try:
            stored_day = datetime.date.fromisoformat(
                str(date_raw).strip().strip("\"'")[:10])
        except ValueError:
            stored_day = None
        if stored_day is not None and stored_day < today:
            return 0
    return spent


def spent_today_units(veo_cfg, now=None):
    """إنفاق Veo المتراكم اليوم (بتوقيت القاهرة) من قسم veo.

    هذا ما تقرأه بوابة السقف اليومي في lib/daily.py: قيمة
    `spent_today_units` لا تُحتسب إلا بتاريخها
    `spent_today_date` — تاريخ أقدم يعني يومًا جديدًا (0)،
    وغياب التاريخ/تلفه يعني احتسابها لليوم fail-closed.
    قيمة bool/NaN/Inf/سالبة ترفع ValueError (لا صفر صامت
    يعيد فتح السقف).
    """
    if veo_cfg is None:
        return 0
    if not isinstance(veo_cfg, dict):
        raise ValueError("قسم veo في الإعداد ليس قاموسًا: %r"
                         % (veo_cfg,))
    date_raw = veo_cfg.get("spent_today_date")
    if isinstance(date_raw, datetime.datetime):
        date_raw = date_raw.date().isoformat()
    elif isinstance(date_raw, datetime.date):
        date_raw = date_raw.isoformat()
    return _spent_base(veo_cfg.get("spent_today_units"),
                       date_raw, _cairo_today(now))



def save_veo_value(key, value, config_path):
    """احفظ قيمة واحدة في قسم `veo` من config.yaml بتعديل نصي
    (لا إعادة كتابة YAML) حتى تبقى تعليقات الملف.

    key: اسم المفتاح (مثال cap_units) — حروف وأرقام وشرطة سفلية
    فقط. value: عدد صحيح أو نص بلا أسطر. القراءة-التعديل-
    الكتابة تحت قفل ملف حصري والكتابة ذرية (lib/strict)
    بصلاحية 600. يرجع True عند النجاح، ويرفع ValueError عند
    مفتاح/قيمة غير صالحة. يُنشئ config.yaml الغائب أولًا
    (ensure_config_file).
    """
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", key or ""):
        raise ValueError("اسم مفتاح غير صالح في قسم veo: %r" % (key,))
    _render_veo_value(key, value)  # تحقق قبل لمس القرص
    ensure_config_file(config_path)
    with _config_lock(config_path):
        with open(config_path, encoding="utf-8") as f:
            text = f.read()
        _write_config_text(
            config_path, _apply_veo_values(text, {key: value}))
    return True

def remove_veo_key(key, config_path):
    """أزل مفتاحًا من قسم `veo` في config.yaml (لإلغاء سقف
    مثلًا). تحت قفل ملف وكتابة ذرية بصلاحية 600. يرجع True
    عند النجاح (حتى إن لم يوجد المفتاح أصلًا)."""
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", key or ""):
        raise ValueError("اسم مفتاح غير صالح في قسم veo: %r" % (key,))
    ensure_config_file(config_path)
    with _config_lock(config_path):
        with open(config_path, encoding="utf-8") as f:
            text = f.read()
        m = re.search(r"(?m)^veo:\n((?:  .*\n)*)", text)
        if m and m.group(1):
            section = re.sub(r"(?m)^  %s:.*\n?" % re.escape(key), "",
                             m.group(1))
            text = text[:m.start(1)] + section + text[m.end(1):]
        _write_config_text(config_path, text)
    return True

def now_iso(now=None):
    """الآن بصيغة ISO مع المنطقة الزمنية (للتسجيل في config)."""
    if now is None:
        now = datetime.datetime.now().astimezone()
    elif now.tzinfo is None:
        now = now.astimezone()
    return now.isoformat()


def now_iso_cairo(now=None):
    """الآن بصيغة ISO بتوقيت القاهرة (للتسجيل في config).

    الجولة 8: `balance --set` والخصم التلقائي يختمان بتوقيت
    القاهرة صراحةً (+02:00 شتاءً / +03:00 صيفًا) لا بتوقيت
    نظام الـVM.
    """
    from zoneinfo import ZoneInfo
    cairo = ZoneInfo("Africa/Cairo")
    if now is None:
        now = datetime.datetime.now(tz=cairo)
    elif now.tzinfo is None:
        now = now.replace(tzinfo=cairo)
    else:
        now = now.astimezone(cairo)
    return now.isoformat()


def balance_age_warnings(updated_at, now=None):
    """تحذيرات عمر الرصيد الصريحة (الجولة 8): عمر مجهول (بلا
    `updated_at`) أو أقدم من 7 أيام. يرجع قائمة تحذيرات عربية
    (فارغة إن كان العمر معروفًا وأحدث من 7 أيام). تحذير الـ24
    ساعة («قديم») باقٍ منفصلًا في format_forecast وaccounts —
    هذه القائمة لا تكرره، وصياغة «مجهول العمر» بلا كلمة «قديم».
    """
    parsed = parse_updated_at(updated_at)
    if parsed is None:
        return ["عمر الرصيد غير معروف (لا يوجد updated_at في "
                "الإعداد) — حدّث الرصيد قبل الاعتماد عليه."]
    if now is None:
        now = datetime.datetime.now().astimezone()
    elif now.tzinfo is None:
        now = now.astimezone()
    hours = (now - parsed).total_seconds() / 3600.0
    if hours > VEO_AGE_WARN_HOURS:
        label, _, _ = balance_age(updated_at, now=now)
        return ["الرصيد أقدم من 7 أيام (%s بلا تحديث) — الرقم غير "
                "موثوق إطلاقًا؛ حدّثه من Flow قبل أي توليد جديد"
                % label]
    return []


def record_veo_spend(config_path, units, now=None):
    """سجّل إنفاق Veo فعليًا: اخصم من الرصيد المسجَّل وراكِم
    إنفاق اليوم في config.yaml (إصلاح 2026-12-21).

    قبل الإصلاح كان الخصم يمسّ `balance_units` وحده بينما
    بوابة السقف اليومي (lib/daily.py) تقرأ
    `veo.spent_today_units` الذي لا يكتبه أحد — فكل تشغيل
    يبدأ من صفر ويمرّ سقف 50 كريدت/يوم بلا تراكم. الآن
    يُكتب `spent_today_units` متراكمًا مع `spent_today_date`
    (تاريخ القاهرة؛ يوم جديد يصفّر الأساس) في الكتابة
    الذرية نفسها وتحت قفل ملف حصري، حتى لو غاب الرصيد
    المسجَّل أو فسد — الإنفاق الفعلي لا يضيع من السقف.

    يرجع الرصيد الجديد، أو None إن لم يكن رصيد صالح مسجَّل
    (لا خصم ممكن، لكن التراكم كُتب). يرفع ValueError عند
    وحدات غير صالحة (bool/NaN/Inf/سالب/صفر) أو إنفاق يوم
    مخزن غير صالح — بلا كتابة فوقه وبلا تصفير صامت.
    """
    units = _as_int(units, "الإنفاق")
    if units <= 0:
        raise ValueError("الإنفاق يجب أن يكون أكبر من صفر: %s" % units)
    today = _cairo_today(now)
    with _config_lock(config_path):
        with open(config_path, encoding="utf-8") as f:
            text = f.read()
        base = _spent_base(
            _veo_section_value(text, "spent_today_units"),
            _veo_section_value(text, "spent_today_date"), today)
        values = {
            "spent_today_units": base + units,
            "spent_today_date": '"%s"' % today.isoformat(),
        }
        new_balance = None
        balance_raw = _veo_section_value(text, "balance_units")
        if balance_raw is not None:
            try:
                balance = _as_int(balance_raw, "الرصيد")
            except ValueError:
                balance = None
            if balance is not None and balance >= 0:
                new_balance = max(0, balance - units)
                values["balance_units"] = new_balance
                values["updated_at"] = now_iso_cairo(now)
        _write_config_text(
            config_path, _apply_veo_values(text, values))
    return new_balance

def parse_updated_at(value):
    """حوّل قيمة `veo.updated_at` إلى datetime واعٍ بالمنطقة،
    أو None إن غابت أو كانت غير صالحة (إعداد قديم — «غير
    معروف العمر» لا خطأ). يقبل نص ISO أو datetime جاهزًا —
    PyYAML قد يحوّل الطابع غير المقتبس في config.yaml إلى
    datetime عند القراءة."""
    if isinstance(value, datetime.datetime):
        parsed = value
    elif isinstance(value, str) and value.strip():
        try:
            parsed = datetime.datetime.fromisoformat(value.strip())
        except ValueError:
            return None
    else:
        return None
    if parsed.tzinfo is None:
        # بلا منطقة زمنية: اعتبرها توقيتًا محليًا.
        parsed = parsed.astimezone()
    return parsed


def balance_age(updated_at, now=None):
    """عمر الرصيد: يرجع (التسمية العربية، الساعات float أو None،
    قديم؟). بلا تاريخ صالح: («غير معروف العمر»، None، False)."""
    parsed = parse_updated_at(updated_at)
    if parsed is None:
        return UNKNOWN_AGE_LABEL, None, False
    if now is None:
        now = datetime.datetime.now().astimezone()
    elif now.tzinfo is None:
        now = now.astimezone()
    seconds = (now - parsed).total_seconds()
    if seconds < 0:
        return "الآن", 0.0, False
    hours = seconds / 3600.0
    if hours < 1:
        label = "منذ أقل من ساعة"
    elif hours < 24:
        label = "منذ " + _arabic_count(
            int(hours), "ساعة واحدة", "ساعتين", "ساعات", "ساعة")
    else:
        days = int(hours // 24)
        label = "منذ " + _arabic_count(
            days, "يوم واحد", "يومين", "أيام", "يومًا")
    return label, hours, hours > VEO_STALE_HOURS


def age_label(updated_at, now=None):
    """تسمية عمر الرصيد فقط (اختصار لـ balance_age)."""
    label, _, _ = balance_age(updated_at, now=now)
    return label


def is_balance_stale(updated_at, now=None,
                     stale_hours=VEO_STALE_HOURS):
    """هل الرصيد قديم (أقدم من stale_hours)؟ بلا تاريخ صالح:
    False — «غير معروف» ليس «قديمًا»."""
    stale_hours = _finite_float(stale_hours, "حد قدم الرصيد")
    parsed = parse_updated_at(updated_at)
    if parsed is None:
        return False
    if now is None:
        now = datetime.datetime.now().astimezone()
    elif now.tzinfo is None:
        now = now.astimezone()
    return (now - parsed).total_seconds() > stale_hours * 3600


def record_balance_update(veo, balance_units=None, now=None):
    """سجّل تحديثًا للرصيد: يرجع نسخة جديدة من قسم veo فيها
    `updated_at` (ISO مع المنطقة الزمنية)، و`balance_units`
    الجديد إن مُرّر. لا يعدّل القاموس الأصلي."""
    updated = dict(veo or {})
    if balance_units is not None:
        updated["balance_units"] = _as_int(balance_units, "الرصيد")
    updated["updated_at"] = now_iso(now)
    return updated


def forecast(balance_units, renews, cost_min, cost_max,
             today=None, updated_at=None, now=None, cap_units=None):
    """احسب التوقع. today: تاريخ date (الافتراضي: اليوم).
    updated_at: وقت آخر تحديث للرصيد (ISO) — يُحمل في النتيجة
    مع تسمية عمره وعلامة القدم؛ وnow: لحظة «الآن» لحساب العمر
    (للاختبار؛ الافتراضي: الآن). cap_units: سقف الإنفاق لكل
    توليد (يُعرض فقط — لا يغيّر التوقع). يرجع قاموسًا بالأيام
    (أسوأ/متوسط/أفضل حالة) وتواريخ النفاد والتوصية. رصيد غير
    مضبوط (None) يرفع ValueError برسالة «لم تُسجَّل قراءة رصيد
    بعد» — لا حساب على رقم وهمي؛ وتاريخ تجديد غير مضبوط
    (None) يُقبل: تُحسب الأيام من الرصيد الحقيقي، و`renews`
    و`days_to_renew` هما None، والتوصية تطلب ضبطه صراحةً."""
    if balance_units is None:
        raise ValueError(UNSET_BALANCE_MSG)
    balance_units = _as_int(balance_units, "الرصيد")
    cost_min = _as_int(cost_min, "أقل تكلفة")
    cost_max = _as_int(cost_max, "أعلى تكلفة")
    if cap_units is not None:
        # كان يُحمل في النتيجة خامًا: cap=NaN/True يلوّث أي
        # حالة JSON لاحقة ويُعرض كسقف وهمي.
        cap_units = _as_int(cap_units, "سقف الإنفاق")
    if balance_units < 0:
        raise ValueError("الرصيد غير صالح: %s" % balance_units)
    if balance_units > MAX_BALANCE:
        raise ValueError("الرصيد غير صالح (فوق الحد %d): %s"
                         % (MAX_BALANCE, balance_units))
    if cost_min <= 0 or cost_max < cost_min:
        raise ValueError("تكلفة الفيديو اليومي غير صالحة: %s–%s"
                         % (cost_min, cost_max))
    if cost_max > MAX_COST:
        raise ValueError("تكلفة الفيديو اليومي غير صالحة (فوق الحد %d): %s"
                         % (MAX_COST, cost_max))
    if renews is None:
        renews_date = None
    else:
        try:
            renews_date = datetime.date.fromisoformat(renews)
        except (ValueError, TypeError, AttributeError):
            raise ValueError("تاريخ التجديد غير صالح (YYYY-MM-DD): %s"
                             % renews)
    today = today or datetime.date.today()
    age_text, age_hours, stale = balance_age(updated_at, now=now)
    avg_cost = (cost_min + cost_max) / 2.0
    days_avg = balance_units / avg_cost
    days_worst = balance_units / cost_max
    days_best = balance_units / cost_min
    depletion_avg = today + datetime.timedelta(days=int(days_avg))
    depletion_worst = today + datetime.timedelta(days=int(days_worst))
    depletion_best = today + datetime.timedelta(days=int(days_best))
    if renews_date is None:
        days_to_renew = None
        recommendation = (
            "الرصيد يكفي %.1f يومًا في المتوسط (أسوأ حالة %.1f، "
            "أفضل حالة %.1f)؛ تاريخ التجديد غير مضبوط — حدّث "
            "`veo.renews` في config.yaml بعد معرفة موعد التجديد."
            % (days_avg, days_worst, days_best))
    else:
        days_to_renew = (renews_date - today).days
        if depletion_avg < renews_date:
            recommendation = (
                "الرصيد سيكفي حتى %s تقريبًا؛ بعدها الفيديوهان "
                "OpenMontage بلا رصيد حتى التجديد في %s."
                % (depletion_avg.isoformat(), renews_date.isoformat()))
        else:
            recommendation = (
                "الرصيد يكفي حتى موعد التجديد في %s — لا حاجة "
                "لتغيير خطة النشر." % renews_date.isoformat())
    return {
        "balance_units": balance_units,
        "renews": (renews_date.isoformat() if renews_date is not None
                   else None),
        "cost_min": cost_min,
        "cost_max": cost_max,
        "cost_avg": round(avg_cost, 1),
        "cap_units": cap_units,
        "today": today.isoformat(),
        "days_avg": round(days_avg, 1),
        "days_worst": round(days_worst, 1),
        "days_best": round(days_best, 1),
        "depletion_avg": depletion_avg.isoformat(),
        "depletion_worst": depletion_worst.isoformat(),
        "depletion_best": depletion_best.isoformat(),
        "days_to_renew": days_to_renew,
        "recommendation": recommendation,
        "recorded_not_live": True,
        "updated_at": updated_at,
        "evaluated_at": (now if now is not None else
                         datetime.datetime.now().astimezone()
                         ).isoformat(),
        "age_label": age_text,
        "age_hours": age_hours,
        "stale": stale,
    }


def format_forecast(result):
    """نص عربي للتوقع مع التنبيه الصريح أنه مسجَّل لا حي، وعمر
    الرقم دائمًا بجانب القيمة (الجولة 6). رصيد غير مضبوط
    (None) يرجع رسالة «لم تُسجَّل قراءة رصيد بعد» بلا أي
    حساب؛ وتاريخ تجديد غير مضبوط يُعرض «غير مضبوط»."""
    if result.get("balance_units") is None:
        return ("== توقع رصيد Veo ==\n%s\n" % UNSET_BALANCE_MSG)
    age_text = result.get("age_label")
    if age_text is None:
        age_text, _, _ = balance_age(result.get("updated_at"))
    if result.get("renews") is None:
        balance_line = ("الرصيد المسجَّل: %d وحدة "
                        "(تاريخ التجديد: غير مضبوط)"
                        % result["balance_units"])
    else:
        balance_line = ("الرصيد المسجَّل: %d وحدة (يتجدد في %s — بعد "
                        "%d يومًا)"
                        % (result["balance_units"], result["renews"],
                           result["days_to_renew"]))
    lines = [
        "== توقع رصيد Veo ==",
        balance_line,
        "عمر الرقم: %s" % age_text,
    ]
    if result.get("cap_units") is not None:
        lines.append(
            "سقف الإنفاق: %d وحدة كحد أقصى لكل توليد Veo (فيديو "
            "واحد) — أي توليد متوقع فوقه يُرفض تلقائيًا."
            % result["cap_units"])
    # الجولة 8: تحذير صريح لعمر مجهول أو أقدم من 7 أيام.
    age_warnings = balance_age_warnings(
        result.get("updated_at"),
        now=parse_updated_at(result.get("evaluated_at")))
    untrusted = bool(age_warnings)
    if result.get("stale") and not untrusted:
        lines.append(
            "تحذير: الرصيد قديم (أكثر من 24 ساعة بلا تحديث) — "
            "قد يكون تغيّر بعد آخر توليد في Flow؛ حدّث "
            "veo.balance_units في config.yaml قبل الاعتماد عليه.")
    for warning in age_warnings:
        lines.append("تحذير: %s" % warning)
    if untrusted:
        lines.append(
            "التوقع التالي حسابي فقط على رقم غير موثوق — لا تبنِ "
            "عليه قرار إنفاق قبل تحديث الرصيد من Flow.")
    lines += [
        "تكلفة فيديو Veo اليومي: %d–%d وحدة (متوسط %.0f)"
        % (result["cost_min"], result["cost_max"],
           result["cost_avg"]),
        "يكفي: %.1f يومًا في المتوسط (أسوأ حالة %.1f، أفضل "
        "حالة %.1f)" % (result["days_avg"], result["days_worst"],
                        result["days_best"]),
        "تاريخ النفاد المتوقع: %s (أسوأ حالة %s، أفضل حالة %s)"
        % (result["depletion_avg"], result["depletion_worst"],
           result["depletion_best"]),
        ("التوصية (مشروطة بتحديث الرقم): %s"
         % result["recommendation"]) if untrusted
        else "التوصية: %s" % result["recommendation"],
        "",
        "تنبيه: هذا الرصيد مسجَّل في الإعداد وليس حيًا من API — "
        "حدّث veo.balance_units في config.yaml بعد كل توليد "
        "في Flow.",
    ]
    return "\n".join(lines) + "\n"


# ============================================================
# بوابة ميزانية الكريدت قبل كل توليد
# (جولة أنماط flow-agent §6.1/§9.1 + google-flow-mcp §9.1)
#
# `check_budget` هي الفحص الذي يستدعيه أي عامل قبل أي توليد
# مدفوع: سقف لكل مهمة + سقف يومي + تنبيه عند نسبة قابلة
# للإعداد + إيقاف صلب عند 100%. القيم الافتراضية اقتراح
# بانتظار تأكيد المستخدم (سقف يومي 50 = 5 كليبات Lite، سقف
# لكل مهمة 20، تنبيه 80%، إيقاف 100%) وتُقرأ من
# `config/veo-budget.yaml` عند تمرير budget_path.
# `check_cap` القديم أعلاه باقٍ كما هو: سقف كل توليد
# (`veo.cap_units`) + الرصيد المسجَّل — والبوابة الجديدة
# تُستدعى قبله، لا بدلًا منه.
# ============================================================

# القيم الافتراضية المقترحة (بانتظار تأكيد المستخدم) — مطابقة
# لملف config/veo-budget.yaml.
DEFAULT_DAILY_CREDIT_CAP = 50
DEFAULT_PER_TASK_CREDIT_CAP = 20
DEFAULT_WARN_RATIO = 0.8
HARD_STOP_RATIO = 1.0


def _resolve_budget_caps(budget_path):
    """سقوف الميزانية: من ملف veo-budget.yaml إن مُرّر مساره،
    وإلا القيم الافتراضية المقترحة أعلاه."""
    if budget_path is None:
        return {"daily_cap": DEFAULT_DAILY_CREDIT_CAP,
                "per_task_cap": DEFAULT_PER_TASK_CREDIT_CAP,
                "warn_ratio": DEFAULT_WARN_RATIO}
    from lib import cost_ledger as _ledger
    config = _ledger.load_budget_config(budget_path)
    return {"daily_cap": config["daily_cap_credits"],
            "per_task_cap": config["per_task_cap_credits"],
            "warn_ratio": config["warn_ratio"]}


def check_budget(estimated_credits, daily_cap=None,
                 per_task_cap=None, spent_today=0, warn_ratio=None,
                 balance_units=None, budget_path=None):
    """افحص طلب توليد مقدَّر مقابل ميزانية الكريدت قبل إرساله.

    estimated_credits: التكلفة المقدَّرة بالكريدت (من
    `cost_ledger.estimate_generation_cost`) — إلزامية موجبة.
    daily_cap / per_task_cap: السقف اليومي وسقف المهمة —
    الافتراضي من veo-budget.yaml (50 / 20). spent_today:
    ما أُنفق اليوم بالكريدت (من دفتر التكلفة). warn_ratio:
    نسبة التنبيه (الافتراضي 0.8). balance_units: الرصيد
    المسجَّل إن عُرف (يُرفض الطلب إن تجاوزه). budget_path:
    مسار ملف ميزانية بديل (للاختبار).
    يرجع (مقبول؟، رسالة عربية). الترتيب: سقف المهمة، ثم
    السقف اليومي (إيقاف صلب عند 100%)، ثم الرصيد، ثم
    التنبيه عند بلوغ النسبة (قبول مع تحذير). يرفع ValueError
    عند تقدير/سقف غير صالح.
    """
    estimated = _as_int(estimated_credits, "التكلفة المقدَّرة")
    if estimated <= 0:
        raise ValueError("التكلفة المقدَّرة يجب أن تكون أكبر "
                         "من صفر: %s" % estimated_credits)
    caps = _resolve_budget_caps(budget_path)
    daily = (caps["daily_cap"] if daily_cap is None
             else _as_int(daily_cap, "السقف اليومي"))
    per_task = (caps["per_task_cap"] if per_task_cap is None
                else _as_int(per_task_cap, "سقف المهمة"))
    ratio = (caps["warn_ratio"] if warn_ratio is None
             else _finite_float(warn_ratio, "نسبة التنبيه"))
    ratio = _finite_float(ratio, "نسبة التنبيه")
    if daily <= 0 or per_task <= 0:
        raise ValueError("سقوف الميزانية يجب أن تكون موجبة")
    if not 0 < ratio <= 1.0:
        raise ValueError("نسبة التنبيه يجب أن تكون بين 0 و1: %s"
                         % ratio)
    spent = _as_int(spent_today, "الإنفاق اليوم")
    if spent < 0:
        raise ValueError("الإنفاق اليوم لا يكون سالبًا")
    if estimated > per_task:
        return (False,
                "التوليد المقدَّر (%d كريدت) يتجاوز سقف المهمة "
                "(%d كريدت) — قلّل المدة/الجودة أو ارفع السقف "
                "في config/veo-budget.yaml" % (estimated, per_task))
    projected = spent + estimated
    if projected > daily:
        return (False,
                "التوليد المقدَّر (%d كريدت) يتجاوز السقف اليومي "
                "(%d كريدت؛ أُنفق اليوم %d) — إيقاف صلب عند "
                "100%%؛ أجّل التوليد ليوم آخر"
                % (estimated, daily, spent))
    if balance_units is not None:
        balance = _as_int(balance_units, "الرصيد")
        if estimated > balance:
            return (False,
                    "التوليد المقدَّر (%d كريدت) يتجاوز الرصيد "
                    "المسجَّل (%d كريدت) — حدّث الرصيد أو استخدم "
                    "OpenMontage" % (estimated, balance))
    used_ratio = projected / daily if daily else 0.0
    if used_ratio >= ratio:
        return (True,
                "تحذير: التوليد المقدَّر (%d كريدت) يبلغ بالإنفاق "
                "اليوم إلى %d%% من السقف اليومي (%d من %d كريدت) — "
                "مسموح لكن راجع الميزانية قبل توليدات أخرى"
                % (estimated, int(used_ratio * 100), projected,
                   daily))
    return (True,
            "التوليد المقدَّر (%d كريدت) ضمن الميزانية "
            "(%d من %d كريدت اليوم)"
            % (estimated, projected, daily))


def stored_balance(veo_cfg, now=None):
    """قراءة الرصيد المخزَّنة (الفورية) — للفحص السريع قبل كل طلب.

    veo_cfg: قسم `veo` من الإعداد. يرجع قاموسًا فيه
    balance_units وupdated_at وage_label وage_hours وstale
    وsource="stored" (مسجَّل لا حي — لا يوجد API رسمي لرصيد
    Flow). رصيد غير مضبوط ← balance_units=None.
    """
    veo_cfg = veo_cfg or {}
    label, hours, stale = balance_age(veo_cfg.get("updated_at"),
                                      now=now)
    units = veo_cfg.get("balance_units")
    if units is not None:
        # لا يُمرَّر bool/NaN/Inf خامًا لمن يفحص قبل كل طلب.
        units = _as_int(units, "الرصيد")
    return {"balance_units": units,
            "updated_at": veo_cfg.get("updated_at"),
            "age_label": label,
            "age_hours": hours,
            "stale": stale,
            "source": "stored"}


def refresh_balance(veo_cfg, new_units, now=None):
    """حدّث الرصيد المخزَّن بقراءة حية (يدوية/مجدولة).

    new_units: الرصيد الفعلي المقروء من Flow يدويًا (لا يوجد
    API حي — القراءة الحية هنا تعني: المستخدم/الكرون يقرأ
    الرقم من Flow ويمرّره). يرجع نسخة جديدة من قسم veo فيها
    الرصيد الجديد + updated_at + source="live". لا يعدّل
    القاموس الأصلي.
    """
    updated = record_balance_update(veo_cfg, new_units, now=now)
    updated["source"] = "live"
    return updated
