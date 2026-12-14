<!-- Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui) -->
<!-- Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE. -->
<!-- Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md. -->
# ابدأ هنا — من التثبيت إلى أول فيديو

دليل المستخدم الجديد في **qisas-studio**: استوديو إنتاج فيديوهات قصص
عربية قصيرة (فيسبوك + يوتيوب Shorts) بأمر واحد. النسخة الإنجليزية:
[`getting-started-en.md`](getting-started-en.md).

> **الوقت المتوقع:** ~15 دقيقة بعد اكتمال التنزيلات؛ التثبيت الأول
> ينزّل ~1 غيغابايت (انظر قائمة التنزيلات في §1 أدناه).
> **التكلفة:** $0 للمسار المجاني — بلا مفاتيح ولا رصيد.

## 1) ما هذا المشروع؟

`studio` طبقة تنسيق واحدة تجمع ثلاث أدوات مثبّتة على جهازك:

| الطبقة | الأداة | دورها |
|---|---|---|
| الذكاء | OmniRoute | الهوك والعنوان والكابشن عبر نماذج مجانية |
| الإنتاج | OpenMontage | السيناريو، السرد، الصور، التركيب |
| التجميع | Concat | مشروع قابل للتعديل + تصدير الفيديو |

النتيجة: فيديو عمودي **720×1280**، مدته **50–60 ثانية**، سرد عربي
بصوت رجل (Piper)، وكتابة على الشاشة متزامنة مع الكلام **أسفل الصورة
فقط**.

### التنزيلات الخارجية مقدمًا (التثبيت الأول)

قبل أن يبدأ العدّاد أعلاه، ينزّل الإعداد هذه الملفات مرة واحدة
(تحتاج إنترنت — الديمو نفسه بلا إنترنت بعد اكتمال الإعداد):

| التنزيل | الحجم التقريبي |
|---|---|
| حزم Python الثقيلة: whisper ‏(~478MB) وmoviepy ‏(~269MB) — كسولتان، لا تُثبَّتان مقدمًا إلا بـ`--with`/`--full` | ~747MB عند تثبيتهما |
| البيئة المشتركة `.venv-youtube` (gTTS + يوتيوب API + القص التلقائي) | ~163MB |
| موديل الصوت Piper ‏(ar_JO-kareem-medium) من HuggingFace: <https://huggingface.co/rhasspy/piper-voices/resolve/main/ar/ar_JO/kareem/medium/ar_JO-kareem-medium.onnx> (+ ملف الإعداد `ar_JO-kareem-medium.onnx.json` بجانبه) | 63MB |
| حزم apt (ffmpeg وخط عربي وغيرها) + الخطوط | حسب نظامك |

**المجموع التقريبي للتثبيت الأول: ~1 غيغابايت.**

## 2) المتطلبات

- **لينكس (أوبونتو)** — على ويندوز استخدم WSL2 + أوبونتو (الطريقة
  المدعومة). على macOS يعمل عمومًا، لكن طبقة الاستعادة التلقائية
  لينكس فقط.
- Python 3 وffmpeg (المثبّت يفحصهما ويطبع PASS/FAIL صادقًا لكل فحص).
- Node.js ‏22+ وnpm — مطلوبان فقط لتثبيت OmniRoute
  (`npm install -g omniroute`) في §3؛ بلا هما يتخطى المثبّت خطوة
  الخادم بتحذير صريح.
- لا تحتاج أي مفتاح API للبدء: المسار المجاني يعمل بلا مفاتيح.

## 3) التثبيت

```bash
# من مجلد studio:
bash setup.sh
```

المثبّت يفحص كل شيء — الأدوات، والموديلات، والخطوط، والشعار،
والخادم — وينشئ `config.yaml` من `config.example.yaml` إن غاب.
آمن لإعادة التشغيل: شغّله مرة أخرى في أي وقت.

لا تشغّل `setup-env.sh` — خاص باستعادة VM المالك فقط؛ المثبّت هو `setup.sh`.

