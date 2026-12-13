<!-- Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui) -->
<!-- Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE. -->
<!-- Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md. -->
# مراقبة طلبات فيديو العملاء — دليل التشغيل

صفحة الطلبات: Space ‏«طلب فيديو» (slug: `tlb-fydyw`).
ملف الطابور المحلي: `~/workspace/studio/client-orders/orders.jsonl`
(سجل واحد JSON في كل سطر؛ الحقول: id, created_at, description, duration,
size, logo, client_name, contact, status, video_path, thumbnail_path).

## دورة المراقبة (كل 15 دقيقة)

1. استدعِ أكشن `list_new_orders` في Space ‏`tlb-fydyw` (الأقدم أولًا).
2. لكل طلب جديد:
   - أضِف سطرًا إلى `orders.jsonl` (عيّن الحقول: order_number ← id،
     whatsapp ← contact، customer_name ← client_name، وباقي الحقول كما هي،
     status: تحقق أولًا من تاريخ أول طلب لهذا الرقم في orders.jsonl
     (`python3 studio.py orders trial <رقم الواتساب>`): إن كان الطلب
     الجديد ضمن أول 30 يومًا من أول طلب للعميل فهو تجربة مجانية —
     status = ‏`new` ويُنتَج تلقائيًا، بلا حد لعدد الطلبات؛ وإن كان
     بعد 30 يومًا من أول طلب — status = ‏`awaiting_payment`
     ولا يُنتَج قبل تأكيد الدفع — قرار المستخدم 2026-11-23 18:38:
     أول 30 يومًا من أول طلب لكل عميل تجربة مجانية بلا حد لعدد
     الطلبات، وبعدها الدفع قبل الإنتاج).
   - إذا كان logo = ‏`custom` وكان للطلب ملف شعار مرفق، احفظه في مجلد الطلب
     `~/workspace/videos/client-orders/<id>/client-logo.<ext>` وعيّن
     `logo_path` له؛ وإلا أنتج الفيديو بلا شعار واذكر ذلك في التقرير.
   - علّم الطلب `in_progress` في الصفحة عبر أكشن `mark_order_done`
     (الحالة `in_progress` فقط — بلا مسارات بعد).
3. **تأكيد الدفع (يدوي — بعد انتهاء أول 30 يومًا فقط):** طلبات العميل
   خلال أول 30 يومًا من أول طلب له تجربة مجانية بلا حد لعدد الطلبات
   ولا تحتاج أي تأكيد. أما الطلب بعد 30 يومًا من أول طلب (حالته
   awaiting_payment) فتحقق من التحويل (فودافون كاش
   01023468196) ثم أكّد: `python3 studio.py orders confirm <id>` فيصير
   الطلب `paid`. بلا هذا التأكيد يتخطى الطابور الطلب ويطبعه في قائمة
   «بانتظار تأكيد الدفع». لعرض المنتظرين:
   `python3 studio.py orders list --status awaiting_payment`.
   ولعرض حالة تجربة عميل (أول طلب وكم يومًا مجانيًا بقي له):
   `python3 studio.py orders trial <رقم الواتساب>`.
4. شغّل الطابور: `cd ~/workspace/studio && python3 studio.py process-queue`
   (أو لطلب واحد: `python3 studio.py client-run --order <id>`).
   الإنتاج يستخدم OpenMontage فقط — لا يُصرف أي رصيد Veo على طلبات العملاء،
   ولا تُستخدم محركات التوليد المجانية (Wan 2.2 / LTX-2.5) لطلبات العملاء
   إطلاقًا: المقاطع المولّدة بها لخط المستخدم نفسه فقط (قرار المستخدم
   2026-11-23 09:14).
   مدة كل طلب نحو 2–3 دقائق.
5. لكل طلب اكتمل:
   - تحقق من الفيديو: `ffprobe` (المدة 50–60 ثانية للطلب الافتراضي،
     المقاس 720×1280 عمودي أو 1280×720 أفقي حسب الطلب)، واستخرج إطارًا
     عند ~3 ثوانٍ وآخر قرب النهاية للتأكد من الشعار والكتابة المقروءة
     وعدم وجود بطاقات اقتباس ملحقة.
   - علّم الطلب `done` في الصفحة عبر `mark_order_done` مع
     `video_path` و`thumbnail_path` **بصيغة المسار النسبي لمساحة العمل**
     (مثال: `videos/client-orders/QS-178905/video.mp4`) — وهي الصيغة
     المُتحقق منها في `orders.jsonl`.
   - **تحقق بعد التعليم:** استدعِ `get_order` للطلب وتأكد أن `video_url`
     و`thumbnail_url` غير فارغين؛ إن كانا فارغين فهذه مشكلة في الصفحة
     تُبلَّغ للمستخدم ولا تُعتبر الطلب منتهيًا من جهة التسليم.
   - أبلغ المستخدم في الشات الرئيسي بكل فيديو منتهٍ مع إرفاق ملف الفيديو
     واسم العميل ورقم واتساب للتواصل.
6. إن لم توجد طلبات جديدة: انتهِ بهدوء بلا رسالة للمستخدم.

## قواعد ثابتة

- لا تراسل العميل على واتساب بنفسك — التسليم للعميل عبر رابط التنزيل
  في صفحة الطلب + تقرير المستخدم؛ التواصل مع العميل قرار المستخدم لكل حالة.
- لا تلمس كرونات النشر (`qisas-morning-publish` و`qisas-evening-publish`
  و`qisas-weekly-long-video` و`qisas-hizaa-first-comment`) ولا ملف طابور
  القصص `~/workspace/goals/goal/hidden_files/story-queue-2026-11-20.md`
  ولا أي منشور فيسبوك مجدول.
- لا أسعار: لا يوجد سعر محدد لخدمة الفيديو؛ الدفع فودافون كاش 01023468196
  بتأكيد يدوي من المستخدم، وأسعار 1000/5000 جنيه هي لرخصة الاستوديو فقط.
- الطلب التجريبي المرجعي: QS-178905 (قصة الأمانة، 50.77 ثانية، 720×1280،
  `~/workspace/videos/client-orders/QS-178905/video.mp4`).
