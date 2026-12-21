<!-- Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui) -->
<!-- Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE. -->
<!-- Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md. -->
# مهارة وكيل قصص وعبر — توليد فيديو قصة كامل من جملة واحدة

> نسخة الاستوديو: v0.2.1 — أوامر حقيقية فقط من `studio.py`.
> كل أمر في هذا الملف موجود فعلًا في الاستوديو (تحقّق منه قبل
> الاستخدام بـ `python3 studio.py help-ar`). لا تخترع أوامر ولا
> وسائط غير مذكورة هنا.

<!-- BEGIN GENERATED COMMANDS (skillgen) -->
## مرجع الأوامر (مولّد من المخطط الحي)

كل إدخال أدناه مولّد من مخطط الأوامر الحي (`lib/command_schema.py`)؛ والإدخالات المعلَّمة «يحتاج مراجعة عربية» بلا وصف عربي في `COMMANDS` بعد.

- `today` — لوحة اليوم في أمر واحد (قراءة فقط، بلا شبكة): حكم أول وفعل تالٍ واحد، القصة التالية في الطابور وحالتها، عوائق Veo وفيسبوك المعروفة محليًا (وما لا يُعرف محليًا يُسمّى كذلك)، دلتا الأرقام من آخر لقطتين، وتوصية ذاكرة الأداء — و--json العالمي وثيقة واحدة
  مثال: `python3 studio.py today`
- `status` — فحص حالة الطبقات الثلاث (OmniRoute وOpenMontage وConcat) — سطر حكم أول «جاهز/ينقصك كذا»، و--json العالمي وثيقة JSON واحدة
  مثال: `python3 studio.py status`
- `version` — إصدار studio الحالي + حالة التحديث بجملة بسيطة (آخر مزامنة مسجلة محليًا بتاريخها وخطوة التحقق من تحديث أحدث)؛ و--json العالمي وثيقة JSON واحدة
  مثال: `python3 studio.py version`
- `license` — حالة الترخيص وفترة التجربة (قراءة فقط) — مالك المشروع معفى، والتجربة 30 يومًا من أول تشغيل، وبعدها رخصة تجارية (أفراد 1000 / شركات 5000 جنيه)
  مثال: `python3 studio.py license`
- `help-ar` — هذه المساعدة بالعربية — افتراضيًا ملخص (أوامر البداية + المجموعات الثماني، والأوامر التجريبية الستة مخفية)، ومع --group <مجموعة> مساعدة مجموعة واحدة فقط (video/audio/publish/growth/ai/reliability/team/meta)، ومع --all كل أمر ووظيفته ومثال عليه بما فيه التجريبي معلَّمًا، ومع اسم أمر (help-ar daily) مساعدة ذلك الأمر وحده
  مثال: `python3 studio.py help-ar --group video`
- `doctor` — فحص بيئة studio كاملة (40 فحصًا: 36 أساسية + 4 فحوص مضيف — وتظهر كلها في المخرج البشري وفي --json) — PASS/FAIL صادق لكل فحص — ومع --accounts فحوصات الحسابات (فيسبوك/يوتيوب/Veo/TikTok/Instagram) في قسم منفصل، ومع --llm فحوصات سلسلة LLM (بوابة OmniRoute + مساعد Gemini + توفر Ollama المحلي) في قسم منفصل؛ وتوكن يوتيوب بقي له يومان أو أقل = خطأ يطلب إعادة الموافقة فورًا عبر youtube-reauth
  مثال: `python3 studio.py doctor --accounts`
- `llm-status` — حالة مزودي الذكاء: السلسلة المهيأة (OmniRoute (ddgw وGroq) ثم Gemini Flash-Lite ثم Gemini ثم Ollama المحلي كاحتياطي أخير) + أي مزود في تهدئة حصة + عدادات مكالمات اليوم + سطر توفر Ollama الحي (متاح/غير متاح) — قراءة فقط، بلا أي استدعاء توليد
  مثال: `python3 studio.py llm-status`
- `voice-roster` — سجل أصوات: صوت واحد لكل شخصية في الحوارات (راوٍ Piper + أصوات شخصيات بملفات مرجعية 15–30ث) — validate للتحقق من السجل وassign لتعيين الأصوات لسطور الحوار
  مثال: `python3 studio.py voice-roster validate --file config/voice-roster.example.yaml`
- `voice-roster validate` — تحقق من ملف قائمة أصوات (PASS/FAIL)
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py voice-roster validate`
- `voice-clone` — استنساخ صوت (تجهيز محلي قراءة فقط): pack-check لفحص حزمة مقطع مرجعي 3–10ث + نصه الحرفي + إقرار موافقة (own/consented — بلا موافقة لا حزمة)، وtext-plan لتقطيع النص عند حدود الجمل، وsniff لكشف صيغة الناتج الفعلية من البايتات — بلا توليف وبلا شبكة
  مثال: `python3 studio.py voice-clone pack-check --dir voices/my-voice`
- `voice-clone pack-check` — فحص حزمة صوت ref.wav+prompt.txt+consent.txt
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py voice-clone pack-check`
- `voice-clone text-plan` — تقطيع نص عند حدود الجمل للتوليف
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py voice-clone text-plan`
- `voice-clone sniff` — كشف صيغة ملف صوت من بايتاته
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py voice-clone sniff`
- `local-ai` — أنماط خادم نماذج محلي (قراءة فقط بلا خادم/شبكة): estimate لتقدير ذاكرة نموذج وحكم ملاءمة RAM/VRAM، وrank لترتيب بنايات يقدر عليها الجهاز، وfit لفحص قدرة/وسائط قبل الإرسال، وrequest-check/error-parse لطلبات وأخطاء متوافقة OpenAI، وdiscovery-check/config-check/storage لفحص اكتشاف وإعداد وتخزين، وgguf-card لبطاقة نموذج GGUF ممسوح بكوانتيزاته وملاءمة عتاد وبوابة ترخيص/حقوق ولغة، وengines لخطة محرك محلي (إعادة استخدام القائم من 12 محركًا معروفًا وربط مخزنه بلا نسخ وتصادم منافذ وبوابة تعريض شبكي بتوكن)، وcatalog لكتالوج مسارات وسائط يعلّم ملاءمة العتاد قبل التنزيل، وbudget لخطة اختيار نموذج محلي — ومنها مزال الرقابة بإقرار --lawful-personal-use — بميزانية ذاكرة وسلم تكميم/سياق وحاجة قرص وتنبيه قبل تنزيل فوق 20GB وبوابة استخدام شخصي مشروع فقط (لا محتوى مخالف ولا تجاوز منصات) — تثبيت خادم أو تنزيل نموذج قرار مستقل ولا تنزيل تلقائي
  مثال: `python3 studio.py local-ai budget --params-b 4 --ram-gb 7 --disk-free-gb 20 --uncensored --lawful-personal-use`
- `local-ai estimate` — تقدير ذاكرة نموذج وحكم ملاءمة
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py local-ai estimate`
- `local-ai rank` — ترتيب نماذج بملاءمة العتاد
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py local-ai rank`
- `local-ai fit` — فحص قدرة/وسائط نموذج قبل الإرسال
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py local-ai fit`
- `local-ai request-check` — تحقق طلب متوافق OpenAI قبل الإرسال
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py local-ai request-check`
- `local-ai error-parse` — تحليل غلاف خطأ وتصنيفه
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py local-ai error-parse`
- `local-ai discovery-check` — فحص بيان اكتشاف .well-known
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py local-ai discovery-check`
- `local-ai config-check` — فحص إعداد نموذج YAML/JSON
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py local-ai config-check`
- `local-ai gguf-card` — بطاقة GGUF ممسوحة: كوانتيزات وملاءمة وبوابة حقوق
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py local-ai gguf-card`
- `local-ai engines` — خطة محرك محلي: إعادة استخدام القائم وبوابة تعريض شبكي
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py local-ai engines`
- `local-ai catalog` — كتالوج مسارات وسائط يعلّم ملاءمة العتاد قبل التنزيل
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py local-ai catalog`
- `local-ai budget` — خطة اختيار نموذج محلي (ومنها مزال الرقابة) بميزانية ذاكرة وسلم تكميم/سياق وقرص — استخدام شخصي مشروع فقط، بلا تنزيل أو تثبيت
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py local-ai budget`
- `local-ai storage` — تقرير تخزين نماذج من جرد JSON
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py local-ai storage`
- `music-gen` — أنماط توليد موسيقى محلي (قراءة فقط بلا تنزيل/توليد): card لبطاقة نموذج ACE-Music الممسوح وإعدادات أوزانه، وfit لحكم ملاءمة عتاد RAM/VRAM/قرص، وlicense لبوابة الترخيص المجتمعي (سقف إيراد/خدمة للغير/تقليد مغنٍّ)، وplan لخطة خلفية آلية تحت الراوي بمزاجات قصص، وpack-check لفحص حزمة طلب بإعلان حقوق، وpaid-gate لبوابة مبلغ أي مسار مدفوع
  مثال: `python3 studio.py music-gen fit --ram-gb 7`
- `music-gen card` — بطاقة النموذج الممسوح وإعداداته
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py music-gen card`
- `music-gen fit` — حكم ملاءمة عتاد لكل إعداد
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py music-gen fit`
- `music-gen license` — بوابة ترخيص الأوزان
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py music-gen license`
- `music-gen plan` — خطة خلفية آلية تحت الراوي
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py music-gen plan`
- `music-gen pack-check` — فحص حزمة طلب prompt+rights
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py music-gen pack-check`
- `music-gen paid-gate` — بوابة مبلغ لمسار مدفوع
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py music-gen paid-gate`
- `transcript-edit` — تحرير بحذف كلمات من تفريغ موقوت بالكلمة (قراءة فقط): card لبطاقة hyperframes.studio وحكمه (لا خدمة مدفوعة ولا محرك — أنماط فقط)، وplan لخطة قص من JSON كلمات [{word,start,end}] بحذف عبارات صريحة (--delete مفصولة بـ;) وحشو عربي اختياري (--fillers): مقاطع إبقاء/حذف مدمجة وثوانٍ موفّرة وحارس مدة 50–60 وتنبيه حذف داخل الهوك، وعبارة غير موجودة تُرفض — لا حذف مخترع، والأصل لا يُمس فالتراجع تجاهل الخطة
  مثال: `python3 studio.py transcript-edit plan --file words.json --fillers`
- `transcript-edit card` — بطاقة الموقع الممسوح وحكمه
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py transcript-edit card`
- `transcript-edit plan` — خطة قص من تفريغ كلمات موقوت
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py transcript-edit plan`
- `caption-edit` — مفتّش كابشنات على عبارات الاستوديو [{text,start,end}] أو ملف SRT: check لفحص الثوابت (ترتيب بلا تداخل ومدة موجبة)، وreplace لبحث/استبدال بعدد اختياري، وretime لإزاحة/تمديد التوقيتات حول ارتكاز، وsplit لتقسيم عبارة عند كلمة (يُرفض قسم ينتهي بأداة)، وmerge لدمج عبارة بتاليتها (يُرفض عبر صمت طويل)، وwords لوضع كلمة على الشاشة كل مرة، وexport للتحويل بين SRT وJSON — بلا كتابة إلا --out لملف جديد والكتابة فوق الإدخال مرفوضة فالأصل يبقى للتراجع
  مثال: `python3 studio.py caption-edit replace --file captions.srt --old الماء --new الخبز --out captions-fixed.srt`
- `caption-edit check` — فحص ثوابت العبارات (ترتيب/تداخل/مدة)
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py caption-edit check`
- `caption-edit replace` — بحث واستبدال في نصوص العبارات
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py caption-edit replace`
- `caption-edit retime` — إزاحة/تمديد التوقيتات حول نقطة ارتكاز
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py caption-edit retime`
- `caption-edit split` — تقسيم عبارة عند كلمة (رقمها يبدأ من 1)
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py caption-edit split`
- `caption-edit merge` — دمج عبارة مع تاليتها (رقمها يبدأ من 1)
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py caption-edit merge`
- `caption-edit words` — كلمة على الشاشة كل مرة
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py caption-edit words`
- `caption-edit export` — تحويل بين SRT وعبارات JSON
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py caption-edit export`
- `video-breakdown` — تفكيك فيديو لقطة بلقطة (قراءة فقط): card لبطاقة طبقات من ملف — مشاهَد مقاس (مدة/قطع/لقطات) منفصل عن مستنتَج (حكم إنتاج مصوَّر/مولَّد/كود لكل لقطة بأدلة معلنة وثقة، وتعارض الأدلة = مراجعة بصرية لا حسم مخترع)، وclassify لحكم لقطة من مفاتيح أدلة (دليل صلب كوسم AIGC يغلب الانطباع)، وremake-plan لخطة إعادة صنع بدفعات ضمن سقف Veo Lite (5 كليبات/يوم) وبديل محلي وبوابة حقوق — بنية وإيقاع فقط لا لقطات أو موسيقى أو شبه الغير، وراوٍ رجل ونص أسفل الصورة و50–60 ثانية
  مثال: `python3 studio.py video-breakdown card --video ~/workspace/videos/out.mp4`
- `video-breakdown card` — بطاقة تفكيك من ملف فيديو
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py video-breakdown card`
- `video-breakdown classify` — حكم إنتاج لقطة من أدلة
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py video-breakdown classify`
- `video-breakdown remake-plan` — خطة إعادة صنع بدفعات
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py video-breakdown remake-plan`
- `parity-ledger` — دفتر تغطية/تكافؤ محسوب لا مروي (قراءة فقط): card لبطاقة vsrustium/rscode الممسوح وحكمه (لا اعتماد محررًا)، وcheck لتغطية من دفتر JSON أجزاء بحالات matched/adapted/open/left_out — المنجز بلا فحص مسمّى يُنزَّل إلى مفتوح والمستبعد عمدًا خارج المقام وبقرار مكتوب، وbench لحكم قياس بوسيط ثلاث عينات خام على الأقل مع طريقة معلنة — رقم واحد لا يُقبل حكمًا
  مثال: `python3 studio.py parity-ledger bench --samples 1.10,0.83,0.90 --method "دافئ"`