ثم افحص الحالة فقط (بلا إصلاح):

```bash
python3 studio.py doctor
```

يجب أن تنجح الفحوصات الأساسية؛ وقد ترى تحذيرات اختيارية (أدوات أو
حسابات لم تجهّزها بعد) فلا تعني أن الديمو مستحيل. لا تتوقع رقمًا
ثابتًا مثل 40/40 في تثبيت جديد. إن فشل فحص أساسي فاقرأ رسالته — فهي
تخبرك بالضبط ما المفقود وكيف تصلحه.

### تثبيت الأدوات الثلاث

`bash setup.sh` وحده لا يثبّت الأدوات الثلاث — ثبّتها بنفسك
بأوامر حرفية قبل أول ديمو:

**1) OmniRoute** (الذكاء — الهوك والعنوان والكابشن):

```bash
npm install -g omniroute
omniroute serve --no-open --daemon --port 20128
```

المستودع: <https://github.com/ChrisCompton/omniroute>

**2) OpenMontage** (الإنتاج — السيناريو والسرد والصور والتركيب):

```bash
git clone https://github.com/OpenMontageInc/OpenMontage.git
cd OpenMontage
make setup
```

المتطلبات: Python 3.10+، وFFmpeg، وNode.js ‏22.x أو 24.x أو 26.x.
المستودع (AGPL-3.0): <https://github.com/OpenMontageInc/OpenMontage>

بديل بلا `make`:

```bash
git clone https://github.com/OpenMontageInc/OpenMontage.git
cd OpenMontage
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cd remotion-composer && npm install && cd ..
pip install piper-tts
cp .env.example .env
```

**3) Concat** (التجميع — مشروع قابل للتعديل + تصدير الفيديو)،
الإصدار v0.2.14 (النسخة المحلية الحالية منذ 2026-12-14،
والمتحقق معها تفاوض MCP وأدواته الـ12 المتوقعة؛ انتبه:
صيغة المشروع تغيّرت لا رجعة فيه في 0.2.13، فانسخ مشاريعك
القديمة احتياطيًا قبل فتحها بالإصدار الجديد):

```bash
curl -L -o Concat-0.2.14-x86_64.AppImage \
  https://github.com/jub0t/Concat/releases/download/v0.2.14/Concat-0.2.14-x86_64.AppImage
# تحقق من المجموع: يجب أن يكون
# 962a36402351b4d8c2d87f280094ec28628c184ccf36810fefb08138f34e26e8
sha256sum Concat-0.2.14-x86_64.AppImage
chmod +x Concat-0.2.14-x86_64.AppImage
./Concat-0.2.14-x86_64.AppImage --appimage-extract
# الثنائي بعدها في: squashfs-root/usr/bin/concat
```

المستودع: <https://github.com/jub0t/Concat>

**ملاحظة عن `headless-editor`:** محرر `headless-editor` (الخلفية
الافتراضية للديمو) نواة خاصة بالمالك، بلا مستودع عام — لا تستنسخ
شيئًا. إن لم يكن عندك، استخدم خلفية بديلة مع `run`:
`--backend mlt` أو `--backend concat`.

## 4) أول فيديو — التجريبي المدمج

قبل الأمر: سيطلب منك المشروع مرة واحدة اسم مستخدم GitHub للتأكد
أنك ضغطت نجمة (★) لمستودع `aalhdydy550-ui/qisas-studio` — خطوة
واحدة، ويمكن تخطيها مؤقتًا إن لم يكن لديك حساب (يُسمح بالتشغيل
ويُعاد السؤال في أول تشغيل متصل).

```bash
python3 studio.py --noncommercial run --demo
```

`--noncommercial` تعلن أن استخدامك غير تجاري، فيمنع بدء ساعة
التجربة التجارية (30 يومًا) التي تبدأ من أول تشغيل بلا هذا الخيار.

