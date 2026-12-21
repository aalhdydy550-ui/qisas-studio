#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""مراجعة فصل بنموذج ثانٍ في جولة واحدة — جولة Ibrahim (v0.1.67، T8).

فوق `generate()` من `lib/model_router.py` (قراءة فقط — بلا تعديل
فيها). القواعد الثابتة من عقد T8:

- جولة واحدة فقط: استدعاء توليد واحد للمراجع، بلا جولات إصلاح
  ولا إعادة محاولة داخل هذه الوحدة.
- المراجع هو **المزود الآخر**: المكتوب بـGemini يراجعه Nemotron
  والعكس (والمكتوب بـLite يراجعه Nemotron). تمرير مراجع يساوي
  الكاتب خطأ عربي — المراجعة الذاتية ليست مراجعة.
- الحكم واحد من ثلاثة فقط: `اقبل` / `ارفض بدليل` / `أجّل` —
  والدليل مربوط دائمًا عند الرفض؛ فإن جاء رفض بلا دليل
  يُخفَّض الحكم إلى `أجّل` مع التنبيه على ذلك، فلا يخرج رفض
  بلا دليل من هذه الوحدة أبدًا.
- الاستهلاك من ميزانية المزودين معًا: الكتابة استهلكت ميزانية
  الكاتب أصلًا، والمراجعة تستهلك ميزانية المراجع عبر
  `generate()` — بلا تجاوز للميزانيات (تفحص الحصة المتبقية
  للمراجع قبل الاستدعاء، وعند 429 تتوقف بلا مزود ثانٍ كما في
  عقد T2، لأن `generate()` نفسها هي من يوقف).
- تعمل فقط باستدعاء صريح، أبدًا في كرونات (تستهلك حصة).

