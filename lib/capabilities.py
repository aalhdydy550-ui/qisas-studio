#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""ملف قدرات آلي — `lib/capabilities.py` (المرحلة 6، جولة CLI-Anything).

يلخّص شروط التشغيل الهشّة من قسم «الحدود» في ``README-AR.md``
في ملف بيانات واحد (``lib/capabilities.json``) — إدخال
واحد لكل نقطة في القسم، لا قدرات مخترعة خارجه:

``{"id", "description", "status", "command"}`` حيث ``status``
واحد من ``supported``/``partial``/``not-supported``، و``command``
أمر CLI المرتبط أو ``null`` إن لم يكن للنقطة أمر واحد.

النمط نفسه في ``lib/plugin_registry.py``: تحميل مخبأ مرة
واحدة، ونسخ عند الإرجاع، والمعرّف المجهول يرجع ``None``
بلا استثناء.

خريطة مقاسات التوليد المركزية (جولة أنماط المشاريع
v0.1.68 — flow-agent §9.3.2): نسبة العرض الافتراضية
``9:16`` في كل القوالب والإعدادات، والأفقي ``16:9`` خيار
صريح؛ وخريطة واحدة ``GENERATION_SIZES`` يستخدمها كل
مولّد بدل قيم مبعثرة — وهي مقاسات **التوليد**، أما مقاس
الريندر النهائي للريلز فيبقى ``720×1280``
(``RENDER_SIZE``). صور إطار البداية افتراضيًا
``1024×1792`` (مقاس ``9:16`` في الخريطة). الخريطة محفوظة
في ``lib/capabilities.json`` كمفاتيح علوية منفصلة
(``generation_sizes`` / ``default_aspect_ratio`` /
``render_size``) — لا كإدخالات قدرات، لأن قائمة
القدرات محصورة بنقاط قسم «الحدود» (11 إدخالًا).

