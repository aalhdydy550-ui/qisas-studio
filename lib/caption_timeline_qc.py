#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""فحص جودة الخط الزمني للكابشن — نمط من مسح Y2A-Auto (2026-12-12).

الفكرة المستخرجة (إعادة بناء من الصفر، لا كود منقول): فحص
الكابشن لا يقف عند سرعة القراءة (عندنا ``caption_readability``)
بل يمتد لبنية الخط الزمني نفسه قبل الحرق/النشر:

- **نسبة التغطية**: مجموع مدد العبارات ÷ مدة الفيديو؛ تغطية
  منهارة تعني تعرّفًا صوتيًا فاشلًا لا كابشنًا خفيفًا.
- **أكبر فجوة صامتة** بين عبارتين متتاليتين، مع **نطاق تسامح
  لفراغ الذيل**: صمت آخر الفيديو يُحتمل حتى الأصغر من حدّين
  (ثوانٍ ثابتة أو نسبة من المدة) حتى لا يبتلع فيديو قصير فراغًا
  طويلًا بحجة أنه «ذيل».
- **عبارات صفرية المدة**: قليلة منها ضجيج، لكن بلوغها عددًا
  ونسبة معًا عيب بنيوي، ونسبة أعلى فشل صلب.
- **طوابع مشوّهة** (نهاية قبل بداية، قيم غير منتهية): تُعدّ
  وتُستبعد من الحساب ولا تُصفَّر بصمت — التصفير ينفخ التغطية
  ويساعد الفحص على النجاح زورًا.
- **بوابة الحرق بثلاث نتائج مميزة**: «الفحص معطّل باختيار
  المستخدم» يمرّ، و«الفحص غير متاح» (لا عبارات/عطل) يُحجب،
  و«الفحص فشل» يُحجب — خلط الأولى بالثانية يجعل تعطيل الفحص
  أشدّ من تشغيله.
- **حجر المرفوض**: ملف كابشن رُفض يُعاد تسميته بعلامة رفض
  فيخرج من نطاق إعادة الاستخدام، فلا يعيد تشغيلٌ لاحق استعمال
  كابشن فاسد إلى الأبد، والمحتوى يبقى للفحص اليدوي.

