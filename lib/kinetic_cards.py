#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""بطاقات حركية (kinetic cards) للعبرة والحكمة والموعظة.

بطاقة واحدة مكتفية بذاتها تعرض العبرة كلمةً كلمةً، 720×1280،
ذهبي على داكن، بتوقيتات مقاسة من ملف توقيتات موجود (لا إعادة
بناء للتوقيت). الأنماط من مسحي «video as code» (جولة 5 ديسمبر
2026: بطاقات ختام حركية + وحدة HTML متحركة واحدة مكتفية +
بطاقات اقتباس متحركة) — منفذة هنا من الصفر داخل خط الاستوديو
الحالي، بلا كود منقول وبلا CDN وبلا اعتماد جديد وبلا خطوة مدفوعة.

خلفيتان للريندر:

- HTML (المفضلة عند توفر Chromium): ملف HTML واحد مكتفٍ
  (بلا أي رابط خارجي) يقرأ زمن الإطار من ``?t=`` ويضبط شفافية
  كل كلمة دالةً حتمية في ``t`` بلا مؤقتات وبلا ساعة حائط؛
  والريندر لقطة Chromium واحدة لكل إطار بخطوات 30fps ثابتة.
  مسار Chromium يُتحقق منه حيًا قبل الاستخدام (لقطة اختبار
  فعلية) — فشل التحقق يعني الرجوع لـMLT تلقائيًا.
- MLT (تعمل دائمًا): صور تراكمية PIL (صورة لكل عدد كلمات
  ظاهر — التشكيل العربي سليم لأن السطر الظاهر يُرسم نصًا
  واحدًا باتجاه RTL) تُركَّب في مشروع ``.mlt`` بمقاطع
  qimage متتابعة وتُريندر عبر ``melt`` تحت ``xvfb-run``.

قواعد دائمة مطبقة: لا نص أعلى الشاشة أبدًا (كل النصوص من
y=520 فأدنى)، الراوي Piper افتراضيًا (هذه البطاقة بلا صوت
أصلًا)، بلا موسيقى، بلا نسخ كود.

