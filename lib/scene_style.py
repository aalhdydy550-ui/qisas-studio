#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""كتالوج أساليب مشاهد أصلية لقصص عربية — قراءة فقط، بلا شبكة.

المصدر: مسح petergpt/cpp-3d-styles (2026-12-14، قراءة ساكنة):
مكتبة أساليب أنيميشن ثلاثي الأبعاد، كل أسلوب فيلم قصير +
وصفة مظهر + كود، وسير عمل وكيل يقترح حتى ثلاثة أساليب
ويرشّح واحدًا مع شرح أثره على إحساس الفيلم، ويدرس لقطة
ويكيّفها لقصة جديدة، ويختبر اللقطة بحركة قصيرة قبل الريندر
الكامل، ويسلّم فيلمًا وكودًا قابلًا للتحرير، مع زر نسخ
وصفة. الأنماط المأخوذة فقط: (1) كتالوج أساليب موصوفة
بإضاءة/ألوان/كاميرا/حركة/مزاج، (2) اقتراح حتى ثلاثة مع
ترشيح واحد مبرر بأثره على الإحساس، (3) وصفة قابلة للنسخ،
(4) اختبار لقطة قصيرة قبل الإنتاج الكامل.

المرفوض صراحة: محرك C++ نفسه وأساليبه الـ630 ووصفاتهم
وأسماؤهم (نسخ وثقل لا يخدم خط قصص عمودية 50–60 ثانية)،
ومكتبة الأفلام (1.1GB) والمهارة (33MB) — لا تنزيل ولا
استيراد. الأساليب الستة عشر هنا أصلية مكتوبة لبيئات قصصنا
(حارة، مجلس، سوق، قرية، محكمة، بيت قديم...) وثوابتنا:
عمودي 9:16، وجه ظاهر، نص أسفل الصورة فقط، شعار الصفحة،
ولقطة هوك تُفهم من الإطار الأول.

الأفعال (عبر ``scene-style`` في studio.py):
- ``list_styles(tag)``: الكتالوج أو المصفّى بوسم/نوع.
- ``suggest(mood, genre, text)``: حتى 3 أساليب مرتبة
  بنقاط مطابقة معلنة + ترشيح واحد مبرر؛ بلا مطابقة يُعلن
  ذلك ويقترح الأساليب الأعمّ استعمالًا بدل اختراع ملاءمة.
- ``recipe(style_id, scene, kind)``: وصفة نسخ جاهزة —
  كتلة عربية للمراجعة وبرومبت إنجليزي واحد للمولّد
  (صورة أو فيديو) مع قيود الثوابت.
- ``shot_test(style_id, scene, seconds)``: قائمة فحص لقطة
  اختبار قصيرة قبل الإنتاج الكامل + تنبيهات مستنتجة من
  وصف المشهد نفسه (غياب وجه/فعل، مدة طويلة...).

