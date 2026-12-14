<!-- Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui) -->
<!-- Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE. -->
<!-- Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md. -->

# مرجع أوامر qisas-studio بالعربية

صفحة مولّدة تلقائيًا من `lib/help_ar.py` — لا تعدّلها يدويًا؛ أعد توليدها بـ `python3 scripts/gen_commands_ar.py --write`.

الإدخالات: 215 (أوامر علوية وأوامر فرعية موثقة).

## `today`

لوحة اليوم في أمر واحد (قراءة فقط، بلا شبكة): حكم أول وفعل تالٍ واحد، القصة التالية في الطابور وحالتها، عوائق Veo وفيسبوك المعروفة محليًا (وما لا يُعرف محليًا يُسمّى كذلك)، دلتا الأرقام من آخر لقطتين، وتوصية ذاكرة الأداء — و--json العالمي وثيقة واحدة

```sh
python3 studio.py today
```

## `status`

فحص حالة الطبقات الثلاث (OmniRoute وOpenMontage وConcat) — سطر حكم أول «جاهز/ينقصك كذا»، و--json العالمي وثيقة JSON واحدة

```sh
python3 studio.py status
```

## `doctor`

فحص بيئة studio كاملة (40 فحصًا: 36 أساسية + 4 فحوص مضيف — وتظهر كلها في المخرج البشري وفي --json) — PASS/FAIL صادق لكل فحص — ومع --accounts فحوصات الحسابات (فيسبوك/يوتيوب/Veo/TikTok/Instagram) في قسم منفصل، ومع --llm فحوصات سلسلة LLM (بوابة OmniRoute + مساعد Gemini + توفر Ollama المحلي) في قسم منفصل؛ وتوكن يوتيوب بقي له يومان أو أقل = خطأ يطلب إعادة الموافقة فورًا عبر youtube-reauth

```sh
python3 studio.py doctor --accounts
```

## `llm-status`

حالة مزودي الذكاء: السلسلة المهيأة (OmniRoute (ddgw وGroq) ثم Gemini Flash-Lite ثم Gemini ثم Ollama المحلي كاحتياطي أخير) + أي مزود في تهدئة حصة + عدادات مكالمات اليوم + سطر توفر Ollama الحي (متاح/غير متاح) — قراءة فقط، بلا أي استدعاء توليد

```sh
python3 studio.py llm-status
```

## `protect`

فحص حماية المشروع — تقرير عربي واحد: سلامة الملفات + صلاحياتها + مسح الأسرار + آخر نسخة احتياطية (قراءة فقط، لا يحذف ولا يحجر)؛ ومعه فحص «حماية المشروع» داخل doctor

```sh
python3 studio.py protect
```

## `init`

معالج إعداد تفاعلي موجَّه — يفحص كل حساب خطوة بخطوة (فيسبوك/يوتيوب/صوت الراوي) وينجز ما يمكن أتمتته ويعرض الباقي كخطوة واحدة واضحة؛ ويسأل عن الهوية والدفع (اسم الصفحة وملف الشعار PNG ورقم فودافون كاش) ويكتب config.yaml + الكرونات المقترحة

```sh
python3 studio.py init
```

## `run`

خط الإنتاج الكامل: قصة ← فيديو عمودي 720×1280 جاهز للنشر — ومع --backend openreel تجميع عبر الوضع التلقائي لـOpenReel (أبطأ ~3× بلا GPU)، ومع --grade PRESET تدرج لوني بعد الريندر وقبل الشعار

```sh
python3 studio.py run --story anza --project anza-part1 --out ~/workspace/videos/out.mp4
```

## `run --demo`

القصة التجريبية المدمجة — فيديو حقيقي في ~دقيقة، بلا مفاتيح ولا رصيد؛ و--noncommercial يمنع بدء ساعة التجربة التجارية (30 يومًا)

```sh
python3 studio.py --noncommercial run --demo
```

## `script`

توليد هوك وعنوان وكابشن للقصة عبر سلسلة بدائل ذكاء مجانية (OmniRoute (ddgw وGroq) ثم Gemini Flash-Lite ثم Gemini ثم Ollama المحلي عند الحصة) — ومعه وصف نشر وهاشتاغات فيسبوك مولّدة (تُطبع وتُحفظ في script-ai.json)

```sh
python3 studio.py script --story anza --allow-fallback
```

## `produce`

تجهيز أصول مشروع OpenMontage (سيناريو + سرد + صور)

```sh
python3 studio.py produce --project anza-part1
```

## `assemble`

تجميع تشغيل سابق وتصديره فيديو (Concat افتراضيًا) — ومع --backend headless/mlt/openreel خلفية بديلة (openreel: الوضع التلقائي لـOpenReel، أبطأ ~3× بلا GPU)، ومع --grade PRESET تدرج لوني بعد الريندر وقبل الشعار

```sh
python3 studio.py assemble --run <RUN_ID> --out ~/workspace/videos/out.mp4
```

## `thumbnail`

توليد صورة مصغرة 720×1280 بنص الهوك أعلى الصورة

```sh
python3 studio.py thumbnail --video ~/workspace/videos/out.mp4 --hook "العنوان الصادم"
```

## `quote-cards`

توليد بطاقات الاقتباس الثلاث (عبرة/حكمة/موعظة) كصور مستقلة

```sh
python3 studio.py quote-cards --ibra "..." --hikma "..." --mawiza "..." --out-dir ~/workspace/videos/quote-cards/
```

## `long-video`

فيديو طويل أفقي 1280×720 (8–12 دقيقة) من عدة قصص

```sh
python3 studio.py long-video --out ~/workspace/videos/long.mp4 --title "قصص الأسبوع" --story anza
```

## `long-video --auto-week`

الفيديو الطويل من قصص الأسبوع المنشورة تلقائيًا (بلا تجميع يدوي)

```sh
python3 studio.py long-video --auto-week --out ~/workspace/videos/long.mp4
```

## `long-narration`

سرد طويل مقسّم بصوت الراوي — نص إلى WAV واحد بفواصل صمت

```sh
python3 studio.py long-narration --text-file story.txt --out narration.wav
```

## `audiobook`

كتاب صوتي: رواية إلى WAV مسوّى لكل فصل (Piper رجل) + manifest.json — قابل للاستئناف

```sh
python3 studio.py audiobook --book ~/workspace/studio-work/novel-02/chapters --out ~/workspace/audiobooks/kahf
```

## `narration-gate`

بوابة جودة السرد: فحص WAV السرد قبل الريندر (مدة/ذروة/قص/ضجيج/نسبة إشارة/صمت) — ok/warn/bad؛ bad يوقف الفحص داخل check

```sh
python3 studio.py narration-gate --wav narration.wav
```

## `voice-roster`

سجل أصوات: صوت واحد لكل شخصية في الحوارات (راوٍ Piper + أصوات شخصيات بملفات مرجعية 15–30ث) — validate للتحقق من السجل وassign لتعيين الأصوات لسطور الحوار

```sh
python3 studio.py voice-roster validate --file config/voice-roster.example.yaml
```

## `voice-clone`

استنساخ صوت (تجهيز محلي قراءة فقط): pack-check لفحص حزمة مقطع مرجعي 3–10ث + نصه الحرفي + إقرار موافقة (own/consented — بلا موافقة لا حزمة)، وtext-plan لتقطيع النص عند حدود الجمل، وsniff لكشف صيغة الناتج الفعلية من البايتات — بلا توليف وبلا شبكة

```sh
python3 studio.py voice-clone pack-check --dir voices/my-voice
```

## `local-ai`

أنماط خادم نماذج محلي (قراءة فقط بلا خادم/شبكة): estimate لتقدير ذاكرة نموذج وحكم ملاءمة RAM/VRAM، وrank لترتيب بنايات يقدر عليها الجهاز، وfit لفحص قدرة/وسائط قبل الإرسال، وrequest-check/error-parse لطلبات وأخطاء متوافقة OpenAI، وdiscovery-check/config-check/storage لفحص اكتشاف وإعداد وتخزين، وgguf-card لبطاقة نموذج GGUF ممسوح بكوانتيزاته وملاءمة عتاد وبوابة ترخيص/حقوق ولغة، وengines لخطة محرك محلي (إعادة استخدام القائم من 12 محركًا معروفًا وربط مخزنه بلا نسخ وتصادم منافذ وبوابة تعريض شبكي بتوكن)، وcatalog لكتالوج مسارات وسائط يعلّم ملاءمة العتاد قبل التنزيل، وbudget لخطة اختيار نموذج محلي — ومنها مزال الرقابة بإقرار --lawful-personal-use — بميزانية ذاكرة وسلم تكميم/سياق وحاجة قرص وتنبيه قبل تنزيل فوق 20GB وبوابة استخدام شخصي مشروع فقط (لا محتوى مخالف ولا تجاوز منصات) — تثبيت خادم أو تنزيل نموذج قرار مستقل ولا تنزيل تلقائي

```sh
python3 studio.py local-ai budget --params-b 4 --ram-gb 7 --disk-free-gb 20 --uncensored --lawful-personal-use
```

## `music-gen`

أنماط توليد موسيقى محلي (قراءة فقط بلا تنزيل/توليد): card لبطاقة نموذج ACE-Music الممسوح وإعدادات أوزانه، وfit لحكم ملاءمة عتاد RAM/VRAM/قرص، وlicense لبوابة الترخيص المجتمعي (سقف إيراد/خدمة للغير/تقليد مغنٍّ)، وplan لخطة خلفية آلية تحت الراوي بمزاجات قصص، وpack-check لفحص حزمة طلب بإعلان حقوق، وpaid-gate لبوابة مبلغ أي مسار مدفوع

```sh
python3 studio.py music-gen fit --ram-gb 7
```

## `transcript-edit`

تحرير بحذف كلمات من تفريغ موقوت بالكلمة (قراءة فقط): card لبطاقة hyperframes.studio وحكمه (لا خدمة مدفوعة ولا محرك — أنماط فقط)، وplan لخطة قص من JSON كلمات [{word,start,end}] بحذف عبارات صريحة (--delete مفصولة بـ;) وحشو عربي اختياري (--fillers): مقاطع إبقاء/حذف مدمجة وثوانٍ موفّرة وحارس مدة 50–60 وتنبيه حذف داخل الهوك، وعبارة غير موجودة تُرفض — لا حذف مخترع، والأصل لا يُمس فالتراجع تجاهل الخطة

```sh
python3 studio.py transcript-edit plan --file words.json --fillers
```

## `caption-edit`

مفتّش كابشنات على عبارات الاستوديو [{text,start,end}] أو ملف SRT: check لفحص الثوابت (ترتيب بلا تداخل ومدة موجبة)، وreplace لبحث/استبدال بعدد اختياري، وretime لإزاحة/تمديد التوقيتات حول ارتكاز، وsplit لتقسيم عبارة عند كلمة (يُرفض قسم ينتهي بأداة)، وmerge لدمج عبارة بتاليتها (يُرفض عبر صمت طويل)، وwords لوضع كلمة على الشاشة كل مرة، وexport للتحويل بين SRT وJSON — بلا كتابة إلا --out لملف جديد والكتابة فوق الإدخال مرفوضة فالأصل يبقى للتراجع

```sh
python3 studio.py caption-edit replace --file captions.srt --old الماء --new الخبز --out captions-fixed.srt
```

## `video-breakdown`

