#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""خط أنابيب الإنتاج المرحلي مع عينة معتمدة وإبطال الموافقة — النمط س3.

إعادة بناء من الصفر (بالمكتبة القياسية فقط) للنمط 3 من تقرير مسح
``stickman-video-director`` (القسم 3 بند 3): خط أوامر مرحلي

    doctor → validate → preview → approve → render

- ``doctor``: وجود الاعتماديات/الخطوط/المفاتيح فقط.
- ``validate``: ملفات حقيقية، مدة صوت، تغطية لقطات، توقيت إشارات.
- ``preview --seconds 20``: عينة فقط (أول 20 ثانية)، بلا مساس
  بالمشاهد اللاحقة، ولا تتطلب اكتمال الفيلم.
- ``approve --note``: يربط العينة المراجَعة بإعدادات إنتاجها
  (بصمة العينة + بصمة الإعدادات).
- ``render``: يتحقق من العينة المعتمدة ثم يكمل.

قاعدة الإبطال الصريحة: أي تغيير لاحق في العينة أو في الإعدادات
العامة يُبطل الموافقة ويرجع الحالة إلى ``preview`` — فلا ``render``
بلا موافقة صالحة أبدًا (فشل مغلق). الاستثناء الوحيد: إضافة مشاهد
لاحقة فقط (لا تمس العينة المعتمدة) لا تُبطل الموافقة؛ فبصمة
اللقطات اللاحقة منفصلة ولا تدخل في بصمة العينة.

كل خطوة تحفظ بصمات SHA256 لمدخلاتها/مخرجاتها في ``report()``.
حتمي: نفس المدخلات تعطي نفس الحالات والبصمات. بلا شبكة وبلا
تنفيذ أوامر خارجية.

