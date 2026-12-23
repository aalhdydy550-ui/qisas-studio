#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""صوت الراوي عمر محسن — التسجيل الأصلي فقط.

قرار المستخدم 2026-12-17 «خد الاصلي بس»: لا توليد ولا
استنساخ ولا تعديل طبقة/إيقاع/مستوى. يُستخدم ملف التسجيل
الأصلي نفسه حرفيًا، وفقط عندما يطابق النص المطلوب نصَّ ذلك
التسجيل. أي نص جديد بلا تسجيل أصلي مطابق يُرفض صراحة حتى
يصل تسجيل عمر نفسه لذلك النص — لا بديل مستنسخ صامت.

حزمة الصوت خارج المستودع (تسجيلات لا تُدفع أبدًا):
``~/workspace/studio-work/voice-clone/collab-omar/`` وفيها
``consent.txt`` (أول سطر ``consented``) ومجلد ``recordings/``
بأزواج ``<الاسم>.<صيغة>`` + ``<الاسم>.txt`` (نص التسجيل
الحرفي). التسجيل الوحيد المتاح عند كتابة هذا (2026-12-17)
هو قصة «عم صابر والدكان» ‏40.8 ثانية؛ لذلك لا يمكن سرد
قصة جديدة بصوت عمر حتى يصل تسجيل أصلي لها.

حل عنق زجاجة التسجيل (2026-12-21، «حل المشكلة»): المشكلة
لم تكن الصوت بل الاحتكاك — WAV فقط وتسمية يدوية ونص
مرافق يدوي وسكربت يُكتب يوم النشر فينتظر التسجيل. الحل
بلا كسر قاعدة الأصلي بس:
- جلسة واحدة مجمّعة: سكربتات أيام قادمة تُجمَّد مسبقًا في
  حزمة تسجيل واحدة (``make_recording_batch``) بنص ملقّن
  مرقّم، فيسجّلها عمر في جلسة واحدة قصيرة بدل انتظار يومي.
- رسالة واتساب الصوتية مقبولة كما هي: أي صيغة هاتف
  (ogg/opus/m4a/mp3/aac/flac/wav) تُحفظ بايتًا ببايت
  (``ingest_recording``) بلا إعادة ترميز ولا تعديل؛ فكّ
  الترميز عند التجميع فقط كأي ملف صوت.
- لا تسمية ولا نص مرافق بيده: التفريغ (Whisper) يُطابَق
  آليًا مع سكربتات الحزمة (``match_transcript``) فيُحفظ
  الزوج الصحيح وحده، والغامض يُرفض صراحة.
- مخزون أيام: ``batch_status`` يحسب كم فيديو مسجلًا جاهزًا
  وكم يومًا يغطي، فتُطلب الجلسة التالية قبل النفاد لا بعده.
