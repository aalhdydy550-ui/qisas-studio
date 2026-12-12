<!-- Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui) -->
<!-- Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE. -->
<!-- Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md. -->
# مثال: أول فيديو تجريبي — `run --demo`

## الأمر

```bash
python3 studio.py --noncommercial run --demo --out runs/demo-first.mp4
```

`--noncommercial` تعلن أن استخدامك غير تجاري، فيمنع بدء ساعة
التجربة التجارية (30 يومًا). وقبل الأمر: سيطلب المشروع مرة واحدة
اسم مستخدم GitHub للتأكد أنك ضغطت نجمة لمستودع
`aalhdydy550-ui/qisas-studio` — خطوة واحدة، ويمكن تخطيها مؤقتًا
إن لم يكن لديك حساب.

## ما الذي يحدث؟

1. يبني قصة تجريبية مدمجة بالمسار المجاني فقط (Piper + خلفيات
   مولّدة + شعار) — بلا مفاتيح ولا رصيد. الديمو نفسه بلا إنترنت
   بعد اكتمال الإعداد (التثبيت الأول ينزّل ~1 غيغابايت — انظر
   [`getting-started.md`](../docs/getting-started.md) §1).
2. يركّب فيديو عمودي **720×1280** في ~دقيقة.
3. يطبع مسار الفيديو الناتج وملخص الخطوات.

## المخرجات المتوقعة (حقيقية 2026-12-12، الإصدار 0.1.70)

```text
الإعدادات المحلولة:
  voice: piper
  atempo: 1.0
  llm_model: <نموذجك من config.yaml>
  llm_fallback_model: <البديل من config.yaml>
  llm_chain: [<سلسلة النماذج من إعدادك>]
  backend: headless
  watermark: True
  video_size: 720x1280
  duration_min_seconds: 50
  duration_max_seconds: 60
  veo_balance_units: <رصيدك المسجل يدويًا إن ضبطته>
بيان المصدر: runs/demo-first.mp4.manifest.json
فيديو التجربة: runs/demo-first.mp4 (53.1 ثانية، 3 مشاهد، 2.8 ميجا، 32 ثانية ريندر)
العنوان: باع بقرته ووزّع البذور
الهوك: باع بقرته… فماذا ردّت عليه السماء؟
العبرة: من زرع الخير حصده.
```

لاحظ أن سطر `backend: headless` هو الخلفية المطلوبة من الإعداد؛
إن لم تكن مضبوطة عندك يُرنَّد الديمو عبر MLT (melt) ويُعلن ذلك
صراحةً في المخرجات. المدة داخل النطاق 50–60 ثانية (متحقق حيًا
2026-12-12: 53.1 ثانية).

ثم تحقق من الفيديو:

```bash
python3 studio.py check --video runs/demo-first.mp4
```

المخرجات المتوقعة (حقيقية 2026-12-12):

```text
بيان المصدر: سليم (البصمة مطابقة)
عيّنة سلوكية: runs/samples/demo-first
  لقطة: runs/samples/demo-first/frame-25.jpg
  لقطة: runs/samples/demo-first/frame-50.jpg
  لقطة: runs/samples/demo-first/frame-75.jpg
  معاينة 3ث: runs/samples/demo-first/preview-3s.mp4
فحص جودة: runs/demo-first.mp4
المدة 53.1 ثانية — 720x1280

[PASS] المدة — المدة 53.1 ثانية (ضمن 50–60 ثانية)
[PASS] الصمت عند الفواصل — لا صمت ≥1 ثانية في منتصف الفيديو
[PASS] الصوت — مستوى الصوت معقول (متوسط -17.6 ديسيبل، أقصى -0.0 ديسيبل)
[PASS] المقاس — المقاس 720x1280 صحيح
[PASS] شعار الصفحة — الشارة ظاهرة أعلى اليمين (إطار 3.0ث: 5204 بكسل ذهبي؛ إطار 26.6ث: 5239 بكسل ذهبي)
[PASS] النص والمنطقة الآمنة — 3 إطارات: لا نص في الثلث العلوي، والنص الظاهر داخل المنطقة الآمنة (هوامش 5%)
[PASS] تغطية المشاهد — بلا مشاهد موقَّتة أو مدة سرد في البيان — يُتخطى

إيقاع الفيديو:
  الإيقاع 0.00 قطعة كل 10 ثوانٍ؛ أطول فجوة بلا قطع 53.1ث

النتيجة: كل الفحوصات ناجحة — الفيديو جاهز للنشر
```

## إن فشل شيء

- «الخادم لا يرد» → شغّل `omniroute serve --no-open --daemon --port 20128`
  ثم أعد المحاولة؛ أو أضف `--allow-fallback` ليستخدم هوكًا جاهزًا.
  (الخلفية الافتراضية `headless` نواة خاصة بالمالك بلا مستودع عام؛
  البديل `--backend mlt` أو `--backend concat`.)
- «أمر omniroute غير موجود في PATH» → `npm install -g omniroute`.
- أي فشل آخر → انسخ رسالة الخطأ كاملة وافتح Issue بقالب «الإبلاغ
  عن عيب» (انظر [CONTRIBUTING.md](../CONTRIBUTING.md)).