تفكيك فيديو لقطة بلقطة (قراءة فقط): card لبطاقة طبقات من ملف — مشاهَد مقاس (مدة/قطع/لقطات) منفصل عن مستنتَج (حكم إنتاج مصوَّر/مولَّد/كود لكل لقطة بأدلة معلنة وثقة، وتعارض الأدلة = مراجعة بصرية لا حسم مخترع)، وclassify لحكم لقطة من مفاتيح أدلة (دليل صلب كوسم AIGC يغلب الانطباع)، وremake-plan لخطة إعادة صنع بدفعات ضمن سقف Veo Lite (5 كليبات/يوم) وبديل محلي وبوابة حقوق — بنية وإيقاع فقط لا لقطات أو موسيقى أو شبه الغير، وراوٍ رجل ونص أسفل الصورة و50–60 ثانية

```sh
python3 studio.py video-breakdown card --video ~/workspace/videos/out.mp4
```

## `parity-ledger`

دفتر تغطية/تكافؤ محسوب لا مروي (قراءة فقط): card لبطاقة vsrustium/rscode الممسوح وحكمه (لا اعتماد محررًا)، وcheck لتغطية من دفتر JSON أجزاء بحالات matched/adapted/open/left_out — المنجز بلا فحص مسمّى يُنزَّل إلى مفتوح والمستبعد عمدًا خارج المقام وبقرار مكتوب، وbench لحكم قياس بوسيط ثلاث عينات خام على الأقل مع طريقة معلنة — رقم واحد لا يُقبل حكمًا

```sh
python3 studio.py parity-ledger bench --samples 1.10,0.83,0.90 --method "دافئ"
```

## `checkin-plan`

مخطط مقاطعات/متابعات (قراءة فقط): عناصر معلقة JSON بعنوان وإلحاح 0-3 وموعد نهائي اختياري وتوصية، فيحسم كل عنصر إلى مقاطعة الآن أو تجميع في ملخص أو موجز صباحي — ساعات الهدوء تحجب المقاطعة إلا لحرج وشيك الموعد، وميزانية المقاطعات اليومية ترحّل الفائض إلى الملخص، وكل بطاقة تحمل توصية جاهزة لقرار سريع وسبب القرار وموعد التسليم

```sh
python3 studio.py checkin-plan --file pending.json --budget 3
```

## `credit-ledger`

دفتر رصيد ترويجي/استخدام بحالة JSON محلية: grant منح أسبوعي بسقف عمر 24 ساعة ينتهي بلا ترحيل، وspend يستهلك الرصيد قبل حد الخطة (وإن لم يكفِ المجموع رُفض كله بلا خصم جزئي)، وreport الرصيد المتبقي وموعد الانتهاء والمنح التالي وإجماليات المنح والصرف والانتهاء

```sh
python3 studio.py credit-ledger spend --amount 20 --plan-remaining 100
```

## `fleet`

أسطول وكلاء متوازيين (قراءة فقط بلا تنفيذ): plan لخطة مساحات معزولة بملكية ملفات وطبقات توازٍ وكشف تعارض، وreview لملاحظات مربوطة بسطور diff وكشف اليتيمة، وusage لحدود استخدام حسابات وأقرب إعادة تعيين، وtrigger لفحص جدول/محفز وإطلاقه التالي، وjump لبحث قفز ضبابي، وmove لنقل سياق محادثة/طرفية بلا فقد

```sh
python3 studio.py fleet plan --file tasks.json
```

## `case-router`

توجيه حالات تحليل ساكن (قراءة فقط بلا شبكة/تنفيذ): route لوصف مهمة إلى سيناريو APK/ELF/JS/PCAP مع رفض صريح لأنماط الهجوم/تجاوز الحماية، وscope-check لبوابة تفويض/ملكية/شبكة ساكنة قبل أي فعل، وevidence-check لسلسلة دليل←نتيجة←مسار وبصماتها، وtool-index لوجود أدوات محلية، وregression لانحدار التوجيه، وjournal لدروس دفتر ميداني نظيفة من الأسرار

```sh
python3 studio.py case-router route --hint "APK أندرويد"
```

## `prompt-bank`

بنك برومبتات أصلي مصنّف 74 قالبًا في 15 فئة بلا شبكة: list لكل القوالب أو فئة (و--fav للمفضلة فقط ★)، وsearch بكلمات، وrender لملء قالب بمتغيراته {اسم} مع قيمة مثال لكل متغير وعدّاد اكتمال عند النقص و--example لملء الناقص بالأمثلة، وfav لتبديل مفضلة قالب وrecent لآخر قوالب استُخدمت (حالة محلية خارج المستودع)، وcheck لفحص بنك JSON خارجي (تكرار/متغيرات يتيمة/أنماط خطر) بلا استيراد محتواه، وstats لعدد كل فئة، وexport لمكتبة نسخ جاهزة بماركداون واحد مصنفة بالفئة مع متغيرات كل قالب وأمثلتها؛ يشمل هيكل دور+سياق+قيود+مخرجات وصورة متعددة الطبقات عربي/إنجليزي وصورة منتج بمرجع ومواصفة متجر وبريف فيديو لمن سترسله وذاكرة وكيل خارجية وفئة بيانات/إكسل

```sh
python3 studio.py prompt-bank search هوك
```

## `recycle`

إعادة تدوير المحتوى وفحص تشابه قبل النشر: drafts يأخذ أفضل فيديوهاتنا بأرقام حقيقية (--file أرقام JSON أو --youtube قناتنا الرسمية) ويجهّز مسودات مراجعة اقتباس+مدونة+لغز بلا نسخ حرفي وبلا نشر تلقائي، وsimilarity يقارن نص قصة/كابشن مرشح بمدونة منشوراتنا السابقة فقط (بصمات مقاطع محلية) ويحذّر عند تطابق عالٍ — لا فحص لمحتوى الغير

```sh
python3 studio.py recycle drafts --youtube --top 5 --out ~/workspace/studio-work/recycle-drafts
```

## `growth-kit`

ميزات نمو: proposals مقترحات قصص مرقمة للمراجعة من أسئلة/طلبات تعليقات جمهور حقيقية في ملف JSON تملكه (تجميع بالتكرار والإعجاب وتنبيه تكرار مع الطابور، لا نشر ولا تعليق مخترع)، وthumb-ab توليد 2-3 مصغرات للفيديو نفسه بهوكات خطّاف مختلفة مع بيان، وthumb-record تسجيل أي متغير اختير/أدى وربطه بذاكرة الأداء بأرقام حقيقية بمصدرها، وseries-add/series-show تتبع أجزاء قصة واحدة عبر فيسبوك/يوتيوب/تيك توك في سجل واحد يبين ما نُشر أين وما ينقص، وslot-plan خطة تجربة مواعيد نشر بالتناوب وسلّم مدة وحكم بوسيط تجارب مسجلة بمصدرها (اقتراح مراجعة، لا تغيير كرونات)

```sh
python3 studio.py growth-kit proposals --file comments.json --top 10
```

## `dilemma-votes`

عدّ أصوات المعضلة «اكتب 1 أو 2» (أو أي خيارات/كلمة مفتاحية بـ--options) من ملف تعليقات يملكه المشغّل — JSON بشكل {data:[{text}]} أو JSONL أو سطر لكل تعليق، قراءة فقط بلا رد ولا رسائل: تطبيع أرقام عربية (١٢) ومرادفات (واحد/اتنين) ومطابقة تهجئة متقاربة للكلمات، والملتبس (خياران أو نفي) لا يُحسب، وأول صوت لكل مؤلف معروف، وحكم جاهز للإعلان «أغلبكم اختار 2» مع تحذير عينة صغيرة تحت 10 أصوات

```sh
python3 studio.py dilemma-votes --file comments.json
```

## `scene-style`

كتالوج أساليب مشاهد أصلية لقصص عربية (16 أسلوبًا بإضاءة وألوان وكاميرا وحركة ومزاج ووسوم، قراءة فقط بلا شبكة): list للكتالوج أو مصفّى بوسم/نوع، وsuggest حتى 3 أساليب مرتبة بنقاط مطابقة معلنة مع ترشيح واحد مبرر بأثره على إحساس الفيلم (وبلا مطابقة يُعلن ذلك ويقترح الأعمّ استعمالًا)، وrecipe وصفة نسخ جاهزة كتلة عربية للمراجعة وبرومبت إنجليزي واحد لصورة أو فيديو بثوابتنا (عمودي 9:16 ووجه ظاهر ولا نص داخل الصورة)، وshot-test قائمة فحص لقطة اختبار قصيرة قبل الإنتاج الكامل (تُشاهد صامتة: وضوح الحدث وذروة ووجه ظاهر وإطار أول هوك) مع تنبيهات من وصف المشهد ومحذور الأسلوب

```sh
python3 studio.py scene-style suggest --genre ظلم --mood قهر
```

## `perf-memory`

ذاكرة أداء ذاتية ومحاكاة نشر: simulate لسيناريوهات فيسبوك/يوتيوب/تيك توك (نجاح/رفض/كابتشا/حد نص/جلسة منتهية/غير مؤكد) بمنع نشر مزدوج وبلا ادعاء نجاح كاذب، وfeed لتغذية يومية تلقائية من يوتيوب الرسمي (بالمفتاح المحفوظ، ضمن سقف حصة الاستوديو ودفترها) ومنشورات فيسبوك قراءة فقط (مدة غير متاحة تُسجَّل None ولا تُخترع) بلا تكرار نفس القياس في اليوم، وrecord/list لسجل أداء كل فيديو (هوك/مدة/موعد/مشاهدات/احتفاظ/مصدر)، وsuggest لاقتراحات هوك ومدة بعينة كافية مع حجمها، وschedule لاقتراح مواعيد من شرائح الساعة — المواعيد الحالية تبقى بلا دليل واضح

```sh
python3 studio.py perf-memory simulate --scenario captcha --rerun
```

## `redub`

إعادة دبلجة: سرد جديد على فيديو موجود — الفيديو يُنسخ بلا إعادة ترميز، والموسيقى تبقى بمستواها الأصلي (يحتاج بيان الفيديو stems)

```sh
python3 studio.py redub --video out.mp4 --narration new.wav
```

## `phoneme-coverage`

تغطية الفونيمات لنص التسجيل: يقيس تغطية أصوات العربية (34 فونيمًا) قبل التسجيل — too_short/zero_shot/trainable/excellent

```sh
python3 studio.py phoneme-coverage --text "كان يا ما كان"
```

## `tts-serve`

خادم TTS محلي (Piper) متوافق مع OpenAI على loopback فقط — POST /v1/audio/speech (بلا مصادقة بالتصميم: 127.0.0.1 فقط)

```sh
python3 studio.py tts-serve --port 8123
```

## `tts-mcp`

خادم MCP محلي (stdio) لأداة speak بصوت Piper — يعيد مسار ملف WAV ومدته

```sh
python3 studio.py tts-mcp
```

## `run-queue`

مسار إرثي للتوافق فقط: دفعة جماعية قديمة من ملف الطابور — القصص الجاهزة فقط تُشغَّل بالتتابع؛ والمسار الحالي للدفعات هو `batch` (يفحص الرصيد والسقف قبل التخطيط) — لا يُدمج المساران، واستخدم `batch` لأي دفعة جديدة

```sh
python3 studio.py run-queue --dry-run
```

## `queue`

إدارة ملف الطابور: add لإضافة قصة جديدة بسطر واحد، وimport لاستيراد قصة طويلة مقسَّمة لأجزاء، وvalidate للتحقق من بنية الطابور (قراءة فقط)، وpublish-status وpublish-summary وpending لحالات النشر على المنصات (pending بلا --platform = كل المنصات)

