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
بأزواج ``<الاسم>.wav`` + ``<الاسم>.txt`` (نص التسجيل
الحرفي). التسجيل الوحيد المتاح عند كتابة هذا (2026-12-17)
هو قصة «عم صابر والدكان» ‏40.8 ثانية؛ لذلك لا يمكن سرد
قصة جديدة بصوت عمر حتى يصل تسجيل أصلي لها.
"""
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
# وتأكيده 2026-12-18 «اعتمد الصوت بدون مشاكل» (وهو عمر نفسه):
# عمر هو الراوي المعتمد أولًا في كل فيديو، ضمن حد الأصلي بس —
# يُستخدم فقط بتسجيل أصلي مطابق للنص، وبلا تسجيل مطابق لا
# استنساخ ولا توقف: يرجع الخط تلقائيًا إلى Piper حتى لا
# يتوقف النشر، ويُسجَّل أن السكربت يحتاج تسجيل عمر الأصلي.
ADOPTED_IN_VIDEOS = True
SCRIPT_REQUIREMENT = (
    "كل سكربت جديد يحتاج تسجيل عمر محسن الأصلي للنص النهائي "
    "حرفيًا كما سيُنطق (الهوك + الجسم + العبرة، والسؤال الختامي "
    "إن وُجد في النص نفسه)، ملف WAV واحد بصوته كما هو بلا "
    "موسيقى وبلا تعديل، مع ملف .txt بنفس الاسم فيه النص "
    "الحرفي، يُسلَّمان هنا أو عبر مجلد التعاون ثم recordings/ في حزمة "
    "الصوت. أي تغيير في النص بعد التسجيل يحتاج إعادة تسجيل؛ "
    "وبلا تسجيل مطابق يُستخدم Piper مؤقتًا ولا يُستنسخ الصوت.")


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
    (OmarVoiceError) لا استثناء خام يكسر رجوع Piper."""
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
        if not name.lower().endswith(".wav"):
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
    يبقى تسجيل واحد، وresolve_adopted يرجع لـPiper بالسبب."""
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
            try:
                os.unlink(tmp)
            except OSError:
                pass
            raise
    except OSError as e:
        if created_default:
            # لا نترك ملف mkstemp الفارغ يتظاهر بمخرج صالح.
            try:
                os.unlink(out_path)
            except OSError:
                pass
        raise OmarVoiceError(
            "تعذر نسخ تسجيل عمر محسن الأصلي إلى %s: %s"
            % (out_path, e))
    return out_path


def resolve_adopted(text, pack_dir=PACK_DIR):
    """حسم الصوت المعتمد لنص: عمر إن وُجد تسجيله الأصلي
    المطابق، وإلا Piper مع سبب صريح ومتطلب التسجيل — لا
    استنساخ ولا صمت عن البديل."""
    try:
        check_pack(pack_dir)
        original = find_original(text, pack_dir)
    except OmarVoiceError as e:
        return {"voice": "piper", "original": None,
                "fallback_reason": str(e),
                "recording_requirement": SCRIPT_REQUIREMENT}
    if original:
        return {"voice": "omar", "original": original,
                "fallback_reason": None,
                "recording_requirement": None}
    return {"voice": "piper", "original": None,
            "fallback_reason": (
                "لا يوجد تسجيل أصلي لعمر محسن لهذا النص بعد"),
            "recording_requirement": SCRIPT_REQUIREMENT}