- `parity-ledger card` — بطاقة المشروع الممسوح وحكمه
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py parity-ledger card`
- `parity-ledger check` — تغطية محسوبة من دفتر JSON
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py parity-ledger check`
- `parity-ledger bench` — وسيط عينات قياس خام
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py parity-ledger bench`
- `fleet` — أسطول وكلاء متوازيين (قراءة فقط بلا تنفيذ): plan لخطة مساحات معزولة بملكية ملفات وطبقات توازٍ وكشف تعارض، وreview لملاحظات مربوطة بسطور diff وكشف اليتيمة، وusage لحدود استخدام حسابات وأقرب إعادة تعيين، وtrigger لفحص جدول/محفز وإطلاقه التالي، وjump لبحث قفز ضبابي، وmove لنقل سياق محادثة/طرفية بلا فقد
  مثال: `python3 studio.py fleet plan --file tasks.json`
- `fleet plan` — خطة مساحات وطبقات توازٍ وتعارض
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py fleet plan`
- `fleet review` — ملاحظات مراجعة على سطور diff
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py fleet review`
- `fleet usage` — حدود استخدام حسابات وكلاء
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py fleet usage`
- `fleet trigger` — فحص جدول/محفز وإطلاقه التالي
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py fleet trigger`
- `fleet jump` — بحث قفز ضبابي في مساحات/تبويبات
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py fleet jump`
- `fleet move` — نقل سياق محادثة/طرفية بلا فقد
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py fleet move`
- `case-router` — توجيه حالات تحليل ساكن (قراءة فقط بلا شبكة/تنفيذ): route لوصف مهمة إلى سيناريو APK/ELF/JS/PCAP مع رفض صريح لأنماط الهجوم/تجاوز الحماية، وscope-check لبوابة تفويض/ملكية/شبكة ساكنة قبل أي فعل، وevidence-check لسلسلة دليل←نتيجة←مسار وبصماتها، وtool-index لوجود أدوات محلية، وregression لانحدار التوجيه، وjournal لدروس دفتر ميداني نظيفة من الأسرار
  مثال: `python3 studio.py case-router route --hint "APK أندرويد"`
- `case-router route` — وصف مهمة ← سيناريو ساكن
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py case-router route`
- `case-router scope-check` — بوابة تفويض/ملكية/شبكة
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py case-router scope-check`
- `case-router evidence-check` — سلسلة دليل←نتيجة←مسار
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py case-router evidence-check`
- `case-router tool-index` — وجود أدوات محلية
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py case-router tool-index`
- `case-router regression` — انحدار توجيه
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py case-router regression`
- `case-router journal` — دروس دفتر ميداني نظيفة
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py case-router journal`
- `prompt-bank` — بنك برومبتات أصلي مصنّف 74 قالبًا في 15 فئة بلا شبكة: list لكل القوالب أو فئة (و--fav للمفضلة فقط ★)، وsearch بكلمات، وrender لملء قالب بمتغيراته {اسم} مع قيمة مثال لكل متغير وعدّاد اكتمال عند النقص و--example لملء الناقص بالأمثلة، وfav لتبديل مفضلة قالب وrecent لآخر قوالب استُخدمت (حالة محلية خارج المستودع)، وcheck لفحص بنك JSON خارجي (تكرار/متغيرات يتيمة/أنماط خطر) بلا استيراد محتواه، وstats لعدد كل فئة، وexport لمكتبة نسخ جاهزة بماركداون واحد مصنفة بالفئة مع متغيرات كل قالب وأمثلتها؛ يشمل هيكل دور+سياق+قيود+مخرجات وصورة متعددة الطبقات عربي/إنجليزي وصورة منتج بمرجع ومواصفة متجر وبريف فيديو لمن سترسله وذاكرة وكيل خارجية وفئة بيانات/إكسل
  مثال: `python3 studio.py prompt-bank search هوك`
- `prompt-bank list` — كل القوالب أو فئة منها
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py prompt-bank list`
- `prompt-bank fav` — بدّل مفضلة قالب
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py prompt-bank fav`
- `prompt-bank recent` — آخر قوالب استُخدمت
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py prompt-bank recent`
- `prompt-bank search` — بحث بكلمات في القوالب
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py prompt-bank search`
- `prompt-bank render` — املأ قالبًا بمتغيراته
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py prompt-bank render`
- `prompt-bank check` — فحص بنك JSON خارجي بلا استيراد
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py prompt-bank check`
- `prompt-bank stats` — عدد القوالب بكل فئة
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py prompt-bank stats`
- `prompt-bank export` — مكتبة نسخ جاهزة بماركداون واحد
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py prompt-bank export`
- `recycle` — إعادة تدوير المحتوى وفحص تشابه قبل النشر: drafts يأخذ أفضل فيديوهاتنا بأرقام حقيقية (--file أرقام JSON أو --youtube قناتنا الرسمية) ويجهّز مسودات مراجعة اقتباس+مدونة+لغز بلا نسخ حرفي وبلا نشر تلقائي، وsimilarity يقارن نص قصة/كابشن مرشح بمدونة منشوراتنا السابقة فقط (بصمات مقاطع محلية) ويحذّر عند تطابق عالٍ — لا فحص لمحتوى الغير
  مثال: `python3 studio.py recycle drafts --youtube --top 5 --out ~/workspace/studio-work/recycle-drafts`
- `recycle drafts` — مسودات اقتباس+مدونة+لغز من الأعلى مشاهدات
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py recycle drafts`
- `recycle similarity` — فحص تشابه نص مرشح مع منشوراتنا السابقة فقط
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py recycle similarity`
- `growth-kit` — ميزات نمو: proposals مقترحات قصص مرقمة للمراجعة من أسئلة/طلبات تعليقات جمهور حقيقية في ملف JSON تملكه (تجميع بالتكرار والإعجاب وتنبيه تكرار مع الطابور، لا نشر ولا تعليق مخترع)، وthumb-ab توليد 2-3 مصغرات للفيديو نفسه بهوكات خطّاف مختلفة مع بيان، وthumb-record تسجيل أي متغير اختير/أدى وربطه بذاكرة الأداء بأرقام حقيقية بمصدرها، وseries-add/series-show تتبع أجزاء قصة واحدة عبر فيسبوك/يوتيوب/تيك توك في سجل واحد يبين ما نُشر أين وما ينقص، وslot-plan خطة تجربة مواعيد نشر بالتناوب وسلّم مدة وحكم بوسيط تجارب مسجلة بمصدرها (اقتراح مراجعة، لا تغيير كرونات)، وpronounce-check/add قاموس نطق عربي متراكم يطبق المشكول وينبه المشكوك قبل التسجيل، وretention-link ربط الاحتفاظ بأنواع جمل الافتتاح بعينة كافية، وviral-alert منبّه فيديو بيولّع وحزمة تصرف للمراجعة، وfunnel قمع كتب/مدونة لكل قصة، وquestion-bank بنك أسئلة جمهور حقيقية
  مثال: `python3 studio.py growth-kit proposals --file comments.json --top 10`
- `growth-kit proposals` — مقترحات قصص مرقمة من أسئلة/طلبات تعليقات حقيقية
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py growth-kit proposals`
- `growth-kit thumb-ab` — 2-3 مصغرات بهوكات مختلفة للفيديو نفسه
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py growth-kit thumb-ab`
- `growth-kit thumb-record` — تسجيل أي متغير مصغرة اختير/أدى (بمصدر الرقم)
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py growth-kit thumb-record`
- `growth-kit series-add` — تسجيل جزء سلسلة على منصة
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py growth-kit series-add`
- `growth-kit series-show` — ما نُشر أين وما ينقص لكل جزء
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py growth-kit series-show`
- `growth-kit slot-plan` — خطة تجربة مواعيد نشر بالتناوب + سلّم مدة (اقتراح مراجعة، لا تغيير كرونات)
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py growth-kit slot-plan`
- `growth-kit pronounce-check` — قاموس نطق عربي: تطبيق المشكول وتنبيه المشكوك قبل التسجيل
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py growth-kit pronounce-check`
- `growth-kit pronounce-add` — إضافة كلمة مشكولة لقاموس النطق المتراكم
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py growth-kit pronounce-add`
- `growth-kit retention-link` — ربط الاحتفاظ بأنواع جمل الافتتاح
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py growth-kit retention-link`
- `growth-kit viral-alert` — منبّه فيديو بيولّع وحزمة تصرف للمراجعة
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py growth-kit viral-alert`
- `growth-kit funnel` — قمع كتب/مدونة: زيارات ومهتمون لكل قصة
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py growth-kit funnel`
- `growth-kit question-bank` — بنك أسئلة جمهور حقيقية وبذور هوكات
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py growth-kit question-bank`
- `dilemma-votes` — تراثي للقياس فقط (الصيغة محذوفة من الإنتاج 2026-12-17): عدّ أصوات المعضلة «اكتب 1 أو 2» (أو أي خيارات/كلمة مفتاحية بـ--options) من ملف تعليقات يملكه المشغّل — JSON بشكل {data:[{text}]} أو JSONL أو سطر لكل تعليق، قراءة فقط بلا رد ولا رسائل: تطبيع أرقام عربية (١٢) ومرادفات (واحد/اتنين) ومطابقة تهجئة متقاربة للكلمات، والملتبس (خياران أو نفي) لا يُحسب، وأول صوت لكل مؤلف معروف، وحكم جاهز للإعلان «أغلبكم اختار 2» مع تحذير عينة صغيرة تحت 10 أصوات
  مثال: `python3 studio.py dilemma-votes --file comments.json`
- `scene-style` — كتالوج أساليب مشاهد أصلية لقصص عربية (16 أسلوبًا بإضاءة وألوان وكاميرا وحركة ومزاج ووسوم، قراءة فقط بلا شبكة): list للكتالوج أو مصفّى بوسم/نوع، وsuggest حتى 3 أساليب مرتبة بنقاط مطابقة معلنة مع ترشيح واحد مبرر بأثره على إحساس الفيلم (وبلا مطابقة يُعلن ذلك ويقترح الأعمّ استعمالًا)، وrecipe وصفة نسخ جاهزة كتلة عربية للمراجعة وبرومبت إنجليزي واحد لصورة أو فيديو بثوابتنا (عمودي 9:16 ووجه ظاهر ولا نص داخل الصورة)، وshot-test قائمة فحص لقطة اختبار قصيرة قبل الإنتاج الكامل (تُشاهد صامتة: وضوح الحدث وذروة ووجه ظاهر وإطار أول هوك) مع تنبيهات من وصف المشهد ومحذور الأسلوب
  مثال: `python3 studio.py scene-style suggest --genre ظلم --mood قهر`
- `scene-style list` — كتالوج الأساليب الستة عشر
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py scene-style list`
- `scene-style suggest` — حتى 3 أساليب مرتبة وترشيح واحد مبرر بأثره
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py scene-style suggest`
- `scene-style recipe` — وصفة نسخ جاهزة: عربي + برومبت إنجليزي
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py scene-style recipe`
- `scene-style shot-test` — قائمة فحص لقطة اختبار قصيرة قبل الإنتاج الكامل
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py scene-style shot-test`
- `debug-config` — الإعداد الفعّال ومصدر كل قيمة (قراءة فقط) — مع --profile render/publish/review لعرض بروفايل بعينه، ومع --set KEY=VALUE لتجاوز قيمة من سطر الأوامر
  مثال: `python3 studio.py debug-config --profile render`
- `protect` — فحص حماية المشروع — تقرير عربي واحد: سلامة الملفات + صلاحياتها + مسح الأسرار + آخر نسخة احتياطية (قراءة فقط، لا يحذف ولا يحجر)؛ ومعه فحص «حماية المشروع» داخل doctor
  مثال: `python3 studio.py protect`
- `check` — فحص جودة فيديو قبل النشر (المدة والصمت والصوت والمقاس والشعار والنص والمنطقة الآمنة) — PASS/FAIL؛ وإن فشل الصمت فالإصلاح بأمر fix-audio؛ ومع --captions <مجلد ASS> يدقّق أيضًا تشكيل الكابشن العربي (حروف متصلة، RTL صحيح، بلا U+FFFD، والتفاف الكلمات الطويلة)؛ ومع بيان مصدر (<فيديو>.manifest.json) يضيف تأكيدات تغطية المشاهد وحدودها الآمنة (حد داخل كلمة منطوقة = فشل) وصوت كل عبارة، ويطبع حالة البيان؛ والعيّنة السلوكية (3 لقطات + معاينة 3ث في runs/samples/<الفيديو>/) لا تُستخرج إلا بـ--samples صراحة وبعد الحكم، بلا أثر على النجاح/الفشل؛ ومع --quick الفحوصات الأساسية الست كاملة مع تخطي الاستشاري المكلف (إيقاع/جودة صوت/تشابه)؛ ونتيجة الفحص تُحفظ في كاش بصمة خارج المستودع فيرجع الفحص الثاني لملف لم يتغير فورًا، و--no-cache يعطّل الكاش؛ ومع --avatar-image <صورة> يقارن نسبة أبعاد الفيديو بنسبة صورة الأفاتار (تحذير فقط، بلا أثر في كود الخروج — و--aspect-policy native/crop/pad/rotate)
  مثال: `python3 studio.py check --video ~/workspace/videos/out.mp4`
- `narration-gate` — بوابة جودة السرد: فحص WAV السرد قبل الريندر (مدة/ذروة/قص/ضجيج/نسبة إشارة/صمت) — ok/warn/bad؛ bad يوقف الفحص داخل check
  مثال: `python3 studio.py narration-gate --wav narration.wav`
- `manifest` — توليد بيان مصدر لفيديو (العنوان والهوك والقصة والعبرة والمصدر + المشاهد والعبارات الموقَّتة + بصمة sha256) — يُكتب تلقائيًا مع كل فيديو يُنتَج؛ وفيديو جديد بلا بيان يُرفض في publish إلا مع --allow-missing-manifest؛ والفيديوهات القديمة (قبل v0.1.37) تحذير «legacy» فقط لا فشل
  مثال: `python3 studio.py manifest --video ~/workspace/videos/out.mp4`
- `redub` — إعادة دبلجة: سرد جديد على فيديو موجود — الفيديو يُنسخ بلا إعادة ترميز، والموسيقى تبقى بمستواها الأصلي (يحتاج بيان الفيديو stems)
  مثال: `python3 studio.py redub --video out.mp4 --narration new.wav`
- `avatar-job` — تحقق من وظيفة أفاتار ناطق (LongCat) — أمر تحقق نحيف بلا موفر بعد (لا تشغيل على الـVM ولا دمج قبل نجاح اختبار Kaggle): مع --validate <وظيفة JSON> يتحقق (برومبت + صورة + صوت ≤300ث + para بمدتين متطابقتين + audio.kind=narration + الإعدادات) ويطبع أعلام ملف العتاد؛ ومع --template يطبع وظيفة مثال (برومبت أداء مولَّد — و--scene-type narration/dialogue/singing)؛ ومع --list-profiles يعرض الملفات الثلاثة (t4x2-int8 افتراضيًا، a100-bf16، rtx4090-int8) + أعلامها؛ وملاحظة: s_audio=4 قد يسبب احمرار الشفاه في النسخة غير المقطرة
  مثال: `python3 studio.py avatar-job --template`
- `fix-audio` — إصلاح فجوات الصمت في فيديو تلقائيًا (وصفة عائشة ج2: مزج صوت المشاهد الأصلي مكبَّرًا ليستقر ~-28 ديسيبل + ضجيج وردي خافت 0.05 تحت السرد) — المدة والنص والإيقاع بلا تغيير؛ ويُستدعى تلقائيًا في assemble عند فشل فحص الصمت؛ ومع --denoise إزالة ضجيج (afftdn) بعده، ومع --loudnorm تطبيع جهارة إلى -16 LUFS بعدهما
  مثال: `python3 studio.py fix-audio --video ~/workspace/videos/out.mp4`
- `grade` — تدرج لوني على فيديو بـpreset جاهز (الفيديو يُعاد ترميزه والصوت يُنسخ): match المظهر الموحد المعتمد 2026-12-18 «احسن» وهو افتراضي الإنتاج اليومي (video.grade؛ --grade none للإيقاف) أو warm دافئ ذهبي أو vivid أو cinematic أو soft — و--list-presets وحده يعرض المتاح (بلا --video)
  مثال: `python3 studio.py grade --video ~/workspace/videos/out.mp4 --preset warm`
- `srt-ass` — تحويل ملف SRT إلى ASS بنمط subs/ (خط Noto Naskh Arabic، محاذاة أسفل الوسط) — الكتل التالفة تُتخطى وتُحتسب
  مثال: `python3 studio.py srt-ass --srt captions.srt --out captions.ass`
- `init` — معالج إعداد تفاعلي موجَّه — يفحص كل حساب خطوة بخطوة (فيسبوك/يوتيوب/صوت الراوي) وينجز ما يمكن أتمتته ويعرض الباقي كخطوة واحدة واضحة؛ ويسأل عن الهوية والدفع (اسم الصفحة وملف الشعار PNG ورقم فودافون كاش) ويكتب config.yaml + الكرونات المقترحة
  مثال: `python3 studio.py init`
- `publish` — نشر فيديو على فيسبوك (Reel) ويوتيوب معًا — أو --dry-run للمعاينة بلا نشر — ويفحص الكابشن أولًا (يرفض أي بوابة متابعة/تعليق) ويعرض الكابشن النهائي قبل النشر؛ ومع --schedule "YYYY-MM-DD HH:MM" (بتوقيت القاهرة) يجدول النشر على المنصتين بدل الفوري؛ ومع --platforms tiktok,instagram نشر إضافي على TikTok/Instagram (يتطلب توكنًا عبر tiktok-auth/instagram-auth — بلا توكن يُنشئ حزمة رفع يدوي؛ و--dry-run يتحقق من الحمولة كاملة قبل أي شبكة، وإنستغرام بلا معرّف حساب يُرفض بخطأ عربي)؛ ومع --generate-meta [--part N --parts M] يولّد العنوان والوصف والوسوم من نص القصة عبر سلسلة LLM مع بديل محلي؛ ومع --preflight فحص ما قبل النشر على يوتيوب فقط (التوكن + جلسة رفع بلا بايتات وبلا نشر)
  مثال: `python3 studio.py publish --video ~/workspace/videos/out.mp4 --title "العنوان" --schedule "2026-11-23 19:00" --dry-run`
- `youtube-auth` — تبادل OAuth ليوتيوب لمرة واحدة (يفتح المتصفح للموافقة)
  مثال: `python3 studio.py youtube-auth`
- `youtube-reauth` — إعادة الموافقة على يوتيوب (نفس تبادل OAuth في youtube-auth) — يُستخدم عندما يقترب توكن الاختبار من الانتهاء؛ وdoctor --accounts يحذّر عند ≤3 أيام ويخطئ عند ≤يومين
  مثال: `python3 studio.py youtube-reauth`
- `script` — توليد هوك وعنوان وكابشن للقصة عبر سلسلة بدائل ذكاء مجانية (OmniRoute (ddgw وGroq) ثم Gemini Flash-Lite ثم Gemini ثم Ollama المحلي عند الحصة) — ومعه وصف نشر وهاشتاغات فيسبوك مولّدة (تُطبع وتُحفظ في script-ai.json)
  مثال: `python3 studio.py script --story anza --allow-fallback`
- `produce` — تجهيز أصول مشروع OpenMontage (سيناريو + سرد + صور)
  مثال: `python3 studio.py produce --project anza-part1`
- `assemble` — تجميع تشغيل سابق وتصديره فيديو (Concat افتراضيًا) — ومع --backend headless/mlt/openreel خلفية بديلة (openreel: الوضع التلقائي لـOpenReel، أبطأ ~3× بلا GPU)، ومع --grade PRESET تدرج لوني بعد الريندر وقبل الشعار
  مثال: `python3 studio.py assemble --run <RUN_ID> --out ~/workspace/videos/out.mp4`
- `clean-audio` — قص صمت الصوت الخام عبر Auto-Editor (أبدًا على السرد النهائي)
  مثال: `python3 studio.py clean-audio --input raw.wav --out clean.wav`
- `fx` — تركيبة MoviePy: Ken Burns + نص عربي متحرك على صورة
  مثال: `python3 studio.py fx --image cover.jpg --out clip.mp4 --text "الهوك"`
- `karaoke-ass` — كابشنات كاريوكي كلمة-بكلمة من الصوت
  مثال: `python3 studio.py karaoke-ass --audio narration.wav --out karaoke.ass`
- `trim` — قص مقطع فيديو بلا إعادة ترميز (تنظيف مقاطع Veo قبل التجميع)
  مثال: `python3 studio.py trim --input clip.mp4 --out clip-cut.mp4 --start 0.5 --end 7.5`
- `thumbnail` — توليد صورة مصغرة 720×1280 بنص الهوك أعلى الصورة
  مثال: `python3 studio.py thumbnail --video ~/workspace/videos/out.mp4 --hook "العنوان الصادم"`
- `whisper-ass` — كابشنات ASS من faster-whisper (تجريبي — راجع WHISPER-TEST.md)
  مثال: `python3 studio.py whisper-ass --audio narration.wav --out captions.ass`
- `run` — خط الإنتاج الكامل: قصة ← فيديو عمودي 720×1280 جاهز للنشر — ومع --backend openreel تجميع عبر الوضع التلقائي لـOpenReel (أبطأ ~3× بلا GPU)، ومع --grade PRESET تدرج لوني بعد الريندر وقبل الشعار
  مثال: `python3 studio.py run --story anza --project anza-part1 --out ~/workspace/videos/out.mp4`
- `quick` — أمر واحد: عنوان قصة ← فيديو قصير كامل بلا أسئلة وبلا نشر تلقائي — القصة تُولَّد عبر سلسلة LLM، ومع --publish يُنشر الفيديو بعد إنتاجه، ومع --allow-fallback تُستخدم قصة مدمجة من القوالب عند فشل LLM
  مثال: `python3 studio.py quick "النجار الأمين" --dry-run`
- `generate-clip` — ابدأ توليد مقطع من برومبت (يرجع job_id فورًا) ثم تابعه بـ check-job؛ المدد المدعومة 4/6/8/10 ثوانٍ، والنسبة الافتراضية 9:16
  مثال: `python3 studio.py generate-clip --prompt "مشهد سوق قديم" --aspect 9:16 --duration-seconds 8`
- `check-job` — افحص مهمة توليد بالمعرّف مع انتظار حتى 45 ثانية (الافتراضي) — قراءة فقط
  مثال: `python3 studio.py check-job --job-id <id>`
- `show-latest` — اعرض أحدث مخرج توليد (اختياريًا بنوع محدد عبر --kind) — قراءة فقط
  مثال: `python3 studio.py show-latest --kind video`
- `build-storyboard` — حوّل موجز قصة إلى ستوريبورد لقطات (كل لقطة: برومبت إطار + برومبت حركة + نص الراوي + مدة ≤8 ثوانٍ؛ 7–8 لقطات لـ50–60 ثانية) — قراءة فقط بلا توليد
  مثال: `python3 studio.py build-storyboard --brief "قصة قصيرة عن الأمانة" --target-seconds 50`
- `rank-ideas` — رتّب أفكار قصص من ملف JSON (كل فكرة قاموس فيه title ودرجات المعايير الخمسة، المجموع من 25) — الأفضل أولًا؛ قراءة فقط بلا توليد
  مثال: `python3 studio.py rank-ideas --ideas-file ideas.json`
- `review-draft` — راجع مسودة بقرار صريح (approve | fix | reject) مع ملاحظة اختيارية — الرفض بلا بوابة ملزِمة تحذير مسجَّل لا يوقف كرونًا حتى يقرر المستخدم غير ذلك
  مثال: `python3 studio.py review-draft --draft-id <id> --decision approve`
- `expand-motion-prompts` — وسّع موجّهات حركة قصيرة من ملف JSON إلى موجّهات مفصلة (أمر صريح — بلا إنتاج فيديو)
  مثال: `python3 studio.py expand-motion-prompts --prompts prompts.json --out prompts-expanded.json`
- `seo-check` — فحص SEO قبل النشر: العنوان (≤100 حرفًا) + أول سطرين من الوصف (يحملان الوعد — هما مقتطف البحث) + الوسوم (≤15 وسمًا، للتوضيح فقط) + اختبار 3 استعلامات بحث يجب أن يفوز بها الفيديو — خروج 1 عند أي ملاحظة و0 عند السلامة
  مثال: `python3 studio.py seo-check --title "النجار الأمين | قصة حقيقية" --description "قصة حقيقية عن نجار فقير وجد ذهبًا وأعاده لصاحبه." --tags "قصص وعبر،قصص واقعية"`
- `title-lint` — تدقيق العنوان والمصغرة كوحدة واحدة: القطع عند 60 حرفًا (سطح مكتب) و40 (موبايل)، والمصغرة لا تكرّر العنوان، و3 كلمات كحد أقصى على المصغرة، والعنصر الملموس (رقم أو اسم أو مكان)، وإشارات السبام — ومع --titles-file يرتّب عناوين من ملف بالأقل مشكلات (استشاري — خروج 0 دائمًا عند النجاح)
  مثال: `python3 studio.py title-lint --title "النجار الأمين | قصة حقيقية" --thumb "أمانة تنجي صاحبها"`
- `hook-score` — تقييم الهوكات (أول 15 ثانية هي كل العمل): يؤكد النقرة ويفتح سؤالًا لا يُغلق ويثبت العائد — اكتب خمسة هوكات في ملف ويُبقى أفضل اثنين بالدرجات؛ والتقييم إرشادي (heuristic) لا تنبؤ بالمشاهدات
  مثال: `python3 studio.py hook-score --hook-file hooks.txt`
- `viral-rank` — ترتيب فيديوهات بمضاعف كل فيديو على وسيط قناته الخاص (لا بالمشاهدات الخام) — القناة تحتاج 4 فيديوهات على الأقل وإلا تُتخطى؛ والناتج أول 5 بمضاعفاتها + صيغة عنوان كل منها + النمط المشترك الواحد
  مثال: `python3 studio.py viral-rank --videos-file videos.json --top 5`
- `retention-read` — قراءة تصدير احتفاظ YouTube Studio (CSV): تسرب الهوك في أول 30 ثانية + المنحدرات (مع ما كان يُقال هناك عند توفر نص مكتوب) + انزلاق الثلث الأوسط — والناتج أكبر تسرب + تغيير واحد
  مثال: `python3 studio.py retention-read --csv retention.csv`
- `channel-audit` — تدقيق قناة ينتهي في إصلاح واحد: آخر 10 عناوين كمجموعة (تشابه الشكل = مشكلة صيغة) + المصغرات بحجم الخلاصة (≤3 كلمات وبلا تكرار للعنوان) + أول 15 ثانية من أحدث الفيديوهات + إيقاع الرفع (دفعة ثم صمت أسوأ من الثبات) + شكل الاحتفاظ إن زُوّد تصديره — والناتج إصلاح واحد + 3 أشياء تعمل + ما لا يُفعل بعد
  مثال: `python3 studio.py channel-audit --titles-file titles.txt --hooks-file hooks.txt --dates-file dates.txt`
- `trend-scout` — كشّاف ترندات أسبوعي على طريقة ViralMint: رتّب فيديوهات عامة بنسب الحفظ والمشاركة ومضاعف القناة (لا بالإعجابات الخام) وصنّف نمط هوك كل منها، واقترح إدخالات طابور — الاقتراحات لا تكتب في الطابور أبدًا، والرعب يُوسم «مستبعد» ولا يُقترح
  مثال: `python3 studio.py trend-scout --videos-file videos.json --top-n 5`
- `scene-shorts` — قصّ فيديو طويل إلى أجزاء مشهدية عمودية 60–100 ثانية (مشاهد كاملة فقط — بلا قطع منتصف مشهد) مع شورت عمودي وكابشنات مزاحة لكل جزء + تقرير مقارنة (الفيديو الكامل مقابل الأجزاء)؛ والجزء غير المكتمل يُسجَّل ولا يُحذف — خروج 1 إن لم يُقصّ أي جزء مكتمل
  مثال: `python3 studio.py scene-shorts --video long.mp4 --scenes-file scenes.json --out shorts-dir`
- `tiktok-check` — افحص شورتًا قبل نشره على TikTok: هوك 3 ثوانٍ (≥6) + كابشن (4 وسوم + عبرة + بلا رابط يوتيوب + بلا بوابة متابعة) + كلمة ترند + خطة الأسبوع (7 فيديوهات) — خروج 1 عند أي ملاحظة و0 عند السلامة
  مثال: `python3 studio.py tiktok-check --title "النجار الأمين | قصة حقيقية" --caption "..." --hook "ظلم أخاه وسرق ميراثه — فماذا فعل الله به؟"`
- `script-check` — بوابة سكريبت نصية قبل الإنتاج (مرحلة السكريبت): هوك + عبرة + سؤال ختامي + 5–7 مشاهد + بلا بوابة متابعة + بلا موسيقى + نهايات معلنة للأجزاء — تمسك السكريبت الضعيف قبل صرف وحدات Veo؛ والمدة «غير مقاسة» بلا عبارات موقوتة أو صوت سرد
  مثال: `python3 studio.py script-check script.json --json`
- `topic-brief` — موجز بحث لموضوع قبل الكتابة (مرحلة البحث): أنماط رابحة + هوكات ناجحة من مرشحي الترند + عناوين الطابور الحالية + زوايا غير مغطاة — نص جاهز لبرومبت الكتابة، والرعب مستبعد من المرشحين
  مثال: `python3 studio.py topic-brief --input brief-input.json --json`
- `hook-title` — عنوان هوك كبير مكتوب في أول 3 ثوانٍ على شورت جاهز — التغيير الوحيد في ثوابت الصيغة بهذه الجولة (قرار 10:09): الكتلة في النطاق الأوسط فقط، أبدًا في الثلث العلوي أو منطقة الكابشنات؛ ومع --json يعرض المواصفة فقط بلا حرق
  مثال: `python3 studio.py hook-title --video short.mp4 --title "ظلم أخاه وسرق ميراثه — فماذا فعل الله به؟"`
- `subscribe-cta` — دعوة اشتراك مكتوبة في آخر 3 ثوانٍ على شورت جاهز (النطاق الأوسط فقط) — ومع --json يعرض مواصفة الدعوة فقط بلا حرق، ومع --force تُطبَّق رغم وجود دعوة محروقة أصلًا
  مثال: `python3 studio.py subscribe-cta --video ~/workspace/videos/out.mp4`
- `reliability-report` — تقرير موثوقية من سجلات تشغيل: معدلات الفشل إجمالًا ولكل نوع والزمن الأحمر وMTBF وMTTR — خروج 0 عند النجاح و2 على مدخل فاسد
  مثال: `python3 studio.py reliability-report --runs-json runs.json --window-days 30 --json`
- `failure-classify` — صنّف نص فشل إلى بيئة أو كود أو خارجي أو غير معروف مع إشارات واقتراح خطوة تالية — واحد من --text أو --file إلزامي
  مثال: `python3 studio.py failure-classify --text "ModuleNotFoundError: No module named 'piper'" --json`
- `incident-probe` — حقّق في حادثة من سياق JSON جاهز: سبب جذري محتمل + ثلاث فرضيات مختبَرة + أدلة مرتبطة + خطوات تالية — ومع --mask تُخفى الاقتباسات ونص الفشل في المخرجات (والـmapping في ملف فقط، لا يُطبع أبدًا)
  مثال: `python3 studio.py incident-probe --context-json incident.json --json`
- `id-mask` — أخفِ معرّفات في نص (بريد/هاتف/أرقام طويلة) إخفاءً قابلًا للعكس مع mapping في ملف، أو أعد إظهارها بـ --unmask --mapping، أو احجب الأسرار نهائيًا بـ --redact بلا mapping
  مثال: `python3 studio.py id-mask --text "راسل ayman_201511@yahoo.com" --json`
- `runbook-check` — افحص دفتر تشغيل (قراءة فقط — بلا أي إصلاح): دفتر مدمج بـ --runbook env-restore أو publish-failure، أو ملف بـ --runbook-file — خروج 1 إن فشلت أي خطوة و0 إن نجح الكل أو تُخطي فقط و2 على مدخل فاسد
  مثال: `python3 studio.py runbook-check --runbook env-restore --json`
- `failure-drill` — درّب على عطل اصطناعي وتحقّق من أن الكشف يعمل (افتراضيًا كل الأعطال؛ أو --drill لعطل واحد) — خروج 1 إن فشل أي drill في الكشف و0 إن نجح الكل و2 على drill مجهول
  مثال: `python3 studio.py failure-drill --all --json`
- `keyword-analyze` — حلّل كلمة مفتاحية: صعوبة 0–100 (0.60 منافسة + 0.40 قوة SERP) ومنافسة الموضوع ودرجات SERP من بيانات vidIQ يزوّدها المشغّل — بلا أرقام مخترعة، و«غير مقاس» عند غياب البيانات — واحد من --keyword أو --keywords-json
  مثال: `python3 studio.py keyword-analyze --keyword "قصص واقعية" --metrics-json metrics.json --json`
- `content-optimize` — قيّم عنوانًا ووصفًا ونصًا ضد كلمة مفتاحية (درجة 0–100) — والنطاق الصحي 55–75: فوق 75 «مبالغ فيه — خطر حشو» بلا توصيات إضافة، وتحت 55 «يحتاج تحسين» مع العبارات الغائبة
  مثال: `python3 studio.py content-optimize --title "..." --keyword "قصص" --body-file body.txt --json`
- `keyword-generate` — ولّد كلمات مفتاحية ذات صلة من بذرة بقوالب عربية من مجال القصص (بلا أحجام مخترعة — المجهول «غير مقاس»)، مع corpus اختياري من كلمات vidIQ ذات الصلة
  مثال: `python3 studio.py keyword-generate --seed "قصص" --corpus-json corpus.json --json`
- `micro-niche` — ابحث عن تخصصات دقيقة قليلة المنافسة: درجة فرصة من المنافسة والحجم وفجوة تغطية مكتبتنا — أحكام «فرصة/ممكن/مزدحم/بلا طلب»، والحجم المجهول «غير مقاس» لا «بلا طلب»
  مثال: `python3 studio.py micro-niche --niches-json niches.json --library-json library.json --json`
- `page-analyze` — حلّل صفحة/فيديو كاملة (عنوان + وصف + وسوم + مدة + رابط) بدرجة 0–100 وتقدير واقتراحات مرتبة بالأولوية — مكمّل لفحصي ما قبل النشر seo-check وtitle-lint لا مكرر لهما
  مثال: `python3 studio.py page-analyze --page-json page.json --json`
- `fresh-keywords` — رتّب كلمات رائجة اليوم من بيانات ترند يزوّدها المشغّل (نمو حتى 70 نقطة + حجم حتى 30) — القديم في stale، والرعب/الغموض موسوم «مستبعد» ولا يُقترح أبدًا
  مثال: `python3 studio.py fresh-keywords --trends-json trends.json --days 7 --json`
- `topical-authority` — قس سلطة مكتبة القصص الموضوعية على خريطة مواضيع المجال (12 موضوعًا): تغطية وعمق وسلطة 0–100 وفجوات (0–1 قصة) باقتراحات محتوى — تصنيف بالكلمات فقط
  مثال: `python3 studio.py topical-authority --library-json library.json --json`
- `request` — اطلب فيديو بنص عادي — نص قصة كاملة يُستخدم كما هو، وموضوع قصير تُولَّد قصته عبر سلسلة LLM بأسلوب الصفحة ثم تُحفظ في الطابور ويُشغَّل خط الإنتاج؛ وبلا مشروع OpenMontage جاهز ينتهي الطلب بحالة queued صادقة
  مثال: `python3 studio.py request "رجل فقير وجد محفظة"`
- `long-video` — فيديو طويل أفقي 1280×720 (8–12 دقيقة) من عدة قصص
  مثال: `python3 studio.py long-video --out ~/workspace/videos/long.mp4 --title "قصص الأسبوع" --story anza`
- `long-narration` — سرد طويل مقسّم بصوت الراوي — نص إلى WAV واحد بفواصل صمت
  مثال: `python3 studio.py long-narration --text-file story.txt --out narration.wav`
- `audiobook` — كتاب صوتي: رواية إلى WAV مسوّى لكل فصل (Piper رجل) + manifest.json — قابل للاستئناف
  مثال: `python3 studio.py audiobook --book ~/workspace/studio-work/novel-02/chapters --out ~/workspace/audiobooks/kahf`
- `quote-cards` — توليد بطاقات الاقتباس الثلاث (عبرة/حكمة/موعظة) كصور مستقلة
  مثال: `python3 studio.py quote-cards --ibra "..." --hikma "..." --mawiza "..." --out-dir ~/workspace/videos/quote-cards/`
- `run-queue` — مسار إرثي للتوافق فقط: دفعة جماعية قديمة من ملف الطابور — القصص الجاهزة فقط تُشغَّل بالتتابع؛ والمسار الحالي للدفعات هو `batch` (يفحص الرصيد والسقف قبل التخطيط) — لا يُدمج المساران، واستخدم `batch` لأي دفعة جديدة
  مثال: `python3 studio.py run-queue --dry-run`
- `analyze-ref` — تحليل فيديو مرجعي لمنافس (الهوك وسرعة السرد والختام) — للتعلم فقط
  مثال: `python3 studio.py analyze-ref --url https://www.youtube.com/watch?v=...`
