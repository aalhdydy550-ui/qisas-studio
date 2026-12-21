#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""توقيت كلمات مقاس للكابشن — دالة مشتركة في مكتبة الاستوديو.

المشكلة (مقاسة على «حسن الظن» — ‏~/workspace/studio-work/caption-sync/
measure-before.json): توزيع مدة كل كلمة تناسبيًا بطول حروفها
يُظهر الكلمات قبل نطقها بمتوسط 3.15 ثانية (أسوأ كلمة 7.49 ثانية
مبكرة). هذه الدالة تستبدل التقدير بقياس:

1. مراسٍ صامتة: بداية الكلام ونهايته من ``lib.check.detect_silences``
   (نفس منطق سكربت البناء: بداية الكلام من نهاية صمت البداية،
   ونهايته من بداية صمت النهاية) — وبدايات العبارات سليمة
   (±0.05 ثانية) لأنها من الصوت الحقيقي.
2. طوابع مقاسة: ``transcribe_words`` من ``lib.whisper_captions``
   (faster-whisper) عبر subprocess ببايثون بيئة
   ``~/workspace/studio/.venv-whisper`` — فلا يُفترض أن
   faster-whisper مستورد في بيئة المتصل.
3. محاذاة: تطبيع الكلمات ثم ``difflib.SequenceMatcher`` بين كلمات
   النص وكلمات Whisper؛ المطابقة تأخذ طابع Whisper، وغير
   المسموعة تُستوفى خطيًا بين أقرب مرسيين مقاسين حولها.
   أول كلمة في كل عبارة (مقاطع ``…``) تأخذ زمن مرسى الصمت لا
   طابع Whisper — لأن Whisper يمطّ بداية أول كلمة بعد الصمت
   ~0.4 ثانية مبكرًا (مُثبت: «قالت» بعد فجوة 0.4 ثانية طُبعت
   عند 6.26 بينما الكلام يبدأ 6.67، أي نهاية الصمت).

ترجع ``measured_word_timings`` زوجًا ``(timings, source)`` حيث
``source`` إما ``"measured"`` أو ``"estimated-fallback"`` — فلا
يُخفى أبدًا أن التوقيت مقدَّر حين يتعذر النسخ. مخطط كل عنصر
مطابق حرفيًا لمخطط ``captions.json`` الحالي: ``{"word",
"startMs", "endMs", "pageBreakAfter"}`` (مللي ثانية، نسبة إلى
``start_offset`` بالثواني)، فيستبدل أي سكربت بناء ``word_timings``
بها بسطر واحد.

الاستبدال في سكربت بناء (مثال):
    from lib.caption_timing import measured_word_timings
    captions, timing_source = measured_word_timings(
        fast, sc["text"], t, sc.get("break_after"))
    print("timing_source:", timing_source)