هذا يبني فيديو عمودي حقيقي 720×1280 في ~دقيقة بالمسار المجاني فقط
(Piper + خلفيات مولّدة + شعار) — بلا مفاتيح ولا رصيد. الديمو نفسه
بلا إنترنت بعد اكتمال الإعداد.
ابحث عن الملف الناتج في المجلد الذي يطبعه الأمر (تحت `runs/` أو
المسار الذي حددته).

تحقق من الفيديو:

```bash
python3 studio.py check --video <مسار-الفيديو>
```

## 5) أول فيديو من قصة حقيقية

مثال جاهز — قصة الديمو المدمجة «باع بقرته ووزّع البذور»
(`demo/meta.json` + `demo/story.txt` في المستودع):

```bash
python3 studio.py --noncommercial run --demo --out runs/demo-first.mp4
```

هذا الأمر نفسه هو ما تحققنا منه: ينشئ مجلد الإخراج إن غاب
(حتى مجلدًا متداخلًا غير موجود أصلًا).

> ملاحظة: `run --story/--project` يحتاج مشروع OpenMontage جاهزًا
> (مثل `anza-part1`، الموجود على جهاز المالك فقط ولا يملكه مستخدم
> جديد) — فابدأ دائمًا بالديمو المدمج أعلاه حتى تجهّز مشروعك
> الخاص (انظر قسم «تثبيت الأدوات الثلاث» في §3).

كل تشغيل ينشئ مجلدًا في `runs/<story>-<وقت>/` فيه:
`script-ai.json` (الهوك والكابشن)، `manifest.json` (الأصول)،
`assets/` (صور + سرد + كتابة)، و`run-log.json` (الخطوات والأزمنة).

> ملاحظة عن `--dry-run`: يعمل مع `--demo` — يطبع الخطة (الخلفية
> الفعلية mlt والخطوات) بلا ريندر وبلا ملفات (متحقق حيًا: ~0.4
> ثانية). ومع `run --story/--project` يطبع ما سيفعله التشغيل دون
> استدعاء أي طبقة.

## 6) صورة مصغرة

```bash
python3 studio.py thumbnail --video runs/demo-first.mp4 \
    --hook "طردتني في نص الليل… وبعد سنة باست إيدي!"
```

## 7) النشر — جرّب أولًا بلا نشر حقيقي

```bash
python3 studio.py publish --video runs/demo-first.mp4 \
    --title "باع بقرته ووزّع البذور | قصة قصيرة" --dry-run
```

`--dry-run` يعرض الحمولة الدقيقة قبل النشر. النشر الحقيقي:
فيسبوك يعمل مباشرة عبر `facebook-cli` المتصل؛ ويوتيوب يحتاج إعداد
OAuth لمرة واحدة — التفاصيل في [`README-AR.md`](../README-AR.md)
قسم «النشر على يوتيوب».

## 8) الخط اليومي — الطابور والدفعات

ملف الطابور الافتراضي `runs/queue.md` (من `config.example.yaml`)؛
إن كان `config.yaml` عندك قديمًا وقيمة `paths.queue_file` فارغة،
عيّنها إلى `"runs/queue.md"` قبل أول قصة.

أضف قصة للطابور بسطر واحد (مثال جاهز — نص قصة الديمو المدمجة
نفسها):

```bash
python3 studio.py queue add --title "باع بقرته ووزّع البذور" --text-file demo/story.txt
```

اطبع خطة اليوم بلا إنفاق:

```bash
python3 studio.py daily --dry-run
```

دفعة جماعية (تجريبي افتراضي يطبع الخطة؛ التنفيذ فقط مع `--execute`):

```bash
python3 studio.py batch --count 3 --source openmontage
```

## 9) أوامر تفيدك كل يوم

