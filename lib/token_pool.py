#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""مخطط الرصيد اليومي الموحّد — ``token-pool``.

النمط (من مسح free.ai، 2026-12-14، من الصفر بلا نسخ): كل الأدوات
تصرف من رصيد يومي واحد، ولكل نوع مهمة تكلفة معلنة، والنماذج
المستضافة ذاتيًا شبه مجانية بينما المميزة تُحاسب من الرصيد،
والرصيد يتجدد كل 24 ساعة. هنا يُترجم النمط لموارد الاستوديو
الحقيقية: المحلي (Piper/صور إجرائية/موسيقى محلية) بلا سقف،
وحصص مجانية يومية (Gemini/OpenRouter) واعتمادات Veo بسقف
المستخدم 50/يوم. التخطيط قراءة فقط: يحسب هل خطة اليوم تدخل
في الرصيد المجاني، ويقترح نقل المهام للبديل المحلي قبل أي
إنفاق مدفوع — ولا ينفّذ ولا يشتري شيئًا أبدًا (بوابة المبلغ).

الحدود الافتراضية تقديرات قابلة للضبط بـ``--limit pool=N``،
وليست وعدًا من أي مزوّد؛ الحقيقة عند المزوّد وقت التنفيذ.
"""
import argparse
import json
import sys

# مجمّعات الرصيد اليومية: الحد None = بلا سقف (محلي).
POOLS = {
    "local": {"label": "محلي (Piper/إجرائي/موسيقى محلية)",
              "limit": None, "unit": "مهمة"},
    "gemini-free": {"label": "Gemini مجاني (flash-lite)",
                    "limit": 500, "unit": "طلب"},
    "openrouter-free": {"label": "OpenRouter نماذج مجانية",
                        "limit": 50, "unit": "طلب"},
    "veo": {"label": "Veo Lite (سقف المستخدم)",
            "limit": 50, "unit": "كريدت"},
}

# كتالوج المهام: فئة، مجمّع افتراضي، تكلفة الوحدة، بديل محلي إن وجد.
TASKS = {
    "story": {"category": "كتابة", "pool": "gemini-free", "cost": 1,
              "local_alt": None, "label": "قصة/سكريبت"},
    "hook": {"category": "كتابة", "pool": "gemini-free", "cost": 1,
             "local_alt": None, "label": "خطّاف عنوان"},
    "caption": {"category": "كتابة", "pool": "gemini-free", "cost": 1,
                "local_alt": None, "label": "كابشن"},
    "novel-chapter": {"category": "كتابة", "pool": "gemini-free",
                      "cost": 3, "local_alt": None,
                      "label": "فصل رواية (مسودة+مراجعة)"},
    "review": {"category": "كتابة", "pool": "openrouter-free",
               "cost": 1, "local_alt": None,
               "label": "مراجعة ثانية بنموذج مجاني"},
    "image": {"category": "صورة", "pool": "gemini-free", "cost": 1,
              "local_alt": "image-local", "label": "صورة مولّدة"},
    "image-local": {"category": "صورة", "pool": "local", "cost": 1,
                    "local_alt": None, "label": "صورة إجرائية محلية"},
    "video-clip": {"category": "فيديو", "pool": "veo", "cost": 10,
                   "local_alt": "video-local",
                   "label": "كليب Veo Lite"},
    "video-local": {"category": "فيديو", "pool": "local", "cost": 1,
                    "local_alt": None,
                    "label": "مشهد محلي (صور+حركة)"},
    "voice": {"category": "صوت", "pool": "local", "cost": 1,
              "local_alt": None, "label": "سرد Piper محلي"},
    "music": {"category": "موسيقى", "pool": "local", "cost": 1,
              "local_alt": None, "label": "موسيقى مولّدة محليًا"},
    "transcribe": {"category": "تفريغ", "pool": "local", "cost": 1,
                   "local_alt": None,
                   "label": "تفريغ faster-whisper محلي"},
    "translate": {"category": "ترجمة", "pool": "gemini-free",
                  "cost": 1, "local_alt": None, "label": "ترجمة"},
}


def parse_plan(items):
    """حوّل ['story=2', ...] لقاموس مهام؛ ValueError لصيغة خاطئة."""
    plan = {}
    for item in items or []:
        name, sep, count = str(item).partition("=")
        name = name.strip()
        if not sep or name not in TASKS:
            raise ValueError(
                "مهمة غير معروفة أو صيغة خاطئة: %r "
                "(الصيغة task=N، والمهام في token-pool catalog)"
                % item)
        try:
            n = int(count)
        except ValueError:
            raise ValueError("عدد غير صحيح في %r" % item)
        if n < 0:
            raise ValueError("العدد لا يكون سالبًا في %r" % item)
        plan[name] = plan.get(name, 0) + n
    return plan


def parse_limits(items):
    """حوّل ['veo=50', ...] لتجاوزات حدود؛ None مسموح بكلمة none."""
    limits = {}
    for item in items or []:
        name, sep, value = str(item).partition("=")
        name = name.strip()
        if not sep or name not in POOLS:
            raise ValueError("مجمّع غير معروف أو صيغة خاطئة: %r "
                             "(المجمّعات في token-pool pools)" % item)
        value = value.strip().lower()
        if value in ("none", "unlimited", "بلا"):
            limits[name] = None
            continue
        try:
            n = int(value)
        except ValueError:
            raise ValueError("حد غير صحيح في %r" % item)
        if n < 0:
            raise ValueError("الحد لا يكون سالبًا في %r" % item)
        limits[name] = n
    return limits


def evaluate(plan, limit_overrides=None):
    """قيّم خطة يوم مقابل المجمّعات؛ يرجع تقريرًا قابلًا لـJSON."""
    limits = {name: p["limit"] for name, p in POOLS.items()}
    limits.update(limit_overrides or {})
    usage = {name: 0 for name in POOLS}
    lines = []
    for task, count in sorted(plan.items()):
        spec = TASKS[task]
        spent = spec["cost"] * count
        usage[spec["pool"]] += spent
        lines.append({"task": task, "label": spec["label"],
                      "category": spec["category"], "count": count,
                      "pool": spec["pool"], "unit_cost": spec["cost"],
                      "spent": spent,
                      "local_alt": spec["local_alt"]})
    pools = {}
    fits = True
    suggestions = []
    for name, used in usage.items():
        limit = limits[name]
        over = limit is not None and used > limit
        if over:
            fits = False
        pools[name] = {
            "label": POOLS[name]["label"], "unit": POOLS[name]["unit"],
            "used": used, "limit": limit,
            "remaining": None if limit is None else limit - used,
            "percent": (None if not limit
                        else round(100.0 * used / limit, 1)),
            "over": over,
        }
        if over:
            excess = used - limit
            movable = [ln for ln in lines
                       if ln["pool"] == name and ln["local_alt"]
                       and ln["count"]]
            for ln in movable:
                suggestions.append(
                    "انقل «%s» إلى البديل المحلي «%s» لتوفير %d %s"
                    % (ln["label"], ln["local_alt"], ln["spent"],
                       POOLS[name]["unit"]))
            if not movable:
                suggestions.append(
                    "«%s» يتجاوز الرصيد بـ%d %s — قلّل المهام أو "
                    "انتظر تجدد الرصيد؛ أي شراء يحتاج موافقة مبلغ "
                    "صريحة" % (POOLS[name]["label"], excess,
                               POOLS[name]["unit"]))
    return {"fits_free_pool": fits, "lines": lines, "pools": pools,
            "suggestions": suggestions,
            "note": "الحدود تقديرات قابلة للضبط بـ--limit؛ "
                    "التخطيط فقط، لا تنفيذ ولا شراء."}


def format_report(report):
    out = ["خطة الرصيد اليومي: %s"
           % ("تدخل في المجاني ✅" if report["fits_free_pool"]
              else "تتجاوز الرصيد المجاني ⚠️")]
    for ln in report["lines"]:
        out.append("  %s ×%d → %d من %s"
                   % (ln["label"], ln["count"], ln["spent"],
                      POOLS[ln["pool"]]["label"]))
    for name, p in report["pools"].items():
        if not p["used"]:
            continue
        if p["limit"] is None:
            out.append("  %s: %d (بلا سقف)" % (p["label"], p["used"]))
        else:
            out.append("  %s: %d/%d %s (%.1f%%، متبقٍ %d)%s"
                       % (p["label"], p["used"], p["limit"],
                          p["unit"], p["percent"], p["remaining"],
                          " — تجاوز!" if p["over"] else ""))
    for s in report["suggestions"]:
        out.append("  اقتراح: " + s)
    out.append(report["note"])
    return "\n".join(out)


def catalog():
    return {"tasks": {name: dict(spec) for name, spec in TASKS.items()},
            "pools": {name: dict(p) for name, p in POOLS.items()}}


def format_catalog():
    out = ["كتالوج مهام الرصيد اليومي (التكلفة من مجمّعها):"]
    for name, spec in sorted(TASKS.items(),
                             key=lambda kv: (kv[1]["category"],
                                             kv[0])):
        alt = (" — بديل محلي: %s" % spec["local_alt"]
               if spec["local_alt"] else "")
        out.append("  %-14s %-8s %s: %d %s%s"
                   % (name, spec["category"], spec["label"],
                      spec["cost"], POOLS[spec["pool"]]["unit"], alt))
    return "\n".join(out)


def format_pools(limit_overrides=None):
    limits = {name: p["limit"] for name, p in POOLS.items()}
    limits.update(limit_overrides or {})
    out = ["مجمّعات الرصيد اليومي (تتجدد كل 24 ساعة؛ "
           "الحدود تقديرات قابلة للضبط):"]
    for name, p in POOLS.items():
        limit = limits[name]
        out.append("  %-16s %s: %s"
                   % (name, p["label"],
                      "بلا سقف" if limit is None
                      else "%d %s/يوم" % (limit, p["unit"])))
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="token-pool",
        description="مخطط الرصيد اليومي الموحّد: هل خطة اليوم "
                    "تدخل في المجاني؟")
    sub = ap.add_subparsers(dest="action")
    sub.add_parser("catalog", help="كتالوج المهام وتكاليفها")
    p_pools = sub.add_parser("pools", help="مجمّعات الرصيد وحدودها")
    p_pools.add_argument("--limit", action="append", default=[],
                         metavar="POOL=N")
    p_plan = sub.add_parser("plan", help="قيّم خطة يوم task=N ...")
    p_plan.add_argument("tasks", nargs="*", metavar="TASK=N")
    p_plan.add_argument("--limit", action="append", default=[],
                        metavar="POOL=N")
    p_plan.add_argument("--json", action="store_true",
                        help="اطبع التقرير JSON")
    p_cat = sub.choices["catalog"]
    p_cat.add_argument("--json", action="store_true",
                       help="اطبع الكتالوج JSON")
    args = ap.parse_args(argv)
    action = args.action or "catalog"
    try:
        if action == "catalog":
            print(json.dumps(catalog(), ensure_ascii=False, indent=2, allow_nan=False)
                  if getattr(args, "json", False)
                  else format_catalog())
            return 0
        if action == "pools":
            print(format_pools(parse_limits(args.limit)))
            return 0
        report = evaluate(parse_plan(args.tasks),
                          parse_limits(args.limit))
    except ValueError as exc:
        print("خطأ: %s" % exc, file=sys.stderr)
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)
          if args.json else format_report(report))
    return 0 if report["fits_free_pool"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
