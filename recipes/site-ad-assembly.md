<!-- Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui) -->
<!-- Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE. -->
<!-- Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md. -->
---
recipe: site-ad-assembly
description: خطوات تجميع إعلان موقع الاستوديو من الأصول الموجودة — تُعاد بأمر واحد
  بلا نموذج.
steps:
- name: تجهيز مجلد الإخراج
  command:
  - mkdir
  - -p
  - videos/site-ad
  note: مجلد الإخراج لإعلان الموقع.
- name: فحص ملفات السرد
  command:
  - ls
  - videos/narration-male
  note: يتأكد من وجود مقاطع السرد قبل التجميع.
- name: فحص النظام
  command:
  - python3
  - studio.py
  - doctor
  note: doctor يجب أن يبقى أخضر قبل أي تجميع.
- name: تأكيد اكتمال الخطوات
  command:
  - echo
  - خطوات إعلان الموقع جاهزة للتجميع
  note: التجميع نفسه يتم بعد هذه الفحوص بأدوات الاستوديو.
---

# وصفة: site-ad-assembly

خطوات تجميع إعلان موقع الاستوديو من الأصول الموجودة — تُعاد بأمر واحد بلا نموذج.

## الخطوات

1. **تجهيز مجلد الإخراج**

   `mkdir -p videos/site-ad`

   مجلد الإخراج لإعلان الموقع.

2. **فحص ملفات السرد**

   `ls videos/narration-male`

   يتأكد من وجود مقاطع السرد قبل التجميع.

3. **فحص النظام**

   `python3 studio.py doctor`

   doctor يجب أن يبقى أخضر قبل أي تجميع.

4. **تأكيد اكتمال الخطوات**

   `echo خطوات إعلان الموقع جاهزة للتجميع`

   التجميع نفسه يتم بعد هذه الفحوص بأدوات الاستوديو.

