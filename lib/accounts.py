#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""فحوصات الحسابات — `studio.py doctor --accounts` (قراءة فقط).

خمسة فحوصات منفصلة عن فحوصات البيئة الـ24، بعدّادها الخاص:

1. صفحة فيسبوك: معرّف الصفحة من الإعداد + قراءة آخر المنشورات
   عبر facebook-cli (نفس مسار `analyze` — قراءة فقط). أي تعذر
   قراءة يُبلَّغ تحذيرًا لا خطأً (قد يكون بطاقة موافقة عابرة أو
   شبكة)، أما غياب معرّف الصفحة نفسه فخطأ.
2. توكن يوتيوب: الملف موجود وصالح وفيه refresh_token والنطاق
   youtube.upload. وضع الاختبار (Testing) يُنهي صلاحية التوكن
   بعد 7 أيام من الموافقة — التقدير من تاريخ إنشاء الملف،
   والتحذير عند 3 أيام، والخطأ عند يومين أو أقل (الجولة 6:
   يومان لا يكفيان للانتظار — أعد الموافقة فورًا)، والخطأ
   عند الانتهاء. إعادة الموافقة عبر `studio.py youtube-reauth`
   (نفس تبادل OAuth في `youtube-auth`).
3. رصيد Veo المسجَّل: من قسم `veo` في الإعداد (ليس حيًا من API)
   + توقع الأيام من `balance.forecast`؛ والتحذير عند رصيد أقل
   من فيديو Veo واحد (120 وحدة)، وعندما يكون الرصيد قديمًا
   (أكثر من 24 ساعة بلا تحديث — الجولة 6)؛ وعمر الرقم يُعرض
   دائمًا. رصيد بلا `updated_at` يُعرض «غير معروف العمر» مع
   تحذير صريح (الجولة 8)، وكذلك رصيد أقدم من 7 أيام.
4. توكن TikTok (الجولة 9): فحص ملف فقط — مربوط/غير مربوط —
   بلا أي شبكة وبلا أي محاولة رفع أو نشر. غيابه تحذير
   (منصة إضافية اختيارية)، وتلفه خطأ.
5. توكن Instagram (الجولة 9، وحالة «ناقص إعداد» في جولة
   v0.1.39): مثل TikTok تمامًا — فحص ملف فقط، بلا شبكة وبلا
   رفع أو نشر — إضافة إلى معرّف الحساب من الإعداد: توكن
   موجود بلا معرّف حساب = «ناقص إعداد» (تحذير)، لأن الرفع
   سيفشل بلا معرّف رغم أن التوكن مربوط.

