<!-- Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui) -->
<!-- Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE. -->
<!-- Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md. -->
# مثال: أوامر الأدوات — ضغط مخرجات، اكتشاف مضغوط، دمية، بوابة مرحلية

أربعة أوامر وُصّلت 2026-12-12 من وحدات مكتبية كانت بلا CLI.
المخرجات حقيقية من تشغيلات ذلك اليوم (الإصدار 0.1.70).

## `compress-output` — ملخص حتمي لمخرجات مطوّلة

```bash
python3 -m unittest discover -s tests > suite.log 2>&1
python3 studio.py compress-output --file suite.log \
    --command "python3 -m unittest"
```

يبقي الفشل والعدّادات والأسطر الحاسمة ويحذف ضجيج النجاح.
`--command` يفحص قائمة سماح صارمة (قراءة/بناء/اختبار فقط) —
أمر خارجها يُرفض بدل التلخيص. و`--detail "عدد الناجحين"`
يعلن `raw_needed` إن حذف الملخصُ التفصيلَ، بدل اختراع رقم.
القراءة من stdin بـ`--file -`.

## `tools-compact` — اكتشاف أوامر بلا إغراق سياق

```bash
python3 studio.py tools-compact list          # أسماء الأوامر الـ162
python3 studio.py tools-compact describe doctor
python3 studio.py tools-compact instructions  # الأساسية فقط
```

مخرجات `describe doctor` (مختصرة):

```text
أداة: doctor
الوصف: فحص بيئة studio (PASS/FAIL صادق)
المعاملات:
  --fix [bool] (اختياري) افتراضي: False — أنشئ config.yaml من المثال إن غاب
  --accounts [bool] (اختياري) افتراضي: False — أضف فحوصات الحسابات: …
```

## `puppet` — دمية ستيكمان ثنائية الأبعاد

```bash
python3 studio.py puppet poses
# rest / reach / offer / receive / retract

python3 studio.py puppet render --out-dir runs/puppet --fps 6
# رُندرت 6 إطارًا في runs/puppet (+ beauty/identity/qa.json) —
# QA الآلي يسمح بالمراجعة البصرية فقط ولا يعني قبولًا
```

يكتب `frame-0000.png`… و`beauty.png` و`identity.png`
و`qa.json` (كسور رؤية، اتصال أكمام، هاشات). القبول قرار
مراجعة بشرية — QA السليم لا يقبل الفيديو.

## `stage-gate` — بوابة إنتاج مرحلية بحالة محفوظة

```bash
python3 studio.py stage-gate status
# الحالة: doctor — موافقة صالحة: لا

python3 studio.py stage-gate doctor --input checks.json
python3 studio.py stage-gate validate --input inputs.json
python3 studio.py stage-gate preview --sample runs/preview-20s.mp4
python3 studio.py stage-gate approve --note "العينة سليمة" \
    --settings settings.json
python3 studio.py stage-gate render   # تحقق البوابة فقط
# الحالة الآن: render
```

الحالة تُحفظ في `runs/stage-gate.json` (بصمات فقط، بلا عينات
خام). تغيير العينة أو الإعدادات بعد الاعتماد يُبطل الموافقة
ويرجع الحالة إلى `preview` — فلا إنتاج بلا موافقة صالحة.
الريندر الفعلي يبقى في `assemble`/`run`؛ `stage-gate render`
يتحقق من البوابة ولا يرنّد. و`stage-gate reset` يبدأ نظيفًا.