- `analyze` — تحليل آخر فيديو منشور بأرقام حقيقية (فيسبوك + يوتيوب) واقتراحات تحسين؛ ومع --dna تحليل DNA فيروسي: درجة الهوك (0–10) والإيقاع (متوسط طول اللقطة) وفواصل الصمت وكثافة الكلمات وحكم «ليه نجح / إيه الناقص» مربوطًا بالأرقام الحقيقية؛ ومع --reference <فيديو محلي> --story <نص قصة> يقترح إعادة بناء قصة جديدة على نمط الفيديو المرجعي؛ ومع --snapshot يعيد قياس فيديوهات مجموعة التقييم الثابتة ويقارنها بالأساس — وأي تحليل يحفظ الاستجابتين الخام حرفيًا في runs/insights-<وقت>.json مع بصمة sha256 قبل حساب أي ملخص؛ ومع --dna تقرير Viral DNA منظّم (نوع الهوك وقوته + بنية اللقطات + الإيقاع بالوسيط والتباين + المنحنى العاطفي من نص القصة + نقاط ضعف مقاسة)؛ ومع --dna --audio-profile <ملف wav> يُلحق ملف أداء الصوت (منحنى الطاقة + الصمت + العبارات المؤكَّدة) بالتقرير
  مثال: `python3 studio.py analyze --dna --video ~/workspace/videos/najjar-full.mp4 --hook "الهوك"`
- `queue` — إدارة ملف الطابور: add لإضافة قصة جديدة بسطر واحد، وimport لاستيراد قصة طويلة مقسَّمة لأجزاء، وvalidate للتحقق من بنية الطابور (قراءة فقط)، وpublish-status وpublish-summary وpending لحالات النشر على المنصات (pending بلا --platform = كل المنصات)
  مثال: `python3 studio.py queue validate`
- `queue list` — عرض قصص الطابور في الانتظار (قراءة فقط) — أول 10 افتراضيًا وأولها معلَّم «التالي» مع حالة كل منصة، و--limit N لعدد آخر و--limit 0 للكل؛ بلا ملف بعد يرشدك لإنشائه بأول قصة عبر queue add، والمسار الافتراضي runs/queue.md إن فرغ الإعداد
  مثال: `python3 studio.py queue list --limit 0`
- `queue add` — إضافة قصة جديدة إلى ملف الطابور بسطر واحد (ينشئ الملف ومجلداته عند أول قصة إن غاب)
  مثال: `python3 studio.py queue add --title "قصة جديدة" --text-file story.txt --parts 1`
- `queue import` — استيراد قصة طويلة من ملف نصي — تقسيم لأجزاء 50–60 ثانية سردًا مع مواعيد مقترحة (9:00/20:30 بالتناوب)
  مثال: `python3 studio.py queue import --file story.txt --title "قصة طويلة" --start 2026-11-23`
- `queue validate` — تحقق بنية الطابور (قراءة فقط): سطور انتظار سليمة، بلا أرقام أو عناوين مكررة، بلا مواعيد Unix مكررة، وبلا ملفات mp4 مفقودة مشار إليها — طابور معطوب يوقف daily وbatch قبل أي تخطيط؛ ويُفحص تلقائيًا ضمن doctor
  مثال: `python3 studio.py queue validate`
- `queue publish-status` — تحديث حالة نشر قصة لمنصة واحدة: --number/--platform facebook|youtube|tiktok|instagram/--status pending|published|failed|skipped (يُحفظ في <طابور>.publish.json)
  مثال: `python3 studio.py queue publish-status --number 30 --platform youtube --status published`
- `queue publish-summary` — ملخص حالات النشر لكل منصة في الطابور (معلق/منشور/فاشل/متخطى) — قراءة فقط
  مثال: `python3 studio.py queue publish-summary`
- `queue pending` — عرض القصص المعلقة النشر على منصة واحدة --platform — قراءة فقط
  مثال: `python3 studio.py queue pending --platform youtube`
- `client-run` — تنفيذ طلب فيديو عميل واحد من صفحة «طلب فيديو»
  مثال: `python3 studio.py client-run --order QS-123456`
- `process-queue` — تنفيذ كل طلبات العملاء الجديدة دفعة واحدة
  مثال: `python3 studio.py process-queue`
- `orders` — طلبات العملاء: list لعرض الطلبات (اختياريًا بحالة معينة)، وconfirm لتأكيد دفع طلب بعد التحقق من التحويل يدويًا، وtrial لحالة التجربة المجانية لعميل (تاريخ أول طلب وكم يومًا بقي من أول 30 يومًا)
  مثال: `python3 studio.py orders list`
- `orders confirm` — تأكيد دفع طلب عميل بعد التحقق من التحويل يدويًا — الطلب بعد أول 30 يومًا من أول طلب لنفس العميل (برقم الواتساب) لا يُنتَج إلا بعدها؛ وطلبات أول 30 يومًا تجربة مجانية بلا حد لعدد الطلبات
  مثال: `python3 studio.py orders confirm QS-123456`
- `orders list` — عرض طلبات العملاء — اختياريًا بحالة معينة (مثال awaiting_payment لقائمة انتظار الدفع)
  مثال: `python3 studio.py orders list --status awaiting_payment`
- `orders trial` — حالة التجربة المجانية لعميل: تاريخ أول طلب وكم يومًا مجانيًا بقي له من أول 30 يومًا (بلا حد لعدد الطلبات)
  مثال: `python3 studio.py orders trial 01000000000`
- `ideas` — مولّد أفكار قصص بأسلوب الصفحة (هوك صادم + عبرة + سؤال ختام) مع منع تكرار أي عنوان في الطابور — --add يضيف الفكرة للطابور
  مثال: `python3 studio.py ideas --count 5`
- `daily` — أمر اليوم الواحد: إنتاج + فحص + مصغرة + نشر المنصتين + نص أول تعليق — افتراضيًا وضع تجريبي، والتنفيذ فقط مع --execute؛ ومسار Veo يطبع خطة المشاهد ويحفظها ويتوقف للموافقة (أو --auto-approve)، والكرون يمضي داخل السقف بلا توقف؛ وعند التنفيذ الفعلي يُخصم إنفاق Veo تلقائيًا من الرصيد المسجَّل بعد الموافقة على الخطة أو عند نشر فيديو Veo جاهز (لا خصم في التجريبي)؛ ومع --backend openreel التجميع عبر الوضع التلقائي لـOpenReel، ومع --grade PRESET تدرج لوني؛ الكابشن يبدأ بالعنوان/العبرة وأول تعليق بالعبرة بلا صيغة «اكتب 1 أو 2» المحذوفة نهائيًا 2026-12-17 وبلا بوابة متابعة، والموعد بلا --slot حسب وقت اليوم، وتنبيه سقف Veo Lite 50/يوم وقدم الرصيد في الخطة الصباحية؛ وهوك وكابشن اليوم عبر studio-ai عند --execute (سياق قناة + كاش + حد جودة --ai-min-score افتراضيه 65 + fallback يدوي آمن عند فشل النموذج، والهوك على المصغرة) — التجريبي بلا إنفاق نموذج إلا بـ--ai للمعاينة، و--no-ai يوقفهما؛ وفي التجريبي تُطبع بعد الخطة عيّنة المشهد الأول (الكابشن الأول + أول جملة سرد + مدة المقطع + سرعة atempo) — بلا أي إنفاق
  مثال: `python3 studio.py daily --slot evening --dry-run`
