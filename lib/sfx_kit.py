#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""عدّة مؤثرات صوتية أصلية (SFX Kit) — نمط مبني من الصفر (2026-12-19).

الفكرة المأخوذة من منشور مكتبة مؤثرات CC0 (320 مؤثرًا، WAV
48kHz/24-bit، تصنيفات whoosh/clicks/impacts/تنبيهات/لوجو/واجهات،
وكل صوت معه كتالوج بيانات يفهمه المساعد): القيمة ليست في الملفات
بل في البيانات الوصفية — ما هو المؤثر، متى يُستخدم، متى لا، مدته،
نقطة تزامنه بالفريم، ومستوى صوته المثالي للدمج — فيختار المساعد
المؤثر لكل مشهد/حدث ويضبط توقيته على الفريم ويدمجه تحت الراوي.

المرفوض بالاسم: تنزيل أو نسخ مكتبة المنشور أو أي مكتبة غير،
ومؤثرات مجهولة الرخصة. البديل المشروع هنا: مؤثرات أصلية مولّدة
محليًا بـffmpeg (مصادر lavfi: ضوضاء وردية وموجات جيبية بأغلفة
حجم) — ملفاتنا نحن، مكرّسة CC0 من المالك، بلا أي مصدر خارجي.

المكوّنات:
- مخطط كتالوج بيانات لكل مؤثر (``SfxEntry``): تصنيف، وصف،
  استخدام/منع (وسوم)، مدة، نقطة تزامن (ثوانٍ وفريم)، مستوى dB
  مقترح للدمج، رخصة ودليلها، ووصفة التوليد.
- مولّد محلي (``generate_effect``/``generate_catalog``): WAV
  ‏48kHz/24-bit ستيريو لكل مؤثر في الكتالوج المدمج.
- اختيار مؤثر لحدث/مشهد (``select_for_event``) يحترم وسوم المنع
  وبوابة الرخصة.
- ضبط توقيت على الفريم (``plan_cue``): بداية الملف = زمن الحدث
  ناقص نقطة التزامن، مُكمّاة على شبكة الفريم، ومستوى RMS فعّال
  تحت الراوي على مقياس loudness موحد (soft/medium/hard): الملف
  مطبّع على RMS شدته والكسب يوصل الفعّال إلى ``suggested_db``
  أثناء الكلام وأعلى بـ6dB في الوقفة.
- بوابة رخصة fail-closed (``check_license``): لا مؤثر بلا رخصة
  تجارية موثقة بدليل يدخل خط الربح؛ المجهول وغير التجاري مرفوض.
- خطة دمج (``plan_sfx_mix``/``plan_for_daily``) لا تعطّل النشر
  أبدًا: ملف غائب أو رخصة مرفوضة أو حدث بلا مؤثر مناسب = تخطٍّ
  مسجل في الخطة، والفيديو يُنشر بلا مؤثرات.

بلا أمر جديد (تجميد الأوامر): الوصل في daily يكون باستدعاء
``plan_for_daily(cfg, events)`` من داخل مسار الإنتاج القائم.