```sh
python3 studio.py queue validate
```

## `queue list`

عرض قصص الطابور في الانتظار (قراءة فقط) — أول 10 افتراضيًا وأولها معلَّم «التالي» مع حالة كل منصة، و--limit N لعدد آخر و--limit 0 للكل؛ بلا ملف بعد يرشدك لإنشائه بأول قصة عبر queue add، والمسار الافتراضي runs/queue.md إن فرغ الإعداد

```sh
python3 studio.py queue list --limit 0
```

## `queue add`

إضافة قصة جديدة إلى ملف الطابور بسطر واحد (ينشئ الملف ومجلداته عند أول قصة إن غاب)

```sh
python3 studio.py queue add --title "قصة جديدة" --text-file story.txt --parts 1
```

## `queue validate`

تحقق بنية الطابور (قراءة فقط): سطور انتظار سليمة، بلا أرقام أو عناوين مكررة، بلا مواعيد Unix مكررة، وبلا ملفات mp4 مفقودة مشار إليها — طابور معطوب يوقف daily وbatch قبل أي تخطيط؛ ويُفحص تلقائيًا ضمن doctor

```sh
python3 studio.py queue validate
```

## `queue import`

استيراد قصة طويلة من ملف نصي — تقسيم لأجزاء 50–60 ثانية سردًا مع مواعيد مقترحة (9:00/20:30 بالتناوب)

```sh
python3 studio.py queue import --file story.txt --title "قصة طويلة" --start 2026-11-23
```

## `logs`

آخر التشغيلات من runs/ ونتائجها بالعربي (نُشر/فشل/ولماذا) — اليوم افتراضيًا، و--all لكل الأيام

```sh
python3 studio.py logs
```

## `jobs`

سجل المهام الدائم (runs/jobs.jsonl): jobs list يعرض المهام (الأحدث أولًا، مع تصفية --status/--story/--date/--kind/--limit) وjobs show <id> يعرض مهمة واحدة — المهام من دفعات ومسار التشغيل

```sh
python3 studio.py jobs list
```

## `reframe`

إعادة تأطير مقطع أفقي إلى عمودي 720×1280 (قصّ ذكي بلا تشويه): --video/--out و--focus-x 0.0–1.0 (يسار–يمين) و--safety-margin بالبكسلات — الفيديو العمودي يمر بلا إعادة ترميز

```sh
python3 studio.py reframe --video clip.mp4 --out clip-v.mp4
```

## `shorts-cut`

تقطيع فيديو طويل إلى شورتات عمودية 60–100 ثانية (للفيديو الأسبوعي): --video/--out/--count و--phrases <ملف ASS> لتحسين الاختيار؛ والكابشنات المولّدة ملفات ASS منفصلة أسفل الشاشة فقط

```sh
python3 studio.py shorts-cut --video long.mp4 --count 3
```

## `queue publish-status`

تحديث حالة نشر قصة لمنصة واحدة: --number/--platform facebook|youtube|tiktok|instagram/--status pending|published|failed|skipped (يُحفظ في <طابور>.publish.json)

```sh
python3 studio.py queue publish-status --number 30 --platform youtube --status published
```

## `queue publish-summary`

ملخص حالات النشر لكل منصة في الطابور (معلق/منشور/فاشل/متخطى) — قراءة فقط

```sh
python3 studio.py queue publish-summary
```

## `queue pending`

عرض القصص المعلقة النشر على منصة واحدة --platform — قراءة فقط

```sh
python3 studio.py queue pending --platform youtube
```

## `analyze`

تحليل آخر فيديو منشور بأرقام حقيقية (فيسبوك + يوتيوب) واقتراحات تحسين؛ ومع --dna تحليل DNA فيروسي: درجة الهوك (0–10) والإيقاع (متوسط طول اللقطة) وفواصل الصمت وكثافة الكلمات وحكم «ليه نجح / إيه الناقص» مربوطًا بالأرقام الحقيقية؛ ومع --reference <فيديو محلي> --story <نص قصة> يقترح إعادة بناء قصة جديدة على نمط الفيديو المرجعي؛ ومع --snapshot يعيد قياس فيديوهات مجموعة التقييم الثابتة ويقارنها بالأساس — وأي تحليل يحفظ الاستجابتين الخام حرفيًا في runs/insights-<وقت>.json مع بصمة sha256 قبل حساب أي ملخص؛ ومع --dna تقرير Viral DNA منظّم (نوع الهوك وقوته + بنية اللقطات + الإيقاع بالوسيط والتباين + المنحنى العاطفي من نص القصة + نقاط ضعف مقاسة)؛ ومع --dna --audio-profile <ملف wav> يُلحق ملف أداء الصوت (منحنى الطاقة + الصمت + العبارات المؤكَّدة) بالتقرير

```sh
python3 studio.py analyze --dna --video ~/workspace/videos/najjar-full.mp4 --hook "الهوك"
```

## `ideas`

مولّد أفكار قصص بأسلوب الصفحة (هوك صادم + عبرة + سؤال ختام) مع منع تكرار أي عنوان في الطابور — --add يضيف الفكرة للطابور

```sh
python3 studio.py ideas --count 5
```

## `rank-ideas`

رتّب أفكار قصص من ملف JSON (كل فكرة قاموس فيه title ودرجات المعايير الخمسة، المجموع من 25) — الأفضل أولًا؛ قراءة فقط بلا توليد

```sh
python3 studio.py rank-ideas --ideas-file ideas.json
```

## `batch`

دفعة جماعية — المسار الحالي للدفعات: إنتاج القصص التالية من الطابور في تشغيل واحد (كل فيديو: إنتاج + فحص + مصغرة + تسجيل)؛ مسار Veo يفحص الرصيد ≥120 أولًا ويحترم سقف Veo — الوضع التجريبي افتراضي يطبع الخطة، والتنفيذ الحقيقي فقط مع --execute؛ وعند التنفيذ الفعلي يُخصم إنفاق Veo تلقائيًا من الرصيد المسجَّل (لا خصم في التجريبي)؛ أما `run-queue` فمسار إرثي للتوافق فقط؛ وفي التجريبي تُطبع بعد الخطة عيّنة المشهد الأول للقصة الجاهزة الأولى (الكابشن الأول + أول جملة سرد + مدة المقطع + سرعة atempo) — بلا أي إنفاق؛ ومع --from-json <ملف> تُبنى الخطة من ملف JSON بدل الطابور؛ ومع --no-spend محاكاة كاملة بلا أي إنفاق (تقدير رصيد + فحص كفاية + ما سيُعاد استخدامه)؛ والمنتجات غير المتغيرة تُعاد من الكاش بلا إعادة ريندر وبلا خصم رصيد (تعطيله بـ --no-cache)؛ وكل مهمة تُسجَّل في سجل المهام الدائم (أمر jobs)

```sh
python3 studio.py batch --count 3 --source openmontage --execute
```

## `scene-plan`

خطة مشاهد Veo Lite لقصة من الطابور قبل إنفاق أي رصيد: 5 موجهات × 8 ثوانٍ × 10 وحدات = 50 كريدت (سقف اليوم المعتمد)، مع فحص السقف والرصيد ورفض التجاوز برسالة عربية؛ ومع --template <قالب> --hero <بطل> --situation <موقف> --moral <عبرة> تُبنى الموجهات من قالب قصة جاهز (ظلم أقارب/بر والدين/أمانة) عند غياب نص الطابور

```sh
python3 studio.py scene-plan --story 4
```

## `build-storyboard`

حوّل موجز قصة إلى ستوريبورد لقطات (كل لقطة: برومبت إطار + برومبت حركة + نص الراوي + مدة ≤8 ثوانٍ؛ 7–8 لقطات لـ50–60 ثانية) — قراءة فقط بلا توليد

```sh
python3 studio.py build-storyboard --brief "قصة قصيرة عن الأمانة" --target-seconds 50
```

## `generate-clip`

ابدأ توليد مقطع من برومبت (يرجع job_id فورًا) ثم تابعه بـ check-job؛ المدد المدعومة 4/6/8/10 ثوانٍ، والنسبة الافتراضية 9:16

```sh
python3 studio.py generate-clip --prompt "مشهد سوق قديم" --aspect 9:16 --duration-seconds 8
```

## `check-job`

افحص مهمة توليد بالمعرّف مع انتظار حتى 45 ثانية (الافتراضي) — قراءة فقط

```sh
python3 studio.py check-job --job-id <id>
```

## `show-latest`

اعرض أحدث مخرج توليد (اختياريًا بنوع محدد عبر --kind) — قراءة فقط

```sh
python3 studio.py show-latest --kind video
```

## `daily`

أمر اليوم الواحد: إنتاج + فحص + مصغرة + نشر المنصتين + نص أول تعليق — افتراضيًا وضع تجريبي، والتنفيذ فقط مع --execute؛ ومسار Veo يطبع خطة المشاهد ويحفظها ويتوقف للموافقة (أو --auto-approve)، والكرون يمضي داخل السقف بلا توقف؛ وعند التنفيذ الفعلي يُخصم إنفاق Veo تلقائيًا من الرصيد المسجَّل بعد الموافقة على الخطة أو عند نشر فيديو Veo جاهز (لا خصم في التجريبي)؛ ومع --backend openreel التجميع عبر الوضع التلقائي لـOpenReel، ومع --grade PRESET تدرج لوني؛ الكابشن وأول تعليق يبدآن بسؤال المعضلة «اكتب 1 أو 2» بلا بوابة متابعة، والموعد بلا --slot حسب وقت اليوم، وتنبيه سقف Veo Lite 50/يوم وقدم الرصيد في الخطة الصباحية؛ وهوك وكابشن اليوم عبر studio-ai عند --execute (سياق قناة + كاش + حد جودة --ai-min-score افتراضيه 65 + fallback يدوي آمن عند فشل النموذج، والهوك على المصغرة) — التجريبي بلا إنفاق نموذج إلا بـ--ai للمعاينة، و--no-ai يوقفهما؛ وفي التجريبي تُطبع بعد الخطة عيّنة المشهد الأول (الكابشن الأول + أول جملة سرد + مدة المقطع + سرعة atempo) — بلا أي إنفاق

```sh
python3 studio.py daily --slot evening --dry-run
```

## `schedule`

مراقبة منشور مجدول ونشر أول تعليق عليه (العبرة + سؤال محيّر + موعد الجزء التالي) فور نشره — الوضع الوحيد حاليًا هو --watch؛ افتراضيًا وضع تجريبي يطبع الخطة والنص بلا قراءة وبلا تعليق، والتنفيذ فقط مع --execute

```sh
python3 studio.py schedule --watch --post-id <POST_ID> --story anza --moral "الظلم مهما طال ليله، الحق بيظهر." --question "لو كنت مكانه، كنت عملت إيه؟"
```

## `schedule --watch`

مراقبة منشور مجدول ونشر أول تعليق عليه (العبرة + سؤال محيّر + موعد الجزء التالي بالدعوة اللطيفة المعتمدة) فور نشره — يغلق ثغرة كروني النشر اللذين يتخطيان المنشورات المجدولة مسبقًا؛ افتراضيًا وضع تجريبي يطبع الخطة والنص بلا قراءة وبلا تعليق، والتنفيذ فقط مع --execute؛ وعند فشل التعليق يُعاد مرة واحدة فقط؛ وإن لم يكن المنشور منشورًا بعد فلا تعليق ويُعاد التشغيل لاحقًا