- `schedule` — مراقبة منشور مجدول ونشر أول تعليق عليه (العبرة + سؤال محيّر + موعد الجزء التالي) فور نشره — الوضع الوحيد حاليًا هو --watch؛ افتراضيًا وضع تجريبي يطبع الخطة والنص بلا قراءة وبلا تعليق، والتنفيذ فقط مع --execute
  مثال: `python3 studio.py schedule --watch --post-id <POST_ID> --story anza --moral "الظلم مهما طال ليله، الحق بيظهر." --question "لو كنت مكانه، كنت عملت إيه؟"`
- `batch` — دفعة جماعية — المسار الحالي للدفعات: إنتاج القصص التالية من الطابور في تشغيل واحد (كل فيديو: إنتاج + فحص + مصغرة + تسجيل)؛ مسار Veo يفحص الرصيد ≥120 أولًا ويحترم سقف Veo — الوضع التجريبي افتراضي يطبع الخطة، والتنفيذ الحقيقي فقط مع --execute؛ وعند التنفيذ الفعلي يُخصم إنفاق Veo تلقائيًا من الرصيد المسجَّل (لا خصم في التجريبي)؛ أما `run-queue` فمسار إرثي للتوافق فقط؛ وفي التجريبي تُطبع بعد الخطة عيّنة المشهد الأول للقصة الجاهزة الأولى (الكابشن الأول + أول جملة سرد + مدة المقطع + سرعة atempo) — بلا أي إنفاق؛ ومع --from-json <ملف> تُبنى الخطة من ملف JSON بدل الطابور؛ ومع --no-spend محاكاة كاملة بلا أي إنفاق (تقدير رصيد + فحص كفاية + ما سيُعاد استخدامه)؛ والمنتجات غير المتغيرة تُعاد من الكاش بلا إعادة ريندر وبلا خصم رصيد (تعطيله بـ --no-cache)؛ وكل مهمة تُسجَّل في سجل المهام الدائم (أمر jobs)
  مثال: `python3 studio.py batch --count 3 --source openmontage --execute`
- `scene-plan` — خطة مشاهد Veo Lite لقصة من الطابور قبل إنفاق أي رصيد: 5 موجهات × 8 ثوانٍ × 10 وحدات = 50 كريدت (سقف اليوم المعتمد)، مع فحص السقف والرصيد ورفض التجاوز برسالة عربية؛ ومع --template <قالب> --hero <بطل> --situation <موقف> --moral <عبرة> تُبنى الموجهات من قالب قصة جاهز (ظلم أقارب/بر والدين/أمانة) عند غياب نص الطابور
  مثال: `python3 studio.py scene-plan --story 4`
- `tiktok-auth` — إعداد نشر TikTok: يطبع الخطوات اليدوية الدقيقة (تطبيق مطوّر + موافقة Content Posting API) ويحفظ أي توكن يُعطى في ملف 600
  مثال: `python3 studio.py tiktok-auth`
- `instagram-auth` — إعداد نشر Instagram: يطبع الخطوات اليدوية الدقيقة (حساب Business/Creator مربوط بصفحة فيسبوك + Graph API) ويحفظ أي توكن يُعطى في ملف 600
  مثال: `python3 studio.py instagram-auth`
- `tiktok-bundle` — بناء حزمة رفع TikTok لمهمة متصفح: كابشن عربي + وسوم الترند + خطوات الرفع — بلا نشر من هنا
  مثال: `python3 studio.py tiktok-bundle --video ~/workspace/videos/out.mp4 --title "العنوان" --dry-run`
- `tiktok-long` — دمج فيديوهين في النسخة الطويلة اليومية لـTikTok (65–110 ث) + حزمة رفع — جزآ قصة واحدة («القصة كاملة»)، و--dry-run يفحص المدخلين ويطبع مجموع المدتين بلا دمج
  مثال: `python3 studio.py tiktok-long --video-a part1.mp4 --video-b part2.mp4 --title "القصة كاملة" --dry-run`
- `tiktok-status` — حالة إعداد TikTok: الحساب المضبوط وطريقة الرفع (مهمة متصفح) وربط API
  مثال: `python3 studio.py tiktok-status`
- `ab` — اختبار A/B: هوكان ومصغرتان لفيديو واحد + سجل الزوج — فيسبوك ويوتيوب بلا A/B أصلي، فالأداة تولّد النسخ وتتتبع المقارنة؛ ومع --cost-per-video N يسجّل تقدير تكلفة وحدات Veo لكل بديل؛ ومع --variants N (افتراضي 3) يولّد N نسخة هوك مرتبة بدرجة DNA مع الفائز (الأعلى درجة)؛ وكل نسخة تطبع تقدير تكلفتها (وحدات Veo + وقت ريندر + $0) مع --engine fast/lite (بعد تقاعد Fast في 5 ديسمبر استخدم lite) وفحص كفاية الرصيد المسجَّل؛ ومع --eval-set يقترح هوكات بديلة لفيديوهات مجموعة التقييم الثابتة (بذرة 20261122) ويقارنها بدرجات الأساس
  مثال: `python3 studio.py ab --video ~/workspace/videos/out.mp4 --hook-a "الهوك الأول" --hook-b "الهوك الثاني" --cost-per-video 120`
- `ab-results` — قارن مشاهدات نسختي اختبار A/B بعد نشرهما (فيسبوك + يوتيوب)
  مثال: `python3 studio.py ab-results`
- `update` — جلب آخر إصدار من GitHub وتطبيق الملفات المتغيرة فقط، مع نسخة احتياطية أولًا — config.yaml والأسرار والطابور وبيانات العملاء لا تُمسّ أبدًا
  مثال: `python3 studio.py update --dry-run`
- `restore` — استرجاع الإعداد والطابور وطلبات العملاء من نسخة backup (ملف zip) — بنسخة أمان تلقائية من الحالة الحالية وتأكيد قبل الكتابة؛ والأسرار (توكن يوتيوب/client_secrets) لا تُستعاد أبدًا؛ ومع --file يُسترجع ملف «قبل التحديث» للتراجع من تحديث فاسد
  مثال: `python3 studio.py restore --backup backups/backup-20261122-084541.zip --dry-run`
- `backup` — نسخة احتياطية zip: الإعداد + الطابور + طلبات العملاء + سجلات التشغيل — مع احتفاظ بآخر 7 نسخ فقط (الأقدم تُحذف تلقائيًا)، وكرون يومي تلقائي للنسخ يُبلَّغ فقط عند الفشل
  مثال: `python3 studio.py backup --keep 7`
- `preview` — صفحة معاينة HTML لفيديو قبل النشر (إطارات 25/50/75% + مستوى الصوت + فحص الجودة + الكابشن + أول تعليق)
  مثال: `python3 studio.py preview --video ~/workspace/videos/out.mp4 --caption "..."`
- `logs` — آخر التشغيلات من runs/ ونتائجها بالعربي (نُشر/فشل/ولماذا) — اليوم افتراضيًا، و--all لكل الأيام
  مثال: `python3 studio.py logs`
- `jobs` — سجل المهام الدائم (runs/jobs.jsonl): jobs list يعرض المهام (الأحدث أولًا، مع تصفية --status/--story/--date/--kind/--limit) وjobs show <id> يعرض مهمة واحدة — المهام من دفعات ومسار التشغيل
  مثال: `python3 studio.py jobs list`
- `jobs list` — اعرض المهام (الأحدث أولًا)
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py jobs list`
- `jobs show` — اعرض مهمة واحدة بمعرّفها
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py jobs show`
- `reframe` — إعادة تأطير مقطع أفقي إلى عمودي 720×1280 (قصّ ذكي بلا تشويه): --video/--out و--focus-x 0.0–1.0 (يسار–يمين) و--safety-margin بالبكسلات — الفيديو العمودي يمر بلا إعادة ترميز
  مثال: `python3 studio.py reframe --video clip.mp4 --out clip-v.mp4`
- `shorts-cut` — تقطيع فيديو طويل إلى شورتات عمودية 60–100 ثانية (للفيديو الأسبوعي): --video/--out/--count و--phrases <ملف ASS> لتحسين الاختيار؛ والكابشنات المولّدة ملفات ASS منفصلة أسفل الشاشة فقط
  مثال: `python3 studio.py shorts-cut --video long.mp4 --count 3`
- `balance` — توقع رصيد Veo بالأيام: كم يوم يكفي + تاريخ النفاد + توصية — من الرصيد المسجَّل في الإعداد وليس حيًا من API — ويُعرض عمر الرقم دائمًا بجانب القيمة، ورصيد أقدم من 24 ساعة يُحذَّر منه، وعمر مجهول (بلا updated_at) أو أقدم من 7 أيام يُحذَّر منه صراحةً؛ ومع --record N --video NAME تسجيل إنفاق فعلي بعد توليد Flow (يسجَّل معه وقت التحديث)، و--history عرض السجل؛ ومع --cap N سقف إنفاق لكل توليد Veo (0 يلغي السقف) — أي توليد متوقع فوقه يُرفض تلقائيًا؛ ومع --set N ضبط الرصيد المسجَّل مع ختم وقت التحديث بتوقيت القاهرة الآن
  مثال: `python3 studio.py balance --cap 200`
- `approval` — مستويات الموافقة وحارس المراجعة: approval show يعرض المستوى والوضع والمنح، وapproval set يضبط المستوى (ask/edits/auto/full/custom) أو الوضع (normal/read-and-draft)، وapproval guidance إرشاد مراجعة لكل دور (≤2400 حرف، لا يمنح وصولًا)، وapproval breaker قاطع الرفض المتكرر (status/reset/deny — المقطوع يوقف الموافقة التلقائية)، وapproval parked صندوق الأسئلة غير المراقبة (list/resolve)
  مثال: `python3 studio.py approval breaker status`
- `approval show` — اعرض مستوى الموافقة والوضع والمنح
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py approval show`
- `approval set` — اضبط مستوى الموافقة أو الوضع
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py approval set`
- `approval guidance` — إرشاد مراجعة لكل دور: عرض، أو ضبط بـ--role و--text (≤2400 حرف، لا يمنح وصولًا)
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py approval guidance`
- `approval breaker` — قاطع الرفض المتكرر: status|reset|deny
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py approval breaker`
- `approval parked` — صندوق الأسئلة غير المراقبة: list|resolve
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py approval parked`
- `approval parked list` — اعرض الأسئلة المركونة
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py approval parked list`
- `approval parked resolve` — حلّ سؤالًا مركونًا
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py approval parked resolve`
- `team` — ملف الفريق الإعلاني: team apply يطبع الخطة ثم يطبّق ملف team.yaml (مع --dry-run للخطة فقط)، وteam check يفحص هل سيتغيّر شيء (خروج 6 إن نعم)، وteam export يصدّر الحالة المحفوظة للفريق
  مثال: `python3 studio.py team export`
- `team apply` — اطبع الخطة ثم طبّق ملف فريق
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py team apply`
- `team check` — هل سيتغيّر شيء عند التطبيق؟ (خروج 6 إن نعم)
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py team check`
- `team export` — صدّر الحالة المحفوظة للفريق
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py team export`
- `routines` — سجل مواعيد الروتينات: routines ledger يعرض سطور السجل بحالة وسبب مفهومين، وroutines missed يلخّص المواعيد الفائتة بلغة بسيطة («لا شيء» إن لم يفت موعد)
  مثال: `python3 studio.py routines ledger`
- `routines ledger` — اعرض سطور سجل الوقوعات
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py routines ledger`
- `routines missed` — لخّص الوقوعات الفائتة
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py routines missed`
- `check-back` — متابعة مؤجلة لمرة واحدة: check-back add يضيف متابعة معلَّقة (مع --run-id و--worker و--in-minutes)، وlist يسردها، وcancel يلغيها
  مثال: `python3 studio.py check-back list`
- `check-back add` — أضف check-back معلَّقًا
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py check-back add`
- `check-back list` — اسرد check-backs
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py check-back list`
- `check-back cancel` — ألغِ check-back معلَّقًا
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py check-back cancel`
- `usage` — حدود الاستخدام: usage caps show يعرض الحدود والمجاميع الجارية، وusage caps set يضبط حدًا أو أكثر (0 يمسح الحد)
  مثال: `python3 studio.py usage caps show`
- `usage caps` — حدود الاستخدام: عرض أو ضبط
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py usage caps`
- `usage caps show` — اعرض الحدود والمجاميع الجارية
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py usage caps show`
- `usage caps set` — اضبط حدًا أو أكثر (0 يمسح الحد)
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py usage caps set`
- `models` — محركات النماذج: models list يسرد المحركات المسجلة، وmodels health يعرض صحة كل محرك
  مثال: `python3 studio.py models health`
- `models list` — اسرد المحركات المسجلة
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py models list`
- `models health` — اعرض صحة كل محرك
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py models health`
- `round-pack` — حزم الجولات: round-pack export يصدّر حزمة جولة إلى ملف .md واحد، وimport يستوردها بعد مراجعتها، وreview يراجع حزمة بلا كتابة
  مثال: `python3 studio.py round-pack review --pack pack.md`
- `round-pack export` — صدّر حزمة جولة إلى ملف .md واحد
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py round-pack export`
- `round-pack import` — استورد حزمة بعد مراجعتها
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py round-pack import`
- `round-pack review` — راجع حزمة بلا كتابة
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py round-pack review`
- `handoffs` — تسليمات المنسّق: handoffs list يسرد التسليمات وحالاتها
  مثال: `python3 studio.py handoffs list`
- `handoffs list` — اسرد التسليمات وحالاتها
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py handoffs list`
- `keys` — المفاتيح — كتابة فقط: keys set يحفظ مفتاحًا بعد اختبار واحد (من ملف عبر --token-file، وأبدًا --token)، وtest يختبر مفتاحًا بلا حفظه، وrotate يدوّر مفتاحًا محفوظًا، وlist يسرد الأسماء والوجود فقط
  مثال: `python3 studio.py keys list`
- `keys set` — احفظ مفتاحًا بعد اختبار واحد
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py keys set`
- `keys test` — اختبر مفتاحًا بلا حفظه
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py keys test`
- `keys rotate` — دوّر مفتاحًا محفوظًا
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py keys rotate`
- `keys list` — اسرد المفاتيح (أسماء ووجود فقط)
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py keys list`
- `sentinel` — فاحص صحة يقرأ فقط: يقرأ مجلد البيانات ويكتب القضايا في مجلد إخراج منفصل (يرفض الكتابة داخل البيانات أو git) — فحص واحد مع --once، وملخص JSON مع --json
  مثال: `python3 studio.py sentinel --once`
- `control` — سطح تحكم محدود: أفعال قراءة (status/list/show/health...) بلا هدف، وأفعال تعديل (publish/stop/pause/approve...) ترفض بلا --target صريح
  مثال: `python3 studio.py control status`
- `inspect` — قراءات محدودة: inspect jobs يسرد مهام سجل التشغيل (مع تصفية --status و--limit)، وinspect runs يسرد مجلدات التشغيل في runs/
  مثال: `python3 studio.py inspect jobs`
- `inspect jobs` — اسرد مهام سجل التشغيل
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py inspect jobs`
- `inspect runs` — اسرد مجلدات التشغيل في runs/
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py inspect runs`
- `read-log` — اقرأ آخر مدخلات سجل التشغيل (الافتراضي runs/studio.log، وأقصى 200 مدخل)
  مثال: `python3 studio.py read-log --limit 50`
- `search-log` — ابحث في سجل التشغيل عن عبارة (أقصى 100 مطابقة)
  مثال: `python3 studio.py search-log --query "فشل"`
- `send-work` — سجّل تسليمًا جديدًا (عنوان + نوع run/batch/assemble/schedule + مصدر)
  مثال: `python3 studio.py send-work --title "تشغيل يومي" --kind run`
- `wait-job` — انتظر مهمة حتى تنتهي (مهلة افتراضية 60 ثانية وفاصل استطلاع ثانيتان)
  مثال: `python3 studio.py wait-job --job-id <JOB_ID>`
- `interrupt-job` — قاطع مهمة وشجرتها
  مثال: `python3 studio.py interrupt-job --job-id <JOB_ID>`
- `switch-model` — تحقق من محرك نموذج قبل التبديل إليه
  مثال: `python3 studio.py switch-model --model gemini`
- `wait` — انتظر مهمة مع أحداثها (مثل wait-job مع عرض الأحداث حتى 200)
  مثال: `python3 studio.py wait --job-id <JOB_ID>`
- `events` — اقرأ أحداث مهمة (أقصى 200 حدث)
  مثال: `python3 studio.py events --job-id <JOB_ID>`
- `brief` — الموجز اليومي: brief وحده = brief show يعرض حالة الموجز، وbrief dismiss يرفض صفًا منه (للمالك فقط)
  مثال: `python3 studio.py brief show`
- `brief show` — اعرض حالة الموجز
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py brief show`
- `brief dismiss` — ارفض صفًا من الموجز (للمالك فقط)
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py brief dismiss`
- `workers` — إيقاف العمال: workers pause/resume/stop لعامل واحد (--worker) أو لكل العمال (--all)
  مثال: `python3 studio.py workers pause --all`
- `workers pause` — عامل: pause
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py workers pause`
- `workers resume` — عامل: resume
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py workers resume`
- `workers stop` — عامل: stop
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py workers stop`
- `export` — صدّر حزمة تشخيصية لمهمة إلى مجلد (مع --force للسماح بمجلد غير فارغ — يحذف فقط ما في manifest)
  مثال: `python3 studio.py export --job <JOB_ID> --out diagnostics/`
- `features` — مفاتيح المزايا: features list يسرد المفاتيح المعروفة وقيمها، وfeatures set يضبط مفتاحًا واحدًا (دمج لا استبدال)
  مثال: `python3 studio.py features list`
- `features list` — اسرد المفاتيح المعروفة وقيمها
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py features list`
- `features set` — اضبط مفتاحًا واحدًا (دمج لا استبدال)
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py features set`
- `triage` — فرز تعليقات/رسائل الصفحة: triage inbox يفرز عناصر من ملف JSON أو نص واحد
  مثال: `python3 studio.py triage inbox --text "تعليق جديد على الفيديو"`
- `triage inbox` — افرز عناصر بريد/تعليقات
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py triage inbox`
- `recipe` — وصفات خطوات متكررة: recipe save يحفظ وصفة جديدة (خطوات بصيغة «الاسم: الأمر...»)، وrun ينفّذها بالترتيب بلا نموذج (مع --dry-run للسرد فقط)، وlist يسرد المحفوظ
  مثال: `python3 studio.py recipe list`
- `recipe save` — احفظ وصفة جديدة
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py recipe save`
- `recipe run` — نفّذ وصفة بالترتيب بلا نموذج
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py recipe run`
- `recipe list` — اسرد الوصفات المحفوظة
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py recipe list`
- `webhook` — مستقبل webhooks (مطفأ افتراضيًا): webhook serve يشغّله على 127.0.0.1:8800، وwebhook token يصدر رمزًا يُعرض مرة واحدة
  مثال: `python3 studio.py webhook token`
- `webhook serve` — شغّل المستقبل على 127.0.0.1:8800
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py webhook serve`
- `webhook token` — أصدر رمزًا (يُعرض مرة واحدة)
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py webhook token`
- `setup` — إعداد أول تشغيل (مرة واحدة): يسجّل تاريخ أول تشغيل؛ وإعادة التشغيل ترجع التقرير نفسه بلا أي كتابة
  مثال: `python3 studio.py setup`
- `router` — موجّه النماذج (القديم): router test اختبار توجيه واحد يرجع النموذج الافتراضي — أما الموجّه الحالي الكامل فهو model-router (توليد + ميزانيات + مراجعة ثانية + bakeoff)
  مثال: `python3 studio.py router test --task "كتابة قصة"`
- `router test` — اختبار توجيه واحد (يرجع الافتراضي)
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py router test`
- `schema` — صدّر مخطط كل الأوامر JSON من المحلل الحي (الأوامر والأعلام ورموز الخروج) — مصدر الحقيقة الذي تُولَّد منه SKILL.md وتُفحص به التغطية
  مثال: `python3 studio.py schema`