الاختبارات (``tests/test_caption_timing.py``) حتمية بلا نموذج:
ترقّع ``_transcribe_words`` و``detect_silences`` و``_audio_duration``.
"""
import difflib
import json
import os
import re
import subprocess
import sys
import wave

from lib.check import detect_silences

__all__ = ["measured_word_timings", "normalize_word", "split_chunks",
           "TranscriptionError", "write_srt", "group_words_into_phrases"]

# بيئة faster-whisper: سكربتات البناء تعمل ببايثون النظام و
# faster-whisper في .venv-whisper — فيُنفَّذ النسخ عبر subprocess
# ببايثون تلك البيئة (أمر صغير يطبع JSON).
_WHISPER_VENV_DIR = ".venv-whisper"

# عتبة الصمت نفسها في سكربت البناء (-40 ديسيبل، 0.15 ثانية).
_SILENCE_NOISE_DB = -40
_SILENCE_MIN_SECONDS = 0.15

_DIACRITICS = re.compile(r"[\u064b-\u0652\u0670\u0640]")
_PUNCT = "،؛؟.!…\"'()[]{}«»"


class TranscriptionError(Exception):
    """تعذّر النسخ المقاس (لا بيئة ولا نموذج ولا ملف صوت)."""


def normalize_word(word):
    """طبّع كلمة للمحاذاة: تجريد التشكيل وعلامات الترقيم، وتوحيد
    أشكال الألف والياء والتاء المربوطة (نفس تطبيع measure.py)."""
    w = _DIACRITICS.sub("", word or "")
    w = w.strip(_PUNCT).strip()
    w = (w.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا")
          .replace("ٱ", "ا").replace("ى", "ي").replace("ؤ", "و")
          .replace("ئ", "ي").replace("ة", "ه"))
    return w


def split_chunks(text):
    """قسّم النص عند «…» وعند «...» ASCII إلى مقاطع عرض (مع إبقاء
    علامة القطع مع المقطع السابق). النقطة المفردة في نهاية جملة
    (مثل «إكرامهم.») ليست فاصلًا — الفاصل ثلاث نقاط متتالية فقط."""
    parts = []
    cur = ""
    i = 0
    while i < len(text):
        if text[i:i + 3] == "...":
            cur += "..."
            parts.append(cur.strip())
            cur = ""
            i += 3
            continue
        ch = text[i]
        cur += ch
        if ch == "…":
            parts.append(cur.strip())
            cur = ""
        i += 1
    if cur.strip():
        parts.append(cur.strip())
    return [p for p in parts if p]


# ------------------------------------------------------------------
# النسخ عبر subprocess (بيئة faster-whisper)
# ------------------------------------------------------------------
def _whisper_python():
    """مسار بايثون بيئة faster-whisper، أو None إن غابت."""
    here = os.path.dirname(os.path.abspath(__file__))
    studio = os.path.dirname(here)
    cand = os.path.join(studio, _WHISPER_VENV_DIR, "bin", "python")
    if os.path.isfile(cand) and os.access(cand, os.X_OK):
        return cand
    return None


_RUNNER_CODE = (
    "import json, sys\n"
    "sys.path.insert(0, {studio!r})\n"
    "from lib.whisper_captions import transcribe_words\n"
    "words, text = transcribe_words(sys.argv[1], model=sys.argv[2])\n"
    "print(json.dumps({{'words': words, 'text': text}}, "
    "ensure_ascii=False))\n"
)


def _transcribe_words(wav_path, model="small"):
    """شغّل ``transcribe_words`` في بيئة faster-whisper وارجع
    ``(words, text)`` — الكلمات قواميس ``{"w", "start", "end"}``
    بالثواني. يرفع ``TranscriptionError`` عند أي تعذر (لا بيئة،
    لا نموذج، ملف صوت غير صالح).

    هذا هو موضع الترقيع في الاختبارات: رقّع
    ``lib.caption_timing._transcribe_words`` بستب يرجع طوابع
    ثابتة بدل تنزيل نموذج أو قراءة صوت حقيقي.
    """
    py = _whisper_python()
    if py is None:
        raise TranscriptionError(
            "بيئة faster-whisper غير موجودة: %s/bin/python"
            % _WHISPER_VENV_DIR)
    here = os.path.dirname(os.path.abspath(__file__))
    studio = os.path.dirname(here)
    code = _RUNNER_CODE.format(studio=studio)
    try:
        proc = subprocess.run(
            [py, "-c", code, wav_path, model],
            capture_output=True, text=True, errors="replace", timeout=600)
    except (OSError, subprocess.SubprocessError) as exc:
        raise TranscriptionError("تعذّر تشغيل نسخ faster-whisper: %s"
                                 % exc)
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout or "").strip()[-500:]
        raise TranscriptionError("نسخ faster-whisper فشل: %s" % detail)
    try:
        data = json.loads(proc.stdout)
        words = data["words"]
        text = data.get("text", "")
    except (ValueError, KeyError, TypeError, AttributeError):
        raise TranscriptionError(
            "مخرجات النسخ ليست JSON صالحًا: %r" % proc.stdout[:200])
    return words, text


# ------------------------------------------------------------------
# المراسي الصامتة
# ------------------------------------------------------------------
def _audio_duration(wav_path):
    """مدة الصوت بالثواني: ffprobe أولًا، ثم رأس wav (stdlib)."""
    try:
        proc = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries",
             "format=duration", "-of", "csv=p=0", wav_path],
            capture_output=True, text=True, errors="replace", timeout=30)
        if proc.returncode == 0 and proc.stdout.strip():
            return float(proc.stdout.strip())
    except (OSError, ValueError, subprocess.SubprocessError):
        pass
    with wave.open(wav_path, "rb") as w:
        return w.getnframes() / float(w.getframerate())


def _speech_bounds(wav_path):
    """مدى الكلام من فواصل الصمت (نفس منطق سكربت البناء).

    يرجع ``(start0, endN, inner, duration)``: بداية الكلام من
    نهاية صمت البداية، ونهايته من بداية صمت النهاية، و``inner``
    فواصل الصمت الداخلية ``[(start, end)]``. عند تعذر كشف
    الصمت (لا ffmpeg مثلًا) يُحذَّر ويُستخدم المدى كله.
    """
    duration = _audio_duration(wav_path)
    try:
        sil = detect_silences(wav_path, noise_db=_SILENCE_NOISE_DB,
                              min_seconds=_SILENCE_MIN_SECONDS)
    except Exception as exc:  # noqa: BLE001 — أي عطل = بلا مراسٍ
        print("تحذير caption_timing: تعذّر كشف الصمت (%s) — "
              "مدى الكلام هو الملف كله." % exc, file=sys.stderr)
        sil = []
    start0 = 0.0
    if sil and sil[0][0] <= 0.05 and sil[0][1] is not None:
        start0 = sil[0][1]
    endN = duration
    if sil and sil[-1][1] is None:
        endN = sil[-1][0]
    elif sil and sil[-1][0] > duration - 0.3 and sil[-1][1] is not None:
        endN = sil[-1][0]
    inner = [(s, e) for (s, e, _d) in sil
             if e is not None and s > 0.05 and e < duration - 0.05]
    return start0, endN, inner, duration


def _segments(start0, endN, inner):
    """مقاطع الكلام من فواصل الصمت الداخلية (نفس سكربت البناء):
    الحد بين مقطعين منتصف فاصل الصمت."""
    bounds = [start0]
    for (s, e) in sorted(inner):
        bounds.append((s + e) / 2.0)
    bounds.append(endN)
    return [(bounds[j], bounds[j + 1])
            for j in range(len(bounds) - 1)]


# ------------------------------------------------------------------
# التقدير التناسبي (الاحتياط — نفس منطق سكربت البناء)
# ------------------------------------------------------------------
def _timed_entry(word, start_s, end_s, start_offset):
    return {"word": word,
            "startMs": int(round((start_offset + start_s) * 1000)),
            "endMs": int(round((start_offset + end_s) * 1000)),
            "pageBreakAfter": False}


def _mark_breaks(timed, text, break_after=None):
    """``pageBreakAfter=True`` على آخر كلمة في كل عبارة (مقاطع
    ``…``)، وفاصل إضافي بعد كلمة ``break_after`` إن أعطيت
    (أول مطابقة، وليست الكلمة الأخيرة — نفس سكربت البناء)."""
    pos = 0
    for ch in split_chunks(text):
        pos += len(ch.split())
        if 0 < pos <= len(timed):
            timed[pos - 1]["pageBreakAfter"] = True
    if timed:
        timed[-1]["pageBreakAfter"] = True
    if break_after:
        for w in timed[:-1]:
            if w["word"] == break_after:
                w["pageBreakAfter"] = True
                break


def _proportional_word_timings(text, start_offset, start0, endN,
                               break_after=None, segments=None):
    """التقدير التناسبي الحالي (الاحتياط عند تعذر النسخ):
    مدة كل كلمة تناسبيًا مع طول حروفها على مدى الكلام كله،
    أو على مقطعها إن تساوى عدد المقاطع مع عدد مقاطع الكلام
    (نفس فرعي سكربت البناء حرفيًا)."""
    chunks = split_chunks(text)
    words = text.split()
    timed = []
    if segments and len(chunks) == len(segments) and len(chunks) > 1:
        for ci, ch in enumerate(chunks):
            cw = ch.split()
            s, e = segments[ci]
            span = e - s
            total = sum(len(w) for w in cw)
            t = s
            for w in cw:
                wdur = span * len(w) / total if total else 0.0
                timed.append(_timed_entry(w, t, t + wdur, start_offset))
                t += wdur
            timed[-1]["endMs"] = int(round((start_offset + e) * 1000))
    else:
        span = endN - start0
        total = sum(len(w) for w in words)
        t = start0
        for w in words:
            wdur = span * len(w) / total if total else 0.0
            timed.append(_timed_entry(w, t, t + wdur, start_offset))
            t += wdur
        if timed:
            timed[-1]["endMs"] = int(round((start_offset + endN) * 1000))
    _mark_breaks(timed, text, break_after)
    return timed


# ------------------------------------------------------------------
# المحاذاة والاستيفاء
# ------------------------------------------------------------------
def _align_words(script_words, heard_words):
    """``difflib.SequenceMatcher`` بين كلمات النص (مطبّعة) وكلمات
    Whisper (مطبّعة)؛ يرجع ``{script_idx: whisper_idx}`` للمطابقات.
    كلمات Whisper الزائدة تُتجاهل. كلمة تطبيعها فارغ (ترقيم فقط)
    لا تطابق شيئًا أبدًا."""
    a = [normalize_word(w) for w in script_words]
    b = [normalize_word(w.get("w", "")) for w in heard_words]
    a = [x if x else "\x00a%d" % i for i, x in enumerate(a)]
    b = [x if x else "\x00b%d" % j for j, x in enumerate(b)]
    sm = difflib.SequenceMatcher(a=a, b=b, autojunk=False)
    matched = {}
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            for k in range(i2 - i1):
                matched[i1 + k] = j1 + k
    return matched


def _silence_containing(t, inner):
    """فاصل الصمت الذي تقع بداخله لحظة ``t``، أو None."""
    for (s, e) in inner:
        if s <= t < e:
            return (s, e)
    return None


def _phrase_first_indices(text):
    """مؤشرات أول كلمة في كل عبارة (مقاطع ``…``)."""
    idxs = set()
    pos = 0
    for ch in split_chunks(text):
        idxs.add(pos)
        pos += len(ch.split())
    return idxs


def _nearest_end_before(i, ends, start0):
    """نهاية أقرب كلمة مقاسة قبل المؤشر ``i``، أو start0."""
    prev = [j for j in ends if j < i]
    return ends[max(prev)] if prev else start0


def _nearest_start_after(i, starts, endN):
    """بداية أقرب كلمة مقاسة بعد المؤشر ``i``، أو endN."""
    nxt = [j for j in starts if j > i]
    return starts[min(nxt)] if nxt else endN


def _phrase_anchor_matched(whisper_start, prev_end, inner):
    """مرسى صمت لأول كلمة في عبارة سمعها Whisper: نهاية آخر
    فاصل صمت يبدأ بعد نهاية الكلمة السابقة وينتهي عند بداية
    هذه الكلمة أو بعدها بقليل (Whisper يمطّ البداية داخل
    الصمت ~0.4 ثانية). بلا فاصل مناسب يبقى طابع Whisper."""
    cands = [e for (s, e) in inner
             if s >= prev_end - 0.15 and e > prev_end
             and s <= whisper_start + 0.02
             and e <= whisper_start + 1.0]
    return max(cands) if cands else whisper_start


def _phrase_anchor_unmatched(prev_end, next_start, inner):
    """مرسى صمت لأول كلمة في عبارة لم يسمعها Whisper: نهاية
    أول فاصل صمت بعد الكلمة السابقة وقبل الكلمة المقاسة
    التالية. بلا فاصل مناسب يرجع None (تُستوفى بالاستيفاء)."""
    for (s, e) in sorted(inner):
        if s >= prev_end - 0.15 and e > prev_end \
                and e <= next_start + 0.02:
            return e
    return None


def _interpolate(known, n, lo, hi):
    """استيفاء خطي بالفهرس للقيم المجهولة بين أقرب مرسيين
    مقاسين حولها؛ والمرسيان الافتراضيان ``(-1, lo)`` و``(n, hi)``
    يثبّتان الطرفين (start0 / endN)."""
    pts = sorted(known.items())
    pts = [(-1, lo)] + pts + [(n, hi)]
    out = dict(known)
    for i in range(n):
        if i in out:
            continue
        prev_i, prev_v = max(p for p in pts if p[0] < i)
        next_i, next_v = min(p for p in pts if p[0] > i)
        frac = (i - prev_i) / float(next_i - prev_i)
        out[i] = prev_v + frac * (next_v - prev_v)
    return out


def _align_and_time(words, text, heard, start0, endN, inner,
                    start_offset):
    """محاذاة + استيفاء + مراسي → قائمة توقيتات (ثوانٍ محلية
    قبل إضافة start_offset)."""
    n = len(words)
    matched = _align_words(words, heard)
    starts = {}
    ends = {}
    for i, j in matched.items():
        hw = heard[j]
        s = min(max(float(hw["start"]), start0), endN)
        e = min(max(float(hw["end"]), start0), endN)
        if e < s:
            e = s
        starts[i] = s
        ends[i] = e
    # بداية كلمة داخل صمت مستحيلة — Whisper مطّها داخل الفاصل،
    # فتُعاد إلى نهاية الصمت (ينطبق على أي كلمة، لا أول العبارة فقط).
    for i in list(starts):
        hit = _silence_containing(starts[i], inner)
        if hit is not None:
            starts[i] = hit[1]
            if ends[i] < starts[i]:
                ends[i] = starts[i]
    # أول كلمة في كل عبارة تأخذ زمن مرسى الصمت لا طابع Whisper.
    for i in sorted(_phrase_first_indices(text)):
        if i == 0:
            starts[i] = start0
            if i in ends and ends[i] < starts[i]:
                ends[i] = starts[i]
            continue
        prev_end = _nearest_end_before(i, ends, start0)
        if i in starts:
            starts[i] = _phrase_anchor_matched(starts[i], prev_end,
                                               inner)
            if ends[i] < starts[i]:
                ends[i] = starts[i]
        else:
            next_start = _nearest_start_after(i, starts, endN)
            anchor = _phrase_anchor_unmatched(prev_end, next_start,
                                              inner)
            if anchor is not None:
                starts[i] = anchor
    starts = _interpolate(starts, n, start0, endN)
    ends = _interpolate(ends, n, start0, endN)
    # رتابة غير متناقصة، وقصّ داخل [start0, endN]، وآخر كلمة
    # تنتهي عند endN تمامًا.
    timed = []
    prev_end = start0
    for i, w in enumerate(words):
        s = min(max(starts[i], prev_end), endN)
        e = min(max(ends[i], s), endN)
        timed.append(_timed_entry(w, s, e, start_offset))
        prev_end = e
    if timed:
        timed[-1]["endMs"] = int(round((start_offset + endN) * 1000))
    return timed


# ------------------------------------------------------------------
# تصدير SRT (ai-shorts §6.13)
# ------------------------------------------------------------------
def _srt_timestamp(ms):
    """مللي ثانية → طابع SRT (HH:MM:SS,mmm)."""
    ms = int(round(ms))
    if ms < 0:
        ms = 0
    h, rem = divmod(ms, 3600000)
    m, rem = divmod(rem, 60000)
    s, ms = divmod(rem, 1000)
    return "%02d:%02d:%02d,%03d" % (h, m, s, ms)


def write_srt(captions_json_path, srt_path):
    """اقرأ `captions.json` واكتب ملف `.srt` بنفس الاسم.

    كل عبارة (كلمات حتى `pageBreakAfter`) تصبح إشارة SRT
    واحدة: رقم، ثم `start --> end` بطوابع SRT، ثم نص العبارة
    (الكلمات مفصولة بمسافات). ملف كتابة فارغ يكتب ملف SRT
    فارغًا؛ وبنية تالفة ترفع ValueError عربيًا. يرجع
    `srt_path` نفسه (المسار الممرَّر، لا المشتق) — عامل النشر
    يستدعيها من مسار الريندر ويسمّي ملف الإخراج.

    التزم بهذا الاسم والتوقيع بالضبط — واجهة متفق عليها مع
    عامل النشر (يستدعيها من مسار النشر؛ لا تعديل هنا).
    """
    try:
        with open(captions_json_path, encoding="utf-8") as f:
            words = json.load(f)
    except (ValueError, OSError) as exc:
        raise ValueError("ملف الكتابة تالف أو لا يُقرأ (%s): %s"
                         % (captions_json_path, exc))
    if not isinstance(words, list):
        raise ValueError(
            "بنية ملف الكتابة غير متوقعة (ليست قائمة): %s"
            % captions_json_path)
    for w in words:
        if (not isinstance(w, dict)
                or not all(k in w for k in ("word", "startMs",
                                            "endMs"))):
            raise ValueError(
                "كلمة ناقصة الحقول في ملف الكتابة: %s"
                % captions_json_path)
    phrases, cur = [], []
    for w in words:
        cur.append(w)
        if w.get("pageBreakAfter"):
            phrases.append(cur)
            cur = []
    if cur:
        phrases.append(cur)
    lines = []
    for i, p in enumerate(phrases, 1):
        lines.append(str(i))
        lines.append("%s --> %s" % (_srt_timestamp(p[0]["startMs"]),
                                    _srt_timestamp(p[-1]["endMs"])))
        lines.append(" ".join(w["word"] for w in p))
        lines.append("")
    with open(srt_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    return srt_path


# ------------------------------------------------------------------
# تجميع الكلمات المقاسة في عبارات دلالية قصيرة (س5)
# ------------------------------------------------------------------
# قاعدة نهاية العبارة — نسخة مطابقة لقاعدة فحص الكابشن
# الموجودة في الاستوديو (`lib.caption_check._CHUNK_FUNCTION_WORDS`
# و`_ends_with_mudaf` و`_CHUNK_BREAK_PUNCT`): لا تنتهي عبارة
# بكلمة وظيفية (حرف جر أو «أنْ/ما» أو نحوها) ولا بمضاف بلا
# مضاف إليه (نص مشكّل فقط). النقل نسخة لا استيراد: `caption_check`
# يستورد `caption_timing` فالاستيراد العكسي دائري.
# القائمة مطبّعة (أ/إ/آ→ا، ة→ه) لتطابق مخرجات `normalize_word`.
_PHRASE_FUNCTION_WORDS = frozenset([
    "في", "من", "علي", "الي", "عن", "مع", "او", "ثم", "ان",
    "لا", "ما", "كل", "هل", "بل", "قد", "لم", "لن", "بين",
    "حتي", "منذ", "لدي", "غير", "سوي", "الا", "اذا", "لو",
    "كي",
])
_PHRASE_BREAK_PUNCT = "،؛؟.!…"


def _phrase_word_span(entry):
    """(بداية، نهاية) كلمة بالثواني من قاموس توقيت.

    يقبل ``{"start", "end"}`` بالثواني (كما في وصف التقرير)
    أو ``{"startMs", "endMs"}`` بالمللي ثانية (كما يرجع
    ``measured_word_timings`` فعلًا). يرفع ValueError عند
    غياب الحقلين أو قيمة غير رقمية.
    """
    if "start" in entry and "end" in entry:
        s, e = entry["start"], entry["end"]
        scale = 1.0
    elif "startMs" in entry and "endMs" in entry:
        s, e = entry["startMs"], entry["endMs"]
        scale = 0.001
    else:
        raise ValueError(
            "كلمة بلا توقيت (تحتاج start/end أو startMs/endMs): "
            "%r" % (entry,))
    if isinstance(s, bool) or isinstance(e, bool) \
            or type(s) not in (int, float) \
            or type(e) not in (int, float):
        raise ValueError(
            "توقيت غير رقمي للكلمة «%s»: %r–%r"
            % (entry.get("word"), s, e))
    return float(s) * scale, float(e) * scale


def _ends_with_function_word(word):
    """هل تنتهي الكلمة (بعد تجريد الترقيم) بكلمة وظيفية؟"""
    last = (word or "").strip(_PHRASE_BREAK_PUNCT).strip()
    return normalize_word(last) in _PHRASE_FUNCTION_WORDS


def _ends_with_mudaf_phrase(words, next_word):
    """هل تنتهي العبارة بمضاف بلا مضاف إليه؟ (نص مشكّل فقط):
    آخر كلمة بضمة/تنوين ضم (ُ/ٌ) والتالية بكسر/تنوين كسر
    (ِ/ٍ) — نفس قاعدة `caption_check._ends_with_mudaf`."""
    if not words or not next_word:
        return False
    last = words[-1]
    return (last.endswith("ُ") or last.endswith("ٌ")) and (
        next_word.endswith("ِ") or next_word.endswith("ٍ"))


def group_words_into_phrases(timed_words, min_seconds=1.2,
                             max_seconds=2.2):
    """جمّع توقيتات كلمات مقاسة في عبارات دلالية قصيرة.

    ``timed_words``: قائمة قواميس ``{"word", "start", "end"}``
    بالثواني (أو ``{"word", "startMs", "endMs"}`` بالمللي
    ثانية كما يرجع ``measured_word_timings``). ``min_seconds``
    / ``max_seconds`` (افتراضيًا 1.2–2.2ث للعبارة — تقرير
    المسح §3 بند 5).

    التقسيم برمجة ديناميكية توازن العبارات: تكلفة كل عبارة
    صفر داخل [min, max]، وعقوبة شديدة على الخروج عن المدى
    (قصيرة أو طويلة)، وعقوبة على انتهاء العبارة بكلمة وظيفية
    (حرف جر أو «أنْ/ما») أو بمضاف بلا مضاف إليه — فتُتجنَّب
    النهايات السيئة «حيث أمكن» لا دائمًا (قد تفرضها التوقيتات
    نفسها)، ومكافأة صغيرة على الكسر عند ترقيم نهاية عبارة.
    كلمة واحدة أطول من ``max_seconds`` تبقى عبارة واحدة مع
    ``oversize=True`` (موثّقة، لا فشل) — لا عبارة تتجاوز الحد
    بكلمات متعددة أبدًا.

    يرجع قائمة قواميس ``{"words" (التوقيتات الأصلية)، "text"،
    "start"، "end"، "duration"، "oversize"}``. مدخل فارغ أو
    توقيتات غير مرتبة/سالبة أو نهاية قبل البداية أو قيمة غير
    رقمية أو ``min``/``max`` غير صالحين ← ValueError.
    """
    try:
        min_s = float(min_seconds)
        max_s = float(max_seconds)
    except (TypeError, ValueError):
        raise ValueError("حدّا مدة العبارة غير صالحين: %r / %r"
                         % (min_seconds, max_seconds))
    if min_s <= 0 or max_s < min_s:
        raise ValueError(
            "حدّا مدة العبارة غير صالحين: min=%.3f وmax=%.3f — "
            "يجب أن يكون 0 < min ≤ max" % (min_s, max_s))
    if not isinstance(timed_words, (list, tuple)) \
            or not timed_words:
        raise ValueError(
            "قائمة توقيتات الكلمات فارغة — لا عبارات بلا كلمات")
    words = []
    for idx, entry in enumerate(timed_words):
        if not isinstance(entry, dict):
            raise ValueError(
                "عنصر التوقيت %d ليس قاموسًا: %r" % (idx, entry))
        if "word" not in entry:
            raise ValueError(
                "كلمة بلا حقل word عند المؤشر %d: %r" % (idx, entry))
        start, end = _phrase_word_span(entry)
        words.append({"word": entry["word"], "start": start,
                      "end": end, "raw": entry})
    prev_start = None
    for w in words:
        if w["start"] < 0 or w["end"] < 0:
            raise ValueError(
                "توقيت سالب عند الكلمة «%s»: %.3f–%.3f"
                % (w["word"], w["start"], w["end"]))
        if w["end"] < w["start"]:
            raise ValueError(
                "نهاية قبل البداية عند الكلمة «%s»: %.3f–%.3f"
                % (w["word"], w["start"], w["end"]))
        if prev_start is not None and w["start"] < prev_start:
            raise ValueError(
                "توقيتات غير مرتبة عند الكلمة «%s» (بداية %.3f "
                "قبل %.3f)" % (w["word"], w["start"], prev_start))
        prev_start = w["start"]
    n = len(words)

    def phrase_cost(j, i):
        """تكلفة عبارة الكلمات [j:i] (ومدتها)."""
        # تقريب للمللي ثانية: التوقيتات مليّة أصلًا، وبدونه
        # 2.8−1.6 = 1.1999999999999997 < 1.2 فيعاقَب خطأً.
        dur = round(words[i - 1]["end"] - words[j]["start"], 3)
        cost = 0.1  # أساس كل عبارة — تفضيل عبارات أقل.
        if dur < min_s:
            cost += 5.0 + 10.0 * (min_s - dur)
        elif dur > max_s:
            if i - j == 1:
                # كلمة واحدة أطول من الحد: مسموحة، تُعلَّم
                # oversize (عقوبة مخففة لا مانعة).
                cost += 2.0 + 10.0 * (dur - max_s)
            else:
                cost += 5.0 + 10.0 * (dur - max_s)
        last = words[i - 1]["word"]
        if _ends_with_function_word(last):
            cost += 3.0
        elif i < n and _ends_with_mudaf_phrase(
                [last], words[i]["word"]):
            cost += 3.0
        if last and last[-1] in _PHRASE_BREAK_PUNCT:
            cost -= 0.5
        return cost, dur

    inf = float("inf")
    best = [inf] * (n + 1)
    best[0] = 0.0
    prev = [None] * (n + 1)
    for i in range(1, n + 1):
        for j in range(i):
            if best[j] == inf:
                continue
            total = best[j] + phrase_cost(j, i)[0]
            if total < best[i] - 1e-9:
                best[i] = total
                prev[i] = j
    bounds = []
    i = n
    while i > 0:
        j = prev[i]
        bounds.append((j, i))
        i = j
    bounds.reverse()
    phrases = []
    for (j, i) in bounds:
        ws = words[j:i]
        start = ws[0]["start"]
        end = ws[-1]["end"]
        dur = end - start
        phrases.append({
            "words": [w["raw"] for w in ws],
            "text": " ".join(str(w["word"]) for w in ws),
            "start": start, "end": end,
            "duration": round(dur, 3),
            "oversize": bool(len(ws) == 1 and dur > max_s),
        })
    return phrases


# ------------------------------------------------------------------
# الدالة العامة
# ------------------------------------------------------------------
def measured_word_timings(wav_path, text, start_offset=0.0,
                          break_after=None, model="small"):
    """توقيت كلمات مقاس من الصوت لنص منطوق.

    ``wav_path`` ملف الصوت، ``text`` النص المنطوق،
    ``start_offset`` إزاحة البداية بالثواني (تُضاف لكل الأزمنة)،
    ``break_after`` كلمة يُضاف بعدها فاصل عرض، ``model`` موديل
    faster-whisper (الافتراضي ``"small"``).

    يرجع ``(timings, source)``: قائمة قواميس ``{"word",
    "startMs", "endMs", "pageBreakAfter"}`` بنفس مخطط
    ``captions.json`` الحالي، و``source`` إما ``"measured"``
    أو ``"estimated-fallback"``. عند تعذر النسخ (لا بيئة
    faster-whisper، لا نموذج، فشل النسخ) يرجع التقدير
    التناسبي الحالي مع تحذير مطبوع واضح — ولا يُخفى أبدًا أن
    التوقيت مقدَّر. ملف صوت غير مقروء أصلًا (لا مدة ولا صمت)
    يرفع الاستثناء لا الاحتياط — فلا توقيت بلا صوت.
    """
    words = text.split()
    if not words:
        return [], "measured"
    start0, endN, inner, _duration = _speech_bounds(wav_path)
    segments = _segments(start0, endN, inner)
    try:
        heard, _heard_text = _transcribe_words(wav_path, model)
    except Exception as exc:  # noqa: BLE001 — أي تعذر نسخ = احتياط
        print("تحذير caption_timing: تعذّر النسخ المقاس (%s) — "
              "رجوع للتقدير التناسبي؛ التوقيت مقدَّر لا مقاس."
              % exc, file=sys.stderr)
        return _proportional_word_timings(
            text, start_offset, start0, endN, break_after,
            segments), "estimated-fallback"
    timed = _align_and_time(words, text, heard, start0, endN, inner,
                            start_offset)
    _mark_breaks(timed, text, break_after)
    return timed, "measured"