```sh
python3 studio.py schedule --watch --post-id 122132235897269645 --story anza --slot morning --moral "الظلم مهما طال ليله، الحق بيظهر." --question "لو كنت مكانه، كنت عملت إيه؟"
```

## `ab`

اختبار A/B: هوكان ومصغرتان لفيديو واحد + سجل الزوج — فيسبوك ويوتيوب بلا A/B أصلي، فالأداة تولّد النسخ وتتتبع المقارنة؛ ومع --cost-per-video N يسجّل تقدير تكلفة وحدات Veo لكل بديل؛ ومع --variants N (افتراضي 3) يولّد N نسخة هوك مرتبة بدرجة DNA مع الفائز (الأعلى درجة)؛ وكل نسخة تطبع تقدير تكلفتها (وحدات Veo + وقت ريندر + $0) مع --engine fast/lite (بعد تقاعد Fast في 5 ديسمبر استخدم lite) وفحص كفاية الرصيد المسجَّل؛ ومع --eval-set يقترح هوكات بديلة لفيديوهات مجموعة التقييم الثابتة (بذرة 20261122) ويقارنها بدرجات الأساس

```sh
python3 studio.py ab --video ~/workspace/videos/out.mp4 --hook-a "الهوك الأول" --hook-b "الهوك الثاني" --cost-per-video 120
```

## `ab-results`

قارن مشاهدات نسختي اختبار A/B بعد نشرهما (فيسبوك + يوتيوب)

```sh
python3 studio.py ab-results
```

## `update`

جلب آخر إصدار من GitHub وتطبيق الملفات المتغيرة فقط، مع نسخة احتياطية أولًا — config.yaml والأسرار والطابور وبيانات العملاء لا تُمسّ أبدًا

```sh
python3 studio.py update --dry-run
```

## `backup`

نسخة احتياطية zip: الإعداد + الطابور + طلبات العملاء + سجلات التشغيل — مع احتفاظ بآخر 7 نسخ فقط (الأقدم تُحذف تلقائيًا)، وكرون يومي تلقائي للنسخ يُبلَّغ فقط عند الفشل

```sh
python3 studio.py backup --keep 7
```

## `restore`

استرجاع الإعداد والطابور وطلبات العملاء من نسخة backup (ملف zip) — بنسخة أمان تلقائية من الحالة الحالية وتأكيد قبل الكتابة؛ والأسرار (توكن يوتيوب/client_secrets) لا تُستعاد أبدًا؛ ومع --file يُسترجع ملف «قبل التحديث» للتراجع من تحديث فاسد

```sh
python3 studio.py restore --backup backups/backup-20261122-084541.zip --dry-run
```

## `restore --backup`

استرجاع الإعداد والطابور وطلبات العملاء من نسخة backup — بنسخة أمان تلقائية من الحالة الحالية وتأكيد قبل الكتابة؛ والأسرار (توكن يوتيوب/client_secrets) لا تُستعاد أبدًا

```sh
python3 studio.py restore --backup backups/backup-20261122-084541.zip --dry-run
```

## `balance`

توقع رصيد Veo بالأيام: كم يوم يكفي + تاريخ النفاد + توصية — من الرصيد المسجَّل في الإعداد وليس حيًا من API — ويُعرض عمر الرقم دائمًا بجانب القيمة، ورصيد أقدم من 24 ساعة يُحذَّر منه، وعمر مجهول (بلا updated_at) أو أقدم من 7 أيام يُحذَّر منه صراحةً؛ ومع --record N --video NAME تسجيل إنفاق فعلي بعد توليد Flow (يسجَّل معه وقت التحديث)، و--history عرض السجل؛ ومع --cap N سقف إنفاق لكل توليد Veo (0 يلغي السقف) — أي توليد متوقع فوقه يُرفض تلقائيًا؛ ومع --set N ضبط الرصيد المسجَّل مع ختم وقت التحديث بتوقيت القاهرة الآن

```sh
python3 studio.py balance --cap 200
```

## `analyze-ref`

تحليل فيديو مرجعي لمنافس (الهوك وسرعة السرد والختام) — للتعلم فقط

```sh
python3 studio.py analyze-ref --url https://www.youtube.com/watch?v=...
```

## `publish`

نشر فيديو على فيسبوك (Reel) ويوتيوب معًا — أو --dry-run للمعاينة بلا نشر — ويفحص الكابشن أولًا (يرفض أي بوابة متابعة/تعليق) ويعرض الكابشن النهائي قبل النشر؛ ومع --schedule "YYYY-MM-DD HH:MM" (بتوقيت القاهرة) يجدول النشر على المنصتين بدل الفوري؛ ومع --platforms tiktok,instagram نشر إضافي على TikTok/Instagram (يتطلب توكنًا عبر tiktok-auth/instagram-auth — بلا توكن يُنشئ حزمة رفع يدوي؛ و--dry-run يتحقق من الحمولة كاملة قبل أي شبكة، وإنستغرام بلا معرّف حساب يُرفض بخطأ عربي)؛ ومع --generate-meta [--part N --parts M] يولّد العنوان والوصف والوسوم من نص القصة عبر سلسلة LLM مع بديل محلي؛ ومع --preflight فحص ما قبل النشر على يوتيوب فقط (التوكن + جلسة رفع بلا بايتات وبلا نشر)

```sh
python3 studio.py publish --video ~/workspace/videos/out.mp4 --title "العنوان" --schedule "2026-11-23 19:00" --dry-run
```

## `publish --preflight`

فحص ما قبل النشر على يوتيوب: صلاحية التوكن أولًا ثم إنشاء جلسة رفع قابلة للاستئناف بلا إرسال أي بايت من الفيديو وبلا نشر — فإن نجح يطبع «المسار يعمل من الـVM»، وإن فشل بخطأ SSL (بروكسي الـVM) يطبع رسالة الرفع اليدوي من YouTube Studio

```sh
python3 studio.py publish --video ~/workspace/videos/out.mp4 --title "العنوان" --preflight
```

## `version`

إصدار studio الحالي + حالة التحديث بجملة بسيطة (آخر مزامنة مسجلة محليًا بتاريخها وخطوة التحقق من تحديث أحدث)؛ و--json العالمي وثيقة JSON واحدة

```sh
python3 studio.py version
```

## `tiktok-auth`

إعداد نشر TikTok: يطبع الخطوات اليدوية الدقيقة (تطبيق مطوّر + موافقة Content Posting API) ويحفظ أي توكن يُعطى في ملف 600

```sh
python3 studio.py tiktok-auth
```

## `tiktok-bundle`

بناء حزمة رفع TikTok لمهمة متصفح: كابشن عربي + وسوم الترند + خطوات الرفع — بلا نشر من هنا

```sh
python3 studio.py tiktok-bundle --video ~/workspace/videos/out.mp4 --title "العنوان" --dry-run
```

## `tiktok-status`

حالة إعداد TikTok: الحساب المضبوط وطريقة الرفع (مهمة متصفح) وربط API

```sh
python3 studio.py tiktok-status
```

## `instagram-auth`

إعداد نشر Instagram: يطبع الخطوات اليدوية الدقيقة (حساب Business/Creator مربوط بصفحة فيسبوك + Graph API) ويحفظ أي توكن يُعطى في ملف 600

```sh
python3 studio.py instagram-auth
```

## `check`

فحص جودة فيديو قبل النشر (المدة والصمت والصوت والمقاس والشعار والنص والمنطقة الآمنة) — PASS/FAIL؛ وإن فشل الصمت فالإصلاح بأمر fix-audio؛ ومع --captions <مجلد ASS> يدقّق أيضًا تشكيل الكابشن العربي (حروف متصلة، RTL صحيح، بلا U+FFFD، والتفاف الكلمات الطويلة)؛ ومع بيان مصدر (<فيديو>.manifest.json) يضيف تأكيدات تغطية المشاهد وحدودها الآمنة (حد داخل كلمة منطوقة = فشل) وصوت كل عبارة، ويطبع حالة البيان؛ والعيّنة السلوكية (3 لقطات + معاينة 3ث في runs/samples/<الفيديو>/) لا تُستخرج إلا بـ--samples صراحة وبعد الحكم، بلا أثر على النجاح/الفشل؛ ومع --quick الفحوصات الأساسية الست كاملة مع تخطي الاستشاري المكلف (إيقاع/جودة صوت/تشابه)؛ ونتيجة الفحص تُحفظ في كاش بصمة خارج المستودع فيرجع الفحص الثاني لملف لم يتغير فورًا، و--no-cache يعطّل الكاش؛ ومع --avatar-image <صورة> يقارن نسبة أبعاد الفيديو بنسبة صورة الأفاتار (تحذير فقط، بلا أثر في كود الخروج — و--aspect-policy native/crop/pad/rotate)

```sh
python3 studio.py check --video ~/workspace/videos/out.mp4
```

## `fix-audio`

إصلاح فجوات الصمت في فيديو تلقائيًا (وصفة عائشة ج2: مزج صوت المشاهد الأصلي مكبَّرًا ليستقر ~-28 ديسيبل + ضجيج وردي خافت 0.05 تحت السرد) — المدة والنص والإيقاع بلا تغيير؛ ويُستدعى تلقائيًا في assemble عند فشل فحص الصمت؛ ومع --denoise إزالة ضجيج (afftdn) بعده، ومع --loudnorm تطبيع جهارة إلى -16 LUFS بعدهما

```sh
python3 studio.py fix-audio --video ~/workspace/videos/out.mp4
```

## `grade`

تدرج لوني على فيديو بـpreset جاهز عبر فلتر lut3d (الفيديو يُعاد ترميزه والصوت يُنسخ): warm دافئ ذهبي (هوية الصفحة) أو vivid أو cinematic أو soft — و--list-presets وحده يعرض المتاح (بلا --video)

```sh
python3 studio.py grade --video ~/workspace/videos/out.mp4 --preset warm
```

## `manifest`

توليد بيان مصدر لفيديو (العنوان والهوك والقصة والعبرة والمصدر + المشاهد والعبارات الموقَّتة + بصمة sha256) — يُكتب تلقائيًا مع كل فيديو يُنتَج؛ وفيديو جديد بلا بيان يُرفض في publish إلا مع --allow-missing-manifest؛ والفيديوهات القديمة (قبل v0.1.37) تحذير «legacy» فقط لا فشل

```sh
python3 studio.py manifest --video ~/workspace/videos/out.mp4
```

## `avatar-job`

تحقق من وظيفة أفاتار ناطق (LongCat) — أمر تحقق نحيف بلا موفر بعد (لا تشغيل على الـVM ولا دمج قبل نجاح اختبار Kaggle): مع --validate <وظيفة JSON> يتحقق (برومبت + صورة + صوت ≤300ث + para بمدتين متطابقتين + audio.kind=narration + الإعدادات) ويطبع أعلام ملف العتاد؛ ومع --template يطبع وظيفة مثال (برومبت أداء مولَّد — و--scene-type narration/dialogue/singing)؛ ومع --list-profiles يعرض الملفات الثلاثة (t4x2-int8 افتراضيًا، a100-bf16، rtx4090-int8) + أعلامها؛ وملاحظة: s_audio=4 قد يسبب احمرار الشفاه في النسخة غير المقطرة

```sh
python3 studio.py avatar-job --template
```

## `preview`

صفحة معاينة HTML لفيديو قبل النشر (إطارات 25/50/75% + مستوى الصوت + فحص الجودة + الكابشن + أول تعليق)

```sh
python3 studio.py preview --video ~/workspace/videos/out.mp4 --caption "..."
```

## `youtube-auth`