الوحدة نقية: قوائم عبارات داخلة، تقرير خارج؛ والحجر وحده
يلمس نظام الملفات. بلا شبكة وبلا تنفيذ خارجي.
"""
import math
import os

PASS = "pass"
FAIL = "fail"
UNAVAILABLE = "unavailable"


def _valid_cue(cue):
    """(start, end, text) صالحة أم مشوّهة؟ المشوّهة تُعدّ ولا تُصفَّر."""
    try:
        start = float(cue["start"])
        end = float(cue["end"])
    except (KeyError, TypeError, ValueError):
        return None
    if not (math.isfinite(start) and math.isfinite(end)):
        return None
    if start < 0 or end < start:
        return None
    return start, end, str(cue.get("text", ""))


def check_timeline(cues, video_duration_s, *,
                   min_coverage_ratio=0.35,
                   max_gap_s=4.0,
                   tail_blank_cap_s=3.0,
                   tail_blank_ratio=0.15,
                   zero_warn_count=3,
                   zero_warn_ratio=0.20,
                   zero_fail_ratio=0.25):
    """افحص بنية الخط الزمني لعبارات كابشن.

    ``cues``: قائمة قواميس فيها ``start``/``end`` بالثواني و``text``.
    العتبات الافتراضية مضبوطة لفيديو قصير (50–60ث) لا لفيلم:
    فجوة 4 ثوانٍ بلا كابشن في شورت تعني جملة ضائعة، وفراغ ذيل
    فوق 3 ثوانٍ أو 15٪ من المدة (الأصغر) ليس ختامًا طبيعيًا.

    يرجع تقريرًا: ``outcome`` (pass/fail/unavailable) وقائمة
    ``problems`` بأسماء ثابتة وأرقام القياس الخام.
    """
    if not cues or not video_duration_s or video_duration_s <= 0:
        return {"outcome": UNAVAILABLE, "problems": ["no_cues"],
                "coverage_ratio": 0.0, "max_gap_s": 0.0,
                "zero_duration": 0, "malformed": 0, "cue_count": 0}

    valid, malformed = [], 0
    for cue in cues:
        parsed = _valid_cue(cue)
        if parsed is None:
            malformed += 1
        else:
            valid.append(parsed)
    valid.sort(key=lambda c: c[0])

    problems = []
    if malformed:
        problems.append("malformed_cues")
    if not valid:
        return {"outcome": FAIL, "problems": problems + ["no_valid_cues"],
                "coverage_ratio": 0.0, "max_gap_s": 0.0,
                "zero_duration": 0, "malformed": malformed,
                "cue_count": len(cues)}

    covered = sum(end - start for start, end, _ in valid)
    coverage = covered / video_duration_s
    if coverage < min_coverage_ratio:
        problems.append("low_coverage")

    gaps = [valid[i + 1][0] - valid[i][1]
            for i in range(len(valid) - 1)]
    head_gap = valid[0][0]
    max_gap = max([head_gap] + gaps) if gaps else head_gap
    if max_gap > max_gap_s:
        problems.append("long_gap")

    tail_blank = max(0.0, video_duration_s - valid[-1][1])
    tail_tolerance = min(tail_blank_cap_s,
                         tail_blank_ratio * video_duration_s)
    if tail_blank > tail_tolerance:
        problems.append("tail_blank")

    zero = sum(1 for s, e, _ in valid if e - s <= 0)
    zero_ratio = zero / len(valid)
    if zero_ratio >= zero_fail_ratio and zero >= zero_warn_count:
        problems.append("zero_duration_fail")
    elif zero >= zero_warn_count and zero_ratio >= zero_warn_ratio:
        problems.append("zero_duration_warn")

    hard = {"low_coverage", "long_gap", "tail_blank",
            "zero_duration_fail", "no_valid_cues"}
    outcome = FAIL if hard.intersection(problems) else PASS
    return {"outcome": outcome, "problems": problems,
            "coverage_ratio": round(coverage, 4),
            "max_gap_s": round(max_gap, 3),
            "tail_blank_s": round(tail_blank, 3),
            "zero_duration": zero, "malformed": malformed,
            "cue_count": len(cues)}


def burn_gate(qc_enabled, report):
    """قرار حرق الكابشن: (يُسمح؟، سبب ثابت).

    تعطيل المستخدم للفحص اختيارٌ يمرّ؛ غياب نتيجة الفحص أو
    فشلها يحجب. الخلط بينهما يجعل إطفاء الفحص أشدّ من تشغيله.
    """
    if not qc_enabled:
        return True, "qc_disabled_by_user"
    outcome = (report or {}).get("outcome", UNAVAILABLE)
    if outcome == PASS:
        return True, "qc_passed"
    if outcome == FAIL:
        return False, "qc_failed"
    return False, "qc_unavailable"


def quarantine_rejected(path):
    """أعد تسمية ملف كابشن مرفوض بعلامة رفض وأعد المسار الجديد.

    المحتوى يبقى للفحص اليدوي، والاسم الجديد يخرجه من أي
    بحث إعادة استخدام بالاسم الأصلي. لا يكتب فوق ملف موجود:
    يضيف عدّادًا عند التصادم.
    """
    root, ext = os.path.splitext(path)
    candidate = root + ".rejected" + ext
    counter = 1
    while os.path.exists(candidate):
        counter += 1
        candidate = "%s.rejected-%d%s" % (root, counter, ext)
    os.replace(path, candidate)
    return candidate


# ---------------------------------------------------------------
# توصيل (جولة التكييف الشامل 2026-12-12): تحليل ملفات كابشن
# حقيقية (ASS/SRT) وبوابة فحص قبل النشر تُلحق بتقرير `check`
# وبوابة `publish` — بلا ملف كابشن شقيق تُتخطى بصمت (نمط بوابة
# السرد)، وبوجوده فشل البنية يوقف برسالة عربية، و--no-caption-qc
# تعطيل صريح باختيار المستخدم يمرّ (burn_gate).
# ---------------------------------------------------------------
import re as _re
import subprocess as _subprocess

_PROBLEM_AR = {
    "no_cues": "لا عبارات كابشن",
    "no_valid_cues": "لا عبارات صالحة زمنيًا",
    "malformed_cues": "طوابع زمنية مشوّهة",
    "low_coverage": "تغطية الكابشن منهارة (تعرّف صوتي فاشل غالبًا)",
    "long_gap": "فجوة صامتة طويلة بلا كابشن",
    "tail_blank": "فراغ ذيل أطول من المسموح",
    "zero_duration_warn": "عبارات صفرية المدة كثيرة",
    "zero_duration_fail": "عبارات صفرية المدة بنسبة فشل",
}

_ASS_TIME = _re.compile(
    r"^Dialogue:\s*\d+,(\d+):(\d{2}):(\d{2})\.(\d{2}),"
    r"(\d+):(\d{2}):(\d{2})\.(\d{2}),[^,]*,[^,]*,"
    r"(?:[^,]*,){4}(.*)$")
_SRT_TIME = _re.compile(
    r"(\d+):(\d{2}):(\d{2})[,.](\d{3})\s*-->\s*"
    r"(\d+):(\d{2}):(\d{2})[,.](\d{3})")
_ASS_TAGS = _re.compile(r"\{[^}]*\}")


def _hms(hours, minutes, seconds, frac, frac_digits):
    return (int(hours) * 3600 + int(minutes) * 60 + int(seconds)
            + int(frac) / (10 ** frac_digits))


def parse_ass_cues(text):
    """عبارات ASS من أسطر Dialogue: [{start, end, text}]."""
    cues = []
    for line in (text or "").splitlines():
        match = _ASS_TIME.match(line.strip())
        if not match:
            continue
        g = match.groups()
        cues.append({
            "start": _hms(g[0], g[1], g[2], g[3], 2),
            "end": _hms(g[4], g[5], g[6], g[7], 2),
            "text": _ASS_TAGS.sub("", g[8]).replace("\\N", " ").strip(),
        })
    return cues


def parse_srt_cues(text):
    """عبارات SRT من كتل التوقيت: [{start, end, text}]."""
    cues = []
    blocks = _re.split(r"\n\s*\n", (text or "").strip())
    for block in blocks:
        match = _SRT_TIME.search(block)
        if not match:
            continue
        g = match.groups()
        body = block[match.end():].strip().replace("\n", " ")
        cues.append({
            "start": _hms(g[0], g[1], g[2], g[3], 3),
            "end": _hms(g[4], g[5], g[6], g[7], 3),
            "text": _ASS_TAGS.sub("", body).strip(),
        })
    return cues


def load_cues_file(path):
    """اقرأ ملف كابشن ASS/SRT وأعد عباراته (امتداد يقرر المحلّل)."""
    with open(path, encoding="utf-8", errors="replace") as fh:
        text = fh.read()
    if str(path).lower().endswith(".srt"):
        return parse_srt_cues(text)
    return parse_ass_cues(text)


def find_caption_file(video_path, captions_dir=None):
    """ملف كابشن شقيق للفيديو (نفس الاسم .ass/.srt) أو في مجلد.

    يبحث بجانب الفيديو أولًا، ثم في ``captions_dir`` بنفس الاسم.
    None إن غاب — الغياب ليس فشلًا (كابشن محروق أصلًا في خطنا).
    """
    stem = os.path.splitext(os.path.abspath(video_path))[0]
    candidates = [stem + ext for ext in (".ass", ".srt")]
    if captions_dir:
        base = os.path.splitext(os.path.basename(video_path))[0]
        candidates += [os.path.join(captions_dir, base + ext)
                       for ext in (".ass", ".srt")]
    for candidate in candidates:
        if os.path.isfile(candidate):
            return candidate
    return None


def probe_duration_s(video_path, runner=None):
    """مدة الفيديو بالثواني عبر ffprobe؛ None عند أي تعذّر."""
    run = runner or (lambda argv: _subprocess.run(
        argv, capture_output=True, text=True, errors="replace", timeout=60))
    try:
        proc = run(["ffprobe", "-v", "error", "-show_entries",
                    "format=duration", "-of", "csv=p=0", video_path])
        return float((proc.stdout or "").strip())
    except Exception:
        return None


def gate_check(video_path, captions_dir=None, enabled=True,
               duration_s=None, probe_fn=None):
    """فحص بوابة الكابشن بصيغة فحوصات `check` {name, ok, detail}.

    بلا ملف كابشن شقيق ← None (تخطٍّ صامت). بوجوده: تعطيل
    المستخدم يمرّ معلنًا، والفشل/التعذّر يحجبان (burn_gate).
    """
    caption_file = find_caption_file(video_path, captions_dir)
    if caption_file is None:
        return None
    if not enabled:
        return {"name": "caption_timeline_qc", "ok": True,
                "detail": "فحص بنية الكابشن معطّل باختيار المستخدم "
                          "(--no-caption-qc) — %s"
                          % os.path.basename(caption_file)}
    duration = duration_s
    if duration is None:
        duration = (probe_fn or probe_duration_s)(video_path)
    try:
        cues = load_cues_file(caption_file)
    except OSError as exc:
        cues = []
        report = {"outcome": UNAVAILABLE, "problems": ["no_cues"]}
        allowed, reason = burn_gate(True, report)
        return {"name": "caption_timeline_qc", "ok": allowed,
                "detail": "تعذّرت قراءة ملف الكابشن %s: %s"
                          % (os.path.basename(caption_file), exc)}
    report = check_timeline(cues, duration)
    allowed, reason = burn_gate(True, report)
    if allowed:
        detail = ("بنية الكابشن سليمة: تغطية %.0f%%، أكبر فجوة "
                  "%.1fث، %d عبارة (%s)"
                  % (report["coverage_ratio"] * 100,
                     report["max_gap_s"], report["cue_count"],
                     os.path.basename(caption_file)))
    else:
        problems = "؛ ".join(_PROBLEM_AR.get(p, p)
                              for p in report["problems"])
        detail = ("بوابة الكابشن حجبَت النشر (%s): %s — تغطية "
                  "%.0f%%، أكبر فجوة %.1fث، ذيل %.1fث (%s). "
                  "أصلح الكابشن أو عطّل صراحة بـ --no-caption-qc"
                  % (reason, problems,
                     report["coverage_ratio"] * 100,
                     report["max_gap_s"],
                     report.get("tail_blank_s", 0.0),
                     os.path.basename(caption_file)))
    return {"name": "caption_timeline_qc", "ok": allowed,
            "detail": detail, "report": report,
            "caption_file": caption_file}
