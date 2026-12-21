#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""وضع الكتاب الصوتي — رواية إلى ملف WAV واحد لكل فصل (جولة Mimvox، نمط 3).

كتاب (ملف ماركداون واحد بعلامات فصول، أو قائمة ملفات فصول) →
فصل → سرد بصوت Piper عبر lib.long_narration.synthesize_long →
تسوية جهارة (مرشح volume في ffmpeg، بلا اعتماد جديد) → chapter-NN.wav
+ manifest.json. قابل للاستئناف عبر state.json في مجلد الإخراج:
إعادة التشغيل تتخطى الفصول المكتملة والمتحقق منها على القرص.

الصوت الافتراضي Piper دائمًا (الراوي الرجل ar_JO-kareem-medium)؛
بلا موسيقى؛ بلا نشر (لا Podbean هنا — السؤال ما زال مفتوحًا مع
المستخدم). الفشل مغلق: فصل يفشل تركيبه أو تسويته يُسجَّل فاشلًا
في state.json ولا يُكتب له WAV صامت/فارغ كناجح أبدًا، ولا تُحذف
الفصول المكتملة.
"""
import json
import os
import re
import shutil
import subprocess
import tempfile

from lib import check as check_lib
from lib import long_narration
from lib.paths import realpath, resolve_inside, safe_component

# جهارة الهدف الافتراضية (RMS dB) والسماحية حولها.
DEFAULT_TARGET_RMS_DB = -20.0
RMS_TOLERANCE_DB = 1.5
# تحقق الاستئناف: فرق مدة مقبول بين الملف على القرص والمانيفست.
RESUME_DURATION_TOLERANCE = 0.1
# حد صارم لملف WAV «فارغ»: رأس WAV وحده 44 بايتًا.
_MIN_WAV_BYTES = 44

MANIFEST_FILENAME = "manifest.json"
STATE_FILENAME = "state.json"
MANIFEST_FORMAT = "mimvox-audiobook"
STATE_FORMAT = "mimvox-audiobook-state"
MANIFEST_VERSION = 1

# الأصوات التي يقبلها synthesize_long (Piper افتراضيًا دائمًا).
ALLOWED_VOICES = ("piper", "gtts", "supertonic-M1")


class AudiobookError(Exception):
    """خطأ في بناء الكتاب الصوتي (رسالته عربية)."""


# علامة فصل: سطر يبدأ بـ«الفصل» مع/بلا بادئة عنوان ماركداون
# (# الفصل / ## الفصل / الفصل). مجموعة التقاط واحدة: باقي السطر
# بعد كلمة «الفصل» (الرقم/العنوان).
_CHAPTER_MARKER_RE = re.compile(
    r"^\s*(?:#{1,3}\s*)?الفصل\s*(.*)$")
# سطر عنوان ماركداون (أي مستوى) — يُحذف من نص السرد.
_HEADING_RE = re.compile(r"^\s*#{1,6}\s+")
# فاصل أفقي ماركداون — يُحذف من نص السرد.
_HR_RE = re.compile(r"^\s*(?:---|\*\*\*|___)\s*$")


def _clean_body_lines(lines):
    """أسقط سطور العناوين والفواصل الأفقية من نص فصل."""
    kept = []
    for line in lines:
        if _HEADING_RE.match(line) or _HR_RE.match(line):
            continue
        kept.append(line)
    return kept


def _chapter_title_from_marker(marker_rest):
    """عنوان فصل من باقي سطر العلامة («الأول — صمت الرخام»)."""
    rest = (marker_rest or "").strip()
    return ("الفصل " + rest) if rest else "الفصل"


def split_book(text_or_path=None, chapter_files=None):
    """قسّم كتابًا ماركداون إلى فصول.

    text_or_path: نص الكتاب نفسه، أو مسار ملف ماركداون (يُقرأ).
    chapter_files: قائمة مسارات ملفات فصول صريحة — كل ملف فصل
        واحد؛ عنوانه من أول علامة «الفصل» فيه، وإلا من اسم الملف.
    يرجع قائمة [{"number": int, "title": str, "text": str}] مرقمة
    من 1؛ الفصول ذات الجسم الفارغ تُحذف ويُعاد الترقيم. نص الفصل
    بلا سطور العناوين والفواصل الأفقية. يرفع AudiobookError عند
    غياب المدخل أو فراغ الكتاب كله.
    """
    if chapter_files is not None:
        if not chapter_files:
            raise AudiobookError("قائمة ملفات الفصول فارغة")
        chapters = []
        for path in chapter_files:
            path = realpath(path)
            if not os.path.isfile(path):
                raise AudiobookError(
                    "ملف الفصل غير موجود: %s" % path)
            with open(path, encoding="utf-8") as fh:
                text = fh.read()
            title, body = _split_single_file(text)
            if not title:
                title = os.path.splitext(
                    os.path.basename(path))[0]
            if body.strip():
                chapters.append({"number": len(chapters) + 1,
                                 "title": title, "text": body})
        if not chapters:
            raise AudiobookError(
                "كل ملفات الفصول فارغة — لا فصول للبناء")
        return chapters
    if text_or_path is None:
        raise AudiobookError(
            "split_book يحتاج نص كتاب أو مسار ملف أو قائمة ملفات")
    if os.path.isfile(realpath(text_or_path)):
        with open(realpath(text_or_path), encoding="utf-8") as fh:
            text = fh.read()
    else:
        text = text_or_path
    if not text or not text.strip():
        raise AudiobookError("نص الكتاب فارغ")
    chapters = []
    current_title = None
    current_lines = []
    preface_lines = []

    def _flush():
        body = "\n".join(
            _clean_body_lines(current_lines)).strip()
        if body:
            chapters.append(
                {"number": len(chapters) + 1,
                 "title": current_title or "الفصل",
                 "text": body})

    for line in text.split("\n"):
        m = _CHAPTER_MARKER_RE.match(line)
        if m:
            if current_title is None and preface_lines:
                # نص قبل أول علامة: مقدمة (إن وُجد).
                preface = "\n".join(
                    _clean_body_lines(preface_lines)).strip()
                if preface:
                    chapters.append({"number": 1, "title": "مقدمة",
                                     "text": preface})
            else:
                _flush()
            current_title = _chapter_title_from_marker(m.group(1))
            current_lines = []
        elif current_title is None:
            preface_lines.append(line)
        else:
            current_lines.append(line)
    _flush()
    if not chapters:
        # بلا علامات فصل إطلاقًا: الكتاب كله فصل واحد.
        body = "\n".join(_clean_body_lines(text.split("\n"))).strip()
        if not body:
            raise AudiobookError(
                "نص الكتاب فارغ بعد تنظيف ماركداون")
        chapters.append({"number": 1, "title": "الفصل الأول",
                         "text": body})
    return chapters


def _split_single_file(text):
    """عنوان وجسم ملف فصل واحد (علامة «الفصل» الأولى عنوانه)."""
    title = None
    body_lines = []
    for line in text.split("\n"):
        m = _CHAPTER_MARKER_RE.match(line)
        if m and title is None:
            title = _chapter_title_from_marker(m.group(1))
            continue
        body_lines.append(line)
    body = "\n".join(_clean_body_lines(body_lines)).strip()
    return title, body


def extract_book_title(text_or_path=None, chapter_files=None):
    """عنوان الكتاب: أول سطر `# ...` ليس علامة فصل، وإلا اسم الملف."""
    text = ""
    fallback = "كتاب صوتي"
    if chapter_files:
        # عنوان مشترك من سطر `## ...` ثانوي متكرر، وإلا اسم المجلد.
        subtitles = []
        for path in chapter_files:
            path = realpath(path)
            if not os.path.isfile(path):
                continue
            with open(path, encoding="utf-8") as fh:
                for line in fh:
                    m = re.match(r"^\s*##\s+(.+?)\s*$", line)
                    if m and not _CHAPTER_MARKER_RE.match(line):
                        subtitles.append(m.group(1).strip())
                        break
        if subtitles and len(set(subtitles)) == 1:
            return subtitles[0]
        return os.path.basename(
            os.path.dirname(realpath(chapter_files[0]))) \
            or fallback
    if text_or_path is None:
        return fallback
    if os.path.isfile(realpath(text_or_path)):
        fallback = os.path.splitext(
            os.path.basename(realpath(text_or_path)))[0]
        with open(realpath(text_or_path), encoding="utf-8") as fh:
            text = fh.read()
    else:
        text = text_or_path
    for line in text.split("\n"):
        m = re.match(r"^\s*#\s+(.+?)\s*$", line)
        if m and not _CHAPTER_MARKER_RE.match(line):
            return m.group(1).strip()
    return fallback


def compute_gain_db(measured_rms_db, target_rms_db):
    """كسب التسوية بالديسيبل (دالة خالصة): الهدف ناقص المقاس."""
    if measured_rms_db is None:
        raise AudiobookError(
            "لا يمكن حساب الكسب: RMS غير مقاس (صوت صامت؟)")
    return round(target_rms_db - measured_rms_db, 2)


def within_tolerance(measured_rms_db, target_rms_db,
                     tolerance_db=RMS_TOLERANCE_DB):
    """هل RMS المقاس ضمن الهدف ± السماحية؟ (دالة خالصة)."""
    if measured_rms_db is None:
        return False
    return abs(measured_rms_db - target_rms_db) <= tolerance_db


def measure_rms_db(path):
    """قِس RMS (mean_volume عبر volumedetect في ffmpeg) بالديسيبل.

    يرجع float، أو None إن كان الملف صامتًا/بلا صوت مقروء.
    يرفع AudiobookError عند غياب الملف أو فشل ffmpeg.
    """
    path = realpath(path)
    if not os.path.isfile(path):
        raise AudiobookError("ملف الصوت غير موجود: %s" % path)
    try:
        mean_db, _max_db = check_lib.audio_levels(path)
    except check_lib.CheckError as e:
        raise AudiobookError("تعذر قياس RMS في %s: %s" % (path, e))
    return mean_db


def apply_gain_db(path, gain_db, out_path):
    """طبّق كسبًا (dB) بمرشح volume في ffmpeg؛ ارجع مسار الناتج.

    كسب ≈ 0 ينسخ الملف بدل إعادة الترميز. يرفع AudiobookError
    عند فشل ffmpeg أو غياب الناتج.
    """
    path = realpath(path)
    out_path = realpath(out_path)
    if abs(gain_db) < 0.01:
        shutil.copy2(path, out_path)
        return out_path
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", path,
           "-af", "volume=%.2fdB" % gain_db, out_path]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, errors="replace",
                              timeout=600)
    except FileNotFoundError:
        raise AudiobookError("الأمر غير موجود: ffmpeg")
    except subprocess.TimeoutExpired:
        raise AudiobookError(
            "انتهت مهلة تطبيق الكسب على: %s" % path)
    if proc.returncode != 0 or not os.path.isfile(out_path):
        raise AudiobookError(
            "فشل تطبيق الكسب (رمز الخروج %d): %s"
            % (proc.returncode,
               (proc.stderr or "").strip()[-300:]))
    return out_path


def _default_synthesizer(text, out_wav, voice):
    """المركّب الافتراضي: long_narration.synthesize_long."""
    return long_narration.synthesize_long(text, out_wav, voice=voice)


def _chapter_filename(number):
    return "chapter-%02d.wav" % number


def _atomic_write_json(path, data):
    """اكتب JSON ذرّيًا (ملف مؤقت + استبدال) فلا يفسد عند انقطاع.

    المؤقت بـmkstemp في مجلد الهدف نفسه — لا اسم متوقع
    «path.tmp» قد يكون رابطًا رمزيًا مزروعًا لملف آخر."""
    path = realpath(path)
    fd, tmp = tempfile.mkstemp(
        prefix=".%s-" % os.path.basename(path), suffix=".tmp",
        dir=os.path.dirname(path))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=2, allow_nan=False)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _load_json(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def _normalize_chapters(book_path_or_chapters):
    """وحّد مدخل البناء إلى (عنوان، فصول)."""
    if isinstance(book_path_or_chapters, str):
        chapters = split_book(book_path_or_chapters)
        title = extract_book_title(book_path_or_chapters)
        return title, chapters
    if isinstance(book_path_or_chapters, (list, tuple)):
        if not book_path_or_chapters:
            raise AudiobookError("قائمة الفصول فارغة")
        if all(isinstance(c, str) for c in book_path_or_chapters):
            chapters = split_book(
                chapter_files=list(book_path_or_chapters))
            title = extract_book_title(
                chapter_files=list(book_path_or_chapters))
            return title, chapters
        if all(isinstance(c, dict) for c in book_path_or_chapters):
            chapters = []
            for i, c in enumerate(book_path_or_chapters, 1):
                text = (c.get("text") or "").strip()
                if not text:
                    continue
                try:
                    number = int(c.get("number") or i)
                except (TypeError, ValueError):
                    raise AudiobookError(
                        "رقم فصل غير صالح: %r" % (c.get("number"),))
                if isinstance(c.get("number"), bool) or number < 1:
                    raise AudiobookError(
                        "رقم فصل غير صالح: %r" % (c.get("number"),))
                chapters.append({
                    "number": number,
                    "title": (c.get("title") or "الفصل").strip(),
                    "text": text})
            if not chapters:
                raise AudiobookError(
                    "كل الفصول الممرَّرة فارغة النص")
            return "كتاب صوتي", chapters
    raise AudiobookError(
        "مدخل غير معروف للكتاب: مسار ملف أو نص أو قائمة ملفات "
        "أو قائمة فصول")


def _is_resumable(state_entry, manifest_entry, out_dir):
    """فصل مكتمل ومتحقق على القرص؟ ملف موجود + مدة مطابقة."""
    if not state_entry or state_entry.get("status") != "done":
        return False
    if not manifest_entry or manifest_entry.get("status") != "done":
        return False
    filename = manifest_entry.get("file")
    if not filename:
        return False
    # اسم الملف من مانيفست على القرص (بيانات): مكوّن واحد
    # محصور داخل out_dir — «../» أو رابط رمزي خارجي لا يُستأنف.
    try:
        safe_component(filename, "اسم ملف الفصل")
        path = resolve_inside(
            out_dir, os.path.join(out_dir, filename),
            "ملف الفصل المستأنف")
    except ValueError:
        return False
    if not os.path.isfile(path):
        return False
    if os.path.getsize(path) <= _MIN_WAV_BYTES:
        return False
    expected = manifest_entry.get("duration_seconds")
    if expected is None:
        return False
    try:
        actual = long_narration.probe_duration(path)
    except long_narration.LongNarrationError:
        return False
    return abs(actual - expected) <= RESUME_DURATION_TOLERANCE


def _chapter_speech_text(chapter):
    """نص النطق: عنوان الفصل مقدمةً ثم جسمه."""
    title = (chapter.get("title") or "").strip()
    text = (chapter.get("text") or "").strip()
    if title:
        return "%s.\n\n%s" % (title, text)
    return text


def build_audiobook(book_path_or_chapters, out_dir, voice="piper",
                    target_rms_db=DEFAULT_TARGET_RMS_DB,
                    state_path=None, synthesizer=None):
    """ابنِ كتابًا صوتيًا: WAV مسوّى لكل فصل + manifest.json.

    book_path_or_chapters: مسار ملف كتاب، أو نص كتاب، أو قائمة
    ملفات فصول، أو قائمة فصول [{"number","title","text"}].
    voice: "piper" (الافتراضي — الراوي الرجل) أو "gtts" أو
    "supertonic-M1". target_rms_db: جهارة الهدف (-20.0 افتراضيًا)
    بسماحية ±1.5 dB. state_path: مسار state.json (افتراضيًا داخل
    out_dir). synthesizer: قابل للحقن (text, out_wav) -> ‏{"output",
    "duration"} مثل synthesize_long — لاختبارات بلا Piper؛
    والافتراضي synthesize_long نفسه.
    يرجع {"ok": bool, "out_dir", "manifest", "state",
    "title", "voice", "chapters": [...]}؛ ok False إن فشل أي فصل
    (يُسجَّل فاشلًا في state.json ولا يُكتب له WAV). لا يكتب خارج
    out_dir إلا state_path الممرَّر صراحةً. لا يحذف فصلًا مكتملًا.
    """
    if voice not in ALLOWED_VOICES:
        raise AudiobookError(
            "صوت غير معروف: %s (المسموح: piper أو gtts أو "
            "supertonic-M1)" % voice)
    title, chapters = _normalize_chapters(book_path_or_chapters)
    out_dir = realpath(out_dir)
    os.makedirs(out_dir, exist_ok=True)
    # بعد الإنشاء: أعد الحل فأي رابط رمزي في الطريق يُحسم،
    # والملفات الافتراضية محصورة داخل المجلد الحقيقي.
    out_dir = realpath(out_dir)
    try:
        if state_path is None:
            state_path = resolve_inside(
                out_dir, os.path.join(out_dir, STATE_FILENAME),
                "ملف حالة الكتاب الصوتي")
        else:
            state_path = realpath(state_path)
        manifest_path = resolve_inside(
            out_dir, os.path.join(out_dir, MANIFEST_FILENAME),
            "مانيفست الكتاب الصوتي")
    except ValueError as e:
        raise AudiobookError(str(e))
    synth = synthesizer
    if synth is None:
        synth = (lambda text, out_wav:
                 _default_synthesizer(text, out_wav, voice))

    # حالة سابقة (استئناف) + مانيفست سابق للتحقق من المدد.
    state = {"format": STATE_FORMAT, "version": MANIFEST_VERSION,
             "title": title, "chapters": {}}
    if os.path.isfile(state_path):
        try:
            loaded = _load_json(state_path)
        except (ValueError, OSError) as e:
            raise AudiobookError(
                "ملف الحالة تالف ولا يُستأنف بأمان: %s (%s)"
                % (state_path, e))
        if isinstance(loaded, dict) and isinstance(
                loaded.get("chapters"), dict):
            state = loaded
            state.setdefault("title", title)
    manifest_chapters = {}
    if os.path.isfile(manifest_path):
        try:
            loaded = _load_json(manifest_path)
            for entry in loaded.get("chapters") or []:
                manifest_chapters[entry.get("number")] = entry
        except (ValueError, OSError, AttributeError):
            manifest_chapters = {}

    results = []
    failed = []
    for chapter in chapters:
        number = chapter["number"]
        key = str(number)
        filename = _chapter_filename(number)
        try:
            safe_component(filename, "اسم ملف الفصل")
            out_wav = resolve_inside(
                out_dir, os.path.join(out_dir, filename),
                "ملف فصل الكتاب الصوتي")
        except ValueError as e:
            raise AudiobookError(str(e))
        state_entry = state["chapters"].get(key)
        manifest_entry = manifest_chapters.get(number)
        if _is_resumable(state_entry, manifest_entry, out_dir):
            entry = dict(manifest_entry)
            entry["status"] = "done"
            entry["skipped"] = True
            results.append(entry)
            continue
        raw_wav = None
        try:
            speech = _chapter_speech_text(chapter)
            fd, raw_wav = tempfile.mkstemp(
                prefix=".chapter-%02d-raw-" % number, suffix=".wav",
                dir=out_dir)
            os.close(fd)
            info = synth(speech, raw_wav)
            if not os.path.isfile(raw_wav) or \
                    os.path.getsize(raw_wav) <= _MIN_WAV_BYTES:
                raise AudiobookError(
                    "المركّب لم ينتج ملف صوت صالحًا للفصل %d"
                    % number)
            duration = float(info.get("duration") or 0.0) \
                if isinstance(info, dict) else 0.0
            if duration <= 0:
                duration = long_narration.probe_duration(raw_wav)
            if duration <= 0:
                raise AudiobookError(
                    "مدة الفصل %d صفر — صوت فارغ" % number)
            rms_before = measure_rms_db(raw_wav)
            if rms_before is None:
                raise AudiobookError(
                    "الفصل %d صامت (RMS غير مقاس) — لا يُكتب "
                    "كملف ناجح" % number)
            gain = compute_gain_db(rms_before, target_rms_db)
            apply_gain_db(raw_wav, gain, out_wav)
            rms_after = measure_rms_db(out_wav)
            if rms_after is None:
                raise AudiobookError(
                    "الفصل %d صامت بعد التسوية" % number)
            final_duration = long_narration.probe_duration(out_wav)
            if final_duration <= 0:
                raise AudiobookError(
                    "مدة ملف الفصل %d بعد التسوية صفر" % number)
            if not within_tolerance(rms_after, target_rms_db):
                raise AudiobookError(
                    "الفصل %d خارج سماحية الجهارة: %.1f dB "
                    "(الهدف %.1f ±%.1f)"
                    % (number, rms_after, target_rms_db,
                       RMS_TOLERANCE_DB))
            entry = {"number": number, "title": chapter["title"],
                     "file": filename,
                     "duration_seconds": round(final_duration, 3),
                     "rms_db_before": round(rms_before, 1),
                     "rms_db_after": round(rms_after, 1),
                     "gain_db": gain, "status": "done"}
            state["chapters"][key] = {
                "status": "done", "file": filename,
                "duration_seconds": round(final_duration, 3)}
            manifest_chapters[number] = entry
            results.append(entry)
        except Exception as e:  # noqa: BLE001 — فشل فصل يُسجَّل ويُكمل الباقي
            if os.path.isfile(out_wav):
                # لا نترك ملفًا جزئيًا يتظاهر بالنجاح؛ والملفات
                # المكتملة من تشغيل سابق لا تُمس (هذا الملف
                # كُتب في هذه المحاولة فقط إن وُجد).
                if not (state_entry
                        and state_entry.get("status") == "done"
                        and manifest_entry
                        and manifest_entry.get("status") == "done"):
                    os.remove(out_wav)
            error = str(e)
            entry = {"number": number, "title": chapter["title"],
                     "file": None, "duration_seconds": None,
                     "rms_db_before": None, "rms_db_after": None,
                     "gain_db": None, "status": "failed",
                     "error": error}
            state["chapters"][key] = {"status": "failed",
                                      "error": error}
            manifest_chapters[number] = entry
            results.append(entry)
            failed.append(number)
        finally:
            if raw_wav and os.path.isfile(raw_wav):
                os.remove(raw_wav)
        _atomic_write_json(state_path, state)
        _atomic_write_json(manifest_path, _manifest_doc(
            title, voice, target_rms_db, results))

    manifest = _manifest_doc(title, voice, target_rms_db, results)
    _atomic_write_json(manifest_path, manifest)
    _atomic_write_json(state_path, state)
    return {"ok": not failed, "out_dir": out_dir,
            "manifest": manifest_path, "state": state_path,
            "title": title, "voice": voice,
            "target_rms_db": target_rms_db,
            "chapters": results, "failed": failed}


def _manifest_doc(title, voice, target_rms_db, chapter_entries):
    ordered = sorted(chapter_entries, key=lambda e: e["number"])
    return {"format": MANIFEST_FORMAT,
            "version": MANIFEST_VERSION,
            "title": title, "voice": voice,
            "target_rms_db": target_rms_db,
            "tolerance_db": RMS_TOLERANCE_DB,
            "chapters": ordered}