- `registry` — سجل الإضافات: registry list يسرد الخلفيات والمزودين والقوالب، وinfo يعرض إدخال إضافة واحدة، وhealth يفحص صحتها
  مثال: `python3 studio.py registry list`
- `registry list` — اسرد الإضافات (كل الأصناف أو صنف واحد)
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py registry list`
- `registry info` — اعرض إدخال إضافة واحدة
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py registry info`
- `registry health` — افحص صحة إضافة (أو كل الإضافات)
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py registry health`
- `publish-meta` — ولّد بيانات نشر قصة (عنوان + وصف + وسوم) — مع --part/--parts لأجزاء القصة
  مثال: `python3 studio.py publish-meta --story "قصة النجار الأمين"`
- `templates` — قوالب القصص: templates list يسردها، وshow يعرض قالبًا واحدًا، وoutline يبني مخطط مشاهد من قالب (عنوان + بطل + موقف)
  مثال: `python3 studio.py templates list`
- `templates list` — اسرد قوالب القصص
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py templates list`
- `templates show` — اعرض قالبًا واحدًا
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py templates show`
- `templates outline` — ابنِ مخطط مشاهد من قالب
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py templates outline`
- `skillgen` — ولّد مرجع أوامر SKILL.md من المخطط الحي (skillgen --write) أو افحص انحرافه بلا كتابة (skillgen --check — خروج 1 عند انحراف)
  مثال: `python3 studio.py skillgen --check`
- `groups` — مجموعات الأوامر الثماني (فيديو/صوت/نشر/نمو/ذكاء/موثوقية/فريق/ميتا) تغطي الأوامر الـ212 كلها — groups list يسردها وأوامرها الحاضرة في المخطط، وgroups show يعرض أوامر مجموعة واحدة (اكتشاف عبر المخطط)، والأوامر التجريبية معلَّمة «(تجريبي)» في العرض وفي JSON
  مثال: `python3 studio.py groups list`
- `groups list` — اسرد المجموعات الثماني وأوامرها الحاضرة في المخطط
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py groups list`
- `groups show` — اعرض أوامر مجموعة واحدة
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py groups show`
- `contract` — عقد اختبار مكشوف: مخطط + مجموعة تقييم + انحراف توثيق + doctor — بلا المجموعة الكاملة (مهلة فحص doctor الافتراضية 120 ثانية)
  مثال: `python3 studio.py contract`
- `capabilities` — ملف القدرات: حدود التشغيل الهشّة وحالتها — capabilities list يسرد كل القدرات، وshow يعرض قدرة واحدة، وcheck يتحقق أن أوامر القدرات موجودة في المخطط
  مثال: `python3 studio.py capabilities list`
- `capabilities list` — اسرد كل القدرات
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py capabilities list`
- `capabilities show` — اعرض قدرة واحدة
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py capabilities show`
- `capabilities check` — تحقق أن أوامر القدرات موجودة في المخطط
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py capabilities check`
- `clip-rank` — رتّب مرشحات خط قص بمُقيّم المقاطع (هوك/اكتفاء ذاتي/ذروة قيمة) من نوافذ ومشاهد وعبارات موقَّتة JSON — مع --top لأعلى N مقاطع و--compare لعرض الدرجة القديمة مقابل الجديدة
  مثال: `python3 studio.py clip-rank --video long.mp4 --windows windows.json --top 3`
- `round-state` — ملف حالة جولة: round-state init ينشئ ملف حالة جديدة، وupdate يحدّث مهمة واحدة (مسار الكتابة الوحيد)، وshow يعرض الحالة والمهام، وresume يطبع بقية DAG (المهام غير المنجزة بملفاتها واعتمادياتها)
  مثال: `python3 studio.py round-state show`
- `round-state init` — أنشئ ملف حالة جولة جديدة
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py round-state init`
- `round-state update` — حدّث مهمة واحدة (مسار الكتابة الوحيد)
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py round-state update`
- `round-state show` — اعرض حالة الجولة ومهامها
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py round-state show`
- `round-state resume` — اطبع بقية DAG: المهام غير المنجزة بملفاتها واعتمادياتها
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py round-state resume`
- `caption-templates` — عاين قوالب الكابشن لكل منصة (فيسبوك/يوتيوب/TikTok) من عنوان ونص كابشن وعبرة — أو منصة واحدة مع --platform
  مثال: `python3 studio.py caption-templates --title "الهوك" --caption "نص المقطع"`
- `publish-guard` — حارس النشر: publish-guard check يفحص أصلًا قبل النشر، وverify يتحقق بعد النشر بإعادة قراءة المنشور، وwatch يراقب مواعيد النشر وينبّه على الفشل الجديد، وmatrix مصفوفة تغطية (أصل × منصة/فحص) وفجوات لم يُصَل إليها
  مثال: `python3 studio.py publish-guard watch`
- `publish-guard check` — افحص أصلًا قبل النشر
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py publish-guard check`
- `publish-guard verify` — تحقق بعد النشر بإعادة قراءة المنشور
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py publish-guard verify`
- `publish-guard watch` — راقب مواعيد النشر ونبّه على الفشل الجديد
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py publish-guard watch`
- `publish-guard matrix` — مصفوفة تغطية (أصل × منصة/فحص) وفجوات لم يُصَل إليها
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py publish-guard matrix`
- `release-guard` — حارس الإصدار: مسح الملفات المشحونة بحثًا عن هوية الباني وبيانات الإصدار (مع --identity لهوية إضافية و--aapt2 لفحص إصدار APK)
  مثال: `python3 studio.py release-guard lib/`
- `workflow-check` — تحقق ذاتي من ملفات سير عمل GitHub Actions (الافتراضي: .github/workflows/*)
  مثال: `python3 studio.py workflow-check`
- `dep-audit` — تدقيق تبعيات بايثون مقابل requirements.txt (الملف الافتراضي requirements.txt)
  مثال: `python3 studio.py dep-audit`
- `apk-audit` — فحص APK ساكن قبل التسليم بلا شبكة وبلا تنفيذ: كشف توقيع Android Debug، الصلاحيات الخطرة وREQUEST_INSTALL_PACKAGES، المكونات المصدّرة، debuggable/allowBackup/النص الصريح، ومعماريات المكتبات الأصلية — خروج 1 عند حرج، و--strict يجعل التحذيرات تُسقط الفحص، و--json وثيقة واحدة
  مثال: `python3 studio.py apk-audit app.apk --strict`
- `token-pool` — مخطط الرصيد اليومي الموحّد: catalog كتالوج مهام وتكاليفها، وpools مجمّعات مجانية ومحلية وVeo بسقف المستخدم، وplan خطة يوم TASK=N هل تدخل في المجاني مع اقتراح بديل محلي قبل أي إنفاق — تخطيط قراءة فقط بلا تنفيذ ولا شراء
  مثال: `python3 studio.py token-pool plan story=3 video-clip=5`
- `relay-kit` — عدة ترحيل آمن بأنماط مسح agx من الصفر (الأداة مرفوضة: كوكيز جوجل ومضاعفة حصة): token-mint/token-verify توكنات HMAC قصيرة العمر مقيدة النطاق readonly/write وCIDR وقابلة للإلغاء والمفتاح الرئيسي ممنوع في الروابط، وorigin-check حارس أصل ضد CSRF، وpoll-plan خطة استطلاع مرحّلة بتراجع أسي بلا حرق حصة الرئيسي، وtask-state بوابة موافقة مهام لا تمر إلا بتأكيد بشري، وconfig-merge دمج mcpServers آمن بمعاينة وundo، وcode-block وtranslate بين بروتوكولات OpenAI/Anthropic/Gemini — السر من QISAS_RELAY_SECRET فقط
  مثال: `python3 studio.py relay-kit poll-plan --minutes 30`
- `arabic-text` — محرك النص العربي: تطبيع وعزل BiDi واقتطاع آمن وفحص RTL — --normalize للطبع بعد التطبيع، و--isolate لعزل المقاطع اللاتينية، و--truncate للاقتطاع على حدود الغرافيم (افتراضي 100 حرف)، و--check لفحص قواعد RTL
  مثال: `python3 studio.py arabic-text --check "قصة النجار الأمين"`
- `phoneme-coverage` — تغطية الفونيمات لنص التسجيل: يقيس تغطية أصوات العربية (34 فونيمًا) قبل التسجيل — too_short/zero_shot/trainable/excellent
  مثال: `python3 studio.py phoneme-coverage --text "كان يا ما كان"`
- `tts-serve` — خادم TTS محلي (Piper) متوافق مع OpenAI على loopback فقط — POST /v1/audio/speech (بلا مصادقة بالتصميم: 127.0.0.1 فقط)
  مثال: `python3 studio.py tts-serve --port 8123`
- `tts-mcp` — خادم MCP محلي (stdio) لأداة speak بصوت Piper — يعيد مسار ملف WAV ومدته
  مثال: `python3 studio.py tts-mcp`
- `model-router` — موجّه النماذج (الحالي): model-router generate يولّد نصًا عبر generate() — وعند رفض النموذج معلمة temperature صراحةً يعيد المحاولة مرة عند المزود نفسه بلا المعلمة ويتعلمها (تخفيض معلمات؛ التعطيل QISAS_NO_PARAM_DOWNGRADE=1، ولا إعادة عند 429) — وbudget مخطط الميزانية قبل التنفيذ، وusage ملخص استخدام اليوم لكل مزود، وreview يراجع فصلًا بمزود ثانٍ في جولة واحدة، وbakeoff يقارن مهمة بطبقة تحقق وبدونها بحكم أعمى
  مثال: `python3 studio.py model-router usage`
- `model-router generate` — ولّد نصًا عبر generate()
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py model-router generate`
- `model-router budget` — مخطط الميزانية قبل التنفيذ
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py model-router budget`
- `model-router usage` — ملخص استخدام اليوم لكل مزود
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py model-router usage`
- `model-router review` — راجع فصلًا بمزود ثانٍ في جولة واحدة
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py model-router review`
- `model-router bakeoff` — قارن مهمة بطبقة تحقق وبدونها بحكم أعمى
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py model-router bakeoff`
- `studio-ai` — نموذج مساعد الاستوديو: studio-ai ask ينفّذ مهمة (story قصة/hook هوك/caption كابشن/novel رواية/analytics تحليل أرقام/code كود) بتوجيه gemini-lite أساسيًا وnemotron بديلًا مجانيًا عند فشل موثّق فقط (عند 429 توقف بلا تبديل مزود)، و--private للمحلي وحده بلا رجوع سحابي، و--uncensored-local لمهمة مشروعة رفضتها السحابة عبر محلي مزال الرفض ببوابة heretic --lawful-personal-use (شخصي مشروع فقط، بلا تنزيل تلقائي)؛ وask يقبل --no-context لتعطيل حقن السياق المحفوظ و--cache لكاش النتائج (لا للخاص/مزال الرفض) و--min-score N حد جودة يعيد المحاولة مرة دونه و--template ID مع --template-var k=v متكررًا؛ وcompare يقارن مزودين (--providers a,b) بالمقياس الحتمي ويعلن الفائز ودرجته، وbatch ينفّذ برومبتات ملف (أسطر أو JSON) بعدّادات ناجح/فاشل، وquota حصة اليوم وحدودها وتحذيرها، وdecisions آخر قرارات التوجيه (--limit)، وcontext يعرض السياق المحفوظ و--set k=v يحفظه؛ وtasks/route خطط بلا إرسال، وusage سجل الاستخدام المحلي، وscore تقييم مخرجات 0–100، وheretic-plan إعداد config، وrefusal-check تحقق زوال الرفض؛ و--json العالمي قبل الأمر وثيقة واحدة لكل فرع
  مثال: `python3 studio.py studio-ai ask --task hook --prompt "هوك لقصة نجار أمين"`
