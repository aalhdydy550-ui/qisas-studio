# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""عدّة وصول مصادر — أنماط Agent Reach من الصفر.

الأداة نفسها مثبّتة منزليًا بقرار المستخدم (``~/opt/agent-reach``)،
وهذا الأمر طبقة الاستوديو الأصلية فوق أنماطها المفيدة فقط، بلا
نسخ كود وبلا أي قناة كوكيز/جلسات:

- ``channels``: قنوات قراءة بترتيب خلفيات (أساسي ثم بدائل)، كل
  خلفية معلنة المصادقة: ``none`` علنية، ``official`` موصّل/رسمي،
  أو ``cookie`` مرفوضة دائمًا هنا مهما كانت متاحة.
- ``doctor``: مسبار محلي حقيقي لكل خلفية (أمر على PATH أو وحدة
  بايثون قابلة للاستيراد) لا مجرد وجود اسم؛ يختار أول خلفية
  سليمة ويطبع وصفة إصلاح عربية للمعطوبة. بلا شبكة.
- ``route --url``: تصنيف رابط لقناته وخطة قراءة مرتبة؛ روابط
  منصات الكوكيز تُرفض بسبب صريح وبديل علني/رسمي مقترح.
- ``install-plan``: خطة تثبيت آمنة dry-run فقط — لا تنفّذ ولا
  تنزّل ولا تلمس حسابًا؛ خطوات معلنة وموافقة بشرية قبل أي فعل.