كل شيء حتمي ومحلي: لا توليد ولا شبكة ولا كتابة ملفات.
"""
import re
import unicodedata


class SceneStyleError(ValueError):
    """خطأ مدخل أسلوب مشهد (رسالته عربية)."""


# كل أسلوب: معرّف، اسم عربي، إضاءة، ألوان، كاميرا، حركة،
# مزاج، أنواع قصص يناسبها، وسوم بحث، أثره على إحساس
# الفيلم، محذور خاص به، وسطر برومبت إنجليزي أصلي للمولّد.
STYLES = (
    {
        "id": "fajr-hara",
        "name": "فجر الحارة",
        "lighting": "ضوء فجر ذهبي مائل يدخل زقاقًا ضيقًا، ظلال زرقاء باردة على الجدران",
        "palette": "عنبري دافئ مقابل أزرق ظلّي، تشبع متوسط",
        "camera": "لقطة متوسطة بمستوى العين، وجه البطل في الثلث العلوي",
        "motion": "دفع بطيء جدًا للأمام، غبار يطفو في شعاع الضوء",
        "mood": "أمل هادئ وبداية جديدة",
        "genres": ("أمل", "بر والدين", "توبة", "عبرة"),
        "tags": ("فجر", "حارة", "صباح", "بداية", "زقاق"),
        "effect": "يجعل المشاهد يشعر أن الفرج قريب قبل أن يقوله الراوي، فيصدّق العبرة عاطفيًا",
        "caution": "لا ترفع التشبع حتى لا يصير الفجر إعلانًا؛ الوجه يجب أن يبقى مقروءًا لا ظلًا",
        "prompt_en": "golden dawn light slanting into a narrow old alley, warm amber against cool blue shadows, floating dust in the light beam, slow gentle push-in",
    },
    {
        "id": "layl-samt",
        "name": "ليل الصمت",
        "lighting": "قمر بارد من نافذة واحدة، بقعة ضوء صغيرة على الوجه وباقي الغرفة غارق",
        "palette": "أزرق ليلي عميق مع لمسة فضية، تباين عالٍ",
        "camera": "لقطة قريبة ثابتة، مساحة فارغة واسعة حول الشخصية",
        "motion": "ثبات شبه كامل، حركة ستارة أو ظل عابر فقط",
        "mood": "وحدة وندم وتفكير طويل",
        "genres": ("حزن", "ندم", "غموض", "عبرة"),
        "tags": ("ليل", "وحدة", "ندم", "صمت", "قمر"),
        "effect": "الصمت البصري يطيل لحظة الندم في ذهن المشاهد ويجعله يكمل الحوار داخليًا",
        "caution": "الظلام الزائد يقتل اللقطة على شاشة هاتف ساطعة؛ أبقِ الوجه مضاءً بوضوح",
        "prompt_en": "cold moonlight through a single window, small pool of light on the face, deep blue night tones, locked-off close shot, near-stillness",
    },
    {
        "id": "majlis-dafi",
        "name": "مجلس دافئ",
        "lighting": "مصباح أو فانوس جانبي دافئ، وجوه مضيئة من جهة واحدة",
        "palette": "بنيات وذهبيات دافئة، جلد طبيعي بلا تجميل",
        "camera": "لقطة متوسطة على مستوى الجالسين، عمق ميدان ضحل",
        "motion": "انزلاق جانبي بطيء يكشف المستمعين واحدًا واحدًا",
        "mood": "حكمة وألفة وثقة",
        "genres": ("تراث", "حكمة", "عبرة", "عائلة"),
        "tags": ("مجلس", "حكاية", "شيخ", "قهوة", "دفء"),
        "effect": "يضع المشاهد داخل المجلس مستمعًا لا متفرجًا، فتصل الحكمة كأنها قيلت له",
        "caution": "كثرة الوجوه تشتت؛ بطل واحد واضح والباقون خلفية ناعمة",
        "prompt_en": "warm lamplight in a traditional sitting room, faces lit from one side, shallow depth of field, slow lateral slide revealing listeners",
    },
    {
        "id": "souq-zahma",
        "name": "زحمة السوق",
        "lighting": "شمس ظهر قاسية، ظلال حادة تحت المظلات الملونة",
        "palette": "ألوان مشبعة صاخبة: أحمر وأخضر وذهبي البضائع",
        "camera": "لقطة متوسطة واسعة قليلًا، البطل يبرز بثباته وسط الحركة",
        "motion": "حركة ناس عابرة سريعة حول بطل شبه ثابت، اهتزاز يد خفيف",
        "mood": "حيوية وضغط واختبار أمانة",
        "genres": ("أمانة", "فقر وغنى", "عبرة", "اجتماعي"),
        "tags": ("سوق", "زحمة", "بائع", "مال", "نهار"),
        "effect": "الزحمة حول البطل الثابت تجعل قراره الأخلاقي يبدو أصعب وأثمن",
        "caution": "الحركة العابرة لا تخطف العين من الوجه؛ أبطئ الخلفية أو ضبّبها",
        "prompt_en": "harsh midday sun in a crowded old market, saturated colors of goods and awnings, crowd streaming past a still hero, slight handheld feel",
    },
    {
        "id": "bahr-ghurub",
        "name": "غروب البحر",
        "lighting": "شمس غاربة خلف الشخصية، حافة ضوئية ذهبية على الكتف والشعر",
        "palette": "برتقالي ووردي فوق أزرق بحري هادئ",
        "camera": "لقطة متوسطة من الجانب، الأفق في الثلث العلوي",
        "motion": "موج بطيء منتظم، قماش يتحرك مع نسيم خفيف",
        "mood": "وداع وسلام وقبول",
        "genres": ("وداع", "حزن", "أمل", "رومانسي"),
        "tags": ("بحر", "غروب", "وداع", "سفر", "سلام"),
        "effect": "الأفق الواسع يصغّر همّ الشخصية بصريًا فيوحي بالقبول قبل كلمات الختام",
        "caution": "لا تجعل الشخصية ظلًا أسود؛ املأ الوجه بضوء منعكس خفيف",
        "prompt_en": "sunset backlight by the sea, golden rim light on shoulders, orange and pink over calm blue water, slow regular waves",
    },
    {
        "id": "sahra-riyh",
        "name": "ريح الصحراء",
        "lighting": "شمس منخفضة جانبية، رمل متطاير يلمع في الضوء",
        "palette": "رملية شاحبة مع سماء باهتة، تباين منخفض",
        "camera": "لقطة واسعة تصغّر الإنسان أمام الامتداد، ثم تقترب",
        "motion": "ريح تحرّك الثوب والرمل، خطوات بطيئة متعبة",
        "mood": "تيه وصبر ونجاة",
        "genres": ("صبر", "نجاة", "تراث", "عبرة"),
        "tags": ("صحراء", "ريح", "تيه", "عطش", "سفر"),
        "effect": "صِغَر الإنسان أمام الصحراء يجعل النجاة معجزة محسوسة لا خبرًا مرويًا",
        "caution": "اللقطة الواسعة وحدها لا تحمل هوكًا؛ ابدأ بالوجه ثم اكشف الامتداد",
        "prompt_en": "low side sun over desert, wind-blown sand glittering in light, pale sandy palette, lone figure small against vast dunes",
    },
    {
        "id": "matar-huzn",
        "name": "مطر الحزن",
        "lighting": "نهار غائم رمادي، انعكاسات مبللة على الأرض والوجه",
        "palette": "رمادي مزرقّ باهت، لون واحد دافئ صغير يكسره",
        "camera": "لقطة قريبة من خلف زجاج أو تحت مظلة، قطرات في المقدمة",
        "motion": "مطر منتظم بطيء الإيقاع، خطوة واحدة مترددة",
        "mood": "حزن وفقد وانتظار",
        "genres": ("حزن", "فقد", "ظلم", "عبرة"),
        "tags": ("مطر", "حزن", "فقد", "انتظار", "شتاء"),
        "effect": "المطر يبكي نيابة عن الشخصية الصامتة، فيصل الحزن بلا مبالغة تمثيلية",
        "caution": "قطرات على العدسة قد تبدو عيب توليد؛ اجعلها على زجاج واضح المعالم",
        "prompt_en": "overcast rainy day, wet reflections on ground, muted blue-grey palette with one small warm accent, raindrops on foreground glass",
    },
    {
        "id": "mahkama-bard",
        "name": "برود الظلم",
        "lighting": "ضوء نهاري بارد مسطّح من نوافذ عالية، بلا دفء",
        "palette": "رمادي مخضرّ باهت، جلد شاحب، تباين منخفض",
        "camera": "زاوية مرتفعة قليلًا تصغّر المظلوم، خطوط عمودية صارمة",
        "motion": "ثبات بارد، حركة واحدة صغيرة: يد ترتجف أو ورقة تُدفع",
        "mood": "قهر وبرود سلطة وانتظار عدالة",
        "genres": ("ظلم", "محكمة", "جريمة", "عبرة"),
        "tags": ("محكمة", "ظلم", "قاضي", "ورقة", "برود"),
        "effect": "البرود البصري يجعل المشاهد يغضب للشخصية قبل أن يعرف الحكم، فيتشبث بالنهاية",
        "caution": "الباهت الزائد يبدو خطأ تدرج؛ أبقِ لونًا واحدًا حيًا: وجه المظلوم",
        "prompt_en": "cold flat daylight from high windows in a stark official room, desaturated grey-green palette, slightly high angle, rigid vertical lines",
    },
    {
        "id": "bayt-qadim",
        "name": "البيت القديم",
        "lighting": "شمعة أو مصباح يدوي واحد، ظلال طويلة متحركة على جدران متشققة",
        "palette": "أسود بني عميق مع ذهبي شمعة وحيد",
        "camera": "لقطة متوسطة بزاوية منخفضة قليلًا، باب مظلم في الخلفية",
        "motion": "لهب يرتجف، ظل يعبر بلا مصدر واضح مرة واحدة فقط",
        "mood": "رعب هادئ وسرّ عائلي",
        "genres": ("رعب", "غموض", "سر", "تراث"),
        "tags": ("بيت قديم", "شمعة", "ظل", "باب", "ليل"),
        "effect": "الظل الوحيد العابر يزرع سؤالًا يبقي المشاهد حتى كشف السر",
        "caution": "رعبنا عبرة لا صدمة: لا وجوه مشوهة ولا قفزات مفاجئة رخيصة",
        "prompt_en": "single candle in an old cracked house, long moving shadows, deep brown-black palette with one golden flame, dark doorway behind",
    },
    {
        "id": "tifl-bari",
        "name": "براءة الطفل",
        "lighting": "ضوء نهار ناعم من نافذة واسعة، بلا ظلال حادة",
        "palette": "باستيل فاتح: سماوي ووردي وكريمي",
        "camera": "بمستوى نظر الطفل تمامًا، الكبار يظهرون جزئيًا",
        "motion": "حركة لعب صغيرة طبيعية، كاميرا تتبع بلطف",
        "mood": "براءة ودهشة ودرس مبكر",
        "genres": ("طفولة", "عائلة", "عبرة", "فرح"),
        "tags": ("طفل", "براءة", "لعب", "مدرسة", "أم"),
        "effect": "الكاميرا بمستوى الطفل تجعل المشاهد يتذكر طفولته فيتأثر بالدرس مضاعفًا",
        "caution": "لا تجميل مفرط يحوّل الطفل دمية؛ ملامح طبيعية وملابس بسيطة",
        "prompt_en": "soft daylight from a wide window, light pastel palette, camera at a child's eye level, gentle following movement",
    },
    {
        "id": "fawanis-layl",
        "name": "فوانيس الليل",
        "lighting": "نقاط ضوء دافئة كثيرة معلقة، توهج ناعم حول كل فانوس",
        "palette": "ذهبي متوهج فوق أزرق ليلي، احتفالي بلا صخب",
        "camera": "لقطة متوسطة، فوانيس ضبابية في المقدمة والخلفية",
        "motion": "تأرجح خفيف للفوانيس، ناس يمرون ببطء مبتسمين",
        "mood": "طمأنينة وكرم وليلة مباركة",
        "genres": ("كرم", "عائلة", "أمل", "تراث"),
        "tags": ("فانوس", "ليل", "كرم", "ضيوف", "حارة"),
        "effect": "دفء النقاط الضوئية يجعل الكرم مرئيًا قبل أن يُروى، فيحب المشاهد الشخصية فورًا",
        "caution": "التوهج الزائد يمحو الملامح؛ الفانوس الأقرب للوجه أخفت من البعيد",
        "prompt_en": "many warm hanging lanterns at night, soft glow around each lantern, gold over deep blue, blurred lanterns in foreground and background",
    },
    {
        "id": "qarya-sabah",
        "name": "صباح القرية",
        "lighting": "شمس صباح صافية، خضرة مضيئة وندى يلمع",
        "palette": "أخضر حي وسماوي صافٍ وترابي دافئ",
        "camera": "لقطة متوسطة واسعة، الحقل أو الترعة في الخلفية",
        "motion": "نسيم يحرك الزرع، طيور بعيدة، مشي واثق",
        "mood": "رضا وبساطة وقناعة",
        "genres": ("قناعة", "فقر وغنى", "عبرة", "عائلة"),
        "tags": ("قرية", "حقل", "صباح", "فلاح", "قناعة"),
        "effect": "الخضرة الصافية تجعل القناعة تبدو غنى حقيقيًا لا عزاءً للفقير",
        "caution": "لا بطاقة سياحية؛ تفاصيل تعب حقيقية: يد خشنة وثوب بسيط",
        "prompt_en": "clear morning sun over green fields, dew sparkling, vivid green and clean sky blue, irrigation canal in background",
    },
    {
        "id": "madina-layl",
        "name": "مدينة الليل",
        "lighting": "إضاءة شارع صفراء ولافتات ملونة تنعكس على أسفلت مبلل",
        "palette": "أصفر صوديوم مع سماوي ووردي لافتات، تباين عالٍ",
        "camera": "لقطة متوسطة من زاوية شارع، عمق طويل خلف البطل",
        "motion": "سيارات عابرة ضبابية، البطل يمشي عكس اتجاه الزحام",
        "mood": "غموض وجريمة ووحشة مدينة",
        "genres": ("جريمة", "غموض", "اجتماعي", "ظلم"),
        "tags": ("مدينة", "ليل", "شارع", "جريمة", "سيارة"),
        "effect": "مشي البطل عكس الزحام يلخّص صراعه كله في لقطة واحدة بلا حوار",
        "caution": "لافتات بحروف مشوهة تفضح التوليد؛ أبعدها وضبّبها أو اجعلها بلا نص",
        "prompt_en": "night city street, sodium-yellow streetlights and colored signs reflecting on wet asphalt, blurred passing cars, hero walking against the crowd",
    },
    {
        "id": "dhikra-bahita",
        "name": "ذكرى باهتة",
        "lighting": "ضوء ناعم مغبّش كأنه عبر زجاج قديم، هالة خفيفة حول الأضواء",
        "palette": "سيبيا باهت وألوان منزوعة التشبع جزئيًا",
        "camera": "لقطة متوسطة بحواف ناعمة، إطار أضيق قليلًا من المعتاد",
        "motion": "حركة أبطأ من الطبيعي بقليل، كأن الزمن يتنفس",
        "mood": "حنين وماضٍ يفسّر الحاضر",
        "genres": ("حنين", "عائلة", "سر", "عبرة"),
        "tags": ("ذكرى", "ماضٍ", "حنين", "صورة قديمة", "أب"),
        "effect": "البُهتان يعلن للمشاهد فورًا أننا في الماضي، فيربط السبب بالنتيجة بلا شرح",
        "caution": "استعمله للذكرى فقط؛ لو صار كل الفيلم باهتًا فقد معناه",
        "prompt_en": "soft hazy light like through old glass, faded sepia palette, gentle glow around highlights, slightly slower-than-life motion",
    },
    {
        "id": "faraj-shams",
        "name": "شمس الفرج",
        "lighting": "شمس تشرق خلف الشخصية بعد ظلمة، شعاع يخترق غبارًا أو ضبابًا",
        "palette": "من رمادي بارد إلى ذهبي دافئ داخل اللقطة نفسها",
        "camera": "لقطة قريبة على الوجه يرتفع ببطء نحو الضوء",
        "motion": "انقشاع تدريجي: ضباب ينحسر وملامح تنفرج",
        "mood": "فرج وانتصار هادئ بعد ضيق",
        "genres": ("فرج", "أمل", "ظلم", "توبة"),
        "tags": ("فرج", "شروق", "انتصار", "ضيق", "دعاء"),
        "effect": "تحوّل الألوان داخل اللقطة يجعل المشاهد يعيش الفرج بجسده لا يسمعه فقط",
        "caution": "لا ابتسامة مصطنعة؛ انفراج الملامح التدريجي أصدق من ضحكة",
        "prompt_en": "sunrise breaking behind the character after darkness, light beam through thinning mist, palette shifting from cold grey to warm gold within the shot",
    },
    {
        "id": "farah-shabi",
        "name": "فرح شعبي",
        "lighting": "أضواء ملونة معلقة ونهار أو مساء مبهج، وجوه ضاحكة مضيئة",
        "palette": "ألوان احتفالية كاملة: أحمر وذهبي وأخضر",
        "camera": "لقطة متوسطة وسط الناس، البطل في القلب لا على الطرف",
        "motion": "رقص أو تصفيق إيقاعي حول البطل، كاميرا تتمايل مع الإيقاع",
        "mood": "فرح جماعي ومكافأة مستحقة",
        "genres": ("فرح", "عائلة", "كرم", "عبرة"),
        "tags": ("فرح", "زفاف", "احتفال", "ناس", "ضحك"),
        "effect": "الفرح الجماعي حول البطل يجعل مكافأته شهادة مجتمع لا حظًا فرديًا",
        "caution": "الوجوه الكثيرة الضاحكة أصعب توليدًا؛ قلّل العدد ووضّح البطل",
        "prompt_en": "colorful hanging lights at a popular celebration, joyful lit faces, full festive palette of red gold and green, rhythmic clapping around the hero",
    },
)

_BY_ID = {s["id"]: s for s in STYLES}

# أساليب أعمّ استعمالًا عند غياب أي مطابقة (معلنة لا مخترعة).
_FALLBACK_IDS = ("fajr-hara", "majlis-dafi", "faraj-shams")

_DIACRITICS = re.compile(r"[ً-ٰٟـ]")


def _normalize(text):
    """طبّع عربيًا للمطابقة فقط: تشكيل وهمزات وألف مقصورة."""
    text = unicodedata.normalize("NFKC", str(text or ""))
    text = _DIACRITICS.sub("", text)
    for src, dst in (("إ", "ا"), ("أ", "ا"), ("آ", "ا"),
                     ("ى", "ي"), ("ؤ", "و"), ("ئ", "ي"),
                     ("ة", "ه")):
        text = text.replace(src, dst)
    return text.lower().strip()


def _public(style):
    """نسخة قابلة لـJSON من أسلوب (قوائم بدل tuples)."""
    out = dict(style)
    out["genres"] = list(style["genres"])
    out["tags"] = list(style["tags"])
    return out


def list_styles(tag=""):
    """الكتالوج كاملًا أو مصفّى بوسم/نوع/كلمة من الاسم والمزاج."""
    needle = _normalize(tag)
    if not needle:
        return [_public(s) for s in STYLES]
    hits = []
    for style in STYLES:
        haystack = _normalize(" ".join(
            [style["name"], style["mood"], style["id"]]
            + list(style["genres"]) + list(style["tags"])))
        if needle in haystack:
            hits.append(_public(style))
    return hits


def get_style(style_id):
    """أسلوب بمعرّفه؛ المجهول خطأ عربي يسمّي البدائل."""
    key = str(style_id or "").strip().lower()
    if key not in _BY_ID:
        raise SceneStyleError(
            "أسلوب مجهول: %s — المعرّفات: %s"
            % (style_id, "، ".join(s["id"] for s in STYLES)))
    return _public(_BY_ID[key])


def _score(style, mood, genre, text):
    """نقاط مطابقة معلنة: نوع 3، مزاج 2، كلمة نص 1 لكل وسم."""
    points = 0
    reasons = []
    genre_n = _normalize(genre)
    if genre_n:
        for g in style["genres"]:
            if genre_n in _normalize(g) or _normalize(g) in genre_n:
                points += 3
                reasons.append("نوع القصة «%s» من أنواعه" % genre)
                break
    mood_n = _normalize(mood)
    if mood_n and (mood_n in _normalize(style["mood"])
                   or any(mood_n in _normalize(t)
                          for t in style["tags"])):
        points += 2
        reasons.append("مزاجه «%s» يطابق المطلوب" % style["mood"])
    text_n = _normalize(text)
    if text_n:
        matched = [t for t in style["tags"]
                   if _normalize(t) in text_n]
        matched += [g for g in style["genres"]
                    if _normalize(g) in text_n
                    and g not in matched]
        if matched:
            points += len(matched)
            reasons.append("في نص القصة: %s"
                           % "، ".join(matched))
    return points, reasons


def suggest(mood="", genre="", text="", limit=3):
    """حتى 3 أساليب مرتبة + ترشيح واحد مبرر بأثره.

    بلا أي مدخل أو بلا مطابقة: يُعلن ذلك صراحة ويقترح
    الأعمّ استعمالًا — لا ملاءمة مخترعة.
    """
    if not (str(mood).strip() or str(genre).strip()
            or str(text).strip()):
        raise SceneStyleError(
            "مرّر مزاجًا أو نوع قصة أو نصًا: "
            "scene-style suggest --genre ظلم --mood قهر")
    limit = max(1, min(3, int(limit or 3)))
    scored = []
    for index, style in enumerate(STYLES):
        points, reasons = _score(style, mood, genre, text)
        if points:
            scored.append((-points, index, style, reasons))
    scored.sort(key=lambda row: (row[0], row[1]))
    matched = bool(scored)
    if matched:
        rows = [(s, -p, r) for p, _i, s, r in scored[:limit]]
    else:
        rows = [(_BY_ID[i], 0,
                 ["لا مطابقة مباشرة — من الأعمّ استعمالًا "
                  "في قصصنا، راجعه بنفسك"])
                for i in _FALLBACK_IDS[:limit]]
    suggestions = []
    for style, points, reasons in rows:
        entry = _public(style)
        entry["score"] = points
        entry["why"] = reasons
        suggestions.append(entry)
    top = suggestions[0]
    return {
        "ok": True,
        "matched": matched,
        "count": len(suggestions),
        "suggestions": suggestions,
        "recommended": top["id"],
        "recommendation": (
            "المرشّح: %s (%s) — %s. أثره على إحساس الفيلم: %s"
            % (top["name"], top["id"],
               "؛ ".join(top["why"]), top["effect"])),
    }


def recipe(style_id, scene="", kind="video"):
    """وصفة نسخ جاهزة: كتلة عربية + برومبت إنجليزي واحد.

    ``kind`` صورة أو فيديو؛ الفيديو يضيف الحركة والكاميرا
    ومدة لقطة الاختبار، والصورة تثبّت لحظة الذروة. ثوابت
    الاستوديو داخل الوصفة نفسها حتى لا تُنسى عند النسخ:
    عمودي 9:16، وجه ظاهر، لا نص داخل الصورة (الكتابة
    أسفلها لاحقًا)، بلا علامات مائية.
    """
    style = get_style(style_id)
    kind = str(kind or "video").strip().lower()
    if kind not in ("video", "image"):
        raise SceneStyleError(
            "نوع الوصفة video أو image فقط، لا: %s" % kind)
    scene = str(scene or "").strip()
    subject = scene or "بطل القصة في لحظة الذروة"
    if kind == "video":
        prompt_en = (
            "%s. Scene: %s. Vertical 9:16, face clearly "
            "visible and readable, one clear action, peak "
            "moment inside the shot, no text in frame, no "
            "watermark, photorealistic Arabic story scene."
            % (style["prompt_en"], subject))
        motion_line = "الحركة: %s" % style["motion"]
    else:
        prompt_en = (
            "%s. Scene: %s, frozen at the peak moment. "
            "Vertical 9:16, face clearly visible and "
            "readable, no text in frame, no watermark, "
            "photorealistic Arabic story scene."
            % (style["prompt_en"], subject))
        motion_line = "اللحظة: ذروة الحدث مجمّدة، تعبير وجه واضح"
    arabic = "\n".join([
        "الأسلوب: %s (%s)" % (style["name"], style["id"]),
        "المشهد: %s" % subject,
        "الإضاءة: %s" % style["lighting"],
        "الألوان: %s" % style["palette"],
        "الكاميرا: %s" % style["camera"],
        motion_line,
        "المزاج: %s" % style["mood"],
        "محذور: %s" % style["caution"],
        "ثوابت: عمودي 9:16، وجه ظاهر مقروء، لا نص داخل "
        "الصورة (الكتابة أسفلها لاحقًا)، بلا علامة مائية.",
    ])
    return {
        "ok": True,
        "style": style["id"],
        "name": style["name"],
        "kind": kind,
        "scene": subject,
        "recipe_ar": arabic,
        "prompt_en": prompt_en,
        "copy_block": arabic + "\n\nPROMPT:\n" + prompt_en,
    }


# كلمات تدل على وجه/شخصية وفعل في وصف المشهد (فحص تنبيهي).
_FACE_WORDS = ("وجه", "رجل", "امرأة", "امراه", "طفل", "شيخ",
               "أم", "اب", "أب", "بطل", "شخص", "عجوز", "فتاة",
               "شاب", "بائع", "قاضي", "فلاح")
_ACTION_WORDS = ("يمشي", "يجري", "يبكي", "يضحك", "يمد", "يفتح",
                 "يغلق", "ينظر", "يرفع", "يسقط", "يدفع", "يأخذ",
                 "يعطي", "يقف", "يجلس", "يصرخ", "يهمس", "يطرق",
                 "يحمل", "يرتجف", "يبتسم", "يدعو", "يسجد")


def shot_test(style_id="", scene="", seconds=6):
    """قائمة فحص لقطة اختبار قصيرة قبل الإنتاج الكامل.

    الفكرة: حركة قصيرة واحدة (3–6 ثوانٍ) تُحسم قبل إنفاق
    الإنتاج كله — تُشاهد صامتة أولًا: إن لم يُفهم الحدث
    بلا صوت فاللقطة لا تحمل هوكًا. تنبيهات مستنتجة من
    الوصف والمدة تسبق القائمة، ومحذور الأسلوب إن مُرّر.
    """
    try:
        seconds = float(seconds)
    except (TypeError, ValueError):
        raise SceneStyleError("المدة رقم بالثواني، لا: %s"
                              % (seconds,))
    if seconds <= 0:
        raise SceneStyleError("مدة لقطة الاختبار موجبة، لا: %s"
                              % (seconds,))
    style = get_style(style_id) if str(style_id).strip() else None
    scene = str(scene or "").strip()
    warnings = []
    if seconds > 8:
        warnings.append(
            "لقطة اختبار %.0f ثوانٍ طويلة: اختبر 3–6 ثوانٍ "
            "فيها الذروة فقط، والباقي بعد نجاحها" % seconds)
    if seconds < 2:
        warnings.append(
            "لقطة أقصر من ثانيتين لا تُظهر حركة ولا ذروة؛ "
            "اجعلها 3 ثوانٍ على الأقل")
    if scene:
        scene_n = _normalize(scene)
        if not any(_normalize(w) in scene_n
                   for w in _FACE_WORDS):
            warnings.append(
                "وصف المشهد بلا شخصية/وجه مذكور: قصصنا "
                "تحملها الوجوه — سمِّ البطل وتعبيره")
        if not any(_normalize(w) in scene_n
                   for w in _ACTION_WORDS):
            warnings.append(
                "وصف المشهد بلا فعل واضح: اللقطة الصامتة "
                "تحتاج حدثًا يُرى لا حالة تُوصف")
    else:
        warnings.append(
            "بلا وصف مشهد: مرّر --scene حتى تُفحص اللقطة "
            "نفسها لا القائمة العامة فقط")
    checklist = [
        "صامتة أولًا: شاهدها بلا صوت — هل يُفهم الحدث "
        "ومن فعله بمن في ثوانٍ؟ إن لا، أعد صياغة اللقطة",
        "الإطار الأول هوك: وجه ظاهر مقروء وحدث بدأ فعلًا، "
        "لا منظر فارغ ينتظر الراوي",
        "ذروة داخل اللقطة: لحظة واحدة أقوى من الباقي "
        "(قرار/كشف/انفراج) لا ذروة مؤجلة للقطة التالية",
        "الوجه لا يضيع: إضاءة مقروءة على شاشة هاتف، "
        "لا ظل أسود ولا توهج يمحو الملامح",
        "حركة واحدة واضحة: فعل رئيسي واحد، لا حركات "
        "متنافسة تخطف العين من البطل",
        "عمودي آمن: البطل والحدث داخل 9:16، وأسفل "
        "الصورة فارغ نسبيًا لكتابة العبارات والشعار",
        "استمرارية: ملابس ومكان وإضاءة تطابق اللقطة "
        "السابقة والتالية في الخطة",
        "عيوب توليد: أيدٍ وأصابع وحروف لافتات ووجوه "
        "الخلفية — عيب واحد ظاهر = إعادة توليد لا ترقيع",
        "إطار أخير ثابت لحظة: نهاية تصلح وقفة قبل "
        "سؤال المعضلة «اكتب 1 أو 2»",
        "حكم مكتوب قبل الإنتاج الكامل: ناجحة كما هي / "
        "تعديل واحد محدد / إعادة — لا «قريبة بما يكفي»",
    ]
    if style:
        checklist.insert(
            4, "محذور أسلوب «%s»: %s"
            % (style["name"], style["caution"]))
    return {
        "ok": True,
        "style": style["id"] if style else None,
        "scene": scene or None,
        "seconds": seconds,
        "warnings": warnings,
        "checklist": checklist,
        "verdict_rule": (
            "لا إنتاج كامل قبل نجاح لقطة الاختبار صامتة؛ "
            "فشل بند الإطار الأول أو الذروة وحده يكفي "
            "لإعادة اللقطة"),
    }


def format_list(styles):
    """سطور عرض عربية للكتالوج."""
    lines = ["أساليب مشاهد أصلية (%d) — "
             "scene-style recipe <id> للوصفة:" % len(styles)]
    for s in styles:
        lines.append(
            "%s — %s | مزاج: %s | أنواع: %s"
            % (s["id"], s["name"], s["mood"],
               "، ".join(s["genres"])))
    return lines


def format_suggest(result):
    """سطور عرض الاقتراح والترشيح."""
    lines = []
    if not result["matched"]:
        lines.append("لا مطابقة مباشرة لمدخلك — هذه الأعمّ "
                     "استعمالًا، والقرار لك:")
    for s in result["suggestions"]:
        lines.append(
            "%s — %s (نقاط %d) | %s"
            % (s["id"], s["name"], s["score"],
               "؛ ".join(s["why"])))
        lines.append("   أثره: %s" % s["effect"])
    lines.append(result["recommendation"])
    return lines


def format_shot_test(result):
    """سطور عرض قائمة فحص لقطة الاختبار."""
    lines = ["لقطة اختبار %.0f ثوانٍ%s — افحص قبل الإنتاج "
             "الكامل:" % (result["seconds"],
                          " بأسلوب %s" % result["style"]
                          if result["style"] else "")]
    for warning in result["warnings"]:
        lines.append("تنبيه: %s" % warning)
    for i, item in enumerate(result["checklist"], 1):
        lines.append("%d. %s" % (i, item))
    lines.append(result["verdict_rule"])
    return lines
