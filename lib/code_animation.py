#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""محرك دمى ثنائي الأبعاد 2D (النمط س1 من مسح stickman-video-director).

إعادة بناء من الصفر (بايثون + Pillow فقط) لوصف التقرير، بلا سطر
منقول من أي مستودع وبلا شبكة وبلا قراءة ملفات خارج حزمة الشخصية:

* حزمة شخصية موثّقة (``build_puppet``): جسم ورأس وذراعان
  (مقبس، اتجاه خروج، طولان ثابتان، قطب ±1، مدى زوايا، انحناء
  مرفق) ورجلان؛ وأي مسار أصل يُفحص أنه داخل مجلد الحزمة.
* خمسة أوضاع مؤلَّفة مسبقًا (``POSES``): rest/reach/offer/
  receive/retract؛ والحركة استيفاء FK حتمي بينها
  (``interpolate_pose``).
* IK مستوٍ ثنائي العظام محدود لليد فقط (``solve_ik``): يرجع
  زاويتي الكتف والمرفق أو يرفض فشلًا مغلقًا إن كان الهدف خارج
  مدى الوصول؛ والقطب لا ينقلب أبدًا.
* رفض القفزات المفصلية (``validate_frame_sequence``): أي قفزة
  زاوية بين إطارين متتاليين فوق الحد الموثّق مرفوضة.
* ``ContactTimeline`` يملك الدعامة وأهداف المعاصم معًا: مالك
  واحد أو مالكان مشتركان، والانتقال المباشر بين مالكين
  منفصلين مرفوض — لا بد من فترة مشتركة أولًا.
* ``render_frames`` يرسم الدمية ستيكمان بـPillow ويرجع
  ``RenderResult``: ``beauty`` + أقنعة الأطراف + صورة هويات
  + ``qa`` (كسور رؤية فعلية، اتصال الأكمام، سجلات الرقبة،
  هاشات SHA256).

تنبيه صريح: المراجعة الآلية هنا (``qa``) «تسمح بالمراجعة
البصرية فقط» ولا تعني قبولًا — أي أن ``qa`` سليمًا لا يُعدّ
قبولًا للفيديو؛ القبول قرار مراجعة بشرية منفصلة. كل فحص في
هذا الموديول فاشل مغلق (``ValueError`` برسالة عربية) ولا
يوجد أي مسار «أفضل جهد» يتجاوز فشلًا بصمت.

اتفاق الزوايا (درجات، في مستوى الصورة، y للأسفل):
زاوية 0 تعني الاتجاه للأسفل تمامًا، والموجب يدور نحو اليمين
(باتجاه عقارب الساعة على الشاشة): نقطة على مسافة L بزاوية
``a`` هي ``(x + L*sin(a), y + L*cos(a))``. زاوية المرفق/
الركبة نسبية: تُضاف إلى زاوية الكتف/الورك لتعطي الاتجاه
المطلق للساعد/الساق. القطب +1 يعني انحناءً نحو اليمين
و−1 نحو اليسار، ولا ينقلب أبدًا في IK.

الحدود العددية المختارة (موثّقة هنا لا في مكان آخر):
* ``MAX_JOINT_JUMP_DEGREES = 60.0`` — أقصى قفزة زاوية
  مسموحة بين إطارين متتاليين (60 درجة للإطار الواحد عند
  30fps، أي 1800 درجة/ثانية)؛ فوقها يُرفض التسلسل. والحد
  سرعة زاوية لا عددًا ثابتًا: في الريندر يُقاس عكسيًا مع
  fps (عند 30fps يبقى 60).
* ``SLEEVE_CONTACT_PX = 60`` — المعصم «متصل» بالدعامة إن
  كان على بعد 60 بكسل أو أقل من مرساة الدعامة.
* ``NECK_TOLERANCE_PX = 2.0`` — تسامح اتصال الرقبة بالرأس.
* ``VISIBILITY_SAMPLES = 50`` — عدد عينات كل مقطع عند حساب
  كسر الرؤية الفعلي.