المسبار يُحقن في الاختبارات فالحكم حتمي.
"""
import importlib.util
import os
import shutil
from urllib.parse import urlparse

# خلفية: (الاسم، نوع المسبار، الهدف، المصادقة، وصفة الإصلاح)
# نوع المسبار: command | module | declared (موصّل رسمي/يدوي معلن)
CHANNELS = {
    "web": {
        "label_ar": "صفحات ويب علنية",
        "domains": (),
        "backends": [
            ("agent-reach", "command", "agent-reach", "none",
             "أعد تثبيت Agent Reach المنزلي: venv في ~/opt/agent-reach"),
            ("research-kit", "declared", "research-kit fetch", "none",
             "أمر الاستوديو research-kit متاح دائمًا"),
        ],
    },
    "github": {
        "label_ar": "GitHub علني",
        "domains": ("github.com",),
        "backends": [
            ("agent-reach", "command", "agent-reach", "none",
             "أعد تثبيت Agent Reach المنزلي: venv في ~/opt/agent-reach"),
            ("github-connector", "declared", "github connector",
             "official", "موصّل GitHub الرسمي المتصل"),
        ],
    },
    "youtube": {
        "label_ar": "يوتيوب (بحث/ترجمة علنية)",
        "domains": ("youtube.com", "youtu.be"),
        "backends": [
            ("yt-dlp", "command", "yt-dlp", "none",
             "yt-dlp يأتي مع venv Agent Reach المنزلي"),
            ("yt-research", "declared", "yt-research", "official",
             "أمر الاستوديو yt-research بمفتاح YouTube API الرسمي"),
        ],
    },
    "rss": {
        "label_ar": "خلاصات RSS/Atom",
        "domains": (),
        "backends": [
            ("feedparser", "module", "feedparser", "none",
             "اختياري: pip install feedparser داخل venv منزلي"),
            ("manual", "declared", "قراءة يدوية", "none",
             "افتح الخلاصة واقرأها مباشرة"),
        ],
    },
    "facebook": {
        "label_ar": "فيسبوك (رسمي فقط)",
        "domains": ("facebook.com", "fb.watch"),
        "backends": [
            ("facebook-connector", "declared", "facebook_cli",
             "official", "موصّل فيسبوك الرسمي فقط — بلا كوكيز أبدًا"),
        ],
    },
}

# منصات لا تُقرأ هنا إلا ببديل علني/رسمي — قنواتها في الأدوات
# المسحوحة تعتمد كوكيز/جلسة متصفح، وهي ممنوعة على حساباتنا.
COOKIE_ONLY = {
    "x.com": "X/Twitter",
    "twitter.com": "X/Twitter",
    "xiaohongshu.com": "Xiaohongshu",
    "instagram.com": "Instagram",
    "reddit.com": "Reddit",
    "linkedin.com": "LinkedIn",
    "tiktok.com": "TikTok",
}


class ReachError(ValueError):
    pass


def _default_probe(kind, target):
    if kind == "command":
        # روابط الـhome أولًا: PATH قد لا يحمل ~/.local/bin
        home_bin = os.path.expanduser("~/.local/bin/" + target)
        if os.path.isfile(home_bin) and os.access(home_bin, os.X_OK):
            return True, home_bin
        found = shutil.which(target)
        return bool(found), found or "غير موجود على PATH"
    if kind == "module":
        try:
            spec = importlib.util.find_spec(target)
        except (ImportError, ValueError):
            spec = None
        return spec is not None, "وحدة متاحة" if spec else "وحدة غائبة"
    return True, "معلن (موصّل رسمي/يدوي) — لا مسبار محلي"


def channels():
    rows = []
    for name, spec in CHANNELS.items():
        rows.append({
            "channel": name, "label_ar": spec["label_ar"],
            "backends": [
                {"name": b[0], "probe": b[1], "auth": b[3]}
                for b in spec["backends"]],
            "cookie_backends": 0,
        })
    return {"channels": rows,
            "rejected_cookie_platforms": sorted(COOKIE_ONLY.values()),
            "next_ar": "doctor لفحص الصحة، route --url لخطة قراءة رابط"}


def doctor(probe=None):
    probe = probe or _default_probe
    rows = []
    for name, spec in CHANNELS.items():
        backends = []
        active = None
        for bname, kind, target, auth, fix in spec["backends"]:
            if auth == "cookie":  # لا يحدث في الجدول — حارس صريح
                backends.append({"name": bname, "status": "rejected",
                                 "detail": "قناة كوكيز مرفوضة دائمًا",
                                 "fix_ar": fix})
                continue
            ok, detail = probe(kind, target)
            status = "ready" if ok else "missing"
            if ok and active is None:
                active = bname
            backends.append({"name": bname, "status": status,
                             "detail": detail,
                             "fix_ar": None if ok else fix})
        rows.append({"channel": name, "label_ar": spec["label_ar"],
                     "active_backend": active,
                     "status": "ready" if active else "broken",
                     "backends": backends})
    ready = sum(1 for r in rows if r["status"] == "ready")
    return {"channels": rows, "ready": ready, "total": len(rows),
            "next_ar": ("كل القنوات لها خلفية سليمة" if ready == len(rows)
                        else "أصلح القنوات المعطوبة بوصفات fix_ar")}


def route(url):
    if not str(url).strip():
        raise ReachError("رابط مطلوب")
    parsed = urlparse(url if "://" in url else "https://" + url)
    host = (parsed.hostname or "").lower()
    if host.startswith("www."):
        host = host[4:]
    if not host:
        raise ReachError("رابط بلا مضيف: %r" % url)
    for domain, label in COOKIE_ONLY.items():
        if host == domain or host.endswith("." + domain):
            return {"url": url, "channel": None, "rejected": True,
                    "platform": label,
                    "reason_ar": "قناة %s في أدوات القراءة تعتمد "
                                 "كوكيز/جلسة — ممنوعة على حساباتنا"
                                 % label,
                    "alternative_ar": "ابحث عن المحتوى علنيًا أو "
                                      "استخدم موصّلًا رسميًا إن وجد، "
                                      "أو سلّم الكوكيز بنفسك صراحة"}
    for name, spec in CHANNELS.items():
        if any(host == d or host.endswith("." + d)
               for d in spec["domains"]):
            return {"url": url, "channel": name, "rejected": False,
                    "plan": [b[0] for b in spec["backends"]],
                    "next_ar": "جرّب الخلفيات بالترتيب؛ أول سليمة "
                               "في doctor هي الفعّالة"}
    return {"url": url, "channel": "web", "rejected": False,
            "plan": [b[0] for b in CHANNELS["web"]["backends"]],
            "next_ar": "صفحة ويب علنية — احترم robots وشروط الموقع"}


def install_plan(channel):
    if channel not in CHANNELS:
        raise ReachError("قناة مجهولة: %r (المتاح: %s)"
                         % (channel, "، ".join(sorted(CHANNELS))))
    spec = CHANNELS[channel]
    steps = []
    for bname, kind, target, auth, fix in spec["backends"]:
        steps.append({"backend": bname, "auth": auth,
                      "action_ar": "تحقق محلي (%s: %s) — %s"
                                   % (kind, target, fix)})
    return {"channel": channel, "dry_run": True, "executes": False,
            "steps": steps,
            "safety_ar": "خطة فقط: لا تنزيل ولا تنفيذ ولا كوكيز ولا "
                         "لمس حساب؛ أي تثبيت فعلي بموافقة صريحة "
                         "وفي الـhome ليصمد بعد ريستارت VM",
            "next_ar": "راجع الخطوات ثم قرر بنفسك"}


def register(subparsers):
    p = subparsers.add_parser(
        "reach-kit",
        help="عدّة وصول مصادر (أنماط Agent Reach من الصفر): "
             "channels قنوات بترتيب خلفيات، doctor مسبار صحة "
             "محلي ووصفات إصلاح، route خطة قراءة رابط ورفض "
             "قنوات الكوكيز، install-plan خطة تثبيت آمنة "
             "dry-run بلا تنفيذ")
    p.add_argument("action", choices=[
        "channels", "doctor", "route", "install-plan"])
    p.add_argument("--url", default="", help="رابط (route)")
    p.add_argument("--channel", default="web",
                   help="قناة (install-plan)")
    return p


def dispatch(args):
    if args.action == "channels":
        return channels()
    if args.action == "doctor":
        return doctor()
    if args.action == "route":
        return route(args.url)
    return install_plan(args.channel)


def _human(result):
    if "rejected" in result:
        if result["rejected"]:
            return ("مرفوض: %s\n%s\nالبديل: %s"
                    % (result["platform"], result["reason_ar"],
                       result["alternative_ar"]))
        return ("القناة: %s — الخطة: %s\nالتالي: %s"
                % (result["channel"], " ← ".join(result["plan"]),
                   result["next_ar"]))
    if result.get("dry_run"):
        lines = ["خطة تثبيت آمنة (dry-run) لقناة %s:" % result["channel"]]
        lines += ["  %s: %s" % (s["backend"], s["action_ar"])
                  for s in result["steps"]]
        lines.append(result["safety_ar"])
        return "\n".join(lines)
    if "ready" in result:
        lines = ["صحة القنوات: %d/%d جاهزة"
                 % (result["ready"], result["total"])]
        for row in result["channels"]:
            lines.append("  %s: %s (الفعّالة: %s)"
                         % (row["channel"], row["status"],
                            row["active_backend"] or "لا شيء"))
            for b in row["backends"]:
                if b["status"] != "ready":
                    lines.append("    %s %s — الإصلاح: %s"
                                 % (b["name"], b["status"], b["fix_ar"]))
        lines.append("التالي: %s" % result["next_ar"])
        return "\n".join(lines)
    lines = ["قنوات القراءة (بلا كوكيز):"]
    for row in result["channels"]:
        lines.append("  %s (%s): %s"
                     % (row["channel"], row["label_ar"],
                        " ← ".join(b["name"] for b in row["backends"])))
    lines.append("مرفوضة كوكيز: %s"
                 % "، ".join(result["rejected_cookie_platforms"]))
    lines.append("التالي: %s" % result["next_ar"])
    return "\n".join(lines)