تعمل بـ ``python3 -m unittest tests.test_kinetic_cards -v``
من ``~/workspace/studio/``.
"""
import html as _html
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from math import gcd

from lib import home_vulkan


class KineticCardError(Exception):
    """خطأ في مواصفة البطاقة أو توقيتها أو ريندرها (رسالته عربية)."""


WIDTH = 720
HEIGHT = 1280
FPS = 30
MAX_CARD_SECONDS = 60.0
LEAD_SECONDS = 0.4
HOLD_SECONDS = 0.7
FADE_SECONDS = 0.15

MORAL_TEXT = "من لم يتثبّت في أمره لم يزل نادمًا."
MORAL_TITLE = "عبرة"
MORAL_FOOTER = "قصص وعبر"
# تقسيم السطرين نفسه في بطاقة ibra.png الثابتة.
MORAL_LINES = [["من", "لم", "يتثبّت", "في", "أمره"],
               ["لم", "يزل", "نادمًا."]]

FONT_BOLD = "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Bold.ttf"
FONT_REGULAR = "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Regular.ttf"

# ذهبي على داكن.
BG_TOP = (36, 26, 8)
BG_MID = (74, 56, 18)
BG_BOTTOM = (18, 13, 4)
GOLD = (232, 201, 106)
CREAM = (246, 236, 200)
GOLD_HEX = "#E8C96A"
CREAM_HEX = "#F6ECC8"

# هندسة النص — لا نص فوق y=400 أبدًا.
TITLE_Y = 520
DIVIDER_Y = 625
WORDS_TOP_Y = 700
WORDS_LINE_HEIGHT = 96
FOOTER_Y = 1140
TITLE_SIZE = 72
BODY_SIZE = 56
FOOTER_SIZE = 46

CHROMIUM_CANDIDATES = [
    os.path.expanduser(
        "~/.cache/ms-playwright/chromium_headless_shell-1255/"
        "chrome-headless-shell-linux64/chrome-headless-shell"),
    os.path.expanduser(
        "~/.cache/ms-playwright/chromium-1255/chrome-linux64/chrome"),
    "/opt/meta-chromium/chrome",
]

_PROBE_HTML = ("<!DOCTYPE html><html><head><meta charset=\"utf-8\">"
               "</head><body style=\"background:#171006\"></body></html>\n")


def split_words(text):
    """قسّم نصًا عربيًا إلى كلمات (فصل ببياض) مع التحقق.

    يرفض غير النص، والنص الفارغ أو المكوّن من بياض فقط.
    """
    if not isinstance(text, str):
        raise KineticCardError(
            "نص البطاقة يجب أن يكون نصًا (وصل: %s)"
            % type(text).__name__)
    words = text.split()
    if not words:
        raise KineticCardError("نص البطاقة فارغ — لا كلمات للعرض")
    return words


def load_moral_segment(timing_path, key="s11"):
    """اقرأ مقطع العبرة من ملف توقيتات مقاسة (JSON قائمة).

    يرجع ``{"key", "text", "start", "end", "duration"}``.
    يرفض الملف الغائب، وJSON الفاسد، والمفتاح الغائب، وأي
    زمن غير رقمي أو start>=end أو start<0.
    """
    if not timing_path or not isinstance(timing_path, str):
        raise KineticCardError(
            "مسار ملف التوقيتات غير صالح: %r" % (timing_path,))
    if not os.path.isfile(timing_path):
        raise KineticCardError(
            "ملف التوقيتات غير موجود: %s" % timing_path)
    try:
        with open(timing_path, encoding="utf-8") as f:
            data = json.load(f)
    except (ValueError, OSError) as e:
        raise KineticCardError(
            "ملف التوقيتات غير صالح (%s): %s" % (timing_path, e))
    if not isinstance(data, list):
        raise KineticCardError(
            "ملف التوقيتات يجب أن يكون قائمة مقاطع: %s" % timing_path)
    seg = None
    for entry in data:
        if isinstance(entry, dict) and entry.get("key") == key:
            seg = entry
            break
    if seg is None:
        raise KineticCardError(
            "المقطع %r غير موجود في ملف التوقيتات" % key)
    text = seg.get("text")
    if not isinstance(text, str) or not text.split():
        raise KineticCardError(
            "نص المقطع %r فارغ أو غير نصي" % key)
    try:
        start = float(seg.get("start"))
        end = float(seg.get("end"))
    except (TypeError, ValueError):
        raise KineticCardError(
            "زمنا المقطع %r غير رقميين: %r / %r"
            % (key, seg.get("start"), seg.get("end")))
    if not (math.isfinite(start) and math.isfinite(end)):
        raise KineticCardError(
            "زمنا المقطع %r غير منتهيين: %s / %s" % (key, start, end))
    if start < 0:
        raise KineticCardError(
            "بداية المقطع %r سالبة: %s" % (key, start))
    if end <= start:
        raise KineticCardError(
            "نهاية المقطع %r (%s) لا تتجاوز بدايته (%s)"
            % (key, end, start))
    duration = end - start
    if duration > MAX_CARD_SECONDS:
        raise KineticCardError(
            "مدة المقطع %r (%.1f ث) فوق الحد الأقصى %.0f ث"
            % (key, duration, MAX_CARD_SECONDS))
    return {"key": key, "text": text, "start": start,
            "end": end, "duration": duration}


def map_word_timings(segment, moral_text=MORAL_TEXT, fps=FPS,
                     lead_seconds=LEAD_SECONDS,
                     hold_seconds=HOLD_SECONDS):
    """وزّع مدة المقطع على كلمات العبرة تناسبيًا مع طول الكلمة.

    طول الكلمة بعدد نقاط الشفرة (يشمل التشكيل) — نفس تقدير
    الاستوديو التناسبي بطول الحروف. يرجع قاموسًا فيه
    ``words`` (قائمة ``{"word", "start", "end", "frame"}``
    بأزمنة نسبية من بداية المقطع بعد المقدمة)، و``duration``
    (مدة المقطع)، و``total_seconds`` (مقدمة + مدة + تثبيت)،
    و``total_frames``. إطار بداية كل كلمة يزداد بدقة إطار
    واحد على الأقل عن سابقتها — وإلا رُفض fps لضيقه.
    """
    if not isinstance(segment, dict):
        raise KineticCardError("المقطع يجب أن يكون قاموسًا")
    duration = segment.get("duration")
    if (isinstance(duration, bool) or type(duration) not in (int, float)
            or not math.isfinite(float(duration)) or float(duration) <= 0):
        raise KineticCardError("مدة المقطع غير صالحة: %r" % (duration,))
    duration = float(duration)
    if not isinstance(fps, int) or isinstance(fps, bool):
        raise KineticCardError("fps يجب أن يكون عددًا صحيحًا: %r" % (fps,))
    if fps < 1 or fps > 120:
        raise KineticCardError("fps خارج النطاق 1..120: %s" % fps)
    for name, value in (("lead_seconds", lead_seconds),
                        ("hold_seconds", hold_seconds)):
        if (isinstance(value, bool) or type(value) not in (int, float)
                or not math.isfinite(float(value)) or float(value) < 0):
            raise KineticCardError("%s غير صالح: %r" % (name, value))
    lead_seconds = float(lead_seconds)
    hold_seconds = float(hold_seconds)
    words = split_words(moral_text)
    lengths = [len(w) for w in words]
    total_len = sum(lengths)
    if total_len <= 0:
        raise KineticCardError("كلمات العبرة بلا حروف")
    unit = duration / total_len
    timed = []
    cursor = 0.0
    for word, length in zip(words, lengths):
        word_dur = length * unit
        timed.append({"word": word, "start": round(cursor, 6),
                      "end": round(cursor + word_dur, 6)})
        cursor += word_dur
    # أغلق آخر كلمة على نهاية المقطع تمامًا (بلا فاقد تقريب).
    timed[-1]["end"] = round(duration, 6)
    total_seconds = lead_seconds + duration + hold_seconds
    total_frames = int(round(total_seconds * fps))
    if total_frames < len(words) + 1:
        raise KineticCardError(
            "fps=%d ضيق: %d إطارًا لا تكفي %d كلمة"
            % (fps, total_frames, len(words)))
    frame_starts = []
    prev = -1
    for entry in timed:
        frame = int(round((lead_seconds + entry["start"]) * fps))
        if frame <= prev:
            frame = prev + 1
        if frame >= total_frames:
            raise KineticCardError(
                "fps=%d ضيق: كلمة «%s» تقع خارج الإطارات"
                % (fps, entry["word"]))
        frame_starts.append(frame)
        prev = frame
    for entry, frame in zip(timed, frame_starts):
        entry["frame"] = frame
    return {"words": timed, "duration": round(duration, 6),
            "lead_seconds": lead_seconds, "hold_seconds": hold_seconds,
            "total_seconds": round(total_seconds, 6),
            "total_frames": total_frames,
            "frame_starts": frame_starts}


def state_frame_counts(timing):
    """عدد إطارات كل حالة ظهور (0..N كلمة ظاهرة).

    الحالة k تظهر من إطار بداية الكلمة k حتى إطار بداية
    الكلمة التالية؛ الحالة الأخيرة حتى نهاية المقطع. المجموع
    = total_frames، وكل حالة ≥ إطار واحد.
    """
    frames = timing["total_frames"]
    starts = timing["frame_starts"]
    counts = []
    for k in range(len(starts)):
        nxt = starts[k + 1] if k + 1 < len(starts) else frames
        counts.append(nxt - starts[k])
    counts.insert(0, starts[0])
    if sum(counts) != frames or any(c < 1 for c in counts):
        raise KineticCardError(
            "عدد إطارات الحالات غير متسق: %r (المجموع %d)"
            % (counts, frames))
    return counts


def build_card_spec(title=MORAL_TITLE, lines=None, footer=MORAL_FOOTER,
                    moral_text=MORAL_TEXT):
    """ابنِ مواصفة بطاقة وتحقّق منها.

    الأسطر يجب أن تغطي كلمات العبرة بالضبط وبنفس الترتيب —
    بلا كلمة ساقطة أو مكررة. العنوان والتذييل غير فارغين.
    """
    if not isinstance(title, str) or not title.strip():
        raise KineticCardError("عنوان البطاقة فارغ أو غير نصي")
    if not isinstance(footer, str) or not footer.strip():
        raise KineticCardError("تذييل البطاقة فارغ أو غير نصي")
    words = split_words(moral_text)
    if lines is None:
        lines = MORAL_LINES
    if (not isinstance(lines, (list, tuple)) or not lines
            or any(not isinstance(line, (list, tuple)) or not line
                   for line in lines)):
        raise KineticCardError("أسطر البطاقة يجب أن تكون قائمة أسطر غير فارغة")
    flat = [w for line in lines for w in line]
    if flat != words:
        raise KineticCardError(
            "أسطر البطاقة لا تطابق كلمات العبرة بالترتيب "
            "(الأسطر: %r، الكلمات: %r)" % (flat, words))
    for y in (TITLE_Y, DIVIDER_Y, WORDS_TOP_Y, FOOTER_Y):
        if y < 400:
            raise KineticCardError(
                "موضع نص y=%d فوق الحد المسموح (400) — ممنوع نص أعلى الشاشة"
                % y)
    return {"title": title, "lines": [list(line) for line in lines],
            "footer": footer, "moral_text": moral_text,
            "width": WIDTH, "height": HEIGHT,
            "title_y": TITLE_Y, "divider_y": DIVIDER_Y,
            "words_top_y": WORDS_TOP_Y,
            "words_line_height": WORDS_LINE_HEIGHT,
            "footer_y": FOOTER_Y, "title_size": TITLE_SIZE,
            "body_size": BODY_SIZE, "footer_size": FOOTER_SIZE}


def _word_span(word, start):
    return ("<span class=\"w\" data-start=\"%.3f\">%s</span>"
            % (start, _html.escape(word)))


def build_html_card(spec, timing):
    """ابنِ ملف HTML واحدًا مكتفيًا بذاته للبطاقة الحركية.

    بلا أي رابط خارجي (بلا http/https، بلا link، بلا script
    خارجي، بلا صور) — الخط من خطوط النظام المثبتة. كل كلمة
    ``span`` بزمن ظهور؛ سكربت صغير يقرأ ``?t=`` ويضبط الشفافية
    والارتفاع دالةً حتمية في ``t`` بلا مؤقتات — فكل إطار لقطة
    مستقلة لنفس الملف بزمن مختلف.
    """
    if not isinstance(spec, dict) or not isinstance(timing, dict):
        raise KineticCardError("مواصفة البطاقة أو التوقيت ليست قاموسًا")
    # اربط كل كلمة بزمنها بترتيب الظهور (الكلمات المكررة مثل
    # «لم» تظهر مرتين بزمنين مختلفين — المطابقة بالموضع لا بالنص).
    flat_words = [w for line in spec["lines"] for w in line]
    timed_words = timing["words"]
    if len(flat_words) != len(timed_words):
        raise KineticCardError(
            "عدد كلمات المواصفة (%d) لا يساوي عدد كلمات التوقيت (%d)"
            % (len(flat_words), len(timed_words)))
    for a, b in zip(flat_words, timed_words):
        if a != b["word"]:
            raise KineticCardError(
                "كلمة المواصفة «%s» لا تطابق كلمة التوقيت «%s»"
                % (a, b["word"]))
    lines_html = []
    idx = 0
    for line in spec["lines"]:
        spans = []
        for word in line:
            abs_start = timing["lead_seconds"] + timed_words[idx]["start"]
            spans.append(_word_span(word, abs_start))
            idx += 1
        lines_html.append("<div class=\"line\">" + " ".join(spans) + "</div>")
    html_doc = """<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<title>%(title)s</title>
