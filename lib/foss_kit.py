#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""عدّة اكتشاف البرامج مفتوحة المصدر — أنماط GetFoss من الصفر.

المصدر (2026-12-17): منشور فيسبوك ثم فتح مشروع GetFoss
نفسه (Setups-Works/getfoss، MIT، وموقعه getfoss.space):
كتالوج تطبيقات مفتوحة المصدر يُبنى يوميًا من بيانات GitHub
العلنية، التحميل من إصدار المطوّر نفسه بلا استضافة ملفات
وبلا حسابات. فُحص ساكنًا فقط — لم يُستنسخ ولم يُشغَّل.

البديل أنماط عامة معاد بناؤها من الصفر لكتالوجنا المحلي:
- ``entry``: بطاقة مشروع موحدة (نظام/تصنيف/ترخيص/نجوم/
  إصدار/رابط تحميل رسمي) بلا نسخ وصف أي دليل.
- ``filter_catalog``: بحث بنظام التشغيل والتصنيف وكلمة.
- ``score``: درجة اكتشاف من النجوم وحداثة الإصدار والترخيص
  الواضح — ترتيب لا حكم جودة.
- ``gate``: بوابة اعتماد أداة: ترخيص واضح، تحميل رسمي،
  بلا كوكيز حسابات، بلا تكلفة مجهولة، فحص ساكن قبل تشغيل.
- ``refresh_plan``: خطة تحديث دوري للكتالوج بلا شبكة خفية.
- ``listing_badges``: أهلية إدراج بعتبة نجوم لكل منصة وشارات
  نقص (ترخيص/إصدار/نجوم/أيقونة) بدل حواجز صامتة.
- ``pick_asset``: ملف تحميل واحد لكل منصة من أحدث إصدار،
  بتخطي البصمات والمصدر وبناءات التصحيح.
- ``install_command``: أمر تثبيت حزمة آمن من قائمة مديرين
  بيضاء، يرفض أي تركيب شل.
- ``moderation_order``: ترتيب عرض بتمييز/إخفاء/حظر، والمموَّل
  موسوم صراحة ولا يشتري إدراجًا.