"""
import contextlib
import hashlib
import json
import os
import re
import shutil
import tempfile
import unicodedata

try:
    from lib.paths import realpath
except ImportError:  # استيراد نسبي داخل حزمة lib
    from .paths import realpath

PACK_DIR = os.path.expanduser(
    "~/workspace/studio-work/voice-clone/collab-omar")
RECORDINGS_DIRNAME = "recordings"
ORIGINAL_ONLY = True
# اعتماد المستخدم 2026-12-17 «اعتمد الصوت ده في الفيديوهات»
# وتأكيده 2026-12-18 «اعتمد الصوت بدون مشاكل» (وهو عمر نفسه)،
# ثم قراره 2026-12-21 «خلي الصوت دائما عمر محسن»:
# عمر هو الراوي الدائم في كل فيديو، ضمن حد الأصلي بس —
# يُستخدم فقط بتسجيل أصلي مطابق للنص، وبلا تسجيل مطابق لا
# استنساخ ولا بديل Piper؛ يتوقف إنتاج الفيديو حتى يصل
# تسجيل عمر الأصلي للنص النهائي.
ADOPTED_IN_VIDEOS = True
SCRIPT_REQUIREMENT = (
    "كل سكربت جديد يحتاج تسجيل عمر محسن الأصلي للنص النهائي "
    "حرفيًا كما سيُنطق (الهوك + الجسم + العبرة، والسؤال الختامي "
    "إن وُجد في النص نفسه) بصوته كما هو بلا موسيقى وبلا تعديل. "
    "التسليم بأسهل طريق: رسالة صوتية واتساب لكل سكربت من حزمة "
    "الجلسة المجمّعة (أو ملف هاتف بأي صيغة)، بلا تسمية ولا نص "
    "مرافق بيده — المطابقة والحفظ في recordings/ آليان. أي تغيير "
    "في النص بعد التسجيل يحتاج إعادة تسجيل؛ وبلا تسجيل مطابق لا "
    "يُنتج الفيديو بصوت بديل ولا يُستنسخ الصوت.")
# صيغ تسجيل الهاتف/واتساب المقبولة كما هي (الأصل يُحفظ
# بايتًا ببايت؛ لا إعادة ترميز عند الاستقبال).
SUPPORTED_EXTS = (".wav", ".ogg", ".opus", ".m4a", ".mp3",
                  ".aac", ".flac")
# إيقاع عمر المقاس من «عم صابر والدكان»: 90 كلمة / 40.8ث.
WORDS_PER_SECOND = 2.2
# حد مطابقة التفريغ مع سكربت الحزمة (احتواء كلمات): دونها
# غموض يُرفض ولا يُحفظ زوج خاطئ.
MATCH_MIN_SCORE = 0.72


class OmarVoiceError(Exception):
    """خطأ في صوت عمر محسن (رسالته عربية)."""


_DIGIT_FOLD = str.maketrans(
    "٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")
_ORTHO_FOLD = str.maketrans({
    "أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا",
    "ة": "ه", "ى": "ي",
})


def _normalize(text):
    """تطبيع للمطابقة فقط: تشكيل/ترقيم/مسافات لا تغيّر الكلمات.

    فروق إملائية لا تغيّر النطق تُطوى أيضًا (أ/إ/آ←ا، ة←ه،
    ى←ي، والأرقام العربية المشرقية/الفارسية←لاتينية) حتى لا
    يفشل تسجيل مطابق لمجرد كتابة النص المرافق بصيغة أخرى —
    الكلمات نفسها تبقى شرطًا حرفيًا بعد الطي."""
    text = unicodedata.normalize("NFKC", str(text or ""))
    text = text.translate(_DIGIT_FOLD).translate(_ORTHO_FOLD)
    text = re.sub(r"[\u064b-\u065f\u0670\u0640]", "", text)
    text = re.sub(r"[^\w\s]", " ", text, flags=re.UNICODE)
    return " ".join(text.split()).casefold()


def _pack_path(pack_dir):
    try:
        return os.fspath(pack_dir)
    except TypeError:
        raise OmarVoiceError(
            "مسار حزمة صوت عمر محسن غير صالح: %r" % (pack_dir,))


def recordings(pack_dir=PACK_DIR):
    """قائمة (مسار التسجيل الأصلي، نصه) من مجلد recordings/.

    ملف .wav فارغ أو مجلد بهذا الاسم ليس تسجيلًا ويُتخطى؛
    ونص مرافق غير قابل للقراءة/الترميز خطأ صريح
    (OmarVoiceError) لا استثناء خام غامض."""
    pack_dir = _pack_path(pack_dir)
    folder = os.path.join(pack_dir, RECORDINGS_DIRNAME)
    found = []
    if not os.path.isdir(folder):
        return found
    try:
        names = sorted(os.listdir(folder))
    except OSError as e:
        raise OmarVoiceError(
            "تعذر قراءة مجلد تسجيلات عمر محسن %s: %s" % (folder, e))
    for name in names:
        if os.path.splitext(name)[1].lower() not in SUPPORTED_EXTS:
            continue
        wav = os.path.join(folder, name)
        if not os.path.isfile(wav) or os.path.getsize(wav) == 0:
            continue
        stem = os.path.splitext(wav)[0]
        txt = next((stem + ext for ext in (".txt", ".TXT")
                    if os.path.isfile(stem + ext)), None)
        if txt is None:
            continue
        try:
            with open(txt, encoding="utf-8-sig") as fh:
                transcript = fh.read().strip()
        except (OSError, UnicodeDecodeError) as e:
            raise OmarVoiceError(
                "نص تسجيل عمر محسن المرافق غير قابل للقراءة "
                "%s: %s" % (txt, e))
        if transcript:
            found.append((wav, transcript))
    return found


def check_pack(pack_dir=PACK_DIR):
    """تحقق من الموافقة ووجود تسجيل أصلي واحد على الأقل بنصه."""
    pack_dir = _pack_path(pack_dir)
    consent = os.path.join(pack_dir, "consent.txt")
    if not os.path.isfile(consent):
        raise OmarVoiceError(
            "حزمة صوت عمر محسن ناقصة: consent.txt غير موجود في %s"
            % pack_dir)
    try:
        with open(consent, encoding="utf-8-sig") as fh:
            first = fh.readline().strip()
    except (OSError, UnicodeDecodeError) as e:
        raise OmarVoiceError(
            "تعذر قراءة موافقة صوت عمر محسن %s: %s" % (consent, e))
    if first != "consented":
        raise OmarVoiceError(
            "موافقة صوت عمر محسن غير موثقة (consent.txt أول سطر "
            "يجب أن يكون consented) — لا استخدام بلا موافقة")
    if not recordings(pack_dir):
        raise OmarVoiceError(
            "لا يوجد تسجيل أصلي لعمر محسن بنصه في %s/%s — "
            "الأصلي فقط، بلا توليد أو استنساخ"
            % (pack_dir, RECORDINGS_DIRNAME))
    return True


def find_original(text, pack_dir=PACK_DIR):
    """مسار التسجيل الأصلي المطابق للنص، أو None.

    تسجيلان مختلفان بنفس النص = غموض صريح لا اختيار صامت
    لأولهما أبجديًا (قد يكون الأخذة القديمة) — يُرفض حتى
    يبقى تسجيل واحد، وresolve_adopted يرفض بالسبب."""
    wanted = _normalize(text)
    if not wanted:
        return None
    matches = [wav for wav, transcript in recordings(pack_dir)
               if _normalize(transcript) == wanted]
    if len(matches) > 1:
        raise OmarVoiceError(
            "تسجيلات أصلية متعددة لعمر محسن بنفس النص (%s) — "
            "اترك التسجيل المعتمد وحده في recordings/"
            % "، ".join(os.path.basename(m) for m in matches))
    return matches[0] if matches else None


def synthesize(text, out_path=None, timeout=None, pack_dir=PACK_DIR):
    """انسخ التسجيل الأصلي المطابق كما هو إلى out_path.

    الاسم باقٍ لتوافق المستدعين، لكن لا توليد هنا إطلاقًا:
    نسخ بايتات الملف الأصلي نفسه، بلا إعادة ترميز أو توحيد
    مستوى أو تغيير طبقة/إيقاع. نص بلا تسجيل مطابق = رفض.
    """
    if not text or not str(text).strip():
        raise OmarVoiceError("نص السرد فارغ")
    check_pack(pack_dir)
    source = find_original(text, pack_dir)
    if source is None:
        raise OmarVoiceError(
            "لا يوجد تسجيل أصلي لعمر محسن لهذا النص — "
            "الأصلي فقط بلا توليد أو استنساخ؛ يلزم تسجيل "
            "عمر نفسه للنص قبل استخدامه راويًا له")
    if out_path is not None:
        try:
            out_path = os.fspath(out_path)
        except TypeError:
            raise OmarVoiceError(
                "مسار مخرج صوت عمر محسن غير صالح: %r" % (out_path,))
    # بلا out_path: mkstemp (يُنشئ الملف ذرّيًا بصلاحيات
    # مقيدة) لا mktemp المهجور — اسمه متوقع وسباق روابط
    # رمزية في مجلد مؤقت مشترك.
    created_default = False
    if not out_path:
        fd, out_path = tempfile.mkstemp(
            prefix="omar-original-", suffix=".wav")
        os.close(fd)
        created_default = True
    out_path = realpath(out_path)
    if os.path.isdir(out_path):
        raise OmarVoiceError(
            "مسار مخرج صوت عمر محسن مجلد لا ملف: %s" % out_path)
    if realpath(source) == out_path:
        return out_path
    # نسخ ذري: ملف مؤقت بجوار الهدف ثم استبدال — فشل في
    # المنتصف لا يترك WAV مقطوعًا يبدو صالحًا.
    try:
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        fd, tmp = tempfile.mkstemp(
            prefix=".omar-original-", suffix=".wav",
            dir=os.path.dirname(out_path))
        os.close(fd)
        try:
            shutil.copyfile(source, tmp)
            os.replace(tmp, out_path)
        except BaseException:
            with contextlib.suppress(OSError):
                os.unlink(tmp)
            raise
    except OSError as e:
        if created_default:
            # لا نترك ملف mkstemp الفارغ يتظاهر بمخرج صالح.
            with contextlib.suppress(OSError):
                os.unlink(out_path)
        raise OmarVoiceError(
            "تعذر نسخ تسجيل عمر محسن الأصلي إلى %s: %s"
            % (out_path, e))
    return out_path


def resolve_adopted(text, pack_dir=PACK_DIR):
    """حسم الصوت الدائم لنص: عمر فقط إن وُجد تسجيله الأصلي
    المطابق؛ بلا تسجيل مطابق رفض صريح بمتطلب التسجيل — لا
    استنساخ ولا بديل Piper (قرار 2026-12-21 «خلي الصوت
    دائما عمر محسن»)."""
    try:
        check_pack(pack_dir)
        original = find_original(text, pack_dir)
    except OmarVoiceError as e:
        raise OmarVoiceError(
            "%s — %s" % (e, SCRIPT_REQUIREMENT))
    if original:
        return {"voice": "omar", "original": original,
                "fallback_reason": None,
                "recording_requirement": None}
    raise OmarVoiceError(
        "لا يوجد تسجيل أصلي لعمر محسن لهذا النص بعد — %s"
        % SCRIPT_REQUIREMENT)


# --- حل عنق زجاجة التسجيل (2026-12-21): جلسة مجمّعة +
# استقبال رسالة واتساب كما هي + مطابقة آلية + مخزون أيام ---

_SLUG_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$")


def estimate_seconds(text):
    """مدة نطق متوقعة بإيقاع عمر المقاس (2.2 كلمة/ثانية)."""
    words = len(str(text or "").split())
    return round(words / WORDS_PER_SECOND, 1) if words else 0.0


def _sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def ingest_recording(audio_path, text, slug, pack_dir=PACK_DIR):
    """استقبل تسجيل عمر الأصلي كما هو واحفظه زوجًا جاهزًا.

    أي صيغة هاتف/واتساب مقبولة؛ الملف يُنسخ بايتًا ببايت إلى
    ``recordings/<slug>.<ext>`` مع ``<slug>.txt`` بالنص الحرفي،
    بلا إعادة ترميز ولا تعديل مستوى/طبقة/إيقاع. إعادة استقبال
    نفس البايتات idempotent؛ بايتات مختلفة لنفس slug تُرفض
    صراحة (أخذة جديدة تحتاج slug جديدًا، لا كتابة فوق أصل).
    يرجع مسار التسجيل المحفوظ."""
    if not slug or not _SLUG_RE.match(str(slug)):
        raise OmarVoiceError("اسم تسجيل غير صالح: %r" % (slug,))
    if not text or not str(text).strip():
        raise OmarVoiceError("نص التسجيل فارغ")
    try:
        audio_path = os.fspath(audio_path)
    except TypeError:
        raise OmarVoiceError(
            "مسار التسجيل غير صالح: %r" % (audio_path,))
    ext = os.path.splitext(audio_path)[1].lower()
    if ext not in SUPPORTED_EXTS:
        raise OmarVoiceError(
            "صيغة تسجيل غير مدعومة %r — المقبول: %s"
            % (ext, " ".join(SUPPORTED_EXTS)))
    if not os.path.isfile(audio_path) \
            or os.path.getsize(audio_path) == 0:
        raise OmarVoiceError(
            "ملف التسجيل غير موجود أو فارغ: %s" % audio_path)
    pack_dir = _pack_path(pack_dir)
    folder = os.path.join(pack_dir, RECORDINGS_DIRNAME)
    os.makedirs(folder, exist_ok=True)
    dest = os.path.join(folder, slug + ext)
    txt_dest = os.path.join(folder, slug + ".txt")
    if os.path.isfile(dest):
        if _sha256(dest) != _sha256(audio_path):
            raise OmarVoiceError(
                "تسجيل مختلف محفوظ أصلًا باسم %s — الأصل لا "
                "يُكتب فوقه؛ أعد الاستقبال باسم جديد" % slug)
    else:
        fd, tmp = tempfile.mkstemp(
            prefix=".omar-ingest-", suffix=ext, dir=folder)
        os.close(fd)
        try:
            shutil.copyfile(audio_path, tmp)
            if _sha256(tmp) != _sha256(audio_path):
                raise OmarVoiceError(
                    "بصمة التسجيل المستقبَل لا تطابق الأصل")
            os.replace(tmp, dest)
        except BaseException:
            with contextlib.suppress(OSError):
                os.unlink(tmp)
            raise
    # النص المرافق: كتابة ذرية، ولا كتابة فوق نص مختلف.
    wanted = str(text).strip() + "\n"
    if os.path.isfile(txt_dest):
        with open(txt_dest, encoding="utf-8-sig") as fh:
            if _normalize(fh.read()) != _normalize(wanted):
                raise OmarVoiceError(
                    "نص مرافق مختلف محفوظ أصلًا باسم %s.txt"
                    % slug)
    else:
        fd, tmp = tempfile.mkstemp(
            prefix=".omar-ingest-", suffix=".txt", dir=folder)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                fh.write(wanted)
            os.replace(tmp, txt_dest)
        except BaseException:
            with contextlib.suppress(OSError):
                os.unlink(tmp)
            raise
    return dest


def match_transcript(transcript, scripts):
    """طابِق تفريغ رسالة صوتية مع سكربتات الحزمة آليًا.

    ``scripts``: قائمة dict فيها slug/text (أو أزواج). الدرجة
    احتواء كلمات السكربت في التفريغ بعد التطبيع نفسه. يرجع
    {"slug", "score", "runner_up"} عند تطابق واثق وحيد، ويرفض
    (OmarVoiceError) عند الغموض أو ضعف الدرجة — لا زوج خاطئ
    صامت أبدًا."""
    heard = _normalize(transcript).split()
    if not heard:
        raise OmarVoiceError("تفريغ التسجيل فارغ — لا مطابقة")
    heard_set = set(heard)
    scored = []
    for item in scripts or []:
        if isinstance(item, dict):
            slug, text = item.get("slug"), item.get("text", "")
        else:
            slug, text = item
        words = _normalize(text).split()
        if not slug or not words:
            continue
        hits = sum(1 for w in words if w in heard_set)
        scored.append((hits / len(words), slug))
    if not scored:
        raise OmarVoiceError("لا سكربتات صالحة للمطابقة")
    scored.sort(reverse=True)
    best_score, best_slug = scored[0]
    runner = scored[1][0] if len(scored) > 1 else 0.0
    if best_score < MATCH_MIN_SCORE:
        raise OmarVoiceError(
            "تفريغ التسجيل لا يطابق أي سكربت بثقة (أعلى درجة "
            "%.2f، الحد %.2f) — أعد التسجيل أو سمِّ السكربت"
            % (best_score, MATCH_MIN_SCORE))
    if runner >= best_score - 0.05:
        raise OmarVoiceError(
            "تفريغ التسجيل غامض بين سكربتين (%.2f مقابل %.2f) "
            "— لا حفظ بلا حسم" % (best_score, runner))
    return {"slug": best_slug, "score": round(best_score, 3),
            "runner_up": round(runner, 3)}


def make_recording_batch(items, batch_dir, title="جلسة تسجيل عمر"):
    """ابنِ حزمة جلسة تسجيل واحدة لسكربتات مجمّدة مسبقًا.

    ``items``: [{"slug", "title", "slot", "text"}]. يكتب
    ``manifest.json`` + ``teleprompter.txt`` (مرقّم، عبارة في
    سطر، مدة متوقعة لكل سكربت والجلسة كلها) + ``<slug>.txt``
    لكل سكربت. النص مجمّد من لحظة الحزمة: أي تغيير بعده
    سكربت جديد في حزمة جديدة. يرجع ملخص الحزمة."""
    items = list(items or [])
    if not items:
        raise OmarVoiceError("حزمة تسجيل فارغة")
    seen = set()
    clean = []
    for item in items:
        slug = str(item.get("slug") or "")
        text = str(item.get("text") or "").strip()
        if not _SLUG_RE.match(slug) or slug in seen:
            raise OmarVoiceError(
                "اسم سكربت غير صالح أو مكرر: %r" % slug)
        if not text:
            raise OmarVoiceError("سكربت %s فارغ" % slug)
        seen.add(slug)
        clean.append({
            "slug": slug,
            "title": str(item.get("title") or slug),
            "slot": str(item.get("slot") or ""),
            "text": text,
            "words": len(text.split()),
            "est_seconds": estimate_seconds(text),
        })
    os.makedirs(batch_dir, exist_ok=True)
    total = round(sum(i["est_seconds"] for i in clean), 1)
    manifest = {"title": title, "items": clean,
                "total_est_seconds": total,
                "voice": "omar-original-only",
                "delivery": "رسالة صوتية واتساب لكل سكربت "
                            "بالترتيب، بلا تسمية"}
    with open(os.path.join(batch_dir, "manifest.json"), "w",
              encoding="utf-8") as fh:
        json.dump(manifest, fh, ensure_ascii=False, indent=1,
                  allow_nan=False)
        fh.write("\n")
    lines = [title,
             "سجّل كل سكربت رسالة صوتية واتساب لوحده، بالترتيب، "
             "في مكان هادئ وبلا موسيقى. ما تسمّيش الملفات — "
             "المطابقة عندنا آلية.",
             "الجلسة كلها نحو %d دقيقة كلام (%d سكربت)."
             % (max(1, round(total / 60)), len(clean)), ""]
    for n, item in enumerate(clean, 1):
        lines.append("—— %d) %s%s (نحو %d ثانية) ——" % (
            n, item["title"],
            (" — " + item["slot"]) if item["slot"] else "",
            round(item["est_seconds"])))
        lines.extend(s.strip() for s in
                     re.split(r"(?<=[.!؟?])\s+", item["text"])
                     if s.strip())
        lines.append("")
        with open(os.path.join(batch_dir, item["slug"] + ".txt"),
                  "w", encoding="utf-8") as fh:
            fh.write(item["text"] + "\n")
    with open(os.path.join(batch_dir, "teleprompter.txt"), "w",
              encoding="utf-8") as fh:
        fh.write("\n".join(lines))
    return {"batch_dir": batch_dir, "count": len(clean),
            "total_est_seconds": total,
            "slugs": [i["slug"] for i in clean]}


def batch_status(batch_dir, pack_dir=PACK_DIR, videos_per_day=3):
    """حالة حزمة: المسجّل جاهزًا والمفقود ومخزون الأيام.

    فيديو «جاهز صوتيًا» = تسجيل أصلي مطابق لنصه في
    recordings/. ``days_cover`` = الجاهز / فيديوهات اليوم،
    فتُطلب الجلسة التالية قبل النفاد."""
    manifest_path = os.path.join(batch_dir, "manifest.json")
    try:
        with open(manifest_path, encoding="utf-8") as fh:
            manifest = json.load(fh)
    except (OSError, ValueError) as e:
        raise OmarVoiceError(
            "مانيفست حزمة التسجيل غير قابل للقراءة %s: %s"
            % (manifest_path, e))
    ready, missing = [], []
    for item in manifest.get("items", []):
        try:
            found = find_original(item.get("text", ""), pack_dir)
        except OmarVoiceError:
            found = None
        (ready if found else missing).append(item.get("slug"))
    per_day = (videos_per_day
               if type(videos_per_day) in (int, float)
               and videos_per_day > 0 else 3)
    return {"ready": ready, "missing": missing,
            "ready_count": len(ready),
            "missing_count": len(missing),
            "days_cover": round(len(ready) / per_day, 1)}

# --- إنذار مخزون مبكر (2026-12-23، حلقة التحسين الذاتي):
# في 22 ديسمبر فاتت مواعيد القصص الثلاثة (09:00 و15:00
# و20:30) لأن مخزون تسجيل عمر كان فارغًا (0/6)، واكتشف
# كل موعد الفراغ عند وقته. batch_status كان موجودًا لكنه
# لم يصل لخطة اليوم؛ الإنذار يظهر قبل أول موعد ويسمّي
# أصغر خطوة تالية (أول سكربت مفقود) بدل تقرير كل موعد ---

def stock_alert(status, videos_per_day=3):
    """حكم مخزون التسجيل من batch_status: مستوى + خطوة تالية.

    critical: لا فيديو جاهزًا صوتيًا اليوم. warn: جاهز أقل
    من يوم نشر. notice: يوم واحد فقط، اطلب الجلسة التالية
    الآن. ok: يومان فأكثر. أول سكربت مفقود هو أصغر خطوة
    تالية تُسمّى بالاسم، لا طلب الجلسة كلها."""
    raw = status if isinstance(status, dict) else {}
    ready = raw.get("ready_count")
    ready = ready if type(ready) is int and ready >= 0 else 0
    missing = [str(s) for s in (raw.get("missing") or []) if s]
    per_day = (videos_per_day
               if type(videos_per_day) in (int, float)
               and videos_per_day > 0 else 3)
    days = round(ready / per_day, 1)
    if ready == 0:
        level = "critical"
    elif days < 1:
        level = "warn"
    elif days < 2:
        level = "notice"
    else:
        level = "ok"
    nxt = missing[0] if missing else None
    if level == "critical":
        detail = ("مخزون تسجيل عمر فارغ (0 جاهز) — مواعيد "
                  "القصص اليوم بلا فيديو حتى يصل تسجيل"
                  + ("؛ أصغر خطوة: سجّل «%s» وحده الآن" % nxt
                     if nxt else ""))
    elif level == "warn":
        detail = ("مخزون تسجيل عمر %d جاهز فقط (%.1f يوم) — "
                  "مواعيد اليوم غير مغطاة كلها" % (ready, days)
                  + ("؛ التالي «%s»" % nxt if nxt else ""))
    elif level == "notice":
        detail = ("مخزون تسجيل عمر يغطي %.1f يوم — اطلب "
                  "جلسة التسجيل التالية قبل النفاد" % days)
    else:
        detail = ("مخزون تسجيل عمر سليم: %d جاهز (%.1f يوم)"
                  % (ready, days))
    return {"level": level, "ready_count": ready,
            "missing_count": len(missing),
            "days_cover": days, "next_missing": nxt,
            "detail_ar": detail}


def latest_batch_status(pack_dir=PACK_DIR, videos_per_day=3):
    """حالة أحدث حزمة تسجيل (recording-batch-*) + إنذارها.

    يرجع None إن لم توجد حزمة أصلًا — الغياب يُسمّى ولا
    يُخترع مخزون. قراءة فقط، بلا شبكة."""
    pack_dir = _pack_path(pack_dir)
    try:
        names = sorted(os.listdir(pack_dir))
    except OSError:
        return None
    batches = [n for n in names
               if n.startswith("recording-batch-")
               and os.path.isfile(os.path.join(
                   pack_dir, n, "manifest.json"))]
    if not batches:
        return None
    batch_dir = os.path.join(pack_dir, batches[-1])
    status = batch_status(batch_dir, pack_dir=pack_dir,
                          videos_per_day=videos_per_day)
    alert = stock_alert(status, videos_per_day=videos_per_day)
    return {"batch_dir": batch_dir, "status": status,
            "alert": alert, "detail_ar": alert["detail_ar"]}