<style>
* { margin: 0; padding: 0; box-sizing: border-box; }
html, body { width: 720px; height: 1280px; overflow: hidden; }
body {
  background: #171006;
  font-family: "Noto Naskh Arabic", "Noto Sans Arabic", serif;
  color: %(gold)s;
}
.card {
  position: relative; width: 720px; height: 1280px;
  background:
    radial-gradient(ellipse 460px 340px at 360px 640px,
      rgba(246, 236, 200, 0.14), rgba(246, 236, 200, 0) 70%%),
    linear-gradient(180deg, #241A08 0%%, #4A3812 50%%, #120D04 100%%);
}
.frame-outer {
  position: absolute; left: 28px; top: 28px; width: 664px; height: 1224px;
  border: 3px solid #78601A;
}
.frame-inner {
  position: absolute; left: 40px; top: 40px; width: 640px; height: 1200px;
  border: 1px solid #78601A;
}
.title {
  position: absolute; left: 0; top: %(title_y)dpx; width: 720px;
  text-align: center; font-size: %(title_size)dpx; font-weight: bold;
  color: %(cream)s; line-height: 1.2;
}
.divider {
  position: absolute; left: 270px; top: %(divider_y)dpx; width: 180px;
  height: 3px; background: %(gold)s;
}
.divider::after {
  content: ""; position: absolute; left: 83px; top: -6px;
  width: 14px; height: 14px; border-radius: 50%%; background: %(gold)s;
}
.words { position: absolute; left: 0; top: %(words_y)dpx; width: 720px; }
.line {
  text-align: center; font-size: %(body_size)dpx; font-weight: bold;
  line-height: 1.7; color: %(gold)s; min-height: %(line_h)dpx;
}
.w { display: inline-block; opacity: 0; }
.footer {
  position: absolute; left: 0; top: %(footer_y)dpx; width: 720px;
  text-align: center; font-size: %(footer_size)dpx; font-weight: bold;
  color: %(cream)s;
}
</style>
</head>
<body>
<div class="card">
  <div class="frame-outer"></div>
  <div class="frame-inner"></div>
  <div class="title">%(title_esc)s</div>
  <div class="divider"></div>
  <div class="words">
%(lines)s
  </div>
  <div class="footer">%(footer_esc)s</div>
</div>
<script>
(function () {
  var params = new URLSearchParams(window.location.search);
  var t = parseFloat(params.get("t"));
  if (!isFinite(t)) { t = 9999; }
  var fade = %(fade)s;
  var words = document.querySelectorAll(".w");
  for (var i = 0; i < words.length; i++) {
    var start = parseFloat(words[i].getAttribute("data-start"));
    var p = (t - start) / fade;
    if (p < 0) { p = 0; }
    if (p > 1) { p = 1; }
    words[i].style.opacity = String(p);
    words[i].style.transform = "translateY(" + ((1 - p) * 10).toFixed(1) + "px)";
  }
})();
</script>
</body>
</html>
""" % {
        "title": _html.escape(spec["title"]),
        "title_esc": _html.escape(spec["title"]),
        "footer_esc": _html.escape(spec["footer"]),
        "gold": GOLD_HEX, "cream": CREAM_HEX,
        "title_y": spec["title_y"], "title_size": spec["title_size"],
        "divider_y": spec["divider_y"],
        "words_y": spec["words_top_y"], "body_size": spec["body_size"],
        "line_h": spec["words_line_height"],
        "footer_y": spec["footer_y"], "footer_size": spec["footer_size"],
        "lines": "\n".join(lines_html),
        "fade": FADE_SECONDS,
    }
    if "http://" in html_doc or "https://" in html_doc:
        raise KineticCardError("ملف HTML يحتوي رابطًا خارجيًا — مرفوض")
    return html_doc


def probe_chromium(chromium_bin, timeout=60):
    """تحقق حيًا أن ثنائي Chromium يريندر صفحة إلى PNG.

    لقطة ``--screenshot`` لصفحة اختبار صغيرة 720×1280؛
    النجاح = خروج 0 + ملف PNG موجود بأبعاد 720×1280.
    أخطاء dbus على stderr ضجيج معروف ولا تعني الفشل.
    """
    if not chromium_bin or not os.path.isfile(chromium_bin):
        return False
    if not os.access(chromium_bin, os.X_OK):
        return False
    tmpdir = tempfile.mkdtemp(prefix="kinetic-probe-")
    try:
        probe_html = os.path.join(tmpdir, "probe.html")
        probe_png = os.path.join(tmpdir, "probe.png")
        with open(probe_html, "w", encoding="utf-8") as f:
            f.write(_PROBE_HTML)
        cmd = [chromium_bin, "--headless", "--no-sandbox",
               "--disable-gpu", "--disable-dev-shm-usage",
               "--hide-scrollbars", "--force-device-scale-factor=1",
               "--window-size=720,1280",
               "--screenshot=" + probe_png,
               "--virtual-time-budget=2000",
               "file://" + probe_html]
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, errors="replace",
                               timeout=timeout)
        except (subprocess.TimeoutExpired, OSError):
            return False
        if r.returncode != 0 or not os.path.isfile(probe_png):
            return False
        try:
            with open(probe_png, "rb") as f:
                header = f.read(33)
            if header[:8] != b"\x89PNG\r\n\x1a\n":
                return False
            width = int.from_bytes(header[16:20], "big")
            height = int.from_bytes(header[20:24], "big")
        except (OSError, ValueError):
            return False
        return width == WIDTH and height == HEIGHT
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)


def detect_chromium():
    """ابحث عن أول Chromium يعمل فعلًا (لقطة اختبار حية).

    يرجع مسار الثنائي، أو None إن لم يعمل أي مرشح.
    الترتيب: headless-shell أولًا (الأسرع)، ثم chromium
    الكامل، ثم /opt/meta-chromium (معروف الفشل بسياسة المجال).
    """
    for candidate in CHROMIUM_CANDIDATES:
        if probe_chromium(candidate):
            return candidate
    return None


def render_html_frames(html_path, timing, frames_dir, fps=FPS,
                       chromium=None, timeout=90):
    """ريندر إطار PNG واحد لكل زمن 30fps من ملف HTML.

    حتمي: الإطار i لقطة ``?t=i/fps`` — بلا ساعة حائط.
    يرجع قائمة مسارات الإطارات بالترتيب.
    """
    if chromium is None:
        chromium = detect_chromium()
    if not chromium:
        raise KineticCardError(
            "لا Chromium يعمل — فشل تحقق كل المرشحين؛ استخدم خلفية MLT")
    if not os.path.isfile(html_path):
        raise KineticCardError("ملف HTML غير موجود: %s" % html_path)
    if not isinstance(timing, dict) or "total_frames" not in timing:
        raise KineticCardError("توقيت غير صالح لريندر الإطارات")
    if fps != FPS:
        raise KineticCardError(
            "ريندر HTML ثابت على %d fps (وصل %r)" % (FPS, fps))
    total_frames = timing["total_frames"]
    os.makedirs(frames_dir, exist_ok=True)
    frames = []
    for i in range(total_frames):
        t = i / float(fps)
        out_png = os.path.join(frames_dir, "frame_%04d.png" % i)
        if os.path.isfile(out_png):
            frames.append(out_png)
            continue
        url = "file://%s?t=%.3f" % (os.path.abspath(html_path), t)
        cmd = [chromium, "--headless", "--no-sandbox",
               "--disable-gpu", "--disable-dev-shm-usage",
               "--hide-scrollbars", "--force-device-scale-factor=1",
               "--window-size=720,1280",
               "--screenshot=" + out_png,
               "--virtual-time-budget=2000", url]
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, errors="replace",
                               timeout=timeout)
        except subprocess.TimeoutExpired:
            raise KineticCardError(
                "انتهت مهلة لقطة الإطار %d (t=%.2f)" % (i, t))
        except OSError as e:
            raise KineticCardError("تعذر تشغيل Chromium: %s" % e)
        if r.returncode != 0 or not os.path.isfile(out_png):
            raise KineticCardError(
                "فشلت لقطة الإطار %d (t=%.2f، خروج %d)"
                % (i, t, r.returncode))
        frames.append(out_png)
    return frames


def assemble_frames(frames_dir, out_mp4, fps=FPS):
    """اجمع إطارات PNG المتتابعة إلى mp4 عبر ffmpeg (بلا صوت)."""
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise KineticCardError("ثنائي ffmpeg غير موجود على PATH")
    pattern = os.path.join(frames_dir, "frame_%04d.png")
    first = os.path.join(frames_dir, "frame_0000.png")
    if not os.path.isfile(first):
        raise KineticCardError("لا إطارات في %s" % frames_dir)
    out_dir = os.path.dirname(os.path.abspath(out_mp4))
    os.makedirs(out_dir, exist_ok=True)
    cmd = [ffmpeg, "-y", "-v", "error",
           "-framerate", str(fps), "-i", pattern,
           "-c:v", "libx264", "-pix_fmt", "yuv420p",
           "-r", str(fps), "-an", out_mp4]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, errors="replace", timeout=600)
    except subprocess.TimeoutExpired:
        raise KineticCardError("انتهت مهلة تجميع الإطارات عبر ffmpeg")
    if r.returncode != 0 or not os.path.isfile(out_mp4):
        raise KineticCardError(
            "فشل تجميع الإطارات: %s" % (r.stderr or "").strip()[:400])
    return out_mp4


def _pil_gradient_background():
    """خلفية ذهبية داكنة متدرجة 720×1280 (PIL)."""
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (WIDTH, HEIGHT), BG_TOP)
    d = ImageDraw.Draw(img, "RGBA")
    for y in range(HEIGHT):
        if y < HEIGHT // 2:
            t = y / (HEIGHT // 2)
            c = tuple(int(BG_TOP[i] + (BG_MID[i] - BG_TOP[i]) * t)
                      for i in range(3))
        else:
            t = (y - HEIGHT // 2) / (HEIGHT // 2)
            c = tuple(int(BG_MID[i] + (BG_BOTTOM[i] - BG_MID[i]) * t)
                      for i in range(3))
        d.line([(0, y), (WIDTH, y)], fill=c + (255,))
    ov = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    od.ellipse([-140, 330, WIDTH + 140, 1010], fill=(246, 236, 200, 28))
    img = Image.alpha_composite(img.convert("RGBA"), ov)
    d = ImageDraw.Draw(img)
    d.rectangle([28, 28, WIDTH - 28, HEIGHT - 28],
                outline=(120, 96, 26, 255), width=3)
    d.rectangle([40, 40, WIDTH - 40, HEIGHT - 40],
                outline=(120, 96, 26, 255), width=1)
    return img.convert("RGB")


def render_cumulative_images(spec, timing, out_dir):
    """صوّر حالة لكل عدد كلمات ظاهر (PIL + Noto Naskh + raqm).

    الصورة k تعرض أول k كلمة؛ كل سطر يُرسم نصًا واحدًا
    باتجاه RTL فيبقى التشكيل العربي سليمًا. يرجع قائمة
    مسارات الصور (k=0..N).
    """
    from PIL import ImageDraw, ImageFont
    words = [entry["word"] for entry in timing["words"]]
    total = len(words)
    os.makedirs(out_dir, exist_ok=True)
    title_font = ImageFont.truetype(FONT_BOLD, TITLE_SIZE)
    body_font = ImageFont.truetype(FONT_BOLD, BODY_SIZE)
    footer_font = ImageFont.truetype(FONT_BOLD, FOOTER_SIZE)
    paths = []
    for shown in range(total + 1):
        img = _pil_gradient_background()
        d = ImageDraw.Draw(img, "RGBA")
        tw = d.textlength(spec["title"], font=title_font,
                          direction="rtl", language="ar")
        d.text(((WIDTH - tw) / 2, TITLE_Y), spec["title"],
               font=title_font, fill=CREAM, direction="rtl", language="ar")
        d.line([(WIDTH // 2 - 90, DIVIDER_Y),
                (WIDTH // 2 + 90, DIVIDER_Y)], fill=GOLD, width=3)
        d.ellipse([WIDTH // 2 - 7, DIVIDER_Y - 7,
                   WIDTH // 2 + 7, DIVIDER_Y + 7], fill=GOLD)
        visible = words[:shown]
        pos = 0
        y = WORDS_TOP_Y
        for line in spec["lines"]:
            line_visible = visible[pos:pos + len(line)]
            pos += len(line)
            if line_visible:
                text = " ".join(line_visible)
                w = d.textlength(text, font=body_font,
                                 direction="rtl", language="ar")
                d.text(((WIDTH - w) / 2, y), text, font=body_font,
                       fill=GOLD, direction="rtl", language="ar")
            y += WORDS_LINE_HEIGHT
        fw = d.textlength(spec["footer"], font=footer_font,
                          direction="rtl", language="ar")
        d.text(((WIDTH - fw) / 2, FOOTER_Y), spec["footer"],
               font=footer_font, fill=CREAM, direction="rtl", language="ar")
        path = os.path.join(out_dir, "state_%02d.png" % shown)
        img.save(path)
        paths.append(path)
    return paths


def _timecode(seconds):
    """ثوانٍ عشرية → زمن MLT مثل 00:00:04.500."""
    if seconds < 0:
        seconds = 0.0
    total_ms = int(round(seconds * 1000))
    ms = total_ms % 1000
    total_s = total_ms // 1000
    s = total_s % 60
    m = (total_s // 60) % 60
    h = total_s // 3600
    return "%02d:%02d:%02d.%03d" % (h, m, s, ms)


def _prop(parent, name, value):
    el = ET.SubElement(parent, "property", {"name": name})
    el.text = str(value)
    return el


def build_mlt_xml(image_paths, frame_counts, out_mlt, fps=FPS):
    """ابنِ مشروع .mlt: منتج qimage لكل حالة ظهور ثم قائمة ثم تراكتور.

    ترتيب العناصر إلزامي في MLT: المنتجات أولًا، ثم القوائم،
    ثم التراكتور. in/out كل إدخال على زمن منتجه نفسه.
    """
    if len(image_paths) != len(frame_counts):
        raise KineticCardError(
            "عدد الصور (%d) لا يساوي عدد الحالات (%d)"
            % (len(image_paths), len(frame_counts)))
    if any((not isinstance(c, int) or c < 1) for c in frame_counts):
        raise KineticCardError(
            "عدد إطارات الحالات غير صالح: %r" % (frame_counts,))
    for path in image_paths:
        if not os.path.isfile(path):
            raise KineticCardError("صورة الحالة غير موجودة: %s" % path)
    g = gcd(WIDTH, HEIGHT)
    root = ET.Element("mlt", {"LC_NUMERIC": "C", "version": "7.0",
                              "title": "kinetic-card",
                              "producer": "timeline"})
    ET.SubElement(root, "profile", {
        "width": str(WIDTH), "height": str(HEIGHT),
        "display_aspect_num": str(WIDTH // g),
        "display_aspect_den": str(HEIGHT // g),
        "sample_aspect_num": "1", "sample_aspect_den": "1",
        "frame_rate_num": str(fps), "frame_rate_den": "1",
        "colorspace": "709"})
    for i, (path, frames) in enumerate(zip(image_paths, frame_counts)):
        dur = frames / float(fps)
        end_tc = _timecode(dur - 1.0 / fps)
        prod = ET.SubElement(root, "producer",
                             {"id": "img%d" % i,
                              "in": _timecode(0), "out": end_tc})
        _prop(prod, "resource", os.path.abspath(path))
        _prop(prod, "mlt_service", "qimage")
        _prop(prod, "ttl", frames)
    playlist = ET.SubElement(root, "playlist", {"id": "playlist0"})
    for i, frames in enumerate(frame_counts):
        dur = frames / float(fps)
        ET.SubElement(playlist, "entry", {
            "producer": "img%d" % i,
            "in": _timecode(0),
            "out": _timecode(dur - 1.0 / fps)})
    tractor = ET.SubElement(root, "tractor",
                            {"id": "timeline", "title": "kinetic-card"})
    ET.SubElement(tractor, "track", {"producer": "playlist0"})
    tree = ET.ElementTree(root)
    ET.indent(tree, space="  ")
    tree.write(out_mlt, encoding="utf-8", xml_declaration=True)
    return out_mlt


def render_mlt_card(spec, timing, work_dir, out_mp4, fps=FPS,
                    timeout=900):
    """ريندر البطاقة بخلفية MLT: صور تراكمية + .mlt + melt.

    يرجع ``{"output", "seconds", "size_bytes", "backend"}``.
    """
    melt = shutil.which("melt")
    if not melt:
        raise KineticCardError("ثنائي melt غير موجود على PATH")
    images_dir = os.path.join(work_dir, "mlt_images")
    images = render_cumulative_images(spec, timing, images_dir)
    counts = state_frame_counts(timing)
    mlt_path = os.path.join(work_dir, "kinetic-card.mlt")
    build_mlt_xml(images, counts, mlt_path, fps=fps)
    out_dir = os.path.dirname(os.path.abspath(out_mp4))
    os.makedirs(out_dir, exist_ok=True)
    cmd = []
    xvfb = shutil.which("xvfb-run")
    if xvfb:
        cmd += [xvfb, "-a"]
    cmd += [melt, mlt_path, "-consumer", "avformat:%s" % out_mp4,
            "vcodec=libx264", "preset=veryfast", "crf=20",
            "acodec=aac"]
    import signal
    import time
    t0 = time.time()
    proc = None
    try:
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, text=True, errors="replace",
                                env=home_vulkan.vulkan_env(),
                                start_new_session=True)
        stdout, stderr = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass
        raise KineticCardError(
            "انتهت مهلة ريندر melt (%d ثانية)" % timeout)
    except OSError as e:
        raise KineticCardError("تعذر تشغيل melt: %s" % e)
    if proc.returncode != 0:
        tail = ((stderr or "") + (stdout or ""))[-1200:]
        raise KineticCardError(
            "فشل ريندر melt (رمز الخروج %d):\n%s"
            % (proc.returncode, tail))
    if not os.path.isfile(out_mp4):
        raise KineticCardError(
            "انتهى ريندر melt دون إنشاء ملف الخرج: %s" % out_mp4)
    return {"output": out_mp4, "backend": "mlt",
            "seconds": round(time.time() - t0, 1),
            "size_bytes": os.path.getsize(out_mp4)}


def render_kinetic_card(timing_path, out_mp4, work_dir=None,
                        backend="auto", segment_key="s11",
                        chromium=None):
    """نقطة الدخول: ابنِ بطاقة العبرة الحركية وريندرها إلى mp4.

    backend: "auto" (HTML إن عمل Chromium وإلا MLT)، أو
    "html" (يرفض إن لم يعمل Chromium)، أو "mlt".
    يرجع قاموس النتيجة (backend، الخرج، المدة، الإطارات).
    """
    if backend not in ("auto", "html", "mlt"):
        raise KineticCardError(
            "خلفية غير معروفة: %r (المسموح: auto/html/mlt)" % backend)
    if not out_mp4 or not isinstance(out_mp4, str):
        raise KineticCardError("مسار الخرج غير صالح: %r" % (out_mp4,))
    segment = load_moral_segment(timing_path, key=segment_key)
    timing = map_word_timings(segment)
    spec = build_card_spec()
    if work_dir is None:
        work_dir = os.path.join(
            os.path.dirname(os.path.abspath(out_mp4)), "kinetic-work")
    os.makedirs(work_dir, exist_ok=True)
    use_html = False
    if backend == "html":
        use_html = True
    elif backend == "auto":
        use_html = detect_chromium() is not None
    if use_html:
        html_path = os.path.join(work_dir, "kinetic-card.html")
        with open(html_path, "w", encoding="utf-8") as f:
            f.write(build_html_card(spec, timing))
        frames_dir = os.path.join(work_dir, "html_frames")
        frames = render_html_frames(html_path, timing, frames_dir,
                                    chromium=chromium)
        assemble_frames(frames_dir, out_mp4)
        return {"output": out_mp4, "backend": "html",
                "duration_seconds": timing["total_seconds"],
                "frames": len(frames),
                "width": WIDTH, "height": HEIGHT, "fps": FPS,
                "html": html_path,
                "size_bytes": os.path.getsize(out_mp4)}
    result = render_mlt_card(spec, timing, work_dir, out_mp4)
    result["duration_seconds"] = timing["total_seconds"]
    result["frames"] = timing["total_frames"]
    result["width"] = WIDTH
    result["height"] = HEIGHT
    result["fps"] = FPS
    return result


def main(argv=None):
    """CLI صغير: python3 -m lib.kinetic_cards --timing ... --out ..."""
    import argparse
    parser = argparse.ArgumentParser(
        description="ريندر بطاقة عبرة حركية (HTML أو MLT).")
    parser.add_argument("--timing", required=True,
                        help="ملف توقيتات JSON المقاسة")
    parser.add_argument("--out", required=True, help="مسار mp4 الخرج")
    parser.add_argument("--work-dir", default=None)
    parser.add_argument("--backend", default="auto",
                        choices=["auto", "html", "mlt"])
    parser.add_argument("--segment-key", default="s11")
    args = parser.parse_args(argv)
    result = render_kinetic_card(
        args.timing, args.out, work_dir=args.work_dir,
        backend=args.backend, segment_key=args.segment_key)
    print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
