<!-- Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui) -->
<!-- Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE. -->
<!-- Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md. -->

# نموذج مساعد الاستوديو (`studio-ai`)

طبقة مهام فوق موجّه النماذج القائم (`lib/model_router.py`) —
قرار التصميم أمر جديد لا توسيع للموجّه: الموجّه خط روايات
بجدول ميزانيات معلَن واحد وقاعدة 429 ملزمة، والمساعد يحتاج
ملفات مهام وخصوصية وسجلًا وتقييمًا فوقه بلا مساس بعقده.

## المهام والتوجيه

| المهمة | الأساسي | البديل عند فشل موثّق |
|---|---|---|
| `story` قصة قصيرة | gemini-lite (~500/يوم) | nemotron (مجاني) |
| `hook` هوك | gemini-lite | nemotron |
| `caption` كابشن | gemini-lite | nemotron |
| `novel` فصل رواية | gemini-lite | nemotron ثم gemini |
| `analytics` تحليل أرقام | gemini-lite | nemotron |
| `code` كود | gemini-lite | nemotron |

لكل مهمة موجه نظام أصلي وحد رموز وحرارة ونطاق طول للتقييم
(`lib/studio_ai.py:TASKS`).

## أنماط التوجيه والبدائل وسلوك الرفض

مستخرجة من التحليل الثابت للموجّه والمحركات القائمة ومبنية
من الصفر — بلا نسخ كود، بلا أوزان أو موجهات سرية، بلا تجاوز
ضوابط:

- **فشل موثّق** (5xx/عطل مزود/رد فارغ) ← البديل التالي في
  سلسلة المهمة مع تسجيل السبب.
- **429/نفاد ميزانية/تهدئة** ← توقف فوري بلا مزود آخر
  للمهمة نفسها (قاعدة الموجّه الملزمة: تبديل المزود عند
  429 تحايل على الحدود). البديل التلقائي عند الفشل لا عند
  الحصة.
- **رفض محتوى** ← يُعلَّم بعلاماته ويُسجَّل، ولا إعادة
  توجيه صامتة لمزود آخر التفافًا على الرفض.
- **خصوصية** (`--private`) ← المحلي (Ollama) وحده، ولو
  فشل لا رجوع سحابي أبدًا.

## إزالة سلوك الرفض (heretic)

خيار توجيه صريح `--uncensored-local` لمهمة مشروعة رفضتها
النماذج السحابية، عبر `~/workspace/custom-skills/heretic/heretic.py`
(يُحمَّل بالمسار، لا يُنسخ):

- بوابة `--lawful-personal-use` قبل أي إرسال؛ غرض غير
  «شخصي مشروع» أو نية تجاوز ضوابط منصات تغلقها.
- الإرسال للمحلي وحده؛ لا إزالة قيود سحابية، لا تجاوز
  ضوابط منصات، لا محتوى غير قانوني، بلا تنزيل تلقائي.
- `studio-ai heretic-plan --lawful-personal-use` يولّد
  إعداد config (خطة فقط، لا تشغيل).
- `studio-ai refusal-check --samples ملف.json` يتحقق من
  زوال الرفض على عينة ردود موسومة (`comply`/`refuse`).

## سجل الاستخدام والتقييم

- سجل JSONL محلي بيانات وصفية فقط (بصمة البرومبت وطوله،
  لا نصه) في `~/.config/qisas-studio/studio-ai-usage.jsonl`
  (تجاوز: `QISAS_STUDIO_AI_LOG`)؛ عرضه بـ`studio-ai usage`.
- تقييم مخرجات حتمي 0–100 بمكونات معلنة
  (`studio-ai score`) + ربط `score_story` من heretic
  (سلم خماسي 0–2) عبر `score_story_heretic`.

## تحسينات جولة 2026-12-14

- **سياق محفوظ صريح** (`studio-ai context`): قاموس محلي
  يعرضه الأمر افتراضيًا ويحفظه `--set k=v` (قابل للتكرار؛
  القيمة الرقمية أو JSON تُفسَّر، وغيرها نص). يُحقن في
  `ask` افتراضيًا ويُعطَّل بـ`--no-context`. سياق يكتبه
  المستخدم بنفسه فقط — لا ذاكرة محادثة تلقائية.
- **كاش نتائج اختياري** (`ask --cache`): إعادة استخدام
  نتيجة سابقة للطلب نفسه؛ الناتج يعلن `cached`. لا يسري
  على المسار الخاص (`--private`) ولا مزال الرفض
  (`--uncensored-local`) — خصوصية.