تبادل OAuth ليوتيوب لمرة واحدة (يفتح المتصفح للموافقة)

```sh
python3 studio.py youtube-auth
```

## `youtube-reauth`

إعادة الموافقة على يوتيوب (نفس تبادل OAuth في youtube-auth) — يُستخدم عندما يقترب توكن الاختبار من الانتهاء؛ وdoctor --accounts يحذّر عند ≤3 أيام ويخطئ عند ≤يومين

```sh
python3 studio.py youtube-reauth
```

## `client-run`

تنفيذ طلب فيديو عميل واحد من صفحة «طلب فيديو»

```sh
python3 studio.py client-run --order QS-123456
```

## `process-queue`

تنفيذ كل طلبات العملاء الجديدة دفعة واحدة

```sh
python3 studio.py process-queue
```

## `orders`

طلبات العملاء: list لعرض الطلبات (اختياريًا بحالة معينة)، وconfirm لتأكيد دفع طلب بعد التحقق من التحويل يدويًا، وtrial لحالة التجربة المجانية لعميل (تاريخ أول طلب وكم يومًا بقي من أول 30 يومًا)

```sh
python3 studio.py orders list
```

## `orders confirm`

تأكيد دفع طلب عميل بعد التحقق من التحويل يدويًا — الطلب بعد أول 30 يومًا من أول طلب لنفس العميل (برقم الواتساب) لا يُنتَج إلا بعدها؛ وطلبات أول 30 يومًا تجربة مجانية بلا حد لعدد الطلبات

```sh
python3 studio.py orders confirm QS-123456
```

## `orders trial`

حالة التجربة المجانية لعميل: تاريخ أول طلب وكم يومًا مجانيًا بقي له من أول 30 يومًا (بلا حد لعدد الطلبات)

```sh
python3 studio.py orders trial 01000000000
```

## `request`

اطلب فيديو بنص عادي — نص قصة كاملة يُستخدم كما هو، وموضوع قصير تُولَّد قصته عبر سلسلة LLM بأسلوب الصفحة ثم تُحفظ في الطابور ويُشغَّل خط الإنتاج؛ وبلا مشروع OpenMontage جاهز ينتهي الطلب بحالة queued صادقة

```sh
python3 studio.py request "رجل فقير وجد محفظة"
```

## `license`

حالة الترخيص وفترة التجربة (قراءة فقط) — مالك المشروع معفى، والتجربة 30 يومًا من أول تشغيل، وبعدها رخصة تجارية (أفراد 1000 / شركات 5000 جنيه)

```sh
python3 studio.py license
```

## `orders list`

عرض طلبات العملاء — اختياريًا بحالة معينة (مثال awaiting_payment لقائمة انتظار الدفع)

```sh
python3 studio.py orders list --status awaiting_payment
```

## `whisper-ass`

كابشنات ASS من faster-whisper (تجريبي — راجع WHISPER-TEST.md)

```sh
python3 studio.py whisper-ass --audio narration.wav --out captions.ass
```

## `srt-ass`

تحويل ملف SRT إلى ASS بنمط subs/ (خط Noto Naskh Arabic، محاذاة أسفل الوسط) — الكتل التالفة تُتخطى وتُحتسب

```sh
python3 studio.py srt-ass --srt captions.srt --out captions.ass
```

## `karaoke-ass`

كابشنات كاريوكي كلمة-بكلمة من الصوت

```sh
python3 studio.py karaoke-ass --audio narration.wav --out karaoke.ass
```

## `trim`

قص مقطع فيديو بلا إعادة ترميز (تنظيف مقاطع Veo قبل التجميع)

```sh
python3 studio.py trim --input clip.mp4 --out clip-cut.mp4 --start 0.5 --end 7.5
```

## `fx`

تركيبة MoviePy: Ken Burns + نص عربي متحرك على صورة

```sh
python3 studio.py fx --image cover.jpg --out clip.mp4 --text "الهوك"
```

## `clean-audio`

قص صمت الصوت الخام عبر Auto-Editor (أبدًا على السرد النهائي)

```sh
python3 studio.py clean-audio --input raw.wav --out clean.wav
```

## `seo-check`

فحص SEO قبل النشر: العنوان (≤100 حرفًا) + أول سطرين من الوصف (يحملان الوعد — هما مقتطف البحث) + الوسوم (≤15 وسمًا، للتوضيح فقط) + اختبار 3 استعلامات بحث يجب أن يفوز بها الفيديو — خروج 1 عند أي ملاحظة و0 عند السلامة

```sh
python3 studio.py seo-check --title "النجار الأمين | قصة حقيقية" --description "قصة حقيقية عن نجار فقير وجد ذهبًا وأعاده لصاحبه." --tags "قصص وعبر،قصص واقعية"
```

## `title-lint`

تدقيق العنوان والمصغرة كوحدة واحدة: القطع عند 60 حرفًا (سطح مكتب) و40 (موبايل)، والمصغرة لا تكرّر العنوان، و3 كلمات كحد أقصى على المصغرة، والعنصر الملموس (رقم أو اسم أو مكان)، وإشارات السبام — ومع --titles-file يرتّب عناوين من ملف بالأقل مشكلات (استشاري — خروج 0 دائمًا عند النجاح)

```sh
python3 studio.py title-lint --title "النجار الأمين | قصة حقيقية" --thumb "أمانة تنجي صاحبها"
```

## `hook-score`

تقييم الهوكات (أول 15 ثانية هي كل العمل): يؤكد النقرة ويفتح سؤالًا لا يُغلق ويثبت العائد — اكتب خمسة هوكات في ملف ويُبقى أفضل اثنين بالدرجات؛ والتقييم إرشادي (heuristic) لا تنبؤ بالمشاهدات

```sh
python3 studio.py hook-score --hook-file hooks.txt
```

## `viral-rank`

ترتيب فيديوهات بمضاعف كل فيديو على وسيط قناته الخاص (لا بالمشاهدات الخام) — القناة تحتاج 4 فيديوهات على الأقل وإلا تُتخطى؛ والناتج أول 5 بمضاعفاتها + صيغة عنوان كل منها + النمط المشترك الواحد

```sh
python3 studio.py viral-rank --videos-file videos.json --top 5
```

## `retention-read`

قراءة تصدير احتفاظ YouTube Studio (CSV): تسرب الهوك في أول 30 ثانية + المنحدرات (مع ما كان يُقال هناك عند توفر نص مكتوب) + انزلاق الثلث الأوسط — والناتج أكبر تسرب + تغيير واحد

```sh
python3 studio.py retention-read --csv retention.csv
```

## `channel-audit`

تدقيق قناة ينتهي في إصلاح واحد: آخر 10 عناوين كمجموعة (تشابه الشكل = مشكلة صيغة) + المصغرات بحجم الخلاصة (≤3 كلمات وبلا تكرار للعنوان) + أول 15 ثانية من أحدث الفيديوهات + إيقاع الرفع (دفعة ثم صمت أسوأ من الثبات) + شكل الاحتفاظ إن زُوّد تصديره — والناتج إصلاح واحد + 3 أشياء تعمل + ما لا يُفعل بعد

```sh
python3 studio.py channel-audit --titles-file titles.txt --hooks-file hooks.txt --dates-file dates.txt
```

## `trend-scout`

كشّاف ترندات أسبوعي على طريقة ViralMint: رتّب فيديوهات عامة بنسب الحفظ والمشاركة ومضاعف القناة (لا بالإعجابات الخام) وصنّف نمط هوك كل منها، واقترح إدخالات طابور — الاقتراحات لا تكتب في الطابور أبدًا، والرعب يُوسم «مستبعد» ولا يُقترح

```sh
python3 studio.py trend-scout --videos-file videos.json --top-n 5
```

## `scene-shorts`

قصّ فيديو طويل إلى أجزاء مشهدية عمودية 60–100 ثانية (مشاهد كاملة فقط — بلا قطع منتصف مشهد) مع شورت عمودي وكابشنات مزاحة لكل جزء + تقرير مقارنة (الفيديو الكامل مقابل الأجزاء)؛ والجزء غير المكتمل يُسجَّل ولا يُحذف — خروج 1 إن لم يُقصّ أي جزء مكتمل

```sh
python3 studio.py scene-shorts --video long.mp4 --scenes-file scenes.json --out shorts-dir
```

## `tiktok-check`

افحص شورتًا قبل نشره على TikTok: هوك 3 ثوانٍ (≥6) + كابشن (4 وسوم + عبرة + بلا رابط يوتيوب + بلا بوابة متابعة) + كلمة ترند + خطة الأسبوع (7 فيديوهات) — خروج 1 عند أي ملاحظة و0 عند السلامة

```sh
python3 studio.py tiktok-check --title "النجار الأمين | قصة حقيقية" --caption "..." --hook "ظلم أخاه وسرق ميراثه — فماذا فعل الله به؟"
```

## `script-check`

بوابة سكريبت نصية قبل الإنتاج (مرحلة السكريبت): هوك + عبرة + سؤال ختامي + 5–7 مشاهد + بلا بوابة متابعة + بلا موسيقى + نهايات معلنة للأجزاء — تمسك السكريبت الضعيف قبل صرف وحدات Veo؛ والمدة «غير مقاسة» بلا عبارات موقوتة أو صوت سرد

```sh
python3 studio.py script-check script.json --json
```

## `topic-brief`

موجز بحث لموضوع قبل الكتابة (مرحلة البحث): أنماط رابحة + هوكات ناجحة من مرشحي الترند + عناوين الطابور الحالية + زوايا غير مغطاة — نص جاهز لبرومبت الكتابة، والرعب مستبعد من المرشحين

```sh
python3 studio.py topic-brief --input brief-input.json --json
```

## `hook-title`

عنوان هوك كبير مكتوب في أول 3 ثوانٍ على شورت جاهز — التغيير الوحيد في ثوابت الصيغة بهذه الجولة (قرار 10:09): الكتلة في النطاق الأوسط فقط، أبدًا في الثلث العلوي أو منطقة الكابشنات؛ ومع --json يعرض المواصفة فقط بلا حرق

```sh
python3 studio.py hook-title --video short.mp4 --title "ظلم أخاه وسرق ميراثه — فماذا فعل الله به؟"
```

## `reliability-report`

تقرير موثوقية من سجلات تشغيل: معدلات الفشل إجمالًا ولكل نوع والزمن الأحمر وMTBF وMTTR — خروج 0 عند النجاح و2 على مدخل فاسد

```sh
python3 studio.py reliability-report --runs-json runs.json --window-days 30 --json
```

## `failure-classify`

صنّف نص فشل إلى بيئة أو كود أو خارجي أو غير معروف مع إشارات واقتراح خطوة تالية — واحد من --text أو --file إلزامي

```sh
python3 studio.py failure-classify --text "ModuleNotFoundError: No module named 'piper'" --json
```

## `incident-probe`

حقّق في حادثة من سياق JSON جاهز: سبب جذري محتمل + ثلاث فرضيات مختبَرة + أدلة مرتبطة + خطوات تالية — ومع --mask تُخفى الاقتباسات ونص الفشل في المخرجات (والـmapping في ملف فقط، لا يُطبع أبدًا)

```sh
python3 studio.py incident-probe --context-json incident.json --json
```

## `id-mask`

أخفِ معرّفات في نص (بريد/هاتف/أرقام طويلة) إخفاءً قابلًا للعكس مع mapping في ملف، أو أعد إظهارها بـ --unmask --mapping، أو احجب الأسرار نهائيًا بـ --redact بلا mapping

```sh
python3 studio.py id-mask --text "راسل ayman_201511@yahoo.com" --json
```

