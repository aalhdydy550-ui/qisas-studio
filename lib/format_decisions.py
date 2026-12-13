#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""قرارات صيغة 2026-12-13 («كلها»): بطاقة نهاية بخيارين،
موسيقى مولّدة محليًا، وبوابة موافقة قبل التوليد المدفوع.

- بطاقة النهاية: آخر ثانيتين داخل مدة الفيديو (تستبدل ذيله لا
  تُضاف فوقه فلا تكسر 50–60 ثانية) تعرض سؤال المعضلة بخيارين
  مرقّمين «اكتب 1 أو 2». النص في النطاق الأوسط/السفلي فقط —
  لا نص أعلى الشاشة أبدًا.
- الموسيقى: وسادة وترية هادئة تُولَّد محليًا بالكامل (جيوب
  نقية بلا أي ملف أو خدمة أو حقوق طرف ثالث) وتُمزج بمستوى
  منخفض تحت الراوي. لا خدمة موسيقى مدفوعة هنا إطلاقًا.
- بوابة المبلغ: أي توليد مدفوع يحتاج مبلغًا معتمدًا صريحًا
  يغطي تكلفته قبل التنفيذ (قاعدة المستخدم «موافقة لكل مبلغ /
  لا بطاقة محفوظة»)، وتُفحص حدود الإنفاق عبر
  ``lib.governance.spend_report`` إن مُرّرت قيود وحدود.
  استثناء وحيد موثّق: Veo Lite داخل سقف 50 كريدت/يوم الذي
  اعتمده المستخدم قرارًا قائمًا — ما تجاوزه يُحجب.
