#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""معاينة فيديو — صفحة HTML صغيرة قبل النشر (`studio.py preview`).

صفحة مستقلة واحدة (الصور base64 داخلها، بلا أي شبكة): إطارات
عند 25/50/75% من المدة + ملخص مستوى الصوت + أرقام فحص الجودة
من check_lib + نص الكابشن + نص أول تعليق. تُحفظ بجانب الفيديو
افتراضيًا (<اسم>-preview.html) أو في out_dir إن أُعطي.
كل النصوص الحرة تُهرَّب (escape) فلا يحقن كابشن وسوم HTML.
"""
import base64
import html as html_lib
import os
import tempfile

from lib import check as check_lib

FRAME_FRACTIONS = (0.25, 0.50, 0.75)


def _frame_data_uri(video, seconds, tmpdir):
    path = os.path.join(tmpdir, "frame-%.1f.png" % seconds)
    check_lib.extract_frame(video, seconds, path)
    with open(path, "rb") as f:
        return ("data:image/png;base64,"
                + base64.b64encode(f.read()).decode("ascii"))


def _esc(text):
    return html_lib.escape(text or "", quote=True)


def render_html(video, result, frames, audio, caption, first_comment,
                title):
    """صفحة HTML كاملة من بيانات المعاينة (نص فقط — بلا ملفات)."""
    verdict = ("سليم — جاهز للنشر" if result["passed"]
               else "فيه ملاحظات — راجع الفحوصات قبل النشر")
    mean, maxv = audio
    audio_line = ("متوسط %.1f ديسيبل — أقصى %.1f ديسيبل"
                  % (mean, maxv)) if mean is not None else "بلا صوت مقروء"
    rows = "\n".join(
        '<tr><td>%s</td><td>%s</td><td>%s</td></tr>'
        % ("PASS" if c["ok"] else "FAIL", _esc(c["name"]),
           _esc(c["detail"]))
        for c in result["checks"])
    imgs = "\n".join(
        '<figure><img src="%s" alt="إطار %d%%">'
        '<figcaption>%d%% — %.1f ثانية</figcaption></figure>'
        % (uri, int(frac * 100), int(frac * 100), seconds)
        for frac, seconds, uri in frames)
    caption_block = (_esc(caption) if caption
                     else "لم يُحدد كابشن بعد")
    comment_block = (_esc(first_comment) if first_comment
                     else "لم يُحدد أول تعليق بعد — يُكتب قبل النشر")
    return """<!DOCTYPE html>