## `runbook-check`

افحص دفتر تشغيل (قراءة فقط — بلا أي إصلاح): دفتر مدمج بـ --runbook env-restore أو publish-failure، أو ملف بـ --runbook-file — خروج 1 إن فشلت أي خطوة و0 إن نجح الكل أو تُخطي فقط و2 على مدخل فاسد

```sh
python3 studio.py runbook-check --runbook env-restore --json
```

## `failure-drill`

درّب على عطل اصطناعي وتحقّق من أن الكشف يعمل (افتراضيًا كل الأعطال؛ أو --drill لعطل واحد) — خروج 1 إن فشل أي drill في الكشف و0 إن نجح الكل و2 على drill مجهول

```sh
python3 studio.py failure-drill --all --json
```

## `keyword-analyze`

حلّل كلمة مفتاحية: صعوبة 0–100 (0.60 منافسة + 0.40 قوة SERP) ومنافسة الموضوع ودرجات SERP من بيانات vidIQ يزوّدها المشغّل — بلا أرقام مخترعة، و«غير مقاس» عند غياب البيانات — واحد من --keyword أو --keywords-json

```sh
python3 studio.py keyword-analyze --keyword "قصص واقعية" --metrics-json metrics.json --json
```

## `content-optimize`

قيّم عنوانًا ووصفًا ونصًا ضد كلمة مفتاحية (درجة 0–100) — والنطاق الصحي 55–75: فوق 75 «مبالغ فيه — خطر حشو» بلا توصيات إضافة، وتحت 55 «يحتاج تحسين» مع العبارات الغائبة

```sh
python3 studio.py content-optimize --title "..." --keyword "قصص" --body-file body.txt --json
```

## `keyword-generate`

ولّد كلمات مفتاحية ذات صلة من بذرة بقوالب عربية من مجال القصص (بلا أحجام مخترعة — المجهول «غير مقاس»)، مع corpus اختياري من كلمات vidIQ ذات الصلة

```sh
python3 studio.py keyword-generate --seed "قصص" --corpus-json corpus.json --json
```

## `micro-niche`

ابحث عن تخصصات دقيقة قليلة المنافسة: درجة فرصة من المنافسة والحجم وفجوة تغطية مكتبتنا — أحكام «فرصة/ممكن/مزدحم/بلا طلب»، والحجم المجهول «غير مقاس» لا «بلا طلب»

```sh
python3 studio.py micro-niche --niches-json niches.json --library-json library.json --json
```

## `page-analyze`

حلّل صفحة/فيديو كاملة (عنوان + وصف + وسوم + مدة + رابط) بدرجة 0–100 وتقدير واقتراحات مرتبة بالأولوية — مكمّل لفحصي ما قبل النشر seo-check وtitle-lint لا مكرر لهما

```sh
python3 studio.py page-analyze --page-json page.json --json
```

## `fresh-keywords`

رتّب كلمات رائجة اليوم من بيانات ترند يزوّدها المشغّل (نمو حتى 70 نقطة + حجم حتى 30) — القديم في stale، والرعب/الغموض موسوم «مستبعد» ولا يُقترح أبدًا

```sh
python3 studio.py fresh-keywords --trends-json trends.json --days 7 --json
```

## `topical-authority`

قس سلطة مكتبة القصص الموضوعية على خريطة مواضيع المجال (12 موضوعًا): تغطية وعمق وسلطة 0–100 وفجوات (0–1 قصة) باقتراحات محتوى — تصنيف بالكلمات فقط

```sh
python3 studio.py topical-authority --library-json library.json --json
```

## `debug-config`

الإعداد الفعّال ومصدر كل قيمة (قراءة فقط) — مع --profile render/publish/review لعرض بروفايل بعينه، ومع --set KEY=VALUE لتجاوز قيمة من سطر الأوامر

```sh
python3 studio.py debug-config --profile render
```

## `quick`

أمر واحد: عنوان قصة ← فيديو قصير كامل بلا أسئلة وبلا نشر تلقائي — القصة تُولَّد عبر سلسلة LLM، ومع --publish يُنشر الفيديو بعد إنتاجه، ومع --allow-fallback تُستخدم قصة مدمجة من القوالب عند فشل LLM

```sh
python3 studio.py quick "النجار الأمين" --dry-run
```

## `expand-motion-prompts`

وسّع موجّهات حركة قصيرة من ملف JSON إلى موجّهات مفصلة (أمر صريح — بلا إنتاج فيديو)

```sh
python3 studio.py expand-motion-prompts --prompts prompts.json --out prompts-expanded.json
```

## `subscribe-cta`

دعوة اشتراك مكتوبة في آخر 3 ثوانٍ على شورت جاهز (النطاق الأوسط فقط) — ومع --json يعرض مواصفة الدعوة فقط بلا حرق، ومع --force تُطبَّق رغم وجود دعوة محروقة أصلًا

```sh
python3 studio.py subscribe-cta --video ~/workspace/videos/out.mp4
```

## `tiktok-long`

دمج فيديوهين في النسخة الطويلة اليومية لـTikTok (65–110 ث) + حزمة رفع — جزآ قصة واحدة («القصة كاملة»)، و--dry-run يفحص المدخلين ويطبع مجموع المدتين بلا دمج

```sh
python3 studio.py tiktok-long --video-a part1.mp4 --video-b part2.mp4 --title "القصة كاملة" --dry-run
```

## `approval`

مستويات الموافقة وحارس المراجعة: approval show يعرض المستوى والوضع والمنح، وapproval set يضبط المستوى (ask/edits/auto/full/custom) أو الوضع (normal/read-and-draft)، وapproval guidance إرشاد مراجعة لكل دور (≤2400 حرف، لا يمنح وصولًا)، وapproval breaker قاطع الرفض المتكرر (status/reset/deny — المقطوع يوقف الموافقة التلقائية)، وapproval parked صندوق الأسئلة غير المراقبة (list/resolve)

```sh
python3 studio.py approval breaker status
```

## `team`

ملف الفريق الإعلاني: team apply يطبع الخطة ثم يطبّق ملف team.yaml (مع --dry-run للخطة فقط)، وteam check يفحص هل سيتغيّر شيء (خروج 6 إن نعم)، وteam export يصدّر الحالة المحفوظة للفريق

```sh
python3 studio.py team export
```

## `routines`

سجل مواعيد الروتينات: routines ledger يعرض سطور السجل بحالة وسبب مفهومين، وroutines missed يلخّص المواعيد الفائتة بلغة بسيطة («لا شيء» إن لم يفت موعد)

```sh
python3 studio.py routines ledger
```

## `check-back`

متابعة مؤجلة لمرة واحدة: check-back add يضيف متابعة معلَّقة (مع --run-id و--worker و--in-minutes)، وlist يسردها، وcancel يلغيها

```sh
python3 studio.py check-back list
```

## `usage`

حدود الاستخدام: usage caps show يعرض الحدود والمجاميع الجارية، وusage caps set يضبط حدًا أو أكثر (0 يمسح الحد)

```sh
python3 studio.py usage caps show
```

## `models`

محركات النماذج: models list يسرد المحركات المسجلة، وmodels health يعرض صحة كل محرك

```sh
python3 studio.py models health
```

## `round-pack`

حزم الجولات: round-pack export يصدّر حزمة جولة إلى ملف .md واحد، وimport يستوردها بعد مراجعتها، وreview يراجع حزمة بلا كتابة

```sh
python3 studio.py round-pack review --pack pack.md
```

## `handoffs`

تسليمات المنسّق: handoffs list يسرد التسليمات وحالاتها

```sh
python3 studio.py handoffs list
```

## `keys`

المفاتيح — كتابة فقط: keys set يحفظ مفتاحًا بعد اختبار واحد (من ملف عبر --token-file، وأبدًا --token)، وtest يختبر مفتاحًا بلا حفظه، وrotate يدوّر مفتاحًا محفوظًا، وlist يسرد الأسماء والوجود فقط

```sh
python3 studio.py keys list
```

## `sentinel`

فاحص صحة يقرأ فقط: يقرأ مجلد البيانات ويكتب القضايا في مجلد إخراج منفصل (يرفض الكتابة داخل البيانات أو git) — فحص واحد مع --once، وملخص JSON مع --json

```sh
python3 studio.py sentinel --once
```

## `control`

سطح تحكم محدود: أفعال قراءة (status/list/show/health...) بلا هدف، وأفعال تعديل (publish/stop/pause/approve...) ترفض بلا --target صريح

```sh
python3 studio.py control status
```

## `inspect`

قراءات محدودة: inspect jobs يسرد مهام سجل التشغيل (مع تصفية --status و--limit)، وinspect runs يسرد مجلدات التشغيل في runs/

```sh
python3 studio.py inspect jobs
```

## `read-log`

اقرأ آخر مدخلات سجل التشغيل (الافتراضي runs/studio.log، وأقصى 200 مدخل)

```sh
python3 studio.py read-log --limit 50
```

## `search-log`

ابحث في سجل التشغيل عن عبارة (أقصى 100 مطابقة)

```sh
python3 studio.py search-log --query "فشل"
```

## `send-work`

سجّل تسليمًا جديدًا (عنوان + نوع run/batch/assemble/schedule + مصدر)

```sh
python3 studio.py send-work --title "تشغيل يومي" --kind run
```

## `wait-job`

انتظر مهمة حتى تنتهي (مهلة افتراضية 60 ثانية وفاصل استطلاع ثانيتان)

```sh
python3 studio.py wait-job --job-id <JOB_ID>
```

## `interrupt-job`

قاطع مهمة وشجرتها

```sh
python3 studio.py interrupt-job --job-id <JOB_ID>
```

## `switch-model`

تحقق من محرك نموذج قبل التبديل إليه

```sh
python3 studio.py switch-model --model gemini
```

## `wait`

انتظر مهمة مع أحداثها (مثل wait-job مع عرض الأحداث حتى 200)

```sh
python3 studio.py wait --job-id <JOB_ID>
```

## `events`

اقرأ أحداث مهمة (أقصى 200 حدث)

```sh
python3 studio.py events --job-id <JOB_ID>
```

## `brief`

الموجز اليومي: brief وحده = brief show يعرض حالة الموجز، وbrief dismiss يرفض صفًا منه (للمالك فقط)

```sh
python3 studio.py brief show
```

## `workers`

إيقاف العمال: workers pause/resume/stop لعامل واحد (--worker) أو لكل العمال (--all)

```sh
python3 studio.py workers pause --all
```

## `export`

صدّر حزمة تشخيصية لمهمة إلى مجلد (مع --force للسماح بمجلد غير فارغ — يحذف فقط ما في manifest)

```sh
python3 studio.py export --job <JOB_ID> --out diagnostics/
```

## `features`

مفاتيح المزايا: features list يسرد المفاتيح المعروفة وقيمها، وfeatures set يضبط مفتاحًا واحدًا (دمج لا استبدال)

```sh
python3 studio.py features list
```

## `triage`

فرز تعليقات/رسائل الصفحة: triage inbox يفرز عناصر من ملف JSON أو نص واحد

```sh
python3 studio.py triage inbox --text "تعليق جديد على الفيديو"
```

## `recipe`

وصفات خطوات متكررة: recipe save يحفظ وصفة جديدة (خطوات بصيغة «الاسم: الأمر...»)، وrun ينفّذها بالترتيب بلا نموذج (مع --dry-run للسرد فقط)، وlist يسرد المحفوظ

```sh
python3 studio.py recipe list
```

## `webhook`