"""
import math
import os
import re
import shutil
import struct
import subprocess
import tempfile
import wave

WIDTH = 720
HEIGHT = 1280
FPS = 30
END_CARD_SECONDS = 2.0
VEO_LITE_DAILY_CAP = 50
DEFAULT_MUSIC_GAIN_DB = -26.0
FONT_BOLD = "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Bold.ttf"
BG = (18, 14, 10)
GOLD = (212, 175, 55)
CREAM = (245, 238, 220)


class FormatDecisionError(Exception):
    """رفض/فشل في قرار صيغة (رسالته عربية)."""


# ---------------------------------------------------------- بوابة المبلغ
def require_paid_approval(service, amount, currency="USD",
                          approved_amount=None, entries=None,
                          caps=None, now=None):
    """بوابة موافقة قبل أي توليد مدفوع.

    amount: تكلفة العملية؛ approved_amount: المبلغ الذي أكّده
    المستخدم صراحةً لهذه الخدمة. بلا تأكيد يغطي التكلفة تُرفع
    FormatDecisionError قبل أي تنفيذ. إن مُرّرت entries/caps
    تُفحص حدود يوم/أسبوع/شهر عبر governance.spend_report
    مضافًا إليها مبلغ العملية، وأي تجاوز يحجب.
    يرجع قاموس قرار عند السماح.
    """
    service = (service or "").strip()
    if not service:
        raise FormatDecisionError("بوابة المبلغ: اسم الخدمة فارغ")
    try:
        amount = float(amount)
    except (TypeError, ValueError):
        raise FormatDecisionError(
            "بوابة المبلغ: مبلغ غير صالح لخدمة %s: %r"
            % (service, amount))
    if amount <= 0:
        return {"service": service, "amount": amount,
                "currency": currency, "approved": True,
                "reason": "بلا تكلفة — لا موافقة مبلغ لازمة"}
    if approved_amount is None:
        raise FormatDecisionError(
            "بوابة المبلغ: توليد مدفوع عبر %s بتكلفة %s %s بلا "
            "تأكيد مبلغ من المستخدم — لا تنفيذ قبل تأكيد المبلغ "
            "والخدمة (موافقة لكل مبلغ / لا بطاقة محفوظة)"
            % (service, _fmt_amount(amount), currency))
    try:
        approved_amount = float(approved_amount)
    except (TypeError, ValueError):
        raise FormatDecisionError(
            "بوابة المبلغ: مبلغ معتمد غير صالح لخدمة %s: %r"
            % (service, approved_amount))
    if approved_amount < amount:
        raise FormatDecisionError(
            "بوابة المبلغ: تكلفة %s (%s %s) تتجاوز المبلغ المعتمد "
            "(%s %s) — لا تنفيذ قبل تأكيد مبلغ جديد"
            % (service, _fmt_amount(amount), currency,
               _fmt_amount(approved_amount), currency))
    if caps:
        from lib import governance as _gov
        stamp = int(now) if now is not None else None
        probe = list(entries or []) + [{
            "ts": stamp if stamp is not None else _now(),
            "amount": amount, "bot": service}]
        report = _gov.spend_report(probe, caps=caps, now=stamp)
        if report["breaches"]:
            breach = report["breaches"][0]
            raise FormatDecisionError(
                "بوابة المبلغ: عملية %s تتجاوز حد %s "
                "(%s > %s) — محجوبة"
                % (service, breach["window"],
                   _fmt_amount(breach["spent"]),
                   _fmt_amount(breach["cap"])))
    return {"service": service, "amount": amount,
            "currency": currency,
            "approved_amount": approved_amount, "approved": True,
            "reason": "مبلغ معتمد يغطي التكلفة"}


def _now():
    import time
    return int(time.time())


def _fmt_amount(value):
    return ("%g" % value)


def veo_lite_gate(total_units, daily_cap=VEO_LITE_DAILY_CAP,
                  approved_units=None, spent_today=0):
    """بوابة Veo Lite: داخل سقف اليوم المعتمد يمر، وما تجاوزه
    (مجموعًا مع مستهلك اليوم) يحتاج تأكيد مبلغ/وحدات صريحًا."""
    try:
        total_units = float(total_units)
        spent_today = float(spent_today or 0)
        daily_cap = float(daily_cap)
    except (TypeError, ValueError):
        raise FormatDecisionError(
            "بوابة Veo: وحدات غير صالحة: %r" % (total_units,))
    if spent_today + total_units <= daily_cap:
        return {"service": "veo-lite", "amount": total_units,
                "currency": "credit", "approved": True,
                "daily_cap": daily_cap,
                "spent_today": spent_today,
                "reason": "داخل سقف Veo Lite المعتمد "
                          "(%g كريدت/يوم)" % daily_cap}
    return require_paid_approval(
        "veo-lite", spent_today + total_units, currency="credit",
        approved_amount=approved_units)


# ------------------------------------------------------- بطاقة النهاية
_DILEMMA_RE = re.compile(
    r"1\s*=\s*(.+?)\s*[،,]\s*2\s*=\s*(.+?)\s*$", re.S)


def parse_dilemma_options(question):
    """استخرج خياري المعضلة من صيغة «اكتب 1 أو 2: 1 = ..، 2 = ..».

    يرجع (الخيار الأول، الخيار الثاني) أو None إن لم توجد
    الصيغة — بلا اختراع خيارات من سؤال حر.
    """
    text = (question or "").strip()
    m = _DILEMMA_RE.search(text)
    if not m:
        return None
    first = m.group(1).strip(" .؟?")
    second = m.group(2).strip(" .؟?")
    if not first or not second:
        return None
    return first, second


def _font(size):
    from PIL import ImageFont
    if os.path.isfile(FONT_BOLD):
        return ImageFont.truetype(FONT_BOLD, size)
    return ImageFont.load_default()


def _wrap(draw, text, font, max_width):
    words = text.split()
    lines, line = [], ""
    for word in words:
        trial = (line + " " + word).strip()
        if draw.textlength(trial, font=font) <= max_width or not line:
            line = trial
        else:
            lines.append(line)
            line = word
    if line:
        lines.append(line)
    return lines[:3]


def render_end_card_image(option1, option2, out_path,
                          width=WIDTH, height=HEIGHT):
    """صورة بطاقة نهاية 720×1280: «اكتب 1 أو 2» + الخياران،
    كل النص في النصف السفلي (لا نص أعلى الشاشة أبدًا)."""
    option1 = (option1 or "").strip()
    option2 = (option2 or "").strip()
    if not option1 or not option2:
        raise FormatDecisionError(
            "بطاقة النهاية تحتاج خيارين غير فارغين")
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (width, height), BG)
    draw = ImageDraw.Draw(img)
    title_font = _font(64)
    opt_font = _font(52)
    y = int(height * 0.52)
    title = "اكتب 1 أو 2"
    draw.text((width / 2, y), title, font=title_font, fill=GOLD,
              anchor="mm", direction="rtl", language="ar")
    y += 90
    draw.rectangle([width / 2 - 90, y, width / 2 + 90, y + 6],
                   fill=GOLD)
    y += 70
    for number, option in ((1, option1), (2, option2)):
        for line in _wrap(draw, "%d = %s" % (number, option),
                          opt_font, int(width * 0.84)):
            draw.text((width / 2, y), line, font=opt_font,
                      fill=CREAM, anchor="mm", direction="rtl",
                      language="ar")
            y += 78
        y += 26
    os.makedirs(os.path.dirname(os.path.abspath(out_path)),
                exist_ok=True)
    img.save(out_path)
    return out_path


def _probe_duration(path):
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        raise FormatDecisionError("ffprobe غير متاح لقياس المدة")
    proc = subprocess.run(
        [ffprobe, "-v", "error", "-show_entries",
         "format=duration", "-of", "csv=p=0", path],
        capture_output=True, text=True)
    try:
        return float(proc.stdout.strip())
    except ValueError:
        raise FormatDecisionError(
            "تعذّر قياس مدة الفيديو: %s" % path)


def _has_audio(path):
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        return False
    proc = subprocess.run(
        [ffprobe, "-v", "error", "-select_streams", "a",
         "-show_entries", "stream=index", "-of", "csv=p=0", path],
        capture_output=True, text=True)
    return bool(proc.stdout.strip())


def _run_ffmpeg(args, what):
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise FormatDecisionError("ffmpeg غير متاح: %s" % what)
    proc = subprocess.run([ffmpeg, "-y", "-v", "error"] + args,
                          capture_output=True, text=True)
    if proc.returncode != 0:
        raise FormatDecisionError(
            "فشل %s: %s" % (what, (proc.stderr or "")[-300:]))


def append_end_card(video_path, option1, option2, out_path,
                    seconds=END_CARD_SECONDS, replace_tail=True):
    """ألحق بطاقة النهاية بآخر الفيديو.

    replace_tail=True (الافتراضي): البطاقة تستبدل آخر `seconds`
    من الفيديو فتبقى المدة الكلية كما هي (لا كسر 50–60).
    صوت البطاقة صامت بنفس معدل العينة الشائع 44100.
    يرجع قاموس نتيجة بالمدتين.
    """
    if not os.path.isfile(video_path):
        raise FormatDecisionError(
            "فيديو بطاقة النهاية غير موجود: %s" % video_path)
    seconds = float(seconds)
    if seconds <= 0 or seconds > 5:
        raise FormatDecisionError(
            "مدة بطاقة النهاية يجب أن تكون 0–5 ثوانٍ: %s" % seconds)
    duration = _probe_duration(video_path)
    if replace_tail and duration <= seconds + 1:
        raise FormatDecisionError(
            "الفيديو أقصر من أن يستبدل ذيله ببطاقة نهاية "
            "(%.1f ثانية)" % duration)
    keep = duration - seconds if replace_tail else duration
    with tempfile.TemporaryDirectory() as tmp:
        card_png = os.path.join(tmp, "end-card.png")
        render_end_card_image(option1, option2, card_png)
        card_mp4 = os.path.join(tmp, "end-card.mp4")
        _run_ffmpeg(
            ["-loop", "1", "-i", card_png,
             "-f", "lavfi", "-i",
             "anullsrc=channel_layout=stereo:sample_rate=44100",
             "-t", "%.3f" % seconds, "-r", str(FPS),
             "-vf", "scale=%d:%d,format=yuv420p" % (WIDTH, HEIGHT),
             "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
             "-c:a", "aac", "-shortest", card_mp4],
            "بناء مقطع بطاقة النهاية")
        main_mp4 = os.path.join(tmp, "main.mp4")
        args = ["-i", video_path, "-t", "%.3f" % keep]
        if _has_audio(video_path):
            args += ["-vf",
                     "scale=%d:%d:force_original_aspect_ratio="
                     "decrease,pad=%d:%d:(ow-iw)/2:(oh-ih)/2,"
                     "format=yuv420p" % (WIDTH, HEIGHT, WIDTH, HEIGHT),
                     "-c:v", "libx264", "-preset", "veryfast",
                     "-crf", "20", "-r", str(FPS),
                     "-c:a", "aac", "-ar", "44100", "-ac", "2",
                     main_mp4]
        else:
            args += ["-f", "lavfi", "-i",
                     "anullsrc=channel_layout=stereo:"
                     "sample_rate=44100",
                     "-vf",
                     "scale=%d:%d:force_original_aspect_ratio="
                     "decrease,pad=%d:%d:(ow-iw)/2:(oh-ih)/2,"
                     "format=yuv420p" % (WIDTH, HEIGHT, WIDTH, HEIGHT),
                     "-c:v", "libx264", "-preset", "veryfast",
                     "-crf", "20", "-r", str(FPS),
                     "-c:a", "aac", "-shortest", main_mp4]
        _run_ffmpeg(args, "تجهيز جسم الفيديو لبطاقة النهاية")
        listing = os.path.join(tmp, "concat.txt")
        with open(listing, "w", encoding="utf-8") as fh:
            fh.write("file '%s'\nfile '%s'\n" % (main_mp4, card_mp4))
        os.makedirs(os.path.dirname(os.path.abspath(out_path)),
                    exist_ok=True)
        _run_ffmpeg(
            ["-f", "concat", "-safe", "0", "-i", listing,
             "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
             "-c:a", "aac", "-movflags", "+faststart", out_path],
            "دمج بطاقة النهاية")
    return {"output": out_path, "option1": option1,
            "option2": option2, "card_seconds": seconds,
            "duration_before": duration,
            "duration_after": _probe_duration(out_path),
            "replace_tail": bool(replace_tail)}


# ------------------------------------------------- موسيقى مولّدة محليًا
# تتابع وتري هادئ (لا مقام ادّعاءً): Am – F – C – G بترددات أساسية.
_CHORDS = ((220.00, 261.63, 329.63),
           (174.61, 220.00, 261.63),
           (130.81, 196.00, 261.63),
           (196.00, 246.94, 293.66))


def generate_music_wav(out_path, duration_seconds=60.0, seed=7,
                       sample_rate=44100, peak=0.12):
    """ولّد وسادة موسيقية هادئة محليًا (WAV أحادي 16-بت).

    جيوب نقية بأوتار متعاقبة وتلاشي دخول/خروج — بلا أي ملف
    أو خدمة أو نموذج. حتمية لنفس seed والمدة.
    """
    duration = float(duration_seconds)
    if duration <= 0 or duration > 3600:
        raise FormatDecisionError(
            "مدة الموسيقى المولّدة يجب أن تكون 0–3600 ثانية: %s"
            % duration_seconds)
    frames = int(duration * sample_rate)
    chord_seconds = 4.0
    fade = min(2.0, duration / 4.0)
    phase_shift = (int(seed) % 360) * math.pi / 180.0
    os.makedirs(os.path.dirname(os.path.abspath(out_path)),
                exist_ok=True)
    with wave.open(out_path, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(sample_rate)
        chunk = []
        for i in range(frames):
            t = i / sample_rate
            chord = _CHORDS[int(t // chord_seconds)
                            % len(_CHORDS)]
            # انزلاق ناعم بين الأوتار عند الحدود (آخر 0.5 ثانية).
            pos = t % chord_seconds
            nxt = _CHORDS[(int(t // chord_seconds) + 1)
                          % len(_CHORDS)]
            blend = 0.0
            if pos > chord_seconds - 0.5:
                blend = (pos - (chord_seconds - 0.5)) / 0.5
            value = 0.0
            for freq, freq_next in zip(chord, nxt):
                value += (1 - blend) * math.sin(
                    2 * math.pi * freq * t + phase_shift)
                value += blend * math.sin(
                    2 * math.pi * freq_next * t + phase_shift)
                value += 0.35 * math.sin(
                    4 * math.pi * freq * t + phase_shift)
            value /= (len(chord) * 1.35)
            env = 1.0
            if t < fade:
                env = t / fade
            elif t > duration - fade:
                env = max(0.0, (duration - t) / fade)
            sample = int(max(-1.0, min(1.0, value * env * peak))
                         * 32767)
            chunk.append(struct.pack("<h", sample))
            if len(chunk) >= sample_rate:
                wav.writeframes(b"".join(chunk))
                chunk = []
        if chunk:
            wav.writeframes(b"".join(chunk))
    return {"output": out_path, "duration_seconds": duration,
            "sample_rate": sample_rate, "seed": int(seed),
            "generated_locally": True}


def mix_generated_music(video_path, out_path,
                        gain_db=DEFAULT_MUSIC_GAIN_DB, seed=7):
    """امزج موسيقى مولّدة محليًا تحت صوت الفيديو بمستوى منخفض.

    فيديو بلا صوت: تصبح الموسيقى مساره الصوتي الوحيد بنفس
    المستوى المنخفض. المدة لا تتغير.
    """
    if not os.path.isfile(video_path):
        raise FormatDecisionError(
            "فيديو مزج الموسيقى غير موجود: %s" % video_path)
    duration = _probe_duration(video_path)
    with tempfile.TemporaryDirectory() as tmp:
        music_wav = os.path.join(tmp, "generated-music.wav")
        generate_music_wav(music_wav, duration_seconds=duration,
                           seed=seed)
        os.makedirs(os.path.dirname(os.path.abspath(out_path)),
                    exist_ok=True)
        if _has_audio(video_path):
            filt = ("[1:a]volume=%.1fdB[music];"
                    "[0:a][music]amix=inputs=2:duration=first:"
                    "dropout_transition=0[aout]" % float(gain_db))
            _run_ffmpeg(
                ["-i", video_path, "-i", music_wav,
                 "-filter_complex", filt,
                 "-map", "0:v", "-map", "[aout]",
                 "-c:v", "copy", "-c:a", "aac", "-ar", "44100",
                 "-ac", "2", "-movflags", "+faststart", out_path],
                "مزج الموسيقى المولّدة")
        else:
            _run_ffmpeg(
                ["-i", video_path, "-i", music_wav,
                 "-filter_complex",
                 "[1:a]volume=%.1fdB[aout]" % float(gain_db),
                 "-map", "0:v", "-map", "[aout]",
                 "-c:v", "copy", "-c:a", "aac", "-ar", "44100",
                 "-ac", "2", "-shortest",
                 "-movflags", "+faststart", out_path],
                "مزج الموسيقى المولّدة")
    return {"output": out_path, "gain_db": float(gain_db),
            "duration_seconds": _probe_duration(out_path),
            "generated_locally": True}


# ------------------------------------------------------------ التطبيق
def apply_format_decisions(video_path, out_path, question="",
                           cfg=None):
    """طبّق قرارات الصيغة على فيديو جاهز: موسيقى محلية ثم
    بطاقة نهاية (إن وُجد خيارا معضلة في السؤال).

    cfg["format"]: {"end_card": True, "generated_music": True,
    "music_gain_db": -26, "music_seed": 7} — الافتراضي مفعّل
    بقرار المستخدم 2026-12-13، والتعطيل صريح فقط.
    فشل خطوة لا يبتلع بصمت: يُسجَّل في النتيجة ويستمر بأفضل
    ملف متاح حتى لا يتعطل النشر بسبب زينة.
    """
    fmt = {}
    if isinstance(cfg, dict) and isinstance(cfg.get("format"), dict):
        fmt = cfg["format"]
    result = {"input": video_path, "output": video_path,
              "end_card": None, "generated_music": None,
              "warnings": []}
    current = video_path
    tmp_files = []
    try:
        if fmt.get("generated_music", True):
            music_out = out_path + ".music.mp4"
            try:
                result["generated_music"] = mix_generated_music(
                    current, music_out,
                    gain_db=fmt.get("music_gain_db",
                                    DEFAULT_MUSIC_GAIN_DB),
                    seed=fmt.get("music_seed", 7))
                current = music_out
                tmp_files.append(music_out)
            except Exception as e:
                result["warnings"].append(
                    "الموسيقى المولّدة تعذّرت: %s" % e)
        options = parse_dilemma_options(question)
        if fmt.get("end_card", True) and options:
            try:
                result["end_card"] = append_end_card(
                    current, options[0], options[1], out_path)
                current = out_path
            except Exception as e:
                result["warnings"].append(
                    "بطاقة النهاية تعذّرت: %s" % e)
        elif fmt.get("end_card", True):
            result["warnings"].append(
                "بطاقة النهاية بلا خيارين بصيغة «1 = ..، 2 = ..» "
                "في السؤال — لم تُخترع خيارات")
        if current != out_path and current != video_path:
            shutil.copyfile(current, out_path)
            current = out_path
        result["output"] = current
        return result
    finally:
        for path in tmp_files:
            if path != result.get("output") and os.path.isfile(path):
                try:
                    os.remove(path)
                except OSError:
                    pass