<html lang="ar" dir="rtl"><head><meta charset="utf-8">
<title>معاينة — %s</title>
<style>body{font-family:sans-serif;max-width:720px;margin:24px auto;
padding:0 16px;color:#222}h1{font-size:20px}h2{font-size:16px;
margin-top:28px;border-bottom:2px solid #d4af37;padding-bottom:4px}
table{border-collapse:collapse;width:100%%}
td,th{border:1px solid #ccc;padding:6px 8px;text-align:right}
figure{display:inline-block;width:30%%;margin:0 1%%;vertical-align:top}
img{width:100%%;border:1px solid #ccc}
figcaption{font-size:13px;color:#555;text-align:center}
pre{white-space:pre-wrap;background:#f6f6f6;padding:12px;
border:1px solid #ddd;border-radius:6px}
.verdict{font-weight:bold}</style></head><body>
<h1>معاينة — %s</h1>
<p>الملف: %s</p>
<p>المدة %.1f ثانية — %dx%d</p>
<p>الصوت: %s</p>
<p class="verdict">الخلاصة: %s</p>
<h2>فحص الجودة</h2>
<table><tr><th>النتيجة</th><th>الفحص</th><th>التفاصيل</th></tr>
%s</table>
<h2>إطارات من الفيديو</h2>
%s
<h2>الكابشن</h2>
<pre>%s</pre>
<h2>أول تعليق</h2>
<pre>%s</pre>
</body></html>""" % (_esc(title), _esc(title), _esc(video),
                     result["duration"], result["width"],
                     result["height"], audio_line, verdict, rows, imgs,
                     caption_block, comment_block)


def build_preview(video, caption=None, first_comment=None, out_dir=None,
                  title=None):
    """ابنِ صفحة معاينة HTML لفيديو. يرجع (مسار الصفحة، تقرير الفحص).

    يرفع CheckError إن لم يكن الملف فيديو صالحًا.
    """
    video = os.path.abspath(os.path.expanduser(video))
    result = check_lib.run_checks(video)
    audio = check_lib.audio_levels(video)
    frames = []
    with tempfile.TemporaryDirectory() as tmpdir:
        for frac in FRAME_FRACTIONS:
            seconds = round(result["duration"] * frac, 1)
            try:
                uri = _frame_data_uri(video, seconds, tmpdir)
                frames.append((frac, seconds, uri))
            except check_lib.CheckError:
                continue
    name = title or os.path.splitext(os.path.basename(video))[0]
    html_text = render_html(video, result, frames, audio, caption,
                            first_comment, name)
    out = os.path.join(out_dir or os.path.dirname(video),
                       "%s-preview.html" % name)
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(html_text)
    return out, result


# ─── لقطات مراجعة + ورقة اتصال + دليل منطقة آمنة ───
# (نمط ai-shorts §6.6 — جولة أنماط المشاريع v0.1.68)
#
# لقطة الهوك (إطار 0) وكل تراكب عند لحظة ظهوره والـCTA في
# مجلد واحد مع `index.html` ورقة اتصال؛ ودليل منطقة آمنة
# يرسم مناطق واجهة المنصة في المعاينات فقط — لا يُحرق في
# الفيديو ولا في اللقطات نفسها، بل طبقة CSS فوق الصور في
# صفحة ورقة الاتصال وحدها.

# مناطق واجهة المنصة ككسور من أبعاد الإطار (فيديو عمودي
# 720×1280): شريط علوي، أزرار جانبية يمين، شريط سفلي
# (كابشن المنصة وأزرارها). كسور لا بكسلات، فتعمل على أي
# أبعاد عمودية.
SAFE_ZONE_GUIDE = (
    {"name": "top_bar",
     "label": "شريط المنصة العلوي",
     "x": 0.0, "y": 0.0, "w": 1.0, "h": 0.07},
    {"name": "right_rail",
     "label": "أزرار المنصة الجانبية (إعجاب/تعليق/مشاركة)",
     "x": 0.84, "y": 0.45, "w": 0.16, "h": 0.40},
    {"name": "bottom_bar",
     "label": "الكابشن وأزرار المنصة السفلية",
     "x": 0.0, "y": 0.88, "w": 1.0, "h": 0.12},
)


def safe_zone_guide(width, height):
    """دليل المنطقة الآمنة بالبكسلات لأبعاد معطاة.

    يرجع قائمة {name, label, x, y, w, h} بالبكسلات + الكسور
    {fx, fy, fw, fh}. كل منطقة داخل الإطار حتمًا.
    """
    width = int(width)
    height = int(height)
    if width <= 0 or height <= 0:
        raise ValueError("أبعاد غير صالحة لدليل المنطقة الآمنة: "
                         "%s×%s" % (width, height))
    zones = []
    for zone in SAFE_ZONE_GUIDE:
        zones.append({
            "name": zone["name"], "label": zone["label"],
            "fx": zone["x"], "fy": zone["y"],
            "fw": zone["w"], "fh": zone["h"],
            "x": round(zone["x"] * width),
            "y": round(zone["y"] * height),
            "w": round(zone["w"] * width),
            "h": round(zone["h"] * height),
        })
    return zones


def _safe_zone_overlay_html(width, height):
    """طبقة CSS لمناطق المنصة فوق صورة معاينة (للعرض فقط)."""
    parts = []
    for zone in safe_zone_guide(width, height):
        parts.append(
            '<div class="safe-zone" title="%s" style="left:%.1f%%;'
            'top:%.1f%%;width:%.1f%%;height:%.1f%%">%s</div>'
            % (_esc(zone["label"]), zone["fx"] * 100,
               zone["fy"] * 100, zone["fw"] * 100,
               zone["fh"] * 100, _esc(zone["label"])))
    return "\n".join(parts)


def _normalize_review_overlays(overlays, cta_time, duration):
    """وحّد التراكبات إلى لقطات {kind, name, label, time}.

    الهوك دائمًا إطار 0 أولًا؛ ثم كل تراكب عند لحظة ظهوره؛
    ثم الـCTA (تراكب kind=cta أو cta_time صريح). أوقات
    خارج المدة تُقصّ إلى آخر إطار صالح.
    """
    shots = [{"kind": "hook", "name": "hook", "label": "الهوك — إطار 0",
              "time": 0.0}]
    seen = {("hook", 0.0)}
    for item in (overlays or []):
        if isinstance(item, dict):
            name = str(item.get("name") or item.get("label")
                       or "overlay").strip() or "overlay"
            label = str(item.get("label") or name).strip()
            kind = str(item.get("kind") or "overlay").strip().lower()
            try:
                when = float(item.get("time", item.get("at", 0)))
            except (TypeError, ValueError):
                continue
        elif isinstance(item, (list, tuple)) and len(item) >= 2:
            name = str(item[0]).strip() or "overlay"
            label, kind = name, "overlay"
            try:
                when = float(item[1])
            except (TypeError, ValueError):
                continue
        else:
            continue
        if kind not in ("hook", "overlay", "cta"):
            kind = "overlay"
        when = max(0.0, min(when, max(0.0, duration - 0.1)))
        key = (kind, round(when, 2), name)
        if key in seen:
            continue
        seen.add(key)
        shots.append({"kind": kind, "name": name, "label": label,
                      "time": round(when, 2)})
    if cta_time is not None:
        try:
            when = float(cta_time)
        except (TypeError, ValueError):
            when = None
        if when is not None:
            when = max(0.0, min(when, max(0.0, duration - 0.1)))
            if not any(s["kind"] == "cta"
                       and round(s["time"], 2) == round(when, 2)
                       for s in shots):
                shots.append({"kind": "cta", "name": "cta",
                              "label": "الدعوة (CTA)",
                              "time": round(when, 2)})
    elif not any(s["kind"] == "cta" for s in shots):
        pass
    shots.sort(key=lambda s: (s["time"], 0 if s["kind"] == "hook"
                             else 1 if s["kind"] == "overlay" else 2))
    return shots


def render_review_contact_sheet(stills, width, height, title):
    """صفحة ورقة اتصال للقطات مع دليل منطقة آمنة (معاينة فقط)."""
    figures = []
    for shot in stills:
        figures.append(
            '<figure><div class="frame-wrap"><img src="%s" '
            'alt="%s">%s</div><figcaption>%s — %.1f ثانية</figcaption>'
            '</figure>'
            % (_esc(shot["file"]), _esc(shot["label"]),
               _safe_zone_overlay_html(width, height),
               _esc(shot["label"]), shot["time"]))
    return """<!DOCTYPE html>
<html lang="ar" dir="rtl"><head><meta charset="utf-8">
<title>ورقة اتصال — %s</title>
<style>body{font-family:sans-serif;max-width:760px;margin:24px auto;
padding:0 16px;color:#222}h1{font-size:20px}
.note{background:#fff8e1;border:1px solid #e6c200;padding:10px 12px;
border-radius:6px;font-size:14px}
figure{display:inline-block;width:30%%;margin:0 1%% 16px;
vertical-align:top}
.frame-wrap{position:relative;border:1px solid #ccc}
.frame-wrap img{width:100%%;display:block}
.safe-zone{position:absolute;border:2px dashed #e53935;
background:rgba(229,57,53,.12);color:#b71c1c;font-size:10px;
line-height:1.2;padding:2px;box-sizing:border-box;overflow:hidden}
figcaption{font-size:13px;color:#555;text-align:center;margin-top:4px}
</style></head><body>
<h1>ورقة اتصال — %s</h1>
<p class="note">دليل المنطقة الآمنة (المستطيلات الحمراء المتقطعة)
يرسم مناطق واجهة المنصة — للمعاينة فقط، ولا يُحرق في الفيديو
ولا في اللقطات. أي نص أو عنصر مهم داخل مستطيل أحمر قد
تحجبه أزرار المنصة أو كابشنها عند النشر.</p>
%s
</body></html>""" % (_esc(title), _esc(title), "\n".join(figures))


def build_review_stills(video, overlays=None, out_dir=None,
                        cta_time=None, title=None):
    """ريندر لقطات مراجعة + ورقة اتصال في مجلد واحد.

    video: مسار الفيديو؛ overlays: قائمة {name, time, label?,
    kind?} (kind: overlay/cta — الهوك إطار 0 دائمًا)؛
    cta_time: ثانية الـCTA إن لم تكن في التراكبات؛ out_dir:
    مجلد اللقطات (افتراضيًا <اسم الفيديو>-stills بجانبه).

    يرجع {"out_dir", "index", "stills": [{kind, name, label,
    time, path, file}], "duration", "width", "height",
    "safe_zones": [...]}. يرفع CheckError إن لم يكن الملف
    فيديو صالحًا.
    """
    video = os.path.abspath(os.path.expanduser(video))
    info = check_lib.probe(video)
    duration = info["duration"]
    width, height = info["width"], info["height"]
    base = title or os.path.splitext(os.path.basename(video))[0]
    out = os.path.abspath(os.path.expanduser(
        out_dir or os.path.join(os.path.dirname(video),
                                "%s-stills" % base)))
    os.makedirs(out, exist_ok=True)
    shots = _normalize_review_overlays(overlays, cta_time, duration)
    stills = []
    for shot in shots:
        fname = "still-%s-%.1fs.png" % (shot["name"], shot["time"])
        path = os.path.join(out, fname)
        check_lib.extract_frame(video, shot["time"], path)
        stills.append({"kind": shot["kind"], "name": shot["name"],
                       "label": shot["label"], "time": shot["time"],
                       "path": path, "file": fname})
    html_text = render_review_contact_sheet(stills, width, height, base)
    index = os.path.join(out, "index.html")
    with open(index, "w", encoding="utf-8") as fh:
        fh.write(html_text)
    return {"out_dir": out, "index": index, "stills": stills,
            "duration": round(duration, 2), "width": width,
            "height": height,
            "safe_zones": safe_zone_guide(width, height)}