لا يكتب شيئًا ولا ينشر شيئًا — قراءة ملفات واستدعاء قراءة واحد.
"""
import datetime
import json
import os
import sys

from lib import analyze as analyze_lib
from lib import balance as balance_lib
from lib import publish as publish_lib
from lib import social_publish as social_lib

TESTING_TOKEN_DAYS = 7
TOKEN_WARN_DAYS = 3
# الجولة 6: يومان أو أقل على الانتهاء = خطأ لا تنبيهًا — لا
# وقت للانتظار قبل أن يتوقف الرفع على يوتيوب.
TOKEN_ERROR_DAYS = 2
VEO_ONE_VIDEO_UNITS = 120
YT_UPLOAD_SCOPE = "https://www.googleapis.com/auth/youtube.upload"
# المسار الافتراضي لتوكن يوتيوب خارج شجرة المستودع (ع4 — 2026-12-01):
# التوكن سرّ، فلا يعيش داخل مجلد منشور. المسار القديم داخل
# المستودع يُقبل كبديل قديم فقط حتى لا ينكسر توكن موجود.
DEFAULT_TOKEN_PATH = "~/.config/qisas-studio/youtube-token.json"
LEGACY_TOKEN_PATH = "~/workspace/studio/youtube-token.json"


def _check(name, ok, level, detail, fix=""):
    return {"name": name, "ok": ok, "level": level,
            "detail": detail, "fix": fix}


def check_facebook_page(cfg, runner=None):
    """صفحة فيسبوك: المعرّف + قراءة آخر المنشورات."""
    name = "صفحة فيسبوك (قراءة المنشورات)"
    page_id = str((cfg.get("publish") or {}).get("page_id") or "").strip()
    if not page_id:
        return _check(name, False, "error",
                      "معرّف الصفحة مفقود في الإعداد",
                      "اضبط publish.page_id في config.yaml "
                      "أو عبر `studio.py init --page-id`")
    if not page_id.isdigit():
        return _check(name, False, "error",
                      "معرّف الصفحة ليس أرقامًا: %s" % page_id,
                      "صحّح publish.page_id في config.yaml")
    fb = publish_lib.find_facebook_bin()
    if not fb:
        return _check(name, False, "warn",
                      "facebook-cli غير متاح — لا يمكن التحقق من الصفحة",
                      "ثبّت facebook-cli أو أكمل الربط (انظر README)")
    entry, reason = analyze_lib.fb_last_video(fb, page_id, run=runner)
    if entry is not None:
        caption = (entry.get("caption") or "")[:40]
        views = entry.get("views")
        detail = "الصفحة متاحة — آخر منشور: %s" % (caption or
                                                    entry.get("object_id")
                                                    or "؟")
        if views is not None:
            detail += " (%s مشاهدة)" % views
        return _check(name, True, "error", detail)
    return _check(name, False, "warn",
                  "تعذر قراءة منشورات الصفحة: %s" % (reason or "؟"),
                  "تحقق من الاتصال وصلاحيات الصفحة ثم أعد الفحص")


def check_youtube_token(cfg, today=None):
    """توكن يوتيوب: الصلاحية وعمر الموافقة في وضع الاختبار."""
    name = "توكن يوتيوب (OAuth)"
    today = today or datetime.date.today()
    configured = (cfg.get("publish") or {}).get("youtube_token")
    token_path = os.path.expanduser(configured or DEFAULT_TOKEN_PATH)
    if not configured and not os.path.isfile(token_path):
        # البديل القديم يُفحص فقط عند غياب مسار صريح في الإعداد:
        # مسار صريح مفقود يُبلَّغ مفقودًا ولا يُستبدل بصمت بملف
        # آخر (وإلا أخفى الفحص غياب التوكن المُعدّ).
        legacy_path = os.path.expanduser(LEGACY_TOKEN_PATH)
        if os.path.isfile(legacy_path):
            print("تنبيه: توكن يوتيوب في موقعه القديم داخل المستودع "
                  "(%s) — انقله إلى %s"
                  % (legacy_path, token_path), file=sys.stderr)
            token_path = legacy_path
    if not os.path.isfile(token_path):
        return _check(name, False, "warn",
                      "لا يوجد توكن يوتيوب — النشر على يوتيوب يدوي",
                      "أكمل `studio.py youtube-reauth` مرة واحدة")
    try:
        with open(token_path, encoding="utf-8") as f:
            data = json.load(f)
    except (ValueError, OSError) as e:
        return _check(name, False, "error",
                      "ملف التوكن تالف أو غير مقروء: %s" % e,
                      "احذفه وأعد `studio.py youtube-reauth`")
    if not isinstance(data, dict) or not data.get("refresh_token"):
        return _check(name, False, "error",
                      "التوكن بلا refresh_token — لا يمكن تجديده",
                      "أعد `studio.py youtube-reauth`")
    scopes = data.get("scopes") or []
    if YT_UPLOAD_SCOPE not in scopes:
        return _check(name, False, "warn",
                      "التوكن بلا نطاق youtube.upload — الرفع سيفشل",
                      "أعد `studio.py youtube-reauth` بنطاق الرفع")
    # وضع الاختبار: صلاحية التوكن 7 أيام من الموافقة (تاريخ إنشاء
    # الملف هو أقرب تقدير للموافقة — لا حقل تاريخ في الملف).
    mtime = datetime.datetime.fromtimestamp(
        os.path.getmtime(token_path)).date()
    days_left = TESTING_TOKEN_DAYS - (today - mtime).days
    expires = mtime + datetime.timedelta(days=TESTING_TOKEN_DAYS)
    if days_left <= 0:
        return _check(name, False, "error",
                      "انتهت صلاحية توكن يوتيوب (وضع الاختبار: 7 أيام "
                      "من %s)" % mtime.isoformat(),
                      "أعد الموافقة عبر `studio.py youtube-reauth`")
    if days_left <= TOKEN_ERROR_DAYS:
        # الجولة 6: يومان أو أقل = خطأ — أعد الموافقة فورًا قبل
        # أن يتوقف الرفع على يوتيوب.
        return _check(name, False, "error",
                      "توكن يوتيوب ينتهي خلال %d %s (حوالي %s) — "
                      "أعد الموافقة فورًا قبل توقف الرفع"
                      % (days_left, "يوم" if days_left == 1 else "يومين",
                         expires.isoformat()),
                      "أعد الموافقة الآن عبر "
                      "`studio.py youtube-reauth` (نفس خطوات "
                      "`youtube-auth`)")
    if days_left <= TOKEN_WARN_DAYS:
        return _check(name, False, "warn",
                      "توكن يوتيوب ينتهي خلال %d %s (حوالي %s) — "
                      "أعد الموافقة قريبًا"
                      % (days_left, "يوم" if days_left == 1 else "أيام",
                         expires.isoformat()),
                      "أعد الموافقة عبر `studio.py youtube-reauth`")
    return _check(name, True, "error",
                  "توكن يوتيوب ساري — ينتهي خلال %d أيام (حوالي %s؛ "
                  "التقدير من تاريخ إنشاء الملف)"
                  % (days_left, expires.isoformat()))


def check_veo_balance(cfg, today=None, now=None):
    """رصيد Veo المسجَّل + توقع الأيام + عمر الرقم.

    now: لحظة «الآن» (datetime) لحساب عمر الرصيد — للاختبار؛
    الافتراضي: الآن. رصيد بلا `updated_at` يُحذَّر منه صراحةً
    («غير معروف العمر» — الجولة 8)؛ ورصيد أقدم من 24 ساعة
    يُحذَّر منه كقديم، وأقدم من 7 أيام بتحذير أشد.
    """
    name = "رصيد Veo المسجَّل"
    veo = cfg.get("veo") or {}
    if "balance_units" not in veo:
        return _check(name, False, "warn",
                      "رصيد Veo غير مسجَّل في الإعداد",
                      "حدّث veo.balance_units في config.yaml بعد كل "
                      "توليد في Flow")
    if veo.get("balance_units") is None:
        # ن4: مفتاح حاضر بقيمة فارغة = «غير مضبوط» — لا رقم
        # افتراضيًا ولا حساب على رقم وهمي.
        return _check(name, False, "warn",
                      "رصيد Veo غير مضبوط — %s"
                      % balance_lib.UNSET_BALANCE_MSG,
                      "حدّث veo.balance_units في config.yaml بعد كل "
                      "توليد في Flow")
    try:
        result = balance_lib.forecast(
            veo.get("balance_units", balance_lib.DEFAULT_BALANCE),
            veo.get("renews", balance_lib.DEFAULT_RENEWS),
            veo.get("daily_cost_min", balance_lib.DEFAULT_COST_MIN),
            veo.get("daily_cost_max", balance_lib.DEFAULT_COST_MAX),
            today=today, updated_at=veo.get("updated_at"), now=now)
    except (ValueError, TypeError) as e:
        return _check(name, False, "error",
                      "قيم رصيد غير صالحة: %s" % e,
                      "صحّح قسم veo في config.yaml")
    balance = result["balance_units"]
    age_text = result["age_label"]
    # ن4: تاريخ تجديد غير مضبوط (None) يُعرض «غير مضبوط»
    # بدل أي تاريخ افتراضي.
    renews_text = result["renews"] or "غير مضبوط"
    detail = ("%d وحدة (عمر الرقم: %s) — تكفي %.1f يومًا في "
              "المتوسط؛ التجديد %s"
              % (balance, age_text, result["days_avg"],
                 renews_text))
    problems = []
    if result["stale"]:
        problems.append(
            "الرصيد قديم (%s بلا تحديث) — قد يكون تغيّر بعد "
            "آخر توليد في Flow؛ حدّثه قبل الاعتماد عليه"
            % age_text)
    # الجولة 8: عمر مجهول أو أقدم من 7 أيام يُحذَّر منه صراحةً
    # (صياغة «مجهول العمر» بلا كلمة «قديم» — العمر غير معروف
    # ليس «قديمًا» بالمعنى الزمني).
    problems.extend(balance_lib.balance_age_warnings(
        veo.get("updated_at"), now=now))
    if balance < VEO_ONE_VIDEO_UNITS:
        problems.append("أقل من فيديو Veo واحد (120 وحدة)")
    if problems:
        return _check(name, False, "warn",
                      detail + " — " + "؛ ".join(problems),
                      "حدّث veo.balance_units في config.yaml بعد "
                      "آخر توليد في Flow؛ وفيديوهات الغد عبر "
                      "OpenMontage بلا رصيد حتى التجديد" if balance
                      < VEO_ONE_VIDEO_UNITS else
                      "حدّث veo.balance_units في config.yaml بعد "
                      "آخر توليد في Flow")
    return _check(name, True, "error", detail)


def check_social_token(platform, studio_dir=None, cfg=None):
    """توكن TikTok/Instagram: مربوط/غير مربوط/ناقص إعداد —
    فحص ملف فقط (الجولة 9 — v0.1.34؛ وحالة «ناقص إعداد»
    لإنستغرام في جولة v0.1.39).

    بلا أي شبكة وبلا أي محاولة رفع أو نشر: الملف غائب يعني
    «غير مربوط» (تحذير — المنصتان إضافيتان اختياريتان)؛ والملف
    موجود بتوكن مقروء لا يقل عن حد الحفظ الأدنى يعني «مربوط»
    (الصلاحية عبر الشبكة لا تُفحص هنا)؛ والملف موجود بلا توكن
    مقروء/صالح يعني خطأً (ملف تالف). لا تُطبع قيمة التوكن أبدًا.
    إنستغرام فقط: عند تمرير cfg والتوكن موجود لكن معرّف
    الحساب (publish.instagram_user_id) غائب، يرجع «ناقص
    إعداد» (تحذير) بدل «مربوط» — الرفع سيفشل بلا معرّف.
    studio_dir: مجلد الاستوديو (للاختبار؛ الافتراضي: الحقيقي).
    """
    names = {"tiktok": "توكن TikTok",
             "instagram": "توكن Instagram"}
    name = names[platform]
    path = social_lib.token_path(platform, studio_dir=studio_dir)
    if not os.path.isfile(path):
        return _check(
            name, False, "warn",
            "غير مربوط — لا يوجد ملف توكن (%s)" % os.path.basename(path),
            "أكمل `studio.py %s-auth` مرة واحدة للربط" % platform)
    token = social_lib.load_token(platform, studio_dir=studio_dir)
    if (not token
            or len(token.strip()) < social_lib.MIN_TOKEN_LENGTH):
        return _check(
            name, False, "error",
            "ملف التوكن موجود لكنه تالف أو بلا توكن صالح: %s" % path,
            "احذف الملف وأعد `studio.py %s-auth`" % platform)
    if platform == "instagram" and cfg is not None:
        ig_user_id = str(((cfg.get("publish") or {}).get(
            "instagram_user_id") or "").strip())
        if not ig_user_id:
            return _check(
                name, False, "warn",
                "ناقص إعداد — التوكن موجود لكن معرّف حساب "
                "Instagram مفقود (publish.instagram_user_id)؛ "
                "الرفع سيفشل بلا معرّف رغم أن التوكن مربوط",
                "اضبط publish.instagram_user_id في config.yaml "
                "أو مرّر --ig-user-id مع أمر النشر")
    return _check(
        name, True, "error",
        "مربوط (ملف توكن موجود — صلاحيته عبر الشبكة لم تُفحص)")


def check_tiktok_token(studio_dir=None, cfg=None):
    """توكن TikTok (فحص ملف فقط — بلا شبكة وبلا رفع)."""
    return check_social_token("tiktok", studio_dir=studio_dir, cfg=cfg)


def check_instagram_token(studio_dir=None, cfg=None):
    """توكن Instagram (فحص ملف فقط — بلا شبكة وبلا رفع).

    مع cfg يُفحص أيضًا معرّف الحساب: توكن بلا معرّف = «ناقص
    إعداد» (تحذير) لا «مربوط»."""
    return check_social_token("instagram", studio_dir=studio_dir,
                              cfg=cfg)


def run_account_checks(cfg, runner=None, today=None, now=None,
                       studio_dir=None):
    """شغّل فحوصات الحسابات الخمسة. يرجع قائمة قواميس doctor."""
    return [check_facebook_page(cfg, runner=runner),
            check_youtube_token(cfg, today=today),
            check_veo_balance(cfg, today=today, now=now),
            check_tiktok_token(studio_dir=studio_dir),
            check_instagram_token(studio_dir=studio_dir, cfg=cfg)]