لا تفتح هذه الوحدة أي اتصال شبكة بنفسها — الإرسال عبر
`generate()` فقط. وفي الاختبارات يُحقن توليد وهمي عبر
`generate_fn` (بلا شبكة حقيقية).
"""
import re

from lib import model_router as mr

__all__ = ["OTHER_PROVIDER", "VERDICTS", "SecondReviewError",
           "review_once", "parse_verdict"]

# المراجع هو المزود الآخر — الخريطة الوحيدة هنا.
OTHER_PROVIDER = {
    "gemini": "nemotron",
    "nemotron": "gemini",
    "gemini-lite": "nemotron",
}

VERDICTS = ("اقبل", "ارفض بدليل", "أجّل")

# حروف التشكيل والتطويل تُحذف قبل مطابقة الحكم.
_DIACRITICS = re.compile(r"[\u064b-\u0652\u0640]")


class SecondReviewError(Exception):
    """خطأ المراجعة الثانية — رسالته عربية دائمًا."""


def _normalize(text):
    """طبّع نصًا لمطابقة الحكم (بلا تشكيل وبلا تطويل)."""
    text = _DIACRITICS.sub("", text or "")
    return text.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا")


def _verdict_line(text):
    """سطر الحكم أولًا إن وُجد، وإلا النص كاملًا."""
    for line in (text or "").splitlines():
        if "الحكم" in line:
            return line
    return text or ""


def _extract_evidence(text):
    """استخرج الدليل بعد علامة «الدليل» أو بعد سطر الحكم."""
    if not text:
        return ""
    match = re.search(r"الدليل\s*[:：]?\s*(.+)", text, re.DOTALL)
    if match:
        return match.group(1).strip()
    lines = [line.strip() for line in text.splitlines()
             if line.strip()]
    if len(lines) > 1:
        return "\n".join(lines[1:]).strip()
    return ""


def parse_verdict(reply):
    """حلّل رد المراجع إلى (حكم، دليل).

    الحكم واحد من الثلاثة؛ وعند الرفض بلا دليل يُخفَّض إلى
    `أجّل` مع تنبيه صريح — فلا يخرج رفض بلا دليل أبدًا.
    """
    if not isinstance(reply, str) or not reply.strip():
        return "أجّل", "رد المراجع فارغ — أُجّل الحكم"
    line = _verdict_line(reply)
    norm = _normalize(line)
    if "ارفض" in norm:
        evidence = _extract_evidence(reply)
        if not evidence:
            return ("أجّل",
                    "المراجع رفض بلا دليل — أُجّل الحكم حتى "
                    "يُربط الدليل")
        return "ارفض بدليل", evidence
    if "اجل" in norm:
        return "أجّل", _extract_evidence(reply)
    if "اقبل" in norm:
        return "اقبل", ""
    return "أجّل", "حكم المراجع غير واضح — أُجّل الحكم"


def review_once(text, writer, reviewer=None, generate_fn=None,
                state=None, drivers=None, now=None,
                task="second-review"):
    """راجع فصلًا في جولة واحدة بالمراجع (المزود الآخر).

    text: نص الفصل؛ writer: مزود الكاتب (`gemini`/`nemotron`/
    `gemini-lite`)؛ reviewer: مزود المراجع (None = المزود
    الآخر تلقائيًا؛ وتمرير مراجع يساوي الكاتب خطأ).
    generate_fn: دالة توليد محقونة للاختبارات (افتراضيًا
    `model_router.generate`)؛ state/drivers/now: تُمرَّر
    كما هي إلى `generate()`.

    ترجع قاموسًا: {verdict, evidence, writer, reviewer,
    rounds: 1, usage} حيث usage ملخص استخدام اليوم للمزودين
    بعد المراجعة. عند نفاد ميزانية المراجع أو 429 يُرفع
    خطأ عربي بلا تجربة مزود ثانٍ.
    """
    if not isinstance(text, str) or not text.strip():
        raise ValueError("نص الفصل فارغ — المراجعة تحتاج نصًا")
    if writer not in OTHER_PROVIDER:
        raise ValueError("مزود كاتب غير معروف: %s" % writer)
    reviewer = reviewer if reviewer is not None \
        else OTHER_PROVIDER[writer]
    if reviewer not in OTHER_PROVIDER and reviewer not in (
            "gemini", "nemotron", "gemini-lite"):
        raise ValueError("مزود مراجع غير معروف: %s" % reviewer)
    if reviewer == writer:
        raise SecondReviewError(
            "المراجع يجب أن يكون المزود الآخر — الكاتب والمراجع "
            "واحد (%s)؛ المراجعة الذاتية ليست مراجعة." % writer)
    generate = generate_fn if generate_fn is not None else mr.generate
    # فحص ميزانية المراجع قبل الاستهلاك — بلا تجاوز.
    budget = mr.plan_budget(task, 1, state=state, now=now)
    entry = budget["providers"].get(reviewer)
    if entry is not None and entry["remaining"] is not None and entry["remaining"] <= 0:
        raise mr.BudgetExhaustedError(
            "نفدت ميزانية المراجع %s اليوم (المتبقي %d من %d "
            "طلبًا) — تُعاد الضبط %s. توقفت المراجعة ولم "
            "يُجرَّب مزود آخر." % (
                reviewer, entry["remaining"],
                entry["daily_limit"], entry["reset_at"]))
    prompt = (
        "راجع الفصل التالي كمراجع مستقل (الكاتب: %s، وأنت "
        "المراجع: %s). أجب في سطر أول: «الحكم: اقبل» أو "
        "«الحكم: ارفض بدليل» أو «الحكم: أجّل». وإن رفضت فاكتب "
        "بعدها سطر «الدليل:» متبوعًا بالدليل الدقيق (اقتباس من "
        "الفصل + موضع الخلل) — الرفض بلا دليل مرفوض. وإن "
        "أجّلت فاذكر سبب التأجيل في سطر واحد.\n\n%s"
        % (writer, reviewer, text))
    reply = generate(prompt, task, provider=reviewer, state=state,
                     drivers=drivers, now=now)
    verdict, evidence = parse_verdict(reply)
    usage = mr.usage_summary(state=state, now=now)
    return {"verdict": verdict,
            "evidence": evidence,
            "writer": writer,
            "reviewer": reviewer,
            "rounds": 1,
            "usage": usage}


# ─── لقطات مراجعة + حزمة تحضير التقييم + صفحة بوابة الروايات ───
# (أنماط ai-shorts §6.6 وstory-video §6.13 و§6.1 — جولة أنماط
# المشاريع v0.1.68)
#
# الريندر نفسه في lib/preview.py (build_review_stills)؛ هنا
# الواجهة من جهة المراجعة + حزمة تحضير التقييم من الـMP4
# وحده + صفحة عرض بوابة بداية الروايات. بلا أي بوابة توقف
# الكرونات — هذه أدوات مراجعة تُستدعى صراحةً فقط.

import html as _html_lib
import json as _json
import os as _os
import shutil as _shutil
import subprocess as _subprocess
import tempfile as _tempfile

from lib import check as _check_lib
from lib import preview as _preview_lib

__all__ += ["RatePrepError", "review_stills",
            "render_novel_gate_page", "prepare_rate_package",
            "RATE_PACKAGE_KEYS"]

RATE_PACKAGE_KEYS = (
    "duration_seconds", "cuts_per_10s", "static_periods",
    "loudness_lufs", "true_peak_dbfs", "wpm", "timed_text",
    "first_frame_path", "contact_sheet_path", "last_6s_path",
)


class RatePrepError(Exception):
    """خطأ تحضير حزمة التقييم — رسالته عربية دائمًا."""


def review_stills(video, overlays=None, out_dir=None, cta_time=None,
                  title=None):
    """لقطات مراجعة من جهة المراجعة (تفويض إلى preview).

    الهوك إطار 0 + كل تراكب عند لحظة ظهوره + الـCTA، في مجلد
    واحد مع ورقة اتصال `index.html` ودليل منطقة آمنة في
    المعاينة فقط. ترجع قاموس build_review_stills نفسه.
    """
    return _preview_lib.build_review_stills(
        video, overlays=overlays, out_dir=out_dir,
        cta_time=cta_time, title=title)


def render_novel_gate_page(novel_id, beats, script, stills, out_dir):
    """صفحة عرض بوابة بداية رواية: ورقة إيقاعات + سكربت كامل
    + 6 لقطات ثابتة من اللقطات المفتاحية — للمراجعة قبل بناء
    الفيديو الكامل (story-video §6.1، خط الروايات فقط).

    beats: قائمة إيقاعات (نصوص أو قواميس {title, summary})؛
    script: نص السكربت الكامل؛ stills: 6 مسارات صور موجودة
    بالضبط — غير ذلك ValueError. تُنسخ اللقطات إلى
    out_dir/stills/ وتُكتب الصفحة out_dir/index.html.
    ترجع مسار الصفحة.
    """
    if not isinstance(novel_id, str) or not novel_id.strip():
        raise ValueError("معرّف الرواية فارغ — بوابة البداية تحتاج معرّفًا")
    if not isinstance(beats, (list, tuple)) or not beats:
        raise ValueError("ورقة الإيقاعات فارغة — بوابة البداية تحتاج إيقاعات")
    if not isinstance(script, str) or not script.strip():
        raise ValueError("السكربت فارغ — بوابة البداية تحتاج سكربتًا كاملًا")
    if not isinstance(stills, (list, tuple)) or len(stills) != 6:
        raise ValueError("بوابة البداية تحتاج 6 لقطات ثابتة بالضبط — "
                         "وصل %d" % len(stills or []))
    for path in stills:
        if not isinstance(path, str) or not _os.path.isfile(path):
            raise ValueError("لقطة مفتاحية غير موجودة: %s" % path)
    out = _os.path.abspath(_os.path.expanduser(out_dir))
    stills_dir = _os.path.join(out, "stills")
    _os.makedirs(stills_dir, exist_ok=True)
    figures = []
    for i, path in enumerate(stills, 1):
        fname = "keyframe-%d%s" % (
            i, _os.path.splitext(path)[1].lower() or ".png")
        _shutil.copyfile(path, _os.path.join(stills_dir, fname))
        figures.append(
            '<figure><img src="stills/%s" alt="لقطة مفتاحية %d">'
            '<figcaption>لقطة مفتاحية %d</figcaption></figure>'
            % (_html_lib.escape(fname, quote=True), i, i))
    beat_items = []
    for beat in beats:
        if isinstance(beat, dict):
            title = str(beat.get("title") or "").strip()
            summary = str(beat.get("summary") or beat.get("text")
                          or "").strip()
            text = ("%s — %s" % (title, summary)) if title \
                else summary
        else:
            text = str(beat)
        if text.strip():
            beat_items.append("<li>%s</li>"
                              % _html_lib.escape(text.strip()))
    esc = _html_lib.escape
    page = """<!DOCTYPE html>