- `studio-ai tasks` — ملفات مهام المساعد وسلاسل توجيهها
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py studio-ai tasks`
- `studio-ai route` — خطة توجيه مهمة بلا إرسال (فحص جاف)
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py studio-ai route`
- `studio-ai ask` — نفّذ مهمة: توجيه + بديل عند الفشل + سجل + تقييم
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py studio-ai ask`
- `studio-ai usage` — ملخص سجل استخدام المساعد المحلي
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py studio-ai usage`
- `studio-ai score` — قيّم مخرجات بمقياس داخلي 0–100
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py studio-ai score`
- `studio-ai heretic-plan` — خطة إزالة رفض محلي: بوابة + إعداد config + تحقق (بلا تنزيل)
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py studio-ai heretic-plan`
- `studio-ai refusal-check` — تحقق زوال الرفض على عينة ردود موسومة JSON
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py studio-ai refusal-check`
- `studio-ai compare` — مقارنة مزودين فأكثر على البرومبت نفسه بالمقياس الحتمي وإعلان الفائز ودرجته
  مثال: `python3 studio.py studio-ai compare --task hook --prompt "..."`
- `studio-ai batch` — تنفيذ برومبتات كثيرة لمهمة واحدة من ملف (سطر لكل برومبت أو JSON) بعدّادات ناجح/فاشل
  مثال: `python3 studio.py studio-ai batch --task hook --file prompts.txt`
- `studio-ai quota` — حصة اليوم: عدّ الاستخدام والحدود والتحذير إن اقترب النفاد
  مثال: `python3 studio.py studio-ai quota`
- `studio-ai decisions` — آخر قرارات التوجيه المسجلة
  مثال: `python3 studio.py studio-ai decisions --limit 10`
- `studio-ai context` — سياق الاستوديو المحفوظ: عرض افتراضيًا، و--set k=v للحفظ
  مثال: `python3 studio.py studio-ai context`
- `stock-dashboard` — لوحة مخزون المحتوى: مخزون الروايات والفيديوهات والمقالات + تاريخ نفاد + تنبيه دون 7 أيام — ومع --providers قسم المزودين (استخدام النماذج + بطاقات الصحة)
  مثال: `python3 studio.py stock-dashboard --providers`
- `comment-triage` — فرز التعليقات: جلب + تصنيف + ملف مراجعة صباحي — من منشور فيسبوك (--post-id) أو فيديو يوتيوب (--video-id)
  مثال: `python3 studio.py comment-triage --post-id 123`
- `trend-radar` — رادار ترندات يوتيوب + أفكار قصص (بحث واحد لكل تشغيل) — ومع --ideas قائمة القصص فقط، ومع --top-n عدد المرشحين
  مثال: `python3 studio.py trend-radar --ideas`
- `caption-qc` — بوابة بنية الكابشن: فحص خط زمني لملف ASS/SRT (تغطية/فجوات/ذيل/عبارات صفرية) قبل الحرق — فشلها يحجب، و--disable تعطيل معلن، و--quarantine يحجر المرفوض؛ وتعمل تلقائيًا داخل check وpublish عند وجود ملف شقيق
  مثال: `python3 studio.py caption-qc --file caps.ass --duration 55`
- `notify-outbox` — صندوق صادر الإشعارات: list للمعلقة وdead للميتة وretry لتسليم المستحق بإعادة تصاعدية وenqueue لإضافة — إشعار فشل تسليمه لا يضيع
  مثال: `python3 studio.py notify-outbox retry`
- `notify-outbox list` — الإشعارات المعلقة
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py notify-outbox list`
- `notify-outbox dead` — الرسائل الميتة للمراجعة
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py notify-outbox dead`
- `notify-outbox retry` — سلّم المستحق الآن
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py notify-outbox retry`
- `notify-outbox enqueue` — أضف إشعارًا للصندوق
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py notify-outbox enqueue`
- `quote-video` — فيديو اقتباس صامت 1080×1920 (6–8 ثوانٍ، بلا صوت) فوق رسمة قصة، برقم الاقتباس من البنك
  مثال: `python3 studio.py quote-video --quote 5 --illustration story.jpg --out quote-05.mp4`
- `trend-watch` — مراقبة ترند/منافسين: قصص رائجة جديدة من قائمة فيديوهات عامة، بفلتر كلمات مقتبسة وإزالة تكرار مقابل الطابور — لاستلهام قصص أصلية، بلا تنزيل
  مثال: `python3 studio.py trend-watch --videos-file trends.json --queue-file queue.md --keywords "قصة حقيقية"`
- `yt-research` — بحث يوتيوب نظيف: questions تعدين أسئلة الجمهور من تعليقات تملكها، transcript هضم نص SRT/VTT بالتوقيت، quota دفتر حصص، وsearch/channel/video/comments عبر YouTube Data API الرسمية بمفتاحك YOUTUBE_API_KEY (بحث ضاربة بسرعة المشاهدات، بيانات قناة وأحدث فيديوهاتها مع --outliers، أهم تعليقات مع --questions) — بلا وسيط جمع ولا حساب عند طرف ثالث
  مثال: `python3 studio.py yt-research search --query "قصص وعبر" --max 10`
- `perf-memory` — ذاكرة أداء ذاتية ومحاكاة نشر: simulate لسيناريوهات فيسبوك/يوتيوب/تيك توك (نجاح/رفض/كابتشا/حد نص/جلسة منتهية/غير مؤكد) بمنع نشر مزدوج وبلا ادعاء نجاح كاذب، وfeed لتغذية يومية تلقائية من يوتيوب الرسمي (بالمفتاح المحفوظ، ضمن سقف حصة الاستوديو ودفترها) ومنشورات فيسبوك قراءة فقط (مدة غير متاحة تُسجَّل None ولا تُخترع) بلا تكرار نفس القياس في اليوم، وrecord/list لسجل أداء كل فيديو (هوك/مدة/موعد/مشاهدات/احتفاظ/مصدر)، وsuggest لاقتراحات هوك ومدة بعينة كافية مع حجمها، وschedule لاقتراح مواعيد من شرائح الساعة — المواعيد الحالية تبقى بلا دليل واضح
  مثال: `python3 studio.py perf-memory simulate --scenario captcha --rerun`
- `perf-memory simulate` — محاكاة نشر بسيناريو
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py perf-memory simulate`
- `perf-memory feed` — تغذية تلقائية: أحدث فيديوهات يوتيوب الرسمية + منشورات فيسبوك، بلا تكرار يومي وضمن سقف الحصة
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py perf-memory feed`
- `perf-memory record` — تسجيل أداء من JSON
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py perf-memory record`
- `perf-memory list` — عرض سجلات الأداء
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py perf-memory list`
- `perf-memory suggest` — اقتراحات هوك/مدة
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py perf-memory suggest`
- `perf-memory schedule` — اقتراح مواعيد نشر
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py perf-memory schedule`
- `metrics-board` — لوحة أرقام موحدة: show يوتيوب حيًا بالمفتاح الرسمي + فيسبوك قراءة فقط عبر facebook-cli + تيك توك من أحدث سجل تحليل يومي في تقرير عربي واحد، pre-upload تحليل قناتك (metrics.youtube_channel في config.yaml؛ بلا إعداد «غير مضبوط») قبل الرفع (أحدث فيديو ومعدل مشاهدات/يوم وشواذ بمضاعف الوسيط) بدفتر حصة وسقف استوديو يومي 1000 وحدة (قناة=3، بحث=100) لا يوقف النشر عند أي فشل، quota حالة حصة اليوم، وalert تنبيه تراجع أسبوعي (مقارنة مشاهدات فيسبوك ووسيط يوتيوب بلقطة قبل ~7 أيام من سجل خارج المستودع، حد افتراضي -30%، وبلا أساس «لا أساس للمقارنة») يظهر أيضًا داخل show — غير المتاح يُسمّى بسببه بلا أرقام مخترعة
  مثال: `python3 studio.py metrics-board pre-upload`
- `board` — لوحة مهام بالأدلة: add/list/show/comment/transition/claim/status/attach/artifacts/read-artifact/watchdog — قراءات مضغوطة بمؤشرات صريحة، انتقال للمراجعة بأدلة منشورة معنونة بالمحتوى بإصدارات لا تُستبدل، وتنسيق هادئ لا يوقظ القائد إلا لحاجب أو مراجعة
  مثال: `python3 studio.py board list --state doing`
- `run-policy` — سياسات تشغيل غير مراقب: attendance فصل الموافقة عن الإجابة بقاعدة ثابتة مسجلة، exit-code عقد مستقر، retry تصنيف عابر/دائم بانتظار متصاعد، trust-check جذور موثوقة، url-check قائمة سماح مضيفين دقيقة، spill حد نتيجة أداة مع سكب الكامل، autonomy سلّم استقلالية مكتسبة، turn-summary
  مثال: `python3 studio.py run-policy attendance --kind approval --attendance auto`
- `governance` — حوكمة وكلاء محلية: policy-check منح أدوات لكل بوت/دور/شخص/فريق الأشد يفوز، access-request/list/decide طلبات وصول بقرار بشري وانتهاء، spend-report إنفاق لكل بُعد بحدود يوم/أسبوع/شهر، audit-export تصدير تدقيق CEF للـSIEM بأسرار محجوبة، retention-plan خطة حذف جافة، ai-label/verify وسم شفافية محتوى مولّد بالذكاء، skill-proposals اقتراح مهارات من نجاح متكرر باعتماد بشري
  مثال: `python3 studio.py governance policy-check --file rules.json --tool publish --subjects bot=ناشر,role=محرر`
- `boundary` — سياسة حدود بسياق كامل: check قرار forbid قبل permit فشل مغلق مع قاعدة الرفض مسماة، what-if محاكاة قواعد مرشحة على حالات قبل اعتمادها، endpoint-check فحص نقطة نهاية وكيل (خاص مرفوض إلا بقائمة سماح دقيقة وعنوان اعتماد سحابة مرفوض دائمًا)، classify تصنيف أداة والمجهولة كتابة
  مثال: `python3 studio.py boundary check --file rules.json --context tool=publish,initiator=routine`
- `routine-guard` — حارس روتينات مجدولة: add/list/record/enable/disable — أرضية فاصل 15 دقيقة وسقف 20 روتينًا مفعّلًا و10 إخفاقات متتالية تطفئ الروتين حتى إعادة تفعيل بشرية
  مثال: `python3 studio.py routine-guard add --name daily-check --interval 60`
- `checkin-plan` — مخطط مقاطعات/متابعات (قراءة فقط): عناصر معلقة JSON بعنوان وإلحاح 0-3 وموعد نهائي اختياري وتوصية، فيحسم كل عنصر إلى مقاطعة الآن أو تجميع في ملخص أو موجز صباحي — ساعات الهدوء تحجب المقاطعة إلا لحرج وشيك الموعد، وميزانية المقاطعات اليومية ترحّل الفائض إلى الملخص، وكل بطاقة تحمل توصية جاهزة لقرار سريع وسبب القرار وموعد التسليم
  مثال: `python3 studio.py checkin-plan --file pending.json --budget 3`
- `credit-ledger` — دفتر رصيد ترويجي/استخدام بحالة JSON محلية: grant منح أسبوعي بسقف عمر 24 ساعة ينتهي بلا ترحيل، وspend يستهلك الرصيد قبل حد الخطة (وإن لم يكفِ المجموع رُفض كله بلا خصم جزئي)، وreport الرصيد المتبقي وموعد الانتهاء والمنح التالي وإجماليات المنح والصرف والانتهاء
  مثال: `python3 studio.py credit-ledger spend --amount 20 --plan-remaining 100`
- `goal-loop` — حلقة هدف بمعايير قبول رقمية (أنماط DevEco Plan+Build/Goal من الصفر): init خطة بمعايير اسم:عامل:قيمة وقواعد إيقاف (أقصى محاولات/ركود بلا تحسّن/موعد نهائي)، وapprove اعتماد بشري يربط بصمة المعايير فلا محاولة قبله وتعديل معيار بعده يُبطل الاعتماد، وattempt قيم مقاسة بمصدرها الإلزامي فيحسب لكل معيار تحقق/فجوة/تقدم من خط الأساس ومعيار بلا قياس لا يُحسب محققًا، وverdict حكم محسوب محقق/متوقف/جارٍ مع الفعل التالي، وreopen بشري بسبب مكتوب وحده بعد الإيقاف — حالة JSON محلية بلا شبكة
  مثال: `python3 studio.py goal-loop init --title "ألف مشترك" --criterion "مشتركون:>=:1000" --baseline مشتركون=65`
- `research-kit` — عدّة بحث قصص: init خطة متوازية بهدف وأسئلة فرعية واستعلامات قصيرة وحدود مصادر/جلب وفحص خصوصية قبل مغادرة الاستعلام، وadd-source/add-claim سجل مصادر واقتباسات، وverify تحقق ادعاءات محسوب بمطابقة عربية (مؤكد بمصدرين مستقلين/مصدر واحد/متنازع)، وsocial-plan خطة بحث اجتماعي قراءة فقط بنطاق ضيق تعلن حاجة اشتراك/مفتاح ولا تنفّذ ولا تكشط
  مثال: `python3 studio.py research-kit init --objective "قصة حقيقية" --subquestion "متى؟|تاريخ الحدث"`
- `reach-kit` — عدّة وصول مصادر (أنماط Agent Reach من الصفر، قراءة فقط وبلا كوكيز/جلسات): channels لقنوات قراءة بترتيب خلفيات معلنة المصادقة (علنية/رسمية فقط وقنوات الكوكيز مرفوضة دائمًا)، وdoctor لمسبار محلي حقيقي لكل خلفية بلا شبكة يختار أول خلفية سليمة ويطبع وصفة إصلاح عربية للمعطوبة، وroute لتصنيف رابط إلى قناته وخطة قراءة مرتبة مع رفض روابط منصات الكوكيز بسبب صريح وبديل علني/رسمي، وinstall-plan لخطة تثبيت آمنة dry-run لا تنفّذ ولا تنزّل ولا تلمس حسابًا
  مثال: `python3 studio.py reach-kit doctor`
- `html-frame` — تكوين فيديو تصريحي قابل للبحث الزمني (أنماط HyperFrames من الصفر، قراءة فقط وبلا محرك خارجي): init لمواصفة JSON لشورت عربي 720×1280 بنص أسفل/وسط فقط وRTL، وvalidate لفحص الحتمية وقابلية البحث، وpreview لمعاينة حالة العناصر عند أي زمن، وrender-plan لخطة رندر محلية dry-run (التنفيذ يبقى melt/Concat)، وcomponents/add لمكوّنات أصلية قابلة للإضافة، وfidelity لفحص مطابقة مرجع، وcatalog/frame-tokens/style-sample/kinetic/timeline-edit/audio-mix/media-plan/lint/inspect/slideshow/port/reverse/share من مستودع HyperFrames الكامل، وdoctor/scaffold/render/batch/jobs/incremental/probe/contact-sheet أنماط تشغيله الخارجي من الصفر محليًا (رندر Pillow→FFmpeg حتمي بكاش بصمة وبريسيتات، بلا تشغيل كودهم ولا Node/Chrome)، وأنماط كودهم core/engine/producer/cli/player من الصفر: variables/compile متغيرات معلنة ومجمّع إطاري وbundle/seek/session/encode/config/job/distributed/render-chunk/assemble/calibrate/audio-measure/normalize-audio/diagnostic/lint-findings/compositions/benchmark/info/player/transition/golden/registry-add — كلها محلية بلا نسخ ولا تشغيل كودهم
  مثال: `python3 studio.py html-frame init --title "قصة اليوم" --duration 55`
- `visual-plan` — خطة بصرية وبواباتها قبل الرندر (أنماط explainer-video وbanana3-25d-parallax وGPT-code-video-skills من الصفر، قراءة فقط بلا تنفيذ خارجي ولا توليد مدفوع): explainer لقطات مربوطة بسطور السرد بتناسب الكلمات واستعارة بصرية لكل سطر (خريطة/خط زمني/مقياس/عداد/مقارنة) وخطّاف أول 3 ثوانٍ وبذرة مشهد مسجلة حتمية، وreadcheck بوابة قراءة هندسية (مناطق أمان ومنع نص أعلى وتداخل نصوص وحد خط وكثافة حروف)، وparallax خطة طبقات عمق بمخاطر وعلاجها وكاميرا متعددة المستويات وهامش أمان محسوب ضد الحواف الفارغة، وrecompose فحص إعادة تركيب طبقات مقابل الأصل بـSSIM/MAE بعتبات قبول/رفض، وref-probe مسبار ملف محلي نملكه فقط (--owned) يخرج مواصفة بنيوية تغذّي html-frame fidelity، وskill-gate تصنيف أمان ساكن لمهارة خارجية (ترخيص/شبكة/كوكيز/دفع/تنفيذ) قبل أي تجربة — عتبة LUFS موجودة في audio_qc فلا تكرار، وlicenses/interrupts/counter/lower-thirds/scene-spec/qc-plan/face-camera/easing/series-bible من مهارات الفيديو العشر، وbeat-map قص على الإيقاع بحماية الهوك وdub-plan دبلجة ببوابة حقوق وimage-studio وfx-catalog وkeyframe-timeline وaudio-chain وexport-presets وstudio-map من أنماط Fouda Studio من الصفر
  مثال: `python3 studio.py visual-plan explainer --text "لماذا خبأ المال؟|سافر إلى مدينة بعيدة|وبعد سنة عاد"`
- `remake-kit` — عدّة إعادة صنع أصلية (أنماط Popost من الصفر بلا تشغيله ولا شبكة ولا مفاتيح ولا خدمات مستضافة): structure بنية مرجع كإيقاع زمني فقط (خطّاف/تمهيد/تصعيد/ذروة/ختام) بلا نسخ محتوى، وcarousel شرائح خطّاف/متن/دعوة بنص أسفل الصورة ومناطق أمان، وproject مشروع JSON قابل للتحرير بأصول نملكها فقط، وexport-plan خطة تصدير صور/MP4 محلية، وgate بوابة حقوق ترفض المنسوخ وغير المرخّص
  مثال: `python3 studio.py remake-kit carousel --text "لماذا خبأ المال؟|عاد بعد سنة|العبرة: الأمانة تنجي"`
- `take-kit` — عدّة لقطات وحزمة تسليم أصلية (أنماط youtube-ai-video-editing-system من الصفر بلا تثبيته ولا PowerShell ولا شبكة ولا تعرّف كلام خارجي): session خطة جلسة تعليق من نصنا بتقدير زمن القراءة وتقسيم عبارات، وcandidate خطة قصّ مرشحة من لقطات مقيّمة بهوامش مصدر محفوظة في مقترح منفصل لا يمس النشطة والإنسان يعتمد، وdrift تقدير إزاحة وانحراف مزامنة كاميرا/صوت من نقطتي ارتكاز، وhandoff حزمة تسليم للمونتاج بفحص الملفات الناقصة، وreview مراجعة حواف (صمت الموجة ليس دليل انتهاء كلمة)
  مثال: `python3 studio.py take-kit session --text "في قرية صغيرة|عاش رجل فقير"`
- `pipeline-kit` — عدّة خط إنتاج فيديو أصلية (أنماط منشور مصنع فيديوهات من الصفر بلا خدمة جدولة خارجية ولا حسابات): plan خطة مراحل خمس بأدواتنا المجانية وبوابة هوك، وqueue طابور جدولة محلي بمواعيدنا الثابتة بالأرقام يرفض النشر المزدوج والمواعيد الخارجة، وreview مراجعة أداء مقابل خط أساس بقرار تطوير واحد، وgate بوابة جاهزية قبل النشر (هوك ≤7 كلمات/≤2ث، مدة، نص أسفل الصورة فقط، غياب المعضلة المحذوفة)
  مثال: `python3 studio.py pipeline-kit plan --topic "قصة اليوم"`
- `defense-kit` — عدّة دفاع أصلية (أنماط منشور نموذج اختراق مفتوح من الصفر ودفاعيًا فقط بلا أدوات هجومية): audit تدقيق حساب بدرجة ونواقص، وincident فرز حادث بسؤال هل كان منك أولًا وخطوات إغلاق مرتبة، وbenchmark مقارنة نماذج لمهام مشروعة بتكلفة المهمة الناجحة، وgate بوابة اعتماد أداة خارجية ترفض الكوكيز والتكلفة المجهولة
  مثال: `python3 studio.py defense-kit audit --account "قصص وعبر"`
- `foss-kit` — عدّة اكتشاف برامج مفتوحة المصدر أصلية (أنماط GetFoss من الصفر بلا نسخ ولا تثبيت عشوائي): entry بطاقة مشروع ودرجة اكتشاف وشارات أهلية إدراج، وgate بوابة اعتماد ترفض الترخيص الغامض والتحميل غير الرسمي وكوكيز الحسابات والتكلفة المجهولة، وfilter بحث كتالوج محلي بنظام وتصنيف وكلمة، وinstall أمر تثبيت حزمة آمن من مديرين معروفين يرفض تركيب الشل، وseo بيانات منظمة لصفحة مشروع، وshortlist أنماط خطنا المفيدة بحالة تبنيها، وsnapshot/refresh خطط لقطة بلا توكن وقت التشغيل وتحديث دوري بلا شبكة خفية
  مثال: `python3 studio.py foss-kit shortlist`
- `saas-kit` — عدّة SaaS أصلية (أنماط ريل بناء SaaS مجانًا من الصفر بلا وعود دخل ولا «اكتب link»): plan خطة MVP بمشكلة واحدة وجمهور واحد وقاعدة إيقاف، وstack طبقة مجانية بحدود صريحة لا «مجاني للأبد»، وvalidate بوابة تحقق تشترط 20 مهتمًا و20% عودة قبل بناء كامل، وlaunch قائمة إطلاق صادق برابط مباشر وسعر معلن، وpricing فرضية سعر من تكلفة فعلية تُختبر بدفع فعلي
  مثال: `python3 studio.py saas-kit validate --interested 20 --returned 4`
- `opencode-kit` — عدّة وكيل برمجة محلي أصلية (أنماط OpenCode من الصفر بلا مفاتيح مدفوعة ولا كوكيز): models النماذج المجانية المرصودة بلا حساب موسومة بتاريخ الرصد، وpick اختيار نموذج مجاني افتراضيًا والمدفوع بموافقة مبلغ صريحة فقط، وsession خطة جلسة وكيل بهدف ونطاق ملفات وتحقق قبل الإبلاغ، وgate بوابة أذونات ترفض الكوكيز والمفاتيح المدفوعة والموافقة التلقائية خارج مجلد معزول، وaudit فحص ساكن لسكربت تثبيت خارجي، وtask مواصفة مهمة بنتيجة واحدة قابلة للتحقق
  مثال: `python3 studio.py opencode-kit pick`
- `llmfit-kit` — عدّة ملاءمة النماذج المحلية للعتاد أصلية (أنماط llmfit من الصفر بلا تثبيت الأداة ولا تنزيل تلقائي): fit حكم ملاءمة مريح/ضيق/لا بأبعاد وبصمة ذاكرة من المعاملات والتكميم والسياق وسبب رفض صريح، وinfo بطاقة أساس الرقم وافتراضاته، وdoctor تقرير عتاد محلي (النقص يُسمّى لا يُخمَّن)، وdownload بوابة تنزيل تشترط ترخيصًا واضحًا ومساحة كافية وموافقة على الحجم قبل أي تنزيل
  مثال: `python3 studio.py llmfit-kit fit --ram 6 --params 1.5 --quant q4`
- `rscode-kit` — عدّة إعادة البناء الأصلية والقياس الصادق (أنماط RSCode من الصفر بلا تثبيت الأداة): saving نسبة توفير ذاكرة محسوبة من أساس ومرشح بنفس مقياس الذاكرة، وtelemetry تدقيق تتبع يرفض التتبع المفعّل افتراضيًا، وgate بوابة اعتماد محرر بديل (ترخيص واضح وبناء موقّع مستقر لا معاينة وسوق إضافات سليم وتجربة محلية أولًا)، وcost سجل تكلفة وكلاء بأسعار قائمة معلنة — تقدير لا فاتورة، وurls روابط حيل GitHub الست بتحذير خارجي، وdigest/diagram/docs/reverse/browse بدائل محلية من الصفر لgitingest/gitdiagram/deepwiki/gitreverse/github1s، وlinks تدقيق روابط رمزية بقراءة readlink فقط بلا اتباع هدف ولا عرض خارجي/سرّي، بلا أسرار ولا تشغيل خارجي
  مثال: `python3 studio.py rscode-kit saving --baseline 100 --candidate 54`
- `web-design-kit` — تدقيق تصميم/إمكانية وصول محلي مقاس: audit لHTML/CSS (تباين WCAG محسوب وRTL وخط/لمس وalt وviewport) بنتيجة 0-100 وإصلاح عربي، وcontrast لنسبة لونين، وextract لاستخراج بمحددات احتياطية من HTML جاهز مع احترام robots وشروط الموقع ورفض التخفي والكابتشا وتجاوز الحماية، وrobots لحكم السماح
  مثال: `python3 studio.py web-design-kit contrast --fg "#14532d" --bg "#ffffff"`
- `persona-video-kit` — ملف شخصية/خبير من مصادر علنية موثقة فقط: init بغرض character/expert_view/inspired ورفض انتحال أو تقليد صوت/أسلوب شخص حي بلا إذن مكتوب، وsource/claim/trait بمصادر ووسم حقيقة/رأي/استنتاج وحد صدق، وplan/shot خطة لقطات 50-60 ثانية باستمرارية مقفلة، وprompts برومبتات سداسية عمودية بوجه ظاهر وبلا نص داخل الصورة، وframe فحص فريمات وقائمة إعادة توليد
  مثال: `python3 studio.py persona-video-kit init --name "شخصية القصة"`
- `teach` — تعليم إجراء وتسليم تحكم: record خطوات مسودة لا تُعتمد إلا بـapprove بشري، show/list، handover-request/take/release/status عند جدار دخول، guard يرفض أفعال البوت أثناء قيادة الإنسان ولا يركنها
  مثال: `python3 studio.py teach record --name claim --steps 'اقرأ الإيصال;قارن بالسياسة'`
- `flow-graph` — رسم حالة تصريحي محلي: validate فحص تجميع (مدخل/أهداف/مخفّضات)، run تشغيل بخطوات فائقة وقنوات بمخفّضات دمج وحواف شرطية وتفريع send فوق قائمة، resume استئناف مقاطعة بشرية بقيمة، history نقاط حفظ الخيط، fork سفر زمني بتفرّع من خطوة — بلا شبكة وبلا تنفيذ أوامر
  مثال: `python3 studio.py flow-graph run --spec graph.json --thread t1 --input '{"items":[1,2]}'`
- `agent-ui` — أنماط واجهة وكيلة: events فحص تدفق أحداث وكيل-مستخدم وإعادة بناء الحالة، diff/apply دلتا حالة مشتركة، spec تحقق واجهة توليدية ضد كتالوج مكونات مسجلة فقط، context سياق قابل للقراءة بصلاحية زمنية، trajectories اقتراحات مهارات من مسارات ناجحة متكررة بأدلة لمراجعة بشرية، suggestions رقائق من الحالة والإجراءات المتاحة، protocol فحص تدفق AG-UI الرسمي (31 نوعًا بالمعرفات ونتائج success/interrupt/cancelled ونموذج معالجة المجهول/المشوّه)، patch دلتا RFC 6902 ذرية، run-input تحقق مدخل التشغيل، resume-check تغطية المقاطعات، capabilities إعلان قدرات، version تفاوض إصدار، usage محاسبة رموز، messages مصالحة لقطة رسائل، downgrade تخفيض بلا اختراع معنى، sse إطارات نقل
  مثال: `python3 studio.py agent-ui events --file run-events.jsonl`
- `mcp-kit` — أنماط MCP محلية: discover بيان اكتشاف server/discover بتلميحات أدوات (قراءة/تدمير/تكرار/عالم مفتوح)، resource-match قوالب موارد URI بمتغيرات، prompt قوالب بوسائط معلنة فقط، elicitation-check مخطط استنباط مقيد بلا أسرار أبدًا، paginate ترقيم بمؤشر معتم، structured-check محتوى مهيكل ضد مخطط خرج، list-diff فرق قوائم لإشعار list_changed
  مثال: `python3 studio.py mcp-kit discover`
- `settings` — مركز إعدادات مجمّع للعرض (ذكاء/فيديو/نشر/مسارات) — الأسرار محجوبة دائمًا؛ و--group لمجموعة واحدة
  مثال: `python3 studio.py settings --group "النشر والحسابات"`
- `transcode` — ترميز فيديو بسلسلة مسارات احتياطية libx264 ثم libx265 ثم mpeg4 مع سجل محاولات وتحقق ffprobe
  مثال: `python3 studio.py transcode --video in.mp4 --out out.mp4`
- `compress-output` — ضغط مخرجات أمر مطوّل (ملف أو stdin) إلى ملخص حتمي يبقي الفشل والعدّادات ويحذف ضجيج النجاح — و--command يفحص قائمة سماح القراءة/البناء/الاختبار، و--detail يعلن raw_needed إن حُذف التفصيل
  مثال: `python3 studio.py compress-output --file suite.log --command "python3 -m unittest"`
- `tools-compact` — اكتشاف أدوات مضغوط لاقتصاد السياق: list أسماء كل الأوامر، وdescribe تفصيل أمر واحد، وinstructions تعليمات الأوامر الأساسية فقط
  مثال: `python3 studio.py tools-compact describe doctor`
- `tools-compact list` — أسماء كل الأدوات بلا تفاصيل
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py tools-compact list`
- `tools-compact describe` — التفصيل الكامل لأداة واحدة
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py tools-compact describe`
- `tools-compact instructions` — تعليمات مضغوطة: الأوامر الأساسية فقط
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py tools-compact instructions`
- `context-store` — مخزن سياق محلي FTS5: index/batch فهرسة ملفات ومخرجات طويلة، وsearch يرجع مقتطفات محدودة بنسبة تقليل مقاسة، وsnapshot/resume حالة جلسة، وstats/doctor/purge — بلا شبكة وبلا تنفيذ كود وبلا خدمة مستضافة
  مثال: `python3 studio.py context-store index --file suite.log`
