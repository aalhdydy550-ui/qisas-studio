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
from collections import OrderedDict

# ارفعها عند تغيير منطق الفحص بما يغيّر النتيجة على ملف ثابت.
CACHE_VERSION = 1
CACHE_DIR_ENV = "QISAS_CHECK_CACHE_DIR"
NO_CACHE_ENV = "QISAS_NO_CHECK_CACHE"
_FALSEY = ("", "0", "false", "no", "off")
_CHUNK = 64 * 1024
_MAX_ENTRIES = 200
_MAX_AGE_SECONDS = 30 * 24 * 3600
# سقف حجم كلي لكاش القرص وكاش الأصول الساخنة: الساخن فقط
# يبقى قريبًا، والبارد يُخلَى LRU ويُحمَّل عند الطلب.
MAX_TOTAL_BYTES = 64 * 1024 * 1024
HOT_ASSET_MAX_BYTES = 32 * 1024 * 1024


class HotAssetCache:
    """كاش أصول ساخنة محدود بإخلاء LRU بسقف حجم صريح.

    قوالب/مشاهد/مؤثرات ساخنة تبقى في الذاكرة؛ عند تجاوز
    سقف البايتات أو العدد يُخلَى الأقل استخدامًا مؤخرًا.
    أصل أكبر من السقف وحده يُرفض ولا يطرد كل شيء.
    """

    def __init__(self, max_bytes=HOT_ASSET_MAX_BYTES,
                 max_entries=_MAX_ENTRIES):
        for name, value in (("max_bytes", max_bytes),
                            ("max_entries", max_entries)):
            if type(value) is not int or value < 1:
                raise ValueError("%s: عدد صحيح موجب" % name)
        self.max_bytes = max_bytes
        self.max_entries = max_entries
        self._items = OrderedDict()
        self._bytes = 0
        self.hits = 0
        self.misses = 0
        self.evictions = 0

    def put(self, key, data):
        if not isinstance(data, (bytes, bytearray)):
            raise ValueError("data: بايتات الأصل")
        payload = bytes(data)
        if len(payload) > self.max_bytes:
            return False
        old = self._items.pop(key, None)
        if old is not None:
            self._bytes -= len(old)
        self._items[key] = payload
        self._bytes += len(payload)
        while self._bytes > self.max_bytes \
                or len(self._items) > self.max_entries:
            _key, evicted = self._items.popitem(last=False)
            self._bytes -= len(evicted)
            self.evictions += 1
        return key in self._items

    def get(self, key):
        payload = self._items.get(key)
        if payload is None:
            self.misses += 1
            return None
        self._items.move_to_end(key)
        self.hits += 1
        return payload

    def stats(self):
        return {"entries": len(self._items),
                "bytes": self._bytes,
                "max_bytes": self.max_bytes,
                "max_entries": self.max_entries,
                "hits": self.hits, "misses": self.misses,
                "evictions": self.evictions,
                "keys_lru_to_mru": list(self._items)}


def prune_directory(directory, max_entries=_MAX_ENTRIES,
                    max_total_bytes=MAX_TOTAL_BYTES,
                    max_age_seconds=_MAX_AGE_SECONDS):
    """قلّم كاش قرص: عمر ثم عدد ثم حجم، الأقدم (LRU) أولًا."""
    evicted = 0
    try:
        names = [n for n in os.listdir(directory)
                 if n.endswith(".json")]
    except OSError:
        return 0
    entries = []
    for name in names:
        path = os.path.join(directory, name)
        try:
            st = os.stat(path)
        except OSError:
            continue
        entries.append([st.st_mtime, st.st_size, path])
    entries.sort()
    now = time.time()
    kept = []
    for mtime, size, path in entries:
        if now - mtime > max_age_seconds:
            try:
                os.unlink(path)
                evicted += 1
            except OSError:
                kept.append([mtime, size, path])
        else:
            kept.append([mtime, size, path])
    while len(kept) > max_entries:
        _mtime, _size, path = kept.pop(0)
        try:
            os.unlink(path)
            evicted += 1
        except OSError:
            break
    total = sum(size for _m, size, _p in kept)
    while kept and total > max_total_bytes:
        _mtime, size, path = kept.pop(0)
        try:
            os.unlink(path)
            evicted += 1
            total -= size
        except OSError:
            break
    return evicted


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
    """قلّم أقدم المدخلات فوق سقف العمر/العدد/الحجم (LRU)."""
    prune_directory(directory)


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