<html lang="ar" dir="rtl"><head><meta charset="utf-8">
<title>بوابة بداية — %s</title>
<style>body{font-family:sans-serif;max-width:760px;margin:24px auto;
padding:0 16px;color:#222}h1{font-size:20px}h2{font-size:16px;
margin-top:28px;border-bottom:2px solid #d4af37;padding-bottom:4px}
figure{display:inline-block;width:30%%;margin:0 1%% 16px;
vertical-align:top}img{width:100%%;border:1px solid #ccc}
figcaption{font-size:13px;color:#555;text-align:center}
pre{white-space:pre-wrap;background:#f6f6f6;padding:12px;
border:1px solid #ddd;border-radius:6px}
.note{background:#fff8e1;border:1px solid #e6c200;padding:10px 12px;
border-radius:6px;font-size:14px}</style></head><body>
<h1>بوابة بداية — %s</h1>
<p class="note">خط الروايات فقط (إنتاج غير يومي) — لا يُبنى الفيديو
الكامل إلا بعد موافقة الإنسان عند كل مرحلة؛ و«you pick» تعني
أن الوكيل يختار ويواصل. الخط اليومي بلا بوابة إطلاقًا.</p>
<h2>ورقة الإيقاعات</h2>
<ol>%s</ol>
<h2>السكربت الكامل</h2>
<pre>%s</pre>
<h2>اللقطات المفتاحية (6)</h2>
%s
</body></html>""" % (esc(novel_id.strip()), esc(novel_id.strip()),
                     "\n".join(beat_items), esc(script.strip()),
                     "\n".join(figures))
    index = _os.path.join(out, "index.html")
    with open(index, "w", encoding="utf-8") as fh:
        fh.write(page)
    return index


# ─── حزمة تحضير التقييم (story-video §6.13) ───

def _rate_run(cmd, timeout=300):
    """شغّل ffmpeg/ffprobe؛ FileNotFoundError ← RatePrepError."""
    try:
        return _subprocess.run(cmd, capture_output=True, text=True, errors="replace",
                               timeout=timeout)
    except FileNotFoundError:
        raise RatePrepError("الأمر غير موجود: %s" % cmd[0])
    except _subprocess.TimeoutExpired:
        raise RatePrepError("انتهت المهلة أثناء: %s"
                            % " ".join(cmd[:3]))


def _rate_extract_clip(video, start, length, out_path):
    """مقطع معاد ترميزه من الفيديو (بداية + طول بالثواني)."""
    proc = _rate_run(["ffmpeg", "-y", "-v", "error", "-ss", str(start),
                      "-i", video, "-t", str(length), "-c:v", "libx264",
                      "-preset", "veryfast", "-crf", "28",
                      "-pix_fmt", "yuv420p", "-c:a", "aac", out_path],
                     timeout=300)
    if proc.returncode != 0 or not _os.path.isfile(out_path):
        raise RatePrepError("تعذّر استخراج مقطع عند %.1f ثانية"
                            % start)


def _rate_count_cuts(video):
    """عدد القطعات عبر كشف تغيّر المشهد (scene > 0.4)."""
    proc = _rate_run(["ffmpeg", "-v", "info", "-i", video, "-vf",
                      "select='gt(scene,0.4)',showinfo",
                      "-f", "null", "-"], timeout=600)
    out = (proc.stderr or "") + (proc.stdout or "")
    import re as _re
    return len(_re.findall(r"showinfo", out))


def _rate_static_periods(video):
    """فترات الصورة الثابتة عبر freezedetect (≥ ثانية واحدة)."""
    import re as _re
    proc = _rate_run(["ffmpeg", "-v", "info", "-i", video, "-vf",
                      "freezedetect=noise=0.003:duration=1.0",
                      "-f", "null", "-"], timeout=600)
    out = proc.stderr or ""
    starts = [float(m) for m in _re.findall(
        r"freeze_start: ([0-9.]+)", out)]
    ends = [(float(a), float(b)) for a, b in _re.findall(
        r"freeze_end: ([0-9.]+) \\| freeze_duration: ([0-9.]+)", out)]
    periods = []
    for i, start in enumerate(starts):
        if i < len(ends):
            end, dur = ends[i]
            periods.append({"start": round(start, 2),
                            "end": round(end, 2),
                            "duration": round(dur, 2)})
    return periods


def _rate_loudness(video):
    """جهارة loudnorm: (LUFS، القمة الحقيقية dBFS) أو (None, None)."""
    import re as _re
    proc = _rate_run(["ffmpeg", "-v", "info", "-i", video, "-af",
                      "loudnorm=I=-16:TP=-1.5:LRA=11:"
                      "print_format=json",
                      "-f", "null", "-"], timeout=600)
    out = proc.stderr or ""
    blocks = _re.findall(r"\{[^{}]*\"input_i\"[^{}]*\}", out)
    if not blocks:
        return None, None
    try:
        data = _json.loads(blocks[-1])
    except ValueError:
        return None, None
    try:
        lufs = float(data.get("input_i"))
        peak = float(data.get("input_tp"))
    except (TypeError, ValueError):
        return None, None
    return round(lufs, 2), round(peak, 2)


def _rate_transcribe(video, transcribe_fn, model):
    """نص مزمّن عبر faster-whisper (كلمات → عبارات).

    transcribe_fn(wav_path, model) -> (words, text) أو [words]
    — كلمات {"w", "start", "end"}. الافتراضي
    caption_timing._transcribe_words في بيئة faster-whisper.
    أي فشل نسخ يرجع [] (لا يُسقط الحزمة كلها — يُدوَّن في
    metrics.md).
    """
    from lib import whisper_captions as _wc
    try:
        with _tempfile.TemporaryDirectory() as tmpdir:
            wav = _os.path.join(tmpdir, "audio.wav")
            proc = _rate_run(["ffmpeg", "-y", "-v", "error", "-i",
                              video, "-vn", "-ac", "1", "-ar", "16000",
                              wav], timeout=300)
            if proc.returncode != 0 or not _os.path.isfile(wav):
                return [], "تعذّر استخراج الصوت من الفيديو"
            if transcribe_fn is not None:
                result = transcribe_fn(wav, model)
            else:
                from lib import caption_timing as _ct
                result = _ct._transcribe_words(wav, model=model)
            if isinstance(result, tuple):
                words = result[0]
            else:
                words = result
            phrases = _wc.group_words_into_phrases(words or [])
            timed = [{"start": round(float(p["start"]), 2),
                      "end": round(float(p["end"]), 2),
                      "text": p["text"]} for p in phrases]
            return timed, ""
    except Exception as exc:  # noqa: BLE001 — النسخ اختياري
        # للحزمة؛ فشله لا يسقطها.
        return [], str(exc) or "فشل النسخ"


def _rate_contact_sheet(video, duration, out_dir):
    """ورقة اتصال HTML: لقطة كل ثانيتين. ترجع (المسار، اللقطات)."""
    times = []
    t = 0.0
    while t < duration:
        times.append(round(t, 2))
        t += 2.0
    frames = []
    for i, when in enumerate(times):
        fname = "contact-%02d.png" % i
        path = _os.path.join(out_dir, fname)
        _check_lib.extract_frame(video, when, path)
        frames.append((when, fname))
    figures = "\n".join(
        '<figure><img src="%s" alt="لقطة %.1f ثانية">'
        '<figcaption>%.1f ثانية</figcaption></figure>'
        % (_html_lib.escape(fname, quote=True), when, when)
        for when, fname in frames)
    page = """<!DOCTYPE html>
<html lang="ar" dir="rtl"><head><meta charset="utf-8">
<title>ورقة اتصال — لقطة كل ثانيتين</title>
<style>body{font-family:sans-serif;max-width:760px;margin:24px auto;
padding:0 16px;color:#222}h1{font-size:20px}
figure{display:inline-block;width:30%%;margin:0 1%% 16px;
vertical-align:top}img{width:100%%;border:1px solid #ccc}
figcaption{font-size:13px;color:#555;text-align:center}
</style></head><body>
<h1>ورقة اتصال — لقطة كل ثانيتين</h1>
%s
</body></html>""" % figures
    sheet = _os.path.join(out_dir, "contact-sheet.html")
    with open(sheet, "w", encoding="utf-8") as fh:
        fh.write(page)
    return sheet, frames


def prepare_rate_package(video_path, out_dir, transcribe_fn=None,
                         model="small"):
    """حضّر حزمة تقييم من الـMP4 وحده (story-video §6.13).

    يولّد في out_dir: الإطار الأول، وأول 3 ثوانٍ، وورقة اتصال
    (لقطة كل ثانيتين)، وآخر 6 ثوانٍ، و`metrics.md` و`metrics.json`
    (نفس المحتوى) بالمفاتيح: duration_seconds، cuts_per_10s،
    static_periods، loudness_lufs، true_peak_dbfs، wpm،
    timed_text، first_frame_path، contact_sheet_path،
    last_6s_path — ولا مفتاح غيرها في metrics.json.

    transcribe_fn: نسخ محقون (wav_path, model) -> (words,
    text) للاختبارات؛ الافتراضي faster-whisper عبر
    caption_timing (وفشله يترك timed_text فارغًا مع تدوينه
    في metrics.md، لا يُسقط الحزمة). يرجع قاموس المقاييس
    نفسه المكتوب في metrics.json.
    """
    video = _os.path.abspath(_os.path.expanduser(video_path))
    out = _os.path.abspath(_os.path.expanduser(out_dir))
    _os.makedirs(out, exist_ok=True)
    info = _check_lib.probe(video)
    duration = info["duration"]
    if not info["has_audio"]:
        timed_text, transcribe_note = [], "الفيديو بلا مسار صوت"
    else:
        timed_text, transcribe_note = _rate_transcribe(
            video, transcribe_fn, model)
    first_frame = _os.path.join(out, "first-frame.png")
    _check_lib.extract_frame(video, 0, first_frame)
    first_3s = _os.path.join(out, "first-3s.mp4")
    _rate_extract_clip(video, 0, min(3.0, duration), first_3s)
    contact_sheet, _frames = _rate_contact_sheet(video, duration, out)
    last_6s = _os.path.join(out, "last-6s.mp4")
    last_start = max(0.0, duration - 6.0)
    _rate_extract_clip(video, last_start, min(6.0, duration), last_6s)
    cuts = _rate_count_cuts(video)
    cuts_per_10s = round(cuts / duration * 10.0, 2) if duration else 0.0
    static_periods = _rate_static_periods(video)
    loudness, peak = _rate_loudness(video)
    words = sum(len(p["text"].split()) for p in timed_text)
    wpm = round(words / (duration / 60.0), 1) if duration else 0.0
    metrics = {
        "duration_seconds": round(duration, 2),
        "cuts_per_10s": cuts_per_10s,
        "static_periods": static_periods,
        "loudness_lufs": loudness,
        "true_peak_dbfs": peak,
        "wpm": wpm,
        "timed_text": timed_text,
        "first_frame_path": first_frame,
        "contact_sheet_path": contact_sheet,
        "last_6s_path": last_6s,
    }
    lines = ["# مقاييس التقييم — %s" % _os.path.basename(video),
             "",
             "- المدة: %.2f ثانية" % duration,
             "- القطعات: %d (%.2f كل 10 ثوانٍ)" % (cuts, cuts_per_10s),
             "- الفترات الثابتة (≥ ثانية): %d" % len(static_periods)]
    for p in static_periods:
        lines.append("  - %.2f–%.2f (%.2f ثانية)"
                     % (p["start"], p["end"], p["duration"]))
    lines.append("- الجهارة: %s LUFS" % (
        "%.2f" % loudness if loudness is not None else "بلا صوت مقروء"))
    lines.append("- القمة الحقيقية: %s dBFS" % (
        "%.2f" % peak if peak is not None else "بلا صوت مقروء"))
    lines.append("- سرعة الكلام: %.1f كلمة/دقيقة (%d كلمة)"
                 % (wpm, words))
    lines.append("- النص المزمّن: %d عبارة" % len(timed_text))
    for p in timed_text:
        lines.append("  - [%.2f–%.2f] %s"
                     % (p["start"], p["end"], p["text"]))
    if transcribe_note:
        lines.append("- ملاحظة النسخ: %s" % transcribe_note)
    lines += ["",
              "الملفات: الإطار الأول `first-frame.png`، أول 3 ثوانٍ "
              "`first-3s.mp4`، ورقة الاتصال `contact-sheet.html`، "
              "آخر 6 ثوانٍ `last-6s.mp4`."]
    with open(_os.path.join(out, "metrics.md"), "w",
              encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    with open(_os.path.join(out, "metrics.json"), "w",
              encoding="utf-8") as fh:
        _json.dump(metrics, fh, ensure_ascii=False, indent=2, allow_nan=False)
        fh.write("\n")
    return dict(metrics)