- `context-store index` — فهرسة ملف محلي أو stdin
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py context-store index`
- `context-store batch` — فهرسة عدة ملفات ثم بحث واحد
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py context-store batch`
- `context-store search` — بحث مقتطفات في المفهرس
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py context-store search`
- `context-store snapshot` — حفظ حالة جلسة JSON
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py context-store snapshot`
- `context-store resume` — استرجاع حالة جلسة محفوظة
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py context-store resume`
- `context-store stats` — أحجام المخزن
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py context-store stats`
- `context-store doctor` — فحص FTS5 وسلامة القاعدة
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py context-store doctor`
- `context-store purge` — حذف مفهرس صراحة
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py context-store purge`
- `puppet` — دمية ستيكمان ثنائية الأبعاد: poses الأوضاع الخمسة، وrender إطارات PNG عبرها مع beauty/identity/qa.json — QA الآلي للمراجعة البصرية فقط ولا يعني قبولًا
  مثال: `python3 studio.py puppet render --out-dir runs/puppet`
- `puppet poses` — الأوضاع الخمسة المؤلَّفة
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py puppet poses`
- `puppet render` — ريندر إطارات عبر الأوضاع الخمسة (QA للمراجعة البصرية فقط)
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py puppet render`
- `stage-gate` — بوابة إنتاج مرحلية بحالة محفوظة (runs/stage-gate.json): doctor ثم validate ثم preview ثم approve ثم render — تغيير العينة أو الإعدادات بعد الاعتماد يُبطل الموافقة ويرجع الحالة إلى preview
  مثال: `python3 studio.py stage-gate status`
- `stage-gate status` — الحالة الحالية والموافقة
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py stage-gate status`
- `stage-gate reset` — حذف الحالة والبدء من doctor
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py stage-gate reset`
- `stage-gate doctor` — مرحلة الاعتماديات: قاموس JSON اسم←قيمة
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py stage-gate doctor`
- `stage-gate validate` — مرحلة التحقق: قاموس JSON مدخلات (مسارات ملفات تُفحص وجودها)
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py stage-gate validate`
- `stage-gate preview` — تسجيل عينة أول ثوانٍ للمراجعة
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py stage-gate preview`
- `stage-gate approve` — اعتماد العينة المراجَعة بإعداداتها
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py stage-gate approve`
- `stage-gate render` — تحقق بوابة الإنتاج: لا مرور بلا موافقة صالحة (الريندر نفسه في assemble/run)
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py stage-gate render`
- `code-graph` — رسم الكود المعرفي: عقد وحواف من ast لجذر الشجرة (الناتج الافتراضي runs/code-graph.json)
  مثال: `python3 studio.py code-graph`
- `ops` — أدوات التشغيل: ops status يلخّص الجدول والمخزون والمعلّق، وops pending للقرارات المعلقة (سرد/إضافة/حلّ)، وops remind يذكّر قبل موعد بقائمة فحص المشاهد
  مثال: `python3 studio.py ops status`
- `ops status` — لخّص الجدول والمخزون والمعلّق
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py ops status`
- `ops pending` — القرارات المعلقة: سرد / إضافة / حلّ
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py ops pending`
- `ops pending add` — أضف قرارًا معلقًا
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py ops pending add`
- `ops pending resolve` — حلّ قرارًا معلقًا
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py ops pending resolve`
- `ops remind` — ذكّر قبل موعد بقائمة فحص المشاهد
  ⚠ يحتاج مراجعة عربية — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.
  مثال: `python3 studio.py ops remind`
<!-- END GENERATED COMMANDS (skillgen) -->

## القواعد الصارمة (لا تُخالَف أبدًا)

- **الراوي دائمًا عمر محسن** (قرار 2026-12-21 «خلي الصوت
  دائما عمر محسن») — تسجيله الأصلي المطابق للنص كما هو
  (بلا توليد/استنساخ/تعديل)؛ وبلا تسجيل مطابق لا بديل
  Piper ولا صوت آخر. حل عنق التسجيل (2026-12-21 «حل
  المشكلة»): جلسة واحدة مجمّعة لسكربتات مجمّدة مسبقًا
  (حزمة `recording-batch-*` بملقّن مرقّم)، رسالة واتساب
  صوتية لكل سكربت بأي صيغة هاتف تُحفظ بايتًا ببايت
  وتُطابَق آليًا بالتفريغ، والإنتاج ينشر من مخزون المسجّل
  الجاهز (`omar_voice.batch_status`) فلا ينتظر موعدٌ
  تسجيلَ يومه؛ تُطلب جلسة جديدة عند تغطية أقل من يومين.
  لا صوت نسائي أبدًا.
- **الكتابة على الشاشة أسفل الشاشة فقط** — كابشنات ASS متزامنة
  عبارة بعبارة مع السرد؛ لا نص أعلى الشاشة أبدًا. حافة الكابشن
  السفلى عند **85.16% من الارتفاع** (هامش سفلي 190px عند
  720×1280، معتمد 2026-12-18) بعيدًا عن واجهة المنصات.
- **بلا معضلة «اكتب 1 أو 2» أبدًا** — محذوفة نهائيًا من كل
  المنصات (2026-12-17، صفر إجابة مقاس، بوابة fail-closed)؛ أول
  تعليق سؤال مفتوح خاص بالقصة بعد العبرة.
- **الحركة: صور ثابتة افتراضيًا + Seedance** — `--motion still`
  هو الافتراضي؛ Ken Burns/البارالاكس/التحريك المحلي ممنوع في
  الخط اليومي (`kenburns` و`clips` خياران صريحان فقط). حركة
  Seedance معتمدة في اليومي (2026-12-18) داخل الكريدت المجاني
  المشروع فقط (~120/يوم، مقطع 6ث = 30، حد 4/يوم) مع رجوع
  تلقائي للصور الثابتة عند النفاد/الفشل/غياب المقطع.
- **مدة الفيديو 50–60 ثانية** — قصة من جزء أو جزأين، 7 مقاطع
  × 8 ثوانٍ في مسار Veo.
- **الهوك جملة واحدة صادمة** تخفي النهاية، ولا يبدأ برقم أبدًا.
- **عنوان الهوك مكتوب كبيرًا أول 3 ثوانٍ** (منذ v0.1.58 — أمر
  `hook-title`): نص الهوك نفسه من السكريبت (بلا اختراع نص) في
  النطاق الأوسط من الإطار فقط — أبدًا في الثلث العلوي (حيث «لا
  نص أعلى الشاشة أبدًا») وأبدًا متداخلًا مع الكابشنات أسفل
  الصورة؛ وسطرين كحد أقصى × 19 حرفًا للسطر (فالهوك الطويل
  يُختصر لجوهره قبل حرقه).
- **صورة المشهد الأول = لحظة الصدمة/السؤال نفسها** (جولة
  يوتيوب للربح 2026-11-30 — §7: أول ثانيتين أكبر رافعة):
  أول صورة في كل شورت هي لحظة الصدمة أو السؤال الذي يفتح
  به الهوك، لا مشهد تأسيسي هادئ — فالمشاهد الصامت يرى
  الصدمة قبل أن يسمعها.
- **بعد تجميع أي شورت وقبل الرفع**: احرق عنوان الهوك بـ
  `studio.py hook-title` ثم دعوة الاشتراك بـ
  `studio.py subscribe-cta` (آخر 3 ثوانٍ، في النطاق الأوسط
  فقط) — فالتجميع وحده لا يحرق العنوان ولا الدعوة في مسار
  Concat اليومي.
- **العبرة واضحة** في نهاية القصة، والختام سؤال محيّر يفتح النقاش.
- **الدعوة لطيفة دائمًا**: «الجزء الثاني بكرة 8:30 مساءً — اعمل
  متابعة عشان يوصلك أول ما ينزل» — ولا تجعل الجزء الثاني
  مشروطًا بمتابعة أو تعليق أبدًا.
- **سطر ثابت في كل وصف نشر**: «عندك قصة حصلتلك؟ ابعتها في
  رسائل الصفحة وهنحكيها باسمك أو بدون اسم.»
- **الهاشتاغات الثابتة**: #قصص_وعبر #قصص_واقعية #قصص_مؤثرة #حكايات.
- لا صور اقتباس داخل الفيديو — بطاقات الاقتباس صور مستقلة فقط.
- لا تذكر منصات منافسة ولا روابط خارجية في نص القصة.
- المصدر الوحيد لقواعد الأسلوب: `lib/prompts/story_system.md`.

## حدود ما لا يفعله الوكيل

- **لا نشر حي بلا تأكيد صريح من المستخدم** — اعرض دائمًا
  `--dry-run` أولًا، وانشر فقط بعد موافقته على العنوان
  والكابشن والموعد.
- **لا توليد Veo بلا رصيد كافٍ** — افحص `balance` و`scene-plan`
  أولًا؛ ورفض السقف أو الرصيد يعني التوقف قبل أي إنفاق، لا
  تجاوزه.
- لا يخترع أرقام أداء ولا ينشر فيديو فشل فحص الجودة (`check`).
- لا يمسّ `config.yaml` ولا الأسرار ولا الطابور إلا بالأوامر
  المخصصة لذلك.

## الخطوات: من جملة واحدة إلى فيديو منشور

### 0. افحص البيئة (مرة في بداية الجلسة)

```bash
python3 studio.py doctor
python3 studio.py llm-status
```

`doctor` يجب أن يكون أخضر (**40 فحصًا**)؛ و`llm-status` يعرض
سلسلة الذكاء الحالية (OmniRoute ثم Gemini) وأي مزود في تهدئة.

### 1. اكتب القصة — أو اختر قالب بنية جاهزًا

القصة نص قصير: هوك صادم من جملة واحدة، بطل بسيط أمام موقف
صعب، تصعيد، انقلاب/مفاجأة في النهاية، عبرة واضحة، سؤال ختامي.

إن لم تكن لديك قصة جاهزة، استخدم أحد قوالب `lib/story_templates.py`
الثلاثة (محاور مثبتة النجاح عند الصفحة):

| القالب | المحور |
|---|---|
| `relatives_injustice` | ظلم الأقارب والحماة |
| `parents` | برّ/عقوق الوالدين |
| `honesty_charity` | أمانة/صدقة |

```python
from lib import story_templates
outline = story_templates.build_scene_outline(
    "relatives_injustice", "عائشة الأرملة", "عائشة الأرملة",
    "ظلمتها حماتها وطردتها من بيتها")
text = story_templates.render_story_text(outline)
```

أو ولّد أفكارًا جديدة بأسلوب الصفحة (مع منع تكرار أي عنوان
في الطابور):

```bash
python3 studio.py ideas --count 5
python3 studio.py ideas --count 5 --theme "ظلم الحماة"
```

### 2. أضف القصة إلى الطابور

```bash
python3 studio.py queue add --title "عائشة الأرملة" --text-file story.txt --parts 2
python3 studio.py queue validate
```

`--parts 2` لقصة من جزأين (الجزء الثاني بكرة 8:30 مساءً).
تحقق من الطابور قبل المتابعة — طابور معطوب يوقف `daily` و`batch`.

### 3. ولّد الهوك والعنوان والكابشن

```bash
python3 studio.py script --story anza --allow-fallback
```

`--story` هنا اسم القصة (slug) كما في الأمثلة المدمجة.
يولّد الهوك والعنوان والكابشن عبر سلسلة LLM الحالية
(ddgw ثم Groq ثم Gemini) مع بديل محلي عند الفشل، ويطبع
أيضًا وصف النشر والهاشتاغات (`lib/script_meta.py`).

### 4. خطط مشاهد Veo قبل أي إنفاق (مسار Veo فقط)

```bash
python3 studio.py balance
python3 studio.py scene-plan --story 4 --clips 5
```

- `balance`: الرصيد المسجَّل (ليس حيًا) + تاريخ التجديد.
- `scene-plan`: خطة مكتوبة (6 موجهات × 8 ثوانٍ × 20 وحدة
  = 120 وحدة) مع فحص السقف والرصيد — تُطبع وتُحفظ في
  `runs/` قبل أي إنفاق، ورفضها يوقف التوليد.
- عند غياب نص القصة، تُؤخذ الموجهات من قالب بنية القصة
  (برمجيًا عبر `lib.scene_plan.build_scene_plan_from_template`)
  بدل موجِّهات المسودة.

### 5. أنتج الفيديو

المسار الكامل بأمر واحد (بعد التأكد من الرصيد في الخطوة 4):

```bash
python3 studio.py run --story anza --project anza-part1 --out ~/workspace/videos/out.mp4
```

أو جرّب أولًا بلا مفاتيح وبلا رصيد:

```bash
python3 studio.py run --demo
```

أو خطوة بخطوة (تجهيز أصول مشروع OpenMontage ثم التجميع):

```bash
python3 studio.py produce --project anza-part1
python3 studio.py assemble --run <RUN_ID> --out ~/workspace/videos/out.mp4
```

`assemble` يقبل `--backend concat|headless|mlt|openreel`
(الافتراضي Concat) و`--grade warm|vivid|cinematic` للتدرج
اللوني، و`--no-watermark` لإلغاء الشعار. و`--no-title` (منذ
v0.1.62) يتخطى حرق عنوان الهوك على Concat — والبيان يكتب عنوانًا
فارغًا فيسمح `hook-title` لاحقًا. معرّف التشغيل
(`RUN_ID`) هو مجلد التشغيل في `runs/` الذي أنشأه `produce`.

للدفعات (قصص متتابعة من الطابور — تجريبي افتراضيًا):

```bash
python3 studio.py batch --count 3 --source openmontage
python3 studio.py batch --count 3 --source openmontage --execute
```

ولليوم الواحد (إنتاج + فحص + مصغرة + نشر — تجريبي افتراضيًا):

```bash
python3 studio.py daily --slot evening --dry-run
python3 studio.py daily --slot evening --execute
```

### 6. افحص الجودة والمصغرة قبل النشر

```bash
python3 studio.py check --video ~/workspace/videos/out.mp4
python3 studio.py thumbnail --video ~/workspace/videos/out.mp4 --hook "الهوك الصادم"
python3 studio.py manifest --video ~/workspace/videos/out.mp4 --title "عائشة الأرملة"
```

- `check`: فحص الجودة (المدة والصمت والصوت والمقاس) — فيديو
  فاشل لا يُنشر.
- `thumbnail`: مصغرة 720×1280 بنص الهوك أعلى الصورة.
- `manifest`: بيان مصدر الفيديو — فيديو جديد بلا بيان
  يُرفَض نشره إلا بتجاوز صريح (`--allow-missing-manifest`).

إن ظهر خلل صوتي، أصلحه قبل النشر:

```bash
python3 studio.py fix-audio --video ~/workspace/videos/out.mp4 --out ~/workspace/videos/fixed.mp4
```

### 7. ولّد عنوان النشر ووسومه، ثم انشر (بعد التأكيد)

عنوان النشر ووسومه ووصفه القصير تُولَّد من مكتبة بايثون
`lib/publish_meta.py` (نفس سلسلة LLM في الخطوة 3، مع بديل
محلي صارم بلا شبكة: عنوان «اسم القصة | الجزء X من Y» +
«قصة حقيقية» + الوسوم الثابتة) — **لا يوجد أمر CLI لهذا
بعد**، فتُمرَّر القيم يدويًا لأمر النشر:

```python
from lib import publish_meta
meta = publish_meta.generate_publish_meta(
    {"title": "عائشة الأرملة", "text": "نص القصة",
     "hook": "الهوك الصادم"}, part=1, parts=2)
