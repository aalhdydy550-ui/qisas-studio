#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""سرد طويل مقسّم بصوت Piper (الراوي الرجل) — نص طويل إلى WAV واحد.

Piper يقرأ نصًا كاملًا دفعة واحدة، فالنصوص الطويلة (دقائق) تُقسَّم
إلى جمل، وتُركَّب كل جملة على حدة، ثم تُدمج بفواصل صمت قصيرة بين
الجمل (وقفات درامية، مثل أسلوب المشروع). كل جملة يعرف زمن بدايتها
ونهايتها بدقة بعد الدمج، فتُبنى عليها الكتابة المتزامنة مع الكلام.

الصوت ثابت دائمًا: الراوي الرجل ar_JO-kareem-medium
(الموديل ~/workspace/tts-models/ar_JO-kareem-medium.onnx،
الثنائي ~/.local/bin/piper). لا يُستخدم أي صوت آخر هنا —
إلا بصوت ثانٍ اختياري (voice="gtts") عبر lib/gtts_voice.py،
أو (voice="supertonic-M1") عبر lib/supertonic_voice.py —
ولا يبدّل الافتراضي أبدًا (Piper دائمًا).

الراوي الإنجليزي (خيار صريح لا افتراضي): `lang="en"` يختار
موديل Piper الإنجليزي الرجالي en_US-ryan-medium عبر
`lib.i18n.resolve_voice_model` — والعربي يبقى الافتراضي
حرفيًا كما اليوم. تنبيه ترخيص: ترخيص ryan هو
CC BY-NC-SA 4.0 (غير تجاري — للاستخدام الشخصي/التجريبي
فقط، ولا يُشحن للعملاء التجاريين)؛ انظر `docs/voices.md`
للتفصيل ومصدر البطاقة.
"""
import math
import os
import re
import shutil
import subprocess
import tempfile

from . import gtts_voice
from . import omar_voice
from . import i18n
from . import supertonic_voice
from .arabic_text import spoken_form

PIPER_BIN = os.path.expanduser("~/.local/bin/piper")
PIPER_MODEL = os.path.expanduser(
    "~/workspace/tts-models/ar_JO-kareem-medium.onnx")

# أقصى حروف في مقطع Piper واحد قبل تقسيم الجملة الطويلة.
MAX_CHUNK_CHARS = 300
# فاصل الصمت بين الجمل بالثواني (وقفة درامية عند الفواصل).
DEFAULT_GAP_SECONDS = 0.35


class LongNarrationError(Exception):
    """خطأ في توليد السرد الطويل (رسالته عربية)."""


def _finite_number(value, name, low, high):
    """عدد حقيقي محدود داخل [low, high] أو خطأ عربي صريح.

    bool ليس عددًا هنا (True كان يمر gap=1.0/atempo=1.0
    صامتًا)، وNaN كان يتجاوز مقارنات المدى فينتج أزمنة
    كابشن NaN، والنص/None كانا يرفعان TypeError خامًا."""
    if isinstance(value, bool) or type(value) not in (int, float):
        raise LongNarrationError(
            "%s يجب أن يكون عددًا بين %s و%s (وصل: %r)"
            % (name, low, high, value))
    value = float(value)
    if not math.isfinite(value) or not low <= value <= high:
        raise LongNarrationError(
            "%s يجب أن يكون عددًا بين %s و%s (وصل: %s)"
            % (name, low, high, value))
    return value


def _run(cmd, what, timeout=300):
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, errors="replace",
                              timeout=timeout)
    except FileNotFoundError:
        raise LongNarrationError(
            "%s: الأمر غير موجود: %s" % (what, cmd[0]))
    except subprocess.TimeoutExpired:
        raise LongNarrationError(
            "%s: انتهت المهلة (%d ثانية)" % (what, timeout))
    if proc.returncode != 0:
        raise LongNarrationError(
            "%s فشل (رمز الخروج %d): %s"
            % (what, proc.returncode,
               (proc.stderr or proc.stdout or "").strip()[-500:]))
    return proc


def probe_duration(path):
    """مدة ملف صوتي بالثواني عبر ffprobe."""
    # إصلاح اختبار اختراق 2026-11-22 (L2): مسار نسبي يبدأ
    # بشرطة كان يُفسَّر كخيار من ffprobe — المسار المطلق كما في
    # check.py.
    path = os.path.abspath(os.path.expanduser(path))
    out = _run(["ffprobe", "-v", "error", "-show_entries",
                "format=duration", "-of",
                "default=noprint_wrappers=1:nokey=1", path],
               "قراءة مدة الصوت")
    try:
        duration = float(out.stdout.strip())
    except ValueError:
        raise LongNarrationError("تعذر قراءة مدة الصوت: %s" % path)
    # ffprobe قد يطبع nan/inf/قيمة سالبة لملف تالف — مدة غير
    # محدودة/موجبة تسمم أزمنة الكابشن كلها بصمت.
    if not math.isfinite(duration) or duration <= 0:
        raise LongNarrationError(
            "مدة الصوت غير صالحة (%s): %s" % (duration, path))
    return duration


# اختصارات إنجليزية تنتهي بنقطة لا تنهي جملة (Mr. / Dr. / U.S. …).
# تُحمى نقطتها ببديل قبل التقسيم ثم تُستعاد — بلا أثر على العربي
# (لا اختصارات لاتينية فيه عادةً).
_EN_ABBREV_RE = re.compile(
    r"\b(?:Mr|Mrs|Ms|Dr|St|Sr|Jr|Prof|Gen|Capt|Lt|Sgt|Col|Mt|No|vs|etc"
    r"|e\.g|i\.e)\.|(?:[A-Z]\.){2,}")
_ABBREV_DOT = "\u0001"
# نهاية جملة: علامة ترقيم (واحدة أو أكثر) مع علامة اقتباس
# لاحقة اختيارية، يليها فراغ أو نهاية النص. تشمل «?» اللاتينية
# (كان التقسيم القديم يعرف «؟» العربية فقط — فكان السؤال
# الإنجليزي يندمج مع ما بعده).
_SENTENCE_END_RE = re.compile(r"[.!?؟…]+[\"'”’]?(?=\s|$)")

# فواصل تُقسَّم عندها الجملة الطويلة: عربية (، ؛) أو لاتينية (, ;).
_CHUNK_SPLIT_RE = re.compile(r"(?<=[،؛,;])\s+")


def _protect_abbreviations(line):
    """استبدل نقطة الاختصار الإنجليزي ببديل لا يطابق نهاية الجملة."""
    return _EN_ABBREV_RE.sub(
        lambda m: m.group(0).replace(".", _ABBREV_DOT), line)


def _split_sentence_line(line):
    """قسّم سطرًا واحدًا (بلا أسطر جديدة) إلى جمل عند علامة الترقيم."""
    protected = _protect_abbreviations(line)
    sentences = []
    start = 0
    for m in _SENTENCE_END_RE.finditer(protected):
        end = m.end()
        piece = protected[start:end].strip()
        if piece:
            sentences.append(piece)
        start = end
        while start < len(protected) and protected[start] in " \t\r":
            start += 1
    tail = protected[start:].strip()
    if tail:
        sentences.append(tail)
    return [s.replace(_ABBREV_DOT, ".") for s in sentences if s]


def split_sentences(text):
    """قسّم نصًا (عربيًا أو إنجليزيًا) إلى جمل عند (. ! ? ؟ …) أو سطر جديد.

    علامة الترقيم تبقى ملتصقة بجملتها (ومعها علامة الاقتباس
    اللاحقة إن وُجدت). الجمل الفارغة تُحذف. الاختصارات
    الإنجليزية (Mr. / Dr. / U.S. / e.g. …) لا تقطع الجملة،
    والأرقام العشرية ($20,000 أو 3.5) لا تُقسَّم لأن الفاصلة
    بلا فراغ بعدها والنقطة بلا فراغ بعدها لا تنهيان جملة.
    قيد معروف: اختصار يقع في نهاية الجملة نفسها (مثل «…in
    the U.S.» في آخرها) قد يدمجها مع الجملة التالية في مقطع
    واحد — غير ضار للسرد (Piper يقرأها متصلة كما هي).
    """
    if text is None:
        return []
    if not isinstance(text, str):
        raise LongNarrationError(
            "نص السرد يجب أن يكون نصًا (وصل: %s)"
            % type(text).__name__)
    if not text:
        return []
    sentences = []
    for line in text.strip().split("\n"):
        if line.strip():
            sentences.extend(_split_sentence_line(line.strip()))
    return sentences


def split_chunks(text, max_chars=MAX_CHUNK_CHARS, merge=False):
    """قسّم نصًا طويلًا إلى مقاطع Piper (جملة لكل مقطع غالبًا).

    الجملة الأطول من max_chars تُقسَّم عند «،» أو «؛» أو «,» أو
    «;»، وإن بقيت طويلة تُقسَّم عند حدود الكلمات. لا يُقطع نص في
    منتصف كلمة أبدًا.
    """
    if (isinstance(max_chars, bool)
            or not isinstance(max_chars, int) or max_chars < 1):
        raise LongNarrationError(
            "أقصى حروف المقطع يجب أن يكون عددًا صحيحًا موجبًا "
            "(وصل: %r)" % (max_chars,))
    chunks = []
    sentences = split_sentences(text)
    if merge:
        # صوت عمر: مقاطع أطول في توليد واحد تمنع تغيّر الهوية
        # بين جملة وجملة (حكم المستخدم 2026-12-17).
        merged, cur = [], ""
        for sentence in sentences:
            trial = (cur + " " + sentence).strip()
            if len(trial) <= max_chars or not cur:
                cur = trial
            else:
                merged.append(cur)
                cur = sentence
        if cur:
            merged.append(cur)
        sentences = merged
    for sentence in sentences:
        if len(sentence) <= max_chars:
            chunks.append(sentence)
            continue
        # جرّب التقسيم عند الفواصل الداخلية أولًا
        pieces = _CHUNK_SPLIT_RE.split(sentence)
        for piece in pieces:
            if len(piece) <= max_chars:
                chunks.append(piece)
                continue
            # تقسيم قسري عند حدود الكلمات
            words = piece.split()
            cur = ""
            for w in words:
                trial = (cur + " " + w).strip()
                if len(trial) <= max_chars or not cur:
                    cur = trial
                else:
                    chunks.append(cur)
                    cur = w
            if cur:
                chunks.append(cur)
    return chunks


def _resample_to_22050_mono(wav_path):
    """وحّد معدل عينة ملف WAV إلى 22050 هرتز أحادي (معدل Piper).

    مخرج Supertonic 44100 هرتز؛ و`concatenate_with_gaps` يأخذ
    المعدل من أول مقطع، فاختلاف المعدلات بين المقاطع يكسر
    التجميع — لذلك يُوحَّد كل مقطع Supertonic قبل الدمج.
    """
    tmp = wav_path + ".22050.wav"
    _run(["ffmpeg", "-y", "-v", "error", "-i", wav_path,
          "-ar", "22050", "-ac", "1", tmp],
         "توحيد معدل عينة الصوت")
    os.replace(tmp, wav_path)
    return wav_path


def synthesize_chunk(text, out_wav, piper_bin=PIPER_BIN,
                     model=None, timeout=120, voice="piper",
                     lang="ar"):
    """ركّب مقطعًا واحدًا بـPiper (أو gTTS أو Supertonic M1).

    يرفع LongNarrationError عند الفشل. الصوت الافتراضي Piper
    (الراوي الرجل) — gTTS وsupertonic-M1 صوتان اختياريان فقط.
    `model=None` مع `voice="piper"` يعني: الموديل يُحسم من
    `lang` عبر `i18n.resolve_voice_model` (العربي
    ar_JO-kareem-medium افتراضيًا؛ والإنجليزي
    en_US-ryan-medium عند `lang="en"`)؛ و`model` صريح يغلب
    `lang`. مخرج Supertonic يُوحَّد إلى 22050 هرتز أحادي قبل
    إرجاعه (معدل Piper) ليتسق الدمج اللاحق.
    """
    if not isinstance(text, str) or not text.strip():
        raise LongNarrationError("نص المقطع فارغ")
    if not out_wav or not isinstance(out_wav, (str, os.PathLike)):
        raise LongNarrationError(
            "مسار مخرج المقطع غير صالح: %r" % (out_wav,))
    out_wav = os.fspath(out_wav)
    timeout = _finite_number(timeout, "مهلة تركيب المقطع", 1, 3600)
    parent = os.path.dirname(os.path.abspath(out_wav))
    os.makedirs(parent, exist_ok=True)

    def _checked(path):
        # مخرج فارغ/غائب من أي محرك فشل صريح هنا، لا اكتشاف
        # غامض لاحقًا عند الدمج/قياس المدة.
        if (not path or not os.path.isfile(path)
                or os.path.getsize(path) == 0):
            raise LongNarrationError(
                "انتهى تركيب المقطع دون ملف صوت صالح: %s" % path)
        return path

    if voice == "gtts":
        try:
            return _checked(
                gtts_voice.synthesize_gtts_chunk(text, out_wav))
        except gtts_voice.GttsError as e:
            raise LongNarrationError(str(e))
    if voice == "omar":
        # الأصلي فقط (2026-12-17 «خد الاصلي بس»): نسخ التسجيل
        # نفسه بلا إعادة ترميز/معدل/مستوى، ورفض أي نص بلا
        # تسجيل أصلي مطابق — لا توليد ولا استنساخ.
        try:
            return _checked(
                omar_voice.synthesize(text, out_path=out_wav))
        except omar_voice.OmarVoiceError as e:
            raise LongNarrationError(str(e))
    if voice == "supertonic-M1":
        try:
            supertonic_voice.synthesize(text, out_path=out_wav)
        except supertonic_voice.SupertonicError as e:
            raise LongNarrationError(str(e))
        except ValueError as e:
            raise LongNarrationError(str(e))
        return _checked(_resample_to_22050_mono(out_wav))
    if voice != "piper":
        raise LongNarrationError(
            "صوت غير معروف: %s (المسموح: piper أو gtts أو "
            "supertonic-M1 أو omar)" % voice)
    if model is None:
        model = i18n.resolve_voice_model(lang=lang)[1]
    if not os.path.isfile(piper_bin):
        raise LongNarrationError("ثنائي Piper غير موجود: %s" % piper_bin)
    if not os.path.isfile(model):
        raise LongNarrationError("موديل الصوت غير موجود: %s" % model)
    try:
        proc = subprocess.run(
            [piper_bin, "--model", model, "--output_file", out_wav],
            input=text, capture_output=True, text=True, errors="replace", timeout=timeout)
    except FileNotFoundError:
        raise LongNarrationError("ثنائي Piper غير موجود: %s" % piper_bin)
    except subprocess.TimeoutExpired:
        raise LongNarrationError(
            "انتهت مهلة تركيب المقطع (%d ثانية): %s"
            % (timeout, text[:40]))
    if proc.returncode != 0:
        raise LongNarrationError(
            "فشل Piper (رمز الخروج %d): %s"
            % (proc.returncode,
               (proc.stderr or proc.stdout or "").strip()[-400:]))
    return _checked(out_wav)


def apply_atempo(wav_path, factor, work_dir):
    """طبّق سرعة atempo على ملف WAV (1.0 = بلا تغيير)."""
    factor = _finite_number(factor, "معامل السرعة atempo", 0.5, 2.0)
    if abs(factor - 1.0) < 1e-6:
        return wav_path
    os.makedirs(work_dir, exist_ok=True)
    out = os.path.join(work_dir, os.path.basename(wav_path) + ".atempo.wav")
    _run(["ffmpeg", "-y", "-v", "error", "-i", wav_path,
          "-filter:a", "atempo=%.3f" % factor, out],
         "تطبيق سرعة السرد")
    if not os.path.isfile(out) or os.path.getsize(out) == 0:
        raise LongNarrationError(
            "انتهى تطبيق سرعة السرد دون ملف صوت صالح: %s" % out)
    return out


def concatenate_with_gaps(wav_paths, out_wav, gap=DEFAULT_GAP_SECONDS):
    """ادمج ملفات WAV بفواصل صمت بينها. يرجع مدة الناتج بالثواني."""
    gap = _finite_number(gap, "فاصل الصمت", 0, 2.0)
    if isinstance(wav_paths, (str, os.PathLike)) or not wav_paths:
        raise LongNarrationError("لا توجد مقاطع صوتية للدمج")
    wav_paths = [os.fspath(p) for p in wav_paths]
    for p in wav_paths:
        if not os.path.isfile(p) or os.path.getsize(p) == 0:
            raise LongNarrationError(
                "مقطع صوتي للدمج غير موجود أو فارغ: %s" % p)
    if not out_wav:
        raise LongNarrationError("مسار مخرج الدمج غير صالح")
    out_wav = os.fspath(out_wav)
    os.makedirs(os.path.dirname(os.path.abspath(out_wav)),
                exist_ok=True)
    if len(wav_paths) == 1:
        if os.path.abspath(wav_paths[0]) != os.path.abspath(out_wav):
            shutil.copy2(wav_paths[0], out_wav)
        return probe_duration(out_wav)
    # معدل العينة من أول مقطع (Piper: 22050 هرتز أحادي) لصمت مطابق.
    info = _run(["ffprobe", "-v", "error", "-show_entries",
                 "stream=sample_rate,channels", "-of",
                 "default=noprint_wrappers=1", wav_paths[0]],
                "قراءة خصائص الصوت")
    props = dict(line.split("=", 1) for line in info.stdout.strip().splitlines()
                 if "=" in line)
    try:
        rate = int(props.get("sample_rate", "22050"))
        channels = int(props.get("channels", "1"))
    except ValueError:
        raise LongNarrationError(
            "خصائص صوت غير صالحة للدمج: %r" % (props,))
    if rate <= 0 or channels not in (1, 2):
        raise LongNarrationError(
            "خصائص صوت غير مدعومة للدمج: معدل %s وقنوات %s"
            % (rate, channels))
    layout = "mono" if channels == 1 else "stereo"
    cmd = ["ffmpeg", "-y", "-v", "error"]
    for p in wav_paths:
        cmd += ["-i", p]
    n_sil = len(wav_paths) - 1
    for _ in range(n_sil):
        cmd += ["-f", "lavfi", "-t", str(gap),
                "-i", "anullsrc=r=%s:cl=%s" % (rate, layout)]
    # ترتيب المدخلات: مقطع0، صمت0، مقطع1، صمت1، مقطع2...
    labels = []
    for i in range(len(wav_paths)):
        labels.append("[%d:a]" % i)
        if i < n_sil:
            labels.append("[%d:a]" % (len(wav_paths) + i))
    filt = "%sconcat=n=%d:v=0:a=1[out]" % ("".join(labels),
                                           len(labels))
    cmd += ["-filter_complex", filt, "-map", "[out]", out_wav]
    _run(cmd, "دمج مقاطع السرد", timeout=600)
    return probe_duration(out_wav)


def synthesize_long(text, out_wav, gap=DEFAULT_GAP_SECONDS, atempo=1.0,
                    piper_bin=PIPER_BIN, model=None,
                    work_dir=None, voice="piper", lang="ar"):
    """ركّب نصًا طويلًا إلى WAV واحد بفواصل صمت بين الجمل.

    voice: "piper" (افتراضي الدالة العام) أو "omar" (الراوي
    الدائم في إعداد المستخدم — الأصلي المطابق فقط، بلا بديل)
    أو "gtts" أو "supertonic-M1" (صوت ثانٍ اختياري). lang: "ar" (الافتراضي
    — الموديل ar_JO-kareem-medium حرفيًا كما كان) أو "en"
    (الموديل en_US-ryan-medium الرجالي)؛ و`lang` غير المعروفة
    ترجع إلى العربي. عند غياب `model` صريح يُحسم الموديل من
    `lang` عبر `i18n.resolve_voice_model`؛ و`model` صريح يغلب
    `lang` دائمًا. تنبيه: ترخيص en_US-ryan-medium هو
    CC BY-NC-SA 4.0 (غير تجاري — انظر `docs/voices.md`).
    مع supertonic-M1 يُتجاهل `atempo` عمدًا: سرعته المدمجة
    1.05 أصلًا بإيقاع مقاس (~113 كلمة/دقيقة — يعادل Piper عند
    atempo ‏1.25)، فتمرير atempo فوقه كان سيسرّعه بلا قياس.
    يرجع {"output": مسار WAV، "duration": المدة بالثواني،
    "chunks": [{"text": نص الجملة، "start": بداية النطق،
    "end": نهايته}]} — أزمنة الجمل بدقة بعد الدمج والسرعة.
    المنطوق للنص غير الإنجليزي هو الصيغة المنطوقة
    (``spoken_form`` — الأرقام والأوقات كلمات)؛ و"text" في
    المقاطع المرجعة يبقى النص المكتوب بالأرقام للكابشن.
    """
    if voice not in ("piper", "gtts", "supertonic-M1", "omar"):
        raise LongNarrationError(
            "صوت غير معروف: %s (المسموح: piper أو gtts أو "
            "supertonic-M1 أو omar)" % voice)
    if not isinstance(text, str) or not text.strip():
        raise LongNarrationError("نص السرد فارغ")
    if not out_wav or not isinstance(out_wav, (str, os.PathLike)):
        raise LongNarrationError(
            "مسار مخرج السرد غير صالح: %r" % (out_wav,))
    out_wav = os.fspath(out_wav)
    # تحقق عددي قبل أي تركيب: NaN كان يمر مقارنات المدى
    # فيسمم أزمنة المقاطع، وatempo الفاسد كان يُكتشف بعد
    # تركيب أول مقطع.
    gap = _finite_number(gap, "فاصل الصمت", 0, 2.0)
    if voice != "supertonic-M1":
        # عمر الأصلي يتجاهل atempo فعليًا، لكن قيمة فاسدة
        # تُرفض قبل أي تركيب بدل تمريرها بصمت.
        atempo = _finite_number(
            atempo, "معامل السرعة atempo", 0.5, 2.0)
    # عمر الراوي الدائم (2026-12-21 «خلي الصوت دائما عمر
    # محسن») ضمن حد الأصلي بس: إن وُجد تسجيله الأصلي
    # المطابق فالنص كله مقطع واحد منه كما هو؛ وإن لم يوجد
    # فلا استنساخ ولا بديل Piper — رفض صريح بمتطلب التسجيل
    # حتى يسجّل النص النهائي بصوته.
    voice_requested = voice
    fallback_reason = None
    recording_requirement = None
    if voice == "omar":
        try:
            adopted = omar_voice.resolve_adopted(text)
        except omar_voice.OmarVoiceError as e:
            raise LongNarrationError(str(e))
        if adopted["voice"] != "omar":
            raise LongNarrationError(
                "صوت عمر محسن الدائم لا يقبل بديلًا: %r"
                % (adopted,))
    chunks = ([text.strip()] if voice == "omar"
              else split_chunks(text, max_chars=MAX_CHUNK_CHARS))
    if not chunks:
        raise LongNarrationError("نص السرد فارغ بعد التقسيم")
    # الموديل من lang عند غياب model صريح (العربي افتراضيًا)؛
    # وmodel صريح يغلب lang — ويُحسم مرة واحدة قبل الحلقة.
    if voice == "piper" and model is None:
        model = i18n.resolve_voice_model(lang=lang)[1]
    # مع supertonic-M1 يُتجاهل atempo (سرعته المدمجة 1.05 أصلًا
    # بإيقاع مقاس يعادل Piper عند 1.25 — تمريره فوقها بلا قياس).
    effective_atempo = 1.0 if voice in ("supertonic-M1", "omar") else atempo
    out_dir = os.path.dirname(os.path.abspath(out_wav))
    os.makedirs(out_dir, exist_ok=True)
    tmp = work_dir or tempfile.mkdtemp(prefix="long-narr-")
    os.makedirs(tmp, exist_ok=True)
    chunk_infos = []
    # دمج ذري بجوار الهدف: فشل لا يترك WAV مقطوعًا مكان
    # ناتج سابق صالح يبدو جديدًا.
    fd, tmp_out = tempfile.mkstemp(
        prefix=".long-narr-", suffix=".wav", dir=out_dir)
    os.close(fd)
    try:
        wav_paths = []
        for i, chunk_text in enumerate(chunks):
            raw = os.path.join(tmp, "chunk%03d.wav" % i)
            # H3: Piper يقرأ الأرقام حرفيًا، فالمنطوق هو الصيغة
            # المنطوقة (say) للنص غير الإنجليزي — بينما يبقى
            # chunks[].text بالنص المكتوب (الكابشن يُبنى منه
            # فيبقى بالأرقام). بلا أرقام يرجع spoken_form النص
            # كما هو، والإنجليزي (lang="en") يمرّ دون تغيير.
            spoken = (chunk_text if lang == "en" or voice == "omar"
                      else spoken_form(chunk_text))
            synthesize_chunk(spoken, raw, piper_bin, model,
                             voice=voice, lang=lang)
            wav = apply_atempo(raw, effective_atempo, tmp)
            wav_paths.append(wav)
        total = concatenate_with_gaps(wav_paths, tmp_out, gap=gap)
        # أزمنة الجمل: تراكمية من مدد المقاطع بعد السرعة + الفواصل
        cursor = 0.0
        for i, chunk_text in enumerate(chunks):
            dur = probe_duration(wav_paths[i])
            chunk_infos.append({"text": chunk_text,
                                "start": round(cursor, 3),
                                "end": round(cursor + dur, 3)})
            cursor += dur + gap
        total = round(total, 3)
        os.replace(tmp_out, out_wav)
        tmp_out = None
    finally:
        if tmp_out and os.path.exists(tmp_out):
            os.unlink(tmp_out)
        if work_dir is None:
            shutil.rmtree(tmp, ignore_errors=True)
    return {"output": out_wav, "duration": total,
            "chunks": chunk_infos,
            "voice_requested": voice_requested,
            "voice_used": voice,
            "fallback_reason": fallback_reason,
            "recording_requirement": recording_requirement}
