#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""تكوين فيديو تصريحي قابل للبحث الزمني — أنماط HyperFrames من الصفر.

المقال (n8nar، 2026-12-15) عن HyperFrames/HeyGen: تكوين HTML
بعناصر موقوتة (بداية/مدة/مسار)، حركة seekable تُعرض حالتها عند أي
إطار، معاينة قبل الرندر، مكوّنات كتالوج تُضاف، إعادة بناء مرجع
كمشروع قابل للتعديل مع مراجعة مطابقة، وقوالب لسلسلة متشابهة.
نمط التحرير بالتفريغ أُخذ 2026-12-13 (transcript-edit) فلا تكرار.

هنا من الصفر وبلا محركهم ولا Studio المدفوع ولا Node/Chrome:
مواصفة JSON تصريحية لشورتنا العربي (720×1280، نص أسفل/وسط فقط،
RTL)، فحص حتمية وقابلية بحث، معاينة حالة عند زمن، خطة رندر
محلية dry-run، مكوّنات أصلية، وفحص مطابقة مرجع. لا رندر فعلي
هنا — خطنا melt/Concat يبقى المنفّذ.
"""
import hashlib
import json
import re

CARD = {
    "source": "n8nar.com مقال HyperFrames/HeyGen (2026-12-15)",
    "what": "محرك HTML/CSS/JS إلى MP4: عناصر موقوتة بمسارات، "
            "حركة seekable، التقاط إطارات Chrome headless ثم "
            "FFmpeg، معاينة/Studio، مهارات وكيل، كتالوج مكوّنات، "
            "إعادة بناء مرجع قابل للتعديل",
    "pricing": "المحرك Apache-2.0 بلا رسم رندر؛ Studio وخدمات "
               "الميديا/الرندر المستضاف خطط مستقلة مدفوعة — "
               "لا اشتراك عندنا ببوابة الموافقة",
    "taken": ["تكوين تصريحي موقوت (بداية/مدة/مسار)",
              "حركة seekable وحتمية قابلة لإعادة الإنتاج",
              "معاينة حالة عند زمن قبل أي رندر",
              "مكوّنات أصلية قابلة للإضافة وإعادة الاستخدام",
              "فحص مطابقة مرجع بدرجة محسوبة",
              "فحص RTL/تشكيل عربي قبل التصدير"],
    "rejected": ["محرك HyperFrames وCLI ومهاراته (لا تثبيت/نسخ)",
                 "Studio السحابي وخدمات HeyGen المدفوعة",
                 "GSAP/Lottie/Three.js كاعتماديات",
                 "إعادة بناء فيديو الغير بلا حقوق"],
    "verdict": "الأنماط فقط من الصفر فوق خط melt المحلي؛ "
               "transcript-edit موجود من 13 ديسمبر فلا تكرار",
}

# مكوّنات أصلية لصيغتنا: منطقة النص وسط/أسفل فقط أبدًا أعلى.
COMPONENTS = {
    "hook-title": {"kind": "text", "zone": "middle", "duration": 3.0,
                   "track": 2, "animation": "fade-scale",
                   "desc_ar": "عنوان هوك كبير وسط الشاشة أول ثوانٍ"},
    "caption-bottom": {"kind": "text", "zone": "bottom",
                       "duration": 2.0, "track": 3,
                       "animation": "fade",
                       "desc_ar": "عبارة كابشن أسفل الصورة متزامنة"},
    "dilemma-endcard": {"kind": "text", "zone": "middle",
                        "duration": 2.0, "track": 2,
                        "animation": "fade-scale",
                        "desc_ar": "بطاقة ختام «اكتب 1 أو 2» آخر ثانيتين"},
    "quote-card": {"kind": "text", "zone": "middle", "duration": 6.0,
                   "track": 1, "animation": "fade",
                   "desc_ar": "اقتباس 6–8 ثوانٍ بلا صوت"},
    "bar-chart": {"kind": "chart", "zone": "middle", "duration": 4.0,
                  "track": 1, "animation": "grow",
                  "desc_ar": "أعمدة بيانات تنمو بزمن محسوب"},
    "follow-cta": {"kind": "text", "zone": "bottom", "duration": 2.0,
                   "track": 3, "animation": "fade",
                   "desc_ar": "دعوة متابعة لطيفة أسفل الشاشة"},
    "logo-mark": {"kind": "image", "zone": "bottom", "duration": 0.0,
                  "track": 4, "animation": "none",
                  "desc_ar": "شعار الصفحة طوال الفيديو"},
}
SEEKABLE = {"none", "fade", "fade-scale", "grow", "slide", "zoom"}
FORBIDDEN_ANIM = {"random", "physics", "time-based", "mouse"}
ARABIC = re.compile(r"[\u0600-\u06FF]")
PRESENTATION = re.compile(r"[\uFB50-\uFDFF\uFE70-\uFEFF]")


def components():
    return {"components": [
        dict(name=k, **v) for k, v in sorted(COMPONENTS.items())]}


def init_spec(title, duration=55.0, dilemma=""):
    """قالب شورت قصصي: هوك + كابشن + بطاقة معضلة + شعار."""
    duration = float(duration)
    if not 5 <= duration <= 180:
        raise ValueError("المدة بين 5 و180 ثانية")
    els = [
        _el("hook", "hook-title", title, 0.0),
        _el("cap1", "caption-bottom", "…", 0.0),
        _el("logo", "logo-mark", "", 0.0, duration=duration),
    ]
    if dilemma:
        els.append(_el("end", "dilemma-endcard", dilemma,
                       max(0.0, duration - 2.0)))
    return {"title": title, "width": 720, "height": 1280, "fps": 30,
            "duration": duration, "dir": "rtl", "elements": els}


def _el(eid, comp, text, start, duration=None):
    c = COMPONENTS[comp]
    return {"id": eid, "component": comp, "kind": c["kind"],
            "text": text, "start": float(start),
            "duration": float(c["duration"] if duration is None
                              else duration),
            "track": c["track"], "zone": c["zone"],
            "animation": {"type": c["animation"], "seekable": True}}


def add_component(spec, name, text="", start=0.0, eid=None):
    if name not in COMPONENTS:
        raise ValueError("مكوّن غير معروف: %s (المتاح: %s)"
                         % (name, "، ".join(sorted(COMPONENTS))))
    spec = json.loads(json.dumps(spec))
    eid = eid or "%s-%d" % (name, len(spec.get("elements", [])) + 1)
    if any(e.get("id") == eid for e in spec.get("elements", [])):
        raise ValueError("معرّف مكرر: %s" % eid)
    spec.setdefault("elements", []).append(_el(eid, name, text, start))
    return spec


def validate(spec):
    """فحص حتمية/بحث/RTL/مناطق — أخطاء تمنع، تحذيرات تُراجع."""
    errors, warnings = [], []
    dur = float(spec.get("duration") or 0)
    if dur <= 0:
        errors.append("مدة التكوين غير صالحة")
    if spec.get("fps") not in (24, 25, 30, 60):
        warnings.append("fps غير معتاد: %s" % spec.get("fps"))
    seen, tracks = set(), {}
    for e in spec.get("elements", []):
        eid = e.get("id", "?")
        if eid in seen:
            errors.append("معرّف مكرر: %s" % eid)
        seen.add(eid)
        start, edur = float(e.get("start", 0)), float(
            e.get("duration", 0))
        if start < 0 or edur <= 0 or start + edur > dur + 0.001:
            errors.append("%s: توقيت خارج مدة التكوين" % eid)
        if e.get("zone") == "top" and e.get("kind") == "text":
            errors.append("%s: نص أعلى الشاشة ممنوع" % eid)
        anim = (e.get("animation") or {})
        atype = anim.get("type", "none")
        if atype in FORBIDDEN_ANIM or not anim.get("seekable", True):
            errors.append("%s: حركة غير seekable (%s) — لا حتمية"
                          % (eid, atype))
        elif atype not in SEEKABLE:
            warnings.append("%s: حركة غير معروفة %s" % (eid, atype))
        text = e.get("text", "")
        if ARABIC.search(text):
            if spec.get("dir") != "rtl":
                errors.append("%s: نص عربي بلا dir=rtl" % eid)
            if PRESENTATION.search(text):
                warnings.append(
                    "%s: حروف عرض تقديمي — خطر تشكيل، أعد كتابتها "
                    "حروفًا عادية" % eid)
        for other in tracks.get(e.get("track"), []):
            if start < other[1] and other[0] < start + edur:
                warnings.append(
                    "%s يتداخل زمنيًا مع %s على نفس المسار"
                    % (eid, other[2]))
        tracks.setdefault(e.get("track"), []).append(
            (start, start + edur, eid))
    if not spec.get("elements"):
        errors.append("لا عناصر في التكوين")
    return {"ok": not errors, "errors": errors, "warnings": warnings,
            "elements": len(spec.get("elements", [])),
            "duration": dur}


def state_at(spec, t):
    """حالة التكوين عند زمن t — جوهر seekable: بلا تشغيل متسلسل."""
    t = float(t)
    active = []
    for e in spec.get("elements", []):
        start, edur = float(e["start"]), float(e["duration"])
        if start <= t < start + edur:
            progress = round((t - start) / edur, 4) if edur else 1.0
            active.append({"id": e["id"], "kind": e.get("kind"),
                           "zone": e.get("zone"),
                           "text": e.get("text", ""),
                           "progress": progress})
    return {"t": t, "active": active}


def preview(spec, times=None):
    dur = float(spec.get("duration") or 0)
    times = times or [0.0, round(dur / 2, 2), max(0.0, dur - 1.0)]
    return {"frames": [state_at(spec, t) for t in times],
            "note_ar": "معاينة حالة قبل الرندر — راجع الهوك "
                       "والختام واتجاه العربية"}


def render_plan(spec):
    """خطة رندر محلية dry-run: بصمة حتمية وإطارات وخطوات."""
    v = validate(spec)
    fps = int(spec.get("fps") or 30)
    digest = hashlib.sha256(json.dumps(
        spec, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
    return {"ok": v["ok"], "errors": v["errors"],
            "frames": int(round(float(spec.get("duration") or 0)
                                * fps)),
            "fps": fps, "spec_sha256": digest[:16],
            "steps_ar": ["validate: فحص حتمية وRTL ومناطق",
                         "preview: معاينة إطارات مفتاحية",
                         "render: خط melt/Concat المحلي (لا تنفيذ هنا)",
                         "qc: فحص كابشن أسفل ≤92% وشعار ومعضلة"],
            "dry_run": True}


def fidelity(spec, reference):
    """مطابقة إعادة بناء مرجع: أنواع وتوقيتات بدرجة 0–100."""
    def key(e):
        return (e.get("component") or e.get("kind"),
                round(float(e.get("start", 0))))
    mine = {key(e) for e in spec.get("elements", [])}
    ref = {key(e) for e in reference.get("elements", [])}
    if not ref:
        raise ValueError("مرجع بلا عناصر")
    hit = len(mine & ref)
    return {"score": round(100 * hit / len(ref)),
            "matched": hit, "reference": len(ref),
            "missing": sorted(str(k) for k in ref - mine),
            "note_ar": "مطابقة بنيوية فقط — راجع بصريًا، "
                       "ولا تعيد بناء مادة بلا حقوق"}


def _load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def register(subparsers):
    p = subparsers.add_parser(
        "html-frame",
        help="تكوين فيديو تصريحي seekable (أنماط HyperFrames من "
             "الصفر): card/components/init/validate/preview/"
             "render-plan/add/fidelity — بلا محركهم ولا Studio")
    p.add_argument("action", choices=[
        "card", "components", "init", "validate", "preview",
        "render-plan", "add", "fidelity"])
    p.add_argument("--spec", default="", help="ملف مواصفة JSON")
    p.add_argument("--reference", default="", help="مرجع (fidelity)")
    p.add_argument("--title", default="", help="عنوان (init)")
    p.add_argument("--duration", type=float, default=55.0)
    p.add_argument("--dilemma", default="", help="نص المعضلة (init)")
    p.add_argument("--component", default="", help="مكوّن (add)")
    p.add_argument("--text", default="", help="نص المكوّن (add)")
    p.add_argument("--start", type=float, default=0.0)
    p.add_argument("--times", default="",
                   help="أزمنة معاينة مفصولة بفواصل")
    return p


def dispatch(args):
    if args.action == "card":
        return {"card": CARD}
    if args.action == "components":
        return components()
    if args.action == "init":
        if not args.title:
            raise ValueError("init يحتاج --title")
        return init_spec(args.title, args.duration, args.dilemma)
    if not args.spec:
        raise ValueError("%s يحتاج --spec" % args.action)
    spec = _load(args.spec)
    if args.action == "validate":
        return validate(spec)
    if args.action == "preview":
        times = [float(x) for x in args.times.split(",") if x] or None
        return preview(spec, times)
    if args.action == "render-plan":
        return render_plan(spec)
    if args.action == "add":
        return add_component(spec, args.component, args.text,
                             args.start)
    if not args.reference:
        raise ValueError("fidelity يحتاج --reference")
    return fidelity(spec, _load(args.reference))


def _human(result):
    if "card" in result:
        c = result["card"]
        return "%s\nأُخذ: %s\nرُفض: %s\n%s" % (
            c["what"], "؛ ".join(c["taken"]),
            "؛ ".join(c["rejected"]), c["verdict"])
    if "components" in result:
        return "\n".join("%s — %s" % (c["name"], c["desc_ar"])
                         for c in result["components"])
    if "errors" in result and "frames" not in result:
        lines = ["سليم ✅" if result["ok"] else "أخطاء ❌"]
        lines += ["  ✗ " + e for e in result["errors"]]
        lines += ["  ⚠ " + w for w in result["warnings"]]
        return "\n".join(lines)
    if "frames" in result and "steps_ar" in result:
        return "خطة رندر dry-run: %d إطار، بصمة %s" % (
            result["frames"], result["spec_sha256"])
    if "frames" in result:
        return "\n".join(
            "t=%s: %s" % (f["t"], "، ".join(
                a["id"] for a in f["active"]) or "—")
            for f in result["frames"])
    if "score" in result:
        return "مطابقة %d/100 (%d/%d)" % (
            result["score"], result["matched"], result["reference"])
    return json.dumps(result, ensure_ascii=False, indent=1)