- ``seo_metadata``: بيانات وصفية منظمة لصفحة مشروع.
- ``snapshot_plan``: كتالوج لقطة يعمل بلا توكن وقت التشغيل.
"""
from __future__ import annotations

import re

OSES = ("android", "ios", "windows", "macos", "linux", "web",
        "self-hosted")
CATEGORIES = ("video", "audio", "image", "text", "dev", "security",
              "utility", "ai", "productivity", "privacy", "system",
              "servers", "remote", "chat", "photo-design", "books",
              "games", "other")


def entry(name, os_name, category, license_name="", stars=0,
          version="", download_url="", description=""):
    if os_name not in OSES:
        raise ValueError(f"نظام غير معروف: {os_name}")
    if category not in CATEGORIES:
        raise ValueError(f"تصنيف غير معروف: {category}")
    return {"name": name, "os": os_name, "category": category,
            "license": license_name, "stars": int(stars),
            "version": version, "download_url": download_url,
            "description": description}


def filter_catalog(catalog, os_name=None, category=None, keyword=""):
    out = []
    for e in catalog:
        if os_name and e["os"] != os_name:
            continue
        if category and e["category"] != category:
            continue
        if keyword and keyword.lower() not in (
                e["name"] + " " + e["description"]).lower():
            continue
        out.append(e)
    return out


def score(e, days_since_release=None):
    """درجة اكتشاف 0-100: نجوم (لوغاريتمي تقريبي) + حداثة + ترخيص."""
    s = min(50, len(str(max(0, e["stars"]))) * 8)
    if days_since_release is not None:
        if days_since_release <= 30:
            s += 30
        elif days_since_release <= 180:
            s += 18
        elif days_since_release <= 365:
            s += 8
    if e["license"]:
        s += 20
    return min(100, s)


def gate(e, needs_cookies=False, cost_known=True, static_checked=False):
    """بوابة اعتماد: قائمة أسباب رفض، فارغة = مقبول للتجربة المعزولة."""
    reasons = []
    if not e["license"]:
        reasons.append("ترخيص غير واضح")
    if not e["download_url"].startswith("https://"):
        reasons.append("رابط تحميل رسمي آمن مفقود")
    if needs_cookies:
        reasons.append("يطلب كوكيز/جلسة حساب — مرفوض")
    if not cost_known:
        reasons.append("تكلفة مجهولة — موافقة مبلغ لازمة")
    if not static_checked:
        reasons.append("فحص ساكن قبل أي تشغيل")
    return reasons


def refresh_plan(catalog, stale_days=30):
    """خطة تحديث: ما يحتاج إعادة فحص إصدار/ترخيص، بلا جلب خفي."""
    return {"total": len(catalog), "stale_days": stale_days,
            "check": ["إصدار جديد", "تغير ترخيص", "رابط تحميل رسمي"],
            "cadence": "يومي للجديد، أسبوعي للكتالوج كله"}


# عتبات نجوم الإدراج التلقائي لكل منصة (نمط عام، أرقامنا قابلة للضبط)
STAR_BARS = {"android": 300, "ios": 300, "windows": 500, "macos": 500,
             "linux": 500, "web": 1500, "self-hosted": 1500}

# امتدادات ملفات قابلة للتثبيت لكل منصة
INSTALLABLE = {
    "android": (".apk",), "ios": (".ipa",),
    "windows": (".exe", ".msi"), "macos": (".dmg", ".pkg"),
    "linux": (".appimage", ".deb", ".rpm", ".flatpak", ".snap"),
    "web": (), "self-hosted": (),
}
_SKIP_ASSET = ("checksum", "sha256", "sha512", ".sig", ".asc",
               "source", "-src", "debug", ".tar.gz", ".zip.sha")


def listing_badges(e, has_release=True, has_icon=True):
    """شارات نقص الإدراج؛ فارغة = مؤهل للإدراج التلقائي.

    النقص يُعرض شارة صريحة لا حاجزًا صامتًا، فيعرف صاحب المشروع
    ما ينقصه (ترخيص/إصدار/نجوم/أيقونة) بدل الاختفاء.
    """
    badges = []
    if not e["license"]:
        badges.append("بلا ترخيص معترف به")
    if not has_release:
        badges.append("بلا إصدار قابل للتثبيت")
    bar = STAR_BARS.get(e["os"], 500)
    if e["stars"] < bar:
        badges.append(f"نجوم أقل من عتبة {e['os']} ({bar})")
    if not has_icon:
        badges.append("بلا أيقونة تطبيق")
    return badges


def pick_asset(assets, os_name):
    """ملف تحميل واحد للمنصة من أسماء ملفات إصدار، أو None.

    يتخطى البصمات والتوقيعات وأرشيفات المصدر وبناءات التصحيح،
    ويختار أول ملف بامتداد قابل للتثبيت على المنصة.
    """
    exts = INSTALLABLE.get(os_name, ())
    for name in assets:
        low = name.lower()
        if any(tok in low for tok in _SKIP_ASSET):
            continue
        if low.endswith(exts) and exts:
            return name
    return None


_MANAGERS = {"npm": "npm install -g {}", "pip": "pip install {}",
             "cargo": "cargo install {}", "brew": "brew install {}",
             "winget": "winget install {}", "apt": "sudo apt install {}",
             "docker": "docker pull {}"}
_PKG_RE = re.compile(r"^[A-Za-z0-9@][A-Za-z0-9@._/+:-]*$")


def install_command(manager, package):
    """أمر تثبيت حزمة للنسخ، من مديرين معروفين فقط.

    اسم الحزمة يُفحص صارمًا: أي مسافة أو رمز شل (؛ & | $ `)
    يرفض الأمر كله — لا أوامر مركبة من README غريب.
    """
    if manager not in _MANAGERS:
        raise ValueError(f"مدير حزم غير معروف: {manager}")
    if not _PKG_RE.match(package or ""):
        raise ValueError("اسم حزمة غير آمن")
    return _MANAGERS[manager].format(package)


def moderation_order(catalog, featured=(), hidden=(), blocked_devs=(),
                     sponsored=()):
    """ترتيب عرض الكتالوج: مموَّل موسوم أولًا ثم مميز ثم الباقي.

    المخفي والمحظور (مشروعًا أو مطوّرًا) يخرج، والمموَّل يبقى
    موسومًا «مموَّل» صراحة — التمويل لا يشتري إدراجًا ولا يخفي وسمه.
    """
    out = []
    for e in catalog:
        dev = e["name"].split("/")[0] if "/" in e["name"] else ""
        if e["name"] in hidden or dev in blocked_devs:
            continue
        label = "مموَّل" if e["name"] in sponsored else (
            "مميز" if e["name"] in featured else "")
        out.append({**e, "label": label})
    rank = {"مموَّل": 0, "مميز": 1, "": 2}
    return sorted(out, key=lambda e: rank[e["label"]])


def seo_metadata(e, site_url=""):
    """بيانات وصفية منظمة لصفحة مشروع (عنوان/وصف/JSON-LD أصلي)."""
    slug = e["name"].lower().replace("/", "-").replace(" ", "-")
    return {
        "title": f"{e['name']} — تطبيق مفتوح المصدر",
        "description": e["description"][:155],
        "canonical": f"{site_url}/app/{slug}" if site_url else f"/app/{slug}",
        "json_ld": {"@context": "https://schema.org",
                    "@type": "SoftwareApplication",
                    "name": e["name"], "operatingSystem": e["os"],
                    "applicationCategory": e["category"],
                    "license": e["license"],
                    "softwareVersion": e["version"]},
    }


def snapshot_plan():
    """لقطة كتالوج تعمل بلا توكن: البناء دوري والقراءة محلية."""
    return {"build": "جلب دوري مجدول بتوكن البناء وحده",
            "runtime": "قراءة لقطة محلية — صفر نداءات API وقت العرض",
            "assets": "أيقونات وصور من المستودع نفسه لا صورة مالكه",
            "fallback": "مصدر احتياطي للبحث خارج الكتالوج، "
                        "ونسخة الكتالوج تتقدم عند التعارض",
            "analytics": "بلا كوكيز وبلا IP ومع احترام Do Not Track"}


# مشاريع فئات الكتالوج المفيدة لخط قصص/فيديو/صوت/نشر — أنماط لا تثبيت
LINE_SHORTLIST = (
    {"need": "جلب مرجع/بيانات", "pattern": "تنزيل صوت فقط ثم قصّ بلا "
     "إعادة ترميز", "status": "متبنى أصلًا (yt-dlp/ffmpeg)"},
    {"need": "تفريغ ومزامنة كابشن", "pattern": "تفريغ محلي مقطع "
     "بإزاحات زمنية لكل مقطع", "status": "متبنى أصلًا (faster-whisper)"},
    {"need": "تعليق صوتي", "pattern": "TTS محلي خفيف بنموذج واحد "
     "مثبت الإصدار", "status": "متبنى أصلًا (Piper)"},
    {"need": "مونتاج", "pattern": "خط تصريحي قابل لإعادة البناء "
     "بدل محرر يدوي", "status": "متبنى أصلًا (melt/html-frame)"},
    {"need": "نشر مجدول", "pattern": "طابور محلي بمواعيد ثابتة "
     "ورفض نشر مزدوج", "status": "متبنى أصلًا (pipeline-kit)"},
    {"need": "اكتشاف أدوات", "pattern": "كتالوج لقطة بشارات أهلية "
     "وبوابة اعتماد", "status": "هذا الملف (foss-kit)"},
)


def line_shortlist(need=""):
    """قائمة أنماط مفيدة لخطنا من فئات الكتالوج، بحالة تبنيها."""
    if not need:
        return list(LINE_SHORTLIST)
    return [x for x in LINE_SHORTLIST if need in x["need"]]


import json as _json


def _entry_from_args(args):
    return entry(args.name, args.os_name, args.category,
                 license_name=args.license, stars=args.stars,
                 version=args.version, download_url=args.download_url,
                 description=args.description)


def dispatch(args):
    action = args.action
    if action == "entry":
        e = _entry_from_args(args)
        return {"entry": e, "score": score(e, args.days_since_release),
                "badges": listing_badges(e, args.has_release,
                                         args.has_icon)}
    if action == "gate":
        e = _entry_from_args(args)
        reasons = gate(e, needs_cookies=args.needs_cookies,
                       cost_known=args.cost_known,
                       static_checked=args.static_checked)
        return {"name": e["name"], "approved": not reasons,
                "reasons": reasons}
    if action == "filter":
        with open(args.file, encoding="utf-8") as fh:
            catalog = _json.load(fh)
        if isinstance(catalog, dict):
            catalog = catalog.get("items") or catalog.get("catalog") or []
        rows = filter_catalog(catalog, os_name=args.os_filter or None,
                              category=args.category_filter or None,
                              keyword=args.keyword)
        return {"count": len(rows), "items": rows}
    if action == "install":
        return {"command": install_command(args.manager, args.package)}
    if action == "seo":
        return seo_metadata(_entry_from_args(args), args.site_url)
    if action == "shortlist":
        rows = line_shortlist(args.need)
        return {"count": len(rows), "items": rows}
    if action == "snapshot":
        return snapshot_plan()
    if action == "refresh":
        return refresh_plan([], stale_days=args.stale_days)
    raise ValueError("إجراء غير معروف: %s" % action)


def _human(result):
    if "entry" in result:
        e = result["entry"]
        return ("«%s» (%s/%s) درجة اكتشاف %d%s"
                % (e["name"], e["os"], e["category"], result["score"],
                   ("؛ شارات: " + "، ".join(result["badges"]))
                   if result["badges"] else "؛ مؤهل للإدراج"))
    if "approved" in result:
        return ("«%s» معتمدة للتجربة المعزولة" % result["name"]
                if result["approved"]
                else "«%s» مرفوضة: %s"
                     % (result["name"], "؛ ".join(result["reasons"])))
    if "command" in result:
        return result["command"]
    if "items" in result:
        return "نتائج: %d" % result["count"]
    if "json_ld" in result:
        return result["title"] + " — " + result["canonical"]
    return _json.dumps(result, ensure_ascii=False, allow_nan=False)


def register(subparsers):
    p = subparsers.add_parser(
        "foss-kit",
        help="عدّة اكتشاف برامج مفتوحة المصدر أصلية (أنماط "
             "GetFoss من الصفر بلا نسخ ولا تثبيت عشوائي): "
             "entry بطاقة مشروع ودرجة اكتشاف وشارات أهلية، "
             "gate بوابة اعتماد ترفض الكوكيز والتكلفة المجهولة، "
             "filter بحث كتالوج محلي، install أمر تثبيت آمن، "
             "seo بيانات منظمة، shortlist أنماط خطنا، "
             "snapshot/refresh خطط لقطة وتحديث بلا شبكة خفية")
    p.add_argument("action", choices=["entry", "gate", "filter",
                                      "install", "seo", "shortlist",
                                      "snapshot", "refresh"])
    p.add_argument("--name", default="", help="اسم المشروع (entry/gate/seo)")
    p.add_argument("--os-name", default="linux", choices=list(OSES),
                   help="نظام التشغيل (entry/gate/seo)")
    p.add_argument("--category", default="utility",
                   choices=list(CATEGORIES), help="التصنيف")
    p.add_argument("--license", default="", help="الترخيص")
    p.add_argument("--stars", type=int, default=0, help="النجوم")
    p.add_argument("--version", default="", help="الإصدار")
    p.add_argument("--download-url", default="",
                   help="رابط تحميل رسمي https")
    p.add_argument("--description", default="", help="وصف قصير")
    p.add_argument("--days-since-release", type=int, default=None,
                   help="أيام منذ الإصدار (entry)")
    p.add_argument("--has-release", action="store_true",
                   help="يوجد إصدار قابل للتثبيت (entry)")
    p.add_argument("--has-icon", action="store_true",
                   help="توجد أيقونة تطبيق (entry)")
    p.add_argument("--needs-cookies", action="store_true",
                   help="يطلب كوكيز/جلسة حساب (gate)")
    p.add_argument("--cost-known", action="store_true",
                   help="التكلفة معلومة (gate)")
    p.add_argument("--static-checked", action="store_true",
                   help="فُحص ساكنًا قبل التشغيل (gate)")
    p.add_argument("--file", default="", help="ملف JSON كتالوج (filter)")
    p.add_argument("--os-filter", default="", choices=[""] + list(OSES),
                   help="ترشيح بنظام (filter)")
    p.add_argument("--category-filter", default="",
                   choices=[""] + list(CATEGORIES),
                   help="ترشيح بتصنيف (filter)")
    p.add_argument("--keyword", default="", help="كلمة بحث (filter)")
    p.add_argument("--manager", default="pip",
                   choices=sorted(_MANAGERS), help="مدير حزم (install)")
    p.add_argument("--package", default="", help="اسم الحزمة (install)")
    p.add_argument("--site-url", default="", help="رابط الموقع (seo)")
    p.add_argument("--need", default="", help="حاجة خطنا (shortlist)")
    p.add_argument("--stale-days", type=int, default=30,
                   help="أيام تقادم (refresh)")
    return p


__all__ = ["OSES", "CATEGORIES", "STAR_BARS", "INSTALLABLE",
           "LINE_SHORTLIST", "entry", "filter_catalog", "score",
           "gate", "refresh_plan", "listing_badges", "pick_asset",
           "install_command", "moderation_order", "seo_metadata",
           "snapshot_plan", "line_shortlist", "dispatch", "register"]