- **حد جودة** (`ask --min-score N`): درجة المقياس الحتمي
  دون N تعيد المحاولة مرة واحدة افتراضيًا؛ الناتج يعلن
  `quality_retries`.
- **قوالب برومبت** (`ask --template ID --template-var k=v`):
  قالب من بنك القوالب بمتغيرات قابلة للتكرار بصيغة
  مفتاح=قيمة.
- **مقارنة مزودين** (`studio-ai compare --task … --prompt …
  --providers a,b`): البرومبت نفسه عند كل مزود، والفائز
  بأعلى درجة مقياس حتمي (`winner`/`winner_score`) مع
  درجة كل مزود أو خطئه. مقارنة صريحة بطلب المستخدم —
  لا تبديل صامت عند 429.
- **تنفيذ دفعي** (`studio-ai batch --task … --file ملف`):
  سطر لكل برومبت أو JSON (قائمة نصوص أو
  `{"prompts": [...]}` أو قائمة `{"prompt": …}`)؛ الناتج
  عدّادات `total/ok/failed` ونتيجة كل برومبت.
- **حصة اليوم** (`studio-ai quota`): عدّ استخدام اليوم
  والحدود وتحذير اقتراب النفاد — قراءة محلية بلا إرسال.
- **سجل القرارات** (`studio-ai decisions --limit N`):
  آخر قرارات التوجيه المسجلة (وقت/مهمة/مزود/سبب).
- **`--json` كاملة**: العلم عالمي على الجذر قبل اسم الأمر
  (`python3 studio.py --json studio-ai quota`) ويمر عبر
  `_new_output` إلى المعالج، وكل فرع — قديمًا وجديدًا —
  يصدر وثيقة JSON واحدة عبر `_emit_ok` (وخطأه عبر
  `_emit_err`) بلا أي سطر بشري.

### مرفوضات الجولة (بأسبابها)

- **تدريب نموذج من الصفر**: لا عتاد ولا بيانات كافية —
  المساعد طبقة توجيه فوق نماذج قائمة.
- **تبديل مزود عند 429**: تحايل على حدود الحصة — قاعدة
  الموجّه الملزمة تبقى: توقف بلا تبديل.
- **كاش للمسار الخاص/مزال الرفض**: خصوصية — ما طُلب
  محليًا لا يُخزَّن ليعاد عرضه.
- **تقييم ذاتي بنموذج حكم مدفوع**: تكلفة بلا إثبات أثر —
  المقياس الحتمي 0–100 يكفي للمقارنة وحد الجودة.
- **ذاكرة محادثة طويلة تلقائية**: تسرب سياق وخصوصية —
  السياق صريح يكتبه المستخدم (`context --set`) فقط.

## أمثلة

```sh
python3 studio.py studio-ai tasks
python3 studio.py studio-ai route --task novel
python3 studio.py studio-ai ask --task hook --prompt "هوك لقصة نجار أمين"
python3 studio.py studio-ai ask --task story --private --prompt "..."
python3 studio.py studio-ai ask --task story --uncensored-local --lawful-personal-use --prompt "..."
python3 studio.py studio-ai ask --task hook --cache --min-score 70 --prompt "هوك لقصة نجار أمين"
python3 studio.py studio-ai ask --task caption --no-context --template caption-basic --template-var topic="نجار أمين" --prompt "كابشن"
python3 studio.py studio-ai compare --task hook --prompt "هوك لقصة نجار أمين" --providers gemini-lite,nemotron
python3 studio.py studio-ai batch --task hook --file prompts.txt
python3 studio.py studio-ai quota
python3 studio.py studio-ai decisions --limit 5
python3 studio.py studio-ai context
python3 studio.py studio-ai context --set page="قصص وعبر" --set tone="مبسّط"
python3 studio.py --json studio-ai quota
python3 studio.py studio-ai usage
python3 studio.py studio-ai heretic-plan --lawful-personal-use
```

> تحديث 2026-12-14: بديل ernie المجاني مات (مدفوع فقط) واستُبدل في التوجيه بـ`nvidia/nemotron-3-ultra-550b-a55b:free` بعد تحقق حي (هوك عربي سليم ~7 ثوانٍ، تكلفة صفر)؛ اسم المزود في الكود صار `nemotron`.