تحقق خارجي (2026-12-19): كتالوجات مؤثرات CC0 الجيدة (نمط
Wyzowl: GUIDE/catalogue/sounds.json) تحمل لكل صوت حقول
``use_for`` و``fits_seconds`` و``sync.at`` و``under_voiceover_db``
وقياسات loudness/spectrum/stereo فعلية ومقياس شدة موحد
soft/medium/hard على مقياس loudness واحد، ومولّدها نمذجة
فيزيائية بالكود. طبّقنا الحقول والقياسات على كتالوجنا الأصلي:
قياس فعلي لعيناتنا بـffmpeg (loudnorm/astats/aspectralstats)
في ``measure_sample`` ويُحفظ في catalog.json عند التوليد،
ووصفاتنا نمذجة فيزيائية (أنماط رنين مخمدة modal synthesis
للنقرات والضربات والشعار، وضوضاء ممررة النطاق للهبوب) —
بلا تنزيل مكتبة أي غير.
"""
import json
import math
import os
import re
import subprocess
from dataclasses import asdict, dataclass, field

SCHEMA_VERSION = 1
SAMPLE_RATE = 48000
BIT_DEPTH = 24
CHANNELS = 2
DEFAULT_FPS = 30
DEFAULT_NARRATOR_DB = -16.0
# هامش خفض المؤثر تحت الراوي: أثناء الكلام لا ينافس الصوت،
# وفي الوقفة (ضربة/كشف) يقترب أكثر لكن لا يتجاوز الراوي.
SPEECH_HEADROOM_DB = 10.0
PAUSE_HEADROOM_DB = 4.0

CATEGORIES = {
    "whoosh": {"name_ar": "هبوب/انتقال", "default_db": -29.0},
    "click": {"name_ar": "نقرة", "default_db": -32.0},
    "impact": {"name_ar": "ضربة/ارتطام", "default_db": -26.0},
    "alert": {"name_ar": "تنبيه", "default_db": -29.0},
    "logo": {"name_ar": "شعار صوتي", "default_db": -28.0},
    "ui": {"name_ar": "واجهة", "default_db": -32.0},
    "riser": {"name_ar": "تصاعد توتر", "default_db": -30.0},
    "shimmer": {"name_ar": "بريق/كشف", "default_db": -31.0},
}

# رخص معروفة فقط؛ أي رخصة خارج الجدول مجهولة وتُرفض (fail-closed).
LICENSES = {
    "CC0-1.0": {"commercial": True, "attribution": False,
                "name_ar": "ملك عام CC0 — تجاري بلا ذكر مصدر"},
    "CC-BY-4.0": {"commercial": True, "attribution": True,
                  "name_ar": "تجاري مع ذكر المصدر"},
    "CC-BY-NC-4.0": {"commercial": False, "attribution": True,
                     "name_ar": "غير تجاري — ممنوع في خط الربح"},
    "proprietary": {"commercial": False, "attribution": False,
                    "name_ar": "ملكية خاصة بلا ترخيص تجاري موثق"},
    "unknown": {"commercial": False, "attribution": False,
                "name_ar": "رخصة مجهولة"},
}

# مقياس شدة موحد على suggested_db (مستوى الدمج): كل مؤثر مصنف
# soft/medium/hard وvalidate_entry يفرض تطابق التصنيف مع النطاق.
# suggested_db = مستوى RMS الفعّال تحت الراوي أثناء الكلام
# (راوٍ ‎-16dB): soft أخفض بـ15dB+، hard أخفض بـ9-12dB.
INTENSITY_BANDS = {
    "soft": (-40.0, -31.0),
    "medium": (-30.9, -28.0),
    "hard": (-27.9, -24.0),
}
# RMS مستهدف لملف المؤثر نفسه حسب الشدة — مقياس loudness واحد
# تُطبَّع عليه كل العينات عند التوليد (ذروة مقيدة ≤ ‎-1.5dB).
INTENSITY_RMS_TARGET_DB = {"soft": -22.0, "medium": -19.0,
                           "hard": -16.0}


def intensity_for_db(db):
    for name, (lo, hi) in INTENSITY_BANDS.items():
        if lo <= db <= hi:
            return name
    return None


OWN_LICENSE = "CC0-1.0"
OWN_EVIDENCE = ("مؤثر أصلي مولّد محليًا بـffmpeg من وصفة في "
                "lib/sfx_kit.py ومكرّس CC0 من المالك؛ "
                "لا مصدر خارجي ولا مكتبة منزّلة")


@dataclass(frozen=True)
class SfxEntry:
    """سجل كتالوج بيانات لمؤثر واحد — ما يقرأه المساعد ليختار."""
    id: str
    name_ar: str
    category: str
    description_ar: str          # ما هو
    use_when: tuple              # وسوم: متى يُستخدم
    avoid_when: tuple            # وسوم: متى لا يُستخدم
    duration_s: float
    sync_offset_s: float         # نقطة التزامن داخل الملف (ثوانٍ)
    suggested_db: float          # مستوى الدمج المقترح (dBFS)
    license_id: str = OWN_LICENSE
    license_evidence: str = OWN_EVIDENCE
    source: str = "generated_local"
    recipe: str = ""
    recipe_params: dict = field(default_factory=dict)
    sample_rate: int = SAMPLE_RATE
    bit_depth: int = BIT_DEPTH
    channels: int = CHANNELS
    intensity: str = "medium"    # soft/medium/hard (مقياس موحد)
    measured: dict = None        # قياسات فعلية عند التوليد (loudness/...)

    @property
    def file_name(self):
        return f"{self.id}.wav"

    @property
    def use_for(self):
        """حقل use_for بنمط كتالوجات CC0: وسوم الاستخدام."""
        return list(self.use_when)

    @property
    def fits_seconds(self):
        """نافذة مدة المشهد/الحدث التي يناسبها المؤثر (ثوانٍ):
        من مدته الكاملة إلى مرة ونصف (ذيله يخمد تحت الكلام)."""
        return [round(self.duration_s, 3),
                round(self.duration_s * 1.5, 3)]

    @property
    def sync_at(self):
        """sync.at: نقطة التزامن داخل الملف بالثواني."""
        return self.sync_offset_s

    @property
    def under_voiceover_db(self):
        """RMS الفعّال تحت الراوي أثناء الكلام (= suggested_db
        على مقياس loudness الموحد، راوٍ افتراضي ‎-16dB)."""
        return self.suggested_db

    def sync_frame(self, fps=DEFAULT_FPS):
        """نقطة التزامن بالفريم داخل الملف عند معدل الإطارات المعطى."""
        return int(round(self.sync_offset_s * fps))

    def to_dict(self):
        d = asdict(self)
        d["use_when"] = list(self.use_when)
        d["avoid_when"] = list(self.avoid_when)
        d["file_name"] = self.file_name
        # حقول بنمط كتالوجات CC0 الموثقة (تحقق 2026-12-19)
        d["use_for"] = self.use_for
        d["fits_seconds"] = self.fits_seconds
        d["sync"] = {"at": self.sync_at,
                     "frame_30": self.sync_frame(30),
                     "frame_24": self.sync_frame(24)}
        d["under_voiceover_db"] = self.under_voiceover_db
        if self.measured is None:
            d.pop("measured", None)
        return d

    @classmethod
    def from_dict(cls, d):
        d = dict(d)
        for derived in ("file_name", "use_for", "fits_seconds",
                        "sync", "under_voiceover_db"):
            d.pop(derived, None)
        d["use_when"] = tuple(d.get("use_when") or ())
        d["avoid_when"] = tuple(d.get("avoid_when") or ())
        known = {f for f in cls.__dataclass_fields__}
        return cls(**{k: v for k, v in d.items() if k in known})


def _entry(**kw):
    kw.setdefault("recipe", kw["category"])
    return SfxEntry(**kw)


# الكتالوج المدمج: مؤثراتنا الأصلية فقط. الوسوم لغة الاختيار:
# أحداث (scene_transition/reveal/...) وسياقات (speech_dense/...).
BUILTIN_CATALOG = (
    _entry(id="whoosh_soft", name_ar="هبوب ناعم", category="whoosh",
           description_ar="ضوضاء وردية ممررة النطاق بغلف جيبي، انتقال هادئ",
           use_when=("scene_transition", "time_skip"),
           avoid_when=("speech_dense", "quiet_moment", "horror"),
           duration_s=0.60, sync_offset_s=0.30, suggested_db=-30.0,
           intensity="medium",
           recipe_params={"seed": 7, "band_hz": 900}),
    _entry(id="whoosh_fast", name_ar="هبوب سريع", category="whoosh",
           description_ar="هبوب قصير حاد لقطع سريع أو هوك",
           use_when=("scene_transition", "hook_hit", "fast_cut"),
           avoid_when=("speech_dense", "quiet_moment", "moral_moment"),
           duration_s=0.35, sync_offset_s=0.18, suggested_db=-29.0,
           intensity="medium",
           recipe_params={"seed": 11, "band_hz": 1600}),
    _entry(id="click_tap", name_ar="نقرة خفيفة", category="click",
           description_ar="نقرة جيبية قصيرة خافتة",
           use_when=("ui_tap", "list_item", "caption_pop"),
           avoid_when=("horror", "moral_moment", "quiet_moment"),
           duration_s=0.08, sync_offset_s=0.01, suggested_db=-33.0,
           intensity="soft",
           recipe_params={"freq_hz": 2100}),
    _entry(id="click_confirm", name_ar="نقرة تأكيد", category="click",
           description_ar="نقرة أعمق بحركة تأكيد",
           use_when=("ui_tap", "success", "list_item"),
           avoid_when=("horror", "danger_moment"),
           duration_s=0.12, sync_offset_s=0.01, suggested_db=-32.0,
           intensity="soft",
           recipe_params={"freq_hz": 1250}),
    _entry(id="impact_soft", name_ar="ضربة ناعمة", category="impact",
           description_ar="جيب منخفض هابط بخمود سريع، وقع خفيف",
           use_when=("reveal", "hook_hit", "door_close"),
           avoid_when=("speech_dense", "comedy", "children"),
           duration_s=0.70, sync_offset_s=0.02, suggested_db=-26.0,
           intensity="hard",
           recipe_params={"freq_hz": 72}),
    _entry(id="impact_deep", name_ar="ضربة عميقة", category="impact",
           description_ar="ضربة منخفضة طويلة الخمود لصدمة القصة",
           use_when=("reveal", "danger_moment", "hook_hit"),
           avoid_when=("speech_dense", "comedy", "children",
                       "moral_moment"),
           duration_s=1.00, sync_offset_s=0.03, suggested_db=-25.0,
           intensity="hard",
           recipe_params={"freq_hz": 52}),
    _entry(id="alert_chime", name_ar="رنين تنبيه", category="alert",
           description_ar="نغمتا تنبيه لطيفتان",
           use_when=("notification", "success", "moral_moment"),
           avoid_when=("horror", "danger_moment", "speech_dense"),
           duration_s=0.80, sync_offset_s=0.05, suggested_db=-29.0,
           intensity="medium",
           recipe_params={"freq_hz": 880, "freq2_hz": 1320}),
    _entry(id="alert_warning", name_ar="تنبيه خطر", category="alert",
           description_ar="نغمتان هابطتان للتحذير",
           use_when=("danger_moment", "notification"),
           avoid_when=("comedy", "children", "moral_moment"),
           duration_s=0.90, sync_offset_s=0.05, suggested_db=-28.0,
           intensity="medium",
           recipe_params={"freq_hz": 740, "freq2_hz": 494}),
    _entry(id="logo_rise", name_ar="شعار صاعد", category="logo",
           description_ar="ثلاث نغمات صاعدة تنتهي بضربة الشعار",
           use_when=("logo_intro", "logo_outro"),
           avoid_when=("speech_dense", "horror"),
           duration_s=1.20, sync_offset_s=0.90, suggested_db=-26.0,
           intensity="hard",
           recipe_params={"base_hz": 523.25}),
    _entry(id="logo_simple", name_ar="شعار بسيط", category="logo",
           description_ar="نغمتان هادئتان لختام القصة",
           use_when=("logo_outro", "moral_moment"),
           avoid_when=("speech_dense", "danger_moment"),
           duration_s=0.90, sync_offset_s=0.60, suggested_db=-29.0,
           intensity="medium",
           recipe_params={"base_hz": 440.0}),
    _entry(id="ui_pop", name_ar="فرقعة واجهة", category="ui",
           description_ar="فرقعة جيبية صاعدة لظهور عنصر",
           use_when=("ui_tap", "caption_pop", "list_item"),
           avoid_when=("horror", "quiet_moment", "moral_moment"),
           duration_s=0.15, sync_offset_s=0.02, suggested_db=-32.0,
           intensity="soft",
           recipe_params={"freq_hz": 620}),
    _entry(id="ui_swipe", name_ar="مسحة واجهة", category="ui",
           description_ar="مسحة ضوضاء قصيرة عالية النطاق",
           use_when=("ui_swipe", "scene_transition", "fast_cut"),
           avoid_when=("speech_dense", "quiet_moment"),
           duration_s=0.30, sync_offset_s=0.15, suggested_db=-31.0,
           intensity="soft",
           recipe="whoosh", recipe_params={"seed": 23, "band_hz": 2400}),
    _entry(id="riser_tension", name_ar="تصاعد توتر", category="riser",
           description_ar="جيب صاعد متسارع قبل الكشف",
           use_when=("tension_build", "reveal"),
           avoid_when=("speech_dense", "comedy", "moral_moment"),
           duration_s=1.50, sync_offset_s=1.45, suggested_db=-30.0,
           intensity="medium",
           recipe_params={"from_hz": 180, "to_hz": 1150}),
    _entry(id="shimmer_reveal", name_ar="بريق كشف", category="shimmer",
           description_ar="أربيجو عالٍ خافت للحظة عبرة أو كشف لطيف",
           use_when=("moral_moment", "reveal", "success"),
           avoid_when=("horror", "danger_moment", "speech_dense"),
           duration_s=1.10, sync_offset_s=0.10, suggested_db=-31.0,
           intensity="soft",
           recipe_params={"base_hz": 1567.98}),
)

CATALOG_BY_ID = {e.id: e for e in BUILTIN_CATALOG}

# قواعد الحدث: تصنيفات مرشحة بالترتيب + مؤثرات مفضلة بالاسم.
EVENT_RULES = {
    "scene_transition": {"categories": ("whoosh", "ui"),
                         "prefer": ("whoosh_soft", "ui_swipe")},
    "fast_cut": {"categories": ("whoosh", "ui"),
                 "prefer": ("whoosh_fast", "ui_swipe")},
    "time_skip": {"categories": ("whoosh",), "prefer": ("whoosh_soft",)},
    "hook_hit": {"categories": ("impact", "whoosh"),
                 "prefer": ("impact_soft", "whoosh_fast")},
    "reveal": {"categories": ("impact", "shimmer", "riser"),
               "prefer": ("impact_deep", "impact_soft",
                          "shimmer_reveal")},
    "danger_moment": {"categories": ("alert", "impact"),
                      "prefer": ("alert_warning", "impact_deep")},
    "tension_build": {"categories": ("riser",),
                      "prefer": ("riser_tension",)},
    "moral_moment": {"categories": ("shimmer", "alert", "logo"),
                     "prefer": ("shimmer_reveal", "alert_chime",
                                "logo_simple")},
    "success": {"categories": ("alert", "click", "shimmer"),
                "prefer": ("alert_chime", "click_confirm")},
    "notification": {"categories": ("alert",),
                     "prefer": ("alert_chime", "alert_warning")},
    "logo_intro": {"categories": ("logo",), "prefer": ("logo_rise",)},
    "logo_outro": {"categories": ("logo",),
                   "prefer": ("logo_simple", "logo_rise")},
    "ui_tap": {"categories": ("click", "ui"),
               "prefer": ("click_tap", "ui_pop")},
    "ui_swipe": {"categories": ("ui", "whoosh"),
                 "prefer": ("ui_swipe",)},
    "caption_pop": {"categories": ("ui", "click"),
                    "prefer": ("ui_pop", "click_tap")},
    "list_item": {"categories": ("click", "ui"),
                  "prefer": ("click_tap", "ui_pop")},
    "door_close": {"categories": ("impact",),
                   "prefer": ("impact_soft",)},
}

_ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]*$")


def _finite(value):
    return type(value) in (int, float) and not isinstance(value, bool) and math.isfinite(value)


def validate_entry(entry):
    """أخطاء مخطط الكتالوج (قائمة فارغة = سليم). لا تتحقق من الرخصة
    تجاريًا — تلك بوابة ``check_license`` المنفصلة."""
    errors = []
    if not _ID_RE.match(entry.id or ""):
        errors.append(f"معرّف غير صالح: {entry.id!r}")
    if entry.category not in CATEGORIES:
        errors.append(f"تصنيف مجهول: {entry.category!r}")
    if not entry.description_ar:
        errors.append("وصف (ما هو) غائب")
    if not entry.use_when:
        errors.append("use_when فارغ — متى يُستخدم غير موثق")
    if not _finite(entry.duration_s) or not (0 < entry.duration_s <= 10):
        errors.append(f"مدة غير صالحة: {entry.duration_s}")
    if not _finite(entry.sync_offset_s) or not _finite(entry.duration_s) or not (0 <= entry.sync_offset_s <= entry.duration_s):
        errors.append("نقطة التزامن خارج مدة الملف")
    if not _finite(entry.suggested_db) or not (-60.0 <= entry.suggested_db <= 0.0):
        errors.append(f"مستوى dB خارج النطاق: {entry.suggested_db}")
    if entry.sample_rate != SAMPLE_RATE or entry.bit_depth != BIT_DEPTH:
        errors.append("المواصفة المطلوبة WAV 48kHz/24-bit")
    if entry.intensity not in INTENSITY_BANDS:
        errors.append(f"شدة مجهولة: {entry.intensity!r}")
    elif intensity_for_db(entry.suggested_db) != entry.intensity:
        errors.append(
            f"الشدة {entry.intensity} لا تطابق نطاق "
            f"{entry.suggested_db}dB على المقياس الموحد")
    return errors


def check_license(entry, monetized=True):
    """بوابة رخصة fail-closed. ترجع (مسموح, سبب عربي).

    خط الربح: رخصة تجارية معروفة + دليل موثق، وإلا رفض. خارج
    الربح أيضًا المجهول/بلا دليل مرفوض — لا مؤثر يتسلل بلا توثيق.
    """
    lic = LICENSES.get(entry.license_id)
    if lic is None:
        return False, f"رخصة غير معروفة في الجدول: {entry.license_id!r}"
    if not (entry.license_evidence or "").strip():
        return False, "لا دليل رخصة موثق في الكتالوج"
    if monetized and not lic["commercial"]:
        return False, (f"رخصة غير تجارية ({entry.license_id}) "
                       "ممنوعة في خط الربح")
    if entry.license_id == "unknown":
        return False, "رخصة مجهولة — مرفوضة دائمًا"
    return True, lic["name_ar"]


# ---------------------------------------------------------------- توليد

def _lavfi(entry):
    """(مصدر lavfi, سلسلة فلاتر) لوصفة المؤثر — توليد أصلي بالكامل."""
    p = entry.recipe_params or {}
    if validate_entry(entry):
        raise ValueError("invalid sfx entry: %s" % validate_entry(entry))
    for _k, _v in p.items():
        if type(_v) in (int, float) and not _finite(_v):
            raise ValueError("recipe param %s not finite" % _k)
    d = entry.duration_s
    recipe = entry.recipe or entry.category
    if recipe == "whoosh":
        src = (f"anoisesrc=color=pink:duration={d}:"
               f"sample_rate={SAMPLE_RATE}:seed={int(p.get('seed', 7))}")
        band = int(p.get("band_hz", 900))
        af = (f"bandpass=f={band}:width_type=o:width=1.2,"
              f"volume='0.9*pow(sin(PI*t/{d}),2)':eval=frame,"
              f"afade=t=in:st=0:d=0.03,"
              f"afade=t=out:st={max(d - 0.08, 0):.3f}:d=0.08")
        return src, af
    if recipe == "click":
        f = float(p.get("freq_hz", 1800))
        expr = (f"0.75*sin(2*PI*{f}*t)*exp(-55*t)"
                f"+0.25*sin(2*PI*{f * 2.7:.1f}*t)*exp(-90*t)")
        return f"aevalsrc='{expr}':s={SAMPLE_RATE}:d={d}", "afade=t=out:st=0.01:d=0.05"
    if recipe == "impact":
        f = float(p.get("freq_hz", 64))
        expr = (f"0.9*sin(2*PI*({f}*t-{f * 0.22:.2f}*t*t))*exp(-5.5*t)"
                "+0.22*(random(0)*2-1)*exp(-38*t)")
        return (f"aevalsrc='{expr}':s={SAMPLE_RATE}:d={d}",
                "lowpass=f=420,afade=t=out:st="
                f"{max(d - 0.12, 0):.3f}:d=0.12")
    if recipe == "alert":
        f1 = float(p.get("freq_hz", 880))
        f2 = float(p.get("freq2_hz", 1320))
        expr = (f"0.55*sin(2*PI*{f1}*t)*between(t,0,0.20)*exp(-4*t)"
                f"+0.55*sin(2*PI*{f2}*t)*between(t,0.30,{d})"
                "*exp(-4*(t-0.30))")
        return f"aevalsrc='{expr}':s={SAMPLE_RATE}:d={d}", "anull"
    if recipe == "logo":
        base = float(p.get("base_hz", 523.25))
        notes = [(0.0, base), (0.30, base * 1.25), (0.60, base * 1.5)]
        if d >= 1.1:
            notes = [(0.0, base), (0.45, base * 1.25),
                     (0.90, base * 2.0)]
        parts = []
        for start, f in notes:
            parts.append(
                f"0.5*sin(2*PI*{f:.2f}*t)*between(t,{start},{d})"
                f"*exp(-3.2*(t-{start}))"
                f"+0.18*sin(2*PI*{f * 2:.2f}*t)"
                f"*between(t,{start},{d})*exp(-4.5*(t-{start}))")
        expr = "+".join(parts)
        return (f"aevalsrc='{expr}':s={SAMPLE_RATE}:d={d}",
                f"afade=t=out:st={max(d - 0.15, 0):.3f}:d=0.15")
    if recipe == "ui":
        f = float(p.get("freq_hz", 620))
        expr = (f"0.7*sin(2*PI*({f}*t+{f * 1.6:.1f}*t*t))"
                "*exp(-26*t)")
        return f"aevalsrc='{expr}':s={SAMPLE_RATE}:d={d}", "anull"
    if recipe == "riser":
        f0 = float(p.get("from_hz", 180))
        f1 = float(p.get("to_hz", 1150))
        slope = (f1 - f0) / (2 * d)
        expr = (f"0.55*sin(2*PI*({f0}*t+{slope:.2f}*t*t))"
                f"*pow(t/{d},1.6)")
        return (f"aevalsrc='{expr}':s={SAMPLE_RATE}:d={d}",
                f"afade=t=out:st={max(d - 0.05, 0):.3f}:d=0.05")
    if recipe == "shimmer":
        base = float(p.get("base_hz", 1567.98))
        parts = []
        for i, ratio in enumerate((1.0, 1.25, 1.5, 2.0)):
            start = i * 0.14
            f = base * ratio
            parts.append(
                f"0.32*sin(2*PI*{f:.2f}*t)*between(t,{start},{d})"
                f"*exp(-3.6*(t-{start}))")
        expr = "+".join(parts)
        return (f"aevalsrc='{expr}':s={SAMPLE_RATE}:d={d}",
                f"afade=t=out:st={max(d - 0.2, 0):.3f}:d=0.2")
    raise ValueError(f"وصفة توليد مجهولة: {recipe!r}")


def build_ffmpeg_command(entry, out_path, ffmpeg="ffmpeg"):
    """أمر ffmpeg كقائمة وسائط (بلا shell) لتوليد WAV المؤثر."""
    src, af = _lavfi(entry)
    return [ffmpeg, "-v", "error", "-y", "-f", "lavfi", "-i", src,
            "-af", af, "-ac", str(CHANNELS), "-ar", str(SAMPLE_RATE),
            "-c:a", "pcm_s24le", "-t", f"{entry.duration_s:.3f}",
            str(out_path)]


def probe_wav(path, ffprobe="ffprobe"):
    """فحص WAV بـffprobe: ترجع dict أو None عند أي فشل."""
    try:
        out = subprocess.run(
            [ffprobe, "-v", "error", "-select_streams", "a:0",
             "-show_entries",
             "stream=codec_name,sample_rate,bits_per_sample,channels",
             "-show_entries", "format=duration",
             "-of", "json", str(path)],
            capture_output=True, text=True, errors="replace", timeout=30)
        data = json.loads(out.stdout)
        stream = data["streams"][0]
        return {
            "codec": stream.get("codec_name"),
            "sample_rate": int(stream.get("sample_rate", 0)),
            "bit_depth": int(stream.get("bits_per_sample", 0)),
            "channels": int(stream.get("channels", 0)),
            "duration_s": float(data["format"]["duration"]),
        }
    except Exception:
        return None


def verify_sample(entry, path):
    """تحقق أن الملف المولّد يطابق الكتالوج (مواصفة ومدة)."""
    info = probe_wav(path)
    if info is None:
        return {"ok": False, "reason_ar": "ffprobe فشل أو ملف غائب",
                "probe": None}
    ok = (info["codec"] == "pcm_s24le"
          and info["sample_rate"] == SAMPLE_RATE
          and info["bit_depth"] == BIT_DEPTH
          and abs(info["duration_s"] - entry.duration_s) <= 0.05)
    return {"ok": ok,
            "reason_ar": "مطابق للكتالوج" if ok else "لا يطابق الكتالوج",
            "probe": info}


PEAK_CEILING_DB = -1.5


def _normalize_loudness(entry, path, ffmpeg="ffmpeg"):
    """يطبّع RMS الملف على هدف شدته في مقياس loudness الموحد
    (soft ‎-22 / medium ‎-19 / hard ‎-16dB RMS) مع قيد ذروة
    ‎-1.5dB — فتفرّق الشدة فعليًا في القياس لا في الاسم فقط."""
    measured = measure_sample(path, ffmpeg)
    if not measured or measured.get("rms_db") is None:
        return None
    target = INTENSITY_RMS_TARGET_DB[entry.intensity]
    gain = target - measured["rms_db"]
    if measured.get("peak_db") is not None:
        gain = min(gain, PEAK_CEILING_DB - measured["peak_db"])
    if abs(gain) <= 0.2:
        return measured["rms_db"]
    tmp = str(path) + ".norm.wav"
    subprocess.run([ffmpeg, "-v", "error", "-y", "-i", str(path),
                    "-af", f"volume={gain:.2f}dB",
                    "-ac", str(CHANNELS), "-ar", str(SAMPLE_RATE),
                    "-c:a", "pcm_s24le", tmp],
                   check=True, capture_output=True, text=True, errors="replace",
                   timeout=60)
    os.replace(tmp, path)
    return round(measured["rms_db"] + gain, 2)


def measure_sample(path, ffmpeg="ffmpeg"):
    """قياس فعلي لعينة بـffmpeg: loudness (loudnorm) وذروة/RMS
    لكل قناة (astats) ومركز طيفي (aspectralstats) وستيريو.

    يرجع dict قياسات أو None عند فشل أي قياس أساسي. القياس على
    ملفاتنا المولّدة فقط — لا مكتبة خارجية تُقاس أو تُنسخ.
    """
    def run(af):
        r = subprocess.run([ffmpeg, "-i", str(path), "-af", af,
                            "-f", "null", "-"],
                           capture_output=True, text=True, errors="replace", timeout=60)
        return r.stderr

    try:
        err = run("loudnorm=print_format=json")
        block = err[err.rindex("{"):err.rindex("}") + 1]
        loud = json.loads(block)
        err = run("astats=metadata=1:reset=0")
        channels, current = [], {}
        overall = {}
        for line in err.splitlines():
            if "Channel:" in line:
                if current:
                    channels.append(current)
                current = {}
            for key, field in (("Peak level dB:", "peak_db"),
                               ("RMS level dB:", "rms_db")):
                if key in line:
                    val = float(line.split(key)[1].strip())
                    current[field] = round(val, 2)
                    overall[field] = round(val, 2)
        if current:
            channels.append(current)
        err = run("aspectralstats=measure=centroid+spread,"
                  "ametadata=print:key=lavfi.aspectralstats.1.centroid")
        centroids = [float(line.rsplit("=", 1)[1])
                     for line in err.splitlines() if "centroid=" in line]
        balance = None
        if len(channels) >= 2 and all("rms_db" in c
                                      for c in channels[:2]):
            balance = round(channels[0]["rms_db"]
                            - channels[1]["rms_db"], 2)
        lufs = float(loud["input_i"])
        return {
            "loudness_lufs": lufs if math.isfinite(lufs) else None,
            "loudness_note_ar": ("" if math.isfinite(lufs) else
                                 "أقصر من بوابة loudnorm — يُعتمد RMS"),
            "true_peak_dbtp": float(loud["input_tp"]),
            "loudness_range_lu": float(loud["input_lra"]),
            "peak_db": overall.get("peak_db"),
            "rms_db": overall.get("rms_db"),
            "spectral_centroid_hz": (
                round(sum(centroids) / len(centroids), 1)
                if centroids else None),
            "stereo": {
                "channels": len(channels),
                "channel_rms_db": [c.get("rms_db") for c in channels],
                "balance_db": balance,
                "identical_channels": (
                    len(channels) >= 2
                    and channels[0] == channels[1]),
                "note_ar": ("قناتان متماثلتان (مركز أحادي متوافق) "
                            "تحت الراوي" if len(channels) >= 2
                            and channels[0] == channels[1] else ""),
            },
            "measured_with": "ffmpeg loudnorm/astats/aspectralstats",
        }
    except Exception:
        return None


def generate_effect(entry, out_dir, ffmpeg="ffmpeg"):
    """يولّد WAV مؤثر واحد ويتحقق منه. يرفع عند فشل التوليد."""
    errors = validate_entry(entry)
    if errors:
        raise ValueError(f"{entry.id}: " + "؛ ".join(errors))
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, entry.file_name)
    subprocess.run(build_ffmpeg_command(entry, out_path, ffmpeg),
                   check=True, capture_output=True, text=True, errors="replace",
                   timeout=60)
    _normalize_loudness(entry, out_path, ffmpeg)
    check = verify_sample(entry, out_path)
    if not check["ok"]:
        raise RuntimeError(f"{entry.id}: تحقق فاشل — {check}")
    return out_path


def catalog_to_dict(entries=BUILTIN_CATALOG):
    return {"schema_version": SCHEMA_VERSION,
            "spec": {"format": "WAV", "sample_rate": SAMPLE_RATE,
                     "bit_depth": BIT_DEPTH, "channels": CHANNELS},
            "license_note_ar": OWN_EVIDENCE,
            "effects": [e.to_dict() for e in entries]}


def catalog_from_dict(data):
    if data.get("schema_version") != SCHEMA_VERSION:
        raise ValueError("نسخة مخطط كتالوج غير مدعومة: "
                         f"{data.get('schema_version')!r}")
    return tuple(SfxEntry.from_dict(d) for d in data.get("effects", ()))


def generate_catalog(out_dir, entries=BUILTIN_CATALOG, ffmpeg="ffmpeg"):
    """يولّد كل مؤثرات الكتالوج + catalog.json بجانبها.

    يرجع manifest: ملفات مولّدة وفحص كل منها. مؤثر يفشل توليده
    يُسجل في failed ولا يوقف الباقي.
    """
    os.makedirs(out_dir, exist_ok=True)
    generated, failed, measured_entries = [], [], []
    for entry in entries:
        try:
            path = generate_effect(entry, out_dir, ffmpeg)
            measured = measure_sample(path, ffmpeg)
            generated.append({"id": entry.id, "path": path,
                              "probe": probe_wav(path),
                              "measured": measured})
            if measured:
                from dataclasses import replace as _replace
                measured_entries.append(_replace(entry,
                                                 measured=measured))
            else:
                measured_entries.append(entry)
        except Exception as exc:  # لا نوقف الكتالوج كله لمؤثر واحد
            failed.append({"id": entry.id, "error": str(exc)})
            measured_entries.append(entry)
    catalog_path = os.path.join(out_dir, "catalog.json")
    with open(catalog_path, "w", encoding="utf-8") as fh:
        json.dump(catalog_to_dict(measured_entries), fh,
                  ensure_ascii=False, indent=2, allow_nan=False)
    return {"out_dir": str(out_dir), "catalog_path": catalog_path,
            "generated": generated, "failed": failed,
            "total": len(entries)}


# ---------------------------------------------------------------- اختيار

def select_for_event(event, catalog=BUILTIN_CATALOG, context_tags=(),
                     monetized=True):
    """يختار مؤثرًا لحدث/مشهد. يرجع (entry أو None, سبب عربي).

    الترتيب: مفضلات قاعدة الحدث ثم باقي تصنيفاته؛ يُستبعد من
    يتعارض avoid_when مع سياق المشهد، ومن ترفضه بوابة الرخصة.
    حدث مجهول بلا قاعدة: يطابق وسم use_when مباشرة إن وجد.
    """
    context = set(context_tags or ())
    rule = EVENT_RULES.get(event)
    if rule:
        by_id = {e.id: e for e in catalog}
        ordered = [by_id[i] for i in rule["prefer"] if i in by_id]
        # بعد المفضلات: نفس التصنيفات لكن بوسم الحدث صراحة في
        # use_when — لا مؤثر خارج وسمة (رنين لطيف لحدث خطر مثلًا)
        ordered += [e for e in catalog
                    if e.category in rule["categories"]
                    and event in e.use_when
                    and e not in ordered]
    else:
        ordered = [e for e in catalog if event in e.use_when]
    rejected = []
    for entry in ordered:
        clash = context & set(entry.avoid_when)
        if clash:
            rejected.append(f"{entry.id}: ممنوع مع {sorted(clash)}")
            continue
        ok, why = check_license(entry, monetized=monetized)
        if not ok:
            rejected.append(f"{entry.id}: {why}")
            continue
        return entry, f"اختير {entry.id} لحدث {event}"
    reason = f"لا مؤثر مناسب لحدث {event}"
    if rejected:
        reason += " (" + "؛ ".join(rejected) + ")"
    return None, reason


def plan_cue(entry, event_time_s, fps=DEFAULT_FPS,
             narrator_db=DEFAULT_NARRATOR_DB, during_speech=True):
    """يضبط مؤثرًا على حدث: بداية على شبكة الفريم ومستوى تحت الراوي.

    نقطة التزامن داخل الملف تقع على زمن الحدث؛ البداية تُكمّى
    لأقرب فريم وتُقص عند الصفر (مع علم clipped إن قصّت).
    """
    if not _finite(event_time_s) or not _finite(fps) or fps <= 0 or not _finite(narrator_db):
        raise ValueError("event_time_s/fps/narrator_db must be finite, fps positive")
    if validate_entry(entry):
        raise ValueError("invalid sfx entry")
    event_frame = int(round(event_time_s * fps))
    start_frame = event_frame - entry.sync_frame(fps)
    clipped = start_frame < 0
    start_frame = max(start_frame, 0)
    start_s = start_frame / fps
    # الملف مطبّع على RMS الشدة؛ الكسب يوصل RMS الفعّال إلى
    # suggested_db أثناء الكلام، وأعلى بـ6dB في الوقفة، ويتحرك
    # مع مستوى الراوي الفعلي عن الافتراضي ‎-16dB.
    effective = entry.suggested_db + (0.0 if during_speech is True else 6.0)
    gain_db = (effective
               - INTENSITY_RMS_TARGET_DB[entry.intensity]
               + (narrator_db - DEFAULT_NARRATOR_DB))
    return {
        "entry_id": entry.id,
        "category": entry.category,
        "file_name": entry.file_name,
        "event_time_s": round(float(event_time_s), 3),
        "start_s": round(start_s, 4),
        "start_frame": start_frame,
        "sync_frame_in_file": entry.sync_frame(fps),
        "sync_at_s": round(start_s + entry.sync_frame(fps) / fps, 4),
        "fps": fps,
        "duration_s": entry.duration_s,
        "gain_db": round(gain_db, 1),
        "effective_rms_db": round(effective
                                  + (narrator_db
                                     - DEFAULT_NARRATOR_DB), 1),
        "intensity": entry.intensity,
        "during_speech": during_speech is True,
        "clipped": clipped,
        "attribution_required":
            LICENSES.get(entry.license_id, {}).get("attribution", False),
    }


def plan_sfx_mix(events, samples_dir, catalog=BUILTIN_CATALOG,
                 fps=DEFAULT_FPS, narrator_db=DEFAULT_NARRATOR_DB,
                 monetized=True, total_duration_s=None):
    """خطة دمج مؤثرات فوق الصوت الأساسي — لا تعطّل النشر أبدًا.

    ``events``: قائمة dicts فيها event وtime_s واختياريًا
    during_speech (افتراضي True) وcontext_tags وentry_id صريح.
    كل حدث يفشل (لا مؤثر/رخصة/ملف غائب/خارج المدة) يذهب إلى
    skipped بسبب عربي، والخطة تبقى صالحة بما نجح — ولو صفرًا.
    ``filtergraph`` يفترض المدخل 0 هو الصوت الأساسي (راوٍ+موسيقى)
    والمؤثرات مداخل 1..N بترتيب ``input_files``.
    """
    cues, skipped, input_files = [], [], []
    by_id = {e.id: e for e in catalog}
    if not _finite(fps) or fps <= 0 or not _finite(narrator_db):
        raise ValueError("fps/narrator_db must be finite, fps positive")
    for ev in events or ():
        if not isinstance(ev, dict):
            skipped.append({"event": "", "time_s": 0.0,
                            "reason_ar": "حدث غير صالح الشكل"})
            continue
        event = ev.get("event", "") if isinstance(ev.get("event", ""), str) else ""
        _ts = ev.get("time_s", 0.0)
        if not _finite(_ts):
            skipped.append({"event": event, "time_s": 0.0,
                            "reason_ar": "زمن حدث غير منتهٍ/غير رقمي"})
            continue
        time_s = float(_ts)
        if total_duration_s is not None and not (
                0 <= time_s <= total_duration_s):
            skipped.append({"event": event, "time_s": time_s,
                            "reason_ar": "زمن الحدث خارج مدة الفيديو"})
            continue
        if ev.get("entry_id"):
            entry = by_id.get(ev["entry_id"])
            if entry is None:
                skipped.append({"event": event, "time_s": time_s,
                                "reason_ar": "معرّف مؤثر غير موجود: "
                                             f"{ev['entry_id']}"})
                continue
            clash = set(ev.get("context_tags") or ()) & set(
                entry.avoid_when)
            if clash:
                skipped.append({"event": event, "time_s": time_s,
                                "reason_ar": f"{entry.id} ممنوع مع "
                                             f"{sorted(clash)}"})
                continue
            ok, why = check_license(entry, monetized=monetized)
            if not ok:
                skipped.append({"event": event, "time_s": time_s,
                                "reason_ar": why})
                continue
        else:
            entry, why = select_for_event(
                event, catalog=catalog,
                context_tags=ev.get("context_tags") or (),
                monetized=monetized)
            if entry is None:
                skipped.append({"event": event, "time_s": time_s,
                                "reason_ar": why})
                continue
        if validate_entry(entry):
            skipped.append({"event": event, "time_s": time_s,
                            "reason_ar": "مدخل كتالوج غير صالح: %s" % validate_entry(entry)})
            continue
        _base = os.path.realpath(str(samples_dir))
        path = os.path.realpath(os.path.join(_base, entry.file_name))
        if os.path.commonpath([_base, path]) != _base:
            skipped.append({"event": event, "time_s": time_s,
                            "reason_ar": "مسار مؤثر خارج مجلد العينات"})
            continue
        if not os.path.isfile(path):
            skipped.append({"event": event, "time_s": time_s,
                            "reason_ar": f"ملف المؤثر غائب: {path} "
                                         "(يُنشر بلا مؤثر)"})
            continue
        cue = plan_cue(entry, time_s, fps=fps,
                       narrator_db=narrator_db,
                       during_speech=ev.get("during_speech", True))
        cue["event"] = event
        cue["path"] = path
        cue["input_index"] = len(input_files) + 1
        cues.append(cue)
        input_files.append(path)

    if cues:
        chains = []
        labels = ["[0:a]"]
        for i, cue in enumerate(cues):
            delay_ms = int(round(cue["start_s"] * 1000))
            chains.append(
                f"[{cue['input_index']}:a]"
                f"atrim=0:{cue['duration_s']:.3f},"
                f"adelay={delay_ms}|{delay_ms},"
                f"volume={cue['gain_db']:.1f}dB[sfx{i}]")
            labels.append(f"[sfx{i}]")
        chains.append(
            "".join(labels)
            + f"amix=inputs={len(cues) + 1}:normalize=0"
              ":duration=first[aout]")
        filtergraph = ";".join(chains)
    else:
        filtergraph = "[0:a]anull[aout]"

    return {
        "status": "ok" if cues else "skipped",
        "blocks_publishing": False,
        "cues": cues,
        "skipped": skipped,
        "input_files": input_files,
        "filtergraph": filtergraph,
        "fps": fps,
        "narrator_db": narrator_db,
        "monetized": monetized,
        "note_ar": ("مؤثرات أصلية CC0 مولّدة محليًا تحت الراوي؛ "
                    "غياب أي مؤثر يخطّيه ولا يوقف النشر"),
    }


def plan_for_daily(cfg, events, samples_dir=None,
                   total_duration_s=None):
    """دالة الخطة للوصل في daily (بلا أمر جديد).

    الإعداد من ``cfg["sfx"]``: enabled (افتراضي True — الخطة
    نفسها لا تعطّل النشر عند الغياب)، samples_dir، fps،
    narrator_db، monetized (افتراضي True: خط الربح هو الأصل).
    """
    sfx_cfg = (cfg or {}).get("sfx") if isinstance(cfg, dict) else None
    if not isinstance(sfx_cfg, dict):
        sfx_cfg = {}
    if sfx_cfg.get("enabled", True) is not True:
        return {"status": "disabled", "blocks_publishing": False,
                "cues": [], "skipped": [], "input_files": [],
                "filtergraph": "[0:a]anull[aout]",
                "note_ar": "المؤثرات معطلة في الإعداد"}
    return plan_sfx_mix(
        events,
        samples_dir or sfx_cfg.get(
            "samples_dir", "studio-work/sfx-kit/samples"),
        fps=sfx_cfg.get("fps", DEFAULT_FPS) if _finite(sfx_cfg.get("fps", DEFAULT_FPS)) else DEFAULT_FPS,
        narrator_db=sfx_cfg.get("narrator_db", DEFAULT_NARRATOR_DB) if _finite(sfx_cfg.get("narrator_db", DEFAULT_NARRATOR_DB)) else DEFAULT_NARRATOR_DB,
        monetized=sfx_cfg.get("monetized", True) is True,
        total_duration_s=total_duration_s)


def summary_ar(catalog=BUILTIN_CATALOG):
    """سطر ملخص عربي للتقارير."""
    cats = sorted({e.category for e in catalog})
    return (f"عدّة مؤثرات أصلية: {len(catalog)} مؤثرًا في "
            f"{len(cats)} تصنيفات ({'، '.join(cats)})، WAV "
            f"{SAMPLE_RATE // 1000}kHz/{BIT_DEPTH}-bit، CC0 مولّدة "
            "محليًا بلا مكتبة منزّلة، كتالوج بيانات لكل مؤثر "
            "(استخدام/منع/مدة/تزامن بالفريم/dB/رخصة) وبوابة رخصة "
            "fail-closed وخطة دمج لا تعطّل النشر")


# --- مصدر ثانٍ: مكتبة CC0 موثقة بجانب المحلي (23 ديسمبر 2026) ---
# 320 مؤثرًا متحققًا منها (بصمات 320/320، CC0-1.0 من المصدر) في
# ~/workspace/studio-work/sfx-kit/. النمط من الصفر: اختيار
# بالوسوم/use_for مع احترام avoid_for، تركيب sync.at و
# under_voiceover_db، ورجوع للمحلي عند الغياب — النشر لا يتعطل.
EXTERNAL_SFX_DIR = os.path.expanduser(
    "~/workspace/studio-work/sfx-kit")


def load_external_catalog(base_dir=None):
    """حمّل sounds.json الخارجي؛ غيابه = قائمة فارغة لا خطأ."""
    path = os.path.join(base_dir or EXTERNAL_SFX_DIR, "sounds.json")
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return []
    if "CC0" not in str(data.get("license", "")):
        return []
    return data.get("sounds") or []


def select_external(tags, context="", catalog=None, base_dir=None):
    """اختر مؤثرًا خارجيًا بالوسوم محترمًا avoid_for والسياق."""
    wanted = {str(t).lower() for t in tags or []}
    ctx = (context or "").lower()
    best = None
    for snd in catalog if catalog is not None else \
            load_external_catalog(base_dir):
        avoid = " ".join(snd.get("avoid_for") or []).lower()
        if ctx and any(w in avoid for w in ctx.split() if len(w) > 3):
            continue
        score = len(wanted & {str(t).lower()
                              for t in snd.get("tags") or []})
        if score and (best is None or score > best[0]):
            best = (score, snd)
    return best[1] if best else None


def plan_external_cue(sound, event_time_s, base_dir=None):
    """خطة تركيب: البداية = الحدث − sync.at، حجم تحت الراوي."""
    if not sound:
        return {"ok": False, "fallback": "local",
                "detail": "لا مؤثر خارجي مناسب — رجوع للمحلي"}
    sync_at = float((sound.get("sync") or {}).get("at") or 0.0)
    start = max(0.0, float(event_time_s) - sync_at)
    path = os.path.join(base_dir or EXTERNAL_SFX_DIR,
                        sound.get("file", ""))
    if not os.path.isfile(path):
        return {"ok": False, "fallback": "local",
                "detail": "ملف غائب: %s" % path}
    return {"ok": True, "file": path, "start_s": round(start, 3),
            "adelay_ms": int(round(start * 1000)),
            "volume_db": sound.get("under_voiceover_db", -30.0),
            "amix_normalize": 0, "narrator_touched": False}