ملاحظة: هذا ملف مستقل يُستخدم بجانب ``cmd_check``/``cmd_doctor``
في ``studio.py`` و``request_approval`` في ``lib/scene_plan.py`` —
لا يعدّل أيًا منهما ولا يعتمد عليهما.
"""

import hashlib
import json
import os
from pathlib import Path

__all__ = ["StageGate", "StageGateError", "STAGES", "PREVIEW_SECONDS"]

#: الحالات المرتبة لخط الإنتاج.
STAGES = ("doctor", "validate", "preview", "approve", "render")

#: مدة العينة الافتراضية بالثواني.
PREVIEW_SECONDS = 20


class StageGateError(Exception):
    """رفض انتقال خارج الترتيب أو محاولة إنتاج بلا موافقة صالحة."""


def _hash_bytes(data):
    """بصمة SHA256 لبايتات."""
    return hashlib.sha256(data).hexdigest()


def _hash_value(value):
    """بصمة SHA256 لقيمة واحدة.

    - بايتات: هاش المحتوى مباشرة.
    - مسار (``pathlib.Path`` أو نص يشير لملف موجود): هاش محتوى
      الملف — فالمسار نفسه لا يكفي، بل محتواه.
    - نص آخر: هاش ترميزه UTF-8.
    - قاموس/قائمة/عدد/منطقي/لا شيء: هاش JSON قانوني
      (مفاتيح مرتبة، بلا مسافات زائدة).
    """
    if isinstance(value, bytes):
        return _hash_bytes(value)
    if isinstance(value, Path):
        if not value.is_file():
            raise FileNotFoundError("ملف غير موجود: %s" % value)
        return _hash_bytes(value.read_bytes())
    if isinstance(value, str) and os.path.isfile(value):
        with open(value, "rb") as fh:
            return _hash_bytes(fh.read())
    if isinstance(value, str):
        return _hash_bytes(value.encode("utf-8"))
    return _hash_bytes(
        json.dumps(
            value, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False,
        ).encode("utf-8")
    )


def _hash_mapping(mapping):
    """بصمات قاموس مدخلات: بصمة لكل مفتاح + بصمة مجمّعة.

    البصمة المجمّعة تُحسب من سطور ``مفتاح=بصمة`` مرتبة أبجديًا،
    فهي حتمية مهما كان ترتيب إدخال المفاتيح.
    """
    per_key = {key: _hash_value(value) for key, value in mapping.items()}
    combined = "\n".join(
        "%s=%s" % (key, per_key[key]) for key in sorted(per_key)
    )
    return per_key, _hash_bytes(combined.encode("utf-8"))


class StageGate:
    """آلة حالات خط الإنتاج المرحلي.

    تبدأ في حالة ``doctor``، وكل انتقال دالة صريحة ترفض الانتقال
    خارج الترتيب بـ ``StageGateError`` يسمّي الحالة الحالية
    والمطلوبة.
    """

    def __init__(self):
        self._state = "doctor"
        self._steps = {}
        self._preview_hash = None
        self._settings_hash = None
        self._approved_preview_hash = None
        self._approved_settings_hash = None
        self._approval_note = None
        self._approved = False
        self._later_scenes_hash = None
        self._rendered = False

    # -- الحالة -------------------------------------------------
    @property
    def state(self):
        """الحالة الحالية من ``STAGES``."""
        return self._state

    @property
    def approved(self):
        """هل توجد موافقة صالحة حاليًا (بلا إعادة حساب)."""
        return self._approved

    def _require(self, expected):
        if self._state != expected:
            raise StageGateError(
                "الانتقال إلى %s مرفوض: الحالة الحالية %s والمطلوبة %s"
                % (expected, self._state, expected)
            )

    def _record(self, step, status, hashes, extra=None):
        entry = {"status": status, "hashes": dict(hashes)}
        if extra:
            entry.update(extra)
        self._steps[step] = entry

    # -- المراحل -------------------------------------------------
    def run_doctor(self, checks):
        """مرحلة ``doctor``: وجود الاعتماديات/الخطوط/المفاتيح فقط.

        ``checks`` قاموس ``الاسم → القيمة`` (مثال: اسم الاعتمادية
        إلى True/False أو رقم إصدارها أو مسار ملفها).
        """
        self._require("doctor")
        per_key, combined = _hash_mapping(dict(checks))
        hashes = dict(per_key)
        hashes["combined"] = combined
        self._record("doctor", "ok", hashes)
        self._state = "validate"
        return self._state

    def run_validate(self, inputs):
        """مرحلة ``validate``: ملفات حقيقية ومدة صوت وتغطية لقطات.

        ``inputs`` قاموس ``الاسم → القيمة``؛ أي مسار ملف غير موجود
        يرفع ``FileNotFoundError`` (فشل مغلق).
        """
        self._require("validate")
        per_key, combined = _hash_mapping(dict(inputs))
        hashes = dict(per_key)
        hashes["combined"] = combined
        self._record("validate", "ok", hashes)
        self._state = "preview"
        return self._state

    def make_preview(self, sample, seconds=PREVIEW_SECONDS):
        """مرحلة ``preview``: عينة أول ``seconds`` ثانية فقط.

        لا تتطلب اكتمال الفيلم: تقبل مدخلات جزئية (عينة أول
        20 ثانية) وتسجّل ذلك صراحة في التقرير (``partial_inputs``).
        ``sample`` بايتات العينة أو مسار ملفها.
        """
        self._require("preview")
        if not isinstance(seconds, int) or seconds <= 0:
            raise ValueError("مدة العينة يجب أن تكون عددًا صحيحًا موجبًا")
        preview_hash = _hash_value(sample)
        self._preview_hash = preview_hash
        self._record(
            "preview",
            "ok",
            {"sample": preview_hash},
            extra={
                "seconds": seconds,
                "partial_inputs": True,
                "complete_film_required": False,
            },
        )
        self._state = "approve"
        return self._state

    def approve(self, note, settings=None):
        """مرحلة ``approve``: ربط العينة المراجَعة بإعدادات إنتاجها.

        يحفظ بصمة العينة الحالية + بصمة الإعدادات؛ أي تغيير لاحق
        في أي منهما يُبطل الموافقة (انظر ``check_approval``).
        """
        self._require("approve")
        settings = {} if settings is None else dict(settings)
        _, settings_hash = _hash_mapping(settings)
        self._settings_hash = settings_hash
        self._approved_preview_hash = self._preview_hash
        self._approved_settings_hash = settings_hash
        self._approval_note = note
        self._approved = True
        self._record(
            "approve",
            "ok",
            {"sample": self._preview_hash, "settings": settings_hash},
            extra={"note": note},
        )
        self._state = "render"
        return self._state

    # -- التغييرات بعد العينة ------------------------------------
    def replace_preview(self, sample):
        """استبدال العينة بعد صنعها (مثال: تعديل نص/أصول/كابشن/صوت).

        مسموح بعد مرحلة ``preview`` (في حالتي ``approve`` أو
        ``render``). يحدّث بصمة العينة الحالية فقط؛ الموافقة
        السابقة — إن وُجدت — تصبح غير صالحة، ويكشف ذلك
        ``check_approval`` وتؤكده ``render`` بإرجاع الحالة إلى
        ``preview``.
        """
        if self._state not in ("approve", "render"):
            raise StageGateError(
                "استبدال العينة مرفوض: الحالة الحالية %s والمطلوبة "
                "approve أو render" % self._state
            )
        self._preview_hash = _hash_value(sample)
        self._steps.setdefault("preview", {}).setdefault("hashes", {})[
            "sample"
        ] = self._preview_hash
        return self._preview_hash

    def update_settings(self, settings):
        """تغيير الإعدادات العامة بعد اعتماد العينة.

        مسموح في حالتي ``approve`` أو ``render``. يحدّث بصمة
        الإعدادات الحالية فقط؛ الموافقة السابقة — إن وُجدت —
        تصبح غير صالحة (انظر ``replace_preview``).
        """
        if self._state not in ("approve", "render"):
            raise StageGateError(
                "تغيير الإعدادات مرفوض: الحالة الحالية %s والمطلوبة "
                "approve أو render" % self._state
            )
        _, settings_hash = _hash_mapping(dict(settings))
        self._settings_hash = settings_hash
        return self._settings_hash

    def add_later_scenes(self, scenes):
        """إضافة مشاهد لاحقة فقط (بعد العينة المعتمدة).

        مسموح بعد مرحلة ``validate`` (في حالات ``preview`` أو
        ``approve`` أو ``render``). بصمة اللقطات اللاحقة منفصلة
        ولا تدخل في بصمة العينة، فلا تُبطل الموافقة أبدًا.
        """
        if self._state not in ("preview", "approve", "render"):
            raise StageGateError(
                "إضافة مشاهد لاحقة مرفوضة: الحالة الحالية %s والمطلوبة "
                "preview أو approve أو render" % self._state
            )
        _, scenes_hash = _hash_mapping({"scenes": scenes})
        self._later_scenes_hash = scenes_hash
        self._steps.setdefault("later_scenes", {"status": "ok", "hashes": {}})
        self._steps["later_scenes"]["hashes"]["scenes"] = scenes_hash
        return scenes_hash

    # -- الموافقة والإنتاج ---------------------------------------
    def check_approval(self):
        """هل الموافقة الحالية صالحة؟ ترجع ``(صح/خطأ، السبب)``.

        تعيد حساب بصمتي العينة والإعدادات ومقارنتهما بالمربوطتين
        في ``approve``. عند أي عدم تطابق تُبطل الموافقة وترجع
        الحالة إلى ``preview`` (فشل مغلق).
        """
        if not self._approved:
            return False, "لا توجد موافقة بعد"
        if self._preview_hash != self._approved_preview_hash:
            self._invalidate("تغيّرت العينة المعتمدة")
            return False, "تغيّرت العينة المعتمدة"
        if self._settings_hash != self._approved_settings_hash:
            self._invalidate("تغيّرت إعدادات الإنتاج")
            return False, "تغيّرت إعدادات الإنتاج"
        return True, "الموافقة صالحة: العينة والإعدادات مطابقة للمعتمدة"

    def _invalidate(self, reason):
        self._approved = False
        self._approved_preview_hash = None
        self._approved_settings_hash = None
        if self._state in ("approve", "render"):
            self._state = "preview"
        if "approve" in self._steps:
            self._steps["approve"]["status"] = "invalidated"
            self._steps["approve"]["reason"] = reason

    def render(self):
        """مرحلة ``render``: يتحقق من العينة المعتمدة ثم يكمل.

        بلا موافقة صالحة يرفع ``StageGateError`` ويرجع الحالة إلى
        ``preview`` (فشل مغلق) — لا إنتاج بلا موافقة أبدًا.
        """
        self._require("render")
        valid, reason = self.check_approval()
        if not valid:
            raise StageGateError(
                "الإنتاج مرفوض: %s — الحالة عادت إلى preview" % reason
            )
        hashes = {
            "sample": self._approved_preview_hash,
            "settings": self._approved_settings_hash,
        }
        if self._later_scenes_hash is not None:
            hashes["later_scenes"] = self._later_scenes_hash
        self._record("render", "ok", hashes)
        self._rendered = True
        return self._state

    # -- الحفظ والاستعادة (لأمر stage-gate في CLI) ---------------
    def to_dict(self):
        """حالة البوابة كاملة كقاموس قابل للحفظ JSON.

        البصمات فقط — لا عينات ولا إعدادات خام — فملف الحالة
        آمن للمشاركة والمراجعة.
        """
        return {
            "state": self._state,
            "steps": {name: dict(entry)
                      for name, entry in self._steps.items()},
            "preview_hash": self._preview_hash,
            "settings_hash": self._settings_hash,
            "approved_preview_hash": self._approved_preview_hash,
            "approved_settings_hash": self._approved_settings_hash,
            "approval_note": self._approval_note,
            "approved": self._approved,
            "later_scenes_hash": self._later_scenes_hash,
            "rendered": self._rendered,
        }

    @classmethod
    def from_dict(cls, data):
        """استعد بوابة من ``to_dict`` — فشل مغلق عند أي فساد."""
        if not isinstance(data, dict):
            raise StageGateError("حالة بوابة تالفة: ليست قاموسًا")
        state = data.get("state")
        if state not in STAGES:
            raise StageGateError(
                "حالة بوابة تالفة: حالة غير معروفة %r" % (state,))
        gate = cls()
        gate._state = state
        steps = data.get("steps") or {}
        if not isinstance(steps, dict):
            raise StageGateError("حالة بوابة تالفة: steps ليست قاموسًا")
        gate._steps = {name: dict(entry) for name, entry
                       in steps.items() if isinstance(entry, dict)}
        gate._preview_hash = data.get("preview_hash")
        gate._settings_hash = data.get("settings_hash")
        gate._approved_preview_hash = data.get(
            "approved_preview_hash")
        gate._approved_settings_hash = data.get(
            "approved_settings_hash")
        gate._approval_note = data.get("approval_note")
        gate._approved = bool(data.get("approved"))
        gate._later_scenes_hash = data.get("later_scenes_hash")
        gate._rendered = bool(data.get("rendered"))
        return gate

    # -- التقرير --------------------------------------------------
    def report(self):
        """قاموس منظم بكل خطوة وحالتها وبصماتها وملاحظة الاعتماد."""
        approval = None
        if self._approval_note is not None:
            approval = {
                "note": self._approval_note,
                "sample_hash": self._approved_preview_hash,
                "settings_hash": self._approved_settings_hash,
                "valid": self._approved,
            }
        return {
            "state": self._state,
            "approved": self._approved,
            "rendered": self._rendered,
            "steps": {name: dict(entry) for name, entry in self._steps.items()},
            "approval": approval,
            "preview_hash": self._preview_hash,
            "settings_hash": self._settings_hash,
            "later_scenes_hash": self._later_scenes_hash,
        }