مستقبل webhooks (مطفأ افتراضيًا): webhook serve يشغّله على 127.0.0.1:8800، وwebhook token يصدر رمزًا يُعرض مرة واحدة

```sh
python3 studio.py webhook token
```

## `setup`

إعداد أول تشغيل (مرة واحدة): يسجّل تاريخ أول تشغيل؛ وإعادة التشغيل ترجع التقرير نفسه بلا أي كتابة

```sh
python3 studio.py setup
```

## `router`

موجّه النماذج (القديم): router test اختبار توجيه واحد يرجع النموذج الافتراضي — أما الموجّه الحالي الكامل فهو model-router (توليد + ميزانيات + مراجعة ثانية + bakeoff)

```sh
python3 studio.py router test --task "كتابة قصة"
```

## `schema`

صدّر مخطط كل الأوامر JSON من المحلل الحي (الأوامر والأعلام ورموز الخروج) — مصدر الحقيقة الذي تُولَّد منه SKILL.md وتُفحص به التغطية

```sh
python3 studio.py schema
```

## `registry`

سجل الإضافات: registry list يسرد الخلفيات والمزودين والقوالب، وinfo يعرض إدخال إضافة واحدة، وhealth يفحص صحتها

```sh
python3 studio.py registry list
```

## `publish-meta`

ولّد بيانات نشر قصة (عنوان + وصف + وسوم) — مع --part/--parts لأجزاء القصة

```sh
python3 studio.py publish-meta --story "قصة النجار الأمين"
```

## `templates`

قوالب القصص: templates list يسردها، وshow يعرض قالبًا واحدًا، وoutline يبني مخطط مشاهد من قالب (عنوان + بطل + موقف)

```sh
python3 studio.py templates list
```

## `skillgen`

ولّد مرجع أوامر SKILL.md من المخطط الحي (skillgen --write) أو افحص انحرافه بلا كتابة (skillgen --check — خروج 1 عند انحراف)

```sh
python3 studio.py skillgen --check
```

## `groups`

مجموعات الأوامر الثماني (فيديو/صوت/نشر/نمو/ذكاء/موثوقية/فريق/ميتا) تغطي الأوامر الـ195 كلها — groups list يسردها وأوامرها الحاضرة في المخطط، وgroups show يعرض أوامر مجموعة واحدة (اكتشاف عبر المخطط)، والأوامر التجريبية معلَّمة «(تجريبي)» في العرض وفي JSON

```sh
python3 studio.py groups list
```

## `contract`

عقد اختبار مكشوف: مخطط + مجموعة تقييم + انحراف توثيق + doctor — بلا المجموعة الكاملة (مهلة فحص doctor الافتراضية 120 ثانية)

```sh
python3 studio.py contract
```

## `capabilities`

ملف القدرات: حدود التشغيل الهشّة وحالتها — capabilities list يسرد كل القدرات، وshow يعرض قدرة واحدة، وcheck يتحقق أن أوامر القدرات موجودة في المخطط

```sh
python3 studio.py capabilities list
```

## `clip-rank`

رتّب مرشحات خط قص بمُقيّم المقاطع (هوك/اكتفاء ذاتي/ذروة قيمة) من نوافذ ومشاهد وعبارات موقَّتة JSON — مع --top لأعلى N مقاطع و--compare لعرض الدرجة القديمة مقابل الجديدة

```sh
python3 studio.py clip-rank --video long.mp4 --windows windows.json --top 3
```

## `round-state`

ملف حالة جولة: round-state init ينشئ ملف حالة جديدة، وupdate يحدّث مهمة واحدة (مسار الكتابة الوحيد)، وshow يعرض الحالة والمهام، وresume يطبع بقية DAG (المهام غير المنجزة بملفاتها واعتمادياتها)

```sh
python3 studio.py round-state show
```

## `caption-templates`

عاين قوالب الكابشن لكل منصة (فيسبوك/يوتيوب/TikTok) من عنوان ونص كابشن وعبرة — أو منصة واحدة مع --platform

```sh
python3 studio.py caption-templates --title "الهوك" --caption "نص المقطع"
```

## `publish-guard`

حارس النشر: publish-guard check يفحص أصلًا قبل النشر، وverify يتحقق بعد النشر بإعادة قراءة المنشور، وwatch يراقب مواعيد النشر وينبّه على الفشل الجديد، وmatrix مصفوفة تغطية (أصل × منصة/فحص) وفجوات لم يُصَل إليها

```sh
python3 studio.py publish-guard watch
```

## `review-draft`

راجع مسودة بقرار صريح (approve | fix | reject) مع ملاحظة اختيارية — الرفض بلا بوابة ملزِمة تحذير مسجَّل لا يوقف كرونًا حتى يقرر المستخدم غير ذلك

```sh
python3 studio.py review-draft --draft-id <id> --decision approve
```

## `release-guard`

حارس الإصدار: مسح الملفات المشحونة بحثًا عن هوية الباني وبيانات الإصدار (مع --identity لهوية إضافية و--aapt2 لفحص إصدار APK)

```sh
python3 studio.py release-guard lib/
```

## `workflow-check`

