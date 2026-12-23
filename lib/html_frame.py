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
RTL)، فحص حتمية وقابلية بحث، معاينة حالة عند زمن، مكوّنات
أصلية، وفحص مطابقة مرجع. وأنماط التشغيل الخارجي (CLI/render)
من الصفر أيضًا بأدواتنا المحلية: doctor وسقالة مشروع ورندر
فعلي Pillow→FFmpeg حتمي إطارًا بإطار مع كاش/استئناف وبريسيتات،
ودفعات متغيرات وتقسيم وظائف وإعادة رندر تزايدية ومسبار
وورقة اتصال — بلا تشغيل كودهم ولا نسخ ولا شبكة.
"""
import contextlib
import hashlib
import json
import os
import re
import shutil
import subprocess
import threading

CARD = {
    "source": "github.com/heygen-com/hyperframes فحص ساكن 2026-12-17 (Apache-2.0) + مقال n8nar 2026-12-15",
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
              "فحص RTL/تشكيل عربي قبل التصدير",
              "frame.md: رموز تصميم مقلوبة للكاميرا (frame-tokens)",
              "كتالوج مكوّنات/انتقالات أصلي قابل للبحث",
              "عينات أسلوب خمسة قبل الإنتاج",
              "كابشن حركي كلمة-كلمة أسفل الصورة",
              "تحرير خط زمني نقل/تقصير/حذف مع فحص",
              "خلط صوت موضوع وموسيقى -26dB",
              "خطة وسائط محلية وlint وفحص إطارات",
              "عرض شرائح وخطة نقل وإعادة بناء لمادة نملكها",
              "مشاركة مراجعة بنسخ وسجل تغيير",
              "تشغيل خارجي من الصفر: doctor بيئة محلية",
              "سقالة مشروع (مواصفة/أصول/بيان) بلا قالبهم",
              "رندر فعلي حتمي Pillow→FFmpeg ببريسيتات",
              "كاش بصمة واستئناف: لا إعادة رندر بلا تغيير",
              "دفعات متغيرات وتقسيم وظائف مقاطع قابلة للاستئناف",
              "إعادة رندر تزايدية للمقاطع المتغيرة فقط",
              "مسبار مخرجات وورقة اتصال إطارات مفتاحية",
              "كود core: متغيرات معلنة بأنواع وقيم افتراضية وفحص",
              "كود core: مجمّع توقيت إطاري وعقد تكوين وحزمة واحدة",
              "كود engine: بروتوكول seek إطاري وجلسة التقاط قابلة للاستئناف",
              "كود engine: ترميز مقاطع مجمعة ودمج صوت وحل إعدادات بمصدر",
              "كود producer: وظيفة بمراحل وتقدم وصيغ إخراج متعددة",
              "كود producer: رندر موزع خطة/مقطع/تجميع بتحقق بصمات",
              "كود producer: معايرة كلفة التقاط لحجم العمال وخطة التقاط",
              "كود cli: قياس صوت (ذروة/صمت/جهارة) وتطبيع LUFS جاف افتراضيًا",
              "كود cli: مغلف تشخيص/نتيجة منقّى بقائمة سماح",
              "كود cli: lint بدرجات وعدّادات وقائمة تكوينات وقياس أداء ومعلومات بيئة",
              "كود player: مشغّل HTML مضمّن أصلي ببحث زمني",
              "كود shader-transitions: انتقالات xfade محلية بين مقطعين",
              "خطوط أساس ذهبية لبصمات إطارات وفحص انحدار",
              "سجل مكوّنات بإصدار مثبّت وبصمة قفل"],
    "rejected": ["محرك HyperFrames وCLI ومهاراته (لا تثبيت/نسخ/تشغيل)",
                 "Node/Chrome headless كاعتماد رندر عندنا",
                 "Studio السحابي وخدمات HeyGen المدفوعة",
                 "GSAP/Lottie/Three.js كاعتماديات",
                 "إعادة بناء فيديو الغير بلا حقوق",
                 "Studio/سحابة/Lambda وخطط Pro المدفوعة",
                 "أفاتار وتوليد HeyGen المدفوع",
                 "Figma/Remotion كاعتماديات تشغيل"],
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
    "kinetic-caption": {"kind": "text", "zone": "bottom",
                        "duration": 2.0, "track": 3,
                        "animation": "fade",
                        "desc_ar": "كابشن كلمة-كلمة أسفل الصورة بتوقيت مقاس"},
    "lower-third": {"kind": "text", "zone": "bottom",
                    "duration": 2.5, "track": 2, "animation": "fade",
                    "desc_ar": "اسم/صفة أسفل الصورة بعد الثانية 2"},
    "transition-flash": {"kind": "fx", "zone": "middle",
                         "duration": 0.4, "track": 5,
                         "animation": "fade",
                         "desc_ar": "وميض انتقال بين مشهدين (خطة فقط)"},
    "map-route": {"kind": "chart", "zone": "middle",
                  "duration": 4.0, "track": 1, "animation": "grow",
                  "desc_ar": "مسار خريطة يُرسم بزمن محسوب"},
    "counter": {"kind": "text", "zone": "middle", "duration": 3.0,
                "track": 2, "animation": "grow",
                "desc_ar": "عداد رقم مشتق من الإطار لا من الساعة"},
    "social-cta": {"kind": "text", "zone": "bottom",
                   "duration": 2.0, "track": 3, "animation": "fade",
                   "desc_ar": "دعوة متابعة لطيفة بلا بوابة"},
    "code-diff": {"kind": "text", "zone": "middle",
                  "duration": 4.0, "track": 1, "animation": "fade",
                  "desc_ar": "عرض فرق كود/نص لشرح تقني"},
    "slide": {"kind": "text", "zone": "middle", "duration": 5.0,
              "track": 1, "animation": "fade",
              "desc_ar": "شريحة عرض بملاحظات متحدث"},
}
# موضع الكابشن المعتمد 2026-12-18 («احسن»): الحافة السفلى
# عند 85.16% من الارتفاع (MarginV ‏190 عند 1280) — لا حد
# 92% القديم الملاصق لواجهة المنصات.
CAPTION_BOTTOM_MAX_FRACTION = 1.0 - 190.0 / 1280.0
CAPTION_BOTTOM_MAX_PCT = 85.16
SEEKABLE = {"none", "fade", "fade-scale", "grow", "slide", "zoom"}
FORBIDDEN_ANIM = {"random", "physics", "time-based", "mouse"}
ARABIC = re.compile(r"[\u0600-\u06FF]")
PRESENTATION = re.compile(r"[\uFB50-\uFDFF\uFE70-\uFEFF]")


def components():
    return {"components": [
        dict(name=k, **v) for k, v in sorted(COMPONENTS.items())]}


def init_spec(title, duration=55.0, dilemma=""):
    """قالب شورت قصصي: هوك + كابشن + شعار. dilemma مهمل
    عمدًا — بطاقة المعضلة محذوفة نهائيًا 2026-12-17."""
    duration = float(duration)
    if not 5 <= duration <= 180:
        raise ValueError("المدة بين 5 و180 ثانية")
    els = [
        _el("hook", "hook-title", title, 0.0),
        _el("cap1", "caption-bottom", "…", 0.0),
        _el("logo", "logo-mark", "", 0.0, duration=duration),
    ]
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
    spec = json.loads(json.dumps(spec, allow_nan=False))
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
        spec, ensure_ascii=False, sort_keys=True, allow_nan=False).encode()).hexdigest()
    return {"ok": v["ok"], "errors": v["errors"],
            "frames": int(round(float(spec.get("duration") or 0)
                                * fps)),
            "fps": fps, "spec_sha256": digest[:16],
            "steps_ar": ["validate: فحص حتمية وRTL ومناطق",
                         "preview: معاينة إطارات مفتاحية",
                         "render: خط melt/Concat المحلي (لا تنفيذ هنا)",
                         "qc: فحص كابشن أسفل ≤85.16% وشعار وغياب صيغة المعضلة"],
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


# --- أنماط مستودع HyperFrames الكامل (فحص ساكن 2026-12-17) من الصفر ---
STYLES = {
    "collage-explainer": "كولاج قصاصات لشرح قصصي",
    "finance-explainer": "أرقام ورسوم لشرح مالي",
    "science-explainer": "رسوم مبسطة لشرح علمي",
    "brand-3d": "هوية ثلاثية الأبعاد (خطة وصفية فقط عندنا)",
    "true-crime": "تحقيق قصصي داكن — الأقرب لقصصنا",
}
TRANSITIONS = ["flash-through-white", "crossfade", "dip-to-black",
               "slide-push", "zoom-cut"]
MEDIA_KINDS = ["music-local", "sfx-local", "image", "icon", "logo",
               "voiceover", "transcript", "cutout", "color-grade"]


def frame_tokens(brand="قصص وعبر"):
    """frame.md من الصفر: رموز تصميم ويب تُقلب للكاميرا."""
    return {"brand": brand, "canvas": {"w": 720, "h": 1280},
            "safe": {"caption_bottom_max_pct":
                     CAPTION_BOTTOM_MAX_PCT, "top_text": False},
            "type": {"hook_pt": [58, 44], "caption_pt": 34,
                     "dir": "rtl"},
            "color": {"ink": "#ffffff", "accent": "#f2c14e",
                      "scrim": "rgba(0,0,0,0.55)"},
            "motion": {"seekable_only": True, "still_images": True},
            "note_ar": "ذرات ثابتة وتركيب حر؛ الأرقام من السكربت"}


def catalog(query=""):
    q = (query or "").strip().lower()
    items = [dict(name=k, **v) for k, v in sorted(COMPONENTS.items())
             if not q or q in k or q in v["desc_ar"]]
    items += [{"name": t, "kind": "transition",
               "desc_ar": "انتقال أصلي قابل للإضافة"}
              for t in TRANSITIONS if not q or q in t]
    return {"items": items, "count": len(items),
            "note_ar": "كتالوجنا الأصلي؛ لا تثبيت مكوّنات خارجية"}


def style_sample(topic, style=""):
    if style and style not in STYLES:
        raise ValueError("أسلوب غير معروف: %s" % style)
    chosen = [style] if style else list(STYLES)
    return {"topic": topic, "styles": [
        {"name": s, "desc_ar": STYLES[s],
         "hook_ar": "افتح بـ%s: %s" % (STYLES[s], topic)}
        for s in chosen],
        "note_ar": "عيّنات أسلوب للاختيار قبل الإنتاج الكامل"}


def kinetic_captions(phrases):
    """كلمات موقوتة داخل كل عبارة بتناسب حروفها (تقدير معلن)."""
    out = []
    for ph in phrases:
        words = ph["text"].split()
        total = sum(len(w) for w in words) or 1
        t = float(ph["start"])
        span = float(ph["end"]) - t
        for w in words:
            d = span * len(w) / total
            out.append({"word": w, "start": round(t, 3),
                        "end": round(t + d, 3), "zone": "bottom"})
            t += d
    return {"words": out, "measured_phrases": True,
            "note_ar": "توقيت العبارة مقاس؛ داخلها تناسب معلن"}


def timeline_edit(spec, op, eid, value=0.0):
    """تحرير خط زمني: نقل/تقصير/حذف عنصر مع إعادة فحص."""
    spec = json.loads(json.dumps(spec, allow_nan=False))
    els = spec.get("elements", [])
    hit = [e for e in els if e.get("id") == eid]
    if not hit:
        raise ValueError("عنصر غير موجود: %s" % eid)
    e = hit[0]
    if op == "move":
        e["start"] = float(value)
    elif op == "trim":
        e["duration"] = float(value)
    elif op == "remove":
        spec["elements"] = [x for x in els if x.get("id") != eid]
    else:
        raise ValueError("عملية غير معروفة: %s" % op)
    return {"spec": spec, "validate": validate(spec)}


def audio_mix_plan(spec):
    """خطة خلط صوت موضوع: راوٍ أولًا وموسيقى -26dB تحته."""
    return {"tracks": [
        {"role": "narrator", "gain_db": 0, "duck": False},
        {"role": "music-local", "gain_db": -26, "duck": True},
        {"role": "sfx-local", "gain_db": -18, "duck": True}],
        "duration": spec.get("duration"),
        "note_ar": "موسيقى محلية فقط؛ لا خدمة مدفوعة"}


def media_plan(needs):
    bad = [n for n in needs if n not in MEDIA_KINDS]
    if bad:
        raise ValueError("وسائط غير مدعومة/مدفوعة: %s"
                         % "، ".join(bad))
    return {"needs": needs,
            "sources_ar": "محلي/مجاني موثق الحقوق فقط؛ "
                          "لا أفاتار ولا توليد مدفوع بلا موافقة مبلغ"}


def lint(spec):
    v = validate(spec)
    issues = list(v["errors"])
    for e in spec.get("elements", []):
        if e.get("kind") == "text" and len(e.get("text", "")) > 90:
            issues.append("%s: نص طويل لشاشة واحدة" % e["id"])
    return {"ok": not issues, "issues": issues,
            "warnings": v["warnings"]}


def inspect_frames(spec, times=None):
    return {"frames": preview(spec, times)["frames"],
            "lint": lint(spec),
            "note_ar": "فحص إطارات مفتاحية قبل الرندر"}


def slideshow_plan(title, slides):
    return {"title": title, "slides": [
        {"n": i + 1, "title": s, "notes_ar": "ملاحظات متحدث",
         "reveal": "fragment"} for i, s in enumerate(slides)],
        "note_ar": "عرض قابل للتنقل لا MP4؛ تفرع عند الحاجة"}


def port_plan(source):
    return {"source": source,
            "steps_ar": ["جرد العناصر والتوقيتات",
                         "تحويلها لمواصفة تصريحية عندنا",
                         "فحص مطابقة إطار بإطار (fidelity)",
                         "لا تشغيل كود المصدر"],
            "note_ar": "نقل بنية فقط لمادة نملك حقوقها"}


def reverse_plan(owned=False):
    if not owned:
        raise ValueError("إعادة البناء لمادة نملكها فقط (--owned)")
    return {"steps_ar": ["مسبار بنيوي محلي", "مواصفة قابلة للتعديل",
                         "مطابقة fidelity", "تعديل عنصر واحد كل مرة"],
            "note_ar": "لا إعادة بناء فيديو الغير"}


def share_plan(title, version=1):
    return {"title": title, "version": int(version),
            "history_ar": "كل تعديل نسخة جديدة بسجل تغيير",
            "note_ar": "مشاركة مراجعة محلية؛ لا حساب سحابي"}


# --- أنماط التشغيل الخارجي (render/CLI) من الصفر، محليًا فقط ---
PRESETS = {
    "draft": {"scale": 0.5, "fps_cap": 15, "crf": 28},
    "final": {"scale": 1.0, "fps_cap": 60, "crf": 20},
    "preview": {"scale": 0.25, "fps_cap": 10, "crf": 32},
}
_FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/noto/NotoKufiArabic-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSansArabic-Regular.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]


def _spec_digest(spec):
    return hashlib.sha256(json.dumps(
        spec, ensure_ascii=False, sort_keys=True, allow_nan=False).encode()).hexdigest()


def doctor():
    """فحص بيئة التشغيل المحلية قبل الرندر — بلا شبكة."""
    checks = {}
    for tool in ("ffmpeg", "ffprobe", "melt"):
        checks[tool] = bool(shutil.which(tool))
    try:
        import PIL  # noqa: F401
        checks["pillow"] = True
    except ImportError:
        checks["pillow"] = False
    try:
        from PIL import features
        checks["raqm_arabic"] = bool(features.check("raqm"))
    except Exception:
        checks["raqm_arabic"] = False
    checks["arabic_font"] = any(os.path.exists(p)
                                for p in _FONT_CANDIDATES)
    need = ("ffmpeg", "pillow", "arabic_font")
    return {"ok": all(checks[k] for k in need), "checks": checks,
            "presets": sorted(PRESETS),
            "note_ar": "رندرنا Pillow→FFmpeg محلي؛ لا Node/Chrome "
                       "ولا محرك خارجي ولا شبكة"}


def scaffold(title, out_dir, duration=55.0):
    """سقالة مشروع من الصفر: مواصفة + مجلد أصول + بيان."""
    if not title or not out_dir:
        raise ValueError("scaffold يحتاج --title و--out-dir")
    os.makedirs(os.path.join(out_dir, "assets"), exist_ok=True)
    spec = init_spec(title, duration)
    spec_path = os.path.join(out_dir, "spec.json")
    with open(spec_path, "w", encoding="utf-8") as f:
        json.dump(spec, f, ensure_ascii=False, indent=1, allow_nan=False)
    manifest = {"title": title, "spec_file": "spec.json",
                "assets_dir": "assets", "spec_sha256":
                _spec_digest(spec)[:16],
                "next_ar": ["validate", "preview", "render"]}
    with open(os.path.join(out_dir, "project.json"), "w",
              encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1, allow_nan=False)
    return {"project": out_dir, "spec": spec_path, **manifest}


def _font(size):
    from PIL import ImageFont
    for p in _FONT_CANDIDATES:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def _wrap(draw, text, font, max_w):
    lines, cur = [], ""
    for word in text.split():
        trial = (cur + " " + word).strip()
        if draw.textlength(trial, font=font,
                           direction="rtl") <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines[:4]


def _frame_image(spec, t, w, h):
    """إطار حتمي عند زمن t: صور ثابتة ونص وسط/أسفل فقط."""
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (w, h), (18, 20, 34))
    d = ImageDraw.Draw(img, "RGBA")
    for y in range(h):  # تدرج عمودي ثابت
        d.line([(0, y), (w, y)],
               fill=(18 + y * 22 // h, 20, 34 + y * 18 // h))
    scale = w / 720.0
    for e in sorted(spec.get("elements", []),
                    key=lambda x: x.get("track", 0)):
        start, edur = float(e["start"]), float(e["duration"])
        if not (start <= t < start + edur):
            continue
        prog = (t - start) / edur if edur else 1.0
        alpha = 255
        if (e.get("animation") or {}).get("type") == "fade":
            alpha = int(255 * min(1.0, prog * 4, (1 - prog) * 4 + 0.2))
        src = e.get("src", "")
        if e.get("kind") == "image" and src and os.path.exists(src):
            pic = Image.open(src).convert("RGB")
            pic.thumbnail((w, h))
            img.paste(pic, ((w - pic.width) // 2,
                            (h - pic.height) // 2))
            d = ImageDraw.Draw(img, "RGBA")
            continue
        text = (e.get("text") or "").strip()
        if not text or text == "…":
            continue
        zone = e.get("zone", "bottom")
        size = int((54 if zone == "middle" else 36) * scale) or 12
        font = _font(size)
        lines = _wrap(d, text, font, int(w * 0.88))
        lh = int(size * 1.45)
        block = lh * len(lines)
        y0 = int(h * 0.42) - block // 2 if zone == "middle" \
            else int(h * CAPTION_BOTTOM_MAX_FRACTION) - block
        d.rounded_rectangle(
            [int(w * 0.04), y0 - int(14 * scale),
             int(w * 0.96), y0 + block + int(10 * scale)],
            radius=int(18 * scale), fill=(0, 0, 0, min(alpha, 150)))
        for i, line in enumerate(lines):
            d.text((w // 2, y0 + i * lh), line, font=font,
                   fill=(255, 255, 255, alpha), anchor="ma",
                   direction="rtl", language="ar")
    return img


def probe(path):
    """مسبار مخرجات محلي بـffprobe."""
    if not os.path.exists(path):
        raise ValueError("ملف غير موجود: %s" % path)
    if not shutil.which("ffprobe"):
        return {"path": path, "bytes": os.path.getsize(path),
                "note_ar": "ffprobe غير متاح؛ الحجم فقط"}
    out = subprocess.run(
        ["ffprobe", "-v", "quiet", "-print_format", "json",
         "-show_format", "-show_streams", path],
        capture_output=True, text=True, errors="replace", timeout=60)
    info = json.loads(out.stdout or "{}")
    v = next((s for s in info.get("streams", [])
              if s.get("codec_type") == "video"), {})
    return {"path": path, "bytes": os.path.getsize(path),
            "duration": float(info.get("format", {})
                              .get("duration", 0) or 0),
            "width": v.get("width"), "height": v.get("height"),
            "codec": v.get("codec_name")}


_STDERR_TAIL_BYTES = 65536


def _run_pipe_writer(cmd, writer, timeout=600):
    """شغّل عملية تُغذَّى من stdin بلا جمود أنبوب (عيب مؤجل 6أ).

    stderr يُصرَّف متزامنًا في خيط (ذيل أخير محدود الذاكرة)
    بينما خيط آخر يغذّي stdin — فلا يمتلئ أنبوب stderr فيتوقف
    الابن عن قراءة stdin ويتجمد الأب في الكتابة. المهلة شاملة
    للتغذية والانتظار معًا: عند تجاوزها تُقتل العملية ويُرفع
    ValueError. يرجع (returncode, stderr_tail_text).
    """
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE,
                            stdout=subprocess.DEVNULL,
                            stderr=subprocess.PIPE)
    tail = bytearray()
    writer_errors = []

    def drain_stderr():
        with contextlib.suppress(OSError, ValueError):
            while True:
                chunk = proc.stderr.read1(65536)
                if not chunk:
                    break
                tail.extend(chunk)
                if len(tail) > _STDERR_TAIL_BYTES:
                    del tail[:-_STDERR_TAIL_BYTES]
        with contextlib.suppress(OSError, ValueError):
            proc.stderr.close()

    def feed_stdin():
        try:
            writer(proc.stdin)
        except (BrokenPipeError, OSError):
            # الابن مات/أغلق — حكمه في returncode وstderr
            writer_errors.append(None)
        except BaseException as exc:  # خطأ توليد إطارات: يُرفع بعد
            writer_errors.append(exc)
        finally:
            with contextlib.suppress(BrokenPipeError, OSError,
                                     ValueError):
                proc.stdin.close()

    drain = threading.Thread(target=drain_stderr, daemon=True)
    feed = threading.Thread(target=feed_stdin, daemon=True)
    drain.start()
    feed.start()
    try:
        returncode = proc.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait()
        feed.join(timeout=5)
        drain.join(timeout=5)
        raise ValueError(
            "تجاوزت العملية مهلة %s ثانية وقُتلت: %s"
            % (timeout,
               bytes(tail).decode("utf-8", "replace")[-400:]))
    feed.join(timeout=5)
    drain.join(timeout=5)
    real_errors = [e for e in writer_errors if e is not None]
    if real_errors:
        raise real_errors[0]
    return returncode, bytes(tail).decode("utf-8", "replace")


def render(spec, out_path, preset="final", audio="",
           force=False, timeout=600):
    """رندر فعلي محلي حتمي مع كاش بصمة واستئناف.

    إن وُجد المخرج وبيانه ببصمة المواصفة والبريسيت نفسيهما
    يُعاد من الكاش بلا رندر (نمط الاستئناف الخارجي من الصفر).
    """
    if preset not in PRESETS:
        raise ValueError("بريسيت غير معروف: %s (%s)"
                         % (preset, "، ".join(sorted(PRESETS))))
    v = validate(spec)
    if not v["ok"]:
        raise ValueError("مواصفة غير صالحة: %s"
                         % "؛ ".join(v["errors"]))
    if not out_path:
        raise ValueError("render يحتاج --out")
    if audio and not os.path.exists(audio):
        raise ValueError("صوت غير موجود: %s" % audio)
    digest = _spec_digest(spec)[:16]
    manifest_path = out_path + ".manifest.json"
    if not force and os.path.exists(out_path) \
            and os.path.exists(manifest_path):
        try:
            old = _load(manifest_path)
        except (OSError, ValueError):
            old = {}
        if old.get("spec_sha256") == digest \
                and old.get("preset") == preset:
            return {"out": out_path, "cached": True,
                    "spec_sha256": digest, "preset": preset,
                    "probe": probe(out_path),
                    "note_ar": "من الكاش: لا تغيير في المواصفة"}
    doc = doctor()
    if not doc["ok"]:
        raise ValueError("بيئة الرندر ناقصة: %s" % doc["checks"])
    p = PRESETS[preset]
    w = int(int(spec.get("width", 720)) * p["scale"]) // 2 * 2
    h = int(int(spec.get("height", 1280)) * p["scale"]) // 2 * 2
    fps = min(int(spec.get("fps", 30)), p["fps_cap"])
    dur = float(spec["duration"])
    frames = int(round(dur * fps))
    os.makedirs(os.path.dirname(os.path.abspath(out_path)),
                exist_ok=True)
    cmd = ["ffmpeg", "-y", "-f", "image2pipe", "-framerate",
           str(fps), "-i", "-"]
    if audio:
        cmd += ["-i", audio, "-shortest"]
    cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p",
            "-crf", str(p["crf"]), "-r", str(fps)]
    if audio:
        cmd += ["-c:a", "aac"]
    cmd += [out_path]
    def feed_frames(stdin):
        for i in range(frames):
            _frame_image(spec, i / fps, w, h).save(stdin, "PNG")

    returncode, err = _run_pipe_writer(cmd, feed_frames,
                                       timeout=timeout)
    if returncode != 0:
        raise ValueError("فشل ffmpeg: %s" % err[-400:])
    manifest = {"spec_sha256": digest, "preset": preset,
                "frames": frames, "fps": fps, "width": w,
                "height": h, "audio": bool(audio)}
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1, allow_nan=False)
    return {"out": out_path, "cached": False, **manifest,
            "probe": probe(out_path),
            "note_ar": "رندر محلي حتمي؛ صور ثابتة ونص أسفل/وسط"}


def batch_plan(titles, preset="draft"):
    """دفعة متغيرات: وظيفة لكل عنوان ببصمة، بلا تكرار."""
    if preset not in PRESETS:
        raise ValueError("بريسيت غير معروف: %s" % preset)
    jobs, seen = [], set()
    for title in titles:
        if title in seen:
            continue
        seen.add(title)
        spec = init_spec(title)
        jobs.append({"title": title, "preset": preset,
                     "spec_sha256": _spec_digest(spec)[:16],
                     "out": "out/%s.mp4" % _spec_digest(spec)[:8]})
    return {"jobs": jobs, "count": len(jobs),
            "note_ar": "نفّذ كل وظيفة بـrender؛ الكاش يمنع التكرار"}


def jobs_plan(spec, segment=10.0, workers=2):
    """تقسيم رندر طويل لمقاطع قابلة للاستئناف والتوازي."""
    segment = float(segment)
    if segment <= 0:
        raise ValueError("طول المقطع موجب")
    workers = max(1, min(int(workers), 4))
    dur = float(spec.get("duration") or 0)
    segs, t = [], 0.0
    while t < dur:
        end = min(dur, t + segment)
        key = "%s:%.2f-%.2f" % (_spec_digest(spec)[:8], t, end)
        segs.append({"start": round(t, 2), "end": round(end, 2),
                     "key": hashlib.sha256(
                         key.encode()).hexdigest()[:12],
                     "worker": len(segs) % workers})
        t = end
    return {"segments": segs, "count": len(segs),
            "workers": workers,
            "note_ar": "مقطع منجز ببصمته لا يُعاد عند الاستئناف"}


def incremental(old_spec, new_spec, segment=10.0):
    """مقاطع تحتاج إعادة رندر فقط عند تغيّر المواصفة."""
    def seg_hash(spec, a, b):
        els = [e for e in spec.get("elements", [])
               if float(e["start"]) < b
               and float(e["start"]) + float(e["duration"]) > a]
        return _spec_digest({"els": els})[:12]
    dur = float(new_spec.get("duration") or 0)
    changed, t = [], 0.0
    while t < dur:
        end = min(dur, t + float(segment))
        if seg_hash(old_spec, t, end) != seg_hash(new_spec, t, end):
            changed.append({"start": round(t, 2),
                            "end": round(end, 2)})
        t = end
    return {"changed": changed, "count": len(changed),
            "note_ar": "الباقي من الكاش؛ لا رندر كامل بلا سبب"}


def contact_sheet(video, out_path, count=6):
    """ورقة اتصال إطارات مفتاحية من مخرج محلي بـffmpeg."""
    if not os.path.exists(video):
        raise ValueError("فيديو غير موجود: %s" % video)
    if not out_path:
        raise ValueError("contact-sheet يحتاج --out")
    count = max(1, min(int(count), 12))
    dur = probe(video).get("duration") or 0
    if dur <= 0:
        raise ValueError("مدة الفيديو غير مقروءة")
    step = dur / count
    cmd = ["ffmpeg", "-y", "-i", video, "-vf",
           "fps=1/%.3f,scale=180:-1,tile=%dx1" % (step, count),
           "-frames:v", "1", out_path]
    r = subprocess.run(cmd, capture_output=True, text=True, errors="replace",
                       timeout=120)
    if r.returncode != 0 or not os.path.exists(out_path):
        raise ValueError("فشلت ورقة الاتصال: %s" % r.stderr[-300:])
    return {"out": out_path, "frames": count,
            "bytes": os.path.getsize(out_path)}


# --- أنماط كود HyperFrames (core/engine/producer/cli/player) من الصفر ---
# فحص ساكن لحزمهم 2026-12-17: لم يُنسخ كود ولم يُشغَّل شيء منهم؛
# التنفيذ كله بأدواتنا المحلية (Pillow/FFmpeg/بايثون) وقواعدنا
# (نص وسط/أسفل، RTL، صور ثابتة، لا شبكة ولا حسابات).
import base64
import glob as _glob
import math
import time as _time

VAR_TYPES = {"string": str, "number": (int, float),
             "boolean": bool}
_VAR_RE = re.compile(r"\{\{\s*([A-Za-z_][A-Za-z0-9_]*)\s*\}\}")
FORMATS = {"mp4": "libx264", "webm": "libvpx-vp9",
           "mov": "libx264", "gif": None, "png-sequence": None}
QUALITY = {"draft": "draft", "standard": "final",
           "high": "final"}


def variables(spec):
    """متغيرات معلنة: نوع/افتراضي/إلزامي + استعمالاتها بالنصوص."""
    decl = spec.get("variables") or {}
    used = {}
    for e in spec.get("elements", []):
        for name in _VAR_RE.findall(e.get("text", "")):
            used.setdefault(name, []).append(e.get("id"))
    errors = []
    for name, d in decl.items():
        if not isinstance(d, dict) or d.get("type", "string") \
                not in VAR_TYPES:
            errors.append("%s: إعلان متغير غير صالح" % name)
        elif "default" in d and not isinstance(
                d["default"], VAR_TYPES[d.get("type", "string")]):
            errors.append("%s: الافتراضي لا يطابق النوع" % name)
    for name in used:
        if name not in decl:
            errors.append("%s: مستعمل بلا إعلان" % name)
    return {"declared": decl, "used": used,
            "ok": not errors, "errors": errors}


def substitute(spec, values=None):
    """تعويض {{متغير}} بقيم مفحوصة النوع؛ إلزامي بلا قيمة = خطأ."""
    values = values or {}
    decl = spec.get("variables") or {}
    out = json.loads(json.dumps(spec, allow_nan=False))
    resolved = {}
    for name, d in decl.items():
        if name in values:
            v = values[name]
            typ = d.get("type", "string")
            if typ == "number":
                v = float(v)
            elif typ == "boolean":
                v = str(v).lower() in ("1", "true", "yes") \
                    if isinstance(v, str) else bool(v)
            else:
                v = str(v)
            resolved[name] = v
        elif "default" in d:
            resolved[name] = d["default"]
        elif d.get("required"):
            raise ValueError("متغير إلزامي بلا قيمة: %s" % name)
    for name in values:
        if name not in decl:
            raise ValueError("قيمة لمتغير غير معلن: %s" % name)

    def rep(m):
        name = m.group(1)
        if name not in resolved:
            raise ValueError("متغير بلا قيمة ولا افتراضي: %s" % name)
        return str(resolved[name])
    for e in out.get("elements", []):
        if e.get("text"):
            e["text"] = _VAR_RE.sub(rep, e["text"])
    if out.get("title"):
        out["title"] = _VAR_RE.sub(rep, out["title"])
    return {"spec": out, "resolved": resolved}


def _fps_rational(spec):
    fps = spec.get("fps", 30)
    if isinstance(fps, dict):
        return int(fps["num"]), int(fps.get("den", 1))
    return int(fps), 1


def compile_spec(spec, values=None):
    """مجمّع توقيت: عقد تكوين + خط زمني إطاري دقيق لكل عنصر."""
    sub = substitute(spec, values)
    spec = sub["spec"]
    v = validate(spec)
    num, den = _fps_rational(spec)
    fps = num / den
    dur = float(spec.get("duration") or 0)
    total = int(math.ceil(dur * fps))
    timeline = []
    for e in sorted(spec.get("elements", []),
                    key=lambda x: (x.get("track", 0),
                                   float(x["start"]))):
        sf = int(round(float(e["start"]) * fps))
        ef = int(round((float(e["start"])
                        + float(e["duration"])) * fps))
        timeline.append({"id": e["id"], "track": e.get("track"),
                         "start_frame": sf, "end_frame": ef,
                         "frames": max(0, ef - sf),
                         "zone": e.get("zone")})
    contract = {"ok": v["ok"] and total > 0,
                "errors": v["errors"], "warnings": v["warnings"],
                "checks_ar": ["معرّفات فريدة", "توقيت داخل المدة",
                              "لا نص أعلى", "حركة seekable",
                              "RTL للنص العربي",
                              "متغيرات معلنة ومُعوَّضة"]}
    return {"ok": contract["ok"], "contract": contract,
            "fps": {"num": num, "den": den},
            "total_frames": total, "duration": dur,
            "timeline": timeline, "resolved": sub["resolved"],
            "spec_sha256": _spec_digest(spec)[:16]}


def bundle(spec, out_path):
    """حزمة واحدة: مواصفة + أصول محلية مضمّنة ببصماتها."""
    if not out_path:
        raise ValueError("bundle يحتاج --out")
    assets = []
    for e in spec.get("elements", []):
        src = e.get("src", "")
        if src:
            if not os.path.exists(src):
                raise ValueError("أصل مفقود: %s" % src)
            raw = open(src, "rb").read()
            assets.append({"element": e["id"], "name":
                           os.path.basename(src),
                           "sha256": hashlib.sha256(raw)
                           .hexdigest()[:16],
                           "bytes": len(raw),
                           "data_b64": base64.b64encode(raw)
                           .decode()})
    doc = {"kind": "html-frame-bundle", "version": 1,
           "spec": spec, "assets": assets,
           "spec_sha256": _spec_digest(spec)[:16]}
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, allow_nan=False)
    return {"out": out_path, "assets": len(assets),
            "bytes": os.path.getsize(out_path),
            "spec_sha256": doc["spec_sha256"]}


def _ease(kind, p):
    p = max(0.0, min(1.0, p))
    if kind in ("fade", "fade-scale", "grow"):
        return round(p * p * (3 - 2 * p), 4)  # smoothstep أصلي
    return round(p, 4)


def seek(spec, t):
    """بروتوكول seek: حالة إطارية دقيقة عند زمن (مدة + بحث)."""
    num, den = _fps_rational(spec)
    fps = num / den
    dur = float(spec.get("duration") or 0)
    frame = int(round(float(t) * fps))
    frame = max(0, min(frame, int(math.ceil(dur * fps)) - 1))
    exact = frame / fps
    state = state_at(spec, exact)
    for a in state["active"]:
        e = next(x for x in spec["elements"] if x["id"] == a["id"])
        a["eased"] = _ease((e.get("animation") or {})
                           .get("type", "none"), a["progress"])
    return {"duration": dur, "frame": frame, "t": round(exact, 4),
            "fps": {"num": num, "den": den}, "active": state["active"]}


def capture_session(spec, out_dir, preset="preview"):
    """جلسة التقاط: إطارات PNG ببيان؛ الموجود يُتخطى (استئناف)."""
    if preset not in PRESETS:
        raise ValueError("بريسيت غير معروف: %s" % preset)
    if not out_dir:
        raise ValueError("session يحتاج --out-dir")
    v = validate(spec)
    if not v["ok"]:
        raise ValueError("مواصفة غير صالحة: %s" % "؛ ".join(v["errors"]))
    p = PRESETS[preset]
    w = int(int(spec.get("width", 720)) * p["scale"]) // 2 * 2
    h = int(int(spec.get("height", 1280)) * p["scale"]) // 2 * 2
    fps = min(int(spec.get("fps", 30)), p["fps_cap"])
    frames = int(round(float(spec["duration"]) * fps))
    os.makedirs(out_dir, exist_ok=True)
    digest = _spec_digest(spec)[:16]
    man_path = os.path.join(out_dir, "session.json")
    old = {}
    if os.path.exists(man_path):
        try:
            old = _load(man_path)
        except (OSError, ValueError):
            old = {}
    same = old.get("spec_sha256") == digest \
        and old.get("preset") == preset
    captured = skipped = 0
    for i in range(frames):
        path = os.path.join(out_dir, "frame-%05d.png" % i)
        if same and os.path.exists(path) \
                and os.path.getsize(path) > 0:
            skipped += 1
            continue
        _frame_image(spec, i / fps, w, h).save(path)
        captured += 1
    manifest = {"spec_sha256": digest, "preset": preset,
                "frames": frames, "fps": fps, "width": w,
                "height": h, "state": "closed"}
    with open(man_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1, allow_nan=False)
    return {**manifest, "dir": out_dir, "captured": captured,
            "skipped_cached": skipped}


def encode_chunks(chunks, out_path, audio=""):
    """ترميز مقاطع مجمعة (concat) ثم دمج صوت اختياري."""
    chunks = [c for c in chunks if c]
    if not chunks or not out_path:
        raise ValueError("encode يحتاج مقاطع و--out")
    for c in chunks:
        if not os.path.exists(c):
            raise ValueError("مقطع مفقود: %s" % c)
    if audio and not os.path.exists(audio):
        raise ValueError("صوت مفقود: %s" % audio)
    list_path = out_path + ".concat.txt"
    with open(list_path, "w", encoding="utf-8") as f:
        for c in chunks:
            f.write("file '%s'\n" % os.path.abspath(c)
                    .replace("'", "'\\''"))
    cmd = ["ffmpeg", "-y", "-f", "concat", "-safe", "0",
           "-i", list_path]
    if audio:
        cmd += ["-i", audio, "-map", "0:v", "-map", "1:a",
                "-shortest", "-c:a", "aac"]
    cmd += ["-c:v", "copy", out_path]
    r = subprocess.run(cmd, capture_output=True, text=True, errors="replace",
                       timeout=600)
    os.unlink(list_path)
    if r.returncode != 0:
        # إعادة ترميز عند اختلاف المقاطع
        cmd[cmd.index("copy")] = "libx264"
        with open(list_path, "w", encoding="utf-8") as f:
            for c in chunks:
                f.write("file '%s'\n" % os.path.abspath(c))
        r = subprocess.run(cmd, capture_output=True, text=True, errors="replace",
                           timeout=600)
        os.unlink(list_path)
        if r.returncode != 0:
            raise ValueError("فشل التجميع: %s" % r.stderr[-300:])
    return {"out": out_path, "chunks": len(chunks),
            "audio": bool(audio), "probe": probe(out_path)}


def resolve_config(spec=None, explicit=None):
    """حل إعدادات بطبقات مع مصدر كل قيمة: افتراضي<مواصفة<بيئة<صريح."""
    layers = [("default", {"preset": "final", "format": "mp4",
                           "quality": "standard", "workers": 2}),
              ("spec", (spec or {}).get("config") or {}),
              ("env", {k[17:].lower(): v for k, v in os.environ
                       .items()
                       if k.startswith("STUDIO_HTML_FRAME_")}),
              ("explicit", explicit or {})]
    config, provenance = {}, {}
    for name, vals in layers:
        for k, v in vals.items():
            if v not in (None, ""):
                config[k] = v
                provenance[k] = name
    return {"config": config, "provenance": provenance}


STAGES = ["compile", "probe", "extract-videos", "audio",
          "calibrate", "capture-plan", "capture", "encode",
          "assemble"]


def job_plan(spec, fmt="mp4", quality="standard"):
    """وظيفة منتج: مراحل مرتبة وتقدم وصيغة/جودة مفحوصتان."""
    if fmt not in FORMATS:
        raise ValueError("صيغة غير مدعومة: %s (%s)"
                         % (fmt, "، ".join(sorted(FORMATS))))
    if quality not in QUALITY:
        raise ValueError("جودة غير معروفة: %s" % quality)
    comp = compile_spec(spec)
    return {"ok": comp["ok"], "format": fmt, "quality": quality,
            "preset": QUALITY[quality],
            "total_frames": comp["total_frames"],
            "stages": [{"name": s, "progress_pct":
                        round(100 * (i + 1) / len(STAGES))}
                       for i, s in enumerate(STAGES)],
            "capture_kind": "segmented" if comp["total_frames"] > 900
            else "streaming",
            "note_ar": "HDR/سحابة مرفوضان؛ محلي فقط"}


def distributed_plan(spec, out_dir, segment=10.0, fmt="mp4"):
    """خطة موزعة محلية: بيان مقاطع ببصمات يتحقق منه التجميع."""
    if fmt not in ("mp4", "mov", "webm", "png-sequence"):
        raise ValueError("صيغة لا تدعم التوزيع: %s" % fmt)
    if not out_dir:
        raise ValueError("distributed يحتاج --out-dir")
    os.makedirs(out_dir, exist_ok=True)
    jobs = jobs_plan(spec, segment, 4)
    plan = {"kind": "html-frame-distributed", "format": fmt,
            "spec": spec, "spec_sha256": _spec_digest(spec)[:16],
            "segment": float(segment),
            "chunks": [{"index": i, **s, "file":
                        "chunk-%03d.mp4" % i}
                       for i, s in enumerate(jobs["segments"])]}
    path = os.path.join(out_dir, "plan.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(plan, f, ensure_ascii=False, indent=1, allow_nan=False)
    return {"plan": path, "chunk_count": len(plan["chunks"]),
            "chunks": plan["chunks"]}


def render_chunk(plan_dir, index, preset="preview"):
    """رندر مقطع واحد من خطة موزعة (مواصفة مقصوصة زمنيًا)."""
    plan = _load(os.path.join(plan_dir, "plan.json"))
    chunks = plan["chunks"]
    if not 0 <= int(index) < len(chunks):
        raise ValueError("مقطع خارج الخطة: %s" % index)
    ch = chunks[int(index)]
    spec = json.loads(json.dumps(plan["spec"], allow_nan=False))
    spec["duration"] = round(ch["end"] - ch["start"], 3)
    els = []
    for e in spec.get("elements", []):
        s = float(e["start"]) - ch["start"]
        end = s + float(e["duration"])
        if end <= 0 or s >= spec["duration"]:
            continue
        e = dict(e)
        e["start"] = round(max(0.0, s), 3)
        e["duration"] = round(min(end, spec["duration"])
                              - e["start"], 3)
        if e["duration"] > 0:
            els.append(e)
    spec["elements"] = els or [{"id": "blank", "kind": "text",
                                "text": "", "start": 0.0,
                                "duration": spec["duration"],
                                "track": 0, "zone": "bottom",
                                "animation": {"type": "none",
                                              "seekable": True}}]
    out = os.path.join(plan_dir, ch["file"])
    r = render(spec, out, preset)
    return {"index": int(index), "out": out, "cached": r["cached"],
            "key": ch["key"]}


def assemble(plan_dir, out_path):
    """تجميع مقاطع خطة بعد تحقق وجودها كلها وبصمة الخطة."""
    plan = _load(os.path.join(plan_dir, "plan.json"))
    if plan.get("spec_sha256") != _spec_digest(plan["spec"])[:16]:
        raise ValueError("بصمة الخطة لا تطابق مواصفتها")
    files = [os.path.join(plan_dir, c["file"])
             for c in plan["chunks"]]
    missing = [f for f in files if not os.path.exists(f)]
    if missing:
        raise ValueError("مقاطع ناقصة: %s" % "، ".join(missing))
    r = encode_chunks(files, out_path)
    return {**r, "chunk_count": len(files)}


def calibrate(spec, sample_frames=6):
    """معايرة كلفة التقاط مقاسة -> عدد عمال مقترح (سقف 4)."""
    n = max(1, min(int(sample_frames), 30))
    t0 = _time.perf_counter()
    for i in range(n):
        _frame_image(spec, i * 0.5, 360, 640)
    dt = _time.perf_counter() - t0
    per = dt / n
    total = compile_spec(spec)["total_frames"]
    workers = 1 if per < 0.02 else 2 if per < 0.08 else 4
    return {"sample_frames": n, "seconds_per_frame": round(per, 4),
            "total_frames": total,
            "estimated_seconds_1_worker": round(per * total, 1),
            "recommended_workers": workers,
            "note_ar": "قياس محلي فعلي لا تقدير نظري"}


def _ffmpeg_measure(path):
    if not os.path.exists(path):
        raise ValueError("ملف صوت مفقود: %s" % path)
    loud = subprocess.run(
        ["ffmpeg", "-i", path, "-af",
         "loudnorm=print_format=json", "-f", "null", "-"],
        capture_output=True, text=True, errors="replace", timeout=300)
    m = re.search(r"\{\s*\"input_i\".*?\}", loud.stderr, re.S)
    data = json.loads(m.group(0)) if m else {}
    sil = subprocess.run(
        ["ffmpeg", "-i", path, "-af",
         "silencedetect=noise=-45dB:d=0.4", "-f", "null", "-"],
        capture_output=True, text=True, errors="replace", timeout=300)
    silences = [{"start": float(a), "end": float(b)}
                for a, b in re.findall(
                    r"silence_start: ([\d.]+).*?silence_end: "
                    r"([\d.]+)", sil.stderr, re.S)]
    return data, silences


def audio_measure(path):
    """قياس صوت: جهارة متكاملة وذروة حقيقية وصمت (ffmpeg محلي)."""
    data, silences = _ffmpeg_measure(path)
    return {"path": path,
            "integrated_lufs": float(data.get("input_i", 0) or 0),
            "true_peak_dbtp": float(data.get("input_tp", 0) or 0),
            "loudness_range": float(data.get("input_lra", 0) or 0),
            "silences": silences,
            "note_ar": "قياس فعلي بـloudnorm/silencedetect"}


def normalize_audio(reference, target, out_path="", write=False):
    """تطبيع جهارة الهدف للمرجع: جاف افتراضيًا، سقف +12dB و-1.5dBTP."""
    ref = audio_measure(reference)
    tgt = audio_measure(target)
    want = ref["integrated_lufs"] - tgt["integrated_lufs"]
    cap_peak = -1.5 - tgt["true_peak_dbtp"]
    applied = max(-24.0, min(want, 12.0, cap_peak))
    result = {"reference_lufs": ref["integrated_lufs"],
              "target_lufs": tgt["integrated_lufs"],
              "wanted_gain_db": round(want, 2),
              "applied_gain_db": round(applied, 2),
              "shortfall_db": round(want - applied, 2),
              "dry_run": not write}
    if write:
        if not out_path:
            raise ValueError("normalize --write يحتاج --out")
        r = subprocess.run(
            ["ffmpeg", "-y", "-i", target, "-af",
             "volume=%.2fdB" % applied, out_path],
            capture_output=True, text=True, errors="replace", timeout=300)
        if r.returncode != 0:
            raise ValueError("فشل التطبيع: %s" % r.stderr[-300:])
        result["out"] = out_path
        result["measured_after"] = audio_measure(out_path)
    return result


def diagnostic_envelope(result, ok=True):
    """مغلف نتيجة/تشخيص منقّى: قائمة سماح فقط، بلا مسارات/رسائل."""
    allow = ("preset", "frames", "fps", "width", "height",
             "cached", "spec_sha256", "format", "chunk_count")
    body = {k: result[k] for k in allow if k in result}
    return {"version": 1, "operation": "render", "ok": bool(ok),
            **body,
            "note_ar": "منقّى: لا مسارات ولا stderr ولا معرّفات"}


def lint_findings(spec, verbose=False):
    """lint بدرجات: أخطاء/تحذيرات/معلومات مع عدّادات (CI)."""
    base = lint(spec)
    findings = [{"level": "error", "message": m}
                for m in base["issues"]]
    findings += [{"level": "warning", "message": m}
                 for m in base["warnings"]]
    if verbose:
        findings.append({"level": "info",
                         "message": "عناصر: %d"
                         % len(spec.get("elements", []))})
        for e in spec.get("elements", []):
            if e.get("src", "").startswith("http"):
                findings.append({"level": "info", "message":
                                 "%s: اعتماد خارجي" % e["id"]})
    counts = {lvl: sum(1 for f in findings if f["level"] == lvl)
              for lvl in ("error", "warning", "info")}
    return {"ok": counts["error"] == 0, "findings": findings,
            "errorCount": counts["error"],
            "warningCount": counts["warning"],
            "infoCount": counts["info"]}


def list_compositions(directory):
    """قائمة تكوينات مشروع: ملفات مواصفة صالحة في مجلد."""
    if not os.path.isdir(directory):
        raise ValueError("مجلد غير موجود: %s" % directory)
    out = []
    for path in sorted(_glob.glob(os.path.join(directory, "*.json"))):
        try:
            doc = _load(path)
        except (OSError, ValueError):
            continue
        if isinstance(doc, dict) and doc.get("elements"):
            out.append({"file": os.path.basename(path),
                        "title": doc.get("title", ""),
                        "duration": doc.get("duration"),
                        "elements": len(doc["elements"]),
                        "valid": validate(doc)["ok"]})
    return {"compositions": out, "count": len(out)}


def benchmark(spec, frames=10):
    """قياس أداء رندر إطارات معاينة (زمن فعلي)."""
    n = max(1, min(int(frames), 60))
    t0 = _time.perf_counter()
    for i in range(n):
        _frame_image(spec, i * 0.25, 360, 640)
    dt = _time.perf_counter() - t0
    return {"frames": n, "seconds": round(dt, 3),
            "fps_measured": round(n / dt, 2) if dt else None,
            "size": "360x640"}


def info():
    """معلومات إصدار/بيئة محلية بلا شبكة."""
    import platform
    import sys as _sys
    return {"tool": "html-frame (أنماط من الصفر)",
            "python": _sys.version.split()[0],
            "platform": platform.system(),
            "doctor": doctor(),
            "actions_note_ar": "كل التشغيل محلي"}


def player_html(spec, out_path):
    """مشغّل مضمّن أصلي: HTML واحد ببحث زمني وكابشن أسفل."""
    if not out_path:
        raise ValueError("player يحتاج --out")
    comp = compile_spec(spec)
    els = [{"id": e["id"], "text": e.get("text", ""),
            "start": float(e["start"]),
            "end": float(e["start"]) + float(e["duration"]),
            "zone": e.get("zone", "bottom")}
           for e in spec.get("elements", []) if e.get("text")]
    data = json.dumps({"duration": comp["duration"],
                       "elements": els}, ensure_ascii=False, allow_nan=False)
    html = ("<!doctype html><html lang=ar dir=rtl><meta charset=utf-8>"
            "<title>%s</title><style>body{background:#12142a;"
            "color:#fff;font-family:sans-serif;text-align:center}"
            "#stage{position:relative;width:min(92vw,405px);"
            "aspect-ratio:9/16;margin:auto;background:#1b1e38;"
            "overflow:hidden}.el{position:absolute;left:4%%;"
            "right:4%%;background:rgba(0,0,0,.55);padding:8px;"
            "border-radius:12px;display:none}"
            ".middle{top:42%%}.bottom{bottom:8%%}"
            "input{width:min(92vw,405px)}</style>"
            "<div id=stage></div><input id=seek type=range min=0 "
            "step=0.01><div id=t></div><script>const D=%s;"
            "const st=document.getElementById('stage');"
            "D.elements.forEach(e=>{const d=document.createElement"
            "('div');d.className='el '+e.zone;d.textContent=e.text;"
            "d.id='e-'+e.id;st.appendChild(d)});"
            "const sk=document.getElementById('seek');"
            "sk.max=D.duration;function show(t){D.elements.forEach"
            "(e=>{document.getElementById('e-'+e.id).style.display="
            "(t>=e.start&&t<e.end)?'block':'none'});"
            "document.getElementById('t').textContent=t.toFixed(2)"
            "+' / '+D.duration}sk.oninput=()=>show(+sk.value);"
            "show(0)</script></html>"
            % (spec.get("title", "قصص وعبر"), data))
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html)
    return {"out": out_path, "bytes": os.path.getsize(out_path),
            "elements": len(els),
            "note_ar": "مشغّل أصلي واحد بلا مكتبات خارجية"}


XFADE = {"crossfade": "fade", "dip-to-black": "fadeblack",
         "flash-through-white": "fadewhite",
         "slide-push": "slideleft", "zoom-cut": "zoomin"}


def transition_render(first, second, out_path,
                      kind="crossfade", duration=0.5):
    """انتقال محلي بين مقطعين بـxfade (بديل shader من الصفر)."""
    if kind not in XFADE:
        raise ValueError("انتقال غير معروف: %s" % kind)
    for p in (first, second):
        if not os.path.exists(p):
            raise ValueError("مقطع مفقود: %s" % p)
    if not out_path:
        raise ValueError("transition يحتاج --out")
    d1 = probe(first).get("duration") or 0
    offset = max(0.0, d1 - float(duration))
    fc = "[0:v][1:v]xfade=transition=%s:duration=%.3f:offset=%.3f[v]" \
        % (XFADE[kind], float(duration), offset)
    r = subprocess.run(
        ["ffmpeg", "-y", "-i", first, "-i", second,
         "-filter_complex", fc, "-map", "[v]", "-c:v", "libx264",
         "-pix_fmt", "yuv420p", out_path],
        capture_output=True, text=True, errors="replace", timeout=600)
    if r.returncode != 0:
        raise ValueError("فشل الانتقال: %s" % r.stderr[-300:])
    return {"out": out_path, "kind": kind,
            "probe": probe(out_path)}


def golden(spec, baseline_path, write=False):
    """خط أساس ذهبي: بصمات إطارات مفتاحية وفحص انحدار."""
    times = [0.0, round(float(spec["duration"]) / 2, 2),
             max(0.0, float(spec["duration"]) - 0.5)]
    hashes = {}
    for t in times:
        img = _frame_image(spec, t, 180, 320).convert("L")
        hashes[str(t)] = hashlib.sha256(img.tobytes()) \
            .hexdigest()[:16]
    if write:
        with open(baseline_path, "w", encoding="utf-8") as f:
            json.dump({"spec_sha256": _spec_digest(spec)[:16],
                       "frames": hashes}, f, ensure_ascii=False, allow_nan=False)
        return {"baseline": baseline_path, "frames": hashes,
                "written": True}
    if not os.path.exists(baseline_path):
        raise ValueError("لا خط أساس: %s (اكتبه بـ--write)"
                         % baseline_path)
    old = _load(baseline_path).get("frames", {})
    diff = [t for t in hashes if old.get(t) != hashes[t]]
    return {"ok": not diff, "changed_times": diff,
            "frames": hashes}


def registry_add(spec, name, text="", start=0.0, version="1"):
    """إضافة مكوّن كتالوج بإصدار مثبّت وبصمة قفل في المواصفة."""
    out = add_component(spec, name, text, start)
    lock = out.setdefault("registry_lock", {})
    entry = {"version": str(version),
             "checksum": hashlib.sha256(json.dumps(
                 COMPONENTS[name], sort_keys=True,
                 ensure_ascii=False, allow_nan=False).encode()).hexdigest()[:16]}
    if name in lock and lock[name] != entry:
        raise ValueError("تعارض قفل سجل: %s" % name)
    lock[name] = entry
    return {"spec": out, "locked": {name: entry}}



def _load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def register(subparsers):
    p = subparsers.add_parser(
        "html-frame",
        help="تكوين فيديو تصريحي seekable (أنماط HyperFrames من "
             "الصفر): card/components/init/validate/preview/"
             "render-plan/add/fidelity/catalog/frame-tokens/"
            "style-sample/kinetic/timeline-edit/audio-mix/"
            "media-plan/lint/inspect/slideshow/port/reverse/share/"
            "doctor/scaffold/render/batch/jobs/incremental/probe/"
            "contact-sheet/variables/compile/bundle/seek/session/"
            "encode/config/job/distributed/render-chunk/assemble/"
            "calibrate/audio-measure/normalize-audio/diagnostic/"
            "lint-findings/compositions/benchmark/info/player/"
            "transition/golden/registry-add — كودهم من الصفر محليًا")
    p.add_argument("action", choices=[
        "card", "components", "init", "validate", "preview",
        "render-plan", "add", "fidelity", "catalog",
        "frame-tokens", "style-sample", "kinetic",
        "timeline-edit", "audio-mix", "media-plan", "lint",
        "inspect", "slideshow", "port", "reverse", "share",
        "doctor", "scaffold", "render", "batch", "jobs",
        "incremental", "probe", "contact-sheet", "variables",
        "compile", "bundle", "seek", "session", "encode",
        "config", "job", "distributed", "render-chunk",
        "assemble", "calibrate", "audio-measure",
        "normalize-audio", "diagnostic", "lint-findings",
        "compositions", "benchmark", "info", "player",
        "transition", "golden", "registry-add"])
    p.add_argument("--out", default="", help="مخرج رندر/ورقة اتصال")
    p.add_argument("--out-dir", default="", help="مجلد مشروع")
    p.add_argument("--preset", default="final",
                   help="draft/final/preview (render/batch)")
    p.add_argument("--audio", default="", help="صوت محلي (render)")
    p.add_argument("--force", action="store_true",
                   help="تجاوز كاش الرندر")
    p.add_argument("--titles", default="",
                   help="عناوين دفعة بفواصل (batch)")
    p.add_argument("--segment", type=float, default=10.0,
                   help="طول مقطع الوظائف/التزايدي")
    p.add_argument("--workers", type=int, default=2)
    p.add_argument("--video", default="",
                   help="فيديو محلي (probe/contact-sheet)")
    p.add_argument("--spec", default="", help="ملف مواصفة JSON")
    p.add_argument("--reference", default="", help="مرجع (fidelity)")
    p.add_argument("--title", default="", help="عنوان (init)")
    p.add_argument("--duration", type=float, default=55.0)
    p.add_argument("--dilemma", default="",
                   help="مهمل — المعضلة محذوفة 2026-12-17 (init)")
    p.add_argument("--component", default="", help="مكوّن (add)")
    p.add_argument("--text", default="", help="نص المكوّن (add)")
    p.add_argument("--start", type=float, default=0.0)
    p.add_argument("--query", default="", help="بحث كتالوج")
    p.add_argument("--style", default="", help="أسلوب عينة")
    p.add_argument("--op", default="", help="عملية خط زمني")
    p.add_argument("--eid", default="", help="معرّف عنصر")
    p.add_argument("--value", type=float, default=0.0)
    p.add_argument("--needs", default="", help="وسائط بفواصل")
    p.add_argument("--slides", default="", help="شرائح بفواصل")
    p.add_argument("--source", default="", help="مصدر نقل")
    p.add_argument("--owned", action="store_true",
                   help="مادة نملكها (reverse)")
    p.add_argument("--times", default="",
                   help="أزمنة معاينة مفصولة بفواصل")
    p.add_argument("--set", default="",
                   help="قيم متغيرات k=v بفواصل (compile)")
    p.add_argument("--format", default="mp4", help="صيغة إخراج (job)")
    p.add_argument("--quality", default="standard")
    p.add_argument("--chunks", default="",
                   help="مقاطع encode بفواصل")
    p.add_argument("--reference-audio", default="")
    p.add_argument("--target-audio", default="")
    p.add_argument("--write", action="store_true",
                   help="كتابة فعلية (normalize/golden)")
    p.add_argument("--verbose", action="store_true")
    p.add_argument("--kind", default="crossfade",
                   help="نوع انتقال (transition)")
    p.add_argument("--second", default="", help="مقطع ثانٍ (transition)")
    p.add_argument("--version", default="1",
                   help="إصدار مكوّن (registry-add)")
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
    if args.action == "catalog":
        return catalog(args.query)
    if args.action == "frame-tokens":
        return frame_tokens(args.title or "قصص وعبر")
    if args.action == "style-sample":
        return style_sample(args.title, args.style)
    if args.action == "media-plan":
        return media_plan([x for x in args.needs.split(",") if x])
    if args.action == "slideshow":
        return slideshow_plan(args.title,
                              [x for x in args.slides.split(",") if x])
    if args.action == "port":
        return port_plan(args.source)
    if args.action == "reverse":
        return reverse_plan(args.owned)
    if args.action == "share":
        return share_plan(args.title, int(args.value or 1))
    if args.action == "doctor":
        return doctor()
    if args.action == "scaffold":
        return scaffold(args.title, args.out_dir, args.duration)
    if args.action == "batch":
        return batch_plan([x for x in args.titles.split(",") if x],
                          args.preset)
    if args.action == "probe":
        return probe(args.video or args.out)
    if args.action == "contact-sheet":
        return contact_sheet(args.video, args.out,
                             int(args.value or 6))
    if args.action == "info":
        return info()
    if args.action == "encode":
        return encode_chunks(
            [x for x in args.chunks.split(",") if x],
            args.out, args.audio)
    if args.action == "audio-measure":
        return audio_measure(args.video or args.audio)
    if args.action == "normalize-audio":
        return normalize_audio(args.reference_audio,
                               args.target_audio, args.out,
                               args.write)
    if args.action == "compositions":
        return list_compositions(args.out_dir or ".")
    if args.action == "transition":
        return transition_render(args.video, args.second,
                                 args.out, args.kind,
                                 args.value or 0.5)
    if args.action == "render-chunk":
        return render_chunk(args.out_dir, int(args.value),
                            args.preset)
    if args.action == "assemble":
        return assemble(args.out_dir, args.out)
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
    if args.action == "kinetic":
        return kinetic_captions(spec.get("phrases", []))
    if args.action == "timeline-edit":
        return timeline_edit(spec, args.op, args.eid, args.value)
    if args.action == "audio-mix":
        return audio_mix_plan(spec)
    if args.action == "lint":
        return lint(spec)
    if args.action == "inspect":
        times = [float(x) for x in args.times.split(",") if x] or None
        return inspect_frames(spec, times)
    if args.action == "add":
        return add_component(spec, args.component, args.text,
                             args.start)
    if args.action == "render":
        return render(spec, args.out, args.preset, args.audio,
                      args.force)
    if args.action == "jobs":
        return jobs_plan(spec, args.segment, args.workers)
    if args.action == "incremental":
        if not args.reference:
            raise ValueError("incremental يحتاج --reference (القديمة)")
        return incremental(_load(args.reference), spec,
                           args.segment)
    if args.action == "variables":
        return variables(spec)
    if args.action == "compile":
        vals = dict(x.split("=", 1)
                    for x in args.set.split(",") if "=" in x)
        return compile_spec(spec, vals)
    if args.action == "bundle":
        return bundle(spec, args.out)
    if args.action == "seek":
        return seek(spec, args.value)
    if args.action == "session":
        return capture_session(spec, args.out_dir, args.preset)
    if args.action == "config":
        return resolve_config(spec, {"preset": args.preset,
                                     "format": args.format})
    if args.action == "job":
        return job_plan(spec, args.format, args.quality)
    if args.action == "distributed":
        return distributed_plan(spec, args.out_dir, args.segment,
                                args.format)
    if args.action == "calibrate":
        return calibrate(spec, int(args.value or 6))
    if args.action == "diagnostic":
        return diagnostic_envelope(render_plan(spec))
    if args.action == "lint-findings":
        return lint_findings(spec, args.verbose)
    if args.action == "benchmark":
        return benchmark(spec, int(args.value or 10))
    if args.action == "player":
        return player_html(spec, args.out)
    if args.action == "golden":
        return golden(spec, args.out, args.write)
    if args.action == "registry-add":
        return registry_add(spec, args.component, args.text,
                            args.start, args.version)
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
    if "out" in result and "cached" in result:
        return "رندر %s%s: %s" % (result["preset"],
                                  " (كاش)" if result["cached"] else "",
                                  result["out"])
    if isinstance(result.get("frames"), list):
        return "\n".join(
            "t=%s: %s" % (f["t"], "، ".join(
                a["id"] for a in f["active"]) or "—")
            for f in result["frames"])
    if "score" in result:
        return "مطابقة %d/100 (%d/%d)" % (
            result["score"], result["matched"], result["reference"])
    return json.dumps(result, ensure_ascii=False, indent=1, allow_nan=False)


def support_scene(kind, payload, seed=0):
    """مشهد داعم HTML حتمي (نمط HyperFrames من الصفر، 23 ديسمبر).

    عدّاد ثمن/مهلة أو خريطة أو مقارنة فقط — مشهد داعم لا خط
    إنتاج ولا تحريك محلي بديل عن الفيلم. بذرة مسجلة وبصمة
    sha256 على JSON مرتب: نفس المدخل = نفس البصمة وإعادة رندر
    مطابقة. نص أسفل/وسط فقط، بلا أصول خارجية ولا شبكة.
    """
    if kind not in ("counter", "map", "compare"):
        raise ValueError("نوع مشهد داعم غير مدعوم: %s" % kind)
    if not isinstance(payload, dict) or not payload:
        raise ValueError("حمولة المشهد الداعم قاموس غير فارغ")
    spec = {"kind": kind, "payload": payload, "seed": int(seed),
            "width": 720, "height": 1280, "text_zone": "bottom",
            "external_assets": False, "network": False,
            "support_only": True}
    canonical = json.dumps(spec, ensure_ascii=False, sort_keys=True,
                           allow_nan=False)
    spec["fingerprint"] = hashlib.sha256(
        canonical.encode("utf-8")).hexdigest()
    spec["rerender_identical"] = True
    return spec