من الصفر بالكامل — بلا كود منسوخ من أي مستودع.
"""
import json
import os

STATUSES = ("supported", "partial", "not-supported")

# --- خريطة مقاسات التوليد المركزية (9:16 افتراضيًا) ---
# مقاسات التوليد لا مقاس الريندر النهائي (720×1280).
DEFAULT_ASPECT_RATIO = "9:16"

GENERATION_SIZES = {
    "9:16": {"width": 1024, "height": 1792},
    "16:9": {"width": 1792, "height": 1024},
    "1:1": {"width": 1024, "height": 1024},
    "4:3": {"width": 1365, "height": 1024},
    "3:4": {"width": 1024, "height": 1365},
}

# مقاس الريندر النهائي للريلز — ثابت لا يتغير بخريطة التوليد.
RENDER_SIZE = {"width": 720, "height": 1280}

# مقاس إطار البداية الافتراضي (عمودي 9:16 من الخريطة).
FIRST_FRAME_SIZE = {"width": 1024, "height": 1792}

_DATA_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                          "capabilities.json")
_DATA = None


def _load_data():
    """اقرأ ملف البيانات مرة واحدة (نسخة مخبأة)."""
    global _DATA
    if _DATA is None:
        with open(_DATA_PATH, "r", encoding="utf-8") as fh:
            _DATA = json.load(fh)
    return _DATA


def list_capabilities():
    """اسرد كل القدرات (نسخًا — تعديلها لا يغيّر الملف)."""
    return [dict(entry)
            for entry in _load_data().get("capabilities", [])]


def get_capability(cap_id):
    """ارجع قدرة بمعرّفها، أو None إن لم توجد.

    المعرّف غير النصي أو الفارغ أو المجهول يرجع ``None``
    بلا استثناء.
    """
    if not isinstance(cap_id, str):
        return None
    cap_id = cap_id.strip()
    if not cap_id:
        return None
    for entry in _load_data().get("capabilities", []):
        if entry.get("id") == cap_id:
            return dict(entry)
    return None


def check_commands(schema):
    """تحقق أن كل ``command`` غير فارغ في الملف موجود في المخطط.

    يرجع ``{"ok", "missing", "detail"}`` حيث ``missing``
    قائمة ``{"id", "command"}`` للقدرات التي يشير أمرها
    لأمر غير موجود في المخطط (``command: null`` يُتخطى —
    لا أمر واحد لتلك النقطة). مخطط ليس قاموسًا يُعامل
    كمخطط بلا أوامر (``ok: False``) بلا استثناء.
    """
    if not isinstance(schema, dict):
        names = set()
    else:
        names = {entry.get("name")
                 for entry in schema.get("commands") or []
                 if isinstance(entry, dict)}
    missing = [{"id": entry.get("id"), "command": entry.get("command")}
               for entry in _load_data().get("capabilities", [])
               if entry.get("command") and entry["command"] not in names]
    if not missing:
        return {"ok": True, "missing": [],
                "detail": "كل أوامر القدرات موجودة في المخطط"}
    return {"ok": False, "missing": missing,
            "detail": "أوامر قدرات غير موجودة في المخطط: %s"
                      % ", ".join("%s (%s)" % (m["id"], m["command"])
                                  for m in missing)}


# --- خريطة مقاسات التوليد المركزية (جولة أنماط v0.1.68) ---

def generation_sizes():
    """خريطة المقاسات كلها (نسخ — تعديلها لا يغيّر الثوابت)."""
    return {ratio: dict(size)
            for ratio, size in GENERATION_SIZES.items()}


def generation_size(aspect_ratio=None):
    """مقاس التوليد لنسبة معطاة ({"width", "height"}).

    الافتراضي (None أو سلسلة فارغة) هو ``9:16``. النسبة
    المجهولة تُرفض بخطأ عربي — بلا تحويل صامت إلى نسبة
    أخرى (قاعدة التحقق الصارم قبل أي صرف).
    """
    if aspect_ratio is None or (isinstance(aspect_ratio, str)
                                and not aspect_ratio.strip()):
        aspect_ratio = DEFAULT_ASPECT_RATIO
    if not isinstance(aspect_ratio, str) \
            or aspect_ratio.strip() not in GENERATION_SIZES:
        raise ValueError(
            "نسبة أبعاد غير مدعومة: %s (الصالح: %s)"
            % (aspect_ratio,
               "، ".join(sorted(GENERATION_SIZES))))
    return dict(GENERATION_SIZES[aspect_ratio.strip()])


def default_generation_size():
    """مقاس التوليد الافتراضي: 1024×1792 (عمودي 9:16)."""
    return dict(GENERATION_SIZES[DEFAULT_ASPECT_RATIO])


def render_size():
    """مقاس الريندر النهائي للريلز: 720×1280 (ثابت)."""
    return dict(RENDER_SIZE)


def first_frame_size():
    """مقاس إطار البداية الافتراضي: 1024×1792 (عمودي 9:16)."""
    return dict(FIRST_FRAME_SIZE)



# --- أنماط JellyKit/مدفوع-مقابل-مجاني من الصفر (23 ديسمبر 2026) ---
# المصدر: studio-work/jellykit-paid-vs-free-2026-12-23/REPORT-AR.md
# لا تثبيت ولا أمر جديد: موجّه ملف مسحوب وفهرس مقروء آليًا
# متزامن مع الأوامر الفعلية وبوابة حفظ بمنفعة مسماة، كلها
# داخل الموجود وفشلها مغلق.

# موجّه «اسحب أي ملف»: امتداد ← (أمر فعلي واحد، مهمة واحدة).
# أداة واحدة مهمة واحدة — لا قائمة خيارات تربك، والمجهول
# يُرفض مغلقًا ولا يُقترح له موقع خارجي أبدًا (المعالجة
# المحلية بلا رفع قاعدة الخصوصية).
_DROP_ROUTES = {
    ".png": ("grade", "تدرج لوني للصورة محليًا"),
    ".jpg": ("grade", "تدرج لوني للصورة محليًا"),
    ".jpeg": ("grade", "تدرج لوني للصورة محليًا"),
    ".webp": ("grade", "تدرج لوني للصورة محليًا"),
    ".mp4": ("compress-output", "ضغط الفيديو محليًا"),
    ".mov": ("compress-output", "ضغط الفيديو محليًا"),
    ".mkv": ("compress-output", "ضغط الفيديو محليًا"),
    ".wav": ("whisper-ass", "تفريغ وكابشن متزامن محليًا"),
    ".mp3": ("whisper-ass", "تفريغ وكابشن متزامن محليًا"),
    ".m4a": ("whisper-ass", "تفريغ وكابشن متزامن محليًا"),
    ".ogg": ("whisper-ass", "تفريغ وكابشن متزامن محليًا"),
    ".txt": ("script-check", "فحص سكربت القصة محليًا"),
    ".md": ("script-check", "فحص سكربت القصة محليًا"),
    ".srt": ("srt-ass", "تحويل ترجمة SRT إلى ASS محليًا"),
}

# بصمات بداية ملف للتحقق أن المحتوى يطابق الامتداد المدّعى؛
# امتداد كاذب (ملف متنكر) يُرفض قبل أي معالجة.
_MAGIC = {
    ".png": (b"\x89PNG\r\n\x1a\n",),
    ".jpg": (b"\xff\xd8\xff",),
    ".jpeg": (b"\xff\xd8\xff",),
    ".webp": (b"RIFF",),
    ".wav": (b"RIFF",),
    ".mp3": (b"ID3", b"\xff\xfb", b"\xff\xf3", b"\xff\xf2"),
    ".ogg": (b"OggS",),
    ".mp4": (b"\x00\x00\x00\x18ftyp", b"\x00\x00\x00\x20ftyp",
             b"\x00\x00\x00\x1cftyp"),
}


def drop_route(filename, header=None):
    """صنّف ملفًا مسحوبًا إلى أداة واحدة ومهمة واحدة من قدراتنا.

    يرجع {"ok", "command", "task", "local": True, "detail"}.
    الامتداد المجهول أو غير النصي أو بصمة محتوى لا تطابق
    الامتداد = رفض مغلق بلا اقتراح موقع خارجي — الملف لا
    يُرفع لأي جهة لأننا لا نعرف أداته. الصوت يُوجَّه للتفريغ
    والكابشن لا لتعديله (تسجيل عمر الأصلي لا يُمس).
    """
    if not isinstance(filename, str) or not filename.strip():
        return {"ok": False, "command": None, "task": None,
                "local": True,
                "detail": "اسم ملف غير صالح — رفض مغلق"}
    name = filename.strip().lower()
    ext = os.path.splitext(name)[1]
    route = _DROP_ROUTES.get(ext)
    if route is None:
        return {"ok": False, "command": None, "task": None,
                "local": True,
                "detail": "امتداد %s بلا أداة محلية عندنا — "
                          "لا رفع لموقع خارجي" % (ext or "؟")}
    if header is not None and ext in _MAGIC:
        if not isinstance(header, (bytes, bytearray)) or \
                not any(bytes(header).startswith(sig)
                        for sig in _MAGIC[ext]):
            return {"ok": False, "command": None, "task": None,
                    "local": True,
                    "detail": "بصمة المحتوى لا تطابق الامتداد "
                              "%s — ملف متنكر، رفض مغلق" % ext}
    return {"ok": True, "command": route[0], "task": route[1],
            "local": True,
            "detail": "أداة واحدة مهمة واحدة، معالجة محلية "
                      "بلا رفع"}


def build_capability_index(schema):
    """فهرس قدرات مقروء آليًا مولّد من المخطط الفعلي نفسه.

    كل أمر في المخطط إدخال واحد {"command", "help", "inputs"}
    (أسماء وسائطه)، وقدرات ملف الحدود تُرفق بأمرها إن وجد.
    التوليد من المخطط يجعل الفهرس متزامنًا بالبناء، و
    check_index_sync يكشف أي انحراف لاحق (فشل عند انحراف).
    مخطط غير صالح = فهرس فارغ مع ok False، لا استثناء.
    """
    if not isinstance(schema, dict) or \
            not isinstance(schema.get("commands"), list):
        return {"ok": False, "entries": [],
                "detail": "مخطط غير صالح — لا فهرس"}
    by_command = {}
    for entry in _load_data().get("capabilities", []):
        if entry.get("command"):
            by_command.setdefault(entry["command"], []).append(
                entry["id"])
    entries = []
    seen = set()
    for cmd in schema["commands"]:
        if not isinstance(cmd, dict) or \
                not isinstance(cmd.get("name"), str) or \
                not cmd["name"].strip():
            return {"ok": False, "entries": [],
                    "detail": "أمر بلا اسم في المخطط — انحراف"}
        name = cmd["name"].strip()
        if name in seen:
            return {"ok": False, "entries": [],
                    "detail": "أمر مكرر في المخطط: %s" % name}
        seen.add(name)
        args = cmd.get("args") or []
        entries.append({
            "command": name,
            "help": cmd.get("help") or "",
            "inputs": [a.get("name") for a in args
                       if isinstance(a, dict) and a.get("name")],
            "capabilities": by_command.get(name, []),
            "local": True,
        })
    return {"ok": True, "entries": entries,
            "detail": "%d أمرًا في الفهرس" % len(entries)}


def check_index_sync(index, schema):
    """تحقق تزامن الفهرس مع الأوامر الفعلية — انحراف = فشل.

    ناقص من الفهرس أو زائد عليه أو مكرر فيه: ok False مع
    تسمية المنحرف. فهرس أو مخطط غير صالح = فشل مغلق.
    """
    if not isinstance(index, dict) or \
            not isinstance(index.get("entries"), list) or \
            not isinstance(schema, dict) or \
            not isinstance(schema.get("commands"), list):
        return {"ok": False, "missing": [], "extra": [],
                "detail": "فهرس/مخطط غير صالح — فشل مغلق"}
    actual = {c.get("name") for c in schema["commands"]
              if isinstance(c, dict) and c.get("name")}
    indexed = [e.get("command") for e in index["entries"]
               if isinstance(e, dict)]
    dupes = sorted({n for n in indexed if indexed.count(n) > 1})
    missing = sorted(actual - set(indexed))
    extra = sorted(set(indexed) - actual)
    ok = not missing and not extra and not dupes
    return {"ok": ok, "missing": missing, "extra": extra,
            "duplicates": dupes,
            "detail": "متزامن" if ok else
            "انحراف فهرس: ناقص %s زائد %s مكرر %s"
            % (missing, extra, dupes)}


_SAVE_MARKERS = ("احفظ", "احفظي", "حفظ الفيديو", "المفضلة",
                 "save this", "bookmark")
_GENERIC_BENEFITS = ("سينفعك", "هينفعك", "مفيد", "للمستقبل",
                     "بعدين", "later", "useful")


def save_benefit_gate(lines, benefit=None):
    """لا حفظ/مفضلة بلا منفعة مستقبلية مسماة (23 ديسمبر 2026).

    سطر حفظ في الكابشن/الوصف بلا منفعة معلنة = رفض: المنفعة
    إما وسيط benefit صريح أو «يرجع لها لما ___»/«احفظها لما
    ___» بموقف واقعي (٣ كلمات فأكثر بعد لما/عندما). «احفظ
    لأنه سينفعك» العامة وحدها مرفوضة — طلب عام لا منفعة
    مسماة. غياب سطر الحفظ أصلًا ليس فشلًا (ok مع save False).
    """
    text = "\n".join(str(line) for line in lines or [])
    low = text.lower()
    if not any(marker in low for marker in _SAVE_MARKERS):
        return {"ok": True, "save": False, "benefit": None,
                "detail": "لا سطر حفظ"}
    named = None
    if isinstance(benefit, str) and benefit.strip():
        named = benefit.strip()
    else:
        for marker in ("لما ", "عندما ", "when "):
            pos = low.find(marker)
            if pos >= 0:
                tail = text[pos + len(marker):].strip()
                tail = tail.split("\n")[0].strip(" .،")
                if len(tail.split()) >= 3:
                    named = tail
                break
    if not named or named.lower() in _GENERIC_BENEFITS or \
            len(named.split()) < 3:
        return {"ok": False, "save": True, "benefit": None,
                "detail": "حفظ بلا منفعة مسماة — سمِّ الموقف: "
                          "«يرجع لها لما ___»"}
    return {"ok": True, "save": True, "benefit": named,
            "detail": "حفظ مربوط بمنفعة مسماة"}