| الأمر | ماذا يفعل |
|---|---|
| `python3 studio.py status` | حالة الخادم والثنائيات |
| `python3 studio.py doctor` | 40 فحصًا للنظام |
| `python3 studio.py doctor --llm` | حالة أركنة الذكاء الخمسة |
| `python3 studio.py llm-status` | الأركنة بالترتيب والتاريخ |
| `python3 studio.py version` | الإصدار وحالة البعيد |
| `python3 studio.py help-ar` | مساعدة عربية لكل الأوامر |
| `python3 studio.py analyze --dna --video <ملف>` | تحليل DNA الفيروسي لفيديو |
| `python3 studio.py scene-plan --story 4` | خطة مشاهد قبل إنفاق أي رصيد |
| `python3 studio.py balance --cap 600` | سقف إنفاق Veo |

### اكتشاف الأوامر — خريطة الـ190 أمرًا
النسخة الحالية: **0.2.1**.
الاختبارات الآلية الناجحة: **6778**.

الأداة فيها 190 أمرًا؛ هذه الثلاثة تكشف خريطتها:

| الأمر | ماذا يفعل |
|---|---|
| `python3 studio.py groups list` | يسرد المجموعات الأربع (video وgrowth وreliability وteam) وأوامر كل مجموعة |
| `python3 studio.py contract` | يكشف عقد المشروع: المخطط والأوامر الأساسية وحالة الفحوصات |
| `python3 studio.py capabilities list` | يسرد كل القدرات وحدودها (مدعوم/جزئي/غير مدعوم) والأمر المرتبط بكل قدرة |

## 10) قواعد ذهبية للمستخدم الجديد

1. **لا مفاتيح في ملفات الإعداد أبدًا.** مفتاح بوابة OmniRoute (لو
   وُجد) يمرَّر عبر متغير البيئة `OMNIROUTE_API_KEY` فقط.
2. **جرّب بـ`--dry-run` قبل أي تنفيذ** — خاصة `publish` و`batch`
   و`daily`.
3. **الكتابة على الشاشة أسفل فقط** — بلا أي نص في الأعلى إطلاقًا؛
   والراوي دائمًا رجل؛ والفيديو العمودي 50–60 ثانية.
4. **لا تلمس الطابور الحقيقي ولا الفيديوهات المنشورة في تجاربك**
   — بيانات اختبار فقط.
5. أسرار يوتيوب (`client_secrets.json` و`youtube-token.json`)
   تعيش خارج مجلد الاستوديو في `~/.config/qisas-studio/` —
   لا تضعها داخل الشجرة أبدًا. وقبل أي رفع إلى GitHub تحقق:
   `git check-ignore client_secrets.json youtube-token.json config.yaml .env`
   — يجب أن تظهر كلها كمُتجاهَلة.

## 11) استكشاف الأخطاء

| المشكلة | الحل |
|---|---|
| «أمر omniroute غير موجود في PATH» | `npm install -g omniroute` ثم `omniroute serve --no-open --daemon --port 20128` |
| «الخادم لا يرد» | شغّل الخادم بالأمر أعلاه؛ وتأكد بـ `python3 studio.py status`؛ وأوقفه بعد الانتهاء بـ `omniroute stop` |
| «لا يوجد تشغيل بهذا المعرّف» | شغّل `produce` أولًا (أو `run` كاملًا) قبل `assemble` |
| الذاكرة ضيقة | التصدير يحتاج الجهاز فاضيًا؛ لا تشغّل بناء APK أو ريندر آخر بالتوازي |

## 12) أين تذهب بعد ذلك؟

- المرجع الكامل: [`README-AR.md`](../README-AR.md)
- سجل التغييرات: [`CHANGELOG.md`](../CHANGELOG.md)
- أمثلة أوامر ومخرجات متوقعة: [`examples/`](../examples/)
- تريد المساهمة؟ [`CONTRIBUTING.md`](../CONTRIBUTING.md)
- وجدت ثغرة أمنية؟ [`SECURITY.md`](../SECURITY.md) — بلّغ سرًا، لا بـIssue عامة.
- سؤال؟ افتح Issue من قالب «سؤال» (`.github/ISSUE_TEMPLATE/question.md`).
