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

