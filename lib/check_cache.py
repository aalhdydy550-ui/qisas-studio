#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""كاش نتيجة فحص الجودة ببصمة ملف (تحسينات UX — بند 3).

حتى لا يعيد ``publish --dry-run`` (أو ``check`` المتكرر)
المسح الكامل على فيديو لم يتغير: نتيجة ``lib.check.
run_checks`` تُحفَظ JSON في مجلد كاش **خارج المستودع**
وتُستعاد ما دامت بصمة الملف مطابقة.

البصمة (لا الحجم وحده ولا mtime وحده):

- حجم الملف + ``mtime_ns`` + sha256 جزئي (أول 64KiB
  ووسطها وآخرها + الحجم) — استبدال بنفس الحجم وmtime
  محفوظ يُكتشف ما دام أيٌّ من المقاطع الثلاثة تغيّر.
- بصمة ملف ASS المرافق إن وُجد (أو علامة غيابه إن مُرّر
  صراحةً) — تغيير الكابشن وحده يُبطل الكاش.
- خيارات الفحص المؤثرة في النتيجة (long/cut/quick ونصوص
  التشابه ومدوّنته) بصيغة قانونية مهشّرة.
- ``CACHE_VERSION``: ارفعها عند أي تغيير في منطق الفحص
  يغيّر النتيجة على الملف نفسه، فتُبطل كل المدخلات القديمة.

مجلد الكاش: وسيط صريح ← ``QISAS_CHECK_CACHE_DIR`` ←
``$XDG_CACHE_HOME/qisas-studio/check`` ←
``~/.cache/qisas-studio/check``. والتعطيل الكامل بمتغير
``QISAS_NO_CHECK_CACHE`` (قيمة صادقة) أو ``use_cache=False``
عند المتصل.

