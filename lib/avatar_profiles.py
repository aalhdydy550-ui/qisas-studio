#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""ملفات تعريف العتاد للأفاتار الناطق — جولة v0.1.38 (بند 5).

ثلاثة ملفات من تقرير LongCat (§5.أ): t4x2-int8 (الافتراضي —
العتاد المتاح في الاختبار التجريبي على Kaggle)، وa100-bf16،
وrtx4090-int8. كل ملف يولّد أعلام CLI لسكربت الاستدلال
الأصلي، و`validate_flags` يرفض `--use_fp8` مع `--use_int8`
معًا (مطابقًا `parser.error` في السكربت الأصلي).

السرعات المتوقعة تقديرات من التقرير نفسه (يُقاس الفعلي
في الاختبار) — لا أرقام مخترعة.
"""
from lib import avatar_settings as settings_lib

PROFILES = {
    "t4x2-int8": {
        "gpus": 2,
        "use_int8": True,
        "context_parallel_size": 2,
        "resolution": "480p",
        "expected_vram_gb": 15,
        "expected_speed": "تقدير — يُقاس في الاختبار",
    },
    "a100-bf16": {
        "gpus": 1,
        "use_int8": False,
        "context_parallel_size": 1,
        "resolution": "720p",
        "expected_vram_gb": 40,
        "expected_speed": "تقدير — يُقاس في الاختبار",
    },
    "rtx4090-int8": {
        "gpus": 1,
        "use_int8": True,
        "context_parallel_size": 1,
        "resolution": "720p",
        "expected_vram_gb": 24,
        "expected_speed": "~16ث حساب/ث فيديو (رقم واحد منشور)",
    },
}


class AvatarProfilesError(Exception):
    """خطأ ملف تعريف عتاد — رسالة عربية."""


def list_profiles():
    """أسماء ملفات التعريف المعروفة (مرتبة)."""
    return sorted(PROFILES)


def get_profile(name):
    """قاموس ملف التعريف (نسخة) أو خطأ عربي إن مجهول."""
    if not isinstance(name, str) or name not in PROFILES:
        raise AvatarProfilesError(
            "ملف تعريف العتاد غير معروف: %s (الصالح: %s)"
            % (name, "، ".join(list_profiles())))
    return dict(PROFILES[name])


def profile_flags(name):
    """أعلام CLI لسكربت الاستدلال من ملف التعريف."""
    profile = get_profile(name)
    flags = ["--nproc_per_node=%d" % profile["gpus"],
             "--context_parallel_size=%d"
             % profile["context_parallel_size"]]
    if profile["use_int8"]:
        flags.append("--use_int8")
    flags += ["--resolution", profile["resolution"]]
    return flags


def validate_flags(flags):
    """تحقق من أعلام CLI: --use_fp8 مع --use_int8 مرفوضان معًا.

    يرجع قائمة الأعلام كما هي (نسخة) أو يرفع خطأً عربيًا.
    """
    flags = list(flags or [])
    if "--use_fp8" in flags and "--use_int8" in flags:
        raise AvatarProfilesError(
            "لا يمكن الجمع بين --use_fp8 و--use_int8 في استدعاء واحد")
    return flags


def profile_for_job(job):
    """ملف تعريف وظيفة: من settings.profile أو الافتراضي t4x2-int8.

    الوظيفة قاموس (أو بلا settings)؛ والاسم المجهول يُرفض.
    """
    name = settings_lib.PROFILE_DEFAULT
    if isinstance(job, dict):
        settings = job.get("settings") or {}
        if isinstance(settings, dict) and settings.get("profile"):
            name = settings["profile"]
    return get_profile(name)


# --- بطاقات الشخصية الثابتة (جولة أنماط v0.1.68) ---
# google-flow-mcp §9.4.6/§6.6: «بطاقة شخصية» ثابتة لكل بطل
# رواية — الملامح والملابس والألوان (+ علامة البطل،
# story-video §6.16) — تُرفق مع كل برومبت توليد لثبات
# الشخصية عبر الحلقات. السجل يبدأ فارغًا؛ تُسجَّل البطاقات
# بـ register_character_card (بلا بطاقة مخترعة لبطل قائم).
# الحقول الإنجليزية للتوليد؛ والاسم العربي مفتاح السجل.
CHARACTER_CARDS = {}


class CharacterCardError(Exception):
    """خطأ بطاقة شخصية — رسالة عربية."""


def _card_field(value, name):
    """حقل بطاقة: نص غير فارغ وإلا خطأ عربي."""
    if not isinstance(value, str) or not value.strip():
        raise CharacterCardError(
            "حقل بطاقة الشخصية «%s» فارغ — اكتب وصفًا إنجليزيًا "
            "غير فارغ" % name)
    return value.strip()


def build_character_card(name, features, clothing, colors,
                         hero_mark=None):
    """ابنِ بطاقة شخصية ثابتة لبطل رواية.

    name: اسم البطل (عربي — مفتاح السجل). features/clothing/
    colors: الملامح والملابس والألوان (نص إنجليزي للتوليد،
    غير فارغ). hero_mark (اختياري): علامة البطل الواحدة
    المميزة (قبعة/وشاح/لون). يرجع قاموس البطاقة.
    """
    card = {
        "name": _card_field(name, "الاسم"),
        "features": _card_field(features, "الملامح"),
        "clothing": _card_field(clothing, "الملابس"),
        "colors": _card_field(colors, "الألوان"),
    }
    if hero_mark is not None:
        card["hero_mark"] = _card_field(hero_mark, "علامة البطل")
    return card


def register_character_card(card):
    """سجّل بطاقة شخصية (تستبدل بطاقة بنفس الاسم).

    يرجع نسخة من البطاقة المسجَّلة.
    """
    if not isinstance(card, dict) or not card.get("name"):
        raise CharacterCardError(
            "بطاقة الشخصية غير صالحة — قاموس فيه اسم غير فارغ")
    for field in ("features", "clothing", "colors"):
        if not isinstance(card.get(field), str) \
                or not card[field].strip():
            raise CharacterCardError(
                "بطاقة الشخصية «%s» بلا حقل «%s» صالح"
                % (card["name"], field))
    stored = dict(card)
    CHARACTER_CARDS[stored["name"]] = stored
    return dict(stored)


def get_character_card(name):
    """بطاقة شخصية بالاسم (نسخة) أو خطأ عربي إن مجهولة."""
    if not isinstance(name, str) or name not in CHARACTER_CARDS:
        raise CharacterCardError(
            "بطاقة شخصية غير معروفة: %s (المسجَّل: %s)"
            % (name, "، ".join(list_character_cards())
               or "لا شيء بعد"))
    return dict(CHARACTER_CARDS[name])


def list_character_cards():
    """أسماء البطاقات المسجَّلة (مرتبة)."""
    return sorted(CHARACTER_CARDS)


def character_card_text(card):
    """نص مرجع البطاقة الإنجليزي — يُلحق ببرومبت التوليد.

    يقبل قاموس بطاقة أو اسمًا مسجَّلًا.
    """
    if isinstance(card, str):
        card = get_character_card(card)
    if not isinstance(card, dict):
        raise CharacterCardError(
            "بطاقة الشخصية يجب أن تكون قاموسًا أو اسمًا مسجَّلًا")
    for field in ("name", "features", "clothing", "colors"):
        if not isinstance(card.get(field), str) \
                or not card[field].strip():
            raise CharacterCardError(
                "بطاقة الشخصية بلا حقل «%s» صالح" % field)
    text = ("%s: %s, wearing %s, colors %s"
            % (card["name"].strip(), card["features"].strip(),
               card["clothing"].strip(), card["colors"].strip()))
    if isinstance(card.get("hero_mark"), str) \
            and card["hero_mark"].strip():
        text += ", hero mark: %s" % card["hero_mark"].strip()
    return text