تحقق ذاتي من ملفات سير عمل GitHub Actions (الافتراضي: .github/workflows/*)

```sh
python3 studio.py workflow-check
```

## `dep-audit`

تدقيق تبعيات بايثون مقابل requirements.txt (الملف الافتراضي requirements.txt)

```sh
python3 studio.py dep-audit
```

## `apk-audit`

فحص APK ساكن قبل التسليم بلا شبكة وبلا تنفيذ: كشف توقيع Android Debug، الصلاحيات الخطرة وREQUEST_INSTALL_PACKAGES، المكونات المصدّرة، debuggable/allowBackup/النص الصريح، ومعماريات المكتبات الأصلية — خروج 1 عند حرج، و--strict يجعل التحذيرات تُسقط الفحص، و--json وثيقة واحدة

```sh
python3 studio.py apk-audit app.apk --strict
```

## `token-pool`

مخطط الرصيد اليومي الموحّد: catalog كتالوج مهام وتكاليفها، وpools مجمّعات مجانية ومحلية وVeo بسقف المستخدم، وplan خطة يوم TASK=N هل تدخل في المجاني مع اقتراح بديل محلي قبل أي إنفاق — تخطيط قراءة فقط بلا تنفيذ ولا شراء

```sh
python3 studio.py token-pool plan story=3 video-clip=5
```

## `relay-kit`

عدة ترحيل آمن بأنماط مسح agx من الصفر (الأداة مرفوضة: كوكيز جوجل ومضاعفة حصة): token-mint/token-verify توكنات HMAC قصيرة العمر مقيدة النطاق readonly/write وCIDR وقابلة للإلغاء والمفتاح الرئيسي ممنوع في الروابط، وorigin-check حارس أصل ضد CSRF، وpoll-plan خطة استطلاع مرحّلة بتراجع أسي بلا حرق حصة الرئيسي، وtask-state بوابة موافقة مهام لا تمر إلا بتأكيد بشري، وconfig-merge دمج mcpServers آمن بمعاينة وundo، وcode-block وtranslate بين بروتوكولات OpenAI/Anthropic/Gemini — السر من QISAS_RELAY_SECRET فقط

```sh
python3 studio.py relay-kit poll-plan --minutes 30
```

## `arabic-text`

محرك النص العربي: تطبيع وعزل BiDi واقتطاع آمن وفحص RTL — --normalize للطبع بعد التطبيع، و--isolate لعزل المقاطع اللاتينية، و--truncate للاقتطاع على حدود الغرافيم (افتراضي 100 حرف)، و--check لفحص قواعد RTL

```sh
python3 studio.py arabic-text --check "قصة النجار الأمين"
```

## `model-router`

موجّه النماذج (الحالي): model-router generate يولّد نصًا عبر generate() — وعند رفض النموذج معلمة temperature صراحةً يعيد المحاولة مرة عند المزود نفسه بلا المعلمة ويتعلمها (تخفيض معلمات؛ التعطيل QISAS_NO_PARAM_DOWNGRADE=1، ولا إعادة عند 429) — وbudget مخطط الميزانية قبل التنفيذ، وusage ملخص استخدام اليوم لكل مزود، وreview يراجع فصلًا بمزود ثانٍ في جولة واحدة، وbakeoff يقارن مهمة بطبقة تحقق وبدونها بحكم أعمى

```sh
python3 studio.py model-router usage
```

## `studio-ai`

نموذج مساعد الاستوديو: studio-ai ask ينفّذ مهمة (story قصة/hook هوك/caption كابشن/novel رواية/analytics تحليل أرقام/code كود) بتوجيه gemini-lite أساسيًا وnemotron بديلًا مجانيًا عند فشل موثّق فقط (عند 429 توقف بلا تبديل مزود)، و--private للمحلي وحده بلا رجوع سحابي، و--uncensored-local لمهمة مشروعة رفضتها السحابة عبر محلي مزال الرفض ببوابة heretic --lawful-personal-use (شخصي مشروع فقط، بلا تنزيل تلقائي)؛ وask يقبل --no-context لتعطيل حقن السياق المحفوظ و--cache لكاش النتائج (لا للخاص/مزال الرفض) و--min-score N حد جودة يعيد المحاولة مرة دونه و--template ID مع --template-var k=v متكررًا؛ وcompare يقارن مزودين (--providers a,b) بالمقياس الحتمي ويعلن الفائز ودرجته، وbatch ينفّذ برومبتات ملف (أسطر أو JSON) بعدّادات ناجح/فاشل، وquota حصة اليوم وحدودها وتحذيرها، وdecisions آخر قرارات التوجيه (--limit)، وcontext يعرض السياق المحفوظ و--set k=v يحفظه؛ وtasks/route خطط بلا إرسال، وusage سجل الاستخدام المحلي، وscore تقييم مخرجات 0–100، وheretic-plan إعداد config، وrefusal-check تحقق زوال الرفض؛ و--json العالمي قبل الأمر وثيقة واحدة لكل فرع

```sh
python3 studio.py studio-ai ask --task hook --prompt "هوك لقصة نجار أمين"
```

## `studio-ai compare`

مقارنة مزودين فأكثر على البرومبت نفسه بالمقياس الحتمي وإعلان الفائز ودرجته

```sh
python3 studio.py studio-ai compare --task hook --prompt "..."
```

## `studio-ai batch`

تنفيذ برومبتات كثيرة لمهمة واحدة من ملف (سطر لكل برومبت أو JSON) بعدّادات ناجح/فاشل

```sh
python3 studio.py studio-ai batch --task hook --file prompts.txt
```

## `studio-ai quota`

حصة اليوم: عدّ الاستخدام والحدود والتحذير إن اقترب النفاد

```sh
python3 studio.py studio-ai quota
```

## `studio-ai decisions`

آخر قرارات التوجيه المسجلة

```sh
python3 studio.py studio-ai decisions --limit 10
```

## `studio-ai context`

سياق الاستوديو المحفوظ: عرض افتراضيًا، و--set k=v للحفظ

```sh
python3 studio.py studio-ai context
```

## `stock-dashboard`

لوحة مخزون المحتوى: مخزون الروايات والفيديوهات والمقالات + تاريخ نفاد + تنبيه دون 7 أيام — ومع --providers قسم المزودين (استخدام النماذج + بطاقات الصحة)

```sh
python3 studio.py stock-dashboard --providers
```

## `comment-triage`

فرز التعليقات: جلب + تصنيف + ملف مراجعة صباحي — من منشور فيسبوك (--post-id) أو فيديو يوتيوب (--video-id)

```sh
python3 studio.py comment-triage --post-id 123
```

## `trend-radar`

رادار ترندات يوتيوب + أفكار قصص (بحث واحد لكل تشغيل) — ومع --ideas قائمة القصص فقط، ومع --top-n عدد المرشحين

```sh
python3 studio.py trend-radar --ideas
```

## `code-graph`

رسم الكود المعرفي: عقد وحواف من ast لجذر الشجرة (الناتج الافتراضي runs/code-graph.json)

```sh
python3 studio.py code-graph
```

## `ops`

أدوات التشغيل: ops status يلخّص الجدول والمخزون والمعلّق، وops pending للقرارات المعلقة (سرد/إضافة/حلّ)، وops remind يذكّر قبل موعد بقائمة فحص المشاهد

```sh
python3 studio.py ops status
```

## `help-ar`

هذه المساعدة بالعربية — افتراضيًا ملخص (أوامر البداية + المجموعات الثماني، والأوامر التجريبية الستة مخفية)، ومع --group <مجموعة> مساعدة مجموعة واحدة فقط (video/audio/publish/growth/ai/reliability/team/meta)، ومع --all كل أمر ووظيفته ومثال عليه بما فيه التجريبي معلَّمًا، ومع اسم أمر (help-ar daily) مساعدة ذلك الأمر وحده

```sh
python3 studio.py help-ar --group video
```

## `caption-qc`

بوابة بنية الكابشن: فحص خط زمني لملف ASS/SRT (تغطية/فجوات/ذيل/عبارات صفرية) قبل الحرق — فشلها يحجب، و--disable تعطيل معلن، و--quarantine يحجر المرفوض؛ وتعمل تلقائيًا داخل check وpublish عند وجود ملف شقيق

```sh
python3 studio.py caption-qc --file caps.ass --duration 55
```

## `notify-outbox`

صندوق صادر الإشعارات: list للمعلقة وdead للميتة وretry لتسليم المستحق بإعادة تصاعدية وenqueue لإضافة — إشعار فشل تسليمه لا يضيع

```sh
python3 studio.py notify-outbox retry
```

## `quote-video`

فيديو اقتباس صامت 1080×1920 (6–8 ثوانٍ، بلا صوت) فوق رسمة قصة، برقم الاقتباس من البنك

```sh
python3 studio.py quote-video --quote 5 --illustration story.jpg --out quote-05.mp4
```

## `trend-watch`

مراقبة ترند/منافسين: قصص رائجة جديدة من قائمة فيديوهات عامة، بفلتر كلمات مقتبسة وإزالة تكرار مقابل الطابور — لاستلهام قصص أصلية، بلا تنزيل

```sh
python3 studio.py trend-watch --videos-file trends.json --queue-file queue.md --keywords "قصة حقيقية"
```

## `yt-research`

بحث يوتيوب نظيف: questions تعدين أسئلة الجمهور من تعليقات تملكها، transcript هضم نص SRT/VTT بالتوقيت، quota دفتر حصص، وsearch/channel/video/comments عبر YouTube Data API الرسمية بمفتاحك YOUTUBE_API_KEY (بحث ضاربة بسرعة المشاهدات، بيانات قناة وأحدث فيديوهاتها مع --outliers، أهم تعليقات مع --questions) — بلا وسيط جمع ولا حساب عند طرف ثالث

```sh
python3 studio.py yt-research search --query "قصص وعبر" --max 10
```

## `metrics-board`

لوحة أرقام موحدة: show يوتيوب حيًا بالمفتاح الرسمي + فيسبوك قراءة فقط عبر facebook-cli + تيك توك من أحدث سجل تحليل يومي في تقرير عربي واحد، pre-upload تحليل قناتك (metrics.youtube_channel في config.yaml؛ بلا إعداد «غير مضبوط») قبل الرفع (أحدث فيديو ومعدل مشاهدات/يوم وشواذ بمضاعف الوسيط) بدفتر حصة وسقف استوديو يومي 1000 وحدة (قناة=3، بحث=100) لا يوقف النشر عند أي فشل، quota حالة حصة اليوم، وalert تنبيه تراجع أسبوعي (مقارنة مشاهدات فيسبوك ووسيط يوتيوب بلقطة قبل ~7 أيام من سجل خارج المستودع، حد افتراضي -30%، وبلا أساس «لا أساس للمقارنة») يظهر أيضًا داخل show — غير المتاح يُسمّى بسببه بلا أرقام مخترعة

```sh
python3 studio.py metrics-board pre-upload
```

## `board`

لوحة مهام بالأدلة: add/list/show/comment/transition/claim/status/attach/artifacts/read-artifact/watchdog — قراءات مضغوطة بمؤشرات صريحة، انتقال للمراجعة بأدلة منشورة معنونة بالمحتوى بإصدارات لا تُستبدل، وتنسيق هادئ لا يوقظ القائد إلا لحاجب أو مراجعة

```sh
python3 studio.py board list --state doing
```

## `run-policy (تجريبي)`

سياسات تشغيل غير مراقب: attendance فصل الموافقة عن الإجابة بقاعدة ثابتة مسجلة، exit-code عقد مستقر، retry تصنيف عابر/دائم بانتظار متصاعد، trust-check جذور موثوقة، url-check قائمة سماح مضيفين دقيقة، spill حد نتيجة أداة مع سكب الكامل، autonomy سلّم استقلالية مكتسبة، turn-summary

```sh
python3 studio.py run-policy attendance --kind approval --attendance auto
```

## `governance`

حوكمة وكلاء محلية: policy-check منح أدوات لكل بوت/دور/شخص/فريق الأشد يفوز، access-request/list/decide طلبات وصول بقرار بشري وانتهاء، spend-report إنفاق لكل بُعد بحدود يوم/أسبوع/شهر، audit-export تصدير تدقيق CEF للـSIEM بأسرار محجوبة، retention-plan خطة حذف جافة، ai-label/verify وسم شفافية محتوى مولّد بالذكاء، skill-proposals اقتراح مهارات من نجاح متكرر باعتماد بشري

```sh
python3 studio.py governance policy-check --file rules.json --tool publish --subjects bot=ناشر,role=محرر
```

## `flow-graph (تجريبي)`

رسم حالة تصريحي محلي: validate فحص تجميع (مدخل/أهداف/مخفّضات)، run تشغيل بخطوات فائقة وقنوات بمخفّضات دمج وحواف شرطية وتفريع send فوق قائمة، resume استئناف مقاطعة بشرية بقيمة، history نقاط حفظ الخيط، fork سفر زمني بتفرّع من خطوة — بلا شبكة وبلا تنفيذ أوامر

```sh
python3 studio.py flow-graph run --spec graph.json --thread t1 --input '{"items":[1,2]}'
```

## `agent-ui (تجريبي)`

أنماط واجهة وكيلة: events فحص تدفق أحداث وكيل-مستخدم وإعادة بناء الحالة، diff/apply دلتا حالة مشتركة، spec تحقق واجهة توليدية ضد كتالوج مكونات مسجلة فقط، context سياق قابل للقراءة بصلاحية زمنية، trajectories اقتراحات مهارات من مسارات ناجحة متكررة بأدلة لمراجعة بشرية، suggestions رقائق من الحالة والإجراءات المتاحة، protocol فحص تدفق AG-UI الرسمي (31 نوعًا بالمعرفات ونتائج success/interrupt/cancelled ونموذج معالجة المجهول/المشوّه)، patch دلتا RFC 6902 ذرية، run-input تحقق مدخل التشغيل، resume-check تغطية المقاطعات، capabilities إعلان قدرات، version تفاوض إصدار، usage محاسبة رموز، messages مصالحة لقطة رسائل، downgrade تخفيض بلا اختراع معنى، sse إطارات نقل

```sh
python3 studio.py agent-ui events --file run-events.jsonl
```

## `mcp-kit (تجريبي)`

أنماط MCP محلية: discover بيان اكتشاف server/discover بتلميحات أدوات (قراءة/تدمير/تكرار/عالم مفتوح)، resource-match قوالب موارد URI بمتغيرات، prompt قوالب بوسائط معلنة فقط، elicitation-check مخطط استنباط مقيد بلا أسرار أبدًا، paginate ترقيم بمؤشر معتم، structured-check محتوى مهيكل ضد مخطط خرج، list-diff فرق قوائم لإشعار list_changed

```sh
python3 studio.py mcp-kit discover
```

## `boundary (تجريبي)`

سياسة حدود بسياق كامل: check قرار forbid قبل permit فشل مغلق مع قاعدة الرفض مسماة، what-if محاكاة قواعد مرشحة على حالات قبل اعتمادها، endpoint-check فحص نقطة نهاية وكيل (خاص مرفوض إلا بقائمة سماح دقيقة وعنوان اعتماد سحابة مرفوض دائمًا)، classify تصنيف أداة والمجهولة كتابة

```sh
python3 studio.py boundary check --file rules.json --context tool=publish,initiator=routine
```

## `routine-guard (تجريبي)`

حارس روتينات مجدولة: add/list/record/enable/disable — أرضية فاصل 15 دقيقة وسقف 20 روتينًا مفعّلًا و10 إخفاقات متتالية تطفئ الروتين حتى إعادة تفعيل بشرية

```sh
python3 studio.py routine-guard add --name daily-check --interval 60
```

## `teach`

تعليم إجراء وتسليم تحكم: record خطوات مسودة لا تُعتمد إلا بـapprove بشري، show/list، handover-request/take/release/status عند جدار دخول، guard يرفض أفعال البوت أثناء قيادة الإنسان ولا يركنها

```sh
python3 studio.py teach record --name claim --steps 'اقرأ الإيصال;قارن بالسياسة'
```

## `settings`

مركز إعدادات مجمّع للعرض (ذكاء/فيديو/نشر/مسارات) — الأسرار محجوبة دائمًا؛ و--group لمجموعة واحدة

```sh
python3 studio.py settings --group "النشر والحسابات"
```

## `transcode`

ترميز فيديو بسلسلة مسارات احتياطية libx264 ثم libx265 ثم mpeg4 مع سجل محاولات وتحقق ffprobe

```sh
python3 studio.py transcode --video in.mp4 --out out.mp4
```

## `compress-output`

ضغط مخرجات أمر مطوّل (ملف أو stdin) إلى ملخص حتمي يبقي الفشل والعدّادات ويحذف ضجيج النجاح — و--command يفحص قائمة سماح القراءة/البناء/الاختبار، و--detail يعلن raw_needed إن حُذف التفصيل

```sh
python3 studio.py compress-output --file suite.log --command "python3 -m unittest"
```

## `tools-compact`

اكتشاف أدوات مضغوط لاقتصاد السياق: list أسماء كل الأوامر، وdescribe تفصيل أمر واحد، وinstructions تعليمات الأوامر الأساسية فقط

```sh
python3 studio.py tools-compact describe doctor
```

## `puppet`

دمية ستيكمان ثنائية الأبعاد: poses الأوضاع الخمسة، وrender إطارات PNG عبرها مع beauty/identity/qa.json — QA الآلي للمراجعة البصرية فقط ولا يعني قبولًا

```sh
python3 studio.py puppet render --out-dir runs/puppet
```

## `stage-gate`

بوابة إنتاج مرحلية بحالة محفوظة (runs/stage-gate.json): doctor ثم validate ثم preview ثم approve ثم render — تغيير العينة أو الإعدادات بعد الاعتماد يُبطل الموافقة ويرجع الحالة إلى preview

```sh
python3 studio.py stage-gate status
```
