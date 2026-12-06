#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""برومبت الأداء المنظَّم للأفاتار الناطق — جولة v0.1.38 (بند 8).

يبني برومبت أداء إنجليزيًا (برومبتات LongCat إنجليزية) بأربع
خانات: الشخصية والتعبير والإيماءة والكاميرا. نوع المشهد
يضبط افتراضيات الإيماءة/التعبير:

- narration (سرد): هادئ دافئ، حركات رأس خفيفة ونظرة ثابتة.
- dialogue (حوار): معبّر، يدير رأسه قليلًا عند مخاطبة المستمع.
- singing (غناء): إيقاعي عاطفي.

الشخصية الافتراضية راوٍ مصري هادئ دافئ (رجل — قاعدة الخط:
الراوي دائمًا رجل). أي خانة فارغة صراحةً (سلسلة فارغة) تُرفض
بخطأ عربي؛ أما الغائب (None) فيُستبدل بالافتراضي.
"""
# أنواع المشاهد الصالحة.
SCENE_TYPES = ("narration", "dialogue", "singing")

# --- قالب البرومبت العمودي 9:16 الموحّد (جولة أنماط v0.1.68) ---
# google-flow-mcp §9.4.1/§6.7: ثوابت الاستوديو في كل برومبت
# توليد — شخصيات ثابتة، أنمي قصصي، بلا نص مخبوز في الصورة،
# إضاءة دافئة. البرومبتات إنجليزية دائمًا، والراوي والكابشن
# عربي (انظر lib/i18n.py: قاموس المصطلحات الثابت).
DEFAULT_ASPECT_RATIO = "9:16"

STORY_STYLE_SUFFIX = (
    "storybook anime style, consistent characters, "
    "no text in the image, no watermark")

# الإضاءة تصنع المزاج (story-video §6.15): مصدر ضوء دافئ
# + ملء بارد + لمسة قوية واحدة — توجيه موحّد لثبات المزاج
# البصري عبر الحلقات.
LIGHTING_PROMPT = (
    "warm practical key light, cool fill light so night "
    "shots stay readable after compression, one strong "
    "accent light (a door gap, a glowing screen, or a "
    "whistle)")

VERTICAL_FRAME_TEMPLATE = (
    "Vertical 9:16 {width}x{height} still image, "
    + STORY_STYLE_SUFFIX + ", " + LIGHTING_PROMPT + ". "
    "Scene: {scene}")


# الشخصية الافتراضية: راوٍ مصري هادئ دافئ (رجل).
DEFAULT_PERSONA = (
    "A middle-aged Egyptian male storyteller, warm and calm")

# الكاميرا الافتراضية: ثابتة، لقطة متوسطة قريبة، على مستوى العين.
DEFAULT_CAMERA = "static camera, medium close-up, eye level"

# افتراضيات التعبير/الإيماءة لكل نوع مشهد.
SCENE_DEFAULTS = {
    "narration": {
        "expression": "calm and warm, storytelling tone",
        "gesture": "subtle head movements, steady gaze",
    },
    "dialogue": {
        "expression": "expressive and engaged",
        "gesture": "turns head slightly when addressing the listener",
    },
    "singing": {
        "expression": "emotive",
        "gesture": "rhythmic head movement, emotive expression",
    },
}


class AvatarPromptError(Exception):
    """خطأ برومبت أداء — رسالة عربية."""


def _slot(value, default, name):
    """خانة برومبت: None ← افتراضي؛ فارغة ← خطأ؛ غير ذلك ← كما هي."""
    if value is None:
        return default
    if not isinstance(value, str) or not value.strip():
        raise AvatarPromptError(
            "خانة برومبت الأداء «%s» فارغة — اكتب وصفًا أو اتركها "
            "بلا قيمة للافتراضي" % name)
    return value.strip()


def _validate_scene_type(scene_type):
    if scene_type not in SCENE_TYPES:
        raise AvatarPromptError(
            "نوع المشهد غير معروف: %s (الصالح: %s)"
            % (scene_type, "، ".join(SCENE_TYPES)))
    return scene_type


def build_performance_prompt(persona=None, expression=None,
                             gesture=None, camera=None,
                             scene_type="narration", hero_mark=None):
    """ابنِ برومبت أداء إنجليزيًا بأربع خانات.

    persona/expression/gesture/camera: نص أو None للافتراضي؛
    وسلسلة فارغة تُرفض. scene_type يضبط افتراضيات التعبير
    والإيماءة (narration/dialogue/singing).
    hero_mark (اختياري): «علامة البطل» — قبعة/وشاح/لون
    واحد يميّز البطل في كل حلقة (story-video §6.16)؛
    يُلحق بالبرومبت كخانة خامسة لثبات الشخصية.
    يرجع نص البرومبت الإنجليزي.
    """
    scene_type = _validate_scene_type(scene_type)
    defaults = SCENE_DEFAULTS[scene_type]
    persona = _slot(persona, DEFAULT_PERSONA, "الشخصية")
    expression = _slot(expression, defaults["expression"], "التعبير")
    gesture = _slot(gesture, defaults["gesture"], "الإيماءة")
    camera = _slot(camera, DEFAULT_CAMERA, "الكاميرا")
    prompt = ("Persona: %s. Expression: %s. Gesture: %s. Camera: %s."
              % (persona, expression, gesture, camera))
    if hero_mark is not None:
        mark = _slot(hero_mark, "", "علامة البطل")
        prompt += " Hero mark: %s." % mark
    return prompt


def build_frame_prompt(scene, hero_mark=None, character_card=None,
                       aspect_ratio=DEFAULT_ASPECT_RATIO):
    """ابنِ برومبت إطار (صورة مشهد) إنجليزيًا بالقالب
    العمودي الموحّد 9:16.

    scene: وصف المشهد (نص غير فارغ — وإلا خطأ عربي).
    hero_mark: علامة البطل (قبعة/وشاح/لون) تُلحق بالبرومبت.
    character_card: بطاقة شخصية (قاموس من
    lib.avatar_profiles.build_character_card أو نص جاهز)
    تُرفق كمرجع ثابت للشخصية. aspect_ratio: نسبة التوليد
    (الافتراضي 9:16؛ والمقاس من خريطة lib.capabilities
    المركزية — نسبة مجهولة تُرفض).
    يرجع نص البرومبت الإنجليزي.
    """
    if not isinstance(scene, str) or not scene.strip():
        raise AvatarPromptError(
            "وصف المشهد فارغ — لا يُبنى برومبت إطار")
    from lib import capabilities as caps_lib
    size = caps_lib.generation_size(aspect_ratio)
    prompt = VERTICAL_FRAME_TEMPLATE.format(
        width=size["width"], height=size["height"],
        scene=scene.strip())
    if character_card is not None:
        prompt = attach_character_card(prompt, character_card)
    if hero_mark is not None:
        mark = _slot(hero_mark, "", "علامة البطل")
        prompt += " Hero mark: %s." % mark
    return prompt


def build_motion_prompt(scene, duration_seconds=8, hero_mark=None):
    """ابنِ برومبت حركة إنجليزيًا للقطة (تحريك إطار البداية).

    scene: وصف الحركة/المشهد (نص غير فارغ). duration_seconds:
    مدة اللقطة (1–8 ثوانٍ — اللقطة الواحدة مشهد ≤ 8 ثوانٍ).
    hero_mark: علامة البطل اختياريًا لثبات الشخصية.
    يرجع نص البرومبت الإنجليزي.
    """
    if not isinstance(scene, str) or not scene.strip():
        raise AvatarPromptError(
            "وصف الحركة فارغ — لا يُبنى برومبت حركة")
    if isinstance(duration_seconds, bool) \
            or not isinstance(duration_seconds, (int, float)) \
            or duration_seconds <= 0 or duration_seconds > 8:
        raise AvatarPromptError(
            "مدة اللقطة يجب أن تكون بين 1 و8 ثوانٍ (وصلت: %s)"
            % (duration_seconds,))
    prompt = ("Animate this vertical 9:16 still into a %s-second "
              "video clip: %s. Smooth continuous motion, "
              "consistent characters, %s."
              % (_format_duration(duration_seconds), scene.strip(),
                 LIGHTING_PROMPT))
    if hero_mark is not None:
        mark = _slot(hero_mark, "", "علامة البطل")
        prompt += " Hero mark: %s." % mark
    return prompt


def _format_duration(duration_seconds):
    """مدة بأقصر صيغة (8 لا 8.0)."""
    if float(duration_seconds) == int(duration_seconds):
        return str(int(duration_seconds))
    return str(duration_seconds)


def attach_character_card(prompt, character_card):
    """أرفق «بطاقة شخصية» ثابتة ببرومبت توليد.

    character_card: قاموس بطاقة (من lib.avatar_profiles)
    أو نص إنجليزي جاهز. يرجع البرومبت + سطر مرجع الشخصية.
    """
    if not isinstance(prompt, str) or not prompt.strip():
        raise AvatarPromptError(
            "البرومبت فارغ — لا تُرفق به بطاقة شخصية")
    if isinstance(character_card, dict):
        from lib import avatar_profiles as profiles_lib
        reference = profiles_lib.character_card_text(character_card)
    elif isinstance(character_card, str) \
            and character_card.strip():
        reference = character_card.strip()
    else:
        raise AvatarPromptError(
            "بطاقة الشخصية غير صالحة — قاموس بطاقة أو نص غير فارغ")
    return "%s\nCharacter reference: %s" % (prompt.strip(), reference)



def prompt_from_scene(scene):
    """برومبت من قاموس مشهد {type, persona?, expression?,
    gesture?, camera?, hero_mark?} — type هو scene_type
    (افتراضي narration)؛ وhero_mark علامة البطل اختياريًا."""
    if not isinstance(scene, dict):
        raise AvatarPromptError(
            "المشهد يجب أن يكون قاموسًا (القيمة: %s)" % (scene,))
    return build_performance_prompt(
        persona=scene.get("persona"),
        expression=scene.get("expression"),
        gesture=scene.get("gesture"),
        camera=scene.get("camera"),
        scene_type=scene.get("type") or "narration",
        hero_mark=scene.get("hero_mark"))


def prompt_to_manifest(prompt, scene_type="narration"):
    """حوّل برومبتًا إلى حقلي بيان: performance_prompt + scene_type."""
    if not isinstance(prompt, str) or not prompt.strip():
        raise AvatarPromptError("برومبت الأداء فارغ — لا يُسجَّل في البيان")
    scene_type = _validate_scene_type(scene_type)
    return {"performance_prompt": prompt.strip(),
            "scene_type": scene_type}