أمان/متانة: الكاش زينة سرعة لا مصدر حقيقة — أي عطل قراءة
أو كتابة أو JSON تالف يرجع «لا إصابة» ويُعاد المسح، ولا
يرفع استثناءً أبدًا. الكتابة ذرّية (ملف مؤقت + os.replace)
وتقليم أقدم المدخلات عند تجاوز السقف.
"""
import hashlib
import json
import os
import tempfile
import time

# ارفعها عند تغيير منطق الفحص بما يغيّر النتيجة على ملف ثابت.
CACHE_VERSION = 1
CACHE_DIR_ENV = "QISAS_CHECK_CACHE_DIR"
NO_CACHE_ENV = "QISAS_NO_CHECK_CACHE"
_FALSEY = ("", "0", "false", "no", "off")
_CHUNK = 64 * 1024
_MAX_ENTRIES = 200
_MAX_AGE_SECONDS = 30 * 24 * 3600


def cache_disabled(environ=None):
    """هل الكاش معطَّل بمتغير البيئة؟"""
    env = os.environ if environ is None else environ
    value = env.get(NO_CACHE_ENV)
    return (value is not None
            and str(value).strip().lower() not in _FALSEY)


def cache_dir(explicit=None, environ=None):
    """مجلد الكاش (خارج المستودع دائمًا ما لم يُمرَّر صراحةً)."""
    if explicit:
        return os.path.abspath(os.path.expanduser(explicit))
    env = os.environ if environ is None else environ
    override = env.get(CACHE_DIR_ENV)
    if override:
        return os.path.abspath(os.path.expanduser(override))
    xdg = env.get("XDG_CACHE_HOME")
    base = (os.path.abspath(os.path.expanduser(xdg)) if xdg
            else os.path.join(os.path.expanduser("~"), ".cache"))
    return os.path.join(base, "qisas-studio", "check")


def _partial_sha256(path, size):
    """sha256 لأول الملف ووسطه وآخره (64KiB لكل مقطع) + حجمه."""
    h = hashlib.sha256()
    h.update(str(size).encode("ascii"))
    with open(path, "rb") as f:
        for offset in (0, max(0, size // 2 - _CHUNK // 2),
                       max(0, size - _CHUNK)):
            f.seek(offset)
            h.update(f.read(_CHUNK))
    return h.hexdigest()


def file_fingerprint(path):
    """بصمة ملف واحد: {size, mtime_ns, sha256 جزئي}.

    يرفع OSError إن غاب الملف — المتصل يقرر (في run_checks
    يُترك المسح نفسه يرفع CheckError العربية).
    """
    st = os.stat(path)
    return {"size": st.st_size, "mtime_ns": st.st_mtime_ns,
            "sha256": _partial_sha256(path, st.st_size)}


def _text_hash(text):
    if not text:
        return None
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def fingerprint(video_path, ass_path=None, options=None):
    """بصمة كاملة لطلب فحص: فيديو + ASS مرافق + خيارات.

    ``options`` قاموس الخيارات المؤثرة (long_mode/cut_mode/
    quick/title/story_text/caption_text/similarity_corpus)
    — النصوص تُهشَّر ولا تُحفَظ، ومدوّنة التشابه تُبصَم
    كملف إن وُجدت. يرفع OSError إن غاب الفيديو.
    """
    options = dict(options or {})
    corpus = options.pop("similarity_corpus", None)
    canonical = {
        "long_mode": bool(options.get("long_mode")),
        "cut_mode": bool(options.get("cut_mode")),
        "quick": bool(options.get("quick")),
        "title_sha256": _text_hash(options.get("title")),
        "story_sha256": _text_hash(options.get("story_text")),
        "caption_sha256": _text_hash(options.get("caption_text")),
        "corpus": None,
    }
    if corpus and os.path.isfile(corpus):
        try:
            canonical["corpus"] = file_fingerprint(corpus)
        except OSError:
            canonical["corpus"] = "unreadable"
    elif corpus:
        canonical["corpus"] = "missing"
    ass_fp = None
    if ass_path:
        if os.path.isfile(ass_path):
            try:
                ass_fp = file_fingerprint(ass_path)
            except OSError:
                ass_fp = "unreadable"
        else:
            ass_fp = "missing"
    return {"version": CACHE_VERSION,
            "video": file_fingerprint(video_path),
            "ass": ass_fp,
            "options": canonical}


def cache_key(fp):
    """مفتاح ملف الكاش من بصمة: sha256 لصيغتها القانونية."""
    raw = json.dumps(fp, sort_keys=True, ensure_ascii=False, allow_nan=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _entry_path(fp, explicit_dir=None, environ=None):
    return os.path.join(cache_dir(explicit_dir, environ),
                        cache_key(fp) + ".json")


def get(fp, explicit_dir=None, environ=None):
    """نتيجة محفوظة لبصمة، أو None (غياب/تلف/تعطيل/عدم تطابق)."""
    if cache_disabled(environ):
        return None
    try:
        with open(_entry_path(fp, explicit_dir, environ),
                  encoding="utf-8") as f:
            entry = json.load(f)
    except (OSError, ValueError):
        return None
    if not isinstance(entry, dict):
        return None
    if entry.get("version") != CACHE_VERSION:
        return None
    if entry.get("fingerprint") != fp:
        return None
    result = entry.get("result")
    if not isinstance(result, dict) or "checks" not in result \
            or "passed" not in result:
        return None
    return result


def _prune(directory):
    """قلّم أقدم المدخلات فوق السقف أو العمر (أفضل جهد)."""
    try:
        names = [n for n in os.listdir(directory)
                 if n.endswith(".json")]
        entries = []
        now = time.time()
        for name in names:
            path = os.path.join(directory, name)
            try:
                entries.append((os.path.getmtime(path), path))
            except OSError:
                continue
        entries.sort()
        for mtime, path in entries:
            if now - mtime > _MAX_AGE_SECONDS:
                try:
                    os.unlink(path)
                except OSError:
                    pass
        excess = len(entries) - _MAX_ENTRIES
        for _mtime, path in entries[:max(0, excess)]:
            try:
                os.unlink(path)
            except OSError:
                pass
    except OSError:
        pass


def put(fp, result, explicit_dir=None, environ=None):
    """احفظ نتيجة لبصمة ذرّيًا. يرجع True عند النجاح، ولا يرفع."""
    if cache_disabled(environ):
        return False
    directory = cache_dir(explicit_dir, environ)
    entry = {"version": CACHE_VERSION, "fingerprint": fp,
             "stored_at": int(time.time()), "result": result}
    try:
        os.makedirs(directory, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=directory, suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(entry, f, ensure_ascii=False, allow_nan=False)
            os.replace(tmp, _entry_path(fp, explicit_dir, environ))
        except BaseException:
            try:
                os.unlink(tmp)
            except OSError:
                pass
            raise
    except (OSError, TypeError, ValueError):
        return False
    _prune(directory)
    return True
