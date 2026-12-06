#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""درجات جهد مُصنَّفة لبناء أصول السرد (جولة أنماط Mimvox،
النمطان #10 و#9 — W5).

نموذج إعدادات نقي فقط: ثلاث درجات جهد (Quick/Standard/Pro)
لبناء أصول السرد — كم ثانية مرجع وكم تمريرة — بلا أي تغيير
في سلوك أي أمر قائم، وبلا أي اعتماد جديد.

ليست تدرجًا لونيًا: لا علاقة لها بـ `lib/lut_grade.py` ولا
بأمر `studio.py grade` (تدرج لوني LUT على فيديو) — هذه
درجات جهد بناء أصول سرد فقط.
"""
from dataclasses import dataclass


def _format_seconds(seconds):
    """صياغة عربية لمدة بالثواني: «30 ثانية» أو «6.5 دقيقة»."""
    if seconds < 60:
        return "%d ثانية" % seconds
    minutes = seconds / 60.0
    text = ("%.1f" % minutes).rstrip("0").rstrip(".")
    return "%s دقيقة" % text


def _format_passes(passes):
    """صياغة عربية لعدد التمريرات: واحدة/تمريرتان/N تمريرات."""
    if passes == 1:
        return "تمريرة واحدة"
    if passes == 2:
        return "تمريرتان"
    return "%d تمريرات" % passes


@dataclass(frozen=True)
class Preset:
    """درجة جهد واحدة لبناء أصول سرد.

    `reference_seconds` قيمة تمثيلية داخل النطاق الموثق
    [`min_reference_seconds`، `max_reference_seconds`]؛
    و`validate()` تتحقق من وقوعها فيه.
    """
    name: str
    reference_seconds: int
    passes: int
    description_ar: str
    min_reference_seconds: int
    max_reference_seconds: int

    def validate(self):
        """تحقق أن `reference_seconds` داخل نطاق الدرجة
        الموثق؛ وإن خرج عنه ارفع ValueError عربيًا."""
        if not (self.min_reference_seconds
                <= self.reference_seconds
                <= self.max_reference_seconds):
            raise ValueError(
                "مرجع درجة «%s» خارج نطاقها: %d ثانية — "
                "النطاق الموثق %d–%d ثانية"
                % (self.name, self.reference_seconds,
                   self.min_reference_seconds,
                   self.max_reference_seconds))
        return True

    def describe(self):
        """ملخص عربي للدرجة: الاسم + المرجع + التمريرات +
        الوصف."""
        return ("«%s» — مرجع %s، %s — %s"
                % (self.name,
                   _format_seconds(self.reference_seconds),
                   _format_passes(self.passes),
                   self.description_ar))


PRESETS = {
    "quick": Preset(
        name="quick",
        reference_seconds=30,
        passes=1,
        description_ar="تجربة سريعة بمرجع قصير واحد",
        min_reference_seconds=10,
        max_reference_seconds=60,
    ),
    "standard": Preset(
        name="standard",
        reference_seconds=390,
        passes=2,
        description_ar="الإنتاج اليومي المعتاد",
        min_reference_seconds=360,
        max_reference_seconds=420,
    ),
    "pro": Preset(
        name="pro",
        reference_seconds=1050,
        passes=3,
        description_ar="أفضل جودة بمرجع طويل وتمريرات ثلاث",
        min_reference_seconds=900,
        max_reference_seconds=1200,
    ),
}

# كل درجة معرّفة تطابق نطاقها الموثق — فشل الاستيراد هنا
# يعني خطأ في تعريف الدرجات نفسها لا في مدخلات المستخدم.
for _preset in PRESETS.values():
    _preset.validate()


def get_preset(name):
    """ارجع درجة الجهد بالاسم (`quick`/`standard`/`pro`)؛
    وإن كان الاسم غير معروف ارفع ValueError عربيًا يسمّي
    المتاح."""
    try:
        return PRESETS[name]
    except KeyError:
        raise ValueError(
            "درجة جهد غير معروفة: «%s» — المتاح: %s"
            % (name, "، ".join(sorted(PRESETS)))) from None


def list_presets():
    """أسماء الدرجات المتاحة بالترتيب (quick، ثم standard،
    ثم pro)."""
    return ["quick", "standard", "pro"]