تعمل بـ ``python3 -m unittest tests.test_code_animation -v``
من ``~/workspace/studio/``.
"""
import hashlib
import io
import math
import os

from PIL import Image, ImageDraw, ImageFont

__all__ = [
    "MAX_JOINT_JUMP_DEGREES", "SLEEVE_CONTACT_PX",
    "NECK_TOLERANCE_PX", "VISIBILITY_SAMPLES",
    "JOINTS", "POSE_NAMES", "POSES",
    "build_puppet", "get_pose", "interpolate_pose",
    "solve_ik", "fk_arm", "validate_frame_sequence",
    "ContactTimeline", "render_frames",
]

# ---------------------------------------------------------------- حدود

MAX_JOINT_JUMP_DEGREES = 60.0
SLEEVE_CONTACT_PX = 60
NECK_TOLERANCE_PX = 2.0
VISIBILITY_SAMPLES = 50

# مفاصل الأوضاع (الترتيب ثابت ليتساوى دائمًا).
JOINTS = ("shoulder_left", "elbow_left",
          "shoulder_right", "elbow_right",
          "hip_left", "knee_left",
          "hip_right", "knee_right",
          "neck")

POSE_NAMES = ("rest", "reach", "offer", "receive", "retract")

# الأوضاع الخمسة مؤلَّفة مسبقًا (قواميس زوايا مفاصل بالدرجات).
# القيم داخل مدى الذراعين (−160..160) وانحناء المرفق (±150)
# ومدى الرجلين (−90..90) الافتراضيين في build_puppet.
POSES = {
    "rest": {"shoulder_left": 12.0, "elbow_left": 8.0,
             "shoulder_right": -12.0, "elbow_right": -8.0,
             "hip_left": 4.0, "knee_left": 6.0,
             "hip_right": -4.0, "knee_right": -6.0,
             "neck": 0.0},
    "reach": {"shoulder_left": 20.0, "elbow_left": 10.0,
              "shoulder_right": -140.0, "elbow_right": -15.0,
              "hip_left": 6.0, "knee_left": 8.0,
              "hip_right": -6.0, "knee_right": -8.0,
              "neck": -10.0},
    "offer": {"shoulder_left": 70.0, "elbow_left": 20.0,
              "shoulder_right": -70.0, "elbow_right": -20.0,
              "hip_left": 5.0, "knee_left": 5.0,
              "hip_right": -5.0, "knee_right": -5.0,
              "neck": 5.0},
    "receive": {"shoulder_left": 55.0, "elbow_left": 35.0,
                "shoulder_right": -55.0, "elbow_right": -35.0,
                "hip_left": 8.0, "knee_left": 10.0,
                "hip_right": -8.0, "knee_right": -10.0,
                "neck": 8.0},
    "retract": {"shoulder_left": 30.0, "elbow_left": 55.0,
                "shoulder_right": -30.0, "elbow_right": -55.0,
                "hip_left": 4.0, "knee_left": 12.0,
                "hip_right": -4.0, "knee_right": -12.0,
                "neck": -5.0},
}

# لوحة الاستوديو (ذهبي على داكن، كـ lib.kinetic_cards).
BG = (24, 18, 6)
GOLD = (232, 201, 106)
CREAM = (246, 236, 200)
LEG_COLOR = (200, 170, 90)
LIMB_COLORS = {"arm_left": (246, 236, 200),
               "arm_right": (232, 201, 106),
               "leg_left": (200, 170, 90),
               "leg_right": (160, 130, 60),
               "torso": (232, 201, 106),
               "head": (246, 236, 200)}
LIMB_NAMES = ("arm_left", "arm_right", "leg_left",
              "leg_right", "torso", "head")

# هندسة افتراضية لإطار 720×1280.
_DEFAULT_BODY = {"hip": (360.0, 720.0),
                 "shoulder_center": (360.0, 500.0),
                 "neck_length": 30.0}
_DEFAULT_HEAD = {"center": (360.0, 415.0), "radius": 55.0}
_DEFAULT_ARMS = {
    "left": {"socket": (332.0, 512.0), "exit_direction": -35.0,
             "upper": 115.0, "forearm": 105.0, "pole": -1,
             "angle_range": (-160.0, 160.0), "elbow_bend": 150.0},
    "right": {"socket": (388.0, 512.0), "exit_direction": 35.0,
              "upper": 115.0, "forearm": 105.0, "pole": 1,
              "angle_range": (-160.0, 160.0), "elbow_bend": 150.0},
}
_DEFAULT_LEGS = {
    "left": {"socket": (340.0, 720.0), "upper": 190.0,
             "lower": 180.0, "pole": -1,
             "angle_range": (-90.0, 90.0)},
    "right": {"socket": (380.0, 720.0), "upper": 190.0,
              "lower": 180.0, "pole": 1,
              "angle_range": (-90.0, 90.0)},
}
_DEFAULT_PROP_ANCHOR = (360.0, 640.0)


# ---------------------------------------------------------------- أدوات

def _is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) \
        and math.isfinite(value)


def _point(value, what):
    """تحقّق من نقطة (x, y) رقمية وارجعها زوج floats."""
    if (not isinstance(value, (list, tuple)) or len(value) != 2
            or not all(_is_number(v) for v in value)):
        raise ValueError("%s يجب أن تكون نقطة (x, y) رقمية: %r"
                         % (what, value))
    return (float(value[0]), float(value[1]))


def _positive_length(value, what):
    if not _is_number(value) or value <= 0:
        raise ValueError("%s يجب أن يكون طولًا موجبًا: %r" % (what, value))
    return float(value)


def _pole(value, what):
    if value not in (1, -1) or isinstance(value, bool):
        raise ValueError("%s يجب أن يكون قطبًا ±1: %r" % (what, value))
    return int(value)


def _angle_range(value, what):
    if (not isinstance(value, (list, tuple)) or len(value) != 2
            or not all(_is_number(v) for v in value)
            or not value[0] < value[1]):
        raise ValueError("%s يجب أن يكون مدى (min, max) مع min<max: %r"
                         % (what, value))
    return (float(value[0]), float(value[1]))


def _norm_deg(deg):
    """طبّع زاوية بالدرجات إلى (−180, 180]."""
    out = (deg + 180.0) % 360.0 - 180.0
    return 180.0 if out == -180.0 else out


def _dir(angle_deg):
    """اتجاه وحدة لزاوية (0 = للأسفل، موجب نحو اليمين)."""
    a = math.radians(angle_deg)
    return (math.sin(a), math.cos(a))


def _check_inside_package(package_dir, asset_path):
    """افحص أن مسار أصل يبقى داخل مجلد الحزمة (بلا هروب).

    يرجع المسار المطلق بعد التطبيع؛ ويرفض بأي مسار ينتهي
    خارج المجلد (``..`` أو رابط رمزي يخرج منه) بـValueError.
    الوجود على القرص لا يُفحص هنا — الفحص قيد مسار فقط.
    """
    if not isinstance(asset_path, str) or not asset_path:
        raise ValueError("مسار الأصل يجب أن يكون نصًا غير فارغ: %r"
                         % (asset_path,))
    base = os.path.realpath(package_dir)
    target = os.path.realpath(os.path.join(base, asset_path))
    if os.path.commonpath([base, target]) != base:
        raise ValueError(
            "مسار الأصل %r يهرب من مجلد الحزمة %s — مرفوض"
            % (asset_path, package_dir))
    return target


def _validate_arm(name, spec):
    if not isinstance(spec, dict):
        raise ValueError("مواصفة الذراع %r ليست قاموسًا" % (name,))
    for key in ("socket", "exit_direction", "upper", "forearm",
                "pole", "angle_range", "elbow_bend"):
        if key not in spec:
            raise ValueError("الذراع %r ناقصة الحقل %r" % (name, key))
    elbow_bend = spec["elbow_bend"]
    if not _is_number(elbow_bend) or not 0 < elbow_bend <= 180.0:
        raise ValueError("انحناء مرفق الذراع %r يجب أن يكون في (0, 180]: %r"
                         % (name, elbow_bend))
    exit_direction = spec["exit_direction"]
    if not _is_number(exit_direction):
        raise ValueError("اتجاه خروج الذراع %r غير رقمي: %r"
                         % (name, exit_direction))
    return {"socket": _point(spec["socket"], "مقبس الذراع %r" % name),
            "exit_direction": float(exit_direction),
            "upper": _positive_length(spec["upper"],
                                      "طول عضد الذراع %r" % name),
            "forearm": _positive_length(spec["forearm"],
                                        "طول ساعد الذراع %r" % name),
            "pole": _pole(spec["pole"], "قطب الذراع %r" % name),
            "angle_range": _angle_range(spec["angle_range"],
                                        "مدى زوايا الذراع %r" % name),
            "elbow_bend": float(elbow_bend)}


def _validate_leg(name, spec):
    if not isinstance(spec, dict):
        raise ValueError("مواصفة الرجل %r ليست قاموسًا" % (name,))
    for key in ("socket", "upper", "lower", "pole", "angle_range"):
        if key not in spec:
            raise ValueError("الرجل %r ناقصة الحقل %r" % (name, key))
    return {"socket": _point(spec["socket"], "مقبس الرجل %r" % name),
            "upper": _positive_length(spec["upper"],
                                      "طول فخذ الرجل %r" % name),
            "lower": _positive_length(spec["lower"],
                                      "طول ساق الرجل %r" % name),
            "pole": _pole(spec["pole"], "قطب الرجل %r" % name),
            "angle_range": _angle_range(spec["angle_range"],
                                        "مدى زوايا الرجل %r" % name)}


def _merge_side(defaults, overrides, what):
    """ادمج تجاوزي جانبين (left/right) فوق الافتراضيين."""
    if overrides is None:
        return {k: dict(v) for k, v in defaults.items()}
    if not isinstance(overrides, dict):
        raise ValueError("%s يجب أن تكون قاموسًا (left/right)" % what)
    out = {}
    for side in ("left", "right"):
        merged = dict(defaults[side])
        if side in overrides:
            if not isinstance(overrides[side], dict):
                raise ValueError("%s %r ليست قاموسًا" % (what, side))
            merged.update(overrides[side])
        out[side] = merged
    extra = sorted(set(overrides) - {"left", "right"})
    if extra:
        raise ValueError("%s فيها جوانب غير معروفة: %r" % (what, extra))
    return out


# ---------------------------------------------------------------- الحزمة

def build_puppet(name, package_dir=None, assets=None, body=None,
                 head=None, arms=None, legs=None):
    """ابنِ حزمة شخصية موثّقة وارجعها قاموسًا.

    ``name``: اسم غير فارغ (بلا اسم تُرفض الحزمة).
    ``package_dir``: مجلد الحزمة؛ إن أُعطي يجب أن يكون مجلدًا
    موجودًا، وكل مسار في ``assets`` يُفحص أنه يبقى داخله.
    ``assets``: قاموس اسم أصل ← مسار نسبي داخل الحزمة؛ مسار
    يهرب (``..`` أو رابط رمزي خارج) يرفض بـValueError.
    ``body``/``head``/``arms``/``legs``: تجاوزات جزئية فوق
    الهندسة الافتراضية (إطار 720×1280)؛ أي طول غير موجب أو
    قطب غير ±1 أو مدى زوايا معكوس يُرفض.

    يرجع قاموسًا فيه ``name`` و``package_dir`` و``body``
    (``hip``/``shoulder_center``/``neck_length``) و``head``
    (``center``/``radius``) و``arms`` و``legs`` (لكل جانب:
    مقبس واتجاه خروج وطولان ثابتان وقطب ومدى زوايا وانحناء
    مرفق للذراعين) و``assets`` (مسارات مطلقة موثّقة داخل
    الحزمة). بلا قراءة ملفات وبلا شبكة.
    """
    if not isinstance(name, str) or not name.strip():
        raise ValueError("حزمة بلا اسم مرفوضة — الاسم نص غير فارغ")
    if package_dir is not None:
        if not isinstance(package_dir, str) or not package_dir:
            raise ValueError("مجلد الحزمة غير صالح: %r" % (package_dir,))
        if not os.path.isdir(package_dir):
            raise ValueError("مجلد الحزمة غير موجود: %s" % package_dir)
    clean_assets = {}
    if assets is not None:
        if package_dir is None:
            raise ValueError(
                "أصول بلا package_dir مرفوضة — لا يمكن فحص مساراتها")
        if not isinstance(assets, dict):
            raise ValueError("الأصول يجب أن تكون قاموسًا اسم ← مسار")
        for asset_name, asset_path in assets.items():
            if not isinstance(asset_name, str) or not asset_name.strip():
                raise ValueError("اسم أصل غير صالح: %r" % (asset_name,))
            clean_assets[asset_name] = _check_inside_package(
                package_dir, asset_path)
    clean_body = dict(_DEFAULT_BODY)
    if body is not None:
        if not isinstance(body, dict):
            raise ValueError("الجسم يجب أن يكون قاموسًا")
        clean_body.update(body)
    clean_body["hip"] = _point(clean_body["hip"], "ورك الجسم")
    clean_body["shoulder_center"] = _point(
        clean_body["shoulder_center"], "مركز كتفي الجسم")
    clean_body["neck_length"] = _positive_length(
        clean_body["neck_length"], "طول الرقبة")
    clean_head = dict(_DEFAULT_HEAD)
    if head is not None:
        if not isinstance(head, dict):
            raise ValueError("الرأس يجب أن يكون قاموسًا")
        clean_head.update(head)
    clean_head["center"] = _point(clean_head["center"], "مركز الرأس")
    clean_head["radius"] = _positive_length(
        clean_head["radius"], "نصف قطر الرأس")
    clean_arms = {side: _validate_arm(side, spec)
                  for side, spec in
                  _merge_side(_DEFAULT_ARMS, arms, "الأذرع").items()}
    clean_legs = {side: _validate_leg(side, spec)
                  for side, spec in
                  _merge_side(_DEFAULT_LEGS, legs, "الأرجل").items()}
    return {"name": name.strip(),
            "package_dir": (os.path.realpath(package_dir)
                            if package_dir is not None else None),
            "body": clean_body, "head": clean_head,
            "arms": clean_arms, "legs": clean_legs,
            "assets": clean_assets}


def _validate_puppet(puppet):
    """تحقّق من بنية حزمة (كما يرجعها build_puppet) وأعدها."""
    if not isinstance(puppet, dict):
        raise ValueError("الحزمة يجب أن تكون قاموسًا")
    for key in ("name", "body", "head", "arms", "legs"):
        if key not in puppet:
            raise ValueError("الحزمة ناقصة الحقل %r" % key)
    if not isinstance(puppet["name"], str) or not puppet["name"].strip():
        raise ValueError("حزمة بلا اسم مرفوضة")
    body = puppet["body"]
    _point(body["hip"], "ورك الجسم")
    _point(body["shoulder_center"], "مركز كتفي الجسم")
    _positive_length(body["neck_length"], "طول الرقبة")
    _point(puppet["head"]["center"], "مركز الرأس")
    _positive_length(puppet["head"]["radius"], "نصف قطر الرأس")
    for side in ("left", "right"):
        _validate_arm(side, puppet["arms"][side])
        _validate_leg(side, puppet["legs"][side])
    return puppet


# ---------------------------------------------------------------- الأوضاع

def get_pose(name):
    """ارجع نسخة من وضع مؤلَّف مسبقًا باسمه (أو ValueError)."""
    if name not in POSES:
        raise ValueError("وضع غير معروف %r (المسموح: %s)"
                         % (name, ", ".join(POSE_NAMES)))
    return dict(POSES[name])


def _resolve_pose(pose, what):
    if isinstance(pose, str):
        return get_pose(pose)
    if not isinstance(pose, dict):
        raise ValueError("%s يجب أن تكون قاموس زوايا أو اسم وضع: %r"
                         % (what, pose))
    return pose


def interpolate_pose(pose_a, pose_b, t):
    """استيفاء FK حتمي بين وضعين (خطي لكل مفصل).

    ``pose_a``/``pose_b``: قاموسا زوايا أو اسما وضعين من
    ``POSES``؛ ويجب أن يحملا مفاتيح المفاصل نفسها تمامًا.
    ``t`` في [0, 1] — خارج النطاق مرفوض بـValueError.
    ``t=0`` يعيد ``pose_a`` و``t=1`` يعيد ``pose_b`` و``t=0.5``
    يعيد متوسط كل مفصل بالضبط. حتمي: نفس المدخلات تعطي نفس
    القاموس دائمًا.
    """
    a = _resolve_pose(pose_a, "الوضع الأول")
    b = _resolve_pose(pose_b, "الوضع الثاني")
    if not _is_number(t) or not 0.0 <= t <= 1.0:
        raise ValueError("t للاستيفاء يجب أن يكون في [0, 1]: %r" % (t,))
    if set(a) != set(b):
        raise ValueError(
            "الوضعان لا يحملان مفاتيح المفاصل نفسها "
            "(الأول: %r، الثاني: %r)"
            % (sorted(a), sorted(b)))
    out = {}
    for joint in sorted(a):
        if not _is_number(a[joint]) or not _is_number(b[joint]):
            raise ValueError("زاوية المفصل %r غير رقمية: %r / %r"
                             % (joint, a[joint], b[joint]))
        out[joint] = float(a[joint]) + (float(b[joint])
                                        - float(a[joint])) * float(t)
    return out


# ---------------------------------------------------------------- IK

def fk_arm(socket, lengths, shoulder_deg, elbow_deg):
    """حركة أمامية FK لذراع: ارجع (موضع المرفق، موضع المعصم).

    ``elbow_deg`` نسبية تُضاف إلى زاوية الكتف.
    """
    socket = _point(socket, "مقبس الذراع")
    if (not isinstance(lengths, (list, tuple)) or len(lengths) != 2):
        raise ValueError("الطولان يجب أن يكونا زوجًا (عضد، ساعد)")
    upper = _positive_length(lengths[0], "طول العضد")
    forearm = _positive_length(lengths[1], "طول الساعد")
    if not _is_number(shoulder_deg) or not _is_number(elbow_deg):
        raise ValueError("زاويتا الكتف/المرفق غير رقميتين")
    ds = _dir(shoulder_deg)
    elbow = (socket[0] + upper * ds[0], socket[1] + upper * ds[1])
    df = _dir(shoulder_deg + elbow_deg)
    wrist = (elbow[0] + forearm * df[0], elbow[1] + forearm * df[1])
    return elbow, wrist


def solve_ik(socket, lengths, target, pole):
    """IK مستوٍ ثنائي العظام لليد فقط (قانون جيب التمام).

    ``socket``: مقبس الكتف (x, y)؛ ``lengths``: (عضد، ساعد)
    طولان ثابتان موجبان؛ ``target``: هدف المعصم (x, y)؛
    ``pole``: ±1 — قطب الإدخال هو قطب الإخراج دائمًا، فإشارة
    زاوية المرفق المرجَعة تساوي ``pole`` (أو صفر عند الاستقامة
    التامة) ولا تنقلب أبدًا.

    يرجع ``(shoulder_deg, elbow_deg)`` بالدرجات (المرفق
    نسبية). يرفض فشلًا مغلقًا بـValueError إن كان الهدف خارج
    مدى الوصول: أبعد من مجموع الطولين، أو أقرب من فرقهما
    (يشمل الهدف على المقبس نفسه).
    """
    socket = _point(socket, "مقبس الكتف")
    if (not isinstance(lengths, (list, tuple)) or len(lengths) != 2):
        raise ValueError("الطولان يجب أن يكونا زوجًا (عضد، ساعد)")
    upper = _positive_length(lengths[0], "طول العضد")
    forearm = _positive_length(lengths[1], "طول الساعد")
    target = _point(target, "هدف المعصم")
    pole = _pole(pole, "قطب IK")
    dx, dy = target[0] - socket[0], target[1] - socket[1]
    dist = math.hypot(dx, dy)
    reach_max = upper + forearm
    reach_min = abs(upper - forearm)
    if dist > reach_max:
        raise ValueError(
            "هدف المعصم خارج مدى الوصول: البعد %.1f فوق مجموع "
            "الطولين %.1f" % (dist, reach_max))
    if dist < reach_min or dist == 0.0:
        raise ValueError(
            "هدف المعصم خارج مدى الوصول: البعد %.1f دون فرق "
            "الطولين %.1f" % (dist, reach_min))
    # زاوية اتجاه الهدف من المقبس (0 = للأسفل، موجب نحو اليمين).
    phi = math.degrees(math.atan2(dx, dy))
    # زاوية الكتف عن اتجاه الهدف.
    cos_alpha = (upper * upper + dist * dist - forearm * forearm) \
        / (2.0 * upper * dist)
    alpha = math.degrees(math.acos(max(-1.0, min(1.0, cos_alpha))))
    shoulder = _norm_deg(phi - pole * alpha)
    # الزاوية الداخلية عند المرفق، ثم الانحراف النسبي.
    cos_gamma = (upper * upper + forearm * forearm - dist * dist) \
        / (2.0 * upper * forearm)
    gamma = math.degrees(math.acos(max(-1.0, min(1.0, cos_gamma))))
    elbow = pole * (180.0 - gamma)
    return (shoulder, elbow)


# ---------------------------------------------------------------- القفزات

def validate_frame_sequence(poses, max_jump_degrees=MAX_JOINT_JUMP_DEGREES):
    """ارفض أي قفزة مفصلية بين إطارين متتاليين فوق الحد.

    ``poses``: تسلسل قواميس زوايا مفاصل (إطار لكل قاموس)؛
    والحد الافتراضي ``MAX_JOINT_JUMP_DEGREES = 60.0`` درجة
    للإطار الواحد عند 30fps. الفرق الزاوي دائري (170 إلى
    −170 قفزتها 20 لا 340). أي قفزة فوق الحد ترفض
    بـValueError يسمّي المفصل ورقمي الإطارين؛ وتسلسل فارغ
    أو بمفاتيح غير متطابقة مرفوض أيضًا. النجاح يرجع True.
    """
    if not _is_number(max_jump_degrees) or max_jump_degrees <= 0:
        raise ValueError("حد القفزة يجب أن يكون رقمًا موجبًا: %r"
                         % (max_jump_degrees,))
    if not isinstance(poses, (list, tuple)) or not poses:
        raise ValueError("تسلسل الإطارات فارغ — لا تحقق بلا إطارات")
    prev = None
    for i, pose in enumerate(poses):
        if not isinstance(pose, dict):
            raise ValueError("الإطار %d ليس قاموس زوايا" % i)
        for joint, value in pose.items():
            if not _is_number(value):
                raise ValueError(
                    "زاوية المفصل %r في الإطار %d غير رقمية: %r"
                    % (joint, i, value))
        if prev is not None:
            if set(pose) != set(prev):
                raise ValueError(
                    "مفاتيح مفاصل الإطار %d لا تطابق الإطار %d"
                    % (i, i - 1))
            for joint in sorted(pose):
                jump = abs((float(pose[joint]) - float(prev[joint])
                            + 180.0) % 360.0 - 180.0)
                if jump > max_jump_degrees:
                    raise ValueError(
                        "قفزة مفصلية مرفوضة: المفصل %r قفز %.1f درجة "
                        "بين الإطارين %d و %d (الحد %.1f درجة)"
                        % (joint, jump, i - 1, i, max_jump_degrees))
        prev = pose
    return True


# ---------------------------------------------------------------- التماس

class ContactTimeline:
    """خط زمني للتماس: يملك الدعامة وأهداف المعاصم معًا.

    لكل دعامة (``prop``، مثل ورقة أو غرض) مالك واحد أو
    مالكان مشتركان في كل لحظة. الانتقال المباشر من مالك
    منفصل إلى مالك منفصل آخر مرفوض صراحة — لا بد من فترة
    مشتركة أولًا عبر ``begin_shared`` (تشمل المالك الحالي
    والمالك الجديد)، ثم الانتقال إلى المالك الجديد وحده.
    المغادرة من فترة مشتركة إلى مالك خارجها مرفوضة أيضًا.

    الأزمنة بالثواني؛ الاستدعاء بلا ``time`` يستخدم ساعة
    داخلية تتقدم ثانية واحدة كل استدعاء (حتمية كاملة).
    ``owners_at(time)`` يرجع المالكين في لحظة (زوج مرتب،
    أو ``()`` قبل أول مالك)؛ وبلا ``prop`` يرجع قاموس
    دعامة ← مالكين. أهداف المعاصم (``set_wrist_target``)
    تُقرأ في الريندر وتُحلّ بـIK المحدود.
    """

    def __init__(self):
        self._segments = {}       # prop -> [(start, owners tuple)]
        self._wrist = {}          # arm -> [(start, target tuple)]
        self._prop_positions = {}  # prop -> (x, y)
        self._clock = 0.0

    # -- وقت ------------------------------------------------------
    def _next_time(self, time, last_start):
        if time is None:
            t = self._clock
            self._clock = t + 1.0
            return t
        if not _is_number(time) or time < 0:
            raise ValueError("الزمن يجب أن يكون رقمًا غير سالب: %r"
                             % (time,))
        if last_start is not None and time < last_start:
            raise ValueError(
                "الزمن %.3f قبل آخر تغيير (%.3f) — لا رجوع بالزمن"
                % (time, last_start))
        self._clock = max(self._clock, float(time) + 1.0)
        return float(time)

    # -- مالكون ----------------------------------------------------
    @staticmethod
    def _normalize_owner(owner):
        if isinstance(owner, str):
            if not owner.strip():
                raise ValueError("المالك اسم غير فارغ")
            return (owner.strip(),)
        if isinstance(owner, (list, tuple)) and 1 <= len(owner) <= 2:
            clean = []
            for o in owner:
                if not isinstance(o, str) or not o.strip():
                    raise ValueError("المالك اسم غير فارغ: %r" % (o,))
                clean.append(o.strip())
            if len(set(clean)) != len(clean):
                raise ValueError("مالكان مكرران في الملكية المشتركة: %r"
                                 % (owner,))
            return tuple(clean)
        raise ValueError(
            "المالك اسم واحد أو زوج مالكين مشتركين: %r" % (owner,))

    @staticmethod
    def _check_prop(prop):
        if not isinstance(prop, str) or not prop.strip():
            raise ValueError("الدعامة اسم غير فارغ")
        return prop.strip()

    def _record_owner(self, prop, owners, time):
        segments = self._segments.setdefault(prop, [])
        last_start = segments[-1][0] if segments else None
        t = self._next_time(time, last_start)
        if segments and segments[-1][1] == owners:
            return owners
        segments.append((t, owners))
        return owners

    def set_owner(self, prop, owner, time=None):
        """عيّن مالك دعامة (واحد أو زوج مشتركين) في لحظة.

        الانتقال المباشر من مالك منفصل إلى مالك منفصل آخر
        مرفوض بـValueError؛ والمشتركة الجديدة يجب أن تشمل
        المالك الحالي؛ والخروج من مشتركة إلى مالك خارجها
        مرفوض. يرجع زوج المالكين الحاليين.
        """
        prop = self._check_prop(prop)
        new = self._normalize_owner(owner)
        segments = self._segments.get(prop, [])
        current = segments[-1][1] if segments else None
        if current is not None:
            if len(current) == 1 and len(new) == 1 \
                    and current != new:
                raise ValueError(
                    "انتقال مباشر مرفوض للدعامة %r: من المالك %r "
                    "إلى المالك %r بلا فترة مشتركة — استدعِ "
                    "begin_shared أولًا" % (prop, current[0], new[0]))
            if len(current) == 1 and len(new) == 2 \
                    and current[0] not in new:
                raise ValueError(
                    "الملكية المشتركة الجديدة للدعامة %r يجب أن "
                    "تشمل المالك الحالي %r" % (prop, current[0]))
            if len(current) == 2 and len(new) == 1 \
                    and new[0] not in current:
                raise ValueError(
                    "الخروج من الملكية المشتركة للدعامة %r إلى "
                    "مالك خارجها %r مرفوض" % (prop, new[0]))
        return self._record_owner(prop, new, time)

    def begin_shared(self, prop, owners=None, time=None):
        """افتح فترة ملكية مشتركة (مالكان) لدعامة.

        ``owners``: زوج مالكين، أو اسم مالك ثانٍ واحد يُضاف
        إلى المالك الحالي المنفصل. الفترة المشتركة يجب أن
        تشمل المالك الحالي إن وُجد. يرجع زوج المالكين.
        """
        prop = self._check_prop(prop)
        segments = self._segments.get(prop, [])
        current = segments[-1][1] if segments else None
        if owners is None:
            raise ValueError(
                "begin_shared للدعامة %r تحتاج مالكين (زوج أو اسم "
                "مالك ثانٍ)" % prop)
        if isinstance(owners, str):
            if current is None or len(current) != 1:
                raise ValueError(
                    "begin_shared باسم ثانٍ واحد للدعامة %r تحتاج "
                    "مالكًا حاليًا منفصلًا" % prop)
            new = (current[0], owners.strip())
            if not owners.strip():
                raise ValueError("اسم المالك الثاني غير فارغ")
        else:
            new = self._normalize_owner(owners)
            if len(new) != 2:
                raise ValueError(
                    "begin_shared للدعامة %r تحتاج مالكين اثنين "
                    "بالضبط: %r" % (prop, owners))
        if current is not None and len(current) == 1 \
                and current[0] not in new:
            raise ValueError(
                "الفترة المشتركة للدعامة %r يجب أن تشمل المالك "
                "الحالي %r" % (prop, current[0]))
        return self._record_owner(prop, new, time)

    def owners_at(self, time, prop=None):
        """ارجع المالكين في لحظة (زوج مرتب، أو ``()`` قبل أول
        مالك). بلا ``prop``: قاموس دعامة ← مالكين لكل دعامة
        لها مالك في تلك اللحظة."""
        if not _is_number(time) or time < 0:
            raise ValueError("الزمن يجب أن يكون رقمًا غير سالب: %r"
                             % (time,))
        if prop is not None:
            prop = self._check_prop(prop)
            owners = ()
            for start, owned in self._segments.get(prop, []):
                if start <= time:
                    owners = owned
                else:
                    break
            return owners
        return {p: self.owners_at(time, p) for p in self._segments
                if self.owners_at(time, p)}

    def current_owners(self, prop):
        """مالكو دعامة الآن (آخر مالكين مسجَّلين، أو ``()``)."""
        prop = self._check_prop(prop)
        segments = self._segments.get(prop, [])
        return segments[-1][1] if segments else ()

    # -- مواضع الدعائم وأهداف المعاصم ------------------------------
    def set_prop_position(self, prop, position):
        """عيّن مرساة دعامة (x, y) — نقطة تماسها في الإطار."""
        prop = self._check_prop(prop)
        self._prop_positions[prop] = _point(
            position, "مرساة الدعامة %r" % prop)
        return self._prop_positions[prop]

    def prop_position(self, prop):
        """مرساة دعامة، أو مرساة افتراضية وسط الإطار."""
        prop = self._check_prop(prop)
        return self._prop_positions.get(prop, _DEFAULT_PROP_ANCHOR)

    def props(self):
        """أسماء الدعائم المسجَّلة (مالكون أو مواضع)."""
        return sorted(set(self._segments) | set(self._prop_positions))

    def set_wrist_target(self, arm, target, time=None):
        """عيّن هدف معصم (ذراع left/right) في لحظة — يُحلّ
        بـIK المحدود في الريندر، ويرفض الريندر فشلًا مغلقًا
        إن كان الهدف خارج مدى الوصول."""
        if arm not in ("left", "right"):
            raise ValueError("الذراع يجب أن تكون left أو right: %r"
                             % (arm,))
        target = _point(target, "هدف المعصم")
        segments = self._wrist.setdefault(arm, [])
        last_start = segments[-1][0] if segments else None
        t = self._next_time(time, last_start)
        segments.append((t, target))
        return target

    def wrist_target_at(self, time, arm):
        """هدف معصم ذراع في لحظة، أو None إن لم يُعيَّن بعد."""
        if not _is_number(time) or time < 0:
            raise ValueError("الزمن يجب أن يكون رقمًا غير سالب: %r"
                             % (time,))
        if arm not in ("left", "right"):
            raise ValueError("الذراع يجب أن تكون left أو right: %r"
                             % (arm,))
        target = None
        for start, point in self._wrist.get(arm, []):
            if start <= time:
                target = point
            else:
                break
        return target

    @property
    def duration_seconds(self):
        """مدة الخط الزمني: آخر تغيير + ثانية واحدة (≥ 1.0 ث)."""
        last = 0.0
        for segments in list(self._segments.values()) \
                + list(self._wrist.values()):
            if segments:
                last = max(last, segments[-1][0])
        return max(1.0, last + 1.0)


# ---------------------------------------------------------------- الريندر

def _pose_at_time(time, duration):
    """وضع FK في لحظة: استيفاء عبر الأوضاع الخمسة بالترتيب."""
    if duration <= 0:
        return get_pose("rest")
    progress = max(0.0, min(1.0, time / duration))
    span = len(POSE_NAMES) - 1
    pos = progress * span
    i = min(int(pos), span - 1)
    frac = pos - i
    if frac == 0.0:
        return get_pose(POSE_NAMES[i])
    return interpolate_pose(POSE_NAMES[i], POSE_NAMES[i + 1], frac)


def _joint_positions(puppet, pose):
    """مواضع كل المفاصل لوضع FK (إحداثيات بكسل)."""
    body = puppet["body"]
    head = puppet["head"]
    hip = body["hip"]
    shoulder_center = body["shoulder_center"]
    pos = {"hip": hip, "shoulder_center": shoulder_center,
           "head_center": head["center"], "head_radius": head["radius"]}
    for side in ("left", "right"):
        arm = puppet["arms"][side]
        elbow, wrist = fk_arm(
            arm["socket"], (arm["upper"], arm["forearm"]),
            pose["shoulder_" + side], pose["elbow_" + side])
        pos["socket_" + side] = arm["socket"]
        pos["elbow_" + side] = elbow
        pos["wrist_" + side] = wrist
        leg = puppet["legs"][side]
        knee, ankle = fk_arm(
            leg["socket"], (leg["upper"], leg["lower"]),
            pose["hip_" + side], pose["knee_" + side])
        pos["knee_" + side] = knee
        pos["ankle_" + side] = ankle
    return pos


def _limb_segments(pos):
    """مقاطع كل طرف: قاموس طرف ← قائمة مقاطع (نقطتان)."""
    return {
        "arm_left": [(pos["socket_left"], pos["elbow_left"]),
                     (pos["elbow_left"], pos["wrist_left"])],
        "arm_right": [(pos["socket_right"], pos["elbow_right"]),
                      (pos["elbow_right"], pos["wrist_right"])],
        "leg_left": [(pos["hip"], pos["knee_left"]),
                     (pos["knee_left"], pos["ankle_left"])],
        "leg_right": [(pos["hip"], pos["knee_right"]),
                      (pos["knee_right"], pos["ankle_right"])],
        "torso": [(pos["hip"], pos["shoulder_center"])],
        "head": [],  # دائرة — تُعامل خاصة في الرؤية والأقنعة.
    }


def _sampled_inside_fraction(segments, size, head_center=None,
                             head_radius=None):
    """كسور رؤية فعلية: نسبة عينات المقاطع داخل حدود الإطار."""
    width, height = size
    inside = total = 0
    for p1, p2 in segments:
        for k in range(VISIBILITY_SAMPLES + 1):
            t = k / VISIBILITY_SAMPLES
            x = p1[0] + (p2[0] - p1[0]) * t
            y = p1[1] + (p2[1] - p1[1]) * t
            total += 1
            if 0 <= x < width and 0 <= y < height:
                inside += 1
    if head_center is not None:
        for k in range(VISIBILITY_SAMPLES + 1):
            a = 2.0 * math.pi * k / VISIBILITY_SAMPLES
            x = head_center[0] + head_radius * math.cos(a)
            y = head_center[1] + head_radius * math.sin(a)
            total += 1
            if 0 <= x < width and 0 <= y < height:
                inside += 1
    return round(inside / total, 4) if total else 1.0


def _draw_puppet_on(draw, pos, width=8):
    """ارسم الدمية ستيكمان (خطوط/دوائر) على رسّام PIL."""
    for side, color in (("left", CREAM), ("right", GOLD)):
        draw.line([pos["socket_" + side], pos["elbow_" + side],
                   pos["wrist_" + side]], fill=color, width=width,
                  joint="curve")
        draw.line([pos["hip"], pos["knee_" + side],
                   pos["ankle_" + side]], fill=LEG_COLOR, width=width,
                  joint="curve")
    draw.line([pos["hip"], pos["shoulder_center"]], fill=GOLD,
              width=width + 2)
    # رقبة: من مركز الكتفين إلى أسفل الرأس.
    neck_top = pos["shoulder_center"]
    neck_bottom = (pos["head_center"][0],
                   pos["head_center"][1] + pos["head_radius"])
    draw.line([neck_top, neck_bottom], fill=CREAM, width=6)
    r = pos["head_radius"]
    cx, cy = pos["head_center"]
    draw.ellipse([cx - r, cy - r, cx + r, cy + r],
                 outline=GOLD, width=4)
    for key in ("socket_left", "socket_right", "elbow_left",
                "elbow_right", "wrist_left", "wrist_right",
                "knee_left", "knee_right", "ankle_left",
                "ankle_right", "hip", "shoulder_center"):
        x, y = pos[key]
        draw.ellipse([x - 6, y - 6, x + 6, y + 6], fill=GOLD)


def _png_bytes(image):
    buf = io.BytesIO()
    image.save(buf, format="PNG")
    return buf.getvalue()


def render_frames(puppet, timeline=None, fps=30, size=(720, 1280)):
    """ارسم إطارات الدمية وارجع RenderResult (قاموس).

    ``puppet``: حزمة من ``build_puppet``؛ ``timeline``:
    ``ContactTimeline`` أو None (خط فارغ)؛ ``fps``: 1..120؛
    ``size``: (عرض، ارتفاع) بكسل. المدة من الخط الزمني
    (آخر تغيير + ثانية، ≥ 1.0 ث)؛ والوضع في كل إطار استيفاء
    FK عبر الأوضاع الخمسة بالترتيب، مع تجاوز IK محدود لليد
    متى عيّن الخط هدف معصم في تلك اللحظة (هدف خارج المدى
    يرفض الريندر فشلًا مغلقًا).

    يرجع قاموسًا: ``frames`` (صور PIL لكل إطار)، و``beauty``
    (صورة PIL للإطار المرجعي الأوسط)، و``limb_masks``
    (أقنعة PIL لكل طرف في الإطار المرجعي)، و``identity``
    (صورة PIL بألوان وهويات مميزة لكل طرف/مفصل)، و``qa``
    (``visibility_breaks``: كسور رؤية فعلية محسوبة لكل طرف،
    و``sleeve_contact``: اتصال الأكمام بالدعامة، و``neck_log``:
    سجل رقبة لكل إطار، و``sha256``: هاشات SHA256 لكل دليل)،
    إضافة إلى ``fps`` و``size`` و``frame_count`` و
    ``reference_frame``. حتمي: نفس المدخلات تعطي نفس
    الإطارات والهاشات — بلا شبكة وبلا قراءة ملفات.

    والمراجعة الآلية هنا تسمح بالمراجعة البصرية فقط ولا
    تعني قبولًا: ``qa`` سليمًا لا يقبل الفيديو، والقبول
    قرار مراجعة بشرية منفصلة.
    """
    _validate_puppet(puppet)
    if not isinstance(fps, int) or isinstance(fps, bool) \
            or not 1 <= fps <= 120:
        raise ValueError("fps يجب أن يكون عددًا صحيحًا في 1..120: %r"
                         % (fps,))
    if (not isinstance(size, (list, tuple)) or len(size) != 2
            or not all(isinstance(v, int) and not isinstance(v, bool)
                       and v > 0 for v in size)):
        raise ValueError("size يجب أن تكون (عرض، ارتفاع) صحيحين "
                         "موجبين: %r" % (size,))
    size = (int(size[0]), int(size[1]))
    duration = timeline.duration_seconds if timeline is not None else 1.0
    n_frames = max(1, int(round(duration * fps)))
    ref_index = n_frames // 2

    frames = []
    poses = []
    positions = []
    for i in range(n_frames):
        time = i / float(fps)
        pose = _pose_at_time(time, duration)
        if timeline is not None:
            for side in ("left", "right"):
                target = timeline.wrist_target_at(time, side)
                if target is not None:
                    arm = puppet["arms"][side]
                    shoulder, elbow = solve_ik(
                        arm["socket"], (arm["upper"], arm["forearm"]),
                        target, arm["pole"])
                    pose["shoulder_" + side] = shoulder
                    pose["elbow_" + side] = elbow
        pos = _joint_positions(puppet, pose)
        img = Image.new("RGB", size, BG)
        draw = ImageDraw.Draw(img)
        _draw_puppet_on(draw, pos)
        frames.append(img)
        poses.append(pose)
        positions.append(pos)

    # تحقق أخير من التسلسل كاملًا بحد مقاس زمنيًا: الحد سرعة
    # زاوية 60 درجة/إطار عند 30fps = 1800 درجة/ث، فيُقاس حد
    # الإطار الواحد عكسيًا مع fps (عند 30fps يبقى 60).
    validate_frame_sequence(
        poses, max_jump_degrees=MAX_JOINT_JUMP_DEGREES * 30.0 / fps)

    ref_pos = positions[ref_index]
    beauty = frames[ref_index]
    segments = _limb_segments(ref_pos)

    limb_masks = {}
    for limb in LIMB_NAMES:
        mask = Image.new("L", size, 0)
        md = ImageDraw.Draw(mask)
        for p1, p2 in segments[limb]:
            md.line([p1, p2], fill=255, width=10)
        if limb == "head":
            r = ref_pos["head_radius"]
            cx, cy = ref_pos["head_center"]
            md.ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
        for key in ("socket_left", "elbow_left", "wrist_left",
                    "socket_right", "elbow_right", "wrist_right",
                    "knee_left", "ankle_left", "knee_right",
                    "ankle_right", "hip", "shoulder_center"):
            limb_of = ("arm_left" if key.endswith("_left")
                       and key in ("socket_left", "elbow_left",
                                   "wrist_left")
                       else "arm_right" if key.endswith("_right")
                       and key in ("socket_right", "elbow_right",
                                   "wrist_right")
                       else "leg_left" if key in ("knee_left",
                                                  "ankle_left")
                       else "leg_right" if key in ("knee_right",
                                                   "ankle_right")
                       else "torso")
            if limb_of == limb:
                x, y = ref_pos[key]
                md.ellipse([x - 6, y - 6, x + 6, y + 6], fill=255)
        limb_masks[limb] = mask

    identity = Image.new("RGB", size, BG)
    idraw = ImageDraw.Draw(identity)
    font = ImageFont.load_default()
    for limb in LIMB_NAMES:
        color = LIMB_COLORS[limb]
        for p1, p2 in segments[limb]:
            idraw.line([p1, p2], fill=color, width=8)
        if limb == "head":
            r = ref_pos["head_radius"]
            cx, cy = ref_pos["head_center"]
            idraw.ellipse([cx - r, cy - r, cx + r, cy + r],
                          outline=color, width=4)
    for key, label in (("socket_left", "SL"), ("elbow_left", "EL"),
                       ("wrist_left", "WL"), ("socket_right", "SR"),
                       ("elbow_right", "ER"), ("wrist_right", "WR"),
                       ("knee_left", "KL"), ("ankle_left", "AL"),
                       ("knee_right", "KR"), ("ankle_right", "AR"),
                       ("hip", "HIP"), ("shoulder_center", "SH")):
        x, y = ref_pos[key]
        idraw.ellipse([x - 6, y - 6, x + 6, y + 6], fill=(255, 255, 255))
        idraw.text((x + 10, y - 6), label, fill=(255, 255, 255),
                   font=font)
    idraw.text((ref_pos["head_center"][0] + 10,
                ref_pos["head_center"][1] - 6), "HEAD",
               fill=(255, 255, 255), font=font)

    visibility = {}
    for limb in LIMB_NAMES:
        if limb == "head":
            visibility[limb] = _sampled_inside_fraction(
                [], size, head_center=ref_pos["head_center"],
                head_radius=ref_pos["head_radius"])
        else:
            visibility[limb] = _sampled_inside_fraction(
                segments[limb], size)
    prop_name = timeline.props()[0] if timeline is not None \
        and timeline.props() else "prop"
    anchor = timeline.prop_position(prop_name) \
        if timeline is not None else _DEFAULT_PROP_ANCHOR
    sleeve_contact = {}
    for side in ("left", "right"):
        wrist = ref_pos["wrist_" + side]
        dist = math.hypot(wrist[0] - anchor[0], wrist[1] - anchor[1])
        sleeve_contact[side] = dist <= SLEEVE_CONTACT_PX
    sleeve_contact["prop"] = prop_name
    sleeve_contact["threshold_px"] = SLEEVE_CONTACT_PX
    neck_log = []
    for i, pos in enumerate(positions):
        dist = math.hypot(
            pos["head_center"][0] - pos["shoulder_center"][0],
            pos["head_center"][1] - pos["shoulder_center"][1])
        expected = puppet["body"]["neck_length"] + pos["head_radius"]
        neck_log.append({
            "frame": i,
            "neck_angle": poses[i]["neck"],
            "head_center": [round(pos["head_center"][0], 2),
                            round(pos["head_center"][1], 2)],
            "neck_connected": abs(dist - expected) <= NECK_TOLERANCE_PX,
        })
    sha256 = {"beauty": hashlib.sha256(_png_bytes(beauty)).hexdigest(),
              "identity": hashlib.sha256(
                  _png_bytes(identity)).hexdigest()}
    for limb in LIMB_NAMES:
        sha256["limb_masks." + limb] = hashlib.sha256(
            _png_bytes(limb_masks[limb])).hexdigest()
    qa = {"visibility_breaks": visibility,
          "sleeve_contact": sleeve_contact,
          "neck_log": neck_log,
          "sha256": sha256}
    return {"beauty": beauty, "limb_masks": limb_masks,
            "identity": identity, "qa": qa,
            "frames": frames, "fps": fps, "size": size,
            "frame_count": n_frames, "reference_frame": ref_index}