args = publish_meta.format_for_publish(meta)  # title/caption/tags
```

ثم اعرض الحمولة الدقيقة أولًا (بلا نشر):

```bash
python3 studio.py publish --video ~/workspace/videos/out.mp4 --title "عائشة الأرملة | الجزء 1 من 2" --caption "الوصف القصير" --tags "قصص وعبر,قصص واقعية,قصص مؤثرة,حكايات" --dry-run
```

وبعد موافقة المستخدم الصريحة على العنوان والكابشن والموعد،
انشر (أو جدوِل على موعدي الصفحة 09:00 و19:00 بتوقيت القاهرة):

```bash
python3 studio.py publish --video ~/workspace/videos/out.mp4 --title "عائشة الأرملة | الجزء 1 من 2" --caption "الوصف القصير" --schedule "2026-11-23 19:00"
```

- `--platforms facebook,youtube` هو الافتراضي؛ و`--platforms
  tiktok,instagram` متاح لكن مساراه غير مختبَرين حيًا بعد.
- `--preflight` يفحص مسار يوتيوب فقط (التوكن + جلسة رفع)
  بلا نشر.
- فحص امتثال الكابشن مسبق افتراضيًا — أي بوابة متابعة
  ترفض النشر كله قبل أي فحص فيديو.

### 8. بعد النشر: أول تعليق وتحليل الأداء

```bash
python3 studio.py schedule --watch --post-id <POST_ID> --story anza --slot evening --moral "العبرة: ..." --question "لو كنت مكانه، كنت عملت إيه؟" --execute
python3 studio.py analyze --dna --video ~/workspace/videos/out.mp4 --hook "الهوك الصادم"
```

- `schedule --watch`: ينشر أول تعليق (العبرة + سؤال مفتوح خاص
  بالقصة — بلا صيغة معضلة «اكتب 1 أو 2» المحذوفة — + موعد
  الجزء التالي بالدعوة اللطيفة) فور نشر المنشور المجدول.
- `analyze --dna`: تحليل DNA الفيروسي للفيديو المنشور
  بأرقام حقيقية (فيسبوك + يوتيوب) — وحسّن الفيديو التالي
  على ما نقص فيه قبل إنتاجه.

## مثال كامل: من جملة واحدة إلى فيديو

المستخدم: «عايز فيديو عن أرملة ظلمتها حماتها».

```bash
python3 studio.py doctor
python3 studio.py ideas --count 5 --theme "ظلم الحماة"
# اكتب القصة (أو من قالب relatives_injustice) في story.txt
python3 studio.py queue add --title "عائشة الأرملة" --text-file story.txt --parts 2
python3 studio.py script --story anza --allow-fallback
python3 studio.py balance
python3 studio.py scene-plan --story 4 --clips 5
python3 studio.py run --story anza --project anza-part1 --out ~/workspace/videos/aisha-part1.mp4
python3 studio.py check --video ~/workspace/videos/aisha-part1.mp4
python3 studio.py thumbnail --video ~/workspace/videos/aisha-part1.mp4 --hook "الهوك الصادم"
python3 studio.py publish --video ~/workspace/videos/aisha-part1.mp4 --title "عائشة الأرملة | الجزء 1 من 2" --caption "الوصف القصير" --schedule "2026-11-23 19:00" --dry-run
# بعد موافقة المستخدم: نفس الأمر بلا --dry-run
```

## أوامر مساعدة (لا تدخل في خط الإنتاج اليومي)

```bash
python3 studio.py status        # حالة الطبقات الثلاث
python3 studio.py version       # إصدار studio + حالة البعيد
python3 studio.py help-ar       # مساعدة عربية لكل أمر
python3 studio.py backup        # نسخة احتياطية zip
python3 studio.py logs          # آخر التشغيلات ونتائجها
python3 studio.py ab --video ~/workspace/videos/out.mp4 --hook-a "الهوك الأول" --hook-b "الهوك الثاني"
```

## أدوات نمو يوتيوب (منذ v0.1.57 — تشخيص فقط، لا تدخل في خط الإنتاج اليومي)

ستة أوامر عربية من قوائم فحص youtube-agent-skill (تنفيذ أصلي من
الصفر — بلا نسخ كود). كلها خارج بوابتي الترخيص والنجمة، و`--json`
خالص في الستة:

```bash
python3 studio.py seo-check --title "النجار الأمين | قصة حقيقية" --description "قصة حقيقية عن نجار فقير وجد ذهبًا وأعاده لصاحبه." --tags "قصص وعبر،قصص واقعية"
# فحص SEO قبل النشر: العنوان (≤100 حرفًا) + أول سطرين من الوصف (يحملان الوعد — هما مقتطف البحث) + الوسوم (≤15) + اختبار 3 استعلامات هدف — خروج 1 عند أي ملاحظة و0 عند السلامة
python3 studio.py title-lint --title "النجار الأمين | قصة حقيقية" --thumb "أمانة تنجي صاحبها"
# عنوان + مصغرة كوحدة: القطع 60 حرفًا (سطح مكتب) و40 (موبايل)، المصغرة ≤3 كلمات وبلا تكرار للعنوان، العنصر الملموس (رقم أو اسم أو مكان)
python3 studio.py hook-score --hook-file hooks.txt
# تقييم هوكات (أول 15 ثانية هي كل العمل) — أفضل اثنين بالدرجات؛ والتقييم إرشادي (heuristic) لا تنبؤ بالمشاهدات
python3 studio.py viral-rank --videos-file videos.json --top 5
# ترتيب فيديوهات بمضاعف كل قناة على وسيطها الخاص (لا بالمشاهدات الخام) — القناة تحتاج 4 فيديوهات على الأقل
python3 studio.py retention-read --csv retention.csv
# قراءة تصدير احتفاظ YouTube Studio (CSV): تسرب الهوك في أول 30 ثانية (صحي <25%) + المنحدرات + انزلاق الثلث الأوسط — أكبر تسرب + تغيير واحد
python3 studio.py channel-audit --titles-file titles.txt --hooks-file hooks.txt --dates-file dates.txt
# تدقيق قناة ينتهي في إصلاح واحد + 3 أشياء تعمل فعلًا + ما لا يُفعل بعد — من ملفات صريحة فقط (عناوين/هوكات/نصوص مصغرات/تواريخ/تصدير احتفاظ/بيانات نشر)
```

## أدوات شورتس وTikTok (منذ v0.1.58 — تشخيص وقدرات، لا تدخل في خط الإنتاج اليومي)

ستة أوامر عربية من مولدات الشورتس وخطوط التوليد الكاملة
(MoneyPrinterTurbo/OpenReels/ViralMint/tiktok-skills — تنفيذ أصلي
من الصفر، بلا نسخ كود). كلها خارج بوابتي الترخيص والنجمة، و`--json`
خالص في الستة:

```bash
python3 studio.py trend-scout --videos-file videos.json --top-n 5
# كشّاف ترندات أسبوعي: الترتيب بنسب الحفظ والمشاركة ومضاعف القناة (لا بالإعجابات الخام) — القناة تحتاج 4 فيديوهات على الأقل؛ والرعب يُوسم «مستبعد» ولا يُقترح أبدًا؛ والاقتراحات لا تكتب في الطابور
python3 studio.py scene-shorts --video long.mp4 --scenes-file scenes.json --out parts-dir
# قصّ فيديو طويل إلى أجزاء مشهدية 60–100 ثانية (مشاهد كاملة فقط) + تقرير مقارنة (الفيديو الكامل مقابل الأجزاء) — الجزء غير المكتمل يُسجَّل ولا يُحذف
python3 studio.py tiktok-check --title "النجار الأمين | قصة حقيقية" --caption "..." --hook "ظلم أخاه وسرق ميراثه — فماذا فعل الله به؟"
# فحص قبل النشر على TikTok: هوك 3 ثوانٍ (≥6 — ويحتاج ملف قصة لقياس العائد) + كابشن (4 وسوم + عبرة + بلا رابط يوتيوب + بلا بوابة) + ترند + خطة الأسبوع — خروج 1 عند أي ملاحظة و0 عند السلامة
python3 studio.py script-check script.json --json
# بوابة سكريبت نصية قبل الإنتاج: هوك + عبرة + سؤال ختامي + 5–7 مشاهد + بلا بوابة + بلا موسيقى + نهايات معلنة للأجزاء — خروج 1 عند ملاحظة؛ والمدة «غير مقاسة» بلا عبارات موقوتة أو صوت سرد
python3 studio.py topic-brief --input brief-input.json --json
# موجز بحث لموضوع قبل الكتابة: أنماط رابحة + هوكات ناجحة + عناوين الطابور الحالية + زوايا غير مغطاة — نص جاهز لبرومبت الكتابة
python3 studio.py hook-title --video short.mp4 --title "ظلم أخاه وسرق ميراثه؟"
# عنوان هوك كبير مكتوب أول 3 ثوانٍ على شورت جاهز — التغيير الوحيد في ثوابت الصيغة بهذه الجولة (قرار 10:09): النطاق الأوسط فقط، أبدًا في الثلث العلوي أو منطقة الكابشنات؛ ومع --json يعرض المواصفة فقط بلا حرق. وإن أعلن بيان الفيديو عنوانًا محروقًا متداخلًا يرفض الحرق إلا مع --force (منذ v0.1.59)، ورسالة الرفض نفسها تسمّي `--force` منذ v0.1.62. التطبيق التلقائي في مسار البناء خطوة لاحقة — اليوم خطوة مستقلة على الشورت الجاهز.
```

## أدوات موثوقية SRE (منذ v0.1.60 — تشخيص فقط، لا تدخل في خط الإنتاج اليومي)

ستة أوامر عربية من أنماط OpenSRE (Tracer-Cloud/opensre، Apache-2.0 —
الأنماط فقط، تنفيذ أصلي من الصفر بالمكتبة القياسية، بلا نسخ كود).
كلها خارج بوابتي الترخيص والنجمة، و`--json` خالص في الستة:

```bash
python3 studio.py reliability-report --runs-json runs.json --window-days 30 --json
# تقرير موثوقية 30 يومًا من سجلات تُمرَّر كبيانات: معدلات فشل حسب النوع (test-suite/cron/publish/build) والفئة (بيئة/كود/خارجية/غير معروف) + الزمن الأحمر + MTTR/MTBF — السجل التالف يُتخطى ويُعدّ ولا يُسقط التقرير
python3 studio.py failure-classify --text "ModuleNotFoundError: No module named 'piper'" --json
# تصنيف نص فشل إلى بيئة/كود/خدمة خارجية/غير معروف — الأولوية موثقة: إشارات البيئة أولًا (PYTHONNOUSERSITE، حزم ممسوحة، melt مفقود، قفل apt، SIGTERM)، ثم الخارجية (429/403/حاجز بوت)، ثم الكود (AssertionError وTraceback في lib/)
python3 studio.py incident-probe --context-json incident.json --json
# حلقة تحقيق في حادث: 3 فرضيات دائمة (بيئة/كود/خدمة خارجية) لا تُحذف أبدًا + سبب جذري محتمل بأدلة مقتبسة (≤200 حرف) + خطوات تالية — قراءة فقط، بلا إصلاح تلقائي؛ ومع --mask تُخفى المعرّفات في المخرج (والـmapping في --mapping-out فقط، ولا يُطبع أبدًا)
python3 studio.py id-mask --text "راسل ayman_201511@yahoo.com" --json
# إخفاء معرّفات قابل للعكس: بريد ومعرّفات طويلة (12+ رقمًا) وهواتف برموز حتمية ([EMAIL:1]...) — والـmapping لا يُطبع أبدًا في stdout؛ ومع --redact حجب نهائي لا عكسي للأسرار (sk-... وghp_... وBearer) بلا mapping؛ ومع --unmask --mapping FILE يُعاد النص الأصلي
python3 studio.py runbook-check --runbook env-restore --json
# فحص دفتر تشغيل مقروء آليًا (خطوات قراءة فقط: أداة/ملف/رابط رمزي/استيراد بايثون/حقل JSON/مدة فيديو) — خروج 1 عند أي خطوة فاشلة؛ والدفتران المدمجان: env-restore (استعادة البيئة بعد ريستارت) وpublish-failure (فشل النشر) — والمسارات النسبية فيهما عبر {root}
python3 studio.py failure-drill --all --json
# تدريب على الأعطال: يحاكي melt مفقودًا ورابط piper مكسورًا وPillow قديمة داخل مجلد مؤقت فقط ويتحقق أن الكشف يعمل — بلا أي مساس بالبيئة الحقيقية (لا HOME ولا PATH ولا ملفات خارج workdir) — خروج 1 إن فشل أي drill في الكشف
```

## قدرات التنسيق متعدد الوكلاء (منذ v0.1.63 — من أنماط OpenMausBot، تنفيذ أصلي من الصفر، بلا نسخ كود؛ ومزايا enterprise مستبعدة نهائيًا)

```bash
python3 studio.py approval show
# مستويات الموافقة الخمسة (ask/edits/auto/full/custom)؛ والافتراضي ask؛ وأرضية أمان ترفض دائمًا: حذف منشور/إنفاق مال/تغيير مفاتيح/حذف ملفات مشروع — حتى تحت full
python3 studio.py team apply --dry-run
# ملف team.yaml: فرق وبوتات (نموذج INSTANCE/MODEL، جهد، موافقة، حاسوب local|off، أدوات allow/deny، أسرار {env|file} فقط) — وcheck خروج 6 عند تغيير معلّق، وإعادة التطبيق تطبع No changes. و`cwd` يقبل توسيع متغيرات البيئة `$VAR`/`${VAR}` — وأشهرها `${STUDIO_HOME}` لجذر الاستوديو (يضبطه أمر `team` تلقائيًا إن لم يكن معرَّفًا) — والمسار بعد التوسيع يجب أن يكون كاملًا وموجودًا.
python3 studio.py doctor --json
# تقرير JSON {ok, problems, warnings, checks:[{id,status,message,fix}]} — وخروج 7 عند أي FAIL؛ و--fix يصلح ما يمكن ثم يعيد الفحص؛ وفحوص مضيف (شبكة/قرص/melt/piper)
python3 studio.py usage caps show
# حدود استخدام (يومي/شهري بالدولار والرموز) — الرفض 429 + Retry-After، و409 برمز spend_cap للرسالة المباشرة تحت everything؛ وتحت unattended (الافتراضي) المباشر يعمل دائمًا
python3 studio.py keys set --provider NAME --token-file FILE
# مفاتيح كتابة فقط: تُختبر عند الحفظ والمرفوض لا يُحفظ؛ والتدوير بعد نجاح الاختبار فقط؛ والمفتاح عبر --token-file أبدًا --token على سطر الأوامر
python3 studio.py brief show
# الموجز اليومي (يحتاجك / يومك / بريد مهم / روتينات) — والفارغ لا يُنشر أبدًا؛ والكرون 08:00 ليس في الشجرة بعد
python3 studio.py webhook serve
# مرفوض والراية webhookReceiver مطفأة (الافتراضي) — لا مستمع حي بلا قرار صريح لاحق
```

- كل الأوامر الجديدة تقبل `--json` و`--quiet` (رايتا الجذر) وترجع رمز خروج من ع1 (0/1/2/3/4/5/6/7/8/130)؛ و`ask` غير التفاعلي يُسجَّل ويُرفض برمز 3 بلا تعليق؛ وبلا ملف إعداد موافقة يمضي النشر كما كان بلا أسئلة. وكل الأوقات المعروضة Africa/Cairo. والأوامر الكاملة: `approval` و`team` و`routines` و`check-back` و`usage` و`models` و`round-pack` و`handoffs` و`keys` و`sentinel` و`control` و`inspect` و`read-log` و`search-log` و`send-work` و`wait-job` و`interrupt-job` و`switch-model` و`wait` و`events` و`brief` و`workers` و`export` و`features` و`triage` و`recipe` و`webhook` و`setup` و`router test`.

## إصلاحات v0.1.62 (جولة إصلاح — لا أوامر جديدة)

- `assemble --no-title`: يتخطى حرق عنوان الهوك على خلفية Concat؛ والبيان يكتب عنوانًا فارغًا فيسمح `hook-title` لاحقًا. مسار `run`/`produce` الافتراضي بلا تغيير.
- رسالة رفض حارس `hook-title` تسمّي راية CLI ‏`--force` (لا `force=True` البايثونية).
- هندسة نص MLT: `halign` يتجاهله MLT 7.22 تمامًا (وريندرات 0/1/2 متطابقة بالبايت) والارتفاع وحده لا يوسّط — فسطور الهوك والعبارات والهوك الافتراضي متمركزة الآن بهندسة مقاسة بخط النص نفسه (PIL)، وارتفاع صندوق الهوك 150 لا 58 (58 كان يقصّ العنوان)؛ والعبارات الأوسع من العرض الآمن تحتفظ بالهندسة القديمة.

## أدوات SEO من GuinRank (منذ v0.1.61 — تشخيص فقط، لا تدخل في خط الإنتاج اليومي)

سبعة أوامر عربية من طرق GuinRank (أداة SEO تجارية مصرية، تأسست
2020، guinrank.com — مغلقة بلا مستودع وبلا API: الطرق فقط، تنفيذ
أصلي من الصفر بالمكتبة القياسية، بلا نسخ كود). كلها خارج بوابتي
الترخيص والنجمة، و`--json` خالص في السبعة، وقراءة فقط بلا شبكة
وبلا LLM وبلا عشوائية — والمقاييس يزوّدها المشغّل من vidIQ وبحث
الترند، وأي قيمة غير مقاسة «غير مقاس» بلا أرقام مخترعة:

```bash
python3 studio.py keyword-analyze --keyword "قصص" --metrics-json metrics.json --json
# تحليل كلمة مفتاحية: صعوبة 0–100 = 0.60×المنافسة + 0.40×قوة SERP + حكم استهداف/حذر/تجنّب؛ و--keywords-json للدفعية (قائمة {keyword, metrics?}) — المقاييس: volume وcompetition وgrowth_pct وserp
python3 studio.py content-optimize --title "عنوان القصة" --keyword "قصص" --body-file body.txt --phrases-json phrases.json --json
# درجة محتوى 0–100 لعنوان/وصف/نص ضد كلمة مفتاحية — **النطاق الصحي 55–75 لا 100%**: فوق 75 خطر حشو كلمات وبلا توصية إضافة كلمات؛ والعبارات الموصى بها {phrase, used_by_top} من بحث المشغّل
python3 studio.py keyword-generate --seed "الصدقة" --corpus-json corpus.json --limit 20 --json
# توليد كلمات ذات صلة من بذرة بقوالب عربية حتمية من مجال القصص + corpus اختياري من كلمات vidIQ ذات الصلة — والبادئات تُتخطى حين تكون البذرة نفسها كلمة فئة (قصص/قصة/حكاية/حكايات) فلا «قصص قصص» أبدًا
python3 studio.py micro-niche --niches-json niches.json --library-json library.json --json
# تخصصات دقيقة قليلة المنافسة: ترتيب بدرجة فرصة من حجم الطلب والمنافسة وتغطية مكتبتنا — المدخل {name, keywords} (أو قاموس فيه niches ومكتبة library)
python3 studio.py page-analyze --page-json page.json --json
# تحليل صفحة/فيديو (عنوان + وصف + وسوم + مدة + رابط + كلمة مستهدفة اختيارية) بدرجة 0–100 واقتراحات مرتبة بالأولوية
python3 studio.py fresh-keywords --trends-json trends.json --days 7 --json
# كلمات اليوم الطازجة: ترتيب بالحداثة والنمو، واستبعاد ما تجاوز نافذة الأيام — المدخل {keyword, growth_pct?, volume?, date, source?}؛ و--today تاريخ مرجعي YYYY-MM-DD
python3 studio.py topical-authority --library-json library.json --json
# قياس سلطة الموضوع: تغطية 12 موضوعًا من مجال القصص وعمقها عبر مكتبة قصصنا {title, topic?} وكشف الفجوات — و--topics-json لخريطة مواضيع مخصصة
```

## استكشاف الأخطاء

| المشكلة | ماذا تفعل |
|---|---|
| `scene-plan` رفض السقف/الرصيد | قلّل `--clips` أو انتظر تجديد الرصيد (13 ديسمبر) أو استخدم مسار OpenMontage (`--source openmontage` في `batch`) — لا تتجاوز السقف أبدًا |
| فشل `script` (كل مزودي LLM) | أعد المحاولة لاحقًا، أو استخدم `--allow-fallback` للبديل من سيناريو OpenMontage الجاهز |
| `check` فشل | أصلح الملاحظات المطبوعة (صمت/صوت/مقاس) أو `fix-audio` للصوت — لا تنشر فيديو فاشلًا |
| `publish` رفض الكابشن | أعد كتابة الكابشن بالكابشن المقترح المطبوع (بلا بوابة متابعة) — لا تستخدم `--skip-caption-check` إلا بتوجيه صريح |
| `publish` رفض بيان المصدر | ولّد البيان بـ `manifest --video ...` ثم أعد النشر |
