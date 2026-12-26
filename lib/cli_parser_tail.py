#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""تعريفات محلّل آخر 62 أمرًا (تقسيم studio.py، 2026-12-26).

نُقلت هذه التعريفات حرفيًا من نهاية بناء المحلّل في
``studio.main()`` إلى هنا حتى يبقى ``studio.py`` تحت حد
900KB لدفعات push-files، بلا أي تغيير سلوك: تُستدعى
``register_tail_commands`` من النقطة نفسها وبنفس الترتيب،
فتبقى أسماء الأوامر وخياراتها ونصوص مساعدتها وقيمها
الافتراضية كما كانت تمامًا (يتحقق ذلك بمقارنة مخطط
الأوامر ومساعدة help-ar --all قبل النقل وبعده).
"""
import argparse


def register_tail_commands(sub, parser_class):
    """سجّل آخر 62 أمرًا على ``sub`` بنفس ترتيبها الأصلي."""
    ArabicArgumentParser = parser_class
    # أوامر جولة Hermes (v0.1.66): مُقيّم مقاطع + ملف حالة جولة +
    # قوالب كابشن لكل منصة — أغلفة رقيقة فوق lib/clip_evaluator
    # وlib/round_state وlib/caption_templates (بلا منطق جديد).
    p = sub.add_parser("clip-rank",
                       help="رتّب مرشحات خط قص بمُقيّم المقاطع "
                            "(هوك/اكتفاء ذاتي/ذروة قيمة)")
    p.add_argument("--video", required=True,
                   help="مسار الفيديو الطويل — تسمية مصدر المقطع "
                        "فقط (لا يُقرأ الفيديو)")
    p.add_argument("--windows", default=None,
                   help="ملف JSON بنوافذ مرشحة: قوائم [بداية، نهاية، "
                        "ثواني كلام] أو قواميس start/end")
    p.add_argument("--scenes", default=None,
                   help="ملف JSON بخطة مشاهد: قاموس {parts: [...]} "
                        "أو قائمة أجزاء")
    p.add_argument("--phrases", default=None,
                   help="ملف JSON بعبارات موقَّتة {start, end, text}")
    p.add_argument("--segments", default=None,
                   help="ملف JSON بمقاطع كلام [بداية، نهاية] لدرجة "
                        "الأساس (اختياري)")
    p.add_argument("--top", type=int, default=None,
                   help="أعلى N مقاطع فقط (الافتراضي: الكل)")
    p.add_argument("--compare", action="store_true",
                   help="اعرض الدرجة القديمة مقابل الجديدة جنبًا "
                        "إلى جنب")
    p = sub.add_parser("round-state",
                       help="ملف حالة جولة: إنشاء/تحديث/عرض/استئناف")
    p.add_argument("--file", default="round-state.json",
                   help="ملف حالة الجولة JSON — قبل الأمر الفرعي "
                        "(الافتراضي: round-state.json)")
    _sp = p.add_subparsers(dest="round_state_cmd", required=True, parser_class=ArabicArgumentParser)
    p = _sp.add_parser("init", help="أنشئ ملف حالة جولة جديدة")
    p.add_argument("--round", required=True, help="اسم الجولة")
    p.add_argument("--tasks", default=None,
                   help="ملف JSON بقائمة المهام {id, title, owner, "
                        "files?, depends_on?}")
    p = _sp.add_parser("update",
                       help="حدّث مهمة واحدة (مسار الكتابة الوحيد)")
    p.add_argument("--task", required=True, help="معرّف المهمة")
    p.add_argument("--status", required=True,
                   choices=["مخطط", "جارٍ", "منجز", "محظور"],
                   help="الحالة الجديدة")
    p.add_argument("--result", default=None,
                   help="ملف JSON بالنتيجة (منجز: {summary, report, "
                        "tests}؛ محظور: {blocked_by, reason})")
    p.add_argument("--note", default="", help="ملاحظة")
    _sp.add_parser("show", help="اعرض حالة الجولة ومهامها")
    _sp.add_parser("resume",
                   help="اطبع بقية DAG: المهام غير المنجزة بملفاتها "
                        "واعتمادياتها")
    p = sub.add_parser("caption-templates",
                       help="عاين قوالب الكابشن لكل منصة (فيسبوك/"
                            "يوتيوب/TikTok)")
    p.add_argument("--title", required=True,
                   help="عنوان المقطع (الهوك)")
    p.add_argument("--caption", required=True, help="نص المقطع")
    p.add_argument("--moral", default="",
                   help="العبرة (تظهر في يوتيوب وTikTok)")
    p.add_argument("--platform",
                   choices=["facebook", "youtube", "tiktok"],
                   default=None,
                   help="منصة واحدة (الافتراضي: القوالب الثلاثة معًا)")
    # أوامر جولة Ibrahim (v0.1.67) — أغلفة رقيقة فوق وحدات
    # lib/ الجديدة (بلا منطق جديد).
    p = sub.add_parser("publish-guard",
                       help="حارس النشر: فحص قبل النشر / تحقق "
                            "بعد النشر / ناظر مواعيد")
    _sp = p.add_subparsers(dest="publish_guard_cmd", required=True, parser_class=ArabicArgumentParser)
    p = _sp.add_parser("check", help="افحص أصلًا قبل النشر")
    p.add_argument("--runs-dir", default=None,
                   help="مجلد runs (الافتراضي: runs/ في الاستوديو)")
    p.add_argument("--platform", required=True,
                   choices=["facebook", "youtube", "tiktok",
                            "instagram"], help="منصة النشر")
    p.add_argument("--video", required=True,
                   help="مسار ملف الفيديو")
    p.add_argument("--caption", required=True, help="نص الكابشن")
    p.add_argument("--image", required=True,
                   help="مسار الصورة التوضيحية")
    p.add_argument("--title", default=None, help="عنوان الفيديو")
    p.add_argument("--description", default=None,
                   help="وصف الفيديو (يوتيوب)")
    p.add_argument("--tag", action="append", default=[],
                   dest="tags", help="وسم (يُكرَّر)")
    p.add_argument("--page-id", default=None,
                   help="معرّف صفحة فيسبوك")
    p.add_argument("--token", default=None,
                   help="توكن المنصة (يوتيوب — عند الحاجة)")
    p = _sp.add_parser("verify",
                       help="تحقق بعد النشر بإعادة قراءة المنشور")
    p.add_argument("--runs-dir", default=None,
                   help="مجلد runs (الافتراضي: runs/ في الاستوديو)")
    p.add_argument("--platform", required=True,
                   choices=["facebook", "youtube", "tiktok",
                            "instagram"], help="منصة المنشور")
    p.add_argument("--post-id", required=True,
                   help="معرّف المنشور المنشور")
    p.add_argument("--caption", default=None,
                   help="الكابشن المتوقع")
    p.add_argument("--title", default=None,
                   help="العنوان المتوقع")
    p.add_argument("--description", default=None,
                   help="الوصف المتوقع")
    p.add_argument("--expected-file", default=None,
                   help="ملف JSON بالمتوقع {caption/title/"
                        "description}")
    p = _sp.add_parser("watch",
                       help="راقب مواعيد النشر ونبّه على الفشل الجديد")
    p.add_argument("--runs-dir", default=None,
                   help="مجلد runs (الافتراضي: runs/ في الاستوديو)")
    p.add_argument("--slot", action="append", default=[],
                   help="موعد HH:MM (يُكرَّر؛ الافتراضي: مواعيد "
                        "الحارس الأربعة)")
    p = _sp.add_parser("matrix",
                       help="مصفوفة تغطية (أصل × منصة/فحص) "
                            "وفجوات لم يُصَل إليها")
    p.add_argument("--runs-dir", default=None,
                   help="مجلد runs (الافتراضي: runs/ في الاستوديو)")
    p.add_argument("--asset", action="append", default=[],
                   required=True,
                   help="معرّف أصل (يُكرَّر)")
    p.add_argument("--check", action="append", default=[],
                   help="فحص/منصة (يُكرَّر؛ الافتراضي: منصات "
                        "PLATFORMS)")
    # أوامر جولة AlphaCLI (الدفعة ب — ربط CLI فقط، بلا منطق
    # جديد: أغلفة رقيقة فوق وحدات lib/ الجديدة).
    p = sub.add_parser("release-guard",
                       help="حارس الإصدار: مسح الملفات المشحونة "
                            "بحثًا عن هوية الباني وبيانات الإصدار")
    p.add_argument("paths", nargs="+",
                   help="ملفات أو مجلدات للفحص")
    p.add_argument("--identity", action="append", default=[],
                   help="هوية باني إضافية للمسح (تُكرَّر)")
    p.add_argument("--aapt2", default=None,
                   help="مسار ثنائي aapt2 لفحص إصدار APK")
    p = sub.add_parser("workflow-check",
                       help="تحقق ذاتي من ملفات سير عمل "
                            "GitHub Actions")
    p.add_argument("paths", nargs="*", metavar="WORKFLOW",
                   help="ملفات workflow لفحصها (الافتراضي: "
                        ".github/workflows/*)")
    p = sub.add_parser("dep-audit",
                       help="تدقيق تبعيات بايثون مقابل "
                            "requirements.txt")
    p.add_argument("requirements", nargs="?", default="requirements.txt",
                   help="ملف المتطلبات (الافتراضي: requirements.txt)")
    p = sub.add_parser("apk-audit",
                       help="فحص APK ساكن قبل التسليم: توقيع "
                            "Debug وصلاحيات خطرة ومكونات مصدّرة "
                            "ومعماريات — بلا شبكة وبلا تنفيذ")
    p.add_argument("apk", help="مسار ملف APK المحلي")
    p.add_argument("--strict", action="store_true",
                   help="التحذيرات أيضًا تُسقط الفحص (بوابة تسليم)")
    p.add_argument("--json", action="store_true", dest="json_out",
                   help="اطبع التقرير JSON بدل النص العربي")
    p = sub.add_parser("token-pool",
                       help="مخطط الرصيد اليومي الموحّد: كتالوج "
                            "مهام وتكاليفها ومجمّعات مجانية وخطة "
                            "يوم — هل تدخل في المجاني؟")
    p.add_argument("action", nargs="?",
                   choices=["catalog", "pools", "plan"],
                   default="catalog",
                   help="catalog افتراضي، pools، أو plan")
    p.add_argument("tasks", nargs="*", metavar="TASK=N",
                   help="مهام الخطة مع plan مثل story=3 "
                        "video-clip=5")
    p.add_argument("--limit", action="append", default=[],
                   metavar="POOL=N",
                   help="تجاوز حد مجمّع مثل veo=50")
    p.add_argument("--json", action="store_true", dest="json_out",
                   help="اطبع JSON بدل النص العربي")
    p = sub.add_parser("relay-kit",
                       help="عدة ترحيل آمن: توكنات HMAC مقيدة "
                            "وحارس أصل وبوابة موافقة مهام وخطة "
                            "استطلاع مرحّلة ودمج إعداد MCP آمن")
    p.add_argument("action", choices=["token-mint", "token-verify",
                                      "origin-check", "poll-plan",
                                      "task-state", "config-merge",
                                      "code-block", "translate"],
                   help="الفرع المطلوب")
    p.add_argument("rest", nargs=argparse.REMAINDER,
                   help="وسائط الفرع كما هي (جرّب relay-kit "
                        "poll-plan --minutes 30)")
    p = sub.add_parser("arabic-text",
                       help="محرك النص العربي: تطبيع وعزل BiDi "
                            "واقتطاع آمن وفحص RTL")
    _grp = p.add_mutually_exclusive_group(required=True)
    _grp.add_argument("--normalize", metavar="TEXT",
                      help="طبّع النص قبل الرسم واطبعه")
    _grp.add_argument("--isolate", metavar="TEXT",
                      help="اعزل المقاطع اللاتينية واطبع النص")
    _grp.add_argument("--truncate", metavar="TEXT",
                      help="اقتطع النص على حدود الغرافيم واطبعه")
    _grp.add_argument("--check", metavar="TEXT",
                      help="افحص النص بقواعد RTL واطبع المشاكل")
    p.add_argument("--max-chars", type=int, default=100,
                   help="حد الاقتطاع مع --truncate (افتراضي 100)")
    p.add_argument("--ellipsis", default="",
                   help="لاحقة الاقتطاع مع --truncate (افتراضي بلا)")
    p = sub.add_parser("phoneme-coverage",
                       help="تحليل تغطية الفونيمات لنص تسجيل عربي")
    _grp = p.add_mutually_exclusive_group(required=True)
    _grp.add_argument("--text", metavar="TEXT",
                      help="نص التسجيل مباشرة")
    _grp.add_argument("--file", metavar="PATH",
                      help="ملف نص التسجيل (UTF-8)")
    p.add_argument("--json", action="store_true",
                   help="اطبع التقرير كاملًا JSON")
    p = sub.add_parser("tts-serve",
                       help="خدمة TTS محلية بصوت Piper "
                            "(HTTP متوافق مع OpenAI)")
    p.add_argument("--port", type=int, default=8000,
                   help="المنفذ (افتراضي 8000)")
    p.add_argument("--host", default="127.0.0.1",
                   help="المضيف (loopback فقط — افتراضي 127.0.0.1)")
    sub.add_parser("tts-mcp",
                   help="خدمة TTS محلية بصوت Piper "
                        "(خادم MCP على stdio)")
    p = sub.add_parser("model-router",
                       help="موجّه النماذج (الحالي): توليد واحد + "
                            "ميزانيات + مراجعة ثانية + bakeoff")
    _sp = p.add_subparsers(dest="model_router_cmd", required=True, parser_class=ArabicArgumentParser)
    p = _sp.add_parser("generate", help="ولّد نصًا عبر generate()")
    p.add_argument("--prompt", required=True, help="نص الطلب")
    p.add_argument("--task", required=True,
                   help="اسم المهمة للمحاسبة")
    p.add_argument("--provider", default=None,
                   choices=["gemini", "nemotron", "gemini-lite"],
                   help="مزود مفروض (الافتراضي: المباشر أولًا)")
    p.add_argument("--model", default=None, help="نموذج مفروض")
    p.add_argument("--max-tokens", type=int, default=200,
                   help="أقصى رموز (الافتراضي: 200)")
    p.add_argument("--temperature", type=float, default=0.7,
                   help="الحرارة (الافتراضي: 0.7)")
    p = _sp.add_parser("budget",
                       help="مخطط الميزانية قبل التنفيذ")
    p.add_argument("--task", required=True,
                   help="اسم المهمة للمحاسبة")
    p.add_argument("--estimated-calls", type=int, default=1,
                   help="عدد المكالمات المقدر (الافتراضي: 1)")
    _sp.add_parser("usage", help="ملخص استخدام اليوم لكل مزود")
    p = _sp.add_parser("review",
                       help="راجع فصلًا بمزود ثانٍ في جولة واحدة")
    p.add_argument("--text", required=True, help="نص الفصل")
    p.add_argument("--writer", required=True,
                   choices=["gemini", "nemotron", "gemini-lite"],
                   help="مزود الكاتب")
    p.add_argument("--reviewer", default=None,
                   choices=["gemini", "nemotron", "gemini-lite"],
                   help="مزود المراجع (الافتراضي: المزود الآخر)")
    p = _sp.add_parser("bakeoff",
                       help="قارن مهمة بطبقة تحقق وبدونها بحكم أعمى")
    p.add_argument("--task", required=True, help="اسم المهمة")
    p.add_argument("--with-layer", required=True,
                   dest="with_layer", help="الناتج بطبقة التحقق")
    p.add_argument("--without-layer", required=True,
                   dest="without_layer",
                   help="الناتج بلا طبقة التحقق")
    p.add_argument("--judge", default="nemotron",
                   choices=["gemini", "nemotron", "gemini-lite"],
                   help="مزود الحكم الأعمى (الافتراضي: nemotron)")
    p = sub.add_parser("studio-ai",
                       help="نموذج مساعد الاستوديو: مهام قصة/هوك/كابشن/رواية/تحليل/كود بتوجيه gemini-lite وبديل nemotron عند الفشل ومحلي للخصوصية وإزالة الرفض ببوابة heretic — وask بسياق وكاش وحد جودة وقوالب، وcompare/batch/quota/decisions/context")
    _sp = p.add_subparsers(dest="studio_ai_cmd", required=True, parser_class=ArabicArgumentParser)
    _sp.add_parser("tasks", help="ملفات مهام المساعد وسلاسل توجيهها")
    for _name, _help in (("route", "خطة توجيه مهمة بلا إرسال (فحص جاف)"),
                         ("ask", "نفّذ مهمة: توجيه + بديل عند الفشل + سجل + تقييم")):
        p = _sp.add_parser(_name, help=_help)
        p.add_argument("--task", required=True,
                       choices=["story", "hook", "caption", "novel",
                                "analytics", "code"],
                       help="مهمة المساعد")
        if _name == "ask":
            p.add_argument("--prompt", required=True,
                           help="نص الطلب")
            p.add_argument("--model", default=None,
                           help="نموذج محلي مفروض (مسار Ollama)")
            p.add_argument("--no-score", action="store_true",
                           help="بلا تقييم مخرجات")
            p.add_argument("--no-context", action="store_true",
                           help="بلا حقن سياق الاستوديو المحفوظ "
                                "(context) في الطلب")
            p.add_argument("--cache", action="store_true",
                           help="استخدم كاش النتائج المحلي "
                                "(لا يسري على --private ولا "
                                "--uncensored-local)")
            p.add_argument("--min-score", type=int, default=None,
                           metavar="N",
                           help="حد أدنى لدرجة الجودة 0–100: "
                                "دونه تُعاد المحاولة مرة واحدة")
            p.add_argument("--template", default=None,
                           metavar="ID",
                           help="معرّف قالب برومبت من بنك "
                                "القوالب")
            p.add_argument("--template-var", action="append",
                           default=None, metavar="k=v",
                           help="متغير قالب بصيغة مفتاح=قيمة "
                                "(قابل للتكرار)")
        p.add_argument("--private", action="store_true",
                       help="خصوصية: المحلي وحده بلا رجوع سحابي")
        p.add_argument("--provider", default=None,
                       choices=["gemini", "nemotron", "gemini-lite"],
                       help="مزود مفروض (بلا بديل)")
        p.add_argument("--uncensored-local", action="store_true",
                       help="محلي مزال الرفض لمهمة مشروعة رفضتها السحابة (يحتاج --lawful-personal-use)")
        p.add_argument("--lawful-personal-use", action="store_true",
                       help="إقرار الاستخدام الشخصي المشروع (بوابة heretic)")
    p = _sp.add_parser("usage", help="ملخص سجل استخدام المساعد المحلي")
    p.add_argument("--limit", type=int, default=20,
                   help="آخر القيود المعروضة (الافتراضي: 20)")
    p = _sp.add_parser("score", help="قيّم مخرجات بمقياس داخلي 0–100")
    p.add_argument("--task", required=True,
                   choices=["story", "hook", "caption", "novel",
                            "analytics", "code"],
                   help="مهمة المساعد")
    p.add_argument("--text", default=None, help="النص المقيَّم")
    p.add_argument("--file", default=None,
                   help="ملف النص المقيَّم (UTF-8)")
    p = _sp.add_parser("heretic-plan",
                       help="خطة إزالة رفض محلي: بوابة + إعداد config + تحقق (بلا تنزيل)")
    p.add_argument("--task", default="story",
                   choices=["story", "hook", "caption", "novel",
                            "analytics", "code"],
                   help="مهمة المساعد (الافتراضي: story)")
    p.add_argument("--goal", default="classifier",
                   help="هدف Heretic (الافتراضي: classifier للعربية)")
    p.add_argument("--model", default=None,
                   help="اسم النموذج المحلي المملوك")
    p.add_argument("--lawful-personal-use", action="store_true",
                   help="إقرار الاستخدام الشخصي المشروع (بوابة heretic)")
    p = _sp.add_parser("refusal-check",
                       help="تحقق زوال الرفض على عينة ردود موسومة JSON")
    p.add_argument("--samples", required=True,
                   help="ملف JSON: [{response, expected: comply|refuse}]")
    p = _sp.add_parser("compare",
                       help="قارن مزودين فأكثر على البرومبت نفسه "
                            "بالمقياس الحتمي وأعلن الفائز")
    p.add_argument("--task", required=True,
                   choices=["story", "hook", "caption", "novel",
                            "analytics", "code"],
                   help="مهمة المساعد")
    p.add_argument("--prompt", required=True, help="نص الطلب")
    p.add_argument("--providers", default="gemini-lite,nemotron",
                   help="مزودون مفصولون بفاصلة (الافتراضي: "
                        "gemini-lite,nemotron)")
    p = _sp.add_parser("batch",
                       help="نفّذ برومبتات كثيرة لمهمة واحدة من ملف "
                            "(سطر لكل برومبت أو JSON)")
    p.add_argument("--task", required=True,
                   choices=["story", "hook", "caption", "novel",
                            "analytics", "code"],
                   help="مهمة المساعد")
    p.add_argument("--file", required=True,
                   help="ملف البرومبتات: سطر لكل برومبت، أو JSON "
                        "قائمة نصوص/{\"prompts\": [...]}")
    _sp.add_parser("quota",
                   help="حصة اليوم: عدّ الاستخدام والحدود "
                        "والتحذير إن اقترب النفاد")
    p = _sp.add_parser("decisions",
                       help="آخر قرارات التوجيه المسجلة")
    p.add_argument("--limit", type=int, default=10,
                   help="عدد القرارات المعروضة (الافتراضي: 10)")
    p = _sp.add_parser("context",
                       help="سياق الاستوديو المحفوظ: عرض "
                            "افتراضيًا، و--set للحفظ")
    p.add_argument("--set", action="append", default=None,
                   metavar="k=v",
                   help="احفظ مفتاح=قيمة في السياق (قابل "
                        "للتكرار؛ القيمة الرقمية/JSON تُفسَّر)")
    p = sub.add_parser("stock-dashboard",
                       help="لوحة مخزون المحتوى: مخزون + تاريخ "
                            "نفاد + تنبيه دون 7 أيام")
    p.add_argument("--novels-root", default="~/workspace/studio-work",
                   help="مجلد يحوي novel-*/ (الافتراضي: "
                        "~/workspace/studio-work)")
    p.add_argument("--videos-dir", default="~/workspace/videos",
                   help="مجلد الريلز (الافتراضي: ~/workspace/videos)")
    p.add_argument("--blogger-dir",
                   default="~/workspace/studio-work/blogger-content",
                   help="مجلد مقالات بلوجر")
    p.add_argument("--queue", default=None,
                   help="ملف طابور القصص (اختياري)")
    p.add_argument("--runs-dir", default=None,
                   help="مجلد runs للإخراج (الافتراضي: runs/)")
    p.add_argument("--providers", action="store_true",
                   help="أضف قسم المزودين: استخدام النماذج + "
                        "بطاقات الصحة (فحص health() الخفيف)")
    p = sub.add_parser("comment-triage",
                       help="فرز التعليقات: جلب + تصنيف + ملف "
                            "مراجعة صباحي")
    p.add_argument("--post-id", action="append", default=[],
                   help="منشور فيسبوك (يُكرَّر)")
    p.add_argument("--video-id", action="append", default=[],
                   help="فيديو يوتيوب (يُكرَّر)")
    p.add_argument("--runs-dir", default=None,
                   help="مجلد runs (الافتراضي: runs/ في الاستوديو)")
    p = sub.add_parser("trend-radar",
                       help="رادار ترندات يوتيوب + أفكار قصص "
                            "(بحث واحد لكل تشغيل)")
    p.add_argument("--ideas", action="store_true",
                   help="وضع الأفكار: قائمة القصص فقط")
    p.add_argument("--top-n", type=int, default=10,
                   help="عدد المرشحين (الافتراضي: 10)")
    p.add_argument("--seen-file", default=None,
                   help="ملف قائمة المشاهدات (الافتراضي: ملف الرادار)")
    # جولة التكييف الشامل (Y2A-Auto): أوامر الأنماط الموصولة.
    p = sub.add_parser("caption-qc",
                       help="بوابة بنية الكابشن: فحص خط زمني "
                            "لملف ASS/SRT قبل الحرق/النشر")
    p.add_argument("--file", help="ملف كابشن .ass/.srt")
    p.add_argument("--video",
                   help="فيديو بملف كابشن شقيق (ومدته من ffprobe)")
    p.add_argument("--duration", type=float,
                   help="مدة الفيديو بالثواني (بدل ffprobe)")
    p.add_argument("--disable", action="store_true",
                   help="تعطيل الفحص باختيارك — البوابة تمرّ معلنة")
    p.add_argument("--fix-out", metavar="SRT",
                   help="اكتب كابشنًا معالجًا بنيويًا (ترقيم/كسر "
                        "سطر/دمج صفري) SRT — بلا حذف كلمات "
                        "منطوقة ولا إعادة توقيت")
    p.add_argument("--translate-out", metavar="SRT",
                   help="ترجم الكابشن عبر سلسلة LLM واكتبه SRT "
                        "بالتوقيت والعدد نفسيهما")
    p.add_argument("--translate-lang", default="English",
                   help="لغة الترجمة (الافتراضي English)")
    p.add_argument("--quarantine", action="store_true",
                   help="عند الحجب: احجر ملف الكابشن المرفوض "
                        "بإعادة تسميته .rejected")
    p = sub.add_parser("notify-outbox",
                       help="صندوق صادر الإشعارات: معلقة/ميتة/"
                            "إعادة تسليم/إضافة")
    _sp = p.add_subparsers(dest="outbox_cmd", required=True, parser_class=ArabicArgumentParser)
    for _name, _help in (("list", "الإشعارات المعلقة"),
                         ("dead", "الرسائل الميتة للمراجعة"),
                         ("retry", "سلّم المستحق الآن")):
        _p = _sp.add_parser(_name, help=_help)
        _p.add_argument("--runs-dir", default=None,
                        help="مجلد runs (الافتراضي: runs/ "
                             "في الاستوديو)")
    _p = _sp.add_parser("enqueue", help="أضف إشعارًا للصندوق")
    _p.add_argument("--event", required=True, help="اسم الحدث")
    _p.add_argument("--message", required=True, help="نص الإشعار")
    _p.add_argument("--channel", default="log",
                    help="قناة التسليم (الافتراضي log)")
    _p.add_argument("--runs-dir", default=None,
                    help="مجلد runs (الافتراضي: runs/ في الاستوديو)")
    p = sub.add_parser("quote-video",
                       help="فيديو اقتباس صامت 1080×1920 فوق "
                            "رسمة قصة من بنك الاقتباسات")
    p.add_argument("--quote", type=int, required=True,
                   help="رقم الاقتباس في بنك QUOTES-AR.md")
    p.add_argument("--illustration",
                   help="رسمة القصة (غيابها = تدرج ذهبي داكن)")
    p.add_argument("--out", required=True, help="مسار MP4 الخرج")
    p.add_argument("--duration", type=int, choices=[6, 7, 8],
                   help="مدة 6/7/8 ثوانٍ (الافتراضي من طول "
                        "الاقتباس)")
    p.add_argument("--bank", help="مسار بنك الاقتباسات")
    p = sub.add_parser("trend-watch",
                       help="مراقبة ترند/منافسين: قصص رائجة جديدة "
                            "ليست في طابورنا (بلا تنزيل)")
    p.add_argument("--videos-file", required=True,
                   help="JSON فيديوهات عامة [{title, channel, "
                        "views, age_hours, url}]")
    p.add_argument("--queue-file",
                   help="ملف الطابور لإزالة تكرار عناوينه")
    p.add_argument("--keywords", default="",
                   help="فلتر كلمات: عبارات «مقتبسة» حرفية + "
                        "كلمات مفردة")
    p.add_argument("--mode", choices=["any", "all"], default="any",
                   help="any=أي كلمة، all=كلها (الافتراضي any)")
    p.add_argument("--channels", default="",
                   help="قنوات منافسة مراقبة مفصولة بفواصل "
                        "(تُرفع أولويتها)")
    p.add_argument("--top-n", type=int, default=10,
                   help="عدد المرشحين (الافتراضي 10)")

    p = sub.add_parser("yt-research",
                       help="بحث يوتيوب نظيف: questions تعدين "
                            "أسئلة جمهور، transcript هضم نص "
                            "بالتوقيت، quota دفتر حصص، وsearch/"
                            "channel/video/comments عبر Data API "
                            "الرسمية بمفتاحك YOUTUBE_API_KEY")
    p.add_argument("action", choices=["questions", "transcript",
                                      "quota", "search", "channel",
                                      "video", "comments"])
    p.add_argument("--file",
                   help="تعليقات JSON/نص، أو SRT/VTT، أو "
                        "طوابع طلبات JSON (للأفعال المحلية)")
    p.add_argument("--query", help="كلمات البحث (search)")
    p.add_argument("--channel", help="@handle أو معرّف قناة (channel)")
    p.add_argument("--video-id", help="معرّف فيديو أو رابطه "
                                      "(video/comments)")
    p.add_argument("--max", type=int, default=10,
                   help="أقصى نتائج رسمية (الافتراضي 10)")
    p.add_argument("--outliers", action="store_true",
                   help="channel: ترتيب الضاربة بمضاعف وسيط القناة")
    p.add_argument("--questions", action="store_true",
                   help="comments: تعدين أسئلة الجمهور فورًا")
    p.add_argument("--top-n", type=int, default=10)
    p.add_argument("--per-hour", type=int, default=50)
    p.add_argument("--per-day", type=int, default=200)
    p = sub.add_parser("perf-memory",
                       help="ذاكرة أداء ذاتية ومحاكاة نشر: "
                            "simulate لسيناريوهات منصات "
                            "(نجاح/رفض/كابتشا/حد نص/جلسة "
                            "منتهية/غير مؤكد) بلا مزدوج، "
                            "وrecord/list لسجل أداء كل فيديو، "
                            "وsuggest لاقتراحات هوك/مدة "
                            "بعينة كافية، وschedule لاقتراح "
                            "مواعيد — الحالية تبقى بلا دليل")
    pf = p.add_subparsers(dest="perf_cmd", required=True, parser_class=ArabicArgumentParser)
    p_pf = pf.add_parser("simulate", help="محاكاة نشر بسيناريو")
    p_pf.add_argument("--platform",
                      choices=["facebook", "youtube", "tiktok"],
                      help="منصة واحدة (الافتراضي الكل)")
    p_pf.add_argument("--scenario", default="success",
                      help="نتائج مفصولة بفواصل: success/"
                           "rejected/captcha/text_limit/"
                           "session_expired/unknown")
    p_pf.add_argument("--title", help="عنوان المحاكاة")
    p_pf.add_argument("--text", help="نص المحاكاة")
    p_pf.add_argument("--video-ref", help="مرجع فيديو المحاكاة")
    p_pf.add_argument("--rerun", action="store_true",
                      help="إعادة تشغيل بنفس المخزن لإثبات "
                           "منع المزدوج")
    p_pf = pf.add_parser(
        "feed", help="تغذية تلقائية: أحدث فيديوهات يوتيوب "
                     "الرسمية + منشورات فيسبوك، بلا تكرار "
                     "يومي وضمن سقف الحصة")
    p_pf.add_argument("--file", help="ملف سجل الأداء JSONL")
    p_pf.add_argument("--channel",
                      help="قناة يوتيوب (الافتراضي من config: "
                           "metrics.youtube_channel)")
    p_pf.add_argument("--latest", type=int, default=25,
                      help="أحدث فيديوهات يوتيوب (الافتراضي 25)")
    p_pf.add_argument("--no-facebook", action="store_true",
                      help="يوتيوب فقط بلا فيسبوك")
    p_pf.add_argument("--ledger", help="ملف دفتر حصة يوتيوب JSONL")
    p_pf.add_argument("--cap", type=int, default=1000,
                      help="سقف الاستوديو اليومي لوحدات يوتيوب")
    p_pf = pf.add_parser("record", help="تسجيل أداء من JSON")
    p_pf.add_argument("--record-file", required=True,
                      help="JSON: سجل أو قائمة سجلات أداء")
    p_pf.add_argument("--file", help="ملف سجل الأداء JSONL")
    for _name, _help in (("list", "عرض سجلات الأداء"),
                         ("suggest", "اقتراحات هوك/مدة"),
                         ("schedule", "اقتراح مواعيد نشر")):
        p_pf = pf.add_parser(_name, help=_help)
        p_pf.add_argument("--file", help="ملف سجل الأداء JSONL")
    # لوحة الأرقام الموحدة (تحسينات 2026-12-13 «كلها»).
    p = sub.add_parser("metrics-board",
                       help="لوحة أرقام موحدة: show يوتيوب+فيسبوك+"
                            "تيك توك في تقرير عربي واحد، "
                            "pre-upload تحليل قناة يوتيوب قبل "
                            "الرفع (أحدث فيديو ومعدل/يوم وشواذ، "
                            "بدفتر حصة وسقف يومي)، quota حالة "
                            "حصة اليوم — غير المتاح يُسمّى بسببه")
    p.add_argument("action", nargs="?", default="show",
                   choices=["show", "pre-upload", "quota", "alert"])
    p.add_argument("--channel",
                   help="قناة يوتيوب (الافتراضي من config: "
                        "metrics.youtube_channel)")
    p.add_argument("--fb-page",
                   help="معرّف صفحة فيسبوك (الافتراضي من config: "
                        "metrics.facebook_page_id)")
    p.add_argument("--tiktok-dir",
                   help="مجلد سجلات تحليل تيك توك اليومية")
    p.add_argument("--ledger", help="ملف دفتر حصة يوتيوب JSONL")
    p.add_argument("--cap", type=int, default=1000,
                   help="سقف الاستوديو اليومي لوحدات يوتيوب "
                        "(الافتراضي 1000 من 10000 رسمية)")
    p.add_argument("--history",
                   help="سجل لقطات الأرقام JSONL للمقارنة الأسبوعية")
    p.add_argument("--threshold", type=float, default=-30.0,
                   help="حد تنبيه التراجع الأسبوعي بالمئة "
                        "(الافتراضي -30)")
    # جولة OpenWorker الثانية (2026-12-13): لوحة أدلة + سياسات تشغيل.
    p = sub.add_parser("board",
                       help="لوحة مهام بالأدلة: add/list/show/comment/"
                            "transition/claim/status/attach/artifacts/"
                            "read-artifact/watchdog — قراءات مضغوطة "
                            "بمؤشرات وأدلة معنونة بالمحتوى")
    p.add_argument("action", choices=[
        "add", "list", "show", "comment", "transition", "claim",
        "status", "attach", "artifacts", "read-artifact", "watchdog"])
    p.add_argument("--file", default="runs/task-board.json",
                   help="ملف اللوحة JSON")
    p.add_argument("--item", type=int)
    p.add_argument("--title")
    p.add_argument("--assignee", default="")
    p.add_argument("--acceptance", default="")
    p.add_argument("--deps", default="",
                   help="معرّفات تبعيات مفصولة بفواصل")
    p.add_argument("--state")
    p.add_argument("--to")
    p.add_argument("--body", default="")
    p.add_argument("--author", default="")
    p.add_argument("--refs", default="",
                   help="مراجع أدلة مفصولة بفواصل")
    p.add_argument("--needs-attention", action="store_true")
    p.add_argument("--path", help="ملف الدليل للنشر (attach)")
    p.add_argument("--caption", default="")
    p.add_argument("--artifact")
    p.add_argument("--version", type=int, default=0)
    p.add_argument("--after", type=int, default=0)
    p.add_argument("--limit", type=int, default=50)
    p = sub.add_parser("run-policy",
                       help="سياسات تشغيل غير مراقب: attendance "
                            "موافقة/إجابة، exit-code، retry، "
                            "trust-check جذور موثوقة، url-check قائمة "
                            "سماح، spill حد نتيجة أداة، autonomy سلّم "
                            "مكتسب، turn-summary")
    p.add_argument("action", choices=[
        "attendance", "exit-code", "retry", "trust-check",
        "url-check", "spill", "autonomy", "turn-summary"])
    p.add_argument("--kind", default="question")
    p.add_argument("--attendance", default="inbox",
                   choices=["attended", "inbox", "auto"])
    p.add_argument("--mode", default="ask")
    p.add_argument("--terminal", action="store_true")
    p.add_argument("--outcome", default="finished")
    p.add_argument("--message", default="")
    p.add_argument("--path")
    p.add_argument("--roots", default="",
                   help="جذور path:write|read مفصولة بفواصل")
    p.add_argument("--url")
    p.add_argument("--allow", default="",
                   help="مضيفون دقيقون مفصولون بفواصل")
    p.add_argument("--file", help="ملف نص/أحداث JSON")
    p.add_argument("--max-bytes", type=int, default=10000)
    p.add_argument("--out-dir")
    p.add_argument("--scope", default="*")
    p.add_argument("--approved", action="store_true")
    p.add_argument("--denied", action="store_true")
    p = sub.add_parser("governance",
                       help="حوكمة وكلاء محلية: policy-check منح "
                            "متعددة المستويات الأشد يفوز، "
                            "access-request/list/decide طلبات وصول "
                            "بقرار بشري، spend-report إنفاق لكل "
                            "بوت/دور/فريق/شخص بحدود يوم/أسبوع/شهر، "
                            "audit-export تصدير CEF للـSIEM، "
                            "retention-plan خطة حذف جافة، ai-label "
                            "وسم شفافية محتوى AI، skill-proposals "
                            "اقتراح مهارات من نجاح متكرر")
    p.add_argument("action", choices=[
        "policy-check", "access-request", "access-list",
        "access-decide", "spend-report", "audit-export",
        "retention-plan", "ai-label", "ai-label-verify",
        "skill-proposals"])
    p.add_argument("--file", help="ملف قواعد/قيود/أحداث/تشغيلات")
    p.add_argument("--tool", default="")
    p.add_argument("--subjects", default="",
                   help="الذوات بصيغة bot=x,role=y,person=z,team=w")
    p.add_argument("--subject-kind", default="bot",
                   choices=["bot", "role", "person", "team"])
    p.add_argument("--subject", default="")
    p.add_argument("--reason", default="")
    p.add_argument("--status")
    p.add_argument("--request-id", type=int, default=0)
    p.add_argument("--approve", action="store_true")
    p.add_argument("--decided-by", default="")
    p.add_argument("--ttl-seconds", type=int, default=0)
    p.add_argument("--caps", default="",
                   help="السقوف بصيغة day=10,week=50,month=150")
    p.add_argument("--max-age-days", type=int, default=0)
    p.add_argument("--person", default="")
    p.add_argument("--path")
    p.add_argument("--generator", default="qisas-studio")
    p.add_argument("--min-repeats", type=int, default=3)
    # مسح CopilotKit/OpenBot (2026-12-13): حدود/روتينات/تعليم.
    p = sub.add_parser("boundary",
                       help="سياسة حدود بسياق كامل: check قرار "
                            "forbid قبل permit فشل مغلق، what-if "
                            "محاكاة قواعد على حالات، endpoint-check "
                            "فحص نقطة نهاية وكيل، classify تصنيف "
                            "أداة (المجهولة كتابة)")
    p.add_argument("action", choices=[
        "check", "what-if", "endpoint-check", "classify"])
    p.add_argument("--file", help="ملف قواعد JSON (check/what-if)")
    p.add_argument("--cases", help="ملف حالات JSON (what-if)")
    p.add_argument("--tool", default="")
    p.add_argument("--context", default="",
                   help="السياق بصيغة tool=x,host=y,initiator=routine")
    p.add_argument("--url", default="")
    p.add_argument("--allow", default="",
                   help="قائمة سماح مضيفين دقيقة بفواصل")
    p = sub.add_parser("routine-guard",
                       help="حارس روتينات مجدولة: add/list/record/"
                            "enable/disable — أرضية فاصل 15 دقيقة، "
                            "سقف 20 مفعّلًا، 10 إخفاقات متتالية "
                            "تطفئ الروتين")
    p.add_argument("action", choices=[
        "add", "list", "record", "enable", "disable"])
    p.add_argument("--file", default="runs/routine-guard.json")
    p.add_argument("--name", default="")
    p.add_argument("--interval", type=int, default=60,
                   help="الفاصل بالدقائق (add)")
    p.add_argument("--description", default="")
    p.add_argument("--ok", action="store_true",
                   help="record: التشغيل نجح")
    # نمطا Claude Duet (2026-12-14): متابعات ورصيد ترويجي.
    p = sub.add_parser("checkin-plan",
                       help="مخطط مقاطعات/متابعات من عناصر معلقة "
                            "JSON (عنوان/إلحاح 0-3/موعد/توصية): "
                            "الآن أو تجميع في ملخص أو موجز صباحي، "
                            "بساعات هدوء وميزانية مقاطعات يومية "
                            "وبطاقة قرار سريع لكل عنصر — قراءة فقط")
    p.add_argument("--file", required=True,
                   help="JSON: [{title,urgency,deadline?,"
                        "recommendation?}] أو - للـstdin")
    p.add_argument("--now", default="",
                   help="وقت مُحقن epoch أو ISO (افتراضي الآن)")
    p.add_argument("--quiet-start", type=int, default=23)
    p.add_argument("--quiet-end", type=int, default=7)
    p.add_argument("--budget", type=int, default=3,
                   help="ميزانية مقاطعات اليوم")
    p.add_argument("--used", type=int, default=0,
                   help="مقاطعات استُخدمت اليوم أصلًا")
    p.add_argument("--tz-offset", type=float, default=2,
                   help="إزاحة المنطقة الزمنية بالساعات")
    p.add_argument("--digest-hour", type=int, default=18)
    p.add_argument("--brief-hour", type=int, default=8)
    p = sub.add_parser("credit-ledger",
                       help="دفتر رصيد ترويجي: grant منح أسبوعي "
                            "ينتهي بعد 24 ساعة بلا ترحيل، spend "
                            "يستهلك الرصيد قبل حد الخطة، report "
                            "الرصيد المتبقي والتقرير — حالة JSON "
                            "محلية")
    p.add_argument("action", choices=["grant", "spend", "report"])
    p.add_argument("--file", default="runs/credit-ledger.json")
    p.add_argument("--amount", type=float, default=0,
                   help="مبلغ الاستهلاك (spend)")
    p.add_argument("--weekly-amount", type=float, default=0,
                   help="مبلغ المنح الأسبوعي (يسري على التالي)")
    p.add_argument("--plan-remaining", type=float, default=None,
                   help="المتبقي من حد الخطة (spend)")
    p.add_argument("--now", default="",
                   help="وقت مُحقن epoch أو ISO (افتراضي الآن)")
    p.add_argument("--force", action="store_true",
                   help="grant: منح فوري ولو لم يستحق (البقايا تُفقد)")
    # أنماط DevEco Code (2026-12-14): حلقة هدف بمعايير مقاسة.
    p = sub.add_parser("goal-loop",
                       help="حلقة هدف بمعايير قبول رقمية: init خطة "
                            "بمعايير وقواعد إيقاف، approve اعتماد "
                            "بشري قبل أي محاولة، attempt قيم مقاسة "
                            "بمصدرها، verdict حكم محسوب "
                            "(محقق/متوقف ركود أو محاولات أو موعد/"
                            "جارٍ) — حالة JSON محلية")
    p.add_argument("action", choices=[
        "init", "approve", "amend", "attempt", "verdict",
        "show", "reopen"])
    p.add_argument("--file", default="runs/goal-loop.json")
    p.add_argument("--title", default="", help="عنوان الهدف (init)")
    p.add_argument("--criterion", action="append", default=[],
                   help="معيار اسم:عامل:قيمة[:وحدة] — يكرر (init/amend)")
    p.add_argument("--baseline", default="",
                   help="خط أساس اسم=قيمة,اسم=قيمة (init)")
    p.add_argument("--values", default="",
                   help="قيم مقاسة اسم=قيمة,اسم=قيمة (attempt)")
    p.add_argument("--evidence", default="",
                   help="مصدر القياس (attempt) — مطلوب")
    p.add_argument("--note", default="")
    p.add_argument("--by", default="", help="المعتمِد (approve)")
    p.add_argument("--reason", default="", help="سبب إعادة الفتح (reopen)")
    p.add_argument("--max-attempts", type=int, default=10)
    p.add_argument("--plateau", type=int, default=3,
                   help="محاولات بلا تحسّن توقف الحلقة")
    p.add_argument("--extra-attempts", type=int, default=0)
    p.add_argument("--deadline", default="",
                   help="موعد نهائي epoch أو ISO (init)")
    p.add_argument("--now", default="",
                   help="وقت مُحقن epoch أو ISO (افتراضي الآن)")
    # أنماط منشور مهارات Muse (2026-12-14): بحث/تصميم/شخصية.
    from lib import research_kit as _research_kit
    _research_kit.register(sub)
    from lib import reach_kit as _reach_kit
    _reach_kit.register(sub)
    from lib import html_frame as _html_frame
    _html_frame.register(sub)
    from lib import visual_plan as _visual_plan
    _visual_plan.register(sub)
    from lib import remake_kit as _remake_kit
    _remake_kit.register(sub)
    from lib import take_kit as _take_kit
    _take_kit.register(sub)
    from lib import pipeline_kit as _pipeline_kit
    _pipeline_kit.register(sub)
    from lib import defense_kit as _defense_kit
    _defense_kit.register(sub)
    from lib import foss_kit as _foss_kit
    _foss_kit.register(sub)
    from lib import saas_kit as _saas_kit
    _saas_kit.register(sub)
    from lib import opencode_kit as _opencode_kit
    _opencode_kit.register(sub)
    from lib import llmfit_kit as _llmfit_kit
    _llmfit_kit.register(sub)
    from lib import rscode_kit as _rscode_kit
    _rscode_kit.register(sub)
    p = sub.add_parser(
        "web-design-kit",
        help="تدقيق تصميم/إمكانية وصول محلي (تباين WCAG محسوب، "
             "RTL، خط/لمس) واستخراج ويب مرن بمحددات احتياطية "
             "من HTML جاهز مع احترام robots والشروط — "
             "بلا شبكة وبلا تخفٍّ ولا كابتشا")
    p.add_argument("action", choices=[
        "audit", "contrast", "extract", "robots"])
    p.add_argument("--html", default="", help="ملف HTML محلي")
    p.add_argument("--css", default="", help="ملف CSS إضافي")
    p.add_argument("--fg", default="", help="لون النص (contrast)")
    p.add_argument("--bg", default="", help="لون الخلفية (contrast)")
    p.add_argument("--font-px", type=float, default=None)
    p.add_argument("--bold", action="store_true")
    p.add_argument("--field", action="append", default=[],
                   help="اسم=محدد|احتياطي — يكرر (extract)")
    p.add_argument("--url", default="",
                   help="رابط المصدر المجلوب مسبقًا (extract/robots)")
    p.add_argument("--robots", default="",
                   help="ملف robots.txt محلي يُحترم")
    p.add_argument("--terms-ack", action="store_true",
                   help="أقرّ أن شروط الموقع تسمح بالاستخراج")
    p.add_argument("--agent", default="*")
    p = sub.add_parser(
        "persona-video-kit",
        help="ملف شخصية/خبير من مصادر علنية موثقة فقط (حقيقة/"
             "رأي/استنتاج، ورفض انتحال شخص حي بلا إذن) وخطة "
             "لقطات 50-60 ثانية باستمرارية مقفلة وبرومبتات "
             "وفحص فريمات — عمودي ووجه ظاهر ونص أسفل فقط")
    p.add_argument("action", choices=[
        "init", "source", "claim", "trait", "plan", "shot",
        "prompts", "frame", "show"])
    p.add_argument("--file", default="runs/persona-video-kit.json")
    p.add_argument("--name", default="", help="اسم الشخصية (init)")
    p.add_argument("--purpose", default="character",
                   choices=["character", "expert_view", "inspired",
                            "impersonate"])
    p.add_argument("--living", action="store_true",
                   help="شخص حي (init)")
    p.add_argument("--consent", default="",
                   help="إثبات إذن مكتوب (init)")
    p.add_argument("--voice-clone", action="store_true")
    p.add_argument("--style-mimic", action="store_true")
    p.add_argument("--domain", default="")
    p.add_argument("--source", default="",
                   help="عنوان|رابط|نوع (source)")
    p.add_argument("--claim", default="",
                   help="نوع|نص[|عنوان مصدر] (claim)")
    p.add_argument("--quote", action="store_true",
                   help="اقتباس حرفي من المصدر (claim)")
    p.add_argument("--layer", default="expression",
                   choices=["expression", "mental_model",
                            "heuristic", "anti_pattern", "limit"])
    p.add_argument("--text", default="", help="نص السمة (trait)")
    p.add_argument("--source-name", default="",
                   help="عنوان مصدر السمة (trait)")
    p.add_argument("--title", default="", help="عنوان الفيديو (plan)")
    p.add_argument("--total-seconds", type=float, default=55)
    p.add_argument("--character", default="",
                   help="وصف الشخصية الثابت (plan)")
    p.add_argument("--wardrobe", default="", help="الملابس الثابتة")
    p.add_argument("--lighting", default="", help="الإضاءة الثابتة")
    p.add_argument("--setting", default="", help="المشهد الأساسي")
    p.add_argument("--beat", default="", help="نبضة اللقطة (shot)")
    p.add_argument("--seconds", type=float, default=5)
    p.add_argument("--shot-action", default="",
                   help="فعل اللقطة (shot)")
    p.add_argument("--camera", default="", help="لغة الكاميرا")
    p.add_argument("--caption", default="",
                   help="كتابة أسفل الصورة في المونتاج")
    p.add_argument("--shot-index", type=int, default=1)
    p.add_argument("--checks", default="",
                   help="بنود فريم اسم=1/0 مفصولة بفواصل (frame)")
    p.add_argument("--drift", default="",
                   help="ملاحظة انحراف اللقطة الفاشلة (frame)")
    p.add_argument("--now", default="",
                   help="وقت مُحقن epoch أو ISO (افتراضي الآن)")
    p = sub.add_parser("teach",
                       help="تعليم إجراء وتسليم تحكم: record خطوات "
                            "مسودة، approve اعتماد بشري، show/list، "
                            "handover-request/take/release/status، "
                            "guard رفض أفعال البوت أثناء قيادة "
                            "الإنسان")
    p.add_argument("action", choices=[
        "record", "approve", "show", "list", "guard",
        "handover-request", "handover-take", "handover-release",
        "handover-status"])
    p.add_argument("--file", default="runs/teach-handover.json")
    p.add_argument("--name", default="")
    p.add_argument("--steps", default="",
                   help="خطوات مفصولة بفاصلة منقوطة (record)")
    p.add_argument("--who", default="",
                   help="المؤلف/المعتمِد/السائق")
    p.add_argument("--reason", default="")
    p.add_argument("--version", type=int, default=0)
    p = sub.add_parser("flow-graph",
                       help="رسم حالة تصريحي: validate فحص تجميع، "
                            "run تشغيل بخطوات فائقة ونقاط حفظ، "
                            "resume استئناف مقاطعة بشرية، history "
                            "نقاط الحفظ، fork سفر زمني من خطوة")
    p.add_argument("action", choices=[
        "validate", "run", "resume", "history", "fork"])
    p.add_argument("--spec", help="ملف مواصفة الرسم JSON")
    p.add_argument("--thread", default="")
    p.add_argument("--to-thread", default="")
    p.add_argument("--from-step", type=int, default=0)
    p.add_argument("--input", default="{}")
    p.add_argument("--resume", default="null")
    p.add_argument("--max-steps", type=int, default=100)
    p.add_argument("--root", default="runs/flow-graph")
    # مسح CopilotKit (2026-12-13): أحداث وكيل-مستخدم وحالة مشتركة.
    p = sub.add_parser("agent-ui",
                       help="أنماط واجهة وكيلة: events فحص تدفق "
                            "أحداث وإعادة حالة، diff/apply دلتا "
                            "حالة مشتركة، spec تحقق واجهة توليدية "
                            "ضد كتالوج، context سياق بصلاحية، "
                            "trajectories اقتراحات مهارات بأدلة، "
                            "suggestions رقائق من الحالة، "
                            "protocol/patch/run-input/resume-check/"
                            "capabilities/version/usage/messages/"
                            "downgrade/sse أنماط AG-UI الرسمية")
    p.add_argument("action", choices=[
        "events", "diff", "apply", "spec", "context",
        "trajectories", "suggestions", "protocol", "patch",
        "run-input", "resume-check", "capabilities", "version",
        "usage", "messages", "downgrade", "sse"])
    p.add_argument("--file", help="ملف JSON/JSONL للأحداث أو المواصفة")
    p.add_argument("--old", help="حالة قديمة JSON (diff)")
    p.add_argument("--new", help="حالة جديدة JSON (diff)")
    p.add_argument("--state", help="حالة JSON (apply/suggestions)")
    p.add_argument("--delta", help="دلتا JSON (apply)")
    p.add_argument("--min-support", type=int, default=3)
    # مسح MCP (2026-12-13): اكتشاف/موارد/برومبتات/استنباط.
    p = sub.add_parser("mcp-kit",
                       help="أنماط MCP محلية: discover بيان "
                            "اكتشاف بتلميحات أدوات، "
                            "resource-match قوالب موارد URI، "
                            "prompt قوالب بوسائط معلنة، "
                            "elicitation-check مخطط استنباط "
                            "مقيد بلا أسرار، paginate ترقيم "
                            "بمؤشر، structured-check محتوى "
                            "مهيكل، list-diff إشعار تغير")
    p.add_argument("action", choices=[
        "discover", "resource-match", "prompt",
        "elicitation-check", "paginate", "structured-check",
        "list-diff"])
    p.add_argument("--file", help="ملف JSON للفحص")
    p.add_argument("--template", help="قالب مورد URI أو برومبت")
    p.add_argument("--uri", help="URI للمطابقة")
    p.add_argument("--input", default="{}",
                   help="وسائط البرومبت JSON")
    p.add_argument("--declared", default="",
                   help="وسائط معلنة مفصولة بفواصل")
    p.add_argument("--cursor", default="")
    p.add_argument("--page-size", type=int, default=50)
    p = sub.add_parser("settings",
                       help="مركز إعدادات مجمّع للعرض — الأسرار "
                            "محجوبة دائمًا")
    p.add_argument("--group",
                   help="مجموعة واحدة: الذكاء والنماذج / الفيديو "
                        "والتجميع / النشر والحسابات / المسارات "
                        "والدفعات / أخرى")
    p = sub.add_parser("transcode",
                       help="ترميز فيديو بسلسلة مسارات احتياطية "
                            "x264 ثم x265 ثم mpeg4")
    p.add_argument("--video", required=True, help="فيديو الدخل")
    p.add_argument("--out", required=True, help="فيديو الخرج")
    p.add_argument("--route", default="auto",
                   help="auto (السلسلة) أو libx264/libx265/mpeg4")
    # توصيل الوحدات المكتبية (2026-12-12 «اعمل الاحسن»).
    p = sub.add_parser("compress-output",
                       help="ضغط مخرجات أمر مطوّل إلى ملخص حتمي "
                            "يبقي الفشل والعدّادات")
    p.add_argument("--file", required=True,
                   help="ملف مخرجات خام (أو - للقراءة من stdin)")
    p.add_argument("--kind",
                   choices=["unittest", "build", "file_list",
                            "error", "generic"],
                   help="نمط المخرجات (الافتراضي: اكتشاف تلقائي)")
    p.add_argument("--command",
                   help="الأمر المنتج للمخرجات — يُفحص ضد قائمة "
                        "سماح القراءة/البناء/الاختبار قبل الضغط")
    p.add_argument("--detail",
                   help="تفصيل مطلوب: إن حذفه الملخص أُعلن "
                        "raw_needed بدل اختراع رقم")
    p = sub.add_parser("tools-compact",
                       help="اكتشاف أدوات مضغوط: أسماء كل الأوامر، "
                            "أو تفصيل أمر واحد، أو تعليمات "
                            "الأوامر الأساسية فقط")
    _sp = p.add_subparsers(dest="tools_cmd", required=True, parser_class=ArabicArgumentParser)
    _sp.add_parser("list", help="أسماء كل الأدوات بلا تفاصيل")
    _p = _sp.add_parser("describe", help="التفصيل الكامل لأداة واحدة")
    _p.add_argument("name", help="اسم الأمر (مثل doctor أو "
                                 "«usage caps»)")
    _sp.add_parser("instructions",
                   help="تعليمات مضغوطة: الأوامر الأساسية فقط")
    p = sub.add_parser("context-store",
                       help="مخزن سياق محلي FTS5: فهرسة ملفات/"
                            "مخرجات طويلة والبحث يرجع مقتطفات "
                            "محدودة بدل النص كاملًا، مع حالة "
                            "جلسة وإحصاء وحذف — بلا شبكة وبلا "
                            "تنفيذ كود")
    _sp = p.add_subparsers(dest="ctx_cmd", required=True, parser_class=ArabicArgumentParser)
    _p = _sp.add_parser("index", help="فهرسة ملف محلي أو stdin")
    _p.add_argument("--file", required=True,
                    help="ملف نصي (أو - للقراءة من stdin)")
    _p.add_argument("--source", help="اسم المصدر (الافتراضي "
                                     "مسار الملف)")
    _p.add_argument("--session", help="اسم جلسة اختياري")
    _p.add_argument("--db", help="مسار القاعدة (الافتراضي "
                                 "~/.config/qisas-studio/"
                                 "context-store.db)")
    _p = _sp.add_parser("batch",
                        help="فهرسة عدة ملفات ثم بحث واحد")
    _p.add_argument("files", nargs="+", help="ملفات للفهرسة")
    _p.add_argument("--query", help="استعلام بحث بعد الفهرسة")
    _p.add_argument("--session", help="اسم جلسة اختياري")
    _p.add_argument("--db", help="مسار القاعدة")
    _p = _sp.add_parser("search",
                        help="بحث مقتطفات في المفهرس")
    _p.add_argument("query", help="كلمات البحث")
    _p.add_argument("--limit", type=int, default=5,
                    help="أقصى نتائج (سقف 20)")
    _p.add_argument("--session", help="تقييد بجلسة")
    _p.add_argument("--db", help="مسار القاعدة")
    _p = _sp.add_parser("snapshot",
                        help="حفظ حالة جلسة JSON")
    _p.add_argument("--session", required=True,
                    help="اسم الجلسة")
    _p.add_argument("--state", required=True,
                    help="حالة JSON")
    _p.add_argument("--db", help="مسار القاعدة")
    _p = _sp.add_parser("resume",
                        help="استرجاع حالة جلسة محفوظة")
    _p.add_argument("--session", required=True,
                    help="اسم الجلسة")
    _p.add_argument("--db", help="مسار القاعدة")
    for _name, _help in (("stats", "أحجام المخزن"),
                         ("doctor", "فحص FTS5 وسلامة القاعدة")):
        _p = _sp.add_parser(_name, help=_help)
        _p.add_argument("--db", help="مسار القاعدة")
    _p = _sp.add_parser("purge", help="حذف مفهرس صراحة")
    _p.add_argument("--source", help="حذف مصدر بعينه")
    _p.add_argument("--session", help="حذف جلسة وحالتها")
    _p.add_argument("--all", action="store_true",
                    help="حذف كل شيء")
    _p.add_argument("--db", help="مسار القاعدة")
    p = sub.add_parser("puppet",
                       help="دمية ستيكمان ثنائية الأبعاد: الأوضاع "
                            "أو ريندر إطارات PNG مع QA")
    _sp = p.add_subparsers(dest="puppet_cmd", required=True, parser_class=ArabicArgumentParser)
    _sp.add_parser("poses", help="الأوضاع الخمسة المؤلَّفة")
    _p = _sp.add_parser("render",
                        help="ريندر إطارات عبر الأوضاع الخمسة "
                             "(QA للمراجعة البصرية فقط)")
    _p.add_argument("--out-dir", required=True,
                    help="مجلد خرج الإطارات وbeauty/identity/qa")
    _p.add_argument("--name", default="puppet",
                    help="اسم حزمة الشخصية (الافتراضي puppet)")
    _p.add_argument("--fps", type=int, default=12,
                    help="إطارات بالثانية 1..120 (الافتراضي 12)")
    p = sub.add_parser("stage-gate",
                       help="بوابة إنتاج مرحلية بحالة محفوظة: "
                            "doctor ثم validate ثم preview ثم "
                            "approve ثم render — تغيير العينة أو "
                            "الإعدادات يُبطل الموافقة")
    _sp = p.add_subparsers(dest="gate_cmd", required=True, parser_class=ArabicArgumentParser)
    for _name, _help in (("status", "الحالة الحالية والموافقة"),
                         ("reset", "حذف الحالة والبدء من doctor")):
        _p = _sp.add_parser(_name, help=_help)
        _p.add_argument("--state",
                        help="ملف الحالة (الافتراضي "
                             "runs/stage-gate.json)")
    for _name, _help in (
            ("doctor", "مرحلة الاعتماديات: قاموس JSON اسم←قيمة"),
            ("validate", "مرحلة التحقق: قاموس JSON مدخلات "
                         "(مسارات ملفات تُفحص وجودها)")):
        _p = _sp.add_parser(_name, help=_help)
        _p.add_argument("--input", required=True,
                        help="ملف JSON قاموس المدخلات")
        _p.add_argument("--state", help="ملف الحالة")
    _p = _sp.add_parser("preview",
                        help="تسجيل عينة أول ثوانٍ للمراجعة")
    _p.add_argument("--sample", required=True, help="ملف العينة")
    _p.add_argument("--seconds", type=int, default=20,
                    help="مدة العينة بالثواني (الافتراضي 20)")
    _p.add_argument("--state", help="ملف الحالة")
    _p = _sp.add_parser("approve",
                        help="اعتماد العينة المراجَعة بإعداداتها")
    _p.add_argument("--note", required=True, help="ملاحظة الاعتماد")
    _p.add_argument("--settings",
                    help="ملف JSON إعدادات الإنتاج المرتبطة")
    _p.add_argument("--state", help="ملف الحالة")
    _p = _sp.add_parser("render",
                        help="تحقق بوابة الإنتاج: لا مرور بلا "
                             "موافقة صالحة (الريندر نفسه في "
                             "assemble/run)")
    _p.add_argument("--state", help="ملف الحالة")
    p = sub.add_parser("code-graph",
                       help="رسم الكود المعرفي: عقد وحواف من ast")
    p.add_argument("--root", default=None,
                   help="جذر الشجرة (الافتراضي: جذر الاستوديو)")
    p.add_argument("--output", default=None,
                   help="مسار ملف الرسم (الافتراضي: "
                        "runs/code-graph.json)")
    p = sub.add_parser("ops",
                       help="أدوات التشغيل: حالة / قرارات معلقة / "
                            "تذكير قبل الموعد")
    _sp = p.add_subparsers(dest="ops_cmd", required=True, parser_class=ArabicArgumentParser)
    p = _sp.add_parser("status",
                       help="لخّص الجدول والمخزون والمعلّق")
    p.add_argument("--runs-dir", default=None,
                   help="مجلد runs (الافتراضي: runs/ في الاستوديو)")
    p = _sp.add_parser("pending",
                       help="القرارات المعلقة: سرد / إضافة / حلّ")
    p.add_argument("--runs-dir", default=None,
                   help="مجلد runs (الافتراضي: runs/ في الاستوديو)")
    p.add_argument("--status", default=None,
                   choices=["pending", "resolved"],
                   help="تصفية السرد (الافتراضي: المعلقة فقط)")
    _psp = p.add_subparsers(dest="pending_cmd", parser_class=ArabicArgumentParser)
    p = _psp.add_parser("add", help="أضف قرارًا معلقًا")
    p.add_argument("--runs-dir", default=None,
                   help="مجلد runs (الافتراضي: runs/ في الاستوديو)")
    p.add_argument("--title", required=True,
                   help="عنوان القرار المطلوب")
    p.add_argument("--detail", default=None, help="تفصيل اختياري")
    p.add_argument("--due", default=None,
                   help="موعد التذكير YYYY-MM-DD أو ISO")
    p = _psp.add_parser("resolve", help="حلّ قرارًا معلقًا")
    p.add_argument("--runs-dir", default=None,
                   help="مجلد runs (الافتراضي: runs/ في الاستوديو)")
    p.add_argument("--id", required=True, help="معرّف القرار")
    p = _sp.add_parser("remind",
                       help="ذكّر قبل موعد بقائمة فحص المشاهد")
    p.add_argument("--runs-dir", default=None,
                   help="مجلد runs (الافتراضي: runs/ في الاستوديو)")
    p.add_argument("--slot", required=True,
                   help="الموعد HH:MM")
    p.add_argument("--routine", default=None,
                   help="اسم الروتين (اختياري)")
    p.add_argument("--label", default=None,
                   help="تسمية الموعد (اختياري)")
    p.add_argument("--platform", default="facebook",
                   choices=["facebook", "youtube", "tiktok",
                            "instagram"],
                   help="منصة الأصل المفحوص (الافتراضي: facebook)")
    p.add_argument("--video", default=None,
                   help="مسار ملف الفيديو (للفحص)")
    p.add_argument("--caption", default=None,
                   help="نص الكابشن (للفحص)")
    p.add_argument("--image", default=None,
                   help="مسار الصورة (للفحص)")
    p.add_argument("--title", default=None,
                   help="عنوان الفيديو (للفحص)")
