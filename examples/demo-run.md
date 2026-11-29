<!-- Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui) -->
<!-- Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE. -->
<!-- Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md. -->
# مثال: أول فيديو تجريبي — `run --demo`

## الأمر

```bash
python3 studio.py --noncommercial run --demo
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

مثال بناتج محدد (ينشئ مجلد الإخراج إن غاب):

```bash
python3 studio.py --noncommercial run --demo --out runs/demo-first.mp4
```

## المخرجات المتوقعة (نصية — الأزمنة والمسارات تختلف)

```
[demo] building demo story (free path only: Piper + generated backgrounds + logo)
[script] hook ready
[produce] assets ready: images + narration + captions
[assemble] backend: headless
[assemble] export done in ~35s
[done] video: runs/demo-<time>/demo.mp4 (720x1280, ~50s)
```

ثم تحقق من الفيديو:

```bash
python3 studio.py check --video runs/demo-<time>/demo.mp4
```

المخرجات المتوقعة:

```
[check] duration: OK (~50s, vertical 720x1280)
[check] audio: OK (narration present)
[check] manifest: OK
[check] result: PASS
```

## إن فشل شيء

- «الخادم لا يرد» → شغّل `omniroute serve --no-open --daemon --port 20128`
  ثم أعد المحاولة؛ أو أضف `--allow-fallback` ليستخدم هوكًا جاهزًا.
  (الخلفية الافتراضية `headless` نواة خاصة بالمالك بلا مستودع عام؛
  البديل `--backend mlt` أو `--backend concat`.)
- «أمر omniroute غير موجود في PATH» → `npm install -g omniroute`.
- أي فشل آخر → انسخ رسالة الخطأ كاملة وافتح Issue بقالب «الإبلاغ
  عن عيب» (انظر [CONTRIBUTING.md](../CONTRIBUTING.md)).
